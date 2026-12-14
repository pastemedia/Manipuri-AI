# Mayek document experiment

See [the next three rounds](READER-TRAINING.md) for the updated general reader. The results below describe the original experiment.

Starting code is pastemedia/Manipuri-AI at 94bf5a0f8494ed5a1e942315a3f2fc15ffbe6a97. The model starts from the private-format checkpoint after three public-data practice rounds in the previous experiment. The bundled seed has no personal corrections. Keep .work/round4 unchanged.

## Scope and reuse

- All reference passages and generated practice pairs are AI drafts. They are separate from BPCC, user feedback, the general model, and the exact-match table. No fluent human certification is implied. The library text became training material after the first comparison.
- The small transformer uses 128-token windows. Source-only patterns select it for short familiar constructions. Selection includes number normalization. It does not read the reference files at inference. On unsupported inputs it can produce unrelated output. Do not deploy these weights alone as a general translator.
- Personal corrections take priority. Other routes include BPCC memory, grammar and a separately licensed offline IndicTrans2 Rotary model. The last of these is compressed and vocabulary-restricted. Its neural weights were not fine-tuned here. Its pretraining data cannot be audited from this package.
- Segmentation retains whitespace around sentences, with a bounded cache of previous outputs. A limited geographical context rule helps distinguish lakeshores. Chapter numerals are preserved. Oversized sentences are split and flagged. Source text is retained visibly for hard failures. Review flags do not detect every missing word, speaker change or altered fact.
- The document reader accepts UTF-8 plain text. Each output log contains both source and translation. The file is held in memory and inference is batched. There is no automatic resumption after interruption in this mode. Make backup copies before editing local profiles.

## Reproduce

Use a clean folder for this source bundle. Install training/requirements-document.txt in a Python environment. The run used Linux CPU with Python 3.12, PyTorch 2.15 CPU and CTranslate2 4.9.3. Floating point and sampling results may vary by platform. The selected weights are already under .work/specialist. Copy only the .work/reader directory from the full document kit into .work for the general model. Alternatively see tools/document_engine.py for the upstream revision and run it with the source model folder and .work/reader as arguments.

Run from the source bundle root in order. These recreate the experiment in .work/document and overwrite experimental outputs. Do not run in a live personal profile.

```sh
python training/document_train.py seed.pt
python training/document_refine.py
python training/document_article.py
python training/document_travel.py
python training/document_art.py
python training/document_check.py
python tools/document_kit.py Mayek-Documents.zip
```

The original sequence selected 900 initial steps, 500 revision steps, 500 article steps, 200 travel steps and 300 art steps. Longer initial revision and story trials were discarded when joined outputs worsened. If a run reaches early stopping at a different step, update the checkpoint paths for the following stages. The separate comparison generator uses the saved historical measurements supplied under measurements/ in the review-data ZIP. Put those files under .work/document before running tools/document_report.py from the source bundle root. It writes its deliverables to the parent folder.

## Reading the evidence

The review covers 106 sentences. The original 59 teaching lines and 124 travel and 69 drawing exercises matched at the selected checkpoint. These are practice results. The trainer also samples 720 introductory variations, adjacent sentence pairs and triples, mixed pairs and older BPCC examples. Following the initial evaluation the library reference was copyedited. Only the final references should be compared across model versions.

The exact source sentences in the school, lake and river checks were excluded, including variants that differed only in digits. Their failures informed later exercises and rules. The market text was created last and was not used for any model selection. None of its 11 sentences matched word for word. The document score there was 60.11 chrF++ versus 17.89 for the specialist alone and 14.44 for the starting network. The document route used IndicTrans2 on all 11. Phrase variation is expected, but the omission of walking is a real error. See the proposed corrections in the report. chrF++ is an overlap measure and cannot be read as a percentage of correct meaning.

The stress test used chapters I to V of Lewis Carroll's Alice's Adventures in Wonderland from https://www.gutenberg.org/cache/epub/11/pg11.txt (SHA-256 01b38ea4c710a84bc18d0bd41271a5a1a92b94e97b2812f4dece97d4a694725e). Source lines 58–1254 were joined within paragraphs. The second run used the corrected document reader while specialist training was finishing. No passage in that run used the specialist. All 10,789 source words were accounted for by offsets in the source log. This is a coverage check. Only selected lines of the book were read for meaning.
