"""Improve ambiguous 'draw' and wet versus dry with previously unseen combinations."""

import json
import random
from pathlib import Path

import torch
from document_train import measure, rows, variants
from document_travel import travel
from feedback import eligible
from personal import Personal, prompt_hash


def art():
    for who, sub in (
        ("I", "ꯑꯩ"),
        ("We", "ꯑꯩꯈꯣꯏ"),
        ("They", "ꯃꯈꯣꯏ"),
        ("My friend", "ꯑꯩꯒꯤ ꯃꯔꯨꯞ"),
        ("The teacher", "ꯑꯣꯖꯥ"),
        ("She", "ꯃꯍꯥꯛ"),
        ("The children", "ꯑꯉꯥꯡꯁꯤꯡ"),
    ):
        for en, target in (
            ("a tree", "ꯎ ꯑꯃ"),
            ("a boat", "ꯍꯤ ꯑꯃ"),
            ("a bird", "ꯎꯆꯦꯛ ꯑꯃ"),
            ("the tree and the river", "ꯎ ꯑꯗꯨ ꯑꯃꯁꯨꯡ ꯇꯨꯔꯦꯜ ꯑꯗꯨ"),
            ("the tree and the boat", "ꯎ ꯑꯗꯨ ꯑꯃꯁꯨꯡ ꯍꯤ ꯑꯗꯨ"),
            ("the boat and the river", "ꯍꯤ ꯑꯗꯨ ꯑꯃꯁꯨꯡ ꯇꯨꯔꯦꯜ ꯑꯗꯨ"),
        ):
            yield f"{who} drew {en}.", f"{sub}ꯅ {target} ꯌꯦꯛꯈꯤ꯫"
        yield (
            f"{who} asked us to draw what we had seen.",
            f"{sub}ꯅ ꯑꯩꯈꯣꯏꯗ ꯑꯩꯈꯣꯏꯅ ꯎꯈꯤꯕ ꯑꯗꯨ ꯌꯦꯛꯅꯕ ꯍꯥꯏꯈꯤ꯫",
        )
    for poss, sub in (
        ("My", "ꯑꯩꯒꯤ"),
        ("Their", "ꯃꯈꯣꯏꯒꯤ"),
        ("Our", "ꯑꯩꯈꯣꯏꯒꯤ"),
        ("Her", "ꯃꯍꯥꯛꯀꯤ"),
    ):
        for en, noun in (
            ("pictures", "ꯂꯥꯏꯁꯤꯡ"),
            ("books", "ꯂꯥꯏꯔꯤꯛꯁꯤꯡ"),
            ("notebooks", "ꯅꯣꯠꯕꯨꯛꯁꯤꯡ"),
        ):
            yield (
                f"{poss} clothes were wet, but the {en} were dry.",
                f"{sub} ꯐꯤꯁꯤꯡ ꯁꯣꯠꯈꯤ ꯑꯗꯨꯕꯨ {noun} ꯑꯗꯨ ꯀꯪꯂꯝꯃꯤ꯫",
            )
            yield (
                f"{poss} clothes were dry, but the {en} were wet.",
                f"{sub} ꯐꯤꯁꯤꯡ ꯀꯪꯂꯝꯃꯤ ꯑꯗꯨꯕꯨ {noun} ꯑꯗꯨ ꯁꯣꯠꯈꯤ꯫",
            )


def fit(work):
    torch.manual_seed(135)
    rng = random.Random(135)
    d = work / "document"
    p = Personal(work / "round4", work / "bpcc", d / "empty")
    p.db.close()
    p.model.load_state_dict(torch.load(d / "travel-2100.pt", weights_only=True))
    blocked = p.protected.union(
        prompt_hash(en)
        for en, _ in rows("test") + rows("dev") + rows("fresh") + rows("final")
    )

    def filtered(gen):
        return [(en, mni) for en, mni in gen if prompt_hash(en) not in blocked]

    def pairs(data):
        for x, y in data:
            assert eligible(x, y) == "correction" and p.pair(x, y) is not None
        return [p.pair(x, y) for x, y in data]

    examples = filtered(art())
    prior = rows("lessons") + rows("revision") + rows("article")
    drills = pairs(examples)
    old = pairs(prior)
    varied = pairs(filtered(variants()))
    trips = pairs(filtered(travel()))
    opt = torch.optim.AdamW(p.model.parameters(), lr=0.00027, betas=(0.9, 0.98))
    log = []
    print("art", len(examples), flush=True)
    for i in range(301):
        if i % 100 == 0 and i:
            p.model.eval()
            score = {}
            for name, data in [
                ("prior", prior),
                ("art", examples),
                ("travel", filtered(travel())),
            ]:
                score[name], _ = measure(p, data)
            print(2100 + i, score, flush=True)
            log.append(dict(step=2100 + i, **score))
            (d / "art.json").write_text(json.dumps(log, indent=2))
            torch.save(p.model.state_dict(), d / f"art-{2100 + i}.pt")
            p.model.train()
            if all(m["chrf_pp"] == 100 for m in score.values()):
                break
        if i == 300:
            break
        opt.zero_grad(set_to_none=True)
        batch = (
            rng.sample(drills, 8)
            + rng.sample(old, 7)
            + rng.sample(varied, 4)
            + rng.sample(trips, 6)
        )
        p.losses(p.model, batch).mean().backward()
        torch.nn.utils.clip_grad_norm_(
            p.model.parameters(), 1.0, error_if_nonfinite=True
        )
        opt.step()


if __name__ == "__main__":
    fit(Path(".work"))
