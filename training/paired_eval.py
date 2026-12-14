"""Run the paired reader using fixed general translations for exactly the same batches."""

import json
import sys
from hashlib import sha256

from quality_eval import ROOT, Reader, dataset, summary
from rotary import PARENT


def run(candidate, split):
    folder = ROOT / candidate
    assert sha256((folder / "model.bin").read_bytes()).hexdigest() == PARENT
    reader = Reader(folder)
    assert reader.has_update
    for key in ["Gen", "Conv"]:
        pairs = dataset(key)
        pairs = pairs[96:] if split == "blind" else pairs[:96]
        base = json.loads((ROOT / f"reader-{key}-{split}.json").read_bytes())
        assert len(base) == len(pairs)
        results = []
        changes = 0
        for i in range(0, len(pairs), 32):
            src = [x for x, y in pairs[i : i + 32]]
            before = base[i : i + len(src)]
            if all(len(reader.encode(x)) <= 150 for x in src):
                results.extend(reader.refine(src, before))
                changes += len(reader.adapted)
            else:
                for x, one in zip(src, before, strict=True):
                    if len(reader.encode(x)) > 150:
                        results.append(one)
                    else:
                        results.extend(reader.refine([x], [one]))
                        changes += len(reader.adapted)
        (ROOT / f"{candidate}-{key}-{split}.json").write_text(
            json.dumps(results, ensure_ascii=False), encoding="utf8"
        )
        print(key, split, changes, "adapted", summary(results, pairs), flush=True)


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
