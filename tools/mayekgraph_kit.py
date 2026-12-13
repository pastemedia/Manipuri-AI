"""Build a private opt-in extension alongside the unchanged Beta 3 files."""

import argparse
import tempfile
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from mayekgraph.context_pack import FILES, NOTICES, ContextPack
from mayekgraph.knowledge import seed
from mayekgraph.store import Graph


def build(output, context_pack=None):
    if context_pack:
        ContextPack.load(context_pack)
    folder = "MayekContext" if context_pack else "MayekGraph"
    launcher = "Try Mayek Context.cmd" if context_pack else "Try MayekGraph.cmd"
    root = Path(__file__).resolve().parents[1]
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
        add(folder + "/evidence.sqlite", db.read_bytes())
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
            "mayekgraph/context_pack",
            "mayekgraph/semantics",
        ):
            add(
                folder + "/" + name + ".py",
                (root / "training" / (name + ".py")).read_bytes(),
            )
        cmd = (root / "Translate with MayekGraph.cmd").read_text()
        cmd = cmd.replace("training\\practice.py", folder + "\\practice.py").replace(
            ".work\\mayekgraph.sqlite", folder + "\\evidence.sqlite"
        )
        readme = f"""MayekGraph preview for Mayek Documents Beta 3

Extract this ZIP in the directory containing Mayek-Documents.
{launcher} and Translate practice.cmd should be side by side.
Run the normal setup once, then {launcher}
Choose Fiction to reproduce the pilot. Select an English .txt file.
The output and its .review.jsonl log go beside the input.
Keep these private and check the suggestions with a fluent speaker.
To switch back, use Translate practice.cmd. No models or profiles change.
"""
        if context_pack:
            cmd = cmd.replace(
                "--level auto", '--context-pack "MayekContext\\pack" --level auto'
            )
            for name in ("manifest.json", *FILES, *NOTICES):
                add(folder + "/pack/" + name, (context_pack / name).read_bytes())
            add(
                folder + "/Examples.txt",
                (root / "training" / "mayekgraph" / "Examples.txt").read_bytes(),
            )
            readme += """
Select MayekContext\\Examples.txt to try the context checks.
The optional context pass can select an existing translation or try one
English paraphrase with the same local model. It can make mistakes.
Review changes and alternatives in the log before using the translation.
See pack/ATTRIBUTION.txt for credits. The PropBank extract is CC BY-SA 4.0.
"""
        add(launcher, cmd.replace("\n", "\r\n").encode())
        add(folder + "/README.txt", readme.encode())
        add(folder + "/SHA256SUMS.txt", ("\n".join(hashes) + "\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--context-pack", type=Path)
    args = parser.parse_args()
    build(args.output, args.context_pack)
