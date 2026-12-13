"""Audit prompt separation and score complete administrative documents."""

import argparse
import json
import shutil
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from adapt_reader import blocked, pairs
from admin_data import OUT, document, documents, rows
from personal import Personal, prompt_hash
from reader import Document, Reader, clean_output
from reader_update import apply_update
from score_admin import stats
from train_admin import checkpoint
from train_genre import BASE


def prepare(src, step):
    dest = OUT / "release"
    reader = dest / "reader"
    reader.mkdir(parents=True, exist_ok=True)
    for f in [
        "model.bin",
        "config.json",
        "source_vocabulary.json",
        "target_vocabulary.json",
        "model.SRC",
        "phrasing.delta",
        "news.delta",
        "magazine.delta",
        "prose.delta",
        "poetry.delta",
        "academic.delta",
    ]:
        shutil.copyfile(src / "reader" / f, reader / f)
    (dest / "specialist").mkdir(exist_ok=True)
    for f in ["weights.pt", "forms.json"]:
        shutil.copyfile(src / "specialist" / f, dest / "specialist" / f)
    base = (reader / "model.bin").read_bytes()
    if (
        sha256(apply_update(base, (reader / "phrasing.delta").read_bytes())).hexdigest()
        != BASE
    ):
        raise ValueError("Incorrect parent model")
    delta = (OUT / f"{step}.delta").read_bytes()
    if (
        sha256(apply_update(base, delta)).hexdigest()
        != (OUT / str(step) / "ready").read_text()
    ):
        raise ValueError("Administrative weights mismatch")
    (reader / "administrative.delta").write_bytes(delta)
    return dest


def audit(pool, name):
    seen = blocked() | {prompt_hash(x) for x, y in pool}
    for args in ((800,), (180, True), (112, True, True)):
        seen.update(prompt_hash(x) for k, x, y in pairs(*args))
    indices = sorted(OUT.glob("round*-index.json"))
    if name == "check":
        indices = [i for i in indices if int(i.stem.split("-")[0][5:]) <= 4]
    if not indices:
        raise ValueError("Missing training index")
    for index in indices:
        seen.update(h for k, h in json.loads(index.read_bytes()))
    for doc in documents(name):
        for prefix, en, ref, lang in doc:
            if lang:
                if prompt_hash(en) in seen:
                    raise ValueError("Prompt overlap: " + en)
                seen.add(prompt_hash(en))


def save(name, value):
    (OUT / (name + ".json")).write_text(
        json.dumps(value, ensure_ascii=False, indent=2), encoding="utf8"
    )


def first_choices(reader, sources):
    # No review, rescoring, glossary, lookup, or general-model fallback.
    for result in reader.hypotheses(sources, reader.engine):
        top = result.hypotheses[0]
        yield clean_output(top[:-1]) if top and top[-1] == "</s>" else ""


def evaluate(folder, trainer, step, name):
    if name == "fresh" or step <= 912:
        audit(trainer.pool, name)
    src = document(1, name)
    target = document(2, name)
    prefix = "fresh-" if name == "fresh" else ""
    lines = [
        (n, p, x, y, lang)
        for n, doc in enumerate(documents(name), 1)
        for p, x, y, lang in doc
    ]
    prompts = [x for n, p, x, y, lang in lines if lang]
    refs = [y for n, p, x, y, lang in lines if lang]
    general = Document(folder, trainer)
    base = "".join(t for _, t, _, _ in general.stream("\n".join(prompts))).splitlines()
    baseline = iter(base)
    del general
    admin = Document(folder, trainer, "administrative")
    parts = list(admin.stream(src))
    if "".join(s for s, *_ in parts) != src:
        raise ValueError("Source layout changed")
    result = "".join(t for s, t, m, w in parts)
    records = [r for r in parts if r[0].strip()]
    outputs = []
    items = []
    for (n, p, x, y, lang), (orig, t, m, w) in zip(lines, records, strict=True):
        if orig != p + x or not t.startswith(p):
            raise ValueError("Item number changed: " + orig)
        if lang:
            outputs.append(t[len(p) :])
        items.append(
            {
                "doc": n,
                "en": orig,
                "ref": p + y,
                "general": p + next(baseline) if lang else None,
                "admin": t,
                "method": m,
                "warning": w,
            }
        )
    controls = [i for i in items if i["general"] is None]
    if [not l.strip() for l in src.splitlines()] != [
        not l.strip() for l in result.splitlines()
    ]:
        raise ValueError("Line count or paragraph spacing changed")
    scores = {
        "general": stats(base, refs),
        "admin": stats(outputs, refs),
        "layout": {
            "count": len(controls),
            "exact": sum(i["admin"] == i["ref"] for i in controls),
        },
        "warnings": sum(bool(i["warning"]) for i in items),
    }
    print(scores, Counter(i["method"] for i in items), flush=True)
    save(
        prefix + "comparison",
        {
            "step": step,
            "items": items,
            "scores": scores,
            "source": src,
            "reference": target,
            "output": result,
        },
    )
    for key, text in [("source", src), ("reference", target), ("output", result)]:
        (OUT / (prefix + key + ".txt")).write_text(text, encoding="utf8")
    if name == "check":
        en, y = zip(
            *(
                pair
                for split in ["lessons", "revision", "office"]
                for pair in rows(split)
            )
        )
        drafts = "".join(t for s, t, m, w in admin.stream("\n".join(en))).splitlines()
        practice = stats(drafts, y)
        print("Reader practice", practice, flush=True)
        save(
            "practice",
            {"scores": practice, "items": list(zip(en, y, drafts, strict=True))},
        )
    if name == "check" and step >= 1392:
        extra, refs_extra = zip(*rows("letters"))
        drafts_extra = "".join(
            t for s, t, m, w in admin.stream("\n".join(extra))
        ).splitlines()
        save(
            "letters",
            {
                "scores": stats(drafts_extra, refs_extra),
                "items": list(zip(extra, refs_extra, drafts_extra, strict=True)),
            },
        )
    del admin
    with checkpoint(step) as (directory, _):
        reader = Reader(directory)
        raw = [t for t, w in reader.translate(prompts)]
        save(prefix + "generic", {"scores": stats(raw, refs), "drafts": raw})
        neural = {}
        groups = [("documents", prompts, refs)]
        if name == "check":
            groups.append(("practice", en, y))
        for key, sources, targets in groups:
            top = list(first_choices(reader, sources))
            neural[key] = {"scores": stats(top, targets), "drafts": top}
            print("First choice", key, neural[key]["scores"], flush=True)
        if name == "check" and step >= 1392:
            letters = list(first_choices(reader, extra))
            neural["letters"] = {
                "scores": stats(letters, refs_extra),
                "drafts": letters,
            }
        save(prefix + "neural", neural)
        del reader


def compare_letters(steps):
    """Compare the last training checkpoints on the three notification exercises."""
    en, y = zip(*rows("letters"))
    scores = {}
    for step in steps:
        with checkpoint(step) as (directory, _):
            reader = Reader(directory)
            top = list(first_choices(reader, en))
            scores[str(step)] = {"scores": stats(top, y), "drafts": top}
            print(
                "Written notifications", step, scores[str(step)]["scores"], flush=True
            )
            del reader
    save("notification-scores", scores)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, default=Path(".work"))
    ap.add_argument("--step", type=int, default=1824)
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--letters", type=int, nargs="+", metavar="STEP")
    args = ap.parse_args()
    if args.letters:
        compare_letters(args.letters)
        raise SystemExit(0)
    with TemporaryDirectory() as home:
        t = Personal(Path(".work/round4"), Path(".work/bpcc"), Path(home))
        try:
            evaluate(
                prepare(args.source, args.step),
                t,
                args.step,
                "fresh" if args.fresh else "check",
            )
            if not args.fresh and args.step in (912, 1152, 1296, 1392, 1584, 1728):
                for key in ("comparison", "neural", "generic", "practice"):
                    shutil.copyfile(
                        OUT / f"{key}.json", OUT / f"{args.step}-{key}.json"
                    )
            if args.step in (1392, 1584, 1728):
                for key in (
                    ["fresh-comparison", "fresh-generic", "fresh-neural"]
                    if args.fresh
                    else ["letters"]
                ):
                    shutil.copyfile(
                        OUT / f"{key}.json", OUT / f"{args.step}-{key}.json"
                    )
        finally:
            t.db.close()
