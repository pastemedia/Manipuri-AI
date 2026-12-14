"""Offline vocabulary preview tests using stub decoder outputs."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from mayekgraph.knowledge import seed
from mayekgraph.reason import NEG_END, Session
from mayekgraph.store import Graph
from mayekgraph.words import consider
from practice import Practice

PROMPT = "My younger sister reads the newspaper."
FIRST = ("ꯑꯩꯒꯤ ꯏꯆꯦꯅ ꯄꯥꯎꯆꯦ ꯑꯗꯨ ꯄꯥꯕꯅꯤ꯫", "")
ALT = ("ꯏꯆꯜꯅꯥ ꯄꯥꯎꯆꯦ ꯑꯗꯨ ꯄꯥꯏ꯫", "")


class WordTest(unittest.TestCase):
    def test_select_complete_sentence_and_record_previous(self):
        decode = Mock(return_value=ALT)
        chosen, note = consider(PROMPT, FIRST, decode, lambda _: {}, NEG_END)
        self.assertEqual(chosen, ALT)
        self.assertIn(FIRST[0], note)
        decode.assert_called_once_with(PROMPT)

    def test_skip_when_ambiguous_or_already_handled(self):
        decode = Mock()
        for source in (
            "We left the bank and walked to the river bank.",
            "My younger sister sold rice.",
            "My younger sister did not call.",
            "My younger sister took a tablet.",
            "My younger sister spent 40 rupees.",
            "They run to school.",
            "The seedling has grown.",
            'He said, "My younger sister reads."',
        ):
            self.assertEqual(
                consider(source, FIRST, decode, None, NEG_END), (FIRST, "")
            )
        self.assertEqual(consider(PROMPT, ALT, decode, None, NEG_END), (ALT, ""))
        decode.assert_not_called()

    def test_reject_failed_decoder_or_failed_checks(self):
        for decode in (
            Mock(side_effect=RuntimeError("unavailable")),
            Mock(return_value=("", "length limit")),
            Mock(return_value=(ALT[0] + " English", "")),
            Mock(return_value=("ꯏꯆꯜꯅꯥ ꯄꯥꯎꯆꯦ ꯑꯗꯨ ꯄꯥꯗꯦ꯫", "")),
            Mock(return_value=FIRST),
        ):
            result, note = consider(PROMPT, FIRST, decode, lambda _: {}, NEG_END)
            self.assertEqual(result, FIRST)
            self.assertIn("review", note)
        result, _ = consider(
            PROMPT, FIRST, lambda _: ALT, lambda _: {"role": 1}, NEG_END
        )
        self.assertEqual(result, FIRST)

    def test_keep_question_and_details(self):
        en = "Who gave my younger sister a pen?"
        first = ("ꯑꯩꯒꯤ ꯃꯅꯥꯎꯅꯨꯄꯥꯕꯨ ꯀꯅꯥꯅꯥ ꯄꯦꯟ ꯑꯃꯥ ꯄꯤꯈꯤ?", "")
        alt = ("ꯏꯆꯜꯕꯨ ꯀꯅꯥꯅꯥ ꯄꯦꯟ ꯑꯃꯥ ꯄꯤꯈꯤꯒꯦ?", "")
        for draft in (alt[0].replace("?", "꯫"), alt[0].replace("ꯀꯅꯥꯅꯥ", "ꯃꯍꯥꯛꯅꯥ"), alt[0]):
            selected, _ = consider(
                en, first, Mock(return_value=(draft, "")), lambda _: {}, NEG_END
            )
            self.assertEqual(selected, alt if draft == alt[0] else first)

    def test_levels_and_glossary_take_priority(self):
        with (
            TemporaryDirectory() as d,
            Graph(Path(d) / "test.sqlite", create=True) as g,
        ):
            seed(g)
            decode = Mock(return_value=ALT)
            for level in ("0", "1", "2"):
                Session(g, level, vocabulary=decode).choose(PROMPT, FIRST, [FIRST])
            Session(g, glossary={"newspaper": "ꯄꯥꯎꯆꯦ"}, vocabulary=decode).choose(
                PROMPT, FIRST, [FIRST]
            )
            decode.assert_not_called()
            s = Session(g, vocabulary=decode)
            self.assertEqual(s.choose(PROMPT, FIRST, [FIRST])[0], ALT)
            self.assertEqual(s.changed, 1)

    @patch("practice.LessonReader")
    @patch("reader_update.load_engine")
    def test_opt_in_only(self, load, base):
        self.assertIsNone(Practice("fiction").word_engine)
        with self.assertRaises(ValueError):
            Practice("fiction", word_update=Path("words.delta"))
        with self.assertRaises(ValueError):
            Practice("verbs", graph=Mock(), word_update=Path("words.delta"))
        load.assert_not_called()
        engine = Practice("fiction", graph=Mock(), word_update=Path("words.delta"))
        self.assertIs(engine.word_engine, load.return_value)
        self.assertEqual(load.call_args.kwargs["delta_path"], Path("words.delta"))

    @patch("practice.LessonReader")
    @patch("reader_update.load_engine", side_effect=ValueError("Damaged update"))
    def test_failed_load_keeps_fiction(self, load, base):
        with patch("sys.stderr") as err:
            doc = Practice("fiction", graph=Mock(), word_update=Path("words.delta"))
        self.assertIsNone(doc.word_engine)
        self.assertIs(doc.engine, base.return_value)
        self.assertIn("keeping Fiction", str(err.write.call_args_list))
