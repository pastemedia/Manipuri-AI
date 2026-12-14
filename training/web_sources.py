"""Google discovery and operator-approved, bounded bilingual extraction."""

import json, re, time, unicodedata
from urllib.parse import urlsplit, urlencode
from protego import Protego
from bs4 import BeautifulSoup
from mayekweb import _read
from mayeklearn import eligible, verify

STAGES = [
    "essential vocabulary",
    "everyday expressions",
    "basic sentences",
    "grammar and syntax",
    "contextual translation",
    "complex conversations",
    "idioms and cultural expressions",
    "formal academic writing",
    "literary writing",
    "advanced linguistic reasoning",
]
TOPICS = [
    "thank you",
    "good morning",
    "I love you",
    "verb conjugation",
    "sentence structure",
    "pronunciation",
    "similar words",
    "formal requests",
    "informal dialogue",
    "proverbs",
    "translation errors",
    "morphology",
    "transliteration",
    "questions",
    "daily conversation",
    "negative sentences",
]
LABELS = [
    "grammar",
    "syntax",
    "morphology",
    "pronunciation",
    "idiom",
    "proverb",
    "cultural",
    "informal",
    "formal",
    "conversation",
    "contextual",
    "literary",
    "translation error",
    "vocabulary",
]
FIELDS = {
    "english": "en",
    "manipuri (meitei mayek)": "mni",
    "bengali-script manipuri": "bengali",
    "usage examples": "example",
    "grammar explanation": "grammar",
    "meitei mayek": "mni",
    "manipuri": "mni",
    "meetei mayek": "mni",
    "bengali": "bengali",
    "romanized": "roman",
    "romanised": "roman",
    "pronunciation": "roman",
    "context": "context",
    "meaning": "context",
    "grammar": "grammar",
    "example": "example",
    "category": "category",
}


def google(q, key, cx):
    data = json.loads(
        _read(
            "customsearch.googleapis.com",
            "/customsearch/v1?" + urlencode(dict(q=q, cx=cx, num=10)),
            headers={"X-Goog-Api-Key": key},
            approved=True,
        )
    )
    if "error" in data:
        raise ValueError("Google error")
    for item in data.get("items", []):
        # Only use provider snippets transiently to prioritise links.
        yield item["link"], " ".join(
            str(item.get(k, ""))
            for k in ("title", "snippet", "htmlSnippet", "featuredSnippet")
        )


def policy(url, sources):
    if len(url) > 1024 or not url.isascii() or any(ord(c) <= 32 for c in url):
        return
    try:
        u = urlsplit(url)
    except ValueError:
        return
    if (
        u.scheme != "https"
        or not re.fullmatch(r"[a-z0-9.-]+", u.netloc)
        or u.query
        or u.fragment
        or not re.fullmatch(r"/[A-Za-z0-9._~/-]*", u.path)
        or ".." in u.path
        or "//" in u.path
    ):
        return
    for s in sources:
        if (
            s["host"] == u.netloc
            and s["prefix"].endswith("/")
            and u.path.startswith(s["prefix"])
            and s["licence"] in ("CC0-1.0", "CC-BY-4.0")
            and s["publisher"]
            and s["rights_url"]
            and s.get("permitted") is True
        ):
            return s


def page(url, *, with_assets=False):
    u = urlsplit(url)
    raw = _read(u.netloc, "/robots.txt", robots=True, approved=True).decode("utf-8-sig")
    rules = Protego.parse(raw)
    if not rules.can_fetch(url, "MayekWeb") or re.search(
        r"(?im)^\s*content-signal:.*(?:ai-train|ai-input|search)\s*=\s*no", raw
    ):
        raise PermissionError()
    delay = rules.crawl_delay("MayekWeb") or 1
    rate = rules.request_rate("MayekWeb")
    if rate:
        if rate.start_time or rate.end_time or rate.requests <= 0:
            raise PermissionError()
        delay = max(delay, rate.seconds / rate.requests)
    if delay > 60:
        raise PermissionError()
    time.sleep(max(1, delay))
    html = _read(u.netloc, u.path, approved=True).decode("utf-8-sig")
    if re.search(r"(?i)captcha|verify you are human|access denied", html):
        raise PermissionError("Access challenge")

    def load(resources):
        for link in resources:
            if urlsplit(link).netloc != u.netloc or not rules.can_fetch(
                link, "MayekWeb"
            ):
                raise PermissionError()
            time.sleep(max(1, delay, resources[link]))
            resources[link] = _read(
                u.netloc, urlsplit(link).path, approved=True
            ).decode("utf-8-sig")

    return (html, load) if with_assets else html


def extract(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.select(
        "nav,footer,header,aside,script,style,form,noscript,iframe,.ad,.ads,[hidden]"
    ):
        tag.decompose()
    title = soup.title.get_text(" ", strip=True)[:300] if soup.title else ""
    # Normalise explicitly language-tagged parallel examples into the same field map.
    for block in soup.select("article li, main li, article p, main p")[:500]:
        cells = {}
        for span in block.select("[lang]"):
            k = {
                "en": "english",
                "mni": "meitei mayek",
                "mni-mtei": "meitei mayek",
                "mni-beng": "bengali",
                "mni-latn": "romanised",
            }.get(span["lang"].lower())
            if not k:
                continue
            if k in cells:
                cells.clear()
                break
            cells[k] = span.get_text(" ", strip=True)
        if "english" in cells and len(cells) > 1:
            table = soup.new_tag("table")
            for values in (cells.keys(), cells.values()):
                row = soup.new_tag("tr")
                for value in values:
                    cell = soup.new_tag("td")
                    cell.string = value
                    row.append(cell)
                table.append(row)
            soup.append(table)
    for table in soup.select("table"):
        rows = table.find_all("tr")
        if not rows:
            continue
        names = [
            FIELDS.get(t.get_text(" ", strip=True).lower())
            for t in rows[0].find_all(["td", "th"])
        ]
        if "en" not in names or not set(names) & {"mni", "roman", "bengali"}:
            continue
        for tr in rows[1:501]:
            cells = tr.find_all(["th", "td"])
            if len(cells) != len(names):
                continue
            r = {k: " ".join(t.stripped_strings) for k, t in zip(names, cells) if k}
            if max(map(len, r.values())) > 1000 or not r["en"]:
                continue
            for k in FIELDS.values():
                r.setdefault(k, "")
            if not re.search("[ꯀ-ꯚ]", r["mni"]):
                if re.search("[ঀ-৿]", r["mni"]) and not r["bengali"]:
                    r["bengali"], r["mni"] = r["mni"], ""
                elif re.search("[A-Za-z]", r["mni"]) and not r["roman"]:
                    r["roman"], r["mni"] = r["mni"], ""
            hint = (title + " " + r["category"] + " " + r["grammar"]).lower()
            r["categories"] = [l for l in LABELS if re.search(r"\b" + l, hint)]
            if r["mni"]:
                from mayekgraph.knowledge import cues

                r["categories"] += ["en-mni", "mni-en", "Meitei Mayek"]
                r["categories"].append(
                    "sentence" if len(r["en"].split()) > 2 else "vocabulary"
                )
                r["categories"] = list(
                    dict.fromkeys(r["categories"] + sorted(cues(r["en"])))
                )
            if r["roman"]:
                r["categories"].append("Romanised")
            if r["bengali"]:
                r["categories"].append("Bengali script")
            r["category"] = next(iter(r["categories"]), "unknown")
            r["title"] = title
            yield r


def issues(r):
    x, y = r["en"], r["mni"]
    if not y:
        return ["missing Mayek"]
    if (
        eligible(x, y) != "correction"
        or any(unicodedata.category(c) in ("Cn", "Cf", "Cc") for c in x + y)
        or re.search(r"(?<![ꯀ-ꯚ])[ꯤ-ꯩ꯭]|꯭(?![ꯀ-ꯚ])", y)
    ):
        return ["invalid"]
    from mayekgraph.grammar import review
    from mayekbrowser import INJECTION

    flags = verify(x, y) + sorted(review(x, y))
    if any(
        INJECTION.search(r[k])
        for k in ("en", "title", "context", "grammar", "example", "roman")
    ):
        flags.append("untrusted instruction")
    if not r["title"] or not re.fullmatch(r'[A-Za-z0-9 ,.!?\x27’":()-]+', x):
        flags.append("source")
    if "?" in x and not re.search("[ꯔꯦꯣꯤꯥ]\\?", y):
        flags.append("question ending")
    if re.search(r"\b(no|not|never|cannot)\b|n['’]t\b", x.lower()) and not re.search(
        "ꯗꯦ|ꯇꯦ|ꯔꯣꯏ|ꯂꯣꯏ|ꯒꯅꯨ|ꯀꯅꯨ|ꯗꯕ", y
    ):
        flags.append("negation")
    if r["roman"] and (
        not re.fullmatch("[a-zA-Z .,!?’'()-]+", r["roman"])
        or len(r["roman"].split()) != len(y.split())
    ):
        flags.append("romanisation")
    if r["bengali"] and not re.fullmatch("[ঀ-৿ .!?,-]+", r["bengali"]):
        flags.append("Bengali")
    if r["bengali"]:
        from mayekscript import convert

        converted, warnings = convert(r["bengali"])
        if warnings or converted != y:
            flags.append("script mismatch")
    if r["roman"]:
        starts = dict(zip("ꯀꯁꯂꯃꯄꯅꯆꯇꯈꯉꯊꯋꯌꯍꯎꯏꯐꯑꯒꯓꯔꯕꯖꯗ", "kslmpnctkntwyhuifaggrbjd"))
        for word, latin in zip(y.split(), r["roman"].lower().split()):
            if word[0] in starts and word[0] != "ꯑ" and starts[word[0]] != latin[0]:
                flags.append("roman initial mismatch")
                break
    if "translation error" in r["categories"]:
        flags.append("error example")
    return flags
