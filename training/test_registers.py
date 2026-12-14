import unittest
from types import SimpleNamespace

from reader import BLOCKED, Document, segments, units
from registers import GenreReader, facts, inspect, polish


class RegisterTest(unittest.TestCase):
    def test_verse_keeps_line_and_indentation(self):
        reader = SimpleNamespace(genre="poetry", encode=str.split)
        text = "   Come! Come again.\r\n\r\n   Why?\n"
        parts = [s for s, _ in units(text, reader)]
        self.assertEqual("".join(parts), text)
        self.assertEqual([s for s in parts if s.strip()], ["Come! Come again.", "Why?"])

    def test_dialogue(self):
        source = "“Who is it?” she asked. I waited. “No!”"
        self.assertEqual(
            [s for s in segments(source, dialogue=True) if s.strip()],
            ["“Who is it?” she asked.", "I waited.", "“No!”"],
        )
        self.assertEqual(next(segments(source)), "“Who is it?”")

    def test_review(self):
        self.assertIn(facts("Imphal on Tuesday", "ꯃꯅꯤꯄꯨꯔ ꯂꯩꯕꯥꯛꯄꯣꯛꯄ"), BLOCKED)
        self.assertIn(facts("Tuesday in Imphal", "ꯅꯤꯡꯊꯧꯀꯥꯕ ꯏꯝꯐꯥꯜꯗ"), BLOCKED)
        self.assertEqual(facts("Tuesday in Imphal", "ꯂꯩꯕꯥꯛꯄꯣꯛꯄ ꯏꯝꯐꯜꯗ"), "")
        self.assertEqual(facts("From Imphal to Thoubal", "ꯏꯝꯐꯥꯜꯗꯒꯤ ꯊꯧꯕꯥꯜꯗ"), "")
        self.assertEqual(facts("From Imphal", "ꯃꯅꯤꯄꯨꯔꯤ"), "check place or weekday")
        self.assertEqual(
            inspect("22 in Imphal", "ꯊꯧꯕꯥꯜ 32", "numbers changed", "news"),
            "numbers changed",
        )
        self.assertEqual(
            inspect("For 20 years", "ꯆꯍꯤ 20ꯗꯒꯤ", "", "magazine"),
            "verify duration versus age",
        )
        self.assertEqual(
            inspect("She asked, “Why?”", "“ꯀꯔꯤꯒꯤ?”", "", "prose"), "verify speaker"
        )
        self.assertEqual(
            inspect("The mayor said", "ꯂꯥꯛꯈꯤ꯫", "", "news"), "verify attribution"
        )

    def test_new_checks(self):
        self.assertEqual(
            inspect(
                "She has not arrived.", "ꯃꯍꯥꯛ ꯌꯧꯗ꯭ꯔꯤ꯫", "check negative meaning", "news"
            ),
            "",
        )
        self.assertEqual(
            inspect("The children borrowed books.", "ꯂꯥꯏꯔꯤꯛ ꯍꯟꯈꯤ꯫", "", "news"),
            "verify borrowing versus returning",
        )
        self.assertEqual(
            inspect("I hear you", "ꯑꯗꯣꯝ", "", "poetry"), "verify poetic address"
        )
        self.assertEqual(inspect("I hear you", "ꯑꯗꯣꯝ", "", "magazine"), "")

    def test_factual_differences(self):
        self.assertEqual(
            inspect("My elder brother arrived.", "ꯏꯆꯦ ꯌꯧꯔꯦ꯫", "", "magazine"),
            "verify family relationship",
        )
        self.assertEqual(
            inspect("My elder brother arrived.", "ꯏꯆꯤꯟ ꯌꯧꯔꯦ꯫", "", "magazine"), ""
        )
        self.assertEqual(
            inspect("They are still missing.", "ꯃꯥꯡꯗ꯭ꯔꯤ꯫", "", "news"),
            "check missing versus found",
        )
        self.assertEqual(
            inspect(
                "They will not go.", "ꯃꯈꯣꯏ ꯆꯠꯂꯔꯣꯏ꯫", "check negative meaning", "news"
            ),
            "",
        )
        self.assertEqual(inspect("Rain, rain", "ꯅꯣꯡ ꯅꯣꯡ", "", "poetry"), "")

    def test_parent_substitution(self):
        self.assertIn(
            inspect("My father was there.", "ꯏꯃꯥ ꯂꯩꯔꯝꯃꯤ꯫", "", "prose"), BLOCKED
        )
        self.assertIn(
            inspect("Her mother said yes.", "ꯃꯄꯥꯅ ꯍꯣꯏ ꯍꯥꯏꯈꯤ꯫", "", "prose"), BLOCKED
        )
        self.assertEqual(
            inspect("Her mother and father", "ꯃꯃꯥ ꯑꯃꯁꯨꯡ ꯃꯄꯥ", "", "prose"), ""
        )
        self.assertEqual(inspect("My father", "ꯏꯄꯥ", "", "prose"), "")
        self.assertEqual(inspect("Rows of pots", "ꯆꯐꯨ ꯄꯔꯦꯡ ꯄꯔꯦꯡ", "", "magazine"), "")

    def test_large_poem(self):
        text = "  Stop. Listen!\r\n\r\nOne more line\n" * 1000
        reader = SimpleNamespace(genre="poetry", encode=str.split)
        spans = list(units(text, reader))
        self.assertEqual("".join(x for x, _ in spans), text)
        self.assertEqual(sum(bool(x.strip()) for x, _ in spans), 2000)

    def test_format(self):
        self.assertEqual(polish("Stars", "ꯊꯋꯥꯟꯃꯤꯆꯛꯁꯤꯡ꯫", "poetry"), "ꯊꯋꯥꯟꯃꯤꯆꯛꯁꯤꯡ")
        self.assertEqual(polish("“Yes?”", '" ꯍꯣꯏ? "', "prose"), "“ꯍꯣꯏ?”")
        self.assertEqual(polish("Science", "ꯁꯥꯏꯟ ꯭ ꯁ", "news"), "ꯁꯥꯏꯟꯁ")

    def test_genre_fallback_and_personal_priority(self):
        r = GenreReader.__new__(GenreReader)
        r.genre = "news"
        r.encode = str.split
        r.engine = object()
        r.updated = object()
        r.decode = lambda items, engine: [
            ("ꯏꯝꯐꯥꯜ" if engine is r.engine else "ꯊꯧꯕꯥꯜ", "") for s in items
        ]
        doc = Document.__new__(Document)
        doc.reader = r
        doc.forms = set()
        doc.trainer = SimpleNamespace(
            db=SimpleNamespace(lookup=lambda en: "ꯏꯝꯐꯥꯜ꯫" if en == "My town." else None),
            corrections={},
        )
        out = list(doc.stream("Imphal. My town."))
        self.assertEqual(out[0][1:], ("ꯏꯝꯐꯥꯜ", "IndicTrans2", ""))
        self.assertEqual(out[-1][1:], ("ꯏꯝꯐꯥꯜ꯫", "personal", ""))
        r.decode = lambda items, engine: [("ꯊꯧꯕꯥꯜ", "") for s in items]
        self.assertEqual(next(doc.stream("Imphal."))[1], "⟦Imphal.⟧")
