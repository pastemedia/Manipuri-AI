"""Offline Bengali-script Meiteilon to Meitei Mayek draft conversion."""

import argparse
import json
import re
import subprocess
import unicodedata
from pathlib import Path

WORD = re.compile(r"[ঀ-ৣৰৱ]+")
BASE = dict(
    zip(
        "কখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহৰৱ",
        "ꯀꯈꯒꯘꯉꯆꯆꯖꯓꯅꯇꯊꯗꯙꯅꯇꯊꯗꯙꯅꯄꯐꯕꯚꯃꯌꯔꯂꯁꯁꯁꯍꯔꯋ",
        strict=True,
    )
)
FINAL = dict(zip("কলমপনতটঙ", "ꯛꯜꯝꯞꯟꯠꯠꯡ", strict=True))
SIGNS = dict(zip("ািীুূেৈোৌ", "ꯥꯤꯤꯨꯨꯦꯩꯣꯧ", strict=True))
OTHER = dict(zip("অইঈউঊৎং", "ꯑꯏꯏꯎꯎꯠꯡ", strict=True))
OTHER.update({"আ": "ꯑꯥ", "এ": "ꯑꯦ", "ঐ": "ꯑꯩ", "ও": "ꯑꯣ", "ঔ": "ꯑꯧ", "ঋ": "ꯔꯤ"})
PUNCT = str.maketrans("০১২৩৪৫৬৭৮৯।॥", "꯰꯱꯲꯳꯴꯵꯶꯷꯸꯹꯫꯬")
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


def word_draft(word, flags):
    # NFC decomposes Bengali nukta letters. Fold only inside script runs.
    word = word.replace("য়", "য").replace("ড়", "র").replace("ঢ়", "র")
    out = []
    for i, c in enumerate(word):
        after = word[i + 1 :]
        if c in BASE:
            if c in FINAL and i and (not after or after.startswith("্")):
                out.append(FINAL[c])
            elif (
                c in FINAL
                and i
                and word[i - 1] != "্"
                and after
                in (
                    "বা",
                    "পা",
                    "দা",
                    "গী",
                    "কি",
                    "না",
                    "গি",
                    "খি",
                    "লখি",
                    "লে",
                    "লি",
                    "কনি",
                )
            ):
                out.append(FINAL[c])
                flags.add("possible-suffix")
            else:
                out.append(BASE[c])
        elif c == "্" and i and word[i - 1] in BASE:
            if out[-1] not in FINAL.values():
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


def convert(text, overrides=None):
    lex = {key(k): v for k, v in LEXICON.items()}
    for k, v in (overrides or {}).items():
        if (
            not WORD.fullmatch(k)
            or not isinstance(v, str)
            or not re.fullmatch("[ꯀ-꯭]+", v)
        ):
            raise ValueError(f"Invalid spelling override for {k}")
        lex[key(k)] = v
    flags = set()

    def replace(match):
        w = key(match.group())
        return lex[w] if w in lex else word_draft(w, flags)

    return WORD.sub(replace, text).translate(PUNCT), sorted(flags)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--lexicon", type=Path)
    args = parser.parse_args()
    lex = json.loads(args.lexicon.read_text(encoding="utf8")) if args.lexicon else {}
    if args.source.suffix.lower() == ".pdf":
        text = subprocess.check_output(
            ["pdftotext", "-enc", "UTF-8", str(args.source.resolve()), "-"]
        ).decode()
    else:
        text = args.source.read_text(encoding="utf-8-sig")
    if not WORD.search(text):
        parser.error("No Bengali-script text found. Scanned pages require OCR.")
    pages = text.removesuffix("\f").split("\f")
    results = [convert(page, lex) for page in pages]
    args.output.mkdir(parents=True, exist_ok=False)
    with (args.output / "review.jsonl").open("w", encoding="utf8") as f:
        for i, (source, (draft, flags)) in enumerate(zip(pages, results), 1):
            if not WORD.search(source):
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
