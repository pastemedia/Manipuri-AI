# Mayek Practice · Windows Beta 3

Translate English plain text to Meitei Mayek offline. This kit includes the base reader, all Beta 2 modes, the correction desk and seven additional neural models. A previous installation is optional.

## First translation

1. Download **Mayek-Documents-v0.1.0-beta.3.zip** on the [Beta 3 release page](https://github.com/pastemedia/Manipuri-AI/releases/tag/v0.1.0-beta.3). The automatic source archives omit the weights.
2. Extract the whole ZIP into a new writable folder. Keep the hidden .work directory. Leave any previous installation and its personal profile in place.
3. Install Python 3.13 x64 with Tk and the Windows Python launcher. Run **Set up Mayek.cmd** once with internet access.
4. Open **Translate practice.cmd**, choose **Fiction**, press Translate and select **examples/practice.txt**. Wait for the saved message. Open **examples/practice.fiction.txt**. The file **examples/practice.fiction.txt.review.jsonl** records each source segment, translation, character offset, reader and review warning.
5. Repeat with **Verb Lab** for a second draft ending in **.verbs.txt**. For another run in the same mode, choose a new destination or move the earlier draft and review log first. Both contain private text.

## Choosing a reader

| Practice reader | Use it to try | Output ending |
| --- | --- | --- |
| Fiction | Narrative, internal thoughts, idioms and quoted conversation | .fiction.txt |
| Verb Lab | Past and perfect tenses, negative sentences and questions | .verbs.txt |
| Questions | Short everyday questions, including who, when and why | .questions.txt |
| Dialogue | Future plans, restaurant orders and visits to a doctor | .dialogue.txt |
| Relationships | Personal conversation and feelings | .relationships.txt |
| Stories | Folktales, reported speech and grammar | .stories.txt |
| Reports | News accounts and longer narrative passages | .reports.txt |

Practice keeps one model for the whole file. Include question marks. Separate paragraphs with blank lines. Practice preserves paragraph breaks and retries incomplete translations. Review flags leave the text visible. If a retry cannot finish, the reader keeps that segment in English. There is no topic filter. Spacing, emphasis and punctuation inside a sentence can change.

For dates and prices try **Translate lessons.cmd**. For personal corrections, general documents or the original Prose and other styles, use **Translate document.cmd**. See START-HERE.txt. Practice uses no personal profile, answer key or sentence lookup. It does not include the workshop reference texts or verb tables. A model can still reproduce wording from training.

From PowerShell in the extracted Mayek-Documents folder, specify optional output paths as follows.

~~~powershell
.\.venv\Scripts\python.exe -B -X utf8 training\practice.py --mode fiction examples\practice.txt draft.txt
.\.venv\Scripts\python.exe -B -X utf8 training\practice.py --mode verbs examples\practice.txt comparison.txt
~~~

The command line defaults to fiction when a source is supplied. Run with --help to list mode names.

## How to interpret the results

Fiction continues training from Verb Lab. The two stages used 1,588 distinct English inputs in total, including narrative segments, idiom exercises, changes of tense and earlier lessons. The int8 updates affect the final three decoder layers of the same IndicTrans2 model. These comparisons use the model before the launcher's retries.

| English set | Verb Lab exact matches | Fiction exact matches |
| --- | ---: | ---: |
| Earlier verb questions | 244 / 268 | 236 / 268 |
| New combinations of familiar scene patterns | 29 / 112 | 108 / 112 |
| New dialogue, narrative, idioms and meaning checks | 0 / 24 | 8 / 24 |
| Additional examples written after model selection | 0 / 12 | 3 / 12 |

The 112 exercises reuse familiar patterns. Findings from development informed the second stage. On the 24 new examples, reference overlap measured by chrF++ rose from 49.47 to 74.73. Fiction matched five of eight dialogue questions exactly. None of the six free prose sentences matched the prepared wording exactly. Alternative wordings may be valid. Short exercises and a single reference cannot establish general translation quality. These comparisons apply only to the two models shown.

Check idioms such as “rat race”, which may translate literally. Check names, speaker changes, numbers, tense and negatives even when no warning appears. A draft may omit or invent information. Get fluent review before publication and bilingual clinical review for medical content. This is an experimental Windows kit. Its Python entry points were tested on Linux. Native Windows testing is still needed.
