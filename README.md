# Teach Mayek

Train an offline English-to-Manipuri translator by correcting one sentence at a time in Meitei Mayek. The current focus is **personal training on Windows**. The model makes substantial mistakes, including changes to meaning. Treat its output as a draft.

## Start a session

On the prepared PC, open [Teach Mayek.cmd](Teach%20Mayek.cmd). A fresh checkout needs the local setup below.

1. Choose **Next prompt** or **New sentence**. Enter English and choose **Translate**.
2. Edit **Your Meitei Mayek correction**. Use the keyboard on screen, paste text, or type with a system keyboard. **Clear draft** clears the editable answer.
3. Choose **Teach** or press **Ctrl+Enter** in the correction box. The submission saves immediately. A status message reports whether the model updated or the example was saved only.
4. **Translate** uses the latest matching correction. **Test without memory** runs the neural model alone. Compare its draft to your answer, then try a different sentence with similar wording.
5. Use **Last correction** to revisit the most recent submission. Teach an improved answer again to supersede the old wording. Closing the window finishes queued updates.

Every submitted correction is accepted without an approval queue. The local log includes English, the draft, your edit, the base model identifier and the submission time. A valid English and Meitei Mayek pair with matching numbers is remembered by normalized English text. The training process protects held-out evaluation items and skips neural updates for unsupported characters or overlong sections. Such submissions remain in the log. A new correction can affect other translations. The original model stays intact.

The personal trainer saves to `.work/personal/feedback.sqlite` and `.work/personal/personal.pt`. Keep this directory private. It is local, unencrypted and excluded from Git. Back it up with the trainer closed. The training desk never uploads corrections. Personal weights and feedback are separate from the earlier Windows and Android prototypes.

## Prepare a new PC

Use Python 3.13 with Tk, PyTorch CPU, and the dependencies in [training/requirements.txt](training/requirements.txt). Start in the repository root. The data and model are deliberately absent from Git.

Download the English-to-Meitei Mayek TSVs from [BPCC-H-Daily](https://huggingface.co/datasets/ai4bharat/BPCC/blob/main/daily/mni_Mtei.tsv) and [BPCC-H-Wiki](https://huggingface.co/datasets/ai4bharat/BPCC/blob/main/wiki/mni_Mtei.tsv) using your own access. Save the files as `.work/daily.tsv` and `.work/wiki.tsv`. The importer checks both SHA-256 hashes. Place the [Noto Sans Meetei Mayek](https://github.com/google/fonts/tree/main/ofl/notosansmeeteimayek) variable TTF and its license in `.work/mayek.ttf` and `.work/OFL.txt`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r training\requirements.txt
.\.venv\Scripts\python.exe training\corpus.py --bpcc .work --out .work\bpcc
.\.venv\Scripts\python.exe training\train.py .work\bpcc .work\run --steps 6000 --memory
.\.venv\Scripts\python.exe training\train.py .work\bpcc .work\round2 --continue-own .work\run --steps 4000 --seed 119 --memory
.\.venv\Scripts\python.exe training\desk.py
```

Use fresh output directories for experiments. The initial training run learns its vocabularies and parameters from scratch. Continuing checks the local parent weights against the exported model and the corpus fingerprint. The second run reinitializes the optimizer. The training desk uses the completed second run when available, otherwise the first. Changing the base triggers a replay of applicable local corrections.

## Check training and evaluation

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s training
.\.venv\Scripts\python.exe training\check_personal.py .work\round2 .work\bpcc
```

The integration check uses a disposable profile and a training pair. A private batch snapshot is optional. Run `training/feedback.py` with the same Python interpreter to write `.work/learn`. It preserves the two holdouts. An optional UTF-8 JSONL import accepts fields `id`, `en`, `mni`, `draft`, `rating`, `comment` and `model`. Only user-provided parallel text supplies a training target. Keep personal snapshots out of public packages.

For separately collected corpora use `training/corpus.py --input FILE --out DIRECTORY`. Each JSONL record needs English `en`, Meitei Mayek `mni`, `source`, `group`, `subject`, `license`, `review` (human or human_corrected), `review_evidence` and `reuse_allowed` set to true. Reserve independent English prompts via `--reserved FILE`, one per line. Keep the same list as `reserved.txt` beside the splits for the personal trainer and pass it to batch feedback processing.

## Engineering prototypes

The [roadmap](ROADMAP.md) records the validation gaps and the pause on new app builds. The Python trainer works without either app. The Rust command-line decoder is used for independent evaluation of the compressed model. When resuming prototype development, the checks are

```powershell
cargo fmt --all --check
cargo clippy --workspace --all-targets -- -D warnings
cargo test --workspace
cargo build --workspace --release
.\.venv\Scripts\python.exe training\evaluate.py .work\bpcc .work\round2
node --test tests\sections.test.js
```

The prototype uses Rust compiled to WebAssembly inside a worker, with local IndexedDB progress records. The Windows launcher needs Edge. The Android Java shell requires API 26 or later and a current WebView. The development packaging script uses a Windows Rust toolchain, the wasm32-unknown-unknown target, a JDK 17, Android SDK platform 35, build tools 35 and a local debug key. See `tools/package.py --help` for paths. Package tests use Node 24 and compare the native and WebAssembly decoders. Set MAYEK_MODEL to the corresponding binary when testing a different checkpoint. No production signing or publication is configured.

## Data attribution

AI4Bharat, [Bharat Parallel Corpus Collection](https://huggingface.co/datasets/ai4bharat/BPCC), BPCC-H-Daily and BPCC-H-Wiki, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Jay Gala and colleagues, [IndicTrans2](https://openreview.net/forum?id=vfT4YuzAYA), 2023. The pipeline filters, deduplicates, normalizes and tokenizes these pairs. Optional exact-match data is derived solely from training records. Noto Sans Meetei Mayek is by the Noto Project Authors under the SIL Open Font License 1.1.
