"""Specialize a pinned MIT-licensed IndicTrans2 Rotary CT2 checkpoint for Mayek output.
Source: https://huggingface.co/adalat-ai/ct2-rotary-indictrans2-en-indic-dist-200M
Revision ee04de9a86e42920ac310a0fe5a1505c85671b68, en-indic-200m-ct2/ctranslate2_model
"""

import hashlib
import json
import re
import struct
import sys
from pathlib import Path

import numpy as np

HASHES = {
    "model.bin": "2b4b4c195008f27e97f39be503f470b583c22fd670e67a9a886431df61348eba",
    "source_vocabulary.json": "66919522447d51be41250cc780c656e2ef495c403f96a7e4294dc36472524b8d",
    "target_vocabulary.json": "7f28e3f24fcd0a203eb307e8c56ac0b99350a6a1562c25b6e8ffd97d6016878c",
    "config.json": "10874b31f398169314575b99a04560b6d8944fba1c7a0d96eb89f7676bf08979",
    "vocab/model.SRC": "3cedc5cbcc740369b76201942a0f096fec7287fee039b55bdb956f301235b914",
}


def pack(source, target):
    target.mkdir(parents=True, exist_ok=True)
    for name, digest in HASHES.items():
        with (source / name).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError(name)
        if name not in ("target_vocabulary.json", "model.bin"):
            (target / Path(name).name).write_bytes((source / name).read_bytes())
    vocab = json.loads((source / "target_vocabulary.json").read_bytes())
    ids = [
        i
        for i, v in enumerate(vocab)
        if i < 4
        or re.fullmatch(r"[ꯀ-꯭꯰-꯹▁ -~’‘”“–—…₹।]+", v)
        and (not re.search("[A-Za-z]", v) or len(v.strip("▁")) <= 1)
    ]
    (target / "target_vocabulary.json").write_text(
        json.dumps([vocab[i] for i in ids]), encoding="ascii"
    )
    with (
        (source / "model.bin").open("rb") as src,
        (target / "model.bin").open("wb") as dest,
    ):

        def num(fmt):
            return struct.unpack("<" + fmt, src.read(struct.calcsize("<" + fmt)))[0]

        def string():
            return src.read(num("H"))[:-1].decode()

        def write(name, shape, dtype, data):
            key = name.encode() + b"\0"
            dest.write(struct.pack("<H", len(key)) + key)
            dest.write(
                struct.pack(
                    "<B" + "I" * len(shape) + "BI", len(shape), *shape, dtype, len(data)
                )
            )
            dest.write(data)

        dest.write(src.read(26))
        count = num("I")
        dest.write(b"\0" * 4)
        added = 0
        for _ in range(count):
            name = string()
            shape = [num("I") for _ in range(num("B"))]
            dtype = num("B")
            data = src.read(num("I"))
            if name.endswith("/weight") and len(shape) == 2 and dtype == 0:
                w = np.frombuffer(data, dtype="<f4").reshape(shape)
                if name == "decoder/embeddings/weight":
                    w = w[ids]
                scale = 127 / np.maximum(np.max(np.abs(w), axis=1), 1e-10)
                write(
                    name, w.shape, 1, np.rint(w * scale[:, None]).astype("i1").tobytes()
                )
                write(name + "_scale", scale.shape, 0, scale.tobytes())
                added += 1
            else:
                write(name, shape, dtype, data)
        dest.write(src.read())
        dest.seek(26)
        dest.write(struct.pack("<I", count + added))
    print(len(ids), "target tokens", (target / "model.bin").stat().st_size, "bytes")


if __name__ == "__main__":
    pack(Path(sys.argv[1]), Path(sys.argv[2]))
