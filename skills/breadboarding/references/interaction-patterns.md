# Interaction pattern seeds

Use only when triggered by a scenario; these are design hypotheses, not a verified universal library or implementation prescription. Retrieve the relevant row, check its assumptions, compare alternatives, map explicitly to canonical IDs, and test the listed failure. Record source and local evidence; no behavior is adopted solely from this catalog.

| Pattern | Candidate mechanism | Assumptions to establish | Counterexample to examine |
|---|---|---|---|
| Search/filter | Input changes query; results return from source; clear restores scope | Scope and matching semantics known | Old response arrives after newer query |
| Optimistic update | Visible provisional effect, reconcile on response | Reversal and pending status acceptable | Server rejection after a second edit |
| Undo | Reversible operation and explicit undo affordance | Reversibility and expiry policy | Undo after concurrent edit |
| Permission gate | Evaluate action permission; show allowed or denied effect | Identity and authority source known | Permission revoked while action pending |
| Background job | Submit, pending, result/failure; optional cancel/retry | Lifecycle and job identity known | Late success after cancellation |
| Approval | Pending request, decision, persist and notify as appropriate | Decision authority and rules known | Two approvers act on same revision |
| Collaborative edit | Local edits, shared state, explicit conflict handling | Merge/conflict policy known | Concurrent incompatible edits |
| Conflict resolution | Compare versions, choose or reconcile, commit decision | Versions and authority are known | Another revision arrives during resolution |

Repository examples to inspect: simple-grocery-list (local states and persistence), statechart-retry-workflow (background import), guided-whiteboard-capture (queue candidate). They are examples, not evidence that these patterns fit a new product. Promote a pattern to a verified reusable mechanism only after a source-backed example, positive and negative traces, and independent review.
