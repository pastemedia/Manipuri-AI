import unittest

from mayekscript import convert


class MayekScriptTest(unittest.TestCase):
    def test_common(self):
        for source, target in [
            ("অহিংগী মমি", "ꯑꯍꯤꯡꯒꯤ ꯃꯃꯤ"),
            ("ঐ অমসুং নং", "ꯑꯩ ꯑꯃꯁꯨꯡ ꯅꯪ"),
            ("ইম্ফাল তোম্বা মহাক্কী", "ꯏꯝꯐꯥꯜ ꯇꯣꯝꯕꯥ ꯃꯍꯥꯛꯀꯤ"),
            ("খুৎ লৈবা ময়েক", "ꯈꯨꯠ ꯂꯩꯕꯥ ꯃꯌꯦꯛ"),
            ("কন্নবা লাকখি", "ꯀꯟꯅꯕꯥ ꯂꯥꯛꯈꯤ"),
            ("A5 ১২।\nꯀ?", "A5 ꯱꯲꯫\nꯀ?"),
        ]:
            self.assertEqual(convert(source)[0], target)

    def test_review(self):
        self.assertIn("unresolved", convert("খাঁচা")[1])
        self.assertEqual(convert("নং", {"নং": "ꯅꯡ"}), ("ꯅꯡ", []))
        self.assertEqual(convert("ময়েক"), convert("ময়েক"))
        with self.assertRaises(ValueError):
            convert("নং", {"নং": "wrong"})
