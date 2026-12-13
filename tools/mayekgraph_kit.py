"""Build a private opt-in extension alongside the unchanged Beta 3 files."""

import argparse
import tempfile
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from mayekgraph.knowledge import seed
from mayekgraph.store import Graph


def build(output):
    with (
        tempfile.TemporaryDirectory() as scratch,
        ZipFile(output, "x", compression=ZIP_DEFLATED) as z,
    ):
        hashes = []

        def add(name, content):
            z.writestr("Mayek-Documents/" + name, content)
            hashes.append(sha256(content).hexdigest() + "  " + name)

        db = Path(scratch) / "evidence.sqlite"
        with Graph(db, create=True) as g:
            seed(g)
        add("MayekGraph/evidence.sqlite", db.read_bytes())
        for name in (
            "reader",
            "practice",
            "lessons",
            "corpus",
            "reader_update",
            "registers",
            "mayekgraph/__init__",
            "mayekgraph/store",
            "mayekgraph/knowledge",
            "mayekgraph/reason",
        ):
            add(
                "MayekGraph/" + name + ".py",
                Path("training", name + ".py").read_bytes(),
            )
        cmd = Path("Translate with MayekGraph.cmd").read_text()
        cmd = cmd.replace("training\\practice.py", "MayekGraph\\practice.py").replace(
            ".work\\mayekgraph.sqlite", "MayekGraph\\evidence.sqlite"
        )
        add("Try MayekGraph.cmd", cmd.replace("\n", "\r\n").encode())
        add(
            "MayekGraph/README.txt",
            b"""MayekGraph preview for Mayek Documents Beta 3
Extract beside the original Mayek-Documents folder so that Try MayekGraph.cmd
and Translate practice.cmd are in the same directory. Run the normal setup
once, then Try MayekGraph.cmd. Choose Fiction to reproduce the pilot.
Keep the draft and the .review.jsonl file private. Check every suggested change.
The glossary and grammar examples have no independent native sign-off.
To roll back, use Translate practice.cmd. The add-on has its own directory
and launcher. No original files, models or profiles are replaced.
""",
        )
        add("MayekGraph/SHA256SUMS.txt", ("\n".join(hashes) + "\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
