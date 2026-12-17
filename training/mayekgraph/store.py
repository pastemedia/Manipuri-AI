"""Small, local, evidence-labelled graph. No network, model or NLP dependencies."""

import json
import re
import sqlite3
import unicodedata
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

VERSION = 1
ENGINE = "mayek-practice-v3"
LICENSES = {"CC-BY-4.0", "CC0-1.0", "authorised-local"}
KINDS = {
    "lexeme",
    "form",
    "rule",
    "pattern",
    "idiom",
    "sense",
    "entity",
    "error",
    "example",
    "concept",
    "root",
    "affix",
    "evidence",
}
ERRORS = {
    "SEMANTIC",
    "NEGATION",
    "QUESTION",
    "MORPHOLOGY",
    "GRAMMAR",
    "TENSE",
    "ASPECT",
    "MODALITY",
    "IDIOM",
    "CULTURAL",
    "CONTEXT",
    "PRONOUN",
    "ENTITY",
    "OMISSION",
    "ADDITION",
    "SCRIPT",
    "TERMINOLOGY",
}
ERRORS = {x + "_ERROR" for x in ERRORS} | {"UNNATURAL_PHRASING", "HALLUCINATION_ERROR"}
SCHEMA = """
CREATE TABLE meta(version INTEGER,engine TEXT,revision INTEGER);
CREATE TABLE source(id TEXT PRIMARY KEY,origin TEXT,licence TEXT,digest TEXT);
CREATE TABLE node(id TEXT PRIMARY KEY,kind TEXT,key TEXT,value TEXT,
 source TEXT REFERENCES source(id),line INTEGER,status TEXT,confidence REAL,attrs TEXT);
CREATE INDEX lookup ON node(key,kind,status,confidence DESC);
CREATE INDEX by_kind ON node(kind,status);
CREATE INDEX surface ON node(kind,value);
CREATE TABLE edge(a TEXT REFERENCES node(id),rel TEXT,b TEXT REFERENCES node(id),
 PRIMARY KEY(a,rel,b)) WITHOUT ROWID;
CREATE INDEX reverse ON edge(b,rel,a);
CREATE TABLE review(node TEXT REFERENCES node(id),reviewer TEXT,reference TEXT,
 decision TEXT,revision INTEGER,created TEXT DEFAULT CURRENT_TIMESTAMP);
"""


def norm(s):
    return " ".join(unicodedata.normalize("NFC", s).split())


def key(s):
    return norm(s).lower().replace("’", "'")


def digest(obj):
    return sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def script(s):
    marks = set()
    for c in s:
        if c.isalpha():
            marks.add(
                "Mtei"
                if "ꯀ" <= c <= "꯭"
                else "Beng"
                if "\u0980" <= c <= "\u09ff"
                else "Latn"
                if c.isascii()
                else "Other"
            )
    return "+".join(sorted(marks))


def unpack(row):
    return dict(dict(row), attrs=json.loads(row["attrs"]))


class Graph:
    def __init__(self, path, *, create=False, write=False, cache=512):
        self.path = Path(path)
        if create:
            self.path.touch(mode=0o600, exist_ok=False)
        self.db = sqlite3.connect(
            self.path.resolve().as_uri()
            + ("?mode=rw" if create or write else "?mode=ro"),
            uri=True,
            timeout=0.25,
            check_same_thread=bool(create or write),
        )
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA trusted_schema=OFF")
        self.db.execute("PRAGMA cache_size=-2048")
        try:
            if create:
                self.db.executescript(SCHEMA)
                self.db.execute("INSERT INTO meta VALUES (?,?,0)", (VERSION, ENGINE))
                self.db.commit()
            if tuple(self.db.execute("SELECT version,engine FROM meta").fetchone()) != (
                VERSION,
                ENGINE,
            ):
                raise ValueError("Incompatible MayekGraph")
            self.lookup = lru_cache(maxsize=cache)(self._lookup)
        except Exception:
            self.db.close()
            raise

    def close(self):
        self.lookup.cache_clear()
        self.lookup = self._lookup
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.db.__exit__(*exc)
        self.close()

    @property
    def revision(self):
        return self.db.execute("SELECT revision FROM meta").fetchone()[0]

    def changed(self):
        self.db.execute("UPDATE meta SET revision=revision+1")
        self.lookup.cache_clear()

    def register(self, origin, licence, checksum):
        if (
            not origin.strip()
            or licence not in LICENSES
            or not re.fullmatch("[a-f0-9]{64}", checksum)
        ):
            raise ValueError("Missing provenance or unsupported licence")
        sid = digest([origin, licence, checksum])
        self.db.execute(
            "INSERT OR IGNORE INTO source VALUES (?,?,?,?)",
            (sid, origin, licence, checksum),
        )
        return sid

    def add(
        self,
        source,
        line,
        kind,
        name,
        value,
        attrs=None,
        *,
        confidence=0.5,
        status="candidate",
    ):
        # Trust is assigned by local code, never by fields in an incoming row.
        attrs = attrs or {}
        if (
            kind not in KINDS
            or not 0 <= confidence <= 1
            or status not in {"candidate", "corpus", "supplied", "synthetic"}
        ):
            raise ValueError("Invalid fact")
        name, value = key(name), norm(value)
        if (
            not name
            or not value
            or max(len(name), len(value)) > 6000
            or "\ufffd" in name + value
        ):
            raise ValueError("Invalid text")
        if kind == "rule" and not all(
            k in attrs
            for k in ("category", "conditions", "patterns", "examples", "exceptions")
        ):
            raise ValueError("Rule metadata incomplete")
        if kind == "error" and (
            attrs.get("category") not in ERRORS
            or not all(
                k in attrs
                for k in (
                    "incorrect",
                    "explanation",
                    "rules",
                    "related",
                    "model",
                    "severity",
                )
            )
        ):
            raise ValueError("Error metadata incomplete")
        ident = digest([source, kind, name, value, attrs])
        self.db.execute(
            "INSERT OR IGNORE INTO node VALUES (?,?,?,?,?,?,?,?,?)",
            (
                ident,
                kind,
                name,
                value,
                source,
                line,
                status,
                confidence,
                json.dumps(attrs, ensure_ascii=False),
            ),
        )
        self.lookup.cache_clear()
        return ident

    def link(self, a, relation, b):
        self.db.execute("INSERT OR IGNORE INTO edge VALUES (?,?,?)", (a, relation, b))

    def review(self, node, reviewer, reference, approve):
        if not reviewer.strip() or not reference.strip() or type(approve) is not bool:
            raise ValueError("Explicit decision, human reviewer and evidence required")
        item = self.get(node)
        if (
            approve
            and item["kind"]
            in (
                "root",
                "lexeme",
                "form",
                "sense",
                "entity",
                "pattern",
                "example",
                "error",
                "idiom",
            )
            and script(item["value"]) != "Mtei"
        ):
            raise ValueError("Require Mayek target for active evidence")
        if (
            approve
            and item["kind"] == "idiom"
            and not all(
                item["attrs"].get(k)
                for k in (
                    "examples",
                    "cues",
                    "literal",
                    "meaning",
                    "strategy",
                    "context",
                    "register",
                )
            )
        ):
            raise ValueError("Import an evidenced version with examples and cues")
        if (
            approve
            and item["kind"] == "error"
            and (
                not item["attrs"]["incorrect"].strip()
                or norm(item["attrs"]["incorrect"]) == item["value"]
            )
        ):
            raise ValueError("Correction must differ from the error")
        status = "verified" if approve else "rejected"
        self.changed()
        self.db.execute(
            "INSERT INTO review(node,reviewer,reference,decision,revision) VALUES (?,?,?,?,?)",
            (node, reviewer, reference, status, self.revision),
        )
        self.db.execute(
            "UPDATE node SET status=?,confidence=? WHERE id=?",
            (status, float(approve), node),
        )

    def get(self, node):
        r = self.db.execute("SELECT * FROM node WHERE id=?", (node,)).fetchone()
        if not r:
            raise KeyError(node)
        return unpack(r)

    def _lookup(self, name, kind, minimum=0.8, limit=8):
        return tuple(
            unpack(r)
            for r in self.db.execute(
                """SELECT * FROM node WHERE key=? AND kind=? AND confidence>=?
            AND status IN ('verified','corpus','supplied') ORDER BY confidence DESC,id LIMIT ?""",
                (key(name), kind, minimum, max(0, min(limit, 32))),
            )
        )

    def relevant(self, keys):
        if not keys:
            return set()
        names = sorted(keys)[:256]
        slots = ",".join("?" for _ in names)
        return {
            row[0]
            for row in self.db.execute(
                f"""SELECT DISTINCT key FROM node
          WHERE key IN ({slots}) AND kind IN ('lexeme','entity','sense','pattern','idiom')
          AND status IN ('verified','supplied') AND confidence>=0.8""",
                names,
            )
        }

    def walk(self, start, depth=2, limit=24, minimum=0.8):
        seen = {start}
        queue = [(start, 0)]
        limit = min(64, limit)
        while queue and limit > 0:
            a, hops = queue.pop(0)
            if hops >= min(depth, 3):
                continue
            for row in self.db.execute(
                """SELECT n.*,e.rel FROM edge e JOIN node n ON e.b=n.id
                WHERE e.a=? AND n.status IN ('verified','supplied','corpus') AND n.confidence>=?
                ORDER BY n.confidence DESC,n.id LIMIT ?""",
                (a, minimum, limit),
            ):
                if row["id"] not in seen:
                    seen.add(row["id"])
                    queue.append((row["id"], hops + 1))
                    yield unpack(row)
                    limit -= 1

    def examples(self, category, limit=4):
        for rule in self.lookup(category, "rule"):
            yield from (
                x for x in self.walk(rule["id"], 1, limit) if x["kind"] == "example"
            )
