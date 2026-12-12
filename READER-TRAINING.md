# Mayek document reader · three additional training rounds

This experiment starts from source commit `0f75d46`. It changes the Windows Python document kit. The standalone Windows, web and Android releases are unchanged. For the earlier specialist experiment see [DOCUMENT-TRAINING.md](DOCUMENT-TRAINING.md).

## What is in the kit

The English to Meitei Mayek model retains the original pruned int8 IndicTrans2 Rotary checkpoint. A byte difference file, `.work/reader/phrasing.delta`, reconstructs the tuned checkpoint in memory when needed. Its SHA-256 is `f122c59d653ed28c2c0f0514762cf833c9b71b5f78712ee15797658f92a52ad6`. Both ends of the update are checked. The reconstructed model hash is `659ae8ebc27ef5634205f5ebf56bf7ae306eba7138724fa1f648e756619e1827`. Loading two models increases memory consumption.

Personal corrections retain priority. On the general translation path, Mayek also tries the updated decoder for short sentences matching the practice topics and when the first result triggers a check. It compares complete hypotheses for missing details, numbers, family terms and negative instructions. An update wins when it improves the checks or both drafts pass on a practiced topic. Hard failures preserve the source in brackets. A year-first exception requires one named calendar date, the same day, year and month and no other numbers. That line is still flagged. These are limited checks. In particular, verb meaning, pronoun references, time expressions, dialogue and tone can still be wrong.

The private trainer can learn from submitted corrections. It never trains the large document reader automatically on its own predictions. The new rounds were supervised using AI-authored corrections and replay from the supplied BPCC translation memory. No private feedback or raw IN22 files are included.

## Training and selection

The CPU trainer reads only the pinned model format, dequantizes it, caches frozen activations and updates the last three decoder layers (12,612,096 parameters). It optimizes target likelihood with a penalty for diverging from the starting distribution, keeping the leading 16 tokens plus a residual bin. Each optimizer step samples ten practice and six replay examples. Pool sizes below describe available examples after filtering. Sampling can repeat or skip examples.

| Stage | Steps | Practice pool | BPCC replay pool | Selection |
| --- | ---: | ---: | ---: | --- |
| Travel and everyday actions | 160 | 305 | 780 | Walking survived a return-to-school check and the negative bus example. Conversation weakened with an unconditional switch, so the reader keeps both models. |
| Relatives and instructions | 112 | 356 | 176 | The 32- and 64-step models still reversed a newspaper prohibition. Step 112 corrected it and retained the family relationships. |
| Manner and register | 88 | 294 | 109 | The reading-aloud, beverage and request checks improved and the previous prohibition survived. |

The last two pools each include 140 earlier examples. The new exercises were inspired by errors in the journey, reading room, letter, family visit and museum examples. Their exact English prompts were excluded. They are useful diagnostics and no longer independent tests. The market and library are practice. The school outreach passage was written after weight selection. All 15 sentences were translated by the general or updated IndicTrans2 reader. A display fix for a detached Mayek mark followed the first reading. Its chrF++ score moved from 71.762 to 71.827. The previous kit scored 62.168. The letter fell from 63.866 to 60.072.

## Broader checks

IN22-Gen and IN22-Conv are AI4Bharat benchmarks distributed through [mteb/IN22-Gen](https://huggingface.co/datasets/mteb/IN22-Gen) and [mteb/IN22-Conv](https://huggingface.co/datasets/mteb/IN22-Conv). A deterministic shuffle with seed 7831 allocated 96 development examples per set. We excluded fingerprints of all IN22 English prompts from these training rounds, including digit variants. Pretraining exposure of the upstream model is unknown. The remaining examples were checked after the second stage and again after the final stage. The final style exercises came from the passage reviews. No final benchmark translations were used for gradient updates or checkpoint selection.

| IN22 split | Rows | Previous → new chrF++ | With withheld lines scored empty | Gaps |
| --- | ---: | ---: | ---: | ---: |
| General | 928 | 46.543 → 46.578 | 42.632 → 43.109 | 70 → 60 |
| Conversation | 1,407 | 42.494 → 42.451 | 42.072 → 42.029 | 9 → 9 |

The benchmark isolates the reader without personal memory, small specialist, segmentation or paragraph context. The initial column measures chosen hypotheses before withholding lines. It includes beam selection and model routing. The paired 95% bootstrap intervals on those changes span zero in both sets. Six general examples were recovered by checking date order. A single over-limit source was counted as a gap on both sides. SacreBLEU chrF++ uses word order 2, normalizes Mayek digits to ASCII and removes spaces before common punctuation. It does not measure semantic accuracy.

The book stress test uses the source described in [the previous experiment](DOCUMENT-TRAINING.md). SHA-256 of the prepared file is `e7037b2690a81584910cb1c9a134cc1c82827c7e5c3a5fb34a6890eed5809b00`. Six contextual suggestions are separate editorial work. See the review for remaining errors. The English book is by Lewis Carroll, via [Project Gutenberg](https://www.gutenberg.org/ebooks/11).

## Reproduction

Use a clean directory and Python 3.12 or newer. The run used Linux x86-64, Python 3.12.14, torch 2.15.0+cpu, numpy 2.5.5, sentencepiece 0.2.3, CTranslate2 4.9.3, sacremoses 0.2.0, PyArrow 26.0.1 and SacreBLEU 2.6.0. Copy the supplied kit's clean `.work` to the source directory **without** its personal folder or the updated `phrasing.delta` file. The clean reader folder should contain only the five original model and vocabulary files. Use a new experimental output directory. Cached comparisons and training outputs are overwritten.

Download the two IN22 test Parquet files to `.work/roundB/Gen.parquet` and `.work/roundB/Conv.parquet`. Obtain the target SentencePiece model from the same revision as [the packing script](tools/document_engine.py). The loader checks input hashes. Run from the source root.

```sh
python -m pip install -r training/requirements-adapt.txt
mkdir -p .work/roundB
for name in Gen Conv; do
  curl -fL "https://huggingface.co/datasets/mteb/IN22-$name/resolve/main/test.parquet" -o ".work/roundB/$name.parquet"
done
curl -fL 'https://huggingface.co/adalat-ai/ct2-rotary-indictrans2-en-indic-dist-200M/resolve/ee04de9a86e42920ac310a0fe5a1505c85671b68/en-indic-200m-ct2/ctranslate2_model/vocab/model.TGT' -o .work/model.TGT
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
python training/check_rotary.py
python training/adapt_reader.py .work/model.TGT --threads 1 --label C
python training/choose_reader.py .work/reader .work/roundB/C{12,32,64,112,160}
python training/adapt_reader.py .work/model.TGT --continued --label E --threads 1 --replay 180 --steps 112
python training/check_revision.py .work/roundB/E{32,64,112}
python training/adapt_reader.py .work/model.TGT --continued --style --label F --steps 88 --threads 1 --replay 112 --lr 0.00003
python training/check_revision.py --style .work/roundB/F{64,88}
python training/reader_update.py .work/roundB/F88 .work/roundB/release
python training/quality_eval.py blind .work/reader
python training/paired_eval.py release blind
python training/compare_reader.py in22 release
python training/compare_reader.py passages release
python tools/document_kit.py Mayek-Documents-Updated.zip .work/roundB/release
python -m unittest discover -s training
```

Intermediate checkpoint hashes are pinned because numeric results can vary across environments. The source archive includes binary differences under `checkpoints/`. To reproduce evaluation without retraining, run `python training/restore_readers.py checkpoints` from the clean source root before the reader_update command. The original matching general-model outputs are reused by paired_eval in the same batch order. The complete run can alternatively be checked with `python training/quality_eval.py blind .work/roundB/release`. The benchmark excludes file-only display fixes.

To regenerate the report, use the supplied aggregate measurements and per-passage files in `.work/roundB`, then run `python tools/adaptation_report.py`. The report is written one level above the source root. To recompute book checks from real runs use `python training/book_review.py source.txt previous.txt updated.txt` with both associated review logs present.
