# MayekGraph development preview

**13 December 2026 · Python Practice reader for Mayek Documents Beta 3**

MayekGraph is available as a local opt-in extension. The original model, other translation paths and personal feedback files are unchanged. The current evidence supports a limited improvement in interrogative and negative endings. The two experimental neural checkpoints were rejected. There is no new public release.

## Try the add-on

1. Extract the complete Mayek Documents Beta 3 kit, including the hidden `.work` directory. The usual setup requires Python 3.13 x64 with Tk on Windows and internet access for the initial dependency installation.
2. Extract `MayekGraph-Preview.zip` to the **parent** of the existing `Mayek-Documents` directory. Check that `Try MayekGraph.cmd` and `Translate practice.cmd` are side by side. The add-on has its own code and a 108 KiB SQLite database. It contains no weights.
3. Run `Set up Mayek.cmd` once if needed. Open `Try MayekGraph.cmd`, choose Fiction and select a UTF-8 English text file. Translation runs offline. Inspect the new text file and the private review log, especially entries marked “review graph inflection” and “review reranked beam”.
4. For the original behaviour run `Translate practice.cmd`. Use an unused output filename for each comparison. The original launcher does not load MayekGraph.

Try these examples on separate lines. Compare the polarity and the question mark as well as the subject.

```text
Has the girl eaten yet?
Has the girl not eaten yet?
Do not go home.
```

## Run from a source checkout

Start in the project root with the working Beta 3 Practice environment and its matching model files, including `.work/reader/fiction.delta`. On Windows the source launcher uses `.venv` and the local graph created by the first command.

```sh
export PYTHONPATH=training:tools
python -m mayekgraph .work/mayekgraph.sqlite init
python training/practice.py --graph .work/mayekgraph.sqlite --level auto --mode fiction input.txt assisted.txt
python training/practice.py --mode fiction input.txt original.txt
python -m unittest discover -s training
python tools/mayekgraph_kit.py MayekGraph-Preview.zip
```

Initialise once per new database. Use `--level 0` to bypass the graph or choose 1 through 4. Add `--glossary names.json` with a UTF-8 object such as `{"Raju":"ꯔꯥꯖꯨ"}` to prefer a spelling found in the candidate translations. Keep the source, output, review logs and local database private. There is no automatic upload, training or deployment.

## Implementation and evidence

| Area | Delivered | Remaining work |
|---|---|---|
| Audit | Graphify code graph, manual architecture check, pre-change translations and 84 original tests | Update the audit if the base reader changes |
| Knowledge | Indexed SQLite schema, importers, review provenance, bounded graph traversal and nine views including transient context and entities | Expand independently reviewed lexical senses and morphology |
| Grammar | 12 supplied rule records, 25 forms for 6 roots, 22 lexical entries, 5 senses and narrow predicate checks | Adjudicate alternate forms, complex clauses and register |
| Resources | Explored 6,040 verb rows across three uploads and ten additional lesson files separately from the active graph | Review 75 terms with competing spellings or senses |
| Training | Corpus-guided sampling, general replay, reviewed correction and contrast export, two CPU trials and delta validation | Obtain approval for reviewed distillation pairs and measure again on new data |
| Translation | Read-only optional selection, name glossary, session history, automatic or manual levels and fallback | Calibrate routing with native labels and validate long documents |
| Evaluation | Live A–G and adaptive runs, paired replay, fresh follow-up, component checks and a blind review form | Collect independent native ratings and evaluate other modes and platforms |

Graphify's linguistic exploration returned 29,430 nodes and 50,835 relationships. Across resources the 6,497 lexical entries represented 3,699 distinct English keys and 3,774 distinct key and spelling pairs. Competing entries are review candidates. The research graph contains 13,708 selected parallel examples from a pinned local training memory. A separate review copy holds six model suggestions from the development prompts and seven mined collocations. None were approved or added to the runtime package.

The final Linux run passed 101 tests with the optional XML parser installed. Ruff and whitespace checks passed. The training sample was byte-identical after extending reservation checks through linked document groups and sentence families. The graph rebuild produced the same SHA-256 as the training run. The extracted add-on passed its manifest checks and translated a three-line test with the Beta 3 reader. Its files do not overlap those of the original ZIP. Windows interactive setup, Android, the browser build and other reader modes have no new validation from this pilot.

## Resources and blockers

Direct remote access to BPCC returned HTTP 401. The experiment used only the existing pinned training memory and local IN22 evaluation files. Document boundaries are missing in that memory. Human-reviewed idioms, genuine document-level partitions and independent speaker ratings are still needed. The current rules can miss errors and can flag valid variants. Do not rely on them to certify medical, legal or other high-consequence translations.

[Plan](MAYEKGRAPH_PLAN.md) · [Architecture](MAYEKGRAPH_ARCHITECTURE.md) · [Ontology](MAYEKGRAPH_ONTOLOGY.md) · [Training and rollback](MAYEKGRAPH_TRAINING_INTEGRATION.md) · [Benchmark results](MAYEKGRAPH_BENCHMARKS.md)
