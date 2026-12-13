"""Measure the decoder alone, before the exam layout and notation rules."""

import json
import sys

from academic_data import OUT, references, splits
from quality_eval import ROOT, measure
from reader import Reader


def score(step):
    r = Reader(OUT / str(step) if step else ROOT / "F88")
    result = {}
    for split in splits(step):
        en, ref = zip(*references(split, step))
        predictions = [y for y, w in r.translate(en)]
        result[split] = {
            "chrf": measure(predictions, ref),
            "exact": sum(x == y for x, y in zip(predictions, ref, strict=True)),
            "drafts": predictions,
        }
        print(
            step,
            split,
            result[split]["chrf"],
            result[split]["exact"],
            len(ref),
            flush=True,
        )
    (OUT / f"scores-{step}.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    for step in sys.argv[1:]:
        score(int(step))
