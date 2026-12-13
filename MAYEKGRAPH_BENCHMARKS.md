# MayekGraph pilot results

**Decision on 13 December 2026** — Keep the Beta 3 Fiction weights. Offer graph assistance as an opt-in preview. It recovered five expected grammatical cues. Neither fine-tuning run justified changing the weights. The pilot supplies no evidence of an overall gain in fluency or document coherence.

## What changed in actual translations

For “Has the girl eaten yet?” the original draft was **ꯅꯨꯄꯤꯃꯆꯥ ꯑꯗꯨ ꯆꯥꯗ꯭ꯔꯤꯕ꯭ꯔꯥ?**. The graph-assisted draft was **ꯅꯨꯄꯤꯃꯆꯥ ꯑꯗꯨ ꯆꯥꯔꯕ꯭ꯔꯥ?**. The final verb now matches the affirmative perfect question in the supplied table. The corresponding negative question kept its negative ending.

| Test group | Original cues | Adaptive cues |
|---|---:|---:|
| Perfect questions, both polarities | 4/10 | 8/10 |
| Past negative questions | 2/2 | 2/2 |
| Negative commands | 2/4 | 3/4 |
| WH words | 4/4 | 4/4 |
| Rice senses, literal bucket and recipient | 4/4 | 4/4 |
| All surface checks | 16/24 | 21/24 |

The five changes were probes 3, 5, 7, 9 and 13. No previously matched cue disappeared. A hit requires an expected substring and the original number of question marks. A hit can still be wrong. For “Don't go there alone!” the prohibition became ꯆꯠꯀꯅꯨ, but ꯃꯐꯝꯁꯤꯗꯥ still suggests “here”. The remaining misses were an unlisted contraction in “Has your father eaten yet?”, an apparent past form in “Hasn't the boy drunk water yet?” and a repetitive draft of “Do not go outside today.” A review flag is a request for inspection. It does not count as a confirmed error.

## Live comparison

One run per configuration, 98 inputs each. Gen and Conv are the two IN22 samples of 32 items each. BLEU lists Gen then Conv. The last two suites are the 24 probes and 10 short discourse, scope and idiom prompts. More detail is available in [the machine-readable results](training/mayekgraph/results.json).

| Configuration | Gen chrF++ | Conv chrF++ | BLEU Gen / Conv | Cues / 24 | Wall s | Mean ms | CPU % | Flagged / 98 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A · original | 42.357 | 44.649 | 15.572 / 14.611 | 16 | 60.473 | 617.1 | 123.8 | 16 |
| B · lexical | 42.357 | 44.649 | 15.572 / 14.611 | 16 | 62.779 | 640.6 | 122.7 | 17 |
| C · grammar and morphology | 42.357 | 44.649 | 15.572 / 14.611 | 21 | 62.195 | 634.6 | 124.0 | 27 |
| D · semantic and idiomatic | 42.357 | 44.649 | 15.572 / 14.611 | 21 | 60.462 | 617.0 | 123.9 | 27 |
| E · full context | 42.357 | 44.649 | 15.572 / 14.611 | 21 | 63.391 | 646.9 | 124.6 | 29 |
| Adaptive · original weights | 42.357 | 44.649 | 15.572 / 14.611 | 21 | 59.976 | 612.0 | 124.6 | 29 |
| F · trial 1 direct | 42.081 | 44.011 | 15.640 / 14.626 | 16 | 62.653 | 639.3 | 123.6 | 17 |
| G · trial 1 full context | 42.081 | 44.011 | 15.640 / 14.626 | 21 | 59.705 | 609.2 | 124.7 | 29 |

B through E add capabilities cumulatively. All original-weight modes preserved the exact 64 IN22 translations and all 10 discourse drafts. Context and sense checks sometimes added warnings. No source was copied verbatim. Each mode produced one mixed-script Gen output, which may be legitimate. The original had no question-count discrepancies. Both trial 1 modes introduced one on the probes.

## Training experiments

The BPCC-H training memory supplied the parallel targets. Graph links selected examples by construction. Mined phrases and machine corrections had no independent approval and did not enter training. These experiments therefore test graph-guided sampling and targeted fine-tuning. Distillation from new human-approved corrections remains unmeasured.

- **Trial 1** trained 12,612,096 parameters across three decoder layers on 125 targeted and 127 replay pairs. Four selected pairs could not be encoded. After 32 steps, 13 of 64 IN22 drafts differed. Conv chrF++ fell by 0.638, beyond the 0.5 tolerance. Reject.
- **Trial 2** trained 4,204,032 parameters in one decoder layer on 125 targeted and 251 replay pairs. Eight pairs could not be encoded. After 24 steps the screening replay gave 41.801 Gen and 44.574 Conv for both direct and assisted translation. The Gen drop was 0.556. Direct and assisted cue counts remained 16 and 21.
- **Fresh check of trial 2** compared direct translation with the parent on 32 more items per domain. Gen chrF++ fell from 44.943 to 44.743 and BLEU from 12.131 to 11.990. Conv chrF++ fell from 39.859 to 39.545 and BLEU from 7.595 to 6.682. There was one additional mixed-script output and one extra question-count mismatch. Reject.

## Measurement limits

The Linux CPU run used two CTranslate2 threads. Timings exclude model load. CPU is process time divided by wall time, with 100% representing one core. Host contention and run order affect wall time. There is no demonstrated adaptive speedup. Replaying fixed beams isolated the remaining processing at 39.10 ms for A, 68.46 ms for E and 64.58 ms for adaptive over 98 inputs. This amounts to approximately 0.30 ms and 0.26 ms extra per input respectively. The small preview graph and research graph reproduced all 784 live drafts in paired replay.

Linux peak RSS measured in separate processes on the same 20 development prompts was 506.07 MiB for A, 506.53 for E and 506.37 for adaptive. Per-suite peaks in the JSON are cumulative within a process that repeatedly loads models and reached 1,208.2 MiB. The research database was 17,829,888 bytes. The preview uses 110,592 bytes. Retrieval component tests on known examples returned 10 expected facts and abstained on 6 ambiguous or unsupported cases with zero false hits or misses. This is a narrow implementation test.

The original pre-edit run took 39.534 s for Gen and 12.767 s for Conv. All 64 drafts matched A. The project loader checks both IN22 parquet hashes and shuffles each domain with seed 7831. Screening uses Python slice [256:288], confirmation [288:320]. Scoring uses the project's digit and whitespace normalisation, chrF++ with word order 2, and SacreBLEU with 13a tokenisation.

Normalised source fingerprints had no matches between the 64 screening inputs and the original training memory, adaptation sample or local Fiction training splits. The harness also checks screening prompts against the trial manifest and active example and error rows. The confirmation slice is disjoint from screening and the trial manifest. The IN22 benchmark has been used in earlier work. Unknown pretraining overlap, paraphrases and missing BPCC document IDs prevent a guarantee of complete independence. The synthetic probes deliberately exercise known rules. A preliminary comparison informed a safeguard against repetition, so treat these results as exploratory.

**Human review is pending.** The blinded form contains 117 distinct drafts from the 98 inputs with identical alternatives collapsed within each input. Keep the matching key with the coordinator. Obtain independent native assessments of meaning and naturalness on the 1–5 scales, critical changes of meaning, names, register, ambiguity, omissions, discourse and idioms. Compare alternatives within each source and adjudicate disagreements. Never use these prompts or proposed corrections for training. No native error rate, validated semantic score or book-length result is available.

## Repeat the comparison

Follow [training preparation](MAYEKGRAPH_TRAINING_INTEGRATION.md) first. The pilot used Python 3.12.14, CTranslate2 4.9.3, PyTorch 2.15.0+cpu, SacreBLEU 2.6.0, PyArrow 26.0.1, NumPy 2.5.5, SentencePiece 0.2.3 and sacremoses 0.2.0. Start with unused paths. The model and corpora stay local.

```sh
export PYTHONPATH=training:tools OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
mkdir .work/scores .work/trial-reader .work/conservative-reader
for destination in .work/trial-reader .work/conservative-reader
do
    cp .work/reader/{config.json,model.bin,model.SRC,source_vocabulary.json,target_vocabulary.json} "$destination/"
done
cp .work/experiment/candidate.delta .work/trial-reader/fiction.delta
cp .work/conservative/candidate.delta .work/conservative-reader/fiction.delta
python -m mayekgraph.retrieval_check .work/train.sqlite
python -m mayekgraph.bench .work/reader .work/scores/base.json
python -m mayekgraph.bench .work/trial-reader .work/scores/trial.json
python -m mayekgraph.bench .work/reader .work/scores --compare .work/trial-reader .work/train.sqlite .work/experiment/run.json --live
python -m mayekgraph.bench .work/reader .work/scores --compare .work/trial-reader .work/train.sqlite .work/experiment/run.json
python tools/mayekgraph_review.py .work/scores/live-review.jsonl .work/blind.html
python -m mayekgraph.confirm .work/reader .work/conservative-reader .work/conservative/run.json .work/confirm.json
```

To screen the conservative model as F and G, repeat both captures and the comparison in a fresh scores directory with the conservative reader and manifest. Each review file is randomly ordered and requires its own key.
