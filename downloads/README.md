# Mayek · Administrative translation

Translate English notices, circulars, office orders, meeting minutes and official letters into Manipuri in Meitei Mayek. The kit also includes General, Academic, News, Magazine, Poetry and Prose.

## Downloads

Use these links to get the files. GitHub’s automatic source archive may contain only Git LFS pointers for the ZIP files.

- [Windows document kit](https://github.com/pastemedia/Manipuri-AI/raw/refs/heads/builds/mayek-documents-5/downloads/Mayek-Administrative.zip) · Extract into a new folder and follow [START-HERE.txt](../START-HERE.txt). Choose **Administrative · notices, orders and letters**. Try `examples/administrative.txt` and `examples/administrative-fresh.txt`.
- [Offline translation comparison](https://github.com/pastemedia/Manipuri-AI/raw/refs/heads/builds/mayek-documents-5/downloads/Mayek-Administrative-Review.html) · Save the HTML file and open it locally to compare the English sources, drafts and AI-written references.
- [Training source, two model updates and evaluation records](https://github.com/pastemedia/Manipuri-AI/raw/refs/heads/builds/mayek-documents-5/downloads/Mayek-Administrative-Training.zip) · Use the base weights from the document kit.
- [SHA-256 checksums](SHA256SUMS.txt)

At 1,824 steps, the model matched all 128 teaching references exactly. On five separate documents, it matched 8 of 25 new sentences exactly and scored 82.7 chrF++, compared with 49.6 for General. The earlier update at 1,584 steps matched 9 of those sentences and scored 84.1. Both updates are in the training archive.

The document reader also matched all 19 headings and fields in the separate documents. Check deadlines, permissions, approval status, names and amounts against the original. Have a fluent editor review translations before official use.

The packaged reader was verified on Linux. The Windows launcher and style picker still need a Windows test.

See the [source commit](https://github.com/pastemedia/Manipuri-AI/commit/48897f9246860e361493eadd29f7587a8627b200), [training results](../ADMINISTRATIVE-TRAINING.md) and [model credits](../DOCUMENT-NOTICES.txt).
