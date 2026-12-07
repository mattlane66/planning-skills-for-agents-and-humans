# Phase G — Decide

At the start, reopen the authoritative structured study state.

Return to the exact decision recorded in `decision.json`.

## Structured decision state first

Write `decision_outcome.json` before narrative output.

The first human-facing layer must contain:

### Decision

The exact decision being informed.

### Recommendation

The decision status plus a concise recommendation.

### Why

The few reasons that actually drive the recommendation.

### Decisive evidence

Finding/LU refs that carry the decision.

### Critical uncertainty

The few uncertainties that could reverse the decision.

### Action now

Concrete next action(s) implied by the current evidence.

Write each as a structured A## action with:

- accountable owner or role;
- action and deliverable;
- timebox;
- evidence to collect;
- success condition;
- stop condition;
- decision at end.

Do not invent a person's name. "Do more research" is not operationally complete.

### What would change this decision

Observable evidence or conditions that should cause reconsideration.

Then include the supporting sections below.

### What the evidence supports

Only conclusions strong enough to affect the decision.

### What the evidence does not support

Especially:

- prevalence;
- market size;
- willingness to pay;
- feasibility;
- causal product impact;

unless independently studied.

### Strongest evidence

Reference findings/LU episodes, not only narrative themes.

### What could make us wrong

Prominent contradictions and alternate explanations.

### Hypothesis challenge

Summarize the disposition of consequential H## records, including what survived, weakened, was rejected, or remained untestable. Never describe a hypothesis as confirmed.

### Observability / fieldwork gate

For decision-critical O## records, state what traces resolved, what remains unobservable, what unknowns were explicitly accepted, and any narrowly targeted fieldwork referral.

### AI analysis validation

When AR## records materially support the decision, report model/workflow provenance and sampled-validation status without presenting same-model review as independent verification.

### Discovery coverage

Always include for STANDARD/FULL:

- likely overrepresented populations;
- likely underrepresented populations;
- inaccessible/private areas;
- whether pivotal discovery branches were meaningfully independent or concentrated in one network/platform lineage;
- which popularity/interest/fame metrics were discovery signals only;
- corrective interviews/fieldwork/referrals.

Make clear that public-search coverage is not population coverage.

### Enabler / discontinuity context

When an enabler/discontinuity scan materially affected the decision, summarize the capability change → newly feasible behavior → solution-space implication chain and label it as contextual rather than Lead User evidence.

### Rejection-layer integrity

If a mechanism or implementation part was rejected, state the rejection layer and rationale. Do not imply that a mechanism-level objection invalidates an evidenced need, principle, or requirement.

### Consequential unknowns

The few uncertainties that could reverse the decision.

### Recommended next evidence

Prefer the highest-information next step rather than automatically recommending more research.

When file tools are available, run:

```bash
python lead-user-research/scripts/render_decision_brief.py <workspace>
```

The rendered Decision Brief is derived from structured state and must not introduce new substantive claims.

The brief must link decisive F## / LU## refs to privacy-safe E### / SRC## drill-down.
Never fall back to internal `user_entity`, reproduce raw excerpts by default, or expose
a source URL unless `outward_citation_allowed` is true and the URL is safe HTTP(S).
Distinguish PASS research-local fitness conditions from PROVISIONAL or FAIL criteria,
show the research concept-evaluation `x → f() → y` frame, and report each mechanism's
actual CANDIDATE/SELECTED/REJECTED state plus human research-selection provenance.
Never relabel a candidate as selected in prose.

When Phase F ran, explicitly state that its `ACCEPTED`, research `R##`, and `SELECTED`
states are research-local under `PACKAGE_BOUNDARY.md`. A research-local mechanism selection is
not a selected project shape and not a selected planning shape. They are evidence and Working
planning inputs after an accepted handoff; they are not accepted product requirements,
a selected project shape, selected-design intent, active scope, or build authorization.

#For an empirical TEST, specify the explanation and rival, intervention/comparator, observable prediction, measurement and success/stop thresholds in the structured action fields; distinguish hypothesized from measured effects and predefine what result changes the decision. When relevant, recommend independent typical-user tests under realistic or explicitly justified future conditions: actual use, repeat use, switching or payment rather than hypothetical ratings alone. Do not impose commercial tests on a noncommercial decision. Hand off market size, economic demand and unit economics to underwriting. Preserve the existing authority boundary.

Test the need formulation as well as mechanism when uncertainty warrants: compare the proposed pairing against the existing practice and a credible alternative formulation or substitute, predefine observations that could overturn either, and record revision triggers in action_now and change conditions. Do not infer demand from hypothetical benefit.

## Decision status

For SCOUT:

- STOP;
- INVESTIGATE;
- ESCALATE.

For STANDARD/FULL:

- ACT;
- TEST;
- HOLD;
- REJECT.

The status applies to the specific decision, not to whether a need is metaphysically "real."

### Priority human review

Flag the 5–10 most consequential fragile interpretations when the study is large enough to warrant it.

## Identity rule

In outward-facing briefs, default to aggregation/anonymization of individuals.

Name public individuals only when identity materially matters and there is a legitimate reason to surface it.

Do not imply endorsement or consent.

## Study execution label

Display `study_execution_level` separately from run mode. Do not imply that FULL mode is a full Lead User fieldwork project.

## Verification labels

Display separately:

- human review;
- deterministic validation;
- interpretive status.

Do not compress them into a single trust badge.

Set `manifest.study_status` to DECIDED in Phase G before rendering the Decision Brief.
Use COMPLETE only after Phase H has regenerated the brief and completed its cross-format
and model checks.

## Phase handoff

After writing and validating this phase, follow
`references/phase-handoff.md`. For a file-backed study, derive the next move with
`scripts/next_research_move.py`; do not advance from invocation history alone.

Trace every decisive inference to its supporting evidence. Exclude claims whose pivotal attribution, entailment or independent support remains unresolved. A well-supported negative or a bounded HOLD is a deliverable.

An evidence-first counterfactual can be delivered offline. After E, the question can be a transfer or test-priority assumption without Phase F. After F it can compare candidates over the same evidence and approved basis. Do not rank by synthetic response or treat a comparison as a causal effect.

If a reviewed comparison leaves material behavioral uncertainty, see [simulation handoff](../references/simulation-handoff.md). Route a minimized approved packet to the separate method, or record NOT_RUN/UNAVAILABLE. Return plausible objections to the empirical test plan with their provenance. Generated material stays outside evidence, transfer support, Fit Check, and selection.

Choose the cheapest feasible observation that separates a live rival and could
change the pending decision. Compare the decision impact and discriminatory
value of an artifact, log, direct observation or consented interview relative to
effort. Record the crux, observation, refuter, time/cost, feasibility, permission,
and what each positive, negative and ambiguous result changes. Keep the existing
A## owner, deliverable and stop condition. An ambiguous or no-effect outcome
may end the effort or redirect it. If permission or cost is unknown, say UNKNOWN.

Timebox critique → retrieve → revise. For each round keep the objection, needed
evidence, actual action, observation or UNKNOWN, revision and decision effect.
Stop at diminishing decision value, the timebox or an existing scope boundary.

## Simulation-assisted research

Identify any material scenario, prediction or model-assisted statistical estimate by separate run ref, assumptions, scope and validation status. Report observed human counts, real covariate units and model draws distinctly. Use independently inspected evidence for decisive claims and route exploratory outputs to real tests. Read [the local operating methods](../references/simulation-methods.md) and [optional worksheet](../references/simulation-discovery-worksheet.md). If no consequential unknown warrants simulation, skip it.

In file-backed mode, place an outward-safe item headed “Simulation context
(provisional)” in `decision_outcome.json.critical_uncertainties`, with the
companion run ref, result type, scope, remaining assumptions and validation status.
Use `recommended_next_evidence` for the pending human test. The Decision Brief
renderer reads both fields. Keep the separate run and any private details in the
worksheet. Do not add companion IDs to decisive evidence refs or edit generated
Markdown to compensate for missing state.

For candidate need–solution pairs, compare both need formulation and mechanism against the current arrangement and meaningful alternatives; test net benefit, costs, operating conditions and externalities. Record the real observation that could overturn the pairing. Do not treat simulated responses or popularity as adoption or commercial viability.

## Make next actions visually comparable

When the decision depends on resolving uncertainties, use the existing A## test_design.observability_refs and hypothesis_refs to explicitly link each proposed action to the question it could resolve, the discriminating observation and refuter, and different decisions for positive, negative or ambiguous results. The decision report derives an action–uncertainty matrix from these links. Do not fabricate links or numeric importance/confidence scores to populate the figure. See [decision reporting](../references/decision-reporting.md).

For a proposed decision comparison, check whether a positive, negative or ambiguous observation would change an action. Use the dossier to identify missing data or defer a non-discriminating figure rather than filling a dashboard. See [decision reporting](../references/decision-reporting.md).

Use the semantic review compiler to select only decision-discriminating measured comparisons. It emits a draft with selected comparisons only; separate exact-packet human reporting approval remains required. No-chart and deferred decisions remain in the private review. See [decision reporting](../references/decision-reporting.md).
