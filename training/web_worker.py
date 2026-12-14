"""Single-writer durable discovery queue inside the MayekLearn graph."""

import json, time, os, re
from difflib import SequenceMatcher
from urllib.parse import urlsplit
from mayekgraph.store import Graph, key, digest
import mayeklearn
import web_sources as web
import mayekbrowser

SCHEMA = """
pragma journal_mode=WAL;
create table if not exists mw_pages(url text primary key,title,engine,retrieved,records,origin,licence,kind);
create table if not exists mw_state(k text primary key,v);
insert or ignore into mw_state values('mode','running');
create table if not exists mw_job(id text primary key,kind,body,due,attempt default 0);
create table if not exists mw_fact(id text primary key,en,body,status,stage,node,ack,batch);
create table if not exists mw_dataset(version integer primary key,record_id,action,body,created);
create trigger if not exists mw_snapshot after update of ack on mw_fact
when old.ack is null and new.ack is not null and json_extract(new.body,'$.training')
begin
 insert into mw_dataset(record_id,action,body,created) values(new.id,'add',new.body,unixepoch());
end;
create trigger if not exists mw_withdraw after update of status on mw_fact
when old.status='verified' and new.status!='verified' and old.ack is not null and json_extract(old.body,'$.training')
begin
 insert into mw_dataset(record_id,action,body,created) values(new.id,'withdraw',new.body,unixepoch());
end;
create index if not exists mw_en on mw_fact(en);
create table if not exists mw_log(at,event,detail);
create index if not exists mw_event on mw_log(event,at);
"""


class Worker:
    def __init__(self, path, c):
        self.path, self.c = path, c
        self.browser = mayekbrowser.Pool(c["browser"]) if "browser" in c else None
        if not 0 <= c.get("threshold", 0) <= 1000 or c.get("price_micros", 1) <= 0:
            raise ValueError("Invalid batch size or request cost")
        for source in c.get("sources", []):
            if not web.policy("https://" + source["host"] + source["prefix"], [source]):
                raise ValueError("Invalid publisher configuration")
        self.g = Graph(path, create=not path.exists(), write=True)
        self.db = self.g.db
        self.db.executescript(SCHEMA)
        self.db.execute("pragma busy_timeout=5000")

    def one(self, sql, *args):
        row = self.db.execute(sql, args).fetchone()
        return row[0] if row else None

    def get(self, k):
        return self.one("select v from mw_state where k=?", k)

    def put(self, k, v):
        self.db.execute("insert or replace into mw_state values(?,?)", (k, v))

    def log(self, event, detail):
        self.db.execute(
            "insert into mw_log values(?,?,?)", (time.time(), event, detail)
        )
        print(json.dumps(dict(event=event, detail=detail)), flush=True)

    def enqueue(self, kind, obj, ident):
        self.db.execute(
            "insert or ignore into mw_job(id,kind,body,due) values(?,?,?,0)",
            (kind + ident, kind, json.dumps(obj)),
        )

    def generate(self):
        n = self.get("round") or 0
        counts = dict(
            self.db.execute(
                "select stage,count(*) from mw_fact where status='verified' group by stage"
            )
        )
        level = min(10, 1 + n // 10)
        stage = (
            level
            if n % 2 == 0
            else min(range(1, level + 1), key=lambda i: counts.get(i, 0))
        )
        topic = web.TOPICS[n % len(web.TOPICS)]
        if n % 3 == 1:
            gap = self.one(
                "select en from mw_fact where status='pending' and length(en)<60 order by random() limit 1"
            )
            if (
                gap
                and not mayekbrowser.INJECTION.search(gap)
                and re.fullmatch("[a-z '?]+", gap)
            ):
                topic = gap
        if n % 3 == 2:
            errors = [
                json.loads(r[0]).get("category")
                for r in self.db.execute(
                    "select attrs from node where kind='error' order by rowid desc limit 50"
                )
            ]
            if errors:
                topic = max(errors, key=errors.count)
        if self.get("evaluation") and n % 5 == 4:
            scores = json.loads(self.get("evaluation"))["after"]
            weakest = min(["translation", "grammar", "context"], key=scores.get)
            topic = {
                "translation": "English Meitei translations",
                "grammar": "grammar agreement and tense",
                "context": "contextual meaning and ambiguous words",
            }[weakest]
        sites = sorted(self.c["sources"], key=lambda s: s.get("priority", 5))
        site = sites[n % len(sites)]["host"]
        if n % 3 == 1 and gap and topic == gap:
            original = json.loads(
                self.one(
                    "select body from mw_fact where en=? and status='pending'", gap
                )
            )
            site = next(
                (s["host"] for s in sites if s["publisher"] != original["publisher"]),
                site,
            )
        q = (
            f"site:{site} {['Manipuri','Meitei','Meiteilon'][n//len(web.TOPICS)%3]} {web.STAGES[stage-1]} {topic} "
            + ["examples", "English translation", "usage", "dictionary"][n // 7 % 4]
        )
        self.put("round", n + 1)
        if not self.one(
            "select 1 from mw_log where event='search' and at>? and detail=?",
            time.time() - 86400,
            q,
        ):
            self.enqueue("search", dict(query=q, stage=stage), str(n))

    def record(self, r):
        flags = web.issues(r)
        en = key(r["en"])
        rid = digest([en, r["mni"], r["context"]])
        r.update(
            id=rid,
            flags=flags,
            verification="rejected" if flags == ["invalid"] else "pending",
            confidence=0 if flags else 0.5,
            training=False,
        )
        if flags and flags != ["invalid"]:
            r["verification"] = "quarantine"
        old = self.one("select body from mw_fact where id=?", rid)
        if old:
            a = json.loads(old)
            if (
                a["publisher"] == r["publisher"]
                or urlsplit(a["url"]).hostname == urlsplit(r["url"]).hostname
                or a["verification"] != "pending"
                or flags
            ):
                self.log("duplicate", rid)
                return
            if any(
                key(a[k]) != key(r[k])
                for k in ("roman", "bengali", "grammar", "example")
            ):
                a.update(verification="quarantine", flags=["variant disagreement"])
            else:
                a.update(
                    verification="verified",
                    confidence=0.96,
                    training=not a["context"]
                    and len(en.split()) >= 2
                    and len(en) < 240
                    and all(b["licence"] == "CC0-1.0" for b in (a, r)),
                )
                self.enqueue("deliver", dict(id=rid), rid)
            a["corroboration"] = r
            self.db.execute(
                "update mw_fact set status=?,body=? where id=?",
                (a["verification"], json.dumps(a), rid),
            )
            return
        if not flags:
            for other, body, node in self.db.execute(
                "select id,body,node from mw_fact where en=? and status!='rejected'",
                (en,),
            ).fetchall():
                a = json.loads(body)
                if a["context"] != r["context"] or not a["mni"]:
                    continue
                for b in (a, r):
                    b.update(
                        verification="quarantine",
                        training=False,
                        confidence=0.2,
                        flags=["conflict"],
                    )
                self.db.execute(
                    "update mw_fact set status='quarantine',body=? where id=?",
                    (json.dumps(a), other),
                )
                self.db.execute("delete from mw_job where id=?", ("deliver" + other,))
                if node:
                    self.db.execute(
                        "update node set status='candidate',confidence=0.2 where id=? and status='supplied'",
                        (node,),
                    )
                    self.g.changed()
            if len(en) > 25:
                for x, b in self.db.execute(
                    "select en,body from mw_fact where en between ? and ? and status in ('pending','verified')",
                    (en[:6], en[:6] + "￿"),
                ):
                    if (
                        x != en
                        and json.loads(b)["mni"] == r["mni"]
                        and SequenceMatcher(None, x, en).ratio() > 0.96
                    ):
                        self.log("duplicate", rid)
                        return
        self.db.execute(
            "insert into mw_fact values(?,?,?,?,?,null,null,null)",
            (rid, en, json.dumps(r), r["verification"], r["stage"]),
        )

    def used(self):
        return self.one(
            "select count(*) from mw_log where event='search' and at>=?",
            int(time.time() // 86400) * 86400,
        )

    def discover(self, url, j, label=""):
        s = web.policy(url, self.c["sources"])
        if not s or time.time() - (self.get(url) or 0) < 86400:
            return
        if self.one("select count(*) from mw_job where kind='page'") >= 100:
            return
        hint = (label + " " + url).lower()
        kind = next(
            (
                k
                for k in (
                    "dictionary",
                    "journal",
                    "paper",
                    "research",
                    "lesson",
                    "education",
                    "publication",
                    "grammar",
                )
                if k in hint
            ),
            "language",
        )
        if url.lower().endswith(".pdf"):
            self.db.execute(
                "insert or ignore into mw_pages values(?,?,?,?,?,?,?,?)",
                (
                    url,
                    label[:160],
                    "reference",
                    time.time(),
                    0,
                    j.get("origin"),
                    s["licence"],
                    "paper",
                ),
            )
            return
        self.enqueue("page", dict(j, url=url, kind=kind), url)

    def ingest(self, j, s, result):
        url = j["url"]
        t = result["retrieved"]
        for r in result["rows"]:
            r.update(
                j,
                publisher=s["publisher"],
                licence=s["licence"],
                rights_url=s["rights_url"],
                retrieved=t,
                engine=result["engine"],
            )
            self.record(r)
        self.put(url, t)
        self.db.execute(
            "insert or replace into mw_pages values(?,?,?,?,?,?,?,?)",
            (
                url,
                result["title"],
                result["engine"],
                t,
                len(result["rows"]),
                j.get("origin"),
                s["licence"],
                j.get("kind", "language"),
            ),
        )
        if j.get("depth", 0) < self.c.get("browser", {}).get("depth", 2):
            for link, label in list(result["links"].items())[:12]:
                self.discover(
                    link,
                    dict(
                        stage=j["stage"],
                        query=j["query"],
                        depth=j.get("depth", 0) + 1,
                        origin=url,
                    ),
                    label,
                )
        self.log("acquired", result["engine"] + " " + url)

    def tick(self):
        now = time.time()
        self.put("heartbeat", now)
        pool = self.browser
        if pool:
            status = pool.status()
            if any(task["seconds"] > 540 for task in status["active"]):
                # Let the supervisor reclaim blocked DNS or network threads.
                os._exit(75)
            self.put("browser", json.dumps(status))
        self.db.commit()
        if self.get("mode") != "running":
            return
        c = self.c
        ready = bool(
            c.get("sources") and c.get("cx") and os.getenv("GOOGLE_SEARCH_KEY")
        )
        if (
            ready
            and now >= (self.get("next") or 0)
            and not self.one("select 1 from mw_job where kind='search'")
            and self.one("select count(*) from mw_job") < 100
        ):
            self.generate()
        can = (
            ready
            and now >= (self.get("next") or 0)
            and self.used()
            < min(c["daily"], c["budget_micros"] // max(1, c["price_micros"]))
        )
        ready_id = (
            next((i for i, (_, _, f) in pool.running.items() if f.done()), None)
            if pool
            else None
        )
        if ready_id:
            job = self.db.execute(
                "select * from mw_job where id=?", (ready_id,)
            ).fetchone()
        else:
            job = self.db.execute(
                "select * from mw_job where due<=? and (kind='deliver' or (kind='search' and ?)) order by kind,rowid limit 1",
                (now, can),
            ).fetchone()
            if (
                not job
                and now >= (self.get("fetch") or 0)
                and (not pool or len(pool.running) < pool.limit)
            ):
                for candidate in self.db.execute(
                    "select * from mw_job where kind='page' and due<=? order by rowid",
                    (now,),
                ):
                    host = urlsplit(json.loads(candidate["body"])["url"]).netloc
                    if pool and (
                        any(
                            urlsplit(link).netloc == host
                            for link, _, _ in pool.running.values()
                        )
                        or now < (self.get("host:" + host) or 0)
                    ):
                        continue
                    job = candidate
                    break
        self.put("configured", int(ready))
        self.db.commit()
        if not job:
            return
        i, k, body, _, attempt = job
        j = json.loads(body)
        try:
            if k == "search":
                self.put("query", j["query"])
                self.put("next", now + max(10, c["interval"]))
                self.log("search", j["query"])
                self.db.commit()
                results = list(
                    web.google(j["query"], os.environ["GOOGLE_SEARCH_KEY"], c["cx"])
                )
                for url, summary in sorted(
                    results, key=lambda item: not mayekbrowser.RESOURCE.search(item[1])
                ):
                    self.discover(url, j, summary)
            elif k == "page":
                url = j["url"]
                host = urlsplit(url).netloc
                s = web.policy(url, c["sources"])
                if not s:
                    raise PermissionError()
                if pool:
                    if not ready_id:
                        self.put(
                            "host:" + host, now + max(65, c.get("fetch_interval", 65))
                        )
                        self.db.execute(
                            "update mw_job set due=? where id=?", (now + 300, i)
                        )
                        self.db.commit()
                        pool.start(i, j, s)
                        return
                    self.put("host:" + host, now + max(65, c.get("fetch_interval", 65)))
                    self.db.commit()
                    result = pool.finish(i)
                else:
                    self.put("fetch", now + max(65, c.get("fetch_interval", 65)))
                    self.db.commit()
                    result = mayekbrowser.acquire(j, s, {}, lambda name: None)
                self.ingest(j, s, result)
            else:
                r = json.loads(self.one("select body from mw_fact where id=?", j["id"]))
                node = mayeklearn.receive_web(self.g, r)
                if not node:
                    raise RuntimeError()
                self.db.execute(
                    "update mw_fact set node=?,ack=? where id=?",
                    (node, time.time(), r["id"]),
                )
                self.log("ack", node)
            self.db.execute("delete from mw_job where id=?", (i,))
        except Exception as exc:
            self.db.rollback()
            self.log("error", k + " " + type(exc).__name__)
            delay = min(86400, 60 * 2 ** min(attempt, 11))
            if k == "page" and isinstance(exc, PermissionError):
                self.put(j["url"], time.time())
            if hasattr(exc, "retry_after"):
                self.put(
                    "next" if k == "search" else "fetch",
                    time.time() + max(delay, exc.retry_after),
                )
            if k != "deliver" and (isinstance(exc, PermissionError) or attempt >= 6):
                self.db.execute("delete from mw_job where id=?", (i,))
            else:
                self.db.execute(
                    "update mw_job set due=?,attempt=attempt+1 where id=?",
                    (time.time() + delay, i),
                )
        self.db.commit()
