"""Train the document engine on explicit corrections with BPCC replay, on CPU."""

import argparse
import hashlib
import json
import random
import re
import struct
import time
from pathlib import Path

import sentencepiece as sp
import torch
from corpus import DIGITS
from feedback import eligible
from meaning_pairs import corrections, followup, style_exercises
from personal import held_out, prompt_hash
from quality_eval import ROOT, dataset
from reader import Reader
from rotary import Rotary

PARENT = Path(".work/reader")
TGT_SHA = "ac9257c8e76b8b607705b959cc3d075656ea33032f7a974e467b8941df6e98d4"


def blocked():
    # Every IN22 source is excluded, including number and punctuation variants.
    return held_out(Path(".work/bpcc")) | {
        prompt_hash(x) for d in ("Conv", "Gen") for x, _ in dataset(d)
    }


def pairs(limit, continued=False, style=False):
    seen = blocked()
    data = []
    blob = Path(".work/round4/mayek.bin").read_bytes()
    memory = json.loads(blob[8 : 8 + struct.unpack_from("<I", blob, 4)[0]])["memory"]
    pool = list(memory.items())
    random.Random(879).shuffle(pool)
    for group, rows in [("practice", corrections()), ("replay", pool)]:
        start = len(data)
        for x, y in rows:
            if prompt_hash(x) in seen or eligible(x, y) != "correction":
                continue
            if group == "replay":
                if not (
                    4 <= len(x.split()) <= 26
                    and len(y) <= 230
                    and y.endswith(("꯫", "?", ".", "!"))
                ):
                    continue
                x = x[:1].upper() + x[1:]
            seen.add(prompt_hash(x))
            data.append((group, x, y.translate(DIGITS)))
            if group == "replay" and len(data) - start >= limit:
                break
    if continued:
        data = [r for r in data if r[0] == "replay"] + random.Random(1983).sample(
            [r for r in data if r[0] == "practice"], 140
        )
        for x, y in followup():
            if prompt_hash(x) in seen or eligible(x, y) != "correction":
                continue
            seen.add(prompt_hash(x))
            data.append(("practice", x, y))
    if style:
        data = [r for r in data if r[0] == "replay"] + random.Random(443).sample(
            [r for r in data if r[0] == "practice"], 140
        )
        for x, y in style_exercises():
            if prompt_hash(x) in seen or eligible(x, y) != "correction":
                continue
            seen.add(prompt_hash(x))
            data.append(("practice", x, y))
    return data


def encoded(model, sp_path, limit, continued, style):
    assert hashlib.sha256(sp_path.read_bytes()).hexdigest() == TGT_SHA
    spm = sp.SentencePieceProcessor(model_file=str(sp_path))
    r = Reader(PARENT)
    samples = []
    for group, x, y in pairs(limit, continued, style):
        t = spm.encode(re.sub("([꯭꯫.,!?;:()])", r" \1 ", y), out_type=str)
        s = r.encode(x)
        if (
            not all(z in model.tgt for z in t)
            or len(s) > 100
            or len(t) > 110
            or not all(z in model.src for z in s)
        ):
            if group == "practice":
                raise ValueError((x, t))
            continue
        samples.append((group, s, t))
    return samples


def batches(model, samples, cut):
    # Cache frozen activations and the starting distribution for distillation.
    result = []
    samples.sort(key=lambda a: len(a[2]) + 0.3 * len(a[1]))
    for start in range(0, len(samples), 16):
        if start % 160 == 0:
            print("cached", start, time.strftime("%H%M%S"), flush=True)
        data = samples[start : start + 16]
        xs, ys = model.ids([s for g, s, t in data], [t for g, s, t in data])
        cache = model.frozen(xs, ys, cut)
        probs, ix = model.logits(cache, cut).softmax(-1).topk(16)
        for j, (group, s, t) in enumerate(data):
            n = len(t) + 1
            result.append(
                (
                    group,
                    cache[0][j, : len(s) + 1].clone(),
                    cache[2][j, :n].clone(),
                    cache[3][j, :n].clone(),
                    probs[j, :n].clone(),
                    ix[j, :n].clone(),
                )
            )
    return result


def objective(model, batch, cut, kl):
    pad = torch.nn.utils.rnn.pad_sequence
    mem, h, y, prob, ix = [
        pad(col, batch_first=True, padding_value=1 if i == 2 else 0)
        for i, col in enumerate(zip(*(r[1:] for r in batch)))
    ]
    valid = y.ne(1)
    m = (
        torch.arange(mem.size(1))[None, :]
        < torch.tensor([r[1].size(0) for r in batch])[:, None]
    )
    logits = model.logits((mem, m[:, None, None, :], h, y), cut)
    lp = logits.log_softmax(-1)
    loss = -lp.gather(-1, y.unsqueeze(-1)).squeeze(-1)
    top = lp.gather(-1, ix)
    rest = (1 - top.exp().sum(-1)).clamp_min(1e-7)
    ce = -(prob * top).sum(-1) - (1 - prob.sum(-1)).clamp_min(0) * rest.log()
    # ponytail: treat explicit human 'correction'/'workshop' rows as target supervision (kl), not frozen replay (2.0)
    weights = torch.tensor([2.0 if r[0] == "replay" else kl for r in batch])[:, None]
    return (
        (((loss + weights * ce) / (1 + weights)) * valid)
        .sum(1)
        .div(valid.sum(1))
        .mean()
    )


def train(args):
    torch.manual_seed(428)
    torch.set_num_threads(args.threads)
    rng = random.Random(428)
    t0 = time.monotonic()
    model = (
        Rotary(
            ROOT / "E112",
            "38a744574e600ea92c922303004c90f8ac03de6cb64d83af68a8335fbb66571c",
        )
        if args.style
        else Rotary(
            ROOT / "C160",
            "7adff7934023451ce6cdb2ae2a0213b45a06fe9628e1860a9ac93982525a5670",
        )
        if args.continued
        else Rotary(PARENT)
    )
    samples = encoded(model, args.spm, args.replay, args.continued, args.style)
    print("entries", len(samples), sum(x[0] == "practice" for x in samples), flush=True)
    cache = batches(model, samples, args.cut)
    replay = [s for s in cache if s[0] == "replay"]
    practice = [s for s in cache if s[0] == "practice"]
    print("cache seconds", time.monotonic() - t0, flush=True)
    params = {
        k: w.requires_grad_()
        for k, w in model.w.items()
        if k.startswith(tuple(f"decoder/layer_{i}/" for i in range(args.cut, 18)))
    }
    print("parameters", sum(t.numel() for t in params.values()), flush=True)
    opt = torch.optim.AdamW(
        list(params.values()), lr=args.lr, betas=(0.9, 0.98), weight_decay=0.01
    )
    for step in range(1, args.steps + 1):
        batch = rng.sample(practice, 10) + rng.sample(replay, 6)
        opt.zero_grad(set_to_none=True)
        loss = objective(model, batch, args.cut, args.kl)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(
            list(params.values()), 1.0, error_if_nonfinite=True
        )
        opt.step()
        if step in (12, 32, 64, 112, 160, 224, args.steps):
            print(
                step, round(loss.item(), 4), round(time.monotonic() - t0, 1), flush=True
            )
            model.save(ROOT / f"{args.label}{step}", params)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("spm", type=Path)
    ap.add_argument("--cut", type=int, default=15)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--steps", type=int, default=160)
    ap.add_argument("--replay", type=int, default=800)
    ap.add_argument("--kl", type=float, default=0.22)
    ap.add_argument("--lr", type=float, default=4e-5)
    ap.add_argument("--label", default="B")
    ap.add_argument("--continued", action="store_true")
    ap.add_argument("--style", action="store_true")
    args = ap.parse_args()
    if args.style and not args.continued:
        ap.error("--style requires --continued")
    train(args)
