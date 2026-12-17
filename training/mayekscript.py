"""Offline bidirectional Bengali-script <-> Meitei Mayek and Latin -> Meitei Mayek conversion."""

import argparse
import json
import re
import subprocess
import unicodedata
from pathlib import Path

WORD = re.compile(r"[ঀ-ৣৰৱ]+")
MAYEK_WORD = re.compile(r"[ꯀ-ꯪ꯭]+")
BOTH_WORD = re.compile(r"[ঀ-ৣৰৱ]+|[ꯀ-ꯪ꯭]+")
_RE_LATIN = re.compile(r"[A-Za-z0-9]+")
BASE = dict(
    zip(
        "কখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহৰৱ",
        "ꯀꯈꯒꯘꯉꯆꯆꯖꯓꯅꯇꯊꯗꯙꯅꯇꯊꯗꯙꯅꯄꯐꯕꯚꯃꯌꯔꯂꯁꯁꯁꯍꯔꯋ",
        strict=True,
    )
)
FINAL = dict(zip("কলমপনতটঙ", "ꯛꯜꯝꯞꯟꯠꯠꯡ", strict=True))
_FINAL_VALUES = frozenset(FINAL.values())
_SUFFIXES = frozenset(
    ("বা", "পা", "দা", "গী", "কি", "না", "গি", "খি", "লখি", "লে", "লি", "কনি")
)
_RE_MAYEK_OVERRIDE = re.compile(r"[ꯀ-ꯪ꯭]+")
_RE_BENG_OVERRIDE = re.compile(r"[ঀ-ৣৰৱ.ঃ]+")
SIGNS = dict(zip("ািীুূেৈোৌ", "ꯥꯤꯤꯨꯨꯦꯩꯣꯧ", strict=True))
SIGNS["ৃ"] = "꯭ꯔꯤ"
OTHER = dict(zip("অইঈউঊৎং", "ꯑꯏꯏꯎꯎꯠꯡ", strict=True))
OTHER.update({"আ": "ꯑꯥ", "এ": "ꯑꯦ", "ঐ": "ꯑꯩ", "ও": "ꯑꯣ", "ঔ": "ꯑꯧ", "ঋ": "ꯔꯤ"})
PUNCT = str.maketrans("০১২৩৪৫৬৭৮৯।॥", "꯰꯱꯲꯳꯴꯵꯶꯷꯸꯹꯫꯬")
PUNCT_TO_BENG = str.maketrans("꯰꯱꯲꯳꯴꯵꯶꯷꯸꯹꯫꯬", "০১২৩৪৫৬৭৮৯।॥")

# Meitei Mayek -> Bengali tables (inverse of the standard Meiteilon orthography).
MAYEK_BASE = dict(
    zip(
        "ꯀꯁꯂꯃꯄꯅꯆꯇꯈꯉꯊꯋꯌꯍꯎꯏꯐꯑꯒꯓꯔꯕꯖꯗꯘꯙꯚ",
        "কসলমপনচতখঙথৱযহউইফঅগঝরবজদঘধভ",
        strict=True,
    )
)
MAYEK_FINAL = dict(zip("ꯛꯜꯝꯞꯟꯠꯡꯢ", "কলমপনতংই", strict=True))
MAYEK_SIGNS = dict(zip("ꯣꯤꯥꯦꯧꯨꯩꯪ", "োিােৌুৈং", strict=True))
MAYEK_ATIYA = {"ꯥ": "আ", "ꯦ": "এ", "ꯩ": "ঐ", "ꯣ": "ও", "ꯧ": "ঔ"}
# Homorganic clusters where Manipuri Bengali writes an explicit virama (hasanta).
_CLUSTER_NEXT = {
    "ꯛ": frozenset("ꯀ"),
    "ꯜ": frozenset("ꯂ"),
    "ꯝ": frozenset("ꯄꯐꯕꯚꯃ"),
    "ꯞ": frozenset("ꯄ"),
    "ꯟ": frozenset("ꯇꯊꯗꯙꯅ"),
    "ꯠ": frozenset("ꯇ"),
}

LEXICON = {
    "ডাঃ": "ꯗꯥ.",
    "অমগী": "ꯑꯃꯒꯤ",
    "অমনা": "ꯑꯃꯅꯥ",
    "অমদা": "ꯑꯃꯗꯥ",
    "অমনি": "ꯑꯃꯅꯤ",
    "মনিপুরগী": "ꯃꯅꯤꯄꯨꯔꯒꯤ",
    "ঐ": "ꯑꯩ",
    "সিস্তেম": "ꯁꯤꯁ꯭ꯇꯦꯝ",
    "মৈতৈলোন": "ꯃꯩꯇꯩꯂꯣꯟ",
    "মণিপুর": "ꯃꯅꯤꯄꯨꯔ",
    "মনিপুর": "ꯃꯅꯤꯄꯨꯔ",
    "হায়খি": "ꯍꯥꯏꯈꯤ",
    "খংবা": "ꯈꯪꯕꯥ",
    "নং": "ꯅꯪ",
    "ফীদবেক": "ꯐꯤꯗꯕꯦꯛ",
}


def key(word):
    return unicodedata.normalize("NFC", word)


_BASE_LEXICON = {key(k): v for k, v in LEXICON.items()}
_BASE_MAYEK_LEXICON = {}
for _b, _m in LEXICON.items():
    _mk = key(_m)
    if MAYEK_WORD.fullmatch(_mk) and _mk not in _BASE_MAYEK_LEXICON:
        _BASE_MAYEK_LEXICON[_mk] = key(_b)


def detect_script(text):
    """Identify whether text contains Bengali, Meitei Mayek, both, or neither."""
    has_beng = bool(WORD.search(text))
    has_mayek = bool(MAYEK_WORD.search(text))
    if has_beng and has_mayek:
        return "mixed"
    if has_beng:
        return "bengali"
    if has_mayek:
        return "mayek"
    return "other"


def word_draft(word, flags):
    # NFC decomposes Bengali nukta letters. Fold only inside script runs.
    word = word.replace("য়", "য").replace("ড়", "র").replace("ঢ়", "র")
    out = []
    for i, c in enumerate(word):
        after = word[i + 1 :]
        if c in BASE:
            if c in FINAL and i and (not after or after.startswith("্")):
                out.append(FINAL[c])
            elif c in FINAL and i and word[i - 1] != "্" and after in _SUFFIXES:
                out.append(FINAL[c])
                flags.add("possible-suffix")
            else:
                out.append(BASE[c])
        elif c == "্" and i and word[i - 1] in BASE:
            if out[-1] not in _FINAL_VALUES:
                out.append("꯭")
        elif c in SIGNS and i and word[i - 1] in BASE:
            out.append(SIGNS[c])
        elif c in OTHER:
            if c == "ং":
                flags.add("nasal")
            out.append(OTHER[c])
        else:
            flags.add("unresolved")
            out.append(c)
    return "".join(out)


def mayek_word_draft(word, flags):
    """Convert one Meitei Mayek word to a Bengali-script Manipuri draft."""
    out = []
    n = len(word)
    i = 0
    while i < n:
        c = word[i]
        nxt = word[i + 1] if i + 1 < n else ""
        if c == "ꯑ" and nxt in MAYEK_ATIYA:
            out.append(MAYEK_ATIYA[nxt])
            i += 2
            continue
        if c in MAYEK_BASE:
            out.append(MAYEK_BASE[c])
        elif c in MAYEK_FINAL:
            if c == "ꯠ" and not nxt:
                out.append("ৎ")
            elif nxt and nxt in _CLUSTER_NEXT.get(c, ()):
                out.append(MAYEK_FINAL[c])
                out.append("্")
            else:
                out.append(MAYEK_FINAL[c])
        elif c in MAYEK_SIGNS:
            out.append(MAYEK_SIGNS[c])
        elif c == "꯭":
            out.append("্")
        else:
            flags.add("unresolved")
            out.append(c)
        i += 1
    return "".join(out)


def _build_lexicon(overrides, target):
    if target == "bengali":
        if not overrides:
            return _BASE_MAYEK_LEXICON
        lex = dict(_BASE_MAYEK_LEXICON)
        for k, v in overrides.items():
            if (
                not MAYEK_WORD.fullmatch(k)
                or not isinstance(v, str)
                or not _RE_BENG_OVERRIDE.fullmatch(v)
            ):
                raise ValueError(f"Invalid spelling override for {k}")
            lex[key(k)] = key(v)
        return lex
    if not overrides:
        return _BASE_LEXICON
    lex = dict(_BASE_LEXICON)
    for k, v in overrides.items():
        if (
            not WORD.fullmatch(k)
            or not isinstance(v, str)
            or not _RE_MAYEK_OVERRIDE.fullmatch(v)
        ):
            raise ValueError(f"Invalid spelling override for {k}")
        lex[key(k)] = v
    return lex


def convert(text, overrides=None, *, target="mayek"):
    """Convert between Bengali script and Meitei Mayek.

    target:
      - "mayek" (default): Bengali -> Meitei Mayek
      - "bengali": Meitei Mayek -> Bengali
      - "auto": detect script and convert to the other script
      - "swap": convert Bengali runs to Mayek and Mayek runs to Bengali in one pass
    """
    if target not in ("mayek", "bengali", "auto", "swap", "from-latin"):
        raise ValueError(f"Unsupported target script: {target}")
    if not text:
        return "", []
    if target == "from-latin":
        return latin_to_mayek(text), []
    if target == "auto":
        detected = detect_script(text)
        if detected == "other" and any("a" <= c <= "z" or "A" <= c <= "Z" for c in text):
            return latin_to_mayek(text), []
        target = "bengali" if detected == "mayek" else "mayek"
    flags = set()
    if target == "swap":
        lex_m = _BASE_LEXICON
        lex_b = _BASE_MAYEK_LEXICON
        if overrides:
            lex_m = dict(lex_m)
            lex_b = dict(lex_b)
            for k, v in overrides.items():
                if not isinstance(v, str):
                    raise ValueError(f"Invalid spelling override for {k}")
                if WORD.fullmatch(k) and _RE_MAYEK_OVERRIDE.fullmatch(v):
                    lex_m[key(k)] = v
                elif MAYEK_WORD.fullmatch(k) and _RE_BENG_OVERRIDE.fullmatch(v):
                    lex_b[key(k)] = key(v)
                else:
                    raise ValueError(f"Invalid spelling override for {k}")

        def swap_word(match):
            w = key(match.group())
            if MAYEK_WORD.fullmatch(w):
                return lex_b[w] if w in lex_b else mayek_word_draft(w, flags)
            return lex_m[w] if w in lex_m else word_draft(w, flags)

        return BOTH_WORD.sub(swap_word, text), sorted(flags)
    lex = _build_lexicon(overrides, target)
    if target == "bengali":

        def replace_mayek(match):
            w = key(match.group())
            return lex[w] if w in lex else mayek_word_draft(w, flags)

        return MAYEK_WORD.sub(replace_mayek, text).translate(PUNCT_TO_BENG), sorted(
            flags
        )

    def replace_beng(match):
        w = key(match.group())
        return lex[w] if w in lex else word_draft(w, flags)

    return WORD.sub(replace_beng, text).translate(PUNCT), sorted(flags)


def to_mayek(text, overrides=None):
    return convert(text, overrides, target="mayek")


def to_bengali(text, overrides=None):
    return convert(text, overrides, target="bengali")


# Rule-based Latin -> Unicode Meitei Mayek transliteration (spec v0.2.0,
# adapted from meiteilon/meitei-mayek, Apache-2.0: a = inherent vowel, aa = Anap).
# tuple: (is_vowel, as_vowel, as_consonant, can_be_lonsum, as_lonsum)
_LATIN_PHONEMES: dict[str, tuple[bool, str, str, bool, str]] = {
    "a": (True, "", "ꯑ", False, ""),
    "aa": (True, "ꯥ", "ꯑꯥ", False, ""),
    "b": (False, "", "ꯕ", False, ""),
    "bh": (False, "", "ꯚ", False, ""),
    "c": (False, "", "ꯆ", False, ""),
    "ch": (False, "", "ꯆ", False, ""),
    "chh": (False, "", "ꯆ", False, ""),
    "d": (False, "", "ꯗ", False, ""),
    "dh": (False, "", "ꯙ", False, ""),
    "e": (True, "ꯦ", "ꯑꯦ", False, ""),
    "ee": (True, "ꯤ", "ꯏ", False, ""),
    "ei": (True, "ꯩ", "ꯑꯩ", False, ""),
    "f": (False, "", "ꯐ", False, ""),
    "g": (False, "", "ꯒ", False, ""),
    "gh": (False, "", "ꯘ", False, ""),
    "h": (False, "", "ꯍ", False, ""),
    "i": (True, "ꯤ", "ꯏ", False, ""),
    "j": (False, "", "ꯖ", False, ""),
    "jh": (False, "", "ꯓ", False, ""),
    "k": (False, "", "ꯀ", True, "ꯛ"),
    "kh": (False, "", "ꯈ", False, ""),
    "l": (False, "", "ꯂ", True, "ꯜ"),
    "m": (False, "", "ꯃ", True, "ꯝ"),
    "n": (False, "", "ꯅ", True, "ꯟ"),
    "ng": (False, "ꯪ", "ꯉ", True, "ꯡ"),
    "o": (True, "ꯣ", "ꯑꯣ", False, ""),
    "oo": (True, "ꯨ", "ꯎ", False, ""),
    "ou": (True, "ꯧ", "ꯑꯧ", False, ""),
    "p": (False, "", "ꯄ", True, "ꯞ"),
    "ph": (False, "", "ꯐ", False, ""),
    "q": (False, "", "ꯀ꯭ꯋ", False, ""),
    "qu": (False, "", "ꯀ꯭ꯋ", False, ""),
    "r": (False, "", "ꯔ", False, ""),
    "s": (False, "", "ꯁ", False, ""),
    "sh": (False, "", "ꯁ", False, ""),
    "t": (False, "", "ꯇ", True, "ꯠ"),
    "th": (False, "", "ꯊ", False, ""),
    "u": (True, "ꯨ", "ꯎ", False, ""),
    "v": (False, "", "ꯚ", False, ""),
    "w": (False, "", "ꯋ", False, ""),
    "x": (False, "", "ꯀ꯭ꯁ", False, ""),
    "y": (False, "", "ꯌ", False, ""),
    "z": (False, "", "ꯖ", False, ""),
    ".": (False, "", "꯫", False, ""),
}
_LATIN_DIGITS = dict(zip("0123456789", "꯰꯱꯲꯳꯴꯵꯶꯷꯸꯹", strict=True))
_ANAP_BEFORE_VOWELS = frozenset(("i", "ee", "o", "u", "oo"))
_APUN_COMBOS = frozenset(
    (
        ("b", "r"), ("dh", "r"), ("dh", "y"), ("f", "r"), ("g", "r"), ("g", "y"),
        ("j", "r"), ("j", "y"), ("k", "w"), ("k", "y"), ("kh", "r"), ("kh", "w"),
        ("n", "y"), ("p", "r"), ("p", "y"), ("ph", "r"), ("s", "w"), ("s", "y"),
        ("sh", "w"), ("sh", "y"), ("t", "r"), ("th", "r"), ("v", "y"),
    )
)


def _should_convert_period(text: str, idx: int) -> bool:
    prev_c = text[idx - 1] if idx > 0 else ""
    next_c = text[idx + 1] if idx + 1 < len(text) else ""
    if prev_c == "." or next_c == ".":
        return False
    return not (("a" <= next_c <= "z") or ("0" <= next_c <= "9"))


def latin_to_mayek(
    text: str, *, convert_digits: bool = True, convert_period: bool = True
) -> str:
    """Transliterate Romanized Manipuri (Latin) text into Unicode Meitei Mayek."""
    norm = (text or "").lower()
    # Token entries: (key, is_vowel, as_v, as_c, can_lon, as_lon, is_num, is_unk)
    tokens: list[tuple[str, bool, str, str, bool, str, bool, bool]] = []
    prev_key = ""
    for i, ch in enumerate(norm):
        if ch == ".":
            if convert_period and _should_convert_period(norm, i):
                tokens.append((".", False, "", "꯫", False, "", False, True))
                prev_key = "."
            else:
                tokens.append((ch, False, "", ch, False, "", False, True))
                prev_key = ch
            continue
        if "0" <= ch <= "9":
            if convert_digits:
                tokens.append((ch, False, "", _LATIN_DIGITS[ch], False, "", True, False))
            else:
                tokens.append((ch, False, "", ch, False, "", False, True))
            prev_key = ch
            continue
        if not ("a" <= ch <= "z"):
            tokens.append((ch, False, "", ch, False, "", False, True))
            prev_key = ch
            continue
        combo = prev_key + ch
        if prev_key and combo in _LATIN_PHONEMES:
            spec = _LATIN_PHONEMES[combo]
            tokens[-1] = (combo, *spec, False, False)
            prev_key = combo
        elif ch in _LATIN_PHONEMES:
            spec = _LATIN_PHONEMES[ch]
            tokens.append((ch, *spec, False, False))
            prev_key = ch
        else:
            tokens.append((ch, False, "", ch, False, "", False, True))
            prev_key = ch

    # State machine: 0=NONE, 1=CONSONANT, 2=VOWEL, 3=NUNG
    # Output mode: 0=VOWEL, 1=CONSONANT, 2=LONSUM
    out: list[list[object]] = []
    state = 0
    prev_out: list[object] | None = None
    anap_tok = ("ꯥ", False, "", "ꯥ", False, "", False, False)
    apun_tok = ("꯭", False, "", "꯭", False, "", False, False)

    for tok in tokens:
        key_s, is_v, _, _, can_lon, _, is_num, is_unk = tok
        if is_unk:
            out.append([tok, 1])
            state = 0
            prev_out = None
            continue
        if is_num:
            item = [tok, 1]
            out.append(item)
            state = 0
            prev_out = item
            continue
        if state == 0:
            item = [tok, 1]
            out.append(item)
            state = 2 if is_v else 1
            prev_out = item
        elif state == 3:  # NUNG
            if is_v:
                assert prev_out is not None
                prev_out[1] = 1
                item = [tok, 0]
                out.append(item)
                state = 2
                prev_out = item
            else:
                item = [tok, 1]
                out.append(item)
                state = 1
                prev_out = item
        elif state == 1:  # CONSONANT
            assert prev_out is not None
            prev_tok = prev_out[0]
            if is_v:
                if prev_out[1] == 2:
                    prev_out[1] = 1
                item = [tok, 0]
                out.append(item)
                state = 2
                prev_out = item
            elif key_s == "ng":
                item = [tok, 0]
                out.append(item)
                state = 3
                prev_out = item
            elif (prev_tok[0], key_s) in _APUN_COMBOS:  # type: ignore[index]
                if prev_out[1] == 2:
                    prev_out[1] = 1
                out.append([apun_tok, 1])
                item = [tok, 1]
                out.append(item)
                state = 1
                prev_out = item
            else:
                mode = 2 if (can_lon and prev_out[1] != 2) else 1
                item = [tok, mode]
                out.append(item)
                state = 1
                prev_out = item
        else:  # VOWEL
            assert prev_out is not None
            prev_tok = prev_out[0]
            if is_v:
                if prev_tok[0] == "a" and prev_out[1] == 0 and key_s in _ANAP_BEFORE_VOWELS:  # type: ignore[index]
                    out.append([anap_tok, 1])
                item = [tok, 1]
                out.append(item)
                state = 1
                prev_out = item
            elif key_s == "ng" and prev_tok[0] == "a":  # type: ignore[index]
                item = [tok, 0]
                out.append(item)
                state = 3
                prev_out = item
            else:
                item = [tok, 2 if can_lon else 1]
                out.append(item)
                state = 1
                prev_out = item

    pieces: list[str] = []
    for tok, mode in out:
        # tok = (key, is_v, as_v, as_c, can_lon, as_lon, is_num, is_unk)
        if mode == 0:
            pieces.append(tok[2])  # type: ignore[index,arg-type]
        elif mode == 2:
            pieces.append(tok[5])  # type: ignore[index,arg-type]
        else:
            pieces.append(tok[3])  # type: ignore[index,arg-type]
    return "".join(pieces)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--lexicon", type=Path)
    parser.add_argument(
        "--to",
        choices=("mayek", "bengali", "auto", "swap", "from-latin"),
        default="mayek",
        help="Target script (default: mayek)",
    )
    args = parser.parse_args()
    lex = json.loads(args.lexicon.read_text(encoding="utf8")) if args.lexicon else {}
    if args.source.suffix.lower() == ".pdf":
        text = subprocess.check_output(
            ["pdftotext", "-enc", "UTF-8", str(args.source.resolve()), "-"]
        ).decode()
    else:
        text = args.source.read_text(encoding="utf-8-sig")
    matcher = (
        WORD
        if args.to == "mayek"
        else MAYEK_WORD
        if args.to == "bengali"
        else _RE_LATIN
        if args.to == "from-latin"
        else BOTH_WORD
    )
    if not matcher.search(text):
        parser.error("No convertible Manipuri script text found. Scanned pages require OCR.")
    pages = text.removesuffix("\f").split("\f")
    results = [convert(page, lex, target=args.to) for page in pages]
    args.output.mkdir(parents=True, exist_ok=False)
    with (args.output / "review.jsonl").open("w", encoding="utf8") as f:
        for i, (source, (draft, flags)) in enumerate(zip(pages, results), 1):
            if not matcher.search(source):
                flags.append("no-source-script")
            row = {
                "page": i,
                "source": source,
                "draft": draft,
                "flags": flags,
                "status": "needs_review",
            }
            print(json.dumps(row, ensure_ascii=False), file=f)
    (args.output / "draft.txt").write_text(
        "\f".join(d for d, _ in results), encoding="utf8"
    )
    print(len(results), "pages for review")


if __name__ == "__main__":
    main()
