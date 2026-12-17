# Mayek AI · All-in-One 200M Offline English to Manipuri (Windows & Android)

**Author:** SB LUWANG · **Company:** OMEGA OFFSET PRINTERS  
**Website:** https://omegaoffsetprinters.in · **Email:** mail@omegaoffsetprinters.com · **Phone:** +91-9774991814

## Download Mayek AI `v0.3.0-beta.5` · Full 200M Unrestricted Edition (Windows & Android)

**[Open GitHub Release `v0.3.0-beta.5`](https://github.com/pastemedia/Manipuri-AI/releases/tag/v0.3.0-beta.5)**

Every **Windows** and **Android** build in `v0.3.0-beta.5` bundles our **full 18+18 layer `IndicTrans2-200M` neural engine (`IN22-Gen dev 45.841`, `IN22-Conv dev 42.236` chrF++)**, **25,965 verified memory entries (including 122 human-taught lessons, 663 unrestricted anatomy/slang/banter/intimate entries, 421 filtered SMOL parallel sentences, and 3,688 clean SMOL GATITOS lexemes)**, **MayekScript (`Meitei Mayek ↔ Bengali ↔ Phonetic Latin`)**, **Document Studio (`.txt`)**, **MayekGrammar checks**, and **MayekLearn & Personal Memory** — **100% offline**:

| Platform | Download | What's Inside |
|---|---|---|
| **Windows (Single-File 200M `.exe`)** | **[Mayek.exe](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.3.0-beta.5/Mayek.exe)** | Zero-install single-file offline **200M** Windows app (`159.5 MB`, zero Python needed): embedded `IndicTrans2-200M` (`MTK2` SIMD engine), `25,965` memory pairs, 4-tab dark Studio UI (**Translate 200M**, **Mayek ↔ বাংলা ↔ Latin**, **Document `.txt`**, **MayekLearn & Memory**). Requires Windows 10/11 x64 + Edge/Chrome. |
| **Android (Offline 200M `.apk`)** | **[Mayek-Android-v0.3.0-beta.5.apk](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.3.0-beta.5/Mayek-Android-v0.3.0-beta.5.apk)** | Zero-permission 100% offline **200M** Android app (`161.8 MB`, Android 8.0–15+, WebAssembly `simd128` zero-copy `MTK2` engine, `25,965` memory pairs, all 4 Studio tabs, instant Meitei Mayek ↔ বাংলা ↔ Phonetic Latin, `.txt` translator, and on-device MayekLearn memory). |
| **Windows (Full Python Power-Studio `.zip`)** | **[Mayek-Desktop-v0.3.0-beta.5.zip](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.3.0-beta.5/Mayek-Desktop-v0.3.0-beta.5.zip)** | Complete workstation suite (`277.1 MB`): `IndicTrans2-200M` + updated **`fiction.delta`** (`45.841` IN22-Gen / `42.236` IN22-Conv) + **all 19 Specialist Domain 200M `.delta` profiles** + **`5,602` pre-seeded lessons & unrestricted vocabulary entries** in SQLite + **MayekGraph** + **Context Pack** + **live PyTorch 200M neural weight fine-tuning**. |
| **Checksums** | **[SHA256SUMS.txt](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.3.0-beta.5/SHA256SUMS.txt)** | SHA-256 digests for every `v0.3.0-beta.5` Windows and Android release artifact. |

### What's New in `v0.3.0-beta.5`
- **Massive Unrestricted Vocabulary & Register Expansion (`25,965` Memory Entries)**: Integrated `663` curated English ↔ Meitei Mayek entries spanning clinical anatomy, everyday/Gen-Z youth slang, romance/intimate banter, street banter, and direct uncensored terminology (`training/mayekgraph/knowledge.py` + `MemoryStore`), alongside `421` verified `Google SMOL Sentences` and `3,688` clean `Google SMOL GATITOS` entries (strictly filtering out noisy OCR/alignment entries from Oxford 3000 & Sharma datasets).
- **Updated 200M Neural Checkpoint (`WiSE-FT 0.65`)**: Raised `IN22-Gen dev` to `45.841` chrF++ (`42.077` guarded) and `IN22-Conv dev` to `42.236` chrF++ with zero conversational gaps (`0/96`), exported across standalone Windows (`Mayek.exe`), Android (`Mayek-Android-v0.3.0-beta.5.apk`), and full Desktop Power-Studio (`Mayek-Desktop-v0.3.0-beta.5.zip`).

**[Previous: `v0.3.0-beta.4`](https://github.com/pastemedia/Manipuri-AI/releases/tag/v0.3.0-beta.4)** · Zero-copy 18+18 layer `IndicTrans2-200M` Rotary int8 decoder on Android & `Mayek.exe` with `aapt2` adaptive icons and chunked WebAssembly streaming.

---

**[Previous: All-in-One Desktop (`v0.2.0-beta.1`)](https://github.com/pastemedia/Manipuri-AI/releases/tag/v0.2.0-beta.1)** · Choose **Mayek-Desktop-v0.2.0-beta.1.zip** (`142 MB`) for the complete unified offline desktop suite. Extract it into a writable folder, run **Set up Mayek.cmd** once online (Python 3.13 x64), and launch **Mayek Desktop.cmd** anytime offline:

- **All-in-One Desktop App (`Mayek Desktop.cmd` / `training/mayek_desktop.py`)**: single dark-mode desktop window combining **IndicTrans2-200M** translation, **MayekGraph** (20 verb roots / 108 forms / 22 senses), **MayekGrammar**, **WordNet/MAGPIE/PropBank Context Pack**, **bidirectional Meitei Mayek ↔ Bengali script conversion (`MayekScript`)**, offline `.txt` document export (`.mayek.txt` + `.review.jsonl`), and instant **local SQLite correction memory**.
- **Optimized Rust/WASM Standalone Clients**: rebuilt **Mayek.html**, **Mayek.exe**, and **Mayek-debug.apk** with zero-allocation scratch buffers (`19 ms` median warm WASM decode).
- **MayekLearn & DPO**: single-connection sync, in-file dedup, and optional length-normalized DPO preference tuning (`--dpo-beta`).

**[Download Beta 4 (`v0.1.0-beta.4`)](https://github.com/pastemedia/Manipuri-AI/releases/tag/v0.1.0-beta.4)** · Rebuilt offline clients (**Mayek.html**, **Mayek.exe**, **Mayek-debug.apk**) with the zero-allocation Rust/WASM inference engine, plus the updated **MayekContext** add-on kit (**MayekContext-v0.1.0-beta.4.zip**) featuring:
- **Optimized Rust/WASM engine** (`engine/src/net.rs`, `engine/src/lib.rs`) with reusable scratch buffers and bit-identical int8 output.
- **MayekGraph contextual understanding** expanded to 20 verb roots (108 inflected forms) and 22 grounded senses, cross-sentence discourse fallback, human-subject software `run` and double-object transfer checks, and opt-in multi-sentence context window (`--context-window`) in `practice.py`.
- **MayekGrammar** full WH-word vs. polar question checks, general negative questions, polite request / offer / inability checks, and precompiled hot paths.
- **Bidirectional MayekScript** (`training/mayekscript.py`) supporting interchangeable Meitei Mayek ↔ Bengali script conversion (`--to mayek|bengali|auto|swap`).
- **MayekLearn & DPO** single-connection sync, in-file dedup, and optional length-normalized DPO preference loss (`--dpo-beta`).

**[Download Beta 3 for Windows x64](https://github.com/pastemedia/Manipuri-AI/releases/tag/v0.1.0-beta.3)** · Choose **Mayek-Documents-v0.1.0-beta.3.zip** for the complete kit including the models. Extract it into a new writable folder. Install Python 3.13 x64 with Tk and the Windows Python launcher, then run **Set up Mayek.cmd** once online.

Open **Translate practice.cmd**, choose Fiction, Verb Lab, Questions, Dialogue, Relationships, Stories or Reports and try **examples/practice.txt**. These experimental readers translate locally without saved sentences. Read the [Practice guide and results](PRACTICE.md) before using the output. **Translate lessons.cmd** and **Translate document.cmd** remain available.

[Lessons](LESSONS.md) focuses on short conversations, questions, numbers, dates and market prices. It runs separately from the general reader and personal corrections. For longer texts, open **Translate document.cmd**. The optional genre kit adds news, magazine, poetry and prose modes. The [Academic kit](ACADEMIC-TRAINING.md) adds a reader for school tests and exam papers. The [Administrative kit](ADMINISTRATIVE-TRAINING.md) covers notices, office orders, circulars and official correspondence. The [Medical kit](MEDICAL-TRAINING.md) adds a draft reader for clinical notes, medicine safety, consultations and patient information. Require a bilingual clinician to check each medical translation before use. See the [genre results and limitations](GENRE-TRAINING.md), [document kit instructions](START-HERE.txt), [updated reader training](READER-TRAINING.md), [original specialist experiment](DOCUMENT-TRAINING.md) and [additional model notices](DOCUMENT-NOTICES.txt). The standalone Windows, Android and browser apps remain on Beta 1.

**[Download Beta 1](https://github.com/pastemedia/Manipuri-AI/releases/tag/v0.1.0-beta.1)** for offline English plain text to Meitei Mayek. The model can change meaning or invent unrelated content. Treat all results as drafts and have a fluent speaker review them.

| Platform | Download | Requirements |
|---|---|---|
| Windows | [Mayek.exe](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.1.0-beta.1/Mayek.exe) | Windows x64 with Edge. The launcher is unsigned. |
| Android | [Mayek-beta.apk](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.1.0-beta.1/Mayek-beta.apk) | Android 8 or later and a current WebView. Beta signing key and separate app ID. |
| Browser | [Mayek.html](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.1.0-beta.1/Mayek.html) | Save the file locally, then open it in Edge. |
| Windows training | [Mayek-Training-Kit.zip](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.1.0-beta.1/Mayek-Training-Kit.zip) | Python 3.13 with Tk. See [setup](TRAINING-KIT.md). |

The standalone apps translate in sections and keep unfinished work on the device. Use **Stop** to pause or **Clear** to remove the saved job. Copy the finished result before closing. A […] marks a gap. The optional Windows trainer learns from corrections locally. It uses a separate profile from the translator apps.

See [checksums](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.1.0-beta.1/SHA256SUMS.txt), [third-party notices](THIRD-PARTY-NOTICES.txt) and the [evaluation results](ROADMAP.md). Do not post private text or your local profile in public issues.

## MayekGraph development preview

An optional [MayekGraph add-on](MAYEKGRAPH_PROGRESS.md) checks Practice drafts against local linguistic evidence. The [benchmark report](MAYEKGRAPH_BENCHMARKS.md) separates targeted checks from reference-based translation scores. The released Beta 3 weights remain the default.

The [offline context preview](MAYEKGRAPH_CONTEXT.md) adds English word senses, idiom review and participant checks to the Windows Practice reader. It includes a separate PAWS evaluation and an optional second draft for selected meaning conflicts.

## Start a session

On the prepared PC, open [Teach Mayek.cmd](Teach%20Mayek.cmd). A fresh checkout needs the local setup below.

1. Choose **Next prompt** or **New sentence**. Enter English and choose **Translate**.
2. Edit **Your Meitei Mayek correction**. Use the keyboard on screen, paste text, or type with a system keyboard. **Clear draft** clears the editable answer.
3. Choose **Teach** or press **Ctrl+Enter** in the correction box. The submission saves immediately. A status message reports whether the model updated or the example was saved only.
4. **Translate** prioritizes your exact correction, then common punctuation and contraction variants. It also checks BPCC and can compose a **Grammar draft** for some simple questions and statements. The neural model handles other input. **Test without memory** bypasses both lookup and grammar rules. It may reveal a faulty prediction that Translate withheld.
5. Use **Last correction** to revisit the most recent submission. Teach an improved answer again to supersede the old wording. Closing the window finishes queued updates.

Every submitted correction is accepted without an approval queue. The local log includes English, the draft, your edit, the base model identifier and the submission time. A valid English and Meitei Mayek pair with matching numbers is remembered by normalized English text. The training process protects held-out evaluation items and skips neural updates for unsupported characters or overlong sections. Such submissions remain in the log. A new correction can affect other translations. The original model stays intact.

The offline grammar rules in [phrasing.py](training/phrasing.py) cover a small vocabulary and complete sentence patterns. They distinguish current location, home, destination and origin. They use familiar singular address for “you” and plural address for “you all”. The first six prompts let you compare these choices. Use **Teach** to save your preferred wording. Related references include [Bhadra on Manipuri questions](https://www.ditibhadra.com/The%20Syntax%20of%20Q%20in%20Manipuri%20Wh-questions.pdf), [everyday expressions in the Wikivoyage Manipuri phrasebook](https://en.wikivoyage.org/wiki/Manipuri_phrasebook#Basics) and the BPCC training examples. The rules supply suggestions only. They do not create training labels or certify a translation. The desk checks neural drafts for some unrelated financial terms and missing location cues. A warning may be wrong. Review the source before teaching.

The personal trainer saves to `.work/personal/feedback.sqlite` and a model-specific checkpoint in the same directory. Keep this directory private. It is local, unencrypted and excluded from Git. Back it up with the trainer closed. The training desk never uploads corrections. Personal weights and feedback are separate from the earlier Windows and Android prototypes.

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

Use fresh output directories for experiments. The initial training run learns its vocabularies and parameters from scratch. Continuing checks the local parent weights against the exported model and the corpus fingerprint. Each new run starts a fresh optimizer.

### Grammar practice

The third run continues the second model. It reuses up to 650 examples per English cue per pass. The six cues cover negation, conditions, requests, questions, linked clauses and modal verbs. They are approximate sampling categories. The target text comes directly from the original human pairs. The trainer keeps the original vocabulary, counts and exact-match table.

```powershell
.\.venv\Scripts\python.exe training\train.py .work\bpcc .work\round3 --continue-own .work\round2 --grammar-replay --memory --seed 223 --lr 0.0025 --steps 3000 --batch 16 --threads 2 --save-every 1500
.\.venv\Scripts\python.exe training\score_desk.py .work\bpcc .work\round2 .work\checks\round2-desk
.\.venv\Scripts\python.exe training\score_desk.py .work\bpcc .work\round3 .work\checks\round3-desk
.\.venv\Scripts\python.exe training\check_personal.py .work\round3 .work\bpcc --previous .work\round2
```

Compare the two `desk-report.json` files before selecting a model. The reports use all development rows and disable lookup. The review files refer to zero-based development row indices. A cue match cannot establish grammatical correctness.

### Location and address practice

Round four repeats selected human translations in the audited BPCC training split. [The sampler](training/grammar_replay.py) looks at both languages to distinguish location, origin, movement, “what”, home and forms of address. It caps each group at 128 rows per pass and repeats a row at most once. These cues can misclassify sentences. English “you” alone cannot determine number or politeness. The optional sampler filters the extra practice rows only. Start with the original BPCC split for a run without private feedback.

Research reference — H. Surmangol Sharma, compiler and copyright holder, [Learners’ Manipuri-English Dictionary](https://bharatavani.in/manipuri/book?id=%E0%A6%B2%E0%A6%B0%E0%A6%A8%E0%A6%B0%E0%A7%8D%E0%A6%B8+%E0%A6%AE%E0%A6%A8%E0%A6%BF%E0%A6%AA%E0%A7%81%E0%A6%B0%E0%A7%80-%E0%A6%87%E0%A6%82%E0%A6%B2%E0%A6%BF%E0%A6%B6+%E0%A6%A6%E0%A6%BF%E0%A6%95%E0%A7%8D%E0%A6%B8%E0%A6%A8%E0%A6%BE%E0%A6%B0%E0%A7%80+%7C+Learners+Manipuri-English+Dictionary&post_category=book), Sangam Book Store, Imphal, 2006. Selected printed pages consulted include 7, 33, 36, 61, 73–74, 97, 101, 158 and 176. The dictionary guided the choice of distinctions to investigate. The training pairs and the forms checked by the sampler come from BPCC-Human. No book scans, entries or definitions are included in the model, training data or lookup table. See [Bharatavani’s research and reuse terms](https://sec.bharatavani.in//home/terms_conditions).

```powershell
.\.venv\Scripts\python.exe training\train.py .work\bpcc .work\round4 --continue-own .work\round3 --contrast-replay --memory --seed 337 --lr 0.0025 --steps 1400 --batch 16 --threads 2 --save-every 1400
.\.venv\Scripts\python.exe training\score_desk.py .work\bpcc .work\round4 .work\checks\round4-desk
.\.venv\Scripts\python.exe training\evaluate.py .work\bpcc .work\round4
.\.venv\Scripts\python.exe -X utf8 training\check_personal.py .work\round4 .work\bpcc --previous .work\round3 --locations
```

To select a reviewed round, copy its `desk-report.json` to `use-in-desk.json` in the corresponding model directory, then reopen Teach Mayek. The desk checks round four and then round three for a completed run with matching model and weight hashes. Removing a selection file allows fallback to the previous selection, then round two, then the first run. Rounds three and four each use a separate `.work/personal/personal-<model hash>.pt` and replay applicable corrections from the private log. The original `personal.pt` remains available to round two.

### Local dictionary training

[Try Longei.cmd](Try%20Longei.cmd) opens the local vocabulary experiment. Finish typing and close the other training window first. The dictionary window uses separate weights and shares the personal correction log with Teach Mayek. Changes you submit with **Teach** carry over to the other window. Use **Test without memory** to see what the neural model learned. For a recognized standalone term **Translate** can show a draft with the PDF page number after checking personal and BPCC matches. It never substitutes dictionary words into a sentence. The two launchers select their checkpoints independently.

The reference is *Manipuri Longei (Manipuri–Manipuri–English)*, Cultural Research Centre Manipur, 2013, ISBN 978-93-83201-01-3. This is a different work from the 2006 dictionary. The supplied scan has 1,152 PDF pages. Windows text recognition read Roman pronunciations and English glosses locally. A pronunciation index of Mayek forms in the BPCC training split helped find possible matches. Codex screened a subset, including visual checks of selected scans. Published glosses and BPCC sentences are human sources. The reversed pairs and choice of script spellings have not had independent human review. A shared sentence alone cannot confirm the word sense.

The ignored local folder `.work/longei` holds the scan summary, discovery scripts and screened tab-separated rows (PDF page, lowercase English term, Meitei Mayek word). The [filter](training/lexical.py) checks the PDF fingerprint, independent training evidence, duplicate prompts, conflicting senses and protected splits. It recognizes “where … from” with the corresponding question ending. The trainer keeps dictionary examples separate from the BPCC lookup table. Each local checkpoint records the source digests and has a separate `term-evidence.jsonl` with zero-based BPCC training indices. Keep these experimental assets local. The book's redistribution permissions have not been established.

To reproduce the two runs on a prepared machine with fresh output folders, set `$pdf` to the supplied scan and `$terms` to the local TSV.

```powershell
$terms = '.work/longei/terms.tsv'
$pdf = Join-Path $HOME 'Downloads/BVP04996-CRC-MANIPURI-LONGEI.pdf'
foreach ($n in 5,6) {
    $prev = ".work/round$($n-1)"
    $out = ".work/round$n"
    $seed = if ($n -eq 5) { 509 } else { 719 }
    if (Test-Path -LiteralPath $out) { throw "Existing run at $out" }
    .\.venv\Scripts\python.exe training/train.py .work/bpcc $out --continue-own $prev --memory --local-terms $terms --reference-pdf $pdf --seed $seed --steps 1683 --save-every 1683
    if ($LASTEXITCODE) { throw "Training failed" }
    .\.venv\Scripts\python.exe training/score_terms.py .work/bpcc $prev $out $terms $pdf
    .\.venv\Scripts\python.exe training/score_desk.py .work/bpcc $out ".work/checks/round$n-desk"
    .\.venv\Scripts\python.exe training/evaluate.py .work/bpcc $out
    .\.venv\Scripts\python.exe -X utf8 training/check_personal.py $out .work/bpcc --previous $prev --locations
}
```

The dictionary launcher checks round six then round five using the same report selection procedure. A missing or changed evidence file disables dictionary lookup. The [term report](training/score_terms.py) measures recall on the practiced words. Compare the separate development reports for unseen sentences.

## Check training and evaluation

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s training
.\.venv\Scripts\python.exe training\check_personal.py .work\round2 .work\bpcc
```

The integration check uses a disposable profile and a training pair. A private batch snapshot is optional. Run `training/feedback.py` with the same Python interpreter to write `.work/learn`. It preserves the two holdouts. An optional UTF-8 JSONL import accepts fields `id`, `en`, `mni`, `draft`, `rating`, `comment` and `model`. Only user-provided parallel text supplies a training target. Keep personal snapshots out of public packages.

For separately collected corpora use `training/corpus.py --input FILE --out DIRECTORY`. Each JSONL record needs English `en`, Meitei Mayek `mni`, `source`, `group`, `subject`, `license`, `review` (human or human_corrected), `review_evidence` and `reuse_allowed` set to true. Reserve independent English prompts via `--reserved FILE`, one per line. Keep the same list as `reserved.txt` beside the splits for the personal trainer and pass it to batch feedback processing.

## Building and testing

The Python trainer works independently of both apps. The Rust command-line decoder evaluates the compressed model. After preparing Round 4, run the following checks.

```powershell
cargo fmt --all --check
cargo clippy --workspace --all-targets -- -D warnings
cargo test --workspace
cargo build --workspace --release
cargo build --release --target wasm32-unknown-unknown -p mayek --lib
.\.venv\Scripts\python.exe training\evaluate.py .work\bpcc .work\round4
.\.venv\Scripts\python.exe tools\package.py .work\round4\mayek.bin
node --test tests\sections.test.js tests\package.test.js
```

The app runs the WebAssembly engine in a worker with IndexedDB progress records. Packaging uses the Windows Rust toolchain, JDK 17, Android SDK platform 35 and build tools 35. The default Android package uses a local debug key. For a signed beta use `--beta-keystore` with a private keystore, set MAYEK_SIGN_PASS locally and pass `--out dist/v0.1.0-beta.1`. The signed build checks the Round 4 model hash. Set MAYEK_DIST and MAYEK_MODEL when testing alternate output directories or checkpoints. The Node 24 tests compare the native and WebAssembly decoders. The optional kit builder is `tools/trainer_kit.py`. It requires the exact Round 4 artifacts.

## Data attribution

AI4Bharat, [Bharat Parallel Corpus Collection](https://huggingface.co/datasets/ai4bharat/BPCC), BPCC-H-Daily and BPCC-H-Wiki, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Jay Gala and colleagues, [IndicTrans2](https://openreview.net/forum?id=vfT4YuzAYA), 2023. The pipeline filters, deduplicates, normalizes and tokenizes these pairs. Optional exact-match data is derived solely from training records. Noto Sans Meetei Mayek is by the Noto Project Authors under the SIL Open Font License 1.1.

## Continuous learning

[MayekLearn and MayekWeb](MAYEKLEARN.md) support incremental material intake, reviewed training and candidate evaluation.

[MayekScript](MAYEKSCRIPT.md) converts Bengali-script Manipuri text and searchable PDFs into Meitei Mayek drafts for review.
