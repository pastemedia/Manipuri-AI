"""Translate locally using the Mayek everyday lessons decoder. No profile is loaded."""

import argparse
import os
import re
from pathlib import Path

import reader
from reader_update import load_engine

WORK = Path(__file__).resolve().parents[1] / ".work"
NUMBERS = {
    "zero": (0, "ꯐꯨꯟ"),
    "one": (1, "ꯑꯃꯥ"),
    "two": (2, "ꯑꯅꯤ"),
    "three": (3, "ꯑꯍꯨꯝ"),
    "four": (4, "ꯃꯔꯤ"),
    "five": (5, "ꯃꯉꯥ"),
    "six": (6, "ꯇꯔꯨꯛ"),
    "seven": (7, "ꯇꯔꯦꯠ"),
    "eight": (8, "ꯅꯤꯄꯥꯟ"),
    "nine": (9, "ꯃꯥꯄꯟ"),
    "ten": (10, "ꯇꯔꯥ"),
    "eleven": (11, "ꯇꯔꯥꯃꯥꯊꯣꯏ"),
    "twelve": (12, "ꯇꯔꯥꯅꯤꯊꯣꯏ"),
    "thirteen": (13, "ꯇꯔꯥꯍꯨꯝꯗꯣꯏ"),
    "fourteen": (14, "ꯇꯔꯥꯃꯔꯤ"),
    "fifteen": (15, "ꯇꯔꯥꯃꯉꯥ"),
    "twenty": (20, "ꯀꯨꯟ"),
    "thirty": (30, "ꯀꯨꯟꯊ꯭ꯔꯥ"),
    "forty": (40, "ꯅꯤꯐꯨ"),
    "fifty": (50, "ꯌꯥꯡꯈꯩ"),
    "sixty": (60, "ꯍꯨꯝꯐꯨ"),
    "seventy": (70, "ꯍꯨꯝꯐꯨꯇꯔꯥ"),
    "eighty": (80, "ꯃꯔꯤꯐꯨ"),
    "ninety": (90, "ꯃꯔꯤꯐꯨꯇꯔꯥ"),
    "one hundred": (100, "ꯆꯥꯃꯥ"),
    "one thousand": (1000, "ꯂꯤꯁꯤꯡ ꯑꯃꯥ"),
}

EXPECTED = {name: form for name, (_, form) in NUMBERS.items()}
NUMBER_WORDS = {value: form for value, form in NUMBERS.values()}
NUMBER_WORDS.update({110: "ꯆꯥꯃꯥ ꯇꯔꯥ", 150: "ꯆꯥꯃꯥ ꯌꯥꯡꯈꯩ"})
DAYS = {
    "sunday": "ꯅꯣꯡꯃꯥꯏꯖꯤꯡ",
    "monday": "ꯅꯤꯡꯊꯧꯀꯥꯕꯥ",
    "tuesday": "ꯂꯩꯄꯥꯛꯄꯣꯛꯄꯥ",
    "wednesday": "ꯌꯨꯝꯁꯀꯩꯁꯥ",
    "thursday": "ꯁꯒꯣꯜꯁꯦꯟ",
    "friday": "ꯏꯔꯥꯏ",
    "saturday": "ꯊꯥꯡꯖ",
}
AMOUNT = re.compile(
    r"\b(" + "|".join(sorted(EXPECTED, key=len, reverse=True)) + r")[- ]rupees?\b"
)
WEEKDAY = re.compile(r"\b(" + "|".join(DAYS) + r")\b")
DIGITAL_HOUR = re.compile(r"(?:it is|it's) ([1-9]|1[0-2]) o'clock[.!]?")
HOUR = r"(" + "|".join((k for k, (n, _) in NUMBERS.items() if 1 <= n <= 12)) + r")"
CLOCK = re.compile(
    r"(?:it is |it's )?(?:half past "
    + HOUR
    + "|"
    + HOUR
    + r" o'clock|("
    + "|".join((k for k, (n, _) in NUMBERS.items() if 1 <= n < 60))
    + r") minutes (past|to) "
    + HOUR
    + r")(?: in the morning)?[.!]?"
)
DIGITS = str.maketrans("0123456789", "꯰꯱꯲꯳꯴꯵꯶꯷꯸꯹")
_RE_RUPEE_AMOUNT = re.compile(r"ꯂꯨꯄꯥ\s+([^,꯫.?!()]+)")
_RE_EN_RUPEES = re.compile(r"\b[0-9]+\s+rupees?\b")
_RE_PRICE_PAIR = re.compile(r"ꯂꯨꯄꯥ\s+([ꯀ-꯭ ]+?)\s+\(?\s*([0-9]+)\b")
_RE_PRICE_RULE = re.compile(r"(the total|one bunch) is ([a-z ]+|[0-9]+) rupees[.]?")
_NUMBER_WORD_SET = frozenset(NUMBER_WORDS.values())


def inspect(source, text):
    """Conservative flags only. Never fill missing content from an answer key."""
    s = " ".join(source.lower().replace("’", "'").split())
    text = text.translate(reader.DIGITS)
    hour = DIGITAL_HOUR.fullmatch(s)
    if hour:
        # A correct digit with a contradictory word in parentheses is unsafe.
        word = NUMBER_WORDS[int(hour[1])]
        if not re.fullmatch(rf"ꯄꯨꯡ {hour[1]}(?:\s*\(\s*{word}\s*\))? ꯇꯥꯔꯦ[꯫.!]?", text):
            return "verify clock digits and wording"
    for day in WEEKDAY.findall(s):
        if DAYS[day] not in text:
            return "verify weekday"
    expected = AMOUNT.findall(s)
    if expected:
        amounts = _RE_RUPEE_AMOUNT.findall(text)
        if len(expected) != len(amounts):
            return "verify rupee amount"
        for name, amount in zip(expected, amounts):
            if not re.match(
                re.escape(EXPECTED[name]) + r"(?:ꯅꯤ)?(?=\s|$)", amount.strip()
            ):
                return "verify rupee amount"
    if _RE_EN_RUPEES.search(s):
        # A price can appear twice in the target, as a word followed by digits.
        # Check that the word agrees with the number even if digit order is intact.
        for word, value in _RE_PRICE_PAIR.findall(text):
            if word.strip() in _NUMBER_WORD_SET and int(value) not in NUMBER_WORDS:
                return "verify price words against digits"
            if int(value) in NUMBER_WORDS and word.strip() != NUMBER_WORDS[int(value)]:
                return "verify price words against digits"
    clock = CLOCK.fullmatch(s)
    if clock:
        half, hour, n, direction, h = clock.groups()
        wanted = EXPECTED[half or hour or h]
        if not re.search("ꯄꯨꯡ " + wanted + r"(?=\s|ꯅꯤ|[꯫.!]|$)", text):
            return "verify clock hour"
        if half and "ꯃꯈꯥꯏ" not in text:
            return "verify half hour"
        if n and (
            not re.search("ꯃꯤꯅꯤꯠ " + EXPECTED[n] + r"(?=\s|[꯫.!]|$)", text)
            or ("ꯋꯥꯠꯂꯤ" if direction == "to" else "ꯇꯥꯗꯨꯅꯥ") not in text
        ):
            return "verify minutes and direction"
    return ""


def structured_retry(source):
    """Compose only complete, unambiguous worded forms for prices and minutes."""
    s = " ".join(source.lower().replace("’", "'").split())
    hour = DIGITAL_HOUR.fullmatch(s)
    if hour:
        return f"ꯄꯨꯡ {hour[1]} ({NUMBER_WORDS[int(hour[1])]}) ꯇꯥꯔꯦ꯫"
    clock = CLOCK.fullmatch(s)
    if clock:
        _, _, n, direction, h = clock.groups()
        if n and not s.startswith(("it is ", "it's ")):
            prefix = "ꯑꯌꯨꯛ " if "in the morning" in s else ""
            stem = prefix + "ꯄꯨꯡ " + EXPECTED[h]
            if direction == "to":
                return stem + " ꯇꯥꯕꯥ ꯃꯤꯅꯤꯠ " + EXPECTED[n] + " ꯋꯥꯠꯂꯤ"
            return stem + " ꯇꯥꯗꯨꯅꯥ ꯃꯤꯅꯤꯠ " + EXPECTED[n]
    price = _RE_PRICE_RULE.fullmatch(s)
    if price and (price[2].isdigit() or price[2] in EXPECTED):
        amount = "ꯂꯨꯄꯥ " + EXPECTED.get(price[2], price[2])
        if price[1] == "one bunch":
            return "ꯃꯄꯨꯟ ꯑꯃꯗꯥ " + amount + " ꯅꯤ꯫"
        return "ꯄꯨꯟꯅꯥ " + amount + " ꯇꯥꯔꯦ꯫"
    return ""


class LessonReader(reader.Reader):
    """Use the trained decoder and rank complete beams with the lesson checks."""

    def __init__(self, folder, model="lessons"):
        import sentencepiece
        from sacremoses import MosesPunctNormalizer, MosesTokenizer

        self.folder = folder
        self.adapted = set()
        self.has_update = False
        self.spm = sentencepiece.SentencePieceProcessor(
            model_file=str(folder / "model.SRC")
        )
        self.tok = MosesTokenizer("en")
        self.norm = MosesPunctNormalizer(lang="en")
        threads = min(3, max(1, (os.cpu_count() or 3) - 1))
        self.engine = load_engine(folder, model, threads=threads)
        self.updated = self.engine

    @staticmethod
    def rank(en, pair):
        issue = reader.severity(en, pair)
        return (issue == 2, bool(inspect(en, pair[0])), issue)


class Everyday(reader.Document):
    def __init__(self, folder):
        self.reader = LessonReader(folder)
        self.parent = None
        self.retries = {}

    def direct(self, en):
        # No phrase memory, saved corrections or label lookup.
        return None

    def stream(self, text):
        for en, t, method, problem in self.plain_stream(text):
            if method.startswith("IndicTrans2"):
                method = "Mayek lessons"
                if not t.startswith("⟦"):
                    check = inspect(en, t)
                else:
                    check = ""
                proposal = (
                    structured_retry(en)
                    if (check and not problem) or problem == "numbers changed"
                    else ""
                )
                if (
                    proposal
                    and not inspect(en, proposal)
                    and not reader.review(en, proposal)
                ):
                    t = proposal
                    method = "Mayek lesson rule"
                    problem = "verify rule-generated wording, initial flag: " + (
                        check or problem
                    )
                elif check or problem == "numbers changed":
                    issue = check or problem
                    if en not in self.retries:
                        if self.parent is None:
                            self.parent = load_engine(self.reader.folder)
                        alt, why = next(self.reader.decode([en], self.parent))
                        if len(self.retries) >= 2048:
                            self.retries.pop(next(iter(self.retries)))
                        self.retries[en] = (alt, reader.document_review(en, alt, why))
                    other, warning = self.retries[en]
                    if other and not warning and not inspect(en, other):
                        t = reader.finish_script(other)
                        method = "Mayek parent retry"
                        problem = "review fallback, initial flag: " + issue
                    else:
                        t = "⟦" + en + "⟧"
                        problem = "needs translation, " + issue
                if not t.startswith("⟦"):
                    t = t.replace("( ", "(").translate(DIGITS)
            yield en, t, method, problem


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path, nargs="?")
    ap.add_argument("destination", type=Path, nargs="?")
    args = ap.parse_args()
    if not args.source:
        from tkinter import Tk, filedialog

        root = Tk()
        root.withdraw()
        path = filedialog.askopenfilename(
            title="Choose English text for Mayek Lessons",
            filetypes=[("UTF-8 plain text", "*.txt")],
        )
        root.destroy()
        if not path:
            return
        args.source = Path(path)
    dest = args.destination or args.source.with_suffix(".lessons.txt")
    if dest.exists() or Path(str(dest) + ".review.jsonl").exists():
        raise SystemExit("Choose an unused output name. No files changed.")
    doc = Everyday(WORK / "reader")
    counts = reader.translate_file(args.source, dest, doc)
    print("Saved", dest, dict(counts))
    print("Check the adjacent review log, amounts, times, names and negative meanings.")
    print("Text inside double brackets still needs translation.")


if __name__ == "__main__":
    main()
