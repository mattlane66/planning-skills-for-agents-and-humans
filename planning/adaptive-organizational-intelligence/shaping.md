---
planning: true
shaping: true
artifact_type: shaping
status: draft
source_of_truth: true
---

# Adaptive Organizational Intelligence — working shaping

Frame: [working frame](frame.md). All inputs provisional. The comparison is design reasoning, not implementation or empirical success; unknown is ❌. Existing authority order remains in .agent-orchestration.yaml.

## Shapes
CURRENT: existing skills and one agent, optional derived execution graph and product-intent gate; no new runtime. A: extend portable contracts and add an optional deterministic single-scope authority/receipt adapter; human and one agent remain the default. B: fixed centralized dispatcher with workers and deterministic policy enforcement. C: fixed decentralized peer mesh, with scoped permissions and shared contracts. D: adaptive runtime using A as substrate, choosing from single, fixed and temporary organizations when evidence warrants. E: external workflow engine adapter with existing skills, no custom orchestration engine. No shape selected. B/C/D/E require proof of compatibility and economics. D is a possible later evolution, not a commitment.

## Working Fit Check — requirements × shapes

| Req | Working requirement | CURRENT | A | B | C | D | E |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|
| R0 | Incremental verified value over simplest baseline | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| R1 | Revision-bound authority and nonexpansion | ❌ | ✅ | ✅ | ❌ | ✅ | ❌ |
| R2 | Persistent intent/evidence survives handoff | ❌ | ✅ | ✅ | ✅ | ✅ | ❌ |
| R3 | Strategic evidence informs proposals without promotion | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| R4 | Dependency-aware organization and justified adjustment | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| R5 | Bounded resources, WIP and recovery | ❌ | ✅ | ✅ | ❌ | ✅ | ❌ |
| R6 | Independently checkable integration and distinct effects | ❌ | ✅ | ✅ | ❌ | ✅ | ❌ |
| R7 | Portable one-agent method remains usable | ✅ | ✅ | ❌ | ❌ | ✅ | ✅ |
| R8 | Artifact-first inspection without authority duplication | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |

A checkmark means the stated candidate contains a plausible mechanism, not that it exists or works. CURRENT already has partial R1/R2/R3/R5/R6/R8 capability; the full proposed requirement is not established. B/C fail R7 if required; making them optional turns them into a variant of A/D. E may be preferable if an existing engine supplies enforcement, persistence and recovery; no vendor selection or integration proof. R0 remains unknown for every shape. D's apparent breadth does not justify its complexity.

## Reverse Fit Check (candidate A, proposed first investigation)
| Part | Mechanism | Requirement | Disposition |
|---|---|---|---|
| A1 | Reference accepted planning artifacts and exact revisions; compile without rewriting them | R1 R2 R7 | retain for investigation |
| A2 | Trusted decision-source and permission adapter; deny missing/mismatched authorization | R1 R5 | retain |
| A3 | Optional single-active-scope checkpoint/event receipt and evidence invalidation | R2 R5 R6 | retain, reuse existing run logs where adequate |
| A4 | Protected fixture checks and independent reviewer boundary | R1 R6 | retain, reuse product-intent gate |
| A5 | Read-only research-to-strategy reference with evidence type and contradictions | R3 | separate candidate slice; not first authority build |
| A6 | Custom multi-agent scheduler | none unique for initial authority question | cut |
| A7 | New database/UI/product-truth artifact | no established necessity | cut |
| A8 | Economic scoring, topology switching | R0 R4 | defer until matched baseline warrants it |

Candidate A deliberately leaves R4 and R8 open, not accepted as complete. R0 cannot be proved by reverse fit. D adds topology selection, dependency/event routing, economic controller and inspection projection; each must earn its place through R4/R0/R8 and avoid duplicating A.

## Candidate breadboard (A; mode: candidate-shape, not selected-design)
| Place | Affordances | Store/wiring |
|---|---|---|
| P1 Review proposed mission | U1 inspect accepted source refs, U2 owner authorize or decline | S1 existing accepted artifacts; N1 validate identity/scope/revision; proposal never activates itself |
| P2 Active mission | U3 inspect scope, stop; N2 request bounded action | S2 trusted permission/approval source; N3 check current revision, scope and resource policy before action; denial routes P3 |
| P3 Block/review | U4 inspect discrepancy and propose delta; U5 owner decide | S3 append-only receipt/decision references; no action while affected gate invalid |
| P4 Review outcome | U6 inspect verification, U7 owner accept/reject | S4 protected expectations and actual receipts; N4 check evidence version and provenance; acceptance separate from release/effect |

Candidate state transitions: proposed → authorized only via trusted decision; authorized → active only via explicit activation and appetite; active → blocked on revision mismatch, permission failure or exhausted limit; blocked → active only with valid evidence/authority; active → implemented → verified only with appropriate receipts; verified → accepted only by owner. Rejection, revocation and supersession invalidate affected work; release and effect require separate evidence. Derived statechart is not authority.

## Cheap discriminating checks (desk reasoning only; no runnable experiment authorized)
- H1: More agents help when work is independent. Counterexample: two 5-minute tasks with a mandatory 6-minute integration step take 16 minutes sequentially if integration also required, versus 11 minutes parallel before coordination; parallel loses if extra coordination exceeds 5 minutes. With a strict serial dependency, parallel has no useful overlap. These are hypothetical durations, not measured performance.
- H2: A compiled dependency graph grants parallel execution. Rejected by the existing execution graph policy (max_active_groups: 1, explicit activation); unknown edges also prevent a claim of independence.
- H3: Approval metadata alone is sufficient. Rejected: product-intent gate requires protected base expectations and README explicitly says metadata is not authorization. An attacker can edit a candidate JSON approval; trusted source and runtime permission boundary needed.
- H4: Strategy needs a new central evidence database. Existing research, underwriting and simulation state contracts already separate evidence. First test references and provenance across their actual outputs; new storage only if a real continuity/integration failure requires it.
- H5: Dynamic control improves all tasks. Google Research's 2025 agent-scaling study reports architecture effects differ by task; not evidence for this repo. Test fixed and single-agent baselines first.
- H6: A single deterministic authority boundary is sufficient across runtimes. Unknown: check each adapter's actual enforcement of even read-only external calls before making a claim.

## Proposed vertical slice V1 (not activated)
One human, one agent, one selected scope: consume an existing accepted planning package, bind a trusted approval and appetite to the exact source revision, request a local operation, deny stale or excessive authority, record actual verification receipt, and expose an inspectable handoff. No external paid providers, deployment, new UI, autonomous topology changes or parallel active groups. No production authorization from fixture metadata. Verify against CURRENT with protected negative cases: missing/untrusted approval, stale revision, material change, attempted scope expansion, deferred scope, forged receipt, budget exhaustion, and valid inherited authorization. Run existing core regressions. Use independent verifier where available. This is a proposed slice boundary; selected-design detail, executable fixtures, context packet and Dumplink approval follow the applicable gates.

## Proposed appetite / cut line (not accepted)
Product bet: one small reviewable authority slice, proposed one engineering day with one builder and separate verifier if available; cut strategy integration, multi-agent routing, economic optimizer and UI. Execution appetite proposal: one bounded implementation run, no paid calls or new credentials; protect existing method, valid-authority happy path and negative cases; stop for unexplained regressions, two failed corrective attempts, missing prerequisites or time cap. Proposed human review attention 30 minutes. Exact run time and machine ceiling must be accepted by the owner; no commitment inferred.

## Next decision
Accept/revise the frame, Working R and product appetite; choose whether A is worth detailing or whether CURRENT/E is sufficient. Selection cannot precede accepted judging inputs. Then reconcile selected-design behavior, select project and active slice, approve execution appetite and authorize build. Do not select or activate from this document.
