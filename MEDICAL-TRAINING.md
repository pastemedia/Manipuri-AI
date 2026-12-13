# Medical translation into Meitei Mayek

Mayek's **Medical** mode drafts English clinical notes, patient interviews, laboratory reports, discharge summaries and health information in Meitei Mayek. It runs offline after setup in the Python document kit for Windows. The standalone Windows, Android and web apps are unchanged.

**Before anyone uses a draft for care, a clinician fluent in both languages must compare every line with the English.** The examples and reference translations are AI-written, fictional and have no clinical validation. No patient records were used for the new lessons. A fluent sentence can still reverse a result, misidentify a symptom or change a medicine instruction.

## Try the reader

Extract the entire Windows kit into a new writable folder. Install Python 3.13 x64 with Tk and the Windows Python launcher. Run `Set up Mayek.cmd` with internet access once. Open `Translate document.cmd`, select an English UTF-8 text file and choose **Medical · clinical notes and patient information**. See [START-HERE.txt](START-HERE.txt) for setup and file handling.

The command line works from the extracted kit folder after setup.

```powershell
.\.venv\Scripts\python.exe -X utf8 training\reader.py --genre medical examples\medical.txt cases.txt
.\.venv\Scripts\python.exe -X utf8 training\reader.py --genre medical examples\medical-fresh.txt separate.txt
```

Use one heading, labelled value or paragraph per line and leave a space after a list number. For example, the reader translates the label in `Blood pressure: 118/76 mmHg` and preserves the value. Keep names, dates, measurements and medicine names on labelled lines. Check the draft for English left in place. Some inline measurements, prescriptions and unfamiliar drug names cause the whole line to be copied for manual translation. A narrow rule handles a few simple dosing patterns and always requests review. It cannot verify a prescription.

The companion `.review.jsonl` log contains the original text, draft, method, source offset and warnings. Treat it as sensitive. Use a new destination each time. Only use de-identified text for feedback. Saved personal corrections can affect the reader and are also checked. Translation does not retrain the distributed weights.

The checks in [clinical.py](training/clinical.py) can flag or withhold some drafts involving negation, allergies, side of the body, test results, blood pressure, urgency, dose, timing or units. Text in ⟦brackets⟧ needs translation. Check unflagged lines too. For instance, dizziness and a headache can both involve the word for head. Feeling nauseated and having vomited are different symptoms. The checks cover specific expressions and can miss other wording.

## How the model learned

The [medical training files](training/medical) pair English with my Meitei Mayek translations. The reader uses the trained decoder to translate the sentences. The Windows kit includes the English sample documents without the paired reference files. Common headings, form fields and list labels have separate layout rules.

I started from the verified 360-step everyday reader. AdamW updated 12,612,096 parameters in decoder layers 15–17, with the encoder and other layers frozen. Each batch mixed nine medical examples with three general examples drawn from 110 BPCC replay pairs. After each round I compared first choices to my references and gave extra practice to the sentences that still differed. The medical update is stored as a delta against the original int8 base. The packer checks that it restores the trained model exactly. Other reading modes keep their original weights.

| Step | Comparison and correction |
|---:|---|
| 0 | The starting decoder matched 2 of the first 60 lessons. |
| 144 and 336 | After training with 52 additional variations, first choices matched 54 and then 59 of 60. Before teaching the five practice documents, only 2 of their 25 sentences matched. |
| 624 and 768 | All 60 lessons and 24 of the 25 document sentences matched directly. The remaining difference was spacing within the word for pharmacist. The standard script cleanup resolved it. |
| 768 | The decoder matched 4 of 35 new sentences on consent, pregnancy, disease and health education before learning them. |
| 1,056 to 1,344 | The reader recovered a missing discharge action. A different opening word remained in the request for an interpreter. |
| 1,376 | After 32 SGD steps on one 512-value embedding row, the interpreter sentence matched. The reader matched all 120 taught sentences. Before the next round the decoder matched 0 of 20 additional handover and medicine safety examples. |
| 1,616 | The new 20 examples matched. The opening word in the interpreter request changed again. |
| 1,675 | A further 59 updates to one embedding row restored all 140 reader matches. The first choice matched 3 of 10 new pain and mobility examples. |
| 1,819 | The new examples still had seven differences, including the verb for walking and the negative ending for headache. The 140 earlier examples retained their matches after spacing cleanup. |
| 1,915 | Selected the first measured checkpoint where the ten new examples and all 140 earlier sentences matched after spacing cleanup. |
| 1,963 and 2,011 | The earlier match count held at 1,963. At 2,011 the first decoder choice for the interpreter request failed to finish. The extra training did not improve the result. |

## What the scores mean

These results use a clean profile with no saved corrections. The first choice is the decoder's highest-ranked output. The document reader can select a different complete translation after checking the words and grammar. It can also compare a flagged draft with the general decoder. All scored sentences in the selected Medical run came from the medical decoder. Headings, form values and list numbering are excluded from the sentence scores.

| Material | First medical choice | Medical reader | General reader |
|---|---:|---:|---:|
| 150 individually written teaching sentences | 149/150 | 150/150 | — |
| Five development documents | 21/25 | 25/25 | 1/25 |
| Two further passages, before the final action check | 9/10 | 9/10 | 0/10 |
| Same two passages, after the action check | 9/10 | 10/10 | 0/10 |

The extra 52 generated variations were for practice only. In the five taught documents the 10 headings and fields matched. The five development documents had 13 matching headings and fields. They cover a patient interview, a nursing note, test results, a referral and follow-up instructions.

The development reader progressed from 8 exact sentence matches at 768 steps to 13 at 1,200, 14 at 1,376 and 21 at 1,675. After training on pain and mobility, checks for severity, negative endings and past test results helped select a matching translation for every sentence. The first medical draft of an emergency instruction lost the severity of chest pain. The reader selected another draft that preserved it. The first draft of a headache denial lost the negative. Read the English alongside the output even when no warning appears.

For the last two passages, the weights were already selected. In the first run the only mismatch was “Please bring the child back tomorrow.” The model used ꯂꯥꯛꯄꯤꯌꯨ for coming back. The intended action is to bring someone back, ꯄꯨꯔꯛꯄꯤꯌꯨ. I added a check for the verb in requests to bring a person or item. The reader then chose a different candidate from the same model. The archive retains the first comparison in `1915-before-action-review.json`. The 10/10 result is a regression check after correction.

On the five development documents, corpus chrF++ was 48.818 for General, 95.852 for the first medical choice and 100 for the reader. On the two additional passages it was 35.818 for General and 96.865 for Medical before the correction. SacreBLEU chrF++ measures overlap in character and word sequences, with spacing and digits normalized. It does not measure clinical safety.

Neither the 25 development sentences nor the 10 additional ones were training pairs. The evaluation checks normalized source fingerprints against medical training indices, earlier reader samples, the trainer source pool, the BPCC exclusion index and IN22-Gen and IN22-Conv. The original pretraining data may contain similar sentences. Earlier comparisons guided related training examples, and the final reader rules reflect errors found on both sets. These are small internal tests with AI-written references. Independent bilingual clinical evaluation on new documents remains necessary.

The selected int8 decoder has SHA-256 `039d14713e54a562d48e741c3f8393af6a2d6d46366afe39faf6b81bf2f5b13f`.

## Reproduce on CPU

The training archive contains the new decoder delta, traces, scores, training indices, sources, pairs, report font and its license. Regenerate the comparison from the archive root with the report command below. The runtime kit contains the base decoder and other readers needed to use the delta.

For a new training run, work in a clean source checkout. Copy the unmodified `.work` directory from the Medical or Administrative runtime kit to the root, excluding any personal profile. Use the [reader input instructions](READER-TRAINING.md) to obtain the pinned target tokenizer `.work/model.TGT` and the two IN22 files `.work/roundB/Gen.parquet` and `.work/roundB/Conv.parquet`. The reporting step also needs `.work/mayek.ttf` and `.work/OFL.txt` from the training archive. Keep archived scores separate from the new run. Allow at least 7 GB of working space.

This run used Linux with Python 3.12.14, CPU PyTorch 2.15.0, two Torch threads and seed 513. The default output directory is `.work/medical`. For temporary storage elsewhere, set `MAYEK_MEDICAL_DIR` before training and use the same path for the report's `--out` option and the kit's reader folder. With separate copies of previous kits, `eval_medical.py --source` accepts the directory containing the previous `reader` and `specialist` folders. A fixed seed cannot guarantee identical quantization and beam choices across different hardware.

```bash
python -m pip install -r training/requirements-adapt.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
python training/pack_genres.py --prepare .work/reader
python training/train_medical.py .work/model.TGT
python training/score_medical.py 0 144 336
python training/train_medical.py .work/model.TGT --resume 336
python training/score_medical.py 624
python training/train_medical.py .work/model.TGT --resume 624
python training/score_medical.py 768
python training/eval_medical.py --step 768
python training/train_medical.py .work/model.TGT --resume 768 --steps 288 --lr 0.000071
python training/score_medical.py 1056
python training/train_medical.py .work/model.TGT --resume 1056
python training/score_medical.py 1200
python training/eval_medical.py --step 1200
python training/train_medical.py .work/model.TGT --resume 1200 --steps 144 --lr 0.000075
python training/score_medical.py 1344
python training/eval_medical.py --step 1344
python training/medical_vocab.py .work/model.TGT
python training/score_medical.py 1376
python training/eval_medical.py --step 1376
python training/train_medical.py .work/model.TGT --resume 1376 --steps 240 --lr 0.000063
python training/score_medical.py 1472 1616
python training/eval_medical.py --step 1616
python training/medical_vocab.py .work/model.TGT --step 1616 --max-steps 96
python training/score_medical.py 1675
python training/eval_medical.py --step 1675
python training/train_medical.py .work/model.TGT --resume 1675 --steps 144 --lr 0.000042
python training/score_medical.py 1819
python training/train_medical.py .work/model.TGT --resume 1819 --steps 192 --lr 0.000079
python training/score_medical.py 1915 1963 2011
python training/eval_medical.py --step 1915 --final-check
python tools/medical_report.py Mayek-Medical-Review.html --step 1915
python tools/document_kit.py Mayek-Medical.zip .work/medical/release/reader
python -m unittest discover -s training
node --test tests/sections.test.js
```

The embedding adjustment uses the first-word differences in the preceding score file. Check its output step number on a new run. If different, adjust the subsequent checkpoint numbers and the pretest steps in training/medical_data.py to match. The evaluation uses a temporary empty profile. The deployment kit is built from a file list that excludes private training and feedback.
