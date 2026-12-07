# Phase E — Interpret

At the start, reopen the persisted frozen evidence state.

Do not synthesize from conversational recollection.

For STANDARD/FULL, do not proceed if `freeze.status` is not FROZEN.

## 1. Need abstraction

For each major case distinguish:

> observed situation → emerging need → user mechanism → transferable principle

Do not copy the workaround into the need.

Trace first; isolate now. For traced episodes, decide only after Evidence Freeze which fit points represent consequential problems or emerging needs. When a finding or need materially derives from a trace, persist exact `trace_refs` such as `LU1:S1` or `LU1:FP1`.

## 2. Limited Christensen lens

Only now ask:

- circumstance;
- struggle;
- prior solution;
- desired progress;
- compensating behavior.

When an LU episode has a trace, run this interpretation against the traced sequence and its cited atomic evidence.

Keep separate:

- OBSERVED behavior;
- STATED purpose;
- INFERRED purpose;
- UNKNOWN elements.

Do not fill missing circumstance, chronology, struggle, prior solution, desired progress, motivation, or compensating purpose merely because they would make the story coherent.

Do not turn this into a separate JTBD study.

## 3. Findings

Create `F##` with:

- VERIFIED / INFERRED / SPECULATIVE / UNKNOWN;
- evidence refs;
- LU refs;
- trace refs when materially derived from a trace;
- contradictions.

## 4. Emerging needs

Create `N##` based on evidence, not mention count. Persist `trace_refs` when the need materially depends on one or more traced steps or fit points.

Cluster at LU-episode level when useful.

Valid outcomes include:

- one cluster;
- several;
- provisional groups;
- outliers;
- no useful clustering.

Do not force 3–5 themes.

## 5. Backcoding

When a need definition materially changes:

- revisit earlier episodes;
- revisit uncoded evidence;
- record the change.

## 6. Solution principles

Create implementation-flexible `SP##`.

## 7. Propagation and transferability

Classify propagation for each important need:

- strong propagation evidence;
- plausible propagation;
- Lead-user-specific.

Do not infer prevalence.

Separately create `transferability_assessment` for each important need:

- `status`: SUPPORTED | PLAUSIBLE | LEAD_USER_BOUND | UNKNOWN;
- rationale;
- evidence refs;
- `target_market_differences`: consequential differences in cost tolerance, expertise, maintenance burden, safety, regulation, infrastructure, workflow disruption, or other constraints.

Transferability asks whether the underlying need/principle plausibly survives outside the extreme user's special conditions. It is not a prevalence estimate. A Lead User workaround may be non-transferable while the underlying need remains transferable.

For cross-domain learning, distinguish a principle from its source mechanism: compare the conditions that make it work in the source domain with target-domain constraints, and retain incompatibilities. Record observed implementation, repeated use, abandonment and diffusion only when supported by traces, with lineage and temporal caveats; do not infer prevalence or causation from diffusion. Keep novelty and applicability distinct when considering implications.

Compare evidence-backed formulations at causal, purpose and substitute-activity levels; distinguish actual use from inferred purposes. For promising observed or hypothesized pairings, assess benefit relative to the current baseline, effort/cost, target constraints, externalities and evidentiary gaps. Keep technical/use viability distinct from market economics. Record old/new formulations, rationale and refs in change_log.json; seek human approval before material scope change. Do not convert a speculative pairing into a qualified need.

## 8. Contradictions and hypothesis disposition

Actively test the strongest interpretations against contrary evidence, formal contrastive cases, rival explanations, and coverage gaps.

After the frozen corpus has been interpreted, update each consequential H## to exactly one of:

UNTESTED | SURVIVED_CURRENT_TESTS | WEAKENED | REJECTED | UNTESTABLE

Record the update rationale and boundary conditions. Never use CONFIRMED.

## Write state

Update:

- `findings.json`;
- `needs.json`;
- principles.json;
- hypotheses.json;
- change_log.json.

The last two files participate in the evidence fingerprint. If either changes,
record the changes with `scripts/record_post_freeze_evidence.py` before validating.
For interpretation-only updates, describe the disposition and bookkeeping and
state that the source evidence is unchanged. Keep the original freeze.

After the entire frozen corpus has been interpreted, set
`manifest.interpretation_completion = COMPLETED`. This marker is required even when
the supported result is explicitly negative and `findings.json`, `needs.json`, and
`principles.json` are all empty. Do not use empty arrays alone to imply that Phase E
ran. Leave the marker `NOT_STARTED` until the full frozen corpus has actually been
considered.

Do not create concepts in this phase.

## Phase handoff

After writing and validating this phase, follow
`references/phase-handoff.md`. For a file-backed study, derive the next move with
`scripts/next_research_move.py`; do not advance from invocation history alone.

Compare the divergent observable predictions of the leading and rival hypotheses against the same evidence and counterexamples. Retain alternatives that survive the current tests. Cite the observation that would distinguish accounts that remain live.

Write general M as a condition and hypothesized behavior. Keep the observed situation/action, stated outcome, inferred need and principle distinct. Link evidence-backed supporting episodes, counterexamples, ambiguous or unassessed episodes, rival mechanisms and an observation that could distinguish them. Co-occurrence alone leaves a proposed explanation.

For transfer, contrast the source episode and target situation on cost, expertise, time, ongoing upkeep, infrastructure, risk, regulation or workflow where material. Mark load-bearing conditions and UNKNOWNs and name the next observation that could overturn the transfer. If any load-bearing gap is unresolved, close the concept gate and gather real evidence. A plausibility stress test after supported evidence may suggest a failure condition or empirical test only.

## Simulation-assisted research

Pair rival needs or propagation mechanisms with different observable implications. For conditional diffusion specify who can learn from whom, which constraints could change, how receipt and adoption differ, and where spread could stall. Retain scenario trajectories separately from findings. New empirical evidence follows the post-freeze change contract. Read [the local operating methods](../references/simulation-methods.md) and [optional worksheet](../references/simulation-discovery-worksheet.md). If no consequential unknown warrants simulation, skip it.

Compare candidate need–solution pairings against actual baselines and alternative formulations, including purpose-level and substitute-activity alternatives. Keep observed context-specific outcomes distinct from transfer hypotheses and the novelty of a proposed application. Use existing H/F/N/P records and evidence refs for consequential conclusions; no search row can promote a pairing. Preserve contradicted and unknown cases.


For consequential transfer/propagation claims, follow [the integrated procedure](../references/transfer-propagation.md). Compare need, principle and implementation separately; inspect stratified contrasts and record load-bearing mismatches and refuters in canonical needs. Analytical summaries do not confer evidence authority.

## Decision-oriented measurements (when useful)

For consequential needs with comparable measured burden, observed before/after outcomes or reviewed workaround coding, prepare the optional decision-measurements.json contract in [decision reporting](../references/decision-reporting.md). Retain explicit unknowns, source provenance and the actual roster. Bind to the completed recorded decision and its action references after Phase G; exact-packet outward reporting requires separate human review. Never invent quantitative scores or change evidence authority to make a figure.

Use the private decision-conditioned dossier to propose measurements only for unresolved consequential questions. Select a family by semantic relevance after inspecting original evidence; the lexical cues are leads only. Leave measures, units and denominators unknown until established. See [decision reporting](../references/decision-reporting.md).

Disposition every consequential unresolved question using the semantic review compiler: RENDER, COLLECT, NO_CHART or DEFER. Explicitly compare how different outcomes would change the decision. A new relevant comparison may be proposed even when the deterministic dossier missed it. Review original source spans, not inferred numeric values. See [decision reporting](../references/decision-reporting.md).
