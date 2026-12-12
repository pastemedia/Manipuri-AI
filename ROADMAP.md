# Development status · 12 December 2026

**Current phase — personal training.** The Windows training desk is available locally. Edit the draft, press Teach, and compare the result with Test without memory. App compilation and distribution are paused while the owner teaches the model.

## What has been measured

| Milestone | Evidence | Open work |
|---|---|---|
| M0 · Release requirements | English plain text to Meitei Mayek. Windows with 4 GB RAM and Android with 2 GB. Offline, 50 MB combined model assets, first complete sentence in 2 seconds. | Identify and record CPU, OS, RAM and free storage on both minimum devices. |
| M1 · Data | 6,821 Daily and 19,882 Wiki pairs from BPCC-Human. The pipeline excluded 167 script failures, 1,001 number mismatches, 440 numeric variants, 1,058 duplicate records and 951 ambiguous originals. Splits contain 20,368 train, 1,557 development and 1,161 test pairs. Four training records exceeded the usable token or vocabulary bounds. | The source files lack article IDs. Blocks of 32 adjacent rows approximate source groups. Check remaining near duplicates and independent benchmark overlap before final evaluation. No IN22 or fresh bilingual holdout has been cleared for final scoring. |
| M2 · CPU implementation | Rust native and WebAssembly decoders use the same row-scaled int8 matrices, tied output embeddings, greedy tokenization and cached attention. Native and WebAssembly gave equal results on eight prototype inputs. | Verify the runtime on physical minimum devices. |
| M3 · Model | 983,040 trainable parameters. Three encoder layers, two decoder layers, four heads, width 96, 128 positions, 2,048 English and 1,536 target vocabulary entries. Random initialization followed by 6,000 and 4,000 optimizer steps on 20,364 pairs. | Improve generalization, name preservation and negation through personal corrections and more diverse human sources. |
| M4 · Compression | Round two uses 7,787,341 bytes including both vocabularies and training-only translation memory. Twelve sampled decoded outputs matched the PyTorch reconstruction of quantized weights. | Assess meaning loss with fluent readers. Test the constrained decoder experiment in the portable runtime when development resumes. |
| M5 · Training and clients | Personal training uses a Windows Python/Tk window, local SQLite event history, a private copy of the model and atomic checkpoint replacement. The disposable test changed the weights and recovered the exact correction and model state. Earlier Windows and Android prototype packages used the 6,000-step model. | New builds paused. The earlier packages have no access to the personal model. Test real device installation, clipboard and low-storage behavior later. |
| M6 · Verification | Five Python unit tests, a real personal update/reload check, five Rust tests and five JavaScript checks passed. Formatting, Clippy with warnings denied and release builds passed for the earlier inference code. Edge restored a 1,900-sentence repeated-match run after reload with exact output and preserved an explicit pause on a separate neural run. The Android debug package passed signature and alignment checks. | Physical testing, bilingual assessment, power-loss recovery, end-to-end latency, resource use and final app retesting remain open. |
| M7 · Release | Source changes on a feature branch. Local model assets, personal data and debug keys are ignored. | No approved release. Require independent review and a separate decision to publish. |

## Development results

A seeded sample contains 32 Daily and 32 Wiki development pairs. Exact lookup is disabled. The same sample is reused to compare variants. Empty outputs count against chrF++. This metric measures text overlap. It cannot certify meaning or fluency.

| Model | Float chrF++ | Portable int8 chrF++ | Empty or withheld int8 outputs | Exact int8 matches |
|---|---:|---:|---:|---:|
| 6,000 steps | 11.01 | 10.10 | 20 / 64 | 0 / 64 |
| 10,000 steps | 14.53 | 14.03 | 9 / 64 | 0 / 64 |

The latter nine cases involved eight number checks and one repetition. Float and portable outputs use different safety checks, so differences include more than quantization. A float experiment that blocks repeated four-token sequences and excess numeric placeholders scored 17.16 chrF++ on this sample, with no empty outputs. It is enabled for the next training desk launch. The model still changes meaning. The general-purpose quality target remains unmet.

## Personal correction cycle

- Every Teach submission goes to the local log. The latest usable correction takes priority for the same English input. A per-lesson update uses twelve small AdamW steps with replay from the base data and prior corrections. An interrupted session replays outstanding entries on startup.
- Numbers must agree and target words must use Meitei Mayek. The trainer records unsupported submissions and reports when an update cannot run. Development and test prompts stay outside neural training. No separate approval is needed.
- Use different sentences to check transfer. Watch for regressions on older examples. Keep the base checkpoint available and keep all user material local. Updates to the private checkpoint do not establish improvements on independent input.

## Requirements before release

1. Obtain 20 new passages for each of everyday, official, educational, literary, news, business and technical English. Have fluent readers grade minor edits, rewrites and meaning errors. Check negative clauses, proper nouns, dates and measurements. Investigate every serious error.
2. On each minimum device, run 30 trials per input type with the model loaded. Include short, long, unusually long and unpunctuated inputs. Measure from Translate to the complete first sentence on screen. Report median, p95, worst and every run over 2 seconds. Treat omissions as failures. A warm decoder timing alone does not satisfy this test.
3. Record total installed model data, peak process memory, startup, throughput and responsiveness. Interrupt a save, kill the process, reopen offline and compare with an uninterrupted run. Check intentional stop, model change, low storage, clean install, upgrade and rollback.
4. Review the exact artifact hashes and data rights before signing or distributing. Keep open gates visible until the same candidate meets every target.
