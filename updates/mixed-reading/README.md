# Mayek Beta 3 · Mixed reading trial

These optional English to Meitei Mayek updates require the Beta 3 Python reader. Make a test copy first. Check that the original model.bin has SHA-256 `0c2eed6bd461e4cccd0a51da137d75b9831c8c1215196908306e951fcb5d8732`. Verify the files here with `sha256sum -c SHA256SUMS`.

Replace fiction.delta and dialogue.delta in the test reader folder. Each reconstructs a complete checkpoint from the original model.bin. Keep the previous deltas for rollback. For the optional vocabulary check, use the new words.delta with the Fiction and MayekGraph options described in [Context](../../MAYEKGRAPH_CONTEXT.md). Leave the existing verbs.delta in place.

## Training

| Update | Starting point | Distinct English–Mayek pairs | Passes |
|---|---|---:|---:|
| Fiction | Previous 397-passage Fiction trial | 763 | 3 |
| Dialogue | Beta 3 Dialogue | 1,700 | 2 |
| Words | Beta 3 Verb Lab | 13,139 | 1 |

Fiction used all 627 accumulated reading records plus glossary entries. Two long passages were split at approximate midpoints and need alignment review. Dialogue used conversational examples, questions, literal proverbs, earlier feedback, lesson tables and glossaries. Words used the three verb tables, Oxford glossary and reading vocabulary. Pairs are deduplicated within each update. Sources overlap across updates. Romanizations and explanatory notes are not separate prediction targets.

Each run adapted 4,204,032 final decoder layer parameters with AdamW at 0.00005, gradient clipping at 1 and distillation weight 0.35. Training loss was monitored on a systematic subsample of the same data. Unknown target pieces were mapped to the unknown token. Fiction had 823 of 48,472, Dialogue 125 of 12,548 and Words 69 of 45,234. The earlier Kings validation story is now training material.

## Evaluation with MayekGraph Context

Keep the existing defaults for general use. Both trials improved on seen material and regressed on small external samples. Scores are corpus chrF++, where higher indicates more reference overlap.

| Reader | Sample | Before | After |
|---|---|---:|---:|
| Fiction | Eight training paragraphs from Many Feelings and Reunion | 41.007 | 44.139 |
| Fiction | IN22 Gen, 32 examples | 40.379 | 37.270 |
| Dialogue | First 13 training examples from Support | 26.036 | 29.595 |
| Dialogue | IN22 Conv, 32 examples | 34.472 | 33.202 |

External samples used the shuffled slice [600:632] from training/quality_eval.py in each domain. The Words option was off for these comparisons. On a fresh sentence about Biren seeing a painting near a lake, both Fiction versions used the word for book. Review new translations before use.

The Words decoder loaded with the new Fiction update. Of four smoke checks it changed only “She ran the program” to use ꯆꯠꯊꯈꯤ. The younger sister example still used the elder sister term.
