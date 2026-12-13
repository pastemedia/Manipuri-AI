import unittest

from lessons import Everyday, inspect, structured_retry


class LessonTests(unittest.TestCase):
    def test_clock_direction_and_minutes(self):
        phrase = "Ten minutes past five"
        self.assertEqual(structured_retry(phrase), "ꯄꯨꯡ ꯃꯉꯥ ꯇꯥꯗꯨꯅꯥ ꯃꯤꯅꯤꯠ ꯇꯔꯥ")
        self.assertFalse(inspect(phrase, structured_retry(phrase)))
        self.assertTrue(inspect(phrase, structured_retry("Ten minutes to five")))
        self.assertTrue(inspect(phrase, structured_retry("Fifteen minutes past five")))
        self.assertTrue(inspect("Half past three", "ꯄꯨꯡ ꯑꯍꯨꯝ ꯇꯥꯔꯦ꯫"))

    def test_no_rule_for_ambiguous_or_negative_input(self):
        for en in [
            "One bunch is not seventy rupees.",
            "He paid ten rupees.",
            "Sixty minutes to three",
            "It isn't 11 o'clock.",
            "The total is 4.50 rupees.",
            "It is 13 o'clock.",
        ]:
            with self.subTest(en=en):
                self.assertFalse(structured_retry(en))

    def test_contradictory_clock(self):
        en = "It’s 11 o’clock."
        self.assertTrue(inspect(en, "ꯄꯨꯡ ꯱꯱ (ꯇꯔꯥꯅꯤꯊꯣꯏ) ꯇꯥꯔꯦ꯫"))
        self.assertFalse(inspect(en, "ꯄꯨꯡ ꯱꯱ ꯇꯥꯔꯦ꯫"))
        self.assertEqual(structured_retry(en), "ꯄꯨꯡ 11 (ꯇꯔꯥꯃꯥꯊꯣꯏ) ꯇꯥꯔꯦ꯫")

    def test_digit_and_price_word_agree(self):
        self.assertFalse(inspect("40 rupees", "ꯂꯨꯄꯥ ꯅꯤꯐꯨ (꯴꯰)"))
        self.assertTrue(inspect("40 rupees", "ꯂꯨꯄꯥ ꯀꯨꯟ (40)"))
        self.assertTrue(inspect("150 rupees", "ꯂꯨꯄꯥ ꯆꯥꯃꯥ 150 ꯇꯥꯔꯦ꯫"))
        self.assertFalse(inspect("150 rupees", "ꯂꯨꯄꯥ ꯆꯥꯃꯥ ꯌꯥꯡꯈꯩ (150)"))
        self.assertTrue(inspect("twenty rupees", "ꯂꯨꯄꯥ ꯀꯨꯟꯊ꯭ꯔꯥ ꯅꯤ꯫"))

    def test_flag_retries_and_leave_unresolved_english_in_brackets(self):
        doc = Everyday.__new__(Everyday)
        doc.retries = {"Monday": ("ꯂꯩꯄꯥꯛꯄꯣꯛꯄꯥ", ""), "Tuesday": ("ꯂꯩꯄꯥꯛꯄꯣꯛꯄꯥ", "")}
        doc.plain_stream = lambda _: iter(
            [
                ("One bunch is seventy rupees.", "ꯂꯨꯄꯥ ꯀꯨꯟ", "IndicTrans2", ""),
                (
                    "The total is 150 rupees.",
                    "⟦The total is 150 rupees.⟧",
                    "IndicTrans2",
                    "numbers changed",
                ),
                ("Monday", "ꯏꯔꯥꯏ", "IndicTrans2", ""),
                ("Tuesday", "ꯏꯔꯥꯏ", "IndicTrans2", ""),
                (" \r\n", " \r\n", "copy", ""),
            ]
        )
        rows = list(doc.stream(""))
        self.assertIn("ꯍꯨꯝꯐꯨꯇꯔꯥ", rows[0][1])
        self.assertEqual(rows[1][1], "ꯄꯨꯟꯅꯥ ꯂꯨꯄꯥ ꯱꯵꯰ ꯇꯥꯔꯦ꯫")
        self.assertEqual(rows[2][1], "⟦Monday⟧")
        self.assertEqual(rows[3][2], "Mayek parent retry")
        self.assertTrue(all(row[3] for row in rows[:4]))
        self.assertEqual(rows[4][1], " \r\n")
