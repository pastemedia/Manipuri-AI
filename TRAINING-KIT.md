# Teach Mayek · Windows training kit

This optional beta lets you teach a local English-to-Manipuri translator by correcting one sentence at a time. For ordinary translation, the [standalone downloads](https://github.com/pastemedia/Manipuri-AI/releases/tag/v0.1.0-beta.1) need no Python setup.

## Start the correction desk

1. Extract the entire ZIP to a new writable folder. Keep the included `.work` directory with the launcher. Use Python 3.13 for Windows x64 with Tk.
2. Open PowerShell in the extracted `Teach-Mayek` folder. Install the dependencies once with an internet connection.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r training\requirements.txt
```

3. Double-click **Teach Mayek.cmd**. The title should include **Round 4**. After setup you can work offline.
4. Enter a sentence and select **Translate**. Review the draft and type the intended meaning in Meitei Mayek. Use **Teach** to save it. **Test without memory** shows what the neural model predicts without lookup or grammar rules.

## What stays on your computer

Each submission goes into the local, unencrypted `.work/personal` folder. Supported corrections update a private copy of the model. Reserved evaluation prompts are excluded from neural updates. A correction can affect other translations. Close the desk before backing up your own folder. Keep personal data out of public bug reports.

## Model and limitations

The included 983,040-parameter model was trained from scratch on 20,364 usable human-translated sentence pairs for 14,400 steps. The Windows trainer loads the float checkpoint. The portable clients use the int8 package. Both include a translation memory. The kit contains hashes of protected prompts and no held-out text, private corrections or dictionary scans.

The model can change names, omit negation and invent unrelated content. Ask a fluent reader to check important wording. The two downloadable apps and HTML version run inference only. They do not import corrections from the desk.

Training source and required attribution are in [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt).
