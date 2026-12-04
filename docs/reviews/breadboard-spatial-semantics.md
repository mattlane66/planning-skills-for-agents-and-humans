# Experimental spatial semantics for breadboards

Status: **projection prototype; adoption not approved** (2026-12-04).

## Hypothesis
A valid breadboard can still be hard to understand. Preserve the canonical model and express reading order, local placement and containment as independent layout requirements. [Brown PLT's Spytial-GDL announcement](https://blog.brownplt.org/2026/12/03/spytial-gdl.html) describes this separation.

The existing dependency-free standalone renderer remains the default. No external runtime, CDN, production dependency or new behavioral edge is added. This pilot emits GDL only; it is not a solver, a new authoritative model or a replacement for targeted sketches.

## Try it
From the repository root:

```sh
node site/shaping-board/test-breadboard-spytial.mjs
node site/shaping-board/breadboard-spytial.cjs model.dsl spatial-intent.json > model.gdl
```

The optional intent JSON is a view specification, for example:

```json
{
  "journey": [
    "P1",
    "P2.1"
  ],
  "placements": [
    {
      "from": "Q1",
      "to": "S1",
      "direction": "right"
    }
  ]
}
```

The journey is a reviewer-selected ordered list of distinct places, not a claim that a direct behavioral wire exists between each pair. The canonical causal trace must be verified separately. Local placements are relative to the first node, using an existing ID pair. The system rail defaults to on; switch it off for views where a global lower rail obscures the story. Place stacks retain affordance declaration order. Return/read/write/show edges are styled separately from control. Dotted IDs are mapped injectively to underscores, while the original ID remains in the displayed label. The output retains every canonical node and typed wire; titles are included, detail/system fields remain in the canonical source. The deliberately conservative label subset rejects unsupported punctuation rather than silently corrupting text. Conflicting spatial placements are not repaired or judged by this exporter.

## Real engine gate
Review [Spytial notation](https://www.siddharthaprasad.com/spytial-gdl/docs/notation/), [requirements](https://www.siddharthaprasad.com/spytial-gdl/docs/requirements/) and [agent checker](https://www.siddharthaprasad.com/spytial-gdl/docs/agent-skill/). Upstream source reviewed at [8e174791](https://github.com/sidprasad/spytial-gdl/tree/8e1747911bb52e42364c6755b6392623425a4ae6), package manifest 0.7.2. Use a disposable checkout of that exact source and its documented checker with Node >=22.20, record the installed package versions and lockfile, and do not load external code into the live Shaping Board. Run the actual engine; unresolved selectors, compiler diagnostics, missing layout or constraint conflicts are failed checks. Check the returned geometry independently rather than treating successful parsing as layout verification.

## Acceptance program before default adoption
1. Freeze identical canonical fixtures: simple grocery list, retry/statechart, candidate alternatives, dense/mixed-fidelity example, and adversarial cycles, dangling references, contradictory placements, detached/subplaces and long or unsafe labels.
2. Compare the existing renderer and actual Spytial output with matched views, record renderer versions, output artifacts, node/edge/label retention, node overlaps, nonincident edge crossings, edge-node intersections, directional violations, layout stability after a one-node change, and render time. Report each fixture, not just averages; define intersection/tolerance rules before seeing results.
3. Require zero semantic drift and zero silently ignored hard constraints. Include a deliberately contradictory pair and verify the actual solver diagnoses it rather than changing canonical content. Check repeat runs and constraint-preserving drag. Require no existing offline, patch, review or accessibility regression.
4. Blind/counterbalance human finger-trace tasks using the same model: identify entry, success, failure/recovery, state effect and observable consequence. Record correctness, time and misunderstandings. Require fewer interpretation errors and no material time regression before proposing default adoption.
5. Only then propose a pinned locally bundled optional renderer, a fallback with explicit diagnostics, agent skill integration, and a review gate for adopting it as default. State sequences, mixed-fidelity sketches, and editing are separate follow-on work.

## Current evidence
Adapter checks executed against the pinned existing canonical parser in the connector JavaScript runtime: 34 assertions passed. The committed Node test is also wired into the existing board test entrypoint. No actual Spytial solve, browser render, comparison or human study was executed. Local environment cannot resolve GitHub for installing the dependency. Status remains UNSOLVED until a real solver run; the default is unchanged.

## Follow-up verification
The first repository health run detected a generated portal drift caused by placing this experimental report under top-level docs. Move it under docs/reviews to keep the pilot out of the published guide inventory. The dedicated headless test uses exact top-level npm versions in an isolated install and preserves the resolved lockfile and JSON results. It distinguishes compile fidelity, solver diagnostics and conflict rejection from final browser geometry. This is not a production dependency or a human comprehension result.

Headless acceptance run [47347722213](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/47347722213) at 2704185a passed all four cases, including explicit contradictory requirements. The earlier real compiler succeeded but the engine import selected the CommonJS browser bundle; the fix uses the pinned ESM export. Browser checks are a separate gate; compare actual node rectangles and sampled SVG paths, not abstract layout instances. The browser pilot is limited to the retry fixture and two view/declaration-order variants, not the full planned corpus.

## Independent screenshot audit (2026-12-04)
Downloaded and inspected actual screenshots from run 47348416636: the Spytial canvas was only ~150px high and the grocery graph was nearly invisible. The original geometry results therefore do not establish legibility and screen-pixel tolerances can mask defects at such a small zoom. The next revision adds a sized, local bundled preview with explicit canonical node and wire tables, an offline browser check, a camera-settle check and minimum screen-text measurement. It also adds the required action version comments after repository health identified the workflow policy violation. Both checks must pass before adoption.

## Scenario-focused follow-up
The corrected 800px preview proved canonical table fidelity (all rows and wires) for all five cases, but all five failed the new visual gate. The small diagrams were readable; their apparent alignment failures used a center-coordinate oracle. The pinned upstream [AlignmentConstraint interface](https://github.com/sidprasad/spytial-core/blob/v6.8.4/src/layout/interfaces.ts) explicitly aligns visible leading edges, and the actual rectangle data showed those edges coincide. Correct the oracle to test left/top edges at the same 2px tolerance, rather than loosen tolerance. The large grocery and import diagrams had min text of 2.0px and 6.5px respectively; those are genuine full-view failures. Preserve the same minimum-text gate and add separately scored scenario views with explicit canonical wire subsets and omission counts. The full view continues to be tested and must not be reported as passed just because a focused view passes.

## Current visual results at c6153b46
[Run 47351698799](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/47351698799): all nine browser cases preserve canonical details/wires, have no observed node overlaps, wire-node intrusions or leading-edge constraint violations. Four of nine pass all current gates. Five fail fitted text size (grocery full 2.00 px; import full 6.49; duplicate 6.16; bought 3.81; cancel 6.51). The full browser gate remains failed. The experimental preview is not yet a production renderer. The original screen-pixel crossing count was affected by camera scale; do not compare across zoom without caveats. Add a separate real-interaction suite even when fitted readability fails: repeatability, actual pointer drag and warm versus fresh semantic revision, with independent geometry and graph-preservation checks. This does not claim integration with the existing patch-review UI.
