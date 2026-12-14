"""Reproducible paired evaluation. All prompts and translations stay in a private directory."""

import argparse
import json
import random
import statistics
import time
from pathlib import Path
from types import SimpleNamespace

import sacrebleu
from practice import Practice
from quality_eval import clean, dataset, measure

from .learning import fingerprint
from .store import Graph, digest, script

# Synthetic test-only prompts. Expected substrings are surface diagnostics,
# not whole translations or measures of semantic equivalence.
PROBES = [
    ("Has your father eaten yet?", "ꯆꯥꯔꯕ꯭ꯔꯥ?"),
    ("Hasn't your father eaten yet?", "ꯆꯥꯗ꯭ꯔꯤꯕ꯭ꯔꯥ?"),
    ("Has the girl eaten yet?", "ꯆꯥꯔꯕ꯭ꯔꯥ?"),
    ("Has the girl not eaten yet?", "ꯆꯥꯗ꯭ꯔꯤꯕ꯭ꯔꯥ?"),
    ("Have our children eaten yet?", "ꯆꯥꯔꯕ꯭ꯔꯥ?"),
    ("Haven't our children eaten yet?", "ꯆꯥꯗ꯭ꯔꯤꯕ꯭ꯔꯥ?"),
    ("Hasn't her brother come home yet?", "ꯂꯥꯛꯇ꯭ꯔꯤꯕ꯭ꯔꯥ?"),
    ("Has my sister not gone home yet?", "ꯆꯠꯇ꯭ꯔꯤꯕ꯭ꯔꯥ?"),
    ("Have the children not slept yet?", "ꯇꯨꯝꯗ꯭ꯔꯤꯕ꯭ꯔꯥ?"),
    ("Hasn't the boy drunk water yet?", "ꯊꯛꯇ꯭ꯔꯤꯕ꯭ꯔꯥ?"),
    ("Didn't they go yesterday?", "ꯆꯠꯈꯤꯗꯕ꯭ꯔꯥ?"),
    ("Did he not drink tea?", "ꯊꯛꯈꯤꯗꯕ꯭ꯔꯥ?"),
    ("Don't go there alone!", "ꯆꯠꯀꯅꯨ"),
    ("Do not go outside today.", "ꯆꯠꯀꯅꯨ"),
    ("Do not eat the mangoes.", "ꯆꯥꯒꯅꯨ"),
    ("Don't eat the fish now!", "ꯆꯥꯒꯅꯨ"),
    ("Why didn't she eat the fish?", "ꯀꯔꯤꯒꯤ"),
    ("When will they come home?", "ꯀꯩꯗꯧꯉꯩ"),
    ("Where did your sister go yesterday?", "ꯀꯗꯥꯏ"),
    ("Whose mangoes are these?", "ꯀꯅꯥꯒꯤ"),
    ("She bought rice yesterday.", "ꯆꯦꯡ"),
    ("My sister cooked rice yesterday.", "ꯆꯥꯛ"),
    ("The boy kicked the bucket across the room.", "ꯕꯥꯜꯇꯤꯟ"),
    ("Who did you give the mangoes to?", "ꯀꯅꯥꯗꯥ"),
]
DOCUMENTS = [
    ("Thoibi came home. She was tired.\n\nThoibi went to bed.", ""),
    ("Mani said, “I will not go.”\nIbemhal asked him why.", ""),
    ("I saw Tomba with Mani. He was smiling.", ""),
    ("The nurse told the patient not to eat before the test.", ""),
    ("If the bus does not come, we will walk home.", ""),
    ("He did not say that she had left.", ""),
    ("Did you ask whether the meeting had been cancelled?", ""),
    ("After years of illness, the old man kicked the bucket.", ""),
    (
        "After the results were announced, the students went home. They returned the next morning.",
        "",
    ),
    ("The school postponed the examination until 14 May.", ""),
]
LEVELS = {
    "A": "0",
    "B": "1",
    "C": "2",
    "D": "3",
    "E": "4",
    "auto": "auto",
    "F": "0",
    "G": "4",
}


def sets():
    return {
        "Gen": dataset("Gen")[256:288],
        "Conv": dataset("Conv")[256:288],
        "probes": PROBES,
        "documents": DOCUMENTS,
    }


def rss():
    try:
        import resource
        import sys

        return round(
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            / (1024**2 if sys.platform == "darwin" else 1024),
            1,
        )
    except ImportError:
        return None


def evaluate(doc, tests):
    result = {}
    for name, pairs in tests.items():
        start = time.perf_counter()
        cpu = time.process_time()
        durations = []
        rows = []
        for x, ref in pairs:
            then = time.perf_counter()
            parts = list(doc.stream(x))
            durations.append(time.perf_counter() - then)
            assert "".join(p[0] for p in parts) == x
            rows.append(["".join(p[1] for p in parts), [p[3] for p in parts if p[3]]])
        elapsed = time.perf_counter() - start
        stats = {
            "n": len(rows),
            "seconds": round(elapsed, 5),
            "cpu_percent": round(100 * (time.process_time() - cpu) / elapsed, 1),
            "median_ms": round(1000 * statistics.median(durations), 3),
            "peak_mib": rss(),
        }
        out = [r[0] for r in rows]
        stats.update(
            warnings=sum(bool(r[1]) for r in rows),
            mixed_script=sum(script(t) != "Mtei" for t in out),
            question_count_mismatch=sum(
                t.count("?") != x.count("?") for t, (x, _) in zip(out, pairs)
            ),
            source_copies=sum(x == t for t, (x, _) in zip(out, pairs)),
        )
        if name in ("Gen", "Conv"):
            refs = [r for _, r in pairs]
            stats["chrf++"] = measure(out, refs)
            stats["bleu"] = round(
                sacrebleu.corpus_bleu(
                    list(map(clean, out)), [list(map(clean, refs))], tokenize="13a"
                ).score,
                3,
            )
        if name == "probes":
            stats["cue_hits"] = [
                i
                for i, ((x, cue), t) in enumerate(zip(pairs, out), 1)
                if cue in t and x.count("?") == t.count("?")
            ]
        result[name] = {"stats": stats, "rows": rows}
    return result


def capture(folder, tests, output, mode):
    doc = Practice(mode, folder)
    beams = []
    original = doc.engine.hypotheses

    def record(xs, engine):
        rs = original(xs, engine)
        beams.append((xs, [r.hypotheses for r in rs]))
        return rs

    doc.engine.hypotheses = record
    timing = evaluate(doc, tests)
    data = {
        "test_hash": digest(tests),
        "mode": mode,
        "beams": beams,
        "baseline": timing,
    }
    with output.open("x") as f:
        json.dump(data, f)
    print(output, {k: v["stats"]["seconds"] for k, v in timing.items()}, flush=True)


def compare(folder, tuned, graph_path, out, manifest, mode, live=False):
    tests = sets()
    from hashlib import sha256

    from reader_update import apply_update

    run = json.loads(manifest.read_text())
    for root, expected in ((folder, run["parent"]), (tuned, run["checkpoint"])):
        model = apply_update(
            (root / "model.bin").read_bytes(), (root / (mode + ".delta")).read_bytes()
        )
        if sha256(model).hexdigest() != expected:
            raise ValueError("Checkpoint mismatch")
        del model
    train = {h for _, h in run["train"]}
    if any(fingerprint(x) in train for rows in tests.values() for x, _ in rows):
        raise ValueError("Test source found in training run")
    with Graph(graph_path) as g:
        prompts = {fingerprint(x) for rows in tests.values() for x, _ in rows}
        if any(
            fingerprint(r[0]) in prompts
            for r in g.db.execute(
                "SELECT key FROM node WHERE kind IN ('example','error') AND status IN ('verified','corpus','supplied')"
            )
        ):
            raise ValueError("Test example found in active graph")
    results = {}
    raw = {}
    cache = {}
    for label, level in LEVELS.items():
        trial = label in ("F", "G")
        if trial not in cache:
            file = out / ("trial.json" if trial else "base.json")
            data = json.loads(file.read_text())
            if data["test_hash"] != digest(tests) or data["mode"] != mode:
                raise ValueError("Test or model mismatch")
            cache[trial] = data
        data = cache[trial]
        with Graph(graph_path) as g:
            doc = Practice(mode, tuned if trial else folder, graph=g, level=level)
            if not live:
                batches = iter(data["beams"])

                def replay(xs, engine, batches=batches):
                    expected, hyps = next(batches)
                    if xs != expected:
                        raise ValueError("Segment mismatch")
                    return [SimpleNamespace(hypotheses=h) for h in hyps]

                doc.engine.hypotheses = replay
            got = evaluate(doc, tests)
            if not live and next(batches, None) is not None:
                raise ValueError("Unused beams")
        scores = {}
        for name, block in got.items():
            base = data["baseline"][name]
            if level == "0" and block["rows"] != base["rows"]:
                raise ValueError("Original baseline changed")
            stats = block["stats"]
            stats["changed"] = sum(
                a[0] != b[0] for a, b in zip(block["rows"], base["rows"], strict=True)
            )
            if any(
                "graph unavailable" in note
                for _, flags in block["rows"]
                for note in flags
            ):
                raise ValueError("Graph fallback during evaluation")
            scores[name] = stats
        results[label] = scores
        raw[label] = got
        del doc
        print(
            label,
            scores["Gen"]["chrf++"],
            scores["Conv"]["chrf++"],
            len(scores["probes"]["cue_hits"]),
            sum(x["changed"] for x in scores.values()),
            flush=True,
        )
    # Existing parent weights remain the default even if automated gates pass.
    flags = {}
    for label, score in results.items():
        base = results["A"]
        reasons = [
            k + " chrF++ regression"
            for k in ("Gen", "Conv")
            if score[k]["chrf++"] < base[k]["chrf++"] - 0.5
        ]
        if set(base["probes"]["cue_hits"]) - set(score["probes"]["cue_hits"]):
            reasons.append("lost probe cues")
        for name, block in score.items():
            for k in ("source_copies", "question_count_mismatch", "mixed_script"):
                if block[k] > base[name][k]:
                    reasons.append(name + " " + k)
        flags[label] = reasons
    prefix = "live" if live else "replay"
    report = {
        "method": prefix,
        "mode": mode,
        "test_hash": digest(tests),
        "sacrebleu": sacrebleu.__version__,
        "results": results,
        "regressions": flags,
        "review": "pending",
    }
    with (out / (prefix + ".json")).open("x") as f:
        json.dump(report, f, indent=2)
    # Blind labels and keep the randomised answer key apart for native review.
    key = []
    with (out / (prefix + "-review.jsonl")).open("x") as f:
        for name, pairs in tests.items():
            for i, (x, y) in enumerate(pairs):
                by_text = {}
                for label, blocks in raw.items():
                    by_text.setdefault(blocks[name]["rows"][i][0], []).append(label)
                versions = list(by_text)
                random.SystemRandom().shuffle(versions)
                for t in versions:
                    row = {
                        "id": len(key),
                        "suite": name,
                        "source": x,
                        "draft": t,
                        "meaning": None,
                        "naturalness": None,
                        "errors": [],
                        "correction": "",
                        "reviewer": "",
                    }
                    key.append((name, i, by_text[t]))
                    print(json.dumps(row, ensure_ascii=False), file=f)
    with (out / (prefix + "-blind-key.json")).open("x") as f:
        json.dump(key, f)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--mode", default="fiction")
    p.add_argument("--compare", type=Path, nargs=3, metavar=("TUNED", "GRAPH", "RUN"))
    p.add_argument("--live", action="store_true")
    opts = p.parse_args()
    if opts.compare:
        tuned, graph, run = opts.compare
        return compare(
            opts.folder, tuned, graph, opts.output, run, opts.mode, opts.live
        )
    capture(opts.folder, sets(), opts.output, opts.mode)


if __name__ == "__main__":
    main()
