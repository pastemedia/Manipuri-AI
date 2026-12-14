"""Stage local Markdown guides for MayekGraph review. Run with GRAPH GUIDE..."""

import hashlib
import re
import sys
from pathlib import Path

from feedback import eligible
from mayekgraph.grammar import review
from mayekgraph.store import Graph
from mayekverify import verify


def stage(graph, path):
    data = path.read_bytes()
    text = data.decode("utf-8-sig")
    headings = list(re.finditer(r"^## (.+)$", text, re.M))
    if not headings:
        raise ValueError(f"No guide sections in {path}")
    before = graph.db.total_changes
    source = graph.register(
        path.name, "authorised-local", hashlib.sha256(data).hexdigest()
    )
    accepted = total = 0
    for index, heading in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        section = text[heading.start() : end]
        line = text.count("\n", 0, heading.start()) + 1
        title = heading[1].strip()
        for offset in range(0, len(section.rstrip()), 5800):
            part = graph.add(
                source,
                line,
                "evidence",
                title,
                section[offset : offset + 5800],
                {"offset": offset},
            )
            if offset == 0:
                root = part
            else:
                graph.link(part, "continues", root)
        for block in re.finditer(
            r"^\*\*English:\*\* (.*?)(?=^\*\*English:|\Z)", section, re.M | re.S
        ):
            total += 1
            rows = block[1].splitlines()
            en = rows[0].strip("* ")
            fields = dict(
                re.findall(
                    r"^(?:- )?\*\*(Avoid|Natural|Why It Fails):\*\* (.+)$",
                    block[1],
                    re.M,
                )
            )
            if len(fields) != 3:
                continue
            bad, good = (
                fields[k].split(" (*")[0].strip("* ") for k in ("Avoid", "Natural")
            )
            if (
                bad == good
                or not re.fullmatch(r"[ꯀ-꯹\s.,!?—‘’“”'-]+", bad)
                or eligible(en, good) != "correction"
                or verify(en, good)
                or review(en, good)
            ):
                continue
            node = graph.add(
                source,
                line + section.count("\n", 0, block.start()),
                "error",
                en,
                good,
                dict(
                    en=en,
                    category="QUESTION_ERROR" if en.endswith("?") else "GRAMMAR_ERROR",
                    incorrect=bad,
                    explanation=fields["Why It Fails"],
                    rules=[],
                    related=[],
                    model="guide example",
                    severity="review",
                    group=title,
                    origin=path.name,
                ),
            )
            graph.link(node, "documented_in", root)
            accepted += 1
    changes = graph.db.total_changes - before
    if changes:
        graph.changed()
    return len(headings), accepted, total - accepted, changes


if __name__ == "__main__":
    with Graph(sys.argv[1], write=True) as graph:
        for filename in sys.argv[2:]:
            print(
                Path(filename).name,
                "sections, candidates, evidence only, database changes",
                stage(graph, Path(filename)),
            )
