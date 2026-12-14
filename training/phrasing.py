"""Conservative English matching and small, explicit Meitei Mayek constructions.

These are inference aids. They never add rows to the personal log or training data.
"""
import re

from corpus import clean


LOCATION_PROMPTS = (
    "Where are you?", "Where are you from?", "Where are you going?",
    "Where are you all?", "I am in Imphal.", "I am from Imphal.",
)


# Keep internal punctuation, numbers,
# possessives and negation. Do not use a bag of words or an edit-distance score.
CONTRACTIONS = {
    "i'm": "i am", "you're": "you are", "we're": "we are", "they're": "they are",
    "don't": "do not", "doesn't": "does not", "didn't": "did not",
    "can't": "cannot", "won't": "will not", "isn't": "is not", "aren't": "are not",
    "i'll": "i will", "we'll": "we will", "you'll": "you will", "they'll": "they will",
}
CONTRACTION = re.compile(r"\b(?:" + "|".join(map(re.escape, CONTRACTIONS)) + r")\b")
QUESTION = re.compile(
    r"^(?:what|which|who|whom|whose|when|where|why|how|am|is|are|was|were|"
    r"does|did|do|has|have|can|could|will|would|should|may|must)\b"
)


_RE_WHERE_R = re.compile(r"^where r (?:u|you)\b")
_RE_WHERE_ARE_U = re.compile(r"^where are u\b")
_RE_WH_IS = re.compile(
    r"^(what|where)'s (?=(?:the|my|your|our|his|her|their|this|that|it) )"
)
_RE_TRAIL_Q = re.compile(r"[?]+$")
_RE_Q_WHERE = re.compile(
    r"where (am|is|are) (you all|\w+)(?: (going|from))?(?: (right now|now|today))?"
)
_RE_Q_LIVE = re.compile(r"where (do|does) (you all|\w+) live")
_RE_Q_ITEM = re.compile(
    r"where is (?:(my|your|his|her|our|their|the) )?(\w+)(?: (right now|now))?"
)
_RE_Q_NAME = re.compile(r"what is (my|your|his|her) name")
_RE_WILL = re.compile(r"will (not )?(go|come)(?: (tomorrow|today))?")


def phrase_key(en):
    text = clean(en).lower().replace("’", "'")
    text = CONTRACTION.sub(lambda m: CONTRACTIONS[m[0]], text)
    text = _RE_WHERE_R.sub("where are you", text)
    text = _RE_WHERE_ARE_U.sub("where are you", text)
    # "What's happened" can mean "what has happened". Expand only known contexts.
    text = _RE_WH_IS.sub(r"\1 is ", text)
    if QUESTION.match(text):
        text = _RE_TRAIL_Q.sub("", text).rstrip()
    if text.endswith(".") and not text.endswith(".."):
        text = text[:-1].rstrip()
    return text


def memory_index(memory):
    """Skip collisions where two original sources disagree."""
    index = {}
    for en, target in memory.items():
        key = phrase_key(en)
        if key not in index:
            index[key] = target
        elif index[key] != target:
            index[key] = None
    return index


def display_target(en, target):
    if en.strip().endswith("?") and not target.endswith(("?", "!", ".", "꯫")):
        return target + "?"
    return target


# English pronoun -> Meitei pronoun, possessive, English auxiliary.
PEOPLE = {
    "i": ("ꯑꯩ", "ꯑꯩꯒꯤ", "am"),
    "you": ("ꯅꯪ", "ꯅꯪꯒꯤ", "are"),
    "you all": ("ꯅꯈꯣꯏ", "ꯅꯈꯣꯏꯒꯤ", "are"),
    "he": ("ꯃꯍꯥꯛ", "ꯃꯍꯥꯛꯀꯤ", "is"),
    "she": ("ꯃꯍꯥꯛ", "ꯃꯍꯥꯛꯀꯤ", "is"),
    "we": ("ꯑꯩꯈꯣꯏ", "ꯑꯩꯈꯣꯏꯒꯤ", "are"),
    "they": ("ꯃꯈꯣꯏ", "ꯃꯈꯣꯏꯒꯤ", "are"),
}
POSSESSIVE = {
    "my": PEOPLE["i"][1], "your": PEOPLE["you"][1], "his": PEOPLE["he"][1],
    "her": PEOPLE["she"][1], "our": PEOPLE["we"][1], "their": PEOPLE["they"][1],
}
# Explicit forms avoid mechanically guessing the sound at a suffix boundary.
PLACES = {
    "home": ("ꯌꯨꯝ", "ꯌꯨꯝꯗ"),
    "school": ("ꯃꯍꯩꯁꯡ", "ꯃꯍꯩꯁꯡꯗ"),
    "market": ("ꯀꯩꯊꯦꯜ", "ꯀꯩꯊꯦꯜꯗ"),
    "office": ("ꯑꯣꯐꯤꯁ", "ꯑꯣꯐꯤꯁꯇ"),
    "hospital": ("ꯍꯣꯁꯄꯤꯇꯥꯜ", "ꯍꯣꯁꯄꯤꯇꯥꯜꯗ"),
    "imphal": ("ꯏꯝꯐꯥꯜ", "ꯏꯝꯐꯥꯜꯗ"),
    "manipur": ("ꯃꯅꯤꯄꯨꯔ", "ꯃꯅꯤꯄꯨꯔꯗ"),
    "india": ("ꯏꯟꯗꯤꯌꯥ", "ꯏꯟꯗꯤꯌꯥꯗ"),
}
NOUNS = {
    **{k: v[0] for k, v in PLACES.items()},
    "book": "ꯂꯥꯏꯔꯤꯛ", "phone": "ꯐꯣꯟ", "bag": "ꯈꯥꯎ", "car": "ꯀꯥꯔ",
    "food": "ꯆꯥꯅꯕ", "water": "ꯏꯁꯤꯡ", "tea": "ꯆꯥ", "coffee": "ꯀꯣꯐꯤ",
    "music": "ꯏꯁꯩ", "song": "ꯏꯁꯩ", "it": "ꯃꯗꯨ",
}
TIME = {"now": "ꯍꯧꯖꯤꯛ", "right now": "ꯍꯧꯖꯤꯛꯃꯛ", "today": "ꯉꯁꯤ", "tomorrow": "ꯍꯌꯦꯡ"}


def words(*parts):
    return " ".join(part for part in parts if part)


def question(key):
    """Require a complete parse, including any modifier or destination."""
    m = _RE_Q_WHERE.fullmatch(key)
    if m and m[2] in PEOPLE:
        person, _, auxiliary = PEOPLE[m[2]]
        if m[1] != auxiliary or (m[3] == "from" and m[4]):
            return None
        endings = {None: "ꯀꯗꯥꯏꯗ ꯂꯩꯔꯤꯕꯅꯣ?", "going": "ꯀꯗꯥꯏꯗ ꯆꯠꯂꯤꯕꯅꯣ?",
                   "from": "ꯀꯗꯥꯏꯗꯒꯤꯅꯣ?"}
        return words(person, TIME.get(m[4]), endings[m[3]])

    m = _RE_Q_LIVE.fullmatch(key)
    if m and m[2] in PEOPLE and (m[1] == "does") == (PEOPLE[m[2]][2] == "is"):
        return words(PEOPLE[m[2]][1], "ꯌꯨꯝ ꯀꯗꯥꯏꯗꯅꯣ?")

    m = _RE_Q_ITEM.fullmatch(key)
    if m and m[2] in NOUNS and not (m[2] == "it" and m[1]):
        return words(POSSESSIVE.get(m[1]), NOUNS[m[2]], TIME.get(m[3]), "ꯀꯗꯥꯏꯗ ꯂꯩꯕꯒꯦ?")

    m = _RE_Q_NAME.fullmatch(key)
    if m:
        return words(POSSESSIVE[m[1]], "ꯃꯤꯡ ꯀꯔꯤ ꯀꯧꯏ?")
    return None


def statement(key):
    # Preserve both tense and negative scope. Skip additional clauses or objects.
    first = "you all" if key.startswith("you all ") else key.partition(" ")[0]
    if first not in PEOPLE:
        return None
    person, _, auxiliary = PEOPLE[first]
    content = key[len(first)+1:]
    # Restrict origin to known geographic names. "I am from the office"
    # can express affiliation and needs a different interpretation.
    origin = content.removeprefix(auxiliary + " from ")
    if origin != content and origin in ("imphal", "manipur", "india"):
        return words(person, PLACES[origin][1] + "ꯒꯤꯅꯤ꯫")
    if first in ("he", "she"):
        like, dislike, reside = "likes ", "does not like ", "lives in "
    else:
        like, dislike, reside = "like ", "do not like ", "live in "
    for prefix, predicate in ((like, "ꯄꯥꯝꯃꯤ꯫"), (dislike, "ꯄꯥꯝꯗꯦ꯫")):
        noun = content.removeprefix(prefix)
        if content.startswith(prefix) and noun in NOUNS:
            return words(person, NOUNS[noun], predicate)

    for prefix, predicate in ((reside, "ꯂꯩ꯫"), (auxiliary+" in ", "ꯂꯩꯔꯤ꯫"),
                              (auxiliary+" at ", "ꯂꯩꯔꯤ꯫"), (auxiliary+" going to ", "ꯆꯠꯂꯤ꯫")):
        if content.startswith(prefix):
            place = content[len(prefix):].removeprefix("the ")
            if place in PLACES:
                return words(person, PLACES[place][1], predicate)
    m = _RE_WILL.fullmatch(content)
    if m:
        verbs = {"go": ("ꯆꯠꯀꯅꯤ꯫", "ꯆꯠꯂꯣꯏ꯫"), "come": ("ꯂꯥꯛꯀꯅꯤ꯫", "ꯂꯥꯛꯂꯣꯏ꯫")}
        return words(person, TIME.get(m[3]), verbs[m[2]][bool(m[1])])
    return None


def grammar_draft(key):
    if key.startswith(("where ", "what ")):
        return question(key)
    return statement(key)


def warning(key, text):
    """Reject specific meaning mismatches, without claiming to detect all errors."""
    if not text:
        return "No complete draft"
    if re.search(r"ꯑꯦ?ꯀꯥꯎꯟ|ꯄꯦꯃꯦꯟ|ꯕꯦ[ꯡꯪ]ꯛ|ꯄꯦꯄꯥꯜ", text) and not re.search(
            r"\b(?:accounts?|bank\w*|pay\w*|paid|deposit\w*|transfer\w*|wallet\w*|balance\w*|"
            r"cash|money|finance|withdraw\w*|invest\w*|funds?|bills?|card|insurance|donation\w*|"
            r"mpin|upi|icici|freecharge|mswipe|oxigen)\b", key):
        return "The draft introduced an account or payment"
    if key.startswith("where ") and not re.search(
            r"ꯀꯗꯥ[ꯏꯢ]|ꯀꯗꯣꯝ|ꯀꯔꯝꯕ ꯃꯐꯝ|ꯀꯗꯥꯌ", text):
        return "The draft may have lost the location question"
    if (re.fullmatch(r"where (?:am|is|are) .+ from", key)
            and not re.search(r"ꯀꯗꯥ[ꯏꯢ]ꯗꯒꯤ|ꯀꯗꯣꯝꯗꯒꯤ|ꯃꯐꯝꯗꯒꯤ", text)):
        return "The draft may have lost the question about origin"
    return None


# Each group changes one meaning at a time. Only English prompts are supplied.
PRACTICE_SETS = (
    LOCATION_PROMPTS[:3],
    (LOCATION_PROMPTS[0], LOCATION_PROMPTS[3]),
    LOCATION_PROMPTS[4:],
    ("I will come tomorrow.", "I will not come tomorrow."),
    ("I will go tomorrow.", "I will not go tomorrow."),
    ("I am at school.", "I am going to school."),
    ("Where is my book?", "Where is your book?"),
    ("I am reading a book.", "She is reading a book.", "They are reading a book."),
    ("Please open the door.", "Please do not open the door."),
)

PRACTICE_PROMPTS = tuple(dict.fromkeys(p for group in PRACTICE_SETS for p in group))


def practice_groups():
    """Include related forms beyond the prompts shown in the trainer."""
    yield from PRACTICE_SETS
    for subject, (_, _, aux) in PEOPLE.items():
        yield tuple(f"where {aux} {subject}{suffix}" for suffix in ("", " going", " from"))
        for verb in ("come", "go"):
            for time in ("", " today", " tomorrow"):
                yield tuple(f"{subject} will{neg} {verb}{time}" for neg in ("", " not"))
        for place in PLACES:
            yield tuple(f"{subject} {aux} {prep} {place}" for prep in ("in", "going to"))


def practice_index():
    index = {}
    for group in practice_groups():
        keys = {phrase_key(p) for p in group}
        for key in keys:
            index.setdefault(key, set()).update(keys - {key})
    return index


PRACTICE_INDEX = practice_index()


def practice_samples(en, history):
    """Select only already eligible corrections, once per distinct related form."""
    related = PRACTICE_INDEX.get(phrase_key(en))
    if not related:
        return []
    samples = {}
    for source, pair in reversed(history.items()):
        key = phrase_key(source)
        if key in related:
            samples.setdefault(key, pair)
            if len(samples) == len(related):
                break
    return list(samples.values())
