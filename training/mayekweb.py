"""Fetch a bounded public source without redirects or credentials."""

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
    data = _read(HOST, u.path)
    if hashlib.sha256(data).hexdigest() != checksum:
        raise ValueError("SHA-256 mismatch")
    return data


def public_connection(host):
    """Resolve once. Connect to the approved address with TLS SNI for host."""
    import ipaddress
    import socket

    addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    for *_, sockaddr in addresses:
        ip = ipaddress.ip_address(sockaddr[0])
        if (not ip.is_global or ip.is_multicast or ip.is_reserved
                or getattr(ip, 'ipv4_mapped', None) or getattr(ip, 'sixtofour', None)
                or str(ip).startswith("64:ff9b:")):
            raise PermissionError("Non-public destination")
    conn = http.client.HTTPSConnection(host, timeout=12)
    address = addresses[0][-1][0]
    conn._create_connection = lambda pair, timeout, source_address: socket.create_connection(
        (address, 443), timeout, source_address)
    return conn


def _read(host, path, *, robots=False, approved=False, headers=None):
    if not approved and host not in {
        HOST,
        "e-pao.org",
        "www.thesangaiexpress.com",
        "www.imphaltimes.com",
    }:
        raise ValueError("Unknown host")
    proxy = urlsplit(getproxies().get("https", ""))
    if approved:
        conn=public_connection(host)
    elif proxy.hostname:
        if proxy.scheme != "http" or proxy.username is not None:
            raise ValueError("Expected an unauthenticated HTTP CONNECT proxy")
        conn = http.client.HTTPSConnection(proxy.hostname, proxy.port or 80, timeout=15)
        conn.set_tunnel(host, 443)
    else:
        conn = http.client.HTTPSConnection(host, timeout=15)
    try:
        conn.request("GET", path, headers={"User-Agent": "MayekWeb/1", **(headers or {})})
        response = conn.getresponse()
        if robots and response.status == 404:
            return b""
        if approved and response.status in (401,403,429,503):
            error=PermissionError("Access or quota restriction")
            retry=response.getheader("Retry-After","")
            error.retry_after=int(retry) if retry.isdigit() else 86400
            raise error
        if response.status != 200:
            raise ValueError(f"Download failed with HTTP {response.status}")
        data = response.read(LIMIT + 1)
    finally:
        conn.close()
    if len(data) > LIMIT:
        raise ValueError("Oversized file")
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


def public_page(host, path):
    from urllib.robotparser import RobotFileParser

    policy = _read(host, "/robots.txt", robots=True).decode("utf-8-sig")
    rules = RobotFileParser()
    rules.parse(policy.splitlines())
    if not rules.can_fetch("MayekWeb/1", f"https://{host}{path}") or re.search(
        r"(?im)^\s*content-signal:.*(?:ai-train|ai-input|search)\s*=\s*no", policy
    ):
        raise ValueError(f"{host} access restricted")
    return _read(host, path)


def epao_home():
    return public_page("e-pao.org", "/")
