# Mayek Beta 3 · Manipur Polity

Optional English to Meitei Mayek Fiction decoder. In a test copy of the [Beta 3 Python reader](../mixed-reading/README.md), keep the original model.bin and replace only fiction.delta. Verify this folder with `sha256sum -c SHA256SUMS`. Keep the previous delta for rollback.

Starting from the Geography light checkpoint, the final decoder layer was tuned for two epochs with 36 passages, 37 terms and 17 replay examples. See [run.json](run.json) for hashes and measurements.

On eight held-out passages chrF rose from 34.48 to 35.07. Including six held-out terms, chrF rose from 36.68 to 37.22. These small samples do not establish general translation quality.
