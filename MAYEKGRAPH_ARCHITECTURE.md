# MayekGraph architecture

## What Mayek already does

The Windows document kit uses an English to `mni_Mtei` IndicTrans2 encoder–decoder with rotary positions, 18 encoder and 18 decoder layers, an int8 CTranslate2 base of 153,073,052 bytes and separate checked delta files. Practice uses Moses punctuation normalisation and tokenisation, SentencePiece `model.SRC`, a source vocabulary of 32,322 and a reduced target vocabulary of 4,283. Training additionally needs the checksum-pinned target tokenizer. The released runtime uses two CPU threads per Practice engine. There is no added GPU requirement.

The Python document, specialist and personal readers already provide translation memory, genre selection, grammar drafts, terminology and review functions in different paths. The personal trainer stores local feedback and can learn independently. See [Practice](PRACTICE.md), [document training](DOCUMENT-TRAINING.md), [reader training](READER-TRAINING.md) and [the trainer](TRAINING-KIT.md). The 24 short examples in the earlier Fiction experiment scored 74.73 chrF++. These results cannot be compared directly to a different test set. No personal feedback, alternative genre weights, Rust code, Android assets or browser bundle was changed for this experiment.

## Graphify audit

The offline audit used PyPI [graphifyy 0.9.129](https://pypi.org/project/graphifyy/0.9.129/) from [Graphify-Labs](https://github.com/Graphify-Labs/graphify). The wheel's NOTICE specifies Apache 2.0 and retains earlier MIT terms in LICENSE-MIT. Graphify is an optional development tool. It is absent from the add-on. For a minimal repeat, start in a separate Python environment with NetworkX and NumPy available. The audit used a temporary package target on PYTHONPATH and the following packages.

```sh
python -m pip install --only-binary=:all: --no-deps graphifyy==0.9.129 'tree-sitter>=0.25,<0.26' 'tree-sitter-python>=0.23,<0.26' 'tree-sitter-rust>=0.23,<0.25' 'tree-sitter-javascript>=0.23,<0.26' rapidfuzz pyyaml
mkdir -p .work/graphify-audit
git archive 6007fdc training engine tools ui | tar xf - -C .work/graphify-audit
(cd .work/graphify-audit && python -m graphify update . --no-cluster)
```

Graphify examined 96 code files and built 831 nodes and 2,797 edges. One JSON file lacked a parser and Cargo.toml yielded no symbols. The graph linked Practice construction to LessonReader and Reader.decode to hypotheses, clean_output and review. It also linked train_genre.encode_pairs to Reader.encode. Manual inspection confirmed that LessonReader has no second refinement decoder. The resulting integration adds a selector to `Reader.decode` and connects it only for graph-enabled Practice calls. No prompt templates are inserted into the encoder. An instruction-style prompt would compete with the sentence for a limited encoder window. Hard token forcing would also block inflections and alternatives.

Graphify's code-only update does not parse Manipuri linguistic evidence automatically. The separate [adapter](tools/graphify_mayek.py) builds a directed exploration graph with Graphify's build_from_json API over candidate entries, sources and surfaces. It reports missing sense distinctions. It neither writes to the production graph nor approves linguistic information. Keep all audit outputs local.

## Translation path

1. Practice preserves whitespace, dialogue, emphasis and special cues. It splits inputs exceeding 150 encoder tokens and flags those pieces for review. Split pieces bypass graph editing. Each stream owns a new context.
2. The original model performs beam search of width four, returning up to three complete hypotheses with a 256-token limit. Existing length handling, retries, ranking and document checks still run. There is no lookup of a saved sentence as the output.
3. The optional selector analyses English polarity, scope cues, sentence type, wh-word, selected semantic roles, temporal words, names and pronouns. Mixed scripts keep the original prediction. Assistance operates after neural decoding. Conditioning during training comes from corpus selection and verified corrections.
4. Exact one-to-four-word probes over up to 60 words use the SQLite index. The cache holds 512 lookup results by default and SQLite targets a 2 MiB page cache. Traversal is capped at three hops and 64 results. No embedding service or full-graph prompt is used.
5. The selector scores terms, temporal cues, question form, negative markers, supported predicates, roles, contextual senses and repetition. It may create one alternative using a listed form of the same final root. A different beam must improve the weighted checks without adding a new check failure. It cannot lose an already matched term or change numbers. Long, ambiguous multi-clause and negative-modal inputs generally receive warnings only. Some false positives and missed errors remain.
6. The review log labels changed drafts. The context remembers up to 16 events, three related events per query, 64 links and 128 entity keys. It records speakers, topic words, possible referents and preferred names. It flags competing referents and does not infer gender. The memory lasts for one document stream. Long books still need a glossary for durable spelling.
7. The graph opens read-only during translation. Missing or incompatible files fall back to the original reader with a console warning. A failed lookup retains the original draft. Reopen a running reader after editing the database to invalidate external caches.

## Manual and adaptive levels

| Level | Additional behaviour |
|---|---|
| 0 | Original Practice translation with no graph reads |
| 1 | Glossary, lexical and temporal evidence |
| 2 | Grammar, negation, questions, bounded inflection proposals |
| 3 | Role, word sense and idiom evidence |
| 4 | Per-stream name, speaker and reference memory |
| auto | Selects a level from source structure, warnings, agreement of candidate polarity, names and pronouns |

The adaptive choice is a heuristic. Probability calibration, full clause parsing, end-to-end contextual encoding, general coreference resolution and a learned semantic quality model remain unvalidated. Warnings are translation checks. They do not suppress content.
