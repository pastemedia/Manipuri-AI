"""Compare raw checkpoints on lessons and development lines before and after teaching."""

import argparse
import json

from genre_data import OUT, STYLES, lines
from quality_eval import ROOT, measure
from reader import Reader, document_review


def assess(style, step):
    folder = (OUT / style / str(step)) if step else ROOT / "F88"
    model = Reader(folder)
    results = {}
    for split in ["dev", "train"]:
        data = lines(style, split)
        out = list(model.translate([x for x, y in data]))
        refs = [y for x, y in data]
        issues = [
            document_review(x, t, w) for (x, y), (t, w) in zip(data, out, strict=True)
        ]
        results[split] = {
            "chrf": measure([t for t, w in out], refs),
            "issues": sum(map(bool, issues)),
            "translations": [
                [t, reason] for (t, w), reason in zip(out, issues, strict=True)
            ],
        }
    print(
        style,
        step,
        [(x, results[x]["chrf"], results[x]["issues"]) for x in results],
        flush=True,
    )
    (OUT / style / f"scores-{step}.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("style", choices=STYLES)
    ap.add_argument("steps", type=int, nargs="+")
    args = ap.parse_args()
    for step in args.steps:
        assess(args.style, step)
