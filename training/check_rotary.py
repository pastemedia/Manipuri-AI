"""Smoke test the reconstructed PyTorch forward pass against the pinned int8 parent."""

from pathlib import Path

import torch
from reader import Reader
from rotary import Rotary


def verify():
    torch.set_num_threads(1)
    d = Path(".work/reader")
    parent = Reader(d)
    model = Rotary(d)
    sentences = [
        "I am a student.",
        "She did not take the bus.",
        "Yesterday he went to Imphal with his friends.",
        "Where is my bag?",
    ]
    src = [parent.encode(s) for s in sentences]
    hypotheses = [
        v.hypotheses[0] for v in parent.engine.translate_batch(src, beam_size=1)
    ]
    x, y = model.ids(src, hypotheses)
    logits = model.logits(model.frozen(x, y, 15), 15)
    valid = y[:, 1:] != 1
    equal = (logits.argmax(-1) == y[:, 1:]) & valid
    print(int(equal.sum()), "matching token choices out of", int(valid.sum()))
    if not torch.equal(equal, valid):
        raise ValueError(
            "Investigate forward-pass differences before adapting this checkpoint."
        )


if __name__ == "__main__":
    verify()
