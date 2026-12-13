"""Explore local candidate relations using Graphify. No network or write-back."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from mayekgraph.store import Graph, digest


def explore(graph):
    from graphify.build import build_from_json

    nodes = {}
    edges = []

    def node(id, label, origin):
        nodes[id] = {
            "id": id,
            "label": label,
            "file_type": "document",
            "source_file": origin,
        }
        return id

    def link(a, b, rel, origin):
        edges.append(
            {
                "source": a,
                "target": b,
                "relation": rel,
                "confidence": "EXTRACTED",
                "source_file": origin,
            }
        )

    sources = defaultdict(set)
    for row in graph.db.execute("""SELECT n.*,s.origin FROM node n JOIN source s ON n.source=s.id
        WHERE n.status='candidate' ORDER BY n.id"""):
        origin = row["origin"]
        en = node("en_" + digest(row["key"]), row["key"], origin)
        mni = node("target_" + digest(row["value"]), row["value"], origin)
        evidence = node(
            "entry_" + row["id"], row["kind"] + " #" + str(row["line"]), origin
        )
        link(en, evidence, "candidate_" + row["kind"], origin)
        link(evidence, mni, "candidate_surface", origin)
        sources[row["kind"]].add(row["source"])
    for a, rel, b in graph.db.execute("SELECT a,rel,b FROM edge"):
        if "entry_" + a in nodes and "entry_" + b in nodes:
            link("entry_" + a, "entry_" + b, rel, nodes["entry_" + a]["source_file"])
    g = build_from_json(
        {"nodes": list(nodes.values()), "edges": edges}, directed=True, dedup=False
    )
    gaps = []
    for a in g:
        if not a.startswith("en_"):
            continue
        kinds = {g.edges[a, b]["relation"] for b in g[a]}
        meanings = {
            c
            for b in g[a]
            if g.edges[a, b]["relation"] == "candidate_lexeme"
            for c in g[b]
            if c.startswith("target_")
        }
        if len(meanings) > 1 and "candidate_sense" not in kinds:
            gaps.append(
                {
                    "english": g.nodes[a]["label"],
                    "alternatives": sorted(g.nodes[c]["label"] for c in meanings),
                }
            )
    return {
        "status": "candidate only",
        "nodes": len(g),
        "edges": g.number_of_edges(),
        "sources": {k: len(v) for k, v in sources.items()},
        "unresolved": gaps,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("db", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    with Graph(args.db) as graph:
        report = explore(graph)
    with args.output.open("x", encoding="utf8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(report["nodes"], report["edges"], len(report["unresolved"]))
