# Interaction schematic composition (v1)

The diagram is a low-fidelity explanation of a working breadboard, not an alternative behavior model. Keep the existing breadboard/v1 grammar. A composition is a separate, disposable JSON sidecar; never apply it as a semantic patch. No external graph engine or dependency.

## Agent workflow

1. Start with a scenario and the decision-relevant uncertainty; map it in the canonical model. Freeze the complete canonical DSL. Select a primary trace and meaningful alternative/return traces. Walk through each from entry to consequence; trace backward from outcomes.
2. Compose a low-cost overview: place headings establish context; user-facing affordances sit below their place; keep the consequential system notes below or between the places they explain. Read left to right where appropriate. Label transitions with their effect, not the initiating action. Do not invent backend names, permissions, conditions, or outcomes; mark unknowns as questions in the planning artifact. Use stable IDs to link visible and technical language.
3. Create a different named view when the overview is dense or when a local branch deserves detail. Never imply omitted behavior is absent from the model. Separate alternative actions rather than suggesting sequential steps. When words cannot explain the spatial mechanism, append a small focal sketch with canonical IDs using the existing mixed-fidelity skill; do not make a whole screen specification.
4. Return a BreadboardComposition JSON following the example. Prefer deliberate placement and native labels over automatic graph layout. Try a second composition when the first is unclear. The Board accepts the sidecar separately in its Paths panel and supports switching views, existing story highlighting, and a wire-by-wire walkthrough from named traces. No behavioral authority changes.
5. Render and inspect actual output at natural scale. Check local grouping, visual emphasis, label size, arrow endpoints, crossings and effect clarity. Have a separate reviewer reconstruct entry, decisions, success/failure, state effects and consequence from the rendered visual without the canonical tables; compare the reconstructed wires and outcomes against the accepted source. Report ambiguous/missing/invented behavior and recompose. Record reviewer and evidence; automated shape/route checks are not a comprehension test. Never claim a review that did not occur.

## Format

See [composition-example.json](composition-example.json). `base_dsl` must be the exact full canonical serialization, including the final newline. Each view specifies title, purpose, node positions (x/y in 4px units, optional reserved width), exact canonical wire keys (FROM kind TO), concise effect labels, and one or more directed traces as ordered wire keys. Include parent place context. A view can omit nodes and wires, but counts are disclosed. Every displayed wire must belong to a trace; parallel data paths may have their own trace. The renderer finds short orthogonal paths around the reserved node rectangles, preferring fewer crossings; optional port choices L/R/T/B and bounded orthogonal integer waypoints can make a particular path deliberate. Unknown, stale, overlapping or impossible views fail rather than mutate the graph. The original renderer remains available when the sidecar is missing or invalid. The view selection does not change planning truth.

This first implementation does not automate alternative design judgment or validate the truth of effect prose. A source-informed review and an independent reverse-reconstruction trial are still required. Focal sketches remain separate existing skill artifacts, not arbitrary SVG in the sidecar.

## Additional review fixtures

- [Queue candidate](composition-queue-candidate.json) adapts the repository's guided-whiteboard-capture candidate; unknown implementation and storage remain unknown. The Cancel question is not a modeled affordance.
- [Background import](composition-import-lifecycle.json) is a typed projection of the accepted statechart-retry-workflow breadboard. Two named views preserve the exact selected wire subsets for cancellation and retry, disclose omissions, and retain the complete projection in the sidecar. The explicit S1→N2 read comes from the source's retry branch. No change to accepted Markdown is implied.
