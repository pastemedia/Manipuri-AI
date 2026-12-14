"""MayekGrammar: conservative English-to-Mtei review cues from Lonmit and dialogue pairs."""

import re

# Match the predicate at a clause boundary, including elliptical "I have to, ...".
DUTY = re.compile(r"(?:[ꯀꯒ]ꯗꯕꯥ?ꯅꯤ|[ꯇꯗ](?:ꯕꯥ?)?\s+ꯌꯥꯗꯦ|ꯃꯊꯧ ꯇꯥꯏ)(?=$|[,꯫.!?])")
WH = {
    "where": ("ꯀꯗꯥꯏ", "ꯀꯗꯥꯌ"),
    "when": ("ꯀꯩꯗꯧꯉꯩ", "ꯀꯔꯝꯕꯥ ꯃꯇꯝ"),
    "why": ("ꯀꯔꯤꯒꯤ", "ꯀꯔꯝꯅꯥ", "ꯀꯔꯤꯅꯣ"),
    "who": ("ꯀꯅꯥ",),
}


def review(english, target):
    """Return possible mismatches, never synthesize a replacement."""
    en = english.strip().lower().replace("’", "'")
    t = target.strip().rstrip("꯫.!?")
    issues = set()
    if not t or re.search(r"[.!?]\s+\S", en):
        return issues
    if re.match(r"^(?:i|we|you|he|she|they) (?:must|should) have ", en):
        return issues
    # Common Errors §8.3. Limit the hint to a literal fact verb.
    if re.search(r"(?:^| )ꯈꯪ(?:ꯏ|ꯕ꯭?ꯔꯥ)$", t):
        if re.search(r"\bknows? (him|her|them|me|us|you)[?.!]?$", en):
            issues.add("know a person")
        if re.fullmatch(r"(?:i|we|you|he|she|they) knows? how to \w+[.!]?", en):
            issues.add("know a skill")
    if en.endswith("?") and en.count("?") == 1:
        word = en.split()[0]
        if re.match(r"^(?:don't|didn't|haven't|won't) you ", en):
            if not re.search(r"(?:[ꯗꯇ](?:꯭ꯔꯤ)?ꯕ꯭?ꯔꯥ|ꯣꯏꯗ꯭ꯔꯥ|ꯇ꯭ꯔꯥ)$", t):
                issues.add("negative question ending")
        if word in WH and not any(form in t for form in WH[word]):
            issues.add("question word")
        if re.match(r"^(?:is|are|do|does|did|have|has|will|can|could|would)\b", en):
            if " or " not in en and not t.endswith(("ꯔꯥ", "ꯂꯥ", "ꯅꯦ", "ꯔ", "ꯂ")):
                issues.add("yes/no ending")
    if re.match(r"^(?:please )?(?:don't|do not) ", en) and not re.search(
        r"[?,]|\band\b", en
    ):
        if not t.endswith(("ꯀꯅꯨ", "ꯒꯅꯨ")):
            issues.add("negative command")
    if en.startswith(("let's ", "let us ")) and not t.endswith("ꯁꯤ"):
        issues.add("inclusive invitation")
    if en.startswith("let me help you") and t.endswith(("ꯕꯤꯌꯨ", "ꯄꯤꯌꯨ")):
        issues.add("offer versus request")
    if re.match(r"^(?:i|we|you|he|she|they) (?:must|should|ha(?:ve|s) to)\b", en):
        if not re.search(
            r"\b(?:be|have been|not|never|have done)\b", en
        ) and not DUTY.search(t):
            issues.add("obligation")
    return issues
