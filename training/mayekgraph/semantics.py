"""Conservative, opt-in English sense and participant checks on reader candidates."""

import re
from dataclasses import dataclass

import reader
from lessons import inspect

from .store import script

# Review prompts for frequent English verb senses. Shared WordNet offsets
# alone do not license substitution. These cues never edit either language.
READINGS = (
    ("run", r"r(?:un|uns|an) (?:a |the )?(?:small )?(?:company|shop|store)", "operate"),
    ("play", r"play(?:s|ed)? (?:the |a )?(?:queen|king|role|part)", "act as"),
    ("draw", r"(?:draws?|drew) (?:cash|money)", "withdraw"),
    (
        "take",
        r"(?:takes?|took) (?:her |his |the |your )?(?:medicine|tablets)",
        "consume",
    ),
    ("give", r"(?:gives?|gave) (?:a |the )?(?:speech|lecture)", "present"),
    ("set", r"sets? the table", "lay"),
    ("break", r"(?:breaks?|broke) (?:a |the )?(?:promise|law|rule)", "violate"),
    ("turn", r"turn(?:s|ed)? (?:green|yellow|red|blue|cold)", "become"),
    ("hold", r"(?:holds?|held) (?:the |a )?(?:meeting|conference)", "have"),
    ("call", r"call(?:s|ed)? (?:the |her |his )?(?:dog|baby|child) [a-z]+", "name"),
    ("keep", r"(?:keeps?|kept) (?:your |the |his |her )?promise", "maintain"),
    ("make", r"(?:makes?|made) (?:a |the )?(?:table|chair|dress|toy)", "create"),
    ("stand", r"(?:stands?|stood) by (?:her|his|my|our|their) friends", "support"),
    ("catch", r"(?:catch|catches|caught) (?:a |the )?(?:cold|flu)", "get"),
    ("get", r"(?:gets?|got) (?:angry|cold|sick|tired)", "become"),
    ("raise", r"raise[sd]? (?:your |his |her |the )?hand", "lift"),
    ("open", r"open(?:s|ed)? (?:a |the )?(?:school|store|shop)", "open up"),
    ("pass", r"pass(?:es|ed)? (?:me |him |her )?the salt", "hand"),
    (
        "carry out",
        r"(?:carry|carried|carries) out (?:a |the )?(?:survey|study|plan)",
        "execute",
    ),
    ("leave", r"(?:leaves?|left) (?:the |our )?(?:village|town|country)", "depart"),
)
SENSES = [(a, re.compile(r"\b" + pat + r"\b"), b) for a, pat, b in READINGS]


@dataclass(frozen=True)
class Check:
    meaning: str
    conflict: str
    required: tuple
    prompt: str = ""

    def fits(self, text):
        return not re.search(self.conflict, text) and all(
            re.search(c, text) for c in self.required
        )


# Short, positive, single-clause frames only. Keep the original source for
# review. Never introduce an inferred name or number into the alternate input.
SUBJECTS = {
    "he": "ꯃꯍꯥꯛ",
    "she": "ꯃꯍꯥꯛ",
    "they": "ꯃꯈꯣꯏ",
    "who": "ꯀꯅꯥꯅꯥ",
    "the teacher": "ꯑꯣꯖꯥ",
    "the boy": "ꯅꯨꯄꯥꯃꯆꯥ",
    "the girl": "ꯅꯨꯄꯤꯃꯆꯥ",
    "the old man": "ꯑꯍꯜ",
    "the team": "ꯇꯤꯝ",
    "my uncle": "ꯏꯄꯥꯍꯜ|ꯏꯇꯣꯟ|ꯈꯨꯔꯥ|ꯃꯥꯃꯥ|ꯑꯉꯜ",
    "my father": "ꯏꯄꯥ|ꯄꯥꯕꯥ",
    "my mother": "ꯏꯃꯥ",
}
LOCATIONS = {
    "yard": "ꯂꯩꯀꯣꯜ|ꯁꯨꯃꯥꯡ",
    "room": r"(?<!\S)ꯀꯥ(?!ꯎ)",
    "river": "ꯇꯨꯔꯦꯜ",
    "pond": "ꯄꯨꯈ꯭ꯔꯤ",
    "floor": "ꯂꯩꯃꯥꯏ|ꯐ꯭ꯂꯣꯔ",
}
TOPICS = {
    "party": "ꯄꯥꯔꯇꯤ|ꯄꯥꯔ꯭ꯇꯤ",
    "trip": "ꯈꯣꯡꯆꯠ",
    "wedding": "ꯂꯨꯍꯣꯡ",
    "meeting": "ꯃꯤꯐꯝ",
    "plan": "ꯊꯧꯔꯥꯡ|ꯄ꯭ꯂꯥꯟ",
    "project": "ꯄ꯭ꯔꯣꯖꯦꯛ",
}
NAMES = {"tomba": "ꯇꯣꯝꯕꯥ", "mani": "ꯃꯅꯤ", "thoibi": "ꯊꯣꯏꯕꯤ"}


def sense_check(en, f, pack, people, incomplete):
    x = f.text.rstrip(".?!")

    def replace(old, new):
        return re.sub(r"\b" + old + r"\b", new, en, count=1, flags=re.IGNORECASE)

    m = re.fullmatch(
        r"(can |did )?(?:(this |the |a )?(computer|laptop|phone|machine)|([a-z]+)) (run|runs|ran) (?:a|the|this) (program|software|application)",
        x,
    )
    if (
        m
        and f.question == bool(m[1])
        and pack.related("run", "execute")
        and pack.related("run", "operate")
    ):
        subj = m[3] or m[4]
        device = {
            "computer": "ꯀꯝꯄ꯭ꯌꯨꯇꯔ",
            "laptop": "ꯂꯦꯞꯇꯣꯞ|ꯂꯦꯄꯇꯣꯞ",
            "phone": "ꯐꯣꯟ",
            "machine": "ꯃꯦꯁꯤꯟ",
        }.get(subj) or people.get(subj) or SUBJECTS.get(subj)
        if device:
            action = {"run": "operate", "runs": "operates", "ran": "operated"}[m[5]]
            obj = {
                "program": "ꯄ꯭ꯔꯣꯒ꯭ꯔꯥꯝ",
                "software": "ꯁꯣꯐ꯭ꯇ|ꯁꯣꯐꯠ",
                "application": "ꯑꯦꯞ|ꯑꯦꯄ꯭ꯂꯤ",
            }[m[6]]
            modal = ("ꯉꯝ",) if m[1] == "can " else ()
            return Check(
                "WordNet run / execute software",
                "ꯆꯦꯟ|ꯆꯦꯜꯂ",
                (device, obj, "ꯆꯂꯥꯏ|ꯆꯠꯊ|ꯑꯣꯄꯔꯦꯠ", *modal),
                replace(m[5], action),
            )

    m = re.fullmatch(
        r"([a-z ]{1,30}?) (kicked the bucket|spilled the beans|got the green light)(.*)",
        x,
    )
    if not m or (m[1] == "who") != f.question:
        return
    actor = people.get(m[1]) or SUBJECTS.get(m[1])
    if not actor:
        return
    phrase, tail = m[2], m[3]
    if phrase == "kicked the bucket" and pack.related("kick the bucket", "die"):
        physical = re.fullmatch(r" (?:across|into|over|onto) the ([a-z]+)", tail)
        if physical and physical[1] in LOCATIONS:
            return Check(
                "WordNet physical kick",
                "ꯁꯤꯈꯤ|ꯁꯤꯔꯦ",
                (actor, "ꯕꯥꯜꯇꯤꯟ", "ꯀꯥꯎ", LOCATIONS[physical[1]]),
                replace(phrase, phrase + " with a foot"),
            )
        if re.fullmatch(r" after (?:a long illness|years of illness)", tail):
            return Check(
                "WordNet death after illness",
                "ꯕꯥꯜꯇꯤꯟ|ꯀꯥꯎꯈꯤ",
                (actor, "ꯁꯤꯈꯤ", "ꯅꯥꯔ|ꯑꯅꯥ|ꯅꯥꯗꯨꯅꯥ"),
                replace(phrase, "died"),
            )
    if phrase == "spilled the beans" and pack.related(
        "spill the beans", "let the cat out of the bag"
    ):
        topic = re.fullmatch(r" about (?:a |the )?(surprise )?([a-z]+)", tail)
        if topic and topic[2] in TOPICS:
            extra = ("ꯔꯄꯥꯏꯖ|ꯔꯞꯔꯥꯏꯖ|ꯔꯄ꯭ꯔꯥꯏꯖ|ꯑꯉꯛ",) if topic[1] else ()
            prompt = replace(phrase, "revealed the hidden information")
            # A decoder that exhausts its length limit on a who-question
            # sometimes recovers if the complete topic is fronted.
            if incomplete and m[1] == "who":
                prompt = (
                    tail.strip().capitalize() + ", who revealed the hidden information?"
                )
            return Check(
                "WordNet disclosure",
                "ꯕꯤꯟ|ꯍꯋꯥꯏ",
                (actor, TOPICS[topic[2]], "ꯂꯣꯠꯄ|ꯑꯔꯣꯟ", "ꯐꯣꯡꯗꯣꯛ", *extra),
                prompt,
            )
    if (
        phrase == "got the green light"
        and "n06689948" in pack.senses.get("green light", [])
        and tail in (" for the project", " for the plan")
    ):
        return Check(
            "WordNet approval",
            "ꯒ꯭ꯔꯤꯟ|ꯂꯥꯏꯠ|ꯑꯁꯪꯕ|ꯑꯁꯥꯡꯕ",
            (actor, "ꯑꯌꯥꯕ", TOPICS[tail.split()[-1]]),
            replace("the green light", "approval"),
        )


PAST = {
    "gave": "give",
    "sent": "send",
    "showed": "show",
    "lent": "lend",
    "paid": "pay",
    "offered": "offer",
}
ITEMS = {
    "book": "ꯂꯥꯏꯔꯤꯛ",
    "letter": "ꯆꯤꯊꯤ",
    "message": "ꯃꯦꯁꯦꯖ|ꯄꯥꯎ(?!ꯆꯦ)",
    "money": "ꯁꯦꯜ",
    "bicycle": "ꯁꯥꯏꯀꯜ",
    "job": "ꯊꯕꯛ",
    "flowers": "ꯂꯩꯁꯤꯡ",
    "mangoes": "ꯍꯩꯅꯧ",
}
ITEM = r"((?:a |the |this |these )?([a-z]+))"


def transfer_check(en, f, pack, people):
    """Resolve only explicit participant slots in a small set of transfer frames."""
    x = f.text.rstrip("?.!")
    retry = ""
    if m := re.fullmatch(r"([a-z]+) ([a-z]+) " + ITEM + r" to ([a-z]+)", x):
        agent, verb, item, recipient = m[1], PAST.get(m[2]), m[4], m[5]
    elif m := re.fullmatch(r"who ([a-z]+) ([a-z]+) " + ITEM, x):
        agent, verb, item, recipient = "who", PAST.get(m[1]), m[4], m[2]
        # Dative alternation keeps all original words and the tense.
        retry = re.sub(
            r"^who (\w+) (\w+) (.+)\?$", r"Who \1 \3 to \2?", en, flags=re.IGNORECASE
        )
        if retry == en:
            retry = ""
    elif (m := re.fullmatch(r"who did ([a-z]+) ([a-z]+) " + ITEM + r" to", x)) or (
        m := re.fullmatch(r"to whom did ([a-z]+) ([a-z]+) " + ITEM, x)
    ):
        agent, verb, item, recipient = m[1], m[2], m[4], "who"
    elif m := re.fullmatch(r"([a-z]+) ([a-z]+) ([a-z]+) " + ITEM, x):
        agent, verb, recipient, item = m[1], PAST.get(m[2]), m[3], m[5]
        # Dative alternation ("Mani gave Tomba a book." -> "Mani gave a book to Tomba.")
        retry = re.sub(
            r"^(\w+) (\w+) (\w+) (.+?)([.!]?)$",
            r"\1 \2 \4 to \3\5",
            en,
            flags=re.IGNORECASE,
        )
        if retry == en:
            retry = ""
    else:
        return
    frame_id = f"{verb}.01"
    frame = pack.frames.get(frame_id)
    if (
        not frame
        or item not in ITEMS
        or agent == recipient
        or ("who" in (agent, recipient)) != f.question
    ):
        return
    if verb == "pay" and item != "money":
        return
    markers = {
        **people,
        "who": "ꯀꯅꯥ",
        "you": "(?:ꯅꯪ|ꯅꯍꯥꯛ)",
        "he": "ꯃꯍꯥꯛ",
        "she": "ꯃꯍꯥꯛ",
        "they": "ꯃꯈꯣꯏ",
        "me": "ꯑꯩ",
    }
    a, b = markers.get(agent), markers.get(recipient)
    if not a or not b or a == b:
        return
    slot = frame["recipient"]
    meaning = f"PropBank {frame_id} ARG0 {agent}, ARG1 {item}, ARG{slot} {recipient}"
    # Decline candidates marking a recipient as the agent or vice versa.
    wrong = rf"{b}ꯅꯥ|{a}(?:ꯗꯥ|ꯉꯣꯟꯗꯥ)"
    if item == "message":
        wrong += "|ꯄꯥꯎꯆꯦ"
    arguments = {"0": a + "ꯅꯥ", "1": ITEMS[item], slot: b + "(?:ꯗꯥ|ꯕꯨ|ꯄꯨ|ꯉꯣꯟꯗꯥ)"}
    required = [arguments[i] for i in frame["roles"] if i in arguments]
    if verb in ("give", "lend", "offer", "pay"):
        required.append("ꯄꯤ")
    elif verb == "send":
        required.append(r"(?<!\S)ꯊꯥ")
    elif verb == "show":
        required.append("ꯎꯠ")
    if "this" in f.tokens:
        required.append("ꯑꯁꯤ")
    if verb == "lend" and item == "money":
        if retry and pack.related("lend", "loan"):
            retry = re.sub(r"^Who lent ", "Who loaned ", retry, flags=re.IGNORECASE)
        required.append("ꯂꯣꯟ|ꯑꯄꯨ|ꯆꯤꯡ")
    return Check(meaning, wrong, tuple(required), retry)


_RE_INCOMPLETE = re.compile(r"[!?꯫]{4,}")
_RE_SIMPLE_ASCII = re.compile(r"[a-z ]+[.!?]?")
_RE_NEG_WORD = re.compile(r"(?:ꯗꯦ|ꯇꯦ|ꯂꯣꯏ|ꯔꯣꯏ|ꯅꯠꯇꯦ)(?:\s|$)")
_RE_REP_WORD = re.compile(r"(?:^| )([ꯀ-ꯪ꯭]{2,})[, ]+\1[, ]+\1(?:[, ꯫!?]|$)")


def refine(en, f, best, options, terms, hits, pack, retry, negative):
    """Keep a complete draft on abstention. Re-evaluate retries against the source."""
    text = best[0]
    incomplete = not text.strip() or bool(_RE_INCOMPLETE.search(text))
    hint = pack.hint(f.text)
    notes = [hint] if hint else []
    for lemma, trigger, reading in SENSES:
        if trigger.search(f.text) and pack.related(lemma, reading):
            notes.append(f"review WordNet sense of '{lemma}' (possibly '{reading}')")
            break
    if (
        len(f.tokens) > 20
        or "negative" in f.labels
        or not _RE_SIMPLE_ASCII.fullmatch(f.text)
        or (not incomplete and script(text) != "Mtei")
    ):
        return best, notes
    people = {k: re.escape(v) for k, v in {**NAMES, **terms}.items() if " " not in k}
    check = sense_check(en, f, pack, people, incomplete) or transfer_check(
        en, f, pack, people
    )
    if not check:
        if pack.related("kick the bucket", "die") and re.fullmatch(
            r"[a-z ]+ kicked the bucket[.!?]?", f.text
        ):
            for alt, _ in options:
                if ("ꯁꯤꯈꯤ" in text and "ꯕꯥꯜꯇꯤꯟ" in alt) or (
                    "ꯁꯤꯈꯤ" in alt and "ꯕꯥꯜꯇꯤꯟ" in text
                ):
                    # Avoid implying a preferred reading when both are plausible.
                    notes = ["ambiguous WordNet reading, unverified alternative " + alt]
                    break
        return best, notes
    # A statistical suggestion must not contradict or control a targeted check.
    if not incomplete and check.fits(text):
        return best, []
    review = "review " + check.meaning
    if not incomplete and not re.search(check.conflict, text):
        return best, [review]
    protected = set(terms.values()) | {
        v
        for k, v in hits.items()
        if k not in ("bucket", "beans", "light", "run") and v in text
    }
    protected.update(NAMES[k] for k in f.tokens if k in NAMES)

    def choose(candidates):
        for alt, _ in candidates:
            if (
                alt == text
                or not check.fits(alt)
                or script(alt) != "Mtei"
                or en.count("?") != alt.count("?")
                or en.count("!") != alt.count("!")
                or alt.count("꯫") > 1
                or negative.search(alt)
                or _RE_NEG_WORD.search(alt)
                or _RE_REP_WORD.search(alt)
                or (
                    not incomplete
                    and not 0.6 * len(text) <= len(alt) <= 2 * len(text) + 16
                )
                or len(alt) > 300
                or any(value not in alt for value in protected)
            ):
                continue
            issue = reader.review(en, alt)
            if (
                issue
                or inspect(en, alt)
                or reader.severity(en, (alt, issue)) > reader.severity(en, best)
            ):
                continue
            return alt, issue

    result = choose(options)
    if result:
        return result, [review + " (candidate selection), previous draft " + text]
    if retry and check.prompt:
        try:
            result = choose(retry(check.prompt))
        except (RuntimeError, ValueError, IndexError, OSError):
            return best, [review + ", second pass unavailable"]
        if result:
            original = "previous draft " + text if text else "no complete first draft"
            return result, [review + " (second pass), " + original]
    return best, [review + ", unresolved"]
