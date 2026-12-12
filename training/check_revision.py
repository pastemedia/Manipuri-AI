"""Development diagnostics on the decoder alone. Check the paired reader separately."""

import json
import sys
from pathlib import Path

from document_train import rows
from quality_eval import ROOT, Reader, summary
from reader import document_review


def assess(folder, style):
    reader = Reader(folder)
    report = {}
    names = ["market", "reader_dev", "journey", "community", "letter"]
    for key in names + (["style_dev"] if style else []):
        examples = rows(key)
        raw = list(reader.translate([s for s, t in examples]))
        predictions = [
            (out, document_review(x, out, w))
            for (x, y), (out, w) in zip(examples, raw, strict=True)
        ]
        report[key] = summary(predictions, examples)
        print(
            folder.name,
            key,
            report[key]["raw_chrf_pp"],
            report[key]["flags"],
            flush=True,
        )
        for i, (t, w) in enumerate(predictions):
            if (
                (key == "journey" and i in [1, 6, 8, 11])
                or (key == "community" and i in [5, 7])
                or w
                or key == "style_dev"
            ):
                print(i + 1, t, w, flush=True)
    (ROOT / f"{folder.name}-revision.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    for folder in sys.argv[1:]:
        if folder != "--style":
            assess(Path(folder), "--style" in sys.argv)
