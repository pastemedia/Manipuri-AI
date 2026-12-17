"""Assemble the clean All-in-One Mayek Desktop Windows release ZIP with SHA256SUMS.

Excludes personal data and any copyrighted local dictionaries/news/books.
"""

from __future__ import annotations

import argparse
import tempfile
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from mayekgraph.context_pack import FILES as CONTEXT_FILES, NOTICES as CONTEXT_NOTICES, ContextPack
from mayekgraph.knowledge import seed
from mayekgraph.store import Graph
from reader_update import apply_update

VERSION = "0.2.0-beta.2"
ROOT = Path(__file__).resolve().parents[1]

TRAINING_FILES = (
    "mayek_desktop.py",
    "reader.py",
    "mayekverify.py",
    "mayekscript.py",
    "mayeklearn.py",
    "practice.py",
    "lessons.py",
    "corpus.py",
    "feedback.py",
    "phrasing.py",
    "reader_update.py",
    "registers.py",
    "adapt_reader.py",
    "rotary.py",
    "train_genre.py",
    "meaning_pairs.py",
    "genre_data.py",
    "personal.py",
    "quality_eval.py",
    "requirements-document.txt",
    "mayekgraph/__init__.py",
    "mayekgraph/__main__.py",
    "mayekgraph/store.py",
    "mayekgraph/knowledge.py",
    "mayekgraph/reason.py",
    "mayekgraph/grammar.py",
    "mayekgraph/context_pack.py",
    "mayekgraph/semantics.py",
    "mayekgraph/words.py",
    "mayekgraph/learning.py",
    "mayekgraph/ingest.py",
)

ROOT_FILES = (
    "Mayek Desktop.cmd",
    "Set up Mayek.cmd",
    "START-HERE.txt",
    "DOCUMENT-NOTICES.txt",
    "THIRD-PARTY-NOTICES.txt",
)


def build(output: Path, reader_dir: Path, delta: Path | None, context_dir: Path | None) -> dict[str, object]:
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()

    hashes: list[str] = []
    prefix = f"Mayek-Desktop-v{VERSION}/"

    with tempfile.TemporaryDirectory() as scratch, ZipFile(output, "w", compression=ZIP_DEFLATED) as z:

        def add(rel: str, data: bytes) -> None:
            hashes.append(sha256(data).hexdigest() + "  " + rel)
            z.writestr(prefix + rel, data)

        for name in ROOT_FILES:
            data = (ROOT / name).read_bytes()
            if name.endswith(".cmd"):
                data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            add(name, data)

        for rel in TRAINING_FILES:
            add("training/" + rel, (ROOT / "training" / rel).read_bytes())

        # Seed a clean MayekGraph SQLite database (no personal data)
        db = Path(scratch) / "mayekgraph.sqlite"
        with Graph(db, create=True) as g:
            seed(g)
        add(".work/mayekgraph.sqlite", db.read_bytes())

        # Bundle Noto Sans Meetei Mayek font if present
        for asset in ("mayek.ttf", "OFL.txt"):
            p = ROOT / ".work" / asset
            if p.is_file():
                add(".work/" + asset, p.read_bytes())

        # Bundle verified public Context Pack (WordNet 3.0 + MAGPIE + PropBank)
        if context_dir and (context_dir / "manifest.json").is_file():
            ContextPack.load(context_dir)
            for name in ("manifest.json", *CONTEXT_FILES, *CONTEXT_NOTICES):
                add(".work/context/" + name, (context_dir / name).read_bytes())

        # Bundle clean IndicTrans2-200M reader (pre-merging public CC-BY-4.0 BPCC delta if given)
        for name in ("source_vocabulary.json", "target_vocabulary.json", "config.json", "model.SRC"):
            add(".work/reader/" + name, (reader_dir / name).read_bytes())
        model_blob = (reader_dir / "model.bin").read_bytes()
        if delta and delta.is_file():
            model_blob = apply_update(model_blob, delta.read_bytes())
        add(".work/reader/model.bin", model_blob)

        readme = f"""Mayek AI · All-in-One Offline Desktop (v{VERSION})

Author:  SB LUWANG
Company: OMEGA OFFSET PRINTERS
Website: https://omegaoffsetprinters.in
Email:   mail@omegaoffsetprinters.com
Phone:   +91-9774991814

Quick Start (Windows x64)
1. Extract this archive into a new writable folder (keep .work inside).
2. Install Python 3.13 x64 with the Windows Python launcher.
3. Run "Set up Mayek.cmd" once online to install dependencies into .venv.
4. Double-click "Mayek Desktop.cmd" anytime to launch the All-in-One offline app:
   - English -> Manipuri (Meitei Mayek & Bengali script) via IndicTrans2-200M
   - MayekGraph (20 verb roots / 108 forms / 22 senses) + MayekGrammar + Context Pack
   - Bidirectional Meitei Mayek <-> Bengali + Phonetic Latin -> Mayek script converter
   - MayekLearn Interactive AI Teacher (?tab=learn / Alt+5) with local 200M fine-tuning
   - Offline .txt document translator with .review.jsonl export
   - Local SQLite correction memory (instant recall, stays private on your PC)
"""
        add("README-DESKTOP.txt", readme.encode("utf-8"))
        add("SHA256SUMS.txt", ("\n".join(hashes) + "\n").encode("utf-8"))

    return {
        "version": VERSION,
        "output": str(output),
        "bytes": output.stat().st_size,
        "sha256": sha256(output.read_bytes()).hexdigest(),
        "files": len(hashes),
    }


def main() -> None:
    import json

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    ap.add_argument("--reader", type=Path, default=ROOT / ".work" / "reader")
    ap.add_argument("--delta", type=Path, default=None)
    ap.add_argument("--context-pack", type=Path, default=ROOT / ".work" / "context")
    args = ap.parse_args()
    info = build(args.output, args.reader, args.delta, args.context_pack)
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
