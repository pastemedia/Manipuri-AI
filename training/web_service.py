import fcntl, hmac, json, os, socket, sqlite3, subprocess, sys, threading, time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from web_worker import Worker


def stats(db, c):
    state = dict(db.execute("select * from mw_state"))
    today = db.execute(
        "select count(*) from mw_log where event='search' and at>=?",
        (int(time.time() // 86400) * 86400,),
    ).fetchone()[0]
    out = dict(
        online=time.time() - state.get("heartbeat", 0) < 150,
        mode=state["mode"],
        configured=bool(state.get("configured")),
        query=state.get("query"),
        requests_today=today,
        daily_limit=c["daily"],
        estimated_cost_usd=today * c["price_micros"] / 1e6,
        rounds=state.get("round", 0),
        evaluation=json.loads(state.get("evaluation", "null")),
    )
    out.update(
        dict(
            db.execute(
                """select count(*) total,count(ack) transferred,max(ack) last_ingestion,count(case when status='verified' and json_extract(body,'$.training') then 1 end) training_ready from mw_fact"""
            ).fetchone()
        )
    )
    for name, sql in dict(
        validation="select status,count(*) from mw_fact group by status",
        categories="select value,count(*) from mw_fact,json_each(body,'$.categories') group by value",
        progress="select stage,count(*) from mw_fact where status='verified' group by stage",
        queue="select kind,count(*) from mw_job group by kind",
    ).items():
        out[name] = dict(db.execute(sql))
    out["duplicates"] = db.execute(
        "select count(*) from mw_log where event='duplicate'"
    ).fetchone()[0]
    out["errors"] = [
        tuple(r)
        for r in db.execute(
            "select at,detail from mw_log where event='error' order by at desc limit 10"
        )
    ]
    out["browser"] = json.loads(state.get("browser", "null"))
    out["failures"] = db.execute(
        "select count(*) from mw_log where event='error'"
    ).fetchone()[0]
    out["pages"] = [
        dict(r)
        for r in db.execute("select * from mw_pages order by retrieved desc limit 12")
    ]
    out["knowledge"] = [
        dict(r)
        for r in db.execute(
            "select en,json_extract(body,'$.mni') as mayek,status from mw_fact order by rowid desc limit 10"
        )
    ]
    return out


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            return self.reply(
                200,
                Path(__file__).with_name("web_live.html").read_bytes(),
                "text/html; charset=utf-8",
            )
        with sqlite3.connect(self.server.path) as db:
            db.row_factory = sqlite3.Row
            info = stats(db, self.server.config)
        if self.path == "/health":
            return self.reply(
                200 if info["online"] else 503,
                json.dumps(
                    {k: info[k] for k in ("online", "mode", "configured")}
                ).encode(),
            )
        if not self.auth():
            return
        self.reply(200, json.dumps(info).encode())

    def auth(self):
        token = os.getenv("MAYEK_ADMIN_TOKEN", "")
        if len(token) >= 24 and hmac.compare_digest(
            self.headers.get("Authorization", "").encode(), ("Bearer " + token).encode()
        ):
            return True
        self.reply(403, b"{}")
        return False

    def do_POST(self):
        if not self.auth():
            return
        mode = {
            "/start": "running",
            "/pause": "paused",
            "/resume": "running",
            "/stop": "stopped",
        }.get(self.path)
        if not mode:
            return self.reply(404, b"{}")
        with sqlite3.connect(self.server.path) as db:
            db.execute("update mw_state set v=? where k='mode'", (mode,))
        self.reply(200, b"{}")


def serve(root, config):
    os.umask(0o077)
    root.mkdir(parents=True, exist_ok=True)
    lock = (root / "worker.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    c = json.loads(config.read_text())
    w = Worker(root / "learning.sqlite", c)
    server = ThreadingHTTPServer(("127.0.0.1", c.get("port", 8877)), Handler)
    server.path = w.path
    server.config = c
    threading.Thread(target=server.serve_forever, daemon=True).start()
    child = None
    while True:
        w.tick()
        if child and w.get("mode") == "stopped" and child.poll() is None:
            child.terminate()
        if os.getenv("NOTIFY_SOCKET"):
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
                sock.sendto(
                    b"WATCHDOG=1", os.environ["NOTIFY_SOCKET"].replace("@", "\0", 1)
                )
        day = int(time.time() // 86400)
        if w.get("backup") != day:
            with sqlite3.connect(root / f"backup-{day%7}.sqlite") as dest:
                w.db.backup(dest)
            w.put("backup", day)
        if child and child.poll() is not None:
            if child.returncode:
                w.log("error", "batch failed")
            child = None
        if (
            not child
            and c.get("threshold", 0) > 0
            and w.get("mode") == "running"
            and time.time() > (w.get("check") or 0)
        ):
            w.put("check", time.time() + 3600)
            if (
                w.one(
                    "select count(*) from mw_fact where ack is not null and status='verified' and batch is null and json_extract(body,'$.training')"
                )
                >= c["threshold"]
            ):
                child = subprocess.Popen(
                    [
                        sys.executable,
                        str(Path(__file__).with_name("web_batch.py")),
                        str(w.path),
                        str(config),
                    ],
                    env={
                        k: v
                        for k, v in os.environ.items()
                        if k
                        not in (
                            "GOOGLE_SEARCH_KEY",
                            "MAYEK_ADMIN_TOKEN",
                            "NOTIFY_SOCKET",
                        )
                    },
                )
        w.db.commit()
        time.sleep(3)


if __name__ == "__main__":
    serve(*map(Path, sys.argv[1:]))
