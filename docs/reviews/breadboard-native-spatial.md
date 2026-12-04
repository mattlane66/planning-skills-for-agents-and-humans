# Native breadboard projection — architectural correction

2026-12-04. The first Spytial preview was a generic directed graph. Even where its geometric checks passed, it did not demonstrate the visual language specified by the breadboarding skill. Do not equate solving spatial constraints with explaining behavior.

## Boundary
Canonical tables and breadboard/v1 remain authoritative. Spytial provides constrained geometry and routes. A separate native SVG projection owns the visual notation: underlined places, unboxed affordances, secondary system text, explicit decision labels, dashed store boundaries, solid control wires and dashed data/consequence wires. Stable IDs and exact typed relationships survive the projection. No generic graph web component or runtime solver is present in the generated native HTML. The diagnostic Spytial preview remains available only as evidence. This does not yet replace the Shaping Board renderer.

## Acceptance
Compare actual output against the existing composition grammar in breadboarding/references/notation-rendering-and-slicing.md. Verify exact node/edge identity, expected visual element forms, escaped data, native text size, text fitting reserved geometry, and bounded review canvas. A full board that requires scrolling fails the current overview gate; a focused view must disclose omissions. Keep all failed cases. Review actual screenshots for causal reading order and traceability. Native text and retained solver routes still need an independent collision/endpoint audit, and real humans must evaluate explanatory effectiveness. Do not adopt as production until these open checks pass.

This slice uses the solver's actual browser geometry and sampled routed paths, not a newly invented graph layout. Future composition work should reduce empty space, arrange local branches, and deliberately place the scenario entry and consequence; never just shrink text.
