"""Compare the actual document reader with General on the language in a paper."""

import argparse
import json
import shutil
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from academic_data import OUT, document, paper, references, rows, splits
from adapt_reader import blocked, pairs
from personal import Personal, prompt_hash
from quality_eval import ROOT, measure
from reader import Document, Reader
from reader_update import apply_update, make_update
from train_genre import BASE


def release(src, step):
    folder = OUT / "release"
    dest = folder / "reader"
    dest.mkdir(exist_ok=True, parents=True)
    for name in (
        "model.bin",
        "model.SRC",
        "config.json",
        "target_vocabulary.json",
        "source_vocabulary.json",
        "phrasing.delta",
        "news.delta",
        "magazine.delta",
        "poetry.delta",
        "prose.delta",
    ):
        shutil.copyfile(src / "reader" / name, dest / name)
    (folder / "specialist").mkdir(exist_ok=True)
    for name in ("weights.pt", "forms.json"):
        shutil.copyfile(src / "specialist" / name, folder / "specialist" / name)
    base = (dest / "model.bin").read_bytes()
    if (
        sha256(apply_update(base, (dest / "phrasing.delta").read_bytes())).hexdigest()
        != BASE
    ):
        raise ValueError("Expected the 360-step parent")
    tuned = (OUT / str(step) / "model.bin").read_bytes()
    blob = make_update(base, tuned)
    if (
        sha256(tuned).hexdigest() != (OUT / str(step) / "ready").read_text()
        or apply_update(base, blob) != tuned
    ):
        raise ValueError("Checkpoint mismatch")
    (dest / "academic.delta").write_bytes(blob)
    print("SHA-256", sha256(tuned).hexdigest(), flush=True)
    return folder


def audit(pool, step):
    seen = blocked() | {prompt_hash(x) for x, y in pool}
    for args in ((800,), (180, True), (112, True, True)):
        seen.update(prompt_hash(x) for k, x, y in pairs(*args))
    stages = ["", "revision-", "correct-"]
    if step > 816:
        stages.append("contrast-")
    if step > 1008:
        stages.append("extension-")
    if step > 1248:
        stages.append("vocabulary-")
    if step > 1392:
        stages.append("reinforce-")
    for stage in stages:
        seen.update(
            h for k, h in json.loads((OUT / (stage + "index.json")).read_bytes())
        )
    for a, x, y, b, is_text in paper():
        if is_text and prompt_hash(x) in seen:
            raise ValueError("Overlap: " + x)
        if is_text:
            seen.add(prompt_hash(x))
    for x, y in rows("fresh") + rows("unseen"):
        if prompt_hash(x) in seen:
            raise ValueError("Overlap: " + x)
        seen.add(prompt_hash(x))


def stats(h, r):
    return {
        "n": len(r),
        "exact": sum(x == y for x, y in zip(h, r, strict=True)),
        "chrf": measure(h, r),
    }


def check_set(general, current, step, name):
    """Record the independent first reading and subsequent follow-up separately."""
    prompts, refs = zip(*rows(name))
    src = "\n".join(prompts)
    baseline = "".join(t for _, t, _, _ in general.stream(src)).splitlines()
    outputs = [(s, t, m, w) for s, t, m, w in current.stream(src) if s.strip()]
    assert [s for s, *_ in outputs] == list(prompts)
    scores = {
        "general": stats(baseline, refs),
        "academic": stats([t for s, t, m, w in outputs], refs),
    }
    print(name, scores, flush=True)
    items = [
        {"en": s, "ref": r, "academic": t, "general": g, "method": m, "warning": w}
        for (s, t, m, w), r, g in zip(outputs, refs, baseline, strict=True)
    ]
    (OUT / (name + ".json")).write_text(
        json.dumps(
            {"step": step, "scores": scores, "items": items},
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf8",
    )


def compare(folder, trainer, step):
    audit(trainer.pool, step)
    general = Document(folder, trainer)
    current = Document(folder, trainer, "academic")
    src = document()
    delivered = list(current.stream(src))
    if "".join(x for x, *_ in delivered) != src:
        raise ValueError("lost source text")
    output = "".join(y for x, y, m, w in delivered)
    data = [r for r in paper() if r[1]]
    body = [x for a, x, y, b, flag in data if flag]
    refs = [y for a, x, y, b, flag in data if flag]
    # Strip all layout from the baseline input as well.
    baseline = "".join(y for x, y, m, w in general.stream("\n".join(body))).splitlines()
    old = iter(baseline)
    results = []
    hyp = []
    for (left, x, y, right, lang), (en, draft, method, issue) in zip(
        data, [r for r in delivered if r[0].strip()], strict=True
    ):
        if (
            en != left + x + right
            or not draft.startswith(left)
            or not draft.endswith(right)
        ):
            raise ValueError("Changed exam layout: " + en)
        if lang:
            hyp.append(draft[len(left) : len(draft) - len(right)])
        results.append(
            {
                "en": en,
                "ref": left + y + right,
                "general": left + next(old) + right if lang else None,
                "academic": draft,
                "method": method,
                "warning": issue,
            }
        )
    if output.count("\n") != src.count("\n"):
        raise ValueError("Changed lines")
    scores = {"general": stats(baseline, refs), "academic": stats(hyp, refs)}
    controls = [r for r in results if r["general"] is None]
    scores["format"] = {
        "n": len(controls),
        "exact": sum(r["ref"] == r["academic"] for r in controls),
    }
    print(scores, flush=True)
    report = {
        "step": step,
        "scores": scores,
        "items": results,
        "source": src,
        "reference": document(1),
        "output": output,
    }
    (OUT / "paper.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8"
    )
    for key in ("source", "reference", "output"):
        (OUT / (key + ".txt")).write_text(report[key], encoding="utf8")
    lessons = [pair for split in splits(step) for pair in references(split, step)]
    x, y = zip(*lessons)
    learned = "".join(t for s, t, m, w in current.stream("\n".join(x))).splitlines()
    print("Reader practice", stats(learned, y), flush=True)
    (OUT / "practice.json").write_text(
        json.dumps(
            {
                "scores": stats(learned, y),
                "items": list(zip(x, y, learned, strict=True)),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf8",
    )
    if step > 1008:
        check_set(general, current, step, "fresh")
    if step > 1248:
        check_set(general, current, step, "unseen")
    del general, current
    raw = {}
    for name, path in [("parent", ROOT / "F88"), ("academic", OUT / str(step))]:
        reader = Reader(path)
        predicted = [t for t, w in reader.translate(body)]
        raw[name] = {"scores": stats(predicted, refs), "drafts": predicted}
        print(name, "raw", raw[name]["scores"], flush=True)
    (OUT / "raw.json").write_text(
        json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, default=Path(".work/genres/release"))
    ap.add_argument("--step", type=int, default=1536)
    a = ap.parse_args()
    folder = release(a.source, a.step)
    with TemporaryDirectory() as home:
        t = Personal(Path(".work/round4"), Path(".work/bpcc"), Path(home))
        try:
            compare(folder, t, a.step)
        finally:
            t.db.close()
