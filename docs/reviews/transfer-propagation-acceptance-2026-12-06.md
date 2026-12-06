# Transfer and propagation extension: acceptance audit

2026-12-06. Audited baseline: `58078eee5af01d8c51240246ded40182a9a3c768` in [PR #209](https://github.com/mattlane66/planning-skills-for-agents-and-humans/pull/209).
This audit extends the original scientific acceptance program; it does not close
FIN-01–09 or change their criteria. The user-supplied extension criteria are
reproduced below as testable obligations.

| Requirement | Software evidence at audited baseline | Remaining acceptance |
| --- | --- | --- |
| Distinguish shared needs from exceptional-user constraints using independent observations | Common coding, distinct cohort groups, episode/evidence checks, unmatched strata and contrast-specific follow-ups. | Separate real recruitment; comparable exposure; independently reviewed codes, negative cases and target behavior. No empirical generalization demonstrated. |
| Discover useful analogous domains without being supplied the answer | Functional open-probe compiler; bounded approved investigation; original-source review and saved structural mappings; separate novelty/applicability rubric. | Semantic abstraction and judgments remain agent/reviewer supplied. Unseen real task and unseeded discovery require independent adjudication. No discovery-rate evidence. |
| Reject superficial structurally incompatible analogies | Contradicted dimension routes provisional rejection; unit and receipt controls exercise mismatch and unknowns. | Independently scored true and false structural analogs on unseen cases; target applicability tests. |
| Measure incremental out-of-sample predictive value | Paired rolling-origin ridge models, registered history lags, persistence, climatology and optional seasonal comparator; synthetic signal/null controls, reliability and descriptive moving-block ranges; local sealed receipts and binary-outcome comparison. | Domain-specific baseline adequacy, independent custody and actual future outcomes; prospectively registered uncertainty and missingness analysis. No efficacy or calibration claim. |
| Retain negative results and withdraw contradicted conclusions | False positives/negatives, abstentions, rejected analogs, deterioration flags, immutable revision history and withdrawal suppression. | Demonstrate a consequential downstream decision reversal on actual independent observations through the canonical withdrawal process. |
| Independently adjudicated previously unseen problems | Four-arm frozen comparison with equal ceilings, blinded secondary transfer/forecast reviews, human adjudication and effort records. | Independent custodian, operators, reviewers, source permissions, statistician review, disjoint feasibility tasks, and confirmatory enrollment/results. None created by this audit. |

## Engineering audit

At the audited baseline, [repo health](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/47639117491)
collected 556 tests, 504 passed, 52 skipped and zero failed. Release install,
real-browser smoke, pinned companion and native RSKC integration, CodeQL
and privacy guard passed. Overall repo health and minimum-Node remain red
because the tracked standalone portal differs from the build. Final authenticated
checkout regeneration and exact-head checks are still required; do not weaken CI.
The 52 skipped cases have not been individually reconciled in this audit.

Source inspection identified two integrity gaps: numerical seals did not bind
the contents of the original referenced evidence/source records, and duplicate
episode identities could evade participant-level checks. The accompanying patch
introduces version-2 vintage provenance with explicit legacy limitations and
episode identity checks, plus adverse regression controls. Exact-head execution
of these corrections is required before accepting them.

## Existing FIN gates

The [completion ledger](research-completion-ledger.md) remains authoritative.
FIN-01 source-specific parity, FIN-02 full contextual completion, FIN-03 matched
allocation effectiveness, FIN-04 observed cumulative decision revision, FIN-05
live client/provider operations, FIN-06 empirical companion ablations, FIN-07
independent design/statistical review, FIN-08 enrollment and outcomes, FIN-09
independent operational/release approval remain open. The extension supplies
additional local software evidence, not substitutes for the missing evidence.

## Remaining work

1. Verify exact-head regression and reconcile skipped cases and operation coverage.
2. Demonstrate an end-to-end study on a permissioned, genuinely unseen task with
   reviewed original observations, rather than another synthetic fixture.
3. Specify real longitudinal data sources and permissions; the current collector
   processes approved local exports, not live unattended provider acquisition.
4. Obtain independent custody and adjudication under the existing prospective
   protocols; retain null, harmful and unsuccessful results.
5. Regenerate the portal once at the final authenticated checkout and rerun all
   release checks. Keep the PR draft until the applicable release scope and gates
   are explicitly approved.

This is a targeted source and CI audit, not an independent empirical or exhaustive
security audit. No Codex/Work session, merge, tag, publication or enrollment.
