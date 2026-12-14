"""Incrementally stage bilingual lessons for MayekGraph review."""

import argparse
import csv
import hashlib
import io
import itertools
import json
import re
import time
import zipfile
from collections import Counter
from pathlib import Path

from feedback import eligible
from mayekgraph.store import LICENSES, Graph, key, norm
from mayekverify import verify
from mayekweb import LIMIT, fetch, sources

FORMATS = {".txt", ".md", ".csv", ".tsv", ".jsonl", ".pdf", ".docx"}
_RE_CELL_SPLIT = re.compile(r"[|\t]")
_RE_HAS_ASCII = re.compile(r"[A-Za-z]")
_RE_HAS_MAYEK = re.compile(r"[ꯀ-ꯚ]")
_RE_WORD = re.compile(r"[a-z]+(?:'[a-z]+)?")
_BROWSER_DIGEST = hashlib.sha256(b"browser-v1").hexdigest()


def paragraphs(data, ext):
    if ext == ".pdf":
        from pypdf import PdfReader

        for page in PdfReader(io.BytesIO(data)).pages:
            yield from (page.extract_text() or "").splitlines()
            yield ""
    elif ext == ".docx":
        from defusedxml.ElementTree import fromstring

        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            item = archive.getinfo("word/document.xml")
            if item.file_size > LIMIT:
                raise ValueError("Oversized Word document")
            for p in fromstring(archive.read(item)).iter(
                "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"
            ):
                yield "".join(t.text or "" for t in p.findall(".//{*}t"))
    else:
        yield from data.decode("utf-8-sig").splitlines()


def pairs(data, ext):
    if ext in (".csv", ".tsv", ".jsonl"):
        stream = io.StringIO(data.decode("utf-8-sig"), newline="")
        rows = (
            (json.loads(s) for s in stream if s.strip())
            if ext == ".jsonl"
            else csv.DictReader(stream, delimiter="," if ext == ".csv" else "\t")
        )
        for row in rows:
            if not isinstance(row, dict):
                raise TypeError("Expected named bilingual fields")
            fields = {key(k): v for k, v in row.items() if k}

            def get(names, fields=fields):
                return next(
                    (fields[k] for k in names if isinstance(fields.get(k), str)), ""
                )

            yield (
                get(("en", "english", "english word")),
                get(("mni", "mayek", "meitei mayek", "manipuri (meitei mayek)")),
            )
        return
    pending = ""
    for line in paragraphs(data, ext):
        s = line.strip().strip("*").strip()
        if ext == ".md":
            if not s:
                continue
            s = s.replace("**", "").removeprefix("> ").strip()
        if not s or s.startswith("#") or s == "---":
            pending = ""
            continue
        if s.endswith(":") and ("English" in s or "Manipuri" in s or "ꯃꯩꯇꯩ" in s):
            continue
        cells = [v.strip() for v in _RE_CELL_SPLIT.split(s.strip("|"))]
        if len(cells) > 1:
            pending = ""
            for x, y in itertools.pairwise(cells):
                if _RE_HAS_ASCII.search(x) and _RE_HAS_MAYEK.search(y):
                    yield x, y
                    break
        elif _RE_HAS_MAYEK.search(s):
            if pending and not _RE_HAS_MAYEK.search(pending):
                yield pending, s
            elif ext == ".md":
                pending = s
                continue
            pending = ""
        else:
            if (
                ext == ".md"
                and _RE_HAS_MAYEK.search(pending)
                and _RE_HAS_ASCII.search(s)
            ):
                yield s, pending
                pending = ""
                continue
            pending = s if _RE_HAS_ASCII.search(s) else ""


def stage(g, origin, licence, data, ext):
    if len(data) > LIMIT or ext not in FORMATS:
        raise ValueError("Unsupported or oversized material")
    checksum = hashlib.sha256(data).hexdigest()
    if g.db.execute(
        "SELECT 1 FROM source WHERE origin=? AND licence=? AND digest=?",
        (origin, licence, checksum),
    ).fetchone():
        return {"unchanged": 1}
    src = g.register(origin, licence, checksum)
    stats = Counter()
    seen = set()
    for i, (x, y) in enumerate(pairs(data, ext), 1):
        if i > 50000:
            raise ValueError("Too many rows")
        x, y = norm(x), norm(y)
        if not x or not y or max(len(x), len(y)) > 6000 or "\ufffd" in x + y:
            stats["invalid"] += 1
            continue
        pair_key = (key(x), y)
        if pair_key in seen:
            stats["duplicate"] += 1
            continue
        seen.add(pair_key)
        flags = verify(x, y)
        reason = eligible(x, y)
        if reason != "correction":
            flags.append(reason)
        kind = "evidence" if flags else "example"
        before = g.db.total_changes
        g.add(
            src,
            i,
            kind,
            x,
            y,
            {"en": x, "origin": origin, "flags": flags, "group": checksum},
        )
        stats[
            ("flagged" if flags else "pending")
            if g.db.total_changes > before
            else "duplicate"
        ] += 1
    if not stats["pending"] and not stats["flagged"]:
        raise ValueError("No bilingual pairs found")
    return dict(stats)


def fit(a):
    import sacrebleu
    from adapt_reader import PARENT, blocked
    from mayekgraph import learning
    from mayekgraph.bench import DOCUMENTS, PROBES
    from reader import Reader
    from reader_update import load_engine

    test = list(pairs(a.benchmark.read_bytes(), a.benchmark.suffix.lower()))
    if not test or any(eligible(x, y) != "correction" or verify(x, y) for x, y in test):
        raise ValueError("Supply clean bilingual benchmark pairs")
    protected = blocked() | {
        learning.fingerprint(x) for x, y in PROBES + DOCUMENTS + test
    }
    with Graph(a.db) as g:
        run = learning.tune(
            g,
            a.parent,
            a.tokenizer,
            a.output,
            protected,
            count=a.count,
            conservative=True,
            verify_pairs=True,
        )
    if any(h in protected for _, h in run["train"]):
        raise ValueError("Benchmark overlap")
    reader = Reader(PARENT)

    def evaluate(path):
        engine = load_engine(PARENT, delta_path=path)
        predictions = [s for s, _ in reader.decode([x for x, _ in test], engine)]
        return {
            "chrf": sacrebleu.corpus_chrf(predictions, [[y for _, y in test]]).score,
            "flags": sum(
                bool(verify(x, p)) for (x, _), p in zip(test, predictions, strict=True)
            ),
        }

    before = evaluate(a.parent)
    after = evaluate(a.output / "candidate.delta")
    result = {
        "n": len(test),
        "before": before,
        "after": after,
        "recommendation": "review"
        if after["chrf"] > before["chrf"] and after["flags"] <= before["flags"]
        else "keep parent",
    }
    (a.output / "evaluation.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result))


def sync(db, path, licence, manifest=None):
    files = (
        sorted(
            f
            for f in path.iterdir()
            if f.is_file() and not f.is_symlink() and f.suffix.lower() in FORMATS
        )
        if path.is_dir()
        else [path]
    )
    failed = False

    def report(origin, result):
        print(json.dumps({str(origin): result}, ensure_ascii=False), flush=True)

    with Graph(db, write=True) as g:
        for f in files:
            try:
                with f.open("rb") as stream:
                    data = stream.read(LIMIT + 1)
                with g.db:
                    stats = stage(g, str(f.resolve()), licence, data, f.suffix.lower())
                report(f, stats)
            except Exception as exc:  # noqa: BLE001
                failed = True
                report(f, str(exc))
        if manifest is None:
            return failed
        try:
            entries = sources(manifest)
        except (OSError, ValueError) as exc:
            report(manifest, str(exc))
            return True
        for item in entries:
            url, pin, rights = item["url"], item["sha256"], item["licence"]
            try:
                known = g.db.execute(
                    "SELECT 1 FROM source WHERE origin=? AND licence=? AND digest=?",
                    (url, rights, pin),
                ).fetchone()
                if known:
                    report(url, {"unchanged": 1})
                    continue
                data = fetch(url, pin)
                with g.db:
                    stats = stage(g, url, rights, data, Path(url).suffix.lower())
                report(url, stats)
            except Exception as exc:  # noqa: BLE001
                failed = True
                report(url, str(exc))
    return failed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("db", type=Path)
    sub = p.add_subparsers(dest="action", required=True)
    local = sub.add_parser("scan")
    local.add_argument("path", type=Path)
    web = sub.add_parser("fetch")
    web.add_argument("url")
    web.add_argument("--sha256", required=True)
    for cmd in (local, web):
        cmd.add_argument(
            "--licence",
            choices=sorted(
                LICENSES if cmd == local else LICENSES - {"authorised-local"}
            ),
            required=True,
        )
    batch = sub.add_parser(
        "sync", help="Import an inbox and optional pinned web sources"
    )
    batch.add_argument("path", type=Path)
    batch.add_argument("--manifest", type=Path)
    batch.add_argument(
        "--interval", type=int, default=0, help="Poll every N seconds (default once)"
    )
    batch.add_argument(
        "--epao", action="store_true", help="Refresh the E-Pao headline index"
    )
    ep = sub.add_parser("epao", help="Refresh or query the E-Pao Mayek index")
    ep.add_argument("--lookup")
    sub.add_parser("newspapers", help="Refresh Manipur newspaper headline indexes")
    sub.add_parser("queue")
    train = sub.add_parser("train")
    for arg in ("parent", "tokenizer", "benchmark", "output"):
        train.add_argument(arg, type=Path)
    train.add_argument("--count", type=int, default=128)
    a = p.parse_args()
    if a.action == "newspapers":
        from newspapers import refresh

        results = refresh(a.db)
        print(json.dumps(results, indent=2))
        if any("error" in r for r in results.values()):
            raise SystemExit(1)
        return
    if a.action == "epao":
        from epao import lookup, update

        with Graph(a.db, write=a.lookup is None) as g:
            result = update(g.db) if a.lookup is None else lookup(g.db, a.lookup)
        print(json.dumps(result, ensure_ascii=False))
        return
    if a.action == "train":
        return fit(a)
    if a.action == "queue":
        with Graph(a.db) as g:
            for row in g.db.execute("""SELECT n.id,s.origin,n.value,n.attrs FROM node n JOIN source s ON s.id=n.source
                WHERE n.status='candidate' AND json_type(n.attrs,'$.flags')='array' ORDER BY n.rowid"""):
                print(
                    json.dumps(
                        dict(
                            id=row[0],
                            origin=row[1],
                            mni=row[2],
                            **{
                                k: v
                                for k, v in json.loads(row[3]).items()
                                if k in ("en", "flags")
                            },
                        ),
                        ensure_ascii=False,
                    )
                )
        return
    if a.action == "fetch":
        data = fetch(a.url, a.sha256)
        with Graph(a.db, write=True) as g:
            print(
                json.dumps(stage(g, a.url, a.licence, data, Path(a.url).suffix.lower()))
            )
        return
    if a.action == "scan":
        failed = sync(a.db, a.path, a.licence)
    else:
        if a.interval and a.interval < 60:
            p.error("Use at least 60 seconds between scans")
        if not a.path.is_dir():
            p.error("Expected an inbox directory")
        if a.epao and 0 < a.interval < 3600:
            p.error("E-Pao refresh interval must be at least one hour")
        while True:
            failed = sync(a.db, a.path, "authorised-local", a.manifest)
            if a.epao:
                from epao import update

                try:
                    with Graph(a.db, write=True) as g:
                        stats = update(g.db)
                    print(json.dumps({"epao": stats}), flush=True)
                except (OSError, ValueError) as exc:
                    failed = True
                    print(json.dumps({"epao_error": str(exc)}), flush=True)
            if not a.interval:
                break
            time.sleep(a.interval)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()


def receive_web(g, record):
    """Transactional acknowledgement. Machine evidence never impersonates a reviewer."""
    if record["verification"] != "verified" or verify(record["en"],record["mni"]) or eligible(record["en"],record["mni"])!="correction":
        raise ValueError("Unverified evidence")
    src = g.register(record["url"],record["licence"],record["id"])
    node = g.add(src,1,"example",record["en"],record["mni"],record,
                 status="supplied",confidence=record["confidence"])
    from mayekgraph.knowledge import cues
    concepts = g.register("MayekBrowser topic taxonomy", "authorised-local", _BROWSER_DIGEST)
    for label in set(cues(record["en"])) | set(record.get("categories", [])):
        concept = g.add(concepts, 1, "concept", label, label, status="supplied", confidence=1)
        g.link(node, "has_topic", concept)
        g.link(concept, "example", node)
        for rule in g.lookup(label, "rule"):
            g.link(node, "illustrates", rule["id"])
    for word in set(_RE_WORD.findall(key(record["en"]))):
        for entry in g.lookup(word, "lexeme"):
            g.link(node, "mentions", entry["id"])
    g.changed()
    return node
