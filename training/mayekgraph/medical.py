"""User-supplied clinic vocabulary for reviewing existing decoder beams."""

import re

# English cue, preferred Mayek, known alternative surfaces. These are
# preferences for this register, not judgments of clinical equivalence.
TERMS = {
    "blood test": ("ꯏ ꯇꯦꯁꯠ", "ꯕ꯭ꯂꯗ ꯇꯦꯁꯠ"),
    "pharmacy": ("ꯍꯤꯗꯥꯛ ꯌꯣꯟꯐꯝ", "ꯐꯥꯔꯃꯥꯁꯤ", "ꯍꯤꯗꯥꯛ ꯗꯨꯀꯥꯟ"),
    "prescription": ("ꯍꯤꯗꯥꯛ ꯏꯕ ꯆꯦ", "ꯄ꯭ꯔꯦꯁ꯭ꯀ꯭ꯔꯤꯞꯁꯟ"),
    "registration counter": ("ꯃꯤꯡ ꯆꯟꯐꯝ", "ꯔꯦꯖꯤꯁ꯭ꯇ꯭ꯔꯦꯁꯟ ꯀꯥꯎꯟꯇꯔ"),
    "allergy": ("ꯑꯦꯂꯔꯖꯤ", "ꯑꯦꯜꯔꯖꯤ"),
    "ambulance": ("ꯑꯦꯝꯕꯨꯂꯦꯟꯁ", "ꯑꯦꯝꯕꯨꯂꯥꯟꯁ"),
}
TERMS["allergies"] = TERMS["allergy"]


def preferences(tokens, glossary):
    words = set(tokens)
    source = " " + " ".join(tokens) + " "
    for phrase, surfaces in TERMS.items():
        if f" {phrase} " not in source:
            continue
        if phrase == "registration counter" and not words.intersection(
            {"clinic", "hospital", "patient", "doctor"}
        ):
            continue
        if phrase == "prescription" and not words.intersection(
            {"medicine", "medication", "doctor", "pharmacy", "drug"}
        ):
            continue
        if any(k in phrase or phrase in k for k in glossary):
            continue
        yield phrase, surfaces


def preferred_variant(text, surfaces):
    """Only accept a single whole-term swap, preserving all surrounding text."""
    preferred, *others = surfaces
    pattern = r"(?<![ꯀ-꯿])(?:" + "|".join(map(re.escape, others)) + r")(?![ꯀ-꯿])"
    result, count = re.subn(pattern, preferred, text)
    return result if count == 1 else None
