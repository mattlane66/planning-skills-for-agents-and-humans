# Integrated transfer, analogous discovery and propagation (development)

This extension is decision-relative, not a new authority. Use it for consequential claims about generalization, cross-domain opportunity or future need incidence; otherwise record why a proportionate study does not need it. Preserve the canonical Evidence Freeze, LU1/LU2, transferability and planning gates. Model and synthetic records never become human evidence. The optional analytical packet is not frozen evidence; record actual observations and reviewed findings in the canonical study or a successor study, not in this packet alone.

## A–B: abstraction and search

1. Define a need, target population, exposure and actual baseline. Identify the functional relationship (condition, action, consequence) independent of implementation. Register rival explanations.
2. Generate near and far domains using function/constraint terms, professional taxonomies and referral questions ("who faces a more demanding version, including outside this industry?"). Record independent seeds, queries, failed searches and access limits in the normal search log.
3. Compare candidate domains against the same predeclared relationship, constraint intensity, incentives, access and target fit criteria. For each, record a structural analogy and a disanalogy, evidence, break condition, referral route and adaptation. Reject contradicted load-bearing relations; unknowns route investigation rather than numerical similarity ranking. Select a diverse subset for pyramiding using Fit Check when appropriate, with explicit effort and stop rules. Never fabricate experts or infer LU status from the domain.
4. Extract a principle separate from its implementation; test novelty and applicability separately with focal users.

Poetz & Prügl (2010), [Crossing Domain-Specific Boundaries](https://doi.org/10.1111/j.1540-5885.2010.00759.x), supports cross-domain referrals; over one third of interviewees making valid referrals referred into previously unknown analogous fields. Franke, Poetz & Schreier (2014), [Integrating Problem Solvers](https://doi.org/10.1287/mnsc.2013.1805), compared roofing, carpentry and inline skating; analogous origin improved novelty at the expense of immediate applicability. Neither establishes a universal domain-ranking procedure or actual product performance.

## C–E: independent target contrast

Recruit within a declared eligible sampling frame, separately from lead-user referral chains. Use lead episodes, ordinary current-need users, and eligible users without the need. Match or stratify by activity/exposure, context, constraints and opportunity to experience the need; retain unmatchable cases. Use the same Trace and coding guide, blind coding to group where possible, check coder disagreement and inspect counterexamples. Avoid recruiting solely by feature preference. Reconstruct actual outcomes, compensating behavior, effort and abandonment. Compare need, principle and implementation separately; record load-bearing contrasts and refuters in needs.json. Where target evidence is absent, do not upgrade plausible transfer to observed transfer. Compare actual target behavior against baseline and alternatives in F–G. Outcome-defined purposive groups cannot estimate prevalence; for prevalence use independent eligible sampling with denominators and uncertainty.

Urban & von Hippel (1988), [Lead User Analyses](https://doi.org/10.1287/mnsc.34.5.569), reports representative PC-CAD respondents preferring a lead-user-derived concept. This supports target testing, not universal generalization or adoption. Current users may lack future exposure; rejection today is not definitive disproof.

## H and successor studies: propagation

Define an observable mainstream event, eligible denominator, source/channel, time unit, fixed horizon and meaningful incidence threshold before looking at test outcomes. Use repeated eligible-user observations preferentially; normalize support by active users or relevant exposure. Search, requests and forum activity are auxiliary signals, not incidence; record collection changes, repeated origins, bots, news, seasonality, alternative mechanisms and abandoned needs. Do not combine incompatible denominators. No universal lag is assumed. Use domain-specific periods and multiple separately registered horizons; correct for multiple testing and avoid choosing the best retrospective lag as confirmation. Record immutable dated input vintages, publication delay, missingness, and data access rights. Obtain independent custody for true preregistration.

The CLI implements a deliberately modest retrospective comparison: at each origin use only contemporaneously available predictors and training outcomes already available at that origin. Both ridge linear-probability models use the same training rows and penalty; one has mainstream incidence only and the other adds lead incidence. Optionally register `history_lags` as a list of distinct positive integer period lags (at most 24). Both models then include identical lagged mainstream rates, available at their respective origins. Missing or late lagged inputs exclude that origin from both models; no imputation or retrospective lag selection is permitted. Register domain-relevant lags before evaluation. The expanding historical event frequency (climatology) uses the identical eligible training outcomes and is scored alongside persistence and the models. Clip predictions to [0,1]; score paired Brier loss, threshold errors, skipped and unresolved origins. Positive mean gain is descriptive only, not statistically significant, calibrated, causal, or an independently registered prospective result. The diagnostic also reports persistence and optional seasonal-naive Brier scores, with identical seasonal-comparison coverage. Test against domain-specific stronger baselines before acceptance. Maintain disjoint development/test sets, report coverage and block-dependent uncertainty, negative cases, and evaluate prospective predictions with sealed origins. Optional registered `evaluation_block_size` (integer at least the horizon) partitions origins into fixed calendar blocks anchored to first_origin. The report includes paired gain and scored, pending and skipped counts for each represented block, including incomplete blocks. These are descriptive stability checks, not confidence intervals, independence claims, or substitutes for held-out prospective evaluation. Do not rewrite prior registrations or forecasts. Later canonical evidence belongs in a successor revision; retain the earlier packet and receipt externally. No data means no score.

Hyndman & Athanasopoulos, [Forecasting: Principles and Practice](https://otexts.com/fpp3/tscv.html), supports rolling-origin testing. Choi & Varian (2012), Predicting the Present with Google Trends, motivates auxiliary signals; Lazer et al. (2014), The Parable of Google Flu, cautions about unstable platform proxies. These are forecasting adaptations, not demonstrated lead-user prediction effects.

## Packet and execution

Copy the synthetic fixture in the repository test to understand the shape. A private study may contain transfer-propagation.json with version=1, evidence_digest (study_fingerprint.evidence_fingerprint), registration, registration_digest (canonical_digest(registration)), cohorts, analogs, series. Keys are pseudonymous, and references point to canonical atomic evidence. Registration includes need_key, sampling_frame, recruitment_rule, population, need_definition, mainstream_measure, lead_measure, period_unit (WEEK/MONTH/QUARTER), coverage_rule, confounders, rejection_rule, horizon, first_origin, min_train (>=3), ridge (>0), threshold and min_brier_gain (>0). Periods are ordinal indices on one fixed calendar; gaps are not imputed. Each series row has period, evidence_refs, mainstream and lead objects (count, eligible, available, source_key, evidence_refs). Availability is a period index, not a claim of independently verified timestamp. No revised-vintage storage yet: supply immutable as-of observations only. Cohorts carry participant_key, episode_key, group, stratum, need_observed, exposure, constraint, outcome, evidence_refs, and qualified lu_ref or independent_recruitment=true. Register common comparison_dimensions and code each episode's dimensions as PRESENT, ABSENT or UNKNOWN. Inspect per-stratum counts rather than pooling unmatched cases. Cohort evidence must not be repeated between episodes; a lead cohort must reference its actual qualified episode. Forecast channels require disjoint canonical source IDs across the entire series, distinct evidence references and consistent channel identities. Source IDs are only a minimum local independence check, not a substitute for lineage review. Analogs carry domain_key, abstraction, relationship, break_condition, referral_route, disanalogy, adaptation, and five dimension objects with status and evidence_refs for resolved dimensions.

Run:

    python3 lead-user-research/scripts/transfer_propagation.py STUDY
    python3 lead-user-research/scripts/transfer_propagation.py STUDY --html PRIVATE_NEW_FILE.html
    python3 lead-user-research/scripts/validate_study.py STUDY
    python3 lead-user-research/scripts/transfer_propagation.py STUDY --seal ORIGIN --receipt PRIVATE_NEW_RECEIPT.json
    python3 lead-user-research/scripts/transfer_propagation.py SUCCESSOR --score PRIVATE_RECEIPT.json --expected RETAINED_DIGEST

Seal requires only inputs available through the unresolved origin and writes an exclusive new file outside the study; give its digest to an independent custodian before future outcomes. Score uses saved predictions, not refitted predictions, and refuses changed registration or historical input vintages. Local hashes do not establish dates or custody. Optional seasonal_period is a fixed integer lag at least as large as the forecast horizon. Keep receipt and outcomes in the research program's private revision records; do not publish them.

The decision brief and next-move controller expose only aggregate diagnostic summaries and repair routes. Packet validity does not establish evidence entailment, sampling independence, source availability, custody or external validity. The user must inspect the referenced originals and retain uncertainty. The packet contributes to the report fingerprint but not the Evidence Freeze. A stale packet must be repaired or archived, never silently rebound to changed evidence.

## Append reviewed observations from local exports

For an already registered series, retain an immutable prior workspace and create a successor through the canonical evidence workflow. After reviewing the original measurements, denominators, availability and lineage, export the following UTF-8 CSV header exactly (semicolon-separated evidence IDs within each evidence_refs cell):

~~~csv
period,evidence_refs,mainstream_count,mainstream_eligible,mainstream_available,mainstream_source_key,mainstream_evidence_refs,lead_count,lead_eligible,lead_available,lead_source_key,lead_evidence_refs
~~~

Each row is one new period containing both channels. The adapter does not derive counts from public attention proxies or guess missing values. Periods must increase, and every appended period must follow the prior series. Obtain the prior packet's canonical digest and the successor's evidence fingerprint using `study_fingerprint.py` functions, inspect the capture, then run:

~~~sh
python lead-user-research/scripts/propagation_ingest.py PRIOR SUCCESSOR reviewed.csv --expected-prior PRIOR_PACKET_DIGEST --expected-evidence SUCCESSOR_EVIDENCE_DIGEST --output PRIVATE_NEW_STAGE.json
~~~

The command verifies the prior packet, registration, source and evidence registries, current evidence fingerprint, and canonical diagnostic validation. It preserves all original rows, rejects changes to old sources/evidence and duplicate or retroactive periods, and emits a candidate packet plus a digest-bound receipt outside both studies. Keep the capture and receipt privately; review the proposed packet before explicitly installing its packet object as the successor's transfer-propagation.json. Revalidate, record any required post-freeze changes through canonical procedures, and re-import the successor into the program. No canonical files are written by the adapter. Corrections, late historical observations, withdrawals, or changed measurement definitions require separate review; do not silently rewrite earlier vintages. This automates ingestion of normalized reviewed local observations only, not provider collection, extraction from raw documents, unattended scheduling, source independence, or prospective timestamp custody.

## Acceptance extension (not yet empirically executed)

On previously unseen, permissioned domains, compare the integrated workflow with classical LU and the current repository under equal resources. Independently mask and adjudicate generalization errors, false transfer, useful analogs not seeded in the brief, applicability separately from novelty, and missed/false mainstream predictions. Freeze population definitions, outcomes, horizons, baselines, uncertainty, cost and decision thresholds before enrollment. Include negative and abandoned cases, platform drift, inaccessible sources and niche needs. Retain raw scores, nulls, withdrawals and adverse outcomes. The existing FIN gates remain open unless their own criteria are met. Software tests and the retrospective diagnostic are not a substitute for this trial.

## Adaptive follow-up proposals

The private controller status now includes transfer_actions, a deterministic list bound to the entire reviewed analytical packet and the canonical phase gate. It distinguishes each unmatched stratum, missing group, unknown code, observed cross-cohort contrast, unresolved analog dimension, rejected analog portfolio, pending forecast and forecast coverage problem. Supported analogs route to target-cohort behavior tests; null and failed forecasts route to refutation and separately registered successor observations, never to silent retrospective tuning. Observed code contrasts are investigation signals, not generalization estimates.

Each action has a discriminating observation, a refuter, a route, and relevant atomic references where available. The subject may contain private study labels: do not export it to a public provider. The action ID changes with the analytical packet, and the approval_digest binds the complete normalized study revision and current canonical phase disposition. Inspect one proposal via:

~~~sh
python lead-user-research/scripts/run_research.py --workspace STUDY status
python lead-user-research/scripts/run_research.py --workspace STUDY transfer-followup --action ACTION_ID --expected APPROVAL_DIGEST
~~~

Selection is a read-only preview, not authorization. It rejects stale actions and actions incompatible with the canonical gate. Frozen and completed studies require a successor or existing explicitly authorized post-freeze workflow; blocked briefs and human-review gates take precedence. A public search still requires an explicitly reviewed minimized query plan and the existing investigation approvals and budgets. Fieldwork requires permission; longitudinal results require actual observations and independent custody. Record reviewed observations through the canonical workflow and regenerate the analytical packet (or stage a successor), then ask the controller again. No automatic search, source acquisition, scheduling, evidence modification or advancement of phase authority is performed by this command.

For a current REVIEWED_SEARCH_PLAN proposal, the existing public investigation runner can execute a separately authored, minimized query plan with both action and plan binding. Preview with `investigate --plan PLAN.json --transfer-action ACTION_ID --transfer-expected APPROVAL_DIGEST --preview` and the intended providers and budgets. Execute the identical options with `--allow-public-search --approve-plan-digest PLAN_DIGEST` instead of --preview. Local public snapshots remain supported. Unresolved analog mapping requires an explicit REFUTATION query. The public runner records the selected action and normalized study revision by digest, rejects stale or non-search proposals, and keeps the existing continuation, resource caps and source-review gates. No private subject text is automatically converted into public queries. Its outputs remain discovery signals; reviewing and recording new observations still require canonical evidence procedures.

## Open functional analog search and contextual review

Compile a search plan from a **reviewed, minimized public** abstraction with four strings: condition, action, consequence and extreme_constraint. Keep implementation names, target market names and candidate analog domains out of this input when testing open discovery. The agent must derive the abstraction from the actual research question; it is not inferred or validated by the compiler. Example invocation:

~~~sh
python lead-user-research/scripts/run_research.py --workspace STUDY analog-plan --abstraction PUBLIC_TERMS.json > PRIVATE_NEW_PLAN.json
~~~

This emits the existing discovery plan format with distinct open ADVANCED_ANALOG, ATTRIBUTE_SPECIFIC and REFUTATION routes. Review the exact queries, choose appropriate authorized providers and execute through the existing transfer-bound investigation preview and approval. No search is made by compilation. Providers may return unrelated records, and a domain omitted from the query is not necessarily unknown to the researcher.

After reviewing the returned originals through review-public, the agent or reviewer may propose structural mappings without prior domain seeds. Create a request containing review_digest (canonical_digest of the verified review receipt) and domains. Each row has domain, relationship, extremity, break_condition and dimensions with exactly the five registered structural dimension names. Each dimension has status (SUPPORTED, CONTRADICTED, UNKNOWN), reason and source_refs. Resolved dimensions require actual observed original episodes, not topical or synthetic examples. Unknown dimensions may cite context but each candidate must have at least one reviewed original; duplicate domain names and unavailable or unrelated originals are rejected. The existing original-source review must be complete. Run:

~~~sh
python lead-user-research/scripts/run_research.py --workspace STUDY analog-review --review-id RV1 --request PRIVATE_MAPPING.json
~~~

Keep its output private as provisional reviewer-attested analysis. Contradicted mappings are provisionally rejected; unresolved ones need further investigation; a fully supported mapping still requires independent target behavior tests. All candidates rejected or no candidates routes new open functional search. The output never writes canonical records, supplies LU evidence or asserts novelty/transfer. Review the actual original and its locator before promoting any observation through canonical Phase C. Use the existing public review continuation for new searches, with its prior-review and budget requirements. This is an agent-guided semantic operation with deterministic route compilation and validation, not autonomous model inference or empirical proof of open-domain discovery.

## Calibration, coverage and temporal deterioration

Each rolling-origin report contains reliability tables for mainstream-only,
lead-augmented and climatology forecasts: fixed probability bins, observed
frequency, mean prediction, sample counts, signed prediction error and
count-weighted absolute bin error. Empty bins retain null statistics; a low
bin error is not proof of calibration. A separate calendar-coverage count
distinguishes skipped origins, completely missing origin periods, missing
historical outcomes and targets beyond the last observed period. Never count
missing outcomes as negative outcomes.

Optionally freeze the following diagnostic policy in the registration before
evaluation (example values are illustrative, not universal acceptance criteria):

~~~json
{"diagnostics":{"calibration_bins":5,"drift_window":12,"brier_deterioration":0.05,"gain_deterioration":0.05,"bootstrap_block":4,"bootstrap_draws":2000,"seed":317}}
~~~

The window diagnostic compares two complete adjacent calendar windows ending
at the latest scored origin. It reports baseline-relative gain deterioration,
augmented Brier deterioration and change in observed event frequency. Missing
periods prevent the comparison. The registered thresholds trigger investigation,
not statistical significance or automatic retuning. The block length and window
must be at least the forecast horizon; choose them based on domain dependence.
The seeded paired moving-block bootstrap resamples adjacent loss differences
with replacement and reports a descriptive 2.5–97.5 percentile sensitivity
range, only with a contiguous scored run of at least eight block lengths,
nondegenerate gain and bounded computational effort. It conditions on realized
rolling-origin forecasts and does not refit models, establish stationarity,
account for model-selection uncertainty or prove confidence-interval coverage.
No interval is emitted for missing coverage, constant/degenerate gains or
excessive resampling cost. Actual inferential uncertainty requires a defensible
registered dependence model and independent prospective data; report the
selection, missingness, clustering and stability assumptions. The controller
routes observed deterioration to investigation and retains existing registrations.
Neither the dashboard nor this diagnostic changes forecast predictions,
receipt scoring, canonical evidence, or scientific acceptance.

## Approved batch collection of reviewed longitudinal exports

For source systems that already produce reviewed normalized exports, place completed
CSV files in a private local directory (POSIX mode 0700). Freeze a manifest:

~~~json
{"schema":"lur-reviewed-export-batch-v1","prior_packet_digest":"sha256:...","successor_evidence_digest":"sha256:...","captures":[{"filename":"period-9.csv","sha256":"64 lowercase hexadecimal characters"}]}
~~~

The manifest lists only reviewed exports in increasing calendar order and binds the
prior packet and successor evidence. Retain its canonical digest independently.
Run:

~~~sh
python lead-user-research/scripts/propagation_batch.py PRIOR SUCCESSOR --inbox PRIVATE_EXPORTS --manifest MANIFEST.json --expected MANIFEST_DIGEST --output PRIVATE_NEW_STAGE.json
~~~

The command reads exactly listed regular files, checks file hashes and resource
limits, rejects duplicate or overlapping periods, and stages one candidate with
individual capture receipts. Unlisted files are not read. Both workspaces remain
unchanged. Supply the successor's canonical reviewed source/evidence registries
before staging; the batch does not manufacture evidence or reinterpret counts.
This supports repeatable acquisition of authorized local source exports, not a
live external connector, unattended schedule, external timestamp custody or
automatic promotion of the candidate.

To retain the semantic mapping with its actual investigation, pass `--mapping-id AM1`
alongside the reviewed request. The private research round stores a unique receipt
binding the original review, query-plan digest, route types, transfer action kind,
request and derived result. Reopen with the same `--round`, `--review-id` and
`--mapping-id` but no request; replay revalidates the source review and result.
Existing mapping IDs cannot be overwritten. A stale evidence basis or inconsistent
receipt prevents replay. Retain old study revisions to inspect historical receipts.
A receipt is local analytical provenance, not independent custody, proof of unseeded
discovery, or authority to modify the study. Semantic interpretation is still
supplied by the research agent or reviewer; no external model is automatically called.

## Forecast-vintage provenance and episode identity (audit correction)

New seals use receipt version 2. In addition to the exact numerical input series,
they bind the content of every original evidence record and its referenced source
records (when a source registry exists). Adding unrelated records to a successor
does not invalidate the vintage; changing, deleting or duplicating a referenced
record does. A missing source registry is explicitly labeled BOUND_EVIDENCE_ONLY,
not full provenance. Earlier version 1 receipts remain locally scoreable as
LEGACY_SERIES_ONLY and must not be represented as evidence-content-bound.
Neither establishes independent custody. The score still uses the saved forecast,
not a refitted prediction. Cohort comparisons now reject repeated episode keys
and repeated qualified lead episode IDs even when different participant keys or
evidence references are supplied. These are local duplication checks, not proof
of independent recruitment or source lineage.

## Observation-anchored open discovery (development correction)

When a reviewed four-field functional abstraction produces ambiguous searches,
the agent may add an optional evidence_anchors object with four minimized public
phrases: activity, failure, exposure and counterexample. Use observable language
rather than presumed solutions or known analog domains. The compiler replaces
two vague routes with an observed-study probe and a counterexample observation
probe; the broad mechanism and attribute-specific routes stay unchanged. The
four-route ceiling, search review, authorization and provider limits remain
unchanged. A concrete term is not proof of semantic correctness or independent
domain discovery. Compare retrieval yield under equal achieved opens and
review actual original records, retaining unrelated, unavailable and negative
results. Do not treat an observational or laboratory result as a qualified
lead-user episode or a target-market effect.
