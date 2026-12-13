"""Fetch a bounded public GitHub file without redirects or credentials."""

import hashlib
import http.client
import re
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import getproxies

LIMIT = 8 * 1024**2
HOST = "raw.githubusercontent.com"


def fetch(url, checksum):
    u = urlsplit(url)
    parts = u.path.split("/")[1:]
    if (
        u.scheme != "https"
        or u.netloc != HOST
        or u.query
        or u.fragment
        or len(parts) < 4
        or any(
            p in (".", "..") or not re.fullmatch(r"[A-Za-z0-9_.-]+", p) for p in parts
        )
        or Path(u.path).suffix.lower() not in {".csv", ".tsv", ".txt", ".md", ".jsonl"}
    ):
        raise ValueError("Use a public raw.githubusercontent.com HTTPS text file")
    if not re.fullmatch("[a-f0-9]{64}", checksum):
        raise ValueError("Expected a pinned SHA-256")
    proxy = urlsplit(getproxies().get("https", ""))
    if proxy.hostname:
        if proxy.scheme != "http" or proxy.username is not None:
            raise ValueError("Expected an unauthenticated HTTP CONNECT proxy")
        conn = http.client.HTTPSConnection(proxy.hostname, proxy.port or 80, timeout=15)
        conn.set_tunnel(HOST, 443)
    else:
        conn = http.client.HTTPSConnection(HOST, timeout=15)
    try:
        conn.request("GET", u.path, headers={"User-Agent": "MayekWeb/1"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"Download failed with HTTP {response.status}")
        data = response.read(LIMIT + 1)
    finally:
        conn.close()
    if len(data) > LIMIT or hashlib.sha256(data).hexdigest() != checksum:
        raise ValueError("Oversized file or SHA-256 mismatch")
    return data


def sources(path):
    """Read operator-maintained pins only. Never follow links in downloaded text."""
    import json

    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list) or len(entries) > 32:
        raise ValueError("Expected up to 32 web sources")
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"url", "sha256", "licence"}:
            raise ValueError("Expected url, sha256 and licence")
        if not all(isinstance(v, str) for v in entry.values()) or entry[
            "licence"
        ] not in ("CC-BY-4.0", "CC0-1.0"):
            raise ValueError("Invalid web source or licence")
    return entries
