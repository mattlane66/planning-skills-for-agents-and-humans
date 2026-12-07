# Phase H — Deliver

Use only when proportionate and when the environment actually supports the requested artifacts.

Reopen the complete structured state before rendering.

## Canonical source

The structured research state is the authoritative analytical record. The Markdown Decision Brief is the canonical portable representation; the standalone HTML report is the primary human-facing reading artifact.

When file tools are available, regenerate the Decision Brief from `decision_outcome.json` with `scripts/render_decision_brief.py` before producing derived views.

After delivery checks pass, explicitly record `manifest.deterministic_validation` as
`PASSED`, set `manifest.phase` to `H`, `manifest.study_status` to `COMPLETE`, and
`manifest.model_check` to `COMPLETED`. Regenerate the brief after final state changes
and run deterministic validation again so its completion markers are current. The
validator is read-only; if this last check fails, explicitly return validation status
to `FAILED` before repair. COMPLETE does not imply human review; keep `human_review`
separate.

PDF and HTML are derived from the same research state and must not introduce new substantive claims.

## SCOUT

Run the final validation and canonical Decision Brief delivery. Usually skip only
the extra PDF/HTML formats.

## STANDARD

Run the final validation and canonical Markdown delivery. Structured state and
Markdown are the default.

Generate standalone HTML as the primary human-facing report when local rendering is available. PDF is secondary; explain any unavailable export capability.

## FULL

When supported, produce:

1. Markdown Decision Brief + structured state;
2. polished PDF;
3. interactive HTML.

FULL run mode does not itself imply FULL_LEAD_USER_PROJECT. Surface the actual study execution level in outward-facing delivery.

The HTML may support progressive disclosure:

> conclusion → finding → LU episode → evidence → source

Useful filters include:

- trend;
- need;
- LU episode;
- evidence strength;
- source coverage;
- review status;
- contradictions;
- lineage.

## Cross-format checks

Verify mechanically where possible:

- IDs match;
- numerical values match;
- epistemic labels match;
- source coverage matches;
- UNKNOWN stays UNKNOWN;
- contradictions remain visible;
- derived outputs contain no substantive claim absent from canonical Markdown.
- internal identities and non-approved source URLs remain absent;
- PASS, PROVISIONAL, and FAIL shaping records remain visibly distinct;
- structured operational actions remain complete across formats.

Report which optional discovery, qualification and concept-evaluation techniques were actually used, observed effort and yield where recorded, and limits of network coverage, measurement administration, automated classification and testing. Surface these in the canonical brief's existing coverage, caveats, uncertainties and action fields; do not introduce new claims in derived views. Do not claim the hybrid method is empirically superior.

When pair-first discovery or reframing materially affected the decision, report the initial and revised formulations, evidence, approval status, viability limits and superseded decisions in existing brief sections. Preserve observed vs hypothesized pairings and distinguish conceptual inspiration from empirical validation.

## Simulation reporting check

Where a simulation affected the recommendation, confirm the Decision Brief and
derived views show the provisional simulation context and pending real test from
`decision_outcome.json`. Confirm separate run ref, assumptions and validation status. Keep
scenario outputs and model-assisted estimates distinct from observed claims, counts
and source drill-down. Retain the unresolved test where validation is unavailable.

## Capability honesty

If PDF generation, HTML generation, interactive validation, browser testing, or another delivery capability is unavailable:

- say so;
- deliver the strongest supported subset;
- never fabricate the artifact or verification result.

## Phase handoff

After writing and validating this phase, follow
`references/phase-handoff.md`. For a file-backed study, derive the next move with
`scripts/next_research_move.py`; do not advance from invocation history alone.

When present, render pivotal limits, working rivals and conditional mechanisms,
load-bearing transfer conditions, current counterfactuals and the next real test.
Simulation is a conditional status appendix. Never render raw returned model text
or restricted traces. Keep the decision and action first and use the host renderer
and state fingerprint for file-backed delivery.


For consequential transfer/propagation claims, follow [the integrated procedure](../references/transfer-propagation.md). Preserve dated forecast registrations and unresolved predictions outside the study, score against successor observations without refitting, and carry negative results into the cumulative program. Do not wait for propagation if the decision does not depend on it.

## Decision graphics

When rendering the existing interactive frontier, the decision graphics are derived from its privacy-screened projection. Interpret their units, limitations and links using [decision reporting and interview portfolios](../references/decision-reporting.md). Do not equate linked record counts with independent people, demand, severity or confidence. Omit unsupported graphics. Preserve canonical Markdown authority and cross-format checks; the full chart catalog remains an acceptance target.

If reviewed measured comparisons are present, validate their current evidence/decision basis, render the shared Markdown/HTML projection, and explain omitted or unknown measures. See [decision reporting](../references/decision-reporting.md). Treat counts, reported quantities and observed outcomes as distinct; do not equate a before/after comparison with causal proof.

For a persistent program, import the successor canonical study after recording actual permissioned fieldwork. Reconcile the exact prior shortlist and outcomes using the private program interview-feedback command, review the new dossier, and regenerate the program learning frontier. See [decision reporting](../references/decision-reporting.md). Do not treat an interview judgment as a canonical resolution.

For optional static HTML or PDF delivery, generate the revision-bound report using render_decision_report.py after canonical state validation. Check the actual printed pages, chart values, evidence links, missing data and privacy before delivery; see [decision reporting](../references/decision-reporting.md). Do not substitute the PDF for the authoritative Markdown brief.


For HTML delivery, prioritize the decision-first standalone report. Ensure the recorded recommendation, why, uncertainty and next action are clear without opening the evidence appendix. Review eligible qualitative and quantitative comparisons for consequential insight and explicit data limitations. Do not create measures, human approvals, or candidate identities to fill missing charts. Inspect evidence links and mobile layout; retain the full evidence audit in expandable sections. PDF is secondary archival delivery.

When fieldwork is indicated, prepare the private interview portfolio separately. For selected people, include professional profiles and public professional contact routes only when explicitly reviewed and sourced under the private reporting contract. Do not guess contact details or expose them in the main report. Unknown access or missing channels remain explicit; selection is not permission to contact.
