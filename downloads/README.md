# Mayek · Medical translation

This Windows document kit drafts English patient interviews, clinical notes, laboratory reports, discharge summaries and health information in Manipuri using Meitei Mayek. It also includes the earlier reading modes.

**Have a clinician fluent in English and Manipuri check every draft against the original before use.** The fictional examples and AI-written references have no independent clinical validation. The review log contains the source and draft. Keep both private.

## Downloads

Use the links below. GitHub’s automatic source archive can contain Git LFS pointers in place of the ZIP files.

- [Windows document kit](https://github.com/pastemedia/Manipuri-AI/raw/refs/heads/builds/mayek-documents-6/downloads/Mayek-Medical.zip) · Extract to a new folder and follow [START-HERE.txt](../START-HERE.txt). Choose **Medical · clinical notes and patient information**. Try `examples/medical.txt` and `examples/medical-fresh.txt`.
- [Offline translation comparison](https://github.com/pastemedia/Manipuri-AI/raw/refs/heads/builds/mayek-documents-6/downloads/Mayek-Medical-Review.html) · Save and open locally to compare the English, drafts and Meitei Mayek references.
- [Training source, medical model update and evaluation records](https://github.com/pastemedia/Manipuri-AI/raw/refs/heads/builds/mayek-documents-6/downloads/Mayek-Medical-Training.zip) · Use the base weights from the document kit.
- [SHA-256 checksums](SHA256SUMS.txt)

The selected 1,915-step model and reader checks matched all 150 teaching sentences and all 25 development sentences. On 10 additional sentences the reader matched 9 before a correction to distinguish bringing someone back from coming back. After the correction, all 10 matched. These results describe the examples used during development. Errors in new medical texts remain possible.

The packaged reader was tested on Linux. The Windows launcher and style picker still need a Windows test.

See the [source commit](https://github.com/pastemedia/Manipuri-AI/commit/d9ea1ee2d33a496c3d99fe298803840b7de8d68d), [training results](../MEDICAL-TRAINING.md) and [model credits](../DOCUMENT-NOTICES.txt).
