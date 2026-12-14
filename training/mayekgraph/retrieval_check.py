"""Small component checks for retrieval, not a native-speaker accuracy metric."""

import argparse
import json
from pathlib import Path

from .knowledge import generate
from .reason import analyse, phrases, select_sense
from .store import Graph

# An expectation refers to at most one fact. None means the system should
# abstain, including where multiple readings fit or no reviewed idiom exists.
CASES = [
    ("I bought rice for dinner.", "sense", "rice", "ꯆꯦꯡ"),
    ("They ate rice at home.", "sense", "rice", "ꯆꯥꯛ"),
    ("We bought cooked rice.", "sense", "rice", None),
    ("I saw some rice.", "sense", "rice", None),
    ("My mother read the book.", "sense", "mother", "ꯏꯃꯥ"),
    ("Your mother went home.", "sense", "mother", "ꯅꯃꯥ"),
    ("Did her mother read it?", "sense", "mother", "ꯃꯃꯥ"),
    ("Mother returned.", "sense", "mother", None),
    ("Who went there?", "lexeme", "who", "ꯀꯅꯥ"),
    ("What will you drink tomorrow?", "lexeme", "tomorrow", "ꯍꯌꯦꯡ"),
    ("He spilled the beans again.", "idiom", "spilled the beans", None),
    ("He kicked the bucket.", "idiom", "kicked the bucket", None),
    ("Did we not sleep last night?", "form", "sleep", "ꯇꯨꯝꯈꯤꯗꯕ꯭ꯔꯥ"),
    ("Has the teacher not come yet?", "form", "come", "ꯂꯥꯛꯇ꯭ꯔꯤꯕ꯭ꯔꯥ"),
    ("Don't eat rice again.", "form", "eat", "ꯆꯥꯒꯅꯨ"),
    ("I asked if you had eaten yet.", "form", "eat", None),
]


def audit(g):
    counts = {"matched": 0, "abstained": 0, "false_hits": 0, "missed": 0}
    for text, kind, term, expected in CASES:
        frame = analyse(text)
        if kind == "form":
            candidates = generate(g, *frame.aspect) if frame.aspect else []
        elif kind == "sense":
            candidates = select_sense(
                g, term, set(frame.tokens), set(phrases(frame.tokens))
            )
        else:
            candidates = [n["value"] for n in g.lookup(term, kind)]
        actual = candidates[0] if len(candidates) == 1 else None
        if actual == expected:
            counts["matched" if actual else "abstained"] += 1
        else:
            counts["false_hits" if actual else "missed"] += 1
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph", type=Path)
    with Graph(parser.parse_args().graph) as g:
        print(json.dumps(audit(g)))
