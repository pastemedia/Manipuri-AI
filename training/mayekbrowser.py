"""MayekBrowser. Network broker and disposable, offline Chromium renderer."""

import json, os, re, subprocess, sys, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urldefrag

WRAPPER = Path(__file__).resolve().parents[1] / "deploy/mayek-chromium"
RESOURCE = re.compile(
    r"dictionar|lexicon|vocab|grammar|education|lesson|research|paper|journal|publication|literature|manipuri|meitei|meetei|meiteilon|[ꯀ-ꯚ]",
    re.I,
)
CHALLENGE = re.compile(
    r"captcha|verify you are human|access denied|just a moment\.\.\.|sign in to continue|subscribe to continue",
    re.I,
)
INJECTION = re.compile(
    r"ignore (?:all |any )?(?:previous|prior|above)|system prompt|developer message|reveal .*secret|execute (?:this|the) command|<\|",
    re.I,
)


def render(payload):
    from playwright.sync_api import sync_playwright

    url = payload["url"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=str(WRAPPER),
            chromium_sandbox=True,
            env={},
            timeout=10000,
            args=[
                "--disable-extensions",
                "--disable-background-networking",
                "--disable-gpu",
                "--js-flags=--max-old-space-size=128",
            ],
        )
        context = browser.new_context(
            service_workers="block", accept_downloads=False, user_agent="MayekWeb/1"
        )
        page = context.new_page()
        served = False

        def route(req):
            nonlocal served
            request = req.request
            if request.method == "GET":
                if (
                    not served
                    and request.url == url
                    and request.resource_type == "document"
                ):
                    served = True
                    return req.fulfill(
                        body=payload["html"],
                        content_type="text/html; charset=utf-8",
                        headers={
                            "Content-Security-Policy": "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-src 'none'"
                        },
                    )
                if request.url in payload["assets"] and request.resource_type in (
                    "script",
                    "xhr",
                    "fetch",
                ):
                    return req.fulfill(
                        body=payload["assets"][request.url],
                        content_type=(
                            "application/javascript"
                            if request.resource_type == "script"
                            else "application/json"
                        ),
                    )
            req.abort()

        context.route("**/*", route)
        page.goto(url, wait_until="domcontentloaded", timeout=10000)
        page.wait_for_timeout(payload["wait_ms"])
        if page.url != url or not served or len(context.pages) != 1:
            raise PermissionError()
        result = page.content()
        if len(result.encode()) > 4 * 1024**2:
            raise ValueError()
        browser.close()
        return result


def offline(payload):
    # The driver inherits neither search keys nor login profile. bwrap also
    # isolates Chromium's mount, IPC, process and network namespaces.
    proc = subprocess.run(
        [sys.executable, "-I", __file__],
        input=json.dumps(payload).encode(),
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        timeout=30,
        check=True,
        env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
    )
    return proc.stdout.decode()


def acquire(job, source, config, phase):
    import web_sources as web
    from bs4 import BeautifulSoup
    from itertools import islice

    url = job["url"]
    phase("HTTP")
    html, load = web.page(url, with_assets=True)
    if CHALLENGE.search(html):
        raise PermissionError()
    rows = list(islice(web.extract(html), 500))
    engine = "HTTP"
    if (
        not rows
        and re.search("<script\\b", html, re.I)
        and source.get("javascript") is True
    ):
        # The operator explicitly lists required same-origin JS or public data.
        assets = {}
        for path in source.get("assets", [])[:3]:
            link = urljoin(url, path)
            if not web.policy(link, [source]):
                raise PermissionError()
            assets[link] = config.get("asset_interval", 2)
        if assets:
            load(assets)
            if any(CHALLENGE.search(body) for body in assets.values()):
                raise PermissionError()
        engine = "Chromium"
        phase(engine)
        html = offline(
            dict(
                url=url,
                html=html,
                assets=assets,
                wait_ms=min(5000, max(0, config.get("wait_ms", 1200))),
            )
        )
        if CHALLENGE.search(html):
            raise PermissionError()
        rows = list(islice(web.extract(html), 500))
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.select("nav,footer,aside,script,form,.ads,.ad,[hidden]"):
        tag.decompose()
    title = soup.title.get_text(" ", strip=True)[:300] if soup.title else ""
    links = {}
    for a in soup.select("a[href]")[:300]:
        try:
            link = urldefrag(urljoin(url, a["href"])).url
            label = a.get_text(" ", strip=True)[:160]
            if (
                link != url
                and len(link) < 512
                and RESOURCE.search(label + " " + link)
                and not INJECTION.search(label)
            ):
                links[link] = label
        except ValueError:
            continue
    return dict(
        engine=engine, rows=rows, links=links, title=title, retrieved=time.time()
    )


class Pool:
    """Only the main MayekWeb thread writes SQLite. Jobs survive a process exit."""

    def __init__(self, config):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Lock

        self.limit = int(config.get("concurrency", 2))
        if not 1 <= self.limit <= 6:
            raise ValueError("Browser concurrency outside 1–6")
        self.executor = ThreadPoolExecutor(self.limit)
        self.running = {}
        self.phases = {}
        self.lock = Lock()
        self.config = config

    def start(self, ident, job, source):
        def phase(name):
            with self.lock:
                self.phases[ident] = name

        self.running[ident] = (
            job["url"],
            time.monotonic(),
            self.executor.submit(acquire, job, source, self.config, phase),
        )

    def finish(self, ident):
        _, _, f = self.running.pop(ident)
        with self.lock:
            self.phases.pop(ident, None)
        return f.result()

    def status(self):
        import psutil

        rss = 0
        cpu = 0
        for p in [psutil.Process(), *psutil.Process().children(recursive=True)]:
            try:
                rss += p.memory_info().rss
                usage = p.cpu_times()
                cpu += usage.user + usage.system
            except psutil.Error:
                pass
        with self.lock:
            return dict(
                active=[
                    dict(
                        url=url,
                        engine=self.phases.get(k, "starting"),
                        seconds=int(time.monotonic() - t),
                    )
                    for k, (url, t, _) in self.running.items()
                ],
                status="busy" if self.running else "idle",
                cpu_seconds=round(cpu, 2),
                rss_mb=rss // 1048576,
                concurrency=self.limit,
            )


if __name__ == "__main__":
    sys.stdout.buffer.write(render(json.load(sys.stdin)).encode())
