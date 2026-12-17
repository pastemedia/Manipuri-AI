"""Export Mayek's 18+18 layer IndicTrans2-200M checkpoint + delta + full memory into MTK2 format
for zero-Python native Windows (Mayek.exe) and 100% offline Android (WebAssembly SIMD).
"""
from __future__ import annotations

import argparse
import io
import json
import sqlite3
import struct
from hashlib import sha256
from pathlib import Path

import numpy as np
import sentencepiece as spm
from reader_update import apply_update

ROOT = Path(__file__).resolve().parents[1]


def parse_ct2_tensors(blob: bytes) -> dict[str, np.ndarray]:
    fd = io.BytesIO(blob)
    fd.seek(26)

    def rd(fmt: str) -> int:
        return struct.unpack("<" + fmt, fd.read(struct.calcsize("<" + fmt)))[0]

    dtypes = ["<f4", "i1", "<i2", "<i4"]
    tensors: dict[str, np.ndarray] = {}
    for _ in range(rd("I")):
        name = fd.read(rd("H"))[:-1].decode("utf-8")
        shape = [rd("I") for _ in range(rd("B"))]
        dtype = rd("B")
        size = rd("I")
        raw = fd.read(size)
        if shape:
            tensors[name] = np.frombuffer(raw, dtype=dtypes[dtype]).reshape(shape)
    return tensors


def load_all_memory(work: Path, memory_db: Path | None) -> dict[str, str]:
    merged: dict[str, str] = {}
    # 1. Load verified human BPCC + Longei exact memory from Round 6 / Round 4 if available
    for candidate in (work / "round6" / "mayek.bin", work / "round4" / "mayek.bin"):
        if candidate.is_file():
            raw = candidate.read_bytes()
            if raw[:4] == b"MTK1":
                hlen = struct.unpack_from("<I", raw, 4)[0]
                hdr = json.loads(raw[8 : 8 + hlen])
                for k, v in hdr.get("memory", {}).items():
                    merged[" ".join(k.split()).lower()] = v.strip()
                break

    # 2. Overlay all user-taught Manipuri lessons (highest priority)
    if memory_db and memory_db.is_file():
        con = sqlite3.connect(str(memory_db))
        try:
            for en, mni in con.execute("SELECT en, mni FROM memory ORDER BY updated ASC"):
                key = " ".join(str(en).split()).lower()
                if key and str(mni).strip():
                    merged[key] = str(mni).strip()
        finally:
            con.close()
    return merged


def export_mtk2(
    reader_dir: Path,
    delta_path: Path | None,
    memory_db: Path | None,
    out_path: Path,
) -> dict[str, object]:
    work = reader_dir.parent
    base_blob = (reader_dir / "model.bin").read_bytes()
    if delta_path and delta_path.is_file():
        base_blob = apply_update(base_blob, delta_path.read_bytes())

    tensors = parse_ct2_tensors(base_blob)
    src_vocab = json.loads((reader_dir / "source_vocabulary.json").read_text(encoding="utf-8"))
    tgt_vocab = json.loads((reader_dir / "target_vocabulary.json").read_text(encoding="utf-8"))
    sp = spm.SentencePieceProcessor(model_file=str(reader_dir / "model.SRC"))
    spm_pieces = [(sp.id_to_piece(i), round(float(sp.get_score(i)), 6)) for i in range(sp.get_piece_size())]
    memory = load_all_memory(work, memory_db)

    header = {
        "d": 512,
        "heads": 8,
        "ffn": 2048,
        "enc": 18,
        "dec": 18,
        "limit": 256,
        "src": src_vocab,
        "tgt": tgt_vocab,
        "spm": spm_pieces,
        "memory": memory,
    }
    header_bytes = json.dumps(header, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    pad = (4 - ((8 + len(header_bytes)) % 4)) % 4
    if pad:
        header_bytes += b" " * pad

    buf = bytearray()
    buf.extend(b"MTK2")
    buf.extend(struct.pack("<I", len(header_bytes)))
    buf.extend(header_bytes)
    assert len(buf) % 4 == 0

    def write_f32(arr: np.ndarray) -> None:
        assert len(buf) % 4 == 0
        a = np.ascontiguousarray(arr, dtype="<f4")
        if not np.isfinite(a).all():
            raise ValueError("Non-finite f32 tensor during MTK2 export")
        buf.extend(a.tobytes())

    def write_ln(prefix: str) -> None:
        write_f32(tensors[prefix + "/gamma"])
        write_f32(tensors[prefix + "/beta"])

    def write_qmat(prefix: str, has_bias: bool) -> None:
        scale = np.asarray(tensors[prefix + "/weight_scale"], dtype=np.float32)
        mult = (1.0 / np.maximum(scale, 1e-12)).astype("<f4")
        write_f32(mult)
        if has_bias:
            write_f32(tensors[prefix + "/bias"])
        w = np.ascontiguousarray(tensors[prefix + "/weight"], dtype=np.int8)
        buf.extend(w.tobytes())
        rem = len(buf) % 4
        if rem:
            buf.extend(b"\x00" * (4 - rem))

    write_qmat("encoder/embeddings_0", False)
    write_ln("encoder/layernorm_embedding")
    for i in range(18):
        p = f"encoder/layer_{i}"
        write_ln(f"{p}/self_attention/layer_norm")
        write_qmat(f"{p}/self_attention/linear_0", True)
        write_qmat(f"{p}/self_attention/linear_1", True)
        write_ln(f"{p}/ffn/layer_norm")
        write_qmat(f"{p}/ffn/linear_0", True)
        write_qmat(f"{p}/ffn/linear_1", True)
    write_ln("encoder/layer_norm")

    write_qmat("decoder/embeddings", False)
    write_ln("decoder/layernorm_embedding")
    for i in range(18):
        p = f"decoder/layer_{i}"
        write_ln(f"{p}/self_attention/layer_norm")
        write_qmat(f"{p}/self_attention/linear_0", True)
        write_qmat(f"{p}/self_attention/linear_1", True)
        write_ln(f"{p}/attention/layer_norm")
        write_qmat(f"{p}/attention/linear_0", True)
        write_qmat(f"{p}/attention/linear_1", True)
        write_qmat(f"{p}/attention/linear_2", True)
        write_ln(f"{p}/ffn/layer_norm")
        write_qmat(f"{p}/ffn/linear_0", True)
        write_qmat(f"{p}/ffn/linear_1", True)
    write_ln("decoder/layer_norm")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    final_bytes = bytes(buf)
    out_path.write_bytes(final_bytes)
    return {
        "output": str(out_path),
        "bytes": len(final_bytes),
        "sha256": sha256(final_bytes).hexdigest(),
        "src_vocab": len(src_vocab),
        "tgt_vocab": len(tgt_vocab),
        "spm_pieces": len(spm_pieces),
        "memory_entries": len(memory),
        "delta": str(delta_path) if delta_path else None,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    ap.add_argument("--reader", type=Path, default=ROOT / ".work" / "reader")
    ap.add_argument("--delta", type=Path, default=ROOT / ".work" / "reader" / "fiction.delta")
    ap.add_argument("--memory", type=Path, default=ROOT / ".work" / "personal" / "desktop_memory.sqlite")
    args = ap.parse_args()
    info = export_mtk2(args.reader, args.delta, args.memory, args.output)
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
