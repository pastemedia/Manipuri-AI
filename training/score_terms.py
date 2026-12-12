"""Measure recall of trained terms separately from sentence generalization."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory

import torch

from evaluate import metrics, predict
from lexical import load_terms
from train import Translator, Vocabulary, export


def load_checkpoint(folder):
    package = (folder/"mayek.bin").read_bytes()
    size, = struct.unpack_from("<I", package, 4)
    h = json.loads(package[8:8+size])
    if not (folder/"complete").is_file() or package[:4] != b"MTK1":
        raise ValueError("Incomplete checkpoint")
    model = Translator(h["d"], h["enc"], h["dec"], len(h["src"]), len(h["tgt"])).eval()
    model.load_state_dict(torch.load(folder/"float.pt", map_location="cpu", weights_only=True))
    with TemporaryDirectory() as tmp:
        test = Path(tmp)/"check.bin"
        export(model, h, test)
        if test.read_bytes() != package:
            raise ValueError("Package and float weights do not match")
    return h, model, hashlib.sha256(package).hexdigest()


def score(data, previous, candidate, path, pdf):
    torch.set_num_threads(1)
    before, old, parent_hash = load_checkpoint(previous)
    after, new, model_hash = load_checkpoint(candidate)
    if (after.get("parent") != parent_hash or not after.get("local_only")
            or any(before[k] != after[k] for k in ("src", "tgt", "train_sha256", "memory"))):
        raise ValueError("Mismatched parent, training data, vocabulary or lookup table")
    raw = (data/"train.jsonl").read_bytes()
    if hashlib.sha256(raw).hexdigest() != after["train_sha256"]:
        raise ValueError("Training data changed")
    terms, audit = load_terms(data, [json.loads(s) for s in raw.splitlines()], path, pdf)
    stored = [json.loads(line) for line in (candidate/"term-evidence.jsonl").read_bytes().splitlines()]
    if stored != terms or any(after["lexicon"].get(k) != v for k, v in audit.items()):
        raise ValueError("Dictionary evidence changed")
    src, tgt = Vocabulary(after["src"]), after["tgt"]
    results = []
    for term in terms:
        en = term["en"]
        if en in after["memory"]:
            raise ValueError("Term in translation memory")
        results.append(dict(**term, before=predict(old, src, tgt, en, guard=True),
                            after=predict(new, src, tgt, en, guard=True)))
    ref = [r["mni"] for r in results]
    report = dict(parent=parent_hash, model=model_hash, count=len(terms), memory=False,
                  scope="training term recall", pages=len({r["page"] for r in terms}),
                  before=metrics([r["before"] for r in results], ref),
                  after=metrics([r["after"] for r in results], ref))
    (candidate/"term-review.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False)+"\n" for r in results), encoding="utf8")
    (candidate/"term-report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "previous", "candidate", "terms", "pdf"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    score(args.data, args.previous, args.candidate, args.terms, args.pdf)
