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


if __name__ == "__main__":
    unittest.main()
