"""E-Pao headline concordance. Never infer translations from article numbers."""

import hashlib
import re
from html.parser import HTMLParser

from mayekweb import epao_home

# Ratha keyboard positions, ordered by Unicode code point starting at U+ABC0.
KEYS = r"sKmawevfSZF_\oBTW[xCjqcrXzRdMANEGi"
TABLE = {ord(k): 0xABC0 + i for i, k in enumerate(KEYS)}
TABLE.update(str.maketrans("OgklypbID`0123456789", "ꯣꯤꯥꯦꯧꯩꯨꯪ꯭꯫꯰꯱꯲꯳꯴꯵꯶꯷꯸꯹"))


class Headlines(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = {}
        self.link = None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href") or ""
            self.link = (
                href
                if re.fullmatch(
                    r"https://e-pao\.net/gem\.asp\?heading=[0-9]{1,3}&src=[0-9]{6}",
                    href,
                )
                else None
            )
            self.parts = []

    def handle_data(self, data):
        if self.link:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.link:
            raw = " ".join("".join(self.parts).split())
            text = raw if re.search("[ꯀ-ꯚ]", raw) else raw.translate(TABLE)
            if re.fullmatch(r"[ꯀ-꯭꯰-꯹0-9 .,!?():-]{3,500}", text) and re.search(
                "[ꯀ-ꯚ]", text
            ):
                self.rows[self.link] = (raw, text)
            self.link = None


def update(db):
    page = epao_home()
    parser = Headlines()
    parser.feed(page.decode("utf-8"))
    parser.close()
    if not parser.rows:
        raise ValueError("No supported E-Pao headlines found")
    db.execute("""CREATE TABLE IF NOT EXISTS epao_headlines(
        url TEXT PRIMARY KEY, raw TEXT, mayek TEXT, page_sha256 TEXT)""")
    before = db.total_changes
    digest = hashlib.sha256(page).hexdigest()
    db.executemany(
        """INSERT INTO epao_headlines VALUES (?,?,?,?)
        ON CONFLICT(url) DO UPDATE SET raw=excluded.raw,mayek=excluded.mayek,
        page_sha256=excluded.page_sha256 WHERE mayek!=excluded.mayek OR raw!=excluded.raw""",
        [(url, raw, text, digest) for url, (raw, text) in parser.rows.items()],
    )
    return {"new_or_updated": db.total_changes - before, "headlines": len(parser.rows)}


def lookup(db, phrase):
    """Return observed next-word frequencies and sources for an exact token prefix."""
    from collections import Counter

    tokens = re.findall("[ꯀ-꯭꯰-꯹]+", phrase)
    if not tokens:
        raise ValueError("Supply a Meitei Mayek word or phrase")
    counts = Counter()
    hits = []
    for url, text in db.execute("SELECT url,mayek FROM epao_headlines ORDER BY url"):
        words = re.findall("[ꯀ-꯭꯰-꯹]+", text)
        for i in range(len(words) - len(tokens) + 1):
            end = i + len(tokens)
            if words[i:end] == tokens:
                if end < len(words):
                    counts[words[end]] += 1
                if not hits or hits[-1]["url"] != url:
                    hits.append({"url": url, "mayek": text})
    return {
        "next_words": counts.most_common(10),
        "matches": len(hits),
        "examples": hits[:5],
    }
