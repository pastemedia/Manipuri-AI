"""Compare the packaged medical style and the general reader on separate documents."""

import argparse
import json
import shutil
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from adapt_reader import blocked, pairs
from feedback import eligible
from medical_data import ADDITIONS, OUT, body, document, documents, drills, lessons
from personal import Personal, prompt_hash
from reader import Document, Reader
from reader_update import apply_update, make_update
from score_medical import checkpoint, first_choices, save, stats
from train_genre import BASE


def prepare(src, step):
    dest = OUT / "release"
    reader = dest / "reader"
    reader.mkdir(parents=True, exist_ok=True)
    for name in [
        "config.json",
        "model.bin",
        "source_vocabulary.json",
        "target_vocabulary.json",
        "model.SRC",
        "phrasing.delta",
        "academic.delta",
        "administrative.delta",
        "news.delta",
        "poetry.delta",
        "magazine.delta",
        "prose.delta",
    ]:
        shutil.copyfile(src / "reader" / name, reader / name)
    (dest / "specialist").mkdir(exist_ok=True)
    for name in ("weights.pt", "forms.json"):
        shutil.copyfile(src / "specialist" / name, dest / "specialist" / name)
    base = (reader / "model.bin").read_bytes()
    if (
        sha256(apply_update(base, (reader / "phrasing.delta").read_bytes())).hexdigest()
        != BASE
    ):
        raise ValueError("Unexpected base model")
    tuned = (checkpoint(step) / "model.bin").read_bytes()
    update = make_update(base, tuned)
    if apply_update(base, update) != tuned:
        raise ValueError("Failed to reproduce decoder")
    (reader / "medical.delta").write_bytes(update)
    return dest


def audit(trainer):
    seen = blocked() | {prompt_hash(x) for x, y in trainer.pool}
    for args in [(800,), (180, True), (112, True, True)]:
        seen.update(prompt_hash(x) for k, x, y in pairs(*args))
    seen.update(prompt_hash(x) for x, y in [*lessons(), *drills(), *body("cases")])
    indices = sorted(OUT.glob("*-index.json"))
    if not indices:
        raise ValueError("Missing indices")
    for index in indices:
        seen.update(h for k, h in json.loads(index.read_bytes()))
    for x, y in [*body("fresh"), *body("check")]:
        h = prompt_hash(x)
        if h in seen or eligible(x, y) != "correction":
            raise ValueError("Overlapping or invalid prompt " + x)
        seen.add(h)


def compare(split, reader, baseline, step):
    source = document(split)
    rows = [(i, *line) for i, doc in enumerate(documents(split), 1) for line in doc]
    parts = list(reader.stream(source))
    if "".join(s for s, *_ in parts) != source:
        raise ValueError("Layout mismatch")
    result = "".join(t for s, t, m, w in parts)
    records = [r for r in parts if r[0].strip()]
    items = []
    outputs = []
    for (i, p, x, y, lang), (s, t, m, w) in zip(rows, records, strict=True):
        if s != p + x or not t.startswith(p):
            raise ValueError("Label changed " + x)
        if lang:
            outputs.append(t[len(p) :])
        items.append(
            {
                "doc": i,
                "en": s,
                "ref": p + y,
                "general": p + next(baseline) if lang else None,
                "medical": t,
                "method": m,
                "warning": w,
            }
        )
    labels = [r for r in items if r["general"] is None]
    refs = [y for x, y in body(split)]
    scores = {
        "medical": stats(outputs, refs),
        "layout": {
            "n": len(labels),
            "exact": sum(i["medical"] == i["ref"] for i in labels),
        },
        "warnings": sum(bool(i["warning"]) for i in items),
        "withheld": sum(
            "⟦" in i["medical"] or i["method"] == "protected text" for i in items
        ),
    }
    print(split, scores, Counter(r["method"] for r in items), flush=True)
    data = {
        "step": step,
        "items": items,
        "scores": scores,
        "source": source,
        "output": result,
        "reference": document(split, 2),
    }
    for key in ["source", "output", "reference"]:
        (OUT / f"{split}-{key}.txt").write_text(data[key], encoding="utf8")
    return data


def evaluate(folder, t, step, final_check=False):
    audit(t)
    general = Document(folder, t)
    baselines = {}
    for split in ["cases", "fresh", "check"] if final_check else ["cases", "fresh"]:
        x, y = zip(*body(split))
        baseline = "".join(
            out for _, out, _, _ in general.stream("\n".join(x))
        ).splitlines()
        baselines[split] = (baseline, stats(baseline, y))
        print(split, "General", baselines[split][1], flush=True)
    del general
    doc = Document(folder, t, "medical")
    for split, (base, scores) in baselines.items():
        data = compare(split, doc, iter(base), step)
        data["scores"]["general"] = scores
        save(f"{step}-{split}", data)
    topics = ["lessons"] + [name for name, cutoff in ADDITIONS.items() if step > cutoff]
    taught = [pair for topic in topics for pair in lessons(topic)]
    x, y = zip(*taught)
    out = "".join(t for _, t, _, _ in doc.stream("\n".join(x))).splitlines()
    practice = {"scores": stats(out, y), "items": list(zip(x, y, out, strict=True))}
    print("Lessons", practice["scores"], flush=True)
    save(f"{step}-practice", practice)
    del doc
    from registers import polish

    decoder = Reader(checkpoint(step))
    for split in [*topics, *baselines]:
        x, y = zip(*(lessons(split) if split in topics else body(split)))
        first = first_choices(decoder, x)
        formatted = [polish(a, b, "medical") for a, b in zip(x, first, strict=True)]
        data = {
            "first": stats(first, y),
            "formatted": stats(formatted, y),
            "drafts": first,
        }
        print(split, data["first"], data["formatted"], flush=True)
        save(f"{step}-neural-{split}", data)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, default=Path(".work"))
    ap.add_argument("--step", type=int, default=1915)
    ap.add_argument(
        "--final-check",
        action="store_true",
        help="Also run the separate final comparison after selecting weights",
    )
    args = ap.parse_args()
    with TemporaryDirectory() as home:
        trainer = Personal(Path(".work/round4"), Path(".work/bpcc"), Path(home))
        try:
            evaluate(
                prepare(args.source, args.step), trainer, args.step, args.final_check
            )
        finally:
            trainer.db.close()
