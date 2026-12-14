# MayekScript

Convert Bengali-script Manipuri into a Meitei Mayek draft locally. Use Python 3.10+ and install Poppler's pdftotext for searchable PDFs. UTF-8 text works without Poppler.

```sh
python training/mayekscript.py novel.pdf .work/novel-v1
python training/mayekscript.py novel.txt .work/novel-v2 --lexicon corrections.json
```

Choose a fresh output folder each run. Compare draft.txt with the original. Each review.jsonl line records one page, extracted source, draft, flags and review status. A UTF-8 lexicon such as `{"নং":"ꯅꯪ"}` overrides whole words. Re-run after checking spellings.

This experimental converter assumes Meiteilon throughout Bengali script runs. It does no language detection or OCR. Check word splits from PDF extraction, headers, names, vowel choices, consonant clusters and inferred final letters. The nasal and possible-suffix flags identify guesses. Unresolved characters remain visible. Even unflagged pages need review. Outputs stay separate from MayekLearn until reviewed and paired with an English source for translation training.
