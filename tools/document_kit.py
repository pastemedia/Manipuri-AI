"""Assemble with an explicit file list to exclude personal data."""

from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from trainer_kit import BETA_MODEL, FILES, WEIGHTS, verified

EXTRA = [
    "Set up Mayek.cmd",
    "Translate document.cmd",
    "START-HERE.txt",
    "DOCUMENT-NOTICES.txt",
    "training/requirements-document.txt",
    "training/reader.py",
    "training/mayekverify.py",
    "training/registers.py",
    "training/exam.py",
    "training/administration.py",
    "training/clinical.py",
    "training/reader_update.py",
    ".work/specialist/weights.pt",
    ".work/specialist/forms.json",
    ".work/reader/model.SRC",
    ".work/reader/config.json",
    ".work/reader/model.bin",
    ".work/reader/source_vocabulary.json",
    ".work/reader/target_vocabulary.json",
    ".work/bpcc/held-out.sha256",
    ".work/round4/mayek.bin",
    ".work/round4/float.pt",
    ".work/round4/use-in-desk.json",
    ".work/round4/complete",
]


BETA_VERSION = "0.1.0-beta.3"
PRACTICE_SHA = {
    "dialogue": "1b9afa3895c2e4dfa32abd2035c7327ec0fd2192846a37ce5516b4b1ee9642df",
    "fiction": "93eff6a9a531c70ec662e48d23603eb8cb5ac54b66dbe2ff6b862346f1fcbd9a",
    "questions": "dca09abef1a0142d6f6ee99bf6325d341acd6cad14df0f0014a223d203715685",
    "relationships": "1827d2019f6177da6a23a696053c0ed66bc93562dd2719ab8db23e9251ba2240",
    "reports": "204c6f99f80eec3e8440dd417264b1dd237aeac6108ffe6dded75f6446e9ab24",
    "stories": "7cb08681787941552a369f7f11938ea3945ad94143c3da7fc32bd9fd86a29c15",
    "verbs": "b691ce3e5c2589436eb01eb8c2b83ac0c077201bf9b6e4506ad20028c86d7ed5",
}
LESSONS_SHA = "83b8172b5a44cfcaaf76ad49fde3499db31df4b10f4beb6013c5c548966f2ef8"


def build(out, reader=None, practice=None):
    if practice and (not reader or not (reader / "lessons.delta").is_file()):
        raise ValueError("The practice kit requires the full Lessons reader")
    verified(Path(".work/round4/mayek.bin"), BETA_MODEL)
    verified(Path(".work/round4/float.pt"), WEIGHTS)
    hashes = []
    with ZipFile(out, "w", compression=ZIP_DEFLATED) as z:

        def add(name, data):
            hashes.append(sha256(data).hexdigest() + "  " + name)
            z.writestr("Mayek-Documents/" + name, data)

        for name in list(FILES) + EXTRA:
            path = Path(name)
            if reader and path.parent == Path(".work/reader"):
                path = reader / path.name
            data = path.read_bytes()
            if name.endswith(".cmd"):
                data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            add(name, data)
        if reader:
            from reader_update import apply_update

            delta = (reader / "phrasing.delta").read_bytes()
            apply_update((reader / "model.bin").read_bytes(), delta)
            add(".work/reader/phrasing.delta", delta)
            if (reader / "lessons.delta").exists():
                delta = (reader / "lessons.delta").read_bytes()
                tuned = apply_update((reader / "model.bin").read_bytes(), delta)
                if sha256(tuned).hexdigest() != LESSONS_SHA:
                    raise ValueError("Unexpected Lessons weights")
                del tuned
                add(".work/reader/lessons.delta", delta)
                version = BETA_VERSION if practice else "0.1.0-beta.2"
                add("VERSION.txt", (version + "\n").encode())
                add("training/lessons.py", Path("training/lessons.py").read_bytes())
                cmd = Path("Translate lessons.cmd").read_text(encoding="utf8")
                add("Translate lessons.cmd", cmd.replace("\n", "\r\n").encode())
                add(
                    "examples/lessons.txt",
                    Path("training/lessons-example.txt").read_bytes(),
                )
                add("LESSONS.md", Path("LESSONS.md").read_bytes())
            if practice:
                from practice import MODES

                if MODES.keys() != PRACTICE_SHA.keys():
                    raise ValueError("Practice reader manifest is out of date")
                base = (reader / "model.bin").read_bytes()
                for mode, digest in PRACTICE_SHA.items():
                    name = mode + ".delta"
                    delta = verified(practice / name, digest)
                    apply_update(base, delta)
                    add(".work/reader/" + name, delta)
                del base
                add("training/practice.py", Path("training/practice.py").read_bytes())
                add("PRACTICE.md", Path("PRACTICE.md").read_bytes())
                cmd = Path("Translate practice.cmd").read_text(encoding="utf8")
                add("Translate practice.cmd", cmd.replace("\n", "\r\n").encode())
                add(
                    "examples/practice.txt",
                    Path("training/practice-example.txt").read_bytes(),
                )
            from genre_data import STYLES, document

            if any((reader / (style + ".delta")).exists() for style in STYLES):
                for style in STYLES:
                    delta = (reader / (style + ".delta")).read_bytes()
                    apply_update((reader / "model.bin").read_bytes(), delta)
                    add(".work/reader/" + style + ".delta", delta)
                    add(f"examples/{style}.txt", document(style, "test").encode("utf8"))
            if (reader / "academic.delta").exists():
                from academic_data import document as paper

                delta = (reader / "academic.delta").read_bytes()
                apply_update((reader / "model.bin").read_bytes(), delta)
                add(".work/reader/academic.delta", delta)
                add("examples/academic.txt", paper().encode("utf8"))
            if (reader / "administrative.delta").exists():
                from admin_data import document as notices

                delta = (reader / "administrative.delta").read_bytes()
                apply_update((reader / "model.bin").read_bytes(), delta)
                add(".work/reader/administrative.delta", delta)
                add("examples/administrative.txt", notices().encode("utf8"))
                add(
                    "examples/administrative-fresh.txt",
                    notices(name="fresh").encode("utf8"),
                )
            if (reader / "medical.delta").exists():
                from medical_data import document as clinical_text

                delta = (reader / "medical.delta").read_bytes()
                apply_update((reader / "model.bin").read_bytes(), delta)
                add(".work/reader/medical.delta", delta)
                add("examples/medical.txt", clinical_text("cases").encode("utf8"))
                add("examples/medical-fresh.txt", clinical_text("fresh").encode("utf8"))
        examples = {"article": "library", "test": "school", "market": "market"}
        if reader:
            examples.update(
                {
                    n: n
                    for n in (
                        "journey",
                        "community",
                        "letter",
                        "museum",
                        "visit",
                        "outreach",
                    )
                }
            )
        for name, example in examples.items():
            pairs = (
                Path(f"training/passages/{name}.txt").read_text(encoding="utf8").strip()
            )
            text = "\n\n".join(
                " ".join(row.split("|")[0] for row in part.splitlines())
                for part in pairs.split("\n\n")
            )
            add(f"examples/{example}.txt", text.encode("utf8"))
        z.writestr("Mayek-Documents/SHA256SUMS.txt", "\n".join(hashes) + "\n")


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    ap.add_argument("reader", type=Path, nargs="?")
    ap.add_argument("--practice", type=Path, help="Directory of Beta 3 practice deltas")
    args = ap.parse_args()
    build(args.output, args.reader, args.practice)
