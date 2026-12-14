"""Translate an English text file with one of the offline Mayek practice readers."""

import argparse
import json
import re
import sqlite3
import sys
from collections import deque
from contextlib import ExitStack
from itertools import islice
from pathlib import Path

import mayekverify
import reader
from lessons import LessonReader

FOLDER = Path(__file__).resolve().parents[1] / ".work" / "reader"
MODES = {
    "fiction": "Fiction · narrative, inner thoughts and dialogue",
    "verbs": "Verb Lab · past and perfect tenses",
    "questions": "Questions · ordinary and negative questions",
    "dialogue": "Dialogue · plans, dining and appointments",
    "relationships": "Relationships · feelings and personal dialogue",
    "stories": "Stories · folktales and reported speech",
    "reports": "Reports · news and narrative accounts",
}
CUE = re.compile(r"\[([A-Z]{2,20})([—–-])\]")


def plain(s):
    cue = CUE.fullmatch(s)
    if cue:
        return cue[1].capitalize() + "!"
    return re.sub(r"\*([^*\r\n]+)\*", r"\1", s)


def format_draft(source, draft):
    cue = CUE.fullmatch(source)
    if cue:
        return "[" + draft.rstrip("!?꯫.") + cue[2] + "]"
    if source.startswith("*") and source.endswith("*") and source.count("*") == 2:
        return "*" + draft.strip("*") + "*"
    return draft


def pieces(text, engine):
    # Locate boundaries on a same-length copy. All source slices use original offsets.
    mask = re.sub(r"(?<=[.!?])\*(?=\s|$)", '"', text)
    mask = re.sub(r'[!?](?="?\s+(?:he|she|they) (?:thought|resolved)\b)', ",", mask)
    pos = 0
    for span in reader.segments(mask, dialogue=True):
        part = text[pos : pos + len(span)]
        pos += len(span)
        stack = [(part, False)]
        while stack:
            source, split = stack.pop()
            if not re.search("[a-zA-Z]", source):
                yield source, "", split
                continue
            if len(source) <= 1000:
                prompt = plain(source)
                if len(engine.encode(prompt)) <= 150:
                    yield source, prompt, split
                    continue
            # Keep whitespace separate when dividing long sentences. A single
            # unbroken token can also exceed the encoder's limit.
            mid = len(source) // 2
            near = source.rfind(" ", 0, mid + 1), source.find(" ", mid)
            cut = min(
                (i for i in near if i > 0), key=lambda i: abs(mid - i), default=mid
            )
            for section in (source[cut:], source[:cut]):
                stack.extend(
                    (chunk, True) for chunk in reversed(list(reader.parts(section)))
                )


def check(source, draft, issue):
    notes = [reader.document_review(source, draft, issue)]
    if source.count("?") != draft.count("?"):
        notes.append("check question punctuation")
    if source.count("*") != draft.count("*"):
        notes.append("check emphasis")
    low = source.lower().replace("’", "'")
    for cue, word in (("why", "ꯀꯔꯤꯒꯤ"), ("when", "ꯀꯩꯗꯧꯉꯩ")):
        if low.startswith(cue + " ") and "?" in source and word not in draft:
            notes.append("check question word")
    if re.search(
        r"\b(kick(?:ed)? the bucket|rat race|workhorse|blame game|gold.digger|gaslight\w*)\b",
        low,
    ):
        notes.append("check idiom in context")
    if re.search(
        r"\b(cancer|coronary|transplant|icu|medicine|dose|fever|die[ds]?|surviv\w*)\b",
        low,
    ):
        notes.append("check medical meaning")
    return " · ".join(dict.fromkeys(filter(None, notes)))


def retry(engine, prompt):
    answer = engine.engine.translate_batch(
        [engine.encode(prompt)],
        beam_size=5,
        num_hypotheses=3,
        return_end_token=True,
        max_input_length=0,
        max_decoding_length=320,
        no_repeat_ngram_size=6,
    )[0]
    for hyp in answer.hypotheses:
        if hyp and hyp[-1] == "</s>":
            draft = reader.clean_output(hyp[:-1])
            if not mayekverify.unusable(draft):
                return draft
    return ""


_RE_SENT_MNI = re.compile(r"[^꯫?!]+[꯫?!]")
_RE_DISCOURSE_CUE = re.compile(
    r"\b(?:he|she|they|it|him|her|them|his|their|its|the rice|the bank|the light|the match|the spring|the bark)\b",
    re.IGNORECASE,
)


def contextual_decode(engine, prev_prompts, prompt, draft, note):
    """Try a multi-sentence decode with preceding context, keeping it only if aligned and clean."""
    if not prev_prompts or not prompt or len(prompt) > 400:
        return draft, ""
    if not (_RE_DISCOURSE_CUE.search(prompt) or "word sense" in note or "ambiguous pronoun" in note):
        return draft, ""
    joined = " ".join([*prev_prompts, prompt])
    if len(engine.encode(joined)) > 145:
        return draft, ""
    try:
        combined, issue = next(engine.translate([joined]))
    except (RuntimeError, ValueError, OSError, StopIteration):
        return draft, ""
    if issue or not combined:
        return draft, ""
    parts = [s.strip() for s in _RE_SENT_MNI.findall(combined) if s.strip()]
    if len(parts) != len(prev_prompts) + 1:
        return draft, ""
    cand = parts[-1]
    if (
        cand == draft
        or mayekverify.unusable(cand)
        or cand.count("?") != prompt.count("?")
        or reader.review(prompt, cand)
        or mayekverify.verify(prompt, cand)
    ):
        return draft, ""
    if draft and not (0.5 * len(draft) <= len(cand) <= 2.0 * len(draft) + 16):
        return draft, ""
    return cand, "context window"


class Practice:
    """Translate with the selected reader and optional document assistance."""

    word_engine = None
    context_window = 0

    def __init__(
        self,
        mode,
        folder=FOLDER,
        *,
        graph=None,
        level="auto",
        glossary=None,
        context_pack=None,
        word_update=None,
        context_window=0,
    ):
        self.context_pack = context_pack
        if mode not in MODES:
            raise ValueError("Unknown practice reader")
        if context_window not in (0, 1, 2):
            raise ValueError("Context window must be 0, 1 or 2")
        self.graph, self.level, self.glossary = graph, str(level), glossary
        self.mode = mode
        self.context_window = context_window
        self.engine = LessonReader(folder, model=mode)

        if word_update is not None:
            from reader_update import load_engine

            if (
                mode != "fiction"
                or graph is None
                or self.level not in ("auto", "3", "4")
            ):
                raise ValueError(
                    "The vocabulary update requires Fiction and graph level auto, 3 or 4"
                )
            try:
                self.word_engine = load_engine(
                    folder, "words", threads=2, delta_path=word_update
                )
            except (RuntimeError, ValueError, OSError) as exc:
                print(
                    "Vocabulary update unavailable, keeping Fiction.",
                    exc,
                    file=sys.stderr,
                )

    def vocabulary(self, prompt):
        return next(self.engine.decode([prompt], self.word_engine))

    def alternatives(self, prompt):
        # Same decoder, without re-entering the outer session or consuming
        # split flags. Only completed hypotheses are returned by decode.
        if len(self.engine.encode(prompt)) > 150:
            return ()
        results = []

        def collect(en, first, choices):
            results.extend(choices)
            return first

        next(self.engine.decode([prompt], self.engine.engine, choose=collect))
        return results

    def stream(self, text):
        # LessonReader uses just one decoder and has no refine pass. Keep
        # assistance inside this generator so concurrent files share no context.
        session = None
        if self.graph is not None and self.level != "0":
            from mayekgraph.reason import Session

            session = Session(
                self.graph,
                self.level,
                self.glossary,
                pack=self.context_pack,
                retry=self.alternatives,
                vocabulary=self.vocabulary if self.word_engine is not None else None,
            )
            details = deque()

            def choose(en, first, choices):
                if next(split_flags):
                    details.append("")
                    return first
                selected, note = session.choose(en, first, choices)
                details.append(note)
                return selected

        history = deque(maxlen=max(1, self.context_window))
        spans = pieces(text, self.engine)
        while group := list(islice(spans, 16)):
            inputs = [p for _, p, _ in group if p]
            if session and inputs:
                split_flags = iter(split for _, prompt, split in group if prompt)
                outputs = self.engine.decode(inputs, self.engine.engine, choose=choose)
            else:
                outputs = iter(self.engine.translate(inputs)) if inputs else iter(())
            for source, prompt, split in group:
                if not prompt:
                    if "\n\n" in source:
                        history.clear()
                    yield source, source, "copy", ""
                    continue
                draft, issue = next(outputs)
                method = "Mayek " + self.mode
                notes = [details.popleft()] if session else []
                if split:
                    notes.append("check sentence split")
                if mayekverify.unusable(draft):
                    draft = retry(self.engine, prompt)
                    issue = reader.review(prompt, draft)
                    notes.append("check retry")
                if self.context_window and not split and history:
                    ctx_draft, ctx_note = contextual_decode(
                        self.engine,
                        list(history)[-self.context_window :],
                        prompt,
                        draft,
                        " · ".join(notes),
                    )
                    if ctx_note:
                        draft = ctx_draft
                        issue = ""
                        notes.append(ctx_note)
                if not mayekverify.unusable(draft):
                    draft = format_draft(source, reader.finish_script(draft))
                    notes.append(check(source, draft, issue))
                else:
                    draft = source
                    notes.append("no complete draft, original shown")
                if not split:
                    history.append(prompt)
                note = " · ".join(filter(None, notes))
                yield source, draft, method, mayekverify.annotate(source, draft, note)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode", choices=MODES, help="Defaults to fiction on the command line"
    )
    parser.add_argument("source", type=Path, nargs="?")
    parser.add_argument("destination", type=Path, nargs="?")
    parser.add_argument("--graph", type=Path, help="Optional local MayekGraph database")
    parser.add_argument(
        "--level", choices=["auto", "0", "1", "2", "3", "4"], default="auto"
    )
    parser.add_argument(
        "--glossary", type=Path, help="JSON object mapping English terms to Mayek"
    )
    parser.add_argument(
        "--context-pack",
        type=Path,
        help="Optional offline English context pack (auto or levels 3 and 4)",
    )
    parser.add_argument(
        "--word-update",
        type=Path,
        help="Optional vocabulary decoder delta for Fiction with MayekGraph",
    )
    parser.add_argument(
        "--context-window",
        type=int,
        choices=(0, 1, 2),
        default=0,
        help="Optional preceding sentences passed to the decoder for discourse context (0-2)",
    )
    args = parser.parse_args()
    if args.word_update:
        if (
            not args.graph
            or args.mode not in (None, "fiction")
            or args.level not in ("auto", "3", "4")
        ):
            parser.error(
                "--word-update requires Fiction and --graph with level auto, 3 or 4"
            )
        args.mode = "fiction"
    if args.context_pack and not args.graph:
        parser.error("--context-pack requires --graph")
    if args.glossary and not args.graph:
        parser.error("--glossary requires --graph")
    if not args.source:
        import tkinter as tk
        from tkinter import filedialog

        from registers import choose_reader

        root = tk.Tk()
        root.withdraw()
        try:
            args.mode = args.mode or choose_reader(
                root, FOLDER, MODES, "fiction", "Practice"
            )
            if not args.mode:
                return
            name = filedialog.askopenfilename(
                parent=root,
                title="Choose an English text file",
                filetypes=[("Plain text", "*.txt")],
            )
            if not name:
                return
            args.source = Path(name)
        finally:
            root.destroy()
    mode = args.mode or "fiction"
    suffix = "words" if args.word_update else mode
    dest = args.destination or args.source.with_suffix("." + suffix + ".txt")
    if dest.exists() or Path(str(dest) + ".review.jsonl").exists():
        raise SystemExit("Choose an unused output name. Existing files are protected.")
    if not (FOLDER / (mode + ".delta")).is_file():
        raise SystemExit(
            "Extract the complete Beta 3 ZIP including .work to use this reader."
        )
    print("Translating with", MODES[mode], flush=True)
    with ExitStack() as stack:
        graph = glossary = None
        if args.graph and args.level != "0":
            try:
                from mayekgraph.reason import Session
                from mayekgraph.store import Graph

                graph = stack.enter_context(Graph(args.graph))
                if args.glossary:
                    glossary = json.loads(args.glossary.read_text(encoding="utf-8-sig"))
                    Session(graph, args.level, glossary)
            except (OSError, ImportError, ValueError, TypeError, sqlite3.Error) as exc:
                graph = None
                print(
                    "MayekGraph unavailable, using original reader.",
                    exc,
                    file=sys.stderr,
                )
        pack = None
        if graph and args.context_pack and args.level in ("auto", "3", "4"):
            try:
                from mayekgraph.context_pack import ContextPack

                pack = ContextPack.load(args.context_pack)
            except (
                OSError,
                ImportError,
                ValueError,
                TypeError,
                KeyError,
                RecursionError,
            ) as exc:
                print(
                    "Context pack unavailable, using MayekGraph alone.",
                    exc,
                    file=sys.stderr,
                )
        doc = Practice(
            mode,
            graph=graph,
            level=args.level,
            glossary=glossary,
            context_pack=pack,
            word_update=args.word_update if graph else None,
            context_window=args.context_window,
        )
        counts = reader.translate_file(args.source, dest, doc)
    print("Saved", dest, dict(counts))
    print("Keep the review log private. It includes your source and draft.")


if __name__ == "__main__":
    main()
