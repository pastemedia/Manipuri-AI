"""Rank candidate readers on development material before opening the final split."""

import json
import sys
from pathlib import Path

from document_train import rows
from quality_eval import ROOT, Reader, dataset, predict_set, summary


def assess(path):
    reader = Reader(path)
    report = {}
    for key in ["market", "reader_dev", "Conv", "Gen"]:
        if key in ("Conv", "Gen"):
            pairs = dataset(key)[:96]
        else:
            pairs = rows(key)
        out = ROOT / f"{path.name}-{key}-dev.json"
        if out.exists():
            results = json.loads(out.read_bytes())
        else:
            results = predict_set(reader, [s for s, r in pairs])
            out.write_text(json.dumps(results, ensure_ascii=False), encoding="utf8")
        report[key] = summary(results, pairs)
        print(path.name, key, report[key], flush=True)
    (ROOT / f"{path.name}-summary.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    for folder in sys.argv[1:]:
        assess(Path(folder))
