"""Compare offline document readers with empty personal profiles and intact paragraphs."""

import argparse
import json
from itertools import chain
from pathlib import Path
from tempfile import TemporaryDirectory

from adapt_reader import pairs
from genre_data import OUT, STYLES, document, lines
from personal import Personal, prompt_hash
from quality_eval import measure
from reader import Document

SPLITS = {
    528: ("workshop",),
    864: ("test", "workshop", "dev", "train"),
    1008: ("fresh", "test", "workshop", "dev", "train"),
}


def check_split(pool, step=1008):
    seen = {prompt_hash(x) for x, y in pool}
    for args in [(800,), (180, True), (112, True, True)]:
        seen.update(prompt_hash(x) for g, x, y in pairs(*args))
    for genre in STYLES:
        for run in ("", "revision-", "teaching-", "workshop-", "refine-"):
            if (step <= 528 and run == "workshop-") or (
                step <= 864 and run == "refine-"
            ):
                continue
            index = OUT / genre / (run + "index.json")
            seen.update(h for k, h in json.loads(index.read_text()))
    for genre in STYLES:
        for x, y in (
            lines(genre, "workshop")
            if step == 528
            else lines(genre, "test") + lines(genre, "fresh")
        ):
            if prompt_hash(x) in seen:
                raise ValueError(f"Overlap with training data: {x}")


def align(reader, source, data):
    units = list(reader.stream(source))
    if "".join(u[0] for u in units) != source:
        raise ValueError("Source changed")
    draft = "".join(u[1] for u in units)
    if draft.count("\n") != source.count("\n"):
        raise ValueError("Line count changed")
    units = iter(units)
    aligned = []
    for en, ref in data:
        original = translated = ""
        methods = []
        reasons = []
        while len(original) < len(en):
            x, y, m, w = next(units)
            if not original and x.isspace():
                continue
            original += x
            translated += y
            if m != "copy":
                methods.append(m)
            if w:
                reasons.append(w)
        if original != en:
            raise ValueError((original, en))
        aligned.append(
            {
                "text": translated,
                "method": " + ".join(methods),
                "review": ", ".join(reasons),
            }
        )
    if any(x.strip() for x, *rest in units):
        raise ValueError("Extra units")
    return aligned, draft


def score(rows):
    refs = [r["reference"] for r in rows]
    result = {"count": len(rows)}
    for name in ("general", "genre"):
        translations = [r[name]["text"] for r in rows]
        result[name] = {
            "chrf": measure(translations, refs),
            "exact": sum(x == y for x, y in zip(translations, refs, strict=True)),
            "flagged": sum(bool(r[name]["review"]) for r in rows),
        }
    return result


def compare(style, trainer, step=1008):
    folder = OUT / "release"
    from reader_update import HEADER

    path = folder / "reader" / (style + ".delta")
    with path.open("rb") as f:
        _, _, digest, _ = HEADER.unpack(f.read(HEADER.size))
    if digest.hex() != (OUT / style / str(step) / "ready").read_text():
        raise ValueError(f"Build the {step}-step reader for this comparison")
    old = Document(folder, trainer)
    new = Document(folder, trainer, style)
    for split in SPLITS[step]:
        source = document(style, split)
        data = lines(style, split)
        a, previous = align(old, source, data)
        b, current = align(new, source, data)
        rows = [
            {"source": x, "reference": y, "general": p, "genre": q}
            for (x, y), p, q in zip(data, a, b, strict=True)
        ]
        print(style, split, score(rows), flush=True)
        result = {
            "rows": rows,
            "scores": score(rows),
            "source": source,
            "reference": document(style, split, 1),
            "general": previous,
            "genre": current,
        }
        filename = f"{step}-{split}.json" if step != 1008 else f"{split}.json"
        (OUT / style / filename).write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
        )


def combined(split):
    return score(
        list(
            chain.from_iterable(
                json.loads((OUT / s / f"{split}.json").read_bytes())["rows"]
                for s in STYLES
            )
        )
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("style", choices=STYLES, nargs="?")
    ap.add_argument("--step", type=int, choices=SPLITS, default=1008)
    args = ap.parse_args()
    with TemporaryDirectory() as home:
        trainer = Personal(Path(".work/round4"), Path(".work/bpcc"), Path(home))
        try:
            check_split(trainer.pool, args.step)
            for style in [args.style] if args.style else STYLES:
                compare(style, trainer, args.step)
            if not args.style and args.step == 1008:
                for split in ("fresh", "test", "workshop", "train", "dev"):
                    print(split, combined(split))
        finally:
            trainer.db.close()
