# Adaptive interaction reasoning

This is a conditional method within breadboarding, not a new skill, stage, or planning authority. Use the smallest analysis that resolves the decision. Retain the canonical tables and exact breadboard/v1 as the behavioral source; every derived artifact is revision-bound. A candidate remains exploratory; a current-state map remains descriptive; accepted intent can change only through the existing gates.

## Select methods before mapping

Record the scenario, question, mode, evidence, budget and method decisions (used / not applicable / blocked with reason). Reconsider as new gaps emerge.

| Trigger | Method | Inspectable output |
|---|---|---|
| Domain concepts or relationships are unclear | Object-first inventory | Objects, relationships, actors, actions, lifecycle and evidence |
| Product-relevant alternative arrangements remain | Alternatives | Two genuinely different mechanisms or explicit reason not to; R/S and appetite implications |
| Task discoverability or feedback is uncertain | Cognitive walkthrough | Per-step goal, available action, recognition and feedback judgments |
| Lifecycle, timing, concurrency or permissions change possible actions | State reasoning | Bounded state/event/guard/effect inventory with IDs and gaps |
| Interruptions or conflicting actions can matter | Counterexamples | Minimal failing traces, violated requirement, and proposed repair |
| A recurring mechanism is relevant | Pattern retrieval | Applicable pattern, assumptions, counterconditions and local adaptations |
| Explicit state/event semantics support a finite abstraction | Playback | Revision-bound examples and reachable counterexamples; no invented transitions |
| Nontrivial visual is being accepted or adopted | Independent reconstruction | Source-blind reconstructed behaviors, comparison, and repair ledger |

### Object-first inventory
Start with the entities people care about, not a list of screens. For each, record identity, meaningful relationships/cardinalities (unknown if unsupported), lifecycle, who can perform which action, evidence, and which scenario requires it. Derive places from contexts of action; do not make a page or database for every object. Reconcile against current code in descriptive mode and against the selected mechanisms in normative mode. Do not silently add requirements.

### Alternatives and patterns
Distinguish alternative behavior (different canonical mechanisms, returned to shaping for Fit Check and Reverse Fit Check) from alternative visual compositions (identical canonical revision). Compare the smallest relevant region; avoid superficial variants or premature selection. Use the pattern catalog in this directory as hypothesis seeds, not accepted defaults. Prefer existing examples when they support the situation; record any mismatch and don't assume implementation.

### Cognitive walkthrough
Choose a concrete actor, their prior knowledge, goal and starting state. For each user step ask: would they attempt the right effect, notice the available action, associate it with the goal, and recognize progress from feedback? Record yes/no/uncertain, rationale grounded in the visible view and canonical IDs, and a proposed repair or evidence need. Text alone cannot establish discoverability where placement matters: request a focal sketch. Independent reviewer when feasible; distinguish author self-review, independent agent critique, and actual user observation. This is diagnostic, not measured usability. Adapted from [Wharton, Rieman, Lewis and Polson (1994)](https://www.usabilitybok.org/cognitive-walkthrough/).

### State reasoning and counterexamples
Map event (user/message/time/automatic), precondition, guard, effects, and next available actions. Distinguish blocking places from local state. Ask what happens under repeat, retry, cancellation, stale response, competing writers, permission loss, interruption/restoration, and no response; only include material cases. Build a minimal concrete sequence of events, initial conditions, expected observable outcome (from R or evidence), modeled outcome and violated requirement. If no rule answers the question, record an explicit gap, not an invented path. Return conflicting proposed changes to shaping. In current-state mode record observed versus inferred behavior. In candidate mode this is a provisional state reasoning table, not the formal statechart skill; invoke the existing statechart skill only for its accepted-breadboard prerequisites. Hierarchy and concurrent state distinctions are inspired by [Harel (1987)](https://doi.org/10.1016/0167-6423(87)90035-9), not a claim of full statechart formal semantics.

### Bounded playback
When the source supports an explicit finite abstraction, use the optional Shaping Board companion `breadboard-playback.cjs` in the repository. It consumes canonical DSL and a derived table of named states, events, canonical path keys, explicit available event IDs per state, explicit gaps (including each declared event with no modeled transition), terminal states and forbidden states. A user event must belong to a place represented in its source state. The named state is an abstraction of a complete relevant situation, not a new canonical node. Include a source reference for every state and property. The same event can have several possible destinations (explored as nondeterminism, not silently prioritized). The interpreter checks canonical revision, references and path contiguity, then explores all reachable transitions within the declared bound. It returns paths to forbidden states, unexplained dead ends, declared gaps and unexamined frontier. To play a model, call the module's choices function or use `node site/shaping-board/breadboard-playback.cjs MODEL.dsl ABSTRACTION.json play '[0,1]'` (zero-based choice indices at each state; omit history to start). Use `explore` instead of `play` for exhaustive reachable-state checks within the bound. The command displays the modeled state, possible next actions, backed paths and gaps, and performs no product side effects. A terminal state is terminal for the declared scenario, not necessarily for the application. It does not infer guards, prove path timing, derive business semantics, or run the real product. A reviewer must independently check that the abstraction and properties are supported and complete. A bounded pass cannot prove unbounded liveness, concurrency correctness, or actual usability. Keep playback separate from the existing executable breadboard build contract.

### Independent reconstruction
Freeze the canonical source, scenario questions and expected behavior before review. Give the independent reviewer only the rendered board and task context, not the tables or expected answers. Ask for available actions by place/state, transitions and conditions, state effects, outcomes, and uncertainties. Compare atomic facts (missing, correct, invented, contradictory) against frozen answers, including omitted scope disclosures. Record reviewer identity, exposure, timing, artifact hashes and discrepancies. Recompose and repeat on a new reviewer or new task; do not relabel an author review as blind. A model reviewer and real human reviewer are separate evidence. Geometry and DOM tests cannot substitute for either.

## Review and stop
Use a compact ledger: method | trigger | applied/not applicable/blocked | inputs | findings (IDs) | repair/gate | verification evidence. Do not declare a selected design complete when a required behavior, source, or relevant counterexample is unresolved. A focused candidate may stop with uncertainty clearly stated. No formal check may grant acceptance, change R/S, or authorize implementation. Keep visual fidelity low except where spatial reasoning demands it.
