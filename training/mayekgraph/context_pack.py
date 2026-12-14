"""Small, read-only English evidence for the optional Practice context pass."""

import json
import math
import re
from dataclasses import dataclass, field
from hashlib import sha256
from itertools import islice
from pathlib import Path

PACK_VERSION = 1
FILES = ("wordnet.json", "magpie.json", "propbank.json")
NOTICES = ("WordNet-LICENSE.txt", "PropBank-LICENSE.txt", "ATTRIBUTION.txt")
TOKEN = re.compile(r"[a-z]+")
_RE_PHRASE = re.compile(r"[a-z]+(?: [a-z]+)+")
_EMPTY = frozenset()


IRREGULAR = {
    "broke": "break",
    "broken": "break",
    "threw": "throw",
    "thrown": "throw",
    "saw": "see",
    "seen": "see",
    "gave": "give",
    "given": "give",
    "went": "go",
    "gone": "go",
    "got": "get",
    "ran": "run",
    "took": "take",
    "taken": "take",
    "bit": "bite",
    "bitten": "bite",
    "spilt": "spill",
    "made": "make",
    "lost": "lose",
    "flew": "fly",
    "left": "leave",
}


def variants(span):
    """Try one inflection at the start, keeping the original mask offsets."""
    yield span
    word, _, rest = span.partition(" ")
    if word in IRREGULAR:
        yield IRREGULAR[word] + " " + rest
    for suffix in ("s", "es", "ed", "ing"):
        if word.endswith(suffix) and len(word) > len(suffix) + 1:
            stem = word[: -len(suffix)]
            yield stem + " " + rest
            if suffix in ("ed", "ing"):
                yield stem + "e " + rest
                if stem[-1] == stem[-2]:
                    yield stem[:-1] + " " + rest


def features(text, start, end):
    """Use only the current sentence. Mask every word inside the matched span."""
    left = TOKEN.findall(text[:start].lower())
    right = TOKEN.findall(text[end:].lower())
    return (
        set(left + right)
        | {"L=" + w for w in left[-3:]}
        | {"R=" + w for w in right[:3]}
    )


def checked(path, maximum=2_000_000):
    if path.stat().st_size > maximum:
        raise ValueError(f"Oversize context file {path.name}")
    return path.read_bytes()


@dataclass(frozen=True)
class ContextPack:
    senses: dict
    phrases: dict
    weights: dict
    threshold: float
    frames: dict
    _synsets: dict = field(init=False, repr=False, compare=False)
    _first_words: frozenset = field(init=False, repr=False, compare=False)
    _max_n: int = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        object.__setattr__(
            self, "_synsets", {k: frozenset(v) for k, v in self.senses.items()}
        )
        first = {p.partition(" ")[0] for p in self.phrases}
        object.__setattr__(self, "_first_words", frozenset(first))
        max_n = max((p.count(" ") + 1 for p in self.phrases), default=2)
        object.__setattr__(self, "_max_n", min(6, max_n))

    @classmethod
    def load(cls, folder):
        folder = Path(folder)
        manifest = json.loads(checked(folder / "manifest.json", 8192))
        if not isinstance(manifest, dict) or manifest.get("version") != PACK_VERSION:
            raise ValueError("Incompatible context pack")
        data = {}
        for filename in FILES + NOTICES:
            raw = checked(folder / filename)
            if sha256(raw).hexdigest() != manifest["sha256"][filename]:
                raise ValueError(f"Damaged context file {filename}")
            if filename in FILES:
                data[filename] = json.loads(raw)
        wn, mag, pb = [data[k] for k in FILES]
        if not all(
            isinstance(d, dict) and d
            for d in (wn, mag, mag["phrases"], mag["weights"], pb)
        ):
            raise ValueError("Missing context evidence")
        if not all(
            isinstance(v, list)
            and v
            and all(isinstance(i, str) and re.fullmatch("[vn][0-9]{8}", i) for i in v)
            for v in wn.values()
        ):
            raise ValueError("Invalid synset index")
        if not all(
            isinstance(v, list)
            and len(v) == 2
            and all(type(n) is int and n >= 0 for n in v)
            for v in mag["phrases"].values()
        ):
            raise ValueError("Invalid idiom statistics")
        if not all(
            type(v) in (float, int) and -100 <= v <= 100
            for v in [mag["threshold"], *mag["weights"].values()]
        ):
            raise ValueError("Invalid context weights")
        for frame in pb.values():
            if (
                not isinstance(frame, dict)
                or frame["recipient"] not in ("2", "3")
                or not all(
                    isinstance(frame["roles"][i], str)
                    for i in ("0", "1", frame["recipient"])
                )
            ):
                raise ValueError("Invalid frame")
        return cls(wn, mag["phrases"], mag["weights"], mag["threshold"], pb)

    def related(self, a, b):
        return bool(self._synsets.get(a, _EMPTY) & self._synsets.get(b, _EMPTY))

    def hint(self, text):
        # Respect punctuation boundaries. Never execute patterns from a data file.
        if not self.phrases:
            return ""
        text = text.lower()
        tokens = list(islice(TOKEN.finditer(text), 60))
        if len(tokens) < 2:
            return ""
        # Pre-filter starting positions whose first token cannot match any phrase head.
        valid_start = [
            any(
                v.partition(" ")[0] in self._first_words
                for v in variants(t.group(0) + " ")
            )
            for t in tokens
        ]
        for n in range(min(self._max_n, len(tokens)), 1, -1):
            for i in range(len(tokens) - n + 1):
                if not valid_start[i]:
                    continue
                a, b = tokens[i].start(), tokens[i + n - 1].end()
                phrase = text[a:b]
                if not _RE_PHRASE.fullmatch(phrase):
                    continue
                counts = next(
                    (self.phrases[k] for k in variants(phrase) if k in self.phrases),
                    None,
                )
                if counts is None:
                    continue
                score = math.fsum(self.weights.get(x, 0) for x in features(text, a, b))
                label = "figurative" if score >= self.threshold else "literal"
                return f"review '{phrase}' (MAGPIE suggests {label}, training counts {counts[0]} figurative / {counts[1]} literal)"
        return ""
