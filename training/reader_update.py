"""Pair a small int8 decoder update with its exact base, leaving the base intact."""

import struct
from hashlib import sha256
from pathlib import Path

import numpy as np

HEADER = struct.Struct("<8s32s32sI")
MAGIC = b"MAYEKD01"


def make_update(base, tuned):
    if len(base) != len(tuned) or base == tuned:
        raise ValueError("Expected two different checkpoints of equal length")
    a, b = (np.frombuffer(x, dtype=np.uint8) for x in (base, tuned))
    diff = b - a
    start = int(np.argmax(diff != 0))
    end = len(diff) - int(np.argmax(diff[::-1] != 0))
    return (
        HEADER.pack(MAGIC, sha256(base).digest(), sha256(tuned).digest(), start)
        + diff[start:end].tobytes()
    )


def apply_update(base, blob):
    if len(blob) < HEADER.size:
        raise ValueError("Incomplete reader update")
    magic, before, after, start = HEADER.unpack_from(blob)
    delta = np.frombuffer(blob, dtype=np.uint8, offset=HEADER.size)
    if (
        magic != MAGIC
        or sha256(base).digest() != before
        or start + len(delta) > len(base)
    ):
        raise ValueError("Incompatible reader update")
    data = np.frombuffer(base, dtype=np.uint8).copy()
    data[start : start + len(delta)] += delta
    if sha256(data).digest() != after:
        raise ValueError("Damaged reader update")
    return data.tobytes()


_DLL_HANDLES = []


def _register_cuda_dlls():
    """On Windows, expose PyTorch's bundled CUDA DLLs to CTranslate2 if available."""
    import os
    import sys

    if sys.platform != "win32" or _DLL_HANDLES:
        return
    try:
        import torch

        lib_dir = Path(torch.__file__).resolve().parent / "lib"
        if lib_dir.is_dir():
            _DLL_HANDLES.append(os.add_dll_directory(str(lib_dir)))
            os.environ["PATH"] = str(lib_dir) + os.pathsep + os.environ.get("PATH", "")
    except Exception:
        pass


def make_translator(model_path, *, threads=3, files=None, device="auto"):
    import ctranslate2
    import os

    req = (os.getenv("MAYEK_DEVICE") or device or "auto").lower()
    kwargs = {"files": files} if files is not None else {}
    if req in ("auto", "cuda"):
        _register_cuda_dlls()
        try:
            if ctranslate2.get_cuda_device_count() > 0:
                return ctranslate2.Translator(
                    model_path,
                    device="cuda",
                    compute_type="int8_float16",
                    **kwargs,
                )
        except Exception:
            if req == "cuda":
                raise
    return ctranslate2.Translator(
        model_path,
        device="cpu",
        compute_type="int8",
        intra_threads=threads,
        **kwargs,
    )


def load_engine(folder, name="phrasing", *, threads=3, delta_path=None, device="auto"):
    import os

    active = os.getenv("MAYEK_ACTIVE_DELTA")
    if active and delta_path is None and name == "phrasing" and Path(active).is_file():
        delta_path = Path(active)

    files = {
        n: (folder / n).read_bytes()
        for n in ["config.json", "target_vocabulary.json", "source_vocabulary.json"]
    }
    files["model.bin"] = apply_update(
        (folder / "model.bin").read_bytes(),
        (delta_path or (folder / (name + ".delta"))).read_bytes(),
    )
    return make_translator("mayek-" + name, threads=threads, files=files, device=device)


if __name__ == "__main__":
    import shutil
    import sys

    src = Path(".work/reader")
    training, output = map(Path, sys.argv[1:])
    output.mkdir(exist_ok=True, parents=True)
    for name in [
        "config.json",
        "model.bin",
        "model.SRC",
        "target_vocabulary.json",
        "source_vocabulary.json",
    ]:
        shutil.copyfile(src / name, output / name)
    base = (src / "model.bin").read_bytes()
    tuned = (training / "model.bin").read_bytes()
    update = make_update(base, tuned)
    assert apply_update(base, update) == tuned
    (output / "phrasing.delta").write_bytes(update)
    print(sha256(tuned).hexdigest(), len(update), "bytes")
