"""Offline document mode. Never send text to an external service."""

import re
import unicodedata
from itertools import islice
from pathlib import Path

from corpus import DIGITS, NUMBER

END = re.compile(r"""[!?.]+["'”’)]*(?=\s|$)""")
TITLE = re.compile(r"\b(?:mr|mrs|ms|dr|prof|st|vs|e\.g|i\.e|[A-Z])\.$", re.IGNORECASE)


def segments(text):
    """Yield whitespace and sentence units independently, preserving CR/LF."""
    for line in text.splitlines(keepends=True):
        header = re.match(
            r"\s*chapter\s+(?:[IVXLCDM]+|[0-9]+)\.(?=\s|$)", line, re.IGNORECASE
        )
        start = header.end() if header else 0
        if start:
            yield from parts(line[:start])
        for m in END.finditer(line, start):
            if m[0] == "." and TITLE.search(line[max(start, m.end() - 12) : m.end()]):
                continue
            yield from parts(line[start : m.end()])
            start = m.end()
        yield from parts(line[start:])


def parts(span):
    if span.isspace():
        yield span
    elif span:
        body = span.strip()
        prefix = len(span) - len(span.lstrip())
        if prefix:
            yield span[:prefix]
        yield body
        if prefix + len(body) < len(span):
            yield span[prefix + len(body) :]


def clean_output(tokens):
    out = "".join(tokens).replace("▁", " ").strip().translate(DIGITS)
    out = re.sub(r"(?<=[ꯀ-ꯚ])\s*꯭\s*(?=[ꯀ-ꯚ])", "꯭", out)
    out = re.sub(r"\s+([꯫.,:;?!%)])", r"\1", out)
    out = re.sub(r"(?<=\d)\s*([:./])\s*(?=\d)", r"\1", out)
    return unicodedata.normalize("NFC", out)


def review(en, out):
    if not out or not re.search("[ꯀ-ꯚ]", out) or "<unk>" in out:
        return "missing translation"
    if NUMBER.findall(en) != NUMBER.findall(out.translate(DIGITS)):
        return "numbers changed"
    if re.search(r"([ꯀ-꯭]{3,} ){1}(?:\1){3}", out):
        return "repetition"
    if re.search(
        r"\b(?:not|no|never|without|cannot)\b|n['’]t\b", en, re.IGNORECASE
    ) and not re.search(r"ꯗꯦ|ꯇꯦ|ꯂꯣꯏ|ꯂꯣꯢ|ꯒꯅꯨ|ꯀꯅꯨ|ꯅꯠ|ꯗꯅ|ꯗꯕ|ꯇꯕ", out):
        return "check negative meaning"
    for cue, word in [
        (r"\bstill dark\b", "ꯃꯝ"),
        (r"\bdrew pictures\b", "ꯌꯦꯛ"),
        (r"\byesterday\b", "ꯉꯔꯥꯡ"),
        (r"\btomorrow\b", "ꯍꯌꯦꯡ"),
    ]:
        if re.search(cue, en, re.IGNORECASE) and word not in out:
            return "check meaning"
    if (
        re.search(r"\bwet\b", en, re.IGNORECASE)
        and re.search(r"\bdry\b", en, re.IGNORECASE)
        and not ("ꯀꯪ" in out and re.search("ꯁꯣꯠ|ꯆꯣꯠ", out))
    ):
        return "check contrast"
    if re.search(r"[A-Za-z]", out):
        return "check script"
    return ""


class Reader:
    def __init__(self, folder):
        import ctranslate2
        import sentencepiece
        from sacremoses import MosesPunctNormalizer, MosesTokenizer

        self.engine = ctranslate2.Translator(
            str(folder), compute_type="int8", intra_threads=3
        )
        self.spm = sentencepiece.SentencePieceProcessor(
            model_file=str(folder / "model.SRC")
        )
        self.tok = MosesTokenizer("en")
        self.norm = MosesPunctNormalizer(lang="en")

    def encode(self, en):
        text = self.tok.tokenize(self.norm.normalize(en), escape=False, return_str=True)
        return ["eng_Latn", "mni_Mtei"] + self.spm.encode(text, out_type=str)

    def translate(self, sentences):
        inputs = [self.encode(en) for en in sentences]
        if any(len(x) > 150 for x in inputs):
            raise ValueError("Split long sentences before inference")
        outputs = self.engine.translate_batch(
            inputs,
            beam_size=4,
            max_input_length=0,
            max_decoding_length=256,
            num_hypotheses=3,
            return_end_token=True,
        )
        for en, result in zip(sentences, outputs, strict=True):
            choices = []
            for hyp in result.hypotheses:
                if hyp and hyp[-1] == "</s>":
                    text = clean_output(hyp[:-1])
                    choices.append((text, review(en, text)))
            if not choices and re.search(r"[—–]", en):
                # A long repeated dialogue continuation can exhaust the decoder.
                alt = self.encode(re.sub(r"[—–]", ", ", en))
                if len(alt) <= 150:
                    retry = self.engine.translate_batch(
                        [alt],
                        beam_size=4,
                        max_input_length=0,
                        no_repeat_ngram_size=5,
                        max_decoding_length=256,
                        return_end_token=True,
                    )[0]
                    hyp = retry.hypotheses[0]
                    if hyp and hyp[-1] == "</s>":
                        text = clean_output(hyp[:-1])
                        choices.append((text, review(en, text) or "check dialogue"))
            yield next(
                (v for v in choices if not v[1]),
                choices[0] if choices else ("", "length limit"),
            )


def units(text, reader):
    """Split at word boundaries before either the tokenizer or decoder can truncate."""
    for s in segments(text):
        if s.isspace() or not re.search(r"[a-zA-Z]", s):
            yield s, ""
            continue
        split = False
        while len(s) > 600 or len(reader.encode(s)) > 150:
            words = list(re.finditer(r"\s+", s[:600]))
            if not words:
                yield s, "oversized token"
                s = ""
                break
            lo, hi = 0, len(words)
            while lo < hi:
                mid = (lo + hi) // 2
                if len(reader.encode(s[: words[mid].start()])) <= 130:
                    lo = mid + 1
                else:
                    hi = mid
            cut = next(
                (m for m in reversed(words[lo // 2 : lo]) if s[m.start() - 1] in ";:,"),
                words[max(lo - 1, 0)],
            )
            yield s[: cut.start()], "split sentence" if lo else "oversized token"
            yield cut[0], ""
            s = s[cut.end() :]
            split = True
        if s:
            yield s, "split sentence" if split else ""


def form(s):
    # Keep internal punctuation and polarity, vary only the digits.
    return NUMBER.sub("#", " ".join(s.lower().split()))


class Context:
    """Short-lived geographical context, reset for each document."""

    def __init__(self):
        self.lake = 0

    def apply(self, source, target, method):
        self.lake = max(self.lake - 1, 0)
        if re.search(r"\blake\b", source, re.IGNORECASE):
            self.lake = 8
        if re.search(r"\b(?:sea|ocean|river|coast|beach|bay)\b", source, re.IGNORECASE):
            self.lake = 0
        if method != "IndicTrans2":
            return target
        if re.search(r"\bImphal\b", source, re.IGNORECASE):
            target = re.sub("ꯏ[ꯝꯟ]ꯐꯣ?ꯜ", "ꯏꯝꯐꯥꯜ", target)
        if re.search(r"\bLoktak Lake\b", source, re.IGNORECASE):
            target = re.sub("ꯂꯣꯛꯇꯥ?ꯛ ꯂꯦꯛ", "ꯂꯣꯛꯇꯥꯛ ꯄꯥꯠ", target)
        if self.lake and re.search(r"\bthe shore\b(?! of)", source, re.IGNORECASE):
            target = re.sub("ꯁꯃꯨꯗ꯭ꯔ (?:ꯇꯣꯔꯕꯥꯟ|ꯈꯣꯡꯕꯥꯜ)", "ꯄꯥꯠ ꯃꯄꯥꯟ", target)
        return target


class Document:
    def __init__(self, work, trainer):
        import copy
        import json

        import torch

        self.trainer = trainer
        self.reader = Reader(work / "reader")
        self.network = copy.deepcopy(trainer.model).eval()
        model = work / "specialist"
        self.network.load_state_dict(
            torch.load(model / "weights.pt", map_location="cpu", weights_only=True)
        )
        self.forms = set(json.loads((model / "forms.json").read_bytes()))

    def direct(self, en):
        from evaluate import predict
        from feedback import match
        from phrasing import display_target, grammar_draft, phrase_key

        p = self.trainer
        key = phrase_key(en)
        fixed = p.db.lookup(en) or p.corrections.get(key)
        if fixed:
            return fixed, "personal"
        chapter = re.fullmatch(r"chapter\s+([IVXLCDM]+|[0-9]+)\.", en, re.IGNORECASE)
        if chapter:
            return "ꯆꯦꯞꯇꯔ " + chapter[1] + ".", "heading"
        if form(en) in self.forms:
            text = predict(self.network, p.src, p.tgt.pieces, en, guard=True)
            if not review(en, text):
                return text, "Mayek specialist"
        known = p.memory.get(match(en)) or p.phrases.get(key)
        if known:
            return display_target(en, known), "BPCC"
        rule = grammar_draft(key)
        if rule:
            return rule, "grammar"
        return None

    def stream(self, text):
        from collections import OrderedDict

        context = Context()
        cache = OrderedDict()
        it = units(text, self.reader)
        while block := list(islice(it, 48)):
            pending = []
            for s, warning in block:
                if (
                    s in cache
                    or s in pending
                    or warning == "oversized token"
                    or not re.search("[a-zA-Z]", s)
                ):
                    continue
                item = self.direct(s)
                if item:
                    cache[s] = (
                        *item,
                        "" if item[1] == "heading" else review(s, item[0]),
                    )
                else:
                    pending.append(s)
            if pending:
                for en, (out, problem) in zip(
                    pending, self.reader.translate(pending), strict=True
                ):
                    cache[en] = (out, "IndicTrans2", problem)
            for s, warning in block:
                if warning == "oversized token" or not re.search("[a-zA-Z]", s):
                    yield s, s, "copy", warning
                    continue
                out, method, problem = cache[s]
                out = context.apply(s, out, method)
                if problem in {
                    "length limit",
                    "numbers changed",
                    "missing translation",
                    "repetition",
                }:
                    out = "⟦" + s + "⟧"
                yield s, out, method, ", ".join(filter(None, [warning, problem]))
            while len(cache) > 2048:
                cache.popitem(last=False)


def translate_file(source, destination, document):
    import json
    from collections import Counter

    text = source.read_bytes().decode("utf-8-sig")
    audit = destination.with_suffix(destination.suffix + ".review.jsonl")
    counts = Counter()
    offset = 0
    with destination.open("x", encoding="utf8", newline="") as out:
        try:
            log = audit.open("x", encoding="utf8")
        except Exception:
            out.close()
            destination.unlink()
            raise
        with log:
            for en, translation, method, problem in document.stream(text):
                out.write(translation)
                if not en.isspace():
                    counts[method] += 1
                    if problem:
                        counts["flagged"] += 1
                    record = {
                        "offset": offset,
                        "source": en,
                        "draft": translation,
                        "method": method,
                        "review": problem,
                    }
                    log.write(json.dumps(record, ensure_ascii=False) + "\n")
                offset += len(en)
                if offset // 3000 != (offset - len(en)) // 3000:
                    print(f"{offset:,} / {len(text):,} characters", flush=True)
    return counts


def main():
    import argparse

    from personal import Personal

    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path, nargs="?")
    ap.add_argument("destination", type=Path, nargs="?")
    args = ap.parse_args()
    if not args.source:
        from tkinter import Tk, filedialog

        root = Tk()
        root.withdraw()
        path = filedialog.askopenfilename(
            title="Choose English text", filetypes=[("UTF-8 text", "*.txt")]
        )
        root.destroy()
        if not path:
            return
        args.source = Path(path)
    dest = args.destination or args.source.with_suffix(".mayek.txt")
    if dest.exists() or Path(str(dest) + ".review.jsonl").exists():
        raise SystemExit("Output or review log already exists. Use a new output name.")
    work = Path(__file__).resolve().parents[1] / ".work"
    p = Personal(work / "round4", work / "bpcc", work / "personal")
    try:
        # Read saved corrections, never perform training as a side effect of translation.
        from feedback import eligible
        from phrasing import phrase_key

        for event in p.db.all():
            if eligible(event["en"], event["mni"]) == "correction":
                p.corrections[phrase_key(event["en"])] = event["mni"]
        print(
            "Translating locally. Check the review file for flagged sentences.",
            flush=True,
        )
        result = translate_file(args.source, dest, Document(work, p))
        print("Saved", dest, dict(result))
    finally:
        p.db.close()


if __name__ == "__main__":
    main()
