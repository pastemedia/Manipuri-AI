import unittest

from mayekscript import convert, detect_script, latin_to_mayek, to_bengali, to_mayek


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

    def test_mayek_to_bengali_and_roundtrip(self):
        for mayek, bengali in [
            ("ꯑꯩ ꯑꯃꯁꯨꯡ ꯅꯪ", "ঐ অমসুং নং"),
            ("ꯏꯝꯐꯥꯜ ꯇꯣꯝꯕꯥ", "ইম্ফাল তোম্বা"),
            ("ꯀꯟꯅꯕꯥ ꯂꯥꯛꯈꯤ", "কন্নবা লাকখি"),
            ("ꯈꯨꯠ ꯂꯩꯕꯥ", "খুৎ লৈবা"),
            ("ꯃꯅꯤꯄꯨꯔ ꯃꯩꯇꯩꯂꯣꯟ", "মণিপুর মৈতৈলোন"),
            ("ꯁꯤꯁ꯭ꯇꯦꯝ ꯱꯲꯫", "সিস্তেম ১২।"),
            ("ꯑꯥ ꯑꯦ ꯑꯩ ꯑꯣ ꯑꯧ", "আ এ ঐ ও ঔ"),
        ]:
            with self.subTest(mayek=mayek):
                got, flags = to_bengali(mayek)
                self.assertEqual(got, bengali)
                self.assertEqual(flags, [])
                # Round-trip back to Meitei Mayek matches original!
                back, _ = to_mayek(got)
                self.assertEqual(back, mayek)

    def test_interchangeable_auto_and_swap(self):
        self.assertEqual(detect_script("ঐ অমসুং নং"), "bengali")
        self.assertEqual(detect_script("ꯑꯩ ꯑꯃꯁꯨꯡ ꯅꯪ"), "mayek")
        self.assertEqual(detect_script("ঐ ꯑꯩ"), "mixed")
        self.assertEqual(detect_script("Hello 123"), "other")
        self.assertEqual(convert("ঐ অমসুং নং", target="auto")[0], "ꯑꯩ ꯑꯃꯁꯨꯡ ꯅꯪ")
        self.assertEqual(convert("ꯑꯩ ꯑꯃꯁꯨꯡ ꯅꯪ", target="auto")[0], "ঐ অমসুং নং")
        self.assertEqual(convert("ঐ = ꯑꯩ", target="swap")[0], "ꯑꯩ = ঐ")
        self.assertEqual(
            to_bengali("ꯅꯪ", {"ꯅꯪ": "নং"}),
            ("নং", []),
        )
        with self.assertRaises(ValueError):
            to_bengali("ꯅꯪ", {"ꯅꯪ": "wrong"})
        with self.assertRaises(ValueError):
            convert("নং", target="latin")

    def test_review(self):
        self.assertIn("unresolved", convert("খাঁচা")[1])
        self.assertEqual(convert("নং", {"নং": "ꯅꯡ"}), ("ꯅꯡ", []))
        self.assertEqual(convert("ময়েক"), convert("ময়েক"))
        with self.assertRaises(ValueError):
            convert("নং", {"নং": "wrong"})

    def test_bengali_vocalic_r_matra(self):
        self.assertEqual(to_mayek("বৃটিশ"), ("ꯕ꯭ꯔꯤꯇꯤꯁ", []))
        self.assertEqual(to_mayek("পৃথিবী"), ("ꯄ꯭ꯔꯤꯊꯤꯕꯤ", []))
        self.assertEqual(to_mayek("কৃষ্টি"), ("ꯀ꯭ꯔꯤꯁ꯭ꯇꯤ", []))

    def test_latin_to_mayek_vectors(self):
        for src, expected in [
            ("meiteilon", "ꯃꯩꯇꯩꯂꯣꯟ"),
            ("meitei mayek", "ꯃꯩꯇꯩ ꯃꯌꯦꯛ"),
            ("imphaal", "ꯏꯝꯐꯥꯜ"),
            ("kangleipaak", "ꯀꯪꯂꯩꯄꯥꯛ"),
            ("eikhoigi", "ꯑꯩꯈꯣꯏꯒꯤ"),
            ("khwaidagi", "ꯈ꯭ꯋꯥꯏꯗꯒꯤ"),
            ("khurumjari", "ꯈꯨꯔꯨꯝꯖꯔꯤ"),
            ("paatra", "ꯄꯥꯇ꯭ꯔ"),
            ("baakya", "ꯕꯥꯀ꯭ꯌ"),
            ("chakkouba", "ꯆꯛꯀꯧꯕ"),
            ("chaakkouba", "ꯆꯥꯛꯀꯧꯕ"),
            ("3.14", "꯳.꯱꯴"),
            ("meiteilon.org", "ꯃꯩꯇꯩꯂꯣꯟ.ꯑꯣꯔꯒ"),
            ("wait...", "ꯋꯥꯏꯠ..."),
            ("eikhoigi. nanggi.", "ꯑꯩꯈꯣꯏꯒꯤ꯫ ꯅꯪꯒꯤ꯫"),
        ]:
            with self.subTest(src=src):
                self.assertEqual(latin_to_mayek(src), expected)
        self.assertEqual(latin_to_mayek("manipur 1992.", convert_digits=False), "ꯃꯅꯤꯄꯨꯔ 1992꯫")
        self.assertEqual(latin_to_mayek("eikhoigi.", convert_period=False), "ꯑꯩꯈꯣꯏꯒꯤ.")
        self.assertEqual(convert("khurumjari.", target="from-latin"), ("ꯈꯨꯔꯨꯝꯖꯔꯤ꯫", []))
        self.assertEqual(convert("khurumjari.", target="auto"), ("ꯈꯨꯔꯨꯝꯖꯔꯤ꯫", []))
