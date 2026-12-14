"""Build and verify four separate reader updates against the original int8 base."""

import argparse
import shutil
from hashlib import sha256
from pathlib import Path

from genre_data import OUT, STYLES
from reader_update import apply_update, make_update
from train_genre import BASE, ROOT

FILES = (
    "config.json",
    "target_vocabulary.json",
    "source_vocabulary.json",
    "model.SRC",
    "model.bin",
)


def copy_reader(src, dest):
    dest.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        shutil.copyfile(src / name, dest / name)


def prepare(src):
    """Recover the exact parent from the updated Windows kit."""
    target = ROOT / "release"
    if target.exists() or (ROOT / "F88").exists():
        raise FileExistsError("Use an empty parent directory")
    tuned = apply_update(
        (src / "model.bin").read_bytes(), (src / "phrasing.delta").read_bytes()
    )
    if sha256(tuned).hexdigest() != BASE:
        raise ValueError("Expected the 360-step reader")
    copy_reader(src, target)
    shutil.copyfile(src / "phrasing.delta", target / "phrasing.delta")
    copy_reader(src, ROOT / "F88")
    (ROOT / "F88" / "model.bin").write_bytes(tuned)


def pack(steps):
    src = ROOT / "release"
    dest = OUT / "release" / "reader"
    copy_reader(src, dest)
    base = (src / "model.bin").read_bytes()
    general = (src / "phrasing.delta").read_bytes()
    if sha256(apply_update(base, general)).hexdigest() != BASE:
        raise ValueError("Wrong general model")
    (dest / "phrasing.delta").write_bytes(general)
    for style, step in zip(STYLES, steps, strict=True):
        folder = OUT / style / str(step)
        tuned = (folder / "model.bin").read_bytes()
        blob = make_update(base, tuned)
        if (
            apply_update(base, blob) != tuned
            or sha256(tuned).hexdigest() != (folder / "ready").read_text()
        ):
            raise ValueError(f"Invalid {style} weights")
        (dest / (style + ".delta")).write_bytes(blob)
        print(style, step, sha256(tuned).hexdigest())
    specialist = dest.parent / "specialist"
    specialist.mkdir(exist_ok=True)
    for name in ("weights.pt", "forms.json"):
        shutil.copyfile(Path(".work/specialist") / name, specialist / name)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--prepare", type=Path)
    group.add_argument("--steps", type=int, nargs=4, metavar=STYLES)
    args = ap.parse_args()
    if args.prepare:
        prepare(args.prepare)
    else:
        pack(args.steps)
