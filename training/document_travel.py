"""Practice contrastive forms with different actors after reviewing travel errors."""

import json
import random
from pathlib import Path

import torch
from document_train import measure, rows, variants
from feedback import eligible
from personal import Personal, prompt_hash


def travel():
    for who, poss, subject in (
        ("we", "our", "ꯑꯩꯈꯣꯏ"),
        ("they", "their", "ꯃꯈꯣꯏ"),
        ("I", "my", "ꯑꯩ"),
        ("he", "his", "ꯃꯍꯥꯛ"),
        ("she", "her", "ꯃꯍꯥꯛ"),
        ("the students", "their", "ꯃꯍꯩꯔꯣꯏꯁꯤꯡ"),
        ("the children", "their", "ꯑꯉꯥꯡꯁꯤꯡ"),
    ):
        for action, phrase in (
            (f"started {poss} journey", "ꯅ ꯈꯣꯡꯆꯠ ꯍꯧꯕ"),
            ("started the journey", "ꯅ ꯈꯣꯡꯆꯠ ꯍꯧꯕ"),
            (f"began {poss} journey", "ꯅ ꯈꯣꯡꯆꯠ ꯍꯧꯕ"),
            ("left home", " ꯌꯨꯝꯗꯒꯤ ꯊꯣꯛꯄ"),
            ("arrived", " ꯌꯧꯔꯛꯄ"),
        ):
            yield (
                f"It was still dark when {who} {action}.",
                f"{subject}{phrase} ꯃꯇꯝꯗꯁꯨ ꯑꯃꯝꯕ ꯑꯣꯏꯔꯝꯃꯤ꯫",
            )
        for place, loc in (
            ("Imphal", "ꯏꯝꯐꯥꯜꯗ"),
            ("the village", "ꯈꯨꯡꯒꯪꯗ"),
            ("the school", "ꯃꯍꯩꯁꯡꯗ"),
        ):
            for when, time in (("morning", "ꯑꯌꯨꯛꯇ"), ("evening", "ꯅꯨꯃꯤꯗꯥꯡꯋꯥꯏꯔꯝꯗ")):
                yield (
                    f"{who.capitalize()} returned to {place} in the {when}.",
                    f"{time} {subject} {loc} ꯍꯜꯂꯛꯈꯤ꯫",
                )
        for action, end in (
            ("drew pictures", "ꯂꯥꯏ ꯌꯦꯛꯈꯤ"),
            ("took photographs", "ꯐꯣꯇꯣ ꯂꯧꯈꯤ"),
        ):
            yield f"{who.capitalize()} {action}.", f"{subject}ꯅ {end}꯫"
    actions = [
        ("drew pictures", "ꯂꯥꯏ ꯌꯦꯛꯂꯤꯉꯩꯗ", "ꯂꯥꯏ ꯌꯦꯛꯈꯤ"),
        ("took photographs", "ꯐꯣꯇꯣ ꯂꯧꯔꯤꯉꯩꯗ", "ꯐꯣꯇꯣ ꯂꯧꯈꯤ"),
        ("read books", "ꯂꯥꯏꯔꯤꯛ ꯄꯥꯔꯤꯉꯩꯗ", "ꯂꯥꯏꯔꯤꯛ ꯄꯥꯈꯤ"),
        ("wrote stories", "ꯋꯥꯔꯤ ꯏꯔꯤꯉꯩꯗ", "ꯋꯥꯔꯤ ꯏꯈꯤ"),
    ]
    for who, sub in (("students", "ꯃꯍꯩꯔꯣꯏ"), ("children", "ꯑꯉꯥꯡ"), ("teachers", "ꯑꯣꯖꯥ")):
        for a, first, _ in actions:
            for b, _, second in actions:
                if a != b:
                    yield (
                        f"Some {who} {a} while others {b}.",
                        f"{sub} ꯈꯔꯅ {first} ꯑꯇꯣꯞꯄꯁꯤꯡꯅ {second}꯫",
                    )


def fit(work):
    torch.manual_seed(130)
    rng = random.Random(130)
    d = work / "document"
    p = Personal(work / "round4", work / "bpcc", d / "empty")
    p.db.close()
    p.model.load_state_dict(torch.load(d / "story-1900.pt", weights_only=True))
    blocked = p.protected.union(
        prompt_hash(en) for en, _ in rows("test") + rows("dev") + rows("fresh")
    )
    practice = rows("lessons") + rows("revision") + rows("article")

    def pairs(examples):
        items = []
        for en, ref in examples:
            assert eligible(en, ref) == "correction" and p.pair(en, ref) is not None
            if prompt_hash(en) not in blocked:
                items.append(p.pair(en, ref))
        return items

    examples = [x for x in travel() if prompt_hash(x[0]) not in blocked]
    drills = pairs(examples)
    prior = [p.pair(*x) for x in practice]
    varied = pairs(variants())
    print("travel pairs", len(drills), flush=True)
    opt = torch.optim.AdamW(p.model.parameters(), lr=0.00032, betas=(0.9, 0.98))
    log = []
    for i in range(501):
        if i % 100 == 0 and i:
            p.model.eval()
            score = {}
            for name, data in [("prior", practice), ("travel", examples)]:
                score[name], _outputs = measure(p, data)
            print(1900 + i, score, flush=True)
            log.append(dict(step=1900 + i, **score))
            (d / "travel.json").write_text(json.dumps(log, indent=2))
            torch.save(p.model.state_dict(), d / f"travel-{1900 + i}.pt")
            p.model.train()
            if score["prior"]["exact"] == len(practice) and score["travel"][
                "exact"
            ] == len(examples):
                break
        if i == 500:
            break
        if i == 300:
            opt.param_groups[0]["lr"] = 0.00012
        opt.zero_grad(set_to_none=True)
        batch = rng.sample(drills, 10) + rng.sample(prior, 8) + rng.sample(varied, 5)
        p.losses(p.model, batch).mean().backward()
        torch.nn.utils.clip_grad_norm_(
            p.model.parameters(), 1.0, error_if_nonfinite=True
        )
        opt.step()


if __name__ == "__main__":
    fit(Path(".work"))
