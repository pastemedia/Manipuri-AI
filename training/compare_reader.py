"""Paired document-level checks and independent reader scores. No training here."""

import json
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from adapt_reader import pairs
from document_train import paragraphs, rows
from personal import Personal, prompt_hash
from quality_eval import ROOT, clean, dataset, measure, summary
from reader import BLOCKED, Document, Reader, document_review
from sacrebleu.metrics import CHRF


def interval(a, b, gold):
    metric = CHRF(word_order=2)
    stats = np.array(
        [
            metric._extract_corpus_statistics(
                list(map(clean, t)), [list(map(clean, gold))]
            )
            for t in [a, b]
        ]
    )
    rng = np.random.default_rng(6748)
    deltas = []
    for _ in range(1000):
        ix = rng.integers(len(gold), size=len(gold))
        left, right = stats[:, ix, :].sum(axis=1)
        deltas.append(metric._compute_f_score(right) - metric._compute_f_score(left))
    return [round(float(s), 3) for s in np.quantile(deltas, [0.025, 0.975])]


def compare(candidate):
    result = {}
    for domain in ["Gen", "Conv"]:
        truth = dataset(domain)[96:]
        refs = [t for x, t in truth]
        a, b = [
            json.loads(
                (ROOT / f"{model}-{domain}-blind.json").read_text(encoding="utf8")
            )
            for model in ("reader", candidate)
        ]
        assert len(a) == len(b) == len(truth)
        actual = [
            (text, document_review(source, text, why))
            for (text, why), (source, ref) in zip(b, truth)
        ]

        def kept(data):
            return [out if why not in BLOCKED else "" for out, why in data]

        result[domain] = {
            "before": summary(a, truth),
            "after_same_checks": summary(b, truth),
            "after": summary(actual, truth),
            "raw_difference_95pct": interval(
                [x for x, y in a], [x for x, y in b], refs
            ),
            "delivered_difference_95pct": interval(kept(a), kept(actual), refs),
            "reasons": dict(Counter(why for text, why in actual if why)),
        }
    print(json.dumps(result, indent=2))
    (ROOT / "in22-result.json").write_text(json.dumps(result, indent=2))


def check(candidate, home):
    work = Path(".work")
    trainer = Personal(work / "round4", work / "bpcc", home)
    old = Document(work, trainer)
    new = Document.__new__(Document)
    new.trainer = trainer
    new.network = old.network
    new.forms = old.forms
    new.reader = Reader(ROOT / candidate)
    blocked = {
        prompt_hash(s)
        for g, s, t in pairs(800) + pairs(180, True) + pairs(112, True, True)
    } | {prompt_hash(s) for s, t in trainer.pool}
    report = {}
    for name in [
        "market",
        "reader_dev",
        "journey",
        "community",
        "letter",
        "visit",
        "museum",
        "style_dev",
        "outreach",
        "article",
    ]:
        data = rows(name)
        if name not in ("market", "article"):
            assert not [s for s, t in data if prompt_hash(s) in blocked], (
                name,
                [s for s, t in data if prompt_hash(s) in blocked],
            )
        text = "\n\n".join(" ".join(s for s, t in p) for p in paragraphs(name))
        ref = [t for s, t in data]
        # The archived scores use the previous document checks on the baseline.
        from unittest.mock import patch

        with (
            patch("reader.document_review", lambda s, t, issue: issue),
            patch("reader.finish_script", lambda text: text),
        ):
            a = list(old.stream(text))
        b = list(new.stream(text))
        assert "".join(r[0] for r in a) == "".join(r[0] for r in b) == text
        (ROOT / (name + ".txt")).write_text(text, encoding="utf8")
        (ROOT / (name + ".mayek.txt")).write_text(
            "".join(r[1] for r in b), encoding="utf8"
        )
        a, b = [[r for r in x if not r[0].isspace()] for x in [a, b]]
        assert [s for s, t in data] == [r[0] for r in a] == [r[0] for r in b]
        scores = [
            measure(["" if r[1].startswith("⟦") else r[1] for r in x], ref)
            for x in [a, b]
        ]
        if name in ("journey", "community", "letter", "visit", "museum"):
            assert all(r[2].startswith("IndicTrans2") for r in b)
        report[name] = {
            "sentences": len(ref),
            "previous": scores[0],
            "current": scores[1],
            "sources": dict(Counter(r[2] for r in b)),
            "flags": sum(bool(r[3]) for r in b),
        }
        print(name, report[name], flush=True)
        details = [
            {
                "en": x,
                "reference": y,
                "before": l[1],
                "draft": r[1],
                "engine": r[2],
                "issue": r[3],
            }
            for (x, y), l, r in zip(data, a, b, strict=True)
        ]
        (ROOT / (name + "-review.json")).write_text(
            json.dumps(details, indent=2, ensure_ascii=False), encoding="utf8"
        )
    trainer.db.close()
    (ROOT / "passage-result.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    if sys.argv[1] == "in22":
        compare(sys.argv[2])
    else:
        with TemporaryDirectory() as home:
            check(sys.argv[2], Path(home))
