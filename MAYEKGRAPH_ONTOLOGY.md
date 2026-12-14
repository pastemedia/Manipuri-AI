# MayekGraph ontology and review policy

Schema 1 targets `mayek-practice-v3`. Each SQLite file stores one graph and a monotonic revision. A node has a stable SHA-256 identifier over source, kind, normalised key, surface and attributes. Source IDs include origin, licence and SHA-256. A source line is a logical record number, with zero reserved for compiled entries. Unicode uses NFC, trimmed space and case-folded English lookups with normalised apostrophes. Imported examples retain their source spelling in the attributes. Exact duplicate facts within a source are collapsed. Different sources remain separately attributable.

| View | Evidence and relationships | Current translation use |
|---|---|---|
| Lexical | Lexemes, optional part of speech, synonym, antonym, homonym, register, domain and alternative-script evidence | Exact terms and optional user glossary. Conflicting entries are left unresolved |
| Morphology | Root → realised_as → form → suffix → affix. Forms record stem, features and known alternation when available | Reverse segmentation and closed-list generation, including ꯆꯦꯟ → ꯆꯦꯜꯂꯤ |
| Grammar | Rule → illustrated_by → example, plus conditions, alternatives and exceptions | Question, tense, command, modality, condition, possession and scope cues |
| Semantic | Sense → denotes → concept, with lexical triggers | Distinguishes some cooked and uncooked rice and kinship readings. Checks giver and recipient cues |
| Idiom | Literal reading, meaning, strategy, register, contexts, cues and examples | Literal-object evidence can favour an existing beam. Unconfirmed idioms generate review prompts |
| Pattern | Source anchor → collocation → attested_in → corpus examples | Reviewed patterns can supply soft ranking signals. Frequencies are proposals |
| Context | Per-stream events with sentence index, speaker, topic, relations, cues and a bounded draft excerpt | Recent related events and scope warnings |
| Entity | Preferred term, alias evidence, name memory, pronoun and possible_reference link | Favour a supplied name already present in a beam. Uncertain links are never asserted as facts |
| Error | Incorrect and corrected text, explanation, category, severity, model, group, violates and relates_to edges | Repeat-error warnings, review, preference export and supervised selection |

Session events and name memory are transient. Persistent linguistic data, provenance and review history share SQLite. The `candidate_cue` edge on a BPCC sentence records a heuristic sampler decision. It cannot verify a rule or prove a linguistic analysis.

## Trust levels

- **candidate** covers imported entries, mined phrases, human corrections awaiting review and model suggestions. The origin field distinguishes how they were obtained. **synthetic** marks four unverified idiom suggestions. Both are excluded from active lookup.
- **supplied** identifies the small compiled workshop examples. They are available in opt-in mode with a policy weight of 0.9. Their source is the user's tables. This weight is a retrieval priority, not an empirical probability or a native review. They cannot supervise training by default.
- **corpus** identifies checksum-pinned BPCC-H translations at weight 0.9. These are the only automatically eligible source of neural training examples. Their extracted properties remain hypotheses.
- **verified** requires a separate explicit accept decision, reviewer and reference. **rejected** removes an entry from active use. Decisions are logged with revision and time. Local users are responsible for the truth of their attestations. There is no identity service.
- **evidence** is a node type for unaligned text, including Bengali-script material. Such text cannot silently become a Mayek target. Coverage of Bengali spellings, productive prefix morphology, honorifics, idioms and complex clauses is incomplete.

A rule stores its identifier, category, conditions, target patterns, examples, exceptions, provenance, priority and status. Every error uses a controlled class in `store.ERRORS`, covering meaning, form, scope, unnatural phrasing, idioms, culture, context, pronouns, names, omissions, additions, hallucinations, script and terminology.

## Local source formats

The importer requires an explicit origin and a supported rights declaration. The current allowlist is `authorised-local`, `CC0-1.0` and `CC-BY-4.0`. This validates a declaration only. Check ownership, permitted use and attribution separately before import. Keep locally authorised data out of public builds. Work on a copy of the database. The CLI rolls back a failed import.

Use CSV or TSV headers `en,mni` or `English,Meitei Mayek`, JSON arrays or a `pairs` array, JSONL objects, tab-separated TXT, XML entry or pair elements with named child fields, or a read-only SQLite `pairs` table. Uploaded verb headers, the merged verb master and Mayek lesson headers have dedicated mappings. Blank or incomplete pairs are counted. The default import budget is 100,000 records and 64 MiB per resource. Documents with text layers can use pypdf, XML requires defusedxml. Plain passages, HTML and PDF are segmented as evidence with no automatic parallel alignment or OCR.

Use `--kind form` with features or tense and optional root. Use `--kind sense` with sense and space-separated cues, and `--kind idiom` with literal, meaning, strategy, register, examples, context and cues. Specify `document` and `family` on linked examples to protect splits. Missing document IDs default to the entire imported source. Preserve the original file and its digest for future review.
