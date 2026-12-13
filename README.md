# Mayek · English to Manipuri

Mayek translates English plain text into Manipuri written in **Meitei Mayek**. Download it once and translate offline on your Windows PC or Android phone. No account is required.

[About Mayek](ABOUT.md) · [Beta 1 release notes](https://github.com/pastemedia/Manipuri-AI/releases/tag/v0.1.0-beta.1) · [Report a problem](https://github.com/pastemedia/Manipuri-AI/issues/new)

> **Mayek produces drafts.** Mayek can leave out “not”, change a name or give an unrelated answer. Keep the English text and ask a fluent Manipuri speaker to check important translations.

## [Download Beta 2 for Windows](https://github.com/pastemedia/Manipuri-AI/releases/tag/v0.1.0-beta.2)

Choose **Mayek-Documents-v0.1.0-beta.2.zip** (207 MB) from the link at the top of the release notes. Extract it into a new folder, install Python 3.13 x64 with Tk and the Windows Python launcher, then run **Set up Mayek.cmd** once online.

Open **Translate lessons.cmd** for short conversations, dates, times and shopping. Try **examples/lessons.txt**. For longer texts, use **Translate document.cmd**. Both work offline after setup. See the [Lessons guide and evaluation](https://github.com/pastemedia/Manipuri-AI/blob/v0.1.0-beta.2/LESSONS.md) and [tagged source](https://github.com/pastemedia/Manipuri-AI/tree/v0.1.0-beta.2).

## Download Beta 1 apps

Choose one translator. If you already have Microsoft Edge, you can try the HTML file without installing anything.

| Platform | Download | Getting started |
| --- | --- | --- |
| Windows x64 | [Mayek.exe](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.1.0-beta.1/Mayek.exe) · 15.87 MB | Open the launcher on a PC with Microsoft Edge. This beta launcher is unsigned. |
| Android 8 or later | [Mayek-beta.apk](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.1.0-beta.1/Mayek-beta.apk) · 3.82 MB | Install the beta-signed APK. Use an up-to-date Android System WebView. |
| Browser | [Mayek.html](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.1.0-beta.1/Mayek.html) · 10.81 MB | Save the file and open it locally in Edge. No server is needed. |

[SHA-256 checksums](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.1.0-beta.1/SHA256SUMS.txt) · [Third-party notices](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.1.0-beta.1/THIRD-PARTY-NOTICES.txt)

## Try three questions

Paste these lines into **English** and select **Translate**.

```text
Where are you?
Where are you going?
Where are you from?
```

![Mayek Beta 1 displaying the three questions alongside their Meitei Mayek drafts. The status line reports three grammar drafts and zero gaps.](docs/mayek-beta-preview.png)

*The three answers in this screenshot come from grammar rules. They distinguish present location, destination and origin. [See how Mayek chooses a translation.](ABOUT.md#how-mayek-chooses-a-translation)*

### Working with longer text

- Mayek translates in sections and saves unfinished work locally. If the app closes mid-translation, reopen it on the same device to continue.
- Select **Stop** to pause, then **Resume** to continue. **Clear** removes the saved job.
- Check each `[…]` against the English original. It marks a section Mayek left untranslated.
- Select **Copy** before closing. Mayek removes the saved job when translation finishes.

Beta 1 accepts plain text only. To translate a passage from a Word file or PDF, copy its text into Mayek. Scans, photos and document formatting are outside this release.

## Teach Mayek your wording

The optional [Windows training kit](https://github.com/pastemedia/Manipuri-AI/releases/download/v0.1.0-beta.1/Mayek-Training-Kit.zip) (6.83 MB) lets you correct one sentence at a time. Follow the [setup guide](https://github.com/pastemedia/Manipuri-AI/blob/v0.1.0-beta.1/TRAINING-KIT.md) with Python 3.13 and Tk. The first dependency installation needs internet access.

1. Open **Teach Mayek.cmd**, enter an English sentence and select **Translate**.
2. Edit the Meitei Mayek draft and select **Teach**. Every submission is saved immediately. The status tells you whether the model also updated.
3. Try the sentence again. Use **Test without memory** to see what the model predicts without saved matches or grammar rules.

Corrections stay in the trainer’s local profile. They do not sync to the Windows, Android or HTML translators.

## Help improve a translation

[Open a public issue](https://github.com/pastemedia/Manipuri-AI/issues/new) with a short English example, Mayek’s output, your preferred Meitei Mayek wording and the platform you used. Remove names and private details first. Keep your training profile private.

## Source and testing

The `main` branch contains the public documentation. For the code that produced the Beta 1 apps, [browse the tagged source](https://github.com/pastemedia/Manipuri-AI/tree/v0.1.0-beta.1) or clone it directly.

```sh
git clone --branch v0.1.0-beta.1 --single-branch https://github.com/pastemedia/Manipuri-AI.git
```

[Build instructions](https://github.com/pastemedia/Manipuri-AI/blob/v0.1.0-beta.1/README.md#building-and-testing) · [Training setup](https://github.com/pastemedia/Manipuri-AI/blob/v0.1.0-beta.1/README.md#prepare-a-new-pc) · [Evaluation results and roadmap](https://github.com/pastemedia/Manipuri-AI/blob/v0.1.0-beta.1/ROADMAP.md)
