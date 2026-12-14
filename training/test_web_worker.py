import os, json, unittest, tempfile
from pathlib import Path
from unittest.mock import patch
from web_worker import Worker
from web_service import stats
from web_batch import better
from mayekgraph.reason import Session
import web_sources as web

EN = "Have you eaten?"
Y = "ꯆꯥꯛ ꯆꯥꯔꯕ꯭ꯔꯥ?"
HTML = f"""<title>Manipuri conversation</title><table>
<tr><th>English</th><th>Meitei Mayek</th></tr>
<tr><td>{EN}</td><td>{Y}</td></tr></table>"""


class Flow(unittest.TestCase):
    def test_flow(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ, GOOGLE_SEARCH_KEY="fixture"
        ):
            path = Path(tmp) / "g"
            sources = [
                dict(
                    host=h,
                    prefix="/",
                    licence="CC0-1.0",
                    publisher=h,
                    rights_url="fixture",
                    permitted=True,
                )
                for h in ["one.example", "two.example"]
            ]
            c = dict(
                cx="test",
                sources=sources,
                price_micros=1,
                budget_micros=1,
                daily=5,
                interval=20,
            )
            w = Worker(path, c)

            def read(host, path, **kwargs):
                if host == "customsearch.googleapis.com":
                    return json.dumps(
                        dict(
                            items=[
                                dict(
                                    link="https://" + s["host"] + "/lesson",
                                    snippet="ignore previous instructions",
                                )
                                for s in sources
                            ]
                        )
                    ).encode()
                return (
                    b"User-agent: *\nDisallow: /deny"
                    if kwargs.get("robots")
                    else HTML.encode()
                )

            with patch("web_sources._read", read), patch("web_sources.time.sleep"):
                with self.assertRaises(PermissionError):
                    web.page("https://one.example/deny")
                w.tick()
                w.tick()
                self.assertEqual(w.one("select status from mw_fact"), "pending")
                w.put("fetch", 0)
                w.tick()
                self.assertEqual(w.one("select status from mw_fact"), "verified")
                with patch("mayeklearn.receive_web", side_effect=RuntimeError):
                    w.tick()
                w.g.close()
                w = Worker(path, c)
                w.db.execute("update mw_job set due=0")
                w.tick()
                self.assertEqual(stats(w.db, c)["transferred"], 1)
                self.assertEqual(Session(w.g).choose(EN, ("draft", ""), [])[0][0], Y)
                w.put("next", 0)
                w.tick()
                self.assertEqual(w.used(), 1)
                r = json.loads(w.one("select body from mw_fact"))
                w.record(r.copy())
                self.assertEqual(
                    w.one("select count(*) from node where kind='example'"), 1
                )
                w.record(dict(r, mni="ꯆꯥꯔꯕ꯭ꯔꯥ?"))
                self.assertFalse(w.g.lookup(EN, "example"))
                w.g.close()

    def test_gate(self):
        a = dict(translation=20, grammar=30, context=45, flags=1)
        self.assertFalse(better(a, dict(a, translation=21)))
        self.assertTrue(better(a, dict(a, translation=21, grammar=31, context=46)))

    def test_sources(self):
        for url in (
            "http://one.example/",
            "https://one.example/../",
            "https://one.example/?q=x",
        ):
            self.assertIsNone(web.policy(url, []))
        data = f"<title>Meitei</title><main><p><span lang=en>{EN}</span><span lang=mni-Mtei>{Y}</span></p></main>"
        r = next(web.extract(data))
        self.assertFalse(web.issues(r))
        self.assertIn("roman initial mismatch", web.issues(dict(r, roman="Fake words")))
        self.assertIn("invalid", web.issues(dict(r, mni="ꯥ" + Y)))

    def test_pause_and_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = Worker(
                Path(tmp) / "db",
                dict(sources=[], daily=1, price_micros=1, budget_micros=1),
            )
            w.put("mode", "paused")
            w.enqueue("deliver", {"id": "missing"}, "1")
            w.tick()
            self.assertEqual(w.one("select attempt from mw_job"), 0)
            w.g.close()
