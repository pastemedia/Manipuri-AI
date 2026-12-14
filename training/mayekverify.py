"""Offline structural checks for English to Meitei Mayek drafts."""

import re
from collections import Counter

from corpus import DIGITS, NUMBER


def unusable(text):
    """Empty or punctuation-only. Preserve legitimate names, digits and acronyms."""
    return not any(c.isalnum() for c in text)


def repeated(words):
    # Bound the search even on long, degenerate decoder output.
    for size in range(1, 7):
        copies = 4 if size == 1 else 3
        for start in range(len(words) - size * copies + 1):
            if words[start:start + size * copies] == words[start:start + size] * copies:
                return True
    return False


_RE_WORDS = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*")
_RE_HAS_MAYEK = re.compile("[ꯀ-ꯚ]")
_RE_APUN = re.compile(r"(?<![ꯀ-ꯚ])꯭|꯭(?![ꯀ-ꯚ])")
_RE_BENG = re.compile("[ঀ-৿]")
_RE_TOKENS = re.compile("[ꯀ-ꯪ꯭]+")


def verify(source, draft):
    """Return independent review signals. An empty list does not certify meaning."""
    if not source.strip():
        return []
    if unusable(draft) and not unusable(source):
        return ["empty translation"]
    flags = []
    if Counter(NUMBER.findall(source.translate(DIGITS))) != Counter(
        NUMBER.findall(draft.translate(DIGITS))
    ):
        flags.append("check numeric details")
    if source.count("?") != draft.count("?"):
        flags.append("check question punctuation")
    words = _RE_WORDS.findall(source)
    if not words:
        return flags
    if not _RE_HAS_MAYEK.search(draft):
        flags.append("missing Mayek text")
        return flags
    if _RE_APUN.search(draft):
        flags.append("check Mayek joining mark")
    if _RE_BENG.search(draft):
        flags.append("check mixed Bengali and Mayek scripts")
    tokens = _RE_TOKENS.findall(draft)
    if repeated(tokens):
        flags.append("repeated phrase")
    # Meitei suffixes often compress several English words into one.
    # Require substantial length loss before suggesting a missing clause.
    letters = sum(map(len, words))
    output = sum(c.isalpha() or c in "ꯤꯥꯦꯧꯨꯩꯪ" for c in draft)
    if len(words) >= 7 and output < 0.35 * letters:
        flags.append("possible omission")
    return flags


def annotate(source, draft, note):
    flags = [f for f in verify(source, draft) if f not in note]
    if flags:
        return " · ".join(filter(None, [note, "MayekVerify — " + ", ".join(flags)]))
    return note


def audit(rows):
    """Read comparison.json rows and report flagged trial drafts only."""
    for index, ((source, _reference), _parent, draft) in enumerate(rows, 1):
        flags = verify(source, draft)
        if flags:
            yield dict(row=index, source=source, draft=draft, flags=flags)


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("comparison", type=Path)
    args = parser.parse_args()
    for record in audit(json.loads(args.comparison.read_text(encoding="utf-8"))):
        print(json.dumps(record, ensure_ascii=False))
