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
            "past": "ꯂꯥꯛꯈꯤ",
            "future": "ꯂꯥꯛꯀꯅꯤ",
        },
    ),
    "drink": (
        "ꯊꯛ",
        {"negative_perfect": "ꯊꯛꯇ꯭ꯔꯤꯕ꯭ꯔꯥ", "negative_past": "ꯊꯛꯈꯤꯗꯕ꯭ꯔꯥ", "past": "ꯊꯛꯈꯤ"},
    ),
    "sleep": (
        "ꯇꯨꯝ",
        {"negative_perfect": "ꯇꯨꯝꯗ꯭ꯔꯤꯕ꯭ꯔꯥ", "negative_past": "ꯇꯨꯝꯈꯤꯗꯕ꯭ꯔꯥ", "past": "ꯇꯨꯝꯈꯤ"},
    ),
    "run": ("ꯆꯦꯟ", {"progressive": "ꯆꯦꯜꯂꯤ", "completed": "ꯆꯦꯜꯂꯦ", "past": "ꯆꯦꯟꯈꯤ"}),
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
# Distinct meanings grounded in supplied examples (rice and relatives).
SENSES = [
    (
        "rice",
        "cooked",
        "ꯆꯥꯛ",
        "eat eaten eats eating ate cook cooked cooking",
        "Mother is cooking rice.",
    ),
    ("rice", "grain", "ꯆꯦꯡ", "grain bought buy buying", "I bought rice and fish."),
    ("mother", "first-person", "ꯏꯃꯥ", "my", "my mother"),
    ("mother", "second-person", "ꯅꯃꯥ", "your", "your mother"),
    ("mother", "third-person", "ꯃꯃꯥ", "his her", "his mother"),
]
NEG = re.compile(r"\b(?:never|not|cannot|without|no|unless|neither|nobody)\b|n't\b")
WH = re.compile(r"^(who|whose|whom|where|when|which|what|how|why)\b")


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
    if re.match(r"^(have|has)\b", x) and q:
        yield "perfect"
    if re.match(r"^(?:do not|don't) ", x) and not q:
        yield "prohibition"
    if re.search(r"\b(?:cannot|can|might|could|may|must|should|can't)\b", x):
        yield "modal"
    if re.search(
        r"\b(?:asked|wondered|know|tell me)\b.*\b(?:who|why|where|how|whether|if|when|what)\b",
        x,
    ):
        yield "embedded"
    elif re.search(r"\b(if|unless)\b", x):
        yield "condition"
    if re.search(r"\b(?:did|went|came|gave|ate|slept|drank)\b", x):
        yield "past"
    if "because" in x:
        yield "cause"
    if re.search(r"\b(?:mine|hers|his|yours|ours|theirs)\b", x):
        yield "possession"
    if not q and re.match(r"^(?:he|she|i|they|we) (?:ate|bought|wrote|read|saw) ", x):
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
