# Lead User Research consolidation review

This change consolidates [#190](https://github.com/mattlane66/planning-skills-for-agents-and-humans/pull/190),
[#191](https://github.com/mattlane66/planning-skills-for-agents-and-humans/pull/191)
and [#192](https://github.com/mattlane66/planning-skills-for-agents-and-humans/pull/192)
on a single review branch. #191 contains #190. The merge also includes #192
as a parent. The input heads are `e8a82c1c`, `884a05db` and `d122a2b8`.
The [symbol comparison](lead-user-consolidation-symbols.md) inventories Python
definitions that differ from the common base. Check the source ledgers for the
[research basis](../../lead-user-research/references/methodology-evidence.md),
[simulation coverage](../../lead-user-research/references/simulation-source-coverage.md)
and [47-method source-to-implementation matrix](../../lead-user-research/references/simulation-traceability.md).

## Capability, implementation and test matrix

Test filenames below live in `tests/`. A test verifies the stated software contract.
Empirical evaluation and live provider status follow separately.

| Capability | Branch contribution and consolidation | Implementation | Verification |
| --- | --- | --- | --- |
| Two-question start and adaptive fieldwork | #192 selects a feasible move. #190 captures the consequential unknown, discriminating observation and outcome-dependent next action. The method selector runs behind the existing phase controller. | `init_study`; `next_research_move.recommend`; `research_method.select_method`; `research_refinements.validate_next_observation` | `test_lead_user_method_controller.py`, `test_lead_user_revision.py` and BuildMap SCOUT decision |
| Rare cases and alternate discovery | #190 preserves low-rank original inspection, uncommon-case routing, analogue mapping and hypothesis contrast. #191 adds independent screening lanes and an unscored audit. #192 supplies multi-provider search and refutation prioritization. | `sample_discovery.inspection_batch`; `research_refinements.validate_rare_search`, `validate_analog`, `validate_hypothesis_contrast`; `social_research.build_query_routes`, `_next_route`; `screen_discovery.queue` | `test_lead_user_discovery_refinements.py`, `test_lead_user_revision.py`, `test_lead_user_social.py`, `test_lead_user_screen_discovery.py`; sampled HN originals |
| Qualification, optimized pyramiding, analogue transfer | #190 strengthens trace, net benefit, conditionality, comparative cases and source audits. #192 adds method availability and graph/branch inspection. Human referral, documentary leads and shared origin stay distinct. | B/C prompts, episode validator, `validate_claim_audit`, `validate_conditional_mechanism`, `validate_transfer_contrasts`, `research_frontier.collect` | `test_lead_user_research.py`, `test_lead_user_hybrid_safeguards.py`, `test_lead_user_revision.py`, `test_lead_user_frontier.py` |
| Counterfactual execution and review | #190's candidate digest, basis, activation checks, fieldwork plan and dissent remain executable. #192 contributes a conditional interpretation route for the same move. | `counterfactuals.StudyBasis`, `inspect`, `check_basis`; `select_method` | `test_lead_user_revision.py`, `test_lead_user_method_controller.py` |
| Simulation handoffs and empirical firewall | #190 supplies minimized exact permission, reviewed return, source bindings and repeatable offline route. #192 supplies mode routing, stage-specific uses and independent comparison. | `simulation_handoff.prepared_packet`, `return_issue`, `inspect`; `research_method.select_method`; evidence/fingerprint validators | `test_lead_user_revision.py`, `test_lead_user_method_controller.py`, `test_lead_user_comparison.py`; companion tests |
| Statistical methods | #192's archived source reproductions stay in the audit. SSR, PPI, fidelity and uncertainty calculations stay in companion implementations. Local simulation outputs cannot add empirical evidence. | `evals/lead-user-comparison/`; [Behavioral Simulation #3](https://github.com/mattlane66/behavioral-simulation-for-agents-and-humans/pull/3); [Scaled Interview #25](https://github.com/mattlane66/scaled-interview-data-assistant/pull/25) | Companion suites, [simulation source audits](../../lead-user-research/references/simulation-source-audit.md), `test_lead_user_comparison.py` |
| Jev screening | #191's exact approved typed request and eight independent lanes own the provider schema. #192's checkpoint runner reuses that request/response and retains its local lexical cues. The classifier only receives matching excerpts from the approved sample. Rare-case queues and adjudicated benchmarks remain separate from evidence. | `screen_discovery.plan`, `make_request`, `parse_response`, `screen`, `queue`, `compare`; `social_providers.Jev` | `test_lead_user_screen_discovery.py`, `test_lead_user_social_providers.py`, `test_lead_user_screening.py`; authenticated run pending |
| Official X retrieval | #191 preserves bounded and separately approved recent/archive API search. #192 preserves separate, capped public-original post lookup for cited IDs. No raw Grok response is treated as post text. | `search_x.plan`, `parse_page`, `run`; `social_providers.XSearch` lookup; `provider_http.fetch_json` | `test_lead_user_search_x.py`, `test_lead_user_social_providers.py`; authenticated run pending |
| Native Grok X search | #191 preserves independently approved ID-only search. #192 adds social search routes including optional profile leads, resume and optional verified original post retrieval. Both consume the same native receipt and citation parser. | `search_grok_x.native_payload`, `parse_response`, `run`; `run_social_discovery.x_approval_plan`; `social_providers.XSearch` | `test_lead_user_search_grok_x.py`, `test_lead_user_social_providers.py`; authenticated run pending |
| Provider-independent retrieval and privacy | #192 preserves adapter interface, public checks, rate and budget stop, separate recoverable checkpoint and lineage. #191's no-redirect transport applies across both routes. | `social_research.SearchProvider`, `run_discovery`, `save_checkpoint` and `load_checkpoint`; `social_providers`; `provider_http.NoRedirect` | `test_lead_user_social.py`, `test_lead_user_social_providers.py`, actual BuildMap receipts |
| Evidence freeze and decision delivery | #190 claim/source, memo isolation, transfer, permission and fit guards remain. #192 branch coverage and evidence drill-down remain. The HTML frontier is a read-only projection over the same validated study. | `study_fingerprint`, `freeze_evidence`, `validate_study`; `render_decision_brief`; `research_frontier.read_state`, `project`, `render_html` | `test_lead_user_research.py`, `test_lead_user_revision.py`, `test_lead_user_frontier.py`, BuildMap validation and interactive view |
| Evaluation and distribution | #190's expanded assurance cases remain. #192 four-arm and independent-outcome evaluation stays gated. Canonical prompts, scripts, Claude/Codex mirrors, release packaging and portal use the same source. | `evals/lead-user-comparison/`, `scripts/sync-packaged-skills.sh`, `scripts/check-repo-health.sh`, `site/scripts/test-integrity.mjs` | `test_lead_user_assurance_eval_runner.py`, `test_lead_user_comparison.py`, `test_lead_user_package_boundary.py`, repository, release and portal checks |

## Acceptance and release boundaries

The [BuildMap case](../../lead-user-research/examples/buildmap-coordination/README.md)
has a source-linked decision, 88 unique public leads and a bounded follow-up.
Technical test receipts and public episode judgments have separate evidentiary
roles. The real case is a purposive desk study with open transfer, intervention
effect and buyer adoption questions. Grok, official X and TypeSafe paid
workflows need authenticated live verification. Comparative screening and
prospective effectiveness need independent human adjudication and outcomes.
The scientific ledger records remaining primary-source gaps. No merge is
authorized by this review.

## Verification report — 2026-11-29

| Check | Result and scope |
| --- | --- |
| Repository regression | 344 Python tests discovered. 339 passed and 5 optional live tests skipped in the default run. The separately opted-in live public GitHub and HN smoke passed. Authenticated native X, official X, Jev and combined X/Jev tests remained skipped. |
| Documentation and packages | Rebuilt the canonical mirror, Claude Code plugin, 15 uploadable skill packages and standalone portal. Portal integrity covered 187 routes. Version preflight and fresh installs passed for Claude upload, Claude Code, Codex and Gemini CLI. Install smoke exercises local surfaces without launching production model backends. |
| Front-end and dependency checks | Real Chromium exercised BuildMap search and keyboard focus, finding→evidence→source navigation, mobile width and visible provisional status. The normal portal, visualizer and MCP checks and Python/Node dependency audits passed. |
| Cross-repository simulation | All 32 tests passed on pinned Behavioral Simulation commit `c11d29c`. All 44 passed on its companion PR head `4e27b8b`. A permissioned fictional local handoff passed the published input schemas and companion workspace validators at both revisions. Scaled Interview `51cadc5` passed 94 tests with 4 configured skips. The handoff check transmitted no data and ran no provider model. |
| Independent BuildMap replay | Validated the study, rendered views byte-for-byte, reconciled raw retrieval receipts, and used the Chromium frontier. It caught the rare-case rank and GitHub attribution errors, overbroad contrast and missing visible review status. The review and corrected artifacts preserve these changes. Exact unseen records and unmetered public/tool costs remain outside the publication. |

The fixture and companion results establish implementation behavior under the
tested inputs. Open scientific items include restricted reference materials,
multi-domain comparisons, independent human judgments and prospective outcomes.
