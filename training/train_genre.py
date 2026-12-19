"""Tune one register from the selected 360-step reader. Keep updates separate."""

import argparse
import hashlib
import json
import random
import re
import time
from collections import Counter
from pathlib import Path

import sentencepiece
import torch
from adapt_reader import PARENT, ROOT, TGT_SHA, batches, blocked, objective, pairs
from corpus import DIGITS
from feedback import eligible
from genre_data import OUT, STYLES, drills, lines
from personal import prompt_hash
from reader import Reader
from rotary import Rotary

BASE = "659ae8ebc27ef5634205f5ebf56bf7ae306eba7138724fa1f648e756619e1827"


# Errors remaining in the original, development and workshop lessons at 864.
DIFFICULT = {
    "Children will not have to pay a fee.",
    "I hear your voice in the rain",
    "Where have you gone?",
    "I followed your footprints",
    "Last night the river rose",
    "I held it up.",
}


def corpus(style, revision=False, teach=False, workshop=False, refine=False):
    seen = blocked()
    samples = []
    for typ, items in [
        ("text", lines(style, "train")),
        ("exercise", drills(style)),
        ("replay", [(x, y) for g, x, y in pairs(112) if g == "replay"]),
    ]:
        for x, y in items:
            h = prompt_hash(x)
            if h in seen:
                continue
            err = eligible(x, y)
            if err != "correction":
                raise ValueError((err, x, y))
            seen.add(h)
            samples.append((typ, x, y.translate(DIGITS)))
    if revision:
        from genres import revision as extra

        past = random.Random(921).sample([r for r in samples if r[0] == "exercise"], 55)
        samples = [r for r in samples if r[0] != "exercise"] + past
        for x, y in getattr(extra, style)():
            if prompt_hash(x) in seen:
                continue
            if eligible(x, y) != "correction":
                raise ValueError((x, y))
            seen.add(prompt_hash(x))
            samples.append(("revision", x, y))
    if teach:
        for x, y in lines(style, "dev"):
            if prompt_hash(x) in seen:
                continue
            if eligible(x, y) != "correction":
                raise ValueError((x, y))
            seen.add(prompt_hash(x))
            samples.append(("correction", x, y.translate(DIGITS)))
    if workshop:
        for x, y in lines(style, "workshop"):
            if prompt_hash(x) in seen:
                continue
            if eligible(x, y) != "correction":
                raise ValueError((x, y))
            seen.add(prompt_hash(x))
            samples.append(("workshop", x, y.translate(DIGITS)))
    if refine:
        from genres import refine as more

        for x, y in getattr(more, style)():
            if prompt_hash(x) in seen:
                continue
            if eligible(x, y) != "correction":
                raise ValueError((x, y))
            seen.add(prompt_hash(x))
            samples.append(("refine", x, y))
    return samples


def split_piece(piece, vocab):
    """Use shorter retained pieces for a token removed by vocabulary pruning."""
    if piece in vocab:
        return [piece]
    paths = {0: []}
    for end in range(1, len(piece) + 1):
        options = [
            paths[start] + [piece[start:end]]
            for start in range(end)
            if start in paths and piece[start:end] in vocab
        ]
        if options:
            paths[end] = min(options, key=len)
    return paths.get(len(piece), [piece])


def encode(model, sp_path, style, revision, teach, workshop, refine):
    return encode_pairs(
        model,
        sp_path,
        corpus(style, revision, teach, workshop, refine),
        workshop,
        refine,
    )


def encode_pairs(model, sp_path, samples, workshop=False, refine=False):
    if hashlib.sha256(sp_path.read_bytes()).hexdigest() != TGT_SHA:
        raise ValueError("Target tokenizer does not match the checkpoint")
    sp = sentencepiece.SentencePieceProcessor(model_file=str(sp_path))
    r = Reader(PARENT)
    encoded = []
    index = []
    for kind, x, y in samples:
        # Match the Moses normalization of quotation marks used by the reader.
        y = y.replace("“", '"').replace("”", '"')
        t = sp.encode(re.sub('([꯭꯫.,!?;:()"])', r" \1 ", y), out_type=str)
        if kind != "replay":
            t = [v for z in t for v in split_piece(z, model.tgt)]
        s = r.encode(x)
        if (
            not set(t) <= model.tgt.keys()
            or not set(s) <= model.src.keys()
            or len(s) > 100
            or len(t) > 110
        ):
            if kind != "replay":
                raise ValueError(
                    (x, set(t) - model.tgt.keys(), set(s) - model.src.keys())
                )
            continue
        if refine and kind in ("text", "correction", "workshop"):
            kind = "workshop" if x in DIFFICULT else "correction"
        elif refine and kind == "refine":
            kind = "practice"
        elif refine and kind != "replay":
            continue
        elif workshop and kind == "text":
            kind = "correction"
        encoded.append(
            (kind if kind in ("replay", "correction", "workshop") else "practice", s, t)
        )
        index.append([kind, prompt_hash(x)])
    return encoded, index


def cycle(data, rng):
    if not data:
        raise ValueError("Training pool is empty")
    order = data[:]
    while True:
        rng.shuffle(order)
        yield from order


def train(args):
    t0 = time.monotonic()
    torch.manual_seed(183)
    rng = random.Random(183)
    dest = OUT / args.style
    dest.mkdir(exist_ok=True, parents=True)
    start = 528 if args.workshop else 336 if args.teach else 192 if args.revise else 0
    label = (
        "workshop-"
        if args.workshop
        else "teaching-"
        if args.teach
        else "revision-"
        if args.revise
        else ""
    )
    if args.refine:
        start, label = 864, "refine-"
    folder = dest / str(start) if start else ROOT / "F88"
    expected = (folder / "ready").read_text() if start else BASE
    model = Rotary(folder, expected, device=getattr(args, "device", "auto"))
    if model.device.type == "cpu":
        torch.set_num_threads(1)
    else:
        torch.cuda.manual_seed_all(183)
    data, index = encode(
        model,
        args.spm,
        args.style,
        start >= 192,
        start >= 336,
        start >= 528,
        args.refine,
    )
    print(args.style, "device", model.device, Counter(k for k, h in index), flush=True)
    (dest / (label + "index.json")).write_text(json.dumps(index))
    optimize(model, data, args, dest, label, start, t0, rng)


def optimize(model, data, args, dest, label, start, t0, rng):
    cut = getattr(args, "cut", 15)
    use_amp = bool(getattr(args, "amp", model.device.type == "cuda") and model.device.type == "cuda")
    cache = batches(model, data, cut, use_amp=use_amp)
    cases = [r for r in cache if r[0] == "practice"]
    replay = [r for r in cache if r[0] == "replay"]
    practice = cycle(cases, rng)
    corrections = cycle(
        [("practice", *r[1:]) for r in cache if r[0] == "correction"], rng
    )
    focus = cycle([("practice", *r[1:]) for r in cache if r[0] == "workshop"], rng)
    old = cycle(replay, rng)
    params = model.trainable_params(cut)
    print("parameters", sum(w.numel() for w in params.values()), "device", model.device, "amp", use_amp, flush=True)
    opt = torch.optim.AdamW(
        list(params.values()), lr=args.lr, betas=(0.9, 0.98), weight_decay=0.01
    )
    losses = []
    trace = []
    for step in range(1, args.steps + 1):
        batch = [next(practice) for _ in range(9)] + [next(old) for _ in range(3)]
        if args.refine:
            batch[:5] = [next(corrections) for _ in range(5)]
            if args.style != "magazine":
                batch[5:7] = [next(focus) for _ in range(2)]
        elif args.workshop:
            batch[:4] = [next(focus) for _ in range(4)]
            batch[4:7] = [next(corrections) for _ in range(3)]
        elif args.teach:
            batch[:3] = [next(corrections) for _ in range(3)]
        opt.zero_grad(set_to_none=True)
        with model.amp_context(use_amp):
            loss = objective(model, batch, cut, args.penalty)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(
            list(params.values()), 1.0, error_if_nonfinite=True
        )
        opt.step()
        losses.append(loss.item())
        if step in {48, 96, 144, 192, 240, 288, args.steps}:
            folder = dest / str(step + start)
            model.save(folder, params)
            sha = hashlib.sha256((folder / "model.bin").read_bytes()).hexdigest()
            row = {
                "step": step + start,
                "mean_objective": round(sum(losses) / len(losses), 6),
                "sha256": sha,
            }
            trace.append(row)
            (dest / (label + "trace.json")).write_text(json.dumps(trace, indent=2))
            (folder / "ready").write_text(sha)
            print(row, round(time.monotonic() - t0, 1), flush=True)
            if getattr(args, "compact", False):
                (folder / "model.bin").unlink()
            losses.clear()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("style", choices=STYLES)
    ap.add_argument("spm", type=Path)
    ap.add_argument("--steps", type=int, default=192)
    ap.add_argument("--lr", type=float, default=4e-5)
    ap.add_argument("--penalty", type=float, default=0.13)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--cut", type=int, default=15)
    phase = ap.add_mutually_exclusive_group()
    phase.add_argument("--revise", action="store_true")
    phase.add_argument("--teach", action="store_true")
    phase.add_argument("--workshop", action="store_true")
    phase.add_argument("--refine", action="store_true")
    train(ap.parse_args())
