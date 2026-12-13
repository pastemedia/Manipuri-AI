"""Local, candidate-only imports. Unstructured passages are evidence, never alignments."""

import csv
import hashlib
import json
import re
import sqlite3
from collections import Counter
from contextlib import closing
from html.parser import HTMLParser
from pathlib import Path

from .store import key, norm, script


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.ignore = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.ignore += 1
        if tag in ("br", "p", "div", "li", "tr"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.ignore:
            self.ignore -= 1

    def handle_data(self, data):
        if not self.ignore:
            self.parts.append(data)


def records(path):
    ext = path.suffix.lower()
    if ext in (".db", ".sqlite", ".sqlite3"):
        with closing(
            sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
        ) as conn:
            conn.execute("PRAGMA trusted_schema=OFF")
            conn.row_factory = sqlite3.Row
            for row in conn.execute("SELECT * FROM pairs"):
                yield dict(row)
    elif ext == ".xml":
        from defusedxml.ElementTree import iterparse

        for _, entry in iterparse(path):
            if entry.tag in ("pair", "entry"):
                yield {c.tag: c.text or "" for c in entry}
                entry.clear()
    elif ext == ".pdf":
        from pypdf import PdfReader

        for i, page in enumerate(PdfReader(path).pages, 1):
            for line in (page.extract_text() or "").splitlines():
                yield {"text": line, "page": str(i)}
    else:
        with path.open(encoding="utf-8-sig", newline="") as f:
            if ext in (".csv", ".tsv"):
                yield from csv.DictReader(f, delimiter="," if ext == ".csv" else "\t")
            elif ext == ".jsonl":
                for line in f:
                    if line.strip():
                        yield json.loads(line)
            elif ext == ".json":
                data = json.load(f)
                if isinstance(data, dict):
                    data = data["pairs"]
                yield from data
            elif ext in (".html", ".htm"):
                doc = Text()
                doc.feed(f.read())
                doc.close()
                for line in "".join(doc.parts).splitlines():
                    yield {"text": line}
            elif ext == ".txt":
                for line in f:
                    parts = line.strip().split("\t")
                    yield (
                        dict(zip(("en", "mni"), parts))
                        if len(parts) == 2
                        else {"text": line}
                    )
            else:
                raise ValueError("Unsupported resource type")


def extract(g, path, origin, licence, kind="lexeme", *, limit=100000):
    """Run as one transaction. No incoming field can grant review status."""
    path = Path(path)
    if path.stat().st_size > 64 * 1024**2:
        raise ValueError("Split large inputs before import")
    if kind not in (
        "example",
        "lexeme",
        "pattern",
        "idiom",
        "sense",
        "entity",
        "form",
        "evidence",
    ):
        raise ValueError("Unsupported import kind")
    with path.open("rb") as f:
        checksum = hashlib.file_digest(f, "sha256").hexdigest()
    src = g.register(origin, licence, checksum)
    counts = Counter()

    def add(kind, x, y, attrs):
        before = g.db.total_changes
        node = g.add(src, i, kind, x, y, attrs)
        counts[kind if g.db.total_changes != before else "duplicates"] += 1
        return node

    for i, raw in enumerate(records(path), 1):
        if i > limit:
            raise ValueError("Record budget exceeded")
        if not isinstance(raw, dict):
            raise TypeError("Expected a record")
        row = {
            key(k).replace(" ", "_"): norm(str(v))
            for k, v in raw.items()
            if k and v is not None
        }
        text = row.get("text")
        if text:
            for part in re.split(r"(?<=[.!?꯫])\s+", text):
                add(
                    "evidence",
                    part,
                    part,
                    {"script": script(part), "page": row.get("page", "")},
                )
            continue
        # Attached conjugation lists use V1/V2/V3 labels. Preserve those
        # distinctions without asserting that a participle maps to a tense.
        if "english_present_v1" in row or "english_base" in row:
            base = row.get("english_present_v1") or row.get("english_base")
            forms = [
                row.get(a) or row.get(b)
                for a, b in [
                    ("meitei_mayek_present", "mayek_lemma_as_supplied"),
                    ("meitei_mayek_past", "mayek_past_as_supplied"),
                    ("meitei_mayek_past_participle", "mayek_v3_as_supplied"),
                ]
            ]
            if not base or not all(forms):
                counts["incomplete"] += 1
                continue
            lemma = add(
                "lexeme",
                base,
                forms[0],
                {"pos": "verb", "script": script(forms[0]), "en": base},
            )
            for col, feat, val in zip(
                ("english_past_v2", "english_past_participle_v3"),
                ("past", "v3"),
                forms[1:],
            ):
                attrs = {
                    "features": feat,
                    "lemma": forms[0],
                    "surface": row.get(col)
                    or row.get(
                        "english_past" if feat == "past" else "english_past_participle"
                    ),
                    "script": script(val),
                }
                g.link(lemma, "realised_as", add("form", base, val, attrs))
            continue
        x = row.get("en") or row.get("english") or row.get("verb")
        y = (
            row.get("mni")
            or row.get("meitei_mayek")
            or row.get("mayek")
            or row.get("supplied")
        )
        if not x or not y:
            counts["incomplete"] += 1
            continue
        attrs = {
            k: v
            for k, v in row.items()
            if k
            in (
                "pos",
                "register",
                "domain",
                "meaning",
                "sense",
                "literal",
                "strategy",
                "examples",
                "context",
                "pronunciation",
                "root",
                "category",
                "family",
                "alias",
                "bengali",
                "features",
                "exception",
                "group",
                "document",
                "paragraph",
                "infinitive",
            )
        }
        attrs.update(
            en=x, script=script(y), origin="imported", group=row.get("document") or src
        )
        if "cues" in row:
            attrs["cues"] = key(row["cues"]).split()
        if kind == "form":
            attrs["features"] = row.get("features") or key(row.get("tense", ""))
            if not attrs["features"]:
                raise ValueError("Form needs feature label")
            root = attrs.get("root")
            if root and y.startswith(root):
                attrs.update(stem=root, suffix=y[len(root) :])
        if kind == "idiom" and not all(
            attrs.get(k)
            for k in (
                "literal",
                "meaning",
                "context",
                "strategy",
                "examples",
                "register",
                "cues",
            )
        ):
            raise ValueError(
                "Idiom needs context, cues, translation strategy and evidence"
            )
        if kind == "sense" and not (attrs.get("cues") and attrs.get("sense")):
            raise ValueError("Sense needs a meaning and context cues")
        node = add(kind, x, y, attrs)
        if kind == "form" and attrs.get("root"):
            g.link(add("root", x, attrs["root"], {}), "realised_as", node)
        if attrs.get("sense"):
            g.link(node, "denotes", add("concept", attrs["sense"], x, {}))
        for rel in ("synonym", "antonym", "homonym", "alias", "bengali"):
            if row.get(rel):
                word = row[rel]
                g.link(node, rel, add("evidence", word, word, {"script": script(word)}))
    if not sum(counts.values()) - counts["incomplete"]:
        raise ValueError("No supported records found")
    if sum(v for k, v in counts.items() if k not in ("incomplete", "duplicates")):
        g.changed()
    return {"source": src, "counts": dict(counts)}
