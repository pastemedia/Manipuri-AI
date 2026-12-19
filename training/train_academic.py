"""Specialize the last three decoder layers for school assessment translation."""

import argparse
import json
import random
import time
from collections import Counter
from pathlib import Path

import torch
from academic_data import OUT, contrast, drills, paper, references, rows, splits
from adapt_reader import ROOT, blocked, pairs
from feedback import eligible
from personal import prompt_hash
from rotary import Rotary
from train_genre import BASE, encode_pairs, optimize


def samples(revise):
    seen = blocked()
    pools = [("correction", rows("lessons")), ("practice", drills())]
    if revise:
        pools += [("workshop", rows("revision")), ("workshop", rows("subjects"))]
    pools.append(("replay", [(x, y) for k, x, y in pairs(112) if k == "replay"]))
    for kind, items in pools:
        for x, y in items:
            key = prompt_hash(x)
            if key in seen:
                if kind in ("correction", "workshop"):
                    raise ValueError(f"Duplicate or reserved: {x}")
                continue
            if eligible(x, y) != "correction":
                raise ValueError((x, y, eligible(x, y)))
            seen.add(key)
            yield kind, x, y


def practice_errors():
    """Use errors on the lesson texts only. Hold back the independent paper."""
    prev = json.loads((OUT / "scores-576.json").read_bytes())
    errors = set()
    for split in ("lessons", "subjects", "revision"):
        for (x, y), z in zip(rows(split), prev[split]["drafts"], strict=True):
            if y != z:
                errors.add(prompt_hash(x))
    taught = set()
    for kind, x, y in samples(True):
        if kind == "practice":
            continue
        key = prompt_hash(x)
        taught.add(key)
        if kind == "replay":
            yield kind, x, y
        else:
            yield ("practice" if key in errors else "correction"), x, y
    if not errors:
        for x, y in rows("subjects"):
            yield "practice", x, y
    for x, y in rows("trial"):
        if prompt_hash(x) in taught or eligible(x, y) != "correction":
            raise ValueError(x)
        yield "workshop", x, y


def contrast_samples():
    seen = {prompt_hash(x) for a, x, y, b, lang in paper() if lang}
    for kind, x, y in samples(True):
        seen.add(prompt_hash(x))
        if kind != "practice":
            yield (
                {
                    "correction": "practice",
                    "workshop": "correction",
                    "replay": "replay",
                }[kind],
                x,
                y,
            )
    for x, y in rows("trial"):
        seen.add(prompt_hash(x))
        yield "correction", x, y
    for x, y in contrast():
        if prompt_hash(x) in seen or eligible(x, y) != "correction":
            raise ValueError(x)
        seen.add(prompt_hash(x))
        yield "workshop", x, y


def extension_samples():
    seen = blocked() | {prompt_hash(x) for a, x, y, b, lang in paper() if lang}
    for kind, x, y in contrast_samples():
        if kind == "replay":
            yield kind, x, y
        if kind == "workshop":
            yield "practice", x, y
        seen.add(prompt_hash(x))
    for split in ("lessons", "revision", "subjects", "trial"):
        for (x, y), (_, old) in zip(references(split, 1248), rows(split), strict=True):
            yield "correction" if y == old else "workshop", x, y
    for x, y in rows("extension"):
        if prompt_hash(x) in seen or eligible(x, y) != "correction":
            raise ValueError(x)
        seen.add(prompt_hash(x))
        yield "workshop", x, y


def vocabulary_samples():
    seen = blocked() | {prompt_hash(x) for a, x, y, b, lang in paper() if lang}
    seen.update(prompt_hash(x) for x, y in rows("fresh"))
    for kind, x, y in samples(True):
        if kind == "replay":
            yield kind, x, y
            seen.add(prompt_hash(x))
    seen.update(prompt_hash(x) for x, y in contrast())
    seen.update(prompt_hash(x) for x, y in drills())
    for split in splits(1392):
        for x, y in references(split, 1392):
            if prompt_hash(x) in seen or eligible(x, y) != "correction":
                raise ValueError(x)
            seen.add(prompt_hash(x))
            kind = "practice"
            if split == "extension":
                kind = "correction"
            if split == "vocabulary" or "chairs" in x:
                kind = "workshop"
            yield kind, x, y


def reinforce_samples():
    """Focus on taught lines still missed by either reader. No evaluation items."""
    prior = json.loads((OUT / "1392-practice.json").read_bytes())
    missed = {x for x, y, z in prior["items"] if y != z}
    raw = json.loads((OUT / "scores-1392.json").read_bytes())
    for group in splits(1392):
        for (x, y), z in zip(
            references(group, 1392), raw[group]["drafts"], strict=True
        ):
            if y != z:
                missed.add(x)
    for kind, x, y in vocabulary_samples():
        if x in missed:
            kind = "workshop"
        elif kind == "workshop":
            kind = "correction"
        yield kind, x, y


def run():
    ap = argparse.ArgumentParser()
    ap.add_argument("spm", type=Path)
    ap.add_argument("--device", default="auto")
    stage = ap.add_mutually_exclusive_group()
    for flag in ("revise", "correct", "contrast", "extend", "vocabulary", "reinforce"):
        stage.add_argument("--" + flag, action="store_true")
    a = ap.parse_args()
    torch.manual_seed(226)
    t0 = time.monotonic()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.reinforce:
        start, label, pool, a.steps, a.lr, a.penalty = (
            1392,
            "reinforce-",
            reinforce_samples(),
            144,
            0.000045,
            0.015,
        )
    elif a.vocabulary:
        start, label, pool, a.steps, a.lr, a.penalty = (
            1248,
            "vocabulary-",
            vocabulary_samples(),
            144,
            0.00004,
            0.045,
        )
    elif a.extend:
        start, label, pool, a.steps, a.lr, a.penalty = (
            1008,
            "extension-",
            extension_samples(),
            240,
            0.000045,
            0.04,
        )
    elif a.contrast:
        start, label, pool, a.steps, a.lr, a.penalty = (
            816,
            "contrast-",
            contrast_samples(),
            192,
            0.000045,
            0.065,
        )
    elif a.correct:
        start, label, pool, a.steps, a.lr, a.penalty = (
            576,
            "correct-",
            practice_errors(),
            240,
            0.00005,
            0.025,
        )
    elif a.revise:
        start, label, pool, a.steps, a.lr, a.penalty = (
            288,
            "revision-",
            samples(True),
            288,
            0.000045,
            0.055,
        )
    else:
        start, label, pool, a.steps, a.lr, a.penalty = (
            0,
            "",
            samples(False),
            288,
            0.000055,
            0.095,
        )
    folder = OUT / str(start) if start else ROOT / "F88"
    expected = (folder / "ready").read_text() if start else BASE
    model = Rotary(folder, expected, device=a.device)
    if model.device.type == "cpu":
        torch.set_num_threads(1)
    else:
        torch.cuda.manual_seed_all(226)
    data, index = encode_pairs(model, a.spm, pool)
    print(Counter(k for k, h in index), flush=True)
    (OUT / (label + "index.json")).write_text(json.dumps(index))
    a.refine = False
    a.teach = start == 0
    a.workshop = bool(start)
    optimize(model, data, a, OUT, label, start, t0, random.Random(226))


if __name__ == "__main__":
    run()
