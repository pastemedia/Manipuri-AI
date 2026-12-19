"""GPU fine-tuning, WiSE-FT ensembling, and held-out evaluation for Mayek 200M (IndicTrans2 Rotary).

Designed for CUDA GPUs (e.g. NVIDIA RTX 3060 12GB) using BF16/FP16 AMP, TF32 Tensor Cores,
KL-distillation regularization against the parent checkpoint, cosine LR warmup/decay,
and automatic WiSE-FT weight-space interpolation evaluated via CTranslate2 int8 decoding.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
import shutil
import sqlite3
import tempfile
import time
from pathlib import Path

import sacrebleu
import sentencepiece as spm
import torch
from adapt_reader import batches, objective
from corpus import DIGITS
from feedback import eligible
from mayekgraph import grammar as mayekgrammar
from mayekgraph.bench import DOCUMENTS, PROBES
from mayekgraph.learning import fingerprint
from mayekverify import verify
from meaning_pairs import corrections as mp_corrections
from meaning_pairs import followup as mp_followup
from meaning_pairs import style_exercises as mp_style
from reader import Reader
from reader_update import apply_update, load_engine, make_update
from rotary import Rotary, preferred_amp_dtype, wise_ft_blend
from train_genre import split_piece

ROOT = Path(__file__).resolve().parents[1]
PASSAGES_DIR = Path(__file__).resolve().parent / "passages"
HELDOUT_PASSAGE_FILES = ("dev", "test", "fresh", "final", "reader_dev", "style_dev")
TRAIN_PASSAGE_FILES = (
    "lessons",
    "revision",
    "market",
    "article",
    "community",
    "journey",
    "letter",
    "museum",
    "outreach",
    "visit",
)


def _clean_mni(text: str) -> str:
    return (
        text.strip()
        .replace("‘‘", '"')
        .replace("’’", '"')
        .replace("“", '"')
        .replace("”", '"')
        .replace("‘", "'")
        .replace("’", "'")
        .translate(DIGITS)
    )


def _read_pipe_file(path: Path) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if not path.is_file():
        return out
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if "|" not in line:
            continue
        parts = line.split("|", 1)
        en, mni = parts[0].strip(), _clean_mni(parts[1])
        if en and mni:
            out.append((en, mni))
    return out


def _clean_pair(en: str, mni: str) -> tuple[str, str] | None:
    en_s = " ".join(en.split()).strip()
    mni_s = " ".join(_clean_mni(mni).split()).strip()
    if not en_s or not mni_s:
        return None
    if eligible(en_s, mni_s) != "correction":
        return None
    if verify(en_s, mni_s):
        return None
    return en_s, mni_s


def collect_datasets(
    memory_db: Path | None,
    seed: int = 2026,
    val_memory_ratio: float = 0.10,
) -> dict[str, list[tuple[str, str]]]:
    """Assemble leak-free train, replay, and held-out benchmark sets."""
    val_passages: list[tuple[str, str]] = []
    val_probes: list[tuple[str, str]] = []
    val_memory: list[tuple[str, str]] = []
    train_target: list[tuple[str, str]] = []
    train_replay: list[tuple[str, str]] = []

    held_fps: set[str] = set()

    # 1. Official held-out passages + MayekGraph benchmark probes (strictly never trained on)
    for name in HELDOUT_PASSAGE_FILES:
        for en, mni in _read_pipe_file(PASSAGES_DIR / f"{name}.txt"):
            pair = _clean_pair(en, mni)
            if not pair:
                continue
            fp = fingerprint(pair[0])
            if fp not in held_fps:
                held_fps.add(fp)
                val_passages.append(pair)

    for en, mni in PROBES + DOCUMENTS:
        pair = _clean_pair(en, mni)
        if not pair:
            continue
        fp = fingerprint(pair[0])
        if fp not in held_fps:
            held_fps.add(fp)
            val_probes.append(pair)

    # 2. Load curated memory database (sentences vs short phrases)
    mem_sentences: list[tuple[str, str]] = []
    mem_phrases: list[tuple[str, str]] = []
    if memory_db and memory_db.is_file():
        con = sqlite3.connect(str(memory_db))
        try:
            for en, mni in con.execute("SELECT en, mni FROM memory ORDER BY norm ASC"):
                pair = _clean_pair(str(en), str(mni))
                if not pair:
                    continue
                fp = fingerprint(pair[0])
                if fp in held_fps:
                    continue
                wc = len(pair[0].split())
                if wc >= 4:
                    mem_sentences.append(pair)
                elif wc >= 2:
                    mem_phrases.append(pair)
        finally:
            con.close()

    # Deterministic stratified split of memory sentences into held-out val vs train/replay
    rng = random.Random(seed)
    rng.shuffle(mem_sentences)
    n_val_mem = max(40, min(200, int(len(mem_sentences) * val_memory_ratio))) if mem_sentences else 0
    for pair in mem_sentences[:n_val_mem]:
        fp = fingerprint(pair[0])
        if fp not in held_fps:
            held_fps.add(fp)
            val_memory.append(pair)

    seen_train = set(held_fps)

    # 3. Training targets: curated passages + domain lessons + balanced contrastive drills + held-in memory
    for name in TRAIN_PASSAGE_FILES:
        for en, mni in _read_pipe_file(PASSAGES_DIR / f"{name}.txt"):
            pair = _clean_pair(en, mni)
            if not pair:
                continue
            fp = fingerprint(pair[0])
            if fp not in seen_train:
                seen_train.add(fp)
                train_target.append(pair)

    # Natural curated sentences from MayekGraph linguistic rules + specialist training splits
    from mayekgraph.knowledge import RULES as MG_RULES

    for _, _, _, ex_en, ex_mni, _ in MG_RULES:
        pair = _clean_pair(ex_en, ex_mni)
        if pair and fingerprint(pair[0]) not in seen_train:
            seen_train.add(fingerprint(pair[0]))
            train_target.append(pair)

    extra_sources: list[tuple[str, str]] = []
    try:
        from academic_data import rows as acad_rows

        for split_name in ("lessons", "revision", "subjects"):
            extra_sources.extend(acad_rows(split_name))
    except Exception:
        pass
    try:
        from admin_data import rows as admin_rows

        for split_name in ("lessons", "revision", "office", "letters"):
            extra_sources.extend(admin_rows(split_name))
    except Exception:
        pass
    try:
        from medical_data import lessons as med_lessons

        extra_sources.extend(med_lessons())
    except Exception:
        pass
    try:
        from genre_data import STYLES, lines as genre_lines

        for st in STYLES:
            extra_sources.extend(genre_lines(st, "train"))
    except Exception:
        pass

    for en, mni in extra_sources:
        pair = _clean_pair(en, mni)
        if not pair:
            continue
        fp = fingerprint(pair[0])
        if fp not in seen_train:
            seen_train.add(fp)
            train_target.append(pair)

    # Cap synthetic template drills so they reinforce morphology without drowning out natural grammar/questions
    drill_pool: list[tuple[str, str]] = []
    for gen in (mp_corrections, mp_followup, mp_style):
        for en, mni in gen():
            pair = _clean_pair(en, mni)
            if pair and fingerprint(pair[0]) not in seen_train:
                drill_pool.append(pair)
    rng.shuffle(drill_pool)
    for pair in drill_pool[:320]:
        fp = fingerprint(pair[0])
        if fp not in seen_train:
            seen_train.add(fp)
            train_target.append(pair)

    # Split remaining memory sentences: 65% target supervision, 35% KL-anchored replay
    rem_mem = [p for p in mem_sentences[n_val_mem:] if fingerprint(p[0]) not in seen_train]
    split_idx = int(len(rem_mem) * 0.65)
    for pair in rem_mem[:split_idx]:
        fp = fingerprint(pair[0])
        if fp not in seen_train:
            seen_train.add(fp)
            train_target.append(pair)
    for pair in rem_mem[split_idx:]:
        fp = fingerprint(pair[0])
        if fp not in seen_train:
            seen_train.add(fp)
            train_replay.append(pair)

    # Add a bounded sample of clean 2-3 word phrases as target vocabulary coverage
    rng.shuffle(mem_phrases)
    for pair in mem_phrases[:250]:
        fp = fingerprint(pair[0])
        if fp not in seen_train:
            seen_train.add(fp)
            train_target.append(pair)

    # Fallback: if memory DB had too few replay sentences, allocate 25% of target to replay
    if len(train_replay) < 64 and len(train_target) > 128:
        rng.shuffle(train_target)
        cut_n = len(train_target) // 4
        train_replay.extend(train_target[:cut_n])
        train_target = train_target[cut_n:]

    return {
        "train_target": train_target,
        "train_replay": train_replay,
        "val_passages": val_passages,
        "val_memory": val_memory,
        "val_probes": val_probes,
    }


def encode_dataset(
    model: Rotary,
    reader: Reader,
    sp_tgt: spm.SentencePieceProcessor,
    target_pairs: list[tuple[str, str]],
    replay_pairs: list[tuple[str, str]],
) -> list[tuple[str, list[str], list[str]]]:
    samples: list[tuple[str, list[str], list[str]]] = []
    for group, pairs in (("practice", target_pairs), ("replay", replay_pairs)):
        for en, mni in pairs:
            en_cap = en[0].upper() + en[1:] if en else en
            t = sp_tgt.encode(re.sub('([꯭꯫.,!?;:()"])', r" \1 ", mni), out_type=str)
            t = [v for z in t for v in split_piece(z, model.tgt)]
            s = reader.encode(en_cap)
            if (
                1 <= len(s) <= 100
                and 1 <= len(t) <= 110
                and all(tok in model.src for tok in s)
                and all(tok in model.tgt for tok in t)
            ):
                samples.append((group, s, t))
    return samples


def _norm_eval(text: str) -> str:
    return re.sub(r"\s+([.,:;?!꯫])", r"\1", " ".join(text.translate(DIGITS).split()))


def evaluate_model(
    reader: Reader,
    engine,
    benchmarks: dict[str, list[tuple[str, str]]],
    batch_size: int = 32,
) -> dict[str, dict[str, object]]:
    report: dict[str, dict[str, object]] = {}
    t_all = time.monotonic()
    for name, pairs in benchmarks.items():
        if not pairs:
            continue
        t0 = time.monotonic()
        srcs = [en for en, _ in pairs]
        refs = [mni for _, mni in pairs]
        preds: list[str] = []
        for i in range(0, len(srcs), batch_size):
            chunk = srcs[i : i + batch_size]
            decoded = list(reader.decode(chunk, engine))
            preds.extend(text for text, _ in decoded)
        elapsed = time.monotonic() - t0
        clean_preds = [_norm_eval(p) for p in preds]
        clean_refs = [_norm_eval(r) for r in refs]
        chrf = round(sacrebleu.corpus_chrf(clean_preds, [clean_refs], word_order=2).score, 3)
        bleu = round(sacrebleu.corpus_bleu(clean_preds, [clean_refs]).score, 3)
        exact = sum(a == b for a, b in zip(clean_preds, clean_refs, strict=True))
        v_flags = sum(bool(verify(en, p)) for en, p in zip(srcs, preds, strict=True))
        g_flags = sum(bool(mayekgrammar.review(en, p)) for en, p in zip(srcs, preds, strict=True))
        empty = sum(not p.strip() for p in preds)
        report[name] = {
            "n": len(pairs),
            "chrf_pp": chrf,
            "bleu": bleu,
            "exact": exact,
            "exact_pct": round(100.0 * exact / len(pairs), 2),
            "verify_flags": v_flags,
            "grammar_flags": g_flags,
            "empty": empty,
            "seconds": round(elapsed, 2),
            "samples": [
                {"en": srcs[k], "ref": refs[k], "pred": preds[k]}
                for k in range(min(8, len(pairs)))
            ],
        }
    weights_total = sum(v["n"] for v in report.values())
    if weights_total:
        report["overall"] = {
            "n": weights_total,
            "weighted_chrf_pp": round(
                sum(v["chrf_pp"] * v["n"] for v in report.values()) / weights_total, 3
            ),
            "total_exact": sum(v["exact"] for v in report.values()),
            "total_verify_flags": sum(v["verify_flags"] for v in report.values()),
            "total_grammar_flags": sum(v["grammar_flags"] for v in report.values()),
            "total_seconds": round(time.monotonic() - t_all, 2),
        }
    return report


def run_gpu_finetune(args: argparse.Namespace) -> dict[str, object]:
    t0 = time.monotonic()
    reader_dir = args.reader.resolve()
    base_blob = (reader_dir / "model.bin").read_bytes()
    parent_delta_path = args.parent_delta.resolve() if args.parent_delta else None
    parent_blob = (
        apply_update(base_blob, parent_delta_path.read_bytes())
        if parent_delta_path and parent_delta_path.is_file()
        else base_blob
    )
    parent_sha = hashlib.sha256(parent_blob).hexdigest()

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    datasets = collect_datasets(args.memory, seed=args.seed)
    print(
        "Datasets:",
        {k: len(v) for k, v in datasets.items()},
        flush=True,
    )

    benchmarks = {
        "passages_heldout": datasets["val_passages"],
        "memory_heldout": datasets["val_memory"],
        "mayekgraph_probes": datasets["val_probes"],
    }

    reader = Reader(reader_dir, device="auto")
    sp_tgt = spm.SentencePieceProcessor(model_file=str(args.tokenizer))

    # 1. Baseline evaluation (Base 200M & Parent Champion)
    print("\n=== Evaluating Baseline Models (CTranslate2) ===", flush=True)
    base_eval = evaluate_model(reader, reader.engine, benchmarks)
    print("Base 200M overall:", base_eval.get("overall"), flush=True)

    if parent_delta_path and parent_delta_path.is_file():
        parent_eng = load_engine(reader_dir, "parent", delta_path=parent_delta_path, device="auto")
        parent_eval = evaluate_model(reader, parent_eng, benchmarks)
        del parent_eng
    else:
        parent_eval = base_eval
    print("Parent Champion overall:", parent_eval.get("overall"), flush=True)

    # 2. Load parent checkpoint into Rotary on GPU
    with tempfile.TemporaryDirectory(dir=out_dir) as tmp:
        stage_dir = Path(tmp)
        for name in ("config.json", "source_vocabulary.json", "target_vocabulary.json", "model.SRC"):
            shutil.copyfile(reader_dir / name, stage_dir / name)
        parent_bin = stage_dir / "model.bin"
        parent_bin.write_bytes(parent_blob)

        torch.manual_seed(args.seed)
        rng = random.Random(args.seed)
        model = Rotary(stage_dir, expected=parent_sha, device=args.device)
        if model.device.type == "cuda":
            torch.cuda.manual_seed_all(args.seed)
            torch.cuda.reset_peak_memory_stats(model.device)
        use_amp = bool(args.amp and model.device.type == "cuda")
        amp_dtype = preferred_amp_dtype(model.device) if use_amp else None
        scaler = torch.amp.GradScaler("cuda") if amp_dtype == torch.float16 else None

        gpu_name = (
            torch.cuda.get_device_name(0) if model.device.type == "cuda" else "CPU"
        )
        print(
            f"\n=== GPU Fine-Tuning on {model.device} ({gpu_name}) | cut={args.cut}..17 | amp={amp_dtype} ===",
            flush=True,
        )

        encoded = encode_dataset(
            model, reader, sp_tgt, datasets["train_target"], datasets["train_replay"]
        )
        n_prac = sum(1 for g, _, _ in encoded if g == "practice")
        n_rep = sum(1 for g, _, _ in encoded if g == "replay")
        print(f"Encoded training samples: {len(encoded)} (target={n_prac}, replay={n_rep})", flush=True)

        t_cache = time.monotonic()
        cache = batches(model, encoded, args.cut, batch_size=args.cache_batch, use_amp=use_amp)
        cache_sec = round(time.monotonic() - t_cache, 2)
        print(f"Frozen encoder + lower decoder cache built in {cache_sec}s", flush=True)

        params = model.trainable_params(args.cut, include_final_ln=args.tune_final_ln)
        n_params = sum(p.numel() for p in params.values())
        print(f"Trainable parameters: {n_params:,} ({len(params)} tensors)", flush=True)

        opt = torch.optim.AdamW(
            list(params.values()),
            lr=args.lr,
            betas=(0.9, 0.98),
            weight_decay=args.weight_decay,
        )

        practice_items = [r for r in cache if r[0] == "practice"]
        replay_items = [r for r in cache if r[0] == "replay"]
        bs = args.batch_size
        n_rep_batch = max(2, bs // 3)
        n_prac_batch = max(1, bs - n_rep_batch)
        steps_per_epoch = max(1, math.ceil(len(practice_items) / n_prac_batch))
        total_steps = steps_per_epoch * args.epochs
        warmup_steps = max(4, min(32, total_steps // 10))

        t_train = time.monotonic()
        step_losses: list[float] = []
        epoch_summary: list[dict[str, object]] = []
        global_step = 0

        for epoch in range(1, args.epochs + 1):
            rng.shuffle(practice_items)
            rng.shuffle(replay_items)
            ep_losses: list[float] = []
            rep_idx = 0
            for start in range(0, len(practice_items), n_prac_batch):
                prac_chunk = practice_items[start : start + n_prac_batch]
                if not prac_chunk:
                    continue
                rep_chunk = []
                for _ in range(n_rep_batch):
                    rep_chunk.append(replay_items[rep_idx % len(replay_items)])
                    rep_idx += 1
                batch = prac_chunk + rep_chunk
                global_step += 1

                # Linear warmup + cosine annealing to 10% of peak LR
                if global_step <= warmup_steps:
                    lr_now = args.lr * (global_step / warmup_steps)
                else:
                    prog = (global_step - warmup_steps) / max(1, total_steps - warmup_steps)
                    lr_now = args.lr * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * prog)))
                opt.param_groups[0]["lr"] = lr_now

                opt.zero_grad(set_to_none=True)
                with model.amp_context(use_amp):
                    loss = objective(model, batch, args.cut, args.kl)
                if scaler is not None:
                    scaler.scale(loss).backward()
                    scaler.unscale_(opt)
                    torch.nn.utils.clip_grad_norm_(
                        list(params.values()), 1.0, error_if_nonfinite=True
                    )
                    scaler.step(opt)
                    scaler.update()
                else:
                    loss.backward()
                    torch.nn.utils.clip_grad_norm_(
                        list(params.values()), 1.0, error_if_nonfinite=True
                    )
                    opt.step()

                val_loss = float(loss.item())
                ep_losses.append(val_loss)
                step_losses.append(round(val_loss, 6))

            ep_mean = round(sum(ep_losses) / max(1, len(ep_losses)), 5)
            ep_info = {
                "epoch": epoch,
                "steps": global_step,
                "mean_loss": ep_mean,
                "lr": round(opt.param_groups[0]["lr"], 8),
                "elapsed_s": round(time.monotonic() - t_train, 2),
            }
            epoch_summary.append(ep_info)
            print(f"Epoch {epoch}/{args.epochs} -> {ep_info}", flush=True)

        if model.device.type == "cuda":
            torch.cuda.synchronize(model.device)
        train_sec = round(time.monotonic() - t_train, 2)
        peak_vram_mb = (
            round(torch.cuda.max_memory_allocated(model.device) / (1024 * 1024), 1)
            if model.device.type == "cuda"
            else 0.0
        )
        print(
            f"Training finished: {global_step} steps in {train_sec}s "
            f"({round(global_step / max(train_sec, 1e-3), 1)} steps/s), peak VRAM: {peak_vram_mb} MB",
            flush=True,
        )

        # Save raw tuned int8 checkpoint
        raw_tuned_dir = stage_dir / "tuned_raw"
        model.save(raw_tuned_dir, params)
        tuned_bin = raw_tuned_dir / "model.bin"

        # Free GPU training weights before CTranslate2 WiSE-FT sweep
        del model, params, opt, cache
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        # 3. WiSE-FT weight-space interpolation sweep evaluated with real CTranslate2 int8 decoder
        print("\n=== WiSE-FT Weight-Space Ensembling Sweep ===", flush=True)
        alphas = [float(a) for a in args.alphas.split(",")]
        sweep_results: dict[str, dict[str, object]] = {}
        best_alpha = None
        best_score = -1.0
        best_delta_bytes = None
        best_eval = None

        for alpha in alphas:
            blend_bin = stage_dir / f"blend_{alpha:.2f}.bin"
            wise_ft_blend(parent_bin, tuned_bin, blend_bin, alpha=alpha)
            cand_bytes = blend_bin.read_bytes()
            delta_bytes = make_update(base_blob, cand_bytes)
            if apply_update(base_blob, delta_bytes) != cand_bytes:
                raise RuntimeError(f"Delta round-trip failed for alpha={alpha}")
            delta_file = out_dir / f"candidate_alpha_{alpha:.2f}.delta"
            delta_file.write_bytes(delta_bytes)

            eng = load_engine(reader_dir, f"alpha-{alpha:.2f}", delta_path=delta_file, device="auto")
            ev = evaluate_model(reader, eng, benchmarks)
            del eng

            ov = ev["overall"]
            score = float(ov["weighted_chrf_pp"])
            sweep_results[f"{alpha:.2f}"] = {
                "alpha": alpha,
                "delta_bytes": len(delta_bytes),
                "delta_sha256": hashlib.sha256(delta_bytes).hexdigest(),
                "evaluation": ev,
            }
            print(
                f"  alpha={alpha:.2f} | weighted chrF++={score:.3f} | "
                f"passages={ev['passages_heldout']['chrf_pp']:.3f} | "
                f"memory={ev['memory_heldout']['chrf_pp']:.3f} | "
                f"probes={ev['mayekgraph_probes']['chrf_pp']:.3f} | "
                f"exact={ov['total_exact']}/{ov['n']} | "
                f"verify_flags={ov['total_verify_flags']} | "
                f"delta={len(delta_bytes)/1e6:.2f} MB",
                flush=True,
            )
            if score > best_score:
                best_score = score
                best_alpha = alpha
                best_delta_bytes = delta_bytes
                best_eval = ev

    assert best_delta_bytes is not None and best_alpha is not None and best_eval is not None
    best_delta_path = out_dir / "best.delta"
    best_delta_path.write_bytes(best_delta_bytes)

    parent_score = float(parent_eval["overall"]["weighted_chrf_pp"])
    improved = best_score > parent_score

    report = {
        "hardware": {
            "device": str(args.device),
            "gpu_name": gpu_name,
            "torch": torch.__version__,
            "cuda_version": torch.version.cuda,
            "amp": str(amp_dtype),
            "peak_vram_mb": peak_vram_mb,
        },
        "config": {
            "cut": args.cut,
            "tune_final_ln": args.tune_final_ln,
            "epochs": args.epochs,
            "batch_size": args.batch_size,
            "lr": args.lr,
            "kl": args.kl,
            "weight_decay": args.weight_decay,
            "seed": args.seed,
            "trainable_params": n_params,
            "parent_delta": str(parent_delta_path) if parent_delta_path else None,
            "parent_sha256": parent_sha,
        },
        "datasets": {k: len(v) for k, v in datasets.items()},
        "timing": {
            "cache_seconds": cache_sec,
            "train_seconds": train_sec,
            "steps": global_step,
            "steps_per_sec": round(global_step / max(train_sec, 1e-3), 2),
            "total_seconds": round(time.monotonic() - t0, 2),
        },
        "training_curve": {
            "loss_start": step_losses[0] if step_losses else None,
            "loss_end": step_losses[-1] if step_losses else None,
            "epochs": epoch_summary,
        },
        "baseline_base200m": base_eval,
        "baseline_parent": parent_eval,
        "wise_ft_sweep": sweep_results,
        "best": {
            "alpha": best_alpha,
            "delta_path": str(best_delta_path),
            "delta_bytes": len(best_delta_bytes),
            "delta_sha256": hashlib.sha256(best_delta_bytes).hexdigest(),
            "weighted_chrf_pp": best_score,
            "delta_vs_parent": round(best_score - parent_score, 3),
            "improved_over_parent": improved,
            "evaluation": best_eval,
        },
    }
    report_path = out_dir / "gpu_finetune_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved best delta to {best_delta_path} and full report to {report_path}", flush=True)
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reader", type=Path, default=ROOT / ".work" / "reader")
    ap.add_argument("--parent-delta", type=Path, default=ROOT / ".work" / "reader" / "fiction.delta")
    ap.add_argument("--tokenizer", type=Path, default=ROOT / ".work" / "model.TGT")
    ap.add_argument("--memory", type=Path, default=ROOT / ".work" / "personal" / "desktop_memory.sqlite")
    ap.add_argument("--out", type=Path, default=ROOT / ".work" / "gpu-finetune")
    ap.add_argument("--device", default="auto")
    ap.add_argument("--amp", action="store_true", default=True)
    ap.add_argument("--no-amp", dest="amp", action="store_false")
    ap.add_argument("--cut", type=int, default=12, help="First trainable decoder layer (0..17; 12=6 layers, 15=3 layers)")
    ap.add_argument("--tune-final-ln", action="store_true", default=False)
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--batch-size", type=int, default=24)
    ap.add_argument("--cache-batch", type=int, default=64)
    ap.add_argument("--lr", type=float, default=3.5e-5)
    ap.add_argument("--kl", type=float, default=0.35)
    ap.add_argument("--weight-decay", type=float, default=0.01)
    ap.add_argument("--alphas", default="0.35,0.50,0.65,0.80,1.00")
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()
    run_gpu_finetune(args)


if __name__ == "__main__":
    main()
