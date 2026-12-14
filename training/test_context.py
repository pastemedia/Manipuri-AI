"""Small synthetic fixtures. No external datasets or model files needed."""

import json
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

import reader
from mayekgraph.build_context import index, learn
from mayekgraph.context_pack import FILES, NOTICES, ContextPack, features
from mayekgraph.knowledge import seed
from mayekgraph.reason import Session
from mayekgraph.store import Graph
from practice import Practice

EVIDENCE = {
    "kick the bucket": ["v00000001"],
    "die": ["v00000001"],
    "spill the beans": ["v00000002"],
    "let the cat out of the bag": ["v00000002"],
    "run": ["v00000003", "v00000004"],
    "execute": ["v00000003"],
    "operate": ["v00000004"],
}
FRAMES = {
    v + ".01": {
        "recipient": "3" if v == "offer" else "2",
        "roles": {
            "0": "agent",
            "1": "item",
            "2": "recipient or price",
            "3": "recipient",
        },
    }
    for v in ("give", "send", "offer", "show", "lend", "pay")
}
MAG = {
    "phrases": {"kick the bucket": [2, 3], "break the ice": [1, 2]},
    "weights": {"R=after": 4},
    "threshold": 2,
}
PACK = ContextPack(EVIDENCE, MAG["phrases"], MAG["weights"], MAG["threshold"], FRAMES)


class PackTest(unittest.TestCase):
    def test_offsets_and_inflection(self):
        self.assertEqual(
            features("She kicked the bucket today", 4, 21),
            {"she", "L=she", "today", "R=today"},
        )
        self.assertIn(
            "figurative", PACK.hint("He kicked the bucket after a long illness.")
        )
        self.assertIn("literal", PACK.hint("He kicks the bucket into the river."))
        self.assertIn("broke the ice", PACK.hint("She broke the ice."))
        self.assertFalse(PACK.hint("Kick. The bucket fell."))

    def test_index_and_integrity(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "mini"
            src.write_text(
                "  header\nword_pair v 2 1 @ 2 1 00000001 00000002\n", encoding="utf8"
            )
            self.assertEqual(
                dict(index(src)), {"word pair": ["v00000001", "v00000002"]}
            )
            files = {
                name: json.dumps(value)
                for name, value in zip(FILES, (EVIDENCE, MAG, FRAMES), strict=True)
            }
            files.update(dict.fromkeys(NOTICES, "test"))
            manifest = {"version": 1, "sha256": {}}
            for name, text in files.items():
                raw = text.encode()
                manifest["sha256"][name] = sha256(raw).hexdigest()
                (root / name).write_bytes(raw)
            (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf8")
            self.assertEqual(PACK, ContextPack.load(root))
            (root / "magpie.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "Damaged"):
                ContextPack.load(root)

    def test_deduplicates_documents_across_splits(self):
        def row(split, doc, label):
            return {
                "document_id": doc,
                "split": split,
                "label": label,
                "idiom": split + " and more",
                "context": ["", "", "a word here"],
                "offsets": [[2, 6]],
            }

        rows = [
            row(split, split + label, label)
            for split in ("training", "development", "test")
            for label in "il"
        ]
        rows.extend(
            [
                row("training", "testi", "i"),
                row("development", "testl", "l"),
                row("training", "developmenti", "l"),
            ]
        )
        data, report = learn(rows)
        self.assertEqual(set(data["phrases"]), {"training and more"})
        self.assertEqual(data["phrases"]["training and more"], [1, 1])
        self.assertEqual(list(report["split_sizes"].values()), [2, 2, 2])
        self.assertNotIn("word", data["weights"])


class ContextTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.graph = Graph(Path(tmp.name) / "test.db", create=True)
        self.addCleanup(self.graph.close)
        seed(self.graph)
        self.en = "Who spilled the beans about the party?"
        self.bad = "ꯄꯥꯔꯇꯤ ꯑꯗꯨꯒꯤ ꯃꯇꯥꯡꯗꯥ ꯀꯅꯥꯅꯥ ꯕꯤꯟꯁꯁꯤꯡ ꯆꯥꯏꯊꯣꯛꯈꯤꯕꯒꯦ?"
        self.alt = "ꯀꯅꯥꯅꯥ ꯄꯥꯔꯇꯤ ꯑꯗꯨꯒꯤ ꯃꯔꯝꯗꯥ ꯂꯣꯠꯄꯥ ꯄꯥꯎ ꯑꯗꯨ ꯐꯣꯡꯗꯣꯛꯈꯤꯕꯒꯦ?"
        self.retry = Mock(return_value=[(self.alt, "")])

    def select(self, en, *texts, level="auto", pack=PACK, glossary=None):
        self.session = Session(self.graph, level, glossary, pack=pack, retry=self.retry)
        options = [(t, reader.review(en, t)) for t in texts]
        (text, _), note = self.session.choose(en, options[0], options)
        self.assertNotIn("unavailable, original draft", note)
        return text, note

    def test_incomplete_first_pass_requires_a_valid_question(self):
        self.assertEqual(self.select(self.en, "")[0], self.alt)
        self.retry.assert_called_once_with(
            "About the party, who revealed the hidden information?"
        )
        self.retry.return_value = [("ꯀꯅꯥ?!!!!????", "")]
        self.assertEqual(self.select(self.en, "")[0], "")
        self.assertEqual(self.select("Who spilled the beans on the floor?", "")[0], "")
        self.assertEqual(self.retry.call_count, 2)

    def test_preserve_ability(self):
        initial = "ꯀꯝꯄ꯭ꯌꯨꯇꯔ ꯑꯁꯤ ꯄ꯭ꯔꯣꯒ꯭ꯔꯥꯝ ꯑꯗꯨ ꯆꯦꯟꯕꯥ ꯉꯝꯕ꯭ꯔꯥ?"
        alternate = initial.replace("ꯆꯦꯟ", "ꯆꯂꯥꯏ")
        en = "Can this computer run the program?"
        self.assertEqual(
            self.select(en, initial, alternate.replace("ꯉꯝ", "ꯌꯥ"))[0], initial
        )
        self.assertEqual(self.select(en, initial, alternate)[0], alternate)

    def test_relation_required(self):
        no_wn = ContextPack({}, PACK.phrases, PACK.weights, PACK.threshold, PACK.frames)
        self.assertEqual(
            self.select(self.en, self.bad, self.alt, pack=no_wn)[0], self.bad
        )
        self.retry.assert_not_called()

    def test_rerank_before_retry(self):
        text, note = self.select(self.en, self.bad, self.alt)
        self.assertEqual(text, self.alt)
        self.assertIn("candidate selection", note)
        self.assertEqual(self.session.changed, 1)
        self.retry.assert_not_called()

    def test_one_pass_and_original_review(self):
        text, note = self.select(self.en, self.bad)
        self.assertEqual(text, self.alt)
        self.assertIn(self.bad, note)
        self.retry.assert_called_once_with(
            "Who revealed the hidden information about the party?"
        )
        self.retry.side_effect = RuntimeError("unavailable")
        self.assertEqual(self.select(self.en, self.bad)[0], self.bad)

    def test_rejects_loss(self):
        for alt in (
            self.alt[:-1],
            self.alt.replace("ꯄꯥꯔꯇꯤ", "ꯌꯨꯝ"),
            self.alt.replace("ꯀꯅꯥꯅꯥ", "ꯃꯍꯥꯛ"),
            self.alt.replace("ꯈꯤꯕꯒꯦ", "ꯈꯤꯗꯕꯒꯦ"),
            "42 " + self.alt,
            "abc " + self.alt,
        ):
            self.retry.return_value = [(alt, "")]
            self.assertEqual(self.select(self.en, self.bad)[0], self.bad)
        self.retry.return_value = [(self.alt, "")]
        self.assertEqual(
            self.select(self.en, self.bad, glossary={"party": "ꯀꯨꯝꯍꯩ"})[0], self.bad
        )

    def test_opt_in_and_low_levels(self):
        for level in ("0", "1", "2"):
            self.assertEqual(
                self.select(self.en, self.bad, self.alt, level=level)[0], self.bad
            )
        self.assertEqual(
            self.select(self.en, self.bad, self.alt, pack=None)[0], self.bad
        )
        self.retry.assert_not_called()

    def test_no_inference_from_weak_evidence(self):
        for en in (
            "Who spilled the beans on the floor?",
            "She did not spill the beans about the party.",
            "Who spilled the beans about the party and why?",
            'She asked, "Who spilled the beans about the party?"',
            "Who spilled the beans about the party in 2000?",
            "Mani and Tomba spilled the beans about the party.",
        ):
            self.assertEqual(self.select(en, self.bad)[0], self.bad)
        t = "ꯃꯍꯥꯛ ꯁꯤꯈꯤ꯫"
        alt = "ꯃꯍꯥꯛꯅꯥ ꯕꯥꯜꯇꯤꯟ ꯑꯗꯨ ꯀꯥꯎꯈꯤ꯫"
        chosen, note = self.select("He kicked the bucket.", t, alt)
        self.assertEqual(chosen, t)
        self.assertIn(alt, note)
        self.retry.assert_not_called()

    def test_participant_slots(self):
        wrong = "ꯅꯪꯅꯥ ꯊꯕꯛ ꯑꯗꯨ ꯀꯅꯥꯅꯥ ꯄꯤꯈꯤꯒꯦ?"
        alt = wrong.replace("ꯅꯪꯅꯥ", "ꯅꯪꯗꯥ")
        text, note = self.select("Who offered you the job?", wrong, alt)
        self.assertEqual(text, alt)
        self.assertIn("ARG3 you", note)
        self.retry.assert_not_called()
        x = "ꯇꯣꯝꯕꯥꯅꯥ ꯃꯅꯤꯗꯥ ꯃꯦꯁꯦꯖ ꯑꯃꯥ ꯊꯥꯈꯤ꯫"
        y = "ꯃꯅꯤꯅꯥ ꯇꯣꯝꯕꯥꯗꯥ ꯃꯦꯁꯦꯖ ꯑꯃꯥ ꯊꯥꯈꯤ꯫"
        for en, bad, good in (
            ("Mani sent a message to Tomba.", x, y),
            ("Tomba sent a message to Mani.", y, x),
            ("Mani sent Tomba a message.", x, y),
        ):
            text, note = self.select(en, bad, good)
            self.assertEqual(text, good)
            self.assertIn("ARG2", note)
        self.retry.return_value = [(y, "")]
        text, note = self.select("Mani sent Tomba a message.", x)
        self.assertEqual(text, y)
        self.retry.assert_called_with("Mani sent a message to Tomba.")

    def test_human_subject_run_software(self):
        bad = "ꯃꯍꯥꯛꯅ ꯄ꯭ꯔꯣꯒ꯭ꯔꯥꯝ ꯑꯗꯨ ꯆꯦꯟꯈꯤ꯫"
        good = "ꯃꯍꯥꯛꯅ ꯄ꯭ꯔꯣꯒ꯭ꯔꯥꯝ ꯑꯗꯨ ꯆꯂꯥꯏꯈꯤ꯫"
        self.retry.return_value = [(good, "")]
        text, note = self.select("She ran the program.", bad)
        self.assertEqual(text, good)
        self.retry.assert_called_once_with("She operated the program.")

    def test_sequence_of_questions(self):
        class Engine:
            engine = None

            def encode(self, en):
                return en.split()

            def decode(engine, sentences, model, *, choose):
                for x in sentences:
                    pair = (self.alt if "revealed" in x else self.bad, "")
                    yield choose(x, pair, [pair])

        doc = Practice.__new__(Practice)
        doc.engine = Engine()
        doc.graph = self.graph
        doc.mode = "fiction"
        doc.level = "auto"
        doc.glossary = None
        doc.context_pack = PACK
        x = self.en + "\n\nWho spilled the beans on the floor?"
        parts = list(doc.stream(x))
        self.assertEqual("".join(p[0] for p in parts), x)
        self.assertEqual("".join(p[1] for p in parts), self.alt + "\n\n" + self.bad)
        self.assertIn("second pass", parts[0][3])
        self.assertNotIn("second pass", parts[-1][3])
