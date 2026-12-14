# Mayek Lessons · Windows Beta 2

Use **Translate lessons.cmd** for short English sentences, everyday questions, simple time expressions and shopping conversations. **Translate document.cmd** still includes General, News, Magazine, Poetry, Prose, Academic, Administrative and Medical. Choose General for unfamiliar subjects. Each mode produces drafts.

## Try the reader

1. Extract the entire Windows document ZIP into a new writable folder. Keep the hidden .work folder. Leave previous installations and personal profiles in place.
2. Install Python 3.13 x64 with Tk and the Windows Python launcher. Run **Set up Mayek.cmd** once with internet access. Translation then runs offline.
3. Open **Translate lessons.cmd** and select **examples/lessons.txt** or your own UTF-8 text file. Try one sentence per line. Wait for the saved message.
4. Open the adjacent **.lessons.txt** draft and **.lessons.txt.review.jsonl** log. The log contains the source and translation. Keep both private. Move both files before repeating a job, or specify a fresh destination on the command line.

From the extracted folder in PowerShell, you can also run

~~~powershell
.\.venv\Scripts\python.exe -B -X utf8 training\lessons.py examples\lessons.txt draft.txt
~~~

Check all numbers, dates, names, pronouns and negatives against the English. Double brackets ⟦…⟧ mark text that still needs translation. A warning can be wrong, and a translation can be wrong without a warning. Have a fluent Manipuri speaker review important work. Clinical text requires review by a bilingual clinician.

## How it works

Lessons loads a separate int8 update to IndicTrans2. It ignores the personal profile and translation memory. The earlier document modes retain their own weights. Use **Teach Mayek.cmd** to save corrections for document mode.

The reader compares candidate translations and checks selected weekdays, price words and clock expressions. If needed it tries a narrow rule for a complete price or clock expression, or retries with the earlier phrasing model. The log identifies both kinds of retry for review. Preserving digits alone cannot verify the transaction or the direction of a time expression.

## Evaluation

Training used 2,832 distinct pairs across two phases. The selected model includes 2,337 optimization steps on the final three decoder layers. The comparisons below use model output before the launcher's rule and fallback retries. They compare Lessons with the previous phrasing model.

| Held-out checks | Earlier | Lessons |
| --- | ---: | ---: |
| New combinations on familiar patterns, normalized matches | 20/77 | 74/77 |
| Clock prompts and December dates, normalized matches | 10/53 | 43/53 |
| Two passages, 23 segments, chrF++ | 34.21 | 38.48 |
| Broader IN22 sample, 128 segments, chrF++ | 41.24 | 40.71 |

Matching normalizes digit script, spacing and sentence stops. chrF++ measures overlap with a reference translation. The broader score fell slightly and only one of the 23 passage segments matched exactly. These small checks do not establish general translation accuracy. In a separate check of 16 numeric prompts the model preserved digit order on 12, rising to 16 with launcher retries. Review all amounts and times.

See DOCUMENT-NOTICES.txt and THIRD-PARTY-NOTICES.txt for credits and licenses.
