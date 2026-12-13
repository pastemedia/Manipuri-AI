"""Fetch a bounded public GitHub file without redirects or credentials."""

import hashlib
import http.client
import re
from pathlib import Path
from urllib.parse import urlsplit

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
