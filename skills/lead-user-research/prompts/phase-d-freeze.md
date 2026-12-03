# Phase D — Evidence Freeze

Use for STANDARD and FULL studies.

Reopen:

- all source/evidence/LU/lineage/coverage state;
- `../PROTOCOL.md`.

Do not perform opportunity ideation.

## Sufficiency gate

Before freezing, write `sufficiency.json` and assess each dimension as NOT_ASSESSED | SUFFICIENT | INSUFFICIENT:

- trend support;
- pivotal LU qualification;
- contradiction search, including targeted hypothesis refutation and contrastive cases;
- lineage resolution;
- pyramid coverage, including whether pivotal needs rely on meaningfully independent discovery branches rather than one referral/platform clique;
- marginal value of another proportionate evidence batch.

For each dimension record its own rationale, supporting structured refs when
available, and exact next actions when insufficient. Do not rely on one overall
rationale to justify six separate judgments.

Do not substitute a source/user quota for this judgment. SUFFICIENT means the corpus is adequate for the intended decision and another proportionate batch is unlikely to change the decision enough to justify delaying synthesis.

If a consequential branch now requires direct contact, record the fieldwork referral rather than pretending more public search resolves it.

For marginal value, compare at least the plausible next evidence moves when consequential: what uncertainty each could resolve, its expected decision consequence, likely effort/access and whether the current decision would change. Record the chosen stopping or repair rationale in the existing marginal-value dimension. Unknown value stays unknown; avoid invented numerical expected values or fixed quotas.

For open opportunity research, assess whether the initial formulation materially excluded plausible solution-led, pair-led, positive-outcome or substitute-activity routes. Record the decision-relative limitation or bounded repair in existing coverage and sufficiency rationales. No mandatory new search quota.

## Audit

Check:

- source coverage honesty;
- evidence IDs and references;
- LU1/LU2 qualification;
- trend references;
- derivative versus independent evidence;
- unresolved UNKNOWNs;
- contradictions and outliers;
- coverage bias;
- important inaccessible/private populations;
- whether advanced analogs were meaningfully investigated;
- whether public-web need–solution mining, when relevant, preserved popularity/interest as discovery signals rather than qualification or demand evidence;
- whether an enabler/discontinuity scan was performed when innovation altitude or decision sensitivity warranted it;
- hypothesis ledgers and important contrastive cases;
- whether decision-critical observability questions are resolved by traces, explicitly accepted as unknown, or converted into targeted fieldwork referrals;
- whether every AI analysis run referenced by frozen evidence passed sampled validation.

Run deterministic validation when available.

Do not claim the model independently verified its own interpretation.

Record separately:

- human review status;
- deterministic validation status;
- interpretive status;
- model checklist completion if performed.

## Freeze decision

If and only if `sufficiency.status = SUFFICIENT` and the evidence corpus is structurally coherent enough for synthesis:

- set `sufficiency.repair_status = NOT_REQUIRED`;
- set `freeze.status = FROZEN`;
- record exact evidence, qualified-LU, and independent-lineage counts from current state;
- record unresolved gaps;
- refuse freeze while a decision-critical observability item remains OPEN;
- refuse freeze when evidence depends on an AI analysis run whose sampled validation has not PASSED.

For a file-backed study, perform the state mutation with:

```bash
python lead-user-research/scripts/freeze_evidence.py <workspace>
```

This records a content fingerprint across the decision-relative evidence state as
well as the counts. Validation is read-only and will reject same-count evidence
changes that do not match the recorded fingerprint.

If not:

- leave OPEN;
- set sufficiency to INSUFFICIENT on the relevant dimensions;
- set `sufficiency.repair_status = REQUIRED` before returning to Phase B or C;
- mark interpretive status PROVISIONAL;
- identify the exact highest-information evidence work or fieldwork referral needed.

When Phase D follows a completed repair, reassess all six dimensions rather than
copying the prior result. A still-insufficient result starts a new repair cycle by
setting `repair_status = REQUIRED`; a sufficient result clears it to `NOT_REQUIRED`.

## Post-freeze rule

Later evidence may be added, but every post-freeze search must record:

- why it was sought;
- what interpretation/question triggered it;
- what state changed as a result.

For file-backed studies, make that authorization explicit with
`scripts/record_post_freeze_evidence.py`, which records a `PF##` change and the
resulting evidence fingerprint. The fingerprint also covers `hypotheses.json`
and `change_log.json`. Use the same command for planned later writes to those
files, and state whether they were interpretation or whether source evidence
actually changed. Keep the original freeze and its fingerprint.

## Phase handoff

After writing and validating this phase, follow
`references/phase-handoff.md`. For a file-backed study, derive the next move with
`scripts/next_research_move.py`; do not advance from invocation history alone.

Use the existing sufficiency dimensions for pivotal audit gaps. Return to B for missing coverage and C for missing or misattributed evidence. A claim marked pivotal with unresolved audit checks blocks freeze. If the decision can proceed without it, mark the claim excluded, remove it from qualifying, gate and decisive support, and record the consequence. Preserve negative or unknown outcomes.

Simulation is not a sufficiency repair in itself. Only independently inspected human/nonhuman evidence appropriate to each gate can close a gap. Route suggested queries through B/C and reassess D; if no real evidence can be obtained, keep the affected dimension insufficient.

## Simulation-assisted research

If a scenario suggests a missing observable, assign the exact real search or fieldwork as a B/C repair and reassess in D. If the search yields no appropriate evidence, retain the open sufficiency gap and its rationale. Read [the local operating methods](../references/simulation-methods.md) and [optional worksheet](../references/simulation-discovery-worksheet.md). If no consequential unknown warrants simulation, skip it.

For OPEN discovery, check structured three-route assessment and pair provenance. DEFERRED is a limitation, not evidence that a route ran. If the omitted route could change the decision, keep the relevant sufficiency dimension INSUFFICIENT and repair in B/C.
