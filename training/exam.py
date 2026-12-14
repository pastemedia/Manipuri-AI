"""Preserve paper structure and math locally. No answer key or training text is loaded."""

import re
from dataclasses import dataclass
from itertools import islice

# Never pass numbering, choice letters, score boxes or answer lines to the decoder.
LABEL = re.compile(
    r"(?:Q(?:uestion)?\.?\s*\d+(?:[.):])?|\d+(?:[.)]|:)|\((?:[A-Ha-h]|[ivxIVX]{1,5}|\d+)\)|[A-Ha-h][.)])(?=\s|$)"
)
OPTIONS = re.compile(r"(?<!\S)\([a-hA-H]\)(?=\s)")
SCORE = re.compile(
    r"\s*(?:\[\s*\d+(?:\s*([×x+]\s*\d+|=\s*\d+))*\s*(?:marks?|points?)?\s*\]|\(\s*\d+\s*(?:marks?|points?)\s*\))$",
    re.IGNORECASE,
)
NUMBER = r"\d+(?:\.\d+)?"
MATH = re.compile(r"[a-zA-Z0-9₀-₉⁰¹²³⁴⁵⁶⁷⁸⁹\s.,:(){}\[\]=%°×÷+*/−–\-^<>≤≥≠√π₹_?]+")
UNIT = r"(?:[A-Za-z]|cm|km|mm|kg|mg|ml|min|sin|cos|tan|log)"
COMMANDS = {
    "solve": "ꯄꯥꯎꯈꯨꯝ ꯄꯨꯊꯣꯛꯎ",
    "simplify": "ꯂꯥꯏꯊꯣꯛꯎ",
    "evaluate": "ꯃꯃꯜ ꯄꯨꯊꯣꯛꯎ",
    "calculate": "ꯄꯥꯊꯣꯛꯎ",
    "factorise": "ꯐꯦꯛꯇꯔꯁꯤꯡ ꯄꯨꯊꯣꯛꯎ",
}
HEADINGS = {
    "section": "ꯁꯔꯨꯛ",
    "part": "ꯁꯔꯨꯛ",
    "class": "ꯀ꯭ꯂꯥꯁ",
    "grade": "ꯀ꯭ꯂꯥꯁ",
    "roll number": "ꯔꯣꯜ ꯅꯝꯕꯔ",
    "name": "ꯃꯤꯡ",
    "time": "ꯃꯇꯝ",
    "time allowed": "ꯄꯤꯔꯤꯕ ꯃꯇꯝ",
    "full marks": "ꯑꯄꯨꯟꯕ ꯃꯥꯔꯛ",
    "total marks": "ꯑꯄꯨꯟꯕ ꯃꯥꯔꯛ",
    "maximum marks": "ꯈ꯭ꯋꯥꯏꯗꯒꯤ ꯌꯥꯝꯕ ꯃꯥꯔꯛ",
}
SUBJECTS = {
    "mathematics": "ꯆꯩꯁꯤꯡꯂꯣꯟ",
    "science": "ꯁꯥꯏꯟꯁ",
    "social science": "ꯁꯣꯁꯤꯌꯦꯜ ꯁꯥꯏꯟꯁ",
    "reading comprehension": "ꯄꯥꯔꯒ ꯋꯥꯍꯟꯊꯣꯛ ꯈꯡꯕ",
    "grammar": "ꯂꯣꯟꯃꯤꯠ",
    "geography": "ꯂꯃꯂꯣꯟ",
    "history": "ꯄꯨꯋꯥꯔꯤ",
    "or": "ꯅꯠꯇ꯭ꯔꯒ",
    "true": "ꯑꯆꯨꯝꯕ",
    "false": "ꯑꯔꯥꯟꯕ",
}
# Option labels have no sentence context. Keep subject terms consistent.
TERMS = {
    "water": "ꯏꯁꯤꯡ",
    "air": "ꯅꯨꯡꯁꯤꯠ",
    "soil": "ꯂꯩꯕꯥꯛ",
    "stone": "ꯅꯨꯡ",
    "sand": "ꯂꯩꯉꯣꯏ",
    "wood": "ꯎ",
    "iron": "ꯌꯣꯠ",
    "gold": "ꯁꯅꯥ",
    "silver": "ꯂꯨꯄꯥ",
    "sun": "ꯅꯨꯃꯤꯠ",
    "moon": "ꯊꯥ",
    "sky": "ꯑꯇꯤꯌꯥ",
    "sunlight": "ꯅꯨꯃꯤꯠꯀꯤ ꯃꯉꯥꯜ",
    "sugar": "ꯆꯤꯅꯤ",
    "salt": "ꯊꯨꯝ",
    "leaf": "ꯎꯅꯥ",
    "flower": "ꯂꯩ",
    "fruit": "ꯎꯍꯩ",
    "seed": "ꯃꯔꯨ",
    "river": "ꯇꯨꯔꯦꯜ",
    "hill": "ꯆꯤꯡ",
    "mountain": "ꯆꯤꯡꯖꯥꯎ",
    "valley": "ꯇꯝꯄꯥꯛ",
    "plain": "ꯇꯝꯄꯥꯛ",
    "lake": "ꯄꯥꯠ",
    "pond": "ꯄꯨꯈ꯭ꯔꯤ",
    "ice": "ꯎꯟ",
    "imphal": "ꯏꯝꯐꯥꯜ",
    "thoubal": "ꯊꯧꯕꯥꯜ",
    "manipur": "ꯃꯅꯤꯄꯨꯔ",
    "oxygen": "ꯑꯣꯛꯁꯤꯖꯦꯟ",
    "nitrogen": "ꯅꯥꯏꯇ꯭ꯔꯣꯖꯦꯟ",
    "hydrogen": "ꯍꯥꯏꯗ꯭ꯔꯣꯖꯦꯟ",
    "carbon dioxide": "ꯀꯥꯔꯕꯟ ꯗꯥꯏꯑꯣꯛꯁꯥꯏꯗ",
}


def notation(x):
    # Accept variables, SI units and subscripted formulae, never prose.
    if not MATH.fullmatch(x):
        return False
    if re.fullmatch(r"(?:[A-Z][a-z]?[0-9₀-₉]*)+", x) and re.search("[0-9₀-₉]", x):
        return True
    if any(
        not re.fullmatch(UNIT, t, re.IGNORECASE) for t in re.findall("[a-zA-Z]+", x)
    ):
        return False
    return bool(re.search(r"[0-9₀-₉=+×÷/²°√<>]", x) or re.fullmatch("[a-zA-Z]", x))


def structured(x, option=False):
    if (
        m := re.fullmatch(
            r"(section|part)(\s+)([A-Z]|[IVX]+|\d+)(\s*[-—–:]\s*)(.+)", x, re.IGNORECASE
        )
    ) and m[5].lower() in SUBJECTS:
        return HEADINGS[m[1].lower()] + m[2] + m[3] + m[4] + SUBJECTS[m[5].lower()]
    if m := re.fullmatch(
        r'write (?:the |an? )?(opposite|plural|singular|meaning|synonym|antonym)(?: form)? of (["“‘\'][^"”’\']+["”’\'])\.?',
        x,
        re.IGNORECASE,
    ):
        term = {
            "opposite": "ꯑꯣꯟꯅꯕ ꯋꯥꯍꯩ",
            "antonym": "ꯑꯣꯟꯅꯕ ꯋꯥꯍꯩ",
            "meaning": "ꯋꯥꯍꯟꯊꯣꯛ",
            "plural": "ꯃꯁꯤꯡ ꯌꯥꯝꯕ ꯎꯠꯄ ꯃꯑꯣꯡ",
            "singular": "ꯃꯁꯤꯡ ꯑꯃ ꯎꯠꯄ ꯃꯑꯣꯡ",
            "synonym": "ꯋꯥꯍꯟꯊꯣꯛ ꯆꯞ ꯃꯥꯟꯅꯕ ꯋꯥꯍꯩ",
        }[m[1].lower()]
        return m[2] + "ꯒꯤ " + term + " ꯏꯌꯨ꯫"
    if m := re.fullmatch(
        r"(answer|attempt) (any|only) (\d+) (of the following )?questions\.?",
        x,
        re.IGNORECASE,
    ):
        head = "ꯃꯈꯥꯒꯤ ꯋꯥꯍꯪꯁꯤꯡꯒꯤ ꯃꯅꯨꯡꯗ " if m[4] else "ꯋꯥꯍꯪ "
        limit = " ꯍꯦꯛꯇ" if m[2].lower() == "any" else " ꯈꯛꯇꯡ"
        return head + m[3] + limit + "ꯒꯤ ꯄꯥꯎꯈꯨꯝ ꯄꯤꯌꯨ꯫"
    if m := re.fullmatch(
        r"(?:write (?:your |the )?answer|answer) in (?:no more than|not more than|at most|at least|about) (\d+) words\.?",
        x,
        re.IGNORECASE,
    ):
        limit = "ꯌꯥꯝꯗ꯭ꯔꯕꯗ " if "at least" in x.lower() else ""
        ending = (
            " ꯔꯣꯝꯗ ꯏꯌꯨ꯫" if "about" in x.lower() else "ꯗ ꯏꯌꯨ꯫" if limit else " ꯍꯦꯟꯗꯅ ꯏꯌꯨ꯫"
        )
        return "ꯄꯥꯎꯈꯨꯝ ꯑꯗꯨ " + limit + "ꯋꯥꯍꯩ " + m[1] + ending
    if x.lower() in SUBJECTS:
        return SUBJECTS[x.lower()]
    if option and x.lower() in TERMS:
        return TERMS[x.lower()]
    if notation(x):
        return x
    if m := re.fullmatch(
        r"(section|part|class|grade)([ :.-]+)([A-Z]|[IVX]+|\d+)", x, re.IGNORECASE
    ):
        return HEADINGS[m[1].lower()] + m[2] + m[3]
    if m := re.fullmatch(
        r"(name|roll number|full marks|total marks|maximum marks)(\s*:\s*)([\d_ .-]*)",
        x,
        re.IGNORECASE,
    ):
        return HEADINGS[m[1].lower()] + m[2] + m[3]
    if m := re.fullmatch(
        r"(time|time allowed)(\s*:\s*)(\d+)\s+(hours?|minutes?)", x, re.IGNORECASE
    ):
        return (
            HEADINGS[m[1].lower()]
            + m[2]
            + ("ꯄꯨꯡ " if m[4].lower().startswith("hour") else "ꯃꯤꯅꯤꯠ ")
            + m[3]
        )
    if (
        m := re.fullmatch(
            r"(solve|simplify|evaluate|calculate|factorise)(\s*:\s*)(.+)",
            x,
            re.IGNORECASE,
        )
    ) and notation(m[3]):
        return COMMANDS[m[1].lower()] + m[2] + m[3]
    if (
        m := re.fullmatch(
            r"(?:solve for|find the value of) ([a-zA-Z])(\s*:\s*)(.+)", x, re.IGNORECASE
        )
    ) and notation(m[3]):
        return m[1] + "ꯒꯤ ꯃꯃꯜ ꯄꯨꯊꯣꯛꯎ" + m[2] + m[3]
    if (
        m := re.fullmatch(r"(?:find the value of|evaluate) (.+?)\.?", x, re.IGNORECASE)
    ) and notation(m[1]):
        return m[1] + "ꯒꯤ ꯃꯃꯜ ꯄꯨꯊꯣꯛꯎ꯫"
    if m := re.fullmatch(rf"subtract ({NUMBER}) from ({NUMBER})\.?", x, re.IGNORECASE):
        return f"{m[2]}ꯗꯒꯤ {m[1]} ꯍꯟꯊꯍꯜꯂꯨ꯫"
    if m := re.fullmatch(
        rf"(add|multiply|divide) ({NUMBER}) (to|and|by) ({NUMBER})\.?", x, re.IGNORECASE
    ):
        if m[1].lower() == "add" and m[3].lower() in ("and", "to"):
            return f"{m[2]} ꯑꯃꯁꯨꯡ {m[4]} ꯄꯨꯟꯁꯤꯟꯂꯨ꯫"
        if m[1].lower() == "divide" and m[3].lower() == "by":
            return f"{m[2]} ꯑꯗꯨ {m[4]}ꯅ ꯌꯦꯟꯊꯣꯛꯎ꯫"
        if m[1].lower() == "multiply" and m[3].lower() in ("and", "by"):
            return f"{m[2]} × {m[4]} ꯄꯥꯊꯣꯛꯎ꯫"
    if m := re.fullmatch(
        rf"convert ({NUMBER}) (mm|cm|m|km|kg|g|ml|l) (?:to|into) (mm|cm|m|km|kg|g|ml|l)\.?",
        x,
        re.IGNORECASE,
    ):
        return f"{m[1]} {m[2]} ꯑꯗꯨ {m[3]}ꯗ ꯑꯣꯟꯊꯣꯛꯎ꯫"
    return None


def comparison(en):
    """Rescue only a simple comparison rejected for repeating a noun."""
    m = re.fullmatch(
        r"what is the difference between (?:an? )?([a-z]+) and (?:an? )?([a-z]+)\?",
        en,
        re.IGNORECASE,
    )
    if m:
        a, b = (TERMS.get(n.lower()) for n in m.groups())
        if a and b and a != b:
            return f"{a} ꯑꯃꯁꯨꯡ {b} ꯑꯅꯤꯒꯤ ꯃꯔꯛꯇ ꯀꯔꯤ ꯈꯦꯠꯅꯕꯒꯦ?"
    return None


def phrase(en, out):
    """Make the companion explicit in who-questions about shared travel."""
    if (
        re.search(
            r"^who (?:walked|went|came|ran|travelled|traveled)\b.*\bwith (?:the|a|an|his|her|their)\b",
            en,
            re.IGNORECASE,
        )
        and "ꯂꯣꯏꯅ" not in out
        and "ꯑꯗꯨꯒ ꯀꯅꯥꯅ " in out
        and out.endswith("?")
    ):
        return out.replace("ꯑꯗꯨꯒ ꯀꯅꯥꯅ ", "ꯑꯗꯨꯒ ꯀꯅꯥ ꯂꯣꯏꯅꯅ ", 1)
    return out


def meaning(en, out, issue):
    """Apply to complete neural candidates, after the normal document checks."""
    if re.search(
        r"\b(?:difference[s]? between|compare|contrast)\b", en, re.IGNORECASE
    ) and re.search(
        r"(?<![ꯀ-꯭])([ꯀ-꯭]{2,})\s+(?:ꯑꯃꯁꯨꯡ|ꯑꯃꯗꯤ|ꯑꯗꯨꯒ)\s+\1(?:ꯒꯤ|ꯀꯤ)?(?=\s|[?꯫]|$)", out
    ):
        return "comparison repeats the same term"
    if re.search(r"\b(?:incorrect|false|wrong)\b", en, re.IGNORECASE) and not re.search(
        "ꯔꯥꯟ|ꯔꯥꯜ|ꯅꯠꯇ|ꯆꯨꯝꯗ", out
    ):
        return "check incorrect versus correct"
    if re.search(
        r"\b(?:do not|must not|not allowed)\b", en, re.IGNORECASE
    ) and not re.search("ꯒꯅꯨ|ꯀꯅꯨ|ꯌꯥꯗꯦ|ꯌꯥꯔꯣꯏ|ꯌꯥꯂꯣꯏ", out):
        return "check exam prohibition"
    if re.search(r"\bnot\b", en, re.IGNORECASE) and issue == "check negative meaning":
        return "check negative question"
    if issue:
        return issue
    checks = [
        (r"\bmountains?\b", "ꯆꯤꯡꯖꯥꯎ", "verify mountain versus hill"),
        (r"\breverse order\b", "ꯑꯣꯟ|ꯍꯟꯗꯣꯛ|ꯃꯀꯣꯛ ꯃꯀꯨ", "verify ordering"),
        (r"\bany \d+", r"ꯍꯦꯛꯇ|ꯈꯜ|ꯈꯟ", "verify free choice"),
        (r"\bonly\b", r"ꯈꯛ|ꯈꯠ", "verify limit"),
        (r"\b(?:all|every) questions?\b", r"ꯄꯨꯝ|ꯈꯨꯗꯤꯡ", "verify scope"),
        (r"\bafternoon\b", "ꯅꯨꯡꯊꯤꯜ|ꯅꯨꯡꯊꯤꯂ", "verify time of day"),
        (r"\bexercise books?\b", "ꯅꯣꯠ|ꯈꯥꯇꯥ|ꯏꯐꯝ", "verify notebook"),
        (r"\bdraw\b", "ꯌꯦꯛ", "verify drawing instruction"),
        (r"\bpassage\b", "ꯋꯥꯔꯦꯡ", "verify passage versus sentence"),
        (r"\bwhy\b", "ꯀꯔꯤꯒꯤ|ꯃꯔꯝ", "verify request for a reason"),
        (r"\bhow many\b", "ꯀꯌꯥ", "verify quantity question"),
        (r"\bmarks?\b", "ꯃꯥꯔꯛ|ꯈꯨꯗꯝ", "verify marks"),
        (r"\bweather\b.+\bclimate\b", "ꯀ꯭ꯂꯥꯏꯃꯦꯠ", "verify weather versus climate"),
    ]
    for pattern, token, warning in checks:
        if re.search(pattern, en, re.IGNORECASE) and not re.search(token, out):
            return warning
    return ""


@dataclass
class Piece:
    source: str
    text: str | None = None
    method: str = "layout"
    issue: str = ""


def body(doc, x, choice):
    if not x:
        return
    direct = doc.direct(x)
    if direct:
        from reader import review

        text, method = direct
        yield Piece(x, text, method, review(x, text))
        return
    # Permit a trailing answer line even when the prompt is translated neurally.
    if m := re.fullmatch(r"(.+?)(\s+_{2,}[.?!]?)", x):
        yield from body(doc, m[1], choice)
        yield Piece(m[2], m[2])
        return
    result = structured(x, choice)
    if result is not None:
        yield Piece(x, result, "exam format" if result != x else "notation")
    elif not re.search("[A-Za-z]", x):
        yield Piece(x, x, "notation")
    elif re.search(
        r"[_]{2,}|[=<>×÷±√π°²³%₹$^]|(?:\b[A-Za-z]|\d)\s*[-+*/−]\s*(?:[A-Za-z]\b|\d)|\b[A-Za-z]\d|\b\d+(?:\.\d+)?\s*(?:cm|km|mm|m|kg|ml|mg|g|l)\b|[₀-₉]",
        x,
    ):
        # Withhold unsupported embedded notation. Never give a plausible
        # translation in which a variable, unit or blank could have disappeared.
        yield Piece(x, x, "notation", "translate surrounding text and verify notation")
    else:
        yield Piece(x)


def plan(doc, line):
    """Split only at unambiguous item boundaries, retaining every source character."""
    x = line
    if x.isspace():
        return [Piece(line, line)]
    indent = x[: len(x) - len(x.lstrip())]
    tail = x[len(x.rstrip()) :]
    x = x.strip()
    pieces = [Piece(indent, indent)]
    if m := SCORE.search(x):
        tail = x[m.start() :] + tail
        x = x[: m.start()]
    eq = OPTIONS.findall(x)
    if len(eq) > 1:
        starts = [m.start() for m in OPTIONS.finditer(x)]
        if starts[0]:
            starts.insert(0, 0)
        for i, j in zip(starts, starts[1:] + [len(x)], strict=True):
            pieces.extend(plan(doc, x[i:j]))
    else:
        choice = False
        while m := LABEL.match(x):
            choice = choice or bool(re.fullmatch(r"\(?[A-Ha-h][.)]", m[0]))
            rest = x[m.end() :].lstrip()
            label = x[: len(x) - len(rest)]
            pieces.append(Piece(label, label))
            x = rest
        pieces.extend(body(doc, x, choice))
    pieces.append(Piece(tail, tail))
    return [p for p in pieces if p.source]


def paper_stream(doc, text):
    yield from line_stream(doc, text, plan)


def line_stream(doc, text, planner):
    """One audit record per printed item. Batch free text for neural translation."""
    from reader import BLOCKED

    lines = iter(text.splitlines(keepends=True))
    while block := list(islice(lines, 48)):
        plans = [planner(doc, line) for line in block]
        pending = [p for parts in plans for p in parts if p.text is None]
        if pending:
            joined = "\n".join(p.source for p in pending)
            drafts = iter(doc.plain_stream(joined))
            for i, p in enumerate(pending):
                if i and next(drafts)[0] != "\n":
                    raise ValueError("Lost paper line boundary")
                en = ""
                methods = []
                issues = []
                p.text = ""
                while len(en) < len(p.source):
                    start, out, method, issue = next(drafts)
                    en += start
                    p.text += out
                    if method != "copy":
                        methods.append(method)
                    if issue:
                        issues.append(issue)
                if en != p.source:
                    raise ValueError("Misaligned question")
                p.method = " + ".join(dict.fromkeys(methods))
                p.issue = ", ".join(dict.fromkeys(issues))
                if (
                    planner is plan
                    and p.issue == "comparison repeats the same term"
                    and (gloss := comparison(p.source))
                ):
                    p.text = gloss
                    p.method = "exam glossary"
                    p.issue = "verify comparison terms"
        for line, parts in zip(block, plans, strict=True):
            if "".join(p.source for p in parts) != line:
                raise ValueError("Lost question label")
            end = line[len(line.rstrip("\r\n")) :]
            src = line[: -len(end)] if end else line
            if src:
                methods = " + ".join(
                    dict.fromkeys(p.method for p in parts if p.method != "layout")
                )
                warn = ", ".join(dict.fromkeys(p.issue for p in parts if p.issue))
                value = "".join(
                    "⟦" + p.source + "⟧"
                    if p.method == "personal" and p.issue in BLOCKED
                    else p.text
                    for p in parts
                )
                yield src, value[: -len(end)] if end else value, methods or "copy", warn
            if end:
                yield end, end, "copy", ""
