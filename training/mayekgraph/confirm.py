"""Additional parent vs candidate translation test on disjoint IN22 rows."""

import argparse
import json
from pathlib import Path

from practice import Practice
from quality_eval import dataset

from .bench import evaluate
from .learning import fingerprint
from .store import digest


def confirm(parent, tuned, run):
    tests = {k: dataset(k)[288:320] for k in ("Gen", "Conv")}
    reserved = {fingerprint(x) for k in tests for x, _ in dataset(k)[256:288]}
    train = {h for _, h in json.loads(run.read_text())["train"]}
    if any(
        fingerprint(x) in train | reserved for rows in tests.values() for x, _ in rows
    ):
        raise ValueError("Confirmatory sample overlaps training or screening")
    result = {"test_hash": digest(tests)}
    for label, folder in (("A", parent), ("F", tuned)):
        r = evaluate(Practice("fiction", folder), tests)
        result[label] = {k: v["stats"] for k, v in r.items()}
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("parent", "tuned", "run", "output"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    result = confirm(args.parent, args.tuned, args.run)
    with args.output.open("x") as f:
        json.dump(result, f, indent=2)
