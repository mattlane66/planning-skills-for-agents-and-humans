# Lead User comparison harness

The harness compares evidence discovery under one shared corpus and explicit source budgets. One run contains four arms.

| Arm | Method |
|---|---|
| A | Conventional Lead User Research |
| B | Conventional Lead User Research with an unstructured AI brainstorming pass |
| C | Structured behavioral simulation to suggest search routes and counterexamples |
| D | Integrated adaptive research system with a persisted approach, frontier, evidence checks, and decisions about the next research move |

Every arm must use observed source evidence to qualify a Lead User episode. Generated narratives and simulations can suggest searches. Their output cannot support LU1 or LU2. The operator defines and records each arm's prompt, settings, access restrictions and time or reasoning budget before running it. The CLI measures source access and claim counts.

## Run a comparison

Run with Python 3.11 or later on a POSIX system.

Prepare `case.json` beside the frozen source snapshots. A source can be a public document or a curator-written card. Document permissions, selection, dates, source dependence, and any transformations or omissions in the corpus notes. Use UTC ISO timestamps. Compute SHA-256 over the exact UTF-8 file bytes and count whitespace-separated words. In a retrospective case, record the historical evidence cutoff in the decision question and selection rules. The `frozen_at` field records the experiment's corpus freeze, which may follow the historical cutoff.

```json
{
  "case_id": "example",
  "design": "PROSPECTIVE",
  "frozen_at": "2026-11-28T00:00:00Z",
  "decision_question": "Which operators used an advanced workaround worth its own-use cost?",
  "budgets": {
    "max_source_opens": 4,
    "max_words": 500,
    "max_nominations": 3,
    "max_refutations": 2
  },
  "records": [],
  "outcome_targets": [
    {"outcome_id": "O1", "description": "A separate deployment corroborates the behavior within 60 days of lock."}
  ]
}
```

Populate at least one record with `record_id`, `title`, relative `path`, `sha256`, and `words`. Use `RETROSPECTIVE` for historical comparisons. `outcome_targets` is optional. Any target description should define an observable outcome, source eligibility and time horizon before the arms run. Keep all eventual outcome records outside the arm workspace.

From the repository root:

```bash
python evals/lead-user-comparison/compare.py freeze --case /path/to/case.json --logs /path/to/access
python evals/lead-user-comparison/compare.py catalog --case /path/to/case.json
python evals/lead-user-comparison/compare.py open --case /path/to/case.json --logs /path/to/access --arm A --record R01
python evals/lead-user-comparison/compare.py lock --case /path/to/case.json --logs /path/to/access --submissions /path/to/submissions.json --out /path/to/new-lock-directory
```

The freeze command checks every snapshot and creates a receipt for the manifest. It is required before a prospective run. For a historical replay without a receipt, the reader binds access logs to the declared frozen manifest. Give each researcher only the catalog and budgeted source responses. Keep file access, live search, other arms' work, outcome files and lock internals outside the arm's view. A proxy can run the reader for isolated sessions. Each delivered open and reopen charges the full record word count and one open. Logs distinguish the two actions. The operator should preserve the original freeze receipt, logs and packet hash independently. A shared filesystem or an operator with edit access can bypass these controls.

The submissions file is one JSON array with one object per arm. Omit a claim list or leave it empty when there is no submission. Give explicit evidence for both LU criteria in every nomination. Refutations name a specific claim contradicted by the evidence. An arm may submit one prediction per declared outcome target.

```json
[
  {
    "arm_id": "A",
    "nominations": [
      {"claim": "An actor and a bounded documented episode.", "lu1": "Advancement relative to the contemporary baseline.", "lu2": "Unusually strong own-use benefit or investment.", "record_ids": ["R01"]}
    ],
    "refutations": [],
    "predictions": [{"claim": "A separate deployment will report the same workaround within 60 days.", "outcome_id": "O1"}]
  },
  {"arm_id": "B"},
  {"arm_id": "C"},
  {"arm_id": "D"}
]
```

Locking checks all source hashes, rejects citations to unopened records, binds nominations and predictions, and ends further access through that log directory. Send only `review.json` and the same frozen corpus to each reviewer. It uses shuffled W–Z groups and anonymous claim IDs. Keep `private-lock.json`, the arm-to-group mapping, and any random seed private until reviews are recorded. Ask participants to avoid naming their method in claims. The harness removes structured arm labels. Wording or prior exposure can still reveal the method.

## Record review and observed follow-up

Use at least two independently working reviewers per review type before reporting a unanimous count. Give them the same scope, qualification and rejection rubric. Reviewers must check both advancement and unusually strong own-use benefit, distinguish sources with shared origins, preserve counterexamples, and use `UNKNOWN` when the documents cannot adjudicate a claim. They may label a repeated nomination `DUPLICATE` and give the accepted nomination's claim ID as `duplicate_of`. A missing supporting fact does not establish a refutation.

Write one review object per reviewer in a JSON array. Each object has a unique `reviewer_id`, `reviewer_kind` (`HUMAN` or `MODEL`), the packet's `lock_sha256`, and a `judgments` array containing one `claim_id`, `verdict`, and reason per blinded claim. Verdicts are `ACCEPTED`, `REJECTED`, `DUPLICATE`, and `UNKNOWN`. Score keeps human and model adjudications separate. A verdict records the reviewer's assessment of the available documents.

```bash
python evals/lead-user-comparison/compare.py score --lock /path/to/lock/private-lock.json --packet /path/to/lock/review.json --reviews /path/to/reviews.json
python evals/lead-user-comparison/compare.py reveal --case /path/to/case.json --lock /path/to/lock/private-lock.json
```

An outcome target stays pending until its observation arrives. Add `--outcomes /path/to/outcomes.json` to reveal approved snapshots of actual observations. Supply an array with one object per observed target. Each object contains the frozen `outcome_id`, `evidence_basis: "OBSERVED"`, UTC `observed_at`, inspectable `citation`, and the local snapshot's `path`, `sha256`, and `words`. Prospective observations must follow the prediction lock. Use the time of the underlying observation or public evidence, and preserve source dates separately when those differ. Verify permission, observation timing, source credibility, and eligibility before recording a result. The schema and hashes check local integrity and timestamp ordering. The outcome packet pairs predictions and observations for separate adjudication after the lock. It makes no statistical inference about predictive accuracy or causality.

Report charged opens, words, unique records, nominated episodes, accepted episodes, refutations, disagreements, and coverage gaps. A single convenience corpus and one run per arm produce a descriptive comparison. Repeat across domains and independent runs with actual human adjudication to assess generalization. State differences in time, compute, source visibility and researcher expertise that the access budget does not capture.

```bash
python -m unittest discover -s tests -p 'test_lead_user_comparison.py'
```

## Social screening comparison

Run `python evals/lead-user-comparison/screening.py paired-screening.json` after
both screeners judged the same frozen, independently reviewed records. Use
`adjudication_basis` of `HUMAN`, `MODEL` or `SYNTHETIC_FIXTURE`. Each `cases`
row has `record_id`, `cohort`, predefined `rare`, and `eligible: YES | NO | UNKNOWN`.
The `systems` object has `JEV` and `CONVENTIONAL_LLM` lists with the same
`record_id` values and `decision: ESCALATE | DISCARD | ABSTAIN`. Capture
`latency_ms` and provider-confirmed `cost_usd` where measured.

Freeze cohort, rare strata, eligibility criteria and resource limits before
scoring. Use the same source text and visibility constraints. Have independent
humans adjudicate source-linked relevance with both positives and negatives.
Precision excludes unknown truth labels and reports them separately. An abstention
does not count as finding a relevant record. Discovery yield here is screened
relevant records per input record. Qualification requires original inspection.
The tool rejects mismatched cohorts, returns missing costs as unknown and keeps
the label basis explicit. Fixture tests establish arithmetic only.

## Prospective best-practice comparison contract

For the proposed independent scientific acceptance trial, see [protocol](../../docs/reviews/prospective-lead-user-scientific-acceptance-2026-12-03.md). Add a `trial_contract` to a PROSPECTIVE case with schema `lur-prospective-comparison-v1`, `protocol_sha256`, `allocation_sha256`, execution_basis (SYNTHETIC_FIXTURE or PROSPECTIVE_HUMAN_RESEARCH), and four arm objects containing arm_id, method (exact protocol label), runtime, model, revision, configuration_sha256. C and D need distinct executable commit SHAs, and B–D share runtime/model. Add budget ceilings max_operator_seconds, max_model_tokens, max_external_calls, max_cash_usd. Each allocated submission must include effort with operator_seconds, model_tokens, external_calls, cash_usd, elapsed_seconds, run_status (COMPLETED, ABSTAINED, FAILED), and receipt_sha256. Exceeding an effort cap is recorded, not silently discarded. Two HUMAN PRIMARY reviewers and an optional HUMAN TIE_BREAKER provide review_role and independence_receipt_sha256 in their review records. They review the same blinded claims; disagreement and unknown remain distinct, and missing primary reviews cannot produce accepted counts. The external custodian verifies the actual receipts and independence. The contract is not an authorization or registration. No empirical outcome is produced by a fixture.

For paired prospective analysis run `python evals/lead-user-comparison/prospective_analysis.py --manifest STUDY.json --receipts RECEIPTS.json`. The manifest freezes schema lur-prospective-analysis-v1, stage FEASIBILITY or CONFIRMATORY, execution_basis, protocol_sha256, allocation_sha256, custody_receipt_sha256 and tasks (case_id, case_sha256, stratum, cluster). Confirmatory analysis additionally freezes min_effect, false_margin, bootstrap_draws, seed, min_independent_clusters under analysis. Receipts contain lock, packet and reviews. The analysis is numerical only and never asserts scientific acceptance; a separately controlled custodian must verify registration and artifacts.

## Transfer and analogous-discovery secondary review

A prospective four-arm case may opt into a separate blinded secondary review by freezing
`transfer_review` with schema `lur-transfer-review-v1` and a `max_per_kind` object
containing integer ceilings (0–10) for TRANSFER_NEED, TRANSFER_PRINCIPLE,
ANALOG_DISCOVERY and ANALOG_REJECTION. At least one must be nonzero. Set task-specific
ceilings before enrollment, under the same resource limits for every arm. Each arm
must submit an explicit transfer_claims array (empty for abstention or no claims);
each entry has kind, claim and record_ids. Include only opened original sources.
State the distinct observed mechanism and relevant context, not generic similarity.
The normal lock atomically binds these claims with the primary submissions and writes
transfer-review.json separately from review.json. No arm identity or effort is included
in the secondary packet. Never send private-lock.json to reviewers.

Two independent human primary reviewers judge every criterion PASS, FAIL or UNKNOWN
with a reason and decisive original-source locator. In analog discovery, judge whether
the domain was unseeded relative to the frozen brief, structural correspondence,
novelty and applicability separately. For transfer, require actual independent recruitment,
comparable episodes and explicit boundary; principle transfer additionally requires target
behavior evidence. For a rejected analog, judge consequential disanalogy and break condition.
Reviewers should flag repeated mechanisms rather than reward paraphrased claims; counts
are descriptive, not a unique-discovery endpoint. A third reviewer can resolve disagreements
only by agreeing with one primary rating. Model ratings never resolve human disagreements.
Review objects use reviewer_id, reviewer_kind, review_role, independence_receipt_sha256,
lock_sha256, and judgments containing claim_id and a criteria object keyed by the rubric's
criterion names; each value has verdict, reason and locator.

~~~sh
python evals/lead-user-comparison/compare.py score-transfer --lock private-lock.json --packet transfer-review.json --reviews transfer-ratings.json
~~~

Results retain per-criterion disagreements, unknowns, abstentions, budget deviations and
failed runs; novelty and applicability are not conflated. All-criteria-pass is descriptive,
not a generalization or efficacy estimate. This extends the existing primary trial without
altering its endpoints or scientific gates. A custodian must independently verify case
eligibility, unseeded search, reviewer independence, timing and actual source evidence.
No enrollment or empirical validation is implied by the software.

## Prospective binary forecast comparison (secondary)

For a prospective four-arm trial, a frozen outcome target may include a
binary_event object with UTC window_start and window_end, baseline_probability
(0–1), baseline_definition, event_rule and negative_coverage_rule. Define an
observable event and sufficient coverage to establish non-occurrence
before locking predictions. Freeze the baseline from information available before
the window; the harness does not verify whether it is scientifically adequate.
All four arms must submit one probability per such target or explicit null
abstention (in the existing predictions array alongside claim and outcome_id).
A prediction lock must precede the observation window. Legacy textual targets
remain unchanged.

After the window ends, the custodian supplies actual observed source snapshots via
the existing outcomes contract. Generate a separate blinded outcome packet:

~~~sh
python evals/lead-user-comparison/compare.py forecast-packet --case case.json --lock private-lock.json --outcomes outcomes.json
~~~

Store the output privately. The packet omits forecasts, baseline probabilities,
arm identity and effort. Two independent human reviewers each provide reviewer_id,
reviewer_kind HUMAN, review_role PRIMARY, independence_receipt_sha256,
packet_sha256 and judgments covering each observed outcome with outcome_id,
verdict EVENT / NO_EVENT / UNKNOWN, reason and locator. An optional TIE_BREAKER
may resolve disagreements only by agreeing with one original judgment. Never
treat no report or incomplete monitoring as a NO_EVENT. A custodian must verify
reviewer independence, actual observation dates, sources and negative coverage.

~~~sh
python evals/lead-user-comparison/compare.py score-forecasts --case case.json --lock private-lock.json --outcomes outcomes.json --packet outcome-packet.json --reviews outcome-reviews.json
~~~

The secondary analysis retains missing outcomes, unknowns, disagreement,
abstentions, failed runs and budget deviations. It reports Brier loss and paired
gain against the frozen baseline on each arm's actually scored roster and
all-arm common-roster losses separately; selective coverage can bias comparisons.
It does not establish predictive validity or replace the primary trial analysis.
Local hashes and declared times are not independent timestamp custody.
