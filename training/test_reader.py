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

    def test_named_dates_and_swapped_numbers(self):
        from reader import document_review

        for original, target, valid in [
            ("On 23rd November 2020.", "ꯏꯪ 2020ꯒꯤ ꯅꯕꯦꯝꯕꯔꯒꯤ ꯇꯥꯡ 23ꯗ", True),
            ("March 22, 1997.", "ꯏꯪ 1997ꯀꯤ ꯃꯥꯔꯆ 22ꯗ", True),
            ("May 22, 1997.", "ꯏꯪ 1997ꯀꯤ ꯃꯥꯔꯆ 22ꯗ", False),
            ("March 32, 1997.", "ꯏꯪ 1997ꯀꯤ ꯃꯥꯔꯆ 32ꯗ", False),
            ("I paid 22 on March 1, 1997.", "ꯏꯪ 1997ꯀꯤ ꯃꯥꯔꯆ 1ꯗ 22", False),
            ("12 books and 3 pens.", "ꯂꯥꯏꯔꯤꯛ 3 ꯑꯃꯁꯨꯡ ꯄꯦꯟ 12", False),
        ]:
            self.assertEqual(
                document_review(original, target, review(original, target)),
                "verify year-first date" if valid else "numbers changed",
            )

    def test_walking_omission(self):
        from reader import document_review

        self.assertEqual(
            document_review("They walked home.", "ꯃꯈꯣꯏ ꯌꯨꯝꯗ ꯆꯠꯈꯤ꯫", ""), "verify walking"
        )
        self.assertFalse(
            document_review("They walked home.", "ꯃꯈꯣꯏ ꯈꯣꯡꯅ ꯌꯨꯝꯗ ꯍꯜꯂꯛꯈꯤ꯫", "")
        )

    def test_prohibition_and_obligation(self):
        from reader import BLOCKED, document_review

        pos = "ꯄꯥꯎꯆꯦꯁꯤꯡ ꯄꯨꯊꯣꯛꯀꯗꯕꯅꯤ꯫"
        neg = "ꯄꯥꯎꯆꯦꯁꯤꯡ ꯄꯨꯊꯣꯛꯄ ꯌꯥꯗꯦ꯫"
        for source, valid, invalid in [
            ("They must take the newspapers out.", pos, neg),
            ("They must not take the newspapers out.", neg, pos),
            ("They mustn’t take the newspapers out.", neg, pos),
        ]:
            self.assertNotIn(
                document_review(source, valid, review(source, valid)), BLOCKED
            )
            self.assertIn(
                document_review(source, invalid, review(source, invalid)), BLOCKED
            )
            self.doc.direct = lambda en, answer=invalid: (answer, "test")
            self.assertEqual(next(self.doc.stream(source))[1], "⟦" + source + "⟧")

    def test_family_relationship(self):
        from reader import document_review

        self.assertEqual(
            document_review("Our grandmother", "ꯑꯩꯈꯣꯏꯒꯤ ꯃꯄꯨꯕꯣꯛ", ""),
            "verify family relationship",
        )
        self.assertFalse(document_review("Our grandfather", "ꯑꯩꯈꯣꯏꯒꯤ ꯃꯄꯨꯕꯣꯛ", ""))
        self.assertFalse(document_review("My elder sister", "ꯑꯩꯒꯤ ꯏꯆꯦ", ""))

    def test_reader_delta(self):
        from reader_update import apply_update, make_update

        base = b"\x00\x01\xff\x10\x20\x0b"
        for dest in [b"\x00\x01\x01\x10\x20\x0b", b"\xff\x01\xff\x10\x20\x01"]:
            patch = make_update(base, dest)
            self.assertEqual(apply_update(base, patch), dest)
            with self.assertRaises(ValueError):
                apply_update(dest, patch)
            with self.assertRaises(ValueError):
                apply_update(base, patch[:-1])

    def test_reader_choice_in_sentence_order(self):
        from reader import Reader

        r = Reader.__new__(Reader)
        r.has_update = True
        r.updated = object()
        src = [
            "We walked home.",
            "The sky is blue.",
            "I sold 10 books.",
            "We took the bus.",
        ]
        initial = [
            ("ꯑꯩꯈꯣꯏ ꯌꯨꯝꯗ ꯆꯠꯈꯤ꯫", ""),
            ("ꯑꯇꯨꯟꯕ ꯑꯅꯤꯝꯕꯅꯤ꯫", ""),
            ("ꯑꯩꯅ ꯂꯥꯏꯔꯤꯛ 10 ꯌꯣꯟꯈꯤ꯫", ""),
            ("ꯑꯩꯈꯣꯏ ꯕꯁꯇ ꯇꯣꯡꯈꯤ꯫", ""),
        ]
        improved = ("ꯑꯩꯈꯣꯏ ꯈꯣꯡꯅ ꯌꯨꯝꯗ ꯆꯠꯈꯤ꯫", "")

        def decode(batch, engine):
            self.assertEqual(batch, src[:1] + src[2:])
            return [
                improved,
                ("ꯑꯩꯅ ꯂꯥꯏꯔꯤꯛ 11 ꯌꯣꯟꯈꯤ꯫", "numbers changed"),
                ("", "length limit"),
            ]

        r.decode = decode
        self.assertEqual(r.refine(src, initial), [improved, *initial[1:]])
        self.assertEqual(r.adapted, {src[0]})
        self.assertEqual(r.refine(src[1:2], initial[1:2]), initial[1:2])
        self.assertFalse(r.adapted)

    def test_manner_and_address(self):
        from reader import document_review

        for source, target, issue in [
            ("We had tea.", "ꯑꯩꯈꯣꯏ ꯆꯥ ꯆꯥꯈꯤ꯫", "verify drinking"),
            ("I read it aloud.", "ꯑꯩꯅ ꯄꯥꯈꯤ꯫", "verify reading aloud"),
            ("We got off the bus.", "ꯑꯩꯈꯣꯏ ꯕꯁꯇꯒꯤ ꯇꯥꯈꯤ꯫", "verify getting off the bus"),
            ("Please bring your bag.", "ꯅꯍꯥꯛꯀꯤ ꯈꯥꯎ ꯄꯨꯔꯛꯄꯤꯌꯨ꯫", "verify level of formality"),
        ]:
            self.assertEqual(document_review(source, target, ""), issue)
            self.assertEqual(
                document_review(source, target, "numbers changed"), "numbers changed"
            )

    def test_joiner_before_final_letter(self):
        from reader import finish_script

        for s in ["ꯄꯣꯁ ꯭ ꯠ", "ꯄꯣꯁ꯭ ꯠ", "ꯄꯣꯁ꯭ꯠ"]:
            self.assertEqual(finish_script(s), "ꯄꯣꯁ꯭ꯠ")
        self.assertEqual(finish_script("ꯄꯣꯁ ꯠ"), "ꯄꯣꯁ ꯠ")
        self.doc.direct = lambda en: ("ꯄꯣꯁ ꯭ ꯠ", "personal")
        self.assertEqual(next(self.doc.stream("Post."))[1], "ꯄꯣꯁ ꯭ ꯠ")
