"""Score a bare checkpoint with generic draft selection and no user profile."""

import json
import sys

from admin_data import OUT, rows
from quality_eval import measure
from reader import Reader
from train_admin import checkpoint


def stats(draft, refs):
    return {
        "count": len(refs),
        "exact": sum(a == b for a, b in zip(draft, refs, strict=True)),
        "chrf": measure(draft, refs),
    }


def score(step):
    scores = {}
    with checkpoint(step) as (folder, _):
        reader = Reader(folder)
        for split in ["lessons", "revision", "office"]:
            en, ref = zip(*rows(split))
            draft = [s for s, w in reader.translate(en)]
            result = stats(draft, ref)
            print(step, split, result, flush=True)
            scores[split] = {**result, "drafts": draft}
        del reader
    (OUT / f"scores-{step}.json").write_text(
        json.dumps(scores, ensure_ascii=False, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    for value in sys.argv[1:]:
        score(int(value))
