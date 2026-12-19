"""Use attributable parallel text, never optimise on raw predictions."""

import itertools
import json
import random
import re
import struct
from hashlib import sha256
from pathlib import Path

from feedback import eligible, template

from .knowledge import cues
from .store import digest, key, norm

MEMORY = "7e669caa606007373899a13bf03473a2393c4ba39d7c14b3a104c7520fb4ef39"
ORIGIN = "AI4Bharat BPCC-H Daily and Wiki · Mayek round4 train memory · https://huggingface.co/datasets/ai4bharat/BPCC"


def fingerprint(text):
    return sha256(template(text).encode()).hexdigest()


def memory_rows(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != MEMORY:
        raise ValueError("Expected the pinned BPCC training memory")
    package = json.loads(raw[8 : 8 + struct.unpack_from("<I", raw, 4)[0]])
    if package["feedback_pairs"] != 0:
        raise ValueError("Unverified memory")
    return package["memory"]


def corpus_graph(g, model, blocked):
    src = g.register(ORIGIN, "CC-BY-4.0", MEMORY)
    rules = {
        r[0]: r[1]
        for r in g.db.execute(
            "SELECT key,id FROM node WHERE kind='rule' AND status='supplied'"
        )
    }
    seen = set(blocked)
    for i, (x, y) in enumerate(memory_rows(model).items(), 1):
        h = fingerprint(x)
        if (
            h in seen
            or eligible(x, y) != "correction"
            or not 4 <= len(x.split()) <= 24
            or len(y) > 210
            or not y.endswith(("꯫", "?", ".", "!"))
        ):
            continue
        seen.add(h)
        node = g.add(
            src,
            i,
            "example",
            x,
            y,
            {"origin": "human-corpus", "group": "bpcc/" + str((i - 1) // 32)},
            status="corpus",
            confidence=0.9,
        )
        for cue in cues(x):
            if cue in rules:
                # The sentence is from BPCC. The link is a sampling hint only.
                g.link(rules[cue], "candidate_cue", node)
    g.changed()


def stage_error(
    g,
    en,
    incorrect,
    corrected,
    category,
    explanation,
    model,
    severity,
    related=(),
    rules=(),
    origin="human-corrected",
    group="",
):
    if (
        eligible(en, corrected) != "correction"
        or not incorrect.strip()
        or norm(incorrect) == norm(corrected)
    ):
        raise ValueError("Provide a distinct, aligned correction")
    if not all([model, explanation, severity]):
        raise ValueError("Missing error evidence")
    attrs = {
        "en": en,
        "incorrect": incorrect,
        "explanation": explanation,
        "model": model,
        "category": category,
        "severity": severity,
        "rules": list(rules),
        "related": list(related),
        "origin": origin,
        "group": group or fingerprint(en),
    }
    source = g.register(
        "Local correction queue", "authorised-local", digest([en, corrected, attrs])
    )
    n = g.add(source, 1, "error", en, corrected, attrs)
    for r in related:
        g.link(n, "relates_to", g.get(r)["id"])
    for r in rules:
        for rule in g.lookup(r, "rule"):
            g.link(n, "violates", rule["id"])
    g.changed()
    return n


def distil(g, source, baseline, assisted, model, reason, category, group):
    """Queue only. A separate human decision is required for every pair."""
    return stage_error(
        g,
        source,
        baseline,
        assisted,
        category,
        reason,
        model,
        "review",
        rules=list(cues(source)),
        origin="graph-proposal",
        group=group,
    )


def reviewed(g):
    for (
        row
    ) in g.db.execute("""SELECT n.id,n.key,n.value,n.attrs,n.kind,n.source FROM node n
        WHERE kind IN ('example','error') AND status='verified'
        AND EXISTS(SELECT 1 FROM review v WHERE v.node=n.id AND v.decision='verified') ORDER BY id"""):
        attrs = json.loads(row["attrs"])
        if eligible(row["key"], row["value"]) != "correction":
            continue
        yield {
            "id": row["id"],
            "en": attrs.get("en", row["key"]),
            "mni": row["value"],
            "origin": attrs.get("origin", "human-verified"),
            "group": attrs.get("group") or row["source"],
            "source": row["source"],
            "rejected": attrs.get("incorrect"),
            "family": attrs.get("family", ""),
            "context": attrs.get("context", ""),
            "category": attrs.get("category", "parallel"),
        }


def protected_groups(g, blocked, exclude_groups):
    """Keep linked documents and contrast families together, even before review."""
    from collections import defaultdict, deque

    denied = set(exclude_groups)
    links = defaultdict(set)
    for row in g.db.execute(
        """SELECT key,source,attrs FROM node WHERE kind IN ('example','error')
           AND status NOT IN ('corpus','supplied')"""
    ):
        data = json.loads(row["attrs"])
        group = data.get("group") or row["source"]
        family = data.get("family")
        if family:
            links[group].add(("family", family))
            links[("family", family)].add(group)
        if fingerprint(row["key"]) in blocked:
            denied.add(group)
    queue = deque(denied)
    while queue:
        for neighbour in links.get(queue.popleft(), ()):
            if neighbour not in denied:
                denied.add(neighbour)
                queue.append(neighbour)
    return denied


def allowed_reviews(g, blocked, exclude_groups=()):
    denied = protected_groups(g, blocked, exclude_groups)
    return [
        x
        for x in reviewed(g)
        if x["group"] not in denied and fingerprint(x["en"]) not in blocked
    ]


def export_reviews(g, blocked):
    """Export reviewed preferences, context and related contrast sets for audit."""
    from collections import defaultdict

    families = defaultdict(list)
    for row in allowed_reviews(g, blocked):
        kind = (
            "context"
            if row["context"]
            else "preference"
            if row["rejected"]
            else "parallel"
        )
        yield dict(row, kind=kind)
        if row["family"]:
            families[row["family"]].append(row)
    for name, items in families.items():
        if len(items) > 1:
            yield {
                "kind": "contrast_set",
                "family": name,
                "items": [x["id"] for x in items],
            }


def training_rows(
    g, blocked, *, count=128, seed=615, exclude_groups=(), replay_factor=1
):
    human = allowed_reviews(g, blocked, exclude_groups)
    denied = set(exclude_groups)
    # Priority goes to reviewed corrections of recurring failure types.
    from collections import Counter

    freq = Counter(x["category"] for x in human)
    human.sort(key=lambda x: (not x["rejected"], -freq[x["category"]], x["id"]))
    targets = {}
    for row in human:
        targets.setdefault(key(row["en"]), set()).add(row["mni"])
    seen = set(blocked)
    accepted = 0
    for row in human:
        if accepted >= count:
            break
        h = fingerprint(row["en"])
        if (
            row["group"] in denied
            or h in seen
            or len(targets[key(row["en"])]) != 1
            or row["context"]
        ):
            continue
        seen.add(h)
        accepted += 1
        yield dict(row, kind="practice")
    pools = {}
    for category in (
        "negative_question",
        "negative",
        "question",
        "modal",
        "embedded",
        "condition",
        "past",
        "replay",
    ):
        if category == "replay":
            sql = "SELECT id,key,value,attrs FROM node WHERE source=? AND status='corpus' AND kind='example' ORDER BY id"
            params = (digest([ORIGIN, "CC-BY-4.0", MEMORY]),)
        else:
            sql = """SELECT n.id,n.key,n.value,n.attrs FROM node n JOIN edge e ON e.b=n.id
            JOIN node r ON r.id=e.a WHERE r.kind='rule' AND r.key=? AND e.rel='candidate_cue'
            AND n.source=? AND n.status='corpus' ORDER BY n.id"""
            params = (category, digest([ORIGIN, "CC-BY-4.0", MEMORY]))
        pool = list(g.db.execute(sql, params))
        random.Random(f"{seed}-{category}").shuffle(pool)
        pools[category] = pool
    for replay in [False, True]:
        types = [c for c in pools if (c == "replay") == replay]
        used = 0 if replay else accepted
        budget = count * replay_factor if replay else count
        while used < budget and any(pools[c] for c in types):
            for category in types:
                if not pools[category] or used >= budget:
                    continue
                node, x, y, attrs = pools[category].pop()
                h = fingerprint(x)
                group = json.loads(attrs)["group"]
                if h in seen or group in denied or x in targets:
                    continue
                seen.add(h)
                yield {
                    "id": node,
                    "en": x,
                    "mni": y,
                    "kind": "replay" if replay else "practice",
                    "category": category,
                    "origin": "human-corpus",
                    "group": group,
                }
                used += 1


def _seq_logprob(model, mem, h, y, lengths, cut):
    import torch

    dev = mem.device
    valid = y.ne(1)
    m = torch.arange(mem.size(1), device=dev)[None, :] < lengths.to(dev)[:, None]
    logits = model.logits((mem, m[:, None, None, :], h, y), cut)
    lp = logits.float().log_softmax(-1).gather(-1, y.unsqueeze(-1)).squeeze(-1)
    return (lp * valid).sum(1) / valid.sum(1).clamp_min(1)


def preference_batches(model, pairs, cut, use_amp=False):
    """Cache frozen activations and reference mean log-probs for (chosen, rejected) pairs."""
    import torch

    dev = getattr(model, "device", torch.device("cpu"))
    bs = 32 if dev.type == "cuda" else 8
    result = []
    with torch.no_grad():
        for start in range(0, len(pairs), bs):
            chunk = pairs[start : start + bs]
            src = [s for s, _, _ in chunk]
            chosen = [c for _, c, _ in chunk]
            rejected = [r for _, _, r in chunk]
            xs_c, ys_c = model.ids(src, chosen)
            xs_r, ys_r = model.ids(src, rejected)
            with model.amp_context(use_amp):
                cache_c = model.frozen(xs_c, ys_c, cut)
                cache_r = model.frozen(xs_r, ys_r, cut)
                lens = torch.tensor([len(s) + 1 for s in src], device=dev)
                ref_c = _seq_logprob(model, cache_c[0], cache_c[2], cache_c[3], lens, cut)
                ref_r = _seq_logprob(model, cache_r[0], cache_r[2], cache_r[3], lens, cut)
            mem_c = cache_c[0].float().cpu()
            hc_all = cache_c[2].float().cpu()
            yc_all = cache_c[3].cpu()
            hr_all = cache_r[2].float().cpu()
            yr_all = cache_r[3].cpu()
            for j, (s, c, r) in enumerate(chunk):
                sl = len(s) + 1
                nc, nr = len(c) + 1, len(r) + 1
                result.append(
                    (
                        mem_c[j, :sl].clone(),
                        hc_all[j, :nc].clone(),
                        yc_all[j, :nc].clone(),
                        ref_c[j].item(),
                        hr_all[j, :nr].clone(),
                        yr_all[j, :nr].clone(),
                        ref_r[j].item(),
                    )
                )
    return result


def dpo_objective(model, pref_batch, cut, beta=0.1, device=None):
    """Length-normalized Direct Preference Optimization loss on approved (chosen, rejected) pairs."""
    import torch
    from torch.nn import functional as F

    pad = torch.nn.utils.rnn.pad_sequence
    dev = device or getattr(model, "device", None) or pref_batch[0][0].device
    nb = dev.type == "cuda"
    mem = pad([r[0] for r in pref_batch], batch_first=True, padding_value=0).to(dev, non_blocking=nb)
    lens = torch.tensor([r[0].size(0) for r in pref_batch], device=dev)
    hc = pad([r[1] for r in pref_batch], batch_first=True, padding_value=0).to(dev, non_blocking=nb)
    yc = pad([r[2] for r in pref_batch], batch_first=True, padding_value=1).to(dev, non_blocking=nb)
    ref_c = torch.tensor([r[3] for r in pref_batch], dtype=torch.float32, device=dev)
    hr = pad([r[4] for r in pref_batch], batch_first=True, padding_value=0).to(dev, non_blocking=nb)
    yr = pad([r[5] for r in pref_batch], batch_first=True, padding_value=1).to(dev, non_blocking=nb)
    ref_r = torch.tensor([r[6] for r in pref_batch], dtype=torch.float32, device=dev)
    pi_c = _seq_logprob(model, mem, hc, yc, lens, cut)
    pi_r = _seq_logprob(model, mem, hr, yr, lens, cut)
    margin = (pi_c - ref_c) - (pi_r - ref_r)
    return F.softplus(-beta * margin).mean()


def tune(
    graph,
    parent,
    tokenizer,
    out,
    blocked,
    count=128,
    seed=615,
    epochs=2,
    lr=1.5e-5,
    conservative=False,
    verify_pairs=False,
    extra=(),
    dpo_beta=0.0,
    device="auto",
    use_amp=True,
    cut=None,
    kl=None,
    batch_size=16,
    cosine=False,
):
    """GPU/CPU fine-tuning experiment. Never install or overwrite an existing checkpoint."""
    import math
    import shutil
    import tempfile

    import torch
    from adapt_reader import PARENT, batches, objective
    from corpus import DIGITS
    from reader_update import apply_update, make_update
    from rotary import Rotary, preferred_amp_dtype
    from train_genre import encode_pairs

    if not 1 <= epochs <= 20 or not 1 <= count <= 20000 or not 0 < lr <= 0.0005:
        raise ValueError("Training budget out of range")
    if not 0.0 <= dpo_beta <= 2.0:
        raise ValueError("DPO beta out of range")
    default_cut, default_kl, replay_factor = (17, 1.0, 2) if conservative else (15, 0.2, 1)
    cut = default_cut if cut is None else cut
    kl = default_kl if kl is None else kl
    if not 0 <= cut <= 17:
        raise ValueError("Decoder cut layer must be in 0..17")
    rows = list(
        training_rows(
            graph, blocked, count=count, seed=seed, replay_factor=replay_factor
        )
    )
    if extra:
        excluded = {fingerprint(r["en"]) for r in extra}
        if excluded & blocked:
            raise ValueError("Protected web pair")
        rows = list(extra) + [r for r in rows if fingerprint(r["en"]) not in excluded]
    if verify_pairs:
        from mayekverify import verify

        rows = [row for row in rows if not verify(row["en"], row["mni"])]
    if not any(r["kind"] == "replay" for r in rows) or not any(
        r["kind"] in ("practice", "correction") for r in rows
    ):
        raise ValueError("Need both targeted data and general replay")
    blob = (PARENT / "model.bin").read_bytes()
    start = apply_update(blob, parent.read_bytes()) if parent else blob
    base = sha256(start).hexdigest()
    torch.manual_seed(seed)
    rng = random.Random(seed)
    out.mkdir(exist_ok=False, parents=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        src = Path(tmp)
        for name in (
            "source_vocabulary.json",
            "target_vocabulary.json",
            "config.json",
            "model.SRC",
        ):
            shutil.copyfile(PARENT / name, src / name)
        (src / "model.bin").write_bytes(start)
        del start
        model = Rotary(src, base, device=device)
        if model.device.type == "cpu":
            torch.set_num_threads(2)
        else:
            torch.cuda.manual_seed_all(seed)
        amp_on = bool(use_amp and model.device.type == "cuda")
        scaler = (
            torch.amp.GradScaler("cuda")
            if amp_on and preferred_amp_dtype(model.device) == torch.float16
            else None
        )
        # Preserve all bytes outside the selected decoder layers.
        params = model.trainable_params(cut)
        samples = [
            (
                "replay" if r["origin"] == "human-corpus" else r["kind"],
                r["en"][0].upper() + r["en"][1:],
                r["mni"].translate(DIGITS),
            )
            for r in rows
        ]
        tokens, idx = encode_pairs(model, tokenizer, samples)
        kinds = {fingerprint(row["en"]): row["kind"] for row in rows}
        idx = [[kinds[h], h] for _, h in idx]
        tokens = [
            (kind, x, y) for (kind, _), (_, x, y) in zip(idx, tokens, strict=True)
        ]
        row_kinds = {row[0] for row in idx}
        if "replay" not in row_kinds or not ({"practice", "correction"} & row_kinds):
            raise ValueError("Missing replay after tokenization")
        with torch.no_grad():
            cache = batches(model, tokens, cut, use_amp=amp_on)
        pref_cache = []
        if dpo_beta > 0:
            pref_rows = [
                r
                for r in export_reviews(graph, blocked)
                if r.get("kind") == "preference" and r.get("rejected")
            ]
            if pref_rows:
                chosen_toks, _ = encode_pairs(
                    model,
                    tokenizer,
                    [
                        (
                            "practice",
                            r["en"][0].upper() + r["en"][1:],
                            r.get("chosen", r["mni"]).translate(DIGITS),
                        )
                        for r in pref_rows
                    ],
                )
                rejected_toks, _ = encode_pairs(
                    model,
                    tokenizer,
                    [
                        ("practice", r["en"][0].upper() + r["en"][1:], r["rejected"].translate(DIGITS))
                        for r in pref_rows
                    ],
                )
                by_src = {tuple(x): y for _, x, y in rejected_toks}
                pref_pairs = [
                    (x, y, by_src[tuple(x)])
                    for _, x, y in chosen_toks
                    if tuple(x) in by_src and y != by_src[tuple(x)]
                ]
                if pref_pairs:
                    pref_cache = preference_batches(model, pref_pairs, cut, use_amp=amp_on)
        opt = torch.optim.AdamW(
            list(params.values()), lr=lr, betas=(0.9, 0.98), weight_decay=0.01
        )
        losses = []
        correction_boost = [r for r in cache if r[0] == "correction"]
        bs = max(1, int(batch_size))
        total_steps = max(
            1, epochs * math.ceil((len(cache) + len(correction_boost)) / bs)
        )
        step_idx = 0
        for _ in range(epochs):
            epoch_cache = cache + correction_boost
            batches_ep = []
            bucket = bs * 4
            for i in range(0, len(epoch_cache), bucket):
                part = epoch_cache[i : i + bucket]
                rng.shuffle(part)
                batches_ep.extend(part[j : j + bs] for j in range(0, len(part), bs))
            rng.shuffle(batches_ep)
            for batch in batches_ep:
                step_idx += 1
                if cosine:
                    warmup = max(1, min(16, total_steps // 10))
                    if step_idx <= warmup:
                        lr_now = lr * (step_idx / warmup)
                    else:
                        prog = (step_idx - warmup) / max(1, total_steps - warmup)
                        lr_now = lr * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * prog)))
                    opt.param_groups[0]["lr"] = lr_now
                opt.zero_grad(set_to_none=True)
                with model.amp_context(amp_on):
                    loss = objective(model, batch, cut, kl)
                    if pref_cache:
                        pref_sample = rng.sample(pref_cache, min(4, len(pref_cache)))
                        loss = loss + 0.5 * dpo_objective(model, pref_sample, cut, dpo_beta)
                if scaler is not None:
                    scaler.scale(loss).backward()
                    scaler.unscale_(opt)
                    torch.nn.utils.clip_grad_norm_(
                        list(params.values()), 1, error_if_nonfinite=True
                    )
                    scaler.step(opt)
                    scaler.update()
                else:
                    loss.backward()
                    torch.nn.utils.clip_grad_norm_(
                        list(params.values()), 1, error_if_nonfinite=True
                    )
                    opt.step()
                losses.append(round(loss.item(), 6))
        model.save(src / "out", params)
        result = (src / "out" / "model.bin").read_bytes()
        delta = make_update(blob, result)
        if apply_update(blob, delta) != result:
            raise ValueError("Failed round trip")
        report = {
            "parent": base,
            "checkpoint": sha256(result).hexdigest(),
            "delta": sha256(delta).hexdigest(),
            "device": str(model.device),
            "gpu_name": (
                torch.cuda.get_device_name(0) if model.device.type == "cuda" else None
            ),
            "amp": amp_on,
            "graph_revision": graph.revision,
            "dataset": digest(rows),
            "seed": seed,
            "epochs": epochs,
            "lr": lr,
            "kl": kl,
            "cut": cut,
            "batch_size": bs,
            "target_budget": count,
            "replay_factor": replay_factor,
            "skipped": len(rows) - len(tokens),
            "graph_digest": sha256(graph.path.read_bytes()).hexdigest(),
            "tokenizer": sha256(tokenizer.read_bytes()).hexdigest(),
            "parameters": sum(p.numel() for p in params.values()),
            "dpo_beta": dpo_beta,
            "preference_pairs": len(pref_cache),
            "train": idx,
            "steps": len(losses),
            "losses": losses,
            "torch": torch.__version__,
            "status": "experimental",
        }
        (out / "run.json").write_text(json.dumps(report, indent=1))
        (out / "candidate.delta").write_bytes(delta)
        return report


def mine(g, minimum=8):
    """Discover phrase associations in pinned human translations, pending verification."""
    from collections import Counter, defaultdict

    from .knowledge import LEX

    if minimum < 2:
        raise ValueError("Need multiple independent examples")
    counts = defaultdict(Counter)
    evidence = defaultdict(list)
    totals = Counter()
    src = digest([ORIGIN, "CC-BY-4.0", MEMORY])
    for row in g.db.execute(
        "SELECT id,key,value FROM node WHERE kind='example' AND source=? AND status='corpus' ORDER BY id",
        (src,),
    ):
        words = set(re.findall("[a-z]+", row["key"]))
        tokens = re.findall("[ꯀ-ꯪ꯭]+", row["value"])
        pairs = set(itertools.pairwise(tokens))
        for word in words & LEX.keys():
            totals[word] += 1
            for a, b in pairs:
                if not (a.startswith(LEX[word]) or b.startswith(LEX[word])):
                    continue
                phrase = a + " " + b
                counts[word][phrase] += 1
                if len(evidence[word, phrase]) < 4:
                    evidence[word, phrase].append(row["id"])
    found = 0
    for word in sorted(counts):
        for phrase, num in sorted(counts[word].items()):
            if num < minimum:
                continue
            ids = evidence[word, phrase]
            n = g.add(
                src,
                0,
                "pattern",
                word,
                phrase,
                {
                    "origin": "mined",
                    "count": num,
                    "total": totals[word],
                    "examples": ids,
                    "cues": [word],
                },
            )
            for e in ids:
                g.link(n, "attested_in", e)
            found += 1
    if found:
        g.changed()
    return found


def queue_document(g, folder, mode, text):
    """Record graph suggestions as proposals without modifying accepted data."""
    from practice import Practice

    engine = Practice(mode, folder)
    baseline = list(engine.stream(text))
    engine.graph = g
    engine.level = "4"
    group = digest(text)
    model = mode + "@" + sha256((folder / (mode + ".delta")).read_bytes()).hexdigest()
    counts = {"proposals": 0, "ineligible": 0}
    for a, b in zip(baseline, engine.stream(text), strict=True):
        if a[0] != b[0]:
            raise ValueError("Translation units changed")
        if a[1] == b[1]:
            continue
        if eligible(a[0], b[1]) != "correction":
            counts["ineligible"] += 1
            continue
        category = (
            "MORPHOLOGY_ERROR" if "graph inflection" in b[3] else "SEMANTIC_ERROR"
        )
        distil(g, a[0], a[1], b[1], model, b[3], category, group)
        counts["proposals"] += 1
    return counts
