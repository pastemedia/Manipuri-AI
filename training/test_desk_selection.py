import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from desk import select_base


class BaseSelectionTest(unittest.TestCase):
    def test_dictionary_training_is_selected_separately(self):
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            candidate = work/"round6"
            candidate.mkdir()
            (candidate/"mayek.bin").write_bytes(b"local")
            (candidate/"float.pt").write_bytes(b"trained")
            (candidate/"complete").touch()
            self.assertIsNone(select_base(work, longei=True))
            (candidate/"use-in-desk.json").write_text(json.dumps({
                "model": hashlib.sha256(b"local").hexdigest(),
                "weights": hashlib.sha256(b"trained").hexdigest(),
            }))
            self.assertEqual(select_base(work, longei=True), candidate)
            self.assertEqual(select_base(work), work/"run")
            (candidate/"float.pt").write_bytes(b"changed")
            self.assertIsNone(select_base(work, longei=True))

    def test_trained_candidate_requires_explicit_matching_selection(self):
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            current = work/"round2"
            trial = work/"round3"
            current.mkdir()
            trial.mkdir()
            self.assertEqual(select_base(work), work/"run")
            (current/"complete").touch()
            (trial/"mayek.bin").write_bytes(b"portable")
            (trial/"float.pt").write_bytes(b"weights")
            (trial/"complete").touch()
            self.assertEqual(select_base(work), current)
            marker = trial/"use-in-desk.json"
            marker.write_bytes(b"{")
            self.assertEqual(select_base(work), current)
            marker.write_text(json.dumps({
                "model": hashlib.sha256(b"portable").hexdigest(),
                "weights": hashlib.sha256(b"weights").hexdigest(),
            }))
            self.assertEqual(select_base(work), trial)
            newer = work/"round4"
            newer.mkdir()
            (newer/"complete").touch()
            (newer/"mayek.bin").write_bytes(b"new package")
            (newer/"float.pt").write_bytes(b"new weights")
            self.assertEqual(select_base(work), trial)
            choice = newer/"use-in-desk.json"
            choice.write_bytes(marker.read_bytes())
            self.assertEqual(select_base(work), trial)
            choice.write_text(json.dumps({
                "model": hashlib.sha256(b"new package").hexdigest(),
                "weights": hashlib.sha256(b"new weights").hexdigest(),
            }))
            self.assertEqual(select_base(work), newer)
            choice.unlink()
            self.assertEqual(select_base(work), trial)
            (trial/"complete").unlink()
            self.assertEqual(select_base(work), current)
            (trial/"complete").touch()
            (trial/"float.pt").write_bytes(b"newer weights")
            self.assertEqual(select_base(work), current)
            (trial/"float.pt").write_bytes(b"weights")
            (trial/"mayek.bin").write_bytes(b"other package")
            self.assertEqual(select_base(work), current)
