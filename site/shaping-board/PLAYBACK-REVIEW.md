# Playback review: existing background import example

Source: the repository's [accepted import breadboard](../../examples/statechart-retry-workflow/01-accepted-breadboard.md), [derived statechart](../../examples/statechart-retry-workflow/02-derived-statechart.md), and composition-import-lifecycle.json canonical DSL. No change to accepted intent. This is a bounded abstraction of the example, not product runtime evidence.

The fixture preserves the source's start, invalid-file, progress, success, failure, cancellation, timeout, and retry paths. Visible destination and state identifiers are supported by the source, while the tool checks the contiguous primary path only; separate store effects must be inspected in the canonical model (e.g. N5 writes S2, N5 navigates P3, and N5 returns U6). The abstraction explicitly records unresolved late completion after cancellation and a missing-file retry. It does not invent an actual product policy.

The regression constructs a hypothetical, unsafe interpretation in which a completion message delivered after cancellation is allowed to change the result. It adds a candidate state (late-success) and a backed transition using the *existing* N4 return wire, and attaches a hypothetical requirement "Do not replace a confirmed canceled result with a late success." The expected counterexample is U2 → U3 → N4. This requirement and hypothesis are not accepted in the source; the counterexample demonstrates a review mechanism, not a discovered implementation defect. A proposed guarded repair would need to return to the human gate. The fixture's original unresolved state remains unresolved.

Run:

    node site/shaping-board/test-breadboard-playback.mjs

To explore interactively, extract base_dsl from composition-import-lifecycle.json to a .dsl file and run the playback CLI with playback-import-lifecycle.json. The original abstraction must report FINDINGS (explicit gaps); a bounded explorer must never label undiscovered states unreachable.
