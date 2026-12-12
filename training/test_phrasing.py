import unittest

from phrasing import display_target, grammar_draft, memory_index, phrase_key, warning


class PhrasingTest(unittest.TestCase):
    def test_where_questions_keep_their_intent(self):
        location = "ꯅꯪ ꯀꯗꯥꯏꯗ ꯂꯩꯔꯤꯕꯅꯣ?"
        for text in ("where are you", "Where are you?", " WHERE   ARE YOU  ?? ", "where r u?"):
            self.assertEqual(grammar_draft(phrase_key(text)), location)
        cases = {
            "Where are you going?": "ꯆꯠꯂꯤꯕꯅꯣ?",
            "Where are you from?": "ꯀꯗꯥꯏꯗꯒꯤꯅꯣ?",
            "Where do you live?": "ꯌꯨꯝ ꯀꯗꯥꯏꯗꯅꯣ?",
            "Where are you now?": "ꯍꯧꯖꯤꯛ",
            "Where's my book?": "ꯑꯩꯒꯤ ꯂꯥꯏꯔꯤꯛ",
            "Where is she?": "ꯃꯍꯥꯛ",
            "Where are we?": "ꯑꯩꯈꯣꯏ",
        }
        for en, expected in cases.items():
            key = phrase_key(en)
            draft = grammar_draft(key)
            self.assertIn(expected, draft)
            self.assertNotEqual(draft, location)
            self.assertIsNone(warning(key, draft))

    def test_explicit_plural_and_origin(self):
        for text, expected in {
            "Where are you all?": "ꯅꯈꯣꯏ ꯀꯗꯥꯏꯗ ꯂꯩꯔꯤꯕꯅꯣ?",
            "Where are you all from?": "ꯅꯈꯣꯏ ꯀꯗꯥꯏꯗꯒꯤꯅꯣ?",
            "Where are you all going now?": "ꯅꯈꯣꯏ ꯍꯧꯖꯤꯛ ꯀꯗꯥꯏꯗ ꯆꯠꯂꯤꯕꯅꯣ?",
            "Where do you all live?": "ꯅꯈꯣꯏꯒꯤ ꯌꯨꯝ ꯀꯗꯥꯏꯗꯅꯣ?",
            "I’m from Imphal.": "ꯑꯩ ꯏꯝꯐꯥꯜꯗꯒꯤꯅꯤ꯫",
            "I'm in Imphal.": "ꯑꯩ ꯏꯝꯐꯥꯜꯗ ꯂꯩꯔꯤ꯫",
            "You all are from Manipur.": "ꯅꯈꯣꯏ ꯃꯅꯤꯄꯨꯔꯗꯒꯤꯅꯤ꯫",
            "She is from India.": "ꯃꯍꯥꯛ ꯏꯟꯗꯤꯌꯥꯗꯒꯤꯅꯤ꯫",
        }.items():
            self.assertEqual(grammar_draft(phrase_key(text)), expected, text)
        for text in ("I am from the office.", "They are from Imphal, too.",
                     "We were from India.", "Where are you all day?",
                     "Where are you all coming from?", "Where does you all live?"):
            self.assertIsNone(grammar_draft(phrase_key(text)), text)

    def test_do_not_drop_extra_meaning(self):
        for text in ("Where are you going tomorrow?", "Where were you?",
                     "Where are you working?", "Where are you and your friends?",
                     "Where are you going at 6?", "Where are you not allowed to go?",
                     "Where are you? Call me.", "Where are my keys?", "I like music and books."):
            self.assertIsNone(grammar_draft(phrase_key(text)), text)
        self.assertNotEqual(phrase_key("I am here?"), phrase_key("I am here."))
        self.assertNotEqual(phrase_key("I owe 2.5."), phrase_key("I owe 25."))
        self.assertTrue(grammar_draft(phrase_key("I don't like music.")).endswith("ꯄꯥꯝꯗꯦ꯫"))
        self.assertTrue(grammar_draft(phrase_key("I like music.")).endswith("ꯄꯥꯝꯃꯤ꯫"))
        self.assertNotEqual(grammar_draft(phrase_key("I'll go tomorrow.")),
                            grammar_draft(phrase_key("I won’t go tomorrow.")))

    def test_memory_preserves_distinctions(self):
        memory = memory_index({"how are you": "ꯀꯝꯗꯧꯔꯤꯒꯦ", "i will go": "ꯀ", "i'll go": "ꯁ"})
        text = "How are you?"
        self.assertEqual(display_target(text, memory[phrase_key(text)]), "ꯀꯝꯗꯧꯔꯤꯒꯦ?")
        self.assertIsNone(memory[phrase_key("I'll go.")])
        self.assertEqual(phrase_key("I don’t like it."), phrase_key("I do not like it"))
        self.assertNotEqual(phrase_key("I don’t like it."), phrase_key("I like it."))

    def test_catch_invented_topics(self):
        for draft in ("ꯄꯦꯃꯦꯟꯠ ꯑꯦꯀꯥꯎꯟꯠ", "ꯀꯔꯤ ꯂꯩ", "ꯑꯩꯅ ꯐꯪꯒꯗ꯭ꯔꯥ?",
                      "ꯑꯀꯥꯎꯟ ꯀꯗꯥꯏꯗ ꯂꯩ"):
            self.assertIsNotNone(warning("where are you", draft))
        self.assertIsNone(warning("what is my account balance", "ꯑꯦꯀꯥꯎꯟꯠ"))
        self.assertIsNone(warning("where is the bank", "ꯕꯦꯡꯛ ꯀꯗꯥꯏꯗ ꯂꯩ"))
        self.assertIsNotNone(warning("where are you from", "ꯅꯪ ꯀꯗꯥꯏꯗ ꯂꯩꯔꯤꯕꯅꯣ?"))
        self.assertIsNone(warning("where are you all from", "ꯅꯈꯣꯏ ꯀꯗꯥꯏꯗꯒꯤꯅꯣ?"))
