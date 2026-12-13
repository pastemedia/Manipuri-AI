import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from mayekverify import verify
from practice import Practice
from reader import Document


class VerifyTest(unittest.TestCase):
    def test_studio_failures(self):
        for draft in ("", "......꯫", "  — "):
            self.assertIn("empty translation", verify("Send the link.", draft))
        source = "Too late—Ibemhal had already swung the brass handle open to peek inside."
        self.assertIn("possible omission", verify(source, "ꯊꯦꯡꯊꯔꯦ"))
        self.assertEqual(verify("Have you eaten?", "ꯆꯥꯔꯕ꯭ꯔꯥ?"), [])

    def test_independent_checks(self):
        flags = verify("Do you have 50 books?", "ꯂꯥꯏꯔꯤꯛ ꯑꯃꯥ " * 3)
        self.assertEqual(set(flags), {"repeated phrase", "check numeric details",
                                      "check question punctuation"})
        self.assertFalse(verify("50 books", "ꯂꯥꯏꯔꯤꯛ ꯵꯰"))
        self.assertEqual(verify("Hello", "Hello"), ["missing Mayek text"])

    def test_preserve_document_draft_and_note(self):
        doc = Document.__new__(Document)
        doc._stream = lambda _: iter([("Where?", "ꯀꯗꯥꯏꯗꯥ", "model", "prior")])
        _, draft, _, note = next(doc.stream("Where?"))
        self.assertEqual(draft, "ꯀꯗꯥꯏꯗꯥ")
        self.assertIn("prior · MayekVerify", note)

    def test_practice_retry_skips_punctuation(self):
        engine = Mock()
        engine.translate.return_value = [("...꯫", "missing translation")]
        engine.encode.side_effect = str.split
        engine.engine.translate_batch.return_value = [
            SimpleNamespace(hypotheses=[["...", "</s>"], ["ꯍꯣꯏ꯫", "</s>"]])
        ]
        with patch("practice.LessonReader", return_value=engine):
            doc = Practice("fiction")
            _, draft, _, note = next(doc.stream("Yes."))
            self.assertEqual(draft, "ꯍꯣꯏ꯫")
            self.assertIn("retry", note)
