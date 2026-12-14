"""Original paired writing. Split files contain English | Mayek, one unit per line."""

from pathlib import Path

DATA = Path(__file__).parent / "genres"
OUT = Path(".work/genres")
STYLES = ("news", "magazine", "poetry", "prose")


def blocks(style, split):
    text = (DATA / f"{style}.{split}.txt").read_text(encoding="utf8").strip()
    return [[tuple(s.split("|")) for s in p.splitlines()] for p in text.split("\n\n")]


def lines(style, split):
    return [row for block in blocks(style, split) for row in block]


def document(style, split, side=0):
    sep = "\n" if style == "poetry" else " "
    return "\n\n".join(sep.join(row[side] for row in p) for p in blocks(style, split))


def drills(style):
    from importlib import import_module

    yield from import_module("genres." + style).drills()
