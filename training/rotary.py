"""GPU/CPU adaptation for Mayek's pinned 18+18 layer int8 IndicTrans2 Rotary build."""

from contextlib import nullcontext
import hashlib
import json
import shutil
import struct

import numpy as np
import torch
from torch.nn import functional as F

PARENT = "0c2eed6bd461e4cccd0a51da137d75b9831c8c1215196908306e951fcb5d8732"


def resolve_device(device="auto"):
    if device is None or str(device).lower() == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dev = torch.device(device)
    if dev.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but no GPU is available in PyTorch.")
    return dev


def preferred_amp_dtype(device):
    dev = torch.device(device)
    if dev.type != "cuda":
        return None
    if torch.cuda.is_bf16_supported():
        return torch.bfloat16
    return torch.float16


def variables(path, expected=None):
    with path.open("rb") as fd:
        if expected is not None and hashlib.file_digest(fd, "sha256").hexdigest() != expected:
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


def wise_ft_blend(base_path, tuned_path, dest_path, alpha=0.65):
    """Weight-space ensemble (WiSE-FT) between two int8 CTranslate2 model.bin files.

    Computes `(1 - alpha) * W_base + alpha * W_tuned` in float32 for every tensor whose
    bytes differ between base and tuned, then re-quantizes int8 matrices per-row while
    leaving unchanged tensors bit-identical.
    """
    if not 0.0 <= alpha <= 1.0:
        raise ValueError("alpha must be in [0.0, 1.0]")
    base_bytes = base_path.read_bytes()
    tuned_bytes = tuned_path.read_bytes()
    if len(base_bytes) != len(tuned_bytes):
        raise ValueError("Incompatible model.bin lengths for WiSE-FT blend")
    if alpha == 0.0:
        dest_path.write_bytes(base_bytes)
        return 0
    if alpha == 1.0:
        dest_path.write_bytes(tuned_bytes)
        return -1

    base_vars = {k: (off, val) for k, off, val in variables(base_path, expected=None)}
    tuned_vars = {k: (off, val) for k, off, val in variables(tuned_path, expected=None)}

    out = bytearray(base_bytes)
    blended = 0
    for key, (off, base_val) in base_vars.items():
        if key.endswith("_scale"):
            continue
        _, tuned_val = tuned_vars[key]
        scale_key = key + "_scale"
        if scale_key in base_vars:
            s_off, b_scale = base_vars[scale_key]
            _, t_scale = tuned_vars[scale_key]
            if torch.equal(base_val, tuned_val) and torch.equal(b_scale, t_scale):
                continue
            w_base = base_val.float() / b_scale[:, None]
            w_tuned = tuned_val.float() / t_scale[:, None]
            w_mix = (1.0 - alpha) * w_base + alpha * w_tuned
            new_scale = 127.0 / w_mix.abs().amax(1).clamp_min(1e-9)
            new_q = (w_mix * new_scale[:, None]).round().clamp(-127, 127).to(torch.int8)
            sb = new_scale.contiguous().numpy().tobytes()
            qb = new_q.contiguous().numpy().tobytes()
            out[s_off : s_off + len(sb)] = sb
            out[off : off + len(qb)] = qb
            blended += 1
        else:
            if torch.equal(base_val, tuned_val):
                continue
            w_mix = ((1.0 - alpha) * base_val.float() + alpha * tuned_val.float()).to(base_val.dtype)
            wb = w_mix.contiguous().numpy().tobytes()
            out[off : off + len(wb)] = wb
            blended += 1
    dest_path.write_bytes(bytes(out))
    return blended


class Rotary:
    def __init__(self, folder, expected=PARENT, device="auto"):
        self.folder = folder
        self.device = resolve_device(device)
        if self.device.type == "cuda":
            torch.backends.cuda.matmul.allow_tf32 = True
            torch.backends.cudnn.allow_tf32 = True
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
        for key in list(self.w):
            self.w[key] = self.w[key].to(self.device)
        angles = torch.outer(
            torch.arange(512, dtype=torch.float32),
            50000.0 ** (-torch.arange(0, 32, 2, dtype=torch.float32) / 32.0),
        )
        self.cos = angles.cos().to(self.device)
        self.sin = angles.sin().to(self.device)

    def to(self, device):
        self.device = resolve_device(device)
        for key in list(self.w):
            self.w[key] = self.w[key].to(self.device)
        self.cos = self.cos.to(self.device)
        self.sin = self.sin.to(self.device)
        return self

    def amp_context(self, enabled=True):
        if enabled and self.device.type == "cuda":
            dtype = preferred_amp_dtype(self.device)
            if dtype is not None:
                return torch.amp.autocast(device_type="cuda", dtype=dtype)
        return nullcontext()

    def trainable_params(self, cut=15, include_final_ln=False):
        prefixes = tuple(f"decoder/layer_{i}/" for i in range(cut, 18))
        params = {}
        for k, w in self.w.items():
            if k.startswith(prefixes) or (
                include_final_ln and k.startswith("decoder/layer_norm/")
            ):
                params[k] = w.requires_grad_()
        return params

    def ids(self, source, targets):
        xs = [
            torch.tensor([self.src.get(s, 3) for s in row] + [2], device=self.device)
            for row in source
        ]
        ys = [
            torch.tensor([2] + [self.tgt.get(s, 3) for s in row] + [2], device=self.device)
            for row in targets
        ]

        def pad(t):
            return torch.nn.utils.rnn.pad_sequence(t, batch_first=True, padding_value=1)

        return pad(xs), pad(ys)

    def rotate(self, x):
        t = x.size(2)
        cs = self.cos[:t].to(dtype=x.dtype)
        sn = self.sin[:t].to(dtype=x.dtype)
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
        if src.device != self.device:
            src = src.to(self.device)
        if y.device != self.device:
            y = y.to(self.device)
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
            cpu_val = value.detach().cpu().contiguous()
            data = cpu_val.numpy().tobytes()
            assert len(data) == length and torch.isfinite(cpu_val).all()
            fd.seek(offset)
            fd.write(data)

        with (dest / "model.bin").open("r+b") as fd:
            for n, w in params.items():
                w_fp32 = w.detach().float()
                if n + "_scale" in self.loc:
                    scale = 127.0 / w_fp32.abs().amax(1).clamp_min(1e-9)
                    put(n + "_scale", scale)
                    put(
                        n,
                        (w_fp32 * scale[:, None])
                        .round()
                        .clamp(-127, 127)
                        .to(torch.int8),
                    )
                else:
                    put(n, w_fp32)
