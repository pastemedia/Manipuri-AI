# MayekWeb continuous learning

The worker uses the same SQLite database as MayekLearn. Run one worker per state directory on a persistent Linux host. The browser can be closed. A disposable cloud task does not guarantee uptime.

## Installation

Use a dedicated unprivileged account named `mayek`, a checkout at `/opt/Manipuri-AI` and Python 3.11 or later. From the checkout run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r training/requirements-learn.txt
# For weight updates also install the reader training dependencies.
.venv/bin/python -m pip install -r training/requirements-adapt.txt
sudo install -d -m 0750 -g mayek /etc/mayekweb
sudo install -m 0640 -g mayek deploy/web.json /etc/mayekweb/web.json
sudo install -m 0600 /dev/null /etc/mayekweb/credentials
sudoedit /etc/mayekweb/credentials
sudoedit /etc/mayekweb/web.json
sudo install -m 0644 deploy/mayekweb.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now mayekweb
sudo journalctl -u mayekweb -f
```

Run the install steps once. Reinstalling the empty credentials file erases saved secrets. Configure `GOOGLE_SEARCH_KEY` and `MAYEK_ADMIN_TOKEN` as separate NAME=value lines. Use a restricted Google API key and a random 32-byte admin token. Do not commit either. Set `cx` to the Programmable Search Engine ID. Confirm your account has [Custom Search JSON API access](https://developers.google.com/custom-search/v1/overview) and permission for this use. The product is closed to new customers and existing customers must migrate by January 1, 2027. This adapter requires replacement when entitlement ends. No browser fallback or challenge bypass.

Set `daily`, `price_micros` and `budget_micros` using actual plan limits in requests and millionths of USD. The sample values are illustrative. UTC accounting charges the configured estimate before each attempt including retries. Set provider-side quotas too. Intervals are in seconds. The default config makes no searches. Restart after changes.

Each entry of `sources` must describe a vetted public HTTPS path containing Manipuri material. Example schema only

```json
{"host":"dictionary.example","prefix":"/meitei/","publisher":"institution-a","rights_url":"https://dictionary.example/terms","licence":"CC0-1.0","priority":1,"permitted":true}
```

Check terms for automated access, reuse and training before enabling a path. Use lower priority numbers first for dictionaries, universities and native publishers. Assign mirrors and syndicated content to the same publisher. Only allow trusted public domains and restrict outbound traffic at the host firewall. Never allow user-controlled domains, internal addresses or mixed-rights paths. At least two independent publishers on different hosts must agree. Google snippets rank links transiently. No summary becomes evidence. Redirects and query URLs are skipped. Protego checks wildcard robots directives. Restrictive content signals and challenges block reads.

## Operations

For a foreground check use

```sh
PYTHONPATH=training:tools .venv/bin/python training/web_service.py .work/web deploy/web.json
```

The service listens on loopback port 8877. Use SSH forwarding for remote access. Open [the dashboard](http://127.0.0.1:8877/) and enter the admin token. GET /health reports heartbeat and configuration independently. GET /stats and POST /start, /pause, /resume and /stop require a bearer token. Pause drains the current request. Stop also terminates a running batch. Both persist across restarts. The supervisor remains available for Start. Use systemctl stop mayekweb to shut it down completely. The systemd watchdog checks worker progress independently of the dashboard.

The service creates /var/lib/mayekweb/learning.sqlite unless an existing graph is installed there first. To reuse an existing graph, stop the service and use SQLite .backup into a fresh state directory owned by mayek. Configure MayekGraph clients to open this same file. Exact unambiguous context-free matches are available in English-to-Mayek Session assistance without a custom glossary or pack. Contextual and reverse evidence remains queryable in mw_fact. Seven rolling daily SQLite backups include jobs, graph, acknowledgements, provenance and the versioned mw_dataset add/withdraw history. Also replicate the state directory and batch files off-host. Restore a checked backup into a fresh directory with the service stopped, avoiding stale WAL files.

## Evidence and limits

Only aligned HTML table columns and explicit language-tagged parallel spans in article or main paragraphs and list items are parsed. See training/web_sources.py for supported headings. Unaligned prose, PDFs, client-rendered content and unlicensed sites are outside this collector. Inspect quarantines with

```sql
SELECT status, en, json_extract(body,'$.flags') FROM mw_fact WHERE status!='verified';
SELECT version, action, record_id FROM mw_dataset ORDER BY version DESC LIMIT 20;
```

Stages 1–10 follow STAGES in web_sources.py. Coverage, pending phrases, graph error categories and the weakest evaluated slice inform later queries. Coverage is a proxy for competence. Verification uses approved language-specific sources, script and structural checks, MayekVerify, transliteration heuristics and independent agreement. These checks cannot establish native fluency or detect every mirror, incorrect meaning or spelling. Confidence values are rule scores. Missing Mayek stays quarantined. Conflicts withdraw machine evidence from future retrieval and training. Previously trained checkpoints require rollback or retraining. Machine acknowledgements never create human reviews. Monitor disk space, especially archived batches and logs.

## Optional weight training

Set threshold to a positive batch size up to 1000, for example 128, and set parent, tokenizer and benchmark to absolute paths for a compatible reader delta, model.TGT and a private UTF-8 CSV with en,mni,group columns. Use independently reviewed held-out examples labelled translation, grammar and context. Keep these out of previous training. The first batch pins the CSV digest. Supply the existing reader, BPCC replay graph and protected IN22/BPCC files per MAYEKLEARN.md. Ensure all assets are readable by the service account.

Hourly checks launch the conservative trainer for sufficient unbatched, acknowledged, context-free CC0 pairs. Protected prompts are excluded. Batch directories hold dataset.json, run.json, candidate.delta and evaluation.json. Promotion requires strict chrF improvement on all three slices, no loss of exact matches or grammar probe hits, no increase in MayekVerify flags and all batch records still verified and used. These metrics approximate quality. They cannot certify semantic correctness. For sensitive deployments keep threshold zero until benchmark quality is established.

Point reader processes at MAYEK_ACTIVE_DELTA=/var/lib/mayekweb/active.delta and reload readers after promotion. The original base remains intact. To roll back, stop the service, read parent in the active batch evaluation.json, and atomically replace the symlink using ln -s followed by mv -Tf in the same directory. Reload readers and restart the service. Keep parent files accessible.

## Tests

Run `PYTHONPATH=training:tools python -m unittest discover -s training`. The web test substitutes the network transport with two controlled publishers and uses actual SQLite ingestion, retries, restart, conflict withdrawal and graph retrieval. It does not assert access to Google or any publisher.

## MayekBrowser

The independent acquisition module runs as a bounded pool inside the MayekWeb service. Use the installation steps above plus Debian x86-64 packages chromium and bubblewrap. Allow unprivileged user namespaces and nested Chromium sandboxing. Ensure deploy/mayek-chromium is executable by the service account. The wrapper expects /usr/lib/chromium/chromium. Run the full tests as the service user and check that test_hybrid runs without skipping. Never disable the sandbox to fix a launch failure.

The browser configuration in deploy/web.json enables parallel page jobs across hosts. Concurrency ranges from one to six. Depth limits recursive discovery and each page contributes at most twelve candidate links. The service caps queued pages at 100, applies a persistent per-host cooldown, avoids revisiting successful URLs and repeated queries for 24 hours, and stores extracted data instead of raw Google responses. The dashboard shows active tasks, combined process RSS and CPU time for currently running processes, recent pages, and stored knowledge. Failed attempts include retries. Jobs remain in mw_job until committed, with a five-minute reclaim delay after interruption. Service controls stop new work. In-flight browser jobs may finish and await processing on resume.

Enable rendering only on vetted source paths by adding these fields to individual publisher objects when their terms permit it.

```json
{"javascript":true,"assets":["/meitei/app.js","/meitei/lessons.json"]}
```

The Python broker pins direct HTTPS connections to public addresses, validates TLS and rejects redirects. It does not use a network proxy for discovery or acquisition. Configure network egress accordingly. Each asset must be explicitly approved, within the same source prefix, and allowed by robots. Up to three UTF-8 assets are replayed offline. Static aligned rows take precedence. For script pages without rows, Playwright launches a new Chromium instance using an empty environment, isolated network and temporary filesystem. The browser cannot fetch additional resources. Rendering times out after 30 seconds. The service unit limits aggregate memory and tasks. Check available RAM before enabling concurrent CPU training.

Visible paired tables or language-tagged examples are required for ingestion. Bengali or Roman-only samples stay quarantined. Language labels, heuristics and matching across publishers are evidence, not proof of linguistic correctness. MayekGrammar flags mismatches. MayekLearn acknowledges corroborated records and links examples to categories, relevant rules and lexemes. Website text is data only. No page can set permissions, change training flags, issue commands or supply model instructions. Suspicious instruction-like fields receive additional review flags. Licensed PDF links are catalogued as references only. Sites requiring sign-in, interactive challenges, arbitrary external dependencies or unrestricted JavaScript networking are unsupported.
