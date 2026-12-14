"""Paired local context experiment. Never train on the diagnostics or PAWS."""

import argparse
import json
import random
import re
import statistics
import time
from collections import Counter
from hashlib import sha256
from pathlib import Path

from practice import Practice

from .bench import evaluate, sets
from .context_cases import CONFIRM, CONTROLS, CUES, FRESH, IDIOMS, SWAPS, VERBS
from .context_pack import ContextPack
from .store import Graph

PAWS_SHA = "ae342ff12bb84b84b95f468abf5db6cb7c7bd578271299fe9c99be75b8132f4d"


def paws(path):
    """Replicate the pilot's stratified PAWS-Wiki labeled_final test sample."""
    import pyarrow.parquet as pq

    if sha256(path.read_bytes()).hexdigest() != PAWS_SHA:
        raise ValueError("Expected the pinned PAWS-Wiki test file")
    eligible = {0: [], 1: []}
    for row in pq.read_table(path).to_pylist():
        a, b = (
            re.findall(r"\b\w+\b", row[k].lower()) for k in ("sentence1", "sentence2")
        )
        if 5 <= len(a) <= 12 and a != b and Counter(a) == Counter(b):
            eligible[row["label"]].append(row)
    return [
        row
        for label, n in ((0, 50), (1, 20))
        for row in random.Random(615).sample(eligible[label], n)
    ]


def misses(cases, outputs):
    return [
        i
        for i, ((en, required, forbidden), text) in enumerate(
            zip(cases, outputs, strict=True), 1
        )
        if not all(x in text for x in required)
        or any(x in text for x in forbidden)
        or text.count("?") != en.count("?")
    ]


def report(rows, ids, retries):
    result = {}
    for suite, record in rows.items():
        out = [v[0] for v in record["rows"]]
        stats = record["stats"]
        info = {
            k: stats[k]
            for k in ("n", "warnings", "question_count_mismatch", "chrf++", "bleu")
            if k in stats
        }
        if suite == "probes":
            info["matched"] = len(stats["cue_hits"])
        if suite in ("cues", "fresh"):
            info["misses"] = misses(CUES if suite == "cues" else FRESH, out)
        if suite in ("paws0", "paws1", "swaps"):
            info["identical_pairs"] = [
                idx
                for idx, a, b in zip(ids[suite], out[::2], out[1::2], strict=True)
                if a == b
            ]
        result[suite] = info
    result["retries"] = len(retries)
    return result


def benchmark(folder, graph, pack, paws_file, destination):
    sample = paws(paws_file)
    tests = sets()
    for label, pairs in (("idioms", IDIOMS), ("verbs", VERBS)):
        tests[label] = [(x, t) for a, b, c, d in pairs for x, t in ((b, a), (d, c))]
    tests["swaps"] = [
        (form.format(a, b), a)
        for form in SWAPS
        for a, b in (("Tomba", "Mani"), ("Mani", "Tomba"))
    ]
    ids = {"swaps": list(range(1, len(SWAPS) + 1))}
    for label in (0, 1):
        name = f"paws{label}"
        rows = [r for r in sample if r["label"] == label]
        tests[name] = [(r[k], "") for r in rows for k in ("sentence1", "sentence2")]
        ids[name] = [r["id"] for r in rows]
    tests["cues"] = [(x, "") for x, _, _ in CUES]
    tests["fresh"] = [(x, "") for x, _, _ in FRESH]
    tests["controls"] = [(x, "") for x in CONTROLS]
    destination.mkdir(exist_ok=False)
    doc = Practice("fiction", folder)
    normal = doc.engine.hypotheses
    cache = {}
    retries = []

    def shared(xs, engine):
        # Reuse identical original beams so sampling, batching and numerical
        # variation cannot change the comparison. Never time cached calls.
        key = tuple(xs)
        if key not in cache:
            cache[key] = normal(xs, engine)
        return cache[key]

    doc.engine.hypotheses = shared

    def retry(prompt):
        then = time.perf_counter()
        doc.engine.hypotheses = normal
        try:
            return Practice.alternatives(doc, prompt)
        finally:
            retries.append(1000 * (time.perf_counter() - then))
            doc.engine.hypotheses = shared

    results = {}
    stats = {}
    for mode in ("beta3", "graph", "selection", "context"):
        doc.graph = None if mode == "beta3" else graph
        doc.context_pack = pack if mode in ("selection", "context") else None
        doc.alternatives = retry if mode == "context" else None
        results[mode] = evaluate(doc, tests)
        stats[mode] = report(results[mode], ids, retries)
        print(mode, flush=True)
    summary = {
        "results": stats,
        "ids": ids,
        "median_extra_decode_ms": round(statistics.median(retries), 2)
        if retries
        else None,
    }
    changes = {}
    with (destination / "review.jsonl").open("x", encoding="utf8") as fh:
        for suite, sources in tests.items():
            changes[suite] = 0
            for i, (en, hint) in enumerate(sources):
                compared = {k: r[suite]["rows"][i] for k, r in results.items()}
                changes[suite] += int(compared["graph"][0] != compared["context"][0])
                if suite not in (
                    "Gen",
                    "Conv",
                    "documents",
                    "probes",
                    "paws0",
                    "paws1",
                ):
                    print(
                        json.dumps(
                            {
                                "suite": suite,
                                "source": en,
                                "check": hint,
                                "outputs": compared,
                            },
                            ensure_ascii=False,
                        ),
                        file=fh,
                    )
    summary["changes_from_graph"] = changes
    (destination / "summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf8"
    )


def confirmation(folder, graph, pack, destination):
    """Separate live passes, no cached beams. Time after one warmup."""
    destination.mkdir(exist_ok=False)
    doc = Practice("fiction", folder)
    list(doc.stream("The sun is shining."))
    prompts = {"confirm": [(x, "") for x, _, _ in CONFIRM]}
    results = {}
    for mode in ("beta3", "graph", "context"):
        doc.graph = None if mode == "beta3" else graph
        doc.context_pack = pack if mode == "context" else None
        trial = evaluate(doc, prompts)["confirm"]
        stats = trial["stats"]
        stats["misses"] = misses(CONFIRM, [r[0] for r in trial["rows"]])
        results[mode] = trial
    (destination / "summary.json").write_text(
        json.dumps({k: v["stats"] for k, v in results.items()}, indent=2),
        encoding="utf8",
    )
    with (destination / "review.jsonl").open("x", encoding="utf8") as fp:
        for i, (en, _, _) in enumerate(CONFIRM):
            print(
                json.dumps(
                    {
                        "suite": "confirm",
                        "source": en,
                        "outputs": {k: v["rows"][i] for k, v in results.items()},
                    },
                    ensure_ascii=False,
                ),
                file=fp,
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("reader", "graph", "pack", "destination"):
        p.add_argument(arg, type=Path)
    suite = p.add_mutually_exclusive_group(required=True)
    suite.add_argument("--paws", type=Path)
    suite.add_argument("--confirm", action="store_true")
    a = p.parse_args()
    with Graph(a.graph) as g:
        if a.confirm:
            confirmation(a.reader, g, ContextPack.load(a.pack), a.destination)
        else:
            benchmark(a.reader, g, ContextPack.load(a.pack), a.paws, a.destination)
