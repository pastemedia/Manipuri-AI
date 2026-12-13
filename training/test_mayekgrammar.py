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
