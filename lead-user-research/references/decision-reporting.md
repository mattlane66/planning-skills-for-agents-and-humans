# Decision-centered reporting and interview portfolios

## Objective

Help a decision-maker understand what the research supports, what it does not, which action to take and which people could resolve the remaining uncertainty. Use one-shot and cumulative studies without changing research qualification, freeze, sufficiency or planning authority. This development program is inspired by [Finding What Is Worth Inventing](https://mattlane66.github.io/articles/finding-what-is-worth-inventing/).

## Acceptance program

| Gate | Observable success criterion |
|---|---|
| DV-01 | Every displayed number reproduces from the exact recorded study; labels specify unit, denominator where needed, overlap, unknowns and source boundaries. No invented ratings, missing-to-zero, independent-person or prevalence claims from record counts. |
| DV-02 | Select only charts relevant to the decision and data. Prefer simple bars, paired comparisons, dot plots or matrices over complex graphs. Each chart states question, evidence, bounded interpretation and decision implication; links resolve to the existing privacy-safe records. |
| DV-03 | Complete relevant chart families: needs and benefit/workarounds; comparable current/lead cohort contrast; unmet need vs measured solution adequacy; contradictory evidence; criterion × mechanism fit; uncertainty/action comparison; longitudinal measured observations and forecast separation. If input is absent or incomparable, explain omission. |
| DV-04 | Render in the canonical report and interactive decision view consistently; validate links, exact values, state freshness, redaction, accessible labels, mobile/desktop/print layout and empty/unknown cases. No new substantive claims in derived outputs. |
| IP-01 | Build candidate-question mappings from real, inspected sources, including target lead candidates, current-need, negative/contrasting and analogous cases; separate evidence of possible information from LU1/LU2 qualification. Preserve permission and access boundaries. |
| IP-02 | Compare portfolios at the same budget, accounting for complementary question coverage, repeated people, costs, gaps and alternate/refutation value. Use exact bounded optimization when suitable; do not invent probabilities. Report constraints and unresolved gaps. |
| IP-03 | Provide a private, revision-bound shortlist with evidence refs, candidate-specific neutral interview probes, rationale, role, cost, coverage and exclusions. No contact or evidence promotion. Replan after recorded interviews; use existing consent, interview and evidence procedures. |
| EV-01 | Arithmetic, privacy, stale-input, edge-case, integration, browser and independent task-based acceptance. Compare decision accuracy, comprehension time and interview information yield against existing brief and naive shortlist under a fixed budget. No claim of efficacy without independent evidence. |

## Development increments

1. Implement conservative decision graphics directly from the existing privacy-screened frontier (linked needs/findings and hypothesis evidence). Implement a private exact weighted-coverage portfolio over an explicitly reviewed candidate-question packet. Integrate prompts, package copies and regression tests. These are descriptive records and conditional recommendations, not validated prioritization or predicted gain.
2. Add reviewed structured measurements and comparable denominators for additional chart families; reuse transfer/propagation, fit, trace, and quantitative methods. Link charts to decision and action references; make portable, PDF and Markdown variants consistent. Keep unknown/withheld separate and do not sum dependent sources.
3. Integrate preparation of the candidate-question packet and the selection receipt into the controller and private cumulative program; derive neutral probes from unresolved questions and observed episodes with human review. Recompute only on successor state; reconcile actual interviews through normal evidence gates.
4. Test on independent real cases, including privacy/adversarial, sparse/conflicting evidence, cross-cohort mismatch, duplicate people, missing access and repeated revisions. Conduct a blinded decision comprehension and interview yield comparison. Preserve all existing FIN and release gates.

## First-slice operation

The existing HTML frontier displays decision evidence graphics when a decision is recorded and there are visible supporting/opposing references. The charts do not infer independent counts or prevalence. The canonical Decision Brief is still authoritative. All links target the existing record explorer; the charts are derived only from its outward projection.

The private interview CLI is:

    python lead-user-research/scripts/interview_portfolio.py STUDY REVIEWED_PACKET.json PRIVATE_OUTPUT.json

The packet has study_fingerprint (exact current study digest), reviewed=true, review_rationale, budget_minutes (positive integer), questions (question_ref, positive integer weight, rationale), and candidates (candidate_id, reviewed opaque person_key for same-person grouping, role, access, positive cost_minutes, questions). Each candidate question has question_ref, distinct real-human evidence_refs, rationale for why this person can help, and a neutral probe. Supported roles: LEAD_USER_CANDIDATE, CURRENT_NEED, COMPARISON, REFERRAL, ADVANCED_ANALOG. Access: POSSIBLE, UNKNOWN, UNAVAILABLE. Do not equate possible access with consent. Only unresolved decision-critical PARTIALLY_OBSERVABLE or NOT_OBSERVABLE questions are eligible. Question weights must be reviewed relative decision priorities; no implicit score is assigned. The exact search covers at most sixteen reviewed candidates and selects the maximum total weight of distinct covered questions, then lowest minutes, fewest people and stable ID order. Grouping is supplied by the reviewer, not inferred. Output is a new private file outside the study, not a canonical record, outreach list or authorization.

Before planning, validate canonical state and inspect original evidence. This slice checks references and declared evidence bases, not whether the semantic mappings are correct. It does not generate reviewed mappings automatically, measure probabilities or verify neutrality. After each actual interview, follow adaptive-fieldwork and update the study under its existing gates, then make a new revision-bound plan. Do not publish the private packet or result. The first-slice code and tests do not close the remaining acceptance gates.

## Second development increment

The canonical Markdown Decision Brief and interactive frontier derive the same record-count comparisons and criterion × mechanism matrix from the existing privacy-screened projection. Only a PASS need with PASS criteria and at least two mechanisms yields a matrix. An absent or conflicting fit link is UNKNOWN, not NOT MET. The cells are recorded research-local judgments, not verified product performance. The remaining measured chart families and PDF/browser/independent evaluation gates remain open.


## Third development increment: measured cohort and time comparisons

The existing validated transfer packet supplies coded cohort comparisons, registered observed rates over time, and retrospective paired Brier loss. The private diagnostics HTML renders these figures directly (no additional review for private local inspection), including exact numerators, denominators, evidence refs, explicit unknown and missing groups, discontinuous time series and separate forecast diagnostics.

Outward Decision Brief/HTML graphics use the same projection but require an explicit human reporting review of the exact transfer packet. Add optional decision_reporting to the packet with approved_by_human=true, rationale and basis_digest, computed by canonical_digest over the complete packet excluding decision_reporting. This is an output privacy approval, not a research gate or evidence promotion. Do not generate the approval on behalf of a human. Editing any cohort, registration or period invalidates approval. Each displayed datum's evidence must also survive the existing outward projection. The approval rationale and raw participant/episode/channel identifiers never appear in graphics. Without approval or valid visible evidence, omit the affected plots and explain the omission.

These comparison plots do not infer prevalence from outcome-defined cohorts, treat lead and mainstream rates as identical measures, or label retrospective error as prospective validity. Additional general-purpose measurement and decision-action chart selection, PDF rendering, independent comprehension testing and longitudinal program-level visual comparisons remain open.


## Fourth development increment: practical interview preparation and contrast portfolios

The controller can recommend preparing a private portfolio when a live study has fieldwork-eligible questions and a candidate roster. This advisory does not advance phases. The CLI validates canonical state before either operation:

    python lead-user-research/scripts/interview_portfolio.py STUDY PRIVATE_REVIEW_PACKET.json --prepare
    python lead-user-research/scripts/interview_portfolio.py STUDY REVIEWED_PACKET.json PRIVATE_SHORTLIST.html --html

Preparation uses exact existing candidate/source/episode pointers and shared evidence refs as seeds only. Every candidate remains unscored and access UNKNOWN. Review original evidence, add missing people and contrast cases, and complete weights, cost, grouping, role, access, mapping and neutral probes. Unlinked records stay visible. The shortlist can optionally expose the private candidate reference only when include_private_candidate_ref=true in the reviewed packet. It never reveals the grouping key and is not an outreach authorization.

To request both a lead-user and a current-need perspective on one question, provide role_weights, e.g. {"QUALIFIED_LEAD": 3, "CURRENT_NEED": 3}, with total question weight 6. A candidate covers only their declared role slot; one person cannot fill two slots by appearing twice. A role QUALIFIED_LEAD requires the candidate reference to point to an already-qualified LU episode. Otherwise use a provisional role. Accessible original evidence and consequential claim-audit eligibility are required. Full question coverage means all declared slots are covered; uncovered slots are reported separately. This is maximum conditional weighted coverage, not measured expected information gain; independent corroboration, probability of useful response and empirically optimal weights are still unvalidated.


## Fifth development increment: measured burden, responses and before/after outcomes

Optional decision-measurements.json supplies three decision-oriented chart families. Register a common measure, unit, denominator, sampling frame, method, measurement basis (OBSERVED_QUANTITY, REPORTED_QUANTITY, or REVIEWED_BEHAVIOR_CODE), direction (LOWER_BETTER, HIGHER_BETTER, or DESCRIPTIVE_ONLY), limitations and existing decision action references. Do not turn a qualitative judgment into a made-up score, mix incomparable measures, or infer that a larger measured burden means a larger market.

The packet has version=1, basis_digest from decision_measurement_basis(root), comparisons (one to twelve), and optional review. Each comparison has comparison_id, family (BURDEN, PAIRED_OUTCOME, WORKAROUND), measure, unit, denominator, sampling_frame, method, measurement_basis, direction, limit, action_refs, observations. Each observation has target_ref (existing N/F/H/O), opaque case_key, evidence_refs (distinct accessible human source evidence), and one of:
- BURDEN: nonnegative measured or reported value, or null.
- PAIRED_OUTCOME: nonnegative before and after, either nullable, and pair_context describing the comparable within-case conditions.
- WORKAROUND: response BUILT, COMBINED, MANUAL, ABANDONED, ACCEPTED, OTHER or UNKNOWN; unit=episodes, direction=DESCRIPTIVE_ONLY. Codes require a reviewed common coding rule.

A case cannot repeat within a target; atomic refs cannot repeat within a comparison. This guards obvious duplication, not independent participants or independent sources. Human review must verify values against original spans, comparability, coding, roster coverage, dependence, missingness, privacy and relevance to the recorded action. The renderer does not extract or validate the semantics of measurements. Numeric comparisons use medians of known values, and paired comparisons use only complete pairs and separately show median within-case change. Workaround counts partition the declared roster. Unknown is not zero. No sampling, causal or commercial demand claims.

Outward reporting requires explicit human approval of the exact packet: review.approved_by_human=true, review.rationale and review.packet_digest computed over the whole packet excluding review. The basis binds source/evidence and decision state; phase H bookkeeping does not stale it. Do not create the approval for a human. Evidence and targets must survive the existing privacy projection. Private case keys and pair context are never exported. Omit affected comparisons rather than silently dropping observations or modifying their denominators. Canonical Markdown and HTML share the same projection; the sidecar is included in the report fingerprint, not Evidence Freeze. The validator rejects malformed/stale sidecars. No new mandatory file or promotion authority is introduced.

When relevant measurement input is missing, collect or explicitly defer the measurement; do not manufacture chart data. The next increments must add adaptive chart proposal and action/uncertainty visual comparison, followed by cumulative/PDF/browser and empirical evaluation.


## Sixth development increment: action–uncertainty decision matrix

A recorded decision with structured A## test_design and visible unresolved decision-critical O## records automatically yields an action-by-question matrix and outcome-conditional test descriptions. The existing observability_refs are the only source of TARGETED cells. Missing links are NO RECORDED LINK, not no relevance. Explicitly accepted unknowns remain visible. Each row exposes the recorded crux, reason for acting, observation, refuter, cost, permission, feasibility and positive/negative/ambiguous decision consequences; no invented impact or confidence scores. Render this before other evidence comparisons. Omit if no relevant structured test design exists. Both canonical Markdown and HTML use the outward-safe projection; links in HTML open existing O/H records.

This is a decision structure rather than a numerical prioritization claim. A future measured impact/uncertainty chart would require independently defined measurements or elicited utilities and probabilities under the existing decision-information method. Do not turn narrative confidence or cost into synthetic axis scores.


## Seventh increment: decision-conditioned preparation

Run the private review dossier:

    python lead-user-research/scripts/research_intelligence.py STUDY PRIVATE_REVIEW.json

The controller recommends this operation only when an eligible live study has a decision-critical unresolved question. It does not change phase or authority. The dossier joins recorded O## questions to A## test-design links, H## rivals, atomic evidence, source locators and candidate-linked evidence. Explicit references precede lexical retrieval; the bounded retrieval limit and additional-hit count are visible. It proposes measurement families from terms in the decision-critical question and recorded test crux, not from a generic report template. It records whether a matching measured comparison already exists, distinguishes missing review from missing packet, and gives a draft with no inferred unit, value, denominator or roster. Absence of a proposal is not proof that no useful visualization exists; review the question semantically.

For candidates, only records already connected to that candidate can seed a question mapping. Review source context, actual author/actor attribution, suitability, counterexamples, access and consent. A draft interview sequence asks for a concrete episode, chronology, contrast and permitted evidence check; the researcher or agent must adapt the wording to the specific episode and person's role. Do not read analyst hypotheses or refuters to participants as facts. No automatic candidate qualification, information gain, priorities, budgets, access, identity grouping or reviewed flags. Do not turn proposed_mappings into the reviewed portfolio questions without actual review. The private output is revision-bound, outside the study, created without overwriting existing files.

Use the dossier to select a chart only if it makes a difference to the recorded decision: state the question, decision consequence, exact measure and unit, comparable denominator/roster, contrary evidence and omissions. If a comparison cannot discriminate a decision, defer it even if the data are available. Proposals are transparent deterministic retrieval cues, not a validated semantic model. An agent must inspect original spans and reject lexical false positives, identify overlooked synonyms and pursue unrepresented people. Additional semantic and independently adjudicated evaluation remain open.


## Eighth increment: source-specific semantic review and decision-conditioned selection

Use the private review compiler after preparing the dossier:

    python lead-user-research/scripts/decision_review.py STUDY PRIVATE_REVIEW_TEMPLATE.json
    python lead-user-research/scripts/decision_review.py STUDY PRIVATE_COMPILED.json --review PRIVATE_COMPLETED_REVIEW.json

The template binds the study fingerprint and exact recomputable dossier digest. An agent/researcher must inspect originals, not merely repeat lexical cues. Fill original_reviews with evidence_ref, source_ref, exact location, disposition (USABLE, CONTEXT_ONLY, REJECTED) and a bounded rationale. The compiler matches the recorded source and exact locator and rejects inaccessible/generated/ineligible evidence. It cannot prove a reviewer actually read a source or judged it correctly. Do not record a review of a source that was inaccessible.

Disposition every unresolved decision-critical O## as RENDER, COLLECT, NO_CHART or DEFER, with rationale and reviewed evidence refs (may be empty for a missing observation or no-chart). Select based on the decision, not the keyword suggestions: RENDER/COLLECT require a family and different positive and negative decision consequences. RENDER requires existing explicit A## test-design links and inspected usable evidence; provide comparisons as existing IDs from the valid measurement packet or newly coded comparison objects conforming to decision-measurements.json. A chart may compare several N/F/H/O targets. For each target other than the decision question itself, supply target_rationales mapping its existing ID to the reviewed reason it bears on this question. Any target that is itself an unresolved decision question must also be dispositioned RENDER. Shared identical comparisons are emitted only once; conflicting definitions are rejected. The compiler produces a new exact measurement draft containing only the selected comparisons; rejected/irrelevant existing charts do not transfer. It validates that draft using the ordinary measurement validator, without creating an approval. For cohort/propagation use the existing validated transfer diagnostic; COLLECT can propose those families. Collection requires measure, unit, denominator, sampling_frame, method, missing_observation, comparison_condition, stop_condition and permission, without fabricated observations. NO_CHART is a legitimate decision, not an incomplete report.

For candidate_reviews, use candidate_id, question_ref, disposition INTERVIEW/DEFER/REJECT, rationale and reviewed evidence refs. INTERVIEW requires usable evidence already attributable to the candidate in the study and a valid role. If an original reveals an unlinked candidate, repair the canonical roster/evidence under existing gates, then prepare a new review. Supply guide with episode_anchor (specific bounded situation, not a fabricated event), participant_role, observable_gap, attribution_rationale, probe, contrast_probe, artifact_probe, refuter and privacy_note. Draft the probes in participant-neutral language: ask what happened, what was different, what would independently check the account; keep the analyst's prediction and refuter private. Verify role, wording and confidentiality before use. A candidate may address several questions but has one reviewed role; no independent-person or contact claims. Explicitly reject irrelevant proposals and report unassessed pairs. Missing candidates require further discovery, not invented mappings.

The compiler never sets reviewed=true, creates human review digests, changes canonical study state, sets budget/weights, supplies grouping/access, or schedules outreach. It emits private draft packets in the existing formats. Inspect and review them separately; install only a valid, explicitly human-approved measurement packet, and pass a separately reviewed portfolio packet to the existing optimizer. Selected interview HTML carries the source-specific guide alongside the neutral primary probe, with analyst context clearly identified as private. No actual interview or interpretation authority is created by compilation.


## Ninth increment: interview feedback and cumulative synthesis

Use the existing private program and import consecutive canonical revisions with the explicit expected previous revision. Archive the exact prior workspace privately; do not alter the imported state to fit the feedback. Record actual interview observations through the existing consent, fieldwork, source/evidence, claim and freeze procedures, then import the successor. Neither feedback nor a shortlist writes canonical state.

    python lead-user-research/scripts/research_program.py PROGRAM interview-feedback STUDY_ID OLD_WORKSPACE CURRENT_WORKSPACE PRIVATE_PACKET.json --output PRIVATE_FEEDBACK.json
    python lead-user-research/scripts/research_program.py PROGRAM learning
    python lead-user-research/scripts/research_program.py PROGRAM frontier --output PRIVATE_FRONTIER.html

The feedback packet pins previous_revision and new_revision (consecutive imported revisions ending at current), the exact prior reviewed portfolio_packet, portfolio_digest (canonical_digest of the recomputed prior plan), reviewed=true and review_rationale. Record every selected candidate in outcomes, with candidate_id, status (COMPLETED, PARTIAL, DECLINED, NO_SHOW, NOT_ATTEMPTED), actual_minutes (including spent time on unsuccessful attempts), permission_confirmed where applicable, rationale and questions. Each question_ref from the selected plan must appear once with judgment NEW_EVIDENCE, CONTRADICTS, CONFIRMS, NO_NEW_EVIDENCE or UNRESOLVED, rationale and evidence_refs. A learning claim requires completed/partial permissioned fieldwork and genuinely new, accessible, eligible human observation records in the successor. A repeated digest, changed existing record, withdrawn/dependent record or reobserved copy cannot count. The compiler checks reference integrity and recorded review, not truth of the interview attribution or consent. Actual minutes subtract from the prior round allowance; no automatic additional budget or contact. A fresh decision-conditioned dossier uses the successor state; any subsequent interview plan must have a fresh human review. Old IDs are not stable personal identities across revisions. Actual fieldwork must remain permissioned and within the existing gates.

Program learning summarizes revision changes by study (new, reobserved, unchanged, changed, missing, invalidated), excluding synthetic studies, with explicit legacy gaps. It compares reviewed current cross-study hypotheses by study and stance, using the existing origin-dependence calculation; stale/withdrawn hypotheses are flagged for review rather than counted as current support. The private frontier shows these figures linked to revision/evidence records. No across-study pooling, no independent-person count or inference of effect size/market prevalence. This is structural synthesis; a longitudinal measured effect comparison still requires compatible registered measures and independent evidence. No unattended operation or external provider call.


## Tenth increment: static decision report and local PDF

The canonical Markdown Decision Brief remains authoritative. Generate a standalone static, printable report from the same current study:

    python lead-user-research/scripts/render_decision_report.py STUDY PRIVATE_REPORT.html
    python lead-user-research/scripts/render_decision_report.py STUDY PRIVATE_REPORT.pdf --format pdf

Both exports require state-only validation, a stable fingerprint and a new exclusive 0600 file outside canonical study state. HTML contains the canonical brief (including comparison tables), the same chart projection as the interactive frontier, and a static outward-safe record index with internal evidence links. It contains no JavaScript or external runtime dependencies. The chart section is additional to, not a replacement for, the canonical comparison tables. Print styles use A4, repeat table headers, wrap long text, and expand measurement details. Source links are explicit navigation, not fetched assets. The optional PDF export uses a locally installed Chrome/Chromium, a temporary profile, no remote service, and fails rather than silently substituting another output. Alternatively open the HTML and print to PDF with the browser. No browser installation or sandbox bypass is performed by the exporter. Review generated pages for pagination and clipping before delivery; PDF rendering and browser layout acceptance are tested separately from evidence integrity. This is a study report, not a private interview packet or a program-level PDF.


## HTML-first decision report (progressive disclosure)

The standalone HTML is the primary reading artifact. It presents the recorded decision, recommendation, rationale, uncertainty and next action first, then groups research synthesis around findings, opportunity, uncertainty and action. Each eligible comparison is rendered alongside its decision context. Record-count graphics are evidence-audit comparisons, not opportunity ranking. For qualitative studies, decisive episode cards separate recorded advancement and benefit; research frames compare current situation, breakdown and desired outcome without invented measurements. Missing reviewed measurement/cohort input is explicit. The full canonical comparison tables, discovery coverage, verification, drill-down and linked record index remain available through native HTML disclosures and fragment navigation; unknown brief sections are preserved in the appendix. HTML remains self-contained with no scripting or remote service. PDF export opens disclosures for full archival parity; it is secondary to HTML. Neither format changes evidence, qualification, acceptance or planning authority. Evaluate report comprehension on independent tasks before claiming effectiveness.


## Seven-section reading architecture

The HTML reading path is decision at a glance; trends and emerging needs; lead users and user innovations; opportunity synthesis; concepts and evaluation; uncertainty and next research; evidence, methodology and research coverage. Existing canonical Markdown remains intact. Trend, episode, need, principle and mechanism summaries reuse the outward projection and explicit references. Decisive episodes lead, other recorded cases remain accessible, and LU1 advancement and LU2 expected own-use benefit have separate evidence links. Cohort and propagation comparisons sit with trends; fit comparisons sit with concepts; action comparisons sit with next research. Existing record counts remain audit comparisons. Missing data does not prove that a method was not performed. Execution, coverage and review statuses remain distinct; a complete scoped SCOUT is not a complete lead-user innovation project. Future canonical brief sections remain in the appendix. No evidence, approvals, analytical methods or release gates change.


## Private professional profiles and contact routes

In the separately reviewed private interview packet, opt in with `include_private_candidate_profiles: true`. A candidate may then carry `professional_profile`: name, professional_context, attribution_rationale, checked_on (ISO date), profile_source_refs (nonempty distinct source IDs), and optional contact_routes (kind PROFESSIONAL_PROFILE, PUBLIC_CONTACT_PAGE or ORGANIZATION_CONTACT_PAGE; source_ref; rationale). All source references must resolve to accessible, outward-citation-allowed HTTP(S) source records; URLs come from those records, not free-text guessed addresses. Use direct public professional pages without credentials, query strings or fragments. Review attribution, professional context, channel suitability and access against originals. Do not infer a private email address, phone number or identity. The compiler checks structure and recorded provenance, not identity accuracy or consent; missing routes stay missing. Profile data appear only in the selected private output and never in the outward report. No outreach is performed. The existing selection objective and permission gates are unchanged. Section 06 surfaces safe discovery records and the private portfolio workflow, explicitly distinguishing discovery candidates from a reviewed shortlist.
