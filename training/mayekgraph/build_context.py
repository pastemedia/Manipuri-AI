"""Compile the offline, English-only context pack. No downloads or Mayek training."""

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from .context_pack import FILES, NOTICES, PACK_VERSION, ContextPack, features

# Pin the versions for which the WordNet offsets and PropBank roles were checked.
SOURCES = {
    "dict/index.verb": "c7c79b558d787f1e31c6f8b3eeadb8fcbb26a64545ecc1241e21d9b61f95ee8e",
    "dict/index.noun": "a490d99d93d017bf4822fe2f0ffa51fd73911ce271dc7535fade21f8814b5a04",
    "magpie.jsonl": "9b85f321d5afae9361b4c0aaa1f9ef61cbb7257a10712f1f9c839ab91ae5a4c8",
    "give.xml": "8d95f4b14adedd9cb1356ebc981a0d70df2acc80fe1ee28f6b1ee2e1bf00a5b9",
    "send.xml": "8d70eeb3e9df6178cdc299e41e558070c8aa03f76c8705e8714bcd9b257a10a7",
    "lend.xml": "e7b290e0b30551df1affdd52094a822f50869f683cf5f4e5ace5d886de80089a",
    "pay.xml": "d0b36c0b651e411c4a8e1c59683fbf2d29921264d4ebce19dac0b29cda13f484",
    "show.xml": "100d38d0881798e7174a57bd06702a85e97beace17284d859b98f90ef9627aa6",
    "offer.xml": "f958a4b20fb502152b85ebd6b496a1a69b7a3c2aa92eddd9c7b3595e24462ac6",
}
ATTRIBUTION = """English resources for MayekGraph context preview

wordnet.json derives verb offsets and two noun entries from Princeton
WordNet 3.0. Copyright 2006 Princeton University. All rights reserved.
See WordNet-LICENSE.txt for the complete notice and disclaimer.
https://wordnetcode.princeton.edu/3.0/WNdb-3.0.tar.gz

magpie.json contains aggregate counts and context model weights from the
filtered, type-based MAGPIE corpus by Hessel Haagsma, Johan Bos and
Malvina Nissim (2020). No source passages are included.
https://github.com/hslh/magpie-corpus
CC BY 4.0 https://creativecommons.org/licenses/by/4.0/

propbank.json is a separate adaptation of the PropBank Project's English
frame files. The six .01 role inventories were abridged and the recipient
index marked. This data file is distributed under CC BY-SA 4.0.
https://github.com/propbank/propbank-frames/tree/main/frames
https://creativecommons.org/licenses/by-sa/4.0/
See PropBank-LICENSE.txt. No examples or treebank sentences are included.
"""


def index(path):
    for line in path.read_text("utf-8").splitlines():
        if not line or line.startswith(" "):
            continue
        lemma, pos, count, *fields = line.split()
        yield lemma.replace("_", " "), [pos + i for i in fields[-int(count) :]]


def roles(path):
    from defusedxml import ElementTree

    frame = path.stem + ".01"
    element = ElementTree.parse(path).find(f".//roleset[@id='{frame}']")
    if element is None:
        raise ValueError(f"Missing {frame}")
    labels = {
        r.attrib["n"]: r.attrib["descr"]
        for r in element.findall("roles/role")
        if r.attrib["n"].isdigit()
    }
    return {"roles": labels, "recipient": "3" if frame == "offer.01" else "2"}


def score(samples, threshold):
    total = Counter()
    correct = Counter()
    for x, label in samples:
        total[label] += 1
        if (x >= threshold) == (label == "i"):
            correct[label] += 1
    return {
        "balanced_accuracy": sum(correct[k] / total[k] for k in "il") / 2,
        "accuracy": sum(correct.values()) / sum(total.values()),
        "correct": dict(correct),
        "counts": dict(total),
    }


def learn(rows):
    # Type-disjoint splits still share BNC documents. Keep later evaluation
    # documents out of training, including when the idioms are different.
    groups = {}
    blocked = set()
    for split in ("test", "development", "training"):
        data = [
            r for r in rows if r["split"] == split and r["document_id"] not in blocked
        ]
        blocked.update(r["document_id"] for r in data)
        groups[split] = data

    def extract(r):
        a = min(i for i, j in r["offsets"])
        b = max(j for i, j in r["offsets"])
        return features(r["context"][2], a, b)

    stats = {"i": Counter(), "l": Counter()}
    counts = defaultdict(Counter)
    for r in groups["training"]:
        stats[r["label"]].update(extract(r))
        counts[r["idiom"]][r["label"]] += 1
    # Only canonical expression types, never the intervening words of an example.
    phrases = {
        s: [c["i"], c["l"]]
        for s, c in counts.items()
        if re.fullmatch("[a-z]+(?: [a-z]+){1,5}", s)
        and (len(s.split()) >= 3 or min(c.values()) >= 1)
    }
    vocab = {w for w, n in (stats["i"] + stats["l"]).items() if n >= 3}

    def fit(freq):
        denom = sum(freq[w] + 1 for w in vocab)
        return {w: math.log((freq[w] + 1) / denom) for w in vocab}

    idiom, literal = fit(stats["i"]), fit(stats["l"])
    weights = {w: round(idiom[w] - literal[w], 6) for w in vocab}

    def predict(split):
        return [
            (math.fsum(weights.get(w, 0) for w in extract(r)), r["label"])
            for r in groups[split]
        ]

    dev = predict("development")
    threshold = max(
        [x / 4 for x in range(-80, 81)],
        key=lambda t: score(dev, t)["balanced_accuracy"],
    )
    result = {"phrases": phrases, "threshold": threshold, "weights": weights}
    report = {
        "split_sizes": {k: len(v) for k, v in groups.items()},
        "test": score(predict("test"), threshold),
        "threshold": threshold,
    }
    return result, report


def build(source, destination):
    for filename, expected in SOURCES.items():
        if sha256((source / filename).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Expected the pinned version of {filename}")
    wn = dict(index(source / "dict/index.verb"))
    wn.update(
        {
            k: v
            for k, v in index(source / "dict/index.noun")
            if k in ("green light", "hot water")
        }
    )
    pb = {k[:-4] + ".01": roles(source / k) for k in SOURCES if k.endswith(".xml")}
    with (source / "magpie.jsonl").open(encoding="utf8") as f:
        mag, report = learn([json.loads(line) for line in f])

    def encode(payload):
        return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()

    files = {k: encode(d) for k, d in zip(FILES, (wn, mag, pb), strict=True)}
    for k, marker in zip(
        NOTICES[:2],
        ("WordNet 3.0 Copyright 2006", "Attribution-ShareAlike 4.0 International"),
        strict=True,
    ):
        text = (source / k).read_text(encoding="utf8")
        if marker not in text or len(text) < 1000:
            raise ValueError(f"Missing license in {k}")
        files[k] = text.encode()
    files["ATTRIBUTION.txt"] = ATTRIBUTION.encode()
    manifest = {
        "version": PACK_VERSION,
        "sources": SOURCES,
        "sha256": {n: sha256(b).hexdigest() for n, b in files.items()},
    }
    destination.mkdir(exist_ok=False)
    for n, b in files.items():
        (destination / n).write_bytes(b)
    (destination / "manifest.json").write_bytes(encode(manifest))
    ContextPack.load(destination)
    return dict(
        report,
        headwords=len(wn),
        frames=len(pb),
        phrases=len(mag["phrases"]),
        features=len(mag["weights"]),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    print(json.dumps(build(args.source, args.output), indent=2))
