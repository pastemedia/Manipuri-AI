"""Assemble the complete All-in-One Mayek AI Studio Windows release ZIP with SHA256SUMS.

Bundles:
- Full IndicTrans2-200M base reader + active champion fiction.delta (30 domains + 122 lessons)
- All 19 specialist domain .delta readers in updates/
- Pre-seeded 122 human-taught lessons in .work/personal/desktop_memory.sqlite
- MayekGraph SQLite database + WordNet/MAGPIE/PropBank Context Pack + Noto Sans Meetei Mayek font
- MayekScript (Mayek <-> Bengali <-> Phonetic Latin) + MayekLearn interactive AI teacher & trainer
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import tempfile
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from mayek_desktop import MemoryStore
from mayekgraph.context_pack import FILES as CONTEXT_FILES, NOTICES as CONTEXT_NOTICES, ContextPack
from mayekgraph.knowledge import seed
from mayekgraph.store import Graph

VERSION = "0.3.0-beta.5"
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


def build(
    output: Path,
    reader_dir: Path,
    delta: Path | None,
    context_dir: Path | None,
    memory_src: Path | None = None,
    include_updates: bool = True,
) -> dict[str, object]:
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

        # Seed MayekGraph SQLite database
        db = Path(scratch) / "mayekgraph.sqlite"
        with Graph(db, create=True) as g:
            seed(g)
        add(".work/mayekgraph.sqlite", db.read_bytes())

        # Bundle Noto Sans Meetei Mayek font & target SentencePiece model if present
        for asset in ("mayek.ttf", "OFL.txt", "model.TGT"):
            p = ROOT / ".work" / asset
            if p.is_file():
                add(".work/" + asset, p.read_bytes())

        # Bundle verified Context Pack (WordNet 3.0 + MAGPIE + PropBank)
        if context_dir and (context_dir / "manifest.json").is_file():
            ContextPack.load(context_dir)
            for name in ("manifest.json", *CONTEXT_FILES, *CONTEXT_NOTICES):
                add(".work/context/" + name, (context_dir / name).read_bytes())

        # Bundle IndicTrans2-200M base reader + active champion fiction.delta (keeps base intact for hot-swapping!)
        for name in ("source_vocabulary.json", "target_vocabulary.json", "config.json", "model.SRC", "model.bin"):
            add(".work/reader/" + name, (reader_dir / name).read_bytes())
        active_delta = delta if (delta and delta.is_file()) else (reader_dir / "fiction.delta")
        if active_delta.is_file():
            add(".work/reader/fiction.delta", active_delta.read_bytes())

        # Bundle all 19 specialist domain .delta checkpoints in updates/
        specialist_count = 0
        updates_dir = ROOT / "updates"
        if include_updates and updates_dir.is_dir():
            for sub in sorted(updates_dir.iterdir()):
                cand = sub / "candidate.delta"
                if sub.is_dir() and cand.is_file():
                    add(f"updates/{sub.name}/candidate.delta", cand.read_bytes())
                    for meta in ("evaluation.json", "SHA256SUMS", "README.md"):
                        mp = sub / meta
                        if mp.is_file():
                            add(f"updates/{sub.name}/{meta}", mp.read_bytes())
                    specialist_count += 1

        # Pre-seed clean SQLite Personal Memory with all 122 human-taught Manipuri lessons
        taught_count = 0
        src_mem = memory_src or (ROOT / ".work" / "personal" / "desktop_memory.sqlite")
        if src_mem.is_file():
            clean_mem_path = Path(scratch) / "desktop_memory.sqlite"
            ms = MemoryStore(clean_mem_path)
            con = sqlite3.connect(str(src_mem))
            try:
                for en, mni in con.execute("SELECT en, mni FROM memory ORDER BY updated ASC"):
                    ms.save(str(en), str(mni))
                    taught_count += 1
            finally:
                con.close()
                ms.close()
            add(".work/personal/desktop_memory.sqlite", clean_mem_path.read_bytes())

        readme = f"""Mayek AI Studio · All-in-One 200M Offline Desktop (v{VERSION})

Author:  SB LUWANG
Company: OMEGA OFFSET PRINTERS
Website: https://omegaoffsetprinters.in
Email:   mail@omegaoffsetprinters.com
Phone:   +91-9774991814

What Is Included Out of the Box
- IndicTrans2-200M base model + Champion 30-Domain + 122-Lesson delta (.work/reader/fiction.delta)
- {specialist_count} Specialist Domain 200M .delta profiles (Medical, UPSC/Admin, Banking, Workplace, Oral, Courtesy, Hearth, etc.) switchable live in the UI
- {taught_count} Human-taught Manipuri sentences & proverbs pre-loaded in .work/personal/desktop_memory.sqlite
- MayekGraph (20 verb roots / 108 forms / 22 senses) + MayekGrammar + WordNet/MAGPIE/PropBank Context Pack
- Bidirectional Meitei Mayek <-> Bengali + Phonetic Latin -> Mayek script converter
- MayekLearn Interactive AI Teacher (?tab=learn / Alt+5) with local 200M neural fine-tuning
- Offline .txt Document Studio with .mayek.txt and .review.jsonl export

Quick Start (Windows x64)
1. Extract this archive into a writable folder (keep .work and updates inside).
2. Install Python 3.13 x64 with the Windows Python launcher.
3. Run "Set up Mayek.cmd" once online to install Python dependencies into .venv.
4. Double-click "Mayek Desktop.cmd" anytime to launch Mayek AI Studio 100% offline.
"""
        add("README-DESKTOP.txt", readme.encode("utf-8"))
        add("SHA256SUMS.txt", ("\n".join(hashes) + "\n").encode("utf-8"))

    return {
        "version": VERSION,
        "output": str(output),
        "bytes": output.stat().st_size,
        "sha256": sha256(output.read_bytes()).hexdigest(),
        "files": len(hashes),
        "specialist_deltas": specialist_count,
        "preloaded_lessons": taught_count,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    ap.add_argument("--reader", type=Path, default=ROOT / ".work" / "reader")
    ap.add_argument("--delta", type=Path, default=ROOT / ".work" / "reader" / "fiction.delta")
    ap.add_argument("--context-pack", type=Path, default=ROOT / ".work" / "context")
    ap.add_argument("--memory", type=Path, default=ROOT / ".work" / "personal" / "desktop_memory.sqlite")
    ap.add_argument("--no-updates", action="store_true")
    args = ap.parse_args()
    info = build(
        args.output,
        args.reader,
        args.delta,
        args.context_pack,
        memory_src=args.memory,
        include_updates=not args.no_updates,
    )
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
