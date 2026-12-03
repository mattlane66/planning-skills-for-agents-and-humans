# Lead User Research operational acceptance

Use the [capability registry](research-capabilities.json) to see which controller methods are recommendations, which operations have local entry points, what inputs they require, and which source-specific reproductions remain open. The companion operations are pinned to Behavioral Simulation PR #4 at `87fbdaf63159466c5d39064ec1c8d3ad2657186f` and Scaled Interview PR #26 at `956f1d81eba47375c09d372153859ce9ff2f3f6f`.

## Run the public investigation

```bash
python lead-user-research/scripts/run_research.py --workspace study start \
  --situation "People and agents change the same software systems concurrently." \
  --decision "Where does coordination still fail?" --investigation FOCUSED
python lead-user-research/scripts/run_research.py --workspace study investigate --preview
python lead-user-research/scripts/run_research.py --workspace study investigate --allow-public-search
python lead-user-research/scripts/run_research.py --workspace study export
```

Use OPEN for need–solution discovery. The public investigation runs bounded GitHub and Hacker News discovery, ranks and groups leads with the existing screening logic, then retrieves supported original records and discussions. Its private plan and per-operation receipts live under `study/public-investigation/`. They preserve the exact bounded search, operation status, duration, provider results, and output digests. Resume an interrupted run with the same plan and limits using `--resume`. The controller exposes a candidate method order and deferrals. Approved local companion receipts include elapsed time and zero provider calls.

A successful lookup still requires an original-source judgment. The public command leaves canonical sources, episodes, evidence grades, approvals and decisions untouched. It stops at source review, unavailable originals, or another controller requirement. Use the phase workflows and `followup` to pursue remaining decision-critical questions. The ranking and staged receipts do not make this an unattended evidence-synthesis system.

Run the opt-in two-pass controller with `investigate --adaptive --preview`, followed by
the same plan and flags with `--allow-public-search`. The runner adapts the approved
route order after checking exact records. New plans reserve one inspection slot for
an eligible topical refutation lead within the existing budget. Interrupted runs
retain explicit provider-unavailable states. Version 1 receipts resume with their
original selection policy. An off-topic return, title-only link, or failed request
leaves the refutation requirement open.
Observation receipts contain topic and counterexample cues and source identifiers. The
canonical evidence files and human decision authority remain unchanged. See the
[completion ledger](research-completion-ledger.md) for what the independent checks cover.

## Source-specific operations

The Phase B local quantitative CLI can compare declared referral policies on a
closed historical roster. The Phase C CLI can screen pre-keyed items using
corrected item-to-total correlation. Both require agent dispatch. The pinned
companion route additionally offers quadratic PPI++ and SocSci210 reference
comparators. It binds the request to the exact local approval and evidence
basis. Smallville offers an explicit released-code retrieval convention
through its existing memory operation.

See the [completion ledger](research-completion-ledger.md) for recent integration and outstanding work.

## Acceptance boundaries

- The public runner and both pinned companion bridges were exercised. The checks on independently computed numerical fixtures cover specific methods and assumptions. They do not establish complete independent empirical validity.
- Original Bisbee Table 1 inputs and all ten sample-size targets are recorded in the Behavioral Simulation candidate. SocSci210 has participant-disjoint evaluation of two non-LLM baselines on the public data. The source model replay and further Bisbee regressions remain open. The Scaled Interview candidate executed an Appendix D LightGBM adaptation with a concept holdout and control data. Original Maier items and exact splits are still required for a replication.
- The multi-platform installation checks cover bundles and local MCP. Runtime study completion in Codex, Claude, Gemini, and ChatGPT requires distinct client runs and admissible evidence. Authenticated Grok X, direct X, Jev, Reddit and YouTube await credentials and authorized limits. A matched blinded Jev comparison still needs independent labels.
- Prospective source judgments, independent human blind acceptance and a separate release sign-off remain open. See the [mathematical implementation program](mathematical-implementation-program.md) for method-specific gaps.

## Review the retrieved originals

After `investigate`, use `python lead-user-research/scripts/run_research.py --workspace study review-public` to preview the current source basis. It lists exact returned records and binds the plan, original-stage receipts and canonical evidence fingerprint. Review the content independently, not only titles or routing cues. Prepare a local JSON request containing `basis_sha256`, a decision-critical `question`, a testable `hypothesis`, `reviewer_kind` (`MODEL` or `HUMAN`), and `rows`. Each row has an exact `source_ref`, `stance` (`SUPPORTS`, `CONTRADICTS`, `CONTEXT_ONLY`, `UNRELATED`, `UNAVAILABLE`), boolean `observed_episode` and contextual `reason`. Accessible records additionally require a reviewer-attested `content_sha256` (`sha256:` plus 64 lowercase hex characters) and source `locator`. Direct support/refutation requires an observed episode and a `decision_implication`. For unavailable records do not supply a content digest.

Record the review with `python lead-user-research/scripts/run_research.py --workspace study review-public --request review.json --review-id RV1`. The private receipt rejects stale basis and duplicate review IDs, preserves missing records and shared origins, and recommends reassessment, scope repair, recovery or a refutation search. Use the existing phase workflows and approved follow-up plans to carry out that recommendation. Neither reviewer type confers human approval, and no review automatically promotes a source into evidence. Reviewer content hashes are declarations rather than a verified external read. This is a manual adjudication interface, not autonomous semantic coding; validate effectiveness on independent held-out briefs before claiming improvements.
