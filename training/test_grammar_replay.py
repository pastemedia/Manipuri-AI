import random
import unittest

from grammar_replay import BPCC_HUMAN, contrast_cue, contrast_indices, grammar_cue, replay_indices


class GrammarTest(unittest.TestCase):
    def test_priority_and_boundaries(self):
        for en, cue in [
            ("Would you bring it?", "request"),
            ("Please don’t stop.", "negation"),
            ("If it rains, wait.", "condition"),
            ("What are you doing?", "question"),
            ("I left because you called.", "clause"),
            ("We must go.", "modal"),
            ("The notebook is white.", None),
        ]:
            self.assertEqual(grammar_cue(en), cue)

    def test_disjoint_capped_reproducible_replay(self):
        rows = [(i, "Where is it?") for i in range(50)]
        rows += [(60, "Please wait."), (77, "It never rains."), (90, "Keep quiet.")]
        a = replay_indices(rows, random.Random(123), cap=4)
        b = replay_indices(rows, random.Random(123), cap=4)
        self.assertEqual(a, b)
        selected = [i for indices in a.values() for i in indices]
        self.assertEqual(len(selected), len(set(selected)))
        self.assertEqual(len(a['question']), 4)
        self.assertEqual(a['request'], [60])
        self.assertEqual(a['negation'], [77])
        self.assertNotIn(90, selected)
        self.assertFalse(any(replay_indices([], random.Random(0)).values()))

    def test_contrast_cues_require_both_languages(self):
        # Fragments for the sampler only. These are not training targets.
        cases = [
            ("Where is she?", "ꯀꯗꯥꯏꯗ ꯂꯩ", "where_place"),
            ("Where is she from?", "ꯀꯗꯥꯏꯗꯒꯤꯅꯣ", "where_from"),
            ("Where is she going?", "ꯀꯗꯥꯏꯗ ꯆꯠ", "where_go"),
            ("Where is she from?", "ꯀꯗꯥꯏꯗ ꯂꯩ", None),
            ("Where is she?", "ꯀꯗꯥꯏꯗꯒꯤ ꯂꯩ", None),
            ("Where is she?", "ꯀꯔꯤ", None),
            ("What happened?", "ꯀꯔꯤ", "what"),
            ("You", "ꯅꯈꯣꯏ", "you_plural"),
            ("Your", "ꯑꯗꯣꯝꯒꯤ", "you_respectful"),
            ("You", "ꯅꯍꯥꯛ", "you_singular"),
            ("Your", "ꯅꯪꯒꯤ", "you_singular"),
            ("You", "ꯅꯪ ꯑꯗꯣꯝ", None),
            ("Young", "ꯅꯪ", None),
            ("We went home.", "ꯌꯨꯝꯗ ꯆꯠ", "home"),
            ("We went there.", "ꯆꯠ", "movement"),
        ]
        for en, target, cue in cases:
            with self.subTest(en=en, target=target):
                self.assertEqual(contrast_cue(en, target), cue)

    def test_contrast_replay_preserves_indices_and_skips_unverified_rows(self):
        row = dict(en="Where is it?", mni="ꯀꯗꯥꯏꯗ ꯂꯩ", source=next(iter(BPCC_HUMAN)),
                   review="human", reuse_allowed=True, license="CC-BY-4.0",
                   review_evidence="test fixture")
        invalid = [dict(row, **change) for change in (
            {"source": "other"}, {"license": ""}, {"review": "machine"},
            {"review_evidence": ""}, {"reuse_allowed": False}, {"feedback_id": "private"})]
        rows = list(enumerate(invalid)) + [(i, row) for i in range(40, 60)]
        valid = contrast_indices(rows, random.Random(3))
        self.assertEqual(sorted(valid["where_place"]), list(range(40, 60)))
        sampled = contrast_indices(rows, random.Random(3), cap=4)
        self.assertEqual(sampled, contrast_indices(rows, random.Random(3), cap=4))
        self.assertEqual(len(set(sampled["where_place"])), 4)
