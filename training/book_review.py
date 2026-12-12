"""Export contextual suggestions for selected lines of the Gutenberg book test."""

import json
import sys
from pathlib import Path

from verify_book import coverage

ROOT = Path(".work/roundB")
# One-based log positions. These suggestions are never read by the translator.
EDITS = {
    133: (
        "ꯑꯁꯨꯝꯅ ꯆꯠꯂꯕꯗꯤ ꯑꯩ ꯀꯩꯗꯧꯉꯩꯗꯁꯨ ꯀꯨꯟ ꯐꯥꯎꯕ ꯌꯧꯕ ꯉꯝꯂꯣꯏ!",
        "Alice is reciting a multiplication table. Both drafts add years of age. Remove the word for years to keep the number in its arithmetic context.",
    ),
    151: (
        "“ꯑꯩ ꯑꯃꯨꯛ ꯍꯟꯅ ꯄꯤꯛꯊꯔꯛꯂꯤ ꯃꯥꯂ꯭ꯂꯤ꯫”",
        "Here must expresses an inference. The proposed wording conveys that she seems to be getting smaller.",
    ),
    163: (
        "“ꯑꯩ ꯑꯁꯨꯛ ꯌꯥꯝꯅ ꯀꯞꯂꯝꯗ꯭ꯔꯕꯗꯤ ꯐꯔꯝꯒꯅꯤ!”",
        "She is in a pool of her own tears. Both drafts suggest anger. The correction restores her regret about crying.",
    ),
    196: (
        "“ꯑꯩ ꯇꯁꯦꯡꯅ ꯑꯃꯨꯛ ꯍꯟꯅ ꯍꯥꯏꯔꯣꯏ!”",
        "She promises to avoid mentioning a name again. The updated draft sounds more like refusing permission. The earlier draft is closer here.",
    ),
    298: (
        "“ꯍꯜꯂꯛꯇꯨꯅ ꯑꯗꯣꯝꯒꯤ ꯋꯥꯔꯤ ꯑꯗꯨ ꯂꯣꯏꯁꯤꯟꯕꯤꯌꯨ!”",
        "The updated request uses consistent respectful address. The suggestion combines both actions into one request.",
    ),
    300: (
        "ꯑꯗꯨꯕꯨ ꯎꯆꯤ ꯑꯗꯨꯅ ꯉꯥꯏꯕ ꯉꯝꯗꯅ ꯃꯀꯣꯛ ꯉꯛꯇꯃꯛ ꯔꯣꯛꯇꯨꯅ ꯈꯔ ꯍꯦꯟꯅ ꯊꯨꯅ ꯈꯣꯡꯅ ꯆꯠꯈꯤ꯫",
        "The reader flagged the missing walking detail. The correction makes it explicit. The character name needs a consistent editorial choice across chapters.",
    ),
}


def extract(src, old, now):
    stats = coverage(src, now)
    (ROOT / "coverage.json").write_text(json.dumps(stats, indent=2))

    def log(p):
        return [
            json.loads(line)
            for line in Path(str(p) + ".review.jsonl")
            .read_text(encoding="utf8")
            .splitlines()
        ]

    left, right = log(old), log(now)
    assert [e["source"] for e in left] == [e["source"] for e in right]
    rows = []
    for i, (text, note) in EDITS.items():
        r = right[i - 1]
        rows.append(
            {
                "en": r["source"],
                "before": left[i - 1]["draft"],
                "draft": r["draft"],
                "reference": text,
                "engine": r["method"],
                "issue": r["review"],
                "note": f"Book unit {i}. " + note,
            }
        )
    (ROOT / "book-review.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    extract(*map(Path, sys.argv[1:]))
