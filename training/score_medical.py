"""Measure the first decoder hypothesis without personal corrections or reader rules."""

import json
import sys
from hashlib import sha256
from pathlib import Path

from medical_data import OUT, groups_to_score
from quality_eval import measure
from reader import Reader, clean_output
from registers import polish


def stats(z, y):
    return {
        "n": len(y),
        "exact": sum(a == b for a, b in zip(z, y, strict=True)),
        "chrf": measure(z, y),
    }


def save(name, d):
    (OUT / (name + ".json")).write_text(
        json.dumps(d, ensure_ascii=False, indent=2), encoding="utf8"
    )


def checkpoint(step):
    folder = OUT / str(step) if step else Path(".work/roundB/F88")
    if (
        step
        and sha256((folder / "model.bin").read_bytes()).hexdigest()
        != (folder / "ready").read_text()
    ):
        raise ValueError("Incorrect checkpoint")
    return folder


def first_choices(r, x):
    zs = []
    for result in r.hypotheses(x, r.engine):
        top = result.hypotheses[0]
        zs.append(clean_output(top[:-1]) if top and top[-1] == "</s>" else "")
    return zs


def score(step):
    r = Reader(checkpoint(step))
    scores = {}
    for k, pool in groups_to_score(step):
        x, y = zip(*pool)
        zs = first_choices(r, x)
        result = stats(zs, y)
        print(step, k, result, flush=True)
        formatted = [
            polish(src, out, "medical") for src, out in zip(x, zs, strict=True)
        ]
        scores[k] = {
            "scores": result,
            "formatted": stats(formatted, y),
            "items": list(zip(x, y, zs, strict=True)),
        }
    save(f"step-{step}", scores)


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        score(int(arg))
