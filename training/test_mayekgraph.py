"""Offline regression checks. Reviewer names and choices below are isolated fixtures."""

import sqlite3
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import reader
from lessons import LessonReader
from mayekgraph.ingest import extract
from mayekgraph.knowledge import cues, generate, seed, segment
from mayekgraph.learning import (
    distil,
    export_reviews,
    fingerprint,
    stage_error,
    training_rows,
)
from mayekgraph.reason import Session, analyse
from mayekgraph.store import Graph, digest, script
from practice import Practice


class Fixture(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / "graph.sqlite"
        self.g = Graph(self.path, create=True)
        self.addCleanup(self.g.close)
        seed(self.g)
        self.src = self.g.register("test", "CC0-1.0", digest("fixture"))

    def choose(self, x, *texts, level="auto", glossary=None):
        opts = [(t, reader.review(x, t)) for t in texts]
        return Session(self.g, level, glossary).choose(x, opts[0], opts)

    def approve(self, n):
        self.g.review(n, "unit test", "fixture", True)


class StoreTest(Fixture):
    def test_ingest_no_implicit_approval(self):
        f = self.root / "terms.csv"
        f.write_text("English,Meitei Mayek,status\nGo,ꯆꯠꯄꯥ,verified\nGo,ꯆꯠꯄꯥ,verified\n")
        with self.assertRaises(ValueError):
            extract(self.g, f, "example", "unknown")
        counts = extract(self.g, f, "fixture", "CC0-1.0")["counts"]
        self.assertEqual(counts, {"lexeme": 1, "duplicates": 1})
        self.assertFalse(self.g.lookup("go", "lexeme"))
        n = self.g.db.execute(
            "select id from node where key='go' and kind='lexeme'"
        ).fetchone()[0]
        with self.assertRaises(ValueError):
            self.g.review(n, "", "test", True)
        self.approve(n)
        self.assertEqual(self.g.lookup("go", "lexeme")[0]["value"], "ꯆꯠꯄꯥ")
        self.g.review(n, "test", "fixture rejection", False)
        self.assertFalse(self.g.lookup("go", "lexeme"))
        self.assertEqual(
            self.g.db.execute("SELECT count(*) FROM review").fetchone()[0], 2
        )

    def test_node_constraints(self):
        for kind in ["rule", "error", "junk"]:
            with self.assertRaises(ValueError):
                self.g.add(self.src, 1, kind, "x", "y")
        with self.assertRaises(ValueError):
            self.g.add(self.src, 1, "lexeme", "x", "ꯏ", status="verified")
        with self.assertRaises(ValueError):
            self.approve(self.g.add(self.src, 1, "lexeme", "x", "বাংলা"))
        self.assertEqual(script("বাংলা"), "Beng")
        self.assertEqual(script("ꯏꯃꯥ 27"), "Mtei")

    def test_formats(self):
        for ext, text in [
            ("txt", "apple\tꯑꯦꯄꯜ"),
            ("json", '[{"en":"apple","mni":"ꯑꯦꯄꯜ"}]'),
            ("jsonl", '{"en":"apple","mni":"ꯑꯦꯄꯜ"}'),
        ]:
            p = self.root / ("a." + ext)
            p.write_text(text)
            self.assertEqual(extract(self.g, p, ext, "CC0-1.0")["counts"]["lexeme"], 1)
        p = self.root / "e.html"
        p.write_text("<script>bad</script><p>First. Second.</p>")
        self.assertEqual(
            extract(self.g, p, "manual", "CC0-1.0")["counts"]["evidence"], 2
        )
        p = self.root / "b.sqlite"
        db = sqlite3.connect(p)
        db.execute("CREATE TABLE pairs(en,mni)")
        db.execute("INSERT INTO pairs VALUES ('go','ꯆꯠꯄꯥ')")
        db.commit()
        db.close()
        self.assertEqual(extract(self.g, p, "db", "CC0-1.0")["counts"]["lexeme"], 1)

    @unittest.skipUnless(find_spec("defusedxml"), "Optional XML parser")
    def test_xml(self):
        p = self.root / "a.xml"
        p.write_text("<entry><en>tea</en><mni>ꯆꯥ</mni></entry>")
        self.assertEqual(extract(self.g, p, "xml", "CC0-1.0")["counts"]["lexeme"], 1)

    def test_traversal_and_forms(self):
        self.assertEqual(generate(self.g, "run", "progressive"), ["ꯆꯦꯜꯂꯤ"])
        self.assertEqual(segment(self.g, "ꯆꯦꯜꯂꯤ")[0]["root"], "ꯆꯦꯟ")
        self.assertEqual(segment(self.g, "ꯆꯦꯟꯂꯤ"), [])
        a = self.g.lookup("run", "root")[0]["id"]
        for node in self.g.walk(a, 1):
            self.g.link(node["id"], "cycle", a)
        self.assertLessEqual(len(list(self.g.walk(a, 400, 4))), 4)
        self.assertEqual(next(iter(self.g.examples("perfect")))["value"], "ꯆꯥꯔꯕ꯭ꯔꯥ?")
        self.assertFalse(self.g.lookup("kicked the bucket", "idiom"))

    def test_compatibility_failure(self):
        with self.assertRaises(sqlite3.Error):
            Graph(self.root / "missing")
        self.g.db.execute("UPDATE meta SET version=337")
        self.g.db.commit()
        with self.assertRaises(ValueError):
            Graph(self.path)


class GrammarTest(Fixture):
    def test_contrast(self):
        yes = "ꯅꯃꯥꯅꯥ ꯆꯥꯔꯕ꯭ꯔꯥ?"
        no = "ꯅꯃꯥꯅꯥ ꯆꯥꯗ꯭ꯔꯤꯕ꯭ꯔꯥ?"
        for x, right, wrong in [
            ("Has your mother eaten yet?", yes, no),
            ("Hasn’t your mother eaten yet?", no, yes),
        ]:
            for level in ("0", "1", "2", "3", "4", "auto"):
                (t, _), _ = self.choose(x, wrong, level=level)
                self.assertEqual(t, wrong if level in ("0", "1") else right)
            self.assertEqual(self.choose(x, right, wrong)[0][0], right)
        self.assertEqual(
            self.choose("Have they not gone home yet?", "ꯃꯈꯣꯏ ꯌꯨꯝꯗꯥ ꯆꯠꯇ꯭ꯔꯥ?")[0][0],
            "ꯃꯈꯣꯏ ꯌꯨꯝꯗꯥ ꯆꯠꯇ꯭ꯔꯤꯕ꯭ꯔꯥ?",
        )

    def test_prohibition(self):
        for mark in "꯫!.":
            for bad in ("ꯆꯠꯇꯕꯥ", "ꯆꯠꯂꯣꯏ"):
                self.assertEqual(
                    self.choose("Do not go home.", "ꯌꯨꯝꯗꯥ " + bad + mark)[0][0],
                    "ꯌꯨꯝꯗꯥ ꯆꯠꯀꯅꯨ" + mark,
                )
        self.assertEqual(
            self.choose("Do not go home.", "ꯃꯈꯣꯏ ꯂꯦꯞꯄꯥ꯫")[0][0], "ꯃꯈꯣꯏ ꯂꯦꯞꯄꯥ꯫"
        )
        self.assertFalse(analyse("Do not go home if it rains.").aspect)

    def test_embedded_and_modal(self):
        self.assertIn("embedded", list(cues("She asked if I had eaten.")))
        self.assertNotIn("condition", list(cues("She asked if I had eaten.")))
        self.assertIn("condition", list(cues("Unless he goes, I will stay.")))
        for x in (
            "He might not go home.",
            "He didn't say she went home.",
            "He said, “Do not go home.”",
        ):
            draft = "ꯌꯨꯝꯗꯥ ꯆꯠꯇꯕꯥ꯫"
            self.assertEqual(self.choose(x, draft, "ꯌꯨꯝꯗꯥ ꯆꯠꯀꯅꯨ꯫")[0][0], draft)

    def test_medical_beam(self):
        en = "Do I need a blood test?"
        draft = "ꯑꯩ ꯕ꯭ꯂꯗ ꯇꯦꯁꯠ ꯑꯃꯥ ꯃꯊꯧ ꯇꯥꯕ꯭ꯔꯥ?"
        preferred = draft.replace("ꯕ꯭ꯂꯗ", "ꯏ")
        self.assertEqual(self.choose(en, draft, preferred)[0][0], preferred)
        self.assertEqual(self.choose(en, draft, preferred, level="0")[0][0], draft)
        self.assertIn("review medical term", self.choose(en, draft)[1])
        glossary = {"blood test": "ꯕ꯭ꯂꯗ ꯇꯦꯁꯠ"}
        self.assertEqual(self.choose(en, draft, preferred, glossary=glossary)[0][0], draft)

    def test_medical_scope(self):
        draft = "ꯔꯦꯖꯤꯁ꯭ꯇ꯭ꯔꯦꯁꯟ ꯀꯥꯎꯟꯇꯔ ꯀꯗꯥꯏꯗꯥ ꯂꯩꯕꯒꯦ?"
        alt = "ꯃꯤꯡ ꯆꯟꯐꯝ ꯀꯗꯥꯏꯗꯥ ꯂꯩꯕꯒꯦ?"
        for place, expected in [("hotel", draft), ("hospital", alt)]:
            en = f"Where is the {place} registration counter?"
            self.assertEqual(self.choose(en, draft, alt)[0][0], expected)
        en = "Do not take 2 tablets before the blood test."
        draft = "ꯕ꯭ꯂꯗ ꯇꯦꯁꯠ ꯃꯃꯥꯡꯗꯥ ꯍꯤꯗꯥꯛ ꯲ ꯆꯥꯒꯅꯨ꯫"
        alt = draft.replace("ꯕ꯭ꯂꯗ", "ꯏ")
        for unsafe in (alt.replace("꯲", "꯳"), alt.replace("ꯆꯥꯒꯅꯨ", "ꯆꯥꯎ")):
            self.assertEqual(self.choose(en, draft, unsafe)[0][0], draft)

    def test_lexical_guard(self):
        a, b = "ꯂꯥꯏꯔꯤꯛ ꯲ ꯂꯩ꯫", "ꯍꯩꯅꯧ ꯳ ꯂꯩ꯫"
        self.assertEqual(
            self.choose("2 mangoes.", a, b, glossary={"mangoes": "ꯍꯩꯅꯧ"})[0][0], a
        )
        with self.assertRaises(ValueError):
            Session(self.g, "4", ["apple"])
        with self.assertRaises(ValueError):
            Session(self.g, "4", {"Raju": "Raju"})
        good, bad = "ꯔꯥꯖꯨ ꯂꯥꯛꯈꯤ꯫", "ꯔꯖꯨ ꯂꯥꯛꯈꯤ꯫"
        self.assertEqual(
            self.choose("Raju came.", bad, good, glossary={"Raju": "ꯔꯥꯖꯨ"})[0][0], good
        )

    def test_roles_idiom_and_sense(self):
        a, b = "ꯅꯪꯅꯥ ꯀꯅꯥꯅꯥ ꯄꯤꯈꯤꯒꯦ?", "ꯅꯪꯕꯨ ꯀꯅꯥꯅꯥ ꯄꯤꯈꯤꯒꯦ?"
        self.assertEqual(self.choose("Who gave you this book?", a, b)[0][0], b)
        grain, dish = "ꯑꯩ ꯆꯦꯡ ꯂꯩꯈꯤ꯫", "ꯑꯩ ꯆꯥꯛ ꯂꯩꯈꯤ꯫"
        self.assertEqual(self.choose("I bought rice.", dish, grain)[0][0], grain)
        self.assertEqual(self.choose("I bought cooked rice.", dish, grain)[0][0], dish)
        death = "ꯃꯍꯥꯛ ꯁꯤꯈꯤ ꯇꯦꯕꯜꯒꯤ ꯃꯈꯥꯗꯥ ꯁꯤꯈꯤ꯫"
        literal = "ꯃꯍꯥꯛꯅꯥ ꯕꯥꯜꯇꯤꯟ ꯑꯗꯨ ꯇꯦꯕꯜꯒꯤ ꯃꯈꯥꯗꯥ ꯀꯥꯎꯈꯤ꯫"
        self.assertEqual(
            self.choose("He kicked the bucket under the table.", death, literal)[0][0],
            literal,
        )
        self.assertEqual(
            self.choose("He kicked the bucket.", death, literal)[0][0], death
        )

    def test_cross_sentence_discourse_senses(self):
        grain, dish = "ꯆꯦꯡ ꯑꯗꯨ ꯌꯥꯝꯅ ꯂꯨꯏ꯫", "ꯆꯥꯛ ꯑꯗꯨ ꯌꯥꯝꯅ ꯂꯨꯏ꯫"
        s1 = Session(self.g, "auto")
        s1.choose("She cooked dinner for the guests.", ("ꯃꯍꯥꯛꯅ ꯆꯥꯛ ꯊꯣꯡꯈꯤ꯫", ""), [("ꯃꯍꯥꯛꯅ ꯆꯥꯛ ꯊꯣꯡꯈꯤ꯫", "")])
        self.assertEqual(
            s1.choose("The rice was warm.", (grain, ""), [(grain, ""), (dish, "")])[0][0],
            dish,
        )
        s2 = Session(self.g, "auto")
        s2.choose("She bought five kilos at the shop.", ("ꯃꯍꯥꯛꯅ ꯀꯤꯂꯣ ꯵ ꯂꯩꯈꯤ꯫", ""), [("ꯃꯍꯥꯛꯅ ꯀꯤꯂꯣ ꯵ ꯂꯩꯈꯤ꯫", "")])
        self.assertEqual(
            s2.choose("The rice was heavy.", (dish, ""), [(dish, ""), (grain, "")])[0][0],
            grain,
        )
        river_bank, fin_bank = "ꯇꯣꯔꯕꯥꯟ ꯑꯗꯨ ꯂꯣꯏꯔꯦ꯫", "ꯕꯦꯡꯛ ꯑꯗꯨ ꯂꯣꯏꯔꯦ꯫"
        s3 = Session(self.g, "auto")
        s3.choose("He walked down to the river.", ("ꯃꯍꯥꯛ ꯇꯨꯔꯦꯜꯗ ꯆꯠꯈꯤ꯫", ""), [("ꯃꯍꯥꯛ ꯇꯨꯔꯦꯜꯗ ꯆꯠꯈꯤ꯫", "")])
        self.assertEqual(
            s3.choose("The bank was muddy.", (fin_bank, ""), [(fin_bank, ""), (river_bank, "")])[0][0],
            river_bank,
        )
        s4 = Session(self.g, "auto")
        s4.choose("She went to deposit money.", ("ꯃꯍꯥꯛ ꯁꯦꯜ ꯊꯝꯅꯕ ꯆꯠꯈꯤ꯫", ""), [("ꯃꯍꯥꯛ ꯁꯦꯜ ꯊꯝꯅꯕ ꯆꯠꯈꯤ꯫", "")])
        self.assertEqual(
            s4.choose("The bank was closed.", (river_bank, ""), [(river_bank, ""), (fin_bank, "")])[0][0],
            fin_bank,
        )
        self.assertEqual(
            self.choose("My father came.", "ꯃꯄꯥ ꯂꯥꯛꯈꯤ꯫", "ꯏꯄꯥ ꯂꯥꯛꯈꯤ꯫")[0][0],
            "ꯏꯄꯥ ꯂꯥꯛꯈꯤ꯫",
        )

    def test_context_budget_and_fallback(self):
        s = Session(self.g, "4")
        pair = ("ꯂꯥꯛꯈꯤ꯫", "")
        for n in ("Mani", "Raju"):
            s.choose(n + " came.", pair, [pair])
        self.assertIn("ambiguous pronoun", s.choose("He came.", pair, [pair])[1])
        for i in range(150):
            s.choose("Raju came.", pair, [pair])
        self.assertEqual(len(s.context.events), 16)
        self.assertLessEqual(len(s.context.links), 64)
        self.assertFalse(Session(self.g).context.entities)
        with patch.object(self.g, "relevant", side_effect=sqlite3.DatabaseError):
            result, note = s.choose("Who came?", pair, [pair])
            self.assertEqual(pair, result)
            self.assertIn("unavailable", note)

    def test_stream_integration(self):
        fake = object.__new__(LessonReader)
        fake.engine = fake.updated = object()
        fake.has_update = False
        fake.encode = lambda x: x.split()
        fake.hypotheses = lambda xs, _: [
            SimpleNamespace(hypotheses=[["▁ꯌꯨꯝꯗꯥ", "▁ꯆꯠꯇꯕꯥ꯫", "</s>"]]) for x in xs
        ]
        with patch("practice.LessonReader", return_value=fake):
            doc = Practice("fiction", self.root, graph=self.g)
            source = "  *Do not go home.*\r\n\r\n" * 18
            self.assertEqual(
                "".join(r[1] for r in doc.stream(source)), "  *ꯌꯨꯝꯗꯥ ꯆꯠꯀꯅꯨ꯫*\r\n\r\n" * 18
            )
            doc.level = "0"
            self.assertEqual(next(doc.stream("Do not go home."))[1], "ꯌꯨꯝꯗꯥ ꯆꯠꯇꯕꯥ꯫")


class FeedbackTest(Fixture):
    def test_proposal_is_never_a_label(self):
        n = distil(
            self.g,
            "Do not go home.",
            "ꯌꯨꯝꯗꯥ ꯆꯠꯇꯕꯥ꯫",
            "ꯌꯨꯝꯗꯥ ꯆꯠꯀꯅꯨ꯫",
            "test",
            "fixture",
            "MORPHOLOGY_ERROR",
            "doc",
        )
        self.assertEqual(list(training_rows(self.g, set())), [])
        self.approve(n)
        self.assertEqual(
            next(iter(export_reviews(self.g, set())))["kind"], "preference"
        )
        self.assertEqual(
            next(iter(training_rows(self.g, set())))["en"], "Do not go home."
        )
        self.g.review(n, "test", "fixture", False)
        self.assertFalse(list(training_rows(self.g, set())))

    def test_no_contamination(self):
        a, b = "ꯆꯠꯂꯤ꯫", "ꯆꯠꯂꯣꯏ꯫"
        for x in ["I will not go.", "They will not go."]:
            self.approve(
                stage_error(
                    self.g,
                    x,
                    a,
                    b,
                    "NEGATION_ERROR",
                    "fixture",
                    "test",
                    "high",
                    group="book1",
                )
            )
        self.assertFalse(list(training_rows(self.g, {fingerprint("I will NOT go!")})))
        self.assertFalse(list(training_rows(self.g, set(), exclude_groups={"book1"})))
        self.assertEqual(len(list(training_rows(self.g, set()))), 2)
        with self.assertRaises(ValueError):
            stage_error(
                self.g, "2 books", a, b, "OMISSION_ERROR", "why", "test", "high"
            )

    def test_context_excluded_from_sentence_training(self):
        attrs = {"family": "going", "context": "earlier dialogue", "group": "doc1"}
        for x, y in [("I will go.", "ꯑꯩ ꯆꯠꯀꯅꯤ꯫"), ("I will not go.", "ꯑꯩ ꯆꯠꯂꯣꯏ꯫")]:
            self.approve(self.g.add(self.src, 1, "example", x, y, attrs))
        self.assertEqual(
            [r["kind"] for r in export_reviews(self.g, set())],
            ["context", "context", "contrast_set"],
        )
        self.assertFalse(list(training_rows(self.g, set())))

    def test_pending_test_example_blocks_linked_families(self):
        for i, (x, group, family) in enumerate(
            [
                ("He went home.", "first", "go"),
                ("Will he go?", "second", "go"),
                ("She came here.", "second", "come"),
                ("Did you come?", "third", "come"),
                ("The girl smiled.", "third", ""),
                ("They read books.", "fourth", ""),
            ]
        ):
            n = self.g.add(
                self.src,
                i,
                "example",
                x,
                "ꯆꯠꯀꯅꯤ꯫",
                {"en": x, "group": group, "family": family},
            )
            if i:
                self.approve(n)
        for collect in (training_rows, export_reviews):
            rows = list(collect(self.g, {fingerprint("He went home.")}))
            self.assertEqual([r["en"] for r in rows], ["They read books."])

    def test_dpo_objective_prefers_chosen_over_rejected(self):
        import torch
        from mayekgraph.learning import dpo_objective

        class DummyModel:
            def __init__(self, bias):
                self.bias = bias

            def logits(self, cache, cut):
                _, _, h, y = cache
                out = torch.zeros(y.size(0), y.size(1), 6)
                out[..., 2] = self.bias
                out[..., 3] = -self.bias
                return out

        mem = torch.zeros(2, 4)
        h = torch.zeros(2, 4)
        yc = torch.tensor([2, 2])
        yr = torch.tensor([3, 3])
        batch = [(mem, h, yc, -1.0, h, yr, -1.0)]
        loss_good = dpo_objective(DummyModel(2.0), batch, 17, beta=0.5).item()
        loss_bad = dpo_objective(DummyModel(-2.0), batch, 17, beta=0.5).item()
        self.assertLess(loss_good, loss_bad)

    def test_objective_treats_correction_as_target_not_replay(self):
        import torch
        from adapt_reader import objective

        class DummyModel:
            def logits(self, cache, cut):
                _, _, _, y = cache
                out = torch.zeros(y.size(0), y.size(1), 6)
                out[..., 3] = 4.0  # frozen parent favoured token 3, target is token 2
                return out

        mem, h, y = torch.zeros(2, 4), torch.zeros(2, 4), torch.tensor([2, 2])
        prob = torch.zeros(2, 16)
        prob[:, 0] = 0.99
        ix = torch.zeros(2, 16, dtype=torch.long)
        ix[:, 0] = 3
        m = DummyModel()
        l_prac = objective(m, [("practice", mem, h, y, prob, ix)], 15, kl=0.2).item()
        l_corr = objective(m, [("correction", mem, h, y, prob, ix)], 15, kl=0.2).item()
        l_repl = objective(m, [("replay", mem, h, y, prob, ix)], 15, kl=0.2).item()
        self.assertAlmostEqual(l_corr, l_prac, places=6)
        self.assertNotAlmostEqual(l_corr, l_repl, places=3)

    def test_expanded_verbs_and_context_window(self):
        from practice import contextual_decode

        self.assertEqual(generate(self.g, "read", "prohibition"), ["ꯄꯥꯒꯅꯨ"])
        self.assertEqual(generate(self.g, "open", "polite"), ["ꯍꯥꯡꯕꯤꯌꯨ"])
        self.assertEqual(
            self.choose("Do not open the door.", "ꯊꯣꯡ ꯑꯗꯨ ꯍꯥꯡꯂꯣꯏ꯫")[0][0],
            "ꯊꯣꯡ ꯑꯗꯨ ꯍꯥꯡꯒꯅꯨ꯫",
        )
        self.assertEqual(
            self.choose("The bag is very light.", "ꯈꯥꯎ ꯑꯗꯨ ꯃꯉꯥꯜ ꯑꯣꯏ꯫", "ꯈꯥꯎ ꯑꯗꯨ ꯌꯥꯡꯕ ꯑꯣꯏ꯫")[0][0],
            "ꯈꯥꯎ ꯑꯗꯨ ꯌꯥꯡꯕ ꯑꯣꯏ꯫",
        )

        class FakeEngine:
            def encode(self, text):
                return text.split()

            def translate(self, items):
                yield "ꯃꯍꯥꯛꯅ ꯆꯥꯛ ꯊꯣꯡꯈꯤ꯫ ꯆꯥꯛ ꯑꯗꯨ ꯑꯁꯥꯕ ꯑꯣꯏꯈꯤ꯫", ""

        cand, note = contextual_decode(
            FakeEngine(),
            ["She cooked dinner."],
            "The rice was warm.",
            "ꯆꯦꯡ ꯑꯗꯨ ꯑꯁꯥꯕ ꯑꯣꯏꯈꯤ꯫",
            "word sense",
        )
        self.assertEqual(cand, "ꯆꯥꯛ ꯑꯗꯨ ꯑꯁꯥꯕ ꯑꯣꯏꯈꯤ꯫")
        self.assertEqual(note, "context window")
