"""Supervised adaptation of the last three decoder layers with correction replay."""

import argparse
import json
import random
import time
from collections import Counter
from pathlib import Path

import torch
from adapt_reader import ROOT, blocked, pairs
from feedback import eligible
from medical_data import ADDITIONS, OUT, body, drills, groups_to_score, lessons
from personal import prompt_hash
from registers import polish
from rotary import Rotary
from train_genre import BASE, encode_pairs, optimize


def data():
    seen = blocked()
    for k, pool in [
        ("lesson", lessons()),
        ("practice", drills()),
        ("replay", [(x, y) for g, x, y in pairs(112) if g == "replay"]),
    ]:
        for x, y in pool:
            h = prompt_hash(x)
            if h in seen:
                if k == "lesson":
                    raise ValueError(x)
                continue
            if eligible(x, y) != "correction":
                raise ValueError(x)
            seen.add(h)
            yield "practice" if k == "lesson" else k, x, y


def corrections(start):
    previous = json.loads((OUT / f"step-{start}.json").read_bytes())
    difficult = set()
    for name, pool in [("lessons", list(lessons())), ("cases", body("cases"))]:
        for (x, y), (en, ref, draft) in zip(pool, previous[name]["items"], strict=True):
            if (en, ref) != (x, y):
                raise ValueError("References changed since evaluation")
            if ref != draft:
                difficult.add(x)
    seen = blocked()
    for kind, x, y in data():
        seen.add(prompt_hash(x))
        if kind == "replay":
            yield kind, x, y
    for x, y in lessons():
        group = "correction" if start == 336 else "practice"
        if x in difficult:
            group = "practice" if start == 336 else "workshop"
        yield group, x, y
    for x, y in body("cases"):
        if prompt_hash(x) in seen or eligible(x, y) != "correction":
            raise ValueError(x)
        seen.add(prompt_hash(x))
        yield "workshop" if start == 336 or x in difficult else "correction", x, y


def extend(start):
    previous = json.loads((OUT / f"step-{start}.json").read_bytes())
    seen = blocked() | {prompt_hash(x) for x, y in body("fresh")}
    for group, x, y in data():
        if group == "replay":
            seen.add(prompt_hash(x))
            yield group, x, y
    for group, items in groups_to_score(start):
        for (x, y), (en, ref, z) in zip(items, previous[group]["items"], strict=True):
            h = prompt_hash(x)
            if (x, y) != (en, ref) or eligible(x, y) != "correction" or h in seen:
                raise ValueError(x)
            seen.add(h)
            if ADDITIONS.get(group) == start or polish(x, z, "medical") != y:
                kind = "workshop"
            else:
                kind = "practice" if group == "lessons" else "correction"
            yield kind, x, y


def run():
    p = argparse.ArgumentParser()
    p.add_argument("spm", type=Path)
    p.add_argument("--resume", type=int, default=0)
    p.add_argument("--steps", type=int, default=None)
    p.add_argument("--lr", type=float, default=None)
    p.add_argument("--device", default="auto")
    a = p.parse_args()
    torch.manual_seed(513)
    OUT.mkdir(parents=True, exist_ok=True)
    start = a.resume
    a.steps = a.steps or (336 if not start else 288 if start == 336 else 144)
    a.lr = a.lr or (0.000074 if not start else 0.000069 if start == 336 else 0.000060)
    a.penalty = 0.025 if not start else 0.008 if start == 336 else 0.0
    a.refine = a.teach = False
    a.workshop = bool(start)
    label = f"from-{start}-" if start else "round1-"
    t = time.monotonic()
    folder = OUT / str(start) if start else ROOT / "F88"
    model = Rotary(folder, (folder / "ready").read_text() if start else BASE, device=a.device)
    if model.device.type == "cpu":
        torch.set_num_threads(2)
    else:
        torch.cuda.manual_seed_all(513)
    pool = extend(start) if start >= 768 else corrections(start) if start else data()
    entries, index = encode_pairs(model, a.spm, pool)
    counts = Counter(k for k, h in index)
    print(counts, flush=True)
    if start and not counts["workshop"]:
        print("All references matched.")
        return
    if start and not counts["practice"]:
        entries.extend(
            ("practice", s, tgt) for k, s, tgt in entries[:] if k == "correction"
        )
    (OUT / (label + "index.json")).write_text(json.dumps(index))
    optimize(model, entries, a, OUT, label, start, t, random.Random(513))


if __name__ == "__main__":
    run()
