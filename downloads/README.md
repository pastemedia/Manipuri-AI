**[Download Mayek Beta 3 for Windows x64](https://github.com/pastemedia/Manipuri-AI/raw/refs/heads/builds/mayek-documents-8/downloads/Mayek-Documents-v0.1.0-beta.3.zip)** · [SHA-256 checksum](https://github.com/pastemedia/Manipuri-AI/blob/builds/mayek-documents-8/downloads/SHA256SUMS.txt)

Choose **Mayek-Documents-v0.1.0-beta.3.zip** (259 MB) for the complete kit hosted in this repository with Git LFS. GitHub’s automatic source archives omit the models. The standalone Windows, Android and browser apps remain available in [Beta 1](https://github.com/pastemedia/Manipuri-AI/releases/tag/v0.1.0-beta.1).

### What’s new

- **Translate practice.cmd** adds seven readers. Try Fiction for longer passages, Verb Lab for tense and negation, or Questions for short questions. Dialogue, Relationships, Stories and Reports cover other styles.
- Practice uses your chosen model throughout the file. It keeps paragraph breaks, retries incomplete translations and leaves the original English visible if a retry fails. Review warnings do not hide text. There is no topic filter.
- All Beta 2 readers and the correction desk are included. Personal corrections stay in document mode. Practice runs independently. The download excludes the original workshop texts, verb tables and personal profiles.

### Get started

1. Extract the whole ZIP into a new writable folder, including the .work directory. Keep any previous installation intact.
2. Install Python 3.13 x64 with Tk and the Windows Python launcher. Run **Set up Mayek.cmd** once online.
3. Open **Translate practice.cmd**, choose **Fiction**, press Translate and select **examples/practice.txt**. Translation works offline after setup.
4. Open **examples/practice.fiction.txt**. Keep its **.review.jsonl** log private because it includes the original and translated text. Choose Verb Lab to compare a second draft.

### Quality and limitations

On 24 new dialogue, narrative, idiom and meaning checks, Fiction matched 8 references exactly and Verb Lab matched 0. On 268 earlier verb questions, Verb Lab matched 244 and Fiction matched 236. Exact wording is only one measure. [Read the guide and evaluation](https://github.com/pastemedia/Manipuri-AI/blob/v0.1.0-beta.3/PRACTICE.md).

These are experimental drafts. Check names, numbers, idioms and negatives even if no warning appears. Get fluent review for important texts and bilingual clinical review for medical content. The packaged Python readers were tested on Linux. Native Windows testing is still needed.
