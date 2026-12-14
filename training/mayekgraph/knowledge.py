"""Small transcriptions of the supplied lessons. Evidence is not a human sign-off."""

import re

from .store import digest, key

# id, English scope, target cue, example and a limit on applicability
RULES = [
    (
        "question",
        "direct question",
        "?",
        "Are you going?",
        "ꯆꯠꯂꯤꯕ꯭ꯔꯥ?",
        "indirect speech",
    ),
    (
        "negative",
        "explicit negative predicate",
        "ꯗꯦ|ꯇꯦ|ꯂꯣꯏ|ꯔꯣꯏ|ꯅꯠꯇꯦ",
        "I will not go.",
        "ꯑꯩ ꯆꯠꯂꯣꯏ꯫",
        "compound scope",
    ),
    (
        "negative_question",
        "negated direct question",
        "ꯗꯕ꯭ꯔꯥ|ꯇꯕ꯭ꯔꯥ|ꯣꯏꯗ꯭ꯔꯥ|꯭ꯔꯤꯕ꯭ꯔꯥ",
        "Didn't you come?",
        "ꯂꯥꯛꯈꯤꯗꯕ꯭ꯔꯥ?",
        "negative WH forms",
    ),
    (
        "perfect",
        "completed action yes/no",
        "ꯔꯕ꯭ꯔꯥ",
        "Have you eaten?",
        "ꯆꯥꯔꯕ꯭ꯔꯥ?",
        "progressive or future plans",
    ),
    (
        "prohibition",
        "direct negative command",
        "ꯀꯅꯨ|ꯒꯅꯨ",
        "Don't go!",
        "ꯆꯠꯀꯅꯨ!",
        "questions, requests and quoted speech",
    ),
    (
        "modal",
        "ability or permission",
        "ꯉꯝ|ꯌꯥ",
        "I cannot go.",
        "ꯑꯩ ꯆꯠꯄꯥ ꯉꯝꯗꯦ꯫",
        "permission differs from ability",
    ),
    (
        "condition",
        "conditional subordinate clause",
        "ꯂꯕꯗꯤ|ꯔꯕꯗꯤ",
        "If you come tomorrow, we will go together.",
        "ꯅꯪ ꯍꯌꯦꯡ ꯂꯥꯛꯂꯕꯗꯤ, ꯑꯩꯈꯣꯏ ꯄꯨꯟꯅꯥ ꯆꯠꯀꯅꯤ꯫",
        "if meaning whether",
    ),
    (
        "embedded",
        "reported question",
        "ꯍꯥꯏꯅꯥ",
        "She asked me where I was going.",
        "ꯃꯍꯥꯛꯅꯥ ꯑꯩꯉꯣꯟꯗꯥ ꯑꯩ ꯀꯗꯥꯏꯗꯥ ꯆꯠꯂꯤꯒꯦ ꯍꯥꯏꯅꯥ ꯍꯪꯈꯤ꯫",
        "direct dialogue",
    ),
    (
        "past",
        "completed simple past",
        "ꯈꯤ",
        "I came from Imphal.",
        "ꯑꯩ ꯏꯝꯐꯥꯜꯗꯒꯤ ꯂꯥꯛꯈꯤ꯫",
        "reported past",
    ),
    (
        "sov",
        "unmarked transitive clause",
        "agent object verb",
        "Mother is cooking rice.",
        "ꯏꯃꯥꯅꯥ ꯆꯥꯛ ꯊꯣꯡꯂꯤ꯫",
        "focus, pro-drop and relative clauses",
    ),
    (
        "cause",
        "reason follows main clause",
        "ꯃꯔꯝꯗꯤ",
        "He didn't come because he is sick.",
        "ꯃꯍꯥꯛ ꯂꯥꯛꯈꯤꯗꯦ ꯃꯔꯝꯗꯤ ꯃꯍꯥꯛ ꯅꯥꯔꯤ꯫",
        "causal suffixes",
    ),
    (
        "possession",
        "possessive identity",
        "ꯒꯤꯅꯤ|ꯀꯤꯅꯤ",
        "This book is hers.",
        "ꯂꯥꯏꯔꯤꯛ ꯑꯁꯤ ꯃꯍꯥꯛꯀꯤꯅꯤ꯫",
        "kinship prefixes",
    ),
]
# Surfaces only. No free suffix concatenation.
FORMS = {
    "eat": (
        "ꯆꯥ",
        {
            "perfect": "ꯆꯥꯔꯕ꯭ꯔꯥ",
            "negative_perfect": "ꯆꯥꯗ꯭ꯔꯤꯕ꯭ꯔꯥ",
            "negative_past": "ꯆꯥꯈꯤꯗꯕ꯭ꯔꯥ",
            "prohibition": "ꯆꯥꯒꯅꯨ",
            "past": "ꯆꯥꯈꯤ",
            "polite": "ꯆꯥꯕꯤꯌꯨ",
        },
    ),
    "go": (
        "ꯆꯠ",
        {
            "negative_perfect": "ꯆꯠꯇ꯭ꯔꯤꯕ꯭ꯔꯥ",
            "negative_past": "ꯆꯠꯈꯤꯗꯕ꯭ꯔꯥ",
            "prohibition": "ꯆꯠꯀꯅꯨ",
            "past": "ꯆꯠꯈꯤ",
            "future": "ꯆꯠꯀꯅꯤ",
            "progressive": "ꯆꯠꯂꯤ",
        },
    ),
    "come": (
        "ꯂꯥꯛ",
        {
            "negative_perfect": "ꯂꯥꯛꯇ꯭ꯔꯤꯕ꯭ꯔꯥ",
            "negative_past": "ꯂꯥꯛꯈꯤꯗꯕ꯭ꯔꯥ",
            "prohibition": "ꯂꯥꯛꯀꯅꯨ",
            "past": "ꯂꯥꯛꯈꯤ",
            "future": "ꯂꯥꯛꯀꯅꯤ",
        },
    ),
    "drink": (
        "ꯊꯛ",
        {
            "negative_perfect": "ꯊꯛꯇ꯭ꯔꯤꯕ꯭ꯔꯥ",
            "negative_past": "ꯊꯛꯈꯤꯗꯕ꯭ꯔꯥ",
            "prohibition": "ꯊꯛꯀꯅꯨ",
            "past": "ꯊꯛꯈꯤ",
        },
    ),
    "sleep": (
        "ꯇꯨꯝ",
        {
            "negative_perfect": "ꯇꯨꯝꯗ꯭ꯔꯤꯕ꯭ꯔꯥ",
            "negative_past": "ꯇꯨꯝꯈꯤꯗꯕ꯭ꯔꯥ",
            "prohibition": "ꯇꯨꯝꯒꯅꯨ",
            "past": "ꯇꯨꯝꯈꯤ",
        },
    ),
    "run": ("ꯆꯦꯟ", {"progressive": "ꯆꯦꯜꯂꯤ", "completed": "ꯆꯦꯜꯂꯦ", "past": "ꯆꯦꯟꯈꯤ"}),
    "read": (
        "ꯄꯥ",
        {
            "past": "ꯄꯥꯈꯤ",
            "progressive": "ꯄꯥꯔꯤ",
            "future": "ꯄꯥꯒꯅꯤ",
            "prohibition": "ꯄꯥꯒꯅꯨ",
            "negative_past": "ꯄꯥꯈꯤꯗꯕ꯭ꯔꯥ",
            "negative_perfect": "ꯄꯥꯗ꯭ꯔꯤꯕ꯭ꯔꯥ",
            "polite": "ꯄꯥꯕꯤꯌꯨ",
        },
    ),
    "write": (
        "ꯏ",
        {
            "past": "ꯏꯈꯤ",
            "progressive": "ꯏꯔꯤ",
            "future": "ꯏꯒꯅꯤ",
            "prohibition": "ꯏꯒꯅꯨ",
            "negative_past": "ꯏꯈꯤꯗꯕ꯭ꯔꯥ",
            "negative_perfect": "ꯏꯗ꯭ꯔꯤꯕ꯭ꯔꯥ",
            "polite": "ꯏꯕꯤꯌꯨ",
        },
    ),
    "give": (
        "ꯄꯤ",
        {
            "past": "ꯄꯤꯈꯤ",
            "progressive": "ꯄꯤꯔꯤ",
            "future": "ꯄꯤꯒꯅꯤ",
            "prohibition": "ꯄꯤꯒꯅꯨ",
            "negative_past": "ꯄꯤꯈꯤꯗꯕ꯭ꯔꯥ",
            "negative_perfect": "ꯄꯤꯗ꯭ꯔꯤꯕ꯭ꯔꯥ",
            "polite": "ꯄꯤꯕꯤꯌꯨ",
        },
    ),
    "see": (
        "ꯎ",
        {
            "past": "ꯎꯈꯤ",
            "progressive": "ꯎꯔꯤ",
            "future": "ꯎꯒꯅꯤ",
            "negative_past": "ꯎꯈꯤꯗꯕ꯭ꯔꯥ",
            "negative_perfect": "ꯎꯗ꯭ꯔꯤꯕ꯭ꯔꯥ",
        },
    ),
    "speak": (
        "ꯉꯥꯡ",
        {
            "past": "ꯉꯥꯡꯈꯤ",
            "progressive": "ꯉꯥꯡꯂꯤ",
            "future": "ꯉꯥꯡꯒꯅꯤ",
            "prohibition": "ꯉꯥꯡꯒꯅꯨ",
            "negative_past": "ꯉꯥꯡꯈꯤꯗꯕ꯭ꯔꯥ",
            "negative_perfect": "ꯉꯥꯡꯗ꯭ꯔꯤꯕ꯭ꯔꯥ",
            "polite": "ꯉꯥꯡꯕꯤꯌꯨ",
        },
    ),
    "do": (
        "ꯇꯧ",
        {
            "past": "ꯇꯧꯈꯤ",
            "progressive": "ꯇꯧꯔꯤ",
            "future": "ꯇꯧꯒꯅꯤ",
            "prohibition": "ꯇꯧꯒꯅꯨ",
            "negative_past": "ꯇꯧꯈꯤꯗꯕ꯭ꯔꯥ",
            "negative_perfect": "ꯇꯧꯗ꯭ꯔꯤꯕ꯭ꯔꯥ",
            "polite": "ꯇꯧꯕꯤꯌꯨ",
        },
    ),
    "sit": (
        "ꯐꯝ",
        {
            "past": "ꯐꯝꯈꯤ",
            "progressive": "ꯐꯝꯂꯤ",
            "future": "ꯐꯝꯒꯅꯤ",
            "prohibition": "ꯐꯝꯒꯅꯨ",
            "polite": "ꯐꯝꯕꯤꯌꯨ",
        },
    ),
    "buy": (
        "ꯂꯩ",
        {
            "past": "ꯂꯩꯈꯤ",
            "progressive": "ꯂꯩꯔꯤ",
            "future": "ꯂꯩꯒꯅꯤ",
            "prohibition": "ꯂꯩꯒꯅꯨ",
            "negative_past": "ꯂꯩꯈꯤꯗꯕ꯭ꯔꯥ",
            "negative_perfect": "ꯂꯩꯗ꯭ꯔꯤꯕ꯭ꯔꯥ",
        },
    ),
    "open": (
        "ꯍꯥꯡ",
        {
            "past": "ꯍꯥꯡꯈꯤ",
            "progressive": "ꯍꯥꯡꯂꯤ",
            "future": "ꯍꯥꯡꯒꯅꯤ",
            "prohibition": "ꯍꯥꯡꯒꯅꯨ",
            "polite": "ꯍꯥꯡꯕꯤꯌꯨ",
        },
    ),
    "close": (
        "ꯊꯤꯡ",
        {
            "past": "ꯊꯤꯡꯈꯤ",
            "progressive": "ꯊꯤꯡꯂꯤ",
            "future": "ꯊꯤꯡꯒꯅꯤ",
            "prohibition": "ꯊꯤꯡꯒꯅꯨ",
            "polite": "ꯊꯤꯡꯕꯤꯌꯨ",
        },
    ),
    "know": (
        "ꯈꯪ",
        {
            "past": "ꯈꯪꯈꯤ",
            "progressive": "ꯈꯪꯂꯤ",
            "future": "ꯈꯪꯒꯅꯤ",
            "negative_past": "ꯈꯪꯈꯤꯗꯕ꯭ꯔꯥ",
            "negative_perfect": "ꯈꯪꯗ꯭ꯔꯤꯕ꯭ꯔꯥ",
        },
    ),
    "work": (
        "ꯁꯨ",
        {
            "past": "ꯁꯨꯈꯤ",
            "progressive": "ꯁꯨꯔꯤ",
            "future": "ꯁꯨꯒꯅꯤ",
            "prohibition": "ꯁꯨꯒꯅꯨ",
        },
    ),
    "ask": (
        "ꯍꯪ",
        {
            "past": "ꯍꯪꯈꯤ",
            "progressive": "ꯍꯪꯂꯤ",
            "future": "ꯍꯪꯒꯅꯤ",
            "prohibition": "ꯍꯪꯒꯅꯨ",
            "polite": "ꯍꯪꯕꯤꯌꯨ",
        },
    ),
    "take": (
        "ꯂꯧ",
        {
            "past": "ꯂꯧꯈꯤ",
            "progressive": "ꯂꯧꯔꯤ",
            "future": "ꯂꯧꯒꯅꯤ",
            "prohibition": "ꯂꯧꯒꯅꯨ",
            "polite": "ꯂꯧꯕꯤꯌꯨ",
        },
    ),
}
LEX = {
    "yesterday": "ꯉꯔꯥꯡ",
    "tomorrow": "ꯍꯌꯦꯡ",
    "today": "ꯉꯁꯤ",
    "home": "ꯌꯨꯝ",
    "market": "ꯀꯩꯊꯦꯜ",
    "where": "ꯀꯗꯥꯏ",
    "why": "ꯀꯔꯤꯒꯤ",
    "when": "ꯀꯩꯗꯧꯉꯩ",
    "who": "ꯀꯅꯥ",
    "how many": "ꯀꯌꯥ",
    "whose": "ꯀꯅꯥꯒꯤ",
    "book": "ꯂꯥꯏꯔꯤꯛ",
    "tea": "ꯆꯥ",
    "coffee": "ꯀꯣꯐꯤ",
    "water": "ꯏꯁꯤꯡ",
    "fish": "ꯉꯥ",
    "mango": "ꯍꯩꯅꯧ",
    "mangoes": "ꯍꯩꯅꯧ",
    "river": "ꯇꯨꯔꯦꯜ",
    "lake": "ꯄꯥꯠ",
    "under": "ꯃꯈꯥꯗꯥ",
    "bucket": "ꯕꯥꯜꯇꯤꯟ",
}
# Distinct meanings grounded in supplied examples (rice, relatives, bank).
SENSES = [
    (
        "rice",
        "cooked",
        "ꯆꯥꯛ",
        "eat eaten eats eating ate cook cooked cooking meal dinner lunch breakfast dish warm",
        "Mother is cooking rice.",
    ),
    (
        "rice",
        "grain",
        "ꯆꯦꯡ",
        "grain bought buy buying sell sold kilo kilos bag shop market",
        "I bought rice and fish.",
    ),
    (
        "bank",
        "riverbank",
        "ꯇꯣꯔꯕꯥꯟ",
        "river water boat shore mud flood fish bridge stream",
        "The boat reached the river bank.",
    ),
    (
        "bank",
        "financial",
        "ꯕꯦꯡꯛ",
        "money loan account deposit cash salary withdraw branch cheque",
        "She deposited money at the bank.",
    ),
    ("mother", "first-person", "ꯏꯃꯥ", "my", "my mother"),
    ("mother", "second-person", "ꯅꯃꯥ", "your", "your mother"),
    ("mother", "third-person", "ꯃꯃꯥ", "his her", "his mother"),
    ("father", "first-person", "ꯏꯄꯥ", "my", "my father"),
    ("father", "second-person", "ꯅꯄꯥ", "your", "your father"),
    ("father", "third-person", "ꯃꯄꯥ", "his her", "his father"),
    (
        "light",
        "weight",
        "ꯌꯥꯡꯕ",
        "bag box heavy carry lift weight feather",
        "The bag is very light.",
    ),
    (
        "light",
        "illumination",
        "ꯃꯉꯥꯜ",
        "lamp sun room dark switch bright green flashed",
        "The room has bright light.",
    ),
    ("brother", "elder", "ꯇꯥꯃꯣ", "elder older big", "my elder brother"),
    ("brother", "younger", "ꯏꯅꯥꯎ", "younger little small", "my younger brother"),
    ("sister", "elder", "ꯏꯆꯦ", "elder older big", "my elder sister"),
    ("sister", "younger", "ꯏꯆꯜ", "younger little small", "my younger sister"),
    (
        "match",
        "game",
        "ꯃꯦꯆ",
        "football cricket game team play score won lost",
        "We won the football match.",
    ),
    (
        "match",
        "fire",
        "ꯃꯩꯈꯦꯠ",
        "fire candle stove burn stick struck",
        "Strike a match for the candle.",
    ),
    (
        "spring",
        "season",
        "ꯌꯦꯅꯤꯡꯊꯥ",
        "season flowers winter summer autumn month bloom",
        "Flowers bloom in spring.",
    ),
    (
        "spring",
        "water",
        "ꯏꯔꯥꯛ",
        "water river mountain drink hill stream",
        "Cold water flows from the spring.",
    ),
    (
        "bark",
        "dog",
        "ꯈꯣꯡ",
        "dog dogs puppy loud night heard",
        "The dog began to bark.",
    ),
    (
        "bark",
        "tree",
        "ꯎꯀꯨ",
        "tree trunk wood branch peel rough",
        "The tree has rough bark.",
    ),
]
NEG = re.compile(r"\b(?:never|not|cannot|without|no|unless|neither|nobody)\b|n't\b")
WH = re.compile(r"^(who|whose|whom|where|when|which|what|how|why)\b")
_RE_PERFECT = re.compile(r"^(have|has)\b")
_RE_PROHIBITION = re.compile(r"^(?:do not|don't) ")
_RE_MODAL = re.compile(r"\b(?:cannot|can|might|could|may|must|should|can't)\b")
_RE_EMBEDDED = re.compile(
    r"\b(?:asked|wondered|know|tell me)\b.*\b(?:who|why|where|how|whether|if|when|what)\b"
)
_RE_CONDITION = re.compile(r"\b(if|unless)\b")
_RE_PAST = re.compile(r"\b(?:did|went|came|gave|ate|slept|drank)\b")
_RE_POSSESSION = re.compile(r"\b(?:mine|hers|his|yours|ours|theirs)\b")
_RE_SOV = re.compile(r"^(?:he|she|i|they|we) (?:ate|bought|wrote|read|saw) ")


def cues(en):
    x = key(en)
    q = x.endswith("?")
    neg = bool(NEG.search(x))
    if q:
        yield "question"
    if neg:
        yield "negative"
    if q and neg:
        yield "negative_question"
    if q and _RE_PERFECT.match(x):
        yield "perfect"
    if not q and _RE_PROHIBITION.match(x):
        yield "prohibition"
    if _RE_MODAL.search(x):
        yield "modal"
    if _RE_EMBEDDED.search(x):
        yield "embedded"
    elif _RE_CONDITION.search(x):
        yield "condition"
    if _RE_PAST.search(x):
        yield "past"
    if "because" in x:
        yield "cause"
    if _RE_POSSESSION.search(x):
        yield "possession"
    if not q and _RE_SOV.match(x):
        yield "sov"


def seed(g):
    sid = g.register(
        "Mayek workshop · user-supplied verb, question, possession and clause tables",
        "authorised-local",
        digest([RULES, FORMS, LEX, SENSES]),
    )

    def add(kind, name, value, attrs=None):
        return g.add(
            sid, 0, kind, name, value, attrs, status="supplied", confidence=0.9
        )

    for name, condition, pattern, x, y, exception in RULES:
        rule = add(
            "rule",
            name,
            pattern,
            {
                "category": name,
                "conditions": condition,
                "patterns": [pattern],
                "examples": [[x, y]],
                "exceptions": [exception],
            },
        )
        g.link(rule, "illustrated_by", add("example", x, y))
    for en, (root, forms) in FORMS.items():
        r = add("root", en, root)
        for kind, surface in forms.items():
            alt = root if surface.startswith(root) else "ꯆꯦꯜ"
            f = add(
                "form",
                en,
                surface,
                {
                    "root": root,
                    "stem": alt,
                    "suffix": surface[len(alt) :],
                    "features": kind,
                },
            )
            g.link(r, "realised_as", f)
            g.link(f, "suffix", add("affix", kind, surface[len(alt) :]))
    for x, y in LEX.items():
        add("lexeme", x, y)
    for x, meaning, y, cue, example in SENSES:
        s = add(
            "sense", x, y, {"sense": meaning, "cues": cue.split(), "example": example}
        )
        g.link(s, "denotes", add("concept", meaning, x))
    # The literal bucket and verb, figurative death and rat-race readings
    # are diagnostic proposals. They cannot choose a draft until reviewed.
    for x, lit, meaning, y, context, strategy in [
        (
            "kicked the bucket",
            "struck a bucket",
            "died",
            "ꯁꯤꯈꯤ",
            "figurative",
            "paraphrase",
        ),
        (
            "kicked the bucket",
            "struck a bucket",
            "physical action",
            "ꯕꯥꯜꯇꯤꯟ",
            "physical",
            "literal",
        ),
        (
            "rat race",
            "rodent race",
            "exhausting competition",
            "ꯆꯥꯡꯗꯝꯅ",
            "figurative",
            "paraphrase",
        ),
        (
            "spilled the beans",
            "spilled food",
            "revealed a secret",
            "ꯑꯔꯣꯟꯕꯥ",
            "figurative",
            "paraphrase",
        ),
    ]:
        attrs = {
            "literal": lit,
            "meaning": meaning,
            "context": context,
            "strategy": strategy,
            "register": "informal",
            "examples": [],
            "origin": "synthetic",
        }
        src = g.register(
            "MayekGraph · editorial proposals",
            "authorised-local",
            digest([x, y, attrs]),
        )
        g.add(src, 0, "idiom", x, y, attrs, status="synthetic")
    g.changed()


def generate(graph, verb, features):
    return [
        f["value"]
        for f in graph.lookup(verb, "form", 0.8, 32)
        if f["attrs"]["features"] == features
    ]


def segment(graph, surface):
    return [
        unpack_form(r)
        for r in graph.db.execute(
            "SELECT attrs FROM node WHERE kind='form' AND value=? AND status IN ('verified','supplied') LIMIT 8",
            (surface,),
        )
    ]


def unpack_form(r):
    import json

    return json.loads(r[0])
