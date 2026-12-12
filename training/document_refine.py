"""Second pass after inspecting mistakes on lessons and development data."""

import json
import random
from pathlib import Path

import torch
from document_train import join, measure, paragraphs, rows, variants
from feedback import eligible
from personal import Personal, prompt_hash


def refine(work, steps=600):
    rng = random.Random(144)
    torch.manual_seed(144)
    d = work / "document"
    p = Personal(work / "round4", work / "bpcc", d / "empty")
    p.db.close()
    p.model.load_state_dict(torch.load(d / "900.pt", weights_only=True))
    blocked = p.protected.union(prompt_hash(en) for en, _ in rows("test"))
    lessons = rows("lessons") + rows("revision")
    blocks = paragraphs("lessons") + paragraphs("revision")
    windows = [
        join(block[i : i + n])
        for block in blocks
        for n in (2, 3)
        for i in range(len(block) - n + 1)
    ]

    def checked(data):
        samples = []
        for en, target in data:
            pair = p.pair(en, target)
            assert (
                eligible(en, target) == "correction"
                and pair is not None
                and prompt_hash(en) not in blocked
            ), en
            samples.append(pair)
        return samples

    singles = checked(lessons)
    joined = checked(windows)
    avoid = blocked.union(prompt_hash(en) for en, _ in rows("dev"))
    varied = checked(
        [(en, ref) for en, ref in variants() if prompt_hash(en) not in avoid]
    )
    general = [p.pair(en, mni) for en, mni in p.pool if prompt_hash(en) not in blocked]
    general = [pair for pair in general if pair is not None and len(pair[1]) <= 80]
    opt = torch.optim.AdamW(p.model.parameters(), lr=0.00025, betas=(0.9, 0.98))
    log = []
    for i in range(steps + 1):
        if i % 100 == 0:
            p.model.eval()
            score = {}
            for name, data in [
                ("practice", lessons),
                ("revised", rows("dev")),
                ("joined", windows),
            ]:
                score[name], outputs = measure(p, data)
                (d / f"{name}-{900 + i}.json").write_text(
                    json.dumps(outputs, ensure_ascii=False), encoding="utf8"
                )
            print(900 + i, score, flush=True)
            log.append(dict(step=900 + i, **score))
            (d / "refine.json").write_text(json.dumps(log, indent=2))
            torch.save(p.model.state_dict(), d / f"{900 + i}.pt")
            p.model.train()
        if i == steps:
            break
        if i == 350:
            opt.param_groups[0]["lr"] = 0.00012
        opt.zero_grad(set_to_none=True)
        batch = (
            rng.sample(joined, 6)
            + rng.sample(singles, 4)
            + rng.sample(varied, 6)
            + rng.sample(general, 6)
        )
        p.losses(p.model, batch).mean().backward()
        torch.nn.utils.clip_grad_norm_(
            p.model.parameters(), 1.0, error_if_nonfinite=True
        )
        opt.step()


if __name__ == "__main__":
    refine(Path(".work"))
