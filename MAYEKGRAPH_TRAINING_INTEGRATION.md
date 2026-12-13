# Graph-assisted training and rollback

Run from the repository root with Python 3.12, the project dependencies and `PYTHONPATH=training:tools` on Linux. Use a semicolon between the paths on Windows. Translation requires only the existing Practice dependencies. Optional research tools use PyArrow, SacreBLEU, PyTorch and the versions in [the benchmark report](MAYEKGRAPH_BENCHMARKS.md). The graph and model are private local files.

## Prepare evidence

The Mayek training tree must already contain the pinned base in `.work/reader`, BPCC split masks, IN22 parquet files in `.work/roundB` and `.work/round4/mayek.bin`. The Fiction delta comes from the complete Beta 3 kit. The target tokenizer is the original IndicTrans2 model.TGT, SHA-256 `ac9257c8e76b8b607705b959cc3d075656ea33032f7a974e467b8941df6e98d4`. See [the reader guide](READER-TRAINING.md) and [third-party notices](THIRD-PARTY-NOTICES.txt).

```sh
export PYTHONPATH="training:tools"
python -m mayekgraph .work/train.sqlite init --corpus .work/round4/mayek.bin
python -m mayekgraph .work/train.sqlite stats
python -m mayekgraph .work/train.sqlite export .work/sample.jsonl
```

The corpus importer checks the round4 checksum and zero feedback count. Of 20,364 memory entries, 13,708 passed the source mask, language, length and ending checks. 12 separate supplied illustrations remain outside training. Protected prompts use the project's punctuation and digit template hash. The original BPCC document boundaries are absent in this memory. Its blocks of 32 are bookkeeping groups, not true document splits. Use independent evaluation sources.

## Review corrections and patterns

Make a private copy of the graph before adding data. These examples assume paths supplied by the operator. Commands never run automatically during translation.

```sh
cp .work/train.sqlite .work/review.sqlite
python -m mayekgraph .work/review.sqlite import terms.csv --kind lexeme --origin "Private dictionary revision 1" --licence authorised-local
python -m mayekgraph .work/review.sqlite mine --minimum 8
python -m mayekgraph .work/review.sqlite propose .work/reader development.txt --mode fiction
python -m mayekgraph .work/review.sqlite correct correction.json
python -m mayekgraph .work/review.sqlite show --kind error
python -m mayekgraph .work/review.sqlite show --kind pattern
python tools/graphify_mayek.py .work/review.sqlite .work/ambiguities.json
```

A correction JSON record requires `en`, `incorrect`, `corrected`, `category`, `explanation`, `model` and `severity`. Optional fields are `rules` (rule names), `related` (node IDs) and `group` (document ID). The propose command pairs original and assisted drafts for review, preserving the source document group. Categories assigned to proposals are preliminary. If the suggestion is wrong, reject it and record a corrected version separately.

After a human reviews the whole source context, use the real node ID, reviewer code and evidence record. Keep the test set permanently separate.

```sh
python -m mayekgraph .work/review.sqlite review "$NODE" accept --reviewer "$REVIEWER" --evidence "$REFERENCE"
python -m mayekgraph .work/review.sqlite export .work/checked.jsonl --reviews --reserve protected.txt
```

Use `reject` for a negative decision or revocation. A later rejection does not reverse an existing neural update. Restore its parent for that. Exported review records include the approved target, rejected draft when present, category, origin, group and optional context. Related verified family members form contrast sets. No invented hard negatives are added. The sentence trainer uses approved targets only, skips conflicting labels and excludes context-only records. Preference optimisation and paragraph-conditioned training require separate validation. Use the same additional reserve file for export and training when adding custom test prompts.

## Explicit CPU trials

```sh
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
python -m mayekgraph .work/train.sqlite tune .work/experiment .work/reader/fiction.delta "$TOKENIZER"
python -m mayekgraph .work/train.sqlite tune .work/conservative .work/reader/fiction.delta "$TOKENIZER" --conservative
```

This adapter calls the existing Rotary, encode_pairs, batches, objective and reader_update code. Sampling uses seed 615. It prioritises approved corrections, then cycles through negative questions, negatives, questions, modals, embedded clauses, conditionals and past actions. The general sample comes from the remaining eligible corpus. Targeted examples and replay participate in the same optimiser steps. The training subset is capped at 128 targets by default.

The default trial updates decoder layers 15–17 with AdamW for two epochs, learning rate 0.000015 and a target teacher weight of 0.2. The conservative trial updates layer 17 for one epoch at 0.000008, teacher weight 1 and twice the replay budget. Both use batches of 16, gradient clipping at 1, weight decay 0.01, betas 0.9 and 0.98, and general replay teacher weight 2. The teacher distribution comes from the frozen parent’s top 16 tokens and remaining probability mass. The supervised term uses the parallel target. This transfers corpus-selected examples and regularises towards the starting checkpoint. No new graph proposals had independent approval for distillation.

Each run requires a fresh directory. It writes a candidate delta and a run manifest with input and output hashes, sampling settings, graph revision, training fingerprints and losses. The delta reconstructs the int8 result from the original base and is byte-checked. The default and conservative deltas are alternative children of the same parent. Never stack them. Keep the original weights untouched and test a candidate in an isolated reader folder. No command deploys a checkpoint. Copy a closed database before review, keep the previous snapshot and point the next process back at it to roll back graph changes.

## Partition checks

In addition to the existing BPCC holdout and IN22 masks, the command-line sampler reserves the built-in diagnostic and discourse inputs. Supply each additional protected source as a line of the reserve file. The review sampler excludes linked document groups and families transitively. An unreviewed sibling can therefore protect an entire reviewed family. Keep a separate copy of reserved works outside the graph. Template matching alone cannot detect every paraphrase, translated duplicate or cross-document dependency.
