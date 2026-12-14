"""Sampling cues for extra practice on existing, reviewed parallel sentences."""
import re

# These are sampling cues, not grammatical labels or translation rules.
CUES = {
    'negation': r"\b(?:not|never|cannot|neither|without|no longer)\b|n['’]t\b",
    'condition': r"\b(?:if|unless|provided that|even though|although|as soon as)\b",
    'request': r"^(?:please|kindly|(?:could|would|can|will) you)\b|\bplease\b",
    'question': r"^(?:who|whom|whose|what|which|when|why|where|how|is|are|was|were|does|did|do|has|have|can|could|will|would|should)\b|\?$",
    'clause': r"\b(?:who|which|whose|whom|where|because|while|before|after|until|that (?:the|he|she|they|we|i|you))\b",
    'modal': r"\b(?:must|should|might|could|may|would|need to|have to)\b",
}
PATTERNS = [(name, re.compile(pattern, re.IGNORECASE)) for name, pattern in CUES.items()]


def grammar_cue(text):
    for name, pattern in PATTERNS:
        if pattern.search(text.strip()):
            return name
    return None


def replay_indices(examples, rng, cap=650):
    """Sample each matched index at most once, limiting common constructions."""
    groups = {name: [] for name in CUES}
    for index, text in examples:
        cue = grammar_cue(text)
        if cue:
            groups[cue].append(index)
    return {name: rng.sample(rows, min(cap, len(rows))) for name, rows in groups.items()}


BPCC_HUMAN = {
    f"https://huggingface.co/datasets/ai4bharat/BPCC/blob/main/{part}/mni_Mtei.tsv"
    for part in ("daily", "wiki")
}


def contrast_cue(en, mni):
    """Look for compatible cues on both sides of a human pair. Never edit it."""
    en = en.strip().lower()
    if en.startswith("where "):
        # The source form also starts with the location form.
        if re.search(r"\bfrom\b", en) or "ꯀꯗꯥꯏꯗꯒꯤ" in mni:
            if re.search(r"\bfrom\b", en) and "ꯀꯗꯥꯏꯗꯒꯤ" in mni:
                return "where_from"
            return None
        if "ꯀꯗꯥꯏꯗ" in mni:
            if re.search(r"\b(?:go|going|goes|went)\b", en) and "ꯆꯠ" in mni:
                return "where_go"
            if re.match(r"where (?:am|is|are|was|were)\b", en) and "ꯂꯩ" in mni:
                return "where_place"
        return None
    if en.startswith("what ") and "ꯀꯔꯤ" in mni:
        return "what"
    if re.search(r"\byou(?:r|rs)?\b", en):
        # Address is not unambiguously specified by English "you".
        forms = {label for label, prefixes in (
            ("you_plural", ("ꯅꯈꯣꯏ",)), ("you_respectful", ("ꯑꯗꯣꯝ",)),
            ("you_singular", ("ꯅꯪ", "ꯅꯍꯥꯛ")))
            if any(word.startswith(prefixes) for word in mni.split())}
        if len(forms) == 1:
            return forms.pop()
    if re.search(r"\b(?:home|house)\b", en) and "ꯌꯨꯝ" in mni:
        return "home"
    if re.search(r"\b(?:go|going|goes|went)\b", en) and "ꯆꯠ" in mni:
        return "movement"
    return None


def contrast_indices(examples, rng, cap=128):
    """Sample audited BPCC train indices once at most, capping frequent cues."""
    groups = {}
    for index, row in examples:
        if (row.get("source") not in BPCC_HUMAN or row.get("review") != "human"
                or row.get("license") != "CC-BY-4.0" or row.get("reuse_allowed") is not True
                or row.get("feedback_id") or not row.get("review_evidence")):
            continue
        cue = contrast_cue(row["en"], row["mni"])
        if cue:
            groups.setdefault(cue, []).append(index)
    return {name: rng.sample(ids, min(cap, len(ids))) for name, ids in groups.items()}
