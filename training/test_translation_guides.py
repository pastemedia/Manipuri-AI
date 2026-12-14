import tempfile
import unittest
from pathlib import Path
from translation_guides import Graph, stage, review, verify


class GuideTests(unittest.TestCase):
    def test_signals(self):
        self.assertFalse(review("Where are you going?", "ꯅꯪ ꯀꯗꯥꯏꯗꯥ ꯆꯠꯂꯤꯒꯦ?"))
        self.assertFalse(review("Who is he?", "ꯃꯍꯥꯛ ꯀꯅꯥꯅꯣ?"))
        self.assertIn("know a person", review("Do you know him?", "ꯅꯪ ꯃꯥꯕꯨ ꯈꯪꯕ꯭ꯔꯥ?"))
        self.assertFalse(review("Do you know him?", "ꯅꯪ ꯃꯥꯕꯨ ꯁꯛꯈꯪꯕ꯭ꯔꯥ?"))
        self.assertFalse(review("I know the answer.", "ꯑꯩ ꯄꯥꯎꯈꯨꯝ ꯑꯗꯨ ꯈꯪꯏ꯫"))
        self.assertIn(
            "know a skill", review("She knows how to cook.", "ꯃꯥ ꯆꯥꯛ ꯊꯣꯡꯕꯥ ꯈꯪꯏ꯫")
        )
        self.assertIn("check Mayek joining mark", verify("I", "꯭ꯑꯩ"))

    def test_staging(self):
        with tempfile.TemporaryDirectory() as tmp, Graph(
            Path(tmp) / "db", create=True
        ) as graph:
            path = Path(tmp) / "test.md"
            path.write_text("""## Meaning
**English:** *She knows how to cook.*
- **Avoid:** ꯃꯥ ꯆꯥꯛ ꯊꯣꯡꯕꯥ ꯈꯪꯏ꯫
- **Natural:** **ꯃꯥ ꯆꯥꯛ ꯊꯣꯡꯕꯥ ꯍꯩ꯫** (*Ma chak thongba hei.*)
**Why It Fails:** Skill.
**English:** *Missing target.*
""")
            self.assertEqual(stage(graph, path)[:3], (1, 1, 1))
            self.assertEqual(stage(graph, path)[3], 0)
            self.assertFalse(graph.lookup("She knows how to cook.", "error"))
