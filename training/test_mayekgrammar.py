from unittest.mock import patch

from mayekgraph.grammar import review
from mayekgraph.reason import Session
from test_mayekgraph import Fixture


class GrammarTest(Fixture):
    def test_forms(self):
        for en, good, bad in [
            ("Where are you going?", "ꯅꯪ ꯀꯗꯥꯏꯗ ꯆꯠꯂꯤꯕꯅꯣ?", "ꯅꯪ ꯆꯠꯂꯤꯕꯅꯣ?"),
            ("Are you going?", "ꯆꯠꯂꯤꯕ꯭ꯔꯥ?", "ꯆꯠꯂꯤ?"),
            ("Didn't you eat?", "ꯆꯥꯈꯤꯗꯕ꯭ꯔꯥ?", "ꯆꯥꯈꯤꯕ꯭ꯔꯥ?"),
            ("Don't go!", "ꯆꯠꯀꯅꯨ!", "ꯆꯠꯂꯨ!"),
            ("Let's eat.", "ꯆꯥꯔꯁꯤ꯫", "ꯆꯥꯕꯤꯌꯨ꯫"),
            ("Let me help you.", "ꯑꯩ ꯃꯇꯦꯡ ꯄꯥꯡꯒꯦ", "ꯑꯩꯕꯨ ꯃꯇꯦꯡ ꯄꯥꯡꯕꯤꯌꯨ"),
            ("I must go.", "ꯑꯩ ꯆꯠꯇ ꯌꯥꯗꯦ꯫", "ꯑꯩ ꯆꯠꯄꯥ ꯌꯥꯏ꯫"),
        ]:
            with self.subTest(en=en):
                self.assertFalse(review(en, good))
                self.assertTrue(review(en, bad))
        self.assertFalse(review("He must be home.", "ꯃꯍꯥꯛ ꯌꯨꯝꯗꯥ ꯂꯩꯔꯝꯒꯅꯤ꯫"))
        self.assertFalse(review("Have you eaten?", "ꯆꯥꯛ ꯆꯥꯔꯕꯔꯥ?"))

    def test_manipuri_extensions(self):
        for en, good, bad, flag in [
            ("What is this?", "ꯃꯁꯤ ꯀꯔꯤꯅꯣ?", "ꯃꯁꯤ ꯑꯁꯤꯅꯤ?", "question word"),
            ("Whose book is this?", "ꯂꯥꯏꯔꯤꯛ ꯑꯁꯤ ꯀꯅꯥꯒꯤꯅꯣ?", "ꯂꯥꯏꯔꯤꯛ ꯑꯁꯤ ꯃꯍꯥꯛꯀꯤꯅꯤ?", "question word"),
            ("How are you?", "ꯅꯪ ꯀꯃꯥꯏ ꯇꯧꯔꯤꯒꯦ?", "ꯅꯪ ꯐꯔꯤꯒꯦ?", "question word"),
            ("Where are you going?", "ꯅꯪ ꯀꯗꯥꯏꯗ ꯆꯠꯂꯤꯕꯅꯣ?", "ꯅꯪ ꯀꯗꯥꯏꯗ ꯆꯠꯂꯤꯕ꯭ꯔꯥ?", "wh question ending"),
            ("Hasn't she eaten yet?", "ꯃꯍꯥꯛ ꯆꯥꯗ꯭ꯔꯤꯕ꯭ꯔꯥ?", "ꯃꯍꯥꯛ ꯆꯥꯔꯕ꯭ꯔꯥ?", "negative question ending"),
            ("Has the girl not eaten yet?", "ꯅꯨꯄꯤꯃꯆꯥ ꯑꯗꯨ ꯆꯥꯗ꯭ꯔꯤꯕ꯭ꯔꯥ?", "ꯅꯨꯄꯤꯃꯆꯥ ꯑꯗꯨ ꯆꯥꯈ꯭ꯔꯕ꯭ꯔꯥ?", "negative question ending"),
            ("Please open the window.", "ꯊꯣꯡꯅꯥꯎ ꯑꯗꯨ ꯍꯥꯡꯕꯤꯌꯨ꯫", "ꯊꯣꯡꯅꯥꯎ ꯑꯗꯨ ꯍꯥꯡꯈꯤ꯫", "polite request ending"),
            ("Let me carry your bag.", "ꯑꯩ ꯅꯪꯒꯤ ꯈꯥꯎ ꯄꯨꯒꯦ꯫", "ꯑꯩ ꯅꯪꯒꯤ ꯈꯥꯎ ꯄꯨꯕꯤꯌꯨ꯫", "offer versus request"),
            ("I cannot go.", "ꯑꯩ ꯆꯠꯄꯥ ꯉꯝꯗꯦ꯫", "ꯑꯩ ꯆꯠꯈꯤ꯫", "ability negation"),
        ]:
            with self.subTest(en=en):
                self.assertFalse(review(en, good))
                self.assertIn(flag, review(en, bad))

    def test_late_regression(self):
        en = "I have to, there is so much work in the office."
        first = ("ꯑꯩ ꯇꯧꯒꯗꯕꯅꯤ, ꯑꯣꯐꯤꯁꯇ ꯊꯕꯛ ꯌꯥꯝꯅꯥ ꯂꯩꯔꯤ꯫", "")
        alt = ("ꯑꯩ ꯇꯧꯗꯕꯥ ꯌꯥꯔꯦ, ꯑꯣꯐꯤꯁꯇꯥ ꯊꯕꯛ ꯌꯥꯝꯅꯥ ꯂꯩꯔꯤ꯫", "")
        session = Session(self.g, pack=True)
        with patch("mayekgraph.semantics.refine", return_value=(alt, ["stale"])):
            result, note = session.choose(en, first, [first, alt])
        self.assertEqual(first, result)
        self.assertIn("MayekGrammar retained draft for obligation", note)
        self.assertNotIn("stale", note)
        self.assertEqual(session.changed, 0)
