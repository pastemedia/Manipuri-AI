# Development status · 12 December 2026

**Current phase — [Beta 1](https://github.com/pastemedia/Manipuri-AI/releases/tag/v0.1.0-beta.1).** This testing release uses Round 4. The separate Windows trainer supports personal corrections. Rounds 5 and 6 remain local experiments. A stable release still needs the validation below.

## Beta 1 verification

- The exact BPCC training split was checked across the four parent checkpoints. All 20,364 memory entries match the human training pairs. The beta excludes personal corrections and local dictionary weights. The signed Android build requires the reviewed model hash.
- Rust formatting, Clippy with warnings denied, six Rust tests, 21 Python tests and five Node tests passed. Native and WebAssembly release builds succeeded. The portable grammar fallback now handles a small set of location, origin and movement questions. These rules are bypassed in neural scoring.
- The Windows launcher and Android APK embedded the same standalone HTML. Edge ran the HTML offline at 360 and 1,280 CSS pixels wide and resumed a 400-question job after reload without omissions. Android signature schemes v2 and v3 and ZIP alignment passed. The Windows launcher is unsigned. Installation and resource use on physical minimum devices remain untested.
- The extracted Python kit preserved all 2,718 held-out prompt fingerprints and passed the clean profile, location draft, optimizer and reload checks. Keep the local signing material and the private correction log out of distribution.

## What has been measured

| Milestone | Evidence | Open work |
|---|---|---|
| M0 · Release requirements | English plain text to Meitei Mayek. Windows with 4 GB RAM and Android with 2 GB. Offline, 50 MB combined model assets, first complete sentence in 2 seconds. | Identify and record CPU, OS, RAM and free storage on both minimum devices. |
| M1 · Data | 6,821 Daily and 19,882 Wiki pairs from BPCC-Human. The pipeline excluded 167 script failures, 1,001 number mismatches, 440 numeric variants, 1,058 duplicate records and 951 ambiguous originals. Splits contain 20,368 train, 1,557 development and 1,161 test pairs. Four training records exceeded the usable token or vocabulary bounds. | The source files lack article IDs. Blocks of 32 adjacent rows approximate source groups. Check remaining near duplicates and independent benchmark overlap before final evaluation. No IN22 or fresh bilingual holdout has been cleared for final scoring. |
| M2 · CPU implementation | Rust native and WebAssembly decoders use the same row-scaled int8 matrices, tied output embeddings, greedy tokenization and cached attention. Native and WebAssembly gave equal results on eight prototype inputs. | Verify the runtime on physical minimum devices. |
| M3 · Model | 983,040 trainable parameters. Three encoder layers, two decoder layers, four heads, width 96, 128 positions, 2,048 English and 1,536 target vocabulary entries. Random initialization followed by runs of 6,000, 4,000, 3,000 and 1,400 optimizer steps on 20,364 pairs. | Improve generalization, name preservation and negation through personal corrections and more diverse human sources. |
| M4 · Compression | Round four uses 7,787,497 bytes including both vocabularies and training-only translation memory. Twelve sampled decoded outputs matched the PyTorch reconstruction of quantized weights. | Assess meaning loss with fluent readers. Test the constrained decoder experiment in the portable runtime when development resumes. |
| M5 · Training and clients | Personal training uses a Windows Python/Tk window, local SQLite event history, a private copy of the model and atomic checkpoint replacement. Beta clients use the 14,400-step model. | The clients have no access to the personal model. Test real device installation, clipboard and low-storage behavior. |
| M6 · Verification | Five Python unit tests, a real personal update/reload check, five Rust tests and five JavaScript checks passed. Formatting, Clippy with warnings denied and release builds passed for the earlier inference code. Edge restored a 1,900-sentence repeated-match run after reload with exact output and preserved an explicit pause on a separate neural run. The Android debug package passed signature and alignment checks. | Physical testing, bilingual assessment, power-loss recovery, end-to-end latency, resource use and final app retesting remain open. |
| M7 · Release | Beta 1 targets a feature-branch commit. Model binaries are separate release assets. Private profiles and signing keys stay local. | Independent review, physical-device tests and a stable release decision remain open. |

## Development results

A seeded sample contains 32 Daily and 32 Wiki development pairs. Exact lookup is disabled. The same sample is reused to compare variants. Empty outputs count against chrF++. This metric measures text overlap. It cannot certify meaning or fluency.

| Model | Float chrF++ | Portable int8 chrF++ | Empty or withheld int8 outputs | Exact int8 matches |
|---|---:|---:|---:|---:|
| 6,000 steps | 11.01 | 10.10 | 20 / 64 | 0 / 64 |
| 10,000 steps | 14.53 | 14.03 | 9 / 64 | 0 / 64 |
| 13,000 steps | 16.51 | 15.53 | 8 / 64 | 0 / 64 |
| 14,400 steps | 16.30 | 16.34 | 6 / 64 | 0 / 64 |
| 16,083 steps · local | 16.02 | 15.00 | 8 / 64 | 0 / 64 |
| 17,766 steps · local | 17.03 | 14.95 | 11 / 64 | 0 / 64 |

Round three withheld eight portable outputs after six number checks and two repetitions. Round four withheld six for number checks. Float and portable outputs use different safety checks, so differences include more than quantization. The training desk blocks repeated four-token sequences and excess numeric placeholders. On the same 64 rows its score went from 17.16 to 18.14 to 18.55 in rounds two through four, with zero, one and one empty drafts respectively. All 12 sampled portable outputs matched the reconstruction of the latest quantized weights.

## Grammar practice · 13,000 steps

Round three continued the locally trained 10,000-step model. Each full pass used 20,364 BPCC-Human training pairs and repeated 3,509 examples selected from that set using English words and punctuation. The six overlapping patterns were assigned in priority order. Each matched row was repeated at most once.

| First cue matched | Extra presentations per full pass |
|---|---:|
| Negation | 650 |
| Condition | 426 |
| Request | 650 |
| Question | 650 |
| Linked clause | 650 |
| Modal verb | 483 |

The training corpus hash, source and target vocabularies and lookup table match round two. This run used no generated targets, private feedback, new candidate corpora, development examples or test examples for updates. The compressed package is 7,787,445 bytes including its lookup table. The standalone app builds remain paused.

### Full development comparison

Both models used the same training desk decoder with lookup disabled and no personal updates. Scores are chrF++ points. Cue groups are approximate. They do not measure grammatical accuracy. The experiment changed both the step count and sampling, so it cannot isolate the effect of repetition.

| Subset | Rows | 10,000 steps | 13,000 steps | Empty drafts before → after |
|---|---:|---:|---:|---:|
| All | 1,557 | 17.50 | 18.35 | 30 → 30 |
| Daily | 503 | 21.99 | 24.46 | 5 → 9 |
| Wiki | 1,054 | 16.64 | 17.17 | 25 → 21 |
| Any grammar cue | 595 | 18.44 | 19.77 | 11 → 7 |
| Negation | 64 | 17.10 | 17.40 | 0 → 1 |
| Condition | 38 | 20.68 | 22.86 | 0 → 0 |
| Request | 77 | 23.17 | 30.18 | 4 → 3 |
| Question | 187 | 21.18 | 22.42 | 0 → 1 |
| Linked clause | 187 | 16.68 | 17.20 | 7 → 2 |
| Modal verb | 42 | 16.87 | 17.20 | 0 → 0 |
| No cue | 962 | 16.94 | 17.49 | 19 → 23 |

Round three was selected locally for personal training after the overall and cue-group gains. Each model exactly matched one reference. In separate spot checks round three mishandled “I don't like music” and produced no draft for “Do not speak.” Human review is still essential. Eight Python tests passed, as did the disposable correction, reload and rollback exercise. Round two and its personal checkpoint remain available. The 1,161 test pairs are reserved for later evaluation.

## Training desk grammar checks

The Round 3 + Grammar desktop session keeps the 13,000-step weights. An unassisted check of “Where are you?” and “Where are you going?” gave the same incorrect neural answer. The desk now uses explicit, separate constructions for location, origin, residence and movement. It checks punctuation and selected contractions in local lookup and flags some neural drafts that introduce an account or lose a location question. These checks are limited. They may reject a valid alternative and still miss unrelated topics.

Twelve unit tests passed. A disposable profile with the real checkpoint passed checks for question variants, an injected unrelated account draft, correction priority and recovery after restart. The reopened window displayed a grammar draft for “Where are you?”. No new training examples were generated. These are desk checks. They do not change the neural scores above or establish general translation quality.

## Location and forms of address · 14,400 steps

The [research reference and reproduction commands](README.md#location-and-address-practice) describe the selected pages consulted in H. Surmangol Sharma’s 2006 dictionary. All 20,364 usable pairs come from the same audited BPCC-Human training split. No dictionary entries, generated drafts, private corrections, development rows or test rows were added. The parent hash, split hash, vocabularies and translation memory were checked.

Round four continued round three for 1,400 steps. Each full pass gave 637 pairs one extra presentation. The paired cues matched 20 location questions, 3 questions about origin, 3 about going somewhere, 93 other movement examples and 6 plural forms of address. The four groups for “what”, home, singular address and respectful address each contributed 128 examples. These are approximate categories. The effects of extra steps and sampling cannot be separated here.

| Development subset | Rows | Round 3 chrF++ | Round 4 chrF++ | Empty drafts before → after |
|---|---:|---:|---:|---:|
| All | 1,557 | 18.35 | 18.59 | 30 → 39 |
| Daily | 503 | 24.46 | 25.08 | 9 → 5 |
| Wiki | 1,054 | 17.17 | 17.35 | 21 → 34 |
| Question cue | 187 | 22.42 | 25.20 | 1 → 1 |
| Request cue | 77 | 30.18 | 29.11 | 3 → 1 |
| Any of the new paired cues | 131 | 20.73 | 21.83 | 1 → 1 |
| English starts with “where” | 7 | 23.22 | 36.29 | 0 → 0 |

The comparison uses the guarded neural decoder without lookup, personal updates or grammar drafts. Round four matched two references exactly. Neither round matched any of the seven “where” references exactly. Only four of the seven round-four drafts contained a recognized location cue. Some changed the subject. There were no direct “where … from” questions in that subset.

In a clean profile the unassisted model gave the same wrong answer for “Where are you?”, “Where are you going?” and “Where are you all?”. It also collapsed “I am in Imphal” and “I am from Imphal”. Translate produced eight distinct drafts in the location check, seven via grammar rules and one via BPCC lookup. Human review of their wording remains open. The desk now also flags some questions about origin that lose the source marker.

Round four was selected for the next local training session based on Daily and question results. The higher Wiki omission count and lower request score need investigation before any release. Round three remains available for rollback. Fifteen unit tests passed. A disposable profile verified model updates, correction recovery, reload and rollback without accessing the owner's corrections. No app build or distribution was performed. The test split remains reserved.

## Manipuri Longei · local vocabulary experiment

The supplied 2013 *Manipuri Longei* (Cultural Research Centre Manipur) contains scanned dictionary entries. Windows text recognition processed all 1,152 PDF pages on this PC. It produced a noisy index. Codex selected 290 candidates from the pronunciation and English gloss searches and visual checks. Five already had a source prompt in BPCC and twelve lacked the required corroboration. The 273 retained pairs refer to 219 PDF pages. This is a subset. The conversion from Bengali-script headwords to Mayek used existing human BPCC spellings, with independent human review of the selected pairs still pending.

Both runs continued this project's own transformer. Each pass used 20,364 BPCC sentence pairs plus 24 presentations of each of the 273 short terms. Length bucketing gave 1,683 optimizer steps per pass. Both retained the original BPCC split, vocabulary and lookup table. No personal corrections, development examples or test examples supplied new training targets. The local term report measures neural recall on practiced items with lookup disabled. The full development score is a separate measurement on unseen sentences.

| Checkpoint | Total steps | Practiced terms exactly matched | Development chrF++ | Question cue chrF++ | Empty development drafts |
|---|---:|---:|---:|---:|---:|
| Round 4 | 14,400 | 8 / 273 | 18.59 | 25.20 | 39 / 1,557 |
| Round 5 | 16,083 | 172 / 273 | 18.18 | 21.83 | 30 / 1,557 |
| Round 6 | 17,766 | 265 / 273 | 18.40 | 23.04 | 35 / 1,557 |

The sentence comparison covers 1,557 development rows, including 187 in the question group. Neither dictionary run exceeded round four on either score. The standalone term “where” improved, while “Where are you?” still fails without the existing grammar draft. The eight round-six word misses were sweet, shortage, spelling, moment, doll, frown, wear and cat. No independent meaning or fluency score is available.

Round six is selected only for [Try Longei](Try%20Longei.cmd). [Teach Mayek](Teach%20Mayek.cmd) retains round four. The experimental model file is 7,787,930 bytes including the original lookup table. The desktop also uses a separate 26,380-byte dictionary evidence file. The candidate is marked for local use. No software was packaged or published. The 1,161 test pairs remain reserved.

Twenty-one Python tests passed. A clean temporary profile returned the corresponding page-labelled draft for all 273 terms, bypassed the reference for neural checks, prioritized a correction after reload and replayed it on round four without overwriting the private round-six checkpoint. A hidden Tk session exercised the real worker, the first two prompts and both translation buttons. No owner feedback was used in these tests. Visual inspection and minimum-device performance still need testing.

On the 64-row development sample the guarded float scores were 18.48 and 19.06 for rounds five and six. The round-six portable decoder withheld ten outputs for number mismatches and one for repetition. All twelve sampled portable outputs matched the quantized reconstruction in each run.

## Personal correction cycle

- Every Teach submission goes to the local log. The latest usable correction takes priority for the same English input. A per-lesson update uses twelve small AdamW steps with replay from the base data and prior corrections. An interrupted session replays outstanding entries on startup.
- Numbers must agree and target words must use Meitei Mayek. The trainer records unsupported submissions and reports when an update cannot run. Development and test prompts stay outside neural training. No separate approval is needed.
- Use different sentences to check transfer. Watch for regressions on older examples. Keep the base checkpoint available and keep all user material local. Updates to the private checkpoint do not establish improvements on independent input.

## Requirements before release

1. Obtain 20 new passages for each of everyday, official, educational, literary, news, business and technical English. Have fluent readers grade minor edits, rewrites and meaning errors. Check negative clauses, proper nouns, dates and measurements. Investigate every serious error.
2. On each minimum device, run 30 trials per input type with the model loaded. Include short, long, unusually long and unpunctuated inputs. Measure from Translate to the complete first sentence on screen. Report median, p95, worst and every run over 2 seconds. Treat omissions as failures. A warm decoder timing alone does not satisfy this test.
3. Record total installed model data, peak process memory, startup, throughput and responsiveness. Interrupt a save, kill the process, reopen offline and compare with an uninterrupted run. Check intentional stop, model change, low storage, clean install, upgrade and rollback.
4. Review the exact artifact hashes and data rights before signing or distributing. Keep open gates visible until the same candidate meets every target.
