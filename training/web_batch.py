"""Isolated training subprocess. Outputs are local to this deployment."""

import csv, json, sys, time, os
from pathlib import Path
from web_worker import Worker
from mayekgraph.store import digest
from mayekverify import verify


def better(before, after):
    return (
        all(after[k] > before[k] for k in ("translation", "grammar", "context"))
        and after["flags"] <= before["flags"]
        and after.get("grammar_probes", 0) >= before.get("grammar_probes", 0)
        and after.get("exact", 0) >= before.get("exact", 0)
    )


def activate(root, path):
    tmp = root / "next.delta"
    tmp.unlink(missing_ok=True)
    tmp.symlink_to(path.resolve())
    os.replace(tmp, root / "active.delta")


def batch(w):
    from adapt_reader import PARENT, blocked
    from mayekgraph import learning
    from mayekgraph.bench import DOCUMENTS, PROBES
    from reader import Reader
    from reader_update import load_engine
    import sacrebleu

    c = w.c
    test = list(csv.DictReader(Path(c["benchmark"]).open()))
    if any(
        t["group"] not in ("translation", "grammar", "context")
        or not t["en"]
        or verify(t["en"], t["mni"])
        for t in test
    ):
        raise ValueError("Invalid benchmark pair")
    if digest(test) != w.get("benchmark") and w.get("benchmark"):
        raise ValueError("Benchmark changed")
    for group in ("translation", "grammar", "context"):
        if not any(t["group"] == group for t in test):
            raise ValueError("Missing benchmark group")
    deny = (
        blocked()
        | {learning.fingerprint(x) for x, y in PROBES + DOCUMENTS}
        | {learning.fingerprint(t["en"]) for t in test}
    )
    rows = []
    for (b,) in w.db.execute(
        "select body from mw_fact where ack is not null and status='verified' and batch is null and json_extract(body,'$.training') order by id"
    ):
        r = json.loads(b)
        h = learning.fingerprint(r["en"])
        if h not in deny:
            rows.append(dict(r, kind="practice", origin=r["url"]))
        if len(rows) == c["threshold"]:
            break
    if len(rows) < c["threshold"]:
        return
    root = w.path.parent
    w.put("benchmark", digest(test))
    w.db.commit()
    run = root / ("batch-" + str(time.time_ns()))
    active = root / "active.delta"
    parent = active.resolve() if active.exists() else Path(c["parent"]).resolve()
    report = learning.tune(
        w.g,
        parent,
        Path(c["tokenizer"]),
        run,
        deny,
        count=64,
        conservative=True,
        verify_pairs=True,
        extra=rows,
    )
    (run / "dataset.json").write_text(json.dumps(rows, ensure_ascii=False))
    reader = Reader(PARENT)

    def score(path):
        engine = load_engine(PARENT, delta_path=path)
        pred = [s for s, n in reader.decode([t["en"] for t in test], engine)]
        pairs = list(zip(test, pred, strict=True))
        result = {"flags": sum(bool(verify(t["en"], s)) for t, s in pairs)}
        result["exact"] = sum(s == t["mni"] for t, s in pairs)
        result["grammar_probes"] = sum(
            expected in output
            for (_, expected), (output, _) in zip(
                PROBES, reader.decode([x for x, y in PROBES], engine), strict=True
            )
        )
        for group in ("translation", "grammar", "context"):
            p, ref = zip(*[(s, t["mni"]) for t, s in pairs if t["group"] == group])
            result[group] = sacrebleu.corpus_chrf(list(p), [list(ref)]).score
        return result

    candidate = run / "candidate.delta"
    a, b = score(parent), score(candidate)
    used = {h for _, h in report["train"]}
    with w.db:
        w.db.execute("begin immediate")
        promote = (
            better(a, b)
            and w.get("mode") == "running"
            and all(
                learning.fingerprint(r["en"]) in used
                and w.one("select status from mw_fact where id=?", r["id"])
                == "verified"
                for r in rows
            )
        )
        result = dict(
            before=a, after=b, promoted=promote, parent=str(parent), version=run.name
        )
        (run / "evaluation.json").write_text(json.dumps(result))
        w.put("evaluation", json.dumps(result))
        for r in rows:
            if learning.fingerprint(r["en"]) in used:
                w.db.execute(
                    "update mw_fact set batch=? where id=?", (run.name, r["id"])
                )
        if promote:
            activate(root, candidate)


if __name__ == "__main__":
    batch(Worker(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())))
