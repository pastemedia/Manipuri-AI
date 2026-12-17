"""Offline document mode. Never send text to an external service."""

import re
import unicodedata
from itertools import islice
from pathlib import Path

import mayekverify
from corpus import DIGITS, NUMBER

END = re.compile(r"""[!?.]+["'”’)]*(?=\s|$)""")
TITLE = re.compile(r"\b(?:mr|mrs|ms|dr|prof|st|vs|e\.g|i\.e|[A-Z])\.$", re.IGNORECASE)


def segments(text, dialogue=False):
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
            if (
                dialogue
                and re.search(r'[”"’]$', m[0])
                and re.match(
                    r"\s+(?:he|she|I|they|we|the [a-z]+|my [a-z]+|[A-Z][a-z]+)\s+(?:asked|said|replied|whispered|cried|called|shouted|added|answered)\b",
                    line[m.end() :],
                )
            ):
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


_RE_APUN_CLEAN = re.compile(r"(?<=[ꯀ-ꯚ])\s*꯭\s*(?=[ꯀ-ꯚ])")
_RE_PUNCT_SPACE = re.compile(r"\s+([꯫.,:;?!%)])")
_RE_NUM_SEP = re.compile(r"(?<=\d)\s*([:./])\s*(?=\d)")
_RE_HAS_MAYEK = re.compile(r"[ꯀ-ꯚ]")
_RE_REP = re.compile(r"([ꯀ-꯭]{3,} ){1}(?:\1){3}")
_RE_EN_NEG = re.compile(r"\b(?:not|no|never|without|cannot)\b|n['’]t\b", re.IGNORECASE)
_RE_MNI_NEG = re.compile(r"ꯗꯦ|ꯇꯦ|ꯂꯣꯏ|ꯂꯣꯢ|ꯒꯅꯨ|ꯀꯅꯨ|ꯅꯠ|ꯗꯅ|ꯗꯕ|ꯇꯕ")
_RE_HAS_ASCII = re.compile(r"[A-Za-z]")
_RE_APUN_FINISH = re.compile(r"(?<=[ꯀ-ꯚ])\s*꯭\s*(?=[ꯛ-ꯢ])")
_REVIEW_CUES = tuple(
    (re.compile(cue, re.IGNORECASE), word)
    for cue, word in (
        (r"\bstill dark\b", "ꯃꯝ"),
        (r"\bdrew pictures\b", "ꯌꯦꯛ"),
        (r"\byesterday\b", "ꯉꯔꯥꯡ"),
        (r"\btomorrow\b", "ꯍꯌꯦꯡ"),
    )
)
_RE_WET = re.compile(r"\bwet\b", re.IGNORECASE)
_RE_DRY = re.compile(r"\bdry\b", re.IGNORECASE)
_RE_WET_MNI = re.compile("ꯁꯣꯠ|ꯆꯣꯠ")


def clean_output(tokens):
    out = "".join(tokens).replace("▁", " ").strip().translate(DIGITS)
    out = _RE_APUN_CLEAN.sub("꯭", out)
    out = _RE_PUNCT_SPACE.sub(r"\1", out)
    out = _RE_NUM_SEP.sub(r"\1", out)
    return unicodedata.normalize("NFC", out)


def review(en, out):
    if not out or not _RE_HAS_MAYEK.search(out) or "<unk>" in out:
        return "missing translation"
    if NUMBER.findall(en) != NUMBER.findall(out.translate(DIGITS)):
        return "numbers changed"
    if _RE_REP.search(out):
        return "repetition"
    if _RE_EN_NEG.search(en) and not _RE_MNI_NEG.search(out):
        return "check negative meaning"
    for cue, word in _REVIEW_CUES:
        if cue.search(en) and word not in out:
            return "check meaning"
    if (
        _RE_WET.search(en)
        and _RE_DRY.search(en)
        and not ("ꯀꯪ" in out and _RE_WET_MNI.search(out))
    ):
        return "check contrast"
    if _RE_HAS_ASCII.search(out):
        return "check script"
    return ""


# Named dates can legitimately move the year in front of the month in Mayek.
# Never excuse a reordered amount, range, or ambiguous numeric date.
MONTHS = {
    "january": "ꯖꯥꯅꯨꯋꯥꯔꯤ",
    "february": "ꯐꯦꯕ꯭?ꯔꯨꯋꯥꯔꯤ",
    "march": "ꯃꯥꯔꯆ",
    "april": "ꯑꯦꯄ꯭?ꯔꯤꯜ",
    "may": "ꯃꯦ",
    "june": "ꯖꯨꯟ",
    "july": "ꯖꯨꯂꯥꯏ",
    "august": "ꯑꯣꯒꯁ꯭?ꯇ",
    "september": "ꯁꯦꯞꯇꯦꯝꯕꯔ",
    "october": "ꯑꯣꯛꯇꯣꯕꯔ",
    "november": "ꯅꯕꯦꯝꯕꯔ",
    "december": "ꯗꯤꯁꯦꯝꯕꯔ",
}
MONTH = "(?:" + "|".join(MONTHS) + ")"
DATE = re.compile(
    rf"\b(?:({MONTH}) (\d{{1,2}})|(\d{{1,2}})(?:st|nd|rd|th)? ({MONTH})),? (\d{{4}})\b",
    re.IGNORECASE,
)


def date_order(en, out):
    """Only a single complete calendar date with the same day, month and year."""
    from datetime import date

    m = DATE.search(en)
    if not m:
        return False
    month = (m[1] or m[4]).lower()
    day, year = m[2] or m[3], m[5]
    try:
        date(int(year), list(MONTHS).index(month) + 1, int(day))
    except ValueError:
        return False
    return (
        NUMBER.findall(en) == [day, year]
        and NUMBER.findall(out) == [year, day]
        and bool(
            re.search(
                rf"{year}(?:ꯒꯤ|ꯀꯤ)? {MONTHS[month]}(?:ꯒꯤ|ꯀꯤ)? (?:ꯇꯥꯡ )?{day}(?![0-9])",
                out,
            )
        )
    )


_RE_MUST_NOT = re.compile(r"\b(?:must not|mustn['’]t)\b", re.IGNORECASE)
_RE_PROHIB_MNI = re.compile(r"ꯗꯦ|ꯇꯦ|ꯂꯣꯏ|ꯂꯣꯢ|ꯒꯅꯨ|ꯀꯅꯨ|ꯅꯠꯇꯦ|ꯔꯣꯏ")
_RE_MUST = re.compile(r"\bmust\b", re.IGNORECASE)
_RE_NEG_STOP = re.compile(r"\b(?:not|no|never|without|avoid|stop)\b", re.IGNORECASE)
_RE_REV_OBLIG_MNI = re.compile(r"(?:ꯌꯥꯗꯦ|ꯌꯥꯔꯣꯏ|ꯂꯣꯏꯗꯕꯅꯤ|ꯒꯅꯨ|ꯀꯅꯨ)[꯫.!]?$")
_RE_PLEASE = re.compile(r"\bplease\b", re.IGNORECASE)
_RE_OFF_BUS = re.compile(r"\b(?:got|get|getting) off (?:a|the) bus\b", re.IGNORECASE)
_RE_READ_ALOUD = re.compile(r"\bread(?:s|ing)?\b.*\baloud\b", re.IGNORECASE)
_RE_ALOUD_MNI = re.compile("ꯈꯣꯜ|ꯈꯣꯟꯖꯦꯜ")
_RE_DRANK_TEA = re.compile(r"\b(?:had|drank) (?:tea|coffee)\b", re.IGNORECASE)
_FAMILY_CUES = (
    (re.compile(r"\bgrandmother\b", re.IGNORECASE), re.compile(r"[ꯏꯑꯃ]ꯕꯣꯛ")),
    (re.compile(r"\bgrandfather\b", re.IGNORECASE), re.compile(r"[ꯏꯃꯑ]ꯄꯨꯕꯣꯛ")),
    (re.compile(r"\b(?:elder|older) sister\b", re.IGNORECASE), re.compile(r"[ꯏꯃꯑ]ꯆꯦ")),
)
_RE_WALK = re.compile(r"\bwalk(?:ed|ing|s)?\b|\bon foot\b", re.IGNORECASE)
_RE_BY_BUS = re.compile(r"\b(?:by bus|(?:take|took) (?:a|the) bus)\b", re.IGNORECASE)
_RE_SELL = re.compile(r"\b(?:sells?|sold|selling)\b", re.IGNORECASE)
_RE_SELL_MNI = re.compile("ꯌꯣ[ꯜꯟ]")
_RE_BUY = re.compile(r"\b(?:buy|bought|buying)\b", re.IGNORECASE)


def document_review(source, text, issue):
    """Additional document flags after decoding. Never change scores or model output."""
    if issue == "numbers changed" and date_order(source, text.translate(DIGITS)):
        return "verify year-first date"
    if issue in BLOCKED:
        return issue
    # ꯀꯗꯕꯅꯤ can express a positive obligation. The substring ꯗꯕ alone
    # does not establish that a prohibition survived translation.
    if _RE_MUST_NOT.search(source) and not _RE_PROHIB_MNI.search(text):
        return "possible reversed prohibition"
    if (
        _RE_MUST.search(source)
        and not _RE_NEG_STOP.search(source)
        and _RE_REV_OBLIG_MNI.search(text)
    ):
        return "possible reversed obligation"
    if issue:
        return issue
    if _RE_PLEASE.search(source) and "ꯅꯍꯥꯛ" in text:
        return "verify level of formality"
    if _RE_OFF_BUS.search(source) and "ꯀꯨꯝ" not in text:
        return "verify getting off the bus"
    if _RE_READ_ALOUD.search(source) and not _RE_ALOUD_MNI.search(text):
        return "verify reading aloud"
    if _RE_DRANK_TEA.search(source) and "ꯊꯛ" not in text:
        return "verify drinking"
    for term_re, expected_re in _FAMILY_CUES:
        if term_re.search(source) and not expected_re.search(text):
            return "verify family relationship"
    if _RE_WALK.search(source) and "ꯈꯣꯡ" not in text:
        return "verify walking"
    if _RE_BY_BUS.search(source) and "ꯇꯣꯡ" not in text:
        return "verify bus travel"
    if _RE_SELL.search(source) and not _RE_SELL_MNI.search(text):
        return "verify selling"
    if _RE_BUY.search(source) and "ꯂꯩ" not in text:
        return "verify purchase"
    return ""


BLOCKED = frozenset(
    {
        "length limit",
        "numbers changed",
        "missing translation",
        "repetition",
        "over limit",
        "possible reversed prohibition",
        "possible reversed obligation",
        "place or weekday changed",
        "parent changed",
        "hospital status changed",
        "medical action changed",
        "medical side changed",
        "medical negation changed",
        "medical level changed",
        "medical urgency lost",
        "medical severity lost",
        "medical unit changed",
        "test result changed",
        "dose frequency changed",
        "meal timing changed",
        "symptom changed",
        "allergy information missing",
        "administrative negative missing",
        "administrative permission changed",
        "administrative status changed",
        "deadline changed",
        "month changed",
        "working days changed",
        "approval status changed",
        "time of day changed",
        "check exam prohibition",
        "comparison repeats the same term",
        "check negative question",
        "check incorrect versus correct",
    }
)

# The fine-tuning data covers short accounts of everyday activities.
# Avoid changing unrelated translations solely because a new model is installed.
TOPIC = re.compile(
    r"\b(?:walk(?:s|ed|ing)?|on foot|bus(?:es)?|trains?|markets?|shops?|"
    r"b(?:uy|uys|ought|uying)|sell(?:s|ing)?|sold|vegetables|farmers?|rice|fish|"
    r"schools?|teachers?|libraries|library|classrooms?|students?|books?|"
    r"read(?:ing|ers?)?|stor(?:y|ies)|villages?|bridges?|rivers?|"
    r"aloud|tea|coffee|please (?:return|bring|leave|read)|"
    r"grandmother|grandfather|elder sister|must|mustn['’]t|pay|"
    r"home|baskets?|bags?|rain(?:ed|ing)?|opens?|opened|opening|imphal)\b",
    re.IGNORECASE,
)


def prefer_update(en):
    return len(en.split()) <= 20 and bool(TOPIC.search(en))


def severity(en, pair):
    issue = document_review(en, *pair)
    return 2 if issue in BLOCKED else int(bool(issue))


class Reader:
    def __init__(self, folder):
        import ctranslate2
        import sentencepiece
        from sacremoses import MosesPunctNormalizer, MosesTokenizer

        self.folder = folder
        self.has_update = (folder / "phrasing.delta").is_file()
        self.updated = None
        self.adapted = set()
        self.engine = ctranslate2.Translator(
            str(folder), compute_type="int8", intra_threads=3
        )
        self.spm = sentencepiece.SentencePieceProcessor(
            model_file=str(folder / "model.SRC")
        )
        self.tok = MosesTokenizer("en")
        self.norm = MosesPunctNormalizer(lang="en")

    def encode(self, en):
        cache = getattr(self, "_encode_cache", None)
        if cache is None:
            cache = self._encode_cache = {}
        cached = cache.get(en)
        if cached is not None:
            return list(cached)
        text = self.tok.tokenize(self.norm.normalize(en), escape=False, return_str=True)
        tokens = ("eng_Latn", "mni_Mtei", *self.spm.encode(text, out_type=str))
        if len(cache) >= 2048:
            cache.clear()
        cache[en] = tokens
        return list(tokens)

    def translate(self, sentences):

        general = list(self.decode(sentences, self.engine))
        yield from self.refine(sentences, general)

    def refine(self, sentences, general):
        self.adapted = set()
        idx = [
            i
            for i, en in enumerate(sentences)
            if self.has_update and (prefer_update(en) or severity(en, general[i]))
        ]
        result = list(general)
        if idx:
            if self.updated is None:
                from reader_update import load_engine

                self.updated = load_engine(self.folder)
            alts = self.decode([sentences[i] for i in idx], self.updated)
            for i, alt in zip(idx, alts, strict=True):
                en = sentences[i]
                first, second = severity(en, general[i]), severity(en, alt)
                if second < first or (prefer_update(en) and first == second == 0):
                    result[i] = alt
                    self.adapted.add(en)
        return result

    rank = staticmethod(severity)

    def hypotheses(self, sentences, engine):
        inputs = [self.encode(en) for en in sentences]
        if any(len(x) > 150 for x in inputs):
            raise ValueError("Split long sentences before inference")
        return engine.translate_batch(
            inputs,
            beam_size=4,
            max_input_length=0,
            max_decoding_length=256,
            num_hypotheses=3,
            return_end_token=True,
        )

    def decode(self, sentences, engine, *, choose=None):
        outputs = self.hypotheses(sentences, engine)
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
                    retry = engine.translate_batch(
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
            if choices and (engine is self.updated or getattr(self, "genre", None)):
                # Among complete beams, prefer those retaining checked details.
                first = min(choices, key=lambda pair: self.rank(en, pair))
            else:
                first = next(
                    (v for v in choices if not v[1]),
                    choices[0] if choices else ("", "length limit"),
                )
            yield choose(en, first, choices) if choose else first


def units(text, reader):
    """Split at word boundaries before either the tokenizer or decoder can truncate."""
    genre = getattr(reader, "genre", None)
    if genre == "poetry":
        from registers import verse_lines

        spans = verse_lines(text)
    else:
        spans = segments(text, dialogue=bool(genre))
    for s in spans:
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


def finish_script(text):
    """Join a separated apun iyek to the preceding consonant and final letter."""
    return _RE_APUN_FINISH.sub("꯭", text)


_RE_CTX_LAKE = re.compile(r"\blake\b", re.IGNORECASE)
_RE_CTX_SEA = re.compile(r"\b(?:sea|ocean|river|coast|beach|bay)\b", re.IGNORECASE)
_RE_CTX_SHORE = re.compile(r"\bthe shore\b(?! of)", re.IGNORECASE)
_RE_MNI_SHORE = re.compile("ꯁꯃꯨꯗ꯭ꯔ (?:ꯇꯣꯔꯕꯥꯟ|ꯈꯣꯡꯕꯥꯜ)")
_RE_IMPHAL = re.compile(r"\bImphal\b", re.IGNORECASE)
_RE_MNI_IMPHAL = re.compile("ꯏ[ꯝꯟ]ꯐꯣ?ꯜ")
_RE_LOKTAK = re.compile(r"\bLoktak Lake\b", re.IGNORECASE)
_RE_MNI_LOKTAK = re.compile("ꯂꯣꯛꯇꯥ?ꯛ ꯂꯦꯛ")


class Context:
    """Short-lived geographical context, reset for each document."""

    def __init__(self):
        self.lake = 0

    def apply(self, source, target, method):
        self.lake = max(self.lake - 1, 0)
        if _RE_CTX_LAKE.search(source):
            self.lake = 8
        if _RE_CTX_SEA.search(source):
            self.lake = 0
        if not method.startswith("IndicTrans2"):
            return target
        if _RE_IMPHAL.search(source):
            target = _RE_MNI_IMPHAL.sub("ꯏꯝꯐꯥꯜ", target)
        if _RE_LOKTAK.search(source):
            target = _RE_MNI_LOKTAK.sub("ꯂꯣꯛꯇꯥꯛ ꯄꯥꯠ", target)
        if self.lake and _RE_CTX_SHORE.search(source):
            target = _RE_MNI_SHORE.sub("ꯄꯥꯠ ꯃꯄꯥꯟ", target)
        return target


class Document:
    def __init__(self, work, trainer, genre="general"):
        import copy
        import json

        import torch

        self.trainer = trainer
        if genre == "general":
            self.reader = Reader(work / "reader")
        else:
            from registers import GenreReader

            self.reader = GenreReader(work / "reader", genre)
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
        if getattr(self.reader, "genre", None):
            return None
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
        for src, draft, method, note in self._stream(text):
            if method != "copy" and draft != "⟦" + src + "⟧":
                note = mayekverify.annotate(src, draft, note)
            yield src, draft, method, note

    def _stream(self, text):
        if getattr(self.reader, "genre", None) == "academic":
            from exam import paper_stream

            yield from paper_stream(self, text)
        elif getattr(self.reader, "genre", None) == "medical":
            from clinical import stream

            yield from stream(self, text)
        elif getattr(self.reader, "genre", None) == "administrative":
            from administration import stream

            yield from stream(self, text)
        else:
            yield from self.plain_stream(text)

    def plain_stream(self, text):
        from collections import OrderedDict

        genre = getattr(self.reader, "genre", None)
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
                    engine = (
                        "IndicTrans2 adapted"
                        if en in getattr(self.reader, "adapted", ())
                        else "IndicTrans2"
                    )
                    if genre and en in self.reader.selected:
                        engine = "IndicTrans2 " + genre
                    cache[en] = (out, engine, problem)
            for s, warning in block:
                if warning == "oversized token" or not re.search("[a-zA-Z]", s):
                    yield s, s, "copy", warning
                    continue
                out, method, problem = cache[s]
                out = context.apply(s, out, method)
                if genre and (
                    method.startswith("IndicTrans2")
                    or (genre == "medical" and method == "personal")
                ):
                    from registers import inspect, polish

                    if method.startswith("IndicTrans2"):
                        out = polish(s, out, genre)
                    problem = inspect(s, out, problem, genre)
                else:
                    problem = document_review(s, out, problem)
                if problem in BLOCKED:
                    out = "⟦" + s + "⟧"
                elif method in ("IndicTrans2", "IndicTrans2 adapted"):
                    out = finish_script(out)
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
    from registers import LABELS, choose_style

    ap.add_argument("--genre", choices=LABELS)
    args = ap.parse_args()
    work = Path(__file__).resolve().parents[1] / ".work"
    if not args.source:
        from tkinter import Tk, filedialog

        root = Tk()
        root.withdraw()
        path = filedialog.askopenfilename(
            title="Choose English text", filetypes=[("UTF-8 text", "*.txt")]
        )
        if path and not args.genre:
            args.genre = choose_style(root, work / "reader")
        root.destroy()
        if not path or not args.genre:
            return
        args.source = Path(path)
    dest = args.destination or args.source.with_suffix(".mayek.txt")
    if dest.exists() or Path(str(dest) + ".review.jsonl").exists():
        raise SystemExit("Output or review log already exists. Use a new output name.")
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
        result = translate_file(
            args.source, dest, Document(work, p, args.genre or "general")
        )
        print("Saved", dest, dict(result))
    finally:
        p.db.close()


if __name__ == "__main__":
    main()
