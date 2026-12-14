"""Build a private opt-in extension alongside the unchanged Beta 3 files."""

import argparse
import tempfile
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from mayekgraph.context_pack import FILES, NOTICES, ContextPack
from mayekgraph.knowledge import seed
from mayekgraph.store import Graph


def build(output, context_pack=None, word_update=None):
    if word_update and not context_pack:
        raise ValueError("The Words preview also needs --context-pack")
    if context_pack:
        ContextPack.load(context_pack)
    folder = "MayekContext" if context_pack else "MayekGraph"
    launcher = "Try Mayek Context.cmd" if context_pack else "Try MayekGraph.cmd"
    if word_update:
        folder, launcher = "MayekWords", "Try Mayek Words.cmd"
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
            "mayekverify",
            "practice",
            "lessons",
            "corpus",
            "reader_update",
            "registers",
            "mayekgraph/__init__",
            "mayekgraph/store",
            "mayekgraph/knowledge",
            "mayekgraph/reason",
            "mayekgraph/grammar",
            "mayekgraph/context_pack",
            "mayekgraph/semantics",
            "mayekgraph/words",
        ):
            add(
                folder + "/" + name + ".py",
                (root / "training" / (name + ".py")).read_bytes(),
            )
        cmd = (root / "Translate with MayekGraph.cmd").read_text()
        cmd = cmd.replace("training\\practice.py", folder + "\\practice.py").replace(
            ".work\\mayekgraph.sqlite", folder + "\\evidence.sqlite"
        )
        mode = (
            "The preview uses Fiction automatically."
            if word_update
            else "Choose Fiction to reproduce the pilot."
        )
        readme = f"""MayekGraph preview for Mayek Documents Beta 3

Extract this ZIP in the directory containing Mayek-Documents.
{launcher} and Translate practice.cmd should be side by side.
Run the normal setup once, then {launcher}
{mode} Select an English .txt file.
The output and its .review.jsonl log go beside the input.
Keep these private and check the suggestions with a fluent speaker.
To switch back, use Translate practice.cmd. No models or profiles change.
"""
        if context_pack:
            flags = f'--context-pack "{folder}\\pack"'
            if word_update:
                flags += f' --word-update "{folder}\\words.delta"'
                add(folder + "/words.delta", word_update.read_bytes())
                for name in ("DOCUMENT-NOTICES.txt", "THIRD-PARTY-NOTICES.txt"):
                    add(folder + "/" + name, (root / name).read_bytes())
                readme += """
The optional words.delta is a separately tuned decoder for the
Fiction vocabulary check. Its training data depends on the selected update.
It runs as a second reader and uses additional RAM. The original reader
and your corrections stay intact. Look for .words.txt and review any
changes marked "vocabulary reader" alongside the earlier draft in the log.
The examples and model outputs have no independent language review.
"""
            cmd = cmd.replace("--level auto", flags + " --level auto")
            for name in ("manifest.json", *FILES, *NOTICES):
                add(folder + "/pack/" + name, (context_pack / name).read_bytes())
            examples = (root / "training" / "mayekgraph" / "Examples.txt").read_bytes()
            if word_update:
                examples = (
                    b"My younger sister reads the newspaper.\n"
                    b"Who gave my younger sister a pen?\n\n"
                    b"The green light flashed twice.\n"
                    b"The workers got the green light to start.\n\n"
                    b"Can you run the software on this computer?\n"
                    b"Why did the boy run home?\n\n"
                    b"She carried a light bag.\n"
                    b"We left the bank and walked to the river bank.\n"
                )
            add(folder + "/Examples.txt", examples)
            readme += f"""
Select {folder}\\Examples.txt to try the context checks.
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
    parser.add_argument("--word-update", type=Path)
    args = parser.parse_args()
    build(args.output, args.context_pack, args.word_update)
