---
planning: true
shaping: true
artifact_type: shaping
status: draft
source_of_truth: true
---

# Adaptive Organizational Intelligence — working shaping

Frame: [accepted frame](frame.md). Requirements and initial Product Appetite accepted in DEC-001; candidate-specific fit claims remain provisional. The comparison is design reasoning, not implementation or empirical success; unknown is ❌. Existing authority order remains in .agent-orchestration.yaml.

## Working mode
- Profile: collaborative; strict existing promotion and build gates preserved.
- Current move: fit and candidate-detail preparation, no implementation.
- Frame authority: Accepted under [DEC-001](decision-log.md).

## Requirements
- Authority: Accepted
- Exact meanings from the approved frame (no edits to requirement substance).

| ID | Requirement | Authority | Initial-bet coverage |
|---|---|---|---|
| R0 | verified value relative to the simplest baseline | Accepted | compare against CURRENT; effectiveness unproven |
| R1 | human-authorized scope and authority cannot silently expand | Accepted | V1 protect |
| R2 | persistent, revision-aware intent and evidence survive handoff | Accepted | V1 bounded checkpoint |
| R3 | strategic evidence can inform proposed decisions without accepting itself | Accepted | deferred integration |
| R4 | organization fits dependencies and adjusts only with evidence of benefit | Accepted | no adaptation in first bet |
| R5 | bounded resources, WIP and failure recovery | Accepted | V1 local bounded controls; broader recovery deferred |
| R6 | independently checkable integration, effects distinguished from verification | Accepted | V1 protect |
| R7 | portable one-agent use without additional required runtime | Accepted | V1 protect |
| R8 | inspectable artifact-first operator experience | Accepted | inspectable local receipt only; UI deferred |

Coverage columns are proposed first-bet allocation, not new requirement priorities or acceptance of missing full-program fit.

## Appetite
- Authority: Accepted (DEC-001)
- Time budget: one engineering day for the initial bet.
- Team shape: one builder, separate verifier if available; independent verification remains a gate.
- Review point: bounded V1 demonstration, 30 minutes human review allocation.
- Cut line: strategy integration, multi-agent routing, economic optimizer, new UI.
- No additional paid provider spending.
- Must resolve before build: trusted authority input, isolation and protected verification, existing CI failure path, actual revision and scope.
- Execution appetite remains separate and proposed in v1-review.md. Do not extend automatically.


## Shapes
CURRENT: existing skills and one agent, optional derived execution graph and product-intent gate; no new runtime. A: extend portable contracts and add an optional deterministic single-scope authority/receipt adapter; human and one agent remain the default. B: fixed centralized dispatcher with workers and deterministic policy enforcement. C: fixed decentralized peer mesh, with scoped permissions and shared contracts. D: adaptive runtime using A as substrate, choosing from single, fixed and temporary organizations when evidence warrants. E: external workflow engine adapter with existing skills, no custom orchestration engine. Shape A is conditionally preferred for detailing; selection not yet promoted. B/C/D/E require proof of compatibility and economics. D is a possible later evolution, not a commitment.

## Fit check
- Authority: Working (accepted judging inputs; unresolved candidate evidence)
- Evaluation altitude: design conformance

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

## Reverse fit check
Candidate A, first bounded investigation.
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

## Execution appetite proposal (not accepted)
Product bet and cuts are accepted above. Execution appetite proposal: one bounded implementation run, no paid calls or new credentials; protect existing method, valid-authority happy path and negative cases; stop for unexplained regressions, two failed corrective attempts, missing prerequisites or time cap. Proposed human review attention 30 minutes. Exact run time and machine ceiling must be accepted by the owner; no commitment inferred.

## Decision
- Status: conditional; selection prerequisite not yet passed.
- Conditional direction: A for further detailing, DEC-001.
- CURRENT remains baseline; B, C, D and E are not selected, not permanently rejected.
- Full-program R0/R4/R8 remain unfulfilled; no silent reduction in accepted requirements. A is a deliberately bounded first bet, not a complete solution. See v1-review.md for candidate evidence and remaining selection/activation decisions.
- Do not select, reconcile, activate or implement from this document.

## First-bet fit review — 2026-12-03

The original comparison covers whole candidate architectures. This check compares only the proposed first bet with CURRENT, against the same Accepted R0–R8 and Product Appetite. Fit is a design judgment. A required operating condition that has yet to be demonstrated is scored ❌. Existing local regression passes support R7 and protect the baseline. They are insufficient to establish the other V1 guarantees.

| Requirement | CURRENT | A within V1 | Decision evidence or unresolved condition |
|---|:---:|:---:|---|
| R0 | ❌ | ❌ | Both need a common assessment protocol. Measure whether A prevents a consequential failure CURRENT misses and what the check costs to operate. |
| R1 | ❌ | ❌ | A1/A2 address revision and scope, but F-P1/F-P2 still prevent an actual source-to-run trust boundary. |
| R2 | ❌ | ✅ | A1/A3 give a coherent design for a versioned, inspectable checkpoint and review handoff for one action. Existing intent is referenced by exact snapshot. E5/E8 are required for realized conformance. |
| R3 | ❌ | ❌ | Proposal-level integration is deferred. The companion audit shows real inputs for a later slice. |
| R4 | ❌ | ❌ | One active group is deliberate. No organization selection or adaptation in this bet. |
| R5 | ❌ | ❌ | The candidate has a single atomic reservation and stop time. The owner-controlled runtime must still demonstrate the limits and protected recovery. |
| R6 | ❌ | ❌ | Current test infrastructure remains available. A4 depends on an independently controlled verifier and actual child observation, F-P3. |
| R7 | ✅ | ✅ | The adapter is an optional entry point. The current planning and intent interfaces can be used without it. E10 protects that claim in build. |
| R8 | ❌ | ❌ | A receipt helps inspect the outcome of an action. Full artifact-first navigation remains deferred. |

Rotated Fit Check for the first bet. Marks denote the part's purpose, which is a different question from whether the requirement currently passes.

| Part | R0 | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 | Smallest mechanism |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|---|
| A1 | | ✅ | ✅ | | | | | ✅ | | Reference the canonical PlanningPackage and exact artifacts. |
| A2 | | ✅ | | | | ✅ | | | | Host-owned decision lookup and guarded local execution. |
| A3 | | | ✅ | | | ✅ | ✅ | | | | Keep a durable reservation and receipt that a successor can inspect. |
| A4 | | ✅ | | | | | ✅ | | | Obtain an independent verdict against protected acceptance. |

C2 owns reservation creation, C5 owns continuity across restarts, and C4 owns verification. The same run ID links these responsibilities. Keep checkpoint evidence distinct from owner result acceptance. A5/A8 remain deferred, with A6/A7 outside the initial cut line.

Within the accepted one-engineering-day bet, CURRENT is available immediately and is the comparison baseline. Shape A fits only if the existing validator and local isolation can be reused with externally controlled custody. If preparing that boundary requires new infrastructure or consumes the bet, stop for a new decision. An external workflow engine still needs independently controlled authority and verification for this operation. Fixed dispatch, peer coordination and adaptive topology introduce work without resolving the first-bet trust question. Protected verification remains a prerequisite even if the build would otherwise fit the time limit. See [F-P1–F-P4](feasibility-preflight.md) and [the candidate contract](v1-review.md).
