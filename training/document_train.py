"""Experimental adaptation from a clean Mayek checkpoint. AI references stay out of BPCC."""

import argparse
import json
import random
from pathlib import Path

import torch
from evaluate import metrics, predict
from feedback import eligible
from personal import Personal, prompt_hash

ROOT = Path(__file__).parent / "passages"


def paragraphs(name):
    text = (ROOT / (name + ".txt")).read_text(encoding="utf8").strip()
    return [
        [tuple(line.split("|")) for line in block.splitlines()]
        for block in text.split("\n\n")
    ]


def rows(name):
    return [row for p in paragraphs(name) for row in p]


def variants():
    places = {
        "the village": "ꯈꯨꯡꯒꯪ",
        "the river": "ꯇꯨꯔꯦꯜ",
        "the school": "ꯃꯍꯩꯁꯡ",
        "the library": "ꯂꯥꯏꯕ꯭ꯔꯦꯔꯤ",
        "the market": "ꯀꯩꯊꯦꯜ",
        "Imphal": "ꯏꯝꯐꯥꯜ",
    }
    subjects = {
        "We": "ꯑꯩꯈꯣꯏ",
        "They": "ꯃꯈꯣꯏ",
        "She": "ꯃꯍꯥꯛ",
        "He": "ꯃꯍꯥꯛ",
        "The children": "ꯑꯉꯥꯡꯁꯤꯡ",
        "The students": "ꯃꯍꯩꯔꯣꯏꯁꯤꯡ",
        "The teacher": "ꯑꯣꯖꯥ",
    }
    for who, sub in subjects.items():
        for place, stem in places.items():
            for verb, end in (
                ("went", "ꯆꯠꯈꯤ"),
                ("did not go", "ꯆꯠꯈꯤꯗꯦ"),
                ("will go", "ꯆꯠꯀꯅꯤ"),
                ("will not go", "ꯆꯠꯂꯣꯏ"),
            ):
                times = [("Today ", "ꯉꯁꯤ "), ("", "")]
                times.append(
                    ("Tomorrow ", "ꯍꯌꯦꯡ ")
                    if verb.startswith("will")
                    else ("Yesterday ", "ꯉꯔꯥꯡ ")
                )
                for time, when in times:
                    subject = who.lower() if time else who
                    yield (
                        f"{time}{subject} {verb} to {place}.",
                        f"{when}{sub} {stem}ꯗ {end}꯫",
                    )
            yield f"{who} brought water from {place}.", f"{sub}ꯅ {stem}ꯗꯒꯤ ꯏꯁꯤꯡ ꯄꯨꯔꯛꯈꯤ꯫"
            yield (
                f"{who} brought 5 books from {place}.",
                f"{sub}ꯅ {stem}ꯗꯒꯤ ꯂꯥꯏꯔꯤꯛ 5 ꯄꯨꯔꯛꯈꯤ꯫",
            )
            yield (
                f"{who} planted 9 trees near {place}.",
                f"{sub}ꯅ {stem}ꯒꯤ ꯃꯅꯥꯛꯇ ꯎ 9 ꯊꯥꯈꯤ꯫",
            )
            yield (
                f"When the rain stopped, {who.lower()} went to {place}.",
                f"ꯅꯣꯡ ꯂꯦꯞꯄ ꯃꯇꯝꯗ {sub} {stem}ꯗ ꯆꯠꯈꯤ꯫",
            )
        for verb, end in (
            ("read", "ꯄꯥꯈꯤ"),
            ("will read", "ꯄꯥꯒꯅꯤ"),
            ("wrote", "ꯏꯈꯤ"),
            ("will write", "ꯏꯒꯅꯤ"),
            ("bought", "ꯂꯩꯈꯤ"),
        ):
            for obj, noun in (("books", "ꯂꯥꯏꯔꯤꯛ"), ("stories", "ꯋꯥꯔꯤ")):
                if verb == "bought" and obj == "stories":
                    continue
                yield f"{who} {verb} 5 {obj}.", f"{sub}ꯅ {noun} 5 {end}꯫"


def join(block):
    return tuple(" ".join(s) for s in zip(*block))


def measure(p, samples):
    preds = [predict(p.model, p.src, p.tgt.pieces, en, guard=True) for en, _ in samples]
    return metrics(preds, [ref for _, ref in samples]), preds


def train(work, start, dest, steps, device="auto"):
    torch.manual_seed(238)
    rng = random.Random(238)
    p = Personal(work / "round4", work / "bpcc", dest / "empty", device=device)
    p.db.close()
    if p.trained or p.last_id:
        raise ValueError("Use an empty training profile")
    ckpt = torch.load(start, weights_only=True, map_location="cpu")
    if (
        ckpt["base"] != p.version
        or ckpt["trained"]
        or ckpt["last_id"]
        or ckpt["rounds"] != 3
    ):
        raise ValueError("Expected the clean three-round checkpoint")
    p.model.load_state_dict(ckpt["weights"])
    p.model.to(p.device)
    dev = rows("dev")
    blocked = {prompt_hash(en) for en, _ in dev + rows("test")}
    assert not blocked.intersection(prompt_hash(en) for en, _ in p.pool)
    blocked.update(p.protected)
    lessons = rows("lessons")
    assert not blocked.intersection(prompt_hash(en) for en, _ in lessons)

    def checked(rows):
        out = []
        for en, ref in rows:
            assert (
                eligible(en, ref) == "correction" and prompt_hash(en) not in blocked
            ), en
            pair = p.pair(en, ref)
            if pair is None:
                raise ValueError(en)
            out.append(pair)
        return out

    singles = checked(lessons)
    synthetic = list(
        dict.fromkeys(
            (en, ref) for en, ref in variants() if prompt_hash(en) not in blocked
        )
    )
    drills = checked(synthetic)
    windows = [
        join(block[i : i + n])
        for block in paragraphs("lessons")
        for n in (2, 3)
        for i in range(len(block) - n + 1)
    ]
    sequences = checked(windows)
    for _ in range(320):
        sequences.append(checked([join(rng.sample(synthetic, 2))])[0])
    base = [p.pair(en, ref) for en, ref in p.pool if prompt_hash(en) not in blocked]
    long = [x for x in base if x is not None and 40 <= len(x[1]) <= 85]
    short = [x for x in base if x is not None and len(x[1]) < 40]
    print(
        "lessons, drills, windows, long, short",
        len(singles),
        len(drills),
        len(sequences),
        len(long),
        len(short),
        flush=True,
    )
    # Compare with raw decoding throughout. No grammar or exact matches.
    log = []
    opt = torch.optim.AdamW(p.model.parameters(), lr=0.00055, betas=(0.9, 0.98))
    for step in range(steps + 1):
        if step % 100 == 0 or step == steps:
            p.model.eval()
            scores = {}
            for name, data in [
                ("lessons", lessons),
                ("dev", dev),
                ("windows", windows[:5]),
            ]:
                scores[name], outputs = measure(p, data)
                (dest / f"{name}-{step}.json").write_text(
                    json.dumps(outputs, ensure_ascii=False), encoding="utf8"
                )
            print(step, scores, flush=True)
            log.append(dict(step=step, **scores))
            (dest / "log.json").write_text(json.dumps(log, indent=2))
            torch.save(p.model.state_dict(), dest / f"{step}.pt")
            p.model.train()
        if step == steps:
            break
        if step == 500:
            opt.param_groups[0]["lr"] = 0.00023
        batch = (
            rng.sample(singles, 3) + rng.sample(drills, 9) + rng.sample(sequences, 3)
        )
        batch += rng.sample(short, 6) + rng.sample(long, 2)
        opt.zero_grad(set_to_none=True)
        loss = p.losses(p.model, batch).mean()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(
            p.model.parameters(), 1.0, error_if_nonfinite=True
        )
        opt.step()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("start", type=Path)
    ap.add_argument("--work", type=Path, default=Path(".work"))
    ap.add_argument("--dest", type=Path, default=Path(".work/document"))
    ap.add_argument("--steps", type=int, default=900)
    ap.add_argument("--device", default="auto")
    a = ap.parse_args()
    train(a.work, a.start, a.dest, a.steps, device=a.device)
