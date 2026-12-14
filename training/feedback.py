"""Private, append-only training feedback. No network or approval queue."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import time
import uuid

from corpus import clean, key, NUMBER, DIGITS


def template(text):
    return re.sub(r'\d+', '#', key(text))


def match(text):
    return clean(text).lower()


def eligible(en, mni):
    """Acceptance is unconditional. Only a usable human target can supervise a loss."""
    if not mni:
        return "rating_or_comment"
    if not re.search('[a-zA-Z]', en) or not re.search('[ꯀ-ꯣ]', mni):
        return "missing_language"
    if re.search(r'[^ꯀ-꯭꯰-꯹0-9\s!-/:-@\[-`{-~“”‘’—–…।₹]', mni):
        return "mixed_script"
    if NUMBER.findall(en) != NUMBER.findall(mni.translate(DIGITS)):
        return "different_numbers"
    if any(c in en + mni for c in '▁▣\0\ufffd'):
        return "reserved_character"
    return "correction"


class Feedback:
    def __init__(self, path):
        path.parent.mkdir(exist_ok=True, parents=True)
        self.db = sqlite3.connect(path, timeout=10)
        self.db.execute("""CREATE TABLE IF NOT EXISTS events(
            seq INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL,
            source TEXT NOT NULL, body TEXT NOT NULL)""")
        self.db.execute("CREATE INDEX IF NOT EXISTS sources ON events(source,seq)")

    def submit(self, en="", mni="", rating="", comment="", model="", event_id=None, draft=""):
        record = dict(id=event_id or str(uuid.uuid4()), en=en, mni=mni, rating=rating,
                      comment=comment, model=model, draft=draft, received_ns=time.time_ns())
        body = json.dumps(record, ensure_ascii=False)
        with self.db:
            old = self.db.execute("SELECT body FROM events WHERE id=?", (record["id"],)).fetchone()
            if old:
                previous = json.loads(old[0])
                if any(record[k] != previous.get(k,"") for k in ("en","mni","rating","comment","model","draft")):
                    raise ValueError("A different feedback event already has this ID")
                return previous
            self.db.execute("INSERT INTO events(id,source,body) VALUES (?,?,?)",
                            (record['id'], match(en), body))
        return record

    def all(self):
        for (body,) in self.db.execute("SELECT body FROM events ORDER BY seq"):
            yield json.loads(body)

    def lookup(self, en):
        for (body,) in self.db.execute("SELECT body FROM events WHERE source=? ORDER BY seq DESC",
                                      (match(en),)):
            row = json.loads(body)
            if eligible(row["en"], row["mni"]) == "correction":
                return clean(row["mni"])
        return None

    def ingest(self, path):
        with path.open(encoding="utf-8-sig") as f:
            for line in f:
                if not line.strip():
                    continue
                row = json.loads(line)
                args = {k: str(row.get(k, "")) for k in ("en","mni","rating","comment","model","draft")}
                self.submit(**args, event_id=row.get("id") or hashlib.sha256(line.strip().encode()).hexdigest())

    def close(self):
        self.db.close()


def make_split(base, events, dest, reserved=()):
    """Construct a new training snapshot. Never modify the parent or the two holdouts."""
    if base.resolve() == dest.resolve():
        raise ValueError("Choose a separate output directory")
    audit = json.loads((base/"audit.json").read_bytes())
    original = audit['splits']['train']['sha256']
    files = {}
    for name in ("dev","test","train"):
        raw = (base/(name+".jsonl")).read_bytes()
        if hashlib.sha256(raw).hexdigest() != audit["splits"][name]["sha256"]:
            raise ValueError("Parent split checksum mismatch")
        files[name] = raw
    protected = {template(x) for x in reserved}
    for name in ("test","dev"):
        protected.update(template(json.loads(line)["en"]) for line in files[name].splitlines())
    corrections = {}
    counts = {}
    total = 0
    for e in events:
        total += 1
        en, mni = clean(e["en"]), clean(e["mni"])
        kind = eligible(en, mni)
        if kind == "correction" and template(en) in protected:
            kind = "holdout"
        if kind == "correction":
            if match(en) in corrections:
                counts["superseded"] = counts.get("superseded", 0) + 1
            corrections[match(en)] = dict(en=en, mni=mni, source="local_training_feedback",
                subject="feedback", license="private-local-training-only", group=e["id"],
                review="human_corrected", review_evidence="local submission " + e["id"],
                feedback_id=e["id"], reuse_allowed=True)
        counts[kind] = counts.get(kind, 0) + 1
    rows = [json.loads(line) for line in files["train"].splitlines()]
    rows = [r for r in rows if match(r["en"]) not in corrections]
    rows.extend(corrections.values())
    files["train"] = b''.join((json.dumps(r, ensure_ascii=False)+"\n").encode() for r in rows)
    subjects = {}
    for r in rows:
        subjects[r["subject"]] = subjects.get(r["subject"],0)+1
    audit["parent_train_sha256"] = original
    audit["feedback"] = dict(accepted=total, active=len(corrections), counts=counts)
    audit["splits"]["train"] = dict(count=len(rows), subjects=subjects,
                                     sha256=hashlib.sha256(files["train"]).hexdigest())
    dest.mkdir(parents=True, exist_ok=True)
    for name, payload in files.items():
        (dest/(name+".jsonl")).write_bytes(payload)
    (dest/"audit.json").write_text(json.dumps(audit,indent=2),encoding="utf8")
    return audit["feedback"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=Path(".work/personal/feedback.sqlite"))
    ap.add_argument("--import-jsonl", type=Path)
    ap.add_argument("--base", type=Path, default=Path(".work/bpcc"))
    ap.add_argument("--out", type=Path, default=Path(".work/learn"))
    ap.add_argument("--reserved", type=Path)
    args = ap.parse_args()
    db = Feedback(args.db)
    try:
        if args.import_jsonl:
            db.ingest(args.import_jsonl)
        held = args.reserved.read_text(encoding='utf8').splitlines() if args.reserved else []
        print(json.dumps(make_split(args.base, db.all(), args.out, held), indent=2))
    finally:
        db.close()
