# Mayek · News, magazine features, poetry and prose

This experiment extends the [360-step reader](READER-TRAINING.md) from source commit `e2bdc67`. The Windows document kit contains four additional sets of decoder weights. Beta 1, Android and the browser app remain unchanged.

## Translate a file

Follow [START-HERE.txt](START-HERE.txt). Choose a UTF-8 text file and select a style. The four matching files under `examples` contain only English. Select General for everyday writing. From the kit folder you can also use the command line.

```sh
python training/reader.py --genre news examples/news.txt report.txt
python training/reader.py --genre magazine examples/magazine.txt feature.txt
python training/reader.py --genre poetry examples/poetry.txt poem.txt
python training/reader.py --genre prose examples/prose.txt story.txt
```

Keep each verse on its own line and leave blank lines between stanzas. Dialogue tags such as “she asked” stay with a preceding quoted question when the reader recognizes the pattern. Paragraphs are preserved. Translation remains local to one line or sentence, with limited geographical context. Long sentences can be split and flagged. A repeated line can reuse a draft within the same document.

Saved personal corrections have priority. Each new style uses a separate neural model, tries alternative hypotheses and can fall back to the original base model for flagged passages. The news checks recognize seven weekdays and a few spellings of Imphal, Thoubal and Manipur. They cannot detect every substitution. Review the log and the whole draft with a fluent speaker, especially omissions, attribution, timing, speech level, relationships and metaphors. Brackets ⟦…⟧ mark English requiring translation.

## Comparison

The trained models still fall short of the references on unfamiliar writing. The final comparison covers one six-line piece per genre. The first reading used the 1,008-step weights before inspecting these pieces. Only the output checks changed after that reading. Both readings used the same weights.

| Final pieces | Lines | General chrF++ | First reading | Shipped checks |
| --- | ---: | ---: | ---: | ---: |
| Bus service report | 6 | 58.26 | 69.80 | 69.80 |
| Garden feature | 6 | 45.59 | 53.55 | 51.92 |
| Raindrop poem | 6 | 42.51 | 39.32 | 38.09 |
| Station scene | 6 | 52.27 | 68.59 | 68.51 |
| Combined corpus | 24 | 50.81 | 60.28 | 59.65 |

One of the 24 lines matched my reference exactly in the shipped version. The sample is small. The later checks restored the father in the station scene, buckets in the garden, and a consistent term for sky in the poem. They lowered the wording score slightly. The poem still loses the speaker's hesitation in the final line. The draft of the bus report does not clearly mark the departure point. No automatic warning was raised for those two issues.

| Other material | Lines | General chrF++ | Shipped chrF++ | Shipped exact matches |
| --- | ---: | ---: | ---: | ---: |
| Original lessons | 68 | 47.73 | 99.83 | 67 |
| Development corrections | 36 | 53.34 | 99.43 | 35 |
| Workshop corrections | 55 | 48.08 | 99.56 | 53 |
| All taught lines | 159 | 49.05 | 99.64 | 155 |
| Additional comparison used to design drills | 48 | 49.36 | 61.99 | 2 |

The 55 workshop lines scored 50.84 with the 528-step genre models before being taught. The additional 48 lines scored 58.21 at step 864 before refinement. For example, the first radio interview draft swapped the speaker’s elder brother for an elder sister. The revised draft retained the brother. The length of his career still needs review. Another remaining error blurs holding a bag with lifting it up. A full match on lessons would measure recall alone.

The source archive preserves the first readings of the final pieces in `blind.json`, plus the shipped drafts in `fresh.json` under each genre. Open the offline review file to compare full pieces and individual lines. A new run with today's code only produces the current checks for the final pieces.

## Verification

The extracted kit reproduced all four example outputs and logs using its command-line reader on Linux. An additional stress check repeated each six-unit final text 1,000 times and compared the output to 1,000 copies of the six-unit draft. All 24,000 units and the intervening CRLFs matched. This measures segmentation, caching and coverage. The Windows launchers and Tk picker still need a Windows test.

All English pieces and reference translations were written by an AI for this experiment. Events and interviews are fictional. These references are one reading of the text and have no independent native-speaker certification. Exact matches use literal text including punctuation. Corpus chrF++ uses SacreBLEU with word order 2 and normalizes digits and whitespace. It measures wording overlap, with 100 for identical text. A high score can conceal a factual error.

Both readers translated the same complete documents using empty personal profiles. The baseline is General including the previous everyday update and its usual routing. Scores include fallback output and any brackets. The evaluation aligns each line or sentence by source span, including cases where General split off the speaker. The new styles have no reference lookup. The test prompt check masks digits and looks for matches in the shipped memory, previous reader practice and each genre training index. It cannot rule out similarity to the original pretrained model’s data.

## What changed in training

Each style began from the same pinned parent and used the last three decoder layers, 12,612,096 trainable parameters per style. All four weights remain separate. Each delta is made against the same original int8 reader. Hashes are checked on reconstruction. Training used teacher forcing with a penalty for departing from the starting distribution and replay from the bundled BPCC translation memory. Only edited reference targets were used for the new lessons. A retained target piece can be assembled from shorter known pieces when the pruned vocabulary lacks it.

| Phase | Added steps per style | Content across styles |
| --- | ---: | --- |
| Original lessons | 192 | 68 authored lines and 706 exercises |
| Focused practice | 144 | 294 additional exercises on duration, agency, time, attribution and address |
| Corrections | 192 | 36 lines from the first development reading, including one repeated verse |
| Workshop | 336 | 55 additional lines, including one repeated verse, after reading the 528-step drafts |
| Refinement | 144 | 76 new drills on relationships, actions, status and address, plus review of the six remaining differences in the lesson texts |

The first two stages draw nine practice items and three replay items per step. The correction stage assigns three practice slots to the first corrections. The workshop assigns four to the new pieces, three to the earlier authored lines, two to drills and three to replay. Each stage draws from 110 eligible replay items per style. Sampling repeats examples. The training logs count distinct prompts per stage after filtering. The `dev` and `workshop` files were used for corrections and measure familiarity after that point. The `test` files were scored at 864 steps. Those mistakes informed later drills and checks without adding the 48 prompts to training. The `fresh` files were held back until the 1,008-step models were complete. Each refinement batch draws five earlier lessons, two difficult lessons and two new exercises plus three replay pairs. The magazine model had no remaining lesson errors, so it uses four new exercises instead of two.

## Reproduce on CPU

Use a clean checkout or the supplied source archive. The archive includes the four final deltas and JSON results. For a repeat run, keep those results separate as a record. Copy the genre kit’s clean `.work` folder to the source root before running the kit. Never include a personal profile. Use the [previous run’s dependencies and input downloads](READER-TRAINING.md) for IN22-Gen, IN22-Conv and the pinned target tokenizer. Put the two Parquet files under `.work/roundB` and the tokenizer at `.work/model.TGT`. Those public inputs are verified by hash. The following Bash commands run from the source root. The full run stores multiple large checkpoints. Allow about 15 GB of free space.

```sh
python -m pip install -r training/requirements-adapt.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
python training/pack_genres.py --prepare .work/reader
for style in news magazine poetry prose; do
  python training/train_genre.py "$style" .work/model.TGT
  python training/train_genre.py "$style" .work/model.TGT --revise --steps 144 --lr 0.000035
  python training/train_genre.py "$style" .work/model.TGT --teach --steps 192 --lr 0.000035 --penalty 0.065
  python training/score_genre.py "$style" 0 48 96 144 192 240 288 336 384 432 480 528
done
python training/pack_genres.py --steps 528 528 528 528
python training/genre_eval.py --step 528
for style in news magazine poetry prose; do
  python training/train_genre.py "$style" .work/model.TGT --workshop --steps 336 --lr 0.000045 --penalty 0.035
done
python training/pack_genres.py --steps 864 864 864 864
python training/genre_eval.py --step 864
for style in news magazine poetry prose; do
  python training/train_genre.py "$style" .work/model.TGT --refine --steps 144 --lr 0.00004 --penalty 0.04
done
python training/pack_genres.py --steps 1008 1008 1008 1008
python training/genre_eval.py
python tools/genre_report.py Mayek-Genre-Review.html
python tools/document_kit.py Mayek-Genres.zip .work/genres/release/reader
```

The historical workshop and 864-step measurements use the automatic checks in place before the last round. The final code adds checks for borrowed versus returned books, drawing, negative perfect forms, poetic address, sibling relationships, the time of night, parent substitutions, possession, some vocabulary and repetition. Repeating the earlier measurement under those checks can change warnings and which draft is selected. CPU kernels and package versions can also affect results. See [model and font notices](DOCUMENT-NOTICES.txt).
