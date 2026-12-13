import unittest

from exam import meaning, notation, paper_stream, phrase, structured
from reader import BLOCKED


class Stub:
    def direct(self, x):
        if x == "My correction.":
            return "ꯑꯩꯒꯤ ꯋꯥꯍꯩ꯫", "personal"

    def plain_stream(self, x):
        for i, fragment in enumerate(x.split("\n")):
            if i:
                yield "\n", "\n", "copy", ""
            yield fragment, "ꯋꯥꯍꯪ", "IndicTrans2 academic", ""


class ExamTest(unittest.TestCase):
    def translate(self, text):
        parts = list(paper_stream(Stub(), text))
        self.assertEqual("".join(s for s, *_ in parts), text)
        return "".join(t for _, t, _, _ in parts)

    def test_structure(self):
        src = (
            "  Q.12 (b) Where is the school?  [2 marks]\r\n\r\n  (A) Water   (B) Air\n"
        )
        self.assertEqual(
            self.translate(src),
            "  Q.12 (b) ꯋꯥꯍꯪ  [2 marks]\r\n\r\n  (A) ꯏꯁꯤꯡ   (B) ꯅꯨꯡꯁꯤꯠ\n",
        )

    def test_layout(self):
        text = "1. Read. [1]\n  \r\n2) Choose.\t(3 marks)\r\n" * 100
        self.assertEqual(
            self.translate(text), text.replace("Read.", "ꯋꯥꯍꯪ").replace("Choose.", "ꯋꯥꯍꯪ")
        )

    def test_marks_and_blanks(self):
        self.assertEqual(
            self.translate("Time: 2 hours\nName: _______\n1. Answer here ____ [1]"),
            "ꯃꯇꯝ: ꯄꯨꯡ 2\nꯃꯤꯡ: _______\n1. ꯋꯥꯍꯪ ____ [1]",
        )

    def test_operators(self):
        self.assertIn("42ꯗꯒꯤ 7", self.translate("1. Subtract 7 from 42. [2]"))
        self.assertIn("3.2 km", self.translate("Convert 3.2 km into m."))
        for formula in [
            "a² + b² = c²",
            "6 × (12 − 8)",
            "a/b = c/d",
            "H₂O",
            "v = 4 m/s",
        ]:
            self.assertTrue(notation(formula))
            self.assertIn(formula, self.translate("3. Solve: " + formula))
        self.assertFalse(notation("Is it 2?"))

    def test_unparsed_formula_needs_review(self):
        for x in (
            "Does x + 2 = 14 hold?",
            "Explain x + y in words.",
            "Is a/b positive?",
            "The ____ is a gas.",
        ):
            _s, t, _m, w = next(paper_stream(Stub(), x))
            self.assertEqual(t, x)
            self.assertIn("notation", w)

    def test_action_and_time(self):
        self.assertIn("time of day", meaning("Every afternoon", "ꯅꯨꯃꯤꯗꯥꯡ ꯈꯨꯗꯤꯡꯃꯛ", ""))
        self.assertIn("drawing", meaning("Draw a square.", "ꯏꯌꯨ꯫", ""))
        self.assertIn("17 × 14", self.translate("Multiply 17 by 14."))

    def test_priority(self):
        self.assertEqual(self.translate("3. My correction. [2]"), "3. ꯑꯩꯒꯤ ꯋꯥꯍꯩ꯫ [2]")

    def test_meaning(self):
        self.assertIn(meaning("Do not use a ruler.", "ꯔꯨꯂꯥ ꯁꯤꯖꯤꯟꯅꯕ ꯌꯥꯏ꯫", ""), BLOCKED)
        self.assertIn(
            meaning(
                "Which is NOT a plant?", "ꯀꯔꯝꯕꯅ ꯄꯥꯝꯕꯤ ꯑꯃꯅꯣ?", "check negative meaning"
            ),
            BLOCKED,
        )
        self.assertIn(
            meaning("Choose the incorrect answer.", "ꯑꯆꯨꯝꯕ ꯄꯥꯎꯈꯨꯝ ꯈꯜꯂꯨ꯫", ""), BLOCKED
        )
        self.assertNotEqual(
            structured("Answer any 2 questions."),
            structured("Answer only 2 questions."),
        )
        self.assertIsNone(structured("Answer any 2 questions except the first."))

    def test_quoted_terms(self):
        self.assertIn("“narrow”", self.translate("Write the opposite of “narrow”."))

    def test_full_paper_separates_rules_and_language(self):
        from academic_data import document, paper

        records = [p for p in paper_stream(Stub(), document()) if p[0].strip()]
        lines = [p for p in paper() if p[1]]
        for record, (left, en, ref, right, language) in zip(
            records, lines, strict=True
        ):
            self.assertEqual(record[0], left + en + right)
            self.assertEqual(record[1], left + ("ꯋꯥꯍꯪ" if language else ref) + right)
        self.assertEqual(sum(line[4] for line in lines), 30)
        self.assertEqual(len(lines), 43)

    def test_prompt_separation(self):
        from academic_data import contrast, drills, paper, references, rows, splits
        from feedback import template

        taught = {
            template(x) for part in splits(1392) for x, y in references(part, 1392)
        }
        self.assertEqual(len(taught), 153)
        taught.update(template(x) for x, y in drills())
        taught.update(template(x) for x, y in contrast())
        check = [template(x) for a, x, y, b, lang in paper() if lang]
        check.extend(template(x) for x, y in rows("fresh") + rows("unseen"))
        self.assertEqual(len(set(check)), 58)
        self.assertTrue(taught.isdisjoint(check))

    def test_collapsed_comparison(self):
        prompt = "What is the difference between a pond and a lake?"
        self.assertIn(meaning(prompt, "ꯄꯥꯠ ꯑꯃꯁꯨꯡ ꯄꯥꯠꯀꯤ ꯃꯔꯛꯇ ꯀꯔꯤ ꯈꯦꯠꯅꯕꯒꯦ?", ""), BLOCKED)
        self.assertEqual(
            meaning(prompt, "ꯄꯨꯈ꯭ꯔꯤ ꯑꯃꯁꯨꯡ ꯄꯥꯠ ꯑꯅꯤꯒꯤ ꯃꯔꯛꯇ ꯀꯔꯤ ꯈꯦꯠꯅꯕꯒꯦ?", ""), ""
        )

    def test_school_terms_and_companions(self):
        self.assertTrue(meaning("Describe a mountain.", "ꯆꯤꯡ ꯑꯃ꯫", ""))
        self.assertFalse(meaning("Describe a hill.", "ꯆꯤꯡ ꯑꯃ꯫", ""))
        original = "ꯑꯉꯥꯡ ꯑꯗꯨꯒ ꯀꯅꯥꯅ ꯆꯠꯈꯤꯕꯅꯣ?"
        q = "Who went with the child?"
        edited = phrase(q, original)
        self.assertIn("ꯂꯣꯏꯅꯅ", edited)
        self.assertEqual(phrase(q, edited), edited)
        self.assertEqual(phrase("Who helped the child?", original), original)

    def test_glossary_only_after_failed_comparison(self):
        class Failed(Stub):
            def plain_stream(self, x):
                yield (
                    x,
                    "⟦" + x + "⟧",
                    "IndicTrans2 academic",
                    "comparison repeats the same term",
                )

        src = "What is the difference between a pond and a lake?"
        self.assertEqual(self.translate(src), "ꯋꯥꯍꯪ")
        _, draft, method, warning = next(paper_stream(Failed(), src))
        self.assertEqual(method, "exam glossary")
        self.assertIn("ꯄꯨꯈ꯭ꯔꯤ ꯑꯃꯁꯨꯡ ꯄꯥꯠ", draft)
        self.assertTrue(warning)
        for other in (
            "a valley and a plain",
            "iron and an alloy",
            "a pond and a lake in winter",
        ):
            src = "What is the difference between " + other + "?"
            self.assertIn("⟦", next(paper_stream(Failed(), src))[1])
