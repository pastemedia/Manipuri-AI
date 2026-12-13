"""Offline, explicit register selection. No passage data is read at runtime."""

import re
from pathlib import Path

from reader import BLOCKED, Reader, document_review
from reader_update import load_engine

LABELS = {
    "medical": "Medical · clinical notes and patient information",
    "administrative": "Administrative · notices, orders and letters",
    "academic": "Academic · tests and exam papers",
    "general": "General · everyday text",
    "news": "News · reports and headlines",
    "magazine": "Magazine · features and interviews",
    "poetry": "Poetry · one verse line per input line",
    "prose": "Prose · narrative and dialogue",
}


def choose_style(root, folder):
    return choose_reader(root, folder, LABELS, "general", "Document translation")


def choose_reader(root, folder, choices, default, title):
    from tkinter import StringVar, Toplevel, ttk

    dialog = Toplevel(root)
    dialog.title("Mayek  /  " + title)
    dialog.resizable(False, False)
    panel = ttk.Frame(dialog, padding=22)
    panel.pack()
    style = StringVar(dialog, value=default)
    result = []
    ttk.Label(
        panel, text="Choose the kind of writing", font=("Segoe UI", 12, "bold")
    ).pack(anchor="w", pady=(0, 10))
    for key, label in choices.items():
        if key == "general" or (folder / (key + ".delta")).is_file():
            ttk.Radiobutton(panel, text=label, value=key, variable=style).pack(
                anchor="w", pady=4
            )

    def ok(*_):
        result.append(style.get())
        dialog.destroy()

    buttons = ttk.Frame(panel)
    buttons.pack(fill="x", pady=(18, 0))
    ttk.Button(buttons, text="Translate", command=ok).pack(side="right")
    ttk.Button(buttons, text="Cancel", command=dialog.destroy).pack(
        side="right", padx=8
    )
    dialog.bind("<Return>", ok)
    dialog.bind("<Escape>", lambda e: dialog.destroy())
    dialog.wait_window()
    return result[0] if result else None


def verse_lines(text):
    from reader import parts

    for line in text.splitlines(keepends=True):
        yield from parts(line)


def polish(source, text, style):
    # Limit typography changes to neural output and leave user corrections untouched.
    text = re.sub(r"(?<=[ꯀ-ꯢ])\s*꯭\s*(?=[ꯀ-ꯢ])", "꯭", text)
    text = re.sub(r"(?<=[ꯛ-ꯢ])꯭(?=[ꯀ-ꯚ])", "", text)
    if source.count("“") == source.count("”") == 1 and text.count('"') == 2:
        left, inner, right = text.split('"')
        text = left + "“" + inner.strip() + "”" + right
    if style == "academic":
        from exam import phrase

        text = phrase(source, text)
    if style == "poetry" and not source.endswith((".", "?", "!", "”", '"', "…")):
        text = text.rstrip("꯫.")
    return text


DAYS = {
    "monday": "ꯅꯤꯡꯊꯧꯀꯥꯕ",
    "tuesday": "ꯂꯩꯕꯥꯛꯄꯣꯛꯄ",
    "wednesday": "ꯌꯨꯝꯁꯀ[ꯩꯦ]ꯁ",
    "thursday": "ꯁꯒꯣꯜꯁꯦꯟ",
    "friday": "ꯏꯔꯥꯏ",
    "saturday": "ꯊꯥꯡꯖ",
    "sunday": "ꯅꯣꯡꯃꯥꯏꯖꯤꯡ",
}
PLACES = {"imphal": "ꯏ[ꯝꯟ]ꯐ[ꯣꯥ]?ꯜ", "thoubal": "ꯊꯧꯕꯥ?ꯜ", "manipur": "ꯃꯅꯤꯄꯨꯔ(?!ꯤ)"}


def facts(en, out):
    words = set(re.findall("[a-z]+", en.lower()))
    warning = ""
    for terms in (DAYS, PLACES):
        expected = words.intersection(terms)
        if not expected:
            continue
        found = {
            key
            for key, pattern in terms.items()
            if re.search(r"(?<![ꯀ-꯭])" + pattern, out)
        }
        if expected - found:
            if found - expected:
                return "place or weekday changed"
            warning = "check place or weekday"
    return warning


def inspect(en, out, issue, style):
    issue = document_review(en, out, issue)
    if issue in BLOCKED:
        return issue
    if style == "medical":
        from clinical import meaning as medical_meaning

        issue = medical_meaning(en, out, issue)
        if issue in BLOCKED:
            return issue
    if style == "administrative":
        from administration import inspect as inspect_admin

        issue = inspect_admin(en, out, issue)
        if issue in BLOCKED:
            return issue
    if style == "academic":
        from exam import meaning

        issue = meaning(en, out, issue)
        if issue in BLOCKED:
            return issue
    # Distinguish unambiguous parent swaps from possible paraphrases. If
    # both roles occur the comparison cannot resolve their individual actions.
    parents = set(re.findall(r"\b(father|mother)\b", en.lower()))
    if len(parents) == 1:
        terms = {"father": "[ꯏꯃꯑ]ꯄꯥ", "mother": "[ꯏꯃꯑ]ꯃꯥ"}
        expected = parents.pop()
        if not re.search(r"(?<![ꯀ-꯭])" + terms.pop(expected), out):
            if re.search(r"(?<![ꯀ-꯭])" + next(iter(terms.values())), out):
                return "parent changed"
            if not issue:
                issue = "verify family relationship"
    detail = facts(en, out)
    if detail:
        return detail
    # A negative incompletive can be expressed by -dri / -tri.
    if (
        issue == "check negative meaning"
        and re.search(r"\b(?:not yet|(?:has|have|had) not)\b", en, re.IGNORECASE)
        and re.search("(?:ꯗ|ꯇ)꯭ꯔꯤ", out)
    ):
        issue = ""
    if (
        issue == "check negative meaning"
        and re.search(r"\bwill not\b", en, re.IGNORECASE)
        and "ꯔꯣꯏ" in out
    ):
        issue = ""
    if issue:
        return issue
    if re.search(r"\b(?:elder|older) brother\b", en, re.IGNORECASE) and not re.search(
        "[ꯃꯏꯑ]ꯆꯤꯟ|ꯏꯕꯨꯡ", out
    ):
        return "verify family relationship"
    if re.search(r"\bstill missing\b", en, re.IGNORECASE) and "ꯃꯥꯡꯗ꯭ꯔꯤ" in out:
        return "check missing versus found"
    if re.search(r"\bmidnight\b", en, re.IGNORECASE) and "ꯅꯣꯡꯌꯥꯏ" not in out:
        return "verify time of night"
    if re.search(
        r"\b(?:has|have) been .+ for \d+ years\b", en, re.IGNORECASE
    ) and re.search(r"ꯆꯍꯤ\s*\d+\s*ꯁꯨꯔꯛꯄꯗ", out):
        return "verify duration versus age"
    if (
        re.search(r"\bbuckets?\b", en, re.IGNORECASE)
        and "ꯊꯨꯝꯒꯣꯛ" in out
        and not re.search(r"\bbaskets?\b", en, re.IGNORECASE)
    ):
        return "verify container"
    if re.search(r"\bsky\b", en, re.IGNORECASE) and not re.search(
        "ꯑꯇꯤꯌꯥ|ꯅꯣꯡꯃꯥꯏ|ꯑꯇꯤꯡ", out
    ):
        return "verify sky imagery"
    if (
        re.search(r"\byour\b", en, re.IGNORECASE)
        and "ꯅꯉꯣꯟꯗꯒꯤ" in out
        and "ꯅꯪꯒꯤ" not in out
        and not re.search(r"\bfrom you\b", en, re.IGNORECASE)
    ):
        return "verify possession"
    if re.search(r"\bin silence\b", en, re.IGNORECASE) and "ꯆꯤꯊꯤ" in out:
        return "verify silence"
    if style != "poetry" and re.search(r"(?<![ꯀ-꯭])([ꯀ-꯭]{5,})\s+\1(?![ꯀ-꯭])", out):
        return "verify repeated word"
    if re.search(
        r"\b(?:said|says|according to|told reporters)\b", en, re.IGNORECASE
    ) and not re.search("ꯍꯥꯏ|ꯄꯥꯎꯈꯨꯝ|ꯐꯣꯡꯗꯣꯛ|ꯇꯥꯛ", out):
        return "verify attribution"
    if re.search(r"\basked\b", en, re.IGNORECASE) and "?" in en and "ꯍꯪ" not in out:
        return "verify speaker"
    if ("?" in en) != ("?" in out):
        return "verify question"
    if re.search(r"\bfor (?:more than )?\d+ years\b", en, re.IGNORECASE) and re.search(
        r"ꯆꯍꯤ\s*\d+\s*ꯗꯒꯤ", out
    ):
        return "verify duration versus age"
    if en.count("“") + en.count("”") + en.count('"') != sum(
        out.count(c) for c in '“”"'
    ):
        return "verify quotation"
    if (
        style == "poetry"
        and re.search(r"\byou(?:r|rs)?\b", en, re.IGNORECASE)
        and ("ꯑꯗꯣꯝ" in out or "ꯅꯍꯥꯛ" in out)
    ):
        return "verify poetic address"
    if (
        re.search(r"\bborrow(?:ed|ing|s)?\b", en, re.IGNORECASE)
        and re.search("ꯍꯟ(?:ꯗꯣꯛ)?ꯈꯤ", out)
        and "ꯂꯧ" not in out
    ):
        return "verify borrowing versus returning"
    if re.search(r"\bdrew\b", en, re.IGNORECASE) and "ꯗ꯭ꯔꯥꯎ" in out:
        return "check sense of drew"
    if re.search(r"\bcrying\b", en, re.IGNORECASE) and "ꯁꯥꯎ" in out and "ꯀꯞ" not in out:
        return "verify crying versus anger"
    return ""


class GenreReader(Reader):
    def __init__(self, folder, style):
        if style not in LABELS or style == "general":
            raise ValueError("Choose a supported document genre")
        super().__init__(folder)
        self.genre = style
        if not Path(folder, style + ".delta").is_file():
            raise FileNotFoundError(f"This kit does not include the {style} model")
        self.updated = load_engine(folder, style)
        self.selected = set()

    def rank(self, en, pair):
        issue = inspect(en, *pair, self.genre)
        return 2 if issue in BLOCKED else int(bool(issue))

    def translate(self, sentences):
        # Compare against the general decoder only for flagged units. Do not
        # reload the previous everyday adapter or override saved corrections.
        results = list(self.decode(sentences, self.updated))
        self.selected = set(sentences)
        flagged = [
            i
            for i, (en, pair) in enumerate(zip(sentences, results, strict=True))
            if self.rank(en, pair)
        ]
        if flagged:
            other = self.decode([sentences[i] for i in flagged], self.engine)
            for i, pair in zip(flagged, other, strict=True):
                en = sentences[i]
                if self.rank(en, pair) < self.rank(en, results[i]):
                    results[i] = pair
                    self.selected.discard(en)
        yield from results
