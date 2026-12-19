"""Unit tests covering audited bug fixes, GPU device support, DPO key handling, and WiSE-FT."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from mayek_desktop import DesktopEngine, MemoryStore


class AuditAndGpuTests(unittest.TestCase):
    def test_memory_store_count_and_all_items_not_capped_at_200(self):
        with tempfile.TemporaryDirectory() as td:
            ms = MemoryStore(Path(td) / "mem.sqlite")
            try:
                for i in range(260):
                    ms.save(f"Sentence number {i}", f"ꯋꯥꯍꯩ {i}꯫")
                self.assertEqual(ms.count(), 260)
                self.assertEqual(len(ms.all_items()), 260)
                self.assertEqual(len(ms.list_items(limit=500)), 260)
            finally:
                ms.close()

    def test_desktop_status_reports_exact_memory_count_over_200(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            eng = DesktopEngine(
                reader_dir=root,
                graph_db=None,
                context_dir=None,
                memory_db=root / "mem.sqlite",
                reader_instance=object(),
            )
            try:
                for i in range(225):
                    eng.memory.save(f"Item {i}", f"ꯄꯣꯠ {i}꯫")
                st = eng.status()
                self.assertEqual(st["memory_count"], 225)
                self.assertIn("gpu_available", st)
                self.assertEqual(eng.train_status()["memory_total"], 225)
            finally:
                eng.close()

    def test_dpo_preference_row_uses_mni_key_not_missing_chosen(self):
        from mayekgraph.learning import export_reviews, stage_error
        from mayekgraph.store import Graph

        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "g.sqlite"
            with Graph(db, create=True) as g:
                node_id = stage_error(
                    g,
                    en="I will not go.",
                    incorrect="ꯑꯩ ꯆꯠꯀꯅꯤ꯫",
                    corrected="ꯑꯩ ꯆꯠꯂꯣꯏ꯫",
                    category="NEGATION_ERROR",
                    explanation="Negation lost",
                    model="test-model",
                    severity="high",
                )
                g.review(node_id, "tester", "manual", True)
                rows = list(export_reviews(g, blocked=set()))
                prefs = [r for r in rows if r.get("kind") == "preference"]
                self.assertEqual(len(prefs), 1)
                self.assertIn("mni", prefs[0])
                self.assertEqual(prefs[0].get("chosen", prefs[0]["mni"]), "ꯑꯩ ꯆꯠꯂꯣꯏ꯫")
                self.assertEqual(prefs[0]["rejected"], "ꯑꯩ ꯆꯠꯀꯅꯤ꯫")

    def test_translator_predict_and_train_device_awareness(self):
        try:
            import torch
        except ImportError:
            self.skipTest("PyTorch not installed")
        from evaluate import predict
        from train import Translator, Vocabulary, resolve_device

        dev = resolve_device("auto")
        pieces = ["<pad>", "<bos>", "<eos>", "<unk>", "▣", "▁hello", "▁world", "▁ꯈꯨꯔꯨꯝꯖꯔꯤ"]
        src = Vocabulary(pieces)
        model = Translator(32, 1, 1, len(pieces), len(pieces)).to(dev).eval()
        # Must not crash on device mismatch when model is on CUDA or CPU
        out = predict(model, src, pieces, "hello world", guard=True)
        self.assertIsInstance(out, str)


if __name__ == "__main__":
    unittest.main()
