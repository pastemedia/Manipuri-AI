"""Assemble with an explicit file list to exclude personal data."""

import sys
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


def build(out):
    verified(Path(".work/round4/mayek.bin"), BETA_MODEL)
    verified(Path(".work/round4/float.pt"), WEIGHTS)
    hashes = []
    with ZipFile(out, "w", compression=ZIP_DEFLATED) as z:

        def add(name, data):
            hashes.append(sha256(data).hexdigest() + "  " + name)
            z.writestr("Mayek-Documents/" + name, data)

        for name in list(FILES) + EXTRA:
            data = Path(name).read_bytes()
            if name.endswith(".cmd"):
                data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            add(name, data)
        for name in ("article", "test", "market"):
            example = {"article": "library", "test": "school", "market": "market"}[name]
            add(
                f"examples/{example}.txt",
                Path(f".work/document/{name}.txt").read_bytes(),
            )
        z.writestr("Mayek-Documents/SHA256SUMS.txt", "\n".join(hashes) + "\n")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
