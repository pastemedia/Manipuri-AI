"""Formal correspondence. Keep identifiers out of the decoder and review obligations."""

import re

from exam import Piece, line_stream

HEADINGS = {
    "notice": "ꯈꯪꯍꯟꯕ",
    "public notice": "ꯃꯤꯌꯥꯝꯗ ꯈꯪꯍꯟꯕ",
    "notification": "ꯈꯪꯍꯟ ꯆꯦꯔꯣꯜ",
    "office order": "ꯑꯣꯐꯤꯁꯀꯤ ꯌꯥꯊꯪ",
    "order": "ꯌꯥꯊꯪ",
    "circular": "ꯁꯔꯀꯨꯂꯔ",
    "office memorandum": "ꯑꯣꯐꯤꯁ ꯃꯦꯃꯣꯔꯦꯟꯗꯝ",
    "memorandum": "ꯃꯦꯃꯣꯔꯦꯟꯗꯝ",
    "minutes of the meeting": "ꯃꯤꯇꯤꯡꯒꯤ ꯃꯤꯅꯤꯠꯁ",
    "agenda": "ꯈꯟꯅꯒꯗꯕ ꯍꯤꯔꯝꯁꯤꯡ",
    "government of manipur": "ꯃꯅꯤꯄꯨꯔ ꯂꯩꯉꯥꯛ",
    "district office": "ꯗꯤꯁ꯭ꯇ꯭ꯔꯤꯛꯠ ꯑꯣꯐꯤꯁ",
    "confidential": "ꯑꯔꯣꯟꯕ",
    "urgent": "ꯈꯨꯗꯛꯇ ꯇꯧꯒꯗꯕ",
    "sir": "ꯁꯔ",
    "madam": "ꯃꯦꯗꯝ",
    "sir/madam": "ꯁꯔ/ꯃꯦꯗꯝ",
    "yours faithfully": "ꯊꯥꯖꯕꯒ ꯂꯣꯏꯅꯅ",
    "yours sincerely": "ꯊꯃꯣꯏ ꯁꯦꯡꯅ",
    "by order": "ꯌꯥꯊꯪ ꯃꯇꯨꯡ ꯏꯟꯅ",
    "director": "ꯗꯥꯏꯔꯦꯛꯇꯔ",
    "secretary": "ꯁꯦꯀ꯭ꯔꯦꯇꯔꯤ",
    "head of office": "ꯑꯣꯐꯤꯁꯀꯤ ꯃꯀꯣꯛ",
    "section officer": "ꯁꯦꯛꯁꯟ ꯑꯣꯐꯤꯁꯔ",
    "all employees": "ꯊꯕꯛ ꯁꯨꯕ ꯃꯤ ꯄꯨꯝꯅꯃꯛ",
    "all concerned": "ꯃꯔꯤ ꯂꯩꯅꯕ ꯃꯤ ꯄꯨꯝꯅꯃꯛ",
    "imphal": "ꯏꯝꯐꯥꯜ",
    "signature": "ꯈꯨꯠꯌꯦꯛ",
    "sd/-": "Sd/-",
}
FIELDS = {
    "subject": "ꯍꯤꯔꯝ",
    "sub": "ꯍꯤꯔꯝ",
    "sub.": "ꯍꯤꯔꯝ",
    "to": "ꯐꯪꯒꯗꯕ",
    "from": "ꯊꯥꯔꯤꯕ",
    "copy to": "ꯀꯣꯄꯤ ꯐꯪꯒꯗꯕꯁꯤꯡ",
    "enclosure": "ꯍꯥꯞꯆꯤꯜꯂꯛꯄ",
    "enclosures": "ꯍꯥꯞꯆꯤꯜꯂꯛꯄꯁꯤꯡ",
    "ref": "ꯔꯦꯐꯔꯦꯟꯁ",
    "ref.": "ꯔꯦꯐꯔꯦꯟꯁ",
    "reference": "ꯔꯦꯐꯔꯦꯟꯁ",
    "reference no.": "ꯔꯦꯐꯔꯦꯟꯁ ꯅꯝꯕꯔ",
    "ref. no.": "ꯔꯦꯐꯔꯦꯟꯁ ꯅꯝꯕꯔ",
    "file no.": "ꯐꯥꯏꯜ ꯅꯝꯕꯔ",
    "no.": "ꯅꯝꯕꯔ",
    "memo no.": "ꯃꯦꯃꯣ ꯅꯝꯕꯔ",
    "date": "ꯇꯥꯡ",
    "dated": "ꯇꯥꯡ",
    "time": "ꯃꯇꯝ",
    "venue": "ꯄꯥꯡꯊꯣꯛꯐꯝ",
    "email": "ꯏꯃꯦꯜ",
    "e-mail": "ꯏꯃꯦꯜ",
    "website": "ꯋꯦꯕꯁꯥꯏꯠ",
    "phone": "ꯐꯣꯟ",
    "contact": "ꯄꯥꯎ ꯐꯥꯎꯅꯐꯝ",
    "name": "ꯃꯤꯡ",
    "designation": "ꯐꯝ",
    "signature": "ꯈꯨꯠꯌꯦꯛ",
    "amount": "ꯁꯦꯜꯒꯤ ꯆꯥꯡ",
    "last date": "ꯑꯔꯣꯏꯕ ꯇꯥꯡ",
}
MONTHS = dict(
    zip(
        "January February March April May June July August September October November December".lower().split(),
        [
            "ꯖꯥꯅꯨꯋꯥꯔꯤ",
            "ꯐꯦꯕ꯭ꯔꯨꯋꯥꯔꯤ",
            "ꯃꯥꯔꯆ",
            "ꯑꯦꯄ꯭ꯔꯤꯜ",
            "ꯃꯦ",
            "ꯖꯨꯟ",
            "ꯖꯨꯂꯥꯏ",
            "ꯑꯣꯒꯁꯠ",
            "ꯁꯦꯞꯇꯦꯝꯕꯔ",
            "ꯑꯣꯛꯇꯣꯕꯔ",
            "ꯅꯣꯚꯦꯝꯕꯔ",
            "ꯗꯤꯁꯦꯝꯕꯔ",
        ],
        strict=True,
    )
)
# Values likely to be names, references, amounts or other literal data.
LITERAL = set(FIELDS) - {"sub", "sub.", "subject", "enclosure", "enclosures"}
IDENTIFIER = re.compile(
    r"(?i)(?:https?://|www\.|\S+@\S+|\b(?=[\w/.-]*\d)(?=[\w/.-]*[a-z])[\w.-]+[/\-][\w/.-]+|\b\d{1,4}[-/]\d{1,2}[-/]\d{1,4}\b|\b[a-z]{2,}\d+[a-z\d]*\b|\b(?:rs\.?|inr)\s*\d|[₹$€£]|\b\d{1,2}:\d{2}\b|_{2,})"
)
LABEL = re.compile(r"(?:\d+[.)]|\((?:[a-zA-Z]|[ivxIVX]+|\d+)\)|[-•])\s+")


def field_value(k, text):
    if (
        k in {"to", "from", "copy to", "venue", "designation"}
        and text.lower() in HEADINGS
    ):
        return HEADINGS[text.lower()]
    if k in {"date", "dated", "last date"}:
        m = re.fullmatch(r"(\d{1,2}\s+)([a-zA-Z]+)(\s+\d{4})", text)
        if m and m[2].lower() in MONTHS:
            return m[1] + MONTHS[m[2].lower()] + m[3]
    return text


def plan(doc, line):
    """Keep exact spacing, signatures, identifiers and numbered paragraphs."""
    if not line.strip():
        return [Piece(line, line)]
    s = line.strip()
    prefix = line[: len(line) - len(line.lstrip())]
    suffix = line[len(line.rstrip()) :]
    if m := LABEL.match(s):
        prefix += m[0]
        s = s[m.end() :]
    parts = [Piece(prefix, prefix)]
    if m := re.fullmatch(r"([^:]{1,24})(\s*:\s*)(.*)", s):
        key = m[1].rstrip().lower()
        if key in FIELDS:
            label = m[1].rstrip()
            sep = m[1][len(label) :] + m[2]
            parts.append(Piece(label + sep, FIELDS[key] + sep, "office field"))
            s = m[3]
            if key in LITERAL or re.fullmatch(r"\d+|_+", s):
                parts.append(Piece(s, field_value(key, s), "office field"))
                s = ""
    if s:
        key = s.removesuffix(",").lower()
        direct = doc.direct(s)
        if direct:
            from reader import review
            from registers import inspect as check

            issue = check(s, direct[0], review(s, direct[0]), "administrative")
            parts.append(Piece(s, *direct, issue))
        elif key in HEADINGS:
            parts.append(Piece(s, HEADINGS[key] + s[len(key) :], "office heading"))
        elif m := re.fullmatch(
            r"(No\.|File No\.|Memo No\.|Ref\. No\.)(\s+)(\S+)", s, re.IGNORECASE
        ):
            parts.append(Piece(s, FIELDS[m[1].lower()] + m[2] + m[3], "office field"))
        elif re.match(
            r"(?i)^(?:sd/-|signed by|signed digitally by|digitally signed by)\s", s
        ):
            parts.append(Piece(s, s, "signature"))
        elif IDENTIFIER.search(s):
            parts.append(
                Piece(
                    s,
                    s,
                    "protected text",
                    "translate surrounding text and verify identifier, amount or time",
                )
            )
        elif not re.search("[a-zA-Z]", s):
            parts.append(Piece(s, s, "layout"))
        else:
            parts.append(Piece(s))
    parts.append(Piece(suffix, suffix))
    return [part for part in parts if part.source]


def stream(doc, text):
    yield from line_stream(doc, text, plan)


def inspect(en, out, issue):
    """Rank decoder candidates and withhold certain high-impact mismatches."""
    source = en.lower()
    # A month is not permission. Strip calendar occurrences before modal checks.
    modal = re.sub(r"\b(\d{1,2}) may\b|\bmay (?=\d)", "", source)
    if re.search(
        r"\b(?:do not|must not|shall not|may not|prohibited|not permitted|no \w+ may)\b",
        modal,
    ) and not re.search("ꯒꯅꯨ|ꯀꯅꯨ|ꯌꯥꯗꯦ|ꯌꯥꯔꯣꯏ|ꯌꯥꯂꯣꯏ|ꯔꯣꯏ|ꯂꯣꯏ|ꯇꯦ|ꯗꯦ", out):
        return "administrative negative missing"
    if re.search(r"\b(?:not|no|never)\b", source):
        if not re.search("ꯒꯅꯨ|ꯀꯅꯨ|ꯔꯣꯏ|ꯂꯣꯏ|ꯗꯦ|ꯇꯦ|ꯅꯠꯇ|ꯗ꯭ꯔꯤ|ꯇ꯭ꯔꯤ|ꯗ꯭ꯔꯦ|ꯗꯅ|ꯍꯦꯟꯗꯅ", out):
            return "administrative negative missing"
        if issue == "check negative meaning":
            issue = ""
    if (
        re.search(r"\b(?:may|must|shall)\b(?! not)", modal)
        and not re.search(r"\b(?:no|not|never)\b", source)
        and (
            re.search(r"ꯌꯥꯗꯦ|ꯌꯥꯔꯣꯏ|ꯒꯅꯨ|ꯀꯅꯨ", out)
            or ("must " in source and "ꯕ ꯌꯥꯏ" in out)
            or ("may " in modal and re.search("ꯒꯗꯕꯅꯤ|ꯀꯗꯕꯅꯤ", out))
        )
    ):
        return "administrative permission changed"
    for action, other in [
        ("cancelled", "ꯌꯦꯠꯊꯣꯛ"),
        ("postponed", "ꯀꯛꯊꯠ"),
        ("closed", "ꯍꯥꯡꯒꯅꯤ"),
        ("reopen", "ꯊꯤꯡꯒꯅꯤ"),
    ]:
        if re.search(r"\b" + action + r"\b", source) and other in out:
            return "administrative status changed"
    if ("approved" in source and "ꯌꯥꯗ꯭ꯔꯦ" in out) or (
        "rejected" in source and "ꯑꯌꯥꯕ ꯄꯤꯔꯦ" in out
    ):
        return "approval status changed"
    if "working days" in source and "ꯊꯕꯛ" not in out:
        return "working days changed"
    if re.search(r"\bon or before\b", source) and not (
        "ꯅꯠꯇ꯭ꯔꯒ" in out and "ꯃꯃꯥꯡ" in out or "ꯐꯥꯎꯕ" in out
    ):
        return "deadline changed"
    if re.search(r"\bwithin \d+", source) and "ꯃꯅꯨꯡ" not in out:
        return "deadline changed"
    for month in re.findall(r"\b\d{1,2} ([a-z]+) \d{4}\b", source):
        if month in MONTHS and MONTHS[month] not in out:
            return "month changed"
    for ampm in re.findall(r"\b\d+ ?(am|pm)\b", source):
        if not re.search("ꯑꯌꯨꯛ|ꯑꯦ ꯑꯦꯝ" if ampm == "am" else "ꯅꯨꯡꯊꯤꯜ|ꯅꯨꯃꯤꯗꯥꯡ|ꯄꯤ ꯑꯦꯝ", out):
            return "time of day changed"
    if issue:
        return issue
    if re.search(r"\brefunds?\b", source) and not re.search("ꯁꯦꯜ|ꯂꯨꯄꯥ|ꯐꯤ|ꯔꯤꯐꯟ", out):
        return "verify refund"
    if "not yet" in source and not re.search("ꯗ꯭ꯔꯤ|ꯇ꯭ꯔꯤ|ꯐꯥꯎꯕ", out):
        return "verify pending status"
    if re.search(r"\b(?:you|your)\b", source) and re.search("ꯅꯍꯥꯛ|ꯅꯉꯣꯟ|ꯅꯪꯒꯤ", out):
        return "check formal address"
    for pattern, expected, warning in [
        (r"\bonly\b", "ꯈꯛ|ꯈꯠ", "verify eligibility or restriction"),
        (r"\b(?:leave for|your leave|period of leave)\b", "ꯁꯨꯠꯇꯤ|ꯆꯛꯊꯨꯡ", "verify leave"),
        (r"\bminutes of\b", "ꯃꯤꯅꯤꯠꯁ |ꯔꯦꯀꯣꯔꯗ|ꯐꯤꯔꯦꯞ", "verify meeting record"),
        (r"\b(?:under consideration|pending)\b", "ꯈꯟꯅ|ꯂꯣꯏꯗ꯭ꯔꯤ", "verify pending status"),
        (r"\b(?:fee|rupees)\b", "ꯐꯤ|ꯂꯨꯄꯥ|ꯁꯦꯜ", "check fee"),
        (r"\b(?:immediately|immediate effect)\b", "ꯍꯧꯖꯤꯛ|ꯈꯨꯗꯛ", "verify effective time"),
        (r"\b(?:approved|approval)\b", "ꯑꯌꯥꯕ|ꯌꯥꯔꯦ", "verify approval"),
    ]:
        if re.search(pattern, source) and not re.search(expected, out):
            return warning
    return ""
