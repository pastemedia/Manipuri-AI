"""Restore the three selected decoders for inspection without running optimization."""

import shutil
import sys
from pathlib import Path

from reader_update import apply_update


def restore(folder):
    base = Path(".work/reader")
    data = (base / "model.bin").read_bytes()
    for name in ["C160", "E112", "F88"]:
        out = Path(".work/roundB") / name
        out.mkdir(parents=True, exist_ok=False)
        model = apply_update(data, (folder / (name + ".delta")).read_bytes())
        (out / "model.bin").write_bytes(model)
        for file in (
            "config.json",
            "model.SRC",
            "source_vocabulary.json",
            "target_vocabulary.json",
        ):
            shutil.copyfile(base / file, out / file)


if __name__ == "__main__":
    restore(Path(sys.argv[1]))
