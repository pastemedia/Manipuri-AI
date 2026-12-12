# About Mayek

[Try Beta 1](README.md#download-beta-1) · [Teach Mayek](README.md#teach-mayek-your-wording) · [View the source](https://github.com/pastemedia/Manipuri-AI/tree/v0.1.0-beta.1)

Mayek is a free, offline translator for people who want to write in Manipuri (Meiteilon) using **Meitei Mayek**. It takes English plain text and gives you a draft you can read, check and copy.

The project has two goals. One is to make translation available on a modest phone or PC even when the internet is unavailable. The other is to give Manipuri speakers a way to improve the wording themselves, while keeping their examples on their own computer.

## Why a few words matter

“Where are you?” asks about someone’s current location. Add “going” and the question asks about a destination. Add “from” instead and it asks about origin. A useful translation has to preserve that difference.

| English | Beta 1 grammar draft | What the speaker wants to know |
| --- | --- | --- |
| Where are you? | ꯅꯪ ꯀꯗꯥꯏꯗ ꯂꯩꯔꯤꯕꯅꯣ? | Current location |
| Where are you going? | ꯅꯪ ꯀꯗꯥꯏꯗ ꯆꯠꯂꯤꯕꯅꯣ? | Destination |
| Where are you from? | ꯅꯪ ꯀꯗꯥꯏꯗꯒꯤꯅꯣ? | Place of origin |

These drafts address one person in a familiar way. Who you are speaking to matters. If a different form of address fits your conversation, you can teach it to your own copy in the Windows trainer.

## How Mayek chooses a translation

The line below the translation counts how many sections used each method.

| Result | What happened |
| --- | --- |
| **Saved match** | Mayek found a matching English entry and used its stored translation. |
| **Grammar draft** | Mayek used a grammar rule for a familiar sentence pattern, such as “Where are you?” |
| **Neural prediction** | The small model generated a draft from patterns it learned during training. |
| **Gap** | Mayek left a section untranslated and marked it with `[…]`. |

A result with zero gaps can still be wrong. Check who did what, whether the draft preserved words like “never”, and whether names, numbers and places are correct.

## What stays on your device

The translators run locally. They save unfinished text on the device so an interrupted job can resume. **Clear** removes the saved job. Copy a completed result if you want to keep it.

The optional **Teach Mayek** trainer stores your English text, the draft and your corrections in the unencrypted `.work/personal` folder. It remembers supported corrections and can update a private copy of the model. Some submissions, including reserved evaluation sentences, are saved without changing the model. Your edits can also affect other sentences.

The public beta excludes personal corrections. Sharing a [GitHub issue](https://github.com/pastemedia/Manipuri-AI/issues/new) is a separate, public action. Use a short example that you are comfortable publishing.

## Inside Beta 1

We trained the 983,040-parameter model from scratch for 14,400 steps on 20,364 human-translated English–Manipuri sentence pairs. The portable package uses 8-bit weights and takes **7.79 MB** including the vocabulary and translation memory.

The training pairs come from AI4Bharat’s [Bharat Parallel Corpus Collection](https://huggingface.co/datasets/ai4bharat/BPCC), specifically BPCC-H-Daily and BPCC-H-Wiki. We filtered, deduplicated, normalized and segmented the pairs. Credit goes to Jay Gala and colleagues for [IndicTrans2](https://openreview.net/forum?id=vfT4YuzAYA) (2023). The data is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Mayek uses Noto Sans Meetei Mayek. See the [third-party notices](https://github.com/pastemedia/Manipuri-AI/blob/v0.1.0-beta.1/THIRD-PARTY-NOTICES.txt) for the full credits and licenses.

## What still needs testing

In a [64-sentence development check](https://github.com/pastemedia/Manipuri-AI/blob/v0.1.0-beta.1/ROADMAP.md#development-results) with lookup disabled, the portable model withheld six outputs after number checks. None of the other drafts exactly matched the reference wording. A sentence can have several valid translations, so exact matches alone cannot tell us how often the meaning was right. A bilingual review is still needed.

The offline version has been tested in Edge, including recovery after an interruption. Installation on a physical Android phone, performance on a 2 GB Android phone or 4 GB Windows PC, and the goal of a first sentence within two seconds still need verification.

[Download Mayek](README.md#download-beta-1) · [Read the full evaluation](https://github.com/pastemedia/Manipuri-AI/blob/v0.1.0-beta.1/ROADMAP.md)
