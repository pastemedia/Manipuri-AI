"""Local review only. Run with GRAPH CONTEXT_GUIDE.md PHRASEBOOK.pdf."""

import hashlib
import re
import subprocess
import sys
from pathlib import Path
from translation_guides import Graph, eligible, review, stage, verify


def ingest(graph, path):
    source = graph.register(
        path.name, "authorised-local", hashlib.sha256(path.read_bytes()).hexdigest()
    )
    seen = set()

    def example(line, en, target, roman, context, parent):
        key = (en.casefold(), target, context)
        if key in seen or not roman or "_" in en or "..." in en or "/" in target:
            return
        if (
            eligible(en, target) != "correction"
            or verify(en, target)
            or review(en, target)
        ):
            return
        seen.add(key)
        node = graph.add(
            source,
            line,
            "example",
            en,
            target,
            dict(en=en, roman=roman, context=context, training_eligible=False),
        )
        graph.link(node, "documented_in", parent)

    if path.suffix == ".md":
        stage(graph, path)
        sections = dict(
            graph.db.execute(
                "SELECT line,id FROM node WHERE source=? AND kind='evidence' AND json_extract(attrs,'$.offset')=0",
                (source,),
            )
        )
        header = []
        for i, row in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            if i in sections:
                parent = sections[i]
                title = row[3:]
            if not row.startswith("|"):
                header = []
                continue
            fields = [x.strip(" *") for x in row.strip().strip("|").split("|")]
            if not header:
                header = fields
            elif len(fields) == len(header) and header[2:4] in (
                ["Meitei Mayek", "Romanization"],
                ["Natural Meitei Mayek", "Romanization"],
            ):
                phrase = header[1] == "Contextual Phrase"
                example(
                    i,
                    fields[int(phrase)],
                    fields[2],
                    fields[3],
                    title if phrase else title + " / " + fields[1],
                    parent,
                )
    else:
        pages = (
            subprocess.check_output(["pdftotext", "-layout", str(path.resolve()), "-"])
            .decode()
            .split("\f")
        )
        for n, page in enumerate(pages, 1):
            page = re.sub(r"\s*\d+/28\s*$", "", page).strip()
            if not page:
                continue
            parent = graph.add(
                source,
                n,
                "evidence",
                f"Manipuri phrasebook page {n}",
                page,
                dict(
                    page=n,
                    attribution="Wikimedia contributors",
                    url="https://en.wikivoyage.org/wiki/Manipuri_phrasebook",
                    training_eligible=False,
                ),
            )
            if n < 7:
                continue
            lines = page.splitlines()
            for i, (a, b) in enumerate(zip(lines, lines[1:]), 1):
                match = re.fullmatch(
                    r"([ꯀ-꯹ ,.!?'-]+) +\(([A-Za-z ,.!?'-]+)\)", b.strip()
                )
                if match and re.fullmatch(r"[A-Za-z][A-Za-z ,.!?'-]*", a.strip()):
                    example(
                        i,
                        a.strip(),
                        match[1].strip(),
                        match[2],
                        f"Travel phrasebook page {n}",
                        parent,
                    )
    return source


if __name__ == "__main__":
    with Graph(sys.argv[1], write=True) as graph:
        for path in map(Path, sys.argv[2:]):
            before = graph.db.total_changes
            source = ingest(graph, path)
            if graph.db.total_changes > before:
                graph.changed()
            print(
                path.name,
                graph.db.total_changes - before,
                [
                    tuple(row)
                    for row in graph.db.execute(
                        "SELECT kind,status,count(*) FROM node WHERE source=? GROUP BY kind,status",
                        (source,),
                    )
                ],
            )
