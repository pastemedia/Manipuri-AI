"""Adjust first-word choices on missed teaching items with a small embedding update."""

import argparse
import json
import shutil
from hashlib import sha256
from pathlib import Path

import torch
from medical_data import OUT
from registers import polish
from rotary import Rotary
from score_medical import checkpoint, save
from train_genre import encode_pairs


def fit(step, spm, max_steps):
    if max_steps < 1:
        raise ValueError("Expected a positive step count")
    torch.set_num_threads(2)
    folder = checkpoint(step)
    model = Rotary(folder, (folder / "ready").read_text())
    groups = json.loads((OUT / f"step-{step}.json").read_bytes())
    rows = [
        (en, ref, polish(en, out, "medical"))
        for group in groups.values()
        for en, ref, out in group["items"]
    ]
    samples = [("practice", en, ref) for en, ref, out in rows]
    data, index = encode_pairs(model, spm, samples)
    # Adjust only rows where the opening word differs after the normal script cleanup.
    hard = [
        i for i, (_, ref, out) in enumerate(rows) if out.split()[:1] != ref.split()[:1]
    ]
    if not hard:
        raise ValueError("No missed first words to practice")
    name = "decoder/embeddings/weight"
    weight = model.w[name]
    features = []
    with torch.no_grad():
        for i in range(0, len(data), 16):
            batch = data[i : i + 16]
            x, y = model.ids([s for k, s, t in batch], [[t[0]] for k, s, t in batch])
            _, _, h, _ = model.frozen(x, y[:, :2], 18)
            features.append(model.norm(h[:, 0], "decoder/layer_norm"))
    hidden = torch.cat(features)
    labels = torch.tensor([model.tgt[t[0]] for k, s, t in data])
    selected = labels[hard].unique()
    if any(i <= 3 for i in selected):
        raise ValueError("Reserved token")
    param = weight[selected].clone().requires_grad_()
    opt = torch.optim.SGD([param], lr=0.001)
    trace = []
    for n in range(1, max_steps + 1):
        opt.zero_grad(set_to_none=True)
        logits = hidden @ weight.index_copy(0, selected, param).T
        costs = torch.nn.functional.cross_entropy(logits, labels, reduction="none")
        loss = costs[hard].mean() + costs.mean()
        scores = logits[hard].detach().clone()
        wanted = scores.gather(1, labels[hard, None]).squeeze(-1)
        scores.scatter_(1, labels[hard, None], -torch.inf)
        gap = (wanted - scores.max(-1).values).min().item()
        trace.append({"iteration": n, "loss": loss.item(), "margin": gap})
        if gap >= 1.25:
            break
        loss.backward()
        torch.nn.utils.clip_grad_norm_([param], 1.0, error_if_nonfinite=True)
        opt.step()
    dest = OUT / str(step + len(trace) - (gap >= 1.25))
    if dest == folder:
        raise ValueError("The opening scores already agree")
    dest.mkdir(exist_ok=True, parents=True)
    for f in (
        "model.SRC",
        "config.json",
        "model.bin",
        "target_vocabulary.json",
        "source_vocabulary.json",
    ):
        shutil.copyfile(folder / f, dest / f)
    # Keep all untouched quantized rows and scale bytes identical.
    offset, length = model.loc[name]
    scale_offset, scale_length = model.loc[name + "_scale"]
    if length != weight.numel() or scale_length != weight.shape[0] * 4:
        raise ValueError("Unexpected tensor format")
    with (dest / "model.bin").open("r+b") as fd:
        for j, w in zip(selected.tolist(), param.detach(), strict=True):
            scale = 127.0 / w.abs().max().clamp_min(1e-9)
            fd.seek(offset + j * weight.size(1))
            fd.write(
                (w * scale).round().clamp(-127, 127).to(torch.int8).numpy().tobytes()
            )
            fd.seek(scale_offset + j * 4)
            fd.write(scale.numpy().tobytes())
    digest = sha256((dest / "model.bin").read_bytes()).hexdigest()
    (dest / "ready").write_text(digest)
    label = "vocab" if step == 1344 else f"vocab-{step}"
    save(label + "-index", index)
    save(
        label + "-trace",
        {
            "parent": step,
            "step": int(dest.name),
            "sha256": digest,
            "indices": selected.tolist(),
            "trace": trace,
        },
    )
    print(
        "Saved",
        dest.name,
        "from",
        step,
        "with",
        len(selected),
        "rows",
        trace[-1],
        flush=True,
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("spm", type=Path)
    ap.add_argument("--step", default=1344, type=int)
    ap.add_argument("--max-steps", type=int, default=32)
    args = ap.parse_args()
    fit(args.step, args.spm, args.max_steps)
