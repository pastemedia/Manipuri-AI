# Mayek Beta 3 · MayekVerify trial

Run `sha256sum -c SHA256SUMS` here. In a test copy of the [Beta 3 Python reader](../mixed-reading/README.md), back up fiction.delta and replace it with this file. Keep the original model.bin. The delta includes both passes. [MayekVerify](../../MAYEKVERIFY.md) also runs as a separate structural check in the updated Python reader.

Starting from the Studio checkpoint, the first pass used 20,557 distinct prompts and the second added 21,518, including 19,442 BPCC examples. Screening excluded 213 distinct flagged pairs. See [first pass](first-pass.json), [second pass](run.json) and [scores](scores.json).

Across 167 held-out passages, chrF rose from 38.67 to 41.43 to 41.63. Flagged outputs went from 26 to 16 to 18. Parenting declined from 36.91 to 36.03. On 120 separate question prompts, chrF rose from 89.48 to 92.06. These scores measure reference similarity and do not certify meaning.
