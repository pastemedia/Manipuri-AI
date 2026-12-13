# MayekGraph implementation plan

The first working slice targets the Python Practice reader in Mayek Documents Beta 3. A change to the shared decoder is optional. All seven Practice modes can use the add-on. The measurements here cover Fiction, the command-line default.

## Decisions and checkpoints

1. **Audit and freeze**. Start at `6007fdc3a1221317d401084d91eef21330e8cb63`. Inspect the released kit, map the call graph, run the existing tests and save the original translations of two pinned IN22 samples before changing the decoder.
2. **Find a high-cost error**. Inspect the three complete candidate translations of each of 20 development prompts. In one example all three gave the same suspect ending for “Has your mother eaten yet?” Candidate selection alone could never recover the supplied affirmative perfect form there.
3. **Build a narrow intervention**. Index the supplied examples and suffixes in SQLite. Only propose a new predicate when the English construction, target root and conflicting ending are recognised. Reuse the network’s complete candidates for other choices. Preserve the original in case of uncertainty.
4. **Expand by evidence**. Add contextual senses, agent and recipient checks, terminology, scope warnings, document-local references, phrase mining and error review. Profile the uploaded verb resources offline and separate proposed knowledge from trusted data.
5. **Test neural changes independently**. Train on graph-selected, attributable BPCC parallel text with general replay. Compare each new checkpoint with the unchanged parent. Require separate human approval before any machine proposal becomes supervision.
6. **Gate and roll back**. Reject a drop over 0.5 chrF++ on either pilot domain or a lost diagnostic cue. Investigate increases in copied text, mixed script or incorrect question counts. A small pilot cannot clear a checkpoint for release. Require independent native review of meaning, polarity, omitted material and naturalness.

## Next decisions

- Review the failed time, aspect and command examples first. Establish multiple acceptable references and explicit disagreement handling before expanding the inflection list.
- Resolve spelling variants, homonyms and polysemy in the candidate dictionary. Seek contextual evidence for physical movement, business operation, machine operation, river flow and programme duration before adding new readings of “run”.
- Obtain authorised native material with document boundaries and separate speakers. Reserve entire works and contrast families before extracting further patterns. Measure long-distance identity, pronoun consistency, register and narrative coherence.
- Calibrate decision thresholds on a separate set of native judgements. Compare graph-only and model-only changes again on a fresh sample. Limit additional training to improvements that survive this comparison.

[Architecture](MAYEKGRAPH_ARCHITECTURE.md) · [Ontology](MAYEKGRAPH_ONTOLOGY.md) · [Training](MAYEKGRAPH_TRAINING_INTEGRATION.md) · [Measurements](MAYEKGRAPH_BENCHMARKS.md) · [Status](MAYEKGRAPH_PROGRESS.md)
