import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mayekgraph.learning import fingerprint, training_rows
from mayekgraph.store import Graph
from mayeklearn import pairs, stage
from mayekweb import fetch


class LearnTests(unittest.TestCase):
    def test_formats(self):
        pair = ("Are you going?", "ꯆꯠꯂꯤꯕ꯭ꯔꯥ?")
        x, y = pair
        for ext, text in [
            (".csv", f"English,Meitei Mayek\n{x},{y}"),
            (".md", f"|A|{x}|{y}|Chatlibra?|"),
            (".txt", f"{x}\n{y}\nChatlibra?"),
            (".jsonl", '{"en":"' + x + '","mni":"' + y + '","status":"verified"}'),
        ]:
            self.assertEqual(list(pairs(text.encode(), ext)), [pair])

    def test_review_and_holdout(self):
        data = "Go|ꯆꯠꯄꯥ\nGo|ꯆꯠꯄꯥ\nEat?|ꯆꯥꯕꯥ".encode()
        with (
            tempfile.TemporaryDirectory() as tmp,
            Graph(Path(tmp) / "g", create=True) as g,
        ):
            args = (g, "local", "authorised-local", data, ".txt")
            self.assertEqual(stage(*args), {"pending": 1, "duplicate": 1, "flagged": 1})
            self.assertEqual(stage(*args), {"unchanged": 1})
            self.assertFalse(list(training_rows(g, set())))
            for row in list(g.db.execute("SELECT id FROM node")):
                g.review(row[0], "fixture", "unit test", True)
            self.assertEqual([r["en"] for r in training_rows(g, set())], ["Go"])
            self.assertFalse(list(training_rows(g, {fingerprint("Go")})))

    @patch("mayekweb.http.client.HTTPSConnection")
    def test_pinned_download(self, conn):
        url = "https://raw.githubusercontent.com/example/data/main/file.csv"
        checksum = hashlib.sha256(b"test").hexdigest()
        for bad in ("http://localhost/data.txt", url + "?a", url.replace("main", "..")):
            with self.assertRaises(ValueError):
                fetch(bad, checksum)
        conn.assert_not_called()
        response = conn.return_value.getresponse.return_value
        response.status = 302
        with self.assertRaises(ValueError):
            fetch(url, checksum)
        response.status = 200
        response.read.return_value = b"test"
        with self.assertRaises(ValueError):
            fetch(url, "0" * 64)
        self.assertEqual(fetch(url, checksum), b"test")

    def test_mayek_first_books(self):
        book = "## Chapter\nꯆꯠꯄꯥ\n\n**Go**\n\nꯆꯥꯕꯥ\n\nEat\n---\nWait\n# Heading\nꯆꯠꯄꯥ"
        self.assertEqual(
            list(pairs(book.encode(), ".md")), [("Go", "ꯆꯠꯄꯥ"), ("Eat", "ꯆꯥꯕꯥ")]
        )

    @patch("mayeklearn.fetch")
    def test_sync(self, download):
        import json

        from mayeklearn import sync

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            db = path / "db"
            with Graph(db, create=True):
                pass
            (path / "local.md").write_text("Go\n\nꯆꯠꯄꯥ")
            manifest = path / "sources.json"
            download.return_value = "Eat|ꯆꯥꯕꯥ".encode()
            item = {
                "url": "https://raw.githubusercontent.com/example/data/main/file.md",
                "sha256": hashlib.sha256(download.return_value).hexdigest(),
                "licence": "CC0-1.0",
            }
            manifest.write_text(json.dumps([item]))
            for _ in range(2):
                self.assertFalse(sync(db, path, "authorised-local", manifest))
            download.assert_called_once()
            with Graph(db) as g:
                self.assertEqual(
                    g.db.execute(
                        "SELECT count(*) FROM node WHERE status='candidate'"
                    ).fetchone()[0],
                    2,
                )
                self.assertFalse(list(training_rows(g, set())))
            manifest.write_text(json.dumps([dict(item, licence="authorised-local")]))
            self.assertTrue(sync(db, path, "authorised-local", manifest))
            download.assert_called_once()
