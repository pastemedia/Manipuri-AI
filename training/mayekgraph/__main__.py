"""Build, inspect or review a local MayekGraph. Run from the project root."""

import argparse
import json
from pathlib import Path

from . import learning
from .ingest import extract
from .knowledge import seed
from .store import ERRORS, LICENSES, Graph, key


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("db", type=Path)
    sub = p.add_subparsers(dest="op", required=True)
    init = sub.add_parser("init")
    init.add_argument("--corpus", type=Path, help="Pinned Mayek round4 BPCC memory")
    ingest = sub.add_parser("import")
    ingest.add_argument("resource", type=Path)
    ingest.add_argument("--kind", default="lexeme")
    ingest.add_argument("--origin", required=True)
    ingest.add_argument("--licence", required=True, choices=sorted(LICENSES))
    show = sub.add_parser("show")
    show.add_argument("query", nargs="?")
    show.add_argument("--kind")
    show.add_argument("--limit", type=int, default=12)
    sub.add_parser("stats")
    mine = sub.add_parser("mine")
    mine.add_argument("--minimum", type=int, default=8)
    correct = sub.add_parser("correct")
    correct.add_argument("file", type=Path, help="One JSON correction record")
    review = sub.add_parser("review")
    review.add_argument("node")
    review.add_argument("action", choices=("accept", "reject"))
    review.add_argument("--reviewer", required=True)
    review.add_argument("--evidence", required=True)
    queue = sub.add_parser("propose")
    queue.add_argument("folder", type=Path)
    queue.add_argument("source", type=Path)
    queue.add_argument("--mode", default="fiction")
    for name in ("export", "tune"):
        action = sub.add_parser(name)
        action.add_argument("output", type=Path)
        action.add_argument(
            "--reserve",
            type=Path,
            help="Additional protected English prompts, one per line",
        )
        action.add_argument("--count", type=int, default=128)
        if name == "tune":
            action.add_argument("parent", type=Path)
            action.add_argument("tokenizer", type=Path)
            action.add_argument("--conservative", action="store_true")
            action.add_argument(
                "--dpo-beta",
                type=float,
                default=0.0,
                help="Enable DPO preference loss on approved error corrections (e.g. 0.1)",
            )
        else:
            action.add_argument("--reviews", action="store_true")
    return p


def masks(args):
    from adapt_reader import blocked

    from .bench import DOCUMENTS, PROBES

    result = blocked()
    result.update(learning.fingerprint(x) for x, _ in PROBES + DOCUMENTS)
    if getattr(args, "reserve", None):
        result.update(
            learning.fingerprint(s)
            for s in args.reserve.read_text("utf-8-sig").splitlines()
            if s.strip()
        )
    return result


def run(g, a):
    if a.op == "init":
        seed(g)
        if a.corpus:
            learning.corpus_graph(g, a.corpus, masks(a))
        return {"revision": g.revision}
    if a.op == "stats":
        return {
            "revision": g.revision,
            "nodes": [
                tuple(r)
                for r in g.db.execute(
                    "SELECT kind,status,count(*) FROM node GROUP BY kind,status"
                )
            ],
            "edges": g.db.execute("SELECT count(*) FROM edge").fetchone()[0],
            "failures": [
                tuple(r)
                for r in g.db.execute(
                    "SELECT json_extract(attrs,'$.category'),count(*) FROM node WHERE kind='error' AND status='verified' GROUP BY 1 ORDER BY 2 DESC"
                )
            ],
        }
    if a.op == "show":
        q = key(a.query) if a.query else None
        return [
            dict(g.get(r[0]), origin=r[1])
            for r in g.db.execute(
                """SELECT n.id,s.origin FROM node n JOIN source s ON n.source=s.id
           WHERE (? IS NULL OR n.id=? OR n.key=?) AND (? IS NULL OR n.kind=?)
           ORDER BY n.rowid DESC LIMIT ?""",
                (q, q, q, a.kind, a.kind, max(1, min(100, a.limit))),
            )
        ]
    if a.op == "import":
        return extract(g, a.resource, a.origin, a.licence, a.kind)
    if a.op == "mine":
        return {"proposals": learning.mine(g, a.minimum)}
    if a.op == "correct":
        item = json.loads(a.file.read_text("utf-8-sig"))
        if item["category"] not in ERRORS:
            raise ValueError("Unknown error class")
        fields = {
            k: v
            for k, v in item.items()
            if k
            in (
                "en",
                "incorrect",
                "corrected",
                "category",
                "explanation",
                "model",
                "severity",
                "rules",
                "related",
                "group",
            )
        }
        return {"candidate": learning.stage_error(g, **fields)}
    if a.op == "review":
        g.review(a.node, a.reviewer, a.evidence, a.action == "accept")
        return {"decision": g.get(a.node)["status"], "revision": g.revision}
    if a.op == "propose":
        return learning.queue_document(
            g, a.folder, a.mode, a.source.read_text("utf-8-sig")
        )
    blocked = masks(a)
    if a.op == "export":
        rows = (
            learning.export_reviews(g, blocked)
            if a.reviews
            else learning.training_rows(g, blocked, count=a.count)
        )
        with a.output.open("x", encoding="utf8") as f:
            n = 0
            for row in rows:
                n += 1
                print(json.dumps(row, ensure_ascii=False), file=f)
        return {"records": n, "revision": g.revision}
    if a.op == "tune":
        settings = (
            {"conservative": True, "epochs": 1, "lr": 8e-6} if a.conservative else {}
        )
        if a.dpo_beta:
            settings["dpo_beta"] = a.dpo_beta
        result = learning.tune(
            g, a.parent, a.tokenizer, a.output, blocked, count=a.count, **settings
        )
        return {
            "checkpoint": result["checkpoint"],
            "steps": result["steps"],
            "status": result["status"],
        }


def main():
    args = parser().parse_args()
    with Graph(
        args.db,
        create=args.op == "init",
        write=args.op in ("import", "correct", "review", "propose", "mine"),
    ) as g:
        result = run(g, args)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
