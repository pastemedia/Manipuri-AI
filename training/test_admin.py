import unittest

from admin_data import documents, drills, rows
from administration import stream
from feedback import eligible
from personal import prompt_hash
from reader import BLOCKED, review
from registers import inspect


class Stub:
    def direct(self, text):
        if text == "My correction.":
            return "ꯑꯩꯒꯤ ꯋꯥꯍꯩ꯫", "personal"
        if text == "Do not apply.":
            return "ꯍꯥꯏꯖꯕ ꯌꯥꯏ꯫", "personal"

    def plain_stream(self, text):
        for i, source in enumerate(text.split("\n")):
            if i:
                yield "\n", "\n", "copy", ""
            yield source, "ꯋꯥꯍꯩ", "IndicTrans2 administrative", ""


def check(x, y):
    return inspect(x, y, review(x, y), "administrative")


class AdministrativeTest(unittest.TestCase):
    def translate(self, text):
        parts = list(stream(Stub(), text))
        self.assertEqual("".join(s for s, *_ in parts), text)
        return "".join(t for s, t, m, w in parts)

    def test_layout(self):
        s = "  (iii) Read.  \r\n\t\r\n2) Submit.\t\n• Read.\n" * 70
        self.assertEqual(
            self.translate(s), s.replace("Read.", "ꯋꯥꯍꯩ").replace("Submit.", "ꯋꯥꯍꯩ")
        )
        self.assertEqual(self.translate("Subject :  Read."), "ꯍꯤꯔꯝ :  ꯋꯥꯍꯩ")
        self.assertEqual(self.translate("No. AC/41-A"), "ꯅꯝꯕꯔ AC/41-A")
        self.assertEqual(
            self.translate("  Ref. No. :   SP/8-7\n"), "  ꯔꯦꯐꯔꯦꯟꯁ ꯅꯝꯕꯔ :   SP/8-7\n"
        )

    def test_contact_and_amount(self):
        for value in [
            "₹1,23,000.00",
            "Rs. 245",
            "a@example.org",
            "10:45",
            "https://example.org/",
            "AB504",
            "FI/2026-C",
            "10/08/2026",
        ]:
            x = "Please check " + value + "."
            s, t, m, w = next(stream(Stub(), x))
            self.assertEqual((s, t, m), (x, x, "protected text"))
            self.assertTrue(w)
        self.assertEqual(self.translate("Sd/- A. Kumar"), "Sd/- A. Kumar")

    def test_corrections(self):
        self.assertEqual(self.translate("4. My correction."), "4. ꯑꯩꯒꯤ ꯋꯥꯍꯩ꯫")
        self.assertEqual(self.translate("Do not apply."), "⟦Do not apply.⟧")

    def test_meaning(self):
        for x, y in [
            ("You must sign.", "ꯈꯨꯠꯌꯦꯛ ꯄꯤꯕ ꯌꯥꯏ꯫"),
            ("You may sign.", "ꯈꯨꯠꯌꯦꯛ ꯄꯤꯒꯗꯕꯅꯤ꯫"),
            ("Do not sign.", "ꯈꯨꯠꯌꯦꯛ ꯄꯤꯌꯨ꯫"),
            ("Reply within 5 working days.", "ꯅꯨꯃꯤꯠ 5ꯒꯤ ꯃꯅꯨꯡꯗ ꯄꯥꯎꯈꯨꯝ ꯄꯤꯌꯨ꯫"),
            ("Reply within 5 days.", "ꯅꯨꯃꯤꯠ 5 ꯍꯦꯜꯂꯒ ꯄꯥꯎꯈꯨꯝ ꯄꯤꯌꯨ꯫"),
            ("Approved on 3 May 2026.", "3 ꯖꯨꯟ 2026ꯇ ꯑꯌꯥꯕ ꯄꯤꯔꯦ꯫"),
            ("The request was rejected.", "ꯑꯌꯥꯕ ꯄꯤꯔꯦ꯫"),
            ("Please arrive at 3 pm.", "ꯑꯌꯨꯛ ꯄꯨꯡ 3 ꯂꯥꯛꯄꯤꯌꯨ꯫"),
        ]:
            self.assertIn(check(x, y), BLOCKED, x)
        self.assertEqual(
            check("It has not yet been approved.", "ꯑꯌꯥꯕ ꯄꯤꯗꯦ꯫"), "verify pending status"
        )
        self.assertFalse(check("File by 5 May 2026.", "5 ꯃꯦ 2026 ꯄꯤꯁꯤꯟꯒꯗꯕꯅꯤ꯫"))

    def test_corpus(self):
        pool = [
            pair for split in ("lessons", "revision", "office") for pair in rows(split)
        ]
        self.assertEqual(len(pool), 100)
        pool.extend(drills())
        pool.extend(rows("letters"))
        for split in ["check", "fresh"]:
            prompts = []
            for doc in documents(split):
                for p, x, y, body in doc:
                    if body:
                        prompts.append((x, y))
                        self.assertEqual(self.translate(p + x), p + "ꯋꯥꯍꯩ")
                    else:
                        self.assertEqual(self.translate(x), y)
            self.assertEqual(len(prompts), 25)
            pool.extend(prompts)
        self.assertEqual(len({prompt_hash(x) for x, y in pool}), len(pool))
        for x, y in pool:
            self.assertEqual(eligible(x, y), "correction", x)
            self.assertFalse(check(x, y), x)
