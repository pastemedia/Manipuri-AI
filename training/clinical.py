"""Medical drafting. Copy measured data and flag clinically significant ambiguity."""

import re

from exam import Piece, line_stream

HEADINGS = {
    "outpatient note": "ꯑꯥꯎꯠꯄꯦꯁꯦꯟꯠ ꯅꯣꯠ",
    "laboratory report": "ꯂꯦꯕꯣꯔꯦꯇꯔꯤ ꯔꯤꯄꯣꯔꯠ",
    "discharge summary": "ꯍꯣꯁꯄꯤꯇꯥꯜꯗꯒꯤ ꯊꯥꯗꯣꯛꯄꯒꯤ ꯋꯥꯔꯣꯜ ꯑꯇꯦꯟꯕ",
    "medicine safety": "ꯍꯤꯗꯥꯛ ꯁꯤꯖꯤꯟꯅꯕꯗ ꯆꯦꯛꯁꯤꯟꯒꯗꯕꯁꯤꯡ",
    "wound care": "ꯑꯁꯣꯛꯄ ꯃꯐꯝ ꯌꯦꯡꯁꯤꯟꯕ",
    "symptoms": "ꯂꯥꯏꯑꯣꯡꯁꯤꯡ",
    "medical history": "ꯃꯃꯥꯡꯗ ꯅꯥꯈꯤꯕ ꯂꯥꯏꯅꯥꯁꯤꯡ",
    "follow-up": "ꯃꯇꯨꯡ ꯏꯟꯅ ꯌꯦꯡꯁꯤꯟꯕ",
    "prescription": "ꯍꯤꯗꯥꯛ ꯆꯦ",
    "test results": "ꯆꯥꯡꯌꯦꯡꯒꯤ ꯔꯤꯖꯜꯠꯁꯤꯡ",
    "patient information": "ꯑꯅꯥꯕꯒꯤ ꯃꯔꯣꯜ",
    "emergency": "ꯏꯃꯔꯖꯦꯟꯁꯤ",
    "referral letter": "ꯔꯦꯐꯔꯜ ꯆꯤꯊꯤ",
    "nursing note": "ꯅꯔꯁꯤꯡ ꯅꯣꯠ",
    "vaccination": "ꯚꯦꯛꯁꯤꯟ ꯊꯥꯗꯕ",
}
FIELDS = {
    "patient id": "ꯑꯅꯥꯕꯒꯤ ꯑꯥꯏꯗꯤ",
    "sample id": "ꯁꯦꯝꯄꯜꯒꯤ ꯑꯥꯏꯗꯤ",
    "hospital number": "ꯍꯣꯁꯄꯤꯇꯥꯜ ꯅꯝꯕꯔ",
    "name": "ꯃꯤꯡ",
    "patient name": "ꯑꯅꯥꯕꯒꯤ ꯃꯤꯡ",
    "age": "ꯆꯍꯤ",
    "date": "ꯇꯥꯡ",
    "time": "ꯃꯇꯝ",
    "ward": "ꯋꯥꯔꯗ",
    "doctor": "ꯗꯣꯛꯇꯔ",
    "weight": "ꯑꯔꯨꯝꯕ",
    "height": "ꯑꯋꯥꯡꯕ",
    "blood pressure": "ꯕ꯭ꯂꯗ ꯄ꯭ꯔꯦꯁꯔ",
    "blood group": "ꯕ꯭ꯂꯗ ꯒ꯭ꯔꯨꯞ",
    "pulse": "ꯄꯜꯁ",
    "temperature": "ꯇꯦꯝꯄꯔꯦꯆꯔ",
    "oxygen saturation": "ꯑꯣꯛꯁꯤꯖꯦꯟ ꯁꯦꯆꯨꯔꯦꯁꯟ",
    "blood sugar": "ꯏꯗ ꯌꯥꯎꯕ ꯆꯤꯅꯤꯒꯤ ꯆꯥꯡ",
    "dose": "ꯍꯤꯗꯥꯛꯀꯤ ꯆꯥꯡ",
    "medicine": "ꯍꯤꯗꯥꯛ",
    "allergies": "ꯑꯦꯂꯔꯖꯤꯁꯤꯡ",
    "next appointment": "ꯃꯊꯪꯒꯤ ꯑꯦꯞꯄꯣꯏꯟꯇꯃꯦꯟꯠ",
    "diagnosis": "ꯂꯥꯏꯅꯥ ꯂꯦꯞꯊꯣꯛꯄ",
    "result": "ꯔꯤꯖꯜꯠ",
    "reference range": "ꯔꯦꯐꯔꯦꯟꯁ ꯔꯦꯟꯖ",
}
LABEL = re.compile(r"(?:\d+[.)]|\([a-zA-Z0-9]+\)|[-•])\s+")
# Keep units case-sensitive in the output. Avoid freely decoding unfamiliar
# prescription strings, fractions, decimal points, numeric dates and product IDs.
PROTECTED = re.compile(
    r"(?i)\d\s*(?:mcg|[µμ]g|mg|kg|g|ml|l|mmol|mol|mmhg|bpm|units?|iu|cm|mm|mmol/l)\b"
    r"|\d[.,:/–-]\d|[<>≤≥±%°µμ@½¼¾]|\b(?:mg|mcg|ml|mmhg|mmol|bpm|kg|iu)\b|\b(?:iv|im|sc|bid|tid|prn|od|po)\b|\b(?:[a-z]+[-/]?\d+|\d+[a-z]+)\b|_{2,}"
)
DOSE = re.compile(
    r"Take (\d+(?:\.\d+)?\s*(?:mg|mcg|mL|g))( by mouth)? (once|twice) (?:daily|a day)(?: for (\d+) days?)?\.",
    re.IGNORECASE,
)


def plan(doc, line):
    s = line.strip()
    if not s:
        return [Piece(line, line)]
    a = line[: len(line) - len(line.lstrip())]
    b = line[len(line.rstrip()) :]
    if m := LABEL.match(s):
        a += m[0]
        s = s[m.end() :]
    parts = [Piece(a, a)]
    if (m := re.fullmatch(r"([^:]+?)(\s*:\s*)(.*)", s)) and m[1].lower() in FIELDS:
        key = m[1].lower()
        warn = (
            "verify original clinical value"
            if key in {"medicine", "allergies", "diagnosis", "dose", "result"}
            else ""
        )
        parts.append(Piece(s, FIELDS[key] + m[2] + m[3], "medical field", warn))
    elif m := DOSE.fullmatch(s):
        frequency = "ꯑꯃꯨꯛꯇ" if m[3].lower() == "once" else "ꯑꯅꯤꯔꯛ"
        duration = f"ꯅꯨꯃꯤꯠ {m[4]} ꯆꯨꯞꯄ " if m[4] else ""
        route = "ꯆꯤꯟꯗꯒꯤ " if m[2] else ""
        text = f"ꯅꯨꯃꯤꯠ ꯑꯃꯗ {frequency} {m[1]} {duration}{route}ꯆꯥꯕꯤꯌꯨ꯫"
        parts.append(
            Piece(s, text, "dose pattern", "verify dose, route, frequency and duration")
        )
    elif PROTECTED.search(s) or re.search(
        r"(?i)\b(?:give|inject|administer|infuse|prescribe)\b|\b(?:take|taking) (?![0-9]+ tablets?\b|a deep breath|(?:this|your|the|any) medicines?\b|a double dose)\w+|\b[a-z]+(?:cillin|mycin|statin|pril|zepam|cycline|olol|profen)\b",
        s,
    ):
        parts.append(
            Piece(
                s,
                s,
                "protected text",
                "translate and verify the complete clinical line",
            )
        )
    elif direct := doc.direct(s):
        from reader import review
        from registers import inspect

        parts.append(
            Piece(s, *direct, inspect(s, direct[0], review(s, direct[0]), "medical"))
        )
    elif s.lower() in HEADINGS:
        parts.append(Piece(s, HEADINGS[s.lower()], "medical heading"))
    elif not re.search("[a-zA-Z]", s):
        parts.append(Piece(s, s))
    else:
        parts.append(Piece(s))
    parts.append(Piece(b, b))
    return [part for part in parts if part.source]


def stream(doc, text):
    yield from line_stream(doc, text, plan)


# These tests catch specific high-consequence reversals. They cannot certify a draft.
CONTRASTS = [
    (r"chest pain", "ꯊꯕꯛ|ꯊꯕꯀ|ꯆꯦꯁ꯭ꯠ", "ꯄꯨꯛ", "symptom changed"),
    (r"abdominal pain|stomach ache", "ꯄꯨꯛ|ꯄꯨꯀ", "ꯊꯕꯛ", "symptom changed"),
    (r"discharged", "ꯊꯥꯗꯣꯛ|ꯗꯤꯁꯆꯥꯔꯖ", "ꯍꯥꯞꯈꯤ", "hospital status changed"),
    (r"admitted to (?:the )?hospital", "ꯍꯥꯞ|ꯑꯦꯗꯃꯤꯠ", "ꯊꯥꯗꯣꯛ", "hospital status changed"),
    (
        r"left (?:arm|leg|hand|foot|eye|ear|knee|side)",
        "ꯑꯣꯏꯔꯣꯝ|ꯑꯣꯏꯊꯪ",
        "ꯌꯦꯠꯂꯣꯝ|ꯌꯦꯠꯊꯪ",
        "medical side changed",
    ),
    (
        r"right (?:arm|leg|hand|foot|eye|ear|knee|side)",
        "ꯌꯦꯠꯂꯣꯝ|ꯌꯦꯠꯊꯪ",
        "ꯑꯣꯏꯔꯣꯝ|ꯑꯣꯏꯊꯪ",
        "medical side changed",
    ),
    ("positive", "ꯄꯣꯖꯤꯇꯤꯚ|ꯄꯣꯖꯤꯇꯤꯕ", "ꯅꯦꯒꯦꯇꯤ", "test result changed"),
    ("negative", "ꯅꯦꯒꯦꯇꯤꯚ|ꯅꯦꯒꯦꯇꯤꯕ", "ꯄꯣꯖꯤꯇꯤ", "test result changed"),
    (
        r"before (?:meals?|food|breakfast|dinner)",
        "ꯃꯃꯥꯡ|ꯗ꯭ꯔꯤꯉꯩ",
        "ꯃꯇꯨꯡ",
        "meal timing changed",
    ),
    (
        r"after (?:meals?|food|breakfast|dinner)",
        "ꯃꯇꯨꯡ",
        "ꯃꯃꯥꯡ|ꯗ꯭ꯔꯤꯉꯩ",
        "meal timing changed",
    ),
    (r"once (?:daily|a day)", "ꯑꯃꯨꯛ|ꯑꯃꯔꯛ", "ꯑꯅꯤꯔꯛ", "dose frequency changed"),
    (r"twice (?:daily|a day)", "ꯑꯅꯤꯔꯛ|ꯑꯅꯤ ꯔꯛ", "ꯑꯃꯨꯛꯇ", "dose frequency changed"),
    (r"dizzy|dizziness", "ꯉꯥꯎ|ꯉꯥꯑꯣ", "ꯆꯤꯛ", "symptom changed"),
    (r"headache", "ꯀꯣꯛ (?:ꯌꯥꯝꯅ )?(?:ꯆꯤꯛ|ꯅꯥ)", "ꯉꯥꯎ", "symptom changed"),
    (r"vomited", "ꯑꯣꯈꯤ|ꯑꯣꯕ|ꯑꯣꯗ|ꯑꯣꯔꯦ", "ꯑꯣꯅꯤꯡ", "symptom changed"),
    (
        r"feel like vomiting|nausea|nauseous",
        "ꯑꯣꯅꯤꯡ|ꯊꯨꯛ ꯊꯨꯛ",
        "ꯑꯣꯈꯤ|ꯑꯣꯔꯦ",
        "symptom changed",
    ),
]


def meaning(en, out, issue):
    source = en.lower().replace("’", "'")
    for pattern, wanted, opposite, reason in CONTRASTS:
        if re.search(r"\b(?:" + pattern + r")\b", source) and (
            not re.search(wanted, out) or re.search(opposite, out)
        ):
            return reason
    if re.search(
        r"^(?:please )?(?:do not|don't|never)\b|\bmust not\b", source
    ) and not re.search("ꯒꯅꯨ|ꯀꯅꯨ|ꯌꯥꯗꯦ|ꯌꯥꯔꯣꯏ", out):
        return "medical negation changed"
    negative = bool(
        re.search(r"\b(?:no|not|never|without|cannot|denies|absent)\b|n't\b", source)
    )
    neg_marker = bool(
        re.search(r"(?:ꯒꯅꯨ|ꯀꯅꯨ|ꯗꯦ|ꯇꯦ|ꯔꯣꯏ|ꯂꯣꯏ|ꯗ꯭ꯔꯤ|ꯇ꯭ꯔꯤ|ꯗꯅ|ꯇꯅ)(?:[꯫.!?, ]|$)", out)
    )
    if negative and not neg_marker:
        return "medical negation changed"
    if not negative and re.search(r"(?:ꯒꯅꯨ|ꯀꯅꯨ|ꯗꯦ|ꯇꯦ|ꯗ꯭ꯔꯤ|ꯇ꯭ꯔꯤ)[꯫.!?]?$", out):
        return "medical negation changed"
    if issue == "check negative meaning" and negative and neg_marker:
        issue = ""
    if re.search(r"\b(?:blood pressure|blood sugar|glucose level)\b", source) and (
        (re.search(r"\bhigh\b", source) and "ꯋꯥꯡ" not in out)
        or (re.search(r"\blow\b", source) and "ꯅꯦꯝ" not in out)
    ):
        return "medical level changed"
    if re.search(r"\bsevere(?:ly)?\b", source) and not re.search(
        "ꯌꯥꯝꯅ|ꯑꯀꯅꯕ|ꯀꯟꯅ|ꯑꯔꯨꯕ", out
    ):
        return "medical severity lost"
    if "immediately" in source and not re.search("ꯈꯨꯗꯛ|ꯑꯊꯨꯕ", out):
        return "medical urgency lost"
    if re.search(r"\ballerg(?:ic|y|ies)\b", source) and not re.search("ꯑꯦꯂꯔꯖꯤ", out):
        return "allergy information missing"
    for unit, token in (
        ("days?", "ꯅꯨꯃꯤꯠ"),
        ("hours?", "ꯄꯨꯡ"),
        ("weeks?", "ꯆꯌꯣꯜ|ꯆꯌꯣꯟ"),
        ("tablets?", "ꯒꯨꯂꯤ|ꯇꯦꯕꯂꯦꯠ"),
    ):
        if re.search(r"\b\d+ " + unit + r"\b", source) and not re.search(token, out):
            return "medical unit changed"
    if re.search(
        r"\b(?:stop|discontinue) (?:taking|using)\b", source
    ) and not re.search("ꯂꯦꯞ|ꯀꯛꯊꯠ", out):
        return "medical action changed"
    if re.search(r"\b(?:cannot|can not|can't)\b", source) and not re.search(
        "ꯉꯝꯗ|ꯌꯥꯗ|ꯉꯝꯂꯣꯏ|ꯌꯥꯔꯣꯏ", out
    ):
        return "medical negation changed"
    if "without" in source and not re.search("ꯗꯅ|ꯇꯅ|ꯌꯥꯎꯗ|ꯂꯩꯇ", out):
        return "verify exception or condition"
    # In a request to bring someone or something, a bare "come" can
    # mistakenly leave a caregiver or the requested item behind.
    if re.match(r"^(?:please |kindly )?bring\b", source) and not re.search(
        "ꯄꯨꯔꯛ|ꯄꯨꯔꯀ|ꯄꯨꯂꯛ|ꯄꯨꯂꯀ|ꯄꯨꯕꯤ|ꯄꯨꯊꯣꯛ|ꯂꯣꯏꯅꯅ", out
    ):
        return "medical action changed"
    if issue:
        return issue
    if re.search(r"\bknees?\b", source) and "ꯈꯨꯛꯎ" not in out:
        return "verify anatomical term"
    # Prefer the unvoiced negative suffix after a final k, p or t.
    if negative and re.search(r"[ꯛꯞꯠ]ꯗꯦ(?:[꯫.!?, ]|$)", out):
        return "check negative ending"
    # A prior result can differ from a current one. Prefer an explicit past marker.
    if re.search(
        r"\b(?:was|were|tested) (?:positive|negative)\b", source
    ) and not re.search(r"ꯈꯤ|ꯈ꯭ꯔꯦ|ꯔꯝꯃꯤ|ꯂꯝꯃꯤ", out):
        return "verify timing of test result"
    if "not yet" in source and not re.search("ꯗ꯭ꯔꯤ|ꯇ꯭ꯔꯤ", out):
        return "verify pending result"
    if re.search(r"\b(?:if|unless)\b", source) and not re.search(
        "ꯂꯕꯗꯤ|ꯔꯕꯗꯤ|ꯂꯛꯄꯗꯤ|ꯂꯕꯗ|ꯔꯕꯗ", out
    ):
        return "verify condition"
    if re.search(r"\b(?:you|your)\b", source) and re.search("ꯅꯍꯥꯛ|ꯅꯪꯒꯤ", out):
        return "check respectful address"
    if re.search(
        r"\b(?:doses?|tablets?|(?:take|taking|taken) (?:this|your|the|any) medicines?|prescribed|(?:stop|discontinue) (?:taking|using))\b",
        source,
    ):
        return "verify medicine instructions"
    if re.search(r"\b(?:refuse|consent|agree to (?:the )?treatment)\b", source):
        return "verify consent and who decides"
    return ""
