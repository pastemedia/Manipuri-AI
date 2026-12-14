"""Offline bidirectional Bengali-script <-> Meitei Mayek draft conversion."""

import argparse
import json
import re
import subprocess
import unicodedata
from pathlib import Path

WORD = re.compile(r"[ঀ-ৣৰৱ]+")
MAYEK_WORD = re.compile(r"[ꯀ-ꯪ꯭]+")
BOTH_WORD = re.compile(r"[ঀ-ৣৰৱ]+|[ꯀ-ꯪ꯭]+")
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
    if target not in ("mayek", "bengali", "auto", "swap"):
        raise ValueError(f"Unsupported target script: {target}")
    if target == "auto":
        detected = detect_script(text)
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--lexicon", type=Path)
    parser.add_argument(
        "--to",
        choices=("mayek", "bengali", "auto", "swap"),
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
