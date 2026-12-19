"""Train the administrative decoder with compact, reversible checkpoints."""

import argparse
import json
import random
import shutil
import time
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
from adapt_reader import PARENT, ROOT, blocked, pairs
from admin_data import OUT, documents, drills, rows
from feedback import eligible
from personal import prompt_hash
from reader_update import apply_update, make_update
from rotary import Rotary
from train_genre import BASE, encode_pairs, optimize


@contextmanager
def checkpoint(step):
    if not step:
        yield ROOT / "F88", BASE
        return
    with TemporaryDirectory(dir=OUT) as td:
        folder = Path(td)
        for f in [
            "config.json",
            "model.SRC",
            "source_vocabulary.json",
            "target_vocabulary.json",
        ]:
            shutil.copyfile(PARENT / f, folder / f)
        raw = apply_update(
            (PARENT / "model.bin").read_bytes(), (OUT / f"{step}.delta").read_bytes()
        )
        digest = sha256(raw).hexdigest()
        if digest != (OUT / str(step) / "ready").read_text():
            raise ValueError("Checkpoint mismatch")
        (folder / "model.bin").write_bytes(raw)
        del raw
        yield folder, digest


class Compact(Rotary):
    def save(self, dest, params):
        super().save(dest, params)
        tuned = (dest / "model.bin").read_bytes()
        base = (PARENT / "model.bin").read_bytes()
        update = make_update(base, tuned)
        if apply_update(base, update) != tuned:
            raise ValueError("Cannot restore decoder")
        (OUT / (dest.name + ".delta")).write_bytes(update)


def samples(stage):
    seen = blocked()
    groups = [("correction", rows("lessons")), ("practice", drills())]
    if stage:
        groups.append(("workshop", rows("revision")))
    groups.append(("replay", [(x, y) for kind, x, y in pairs(112) if kind == "replay"]))
    for kind, pool in groups:
        for x, y in pool:
            h = prompt_hash(x)
            if h in seen:
                if kind in ("practice", "replay"):
                    continue
                raise ValueError("Duplicate or reserved: " + x)
            if eligible(x, y) != "correction":
                raise ValueError((x, y, eligible(x, y)))
            seen.add(h)
            yield kind, x, y


def corrections(stage, step):
    previous = json.loads((OUT / f"scores-{step}.json").read_bytes())
    seen = blocked()
    for kind, x, y in samples(1):
        if kind == "replay":
            yield kind, x, y
            seen.add(prompt_hash(x))
        if kind == "practice":
            seen.add(prompt_hash(x))
    for name in ["lessons", "revision", "office"]:
        for (x, y), z in zip(rows(name), previous[name]["drafts"], strict=True):
            if prompt_hash(x) in seen or eligible(x, y) != "correction":
                raise ValueError(x)
            seen.add(prompt_hash(x))
            if stage == 2 and name == "office":
                group = "workshop"
            elif y != z:
                group = "practice" if stage == 2 else "workshop"
            else:
                group = "correction" if stage == 2 or name != "lessons" else "practice"
            yield group, x, y


def correspondence():
    """Teach the reviewed body of the first five documents. Skip labels and fields."""
    seen = blocked()
    for kind, x, y in samples(1):
        seen.add(prompt_hash(x))
        if kind == "replay":
            yield kind, x, y
    for name in ["lessons", "revision", "office"]:
        for x, y in rows(name):
            seen.add(prompt_hash(x))
            yield "practice" if name == "lessons" else "correction", x, y
    for doc in documents():
        for prefix, x, y, body in doc:
            if body:
                h = prompt_hash(x)
                if h in seen or eligible(x, y) != "correction":
                    raise ValueError(x)
                seen.add(h)
                yield "workshop", x, y


def reinforce(step):
    # Only learn from previously taught sentences. Never use the fresh test.
    practice = json.loads((OUT / f"{step}-practice.json").read_bytes())
    docs = json.loads((OUT / f"{step}-comparison.json").read_bytes())
    neural = json.loads((OUT / f"{step}-neural.json").read_bytes())
    if docs["step"] != step:
        raise ValueError("Wrong checkpoint")
    difficult = {
        x
        for (x, y, z), first in zip(
            practice["items"], neural["practice"]["drafts"], strict=True
        )
        if y != z or y != first
    }
    body = [(p, x, y) for doc in documents() for p, x, y, lang in doc if lang]
    results = [r for r in docs["items"] if r["general"] is not None]
    for (p, x, y), r, first in zip(
        body, results, neural["documents"]["drafts"], strict=True
    ):
        if p + x != r["en"] or p + y != r["ref"]:
            raise ValueError("Inconsistent document order")
        if r["admin"] != r["ref"] or first != y:
            difficult.add(x)
    for kind, x, y in correspondence():
        if kind == "replay":
            yield kind, x, y
        elif x in difficult:
            yield "workshop", x, y
        else:
            yield "correction" if kind == "workshop" else "practice", x, y


def letters(step):
    seen = blocked()
    for kind, x, y in reinforce(step):
        seen.add(prompt_hash(x))
        yield kind, x, y
    correct = set()
    if step >= 1584:
        log = json.loads((OUT / f"{step}-letters.json").read_bytes())
        correct = {x for x, y, z in log["items"] if y == z}
    for x, y in rows("letters"):
        if prompt_hash(x) in seen or eligible(x, y) != "correction":
            raise ValueError(x)
        seen.add(prompt_hash(x))
        yield "correction" if x in correct else "workshop", x, y


def run():
    ap = argparse.ArgumentParser()
    ap.add_argument("spm", type=Path)
    ap.add_argument("--stage", type=int, choices=range(10), default=0)
    ap.add_argument("--device", default="auto")
    a = ap.parse_args()
    torch.manual_seed(337)
    start, a.steps, a.lr, a.penalty = [
        (0, 288, 0.000068, 0.045),
        (288, 240, 0.000055, 0.035),
        (528, 240, 0.000061, 0.018),
        (768, 144, 0.000052, 0.012),
        (912, 240, 0.000052, 0.012),
        (1152, 144, 0.000044, 0.008),
        (1296, 96, 0.000042, 0.004),
        (1392, 192, 0.000046, 0.003),
        (1584, 144, 0.00006, 0.0),
        (1728, 96, 0.000072, 0.0),
    ][a.stage]
    a.compact = True
    a.refine = False
    a.workshop = a.stage > 0
    a.teach = not a.workshop
    OUT.mkdir(parents=True, exist_ok=True)
    label = f"round{a.stage + 1}-"
    t = time.monotonic()
    with checkpoint(start) as (folder, sha):
        model = Compact(folder, sha, device=a.device)
        if model.device.type == "cpu":
            torch.set_num_threads(2)
        else:
            torch.cuda.manual_seed_all(337)
        if a.stage >= 6:
            pool = letters(start)
        elif a.stage == 5:
            pool = reinforce(start)
        elif a.stage == 4:
            pool = correspondence()
        elif a.stage < 2:
            pool = samples(a.stage)
        else:
            pool = corrections(a.stage, start)
        data, index = encode_pairs(model, a.spm, pool)
        print(Counter(k for k, h in index), flush=True)
        (OUT / (label + "index.json")).write_text(json.dumps(index))
        if not any(k == "practice" for k, _ in index):
            data.extend(("practice", s, t) for k, s, t in data[:] if k == "correction")
        if a.workshop and not any(k == "workshop" for k, _ in index):
            print("All lessons already matched.")
            return
        optimize(model, data, a, OUT, label, start, t, random.Random(337))


if __name__ == "__main__":
    run()
