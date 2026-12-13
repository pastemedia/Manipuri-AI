"""Conservative second opinion from a separately trained vocabulary decoder."""

import re

import reader
from lessons import inspect

from .store import script

# A match identifies a reading to check. Never splice a dictionary form into a draft.
# Only use English contexts that distinguish the readings in the lesson set.
PATTERNS = (
    (r"my (?:younger|little) sister", "younger sister", ("ꯏꯆꯜ",)),
    (r"my (?:older|elder) sister", "elder sister", ("ꯏꯆꯦ",)),
    (r"my (?:younger|little) brother", "younger brother", ("ꯏꯅꯥꯎ",)),
    (r"my (?:older|elder) brother", "elder brother", ("ꯇꯥꯃꯣ|ꯏꯌꯥꯝꯕ",)),
    (r"my grandmother", "grandmother", ("ꯏꯕꯣꯛ",)),
    (r"river ?bank|bank of the river", "river bank", ("ꯇꯣꯔꯕꯥ[ꯟꯜ]",)),
    (
        r"bank (?:opens?|closes?|loan|account)|(?:deposit\w*|loan|salary|money|cash) (?:\w+ ){0,4}bank",
        "financial bank",
        ("ꯕꯦ(?:ꯡꯛ|ꯪꯛ|ꯉ꯭ꯛ)",),
    ),
    (
        r"(?:buy|buys|bought|sell|sells|sold|kilos? of) (?:the |some )?rice",
        "rice grain",
        ("ꯆꯦꯡ",),
    ),
    (
        r"(?:cook(?:ed|ing|s)?|ate|eat(?:ing|s)?) (?:the |some )?rice",
        "rice meal",
        ("ꯆꯥꯛ",),
    ),
    (r"(?:ha(?:d|ve|s)|ate|eat|after|before) breakfast", "breakfast", ("ꯑꯌꯨꯛ", "ꯆꯥꯛ|ꯆꯥꯅ")),
    (
        r"(?:run|runs|ran) (?:a |the |this )?(?:software|program)",
        "execute software",
        ("ꯆꯂꯥꯏ|ꯆꯠꯊ", "ꯁꯣꯐ|ꯄ꯭ꯔꯣꯒ"),
    ),
    (r"(?:got|get|gets) the green light (?:to|for)", "approval", ("ꯑꯌꯥꯕ|ꯌꯥꯊꯪ",)),
    (
        r"(?:saw|see) (?:a|the) green light|green light (?:flashed|went out)",
        "green signal",
        ("ꯑꯁ[ꯪꯡ]ꯕ", "ꯃꯉꯥꯜ|ꯃꯩ|ꯂꯥꯏꯠ"),
    ),
    (r"light (?:bag|box)", "weight", ("ꯌꯥꯡꯕ",)),
    (r"association between", "relationship", ("ꯃꯔꯤ",)),
    (r"(?:in|during) may", "month of May", ("ꯃꯦ(?:ꯗꯥ|ꯏ| ꯊꯥ)",)),
    (r"(?:in|during) march", "month of March", ("ꯃꯥꯔ꯭?ꯆ",)),
    (r"lake", "lake", ("ꯄꯥꯠ",)),
    (r"trees?", "tree", ("ꯎꯄꯥꯜ|ꯎꯄꯥꯝ|ꯎꯄꯥꯃ|ꯎꯄꯥꯟ",)),
    (r"seeds?", "seed", ("ꯃꯔꯨ",)),
)
RULES = [(re.compile(r"\b(?:" + p + r")\b"), name, cues) for p, name, cues in PATTERNS]
# Keep complex, clinical, quoted and negative sentences on the original route.
SKIP = re.compile(
    r"\b(?:no|never|not|cannot|without|neither|unless|none|nothing|nobody|nor|"
    r"and|or|but|although|because|if|while|that|which|said|told|asked|"
    r"patient|tablets?|doctor|medicines?|dose|nurse|hospital|pills?)\b"
)
KEEP = {
    "who": "ꯀꯅꯥ",
    "what": "ꯀꯔꯤ",
    "when": "ꯀꯩꯗꯧꯉꯩ",
    "where": "ꯀꯗꯥꯏ",
    "why": "ꯀꯔꯤꯒꯤ",
    "can": "ꯉꯝ",
    "today": "ꯉꯁꯤ",
    "yesterday": "ꯉꯔꯥꯡ",
    "tomorrow": "ꯍꯌꯦꯡ",
    "mani": "ꯃꯅꯤ",
    "tomba": "ꯇꯣꯝꯕ",
    "bina": "ꯕꯤꯅꯥ",
    "thoibi": "ꯊꯣꯏꯕꯤ",
    "computer": "ꯀꯝꯄ꯭ꯌꯨꯇꯔ",
    "program": "ꯄ꯭ꯔꯣꯒ",
    "river": "ꯇꯨꯔꯦꯜ",
    "boat": "ꯍꯤ",
    "window": "ꯊꯣꯡꯅꯥꯎ",
    "teacher": "ꯑꯣꯖꯥ",
    "book": "ꯂꯥꯏꯔꯤꯛ",
    "children": "ꯑꯉꯥꯡ",
    "bag": "ꯈꯥꯎ",
    "box": "ꯎꯄꯨ",
}


def consider(en, best, decode, checks, negative):
    """Try one full decode when a single reading appears to be missing."""
    text, issue = best
    x = " ".join(en.lower().split())
    tokens = x.rstrip(".?!").split()
    if (
        issue
        or script(text) != "Mtei"
        or len(tokens) > 14
        or not re.fullmatch(r"[a-z ]+[.!?]?", x)
        or SKIP.search(x)
        or negative.search(text)
        or tokens.count("bank") > 1
    ):
        return best, ""
    readings = [(name, cues) for pattern, name, cues in RULES if pattern.search(x)]
    if len(readings) != 1:
        return best, ""
    name, cues = readings[0]

    def fits(draft):
        return all(re.search(cue, draft) for cue in cues)

    if fits(text):
        return best, ""
    note = "review word sense (" + name + ")"
    try:
        alt, problem = decode(en)
    except (RuntimeError, ValueError, OSError):
        return best, note + ", vocabulary reader unavailable"
    if (
        problem
        or not fits(alt)
        or script(alt) != "Mtei"
        or any(en.count(c) != alt.count(c) for c in "?!")
        or alt.count("꯫") > 1
        or negative.search(alt)
        or not 0.55 * len(text) <= len(alt) <= 1.6 * len(text) + 8
        or any(v in text and v not in alt for k, v in KEEP.items() if k in tokens)
        or reader.review(en, alt)
        or inspect(en, alt)
        or checks(alt)
    ):
        return best, note + ", unresolved"
    return (alt, problem), note + ", vocabulary reader, previous draft " + text
