"""Bounded, sentence-local beam evidence plus one short-lived graph per stream."""

import re
import sqlite3
from collections import OrderedDict, deque
from dataclasses import dataclass

import reader
from lessons import inspect

from .grammar import review as grammar_review
from .knowledge import WH, cues, generate
from .medical import preferences, preferred_variant
from .store import key, script

WORDS = re.compile(r"[a-z]+(?:'[a-z]+)?|[0-9]+")
PRONOUN = re.compile(r"\b(he|she|him|her|they|their|his|them|it|its)\b")
PREDICATE = re.compile(r"(?<!\S)([ꯀ-ꯪ꯭]+)([?!.꯫]?)$")
YET = re.compile(
    r"^(has|have)(n't)? (?:i|you|he|she|we|they|(?:my|your|his|her|their|our|the) (?:mother|father|brother|sister|child|children|boy|girl|teacher)|[a-z]+) (not )?(eaten|gone|come|slept|drunk)(?: (?:home|the rice|rice|tea|water))? yet\?$"
)
COMMAND = re.compile(
    r"^(?:don't|do not) (go|eat|come|drink|sleep|read|write|speak|do|sit|open|close|take|ask)(?: (?:home|there|outside|inside|today|tomorrow|again|now|alone|here|it|that|to (?:the )?(?:market|school)|the (?:rice|fish|mangoes|door|window|book|letter)|rice|fish|mangoes|water|tea)){0,2}[!.]?$"
)
DID_NOT = re.compile(
    r"^did(?:n't [a-z]+| [a-z]+ not) (go|come|sleep|eat|drink)(?: (?:home|yesterday|last night|water|rice|tea|the fish))?\?$"
)
VERB = {
    "eaten": "eat",
    "gone": "go",
    "come": "come",
    "slept": "sleep",
    "drunk": "drink",
}
NEG_END = re.compile(
    r"(?:ꯗꯦ|ꯇꯦ|ꯗꯕꯒꯦ|ꯇꯕꯒꯦ|ꯔꯣꯏ|ꯂꯣꯏ|ꯗ꯭ꯔꯤ|ꯇ꯭ꯔꯤ|ꯒꯅꯨ|ꯀꯅꯨ|[ꯗꯇ]ꯕ꯭ꯔꯥ|[ꯗꯇ]꯭ꯔꯤꯕ꯭ꯔꯥ|ꯣꯏꯗ꯭ꯔꯥ|ꯅꯠꯇ꯭ꯔꯥ|ꯂꯩꯇ꯭ꯔꯥ)[꯫.?!]?$"
)
SCOPE = re.compile(
    r"\b(?:because|while|if|unless|that|and|but|or|although|before|after|said|told|asked|who|which)\b|[,;:“”\"]"
)
NAMES = re.compile(r"\b[A-Z][a-z]{2,}(?: [A-Z][a-z]{2,})?\b")
EXCLUDE = {
    "the",
    "they",
    "she",
    "her",
    "his",
    "will",
    "can",
    "when",
    "what",
    "how",
    "who",
    "whose",
    "why",
    "where",
    "that",
    "this",
    "then",
    "did",
    "do",
    "does",
    "has",
    "have",
    "haven",
    "don",
    "couldn",
    "isn",
    "didn",
    "every",
    "there",
    "not",
    "now",
    "before",
    "after",
    "please",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
}


@dataclass
class Frame:
    text: str
    tokens: tuple
    labels: set
    question: bool
    wh: str
    role: str
    complex: bool
    aspect: tuple
    names: tuple
    pronouns: tuple


def analyse(en):
    x = key(en)
    question = x.endswith("?")
    wh = WH.match(x) if question else None
    names = tuple(n for n in NAMES.findall(en) if n.split()[0].lower() not in EXCLUDE)[
        :8
    ]
    role = (
        "recipient"
        if re.match(r"^who did you give .+ to\?$", x)
        else "giver"
        if re.match(r"^who gave you .+\?$", x)
        else ""
    )
    features = ()
    if match := YET.fullmatch(x):
        if not (match[2] and match[3]):
            features = (
                VERB[match[4]],
                "negative_perfect" if match[2] or match[3] else "perfect",
            )
    elif match := COMMAND.fullmatch(x):
        features = (match[1], "prohibition")
    elif match := DID_NOT.fullmatch(x):
        features = (match[1], "negative_past")
    if (
        re.search(r"\b(?:nobody|nothing|neither|none|never|anybody|no)\b", x)
        or x.count(" not ") + x.count("n't ") > 1
    ):
        features = ()
    return Frame(
        x,
        tuple(WORDS.findall(x)),
        set(cues(x)),
        question,
        wh[1] if wh else "",
        role,
        bool(SCOPE.search(x)),
        features,
        names,
        tuple(PRONOUN.findall(x)),
    )


def phrases(words):
    for n in range(1, 5):
        for i in range(len(words) - n + 1):
            yield " ".join(words[i : i + n])


_KINSHIP = frozenset(("mother", "father", "brother", "sister"))
_CONTEXT_TRIGGERS = frozenset(
    (
        "bucket",
        "race",
        "beans",
        "mother",
        "father",
        "brother",
        "sister",
        "rice",
        "bank",
        "light",
        "ice",
        "match",
        "spring",
        "bark",
        "run",
        "runs",
        "ran",
    )
)


def select_sense(graph, phrase, words, keys, discourse_words=None):
    candidates = graph.lookup(phrase, "sense")
    if not candidates:
        return []
    local = [
        s["value"]
        for s in candidates
        if words.intersection(s["attrs"].get("cues", []))
        and (
            phrase not in _KINSHIP
            or any(c + " " + phrase in keys for c in s["attrs"]["cues"])
        )
    ]
    if local or not discourse_words or phrase in _KINSHIP:
        return local
    return [
        s["value"]
        for s in candidates
        if discourse_words.intersection(s["attrs"].get("cues", []))
    ]


def decide(f, warning, context):
    if (
        f.pronouns
        or f.names
        or context.speaker
        or set(f.tokens) & context.entities.keys()
    ):
        return 4
    if f.complex or f.role or any(t in _CONTEXT_TRIGGERS for t in f.tokens):
        return 3
    if f.labels or warning:
        return 2
    return 1 if len(f.tokens) > 3 else 0


class Context:
    """No shared memory across files. Track agreement, never invent a referent."""

    def __init__(self):
        self.events = deque(maxlen=16)
        self.entities = OrderedDict()
        self.speaker = None
        self.links = deque(maxlen=64)
        self.index = 0

    def update(self, en, f, text, terms):
        if m := re.match(r"^([A-Z][a-z]+):", en):
            self.speaker = m[1]
        words = set(f.tokens)
        self.index += 1
        related = self.related(f)
        for prior in related:
            relation = (
                "same_participant" if set(f.names) & set(prior[0]) else "related_topic"
            )
            self.links.append((self.index, relation, prior[6]))
        self.events.append(
            (f.names, f.pronouns, f.labels, words, text[:240], self.speaker, self.index)
        )
        for name in set(f.names) | set(terms):
            self.entities[key(name)] = terms.get(
                key(name), self.entities.get(key(name), "")
            )
            self.entities.move_to_end(key(name))
            if len(self.entities) > 128:
                self.entities.popitem(last=False)

    def recent_words(self, limit=4):
        words = set()
        for event in list(self.events)[-limit:]:
            words.update(event[3] - EXCLUDE)
        return words

    def related(self, f):
        words = set(f.tokens)
        return [
            event
            for event in reversed(self.events)
            if set(event[0]) & set(f.names)
            or words & event[3] - EXCLUDE
            or f.pronouns
            and event[0]
        ][:3]


def constrain(graph, f, text):
    """Propose one inflection only when a recognised final predicate conflicts."""
    if not f.aspect:
        return None
    verb, feat = f.aspect
    desired = generate(graph, verb, feat)
    roots = graph.lookup(verb, "root")
    if len(desired) != 1 or len(roots) != 1:
        return None
    root = roots[0]["value"]
    m = PREDICATE.search(text)
    if not m or not m[1].startswith(root) or m[1] == desired[0]:
        return None
    suffix = m[1][len(root) :]
    # Closed list of observed contradictory/malformed outputs. No stemming
    # unknown words, e.g. a noun that happens to begin like a verb.
    if feat == "prohibition":
        bad = {"ꯇꯕꯥ", "ꯗꯕꯥ", "ꯇꯦ", "ꯗꯦ", "ꯇꯅꯨ", "ꯗꯅꯨ", "ꯂꯨ", "ꯎ", "ꯂꯣꯏ", "ꯔꯣꯏ"}
    elif feat == "perfect":
        bad = {"ꯗ꯭ꯔꯥ", "ꯗ꯭ꯔꯤꯕ꯭ꯔꯥ", "ꯈꯤꯗꯕ꯭ꯔꯥ", "ꯗꯕ꯭ꯔꯥ"}
    elif feat == "negative_perfect":
        bad = {"ꯔꯕ꯭ꯔꯥ", "ꯂꯕ꯭ꯔꯥ", "ꯗ꯭ꯔꯥ", "ꯇ꯭ꯔꯥ", "ꯈꯤꯗꯦ", "ꯈꯤꯕ꯭ꯔꯥ", "ꯗ꯭ꯔꯕ꯭ꯔꯥ", "ꯇ꯭ꯔꯕ꯭ꯔꯥ"}
    else:
        bad = {"ꯈꯤꯕ꯭ꯔꯥ", "ꯈꯤꯗꯦ", "ꯈꯤ", "ꯈꯤꯔꯥ"}
    if suffix in bad:
        return text[: m.start()] + desired[0] + ("?" if f.question else m[2])


class Session:
    def __init__(
        self,
        graph,
        level="auto",
        glossary=None,
        *,
        pack=None,
        retry=None,
        vocabulary=None,
    ):
        self.vocabulary = vocabulary
        self.pack, self.retry = pack, retry
        if level not in ("auto", "0", "1", "2", "3", "4"):
            raise ValueError("Unknown assistance level")
        self.graph = graph
        self.level = level
        if glossary is not None and (
            not isinstance(glossary, dict)
            or any(not isinstance(v, str) or len(v) > 200 for v in glossary.values())
        ):
            raise ValueError("Expected glossary JSON object")
        self.terms = {key(k): v for k, v in (glossary or {}).items()}
        if any(not k or script(v) != "Mtei" for k, v in self.terms.items()):
            raise ValueError("Expected English to Mayek glossary")
        self.context = Context()
        self.last_level = 0
        self.changed = 0
        self.calls = 0
        self.retrieved = 0

    def choose(self, en, first, choices):
        self.calls += 1
        try:
            if self.level == "0" or script(en) != "Latn":
                return first, ""
            if not first[0].strip() and not (
                self.pack and self.retry and self.level in ("auto", "3", "4")
            ):
                return first, ""
            if not self.terms and not self.pack and not self.vocabulary:
                # Read across worker commits, including withdrawals after conflict.
                hits = self.graph._lookup(en, "example", limit=32)
                web = [r for r in hits if r["status"] == "supplied"
                       and r["attrs"].get("verification") == "verified"
                       and not r["attrs"].get("context")]
                if len(web) == 1 and len({r["value"] for r in hits}) == 1:
                    self.retrieved += 1
                    self.changed += first[0] != web[0]["value"]
                    return (web[0]["value"], ""), "MayekWeb · " + web[0]["attrs"]["url"]
            f = analyse(en)
            # Beam disagreement is observable on this decoder, but is not
            # a calibrated probability of semantic failure.
            disagree = len({bool(NEG_END.search(t)) for t, _ in choices}) > 1
            level = (
                decide(f, first[1] or disagree, self.context)
                if self.level == "auto"
                else int(self.level)
            )
            if self.level == "auto" and (self.terms or self.pack or self.vocabulary):
                level = max(1, level)
            if (
                self.level == "auto"
                and level < 3
                and any(t in ("rice", "mother", "father", "bank") for t in f.tokens)
            ):
                level = 3
            self.last_level = level
            if not level and any(preferences(f.tokens, self.terms)):
                level = self.last_level = 1
            if not level:
                return first, ""
            return self.rank(en, f, first, choices, level)
        except (sqlite3.Error, ValueError, KeyError, IndexError, TypeError):
            return first, "graph unavailable, original draft"

    def rank(self, en, f, first, choices, level):
        graph = self.graph
        notes = []
        rules = {c for c in f.labels if level >= 2 and graph.lookup(c, "rule")}
        # A verified, previously observed error is a warning. A corrected
        # whole sentence is never inserted or used as a decoding shortcut.
        if level >= 2:
            for e in graph.lookup(f.text, "error"):
                if first[0] == e["attrs"]["incorrect"]:
                    notes.append("previously corrected " + e["attrs"]["category"])
        hits = {}
        words = set(f.tokens)
        terms = {}
        senses = []
        discourse_words = self.context.recent_words() if level >= 3 else None
        # One bounded index probe per sentence, then fetch only matching facts.
        keys = set(phrases(f.tokens[:60]))
        for phrase in sorted(graph.relevant(keys) | (keys & self.terms.keys())):
            if phrase in self.terms:
                terms[phrase] = self.terms[phrase]
            for kind in ("lexeme", "entity") if level >= 4 else ("lexeme",):
                matches = graph.lookup(phrase, kind)
                if len(matches) == 1:
                    item = matches[0]
                    if item["status"] == "verified":
                        if not item["attrs"].get("context"):
                            terms.setdefault(phrase, item["value"])
                    elif len(phrase.split()) == 1:
                        hits[phrase] = item["value"]
            if level >= 3:
                selected = select_sense(graph, phrase, words, keys, discourse_words)
                if len(selected) == 1:
                    senses.append(selected[0])
                if len(selected) > 1:
                    notes.append("ambiguous sense")
                for item in (
                    *graph.lookup(phrase, "idiom"),
                    *graph.lookup(phrase, "pattern"),
                ):
                    attrs = item["attrs"]
                    if set(attrs.get("cues", [])) & words:
                        senses.append(item["value"])
        if (
            level >= 3
            and words & {"bucket", "race", "beans"}
            and re.search(r"\b(kicked the bucket|rat race|spilled the beans)\b", f.text)
        ):
            notes.append("review literal or idiomatic meaning")
            if (
                "bucket" in words
                and words.intersection({"under", "across", "over", "metal", "plastic"})
                and "bucket" in hits
            ):
                senses.append(hits["bucket"])
        if level >= 4:
            prior = self.context.related(f)
            referents = {n for ev in prior for n in ev[0]}
            if f.pronouns and len(referents) > 1:
                notes.append("ambiguous pronoun")
            if f.pronouns and len(referents) == 1 and prior:
                self.context.links.append(
                    (self.context.index + 1, "possible_reference", prior[0][6])
                )
            if f.names and any(
                key(n) in self.context.entities and not self.context.entities[key(n)]
                for n in f.names
            ):
                notes.append("check repeated name")
            for name in f.names:
                preferred = self.context.entities.get(key(name))
                if preferred:
                    terms.setdefault(key(name), preferred)
        if level >= 2 and f.complex and "negative" in rules:
            notes.append("review negation scope")
        if "embedded" in rules:
            notes.append("review reported question")
        if "modal" in rules and "negative" in rules:
            notes.append("review modal scope")
        if "condition" in rules and "negative" in rules:
            notes.append("review negative condition")
        if "negative_question" in rules and not f.complex and not f.aspect:
            notes.append("review negative question")
        if f.question and f.text.startswith(("isn't it", "who wouldn't", "why not")):
            notes.append("possible rhetorical question")
        medical = {}
        for phrase, surfaces in preferences(f.tokens, terms):
            variant = preferred_variant(first[0], surfaces)
            if variant:
                medical[phrase] = (variant, surfaces[0])
        supported = bool(hits or rules or senses or terms or medical)
        self.retrieved += supported
        options = list(choices)
        proposed = None
        if (
            f.aspect
            and (
                "prohibition"
                if not f.question
                else "negative_question"
                if "negative" in f.labels
                else "perfect"
            )
            in rules
        ):
            proposed = constrain(graph, f, first[0])
            if proposed:
                issue = reader.review(en, proposed)
                if (
                    issue == "check negative meaning"
                    and f.aspect[1] == "negative_perfect"
                    and NEG_END.search(proposed)
                ):
                    issue = ""
                options.append((proposed, issue))

        def checks(t):
            issues = {}
            for phrase, (variant, preferred) in medical.items():
                if t != variant:
                    issues[f"review medical term {phrase} ({preferred})"] = 1
            if terms and any(v not in t for v in terms.values()):
                issues["check terminology"] = 4
            for word in ("yesterday", "tomorrow", "today"):
                if word in hits and hits[word] not in t:
                    issues["time expression"] = 2
            if level >= 2:
                if f.question != ("?" in t) and not f.complex:
                    issues["question punctuation"] = 3
                if f.wh in hits and hits[f.wh] not in t:
                    issues["question word"] = 2
                if (
                    rules
                    and not f.complex
                    and "modal" not in rules
                    and f.aspect
                    and constrain(graph, f, t)
                ):
                    issues["predicate ending"] = 6
                if (
                    not f.complex
                    and "negative" in rules
                    and "modal" not in rules
                    and not NEG_END.search(t)
                ):
                    issues["check polarity"] = 2
            if re.search(r"(?:^| )([ꯀ-ꯪ꯭]{2,})[, ]+\1[, ]+\1(?:[, ꯫!?]|$)", t):
                issues["repetition"] = 4
            if level >= 3:
                if f.role == "giver" and "ꯀꯅꯥꯅꯥ" in t and "ꯅꯪꯅꯥ" in t:
                    issues["check who gave to whom"] = 3
                if f.role == "recipient" and "ꯀꯅꯥꯅꯥ" in t:
                    issues["check recipient"] = 3
                if any(s not in t for s in senses):
                    issues["word sense"] = 2

            return issues

        best = first
        before = checks(first[0])
        loss = sum(before.values())
        for alt, issue in options:
            if not supported or not loss or alt == first[0] or not alt.strip():
                continue
            if (
                (f.complex and not f.role)
                or len(f.tokens) > 32
                or script(first[0]) != "Mtei"
            ):
                continue
            if alt.count("?") != en.count("?") or (
                "modal" in f.labels and "negative" in f.labels
            ):
                continue
            if (
                reader.severity(en, (alt, issue)) > reader.severity(en, first)
                or inspect(en, alt)
                and not inspect(en, first[0])
            ):
                continue
            if reader.NUMBER.findall(en) != reader.NUMBER.findall(
                alt.translate(reader.DIGITS)
            ):
                continue
            if (
                script(alt) != "Mtei"
                or len(alt) < 0.65 * len(first[0])
                or len(alt) > 1.5 * len(first[0]) + 8
            ):
                continue
            after = checks(alt)
            if "repetition" in after:
                continue
            if (
                f.aspect
                and not proposed
                and not any(
                    alt.rstrip("꯫.!?").endswith(v) for v in generate(graph, *f.aspect)
                )
            ):
                continue
            if not after.keys() <= before.keys() or sum(after.values()) >= loss:
                continue
            if any(v in first[0] and v not in alt for v in terms.values()):
                continue
            if any(
                v in first[0] and v not in alt
                for k, v in hits.items()
                if k not in ("mother", "rice")
            ):
                continue
            if (
                proposed
                and alt != proposed
                and not alt.rstrip("꯫.!?").endswith(tuple(generate(graph, *f.aspect)))
            ):
                continue
            if (
                bool(NEG_END.search(alt)) != bool(NEG_END.search(first[0]))
                and alt != proposed
            ):
                continue
            best = (alt, issue)
            loss = sum(after.values())
        original = best
        prior_notes = len(notes)
        if self.pack and (level >= 3 or self.level == "auto"):
            from .semantics import refine

            best, more = refine(
                en, f, best, options, terms, hits, self.pack, self.retry, NEG_END
            )
            notes.extend(more)
        if (
            self.vocabulary
            and (level >= 3 or self.level == "auto")
            and best == first
            and not terms
        ):
            from .words import consider

            best, note = consider(en, best, self.vocabulary, checks, NEG_END)
            if note:
                notes.append(note)
        if level >= 2 or self.level == "auto":
            flags = grammar_review(en, best[0])
            if best != first and script(first[0]) == "Mtei" and not first[1]:
                baseline = grammar_review(en, first[0])
                if flags - baseline:
                    best = first
                    del notes[prior_notes:]
                    notes.append(
                        "MayekGrammar retained draft for "
                        + ", ".join(sorted(flags - baseline))
                    )
                    flags = baseline
            notes.extend("review " + flag for flag in sorted(flags))
        notes.extend(checks(best[0]))
        if best != first:
            self.changed += 1
        if best != first and best == original:
            notes.append(
                "review graph inflection"
                if best[0] == proposed
                else "review reranked beam"
            )
        if (level >= 3 or self.level == "auto") and best[0].strip():
            self.context.update(en, f, best[0], terms)
        return best, " · ".join(dict.fromkeys(notes))
