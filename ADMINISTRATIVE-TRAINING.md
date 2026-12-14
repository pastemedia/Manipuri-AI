# Administrative translation into Meitei Mayek

Select **Administrative · notices, orders and letters** in the Windows document kit. The reader uses an additional IndicTrans2 decoder trained from the 360-step everyday reader. General, Academic and the other styles retain their previous weights. This experiment targets the Python document kit. The standalone Windows, Android and browser apps are unchanged.

## Try a document

Extract the whole kit into a new writable directory and follow [START-HERE.txt](START-HERE.txt). Run `Translate document.cmd` and choose the style, or use the command line after setup.

```powershell
.\.venv\Scripts\python.exe training\reader.py --genre administrative examples\administrative.txt corrected.txt
.\.venv\Scripts\python.exe training\reader.py --genre administrative examples\administrative-fresh.txt new.txt
```

The sample in administrative.txt contains a public notice, transfer order, circular, refund reply and purchase memorandum used for correction. The second has five separate texts reserved for evaluation. Both are fictional. The reader writes the draft and a private `.review.jsonl` file alongside it. Use new output names to avoid overwriting prior work.

Use one heading, field or numbered paragraph per line. Leave a space after each number. Put literal information on its own line where possible.

```text
OFFICE ORDER
File No.: HR/17-A/2026
Date: 1 April 2026
1. This order shall take effect immediately.
2. The records must be kept confidential.
By order
Secretary
```

The reader translates common labels and headings separately. It preserves reference numbers, signatures, most address values and numeric fields. For a date written as day, month name and year, it translates the month in a date field. Some lines with inline amounts, clock times, links or codes remain in English and receive a review flag. Check for untranslated material. Teach a personal correction using the wording without the list number. The supplied model weights stay fixed during translation.

## What changed during training

I wrote the English and Meitei Mayek pairs in [training/administrative](training/administrative). They include distinctions between receipt, consideration, approval and rejection, between permission and obligation, and between calendar and working days. Examples include the following.

| English | Reference |
|---|---|
| The proposal has not yet been approved. | ꯊꯧꯔꯥꯡ ꯑꯗꯨꯗ ꯑꯌꯥꯕ ꯄꯤꯗ꯭ꯔꯤ꯫ |
| Please submit your reply within 10 working days. | ꯊꯕꯛ ꯁꯨꯕ ꯅꯨꯃꯤꯠ 10ꯒꯤ ꯃꯅꯨꯡꯗ ꯑꯗꯣꯝꯒꯤ ꯄꯥꯎꯈꯨꯝ ꯄꯤꯁꯤꯟꯕꯤꯌꯨ꯫ |

Training updated 12,612,096 parameters in decoder layers 15–17 using AdamW. The encoder and vocabulary stayed fixed. The first rounds combined 100 lessons introduced in three groups, 106 generated variations and replay from a pool of 110 BPCC pairs. Each step used nine administrative examples and three replay examples. Later rounds emphasized earlier mistakes. Every stage started a new optimizer. Each compact update was reconstructed against the original reader and checked byte for byte before reuse.

| Step | Material and measured outcome |
|---:|---|
| 288 | 41 of the first 44 lessons matched with generic draft selection. |
| 528 | 74 of 76 matched after adding 32 more lessons. |
| 768 | 97 of 100 matched after 24 procurement, staff and payment examples. |
| 912 | The first neural choice and the administrative reader matched 100 of 100. Generic selection matched 98, choosing alternative negative endings twice. |
| 912 | Before any training on the first five documents, 8 of 25 sentences matched. Administrative scored 80.642 chrF++ and General scored 45.929. |
| 1,152 | After training on the 25 document sentences, 23 matched. |
| 1,296 | 24 matched. The remaining reply used another expression for written notification. |
| 1,392 | All 25 and the original 100 matched. One of three additional writing exercises matched. |
| 1,584 | All 125 main sentences and one of the three writing exercises matched. The other two kept the meaning with different wording. |
| 1,728 | All 125 main references and two of the three writing exercises matched. |
| 1,824 | All 128 individual references matched the first neural choice and the reader output. |

The first refund draft left the money being returned implicit. The corrected version uses ꯁꯦꯜ explicitly. The reply also changed the informal ꯅꯍꯥꯛ to formal ꯑꯗꯣꯝ. The reader can flag or withhold some translations that change a prohibition, approval, date, time or deadline. These checks are heuristic and can miss errors.

## Separate evaluation

At step 1,824, the first neural choice matched **128 of 128** individually written teaching references. The reader matched **128 of 128**. These include 100 lessons, 25 corrected document sentences and three extra writing exercises. The 106 automatically varied prompts were used for practice only. In the five corrected documents all 21 headings and fields matched.

| Five separate documents | Exact sentences | chrF++ |
|---|---:|---:|
| General reader | 0/25 | 49.646 |
| Administrative model, first choice | 8/25 | 82.714 |
| Administrative reader | 8/25 | 82.714 |

The reader matched 19 of 19 separate headings and fields. The wording in the meeting minutes and the form of address in the leave reply merit review. Check especially that the first sentence identifies the applicant and the receiving office correctly.

The test in `fresh.txt` consists of an examination notice, office closure circular, meeting minutes, reply to a leave request and office records order. It contains new sentences with some familiar constructions. The evaluation checks normalized prompt fingerprints against administrative training indices, prior reader samples, the personal trainer's source pool, the BPCC holdout index and IN22-Gen and IN22-Conv. This protects against repeated prompts in these sources. It cannot establish what the original pretrained model saw.

For each new English sentence, General and Administrative used a clean temporary profile. The extra headings, fields and list prefixes are excluded from the sentence score. Exact match compares the entire resulting sentence. Corpus chrF++ uses SacreBLEU with word order 2, normalized digits and spacing. It measures text overlap. It is not a percentage of correct translations. A different order of words may preserve meaning, while a fluent draft can still change a deadline or agency.

The first evaluation at 1,392 steps scored 80.386 chrF++ and 6 exact matches on the separate set. At 1,584 steps it scored 84.143 with 9 exact matches. Subsequent training reused only the earlier material and the three writing exercises. None of the separate test sentences were used in training. See the offline report for every source, draft and reference. These are AI-written references without independent linguistic or government approval. Have a fluent editor check the full text, especially who must act, who has authority and when an order takes effect, before official use.

## Reproduce on CPU

Use a clean source checkout. Keep archived scores separately. Copy the clean Administrative kit's `.work` directory into the repository root without personal profiles. Follow [the reader input instructions](READER-TRAINING.md) for the pinned IN22-Gen and IN22-Conv Parquet files in `.work/roundB` and the target tokenizer at `.work/model.TGT`. Keep at least 2 GB of free disk space for checkpoints and the kit. The measured run used Linux, Python 3.12.14, CPU PyTorch 2.15.0, SentencePiece 0.2.3, two Torch threads and seed 337.

```bash
python -m pip install -r training/requirements-adapt.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
python training/pack_genres.py --prepare .work/reader
python training/train_admin.py .work/model.TGT
python training/score_admin.py 0 96 144 288
python training/train_admin.py .work/model.TGT --stage 1
python training/score_admin.py 384 480 528
python training/train_admin.py .work/model.TGT --stage 2
python training/score_admin.py 672 768
python training/train_admin.py .work/model.TGT --stage 3
python training/score_admin.py 864 912
python training/eval_admin.py --step 912
python training/train_admin.py .work/model.TGT --stage 4
python training/score_admin.py 1056 1152
python training/eval_admin.py --step 1152
python training/train_admin.py .work/model.TGT --stage 5
python training/eval_admin.py --step 1296
python training/train_admin.py .work/model.TGT --stage 6
python training/eval_admin.py --step 1392
python training/eval_admin.py --step 1392 --fresh
python training/train_admin.py .work/model.TGT --stage 7
python training/eval_admin.py --step 1584
python training/eval_admin.py --step 1584 --fresh
python training/train_admin.py .work/model.TGT --stage 8
python training/eval_admin.py --letters 1584 1632 1680 1728
python training/eval_admin.py --step 1728
python training/train_admin.py .work/model.TGT --stage 9
python training/eval_admin.py
python training/eval_admin.py --fresh
python tools/admin_report.py Mayek-Administrative-Review.html
python tools/document_kit.py Mayek-Administrative.zip .work/admin/release/reader
```

The scripts write into `.work/admin`. Training reads earlier scores when choosing which prompted translations to reinforce. If a run already matches all lessons at an earlier checkpoint, that stage can finish early. CPU kernels and dependency versions may affect scores and the set of mistakes. Review checks evolved during the experiment, so historical reruns can also show additional warnings.

I selected step 1,824 to reproduce the written references. Its two examination sentences consistently use ꯄꯔꯤꯈ꯭ꯌꯥ where my reference uses ꯆꯥꯡꯌꯦꯡ. This accounts for one fewer exact match on the separate set than step 1,584. The later model also uses the possessive form ꯑꯗꯣꯝꯒꯤ in the leave reply. These results on 25 sentences do not establish which update is better for all future documents.

The training archive includes the earlier update at `.work/admin/1584.delta` for comparison. To try it separately, copy the reader kit to a new directory and replace that copy’s `.work/reader/administrative.delta` with the earlier update. The published kit checksums apply only to the original files. The SHA-256 of the reconstructed 1,824-step decoder is `5467392c453753a11ca338addfe04779ab14cb17b680d098d6106766f5f3c864`.

The training archive includes the final delta, source files, training traces and prompt hashes. The kit supplies the large base files. The offline report can be regenerated from the archived JSON files and font alone. See [model and font notices](DOCUMENT-NOTICES.txt).
