import unittest

from newspapers import SANGAI, TIMES, extract


class NewspaperTests(unittest.TestCase):
    def test_editions(self):
        url = f"https://{SANGAI}/Encyc/2026/12/13/local.html"
        page = f'<a href="{url}">Local <b>news</b></a><a href="{url}">read more</a>'.encode()
        self.assertEqual(extract(SANGAI, "/", page), {url: "Local news"})
        self.assertEqual(extract(SANGAI, "/manipuri/", page), {})

    def test_feed(self):
        url = f"https://{TIMES}/news/local/"
        page = f"<rss><channel><item><link>{url}</link><title>Local news</title></item></channel></rss>".encode()
        self.assertEqual(extract(TIMES, "/feed/", page), {url: "Local news"})
        self.assertEqual(
            extract(TIMES, "/feed/", page.replace(TIMES.encode(), b"other.org")), {}
        )
        with self.assertRaises(ValueError):
            extract(TIMES, "/feed/", b"<!DOCTYPE rss>" + page)
