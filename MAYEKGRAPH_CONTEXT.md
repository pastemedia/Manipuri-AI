# MayekGraph context preview

This optional add-on for **Mayek Documents Beta 3 on Windows** checks the meaning of some short sentences in Practice. It runs offline. The reader, Fiction weights, training memory and default launcher remain unchanged. The only model fitted in this experiment was an English idiom classifier. The measured results support a limited preview for review.

## Try it

1. Extract the preview ZIP into the directory containing `Mayek-Documents`. The new `Try Mayek Context.cmd` should be beside `Translate practice.cmd`.
2. Complete the usual Beta 3 setup if needed. Open **Try Mayek Context.cmd**, choose **Fiction**, and select `MayekContext\Examples.txt` or another English text file.
3. Compare the translated file with its source. The adjacent `.review.jsonl` includes source text, flagged drafts and reasons. Keep the log private. A previous draft or alternative can appear there.
4. Use **Translate practice.cmd** to return to normal Practice. The extra files are confined to the new launcher and `MayekContext` folder.

The extracted Python entry point translated all 13 examples on Linux with the Beta 3 reader. The Windows batch file has not been run on Windows. No Android change is included.

## Optional Words preview

Words adds a second decoder fine-tuned on short vocabulary lessons. It leaves the default reader and Context launcher alone. Extract the private Words ZIP beside the existing `Mayek-Documents` folder, open **Try Mayek Words.cmd** inside that folder and choose `MayekWords\Examples.txt` or a fresh English file. The launcher selects Fiction. Check the resulting `.words.txt` and its private `.review.jsonl` log. The extracted Python entry point translated eight examples on Linux. The Windows launcher still needs a Windows test.

For a source checkout with the Beta 3 files in place, use Python 3.12 with `PYTHONPATH=training:tools` on Linux. For a separately trained trial, see [Mixed reading](updates/mixed-reading/README.md). Its results differ from the original private preview.

```bash
python training/practice.py --graph .work/preview.sqlite --context-pack .work/context --word-update .work/words.delta example.txt
python tools/mayekgraph_kit.py .work/words.zip --context-pack .work/context --word-update .work/words.delta
```

The second reader uses extra memory. At graph levels auto, 3 or 4, it can try one more translation if the original still stands, no user glossary term matched, and exactly one supported context indicates a missing term. The [selection checks](training/mayekgraph/words.py) cover a limited range of contexts, including sibling age and software use. A successful change records the previous draft. Other text continues through the normal reader. The selector can miss alternative spellings and cannot verify the roles of every participant.

The first experiment used 489 new training pairs, 55 development pairs and 37 separate test inputs. With the same Context candidates, the expected vocabulary appeared in 24 of 37 baseline drafts and 32 of 37 preview drafts. Four drafts in each run matched the complete normalized reference. Review flags rose from 4 to 11. The 64 IN22 inputs from the shuffled slice `[400:432]` of each domain produced identical translations across the two runs. The targeted references are AI drafts with no independent language review. The results below describe the original Context experiment.

## What changes a draft

- **WordNet** supplies sense identifiers for 11,529 English verb entries and two noun phrases. Twenty targeted verb patterns can generate review hints. A smaller set of rules checks physical versus figurative uses of “kick the bucket”, disclosure versus literal “spill the beans”, approval versus a green light, and running software.
- **MAGPIE** supplies 849 searchable expressions and an English context classifier. It can suggest a reading in the review log. Its predictions alone cannot change a translation.
- **PropBank** supplies role inventories for give, send, show, lend, pay and offer. The preview checks supported past-tense statements and questions for the actor, item and recipient. In offer.01, ARG2 is the price and ARG3 is the recipient. These checks cover a small vocabulary and explicit roles.
- **PAWS-Wiki** is used only for evaluation. No PAWS examples enter the reader or training memory.

For a recognized conflict the preview checks existing translation candidates first. Some patterns allow one new English paraphrase through the same local decoder. For instance, “got the green light for the plan” can be tried as “got approval for the plan”. The candidate must satisfy checks including expected words, punctuation, glossary constraints and polarity. If no alternative qualifies, the draft stays available for review. The new replacement rules skip negatives, quoted dialogue, long sentences and unsupported structures. The preview adds no topic-based censorship or automatic learning from drafts.

The context pass requires a graph and runs with `auto`, `3` or `4`. The CLI warns and continues with the graph alone if the pack is missing or damaged. Checksums detect corruption. Use packs from trusted sources.

## Results on the Beta 3 Fiction reader

**13 of 16** additional prompts passed the expected word and punctuation checks, up from **11 of 16**. The two gains were “They got the green light for the plan” and “Can the computer run this program?” All three remaining misses used “spilled the beans” to mean disclosing information. All three modes preserved question-mark counts on all 16.

A check can miss a valid paraphrase or overlook an error. For example, “They kicked the bucket into the pond” passed despite using ꯄꯨꯈꯝ (plate) for pond. “The teacher saw the green light” lost the colour. Neither full-sentence accuracy nor native-speaker preference has been measured.

| Check | Beta 3 | Graph | Graph + selection | Graph + selection and retry |
|---|---:|---:|---:|---:|
| Earlier grammar and vocabulary probes | 16/24 | 21/24 | 21/24 | 21/24 |
| Development A | 7/16 | 8/16 | 8/16 | 14/16 |
| Development B | 5/12 | 5/12 | 6/12 | 11/12 |
| Additional prompts, separate live run | 11/16 | 11/16 | — | 13/16 |
| IN22 general chrF++ / BLEU | 42.357 / 15.572 | 42.357 / 15.572 | 42.357 / 15.572 | 42.357 / 15.572 |
| IN22 conversation chrF++ / BLEU | 44.649 / 14.611 | 44.649 / 14.611 | 44.649 / 14.611 | 44.649 / 14.611 |

The development cases guided implementation and overlap some contrast pairs. Do not pool them. The final 16 prompts were fixed after development and exercise similar patterns. They are too few to estimate general performance. Fluent reviewers should check tone, omissions, role assignment and literal false alarms before any release. Use fresh material for future comparisons.

The 360 screening entries included 32 general and 32 conversational IN22 sentences, 24 probes, 10 short documents, 10 idiom pairs, 20 ambiguous verb pairs, 10 participant swaps, 70 PAWS pairs, both development sets and 14 controls. The four modes shared original decoder candidates. The full pass requested 20 further decodes, with a median 291 ms per extra decode. No IN22 drafts changed. Relative to the graph, the context pass left all 14 controls and 10 short documents unchanged.

**PAWS and role swaps.** The PAWS sample uses seed 615 and pairs of 5–12 words with identical token counts in different orders. In every mode, identical drafts occurred for 0/50 different-meaning pairs, 5/20 paraphrases and 0/10 local role swaps. Different strings can both be wrong. This comparison found no added benefit on PAWS and does not establish correct role assignment.

**Runtime.** The separate 16-prompt run used independent decodes after warmup. Beta 3 took 4.61 seconds, Graph 4.26 seconds and Context 5.65 seconds. Review flags rose from 3 to 7 to 10. The process peak was 597 MiB. This was one Linux CPU run under concurrent load, with two decoder threads. Timing varies by device and by how often retries are needed.

**English-only classification.** The MAGPIE type-based split was filtered by document ID, keeping test documents first. Training used 5,409 examples and a vocabulary of 6,218 features. A smoothed naïve Bayes classifier used the current sentence with the marked expression masked. The threshold of 1.25 was chosen on 1,205 development examples. On 4,840 test examples with known spans it recognized 1,134/1,511 literal and 1,783/3,329 idiomatic uses. Balanced accuracy was 64.30% versus 50% for always predicting the majority class. Raw accuracy was lower at 60.27% versus 68.78%. Live phrase detection adds another possible failure. This is why the classifier only supplies review hints.

[Aggregate measurements and PAWS sample IDs](training/mayekgraph/context_scores.json) · [Original diagnostic prompts](training/mayekgraph/context_cases.py) · [Earlier benchmark setup](MAYEKGRAPH_BENCHMARKS.md)

## Reproduce the experiment

Use the project Python 3.12 environment and the Beta 3 reader with its original Fiction delta. For the builder add defusedxml 0.7.1. The benchmark uses PyArrow 26.0.1 and SacreBLEU 2.6.0. The installed preview does not need those build and evaluation dependencies.

Keep these research inputs locally in `.work/resources`. The [builder](training/mayekgraph/build_context.py) checks the expected SHA-256 values. The graph database does not import the external corpora.

| Input | Source |
|---|---|
| `dict/index.verb`, `dict/index.noun` | [Princeton WordNet 3.0](https://wordnetcode.princeton.edu/3.0/WNdb-3.0.tar.gz). Include the full Princeton notice as `WordNet-LICENSE.txt`, also supplied in the preview pack. |
| `magpie.jsonl` | [Filtered MAGPIE type split](https://raw.githubusercontent.com/hslh/magpie-corpus/master/MAGPIE_filtered_split_typebased.jsonl) by Hessel Haagsma, Johan Bos and Malvina Nissim. CC BY 4.0. No example passages are bundled. |
| `give.xml`, `send.xml`, `show.xml`, `lend.xml`, `pay.xml`, `offer.xml` | [PropBank English frames](https://github.com/propbank/propbank-frames/tree/main/frames). Save [LICENSE](https://github.com/propbank/propbank-frames/blob/main/LICENSE) as `PropBank-LICENSE.txt`. The adapted role file retains CC BY-SA 4.0. |
| `pawstest` | [PAWS-Wiki labeled test parquet](https://huggingface.co/datasets/google-research-datasets/paws/resolve/main/labeled_final/test-00000-of-00001.parquet) by Google Research. [Terms](https://github.com/google-research-datasets/paws/blob/master/LICENSE). Evaluation only. |

Use unused output paths. The screening run also expects the verified IN22 files in `.work/roundB/{Gen,Conv}.parquet`. The loader shuffles each with seed 7831 and takes the slice `[256:288]`. Keep review files private and separate from future training examples.

```bash
export PYTHONPATH=training:tools
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
python -m mayekgraph.build_context .work/resources .work/context
python -m mayekgraph .work/preview.sqlite init
python tools/mayekgraph_kit.py .work/context.zip --context-pack .work/context
python -m mayekgraph.context_bench .work/reader .work/preview.sqlite .work/context .work/screening --paws .work/resources/pawstest
python -m mayekgraph.context_bench .work/reader .work/preview.sqlite .work/context .work/confirmation --confirm
python -m unittest discover -s training
```

Model file SHA-256 fingerprints

```text
0c2eed6bd461e4cccd0a51da137d75b9831c8c1215196908306e951fcb5d8732  model.bin
93eff6a9a531c70ec662e48d23603eb8cb5ac54b66dbe2ff6b862346f1fcbd9a  fiction.delta
```

## MayekGrammar

Auto and levels 2–4 check selected translations against patterns from the supplied
Meiteilon Lonmit grammar and dialogue examples. These cover selected questions,
negative commands, inclusive invitations, offers of help and obligation.
For example, “I have to” can use ꯇꯧꯒꯗꯕꯅꯤ. Changing that to ꯇꯧꯗꯕꯥ ꯌꯥꯔꯦ risks losing the obligation.

If a replacement introduces a new grammar flag and the original Mayek draft
has no reader warning, the session keeps the original and records why.
Otherwise flags are review hints. These heuristics can miss paraphrases or
flag valid dialect forms. They skip multi-sentence inputs separated by English
sentence punctuation and whitespace. They do not rewrite spelling or update weights.
