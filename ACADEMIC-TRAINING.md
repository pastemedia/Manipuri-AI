# Academic mode for English school tests

Use the Academic document kit in a new folder. Follow [START-HERE](START-HERE.txt), choose **Translate document.cmd**, open `examples/academic.txt` and select **Academic · tests and exam papers**. For a command-line run after setup, use Python from the kit environment.

```sh
python training/reader.py --genre academic examples/academic.txt draft.txt
```

The reader translates questions without answering them. It works with UTF-8 plain text. Put one item per line with spaces after the question number or choice label. The example is an original Class 7 paper worth 40 marks with 22 numbered questions. It covers reading comprehension, science, mathematics and social science. The kit also retains the General, News, Magazine, Poetry and Prose readers.

## Comparison with my translations

The questions and references are AI-written. Have a fluent subject teacher compare each item with the English before giving it to students. Inspect the draft and its review log for omissions, negation, numbers, word limits, units, technical vocabulary and changes to what a question asks. Different phrasing can be valid. Even one changed word can affect the answer.

| Set | Language items | General exact | Academic exact | General chrF++ | Academic chrF++ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Class 7 paper | 30 | 0 | 22 | 52.02 | 93.74 |
| Second set | 16 | 1 | 7 | 41.44 | 80.51 |
| Unseen items | 12 | 0 | 6 | 43.60 | 83.49 |

The raw decoder matched 149 of 153 taught lines. The packaged reader matched 153 of 153. The practice score measures recall of the chosen references. It excludes the 186 initial drills, 46 follow-up exercises and 110 replay pairs. On the paper, the raw decoder scored 94.64 chrF++ on the 30 language items and the reader reproduced all 13 layout controls exactly.

Before related practice, Academic scored 68.33 chrF++ with 3 exact matches on the paper and 70.11 with 4 exact matches on the second set. The early paper translated afternoon as evening and asked students to write instead of drawing a leaf. The first reading of the second set lost the contrast between a hill and a mountain.

The last three raw checkpoints each matched 149 taught lines. Academic mode prefers candidates that keep the school term for mountain and makes the companion explicit in certain travel questions. Those changes account for the four additional exact matches. A small glossary can restore distinct terms when all candidates repeat one noun in a simple comparison. It handled one item on the second set, bringing the result from 6 to 7 exact matches. The log flags glossary use for review.

The unseen set still shows why review matters. One translation says the children travelled on the river by boat, losing the fact that they crossed it. The recycling prompt could also be read as simple reuse. Some differences, such as spelling variants of “orange”, are less consequential.

The 30 language items in [the paper](training/academic/paper.txt) include passage sentences, instructions and questions. The General reader received the same English sentence bodies without layout. Academic processed the complete paper. Both ran with empty personal profiles. The evaluation strips item labels and mark boxes before scoring, checks their preservation separately and counts bracketed output as delivered. The 13 layout checks cover headings, the choice row and maths commands handled by rules. The 16 [second-set lines](training/academic/fresh.txt) include a new story and questions with both new and familiar structures.

No paper, second-set or final prompt occurred in the academic training indices, even with digits masked. The audit also checks the reader training pools, the included translation memory and the reserved BPCC and IN22 prompts. It cannot check all the original pretraining data. The first reading of the paper was at step 816. Its errors and the next reading shaped later exercises. The second set was first read at step 1,248. Those results informed vocabulary practice. The [12 final items](training/academic/unseen.txt) were held out from all decisions about training and scoring. None of these small sets is large enough to estimate performance across grades, exam boards or subjects.

Exact means character-for-character equality, including punctuation. Corpus chrF++ uses SacreBLEU with word order 2 and normalizes digits, spacing and spaces before punctuation. It measures wording overlap on a 0–100 scale. The HTML report compares each draft against the reference and includes the full papers. The training archive also contains the raw decoder outputs.

## Training history

Starting from the 360-step everyday model, each round updated the same 12,612,096 weights in the final three decoder layers. Each batch included three examples from a pool of 110 BPCC replay pairs and nine academic examples. The packaged update applies directly to the original pruned int8 reader. The packer checks the original, verifies the parent and reconstructs the saved model byte for byte. The runtime uses no exam reference file.

| Cumulative steps | Material introduced | What changed |
| ---: | --- | --- |
| 288 | 35 instructions and 186 variations | The decoder matched 32 of 35 instructions and 1 of 48 upcoming lessons. |
| 576 | 28 passage and subject lines plus 20 questions | It matched 82 of 83 taught lines and 4 of 24 trial lines. |
| 816 | 24 trial corrections and extra practice on the missed lesson | It matched all 107 taught lines. The separate paper exposed confusion about time and actions. |
| 1,008 | 46 exercises on time, drawing, writing, possession and sources | The reader recovered the afternoon opening time and asked students to draw and label the leaf. |
| 1,248 | 30 new lines and one revised science reference | The new reference describes heating water without specifying a fire. |
| 1,392 | 16 vocabulary lessons and a spelling revision | The reader practised comparisons, reverse order and walking. It matched 147 of 153 taught lines. The spelling of “chairs” follows the earlier article and community exercises. |
| 1,536 | Extra practice on the six remaining lesson errors | The training program selected misses from the lesson drafts, including mountain, walking and shelves. |

[Exam handling](training/exam.py) preserves recognized labels, trailing marks, answer lines, choice spacing and common formulae. Some headings, fixed maths commands, word limits and quoted vocabulary tasks have rules. Unsupported expressions can remain in English with a warning. Academic checks for likely lost negatives and other changes of meaning. These checks can miss errors and flag good translations. Teach personal corrections on the sentence body without numbering or marks.

## Reproduce on CPU

Use a clean source tree. Keep a separate copy of the recorded results. Copy the clean Academic kit’s `.work` directory into the source root before running the kit. Exclude personal profiles. Follow [the reader input instructions](READER-TRAINING.md) for IN22-Gen, IN22-Conv and the pinned target tokenizer. Put the Parquet files in `.work/roundB` and the target tokenizer at `.work/model.TGT`. The training code verifies the input hashes. Allow about 7 GB for intermediate checkpoints. Run these Bash commands from the source root.

```sh
python -m pip install -r training/requirements-adapt.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
python training/pack_genres.py --prepare .work/reader
python training/train_academic.py .work/model.TGT
python training/score_academic.py 0 96 192 288
python training/train_academic.py .work/model.TGT --revise
python training/score_academic.py 384 480 576
python training/train_academic.py .work/model.TGT --correct
python training/score_academic.py 672 768 816
python training/eval_academic.py --step 816 --source .work
for f in paper.json practice.json raw.json output.txt; do
  cp ".work/academic/$f" ".work/academic/816-$f"
done
python training/train_academic.py .work/model.TGT --contrast
python training/score_academic.py 912 960 1008
python training/eval_academic.py --step 1008 --source .work
for f in paper.json practice.json raw.json output.txt; do
  cp ".work/academic/$f" ".work/academic/1008-$f"
done
python training/train_academic.py .work/model.TGT --extend
python training/score_academic.py 1104 1152 1200 1248
python training/eval_academic.py --step 1248 --source .work
for f in paper.json practice.json raw.json output.txt fresh.json; do
  cp ".work/academic/$f" ".work/academic/1248-$f"
done
python training/train_academic.py .work/model.TGT --vocabulary
python training/score_academic.py 1296 1344 1392
python training/eval_academic.py --step 1392 --source .work
for f in paper.json practice.json raw.json output.txt fresh.json unseen.json; do
  cp ".work/academic/$f" ".work/academic/1392-$f"
done
python training/train_academic.py .work/model.TGT --reinforce
python training/score_academic.py 1440 1488 1536
python training/eval_academic.py --step 1536 --source .work
python tools/academic_report.py Mayek-Academic-Review.html
python tools/document_kit.py Mayek-Academic.zip .work/academic/release/reader
```

The extracted kit reproduced the paper, second set, unseen set and practice translations with the Linux command-line reader. Its checksums and all 43 paper log records were verified. The Windows launcher and style picker still need a Windows test.

Training uses seed 226. The last stage reads the lesson drafts from the previous stage. If every one is already exact on your machine, stop at that stage. CPU kernels and dependency versions can change the scores. Earlier checkpoints were measured as the exercises and review checks evolved, so reruns may have additional scores or warnings. The original science target is used through step 1,008. Step 1,392 introduced the chair spelling used in the earlier document reader. The archive retains the recorded drafts before the final vocabulary and phrasing checks. See [model and font credits](DOCUMENT-NOTICES.txt).
