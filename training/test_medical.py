import unittest

from clinical import stream
from feedback import eligible
from medical_data import body, documents, drills, lessons
from personal import prompt_hash
from reader import BLOCKED, review
from registers import inspect


class Stub:
    def direct(self, s):
        if s == "I feel dizzy.":
            return "ꯑꯩꯒꯤ ꯀꯣꯛ ꯉꯥꯎꯔꯤ꯫", "personal"
        if s == "My left hand hurts.":
            return "ꯑꯩꯒꯤ ꯌꯦꯠꯂꯣꯝꯒꯤ ꯈꯨꯠ ꯅꯥꯔꯤ꯫", "personal"

    def plain_stream(self, text):
        for i, x in enumerate(text.split("\n")):
            if i:
                yield "\n", "\n", "copy", ""
            yield x, "ꯋꯥꯍꯩ", "IndicTrans2 medical", ""


def check(x, y):
    return inspect(x, y, review(x, y), "medical")


class MedicalTests(unittest.TestCase):
    def translate(self, text):
        parts = list(stream(Stub(), text))
        self.assertEqual("".join(s for s, *_ in parts), text)
        return "".join(t for s, t, m, w in parts)

    def test_texts(self):
        pool = [
            *lessons(),
            *lessons("education"),
            *lessons("handover"),
            *lessons("mobility"),
            *drills(),
            *body("cases"),
            *body("fresh"),
            *body("check"),
        ]
        self.assertEqual(len(pool), 237)
        self.assertEqual(len({prompt_hash(x) for x, y in pool}), len(pool))
        for x, y in pool:
            self.assertEqual(eligible(x, y), "correction", x)
            self.assertNotIn(check(x, y), BLOCKED, x)
        for split in ("cases", "fresh", "check"):
            for doc in documents(split):
                for p, x, y, lang in doc:
                    self.assertEqual(self.translate(p + x), p + "ꯋꯥꯍꯩ" if lang else y, x)

    def test_layout(self):
        text = "  1. Rest.  \r\n\t\r\n  (a) Repeat.\n" * 90
        self.assertEqual(
            self.translate(text), text.replace("Rest.", "ꯋꯥꯍꯩ").replace("Repeat.", "ꯋꯥꯍꯩ")
        )
        self.assertEqual(
            self.translate("  Weight :  68.5 kg\r\n"), "  ꯑꯔꯨꯝꯕ :  68.5 kg\r\n"
        )
        self.assertEqual(self.translate("Blood group: O-"), "ꯕ꯭ꯂꯗ ꯒ꯭ꯔꯨꯞ: O-")

    def test_dose(self):
        for rate, word in [("once", "ꯑꯃꯨꯛꯇ"), ("twice", "ꯑꯅꯤꯔꯛ")]:
            _s, t, m, w = next(
                stream(Stub(), f"Take 0.25 mL by mouth {rate} daily for 3 days.")
            )
            self.assertEqual(m, "dose pattern")
            for literal in ["0.25 mL", word, "3", "ꯆꯤꯟꯗꯒꯤ"]:
                self.assertIn(literal, t)
            self.assertIn("verify", w)

    def test_sensitive_values(self):
        for x in [
            "Give 5 mg/kg every 6 hours.",
            "Take 1/2 tablet now.",
            "At 10:30, record the pulse.",
            "It was 5.4 mmol/L.",
            "Keep at 2–8 °C.",
            "Use 2 drops PRN.",
            "Take 5 mL only if needed.",
            "Take amoxicillin today.",
            "Do not take amoxicillin.",
            "I am allergic to penicillin.",
            "Do not take 2 mg.",
            "BP 110/72 mmHg",
            "Use 5 µg.",
        ]:
            s, t, m, w = next(stream(Stub(), x))
            self.assertEqual((s, t, m), (x, x, "protected text"))
            self.assertTrue(w)
        for field, val in [
            ("Dose", "1.25 mg"),
            ("Allergies", "Penicillin"),
            ("Medicine", "A-XY 25 mg"),
        ]:
            s, t, m, w = next(stream(Stub(), field + ": " + val))
            self.assertTrue(t.endswith(": " + val))
            self.assertIn("verify", w)

    def test_personal(self):
        self.assertEqual(self.translate("1. I feel dizzy."), "1. ꯑꯩꯒꯤ ꯀꯣꯛ ꯉꯥꯎꯔꯤ꯫")
        self.assertEqual(self.translate("My left hand hurts."), "⟦My left hand hurts.⟧")

    def test_review_flags(self):
        for x, y in [*lessons("handover"), *body("fresh")]:
            if "stop taking" in x:
                self.assertEqual(check(x, y), "verify medicine instructions")
        self.assertEqual(
            check("My knee hurts.", "ꯑꯩꯒꯤ ꯈꯨꯛ ꯅꯥꯔꯤ꯫"), "verify anatomical term"
        )

    def test_language_preferences(self):
        self.assertEqual(
            check("My father does not have a headache.", "ꯑꯩꯒꯤ ꯏꯄꯥꯒꯤ ꯀꯣꯛ ꯆꯤꯛꯗꯦ꯫"),
            "check negative ending",
        )
        self.assertEqual(
            check("My father does not have a headache.", "ꯑꯩꯒꯤ ꯏꯄꯥꯒꯤ ꯀꯣꯛ ꯆꯤꯛꯇꯦ꯫"), ""
        )
        present = dict(lessons())["The test result is positive."]
        self.assertEqual(
            check("The results were positive.", present), "verify timing of test result"
        )
        self.assertEqual(check("The test result is positive.", present), "")

    def test_mismatches(self):
        pairs = dict([*lessons(), *lessons("education"), *drills()])
        for a, b in [
            ("I do not have a fever.", "Do you have a fever?"),
            ("The test result is positive.", "The test result is negative."),
            ("My right eye hurts.", "My left eye hurts."),
            ("The patient can speak.", "The patient cannot speak."),
            ("I feel dizzy.", "I have a severe headache."),
            ("I agree to the treatment.", "I do not agree to the treatment."),
            ("Take this medicine before meals.", "Take this medicine after meals."),
            ("Take 1 tablet once a day.", "Take 1 tablet twice a day."),
            ("Your blood pressure is high.", "Your blood pressure is low."),
            ("The bleeding has stopped.", "The bleeding has not stopped."),
        ]:
            self.assertIn(check(a, pairs[b]), BLOCKED, a)
        for x, y in [
            ("Take 2 tablets.", "ꯒꯨꯂꯤ 1 ꯆꯥꯕꯤꯌꯨ꯫"),
            ("Take 2 tablets.", "ꯍꯤꯗꯥꯛ 2 ꯆꯥꯕꯤꯌꯨ꯫"),
            ("The patient was discharged today.", "ꯉꯁꯤ ꯑꯅꯥꯕ ꯑꯗꯨꯕꯨ ꯍꯣꯁꯄꯤꯇꯥꯜꯗ ꯍꯥꯞꯈꯤ꯫"),
            ("The patient was admitted to hospital.", "ꯑꯅꯥꯕ ꯑꯗꯨꯕꯨ ꯊꯥꯗꯣꯛꯈꯤ꯫"),
            ("I vomited.", "ꯑꯩ ꯑꯣꯅꯤꯡꯕ ꯐꯥꯎꯔꯤ꯫"),
            ("I have chest pain.", "ꯑꯩꯒꯤ ꯄꯨꯛ ꯅꯥꯔꯤ꯫"),
            ("Bring the reports.", "ꯔꯤꯄꯣꯔꯠꯁꯤꯡ ꯂꯥꯛꯄꯤꯌꯨ꯫"),
            ("I have severe pain.", "ꯑꯩ ꯅꯥꯔꯤ꯫"),
            ("Get help immediately.", "ꯃꯇꯦꯡ ꯂꯧꯕꯤꯌꯨ꯫"),
            ("Do not stop taking the medicine.", "ꯍꯤꯗꯥꯛ ꯆꯥꯒꯅꯨ꯫"),
            ("I have an allergy.", "ꯑꯩ ꯂꯥꯏꯍꯧꯔꯤ꯫"),
        ]:
            self.assertIn(check(x, y), BLOCKED, x)
