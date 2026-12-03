# Cross-repository mathematical implementation program

Base: planning PR #194; Behavioral Simulation PR #3; Scaled Interview PR #25 (which must be reconciled with #24 before release). Keep draft branches and inspect current heads before integration. Read the actual papers and all relevant supplements; classify every method as EXACT, ADAPTED, CONCEPTUAL, EXTERNAL, BLOCKED or OUT_OF_SCOPE with equation/section, code symbol, fixtures, and independent empirical check. No fixture or successful connector call equals empirical validation.

| Slice | Source/method | Owner | Acceptance work |
|---|---|---|---|
| L1 | Ward 1963; Kratzer network; semantic mining and search yield | Lead User | First numerical kernels and tests in this PR. Independent reference comparisons, coding sensitivity, graph boundary/robustness and real route logs outstanding. |
| L2 | von Hippel/Franke/Prügl and Stockstrom pyramiding vs screening | Lead User | Reproduce search model, network observability assumptions and study estimands; log costs, yield and uncertainty; compare adaptive policy with screening/random/referral baselines on matched budgets. No invented posterior or utility. |
| L3 | von Hippel/Kaulartz; Fang; Luo; 2026 need mining | Lead User | Source-specific semantic extraction and classifier/clustering, held-out human coding, rare-case recall, provenance, independent branches, leakage and calibration. Block inaccessible methods. |
| L4 | Paulus hierarchical scale | Lead User | Obtain authorized item wording, keys and scoring model; validate missingness, full/short forms, reliability and factor structure on real respondents; no scores from traces. |
| L5 | Franke/Poetz/Schreier; Camuffo; Bao; Asai; Co-Scientist; 2026 analog and experiment papers | Lead User | Implement matched comparisons, independent adjudication, claim-level citation coverage/entailment, null/refuter design and preregistered tests; separate source-specific math from adaptations. |
| S1–2 | Social Simulacra, Generative Agents | Behavioral Simulation | Explicit branching, seeded execution, memory retrieval/decay, reflection provenance, event causality, controlled ablations, paired evaluator design and trace integrity. Pinned reference replay when available. |
| S3 | Park rich self-reports v4 | Behavioral Simulation | Match raw and normalized accuracy, distribution/correlation/ideology/effect distortions, joint tables, held-out split and subgroup sensitivity; public aggregate replay already documented; restricted participant inputs remain blocked. |
| S4 | Socrates / SocSci210 | Behavioral Simulation | Reconstruct source tasks and conditions; grouped held-out study/person comparisons, ordinal/normalized errors, empirical sampling comparator, subgroup performance. Record failed reconstructions and access limits. |
| S5 | Foundation Models report | Behavioral Simulation | Risk, privacy, provenance and evaluation controls; no standalone mathematical procedure claimed. |
| S6 | SSR Maier v3 | Scaled Interview | Preserve existing transform; benchmark direct vs two-stage vs SSR, anchor sensitivity, matched split-half attainment and raw correlations, KS/cosine, cross-concept independent split, model comparisons. Private original benchmark data blocked. |
| S7 | Krsteski / PPI++ | Behavioral Simulation | Scalar i.i.d. fixed/pilot power, confidence intervals, variance, tuning isolation, allocation curves and independent reference checks. Weighted, clustered, finite-population or adaptive extensions require valid design-specific estimators, not scalar reuse. |
| S8 | Bisbee et al. | Behavioral Simulation | Public Dataverse reproduction, response distributions, coefficient differences, sampling variability, prompt sensitivity and subgroup bias; no fabricated data. |
| S9 | Simile confidence and what-if | Behavioral Simulation | Risk–coverage, reliability/Brier, grouped held-out calibration and independent intervention comparisons. Proprietary implementation not reproducible. |
| Integration | All | Three repos | Bind inputs to source/config digests; preserve human vs model provenance and approvals; expose numeric receipts and gaps in frontier; update controller, portable and packaged variants, tests, demo and presentation; run actual matched-resource BuildMap and interview studies. |

Use existing simulation-source-coverage.md and simulation-source-audit.md as primary artifact ledgers; retain all open replication barriers and exact source IDs. Close this table only with code/test links, observed test results and empirical access status. This commit starts L1, not completion of the program.

## Implementation checkpoint — 2026-11-29

The following is a verified software checkpoint, not a claim of empirical reproduction. All branches remain draft and unmerged.

| Owner | Review branch and tested commit | Verification |
|---|---|---|
| Lead User Research | [PR #195](https://github.com/mattlane66/planning-skills-for-agents-and-humans/pull/195), `53ff46a527e52101b6ef599e771927a186ad4718` | [Repo health](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/46292449277): 367-test suite and 8 additional tests passed; generated standalone documentation portal is stale, so overall workflow fails. CodeQL, browser and install smoke passed. |
| Behavioral Simulation | [PR #4](https://github.com/mattlane66/behavioral-simulation-for-agents-and-humans/pull/4), `03095dfcf630c92cba9bfda658f99e3c1cede383` | [Repo health](https://github.com/mattlane66/behavioral-simulation-for-agents-and-humans/actions/runs/46292601745): 61 tests passed, Python 3.10–3.13 matrix green. |
| Scaled Interview | [PR #26](https://github.com/mattlane66/scaled-interview-data-assistant/pull/26), `c516e8acd2b12527e92b3d4066d40db4c6e24fca` | [CI](https://github.com/mattlane66/scaled-interview-data-assistant/actions/runs/46292295618): 104 tests passed, Python and container jobs green. |

| Slice | Implemented and callable now | Remaining / evidence boundary |
|---|---|---|
| L1–L2 | Ward cut, adjusted Rand sensitivity, graph betweenness/edge deletion, observed yield and session bootstrap, finite EVSI, paper-located referral chain Monte Carlo replay | Original 18 referral datasets, held-out adaptive policy comparison, large-corpus indexing and community detection. |
| L3 | Cosine neighbors, two-stage domain-term/first-person innovation filter, common-benchmark index ratios, stratified screening audit | Descartes exact tokenizer/word-space model, Fang/Luo and recent classifier training/evaluation, original corpus and prospective adjudication; none of the scores is qualification. |
| L4 | Authorized generic keyed scale, alpha, standardized reflective AVE/composite reliability | Paulus full/short item administration, fitted reflective/formative hierarchy, exact PLS weights, construct and predictive validation. Generic diagnostics are not a validated composite. |
| L5 | Matched independent novelty/applicability sign-test comparison; decision information | Exact source experiments, causal design and independent adjudication, claim-level attribution/entailment and ablations. Existing protocol safeguards remain. |
| S1–2 | Permission-filtered elapsed-hour memory scoring, seeded synchronous diffusion branches and explicit exposure/independent-adoption/abandonment events | Original Social Simulacra text generation and Smallville environment, reflection/planning, provider-backed execution and source ablations. Simulated parameters are not measured. |
| S3 | Retest accuracy, Glass delta, spread, ordered W1, joint TVD, Spearman/covariate distortion, eigenvalue share with declared shrinkage, intervention-effect comparisons | Exact source item coding, regularization, missingness and effect conventions; restricted source records and full empirical reproduction. |
| S4 | Study macro normalized error, subgroup max–min gap, empirical same-size W1 resampling | Full SocSci210 source reconstruction and exact evaluator/training reproduction. |
| S5 | Existing risk, provenance and validation controls | Conceptual report: no standalone equation or benchmark to implement. |
| S6 | Existing SSR transform and anchor sensitivity; matched cohort split-half, distribution and concept comparisons; paired concept-bootstrap contrasts, frozen concept-held-out ridge baseline | Exact LightGBM/nested split paper replay, original proprietary stimuli and ratings, independent holdout; ridge is an explicit adaptation. |
| S7 | Scalar fixed/pilot PPI with conditional normal CI; fixed-weight cost allocation; common-split retrospective known-frame benchmark | Exact source Table 2, same-label adaptive PPI++, general M-estimators and valid complex sampling inference. Do not reuse i.i.d. intervals for fixed frames. |
| S8 | Distribution/heaping, within-draw vs between-person variance, controlled coefficient distortion/sign reversal | Run original Dataverse code/data and full prompt/model ablations. |
| S9 | Brier decomposition, tie-safe risk–coverage, group bootstrap, disjoint-group isotonic calibration and frozen-score baselines | Proprietary Simile confidence model not available; independent calibration and real intervention follow-up still needed. |
| Integration | Lead User controller opts into quantitative tools with declared prerequisites; canonical and packaged files mirrored; companion CLIs and guides | Full shared receipt/schema and frontier integration; consolidate sibling drafts; rebuild generated portal and presentation; run prospective BuildMap and interview studies, use authorized actual outcomes. |

**Release blockers:** the generated standalone portal cannot be rebuilt in the network-isolated local container; GitHub workflow confirms a generated-file diff. All three reviews are intentionally unmerged. Do not treat arithmetic fixtures as observed research. Do not fabricate unavailable author data, reference results or model predictions. The source-coverage and source-audit ledgers retain exact access limitations; future work must document each closure with the source version, executable symbol and actual verification result.

## Cross-repository execution checkpoint — 2026-11-29

Lead User Research PR #195 now includes the pinned local companion runner, explicit method-to-operation controller routes, exact-packet approval and source/evidence digest binding, no-promotion outputs, and safe status projection into the frontier and brief. SIDA PR #26 exposes the canonical interview pipeline, checkpoint and reviewed mechanism operations as well as ordinal benchmarks; Behavioral Simulation PR #4 supplies its existing mathematical execution CLI.

| Component | Pinned/tested revision | Verified result |
|---|---|---|
| Lead User Research | `545fbddd8b09a3bdac1afff243dfafff3430457d` | [Repo health](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/46293985430): 375 tests ran (365 passed, 10 skipped) and 8 board tests passed; pinned integration 8 tests passed; browser and release-install checks passed. Only generated portal mismatch remained at this checkpoint. |
| Behavioral Simulation | `03095dfcf630c92cba9bfda658f99e3c1cede383` | 61 tests and Python matrix green; actual pinned synthetic diffusion execution passed in Lead User CI. |
| Scaled Interview | `b993ed2344b69695b40c2c96f4a6dcc92e32f2a3` | [CI](https://github.com/mattlane66/scaled-interview-data-assistant/actions/runs/46293949226): 108 passed; container, Python matrix and privacy guard green. Actual pinned synthetic interview pipeline and checkpoint validation passed in Lead User CI. |

The initial local bridge test was followed by a full source-to-checkpoint synthetic replay. Missing checkouts, stale study evidence, changed inputs and result tampering remain explicit non-current statuses. Real research payloads and approval receipts are excluded from Git. The integration does not call providers, generate interviews or verify the scientific validity of model estimates. No human approval is inferred from test fixtures.

Remaining empirical and release work: original source datasets and model artifacts where unavailable; independent prospective holdouts and matched-budget real research comparisons; separate authorized provider execution; exact source-specific implementations where identified as adaptations; consolidation/review of all stacked draft branches and any separate presentation/release. These cannot be honestly closed by software tests. Keep all existing evidence and human decision gates.

### Release-health closure

- [Lead User CI on 1f61b35](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/46294460850) completed successfully: repo health (375 tests: 365 passed, 10 skipped; 8 board tests passed), pinned companion integration (8 tests passed, including full synthetic source-to-checkpoint execution), Node-floor portal, browser smoke and release-install smoke. CodeQL passed. The generated portal was rebuilt by the CI workflow, verified against the downloaded artifact (Git blob `38a657362a97a61b4d24806a20b92df1f97a909c`), and committed; the one-time write workflow was removed before this green verification.
- Behavioral Simulation PR #2's five documentation/template patches were reconciled into PR #4 at `a108133d63f7858970a16674f2d3456bd5c26eeb`; repo-health and privacy checks passed. SIDA PR #24's five documentation/skill patches were reconciled into PR #26 at `65193f86ec20b78cf0b2213c4e4d21cd2b232a6a`; final documentation-only CI pending at this checkpoint. The executable trees at both original pins are unchanged by those reconciliations, so the exact tested pins remain valid; no moving branch or unreviewed runtime is substituted.
- All changes remain in the review branches. The empirical, access and provider restrictions above remain outstanding, as does independent review and merge/release of the stacked PRs.

## Expanded implementation and release checkpoint — 2026-11-30

All three cumulative review branches were retargeted to main and remain draft, unmerged. Initial CI was green before further edits. New implementation and verification:

| Slice | New verified software work / source | Remaining barrier |
|---|---|---|
| L1 | Ward (1963), Fig. 1 source example, exhaustive direct SSE reference comparisons; Brandes (2001) shortest-path enumeration; direct cosine oracle in tests/test_lead_user_reference_oracles.py. 380-test Python suite completed successfully (including existing skips). Separate public title-coded Ward, TF-IDF and document network calculations executed. | Independent episode coding, source-specific Kratzer reproduction and prospective robustness/route comparisons. New canonical replay test still needs final CI. |
| L2 | Public retrieval ledger records two arms, 300 rows, 286 unique URLs, 8 overlap; sparse explicit link graph (3 edges) is unsuitable for optimized human referral search. | Original 18 referral datasets, controlled matched-budget screening vs pyramiding, source-specific observability/estimands, independent prospectively labeled yield/cost. |
| L3 | Lexical TF-IDF cosine pilot, reproducible title codes and full lead ledger. | Not Descartes exact tokenizer/word space or trained Fang/Luo classifier. Original corpus, human coding, rare-case recall, holdout and calibration open. |
| L4 | Existing generic keyed/reliability kernels retained. | Authorized Paulus items/keys and exact hierarchical measurement fit on real respondents still needed. |
| L5 | Existing matched comparison protocol retained; draft source-grounded counter-hypotheses and test design. | Exact source experiments, independent adjudication, source attribution/entailment, causal ablations, prospective test not completed. |
| S1–2 | Actual standalone copy of pinned branch_diffusion executed 2,400 synthetic scenario runs and passed two limiting checks. Actual companion bridge CI also passed. | Not Social Simulacra text generation or Smallville replay; no provider-backed reflection, no measured transition probabilities. |
| S3–4 | Existing numerical adaptations retained. | Restricted Park participant inputs and exact coding unavailable; SocSci210 source reconstruction/condition replay and independent holdout open. |
| S5 | Conceptual safeguards retained. | No standalone mathematical reproduction claimed. |
| S6 | Maier et al. v3 Appendix A.3: PER_CONCEPT_HALF option with explicit odd-count adaptation; analytical distribution/correlation oracle, negative/undefined correlation and variable-size cohorts. SIDA CI passed on 5891e6e528eb3eb3449db4aa234cbc01fbaf37b3. | Original proprietary stimuli/participant ratings, exact LightGBM Appendix D replay, independent empirical validation. No WTP claim. |
| S7 | fixed_frame_design implements pre-frozen weight difference estimator for SRS without replacement, unbiased sample variance times finite-population correction, no invalid interval; exhaustive finite-frame test and actual pinned LUR integration. Behavioral Simulation repo health passed on e9528a6283dd843df62cf63dd4aa8ef1375fb352. | Exact Krsteski Table 2, same-label adaptive PPI++, general M-estimators and unequal-probability/clustered sampling remain open. |
| S8 | Existing distribution and coefficient diagnostics retained. | Public Dataverse original-data reproduction not run; access not demonstrated unavailable. Prompt/model ablations and independent heldout test open. |
| S9 | Existing calibration/risk-coverage primitives retained. | Simile proprietary implementation not reproduced; independent calibration and real intervention follow-up open. |
| Integration | Canonical and packaged companion code and references synchronized, updated controller and CI pins; pinned companion integration passed on da678721bc14daf02106c71e1030a84677f835db. Public pilot frontier, decision brief, source ledger and article addendum authored; fictional presentation record updated to distinguish actual study from example. | Collective final CI, portal regeneration, final distribution install verification, independent scientific audit. Actual BuildMap study is not a frozen approval-backed companion receipt; no consented interviews or observed holdout labels. |

Evidence and reproducibility: [public screening ledger](buildmap-public-screening-2026-11-30.json), [synthetic sensitivity results](buildmap-synthetic-scenario-2026-11-30.json), [decision and operational evaluation](buildmap-expanded-2026-11-30.md), [interactive frontier](buildmap-frontier-2026-11-30.html), [article addendum](lead-user-article-addendum-2026-11-30.md).

CI receipts: [Behavioral Simulation](https://github.com/mattlane66/behavioral-simulation-for-agents-and-humans/actions/runs/46383557908), [SIDA Python matrix and container](https://github.com/mattlane66/scaled-interview-data-assistant/actions/runs/46384177612), [Lead User actual pinned integration and browser/install checks](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/46384830217). The last run also failed the tracked portal generation check. Network-isolated local git clone could not resolve github.com; the regenerated ~6 MB HTML blob exceeded connector transport during upload. Restore it using the previously used, exact-branch one-time repair workflow (no main writes, no release). Recheck CI and remove the temporary workflow. Final release status remains gated on complete checks; do not infer green from earlier tested commits.

Authenticated X/Grok/Jev/model-provider calls were not made: no authorized credentials or hard spend limit were provided to this run. Public retrieval continued. No paid-call cost claimed; public connector, token and analyst-time costs unmetered. Do not equate public search records, proposal text, external agent-benchmark results or synthetic outputs with independently observed human demand. Scientific effectiveness and the entire outstanding mathematical program remain **OPEN**. No merge or publication requested or performed.

## Final-gate continuation — 2026-11-30

- At session start all three exact review heads had successful CI, verified from workflow runs: Lead User `b6ba19df9a9532701b374355d6a4943881c5cb9b` ([repo health](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/46386896850)), Behavioral Simulation `e9528a6283dd843df62cf63dd4aa8ef1375fb352` ([repo health](https://github.com/mattlane66/behavioral-simulation-for-agents-and-humans/actions/runs/46383557908)), SIDA `5891e6e528eb3eb3449db4aa234cbc01fbaf37b3` ([CI](https://github.com/mattlane66/scaled-interview-data-assistant/actions/runs/46384177612)). All PRs remain draft against main.
- S7: implemented same-label unconstrained scalar PPI++ (v2 Example 6.1 and Algorithm 2; https://arxiv.org/html/2311.01453v2), using labeled covariance and pooled prediction variance, asymptotic normal interval, no fixed-weight conditional inference claim. Independent pairwise-difference oracle tests, negative and >1 weights, constant predictions, rejection tests. [Verified CI](https://github.com/mattlane66/behavioral-simulation-for-agents-and-humans/actions/runs/46412385937). General M-estimators and complex/adaptive sampling designs remain open.
- S4: implemented the two SocSci210 §3.2 metrics (https://arxiv.org/html/2509.05830v1), including cell normalization and hierarchical aggregation with an independent CDF integral oracle. Ground-truth constant cells reject; out-of-observed-range predictions flagged, not clipped. [Verified CI for both changes](https://github.com/mattlane66/behavioral-simulation-for-agents-and-humans/actions/runs/46412776798) at `5055b95b582af93b2482949810703951ff45d343`. The [public dataset](https://huggingface.co/datasets/socratesft/SocSci210) provides split mappings and 2,901,390 rows (~1.45 GB); viewer reports 185 study_id classes while paper reports 210 studies. Full versioned data/split and source model replay not performed. The source project listing contains a README and assets, links to models, and LLaMA-Factory training guidance; standalone exact evaluator not established.
- Lead User now pins the above Behavioral Simulation revision, exposes `socsci210_evaluate` under FIDELITY, and forwards the explicit PPI++ tuning mode via `ppi_interval` under RECTIFICATION. Canonical and packaged sources synchronized; exact local packet approval and no-promotion unchanged. Added pinned dispatcher regression tests for both. New Lead User CI and portal consistency require verification after this commit.
- Bisbee Dataverse DOI and API were retried, both failed through available web retrieval. Network-isolated local Git clone failed DNS. These are execution limitations, not permanent unavailability. No authenticated X/Grok/Jev/model calls or spending authorization were available. No independently adjudicated outcomes, prospective matched-budget comparisons, original participant data or real intervention measurements were acquired. A green software suite is not scientific validation.
- Release remains a NO-GO for a scientifically complete release. The other ledger rows remain open; no merge or publication. No provider credentials are stored or requested in repository files.

### Stratified finite-frame design continuation — 2026-11-30
S7: fixed-weight difference estimator now supports independent simple random sampling without replacement inside frozen strata, with frozen stratum sample sizes. The mean is population-size weighted; variance is the sum of squared population fractions times finite-population-corrected within-stratum residual sample variances divided by sample size. [Source](https://online.stat.psu.edu/stat506/Lesson06). Behavioral Simulation revision `5e9dac83d64b16532a3f94156baa9701da745b7e`, exact enumeration oracle over all 12 sampling combinations, census and rejection tests. Lead User routes the operation under RECTIFICATION and retains approval, freeze, and no-promotion requirements. Canonical and packaged sources updated together; final CI required at new head. This is a bounded design-specific extension, not adaptive PPI++, general M-estimation, cluster sampling or within-stratum unequal-probability sampling. No authenticated calls or empirical validation.

The first stratified CI run passed the exhaustive variance oracle but failed an exact census equality check (2.9999999999999996 vs 3). The revised implementation returns the direct observed census mean, avoiding weighted roundoff. Final CI remains required.

## Public-source continuation

The earlier access limitations for Bisbee and SocSci210 were resolved for
selected replays. The original Bisbee Table 1 inputs were recovered from
Dataverse and the ten sample thresholds reproduced. All 17 SocSci210 shards
were retrieved, containing all 210 study IDs. Two real participant-disjoint
baselines were scored with the existing §3.2 kernel. The 185 studies attributed
to the viewer did not describe the full downloaded corpus. Source model
training, the original paper's prediction reconstruction and the rest of
Bisbee's analysis are still open.

The Maier Appendix D comparator now runs the disclosed LightGBM procedure
using permissioned data, training-only category levels and concept-level
partitions. Original proprietary data and exact encoding remain open.
See the [implementation ledger and validation matrix](lead-user-release-ledger.md)
for current candidate evidence.
