import tempfile
import unittest
from pathlib import Path

from reader import (
    Context,
    Document,
    clean_output,
    form,
    review,
    segments,
    translate_file,
    units,
)


class Dummy:
    def encode(self, text):
        return text.split()

    def translate(self, items):
        for s in items:
            yield "ꯃꯍꯥꯛꯅ ꯆꯠꯈꯤ꯫", review(s, "ꯃꯍꯥꯛꯅ ꯆꯠꯈꯤ꯫")


class DocumentTest(unittest.TestCase):
    def setUp(self):
        self.doc = Document.__new__(Document)
        self.doc.reader = Dummy()
        self.doc.direct = lambda s: None

    def test_titles_quotes_digits_and_spacing(self):
        s = "  Dr. Singh paid 3.20.  “Really?”\r\n\r\nYes!\tEnd."
        self.assertEqual("".join(segments(s)), s)
        self.assertEqual(
            [x for x in segments(s) if x.strip()],
            ["Dr. Singh paid 3.20.", "“Really?”", "Yes!", "End."],
        )

    def test_long_sentence(self):
        s = "Big word, " * 4000 + "end.\n" + "x" * 1200
        spans = list(units(s, Dummy()))
        self.assertEqual("".join(x for x, _ in spans), s)
        self.assertTrue(all(len(x.split()) <= 150 for x, _ in spans))
        self.assertEqual(spans[-1][1], "oversized token")
        self.assertIn("split sentence", [w for _, w in spans])

    def test_copy_on_loss_and_personal_priority(self):
        s = "He went.  He went 2 times.\n\nꯃꯤꯡ\n"
        outputs = list(self.doc.stream(s))
        self.assertEqual("".join(x[0] for x in outputs), s)
        self.assertEqual(
            "".join(x[1] for x in outputs), "ꯃꯍꯥꯛꯅ ꯆꯠꯈꯤ꯫  ⟦He went 2 times.⟧\n\nꯃꯤꯡ\n"
        )
        self.assertEqual(outputs[2][3], "numbers changed")
        self.doc.direct = lambda s: ("ꯃꯍꯥꯛ ꯆꯠꯈꯤ꯫", "personal")
        self.assertEqual(next(self.doc.stream("He went."))[2], "personal")

    def test_context_scope(self):
        c = Context()
        coast = "ꯁꯃꯨꯗ꯭ꯔ ꯇꯣꯔꯕꯥꯟꯗ"
        c.apply("A lake.", "", "copy")
        self.assertEqual(c.apply("On the shore.", coast, "IndicTrans2"), "ꯄꯥꯠ ꯃꯄꯥꯟꯗ")
        self.assertEqual(c.apply("On the shore.", coast, "personal"), coast)
        self.assertEqual(c.apply("The shore of the sea.", coast, "IndicTrans2"), coast)
        self.assertEqual(c.apply("On the shore.", coast, "IndicTrans2"), coast)

    def test_character_and_meaning_checks(self):
        self.assertEqual(clean_output(["▁ꯁ", "▁꯭", "▁ꯀꯨꯜ", "▁꯫"]), "ꯁ꯭ꯀꯨꯜ꯫")
        self.assertEqual(review("12 books", "ꯂꯥꯏꯔꯤꯛ ꯱꯲"), "")
        self.assertTrue(review("We did not go.", "ꯑꯩꯈꯣꯏ ꯆꯠꯈꯤ꯫"))
        self.assertNotEqual(form("I will go."), form("I will not go."))

    def test_file_safety(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "English.txt"
            source.write_bytes(b"He went.\r\nHe went.")
            target = Path(tmp) / "out.txt"
            translate_file(source, target, self.doc)
            self.assertIn(b"\r\n", target.read_bytes())
            with self.assertRaises(FileExistsError):
                translate_file(source, target, self.doc)
            self.assertEqual(source.read_bytes(), b"He went.\r\nHe went.")
