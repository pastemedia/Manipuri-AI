"""CPU adaptation for Mayek's pinned 18+18 layer int8 IndicTrans2 Rotary build."""

import hashlib
import json
import shutil
import struct

import numpy as np
import torch
from torch.nn import functional as F

PARENT = "0c2eed6bd461e4cccd0a51da137d75b9831c8c1215196908306e951fcb5d8732"


def variables(path, expected):
    with path.open("rb") as fd:
        if hashlib.file_digest(fd, "sha256").hexdigest() != expected:
            raise ValueError("Unexpected base reader")
        fd.seek(26)

        def read(fmt):
            return struct.unpack("<" + fmt, fd.read(struct.calcsize("<" + fmt)))[0]

        for _ in range(read("I")):
            name = fd.read(read("H"))[:-1].decode()
            shape = [read("I") for _ in range(read("B"))]
            dtype = read("B")
            size = read("I")
            offset = fd.tell()
            data = fd.read(size)
            if shape:
                yield (
                    name,
                    offset,
                    torch.from_numpy(
                        np.frombuffer(data, ["<f4", "i1", "<i2", "<i4"][dtype])
                        .reshape(shape)
                        .copy()
                    ),
                )


def vocab(path):
    return {s: i for i, s in enumerate(json.loads(path.read_bytes()))}


class Rotary:
    def __init__(self, folder, expected=PARENT):
        self.folder = folder
        self.src = vocab(folder / "source_vocabulary.json")
        self.tgt = vocab(folder / "target_vocabulary.json")
        self.w = {}
        self.loc = {}
        for key, offset, val in variables(folder / "model.bin", expected):
            self.loc[key] = offset, val.numel() * val.element_size()
            if key.endswith("_scale"):
                self.w[key[:-6]] = self.w[key[:-6]].float() / val[:, None]
            else:
                self.w[key] = val
        angles = torch.outer(
            torch.arange(512), 50000.0 ** (-torch.arange(0, 32, 2) / 32.0)
        )
        self.cos = angles.cos()
        self.sin = angles.sin()

    def ids(self, source, targets):
        xs = [torch.tensor([self.src.get(s, 3) for s in row] + [2]) for row in source]
        ys = [
            torch.tensor([2] + [self.tgt.get(s, 3) for s in row] + [2])
            for row in targets
        ]

        def pad(t):
            return torch.nn.utils.rnn.pad_sequence(t, batch_first=True, padding_value=1)

        return pad(xs), pad(ys)

    def rotate(self, x):
        t = x.size(2)
        cs, sn = self.cos[:t], self.sin[:t]
        a, b = x[..., :32:2], x[..., 1:32:2]
        return torch.cat(
            [
                torch.stack([a * cs - b * sn, b * cs + a * sn], -1).flatten(-2),
                x[..., 32:],
            ],
            dim=-1,
        )

    def norm(self, x, name):
        return F.layer_norm(x, (512,), self.w[name + "/gamma"], self.w[name + "/beta"])

    def linear(self, x, name):
        return F.linear(x, self.w[name + "/weight"], self.w[name + "/bias"])

    def embed(self, ids, side):
        emb = side + (
            "/embeddings_0/weight" if side == "encoder" else "/embeddings/weight"
        )
        return self.norm(
            F.embedding(ids, self.w[emb]) * 512**0.5, side + "/layernorm_embedding"
        )

    def layer(self, x, mask, name, memory=None):
        def heads(t):
            return t.unflatten(-1, (8, 64)).transpose(1, 2)

        def merge(t):
            return t.transpose(1, 2).flatten(2)

        att = name + "/self_attention"
        q, k, v = map(
            heads,
            self.linear(self.norm(x, att + "/layer_norm"), att + "/linear_0").chunk(
                3, -1
            ),
        )
        out = F.scaled_dot_product_attention(
            self.rotate(q),
            self.rotate(k),
            v,
            attn_mask=mask if memory is None else None,
            is_causal=memory is not None,
        )
        x = x + self.linear(merge(out), att + "/linear_1")
        if memory is not None:
            att = name + "/attention"
            q = heads(self.linear(self.norm(x, att + "/layer_norm"), att + "/linear_0"))
            k, v = map(heads, self.linear(memory, att + "/linear_1").chunk(2, -1))
            out = F.scaled_dot_product_attention(q, k, v, attn_mask=mask)
            x = x + self.linear(merge(out), att + "/linear_2")
        f = name + "/ffn"
        z = F.gelu(self.linear(self.norm(x, f + "/layer_norm"), f + "/linear_0"))
        return x + self.linear(z, f + "/linear_1")

    @torch.no_grad()
    def frozen(self, src, y, cut):
        mask = src[:, None, None, :].ne(1)
        memory = self.embed(src, "encoder")
        for i in range(18):
            memory = self.layer(memory, mask, f"encoder/layer_{i}")
        memory = self.norm(memory, "encoder/layer_norm")
        h = self.embed(y[:, :-1], "decoder")
        for i in range(cut):
            h = self.layer(h, mask, f"decoder/layer_{i}", memory)
        return memory, mask, h, y[:, 1:]

    def logits(self, cache, cut):
        memory, mask, h, _ = cache
        for i in range(cut, 18):
            h = self.layer(h, mask, f"decoder/layer_{i}", memory)
        return F.linear(
            self.norm(h, "decoder/layer_norm"), self.w["decoder/embeddings/weight"]
        )

    def save(self, dest, params):
        dest.mkdir(exist_ok=True, parents=True)
        for name in [
            "config.json",
            "source_vocabulary.json",
            "target_vocabulary.json",
            "model.SRC",
            "model.bin",
        ]:
            shutil.copyfile(self.folder / name, dest / name)

        def put(key, value):
            offset, length = self.loc[key]
            data = value.detach().contiguous().numpy().tobytes()
            assert len(data) == length and torch.isfinite(value).all()
            fd.seek(offset)
            fd.write(data)

        with (dest / "model.bin").open("r+b") as fd:
            for n, w in params.items():
                if n + "_scale" in self.loc:
                    scale = 127 / w.detach().abs().amax(1).clamp_min(1e-9)
                    put(n + "_scale", scale)
                    put(
                        n,
                        (w.detach() * scale[:, None])
                        .round()
                        .clamp(-127, 127)
                        .to(torch.int8),
                    )
                else:
                    put(n, w)
