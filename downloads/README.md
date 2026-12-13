**[Download Mayek Beta 2 for Windows x64](https://github.com/pastemedia/Manipuri-AI/raw/refs/heads/builds/mayek-documents-7/downloads/Mayek-Documents-v0.1.0-beta.2.zip)** · [SHA-256 checksum](https://github.com/pastemedia/Manipuri-AI/blob/builds/mayek-documents-7/downloads/SHA256SUMS.txt)

Use **Mayek-Documents-v0.1.0-beta.2.zip** for the complete offline reader. The automatic GitHub source archives omit the model files. The standalone Windows, Android and browser apps remain available in [Beta 1](https://github.com/pastemedia/Manipuri-AI/releases/tag/v0.1.0-beta.1).

### What's new

- **Translate lessons.cmd** adds an English to Meitei Mayek model trained on everyday dialogue, vocabulary, grammar, numbers, time and shopping.
- The reader checks selected weekdays, clock expressions and rupee amounts. It flags retries for review. Double brackets ⟦…⟧ mark text still needing translation.
- **Translate document.cmd** retains General, News, Magazine, Poetry, Prose, Academic, Administrative and Medical. Personal corrections stay in document mode. Lessons runs independently.

### Get started

1. Extract the entire ZIP into a new writable folder. Keep the .work folder and leave your previous installation intact.
2. Install Python 3.13 x64 with Tk and the Windows Python launcher. Run **Set up Mayek.cmd** once online.
3. Run **Translate lessons.cmd** and select **examples/lessons.txt** or your own UTF-8 text file. Translation runs offline after setup.
4. Open the adjacent **.lessons.txt** draft and **.lessons.txt.review.jsonl** log. Both contain private text. Move both before repeating a job.

### Quality and limitations

On held-out combinations of familiar patterns, normalized reference matches rose from 20/77 to 74/77. On clock and December date prompts they rose from 10/53 to 43/53. On a broader 128-item IN22 sample, chrF++ fell from 41.24 to 40.71. These checks measure reference overlap. See [evaluation details](https://github.com/pastemedia/Manipuri-AI/blob/v0.1.0-beta.2/LESSONS.md).

Treat output as a draft. Check dates, amounts, names and negatives even when no warning appears. Have a fluent speaker review important text and a bilingual clinician review any medical translation. The packaged Python readers were tested on Linux. The Windows launchers still need native testing.
