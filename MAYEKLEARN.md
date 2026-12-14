# MayekLearn and MayekWeb

Run from the repository root with the existing Mayek training environment. Python 3.11+ is recommended. Install the optional PDF and DOCX readers with `python -m pip install -r training/requirements-learn.txt`. Use trusted local documents. Scanned images require separate OCR.

## Start a private review library

Use an existing writable MayekGraph database or initialize one once. The corpus option requires the pinned BPCC memory, protected prompts and training dependencies. Omit it for review only. Training needs corpus replay.

```sh
export PYTHONPATH=training:tools
mkdir -p .work/inbox
db=.work/learn.sqlite
python -m mayekgraph "$db" init --corpus .work/round4/mayek.bin
python training/mayeklearn.py "$db" scan .work/inbox --licence authorised-local
python training/mayeklearn.py "$db" queue
```

Drop materials in the inbox and repeat scan after each addition. It reads the top level only and skips unchanged files by origin, licence and SHA-256. Schedule this command externally for periodic scans. Changed files add evidence without deleting old reviews. Use separate files for separate documents. File size is limited to 8 MiB and 50,000 pairs.

CSV, TSV and JSONL accept English and Meitei Mayek columns or en and mni. For Markdown or TXT use English|Mayek rows or adjacent English and Mayek lines. PDF lines and Word paragraphs use the same heuristic. Check alignment manually, especially line wraps. Unpaired sentences do not become translations. MayekVerify warnings and unusable pairs remain evidence only. Queue entries include the node ID, source and flags. No incoming row can approve itself.

## Fetch a licensed source

Supply a public raw GitHub file and an independently trusted SHA-256. Confirm rights and attribution before import. Only CC-BY-4.0 and CC0-1.0 are supported for web inputs. The URL and licence are recorded with the content hash. This command fetches one text file without following redirects. It does not search sites or send local data.

```sh
python training/mayeklearn.py "$db" fetch "$URL" --sha256 "$SHA256" --licence CC-BY-4.0
```

## Review and train

Inspect the queue, then accept or reject individual examples. Submit corrected versions as new pairs. A flagged evidence node cannot enter training through review. Keep benchmark material outside the inbox.

```sh
python -m mayekgraph "$db" review "$ID" accept --reviewer "$NAME" --evidence "$REFERENCE"
python training/mayeklearn.py "$db" train updates/mayekverify/fiction.delta "$TOKENIZER" benchmark.csv .work/trial-01 --count 128
```

Use the matching model.TGT tokenizer, original .work/reader weights, protected BPCC and IN22 resources and a new output directory with space for two model copies. Use clean short reference pairs for the benchmark. The benchmark and linked review groups are excluded from this tuning pass. Previously trained parents may have seen older prompts.

The conservative trainer prioritizes approved examples and fills its budget from existing corpus examples with grammar cues and replay. It can train on the corpus alone. Check run.json for the actual training fingerprints. Reduce long examples to aligned sentences if token limits are exceeded. The candidate is scored against the parent on chrF and MayekVerify flags. Only a higher chrF with no increase in flagged rows earns a review recommendation. Inspect evaluation.json and review translations before installing candidate.delta. The active model is never overwritten.

## Continuous intake

Use the initialized database above. Place trusted, authorized local files directly in the inbox. Markdown also supports Mayek first with blank lines between paragraphs. Use headings or horizontal rules to separate sections. Review paragraph order and sentence boundaries before accepting examples.

Create a separate local JSON manifest, e.g. `.work/sources.json`. Replace the placeholders with a licensed raw file and its trusted digest.

```json
[{"url":"https://raw.githubusercontent.com/OWNER/REPO/COMMIT/pairs.csv","sha256":"REPLACE_WITH_64_LOWERCASE_HEX_DIGITS","licence":"CC-BY-4.0"}]
```

```sh
python training/mayeklearn.py "$db" sync .work/inbox --manifest .work/sources.json --interval 900
```

Omit the interval for one pass or the manifest for offline operation. The foreground loop rereads the manifest each pass, skips previously imported pins, and retries failed files next pass. Stop with Ctrl+C. Update the digest to import a new version. Up to 32 sources per manifest are supported. MayekWeb supports an unauthenticated HTTP CONNECT proxy via HTTPS_PROXY. Downloads remain pinned to raw GitHub. Review and training remain separate explicit steps. No background service is installed.

## E-Pao headline vocabulary

Run against an initialized graph. Refresh once, query offline, or include E-Pao in a foreground sync loop.

```sh
python training/mayeklearn.py "$db" epao
python training/mayeklearn.py "$db" epao --lookup ꯃꯅꯤꯄꯨꯔ
python training/mayeklearn.py "$db" sync .work/inbox --epao --interval 86400
```

MayekWeb checks robots.txt and reads only the e-pao.org homepage. It decodes legacy Ratha headline text into Unicode and stores the original, conversion, linked URL and homepage digest locally in epao_headlines. Repeated URLs update in place. Lookup counts exact phrase matches by headline and reports frequent following words. Polling requires at least an hour between passes.

E-Pao reserves rights. Keep this index separate from training. Verify spellings and obtain appropriate rights before reusing text. English and Mayek headline numbers are independent. The index supplies context for review and never automatically labels translation pairs or changes model weights.

## Newspaper headlines

Run `python training/mayeklearn.py "$db" newspapers` to refresh both Sangai Express editions and the Imphal Times RSS feed. The command checks each source's robots policy, stores only headline references in the separate newspaper_headlines table and reports changes by publication. Repeating it updates changed titles by URL. A source failure leaves other successful imports intact and returns a nonzero exit code. The Manipuri edition is marked legacy-review until its encoding is verified. No translation pairs or training permissions are inferred.

## Continuous MayekWeb service

See [deployment, controls, verification and rollback](MAYEKWEB.md).
