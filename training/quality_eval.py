"""Held-out measurement of the reader alone, without lookups or the specialist."""

import hashlib
import json
import random
import re
from pathlib import Path

import sacrebleu
from corpus import DIGITS
from reader import BLOCKED, Reader

ROOT = Path(".work/roundB")
HASHES = {
    "Gen": "79c0e20300266fc0a491531b2886c89181b3839d958e1bdfdffb400de9010efd",
    "Conv": "0440a84cbbe1958b2873ed383ba8fd54a96a60ae6d46256d9c42f36b850c339f",
}


def dataset(domain):
    import pyarrow.parquet as pq

    p = ROOT / (domain + ".parquet")
    assert hashlib.sha256(p.read_bytes()).hexdigest() == HASHES[domain]
    pairs = [
        (x["eng_Latn"], x["mni_Mtei"])
        for x in pq.read_table(p, columns=["eng_Latn", "mni_Mtei"]).to_pylist()
    ]
    random.Random(7831).shuffle(pairs)
    return pairs


def clean(text):
    return re.sub(r"\s+([.,:;?!꯫])", r"\1", " ".join(text.translate(DIGITS).split()))


def measure(h, refs):
    return round(
        sacrebleu.corpus_chrf(
            list(map(clean, h)), [list(map(clean, refs))], word_order=2
        ).score,
        3,
    )


def predict_set(reader, src):
    # Run in fixed order for comparable int8 batch shapes.
    result = []
    for pos in range(0, len(src), 32):
        batch = src[pos : pos + 32]
        if all(len(reader.encode(x)) <= 150 for x in batch):
            result.extend(reader.translate(batch))
        else:
            for x in batch:
                result.append(
                    next(reader.translate([x]))
                    if len(reader.encode(x)) <= 150
                    else ("", "over limit")
                )
    return result


def summary(results, pairs):
    raw = [text for text, _ in results]
    kept = [text if why not in BLOCKED else "" for text, why in results]
    refs = [b for _, b in pairs]
    return {
        "n": len(raw),
        "raw_chrf_pp": measure(raw, refs),
        "guarded_chrf_pp": measure(kept, refs),
        "gaps": kept.count(""),
        "flags": sum(bool(why) for _, why in results),
    }


def evaluate(folder, split):
    reader = Reader(folder)
    report = {}
    for domain in HASHES:
        pairs = dataset(domain)
        pairs = pairs[:96] if split == "dev" else pairs[96:]
        results = predict_set(reader, [a for a, b in pairs])
        report[domain] = summary(results, pairs)
        print(folder, domain, split, report[domain], flush=True)
        (ROOT / f"{folder.name}-{domain}-{split}.json").write_text(
            json.dumps(results, ensure_ascii=False), encoding="utf8"
        )
    return report


if __name__ == "__main__":
    import sys

    for folder in sys.argv[2:]:
        evaluate(Path(folder), sys.argv[1])
