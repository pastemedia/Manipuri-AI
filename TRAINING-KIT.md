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

## Practice sentence patterns

Use **Next prompt** to work through related sentences. Have a fluent speaker check each Meitei Mayek answer before pressing **Teach**. Skip uncertain drafts. For example, compare “I will come tomorrow” with “I will not come tomorrow”. Check that the time stays the same and the verb expresses the change in meaning.

When a related correction is available, half the update steps use a previous correction from that set in the usual replay slot. Other steps keep general practice. Only eligible personal examples enter this pool. The trainer never creates Manipuri answers by swapping words.

To check transfer, record **Test without memory** for “They will come tomorrow” and “They will not come tomorrow” before and after teaching the first-person pair. Leave those two test sentences untaught. Check the subject, time, verb and negation separately.

## Automatic practice (experimental)

On each launch, after recovering your corrections, the trainer attempts one offline round. The earlier auto-practice ZIP includes a private checkpoint from three rounds using only the bundled training examples. Extract into a new folder. For an existing Beta 1 installation, close the desk and apply the update ZIP inside a backup copy of Teach-Mayek instead. The update leaves .work intact.

Mayek samples 96 eligible training examples, excluding protected prompts and personal overrides. It focuses on 16 difficult examples from 64 and rehearses up to 16 older corrections. It keeps a candidate only when average prediction loss falls on the other 32 examples and does not rise on the latest eight distinct eligible corrections, if available. These checks use previously seen data. Individual translations can still worsen. Check important sentences with a fluent speaker.

The window title shows Accepted, Rejected, Skipped, Unstable or Off. To pause, create an empty file named pause-practice.txt in .work/personal. Remove that file to resume. Back up .work/personal with the desk closed before experimenting. Automatic practice never submits generated translations as corrections.

## Document edition

Use START-HERE.txt in the document ZIP and run its setup script. It adds CTranslate2 and Sacremoses. This edition starts with an empty personal profile. The separate document network descends from the three-round checkpoint. Use **Translate document.cmd** for the new network. **Teach Mayek.cmd** updates the personal model and exact correction store. The document reader reuses those corrections. It never saves its own drafts as corrections.
