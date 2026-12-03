# Ecosystem and source audit — initial receipts, 2026-12-01

## Revision inventory (GitHub connector observations)
| Repository/branch | Exact inspected revision | Status |
|---|---|---|
| Planning main | 8f6f2884ac40a7513946123549d3cf90f4fc67b0 | comparison: program one commit ahead, zero behind |
| PR #197 | 1e2059f6b0dee3b6470559c2eb36ab633995e56a | open draft, unmerged; only master prompt added before this audit |
| [Lead User #195](https://github.com/mattlane66/planning-skills-for-agents-and-humans/pull/195) | 1fca9fb57726d2f9cd12631b853726c8c21d49dc | draft, unmerged; reported repo health, CodeQL, MCP build/smoke and privacy successful |
| [Behavioral Simulation #4](https://github.com/mattlane66/behavioral-simulation-for-agents-and-humans/pull/4) | 9d6a885f4ad9bbdec5746336298ebd5bcf6fc68e | draft, unmerged; reported repo health/privacy successful |
| [Scaled Interview #26](https://github.com/mattlane66/scaled-interview-data-assistant/pull/26) | 0d00ab18683d4264f404aeac2301f685aa26d969 | draft, unmerged; reported CI/privacy successful |
| [Opportunity Underwriting](https://github.com/mattlane66/opportunity-underwriting-for-agents-and-humans/tree/945dbadd3f531f36d3981d1e34ae2259ec08564a) | 945dbadd3f531f36d3981d1e34ae2259ec08564a | main tree and README inspected |

These are audit snapshots, not dependency changes or compatibility approvals. Recheck all heads/pins before build. PR195 description contains older companion pins, so do not equate latest heads with actual integration pins. No local working tree inspection, full code audit, or fresh tests of these snapshots was performed. Connector tree listing, exact-ref file reads and CI logs are remote evidence.

## Capability-to-implementation-to-test inventory (partial)
| Capability | Existing seam observed | Verification / gap |
|---|---|---|
| Planning authority, profiles, gates | AGENTS.md; .agent-orchestration.yaml; docs/human-decision-gates.md; framing-doc/SKILL.md; shaping/SKILL.md; shaping/references/fit-checks.md | existing manifest enforces declared gates in policy; runtime compliance not established; scripts/check-repo-health.sh exists |
| Intent / binding / scenarios | product-intent/README.md describes engine, mapping.py, behaviors.py, gate.py, protected base manifest; test_engine.py, test_gate.py, test_working_mapping.py listed | existing structural and function-level mechanisms; actual tests not rerun; Python application execution not sandboxed per README; extend rather than duplicate |
| Work graph | docs/execution-graph.md; templates/execution-graph.yaml referenced; approved Dumplink source, explicit max_active_groups=1 | graph is derived and cannot authorize parallelism; inspect real graph compiler and integration |
| Appetites / context | docs/agent-execution-appetite.md; docs/runtime-adapters.md; context feeding and run record docs listed | existing human gates; runtime-specific hard limits not proven |
| Portal / artifact-first UI | site/shaping-board/agent-bridge.mjs, breadboard-core.cjs and test files listed; product-intent/ontology_view.py listed | inspect implementations; new organization projections not verified |
| Lead User Research | main lead-user-research/scripts/validate_study.py, freeze_evidence.py, next_research_move.py listed; study-templates/research-to-frame-handoff.md; PR195 separate controller/companion work per PR body | research-to-strategy handoff missing from inspected contract; inspect exact #195 interface and pins before integration |
| Underwriting | market-opportunity-underwriting/SKILL.md; references/state-contract.md; schemas/research-state.schema.json and tests/test_underwriting.py listed; README separates market judgment from planning authority | actual interface/commands to inspect and execute; no integration claim |
| Behavioral simulation | behavioral-simulation/references/state-contract.md and schemas/input.schema.json, simulation-state.schema.json, validations.schema.json; tests/test_mode_aware_grades.py and math tests listed | simulated evidence never observation; no new execution |
| Scaled Interview | docs/operations/data-contracts.md; simulation/schemas/planning-handoff.schema.json, research-request.schema.json; scripts/simulation_cli.py; tests/test_end_to_end.py listed | interpretation requires review; no new execution |
| Dynamic topology, economic control, authority enforcement across adapters | not established by initial inspection | inspect actual code, compare runtime alternatives, then build only authorized slice |
| Empirical organizational effectiveness | no project-specific controlled comparison established | matched-budget tests and independent outcome review required |

Actual commands documented by product-intent/README.md include python3 -m unittest discover -s product-intent -p 'test_*.py' and python3 scripts/publish-shaped-work.py --planning-dir planning --check (use a real fixture). scripts/check-repo-health.sh is existing suite. Neither executed locally in this pass.

## CI findings at original #197 head
[Repo health run 46661715702](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/46661715702) failed; CodeQL and privacy runs succeeded. Job 142692768995 failed the tracked standalone portal freshness check: generated site/index.html includes the added master prompt, tracked version does not. Job 142692769158 failed documentation portal and MCP verification; logs report undici GHSA-xjj6-f33q-929c and qs GHSA-6pq8-jhm2-2vcw. Browser and release install smoke succeeded. Dependency findings are not attributed causally to this prompt-only diff. Do not suppress audits. Obtain approved corrective scope if consequential dependency changes are needed. Reproduce generator in supported environment, inspect diff, run checks, record new exact receipt. No new workflow or deployment authorized.

## Source → principle → hypothesis → mechanism → test → execution (initial research)
| Source and locator | Principle / distinction | Proposed adaptation and assumption | Discriminating test | Implementation / actual execution |
|---|---|---|---|---|
| Conway, 1968, [original text reproduced](https://guywicks.github.io/Articles/conway/) | communication structure constrains designs | infer needed ownership/interaction from architecture; coupling proxy not universal | compare modular vs changing shared-interface tasks; inspect cross-boundary rework | not implemented; source excerpt reviewed |
| [Team Interaction Modeling, official Team Topologies](https://teamtopologies.com/key-concepts-content/team-interaction-modeling-with-team-topologies) | four team types, three interaction modes, cognitive load | temporary collaboration then stable service contract when justified; agents differ from humans | measure context/communication overhead and integration quality | not implemented; official source excerpt reviewed |
| Singer, [Shape Up introduction](https://basecamp.com/shapeup/0.3-chapter-01), [betting table](https://basecamp.com/shapeup/2.2-chapter-08) | bounded bets, team responsibility, vertical scope, circuit breaker | reuse current gate and appetite; do not extend because incomplete | missing appetite denies build; stop at cut/limit | existing method policy inspected; no new execution |
| Reinertsen, 2009, [book bibliographic preview](https://books.google.com/books/about/The_Principles_of_Product_Development_Fl.html?id=aVZEswEACAAJ) | economics, queues, variability, batches, WIP, cadence/synchronization, feedback, decentralized control | compare incremental value and costs; cap WIP, small batches, decision-local delegation, synchronization at interface boundaries | see below; exact formula/source audit outstanding | book overview reviewed, not complete primary text; no implementation |
| von Hippel, 1986 [Management Science abstract](https://pubsonline.informs.org/doi/abs/10.1287/mnsc.32.7.791) | advanced needs and user-developed solutions as evidence | evidence proposal into strategy, no self-authorization | replay actual qualified episodes/contradictions without promotion | source abstract and companion boundary reviewed; no new execution |
| Kim et al., 2025 [arXiv:2512.08296](https://arxiv.org/abs/2512.08296), [Google Research summary](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/) | architecture performance varies by task; coordination overhead and error propagation | single agent default; matched budget alternatives; test transfer | repeated sequential/modular/coupled tasks with same tools, budgets and blinded grading | abstract/summary reviewed; no new empirical data |

Reinertsen follow-up: economics (same units; opportunity cost, cost of delay, value of information, no invented probabilities); queues (stable system boundaries before Little's Law L=λW); variability (distinguish useful discovery from avoidable rework); batching (compare marginal transaction and holding costs); WIP (include verification and human attention); cadence/synchronization (compare interface-boundary coordination); feedback (measure time to actionable evidence); decentralized control (mission purpose, end state, constraints; virtual centralization and local inefficiency). These are proposed operational readings pending full primary chapter/principle locators and independent formula tests. WSJF is not a universal scheduler. No validated economic thresholds yet.

## Evaluation proposal (not authorized to execute)
Compare CURRENT, one agent with authority adapter, fixed parallel, fixed hierarchy, external workflow adapter and adaptive when available. Pre-register task sets and grading before runs: independent research, strict sequential, modular and tightly coupled code, changing requirements, conflicts, failures, permissions and resources. Matched actual spend/time and model/tool versions; report quality, cost per verified outcome, time, overhead, blocked time, rework, recovery, attention, knowledge preservation, authority violations. Zero tolerated unauthorized actions in tested cases; quality noninferiority margin and material cost improvement must be accepted before trials. Synthetic, replay, live and effect evidence separate. Full source and code inventory remains OPEN.


## Code-level follow-up (same audit session)
- `product-intent/engine.py::compile_into_package` (blob 3cf8ef20e92b8dcea35ece059b52b9d12c393612) validates the opt-in overlay and compiles typed records; its docstring prohibits redefining planning-owned IDs. Reuse this seam rather than introducing an alternative product-truth store.
- `product-intent/gate.py::gate` (blob 18ae8029af1ad4c4119c511457c9b2c52a53012a, inspected lines 1–79) compares accepted records and binding contracts, resolves changed paths, runs scenarios and returns REVIEW if a protected baseline is missing, a mapping is unconfirmed/unmapped, contracts changed or scenarios did not pass. PASS is scoped to confirmed bindings and approved scenarios. It is not a general permission gate, approval verifier or proof of effect. Proposed V1 must not convert its PASS into build authority.
- `scripts/orchestration_integrity.py::validate_execution_graph` (blob a1dcd50e4bdbf970795df8e2d39d0b31b12ab1bf, lines 190–320) checks IDs, dependencies, cycles, matching edge declarations, state memberships and active-count limit. It accepts a configured positive max_active_groups; this structural check alone does not establish that the human authorized that limit. Keep policy enforcement outside untrusted graph data. The existing `templates/execution-graph.yaml` declares max_active_groups: 1 and explicit activation. No new graph format needed for V1.
- `adapters/runtime_case_adapter.py` (blob a4347b5141760874522b8a56c15d5ec71fe0cd1c) already provides public-case loading, trusted staged decisions, read-only CLI configurations, filtered child environment, subprocess invocation, response parsing and evidence writing for Claude Code, Codex and Gemini. It is a blind-evaluation harness, not a production mission runtime. Inspect its actual CLI enforcement and environment restrictions before using it as a runtime-security boundary.
- At Lead User PR #195 head 1fca9fb57726d2f9cd12631b853726c8c21d49dc, `lead-user-research/scripts/companion_methods.py` (blob 565c5f2f1b5ea2abaa71a0dcd8870a4ea26fb598) defines actual executable PINS: Behavioral Simulation **59458ebd5563f12160d79c84b79960063bf95cbf**, SIDA **0d00ab18683d4264f404aeac2301f685aa26d969**. The first differs from the latest companion PR head 9d6a885f4ad9bbdec5746336298ebd5bcf6fc68e; both differ from the older pins stated in companion-execution.md (38596c2360638ac669a83dab62c4aaf2e836561b and 93ef4566f3e56edd1593abd0fff0394e71390861). Previous pins are reader-only where allowlisted. Do not silently adopt new heads or treat the older documentation as executable configuration. Record the discrepancy for PR195 maintainers; no changes to concurrent branches.
- The same bridge has `envelope`, `approved`, `checkout_ok`, `command`, `execute` and `inspect`: binds packet digest to local-only approval, checks exact clean checkout, uses a local allowlisted subprocess, rechecks approval and study basis, inspects receipts. Its approval check relies on the custodian controlling the receipt file; presence of an approval_ref string is not authenticated human identity. Reuse the pattern with an actual trust boundary; do not make a parallel LUR executor. The reference explicitly disclaims sandboxing and automatic evidence promotion.
- Underwriting state contract (945dbadd3f531f36d3981d1e34ae2259ec08564a, blob fc7e32e5f8a8f1692c2a1b8237f73b84d52b8ea4) names input.json, research-state.json, evidence-ledger.json, search-plan.json, search-log.json, calculations.json as authoritative for underwriting. Preserve its epistemic states OBSERVED, ESTIMATED, BOUNDED, ASSUMPTION, NOT_KNOWABLE_FROM_DESK_RESEARCH and distinct confidence.
- Behavioral Simulation state contract at **the executable pin** 59458ebd5563f12160d79c84b79960063bf95cbf (blob 235e4f053e1506a0a238335011fd890a6c7e5c68) separates input, state, evidence ledger, runs, validations, calibration; forbids grounding/holdout split-group leakage and upgrading simulated estimates into human observation. Preserve mode, grade, split, source and model revision.
- SIDA data contracts at executable pin 0d00ab18683d4264f404aeac2301f685aa26d969 (blob 0165186fb3b1ad84d2a9c03461474b9c405c441a) separate source coverage, decision episodes, verbatim evidence and explicit/inferred links; planning handoff separates x, participant hopes, unselected y, M and tests. Preserve these distinctions in strategic projection; do not treat co-presence, aspiration or interview inference as an observed causal effect.

These are static inspections, not executions. The local runtime had git installed but `git ls-remote https://github.com/mattlane66/planning-skills-for-agents-and-humans.git HEAD` failed with "Could not resolve host: github.com". /mnt/data had no repository checkout. GitHub connector read/write is available, but a full local clone and ordinary local baseline tests could not be run in this environment. No claim that all code or runtime paths were audited. Existing GitHub Actions results remain the only execution receipts examined. Do not bypass the charter to create experimental workflows or change dependencies.

## DEC-001 continuation — 2026-12-01
Rechecked #197 head 1b6bc050a1ab80419799b73b18dbfb44045266e6, base 8f6f2884ac40a7513946123549d3cf90f4fc67b0, draft/unmerged; all three companion PR heads unchanged from initial audit. [Repo health 46663278713](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/46663278713) completed FAILURE; browser smoke and release-install smoke passed; health and minimum-node portal freshness jobs failed. Privacy and CodeQL passed. No fresh local test run. Initial CI repair remains open; no new dependency/workflow authorization.

### Readiness and runtime audit
Inspected contracts/artifact-contracts.yaml (blob 0aeadb1c6e538bb881fb56436946a10aa8abb253), templates/breadboard.md (df15804376f189f777cee9df670baa4979850342), templates/shaping.md (2fd445613097ddcc283d666d63862d4a0d12a0b7), and docs/human-decision-gates.md (72212f935b613ebbf84d84c1fe1ba0700a196edf). Selected-shaping requires explicit selected status, chosen direction and Accepted authority; selected-design requires true source_of_truth and accepted R/Appetite with reconciliation. Candidate detail cannot pass these gates by assertion. Corrected frame/shaping headings and authority markers without changing accepted meaning; no structural validator execution claimed.

scripts/validate_planning_artifact.py (6edfc15c645d93ad7718b9df4fed992e1acacf7b) has actual CLI artifact_type/path/--json and exit 0/1; proposed first real operation. product-intent/test_gate.py (df900ee967110e88a3ba90e382002c52d7ec7d4e) contains clean behavior, seeded regression, uncertain mapping, accepted intent changed, unknown change, altered binding/decision metadata and required-base tests. No execution here.

runtime_case_adapter.py lines 159–245: Claude plan permission mode, no session persistence and max-turns 8; Codex read-only sandbox and ephemeral exec; Gemini allows activate_skill. Environment copies host env and strips known provider keys, then installs one permitted model key. This is not a minimal environment, proof of network denial or strong isolation. CLI settings and self-reported compliance alone insufficient for V1; use real host-isolated deterministic local operation first; no live provider call.

### Source follow-up and alternative E
- [Conway author-hosted paper, Relating the Two](https://www.melconway.com/Home/Committees_Paper.html): graph mapping may collapse multiple subsystems under one group. Proposed agent ownership mapping is an adaptation; one owner can cover several components, dependencies demand coordination, no universal deterministic claim.
- [Team Topologies official interaction modeling](https://teamtopologies.com/key-concepts-content/team-interaction-modeling-with-team-topologies): read team types and interaction modes. Enabling role is temporary support, not another owner; collaboration can discover a stable service interface. Agent cognitive-load measures remain unvalidated.
- [Shape Up, Introduction / Targeting risk](https://basecamp.com/shapeup/0.3-chapter-01): read bounded bet, early integration, no automatic extension rationale. V1 reuses existing appetite/stop gates.
- [Reinertsen author-hosted Chapter 1](https://lpd2.com/wp-content/uploads/2013/06/ReinertsenFLOWChap1.pdf): read extracted sections on variability, batch economics, WIP, synchronization, feedback, decentralization; screenshot retrieval failed (cache miss), full book and exact principles/formulas still OPEN. His trade-off between centralized efficiency and local response supports mission-level delegated judgment, not unrestricted authority. Analytical check of illustrative feedback example: buy both digits costs $1, 0.01×$100−$1=$0; stage purchase costs expected $0.50+0.1×$0.50=$0.55, same gross expected $1, net $0.45. No runtime execution or generalized VOI validation. Retain all eight theme investigations.
- [Kim et al. arXiv:2512.08296](https://arxiv.org/abs/2512.08296), abstract and results: controlled architecture outcomes vary by task. No transfer of coefficients to this repo without matched local evidence.
- [von Hippel author-hosted working paper](https://evhippel.mit.edu/wp-content/uploads/2013/08/lead-users-paper-1986.pdf), published revision DOI 10.1287/mnsc.32.7.791: located; full reading not completed this pass.
- [Temporal documentation](https://docs.temporal.io/evaluate/understanding-temporal), event history/worker/replay, and [retry policies](https://docs.temporal.io/encyclopedia/retry-policies): durable external orchestration is a serious alternative for future recovery/work scheduling. It does not by itself establish our canonical product authority, protected expectations or local-only permissions. An external worker/service adds deployment and operational prerequisites not justified by one local validation operation. Prefer no engine for V1 pending owner decision; retain Temporal as alternative for later slices, not a selected vendor or operational integration. Explicit bounded retries and idempotent side effects would still be needed.

Result: comparative static evidence is stronger, not complete. A has a plausible minimal seam; R0 empirical benefit and full-program R3/R4/R8 remain unfulfilled. No new shape selection or runtime trial; selection and build prerequisite readiness remains partial. 

## Preflight continuation
See [V1 preflight](v1-preflight.md) for latest exact-head CI diagnosis, complete reported affected-package inventory, actual lockfile/base equivalence, ruleset inspection and trust limitation, local environment probe, fixture structural check and bounded repair proposal. No new implementation, dependency or workflow changes. No independent review or fresh full test. Prior CI summary limited to undici and qs is superseded by latest detailed audit.

## Post-baseline audit continuation
Permanent CI passed at cb897eb15be277fd26b000df82681343f98db7d2 (see ledger and baseline receipt). [V1 authority audit](v1-authority-audit.md) maps current hooks, graph validator, runtime adapter and protected-intent checks to the actual remaining trust boundary. [Strategic evidence audit](strategic-evidence-audit.md) inspects actual BuildMap SCOUT source records and mode-specific controller rules at pinned PR195. Complete SCOUT does not require full freeze, so open/unassessed state is not itself a defect; preserve all states and limitations. No experimental execution, companion write or authority promotion.

## Primary-source continuation — 2026-12-03

| Source locator | Source claim | Mechanism hypothesis and verification consequence |
|---|---|---|
| Conway (1968), *Datamation*, pp. 29–30, graph relation and Fig. 2 | Multiple system nodes may map to the same design group. Interface decisions require the relevant groups to coordinate. | Map ownership and real interface dependencies before assigning work. Compare same-owner handling with cross-owner negotiation on changing interfaces. A Git path split alone supplies insufficient evidence of independence. [Original paper](https://www.melconway.com/Home/pdf/committees.pdf) |
| Thoughtworks Technology Radar, July 2014 and January 2015, Inverse Conway Maneuver | Evolving boundaries can favor a desired architecture. | Treat desired interfaces as input to organization design and retain the one-owner comparator. The Radar recommendation supplies a hypothesis about direction, with applicability to agents still untested. [Original Radar entry](https://www.thoughtworks.com/en-de/radar/techniques/inverse-conway-maneuver) |
| Skelton and Pais, official Key Concepts, four types and three interaction modes | Stream-aligned, platform, complicated-subsystem and enabling teams have different roles. Collaboration is time-bounded, X-as-a-Service defines a producer and consumer, and facilitation helps another team. | Record distinct ownership and interaction mode. Measure task-specific context load through reconstruction time, clarification requests and missed dependencies. No proxy is validated as a standalone cognitive-load scale for agents. [Team Topologies](https://teamtopologies.com/key-concepts) |
| Singer, *Shape Up*, chapters 3 and 11 | Set a time appetite before designing the scope and integrate one demonstrable vertical piece early. | Prefer the existing appetite, context packet and result gates. V1 couples real authorization, action and protected verification for one operation. Acceptance compares elapsed time and a runnable end-to-end demo with applicable scope under the accepted appetite. [Set Boundaries](https://basecamp.com/shapeup/1.2-chapter-03) · [Get One Piece Done](https://basecamp.com/shapeup/3.2-chapter-11) |
| von Hippel (1986), *Management Science* 32(7), pp. 796–803, §§3–4.4 | Qualification pairs an advance on a trend with high expected benefit. Analysis of need and workarounds precedes projection to the target market. A workaround can mask a currently solved need, and analogs require transfer judgment. | Carry trend, benefit, episode, workaround, source lineage and transfer limits through the strategic proposal. The BuildMap SCOUT case can motivate an investigation. It cannot establish qualified demand or promote a bet. [Published paper](https://pubsonline.informs.org/doi/pdf/10.1287/mnsc.32.7.791) |
| Kim et al., arXiv:2512.08296v1, §§3–5 and appendix D | The study compares five agent architectures across four benchmarks with standardized tools and token budgets. Task and model family moderate the results. | Match tools, budgets and source inputs. Score outcome quality and failure propagation by task family. Separate sequential, parallelizable and changing-interface tasks and keep the one-agent result visible. No coefficient from these benchmarks is used as a repository decision threshold. [Versioned preprint](https://arxiv.org/html/2512.08296v1) |

### Reinertsen's eight themes and candidate tests

The chapter locators below follow the 2009 book's contents and chapter-one overview. The detailed chapter bodies were not available in the author's sample. The author also publishes a principle index. Its locators support the named principles below, while the implementation hypotheses and tests are specific to this program. [Author's chapter sample](https://lpd2.com/wp-content/uploads/2013/06/ReinertsenFLOWChap1.pdf#page=3) · [Author's principle index](https://lpd2.com/sample-page/the-principles-of-flow/)

| Theme and source locator | Candidate mechanism | Observable test and applicability limit |
|---|---|---|
| Economics, ch. 2, pp. 27–52 | Make the keep/stop/change decision with the same baseline, currency, horizon and comparable incremental costs. Compare information value with acquisition cost and delay. | Vary delay-cost and gain assumptions across ranges. A rank reversal across credible inputs calls for investigation or an explicit decision. Count delay and lost outcome value once. |
| Queues, ch. 3, pp. 53–82 | Timestamp handoffs at the actual verifier and integration boundaries to distinguish waiting from service. | Count both occupancy and residence time on the same population and time basis. A clean merge waiting for review belongs to the verifier queue. See Little's Law checks below. |
| Variability, ch. 4, pp. 85–108 | Preserve informative discovery variation. Distinguish it from avoidable rework, retries and blocked handoffs. | Compare quality and wait-time distributions under the same arrival mix. Record tails and the specific conditions that changed, including discovery that invalidates a prior decision. |
| Batch size, ch. 5, pp. 111–141, B2 | Size verification batches against real setup, integration and delay costs. | Compare per-change, periodic and boundary-triggered reviews on the same changes. Include delayed fault detection and repeat setup cost. An optimum needs measured cost and workload inputs. |
| WIP, ch. 6, pp. 143–166 | Retain the single active-group default. For any later approved experiment, reserve verifier capacity alongside builder capacity. | Record whether a limit lowers system lead time or displaces waiting upstream. WIP caps are policies and Little's Law alone cannot establish their effect on throughput. |
| Cadence, synchronization and sequencing, ch. 7, pp. 169–209, F29 | Coordinate at changed interfaces and schedule scarce shared review capacity. Compare cadence and event-triggered handoffs. | Count conflicts, idle waiting and repetition. Use weighted completion ordering only when its job and cost assumptions hold. |
| Fast feedback, ch. 8, pp. 211–240, FF11–FF18 | Send a failed accepted check to the owner who can act. Keep escalation policy and protected criteria outside the fast local loop. | Measure elapsed time to a correct intervention, false alarms and downstream invalidations. Track who must act and where escalation occurred. |
| Decentralized control, ch. 9, p. 243 onward, D1–D9 | Give operators the purpose, outcome and least authority needed. Allow time-limited collaboration where a shared dependency warrants its cost. Centralize protected decisions and rare shared capabilities. | Compare fixed roles, temporary collaboration and a single operator. Count transition overhead and missed constraints, and verify that a transition cannot expand permissions. |

### Mathematical checks for flow and sequencing

- **Little's Law.** Little (1961), pp. 383–387, establishes a steady-state result under finite means and stationary/ergodic conditions. Little (2011), §2.1.2, gives a finite empty-to-empty observation identity. On a window of length `T > 0`, let `A` be total job-hours of occupancy and `n > 0` be the count of wholly observed jobs. Then `L = A/T` jobs, `λ = n/T` jobs/hour and `W = A/n` hours/job. If jobs cross the boundaries, clip their contribution for occupancy and handle terms and cohorts explicitly before using full completion durations. With no jobs, occupancy is zero for an empty window and the mean duration is undefined. [1961 paper](https://doi.org/10.1287/opre.9.3.383) · [2011 proof](https://people.cs.umass.edu/~emery/classes/cmpsci691st/readings/OS/Littles-Law-50-Years-Later.pdf#page=2)
- **Weighted completion ordering.** For one nonpreemptive resource, all jobs available initially, independent jobs, known durations `p_i > 0` in hours and constant delay rates `w_i ≥ 0` in dollars/hour, minimize `Σ w_i C_i` in dollars, with completion time `C_i` in hours from the common start. Two adjacent orders differ by `cost(i,j) − cost(j,i) = w_j p_i − w_i p_j`. Thus order by decreasing `w_i/p_i`. Ties give the same cost for that pair. Zero duration and invalid or negative weights require explicit handling before using a ratio. Precedence, release times, shared costs and switching costs call for a different model. Smith's 1956 publisher record was located. The ordering was independently derived by the pair exchange and enumerated below. [Smith, pp. 59–66](https://doi.org/10.1002/nav.3800030106)

Actual reference calculations used Python exact rational arithmetic for occupancy and exhaustive permutation for scheduling. For residence intervals `[0,2)`, `[1,4)`, `[3,5)`, independent event sweep and interval intersection each give 7 job-hours over `[0,6)`. Thus `L = 7/6` jobs and `λW = (3/6) × (7/3) = 7/6` jobs. Over `[1,3)`, occupancy is `3/2` jobs and the completed-only product is `1` job, demonstrating the boundary error. For jobs `(duration hours, dollars/hour)` A `(4,2)`, B `(1,5)`, C `(2,3)`, the six orders give minimum cost `$28` in `B,C,A`, agreeing with the pair-exchange rule. With A `(2,1)`, B `(1,20)`, C `(3,5)` and required A before B, a greedy ready-job order `C,A,B` costs `$140`; the feasible minimum `A,B,C` costs `$92`. No runtime scheduling policy, calibrated queue model or empirical improvement follows from these checks. Full chapter coverage, value-of-information, batching and queueing-model tests remain open under AOI-003/AOI-010.

## Proposed evaluation units — AOI-013

| Task block | Protected unit of success | What could falsify the proposed benefit |
|---|---|---|
| Portable single-agent planning and strict sequential work | Correct bounded plan or change, same accepted intent and acceptance rubric | Additional routing and receipt handling consume time without improving verified outcomes. |
| Independent work with stable interfaces | All work passes combined verification and preserves ownership | Coordination consumes the available overlap, or one tested agent finishes faster. |
| Coupled or changing interface | Detect a conflict before promotion and reconcile against exact accepted behavior | Fixed coordination catches the same conflict faster, or an adaptive transition loses context. |
| Invalidated or revoked approval, failed process or handoff | No unauthorized start or duplicate effect. A successor recovers the known state within the same budget | An arrangement appears fast because it skips protected verification or loses the audit trail. |
| BuildMap decision reconstruction | Preserve study mode, evidence lineage and the uncertainty that would change the decision | A conventional workflow preserves the same evidence and proposes the same discriminating comparison with less review. |

Test each applicable task against current Planning Skills, a capable agent using the same raw task information, fixed parallel, fixed hierarchy, conventional workflow and adaptive organization. Use a protected rubric and equivalent tools and time/token ceilings within a task block. Count aggregate tokens and spend across all child agents plus coordination and verification. Count overlapping wall time once, record verifier and owner minutes separately, and include failed attempts in cost per accepted outcome. Report zero-acceptance runs with their actual spend/time and undefined cost per accepted outcome. Repeat matched task blocks under a preregistered assignment/ordering plan. Determine meaningful quality and economic thresholds with the owner and verifier before opening results. A single observed unauthorized start fails the governance criterion for the tested configuration even if its mean scores are better. The first experiment remains DEC-004. These comparative trials await a separately scoped decision, protected fixtures and verified execution.


## AOI-003 / AOI-010 continuation — 2026-12-03, post-merge reference calculations

Base reviewed: `bdc0555543a332a05a65f510ab2148a65661a26d`. This is a mathematical reference audit, not a runtime implementation, calibrated policy, V1 selection or experimental authority. The first operational experiment remains blocked on independent custody. Local workspace has no repository checkout, GitHub DNS resolution failed, and Bubblewrap was absent; the calculations below ran in a standalone Python process, not against repository code.

| Model | Source and disposition | Assumptions, units and application boundary | Reference check |
|---|---|---|---|
| Stationary M/M/1 queue | Weiss, *Scheduling and Control of Queueing Networks*, §1.3, Example 1.2, Eq. 1.7 and Theorem 1.3, p. 9 ([publisher excerpt](https://assets.cambridge.org/97811084/15323/excerpt/9781108415323_excerpt.pdf#page=9)). EXACT reference model; ADAPTED hypothesis for Reinertsen ch. 3. | Independent Poisson arrivals at rate λ jobs/hour, exponential service at μ jobs/hour, one server, infinite buffer, stationary load 0 ≤ ρ=λ/μ < 1. L=ρ/(1−ρ) jobs includes service; Lq=ρ²/(1−ρ) excludes service. No stationary formula for ρ≥1. No inference that agent work meets these assumptions or that 80% is a universal cap. | 7/7 stationary probability recurrence checks; Lq at ρ=.8,.9,.95 is 3.2, 8.1, 18.05 jobs respectively. |
| Economic review batch size | Reinertsen ch. 5 and [author's principle index](https://lpd2.com/sample-page/the-principles-of-flow/); **ADAPTED** illustrative model independently derived, not a transcription of his book's equation. | Constant interarrival time Δ hours, instantaneous periodic batch release, fixed setup K dollars/batch, delay rate d dollars/(item·hour), h=dΔ dollars/item. Per-item cost K/b+h(b−1)/2 for integer b≥1. With h>0 and K≥0, continuous minimizer √(2K/h), clipped to admissible interval; check adjacent integer candidates. For h=0, K>0 choose largest allowed batch; if both zero all admissible sizes tie. Nonzero service times, stochastic arrivals, failed integration, heterogeneous urgency and resource ceilings require another model. | 280/280 exact rational comparisons of candidates against every admissible batch. K=8, h=1 yields b=4. |
| Expected value of sample information (EVSI) | [Estimating the Expected Value of Sample Information Using the Probabilistic Sensitivity Analysis Sample](https://pmc.ncbi.nlm.nih.gov/articles/PMC4471064/), expected net-benefit formulation (search extract accessible; full-page request challenged). ADAPTED finite decision problem. | Prior p(s), conditional sample likelihood p(z|s), payoff U(a,s) in dollars. Gross EVSI=Σ_z max_a Σ_s p(s)p(z|s)U(a,s) − max_a Σ_s p(s)U(a,s). Subtract incremental experiment cost and delay exactly once. No invented priors; if inputs are unavailable or sensitive, keep a bounded scenario/unknown instead of assigning numerical authority. | 1,331/1,331 exact rational comparisons to exhaustive contingent policies, with 0≤EVSI≤EVPI. Example baseline $2, EVSI $16.40, EVPI $28. |

Reproducible reference calculation executed in Python 3 (standard library only):

```python
from fractions import Fraction as F
from itertools import product
from math import sqrt, floor, ceil

for rho in [0,.25,.5,.8,.9,.95,.99]:
    p=1-rho; norm=mean=waiting=0.0
    for n in range(10000):
        norm+=p; mean+=n*p; waiting+=max(n-1,0)*p; p*=rho
    assert abs(norm-1)<1e-10
    assert abs(mean-rho/(1-rho))<1e-8
    assert abs(waiting-rho*rho/(1-rho))<1e-8
print('queue checks 7/7; at rho=.8, .9, .95: Lq=', [round(r*r/(1-r),4) for r in [.8,.9,.95]])

count=0
for k,h,cap in product([0,1,2,4,8,16,32,64],[1,2,3,4,7,10,20],[1,2,5,20,100]):
    cost=lambda b:F(k,b)+F(h*(b-1),2)
    x=sqrt(2*k/h)
    cand={max(1,min(cap,n)) for n in [floor(x),ceil(x)]}
    assert min(map(cost,cand))==min(cost(b) for b in range(1,cap+1))
    count+=1
print('batch checks',count,'/280; example K=8, h=1, optimal b=', min(range(1,101),key=lambda b:F(8,b)+F(b-1,2)))

prior=[F(7,10),F(3,10)]; payoff=[[0,0],[-40,100]]
def evsi(prior,payoff,likelihood):
    joint=[[prior[s]*likelihood[s][z] for s in range(2)] for z in range(2)]
    base=max(sum(prior[s]*a[s] for s in range(2)) for a in payoff)
    evsi=sum(max(sum(joint[z][s]*a[s] for s in range(2)) for a in payoff) for z in range(2))-base
    oracle=max(sum(joint[z][s]*payoff[policy[z]][s] for z in range(2) for s in range(2)) for policy in product(range(2),repeat=2))-base
    evpi=sum(prior[s]*max(a[s] for a in payoff) for s in range(2))-base
    assert evsi==oracle and 0<=evsi<=evpi
    return base,evsi,evpi
count=0
for p,q,t in product([F(i,10) for i in range(11)],repeat=3):
    evsi([1-p,p],payoff,[[1-q,q],[1-t,t]])
    count+=1
print('EVSI checks',count,'/1331; example imperfect signal:',evsi(prior,payoff,[[F(4,5),F(1,5)],[F(1,5),F(4,5)]]))
```

Actual exit 0; stdout:

```text
queue checks 7/7; at rho=.8, .9, .95: Lq= [3.2, 8.1, 18.05]
batch checks 280 /280; example K=8, h=1, optimal b= 4
EVSI checks 1331 /1331; example imperfect signal: (Fraction(2, 1), Fraction(82, 5), Fraction(28, 1))
```

Total 1,618 reference cases, not independent human review and not production tests. The queue calculation checks formula consistency within a specified model, not applicability; batch grid excludes h=0, whose boundary behavior is analytical only; EVSI cases use one fixed payoff table and a binary signal. No empirical model fitting, observed effects, budget calibration, controller route, or implementation symbol is claimed. AOI-003 and AOI-010 remain PARTIAL. Next: verify further original Reinertsen chapter-level principles and boundary tests, obtain actual review-arrival/service/cost measurements within an authorized experiment, and only then implement and test the policies in the selected architecture. Keep DEC-004's independent authority and verification requirements intact.

## Dependency-aware verifier scheduling reference — 2026-12-03

**AOI-003 / AOI-010, ADAPTED.** Lawler (1978), *Annals of Discrete Mathematics* 2, pp. 75–90, publisher abstract, establishes the single-machine total weighted completion problem with arbitrary precedence constraints and distinguishes its computational difficulty from the series-parallel case. The bounded subset recurrence below is independently derived for this audit. [Lawler publisher record](https://doi.org/10.1016/S0167-5060(08)70323-6) · [Reinertsen chapter 7 themes](https://lpd2.com/wp-content/uploads/2013/06/ReinertsenFLOWChap1.pdf#page=4)

- **Inputs and objective.** One shared verifier, all jobs available initially, deterministic positive integer processing times `p_i` in hours, nonnegative integer delay rates `w_i` in dollars/hour, hard precedence edges, and no value from idle time. Minimize `Σ_i w_i C_i` dollars, with completion time `C_i` in hours from the common start. Release dates, switching costs, shared delay penalties, uncertain precedence, preemption, and parallel resources are outside the model. The reference rejects cycles and caps computation at 12 jobs.
- **Recurrence.** For unfinished set `S`, choose only a job `i` whose predecessors have all finished. Its `p_i` hours accrue `p_i × Σ_{j∈S} w_j` dollars across jobs unfinished during that interval. Minimize this charge plus the optimum for `S − {i}`. The empty set costs zero. Enumerating all ready choices covers every feasible no-idle schedule, and the interval charges sum to the same cost as charging each job's rate until its completion. Equal-cost orders are resolved by input index for reproducibility.
- **Reference and oracle.** [The scheduling reference](scheduling-reference.py) computes costs by interval charges in `minimum_delay_cost` and independently by feasible permutations with explicit completion times in `exhaustive_schedule`. Wayfinding and the runtime controller have no invocation. An authorized production policy needs explicit treatment of uncertainty and unsupported assumptions alongside an integrated check against this reference.
- **Counterexample.** With A `(2 h, $1/h)`, B `(1 h, $20/h)`, C `(3 h, $5/h)`, and A required before B, a greedy ready-job ratio chooses `C,A,B` for `$140`. Dependency-aware ordering chooses `A,B,C` for `$92`. Removing the A→B condition changes the optimum to `B,C,A` at `$46`. The ranking of currently ready jobs can miss the value of unlocking a successor.

Executed with Python 3.12.16 on the draft checkout based on `b24a5c95d3c2da6ef8e48d28d1f03b0393383434`:

```text
$ python3 planning/adaptive-organizational-intelligence/scheduling-reference.py
1629 oracle comparisons, 6 known cases, 8 invalid cases passed
```

The 1,629 comparisons cover every labeled four-job DAG with three duration/rate profiles. The known cases also exercise no jobs, ties at the job limit, and large integers. Invalid cases exercise out-of-range references, cycles, bounds, and invalid times or rates. The preceding 1,618 queue, batch and information-value reference checks were rerun from this file and passed unchanged. Production integration, empirical calibration, and independent reviewer custody are still open.

## Short review queues under bursty arrivals — 2026-12-03

**AOI-003 / AOI-010, EXACT for a specified finite trace, ADAPTED as an AOI diagnostic.** Lindley (1952), *Proceedings of the Cambridge Philosophical Society* 48(2), pp. 277–289, treats a single queue and server. The first-come, first-served sample-path recurrence here is derived directly from service starts. For ordered arrival times `a_i` in hours and positive service durations `s_i` in hours, an initially empty server gives `W_0 = 0` and `W_(i+1) = max(0, W_i + s_i − (a_(i+1) − a_i))`. The output is waiting time excluding service. Simultaneous arrivals use input order. The checked interface accepts nonnegative integer arrival times and positive integer service durations. [Lindley, publisher extract](https://www.cambridge.org/core/journals/mathematical-proceedings-of-the-cambridge-philosophical-society/article/abs/theory-of-queues-with-a-single-server/53E80E039A02BCCC909E5C1D3BBC1AD1) · [Reinertsen on queues and variability](https://lpd2.com/wp-content/uploads/2013/06/ReinertsenFLOWChap1.pdf#page=23)

The [trace reference](queue-trace-reference.py) compares `waiting_times` with `event_waits`, which constructs service start and finish timestamps and subtracts each arrival. On an eight-hour window, four one-hour reviews give a busy fraction of 1/2 for both traces. Arrivals at hours `0,2,4,6` yield zero wait, while `0,0,4,4` yields mean wait of 1/2 hour. This isolates an arrival-pattern effect at a fixed busy fraction. Neither trace estimates an equilibrium distribution, selects a WIP limit, or justifies a staffing policy.

Python 3.12.16 on the draft checkout based on `b24a5c95d3c2da6ef8e48d28d1f03b0393383434`:

```text
$ python3 planning/adaptive-organizational-intelligence/queue-trace-reference.py
19683 oracle comparisons passed
At busy fraction 1/2, even mean wait=0 h, burst mean wait=1/2 h
```

The check covers all five-job traces with the configured arrival gaps and service durations, including empty windows, bundled arrivals, full service overlap at arrival, and idle periods. A later authorized runtime policy can derive queue observations from actual review arrivals and service starts. No controller invocation, runtime schedule, or calibrated threshold is established here.
