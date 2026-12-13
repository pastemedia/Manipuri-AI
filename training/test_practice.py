"""Practice reader regression checks without model weights."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from practice import MODES, Practice, pieces
from reader import translate_file


class Fake:
    def encode(self, source):
        return list(source)

    def translate(self, prompts):
        for prompt in prompts:
            assert len(prompt) <= 150
            yield ("ꯆꯠꯈꯤ꯫", "numbers changed")


class PracticeTest(unittest.TestCase):
    def setUp(self):
        self.fake = Fake()
        with patch("practice.LessonReader", return_value=self.fake) as load:
            self.doc = Practice("fiction", Path("reader"))
            load.assert_called_once_with(Path("reader"), model="fiction")

    def test_allowed_choices(self):
        self.assertEqual(len(MODES), 7)
        with self.assertRaises(ValueError):
            Practice("../personal")

    def test_layout_and_questions(self):
        source = "  *I will stay!* she resolved.\r\n\r\n“Who came?” he asked. Why? When?\n[DING—]"
        spans = list(pieces(source, self.fake))
        self.assertEqual("".join(x for x, _, _ in spans), source)
        self.assertEqual(
            [p for _, p, _ in spans if p],
            [
                "I will stay! she resolved.",
                "“Who came?” he asked.",
                "Why?",
                "When?",
                "Ding!",
            ],
        )
        self.assertEqual(next(self.doc.stream("[DING—]"))[1], "[ꯆꯠꯈꯤ—]")

    def test_unbroken_input(self):
        source = ("Example word " * 950) + "\n" + "b" * 3050 + "\n\nꯅꯪ ꯆꯠꯈꯤ꯫"
        out = list(self.doc.stream(source))
        self.assertEqual("".join(x[0] for x in out), source)
        self.assertTrue(
            all("split" in msg for _, _, method, msg in out if method != "copy")
        )
        self.assertEqual(out[-1][1], "ꯅꯪ ꯆꯠꯈꯤ꯫")

    def test_warnings_keep_drafts(self):
        for mode in MODES:
            self.doc.mode = mode
            source = "Why didn't she come at 5?"
            (row,) = self.doc.stream(source)
            self.assertEqual(row[:3], (source, "ꯆꯠꯈꯤ꯫", "Mayek " + mode))
            self.assertIn("numbers changed", row[3])
            self.assertIn("question", row[3])

    def test_retry_and_empty_output(self):
        self.fake.translate = lambda batch: iter([("", "length limit")])
        for hyp, expected in [(["ꯌꯥꯏ", "</s>"], "ꯌꯥꯏ"), (["ꯌꯥꯏ"], "Incomplete.")]:
            self.fake.engine = SimpleNamespace(
                translate_batch=lambda *a, hyp=hyp, **kw: [
                    SimpleNamespace(hypotheses=[hyp])
                ]
            )
            (row,) = self.doc.stream("Incomplete.")
            self.assertEqual(row[1], expected)
            self.assertIn("retry", row[3])

    def test_no_profile_or_overwrite(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            src = folder / "input.txt"
            dest = folder / "draft.txt"
            src.write_bytes(b"A question?\r\n\r\nAnother one?\n")
            translate_file(src, dest, self.doc)
            original = dest.read_bytes()
            self.assertEqual(original.decode(), "ꯆꯠꯈꯤ꯫\r\n\r\nꯆꯠꯈꯤ꯫\n")
            with self.assertRaises(FileExistsError):
                translate_file(src, dest, self.doc)
            self.assertEqual(original, dest.read_bytes())
            records = list(
                map(
                    json.loads,
                    (folder / "draft.txt.review.jsonl").read_text().splitlines(),
                )
            )
            self.assertEqual([z["offset"] for z in records], [0, 15])
            self.assertEqual(len(list(folder.iterdir())), 3)
