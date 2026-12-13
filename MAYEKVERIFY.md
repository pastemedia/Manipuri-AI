# MayekVerify

The offline Python document and practice readers append MayekVerify warnings to the existing review field after translation, including MayekGraph selections. Copy spans and bracketed source fallbacks retain their original notes. Rebuild the relevant kit to use the updated reader.

Practice retries empty and punctuation-only output once and skips punctuation-only retry candidates. If no usable draft remains it shows the source with a warning. Other new checks are advisory and preserve the draft. Existing reader blocking rules still apply.

## Check a saved trial

From the repository root run

    python training/mayekverify.py comparison.json > flags.jsonl

Each input row is [[English, reference], parent draft, trial draft]. Each output line identifies a flagged trial by one-based row, source, draft and flags. No reference is required for detection.

The checks cover missing script, numeric differences including multiplicity, question-mark counts, and repeated sequences of up to six tokens. A single word must repeat four times or a longer phrase three times. For seven or more English words, output below 35% of source letter count triggers a possible omission warning. Spelled-out numbers, abbreviations and intentional repetition can trigger review. These checks can miss omitted clauses, wrong tense and fluent mistranslations. No flags is not a guarantee of accuracy.
