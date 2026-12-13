# Mayek · Academic tests

Translate English school papers into Manipuri in Meitei Mayek. The reader keeps question numbers, choice labels, marks and common maths notation. It also includes the General, News, Magazine, Poetry and Prose modes.

## Downloads

Use the links below. GitHub’s automatic source archive may contain only Git LFS pointers for the ZIP files.

- [Windows document kit](https://github.com/pastemedia/Manipuri-AI/raw/refs/heads/builds/mayek-documents-4/downloads/Mayek-Academic.zip) · Extract into a new folder and follow [START-HERE.txt](../START-HERE.txt). Try `examples/academic.txt` with **Academic · tests and exam papers**.
- [Offline translation comparison](https://github.com/pastemedia/Manipuri-AI/raw/refs/heads/builds/mayek-documents-4/downloads/Mayek-Academic-Review.html) · Save the HTML file and open it locally to compare the English originals, drafts and AI-written references.
- [Training source, model update and evaluation records](https://github.com/pastemedia/Manipuri-AI/raw/refs/heads/builds/mayek-documents-4/downloads/Mayek-Academic-Training.zip) · Use the base weights from the document kit.
- [SHA-256 checksums](SHA256SUMS.txt)

The decoder matched 149 of 153 taught lines exactly. With vocabulary and phrasing checks, the reader matched all 153. It matched 6 of 12 unseen lines exactly. On those lines, wording similarity rose from 43.6 to 83.5 chrF++. A translation can still change what a question asks. Have a fluent subject teacher review any paper before use.

The command-line reader was verified on Linux. The Windows launcher and style picker still need a Windows test.

See the [source commit](https://github.com/pastemedia/Manipuri-AI/commit/ca7eaf95dd797207d81091c4963fd6c45e07b783), [training results](../ACADEMIC-TRAINING.md) and [model credits](../DOCUMENT-NOTICES.txt).
