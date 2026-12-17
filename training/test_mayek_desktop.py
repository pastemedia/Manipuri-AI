"""Unit tests for the unified All-in-One Mayek Desktop offline server."""

import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from mayek_desktop import DesktopEngine, make_server


class FakeReader:
    def translate(self, sentences):
        for s in sentences:
            if "where" in s.lower():
                yield ("ꯅꯪ ꯀꯗꯥꯏꯗ ꯆꯠꯀꯗꯒꯦ?", "")
            else:
                yield ("ꯑꯩ ꯌꯨꯝꯗ ꯂꯩꯔꯤ꯫", "")


class DesktopAppTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.engine = DesktopEngine(
            reader_dir=root,
            graph_db=None,
            context_dir=None,
            memory_db=root / "memory.sqlite",
            reader_instance=FakeReader(),
        )
        self.server, self.token = make_server(self.engine, port=0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.engine.close()
        self.tmp.cleanup()

    def _req(self, path, payload=None, token=None):
        headers = {"Content-Type": "application/json"}
        if token is not None:
            headers["X-Mayek-Token"] = token
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        req = Request(f"http://127.0.0.1:{self.port}{path}", data=data, headers=headers)
        with urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def test_token_guard_blocks_unauthenticated_api(self):
        with self.assertRaises(HTTPError) as ctx:
            self._req("/api/status", token=None)
        self.assertEqual(ctx.exception.code, 403)

    def test_translate_and_bidirectional_script(self):
        code, res = self._req(
            "/api/translate",
            {"text": "I am at home.", "script": "mayek", "use_memory": True, "check_graph": True},
            token=self.token,
        )
        self.assertEqual(code, 200)
        self.assertEqual(res["output"], "ꯑꯩ ꯌꯨꯝꯗ ꯂꯩꯔꯤ꯫")
        self.assertTrue(any("\u0980" <= c <= "\u09FF" for c in res["bengali"]))

        code2, sc = self._req(
            "/api/script",
            {"text": "ꯑꯩ ꯌꯨꯝꯗ ꯂꯩꯔꯤ꯫", "target": "bengali"},
            token=self.token,
        )
        self.assertEqual(code2, 200)
        self.assertEqual(sc["detected"], "mayek")
        self.assertTrue(any("\u0980" <= c <= "\u09FF" for c in sc["output"]))

        code3, lat = self._req(
            "/api/script",
            {"text": "khurumjari. eikhoigi kangleipaak", "target": "from-latin"},
            token=self.token,
        )
        self.assertEqual(code3, 200)
        self.assertEqual(lat["output"], "ꯈꯨꯔꯨꯝꯖꯔꯤ꯫ ꯑꯩꯈꯣꯏꯒꯤ ꯀꯪꯂꯩꯄꯥꯛ")

    def test_memory_save_recall_and_delete(self):
        code, _ = self._req(
            "/api/memory",
            {"en": "Good morning", "mni": "ꯑꯌꯨꯛꯀꯤ ꯈꯨꯔꯨꯝꯖꯔꯤ"},
            token=self.token,
        )
        self.assertEqual(code, 200)

        _, res = self._req(
            "/api/translate",
            {"text": "Good morning", "script": "mayek", "use_memory": True},
            token=self.token,
        )
        self.assertEqual(res["output"], "ꯑꯌꯨꯛꯀꯤ ꯈꯨꯔꯨꯝꯖꯔꯤ")
        self.assertEqual(res["units"][0]["source"], "memory")

        _, deleted = self._req(
            "/api/memory/delete",
            {"en": "Good morning"},
            token=self.token,
        )
        self.assertTrue(deleted["deleted"])

    def test_paragraph_preservation_and_cache_invalidation(self):
        _, res = self._req(
            "/api/translate",
            {"text": "I am at home.\n\nWhere are you going?", "script": "mayek"},
            token=self.token,
        )
        self.assertEqual(res["output"], "ꯑꯩ ꯌꯨꯝꯗ ꯂꯩꯔꯤ꯫\n\nꯅꯪ ꯀꯗꯥꯏꯗ ꯆꯠꯀꯗꯒꯦ?")

        # Single-sentence LRU cache hit on repeat query, cleared on memory save
        _, first = self._req(
            "/api/translate",
            {"text": "I am at home.", "script": "mayek"},
            token=self.token,
        )
        self.assertEqual(first["units"][0]["source"], "neural")
        _, second = self._req(
            "/api/translate",
            {"text": "I am at home.", "script": "mayek"},
            token=self.token,
        )
        self.assertEqual(second["units"][0]["source"], "cache")

        self._req(
            "/api/memory",
            {"en": "I am at home.", "mni": "ꯑꯩ ꯌꯨꯝꯗ ꯂꯩꯖꯔꯤ꯫"},
            token=self.token,
        )
        _, third = self._req(
            "/api/translate",
            {"text": "I am at home.", "script": "mayek"},
            token=self.token,
        )
        self.assertEqual(third["output"], "ꯑꯩ ꯌꯨꯝꯗ ꯂꯩꯖꯔꯤ꯫")
        self.assertEqual(third["units"][0]["source"], "memory")

    def test_unrestricted_direct_translation_and_memory(self):
        class FullMockReader:
            engine = "mock"

            def encode(self, text):
                return ["eng_Latn", "mni_Mtei", *text.split()]

            def decode(self, sentences, _engine, *, choose=None):
                for en in sentences:
                    choices = (
                        [("ꯆꯠꯂꯨ꯫", ""), ("ꯆꯠꯀꯅꯨ꯫", "")]
                        if "do not go" in en.lower()
                        else [("ꯀ꯭ꯔꯣ ꯑꯃꯅ ꯐꯝꯃꯤ꯫", "")]
                    )
                    first = choices[0]
                    yield choose(en, first, choices) if choose else first

        root = Path(self.tmp.name)
        eng = DesktopEngine(
            reader_dir=root,
            graph_db=None,
            context_dir=None,
            memory_db=root / "mem2.sqlite",
            reader_instance=FullMockReader(),
        )
        try:
            # Selects genuine neural beam 2 without rewriting or censoring
            out = eng.translate_text("Do not go.")
            self.assertEqual(out["output"], "ꯆꯠꯀꯅꯨ꯫")

            # Translates strictly as-is — no regex word substitution on neural output
            raw_out = eng.translate_text("A crow perched.")
            self.assertEqual(raw_out["output"], "ꯀ꯭ꯔꯣ ꯑꯃꯅ ꯐꯝꯃꯤ꯫")

            # Unrestricted Memory accepts mixed acronyms, written-to-digit numbers, and any phrasing
            saved = eng.memory.save("ECI appointed nine officers", "ECI ꯅ ꯑꯣꯐꯤꯁꯔ ꯹ ꯍꯥꯞꯈ꯭ꯔꯦ꯫")
            self.assertEqual(saved["mni"], "ECI ꯅ ꯑꯣꯐꯤꯁꯔ ꯹ ꯍꯥꯞꯈ꯭ꯔꯦ꯫")
            recalled = eng.translate_text("ECI appointed nine officers")
            self.assertEqual(recalled["output"], "ECI ꯅ ꯑꯣꯐꯤꯁꯔ ꯹ ꯍꯥꯞꯈ꯭ꯔꯦ꯫")

            # >150-token sentence splits safely without blocking or bracketing
            long_en = " ".join(["A crow perched on the tall bamboo tree"] * 25) + "."
            split_res = eng.translate_text(long_en)
            self.assertGreater(len(split_res["units"]), 1)
            self.assertNotIn("⟦", split_res["output"])
        finally:
            eng.close()

    def test_mayeklearn_prompt_queue_and_teach_flow(self):
        code, p1 = self._req("/api/learn/next?category=idioms", token=self.token)
        self.assertEqual(code, 200)
        first_en = p1["en"]
        self.assertTrue(first_en)

        # Submit translation typed in Bengali script -> auto-converted to Meitei Mayek & stored
        code2, sub = self._req(
            "/api/learn/submit",
            {"en": first_en, "mni": "ঐখোয় য়ুমদা লৈরি।", "category": "idioms", "auto_mayek": True},
            token=self.token,
        )
        self.assertEqual(code2, 200)
        self.assertIn("ꯑꯩꯈꯣꯌ", sub["saved"]["mni"])
        self.assertEqual(sub["session_taught"], 1)

        # Next prompt automatically skips the already-taught sentence
        _, p2 = self._req("/api/learn/next?category=idioms", token=self.token)
        self.assertNotEqual(p2["en"], first_en)

        # Instant recall in /api/translate
        _, tx = self._req("/api/translate", {"text": first_en}, token=self.token)
        self.assertEqual(tx["output"], sub["saved"]["mni"])


if __name__ == "__main__":
    unittest.main()
