"""Apply editorial corrections for the library passage after the first evaluation."""

import json
import random
from pathlib import Path

import torch
from document_train import join, measure, paragraphs, rows, variants
from feedback import eligible
from personal import Personal, prompt_hash


def fit(work):
    rng = random.Random(525)
    torch.manual_seed(525)
    d = work / "document"
    p = Personal(work / "round4", work / "bpcc", d / "empty")
    p.db.close()
    p.model.load_state_dict(torch.load(d / "1400.pt", weights_only=True))
    blocked = p.protected.union(prompt_hash(en) for en, _ in rows("test"))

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

    article = checked(rows("article"))
    known = rows("lessons") + rows("revision")
    old = checked(known)
    paragraphs_all = (
        paragraphs("lessons") + paragraphs("revision") + paragraphs("article")
    )
    windows = [
        join(block[i : i + 2])
        for block in paragraphs_all
        for i in range(len(block) - 1)
    ]
    joined = checked(windows)
    avoid = blocked.union(prompt_hash(en) for en, _ in rows("dev"))
    varied = checked(
        [(en, ref) for en, ref in variants() if prompt_hash(en) not in avoid]
    )
    general = [p.pair(en, mni) for en, mni in p.pool if prompt_hash(en) not in blocked]
    general = [pair for pair in general if pair is not None and len(pair[1]) <= 80]
    opt = torch.optim.AdamW(p.model.parameters(), lr=0.00035, betas=(0.9, 0.98))
    log = []
    for i in range(701):
        if i % 100 == 0 and i:
            p.model.eval()
            score = {}
            for name, data in [
                ("prior", known),
                ("story", rows("article")),
                ("paired", windows),
            ]:
                score[name], outputs = measure(p, data)
                (d / f"{name}-{1400 + i}.json").write_text(
                    json.dumps(outputs, ensure_ascii=False), encoding="utf8"
                )
            print(1400 + i, score, flush=True)
            log.append(dict(step=1400 + i, **score))
            (d / "story.json").write_text(json.dumps(log, indent=2))
            torch.save(p.model.state_dict(), d / f"story-{1400 + i}.pt")
            p.model.train()
            if all(
                v["exact"] == len(data)
                for v, data in zip(score.values(), (known, article, windows))
            ):
                break
        if i == 700:
            break
        if i == 350:
            opt.param_groups[0]["lr"] = 0.00015
        opt.zero_grad(set_to_none=True)
        batch = (
            rng.sample(joined, 5)
            + rng.sample(old, 4)
            + rng.sample(article, 6)
            + rng.sample(varied, 5)
            + rng.sample(general, 4)
        )
        p.losses(p.model, batch).mean().backward()
        torch.nn.utils.clip_grad_norm_(
            p.model.parameters(), 1.0, error_if_nonfinite=True
        )
        opt.step()


if __name__ == "__main__":
    fit(Path(".work"))
