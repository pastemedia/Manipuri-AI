"""Verify the full file, including whitespace between logged translation units."""

import json
import sys
from collections import Counter
from pathlib import Path


def coverage(source, draft):
    text = source.read_bytes().decode("utf-8-sig")
    output = draft.read_bytes().decode("utf-8")
    log = Path(str(draft) + ".review.jsonl")
    records = [json.loads(row) for row in log.read_text(encoding="utf8").splitlines()]
    pos = 0
    chunks = []
    for entry in records:
        offset = entry["offset"]
        assert offset >= pos and not text[pos:offset].strip()
        assert text.startswith(entry["source"], offset) and entry["source"].strip()
        chunks.extend((text[pos:offset], entry["draft"]))
        pos = offset + len(entry["source"])
    assert not text[pos:].strip() and "".join(chunks) + text[pos:] == output
    assert text.count("\n\n") == output.count("\n\n")
    return {
        "words": len(text.split()),
        "characters": len(text),
        "paragraph_breaks": text.count("\n\n"),
        "records": len(records),
        "engines": dict(Counter(r["method"] for r in records)),
        "flags": dict(Counter(r["review"] for r in records if r["review"])),
        "bracketed": sum(r["draft"].startswith("⟦") for r in records),
    }


if __name__ == "__main__":
    print(json.dumps(coverage(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
