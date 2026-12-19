"""All-in-One offline Mayek Desktop app (Translate + MayekGraph + Context + MayekScript + Memory).

Binds strictly to 127.0.0.1 with a per-session token. Runs 100% offline.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from collections import OrderedDict, deque
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import mayekscript
import mayekverify
from mayekgraph.context_pack import ContextPack
from mayekgraph.knowledge import seed
from mayekgraph.reason import Session
from mayekgraph.store import Graph
from practice import format_draft, pieces
from reader import (
    Reader,
    document_review,
    finish_script,
    segments,
)
from reader_update import load_engine


def normalize_en(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip()).lower()


MAYEKLEARN_PROMPTS: tuple[tuple[str, str], ...] = (
    # Idioms & Metaphors (high-leverage 200M weak spots)
    ("idioms", "They escaped by the skin of their teeth."),
    ("idioms", "Education gives the future room to bloom."),
    ("idioms", "They lived comfortably, lacking neither grain nor cattle."),
    ("idioms", "We made a grave mistake by spoiling our only child."),
    ("idioms", "He came to recognize his own mistake too late."),
    ("idioms", "Do not take this warning lightly."),
    ("idioms", "Let us work hand in hand for a clean homeland."),
    ("idioms", "Excessive arrogance never bears good fruit."),
    ("idioms", "A book can defeat darkness without making another enemy."),
    ("idioms", "Truth will surely prevail in the end."),
    ("idioms", "His words remain etched in golden letters in our memory."),
    ("idioms", "Authorities must stop turning a blind eye to illegal deforestation."),
    # Everyday Conversation
    ("everyday", "Have you eaten rice yet?"),
    ("everyday", "Where are you going so early in the morning?"),
    ("everyday", "Please sit down and have a cup of tea."),
    ("everyday", "Do not go outside in the heavy rain."),
    ("everyday", "Who gave you this book?"),
    ("everyday", "Who did you give the money to?"),
    ("everyday", "Why didn't you call me yesterday evening?"),
    ("everyday", "How much does one kilogram of fish cost today?"),
    ("everyday", "My elder sister knows how to weave traditional cloth."),
    ("everyday", "I have known him very well since childhood."),
    ("everyday", "Let us meet at the market tomorrow afternoon."),
    ("everyday", "I forgot to bring my umbrella from home."),
    # Manipur Culture, Folktales & Proverbs
    ("culture", "When a bamboo tip rises too high, a crow perches and snaps it."),
    ("culture", "Do not grow arrogant because of your beauty; a single illness can ruin it."),
    ("culture", "Before currency existed, villagers exchanged surplus goods through barter."),
    ("culture", "Ancient artisans crafted coins and bowls from bell metal and copper."),
    ("culture", "Once upon a time, a husband and wife lived in a small village."),
    ("culture", "Khwairamband Keithel is run entirely by women vendors."),
    ("culture", "Loktak Lake is the lifeblood of thousands of fishing families."),
    ("culture", "Elders drape a white shawl during traditional ceremonies."),
    # News & Civic Life
    ("news", "Villagers face severe hardships due to poor roads and lack of drinking water."),
    ("news", "The village road has remained like a bullock cart track for ten years."),
    ("news", "Darkness and rain prevented the driver from seeing the road median."),
    ("news", "The speeding car hit the divider and overturned."),
    ("news", "Thousands of pending cases have delayed justice for ordinary citizens."),
    ("news", "A senior official speaking on condition of anonymity confirmed the report."),
    ("news", "The delay exposes the government's indifference towards transparency."),
    ("news", "Farmers should test the soil before applying fertilizers to their fields."),
    # Expressive Dialogue & Unrestricted Natural Speech
    ("dialogue", "Stop making excuses and tell me the truth right now!"),
    ("dialogue", "Why are you picking a quarrel with me over nothing?"),
    ("dialogue", "Nobody in this neighbourhood is afraid of your empty boasts."),
    ("dialogue", "He lost all his savings because of gambling and phone addiction."),
    ("dialogue", "If the authorities fail to act, who will take responsibility for the loss of life?"),
    ("dialogue", "Born a man, you ought not to be so timid in front of danger."),
    # --- Batch 2: 120 Fresh High-Signal Prompts ---
    # Idioms & Metaphors (Batch 2)
    ("idioms", "Actions speak louder than words."),
    ("idioms", "Do not judge a person by their outward appearance."),
    ("idioms", "He promised the moon, but delivered nothing."),
    ("idioms", "Time waits for no one in this world."),
    ("idioms", "A small spark can burn down an entire forest."),
    ("idioms", "They stood shoulder to shoulder during the crisis."),
    ("idioms", "She spoke from the bottom of her heart."),
    ("idioms", "Money earned through dishonesty never lasts long."),
    ("idioms", "Once trust is broken, it is very hard to mend."),
    ("idioms", "Empty vessels make the loudest noise."),
    ("idioms", "Patience brings sweet fruit in due time."),
    ("idioms", "A true friend stands by you in times of hardship."),
    ("idioms", "His anger vanished like morning mist."),
    ("idioms", "Poverty is no shame, but laziness is."),
    ("idioms", "Even a tiny ant can trouble an elephant."),
    ("idioms", "Words spoken in anger leave deep scars."),
    ("idioms", "They searched high and low for the missing child."),
    ("idioms", "Prevention is always better than cure."),
    ("idioms", "She kept her word despite every obstacle."),
    ("idioms", "Greed blinded him to the danger ahead."),
    ("idioms", "Unity gives strength to even the weakest community."),
    ("idioms", "Good manners open doors that wealth cannot."),
    ("idioms", "Knowledge is a treasure that no thief can steal."),
    ("idioms", "Do not count your chickens before they hatch."),
    # Everyday Conversation (Batch 2)
    ("everyday", "Have you drunk tea this morning?"),
    ("everyday", "Why are you standing outside in the cold?"),
    ("everyday", "Please remind me before you leave for Imphal."),
    ("everyday", "How long does it take to reach Thoubal by bus?"),
    ("everyday", "I haven't seen your younger brother for many days."),
    ("everyday", "Don't forget to lock the gate before going to sleep."),
    ("everyday", "Whose umbrella is lying near the door?"),
    ("everyday", "Can you lend me five hundred rupees until tomorrow?"),
    ("everyday", "My mother is cooking fish curry in the kitchen."),
    ("everyday", "It looks like it is going to rain heavily tonight."),
    ("everyday", "Wait for me for five minutes, I am almost ready."),
    ("everyday", "Did you understand what the teacher explained today?"),
    ("everyday", "Where did you put my keys last night?"),
    ("everyday", "Please speak a little louder so everyone can hear."),
    ("everyday", "I am feeling very tired after working all day."),
    ("everyday", "Let's go home before it gets completely dark."),
    ("everyday", "Have the children returned from school yet?"),
    ("everyday", "Do not waste food while others are going hungry."),
    ("everyday", "Who is knocking at the front door at this hour?"),
    ("everyday", "I will call you as soon as I reach home."),
    ("everyday", "Which road leads to Kangla from here?"),
    ("everyday", "My grandmother tells us stories every evening."),
    ("everyday", "Take your medicine twice a day after meals."),
    ("everyday", "Isn't that your old classmate standing over there?"),
    ("everyday", "Please pass me a glass of warm water."),
    ("everyday", "We used to swim in that river when we were young."),
    ("everyday", "How many brothers and sisters do you have?"),
    ("everyday", "I couldn't sleep well last night because of mosquitoes."),
    ("everyday", "Wash your hands thoroughly before eating rice."),
    ("everyday", "Tell him not to worry about tomorrow's meeting."),
    # Manipur Culture, Folktales & Heritage (Batch 2)
    ("culture", "During Yaoshang, young and old come together to celebrate for five days."),
    ("culture", "Ningol Chakouba strengthens the bond of love between married daughters and their parental homes."),
    ("culture", "Sangai, the brow-antlered deer, is found only on the floating phumdis of Loktak Lake."),
    ("culture", "Lai Haraoba preserves the ancient creation stories, music, and dances of Manipur."),
    ("culture", "Parents regard their children, whether boy or girl, as the jewel of their lap."),
    ("culture", "Weaving on a handloom has been passed down from mother to daughter for generations."),
    ("culture", "Polo originated in Manipur, where it has been played as Sagol Kangjei since ancient times."),
    ("culture", "Cheiraoba marks the beginning of a new year with prayers and climbing a nearby hill."),
    ("culture", "Thang-Ta teaches not only martial skill, but also self-discipline and humility."),
    ("culture", "Fresh fish and fermented ngari give Manipuri cuisine its unmistakable flavour."),
    ("culture", "Respecting elders and welcoming guests warmly are core values of our society."),
    ("culture", "Every leikai comes together as one family during weddings and funerals."),
    ("culture", "Shumang Leela mirrors the joys, struggles, and conscience of Manipuri society."),
    ("culture", "The Shirui Lily blooms only on the high peaks of Ukhrul during the monsoon."),
    ("culture", "In olden days, granaries stood in every courtyard filled with golden paddy."),
    ("culture", "Traditional maibas and maibis preserved herbal remedies and ritual chants across centuries."),
    ("culture", "No festival in Manipur feels complete without community feasts and folk songs."),
    ("culture", "Barak and Imphal rivers nourish the fertile valleys and hills of this land."),
    ("culture", "Potters of Andro and Nungbi have shaped clay vessels by hand since ancient times."),
    ("culture", "Kangla stands at the heart of Imphal as a sacred symbol of Manipur's history."),
    ("culture", "Mothers of Manipur have always stood at the forefront in times of crisis."),
    ("culture", "Bamboo groves and fruit trees once surrounded every traditional Manipuri homestead."),
    # News, Legal & Civic Life (Batch 2)
    ("news", "The investigating agency filed its first chargesheet against five accused before the Special Court."),
    ("news", "All three arrested suspects have been remanded to judicial custody for fifteen days."),
    ("news", "Heavy monsoon rain triggered mudslides and flash floods across several valley districts."),
    ("news", "Displaced families living in relief camps urgently need proper housing and livelihood support."),
    ("news", "Dumping plastic waste along the banks of the Imphal River threatens public drinking water."),
    ("news", "Students staged a peaceful protest demanding the immediate posting of subject teachers."),
    ("news", "Unchecked tree felling and poppy cultivation in the hills have severely damaged the climate balance."),
    ("news", "Patients from remote villages struggled to obtain health cards at the government hospital."),
    ("news", "Authorities installed street lights and warning signs along the newly built concrete road."),
    ("news", "Peaceful dialogue among all communities is essential to restore lasting normalcy."),
    ("news", "The court directed the department to submit a detailed compliance report within two weeks."),
    ("news", "Farmers across the valley are worried as delayed rainfall has left paddy fields cracked and dry."),
    ("news", "Rising prices of essential commodities have placed a heavy burden on daily-wage earners."),
    ("news", "Police seized contraband drugs worth several crores during a routine check along the highway."),
    ("news", "Local youth clubs volunteered day and night to repair the breached river embankment."),
    ("news", "Strict enforcement of traffic rules and better roads are both needed to save lives."),
    ("news", "Voters expect concrete action rather than empty promises ahead of the upcoming election."),
    ("news", "Solar street lamps were installed in the remote hill village for the first time."),
    ("news", "Young athletes from Manipur won gold, silver, and bronze medals at the national games."),
    ("news", "Public libraries and reading clubs play a vital role in guiding youth away from drugs."),
    ("news", "Shortage of judges has left thousands of litigants waiting years for a verdict."),
    ("news", "Clean surroundings can only be achieved when the public and government work together."),
    # Expressive, Direct & Unrestricted Natural Speech (Batch 2)
    ("dialogue", "Don't lie to my face when everyone already knows what you did!"),
    ("dialogue", "You only show up when you need money; where were you when we were struggling?"),
    ("dialogue", "Stop blaming others for mistakes that you caused with your own hands."),
    ("dialogue", "I am sick and tired of listening to the same hollow promises year after year."),
    ("dialogue", "If you don't work hard while you're young, who is going to feed you later?"),
    ("dialogue", "He acts like a big leader in public, yet he won't lift a finger to help his own neighbours."),
    ("dialogue", "Calm down first; shouting in anger won't solve anything at all."),
    ("dialogue", "Why did you agree yesterday if you had no intention of keeping your word?"),
    ("dialogue", "Mind your own business instead of spreading rumours behind people's backs."),
    ("dialogue", "Even if the whole world turns against us, we will never bow down to injustice."),
    ("dialogue", "How dare they extort money from poor patients fighting for their lives in hospital!"),
    ("dialogue", "Think carefully before you speak; once words leave your mouth, you cannot take them back."),
    ("dialogue", "He squandered his parents' hard-earned land in less than two years."),
    ("dialogue", "Stop staring at your phone all day and pay attention to your studies!"),
    ("dialogue", "We have endured enough hardship; now it is time to stand on our own feet."),
    ("dialogue", "Don't pretend to be innocent after stirring up all this trouble."),
    ("dialogue", "Whether rich or poor, every citizen deserves equal justice before the law."),
    ("dialogue", "I told you three times not to touch that hive, yet you refused to listen!"),
    ("dialogue", "Let people gossip all they want; just focus on doing honest work."),
    ("dialogue", "No matter how difficult the road ahead is, we will face it together without fear."),
    ("dialogue", "Who asked you to interfere in our family matter without knowing the full story?"),
    ("dialogue", "If you truly care about your children, teach them discipline before it is too late."),
)


class MemoryStore:
    """Local SQLite personal correction memory for instant exact recall."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._lock = threading.Lock()
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS memory (
                norm TEXT PRIMARY KEY,
                en TEXT NOT NULL,
                mni TEXT NOT NULL,
                updated TEXT DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        self.db.commit()

    def lookup(self, en: str) -> str | None:
        with self._lock:
            row = self.db.execute(
                "SELECT mni FROM memory WHERE norm=?", (normalize_en(en),)
            ).fetchone()
            return str(row["mni"]) if row else None

    def save(self, en: str, mni: str) -> dict[str, str]:
        en_s, mni_s = en.strip(), mni.strip()
        if not en_s or not mni_s:
            raise ValueError("Provide both English and Manipuri text.")
        if "\x00" in en_s or "\x00" in mni_s:
            raise ValueError("Invalid NUL character in input.")
        norm = normalize_en(en_s)
        with self._lock:
            self.db.execute(
                """INSERT INTO memory(norm, en, mni, updated)
                   VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                   ON CONFLICT(norm) DO UPDATE SET
                     en=excluded.en, mni=excluded.mni, updated=CURRENT_TIMESTAMP""",
                (norm, en_s, mni_s),
            )
            self.db.commit()
        return {"en": en_s, "mni": mni_s, "norm": norm}

    def delete(self, en: str) -> bool:
        with self._lock:
            cur = self.db.execute("DELETE FROM memory WHERE norm=?", (normalize_en(en),))
            self.db.commit()
            return cur.rowcount > 0

    def count(self) -> int:
        with self._lock:
            row = self.db.execute("SELECT COUNT(*) FROM memory").fetchone()
            return int(row[0]) if row else 0

    def all_items(self) -> list[dict[str, str]]:
        with self._lock:
            rows = self.db.execute(
                "SELECT en, mni, updated FROM memory ORDER BY updated DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def list_items(self, query: str = "", limit: int = 100) -> list[dict[str, str]]:
        q = f"%{query.strip().lower()}%"
        with self._lock:
            rows = self.db.execute(
                """SELECT en, mni, updated FROM memory
                   WHERE norm LIKE ? OR mni LIKE ?
                   ORDER BY updated DESC LIMIT ?""",
                (q, q, max(1, min(10000, limit))),
            ).fetchall()
        return [dict(r) for r in rows]

    def close(self) -> None:
        with self._lock:
            self.db.close()


class DesktopEngine:
    """Unified offline translation, MayekGraph review, MayekScript, and Memory engine."""

    def __init__(
        self,
        reader_dir: Path,
        graph_db: Path | None = None,
        context_dir: Path | None = None,
        memory_db: Path | None = None,
        delta: Path | None = None,
        reader_instance: object | None = None,
    ) -> None:
        self.reader_dir = reader_dir
        self.delta = delta
        self._active_model = "champion" if (delta or (reader_dir / "fiction.delta").is_file()) else "base"
        self._reader = reader_instance
        self._lock = threading.Lock()
        self._graph_lock = threading.Lock()
        self._cache_lock = threading.Lock()
        self._tx_cache: OrderedDict[tuple[str, bool], tuple[str, list[str]]] = OrderedDict()

        if graph_db and graph_db.is_file():
            self.graph_path = graph_db
        else:
            tmp_db = Path(tempfile.gettempdir()) / "mayek_desktop_graph.sqlite"
            if not tmp_db.exists():
                with Graph(tmp_db, create=True) as g:
                    seed(g)
            self.graph_path = tmp_db
        self._graph = Graph(self.graph_path)

        self.context_pack = (
            ContextPack.load(context_dir)
            if context_dir and (context_dir / "manifest.json").is_file()
            else None
        )
        self.memory = MemoryStore(memory_db or Path(".work/personal/desktop_memory.sqlite"))
        self.taught_log = self.memory.path.parent / "mayeklearn_taught.jsonl"
        self._train_lock = threading.Lock()
        self._train_state: dict[str, object] = {
            "running": False,
            "message": "Ready — teach sentences below, then click Train 200M Model anytime.",
            "steps": 0,
            "trained_pairs": 0,
            "loss_start": None,
            "loss_end": None,
            "updated_at": "",
        }

    def clear_cache(self) -> None:
        with self._cache_lock:
            self._tx_cache.clear()

    def warmup(self) -> None:
        if (self.reader_dir / "model.bin").is_file():
            try:
                self._get_reader()
            except Exception:
                pass

    def _get_reader(self) -> Reader:
        with self._lock:
            if self._reader is not None:
                return self._reader  # type: ignore[return-value]
            active_delta = self.delta
            if (
                active_delta is None
                and self._active_model != "base"
                and (self.reader_dir / "fiction.delta").is_file()
            ):
                active_delta = self.reader_dir / "fiction.delta"
            threads = min(3, max(1, (os.cpu_count() or 3) - 1))
            if active_delta and active_delta.is_file():
                # Load merged delta directly in RAM via CTranslate2 files= map (zero 153MB temp disk write).
                import sentencepiece
                from sacremoses import MosesPunctNormalizer, MosesTokenizer

                r = Reader.__new__(Reader)
                r.folder = self.reader_dir
                r.has_update = False
                r.adapted = set()
                r.spm = sentencepiece.SentencePieceProcessor(
                    model_file=str(self.reader_dir / "model.SRC")
                )
                r.tok = MosesTokenizer("en")
                r.norm = MosesPunctNormalizer(lang="en")
                r.engine = load_engine(
                    self.reader_dir, "fiction", threads=threads, delta_path=active_delta
                )
                r.updated = r.engine
                self._reader = r
            else:
                self._reader = Reader(self.reader_dir)
            return self._reader  # type: ignore[return-value]

    def _discover_deltas(self) -> dict[str, tuple[str, Path | None]]:
        choices: dict[str, tuple[str, Path | None]] = {}
        champ = self.reader_dir / "fiction.delta"
        if champ.is_file():
            choices["champion"] = ("Champion 200M (All Domains + 122 Lessons)", champ)
        choices["base"] = ("Base IndicTrans2-200M", None)
        for root in (Path("updates"), self.reader_dir.parent.parent / "updates", self.reader_dir.parent / "updates"):
            if root.is_dir():
                for sub in sorted(root.iterdir()):
                    cand = sub / "candidate.delta"
                    if sub.is_dir() and cand.is_file() and sub.name not in choices:
                        label = "Specialist · " + sub.name.replace("-", " ").title()
                        choices[sub.name] = (label, cand)
        return choices

    def select_model(self, key: str) -> dict[str, object]:
        choices = self._discover_deltas()
        if key not in choices:
            raise ValueError(f"Unknown model profile: {key}")
        _, delta_path = choices[key]
        with self._lock:
            self._active_model = key
            self.delta = delta_path
            self._reader = None
        self.clear_cache()
        if (self.reader_dir / "model.bin").is_file():
            self._get_reader()
        return self.status()

    def status(self) -> dict[str, object]:
        choices = self._discover_deltas()
        gpu_name = None
        gpu_available = False
        try:
            import torch

            gpu_available = bool(torch.cuda.is_available())
            if gpu_available:
                gpu_name = torch.cuda.get_device_name(0)
        except Exception:
            pass
        return {
            "reader_ready": (self.reader_dir / "model.bin").is_file(),
            "reader_loaded": self._reader is not None,
            "delta_active": bool(
                (self.delta and self.delta.is_file())
                or (self._active_model != "base" and (self.reader_dir / "fiction.delta").is_file())
            ),
            "active_model": self._active_model,
            "models": [{"id": k, "label": lbl} for k, (lbl, _) in choices.items()],
            "mayekgraph_ready": self.graph_path.is_file(),
            "context_pack_ready": self.context_pack is not None,
            "memory_count": self.memory.count(),
            "gpu_available": gpu_available,
            "gpu_name": gpu_name,
        }

    def translate_text(
        self,
        text: str,
        *,
        script: str = "mayek",
        use_memory: bool = True,
        check_graph: bool = True,
    ) -> dict[str, object]:
        if not text or not text.strip():
            return {"output": "", "mayek": "", "bengali": "", "units": [], "flags": []}

        reader = self._get_reader()
        full_reader = hasattr(reader, "decode") and hasattr(reader, "encode")
        if full_reader:
            raw_spans = list(pieces(text, reader))
        else:
            raw_spans = [
                (sp, "" if (sp.isspace() or not re.search(r"[A-Za-z]", sp)) else sp.strip(), False)
                for sp in segments(text)
            ]

        prompt_indices = [i for i, (_, p, _) in enumerate(raw_spans) if p]
        if not prompt_indices:
            return {"output": "", "mayek": "", "bengali": "", "units": [], "flags": []}

        is_single = len(prompt_indices) == 1
        unit_map: dict[int, dict[str, object]] = {}
        to_decode: list[int] = []
        for idx in prompt_indices:
            src_span, prompt, split = raw_spans[idx]
            hit = self.memory.lookup(prompt) if (use_memory and not split) else None
            if hit is not None:
                unit_map[idx] = {"en": src_span.strip(), "mni": hit, "source": "memory", "flags": []}
                continue
            if is_single:
                with self._cache_lock:
                    cached = self._tx_cache.get((prompt, check_graph))
                    if cached is not None:
                        self._tx_cache.move_to_end((prompt, check_graph))
                        unit_map[idx] = {
                            "en": src_span.strip(),
                            "mni": cached[0],
                            "source": "cache",
                            "flags": list(cached[1]),
                        }
                        continue
            to_decode.append(idx)

        if to_decode:
            with self._graph_lock:
                # Unrestricted direct translation: never rewrite prompts or substitute words.
                session = (
                    Session(
                        self._graph,
                        level="auto",
                        pack=self.context_pack,
                        retry=None,
                    )
                    if check_graph
                    else None
                )
                notes_q: deque[str] = deque()

                if full_reader:
                    prompts = [raw_spans[i][1] for i in to_decode]
                    split_iter = iter(raw_spans[i][2] for i in to_decode)

                    def _choose(
                        en_s: str, first: tuple[str, str], choices: list[tuple[str, str]]
                    ) -> tuple[str, str]:
                        if next(split_iter) or session is None:
                            notes_q.append("")
                            return first
                        raw_texts = {t for t, _ in choices}
                        selected, note = session.choose(en_s, first, choices)
                        # Only keep an unmodified beam from the neural model itself; never substitute words.
                        if selected[0] not in raw_texts:
                            selected = first
                        notes_q.append(note)
                        return selected

                    decoded = list(
                        reader.decode(
                            prompts,
                            reader.engine,
                            choose=_choose if session is not None else None,
                        )
                    )
                else:
                    unique_p = list(dict.fromkeys(raw_spans[i][1] for i in to_decode))
                    mock_map = dict(zip(unique_p, reader.translate(unique_p), strict=True))
                    decoded = []
                    for i in to_decode:
                        pr = raw_spans[i][1]
                        mni_raw, fl_raw = mock_map[pr]
                        if session is not None and mni_raw:
                            _, note = session.choose(pr, (mni_raw, fl_raw), [(mni_raw, fl_raw)])
                            decoded.append((mni_raw, fl_raw))
                            notes_q.append(note)
                        else:
                            decoded.append((mni_raw, fl_raw))
                            notes_q.append("")

                last_decode_pos = 0
                for span_i, (src_span, prompt, split) in enumerate(raw_spans):
                    if not prompt or span_i in unit_map:
                        continue
                    mni, flag = decoded[last_decode_pos]
                    note = notes_q[last_decode_pos] if notes_q else ""
                    last_decode_pos += 1
                    flags: list[str] = []
                    if split:
                        flags.append("split sentence")
                    if mni:
                        mni = format_draft(src_span.strip(), finish_script(mni))
                    doc_flag = document_review(prompt, mni, str(flag or "")) if full_reader else str(flag or "")
                    for item in (doc_flag, *(note.split(" · ") if note else ())):
                        if item and item not in flags:
                            flags.append(item)
                    for vf in mayekverify.verify(prompt, mni):
                        if vf not in flags:
                            flags.append(str(vf))
                    unit_map[span_i] = {
                        "en": src_span.strip(),
                        "mni": mni,
                        "source": "neural",
                        "flags": flags,
                    }
                    if is_single and not split and mni:
                        with self._cache_lock:
                            self._tx_cache[(prompt, check_graph)] = (mni, list(flags))
                            while len(self._tx_cache) > 512:
                                self._tx_cache.popitem(last=False)

        # Reconstruct full text preserving exact paragraph / line formatting
        out_parts: list[str] = []
        results: list[dict[str, object]] = []
        for idx, (src_span, prompt, _) in enumerate(raw_spans):
            if not prompt:
                out_parts.append(src_span)
            else:
                u = unit_map[idx]
                results.append(u)
                prefix_len = len(src_span) - len(src_span.lstrip())
                suffix_len = len(src_span) - len(src_span.rstrip())
                prefix = src_span[:prefix_len] if prefix_len else ""
                suffix = src_span[len(src_span) - suffix_len :] if suffix_len else ""
                out_parts.append(prefix + str(u["mni"]) + suffix)

        mayek_out = "".join(out_parts).strip()
        bengali_out, _ = mayekscript.convert(mayek_out, target="bengali")
        final_out = bengali_out if script == "bengali" else mayek_out
        all_flags = [f for r in results for f in r["flags"]]  # type: ignore[union-attr]
        return {
            "output": final_out,
            "mayek": mayek_out,
            "bengali": bengali_out,
            "units": results,
            "flags": all_flags,
        }

    def convert_script(self, text: str, target: str = "auto") -> dict[str, object]:
        detected = mayekscript.detect_script(text)
        converted, flags = mayekscript.convert(text, target=target)
        return {"detected": detected, "output": converted, "flags": flags}

    def _taught_count(self) -> int:
        if not self.taught_log.is_file():
            return 0
        return sum(1 for line in self.taught_log.read_bytes().splitlines() if line.strip())

    def next_learn_prompt(self, category: str = "all", skip: int = 0) -> dict[str, object]:
        pool = [
            (cat, en)
            for cat, en in MAYEKLEARN_PROMPTS
            if category == "all" or cat == category
        ] or list(MAYEKLEARN_PROMPTS)
        untaught = [(cat, en) for cat, en in pool if self.memory.lookup(en) is None]
        candidates = untaught if untaught else pool
        cat, en = candidates[max(0, skip) % len(candidates)]
        draft_mayek = ""
        draft_bengali = ""
        if self._reader is not None:
            try:
                tx = self.translate_text(en, script="mayek", use_memory=False, check_graph=True)
                draft_mayek = str(tx.get("mayek", ""))
                draft_bengali = str(tx.get("bengali", ""))
            except Exception:
                pass
        return {
            "en": en,
            "category": cat,
            "draft_mayek": draft_mayek,
            "draft_bengali": draft_bengali,
            "untaught_remaining": len(untaught),
            "pool_total": len(pool),
            "memory_total": self.memory.count(),
            "session_taught": self._taught_count(),
            "train_state": dict(self._train_state),
        }

    def submit_learn_pair(
        self, en: str, mni: str, category: str = "custom", auto_mayek: bool = True
    ) -> dict[str, object]:
        en_s, mni_s = en.strip(), mni.strip()
        if not en_s or not mni_s:
            raise ValueError("Provide both the English sentence and your Manipuri translation.")
        # If user typed in Bengali script and auto_mayek is enabled, convert cleanly to Meitei Mayek.
        # Keep direct Meitei Mayek or casual Romanized Manipuri in the main box untouched (no silent c->ꯆ mangling).
        if auto_mayek and mayekscript.detect_script(mni_s) == "bengali":
            mni_s, _ = mayekscript.to_mayek(mni_s)
        saved = self.memory.save(en_s, mni_s)
        self.clear_cache()
        self.taught_log.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "en": en_s,
            "mni": mni_s,
            "category": category,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        with self.taught_log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return {
            "saved": saved,
            "memory_total": self.memory.count(),
            "session_taught": self._taught_count(),
        }

    def train_status(self) -> dict[str, object]:
        return {
            **self._train_state,
            "memory_total": self.memory.count(),
            "session_taught": self._taught_count(),
        }

    def start_background_train(self) -> dict[str, object]:
        with self._train_lock:
            if self._train_state["running"]:
                return self.train_status()
            if not (self.reader_dir / "model.bin").is_file():
                raise ValueError("Offline 200M reader model.bin not found in .work/reader.")
            items = self.memory.all_items()
            if not items:
                raise ValueError("Teach at least 1 sentence before running neural training.")
            self._train_state.update(
                {
                    "running": True,
                    "message": f"Preparing {len(items)} taught sentence(s) for 200M neural fine-tuning...",
                    "steps": 0,
                    "trained_pairs": 0,
                    "loss_start": None,
                    "loss_end": None,
                }
            )
            threading.Thread(
                target=self._run_neural_tune, args=(items,), daemon=True
            ).start()
            return self.train_status()

    def _run_neural_tune(self, items: list[dict[str, str]]) -> None:
        try:
            import sentencepiece as spm
            import torch
            from adapt_reader import blocked as base_blocked
            from mayekgraph import learning
            from mayekgraph.bench import DOCUMENTS, PROBES
            from train_genre import split_piece

            work = self.reader_dir.parent
            tok_path = work / "model.TGT"
            train_db = work / "train.sqlite"
            if not train_db.is_file() and self.graph_path.is_file():
                train_db = self.graph_path
            if not tok_path.is_file() or not train_db.is_file():
                raise ValueError("Training assets (.work/model.TGT and .work/train.sqlite or .work/mayekgraph.sqlite) are required for neural weight updates.")

            reader = self._get_reader()
            sp_tgt = spm.SentencePieceProcessor(model_file=str(tok_path))
            src_vocab = set(
                json.loads((self.reader_dir / "source_vocabulary.json").read_text(encoding="utf-8"))
            )
            tgt_list = json.loads(
                (self.reader_dir / "target_vocabulary.json").read_text(encoding="utf-8")
            )
            tgt_vocab = {tok: i for i, tok in enumerate(tgt_list)}
            try:
                blocked = set(base_blocked())
            except FileNotFoundError:
                blocked = {learning.fingerprint(x) for x, _ in PROBES + DOCUMENTS}

            extra: list[dict[str, str]] = []
            seen_fp: set[str] = set()
            for row in items:
                en_s = row["en"].strip()
                mni_s = (
                    row["mni"]
                    .strip()
                    .replace("‘‘", '"')
                    .replace("’’", '"')
                    .replace("“", '"')
                    .replace("”", '"')
                    .replace("‘", "'")
                    .replace("’", "'")
                )
                if mayekscript.detect_script(mni_s) == "bengali":
                    mni_s, _ = mayekscript.to_mayek(mni_s)
                fp = learning.fingerprint(en_s)
                if fp in blocked or fp in seen_fp:
                    continue
                t = sp_tgt.encode(re.sub('([꯭꯫.,!?;:()"])', r" \1 ", mni_s), out_type=str)
                t = [v for z in t for v in split_piece(z, tgt_vocab)]
                s = reader.encode(en_s)
                if (
                    1 <= len(s) <= 100
                    and 1 <= len(t) <= 110
                    and set(s) <= src_vocab
                    and set(t) <= tgt_vocab.keys()
                ):
                    seen_fp.add(fp)
                    extra.append(
                        {"en": en_s, "mni": mni_s, "kind": "correction", "origin": "human-verified"}
                    )

            if not extra:
                self._train_state.update(
                    {
                        "running": False,
                        "message": "All entries are active in instant Memory (add pure Meitei Mayek sentences <=100 tokens to update neural weights).",
                    }
                )
                return

            parent_delta = self.delta or (self.reader_dir / "fiction.delta")
            if not parent_delta.is_file():
                parent_delta = work / "base.delta"
            if not parent_delta.is_file():
                parent_delta = None
            out_dir = self.memory.path.parent / "mayeklearn-live-tuned"
            if out_dir.exists():
                shutil.rmtree(out_dir)

            device_label = (
                f"GPU ({torch.cuda.get_device_name(0)})"
                if torch.cuda.is_available()
                else "CPU"
            )
            self._train_state["message"] = (
                f"Fine-tuning 200M neural decoder on {device_label} with {len(extra)} taught sentence(s) + replay..."
            )
            t0 = time.time()
            # Ensure standalone installs without BPCC corpus rows in train_db still have replay samples.
            with Graph(train_db) as g:
                has_corpus = g.db.execute(
                    "SELECT 1 FROM node WHERE status='corpus' AND kind='example' LIMIT 1"
                ).fetchone()
                if not has_corpus and len(extra) >= 4:
                    replay_n = max(1, len(extra) // 4)
                    for r in extra[-replay_n:]:
                        r["kind"] = "replay"
                report = learning.tune(
                    g,
                    parent_delta,
                    tok_path,
                    out_dir,
                    blocked,
                    count=min(2000, max(64, len(extra) * 2)),
                    seed=1409,
                    epochs=3,
                    lr=2.4e-5,
                    conservative=False,
                    verify_pairs=False,
                    extra=extra,
                    device="auto",
                    use_amp=True,
                    cosine=True,
                )
            cand = out_dir / "candidate.delta"
            target_delta = self.delta or (self.reader_dir / "fiction.delta")
            shutil.copyfile(cand, target_delta)

            # Hot-swap live reader in RAM with zero downtime!
            threads = min(3, max(1, (os.cpu_count() or 3) - 1))
            new_eng = load_engine(
                self.reader_dir, "fiction", threads=threads, delta_path=target_delta
            )
            with self._lock:
                if self._reader is not None and hasattr(self._reader, "engine"):
                    self._reader.engine = new_eng
                    self._reader.updated = new_eng
            self.clear_cache()

            elapsed = round(time.time() - t0, 1)
            self._train_state.update(
                {
                    "running": False,
                    "steps": report["steps"],
                    "trained_pairs": len(extra),
                    "loss_start": report["losses"][0] if report["losses"] else None,
                    "loss_end": report["losses"][-1] if report["losses"] else None,
                    "updated_at": time.strftime("%H:%M:%S"),
                    "message": (
                        f"✓ Live 200M model updated & hot-reloaded in {elapsed}s "
                        f"({len(extra)} taught pairs, {report['steps']} steps, "
                        f"loss {report['losses'][0]} → {report['losses'][-1]})."
                    ),
                }
            )
        except Exception as exc:
            self._train_state.update(
                {
                    "running": False,
                    "message": f"Training stopped: {exc}",
                }
            )

    def close(self) -> None:
        self.memory.close()
        self._graph.close()


def _font_css() -> str:
    for p in (Path(".work/mayek.ttf"), Path("mayek.ttf")):
        if p.is_file():
            b64 = base64.b64encode(p.read_bytes()).decode("ascii")
            return (
                "@font-face{font-family:'MayekLocal';src:url(data:font/ttf;base64,"
                + b64
                + ") format('truetype');font-display:swap;}"
            )
    return ""


def _icon_link() -> str:
    for p in (Path("android/res/mipmap-xhdpi/ic_launcher.png"), Path(".work/mayek-icon-512.png")):
        if p.is_file():
            b64 = base64.b64encode(p.read_bytes()).decode("ascii")
            return f'<link rel="icon" type="image/png" href="data:image/png;base64,{b64}">'
    return ""


def build_html(token: str) -> bytes:
    font_face = _font_css()
    icon_link = _icon_link()
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
{icon_link}
<title>Mayek AI Studio · Offline English ↔ Manipuri Desktop</title>
<style>
{font_face}
:root {{
  --bg:#080d1a;
  --surface:#0f172a;
  --surface-2:#152038;
  --surface-3:#1d2c4d;
  --border:#293b5f;
  --border-strong:#3b5280;
  --focus:#38bdf8;
  --text:#f8fafc;
  --text-2:#e2e8f0;
  --muted:#cbd5e1;
  --subtle:#94a3b8;
  --accent:#38bdf8;
  --accent-hover:#7dd3fc;
  --accent-ink:#041e30;
  --emerald:#22c55e;
  --amber:#fbbf24;
  --rose:#f87171;
  --radius:14px;
  --radius-sm:9px;
  --shadow:0 14px 34px rgba(2,6,23,.45);
}}
*{{box-sizing:border-box}}
html,body{{height:100%}}
body{{
  margin:0;
  background:radial-gradient(1200px 500px at 15% -10%,rgba(56,189,248,.10),transparent 60%),
             radial-gradient(900px 420px at 88% -12%,rgba(99,102,241,.10),transparent 58%),
             var(--bg);
  color:var(--text);
  font-family:'Inter',system-ui,-apple-system,'Segoe UI','MayekLocal',sans-serif;
  line-height:1.5;
  display:flex;
  flex-direction:column;
}}
button,input,select,textarea{{font-family:inherit;color:var(--text)}}
button{{cursor:pointer;transition:background .14s ease,border-color .14s ease,transform .08s ease}}
button:active:not(:disabled){{transform:translateY(1px)}}
button:focus-visible,textarea:focus-visible,input:focus-visible,select:focus-visible{{
  outline:2px solid var(--focus);
  outline-offset:1px;
}}
.mayek{{
  font-family:'MayekLocal','Noto Sans Meetei Mayek','Nirmala UI',system-ui,sans-serif;
  font-size:17px;
  line-height:1.75;
}}

/* Top Studio Command Bar */
header.topbar{{
  position:sticky;top:0;z-index:30;
  display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px;
  padding:12px 24px;
  background:rgba(15,23,42,.92);
  backdrop-filter:blur(12px);
  border-bottom:1px solid var(--border);
}}
.brand{{display:flex;align-items:center;gap:12px}}
.logo-mark{{
  width:36px;height:36px;border-radius:10px;
  background:linear-gradient(135deg,#38bdf8 0%,#2563eb 100%);
  color:#041527;font-weight:800;font-size:20px;
  display:grid;place-items:center;
  box-shadow:0 4px 14px rgba(56,189,248,.28);
}}
.brand-title{{display:flex;flex-direction:column}}
.brand-title h1{{margin:0;font-size:16px;font-weight:700;letter-spacing:.2px;color:#f8fafc}}
.brand-sub{{font-size:11.5px;color:var(--subtle);letter-spacing:.3px}}

.nav-pills{{
  display:flex;align-items:center;gap:4px;
  background:var(--surface-2);
  padding:4px;border-radius:11px;
  border:1px solid var(--border);
}}
.tab{{
  background:transparent;color:var(--muted);
  border:none;border-radius:8px;
  padding:7px 13px;font-size:13.5px;font-weight:600;
  display:inline-flex;align-items:center;gap:7px;
}}
.tab:hover{{color:#f8fafc;background:rgba(255,255,255,.04)}}
.tab.active{{
  background:var(--surface-3);color:#f8fafc;
  box-shadow:inset 0 0 0 1px var(--border-strong),0 2px 6px rgba(0,0,0,.25);
}}
.kbd{{
  font-size:10.5px;font-weight:600;padding:1px 5px;border-radius:5px;
  background:rgba(15,23,42,.75);color:var(--subtle);border:1px solid var(--border);
}}
.count-pill{{
  font-size:11px;font-weight:700;padding:1px 7px;border-radius:999px;
  background:#1e3a5f;color:#e0f2fe;border:1px solid #38bdf8;
}}

.engine-pill{{
  display:inline-flex;align-items:center;gap:8px;
  font-size:12px;font-weight:600;color:#e2e8f0;
  padding:6px 12px;border-radius:999px;
  background:var(--surface-2);border:1px solid var(--border);
}}
.dot{{width:8px;height:8px;border-radius:50%;background:var(--amber);box-shadow:0 0 8px var(--amber)}}
.dot.ready{{background:var(--emerald);box-shadow:0 0 8px var(--emerald)}}

/* Main Layout */
main{{flex:1;width:100%;max-width:1280px;margin:0 auto;padding:20px 24px}}
.pane{{display:none;animation:fadeIn .14s ease}}
.pane.active{{display:block}}
@keyframes fadeIn{{from{{opacity:.5;transform:translateY(2px)}}to{{opacity:1;transform:none}}}}

/* Split Studio Translator Card */
.studio-shell{{
  background:var(--surface);
  border:1px solid var(--border);
  border-radius:var(--radius);
  box-shadow:var(--shadow);
  overflow:hidden;
}}
.studio-bar{{
  display:grid;grid-template-columns:1fr 1fr;
  border-bottom:1px solid var(--border);
  background:rgba(21,32,56,.65);
}}
.bar-side{{
  display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;
  padding:10px 16px;
}}
.bar-side:first-child{{border-right:1px solid var(--border)}}
.lang-tag{{
  font-size:12px;font-weight:700;letter-spacing:.6px;text-transform:uppercase;
  color:#f8fafc;display:inline-flex;align-items:center;gap:8px;
}}
.lang-dot{{width:7px;height:7px;border-radius:50%;background:var(--accent)}}

.seg-group{{
  display:inline-flex;align-items:center;gap:3px;
  background:var(--bg);padding:3px;border-radius:9px;border:1px solid var(--border);
}}
.seg-btn{{
  background:transparent;color:var(--muted);border:none;border-radius:6px;
  padding:5px 11px;font-size:12.5px;font-weight:600;
}}
.seg-btn:hover{{color:#f8fafc}}
.seg-btn.active{{background:var(--accent);color:var(--accent-ink);font-weight:700}}

.studio-grid{{display:grid;grid-template-columns:1fr 1fr}}
.editor-col{{display:flex;flex-direction:column;min-height:270px}}
.editor-col:first-child{{border-right:1px solid var(--border)}}
.editor-area{{
  flex:1;width:100%;border:none;border-radius:0;
  background:transparent;color:#f8fafc;
  padding:16px 18px;font-size:15.5px;line-height:1.65;
  resize:vertical;min-height:230px;
}}
.editor-area::placeholder{{color:var(--subtle)}}
.editor-area:focus-visible{{outline:none;background:rgba(56,189,248,.025)}}
.editor-area.output-box{{background:rgba(21,32,56,.32)}}

.sample-strip{{
  display:flex;flex-wrap:wrap;align-items:center;gap:6px;
  padding:8px 16px;border-top:1px solid rgba(41,59,95,.55);
  background:rgba(15,23,42,.5);
}}
.sample-label{{font-size:11.5px;font-weight:600;color:var(--subtle);margin-right:2px}}
.chip{{
  background:var(--surface-2);color:var(--muted);
  border:1px solid var(--border);border-radius:999px;
  padding:3px 10px;font-size:12px;font-weight:500;
}}
.chip:hover{{color:#f8fafc;border-color:var(--accent);background:var(--surface-3)}}

.studio-foot{{
  display:grid;grid-template-columns:1fr 1fr;
  border-top:1px solid var(--border);
  background:var(--surface-2);
}}
.foot-side{{
  display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;
  padding:11px 16px;
}}
.foot-side:first-child{{border-right:1px solid var(--border)}}

/* Buttons & Controls */
.btn-primary{{
  background:var(--accent);color:var(--accent-ink);
  border:none;border-radius:var(--radius-sm);
  padding:9px 18px;font-weight:700;font-size:13.5px;
  display:inline-flex;align-items:center;gap:8px;
  box-shadow:0 4px 14px rgba(56,189,248,.22);
}}
.btn-primary:hover:not(:disabled){{background:var(--accent-hover)}}
.btn-primary:disabled{{opacity:.55;cursor:wait}}
.btn-primary .kbd{{background:rgba(4,30,48,.2);color:#041e30;border-color:rgba(4,30,48,.28)}}

.btn-ghost{{
  background:var(--surface-2);color:#f1f5f9;
  border:1px solid var(--border);border-radius:8px;
  padding:6px 11px;font-size:12.5px;font-weight:600;
  display:inline-flex;align-items:center;gap:6px;
}}
.btn-ghost:hover:not(:disabled){{background:var(--surface-3);border-color:var(--border-strong)}}
.btn-ghost:disabled{{opacity:.45;cursor:not-allowed}}
.btn-danger{{color:#fecaca;border-color:#7f1d1d;background:#2a1215}}
.btn-danger:hover{{background:#451a1f;border-color:#ef4444}}

.toggle-pill{{
  display:inline-flex;align-items:center;gap:6px;
  font-size:12.5px;font-weight:600;color:var(--muted);
  padding:5px 10px;border-radius:8px;
  background:var(--surface);border:1px solid var(--border);
  cursor:pointer;user-select:none;
}}
.toggle-pill input{{width:auto;margin:0;accent-color:var(--accent)}}
.toggle-pill:hover{{color:#f8fafc;border-color:var(--border-strong)}}

.meta-text{{font-size:12.5px;color:var(--muted)}}
.alt-strip{{
  margin-top:12px;padding:11px 16px;
  background:var(--surface);border:1px solid var(--border);border-radius:11px;
  display:none;align-items:center;justify-content:space-between;gap:12px;
}}
.alt-strip.visible{{display:flex}}
.alt-text{{color:var(--text-2);font-size:15.5px;word-break:break-word}}

/* Badges & Flags */
.flags{{display:flex;flex-wrap:wrap;gap:6px;align-items:center}}
.flag{{
  font-size:12px;font-weight:600;padding:3px 10px;border-radius:999px;
  background:#3b2106;color:#fde68a;border:1px solid #d97706;
}}
.flag.ok{{background:#06321b;color:#bbf7d0;border-color:#22c55e}}
.src-badge{{
  font-size:11px;font-weight:700;padding:2px 8px;border-radius:999px;text-transform:uppercase;letter-spacing:.4px;
}}
.src-neural{{background:#172e54;color:#bae6fd;border:1px solid #0284c7}}
.src-memory{{background:#063720;color:#bbf7d0;border:1px solid #16a34a}}
.src-cache{{background:#281f54;color:#ddd6fe;border:1px solid #7c3aed}}

/* Sentence Breakdown & Inline Quick-Teach */
.section-card{{
  margin-top:16px;background:var(--surface);
  border:1px solid var(--border);border-radius:var(--radius);
  padding:16px 18px;box-shadow:var(--shadow);
}}
.section-head{{
  display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;
  margin-bottom:12px;
}}
.section-head h2{{margin:0;font-size:14.5px;font-weight:700;color:#f8fafc}}
.unit-list{{display:flex;flex-direction:column;gap:10px}}
.unit-item{{
  background:var(--surface-2);border:1px solid var(--border);
  border-radius:10px;padding:12px 14px;
}}
.unit-top{{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px}}
.unit-cols{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
.unit-en{{font-size:14px;color:var(--text-2)}}
.unit-mni{{color:#f8fafc}}
.inline-edit{{
  margin-top:10px;padding-top:10px;border-top:1px dashed var(--border);
  display:none;flex-direction:column;gap:8px;
}}
.inline-edit.open{{display:flex}}

/* Generic Forms, Cards, Keycaps, Dropzone & Tables */
.grid-2{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
.field-label{{display:block;font-size:12.5px;font-weight:600;color:var(--muted);margin-bottom:6px}}
input.text-in,select.select-in,textarea.box-in{{
  width:100%;background:var(--surface-2);color:#f8fafc;
  border:1px solid var(--border);border-radius:9px;padding:10px 12px;font-size:14.5px;
}}
input.text-in::placeholder,textarea.box-in::placeholder{{color:var(--subtle)}}

.keycap-bar{{
  display:flex;flex-wrap:wrap;gap:6px;margin-top:12px;
  padding:10px 12px;background:var(--surface-2);border:1px solid var(--border);border-radius:10px;
}}
.keycap{{
  background:var(--surface);color:#f8fafc;border:1px solid var(--border);
  border-radius:7px;padding:4px 9px;font-size:12.5px;
  display:inline-flex;align-items:center;gap:5px;
}}
.keycap:hover{{border-color:var(--accent);background:var(--surface-3)}}
.keycap code{{color:var(--accent);font-weight:700}}

.dropzone{{
  border:2px dashed var(--border-strong);border-radius:12px;
  background:rgba(21,32,56,.5);padding:24px 18px;text-align:center;
  cursor:pointer;transition:border-color .15s,background .15s;
}}
.dropzone:hover,.dropzone.dragover{{border-color:var(--accent);background:rgba(56,189,248,.07)}}
.stats-row{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:14px}}
.stat-tile{{background:var(--surface-2);border:1px solid var(--border);border-radius:10px;padding:10px 13px}}
.stat-val{{font-size:18px;font-weight:800;color:#f8fafc}}
.stat-lbl{{font-size:11.5px;color:var(--subtle);text-transform:uppercase;letter-spacing:.4px}}

table{{width:100%;border-collapse:collapse;margin-top:12px}}
th,td{{text-align:left;padding:11px 12px;border-bottom:1px solid var(--border);font-size:14px;color:#f1f5f9;vertical-align:middle}}
th{{color:var(--muted);font-size:11.5px;text-transform:uppercase;letter-spacing:.5px;background:rgba(21,32,56,.5)}}
tr:hover td{{background:rgba(255,255,255,.02)}}

/* Toast & Footer */
.toast{{
  position:fixed;right:22px;bottom:22px;z-index:80;
  background:#0f2942;color:#f8fafc;border:1px solid var(--accent);
  border-radius:10px;padding:10px 15px;font-size:13px;font-weight:600;
  box-shadow:0 10px 25px rgba(0,0,0,.45);
  opacity:0;transform:translateY(8px);pointer-events:none;
  transition:opacity .18s ease,transform .18s ease;
}}
.toast.show{{opacity:1;transform:none}}

footer.app-foot{{
  max-width:1280px;width:100%;margin:18px auto 0;padding:14px 24px 22px;
  border-top:1px solid var(--border);
  display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px;
  font-size:12.5px;color:var(--muted);
}}
footer.app-foot a{{color:var(--accent);text-decoration:none;font-weight:600}}
footer.app-foot a:hover{{text-decoration:underline}}

@media(max-width:920px){{
  .studio-bar,.studio-grid,.studio-foot,.grid-2,.unit-cols{{grid-template-columns:1fr}}
  .bar-side:first-child,.editor-col:first-child,.foot-side:first-child{{border-right:none;border-bottom:1px solid var(--border)}}
  .stats-row{{grid-template-columns:1fr 1fr}}
}}
</style>
</head>
<body>
<header class="topbar">
  <div class="brand">
    <div class="logo-mark mayek" aria-hidden="true">ꯃ</div>
    <div class="brand-title">
      <h1>Mayek AI Studio</h1>
      <span class="brand-sub">Offline Neural English ↔ Manipuri · MayekGraph · MayekScript</span>
    </div>
  </div>

  <nav class="nav-pills" aria-label="Workspace navigation">
    <button class="tab active" data-tab="translate">Translate <span class="kbd">Alt+1</span></button>
    <button class="tab" data-tab="script">Script &amp; Typing <span class="kbd">Alt+2</span></button>
    <button class="tab" data-tab="document">Document (.txt) <span class="kbd">Alt+3</span></button>
    <button class="tab" data-tab="memory">Memory <span class="count-pill" id="memCountBadge">0</span></button>
    <button class="tab" data-tab="learn">MayekLearn <span class="kbd">Alt+5</span></button>
  </nav>

  <div class="engine-pill" title="100% Local Offline Execution">
    <span class="dot" id="statusDot"></span>
    <span id="statusBadge">Offline Ready</span>
  </div>
</header>

<main>
  <!-- WORKSPACE 1: TRANSLATE -->
  <section id="tab-translate" class="pane active">
    <div class="studio-shell">
      <div class="studio-bar">
        <div class="bar-side">
          <span class="lang-tag"><span class="lang-dot"></span> English · Source</span>
          <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">
            <select id="modelSelect" class="text-in" style="width:auto;max-width:250px;padding:5px 10px;font-size:12.5px" title="Switch 200M Domain Profile">
              <option value="champion">Champion 200M (All Domains)</option>
            </select>
            <button class="btn-ghost" id="btnPaste" title="Paste from clipboard">Paste</button>
            <button class="btn-ghost" id="btnClear" title="Clear input">Clear</button>
          </div>
        </div>
        <div class="bar-side">
          <div class="seg-group" role="tablist" aria-label="Target Manipuri script">
            <button class="seg-btn active" data-out-script="mayek">ꯃꯩꯇꯩ ꯃꯌꯦꯛ · Meitei Mayek</button>
            <button class="seg-btn" data-out-script="bengali">মৈতৈ ময়েক · Bengali</button>
          </div>
          <select id="outScript" hidden aria-hidden="true">
            <option value="mayek" selected>mayek</option>
            <option value="bengali">bengali</option>
          </select>
          <div style="display:flex;gap:6px">
            <button class="btn-ghost" id="btnCopy">Copy</button>
            <button class="btn-ghost" id="btnSendTeach">Teach Memory</button>
          </div>
        </div>
      </div>

      <div class="studio-grid">
        <div class="editor-col">
          <textarea id="enInput" class="editor-area" placeholder="Type or paste English sentences, news paragraphs, or stories..."></textarea>
          <div class="sample-strip">
            <span class="sample-label">Try sample:</span>
            <button class="chip" data-sample="When a bamboo tip rises too high, a crow perches and snaps it.">Folktale Proverb</button>
            <button class="chip" data-sample="Villagers faced hardships due to poor roads and lack of drinking water.">Local News</button>
            <button class="chip" data-sample="This computer runs the software.">Context Sense</button>
            <button class="chip" data-sample="Coins made of bell metal and copper were widely used in ancient Manipur.">History</button>
          </div>
        </div>
        <div class="editor-col">
          <textarea id="mniOutput" class="editor-area output-box mayek" readonly placeholder="Manipuri translation appears here..."></textarea>
        </div>
      </div>

      <div class="studio-foot">
        <div class="foot-side">
          <div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px">
            <label class="toggle-pill"><input type="checkbox" id="chkMemory" checked> Memory</label>
            <label class="toggle-pill"><input type="checkbox" id="chkGraph" checked> MayekGraph</label>
            <label class="toggle-pill" title="Automatically translate 650ms after typing stops"><input type="checkbox" id="chkAutoTx"> Live Auto</label>
            <span class="meta-text" id="charCount">0 words · 0 chars</span>
          </div>
          <button class="btn-primary" id="btnTranslate">Translate <span class="kbd">Ctrl+↵</span></button>
        </div>
        <div class="foot-side">
          <span class="meta-text" id="txStatus">Warming up local offline neural model...</span>
          <div id="txFlags" class="flags"></div>
        </div>
      </div>
    </div>

    <div id="altStrip" class="alt-strip">
      <div>
        <div class="field-label" id="altLabel" style="margin-bottom:2px">Companion Script</div>
        <div id="altScript" class="alt-text mayek"></div>
      </div>
      <button class="btn-ghost" id="btnCopyAlt">Copy Companion</button>
    </div>

    <div id="unitSection" class="section-card" style="display:none">
      <div class="section-head">
        <h2>Sentence Inspector &amp; Inline Refinement</h2>
        <span class="meta-text">Click "Refine" on any sentence to teach a preferred translation with instant recall</span>
      </div>
      <div id="unitList" class="unit-list"></div>
    </div>
  </section>

  <!-- WORKSPACE 2: SCRIPT & PHONETIC TYPING -->
  <section id="tab-script" class="pane">
    <div class="studio-shell">
      <div class="studio-bar" style="grid-template-columns:1fr">
        <div class="bar-side" style="border-right:none">
          <div class="seg-group" id="scModeGroup">
            <button class="seg-btn active" data-sc-mode="from-latin">Phonetic Latin → ꯃꯌꯦꯛ</button>
            <button class="seg-btn" data-sc-mode="auto">Auto-Detect</button>
            <button class="seg-btn" data-sc-mode="mayek">বাংলা → ꯃꯌꯦꯛ</button>
            <button class="seg-btn" data-sc-mode="bengali">ꯃꯌꯦꯛ → বাংলা</button>
            <button class="seg-btn" data-sc-mode="swap">Swap Both</button>
          </div>
          <select id="scTarget" hidden aria-hidden="true">
            <option value="from-latin" selected>from-latin</option>
            <option value="auto">auto</option>
            <option value="mayek">mayek</option>
            <option value="bengali">bengali</option>
            <option value="swap">swap</option>
          </select>
          <div style="display:flex;gap:6px">
            <button class="btn-ghost" id="btnSwapScriptIO">⇄ Use Output as Input</button>
            <button class="btn-primary" id="btnConvert" style="padding:7px 14px">Convert</button>
          </div>
        </div>
      </div>

      <div class="studio-grid">
        <div class="editor-col">
          <textarea id="scInput" class="editor-area mayek" placeholder="Type Romanized Manipuri live (e.g. khurumjari. eikhoigi kangleipaak.) or paste Meitei Mayek / Bengali..."></textarea>
        </div>
        <div class="editor-col">
          <textarea id="scOutput" class="editor-area output-box mayek" readonly placeholder="Converted script appears live here..."></textarea>
        </div>
      </div>

      <div class="studio-foot">
        <div class="foot-side">
          <span class="meta-text" id="scStatus">Live phonetic conversion active.</span>
          <button class="btn-ghost" id="btnClearScript">Clear</button>
        </div>
        <div class="foot-side">
          <span class="meta-text">Zero-dependency offline converter</span>
          <button class="btn-ghost" id="btnCopyScript">Copy Converted</button>
        </div>
      </div>
    </div>

    <div class="keycap-bar" aria-label="Phonetic guide and quick insert">
      <span class="sample-label" style="align-self:center">Phonetic &amp; click-to-insert:</span>
      <button class="keycap" data-ins="ꯥ"><code>aa</code> ꯥ</button>
      <button class="keycap" data-ins="ꯤ"><code>i/ee</code> ꯤ</button>
      <button class="keycap" data-ins="ꯨ"><code>u/oo</code> ꯨ</button>
      <button class="keycap" data-ins="ꯦ"><code>e</code> ꯦ</button>
      <button class="keycap" data-ins="ꯩ"><code>ei</code> ꯩ</button>
      <button class="keycap" data-ins="ꯣ"><code>o</code> ꯣ</button>
      <button class="keycap" data-ins="ꯧ"><code>ou</code> ꯧ</button>
      <button class="keycap" data-ins="ꯪ"><code>ng</code> ꯪ</button>
      <button class="keycap" data-ins="꯭"><code>apun</code> ꯭</button>
      <button class="keycap" data-ins="꯫"><code>.</code> ꯫</button>
    </div>
  </section>

  <!-- WORKSPACE 3: DOCUMENT STUDIO -->
  <section id="tab-document" class="pane">
    <div class="section-card" style="margin-top:0">
      <div class="section-head">
        <h2>Offline Batch Document Translator (.txt)</h2>
        <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center">
          <select id="docScript" class="select-in" style="width:auto;padding:7px 11px;font-size:13px">
            <option value="mayek">Export: Meitei Mayek (.mayek.txt)</option>
            <option value="bengali">Export: Bengali Script (.bengali.txt)</option>
          </select>
          <button class="btn-primary" id="btnRunDoc">Translate File</button>
          <button class="btn-ghost" id="btnDownloadDoc" disabled>Download Translation</button>
          <button class="btn-ghost" id="btnDownloadLog" disabled>Download Audit (.jsonl)</button>
        </div>
      </div>

      <div class="dropzone" id="docDropzone">
        <input type="file" id="docFile" accept=".txt,text/plain" style="display:none">
        <div style="font-size:15px;font-weight:700;color:#f8fafc" id="docFileName">Drop a UTF-8 .txt file here, or click to browse</div>
        <div class="meta-text" style="margin-top:4px" id="docStatus">Preserves paragraph formatting, applies Memory + MayekGraph, and generates a sentence audit log.</div>
      </div>

      <div class="stats-row">
        <div class="stat-tile"><div class="stat-val" id="stSentences">0</div><div class="stat-lbl">Sentences</div></div>
        <div class="stat-tile"><div class="stat-val" id="stMemory">0</div><div class="stat-lbl">Memory / Cache Hits</div></div>
        <div class="stat-tile"><div class="stat-val" id="stFlags">0</div><div class="stat-lbl">Review Flags</div></div>
        <div class="stat-tile"><div class="stat-val" id="stTime">—</div><div class="stat-lbl">Elapsed</div></div>
      </div>

      <label class="field-label" for="docPreview" style="margin-top:14px">Translated Document Preview</label>
      <textarea id="docPreview" class="box-in mayek" readonly style="min-height:240px" placeholder="Translated document output will appear here..."></textarea>
    </div>
  </section>

  <!-- WORKSPACE 4: TEACH & MEMORY -->
  <section id="tab-memory" class="pane">
    <div class="section-card" style="margin-top:0">
      <div class="section-head">
        <h2>Personal Translation Memory &amp; Glossary</h2>
        <div style="display:flex;gap:8px">
          <button class="btn-ghost" id="btnExportMem">Export .jsonl</button>
        </div>
      </div>

      <div class="grid-2">
        <div>
          <label class="field-label" for="teachEn">English Sentence or Term</label>
          <input id="teachEn" class="text-in" placeholder="e.g. Where are you going?">
        </div>
        <div>
          <label class="field-label" for="teachMni">Preferred Meitei Mayek Translation</label>
          <input id="teachMni" class="text-in mayek" placeholder="e.g. ꯅꯪ ꯀꯗꯥꯏꯗ ꯆꯠꯀꯗꯒꯦ?">
          <input id="teachLatin" class="text-in" placeholder="Phonetic keyboard helper: type e.g. nang kadaaida chatkadage?" style="margin-top:8px;font-size:13px">
        </div>
      </div>

      <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;margin-top:12px">
        <div style="display:flex;align-items:center;gap:10px">
          <button class="btn-primary" id="btnSaveMemory">Save to Memory</button>
          <span id="memStatus" class="meta-text"></span>
        </div>
        <input id="searchMem" class="text-in" placeholder="Filter saved memory..." style="max-width:280px">
      </div>

      <table>
        <thead><tr><th style="width:42%">English</th><th style="width:42%">Meitei Mayek</th><th style="width:16%">Actions</th></tr></thead>
        <tbody id="memRows"></tbody>
      </table>
    </div>
  </section>

  <!-- WORKSPACE 5: MAYEKLEARN INTERACTIVE COACH -->
  <section id="tab-learn" class="pane">
    <div class="section-card" style="margin-top:0">
      <div class="section-head">
        <div>
          <h2 style="font-size:17px">MayekLearn · Interactive AI Teacher</h2>
          <div class="meta-text">Translate each English sentence into Manipuri (Meitei Mayek, Bengali script, or Phonetic Latin) to teach the model.</div>
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center">
          <span class="count-pill" id="learnProgressPill" style="padding:5px 11px;font-size:12.5px">Taught: 0</span>
          <button class="btn-primary" id="btnTrainNeural" title="Fine-tune the 200M CTranslate2 neural decoder on your taught pairs in the background">⚡ Train 200M Neural Model</button>
        </div>
      </div>

      <div id="learnTrainBanner" style="margin-bottom:14px;padding:10px 14px;border-radius:10px;background:var(--surface-2);border:1px solid var(--border);font-size:13px;color:var(--text-2)">
        Every submitted translation is active immediately in Memory, and you can click <strong>⚡ Train 200M Neural Model</strong> anytime to bake your lessons directly into the neural weights.
      </div>

      <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;margin-bottom:14px">
        <div class="seg-group" id="learnCatGroup">
          <button class="seg-btn active" data-lcat="all">All Prompts</button>
          <button class="seg-btn" data-lcat="idioms">Idioms &amp; Metaphors</button>
          <button class="seg-btn" data-lcat="everyday">Everyday</button>
          <button class="seg-btn" data-lcat="culture">Culture &amp; Proverbs</button>
          <button class="seg-btn" data-lcat="news">News &amp; Civic</button>
          <button class="seg-btn" data-lcat="dialogue">Expressive</button>
        </div>
        <div style="display:flex;gap:8px">
          <button class="btn-ghost" id="btnCustomPrompt">✎ Custom English</button>
          <button class="btn-ghost" id="btnSkipPrompt">Skip / Next Prompt →</button>
        </div>
      </div>

      <!-- English Prompt Card -->
      <div style="background:var(--surface-2);border:1px solid var(--border-strong);border-radius:12px;padding:16px 18px;margin-bottom:14px">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px">
          <span class="src-badge src-neural" id="learnCatBadge">PROMPT</span>
          <span class="meta-text" id="learnRemainingText"></span>
        </div>
        <div id="learnPromptDisplay" style="font-size:20px;font-weight:700;color:#f8fafc;line-height:1.45">Loading English sentence...</div>
        <input id="learnCustomEn" class="text-in" style="display:none;margin-top:8px;font-size:17px;font-weight:600" placeholder="Type or paste your own English sentence to teach...">

        <div id="learnDraftBox" style="margin-top:12px;padding-top:10px;border-top:1px dashed var(--border);display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px">
          <div>
            <span class="meta-text" style="font-size:11.5px;text-transform:uppercase;letter-spacing:.4px">Current AI Draft (for reference):</span>
            <div id="learnAiDraft" class="mayek" style="color:var(--muted);font-size:15.5px;margin-top:2px">—</div>
          </div>
          <button class="btn-ghost" id="btnUseAiDraft">Copy Draft to Edit</button>
        </div>
      </div>

      <!-- User Manipuri Input Card -->
      <div>
        <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px">
          <label class="field-label" for="learnMni" style="margin:0">Your Manipuri Translation (Meitei Mayek or Bengali Script)</label>
          <label class="toggle-pill" style="padding:3px 9px;font-size:12px">
            <input type="checkbox" id="chkLearnAutoMayek" checked> Auto-convert Bengali → ꯃꯌꯦꯛ on save
          </label>
        </div>
        <textarea id="learnMni" class="box-in mayek" style="min-height:110px;font-size:18px" placeholder="Type your Manipuri translation here (Meitei Mayek ꯃꯩꯇꯩ ꯃꯌꯦꯛ or Bengali মৈতৈ ময়েক)..."></textarea>
        <input id="learnLatin" class="text-in" style="margin-top:8px;font-size:14px" placeholder="No Manipuri keyboard? Type phonetic Romanized Manipuri here (e.g. eikhoi yumda chatlasi.) → fills Meitei Mayek live above">

        <div class="keycap-bar" style="margin-top:10px">
          <span class="sample-label" style="align-self:center">Quick insert:</span>
          <button class="keycap" data-lins="ꯥ"><code>aa</code> ꯥ</button>
          <button class="keycap" data-lins="ꯤ"><code>i</code> ꯤ</button>
          <button class="keycap" data-lins="ꯨ"><code>u</code> ꯨ</button>
          <button class="keycap" data-lins="ꯦ"><code>e</code> ꯦ</button>
          <button class="keycap" data-lins="ꯩ"><code>ei</code> ꯩ</button>
          <button class="keycap" data-lins="ꯣ"><code>o</code> ꯣ</button>
          <button class="keycap" data-lins="ꯧ"><code>ou</code> ꯧ</button>
          <button class="keycap" data-lins="ꯪ"><code>ng</code> ꯪ</button>
          <button class="keycap" data-lins="꯭"><code>apun</code> ꯭</button>
          <button class="keycap" data-lins="꯫"><code>.</code> ꯫</button>
        </div>

        <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;margin-top:14px">
          <span class="meta-text">Unrestricted teaching — your exact translation is stored without word substitution or filtering.</span>
          <button class="btn-primary" id="btnSubmitLearn" style="padding:11px 22px;font-size:14.5px">✓ Teach &amp; Next Sentence <span class="kbd">Ctrl+↵</span></button>
        </div>
      </div>

      <div id="learnHistoryWrap" style="margin-top:18px;display:none">
        <div class="field-label">Taught in This Session</div>
        <div id="learnHistoryList" class="unit-list"></div>
      </div>
    </div>
  </section>
</main>

<footer class="app-foot">
  <div><strong style="color:#f8fafc">Author:</strong> SB LUWANG &nbsp;·&nbsp; <strong style="color:#f8fafc">Company:</strong> OMEGA OFFSET PRINTERS</div>
  <div>
    <a href="https://omegaoffsetprinters.in" target="_blank" rel="noopener">omegaoffsetprinters.in</a>
    &nbsp;·&nbsp; <a href="mailto:mail@omegaoffsetprinters.com">mail@omegaoffsetprinters.com</a>
    &nbsp;·&nbsp; <span style="color:#e2e8f0">+91-9774991814</span>
  </div>
</footer>

<div id="toast" class="toast" role="status" aria-live="polite"></div>

<script>
const TOKEN = {json.dumps(token)};
let toastTimer = null;
function notify(msg) {{
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('show'), 2100);
}}

async function api(path, body) {{
  const res = await fetch(path, {{
    method: body === undefined ? 'GET' : 'POST',
    headers: {{'Content-Type': 'application/json', 'X-Mayek-Token': TOKEN}},
    body: body === undefined ? undefined : JSON.stringify(body),
  }});
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || 'Request failed');
  return data;
}}

function switchTab(name) {{
  document.querySelectorAll('.tab,.pane').forEach(el => el.classList.remove('active'));
  const btn = document.querySelector(`.tab[data-tab="${{name}}"]`);
  if (btn) btn.classList.add('active');
  const pane = document.getElementById('tab-' + name);
  if (pane) pane.classList.add('active');
  if (name === 'memory') loadMemory();
  if (name === 'learn') loadNextLearnPrompt();
}}
document.querySelectorAll('.tab').forEach(btn => btn.onclick = () => switchTab(btn.dataset.tab));
document.addEventListener('keydown', e => {{
  if (e.altKey && !e.ctrlKey && !e.shiftKey) {{
    const map = {{'1': 'translate', '2': 'script', '3': 'document', '4': 'memory', '5': 'learn'}};
    if (map[e.key]) {{ e.preventDefault(); switchTab(map[e.key]); }}
  }}
}});

/* Translate Workspace */
let lastTxResult = null, lastTxInput = '', autoTxTimer = null;
const enInput = document.getElementById('enInput');
const outScript = document.getElementById('outScript');

function updateCounts() {{
  const raw = enInput.value.trim();
  const words = raw ? raw.split(/\\s+/).length : 0;
  document.getElementById('charCount').textContent = `${{words}} word${{words === 1 ? '' : 's'}} · ${{enInput.value.length}} chars`;
}}
enInput.addEventListener('input', () => {{
  updateCounts();
  if (document.getElementById('chkAutoTx').checked && enInput.value.trim()) {{
    clearTimeout(autoTxTimer);
    autoTxTimer = setTimeout(doTranslate, 650);
  }}
}});

document.querySelectorAll('[data-out-script]').forEach(btn => btn.onclick = () => {{
  document.querySelectorAll('[data-out-script]').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  outScript.value = btn.dataset.outScript;
  if (lastTxResult && enInput.value.trim() === lastTxInput) renderScriptOutput();
}});

document.querySelectorAll('[data-sample]').forEach(chip => chip.onclick = () => {{
  enInput.value = chip.dataset.sample;
  updateCounts();
  doTranslate();
}});

document.getElementById('btnPaste').onclick = async () => {{
  try {{
    const t = await navigator.clipboard.readText();
    if (t) {{ enInput.value = t; updateCounts(); enInput.focus(); }}
  }} catch (_) {{ enInput.focus(); }}
}};
document.getElementById('btnClear').onclick = () => {{
  enInput.value = '';
  document.getElementById('mniOutput').value = '';
  document.getElementById('altStrip').classList.remove('visible');
  document.getElementById('unitSection').style.display = 'none';
  document.getElementById('txFlags').innerHTML = '';
  lastTxResult = null; lastTxInput = '';
  updateCounts();
  enInput.focus();
}};

function renderScriptOutput() {{
  if (!lastTxResult) return;
  const script = outScript.value;
  document.getElementById('mniOutput').value = script === 'bengali' ? lastTxResult.bengali : lastTxResult.mayek;
  const strip = document.getElementById('altStrip');
  if (lastTxResult.mayek || lastTxResult.bengali) {{
    strip.classList.add('visible');
    document.getElementById('altLabel').textContent = script === 'mayek'
      ? 'Bengali Script Companion'
      : 'Meitei Mayek Companion';
    document.getElementById('altScript').textContent = script === 'mayek'
      ? lastTxResult.bengali
      : lastTxResult.mayek;
  }} else {{
    strip.classList.remove('visible');
  }}
}}

function renderUnits(units) {{
  const sec = document.getElementById('unitSection');
  const box = document.getElementById('unitList');
  box.innerHTML = '';
  if (!units || !units.length) {{ sec.style.display = 'none'; return; }}
  sec.style.display = 'block';
  units.forEach((u, i) => {{
    const item = document.createElement('div');
    item.className = 'unit-item';
    const srcClass = u.source === 'memory' ? 'src-memory' : (u.source === 'cache' ? 'src-cache' : 'src-neural');
    const srcLabel = u.source === 'memory' ? 'Memory Match' : (u.source === 'cache' ? 'Instant Cache' : '200M Neural');

    const top = document.createElement('div');
    top.className = 'unit-top';
    const leftMeta = document.createElement('div');
    leftMeta.style.cssText = 'display:flex;flex-wrap:wrap;align-items:center;gap:8px';
    const idxSpan = document.createElement('span');
    idxSpan.className = 'meta-text';
    idxSpan.textContent = '#' + (i + 1);
    const badge = document.createElement('span');
    badge.className = 'src-badge ' + srcClass;
    badge.textContent = srcLabel;
    leftMeta.append(idxSpan, badge);
    (u.flags || []).forEach(f => {{
      const fl = document.createElement('span');
      fl.className = 'flag';
      fl.textContent = f;
      leftMeta.appendChild(fl);
    }});

    const btnRefine = document.createElement('button');
    btnRefine.className = 'btn-ghost';
    btnRefine.textContent = 'Refine & Save';
    top.append(leftMeta, btnRefine);

    const cols = document.createElement('div');
    cols.className = 'unit-cols';
    const enDiv = document.createElement('div');
    enDiv.className = 'unit-en';
    enDiv.textContent = u.en;
    const mniDiv = document.createElement('div');
    mniDiv.className = 'unit-mni mayek';
    mniDiv.textContent = u.mni;
    cols.append(enDiv, mniDiv);

    const editor = document.createElement('div');
    editor.className = 'inline-edit';
    const editMni = document.createElement('input');
    editMni.className = 'text-in mayek';
    editMni.value = u.mni;
    const editLat = document.createElement('input');
    editLat.className = 'text-in';
    editLat.style.fontSize = '13px';
    editLat.placeholder = 'Optional phonetic Latin helper (e.g. khurumjari.) → updates Meitei Mayek live';
    let latT = null;
    editLat.addEventListener('input', () => {{
      clearTimeout(latT);
      if (!editLat.value) return;
      latT = setTimeout(async () => {{
        try {{
          const r = await api('/api/script', {{text: editLat.value, target: 'from-latin'}});
          editMni.value = r.output;
        }} catch (_) {{}}
      }}, 80);
    }});
    const actRow = document.createElement('div');
    actRow.style.cssText = 'display:flex;gap:8px';
    const btnSaveInline = document.createElement('button');
    btnSaveInline.className = 'btn-primary';
    btnSaveInline.style.padding = '7px 14px';
    btnSaveInline.textContent = 'Save Correction';
    const btnCancelInline = document.createElement('button');
    btnCancelInline.className = 'btn-ghost';
    btnCancelInline.textContent = 'Cancel';
    btnCancelInline.onclick = () => editor.classList.remove('open');
    btnSaveInline.onclick = async () => {{
      try {{
        await api('/api/memory', {{en: u.en, mni: editMni.value}});
        notify('Saved correction to Memory');
        refreshStatus();
        doTranslate();
      }} catch (err) {{
        notify('Error: ' + err.message);
      }}
    }};
    actRow.append(btnSaveInline, btnCancelInline);
    editor.append(editMni, editLat, actRow);

    btnRefine.onclick = () => {{
      editor.classList.toggle('open');
      if (editor.classList.contains('open')) editMni.focus();
    }};

    item.append(top, cols, editor);
    box.appendChild(item);
  }});
}}

async function doTranslate() {{
  const text = enInput.value.trim();
  if (!text) return;
  const btn = document.getElementById('btnTranslate');
  btn.disabled = true;
  const t0 = performance.now();
  document.getElementById('txStatus').textContent = 'Translating offline...';
  try {{
    const script = outScript.value;
    const data = await api('/api/translate', {{
      text, script,
      use_memory: document.getElementById('chkMemory').checked,
      check_graph: document.getElementById('chkGraph').checked,
    }});
    lastTxResult = data;
    lastTxInput = text;
    renderScriptOutput();
    renderUnits(data.units);
    const flagsBox = document.getElementById('txFlags');
    flagsBox.innerHTML = '';
    if (!data.flags.length) {{
      flagsBox.innerHTML = '<span class="flag ok">✓ Verified Clean</span>';
    }} else {{
      [...new Set(data.flags)].forEach(f => {{
        const s = document.createElement('span');
        s.className = 'flag'; s.textContent = f; flagsBox.appendChild(s);
      }});
    }}
    const ms = Math.round(performance.now() - t0);
    document.getElementById('txStatus').textContent = `Translated ${{data.units.length}} sentence${{data.units.length === 1 ? '' : 's'}} in ${{ms}} ms`;
  }} catch (e) {{
    document.getElementById('txStatus').textContent = 'Error: ' + e.message;
  }} finally {{ btn.disabled = false; }}
}}
document.getElementById('btnTranslate').onclick = doTranslate;
enInput.addEventListener('keydown', e => {{ if (e.ctrlKey && e.key === 'Enter') {{ e.preventDefault(); doTranslate(); }} }});
document.getElementById('btnCopy').onclick = () => {{
  const val = document.getElementById('mniOutput').value;
  if (!val) return;
  navigator.clipboard.writeText(val);
  notify('Copied translation to clipboard');
}};
document.getElementById('btnCopyAlt').onclick = () => {{
  const val = document.getElementById('altScript').textContent;
  if (!val) return;
  navigator.clipboard.writeText(val);
  notify('Copied companion script');
}};
document.getElementById('btnSendTeach').onclick = () => {{
  document.getElementById('teachEn').value = enInput.value.trim();
  document.getElementById('teachMni').value = (lastTxResult ? lastTxResult.mayek : document.getElementById('mniOutput').value).trim();
  switchTab('memory');
}};

/* Script & Phonetic Typing Workspace */
const scInput = document.getElementById('scInput');
const scTarget = document.getElementById('scTarget');

async function doConvertScript() {{
  const text = scInput.value;
  if (!text.trim()) {{ document.getElementById('scOutput').value = ''; document.getElementById('scStatus').textContent = 'Ready.'; return; }}
  const target = scTarget.value;
  try {{
    const data = await api('/api/script', {{text, target}});
    document.getElementById('scOutput').value = data.output;
    const label = target === 'from-latin' ? 'Phonetic Latin → Meitei Mayek' : `Detected: ${{data.detected}}`;
    document.getElementById('scStatus').textContent = `${{label}}${{data.flags.length ? ' · Flags: ' + data.flags.join(', ') : ' · Clean'}}`;
  }} catch (e) {{
    document.getElementById('scStatus').textContent = 'Error: ' + e.message;
  }}
}}
document.querySelectorAll('[data-sc-mode]').forEach(btn => btn.onclick = () => {{
  document.querySelectorAll('[data-sc-mode]').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  scTarget.value = btn.dataset.scMode;
  doConvertScript();
}});
document.getElementById('btnConvert').onclick = doConvertScript;
let scTimer = null;
scInput.addEventListener('input', () => {{
  clearTimeout(scTimer);
  scTimer = setTimeout(doConvertScript, 70);
}});
document.getElementById('btnSwapScriptIO').onclick = () => {{
  const out = document.getElementById('scOutput').value;
  if (!out) return;
  scInput.value = out;
  document.querySelector('[data-sc-mode="auto"]').click();
}};
document.getElementById('btnClearScript').onclick = () => {{
  scInput.value = '';
  document.getElementById('scOutput').value = '';
  scInput.focus();
}};
document.getElementById('btnCopyScript').onclick = () => {{
  const val = document.getElementById('scOutput').value;
  if (!val) return;
  navigator.clipboard.writeText(val);
  notify('Copied converted script');
}};
document.querySelectorAll('[data-ins]').forEach(btn => btn.onclick = () => {{
  const out = document.getElementById('scOutput');
  out.value += btn.dataset.ins;
  navigator.clipboard.writeText(out.value);
  notify('Inserted ' + btn.dataset.ins + ' (copied)');
}});

/* Document Studio Workspace */
let lastDocOut = '', lastDocLog = '', lastDocName = 'document', selectedDocFile = null;
const dropzone = document.getElementById('docDropzone');
const fileInput = document.getElementById('docFile');

function selectFile(file) {{
  if (!file) return;
  selectedDocFile = file;
  lastDocName = file.name.replace(/\\.txt$/i, '');
  document.getElementById('docFileName').textContent = `${{file.name}} (${{(file.size / 1024).toFixed(1)}} KB)`;
  document.getElementById('docStatus').textContent = 'Ready — click "Translate File" to process offline.';
}}
dropzone.onclick = () => fileInput.click();
fileInput.onchange = () => selectFile(fileInput.files[0]);
dropzone.addEventListener('dragover', e => {{ e.preventDefault(); dropzone.classList.add('dragover'); }});
dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
dropzone.addEventListener('drop', e => {{
  e.preventDefault();
  dropzone.classList.remove('dragover');
  if (e.dataTransfer.files.length) selectFile(e.dataTransfer.files[0]);
}});

document.getElementById('btnRunDoc').onclick = async () => {{
  const file = selectedDocFile || fileInput.files[0];
  if (!file) {{ notify('Choose or drop a .txt file first'); return; }}
  const btn = document.getElementById('btnRunDoc');
  btn.disabled = true;
  const t0 = performance.now();
  const script = document.getElementById('docScript').value;
  document.getElementById('docStatus').textContent = 'Translating document offline...';
  try {{
    const text = await file.text();
    const data = await api('/api/translate', {{text, script, use_memory: true, check_graph: true}});
    lastDocOut = data.output;
    lastDocLog = data.units.map(u => JSON.stringify(u)).join('\\n') + '\\n';
    document.getElementById('docPreview').value = lastDocOut;
    document.getElementById('btnDownloadDoc').disabled = false;
    document.getElementById('btnDownloadLog').disabled = false;
    const hits = data.units.filter(u => u.source !== 'neural').length;
    const sec = ((performance.now() - t0) / 1000).toFixed(2) + 's';
    document.getElementById('stSentences').textContent = String(data.units.length);
    document.getElementById('stMemory').textContent = String(hits);
    document.getElementById('stFlags').textContent = String(data.flags.length);
    document.getElementById('stTime').textContent = sec;
    document.getElementById('docStatus').textContent = `Completed in ${{sec}} — ready to download.`;
    notify('Document translated offline');
  }} catch (e) {{
    document.getElementById('docStatus').textContent = 'Error: ' + e.message;
  }} finally {{ btn.disabled = false; }}
}};
function downloadBlob(name, content) {{
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([content], {{type: 'text/plain;charset=utf-8'}}));
  a.download = name; a.click();
}}
document.getElementById('btnDownloadDoc').onclick = () => {{
  const ext = document.getElementById('docScript').value === 'bengali' ? '.bengali.txt' : '.mayek.txt';
  downloadBlob(lastDocName + ext, lastDocOut);
}};
document.getElementById('btnDownloadLog').onclick = () => downloadBlob(lastDocName + '.review.jsonl', lastDocLog);

/* Memory & Glossary Workspace */
let teachLatinTimer = null, cachedMemItems = [];
document.getElementById('teachLatin').addEventListener('input', () => {{
  clearTimeout(teachLatinTimer);
  const text = document.getElementById('teachLatin').value;
  if (!text) return;
  teachLatinTimer = setTimeout(async () => {{
    try {{
      const data = await api('/api/script', {{text, target: 'from-latin'}});
      document.getElementById('teachMni').value = data.output;
    }} catch (_) {{}}
  }}, 70);
}});

async function loadMemory() {{
  const q = document.getElementById('searchMem').value || '';
  const data = await api('/api/memory?q=' + encodeURIComponent(q));
  cachedMemItems = data.items || [];
  if (!q) document.getElementById('memCountBadge').textContent = String(cachedMemItems.length);
  const tbody = document.getElementById('memRows');
  tbody.innerHTML = '';
  if (!cachedMemItems.length) {{
    const tr = document.createElement('tr');
    tr.innerHTML = `<td colspan="3" style="text-align:center;color:var(--subtle);padding:20px">No saved memory entries yet. Save a preferred sentence above or click "Refine & Save" on any translated sentence.</td>`;
    tbody.appendChild(tr);
    return;
  }}
  cachedMemItems.forEach(row => {{
    const tr = document.createElement('tr');
    const tdEn = document.createElement('td');
    tdEn.textContent = row.en;
    const tdMni = document.createElement('td');
    tdMni.className = 'mayek';
    tdMni.textContent = row.mni;
    const tdAct = document.createElement('td');
    const wrap = document.createElement('div');
    wrap.style.cssText = 'display:flex;gap:6px';
    const bEdit = document.createElement('button');
    bEdit.className = 'btn-ghost';
    bEdit.textContent = 'Edit';
    bEdit.onclick = () => {{
      document.getElementById('teachEn').value = row.en;
      document.getElementById('teachMni').value = row.mni;
      document.getElementById('teachMni').focus();
    }};
    const bDel = document.createElement('button');
    bDel.className = 'btn-ghost btn-danger';
    bDel.textContent = 'Delete';
    bDel.onclick = async () => {{
      await api('/api/memory/delete', {{en: row.en}});
      notify('Removed from memory');
      refreshStatus();
      loadMemory();
    }};
    wrap.append(bEdit, bDel);
    tdAct.appendChild(wrap);
    tr.append(tdEn, tdMni, tdAct);
    tbody.appendChild(tr);
  }});
}}

document.getElementById('btnSaveMemory').onclick = async () => {{
  try {{
    await api('/api/memory', {{
      en: document.getElementById('teachEn').value,
      mni: document.getElementById('teachMni').value,
    }});
    document.getElementById('memStatus').textContent = '✓ Saved to offline memory.';
    document.getElementById('teachLatin').value = '';
    notify('Saved to Memory');
    refreshStatus();
    loadMemory();
  }} catch (e) {{
    document.getElementById('memStatus').textContent = 'Error: ' + e.message;
  }}
}};
document.getElementById('searchMem').oninput = loadMemory;
document.getElementById('btnExportMem').onclick = async () => {{
  const data = await api('/api/memory?q=');
  if (!data.items.length) {{ notify('Memory is empty'); return; }}
  const jsonl = data.items.map(r => JSON.stringify({{en: r.en, mni: r.mni}})).join('\\n') + '\\n';
  downloadBlob('mayek-memory.jsonl', jsonl);
  notify('Exported ' + data.items.length + ' memory entries');
}};

/* MayekLearn Interactive Coach */
let learnCat = 'all', learnSkip = 0, currentLearnEn = '', currentAiDraft = '', customMode = false, learnPollTimer = null;
const sessionHistory = [];

async function loadNextLearnPrompt() {{
  try {{
    const data = await api(`/api/learn/next?category=${{encodeURIComponent(learnCat)}}&skip=${{learnSkip}}`);
    currentLearnEn = data.en;
    currentAiDraft = data.draft_mayek || '';
    document.getElementById('learnCatBadge').textContent = (data.category || 'prompt').toUpperCase();
    document.getElementById('learnPromptDisplay').textContent = data.en;
    document.getElementById('learnAiDraft').textContent = currentAiDraft || '(Model warming up — ready in a moment)';
    document.getElementById('learnRemainingText').textContent = `${{data.untaught_remaining}} untaught left in ${{learnCat === 'all' ? 'all categories' : data.category}}`;
    document.getElementById('learnProgressPill').textContent = `Taught: ${{data.session_taught}} · Memory: ${{data.memory_total}}`;
    if (data.train_state && data.train_state.message) {{
      document.getElementById('learnTrainBanner').textContent = data.train_state.message;
    }}
    if (!customMode) {{
      document.getElementById('learnMni').focus();
    }}
  }} catch (e) {{
    notify('Error loading prompt: ' + e.message);
  }}
}}

document.querySelectorAll('[data-lcat]').forEach(btn => btn.onclick = () => {{
  document.querySelectorAll('[data-lcat]').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  learnCat = btn.dataset.lcat;
  learnSkip = 0;
  customMode = false;
  document.getElementById('learnCustomEn').style.display = 'none';
  document.getElementById('learnPromptDisplay').style.display = 'block';
  loadNextLearnPrompt();
}});

document.getElementById('btnSkipPrompt').onclick = () => {{
  learnSkip += 1;
  document.getElementById('learnMni').value = '';
  document.getElementById('learnLatin').value = '';
  loadNextLearnPrompt();
}};

document.getElementById('btnCustomPrompt').onclick = () => {{
  customMode = !customMode;
  const inp = document.getElementById('learnCustomEn');
  const disp = document.getElementById('learnPromptDisplay');
  if (customMode) {{
    disp.style.display = 'none';
    inp.style.display = 'block';
    inp.focus();
  }} else {{
    inp.style.display = 'none';
    disp.style.display = 'block';
  }}
}};

document.getElementById('btnUseAiDraft').onclick = () => {{
  if (!currentAiDraft) return;
  const box = document.getElementById('learnMni');
  box.value = currentAiDraft;
  box.focus();
}};

let learnLatinTimer = null;
document.getElementById('learnLatin').addEventListener('input', () => {{
  clearTimeout(learnLatinTimer);
  const text = document.getElementById('learnLatin').value;
  if (!text) return;
  learnLatinTimer = setTimeout(async () => {{
    try {{
      const data = await api('/api/script', {{text, target: 'from-latin'}});
      document.getElementById('learnMni').value = data.output;
    }} catch (_) {{}}
  }}, 70);
}});

document.querySelectorAll('[data-lins]').forEach(btn => btn.onclick = () => {{
  const box = document.getElementById('learnMni');
  const start = box.selectionStart ?? box.value.length;
  const end = box.selectionEnd ?? box.value.length;
  const ch = btn.dataset.lins;
  box.value = box.value.slice(0, start) + ch + box.value.slice(end);
  box.focus();
  box.selectionStart = box.selectionEnd = start + ch.length;
}});

async function submitLearn() {{
  const en = (customMode ? document.getElementById('learnCustomEn').value : currentLearnEn).trim();
  const mni = document.getElementById('learnMni').value.trim();
  if (!en || !mni) {{ notify('Type your Manipuri translation first'); return; }}
  const btn = document.getElementById('btnSubmitLearn');
  btn.disabled = true;
  try {{
    const res = await api('/api/learn/submit', {{
      en, mni,
      category: customMode ? 'custom' : learnCat,
      auto_mayek: document.getElementById('chkLearnAutoMayek').checked,
    }});
    sessionHistory.unshift({{en, mni: res.saved.mni}});
    const wrap = document.getElementById('learnHistoryWrap');
    const list = document.getElementById('learnHistoryList');
    wrap.style.display = 'block';
    list.innerHTML = '';
    sessionHistory.slice(0, 8).forEach(item => {{
      const row = document.createElement('div');
      row.className = 'unit-item';
      const cols = document.createElement('div');
      cols.className = 'unit-cols';
      const d1 = document.createElement('div');
      d1.className = 'unit-en';
      d1.textContent = item.en;
      const d2 = document.createElement('div');
      d2.className = 'unit-mni mayek';
      d2.textContent = item.mni;
      cols.append(d1, d2);
      row.appendChild(cols);
      list.appendChild(row);
    }});
    document.getElementById('learnMni').value = '';
    document.getElementById('learnLatin').value = '';
    if (customMode) document.getElementById('learnCustomEn').value = '';
    notify('✓ Taught & saved! Next sentence loaded.');
    refreshStatus();
    await loadNextLearnPrompt();
  }} catch (e) {{
    notify('Error: ' + e.message);
  }} finally {{ btn.disabled = false; }}
}}
document.getElementById('btnSubmitLearn').onclick = submitLearn;
document.getElementById('learnMni').addEventListener('keydown', e => {{
  if (e.ctrlKey && e.key === 'Enter') {{ e.preventDefault(); submitLearn(); }}
}});
document.getElementById('learnLatin').addEventListener('keydown', e => {{
  if (e.ctrlKey && e.key === 'Enter') {{ e.preventDefault(); submitLearn(); }}
}});

async function pollLearnTrain() {{
  try {{
    const st = await api('/api/learn/train_status');
    document.getElementById('learnTrainBanner').textContent = st.message;
    document.getElementById('btnTrainNeural').disabled = Boolean(st.running);
    if (st.running) {{
      clearTimeout(learnPollTimer);
      learnPollTimer = setTimeout(pollLearnTrain, 1500);
    }} else {{
      notify('200M neural model updated & hot-reloaded!');
    }}
  }} catch (_) {{}}
}}

document.getElementById('btnTrainNeural').onclick = async () => {{
  try {{
    const st = await api('/api/learn/train', {{}});
    document.getElementById('learnTrainBanner').textContent = st.message;
    document.getElementById('btnTrainNeural').disabled = Boolean(st.running);
    if (st.running) {{
      clearTimeout(learnPollTimer);
      learnPollTimer = setTimeout(pollLearnTrain, 1500);
    }}
  }} catch (e) {{
    notify('Train error: ' + e.message);
  }}
}};

function refreshStatus() {{
  api('/api/status').then(s => {{
    const parts = [];
    const dot = document.getElementById('statusDot');
    if (s.reader_loaded) {{
      parts.push('200M Warm');
      dot.classList.add('ready');
    }} else if (s.reader_ready) {{
      parts.push('Warming 200M...');
      dot.classList.remove('ready');
    }}
    if (s.context_pack_ready) parts.push('Context Pack');
    if (s.mayekgraph_ready) parts.push('MayekGraph');
    document.getElementById('statusBadge').textContent = parts.join(' · ') || 'Offline Ready';
    if (typeof s.memory_count === 'number') {{
      document.getElementById('memCountBadge').textContent = String(s.memory_count);
    }}
    const sel = document.getElementById('modelSelect');
    if (sel && Array.isArray(s.models) && s.models.length) {{
      const prev = sel.dataset.sig || '';
      const sig = s.models.map(m => m.id).join(',');
      if (sig !== prev) {{
        sel.dataset.sig = sig;
        sel.innerHTML = '';
        s.models.forEach(m => {{
          const opt = document.createElement('option');
          opt.value = m.id;
          opt.textContent = m.label;
          sel.appendChild(opt);
        }});
      }}
      if (s.active_model) sel.value = s.active_model;
    }}
    if (s.reader_loaded && document.getElementById('txStatus').textContent.startsWith('Warming')) {{
      document.getElementById('txStatus').textContent = 'Offline neural model warm & ready.';
    }} else if (s.reader_ready && !s.reader_loaded) {{
      setTimeout(refreshStatus, 650);
    }}
  }}).catch(() => {{}});
}}
refreshStatus();
const modelSelEl = document.getElementById('modelSelect');
if (modelSelEl) {{
  modelSelEl.onchange = async () => {{
    try {{
      notify('Switching 200M profile to ' + modelSelEl.options[modelSelEl.selectedIndex].text + '...');
      await api('/api/model', {{model: modelSelEl.value}});
      refreshStatus();
      if (enInput.value.trim()) doTranslate();
    }} catch (err) {{
      notify('Model switch error: ' + err.message);
    }}
  }};
}}
const initTab = new URLSearchParams(window.location.search).get('tab');
if (initTab && document.getElementById('tab-' + initTab)) {{
  switchTab(initTab);
}}
</script>
</body>
</html>"""
    return page.encode("utf-8")


def make_server(engine: DesktopEngine, port: int = 0) -> tuple[ThreadingHTTPServer, str]:
    token = secrets.token_urlsafe(24)
    html_bytes = build_html(token)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def _send_json(self, code: int, payload: dict[str, object]) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _auth_ok(self) -> bool:
            return self.headers.get("X-Mayek-Token") == token

        def do_GET(self) -> None:
            if self.path == "/" or self.path.startswith("/?"):
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html_bytes)))
                self.end_headers()
                self.wfile.write(html_bytes)
                return
            if not self._auth_ok():
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid session token"})
                return
            if self.path == "/api/status":
                self._send_json(HTTPStatus.OK, engine.status())
                return
            if self.path.startswith("/api/memory"):
                from urllib.parse import parse_qs, urlparse

                q = parse_qs(urlparse(self.path).query).get("q", [""])[0]
                self._send_json(HTTPStatus.OK, {"items": engine.memory.list_items(q)})
                return
            if self.path.startswith("/api/learn/next"):
                from urllib.parse import parse_qs, urlparse

                qs = parse_qs(urlparse(self.path).query)
                cat = qs.get("category", ["all"])[0]
                try:
                    sk = int(qs.get("skip", ["0"])[0])
                except ValueError:
                    sk = 0
                self._send_json(HTTPStatus.OK, engine.next_learn_prompt(cat, sk))
                return
            if self.path == "/api/learn/train_status":
                self._send_json(HTTPStatus.OK, engine.train_status())
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

        def do_POST(self) -> None:
            if not self._auth_ok():
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid session token"})
                return
            length = int(self.headers.get("Content-Length", "0"))
            if length > 2_000_000:
                self._send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "Payload too large"})
                return
            try:
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                if self.path == "/api/translate":
                    res = engine.translate_text(
                        str(data.get("text", "")),
                        script=str(data.get("script", "mayek")),
                        use_memory=bool(data.get("use_memory", True)),
                        check_graph=bool(data.get("check_graph", True)),
                    )
                    self._send_json(HTTPStatus.OK, res)
                elif self.path == "/api/script":
                    res = engine.convert_script(
                        str(data.get("text", "")),
                        target=str(data.get("target", "auto")),
                    )
                    self._send_json(HTTPStatus.OK, res)
                elif self.path == "/api/memory":
                    saved = engine.memory.save(str(data.get("en", "")), str(data.get("mni", "")))
                    engine.clear_cache()
                    self._send_json(HTTPStatus.OK, saved)
                elif self.path == "/api/memory/delete":
                    ok = engine.memory.delete(str(data.get("en", "")))
                    engine.clear_cache()
                    self._send_json(HTTPStatus.OK, {"deleted": ok})
                elif self.path == "/api/learn/submit":
                    res = engine.submit_learn_pair(
                        str(data.get("en", "")),
                        str(data.get("mni", "")),
                        category=str(data.get("category", "custom")),
                        auto_mayek=bool(data.get("auto_mayek", True)),
                    )
                    self._send_json(HTTPStatus.OK, res)
                elif self.path == "/api/learn/train":
                    self._send_json(HTTPStatus.OK, engine.start_background_train())
                elif self.path == "/api/model":
                    self._send_json(HTTPStatus.OK, engine.select_model(str(data.get("model", ""))))
                else:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            except ValueError as e:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(e)})
            except Exception as e:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(e)})

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    return server, token


def open_app_window(url: str) -> None:
    if sys.platform == "win32":
        for exe in (
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        ):
            if os.path.isfile(exe):
                subprocess.Popen([exe, f"--app={url}"])
                return
    webbrowser.open(url)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reader", type=Path, default=Path(".work/reader"))
    ap.add_argument("--graph", type=Path, default=Path(".work/mayekgraph.sqlite"))
    ap.add_argument("--context-pack", type=Path, default=Path(".work/context"))
    ap.add_argument("--memory", type=Path, default=Path(".work/personal/desktop_memory.sqlite"))
    ap.add_argument("--delta", type=Path, default=None)
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument(
        "--tab",
        choices=("translate", "script", "document", "memory", "learn"),
        default="translate",
    )
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()

    engine = DesktopEngine(
        reader_dir=args.reader,
        graph_db=args.graph,
        context_dir=args.context_pack,
        memory_db=args.memory,
        delta=args.delta,
    )
    server, _ = make_server(engine, port=args.port)
    threading.Thread(target=engine.warmup, daemon=True).start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}/"
    url = base_url if args.tab == "translate" else f"{base_url}?tab={args.tab}"
    print(f"Mayek AI Desktop running offline at {url} (Press Ctrl+C to quit)", flush=True)
    if not args.no_browser:
        open_app_window(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        engine.close()


if __name__ == "__main__":
    main()
