"""Manipur newspaper discovery. Store monolingual references outside training."""

import hashlib
import re
from html import unescape
from html.parser import HTMLParser
from http.client import HTTPException
from xml.etree import ElementTree

from mayekgraph.store import Graph
from mayekweb import public_page

SANGAI = "www.thesangaiexpress.com"
TIMES = "www.imphaltimes.com"
PAGES = {
    "Sangai Express": (SANGAI, "/", "en"),
    "Sangai Express Manipuri": (SANGAI, "/manipuri/", "legacy-review"),
    "Imphal Times": (TIMES, "/feed/", "en"),
}


class Sangai(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.prefix = f"https://{SANGAI}{path}Encyc/"
        self.url = None
        self.rows = {}

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.url = dict(attrs).get("href") or ""
            self.parts = []

    def handle_data(self, data):
        if self.url:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.url:
            title = " ".join("".join(self.parts).split())
            if (
                self.url.startswith(self.prefix)
                and re.fullmatch(
                    r"20\d\d/\d{1,2}/\d{1,2}/[a-zA-Z0-9._-]+\.html",
                    self.url[len(self.prefix) :],
                )
                and 5 <= len(title) <= 500
                and title.lower() not in {"read more", "more..."}
            ):
                self.rows.setdefault(self.url, title)
            self.url = None


def extract(host, path, data):
    text = data.decode("utf-8-sig")
    if host == SANGAI:
        parser = Sangai(path)
        parser.feed(text)
        parser.close()
        return parser.rows
    if host != TIMES or "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError("Unsupported feed")
    rows = {}
    for item in ElementTree.fromstring(text).findall("./channel/item"):
        url = (item.findtext("link") or "").strip()
        title = " ".join(unescape(item.findtext("title") or "").split())
        if (
            re.fullmatch(r"https://www\.imphaltimes\.com/(?:[\w-]+/)+", url)
            and 5 <= len(title) <= 500
        ):
            rows[url] = title
    return rows


def refresh(db):
    results = {}
    for name, (host, path, kind) in PAGES.items():
        try:
            data = public_page(host, path)
            rows = extract(host, path, data)
            if not rows:
                raise ValueError("No supported headlines")
            digest = hashlib.sha256(data).hexdigest()
            with Graph(db, write=True) as g:
                g.db.execute("""CREATE TABLE IF NOT EXISTS newspaper_headlines(
                    url TEXT PRIMARY KEY, publication TEXT, kind TEXT, title TEXT,
                    digest TEXT, fetched_utc TEXT DEFAULT CURRENT_TIMESTAMP)""")
                g.db.executemany(
                    """INSERT INTO newspaper_headlines(url,publication,kind,title,digest)
                VALUES (?,?,?,?,?) ON CONFLICT(url) DO UPDATE SET title=excluded.title,
                digest=excluded.digest,fetched_utc=CURRENT_TIMESTAMP WHERE title!=excluded.title""",
                    [(url, name, kind, title, digest) for url, title in rows.items()],
                )
                results[name] = {"headlines": len(rows), "changed": g.db.total_changes}
        except (ValueError, OSError, HTTPException, ElementTree.ParseError) as exc:
            results[name] = {"error": str(exc)}
    return results
