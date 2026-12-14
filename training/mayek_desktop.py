"""All-in-One offline Mayek Desktop app (Translate + MayekGraph + Context + MayekScript + Memory).

Binds strictly to 127.0.0.1 with a per-session token. Runs 100% offline.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import feedback
import mayekscript
import mayekverify
from mayekgraph.context_pack import ContextPack
from mayekgraph.knowledge import seed
from mayekgraph.reason import Session
from mayekgraph.store import Graph
from reader import Reader, segments
from reader_update import apply_update


def normalize_en(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip()).lower()


class MemoryStore:
    """Local SQLite personal correction memory for instant exact recall."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._lock = threading.Lock()
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS memory (
                norm TEXT PRIMARY KEY,
                en TEXT NOT NULL,
                mni TEXT NOT NULL,
                updated TEXT DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        self.db.commit()

    def lookup(self, en: str) -> str | None:
        with self._lock:
            row = self.db.execute(
                "SELECT mni FROM memory WHERE norm=?", (normalize_en(en),)
            ).fetchone()
            return str(row["mni"]) if row else None

    def save(self, en: str, mni: str) -> dict[str, str]:
        en_s, mni_s = en.strip(), mni.strip()
        if not en_s or not mni_s:
            raise ValueError("Provide both English and Meitei Mayek text.")
        if feedback.eligible(en_s, mni_s) != "correction":
            raise ValueError(
                "Correction must be valid Meitei Mayek with matching numbers."
            )
        norm = normalize_en(en_s)
        with self._lock:
            self.db.execute(
                """INSERT INTO memory(norm, en, mni, updated)
                   VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                   ON CONFLICT(norm) DO UPDATE SET
                     en=excluded.en, mni=excluded.mni, updated=CURRENT_TIMESTAMP""",
                (norm, en_s, mni_s),
            )
            self.db.commit()
        return {"en": en_s, "mni": mni_s, "norm": norm}

    def delete(self, en: str) -> bool:
        with self._lock:
            cur = self.db.execute("DELETE FROM memory WHERE norm=?", (normalize_en(en),))
            self.db.commit()
            return cur.rowcount > 0

    def list_items(self, query: str = "", limit: int = 100) -> list[dict[str, str]]:
        q = f"%{query.strip().lower()}%"
        with self._lock:
            rows = self.db.execute(
                """SELECT en, mni, updated FROM memory
                   WHERE norm LIKE ? OR mni LIKE ?
                   ORDER BY updated DESC LIMIT ?""",
                (q, q, max(1, min(200, limit))),
            ).fetchall()
        return [dict(r) for r in rows]

    def close(self) -> None:
        with self._lock:
            self.db.close()


class DesktopEngine:
    """Unified offline translation, MayekGraph review, MayekScript, and Memory engine."""

    def __init__(
        self,
        reader_dir: Path,
        graph_db: Path | None = None,
        context_dir: Path | None = None,
        memory_db: Path | None = None,
        delta: Path | None = None,
        reader_instance: object | None = None,
    ) -> None:
        self.reader_dir = reader_dir
        self.delta = delta
        self._reader = reader_instance
        self._reader_tmp: tempfile.TemporaryDirectory[str] | None = None
        self._lock = threading.Lock()

        # Store path and open Graph per request thread (SQLite connections are thread-bound)
        if graph_db and graph_db.is_file():
            self.graph_path = graph_db
        else:
            tmp_db = Path(tempfile.gettempdir()) / "mayek_desktop_graph.sqlite"
            if not tmp_db.exists():
                with Graph(tmp_db, create=True) as g:
                    seed(g)
            self.graph_path = tmp_db

        self.context_pack = (
            ContextPack.load(context_dir)
            if context_dir and (context_dir / "manifest.json").is_file()
            else None
        )
        self.memory = MemoryStore(memory_db or Path(".work/personal/desktop_memory.sqlite"))

    def _get_reader(self) -> Reader:
        with self._lock:
            if self._reader is not None:
                return self._reader  # type: ignore[return-value]
            active_delta = self.delta
            if active_delta is None and (self.reader_dir / "fiction.delta").is_file():
                active_delta = self.reader_dir / "fiction.delta"
            if active_delta and active_delta.is_file():
                self._reader_tmp = tempfile.TemporaryDirectory(prefix="mayek_reader_")
                tdir = Path(self._reader_tmp.name)
                for name in (
                    "source_vocabulary.json",
                    "target_vocabulary.json",
                    "config.json",
                    "model.SRC",
                ):
                    shutil.copyfile(self.reader_dir / name, tdir / name)
                merged = apply_update(
                    (self.reader_dir / "model.bin").read_bytes(),
                    active_delta.read_bytes(),
                )
                (tdir / "model.bin").write_bytes(merged)
                self._reader = Reader(tdir)
            else:
                self._reader = Reader(self.reader_dir)
            return self._reader  # type: ignore[return-value]

    def status(self) -> dict[str, object]:
        return {
            "reader_ready": (self.reader_dir / "model.bin").is_file(),
            "reader_loaded": self._reader is not None,
            "delta_active": bool(
                (self.delta and self.delta.is_file())
                or (self.reader_dir / "fiction.delta").is_file()
            ),
            "mayekgraph_ready": self.graph_path.is_file(),
            "context_pack_ready": self.context_pack is not None,
            "memory_count": len(self.memory.list_items(limit=200)),
        }

    def translate_text(
        self,
        text: str,
        *,
        script: str = "mayek",
        use_memory: bool = True,
        check_graph: bool = True,
    ) -> dict[str, object]:
        units = [span.strip() for span in segments(text) if span.strip()]
        if not units:
            return {"output": "", "mayek": "", "bengali": "", "units": [], "flags": []}

        # Check local correction memory first
        results: list[dict[str, object]] = []
        to_translate_idx: list[int] = []
        for i, en in enumerate(units):
            hit = self.memory.lookup(en) if use_memory else None
            if hit is not None:
                results.append({"en": en, "mni": hit, "source": "memory", "flags": []})
            else:
                results.append({"en": en, "mni": "", "source": "neural", "flags": []})
                to_translate_idx.append(i)

        if to_translate_idx:
            reader = self._get_reader()
            batch_en = [units[i] for i in to_translate_idx]
            decoded = list(reader.translate(batch_en))
            graph_ctx = Graph(self.graph_path) if check_graph else None
            try:
                session = (
                    Session(graph_ctx, level="auto", pack=self.context_pack)
                    if graph_ctx is not None
                    else None
                )
                for idx, (mni, flag) in zip(to_translate_idx, decoded, strict=True):
                    flags: list[str] = []
                    if flag:
                        flags.append(str(flag))
                    if session is not None and mni:
                        chosen, note = session.choose(units[idx], (mni, flag), [(mni, flag)])
                        mni = chosen[0] or mni
                        if chosen[1] and str(chosen[1]) not in flags:
                            flags.append(str(chosen[1]))
                        if note and str(note) not in flags:
                            flags.append(str(note))
                    v_flags = mayekverify.verify(units[idx], mni)
                    for vf in v_flags:
                        if vf not in flags:
                            flags.append(str(vf))
                    results[idx]["mni"] = mni
                    results[idx]["flags"] = flags
            finally:
                if graph_ctx is not None:
                    graph_ctx.close()

        mayek_out = " ".join(str(r["mni"]) for r in results).strip()
        bengali_out, _ = mayekscript.convert(mayek_out, target="bengali")
        final_out = bengali_out if script == "bengali" else mayek_out
        all_flags = [f for r in results for f in r["flags"]]  # type: ignore[union-attr]
        return {
            "output": final_out,
            "mayek": mayek_out,
            "bengali": bengali_out,
            "units": results,
            "flags": all_flags,
        }

    def convert_script(self, text: str, target: str = "auto") -> dict[str, object]:
        detected = mayekscript.detect_script(text)
        converted, flags = mayekscript.convert(text, target=target)
        return {"detected": detected, "output": converted, "flags": flags}

    def close(self) -> None:
        self.memory.close()
        if self._reader_tmp is not None:
            self._reader_tmp.cleanup()


def _font_css() -> str:
    for p in (Path(".work/mayek.ttf"), Path("mayek.ttf")):
        if p.is_file():
            b64 = base64.b64encode(p.read_bytes()).decode("ascii")
            return (
                "@font-face{font-family:'MayekLocal';src:url(data:font/ttf;base64,"
                + b64
                + ") format('truetype');font-display:swap;}"
            )
    return ""


def build_html(token: str) -> bytes:
    font_face = _font_css()
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mayek AI · All-in-One Offline Desktop</title>
<style>
{font_face}
:root {{
  --bg:#0b1120; --panel:#111c33; --panel-2:#172542; --border:#2a3b5c;
  --text:#f8fafc; --muted:#cbd5e1; --accent:#38bdf8; --accent-2:#22c55e;
  --warn:#fbbf24; --danger:#f87171;
}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--text);font-family:system-ui,-apple-system,'Segoe UI','MayekLocal',sans-serif;line-height:1.5}}
header{{display:flex;align-items:center;justify-content:space-between;padding:14px 22px;background:var(--panel);border-bottom:1px solid var(--border)}}
.brand{{display:flex;align-items:center;gap:12px}}
.brand h1{{margin:0;font-size:18px;letter-spacing:.3px;color:#f8fafc}}
.badge{{font-size:12px;padding:3px 9px;border-radius:999px;background:#1e3a5f;color:#e0f2fe;border:1px solid #38bdf8}}
.tabs{{display:flex;gap:8px;padding:12px 22px 0;background:var(--panel);border-bottom:1px solid var(--border)}}
.tab{{background:transparent;color:var(--muted);border:none;border-bottom:2px solid transparent;padding:10px 14px;cursor:pointer;font-size:14px;font-weight:600}}
.tab.active{{color:#f8fafc;border-bottom-color:var(--accent)}}
main{{max-width:1180px;margin:0 auto;padding:20px 22px}}
.pane{{display:none}} .pane.active{{display:block}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
@media(max-width:860px){{.grid{{grid-template-columns:1fr}}}}
.card{{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:16px}}
label{{display:block;font-size:13px;font-weight:600;color:var(--muted);margin-bottom:6px}}
textarea,input,select{{width:100%;background:var(--panel-2);color:#f8fafc;border:1px solid var(--border);border-radius:8px;padding:11px 12px;font-size:15px;font-family:inherit}}
textarea{{min-height:190px;resize:vertical}}
.mayek{{font-family:'MayekLocal','Noto Sans Meetei Mayek',system-ui,sans-serif;font-size:17px;line-height:1.7}}
.row{{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-top:12px}}
button.primary{{background:var(--accent);color:#082f49;border:none;border-radius:8px;padding:10px 18px;font-weight:700;cursor:pointer;font-size:14px}}
button.secondary{{background:var(--panel-2);color:#f8fafc;border:1px solid var(--border);border-radius:8px;padding:9px 14px;font-weight:600;cursor:pointer;font-size:13px}}
button.primary:disabled{{opacity:.5;cursor:wait}}
.status{{margin-top:10px;font-size:13px;color:var(--muted)}}
.flags{{margin-top:10px;display:flex;flex-wrap:wrap;gap:6px}}
.flag{{font-size:12px;padding:3px 9px;border-radius:6px;background:#422006;color:#fde68a;border:1px solid #d97706}}
.ok{{background:#052e16;color:#bbf7d0;border:1px solid #22c55e}}
table{{width:100%;border-collapse:collapse;margin-top:12px}}
th,td{{text-align:left;padding:9px 10px;border-bottom:1px solid var(--border);font-size:14px;color:#f1f5f9}}
th{{color:var(--muted);font-size:12px;text-transform:uppercase}}
</style>
</head>
<body>
<header>
  <div class="brand">
    <h1>Mayek AI · All-in-One Desktop</h1>
    <span class="badge" id="statusBadge">Offline Ready</span>
  </div>
  <div style="font-size:12px;color:#cbd5e1">IndicTrans2-200M · MayekGraph · Context Pack · MayekScript</div>
</header>
<nav class="tabs">
  <button class="tab active" data-tab="translate">Translate</button>
  <button class="tab" data-tab="script">Mayek ↔ Bengali</button>
  <button class="tab" data-tab="document">Document (.txt)</button>
  <button class="tab" data-tab="memory">Teach & Memory</button>
</nav>
<main>
  <section id="tab-translate" class="pane active">
    <div class="grid">
      <div class="card">
        <label for="enInput">English Input</label>
        <textarea id="enInput" placeholder="Enter English sentences or paragraphs..."></textarea>
        <div class="row">
          <button class="primary" id="btnTranslate">Translate (Ctrl+Enter)</button>
          <select id="outScript" style="width:auto">
            <option value="mayek">Output: Meitei Mayek</option>
            <option value="bengali">Output: Bengali Script</option>
          </select>
          <label style="display:flex;align-items:center;gap:6px;margin:0"><input type="checkbox" id="chkMemory" checked style="width:auto"> Use Memory</label>
          <label style="display:flex;align-items:center;gap:6px;margin:0"><input type="checkbox" id="chkGraph" checked style="width:auto"> MayekGraph Check</label>
        </div>
        <div class="status" id="txStatus">First translation loads the local offline model (~3–5 seconds).</div>
      </div>
      <div class="card">
        <label for="mniOutput">Manipuri Translation</label>
        <textarea id="mniOutput" class="mayek" readonly placeholder="Translation appears here..."></textarea>
        <div class="row">
          <button class="secondary" id="btnCopy">Copy Output</button>
          <button class="secondary" id="btnSendTeach">Edit & Teach Correction</button>
        </div>
        <div id="altScript" class="status mayek"></div>
        <div id="txFlags" class="flags"></div>
      </div>
    </div>
  </section>

  <section id="tab-script" class="pane">
    <div class="grid">
      <div class="card">
        <label for="scInput">Meitei Mayek or Bengali-Script Manipuri</label>
        <textarea id="scInput" class="mayek" placeholder="Paste Meitei Mayek (ꯃꯩꯇꯩ ꯃꯌꯦꯛ) or Bengali script (মৈতৈ ময়েক)..."></textarea>
        <div class="row">
          <button class="primary" id="btnConvert">Convert</button>
          <select id="scTarget" style="width:auto">
            <option value="auto">Auto-detect & Convert</option>
            <option value="mayek">To Meitei Mayek</option>
            <option value="bengali">To Bengali Script</option>
            <option value="swap">Swap Script</option>
          </select>
        </div>
      </div>
      <div class="card">
        <label for="scOutput">Converted Script</label>
        <textarea id="scOutput" class="mayek" readonly></textarea>
        <div class="row">
          <button class="secondary" id="btnCopyScript">Copy Converted</button>
        </div>
        <div id="scStatus" class="status"></div>
      </div>
    </div>
  </section>

  <section id="tab-document" class="pane">
    <div class="card">
      <label for="docFile">Translate a UTF-8 English Text File (.txt) Offline</label>
      <div class="row">
        <input type="file" id="docFile" accept=".txt,text/plain" style="max-width:380px">
        <button class="primary" id="btnRunDoc">Translate File</button>
        <button class="secondary" id="btnDownloadDoc" disabled>Download .mayek.txt</button>
        <button class="secondary" id="btnDownloadLog" disabled>Download .review.jsonl</button>
      </div>
      <div id="docStatus" class="status">Select a UTF-8 .txt file to translate locally.</div>
      <textarea id="docPreview" class="mayek" readonly style="margin-top:12px;min-height:240px"></textarea>
    </div>
  </section>

  <section id="tab-memory" class="pane">
    <div class="card">
      <label>Teach Mayek a Preferred Translation (Instant Offline Recall)</label>
      <div class="grid">
        <div>
          <label for="teachEn">English Sentence</label>
          <input id="teachEn" placeholder="e.g. Where are you going?">
        </div>
        <div>
          <label for="teachMni">Preferred Meitei Mayek</label>
          <input id="teachMni" class="mayek" placeholder="e.g. ꯅꯪ ꯀꯗꯥꯏꯗ ꯆꯠꯀꯗꯒꯦ?">
        </div>
      </div>
      <div class="row">
        <button class="primary" id="btnSaveMemory">Save to Memory</button>
        <input id="searchMem" placeholder="Search saved corrections..." style="max-width:280px">
      </div>
      <div id="memStatus" class="status"></div>
      <table>
        <thead><tr><th>English</th><th>Meitei Mayek</th><th>Action</th></tr></thead>
        <tbody id="memRows"></tbody>
      </table>
    </div>
  </section>
</main>
<footer style="max-width:1180px;margin:24px auto 28px;padding:14px 22px;border-top:1px solid var(--border);display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;font-size:13px;color:#cbd5e1">
  <div><strong style="color:#f8fafc">Author:</strong> SB LUWANG &nbsp;·&nbsp; <strong style="color:#f8fafc">Company:</strong> OMEGA OFFSET PRINTERS</div>
  <div>
    <a href="https://omegaoffsetprinters.in" target="_blank" rel="noopener" style="color:#38bdf8;text-decoration:none">omegaoffsetprinters.in</a>
    &nbsp;·&nbsp; <a href="mailto:mail@omegaoffsetprinters.com" style="color:#38bdf8;text-decoration:none">mail@omegaoffsetprinters.com</a>
    &nbsp;·&nbsp; <span>+91-9774991814</span>
  </div>
</footer>
<script>
const TOKEN = {json.dumps(token)};
async function api(path, body) {{
  const res = await fetch(path, {{
    method: body === undefined ? 'GET' : 'POST',
    headers: {{'Content-Type': 'application/json', 'X-Mayek-Token': TOKEN}},
    body: body === undefined ? undefined : JSON.stringify(body),
  }});
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || 'Request failed');
  return data;
}}

document.querySelectorAll('.tab').forEach(btn => btn.onclick = () => {{
  document.querySelectorAll('.tab,.pane').forEach(el => el.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
  if (btn.dataset.tab === 'memory') loadMemory();
}});

async function doTranslate() {{
  const text = document.getElementById('enInput').value.trim();
  if (!text) return;
  const btn = document.getElementById('btnTranslate');
  btn.disabled = true;
  document.getElementById('txStatus').textContent = 'Translating offline...';
  try {{
    const script = document.getElementById('outScript').value;
    const data = await api('/api/translate', {{
      text, script,
      use_memory: document.getElementById('chkMemory').checked,
      check_graph: document.getElementById('chkGraph').checked,
    }});
    document.getElementById('mniOutput').value = data.output;
    document.getElementById('altScript').textContent = script === 'mayek'
      ? ('Bengali script: ' + data.bengali)
      : ('Meitei Mayek: ' + data.mayek);
    const flagsBox = document.getElementById('txFlags');
    flagsBox.innerHTML = '';
    if (!data.flags.length) {{
      flagsBox.innerHTML = '<span class="flag ok">No MayekGraph / MayekVerify warnings</span>';
    }} else {{
      data.flags.forEach(f => {{
        const s = document.createElement('span');
        s.className = 'flag'; s.textContent = f; flagsBox.appendChild(s);
      }});
    }}
    document.getElementById('txStatus').textContent = `Translated ${{data.units.length}} sentence(s) offline.`;
  }} catch (e) {{
    document.getElementById('txStatus').textContent = 'Error: ' + e.message;
  }} finally {{ btn.disabled = false; }}
}}
document.getElementById('btnTranslate').onclick = doTranslate;
document.getElementById('enInput').addEventListener('keydown', e => {{ if (e.ctrlKey && e.key === 'Enter') doTranslate(); }});
document.getElementById('btnCopy').onclick = () => navigator.clipboard.writeText(document.getElementById('mniOutput').value);
document.getElementById('btnSendTeach').onclick = () => {{
  document.getElementById('teachEn').value = document.getElementById('enInput').value.trim();
  document.getElementById('teachMni').value = document.getElementById('mniOutput').value.trim();
  document.querySelector('[data-tab="memory"]').click();
}};

document.getElementById('btnConvert').onclick = async () => {{
  const text = document.getElementById('scInput').value;
  const target = document.getElementById('scTarget').value;
  const data = await api('/api/script', {{text, target}});
  document.getElementById('scOutput').value = data.output;
  document.getElementById('scStatus').textContent = `Detected: ${{data.detected}}${{data.flags.length ? ' · Flags: ' + data.flags.join(', ') : ' · Clean'}}`;
}};
document.getElementById('btnCopyScript').onclick = () => navigator.clipboard.writeText(document.getElementById('scOutput').value);

let lastDocOut = '', lastDocLog = '', lastDocName = 'document';
document.getElementById('btnRunDoc').onclick = async () => {{
  const file = document.getElementById('docFile').files[0];
  if (!file) return;
  lastDocName = file.name.replace(/\\.txt$/i, '');
  const text = await file.text();
  document.getElementById('docStatus').textContent = 'Translating document offline...';
  const data = await api('/api/translate', {{text, script: 'mayek', use_memory: true, check_graph: true}});
  lastDocOut = data.units.map(u => u.mni).join('\\n');
  lastDocLog = data.units.map(u => JSON.stringify(u)).join('\\n') + '\\n';
  document.getElementById('docPreview').value = lastDocOut;
  document.getElementById('btnDownloadDoc').disabled = false;
  document.getElementById('btnDownloadLog').disabled = false;
  document.getElementById('docStatus').textContent = `Done: ${{data.units.length}} sentences, ${{data.flags.length}} review flag(s).`;
}};
function downloadBlob(name, content) {{
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([content], {{type: 'text/plain;charset=utf-8'}}));
  a.download = name; a.click();
}}
document.getElementById('btnDownloadDoc').onclick = () => downloadBlob(lastDocName + '.mayek.txt', lastDocOut);
document.getElementById('btnDownloadLog').onclick = () => downloadBlob(lastDocName + '.review.jsonl', lastDocLog);

async function loadMemory() {{
  const q = document.getElementById('searchMem').value || '';
  const data = await api('/api/memory?q=' + encodeURIComponent(q));
  const tbody = document.getElementById('memRows');
  tbody.innerHTML = '';
  data.items.forEach(row => {{
    const tr = document.createElement('tr');
    tr.innerHTML = `<td></td><td class="mayek"></td><td><button class="secondary">Delete</button></td>`;
    tr.children[0].textContent = row.en;
    tr.children[1].textContent = row.mni;
    tr.children[2].firstChild.onclick = async () => {{
      await api('/api/memory/delete', {{en: row.en}});
      loadMemory();
    }};
    tbody.appendChild(tr);
  }});
}}
document.getElementById('btnSaveMemory').onclick = async () => {{
  try {{
    await api('/api/memory', {{
      en: document.getElementById('teachEn').value,
      mni: document.getElementById('teachMni').value,
    }});
    document.getElementById('memStatus').textContent = 'Saved to local correction memory.';
    loadMemory();
  }} catch (e) {{
    document.getElementById('memStatus').textContent = 'Error: ' + e.message;
  }}
}};
document.getElementById('searchMem').oninput = loadMemory;

api('/api/status').then(s => {{
  const parts = [];
  if (s.reader_ready) parts.push('200M Reader');
  if (s.context_pack_ready) parts.push('Context Pack');
  if (s.mayekgraph_ready) parts.push('MayekGraph');
  document.getElementById('statusBadge').textContent = parts.join(' · ') || 'Offline Ready';
}}).catch(() => {{}});
</script>
</body>
</html>"""
    return page.encode("utf-8")


def make_server(engine: DesktopEngine, port: int = 0) -> tuple[ThreadingHTTPServer, str]:
    token = secrets.token_urlsafe(24)
    html_bytes = build_html(token)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def _send_json(self, code: int, payload: dict[str, object]) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _auth_ok(self) -> bool:
            return self.headers.get("X-Mayek-Token") == token

        def do_GET(self) -> None:
            if self.path == "/" or self.path.startswith("/?"):
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html_bytes)))
                self.end_headers()
                self.wfile.write(html_bytes)
                return
            if not self._auth_ok():
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid session token"})
                return
            if self.path == "/api/status":
                self._send_json(HTTPStatus.OK, engine.status())
                return
            if self.path.startswith("/api/memory"):
                from urllib.parse import parse_qs, urlparse

                q = parse_qs(urlparse(self.path).query).get("q", [""])[0]
                self._send_json(HTTPStatus.OK, {"items": engine.memory.list_items(q)})
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

        def do_POST(self) -> None:
            if not self._auth_ok():
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid session token"})
                return
            length = int(self.headers.get("Content-Length", "0"))
            if length > 2_000_000:
                self._send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "Payload too large"})
                return
            try:
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                if self.path == "/api/translate":
                    res = engine.translate_text(
                        str(data.get("text", "")),
                        script=str(data.get("script", "mayek")),
                        use_memory=bool(data.get("use_memory", True)),
                        check_graph=bool(data.get("check_graph", True)),
                    )
                    self._send_json(HTTPStatus.OK, res)
                elif self.path == "/api/script":
                    res = engine.convert_script(
                        str(data.get("text", "")),
                        target=str(data.get("target", "auto")),
                    )
                    self._send_json(HTTPStatus.OK, res)
                elif self.path == "/api/memory":
                    saved = engine.memory.save(str(data.get("en", "")), str(data.get("mni", "")))
                    self._send_json(HTTPStatus.OK, saved)
                elif self.path == "/api/memory/delete":
                    ok = engine.memory.delete(str(data.get("en", "")))
                    self._send_json(HTTPStatus.OK, {"deleted": ok})
                else:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            except ValueError as e:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(e)})
            except Exception as e:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(e)})

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    return server, token


def open_app_window(url: str) -> None:
    if sys.platform == "win32":
        for exe in (
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        ):
            if os.path.isfile(exe):
                subprocess.Popen([exe, f"--app={url}"])
                return
    webbrowser.open(url)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reader", type=Path, default=Path(".work/reader"))
    ap.add_argument("--graph", type=Path, default=Path(".work/mayekgraph.sqlite"))
    ap.add_argument("--context-pack", type=Path, default=Path(".work/context"))
    ap.add_argument("--memory", type=Path, default=Path(".work/personal/desktop_memory.sqlite"))
    ap.add_argument("--delta", type=Path, default=None)
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()

    engine = DesktopEngine(
        reader_dir=args.reader,
        graph_db=args.graph,
        context_dir=args.context_pack,
        memory_db=args.memory,
        delta=args.delta,
    )
    server, _ = make_server(engine, port=args.port)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"Mayek AI Desktop running offline at {url} (Press Ctrl+C to quit)", flush=True)
    if not args.no_browser:
        open_app_window(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        engine.close()


if __name__ == "__main__":
    main()
