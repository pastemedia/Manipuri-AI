import sqlite3
import unittest
from unittest.mock import patch

from epao import TABLE, lookup, update
from mayekweb import epao_home


class EpaoTests(unittest.TestCase):
    def test_keyboard(self):
        self.assertEqual("aegwbj mpqkd oyrOd".translate(TABLE), "ꯃꯅꯤꯄꯨꯔ ꯂꯩꯕꯥꯛ ꯍꯧꯗꯣꯛ")

    @patch("epao.epao_home")
    def test_index(self, home):
        home.return_value = b"""
        <a href="https://e-pao.net/ge.asp?heading=1&src=131226">Other news</a>
        <a href="https://e-pao.net/gem.asp?heading=1&amp;src=131226"><span>aegwbj mpqkd</span></a>
        <a href="https://example.org/gem.asp?heading=2&src=131226">aegwbj</a>"""
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        self.assertEqual(update(db)["new_or_updated"], 1)
        self.assertEqual(update(db)["new_or_updated"], 0)
        self.assertEqual(lookup(db, "ꯃꯅꯤꯄꯨꯔ")["next_words"], [("ꯂꯩꯕꯥꯛ", 1)])

    @patch("mayekweb._read")
    def test_restrictions(self, read):
        for rule in (b"Disallow: /", b"Content-Signal: search=yes, ai-train=no"):
            read.reset_mock()
            read.return_value = b"User-agent: *\n" + rule
            with self.assertRaises(ValueError):
                epao_home()
            read.assert_called_once()
