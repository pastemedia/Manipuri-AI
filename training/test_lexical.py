import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from grammar_replay import BPCC_HUMAN
from lexical import desk_terms, parse_terms, select_terms


def pair(en, target, **overrides):
    row = dict(source=next(iter(BPCC_HUMAN)), review="human", reuse_allowed=True,
               license="CC-BY-4.0", review_evidence="fixture", en=en, mni=target)
    return dict(row, **overrides)


class LocalLexiconTest(unittest.TestCase):
    def test_only_full_words_in_same_human_pair(self):
        terms = [(121, "water", "ꯏꯁꯤꯡ")]
        rows = [pair("Waterfall", "ꯏꯁꯤꯡ"),
                pair("water, please", "ꯏꯁꯤꯡꯗ"), pair("water, please", "ꯆꯥ"),
                pair("tea, please", "ꯏꯁꯤꯡ"), pair("water, please", "ꯏꯁꯤꯡ", review="machine"),
                pair("water, please", "ꯏꯁꯤꯡ", feedback_id="local"),
                pair("water, please", "ꯏꯁꯤꯡ", source="unknown"),
                pair("water, please", "ꯏꯁꯤꯡ", reuse_allowed=False)]
        self.assertEqual(select_terms(terms, rows, set()), ([], {"no_exact_support": 1}))
        rows.append(pair("Water, please.", "ꯏꯁꯤꯡ꯫"))
        chosen, skipped = select_terms(terms, rows, set())
        self.assertEqual(skipped, {})
        self.assertEqual(len(chosen), 1)
        self.assertEqual(chosen[0]["support_count"], 1)
        self.assertEqual(chosen[0]["train_index"], len(rows)-1)

    def test_exclude_ambiguous_existing_and_reserved(self):
        rows = [pair("a book", "ꯂꯥꯏꯔꯤꯛ"), pair("tea!", "ꯆꯥ")]
        book = (886, "book", "ꯂꯥꯏꯔꯤꯛ")
        terms = [book, (342, "tea", "ꯆꯥ"), (163, "where", "ꯀꯗꯥꯏꯗ"),
                 (163, "where", "ꯀꯗꯥꯏꯗꯒꯤ")]
        self.assertEqual(select_terms(terms, rows, {"book"}),
                         ([], {"held_out": 1, "existing_prompt": 1, "ambiguous": 2}))
        chosen, counts = select_terms([book, book], rows, set())
        self.assertEqual(counts, {"duplicate": 1})
        self.assertEqual(chosen[0]["support_count"], 1)

    def test_desk_index_is_optional_and_belongs_to_one_model(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            header = {"local_only": True, "lexicon": {"terms": 1}}
            evidence = folder/"term-evidence.jsonl"
            evidence.write_text(json.dumps(dict(en="book", mni="ꯂꯥꯏꯔꯤꯛ", page=886)))
            self.assertFalse(desk_terms(folder, header, "selected"))
            selection = dict(model="selected",
                             term_evidence=hashlib.sha256(evidence.read_bytes()).hexdigest())
            (folder/"use-in-desk.json").write_text(json.dumps(selection))
            self.assertEqual(desk_terms(folder, header, "selected"), {"book": ("ꯂꯥꯏꯔꯤꯛ", 886)})
            self.assertFalse(desk_terms(folder, header, "other"))
            self.assertFalse(desk_terms(folder, {}, "selected"))
            evidence.write_text("{}")
            self.assertFalse(desk_terms(folder, header, "selected"))

    def test_origin_is_not_location(self):
        rows = [pair("Where is he from?", "ꯃꯍꯥꯛ ꯀꯗꯥꯏꯗꯒꯤꯅꯣ?")]
        terms = [(163, "from where", "ꯀꯗꯥꯏꯗꯒꯤ"), (163, "where", "ꯀꯗꯥꯏꯗ")]
        self.assertEqual([r["en"] for r in select_terms(terms, rows, set())[0]], ["from where"])

    def test_script_and_metadata(self):
        self.assertEqual(parse_terms("163\twhere\tꯀꯗꯥꯏꯗ\n".encode()), [(163, "where", "ꯀꯗꯥꯏꯗ")])
        for row in ["1\twhere\tꯀ", "1153\twhat\tꯀ", "163\twhere\tকোথায়", "163\twhere\tꯀabc",
                    "163\twhere\tꯀ꯫", "163\t\tꯀ", "163\twhere\tꯀ\textra", "163\twhere\tꯥ"]:
            with self.assertRaises(ValueError):
                parse_terms(row.encode())
