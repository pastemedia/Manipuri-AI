"""MayekGrammar: conservative English-to-Mtei review cues from Lonmit and dialogue pairs."""

import re

# Match the predicate at a clause boundary, including elliptical "I have to, ...".
DUTY = re.compile(r"(?:[ꯀꯒ]ꯗꯕꯥ?ꯅꯤ|[ꯇꯗ](?:ꯕꯥ?)?\s+ꯌꯥꯗꯦ|ꯃꯊꯧ ꯇꯥꯏ)(?=$|[,꯫.!?])")
WH = {
    "where": ("ꯀꯗꯥꯏ", "ꯀꯗꯥꯌ"),
    "when": ("ꯀꯩꯗꯧꯉꯩ", "ꯀꯔꯝꯕꯥ ꯃꯇꯝ", "ꯀꯔꯝꯕ ꯃꯇꯝ"),
    "why": ("ꯀꯔꯤꯒꯤ", "ꯀꯔꯝꯅꯥ", "ꯀꯔꯤꯅꯣ"),
    "who": ("ꯀꯅꯥ",),
    "whom": ("ꯀꯅꯥ",),
    "whose": ("ꯀꯅꯥꯒꯤ",),
    "what": ("ꯀꯔꯤ",),
    "which": ("ꯀꯔꯝꯕ",),
    "how": ("ꯀꯃꯥꯏ", "ꯀꯔꯝ", "ꯀꯌꯥ"),
}

_RE_MULTI_SENT = re.compile(r"[.!?]\s+\S")
_RE_PAST_MODAL = re.compile(r"^(?:i|we|you|he|she|they) (?:must|should) have ")
_RE_FACT_KNOW = re.compile(r"(?:^| )ꯈꯪ(?:ꯏ|ꯕ꯭?ꯔꯥ)$")
_RE_KNOW_PERSON = re.compile(r"\bknows? (him|her|them|me|us|you)[?.!]?$")
_RE_KNOW_SKILL = re.compile(r"(?:i|we|you|he|she|they) knows? how to \w+[.!]?")
_RE_NEG_Q_CONTRACT = re.compile(
    r"^(?:don't|doesn't|didn't|haven't|hasn't|won't|can't|isn't|aren't|wasn't|weren't)\b"
)
_RE_NEG_Q_FULL = re.compile(
    r"^(?:do|does|did|have|has|will|can|is|are|was|were) "
    r"(?:i|we|you|he|she|they|(?:my|your|his|her|their|our|the) [a-z]+) not\b"
)
_RE_NEG_Q_END = re.compile(
    r"(?:[ꯗꯇ](?:꯭ꯔꯤ)?ꯕ꯭?ꯔꯥ|ꯣꯏꯗ꯭ꯔꯥ|[ꯗꯇ]꯭ꯔꯥ|ꯅꯠꯇ꯭ꯔꯥ|ꯂꯩꯇ꯭ꯔꯥ)$"
)
_RE_YES_NO_Q = re.compile(
    r"^(?:is|are|was|were|do|does|did|have|has|will|can|could|would|should)\b"
)
_RE_POLAR_END = ("ꯕ꯭ꯔꯥ", "ꯔꯕ꯭ꯔꯥ", "ꯂꯕ꯭ꯔꯥ", "ꯗ꯭ꯔꯤꯕ꯭ꯔꯥ", "ꯇ꯭ꯔꯤꯕ꯭ꯔꯥ")
_RE_NEG_CMD = re.compile(r"^(?:please )?(?:don't|do not) ")
_RE_NEG_CMD_SKIP = re.compile(r"[?,]|\band\b")
_RE_OFFER = re.compile(
    r"^let me (?:help|do|carry|bring|take|get|open|make|cook|show|clean)\b"
)
_RE_OBLIGATION = re.compile(r"^(?:i|we|you|he|she|they) (?:must|should|ha(?:ve|s) to)\b")
_RE_OBLIGATION_SKIP = re.compile(r"\b(?:be|have been|not|never|have done)\b")
_RE_INABILITY = re.compile(r"^(?:i|we|you|he|she|they) (?:cannot|can't)\b")
_RE_ABILITY_MNI = re.compile(r"ꯉꯝ|ꯌꯥ|ꯗꯦ|ꯇꯦ|ꯂꯣꯏ|ꯔꯣꯏ")
_RE_DECL_END = re.compile(r"(?:ꯈꯤ|ꯂꯤ|ꯔꯤ|ꯏ)$")


def review(english, target):
    """Return possible mismatches, never synthesize a replacement."""
    en = english.strip().lower().replace("’", "'")
    t = target.strip().rstrip("꯫.!?")
    issues = set()
    if not t or _RE_MULTI_SENT.search(en):
        return issues
    if _RE_PAST_MODAL.match(en):
        return issues
    # Common Errors §8.3. Limit the hint to a literal fact verb.
    if _RE_FACT_KNOW.search(t):
        if _RE_KNOW_PERSON.search(en):
            issues.add("know a person")
        if _RE_KNOW_SKILL.fullmatch(en):
            issues.add("know a skill")
    if en.endswith("?") and en.count("?") == 1:
        word = en.split()[0]
        if _RE_NEG_Q_CONTRACT.match(en) or _RE_NEG_Q_FULL.match(en):
            if not _RE_NEG_Q_END.search(t):
                issues.add("negative question ending")
        if word in WH:
            if not any(form in t for form in WH[word]):
                issues.add("question word")
            elif " or " not in en and t.endswith(_RE_POLAR_END):
                issues.add("wh question ending")
        if _RE_YES_NO_Q.match(en):
            if " or " not in en and not t.endswith(("ꯔꯥ", "ꯂꯥ", "ꯅꯦ", "ꯔ", "ꯂ")):
                issues.add("yes/no ending")
    if _RE_NEG_CMD.match(en) and not _RE_NEG_CMD_SKIP.search(en):
        if not t.endswith(("ꯀꯅꯨ", "ꯒꯅꯨ")):
            issues.add("negative command")
    elif en.startswith("please ") and "?" not in en and "," not in en:
        if _RE_DECL_END.search(t):
            issues.add("polite request ending")
    if en.startswith(("let's ", "let us ")) and not t.endswith(("ꯁꯤ", "ꯁꯤꯅꯦ")):
        issues.add("inclusive invitation")
    if _RE_OFFER.match(en) and t.endswith(("ꯕꯤꯌꯨ", "ꯄꯤꯌꯨ")):
        issues.add("offer versus request")
    if _RE_OBLIGATION.match(en):
        if not _RE_OBLIGATION_SKIP.search(en) and not DUTY.search(t):
            issues.add("obligation")
    if _RE_INABILITY.match(en) and "?" not in en and "," not in en:
        if not _RE_ABILITY_MNI.search(t):
            issues.add("ability negation")
    return issues
