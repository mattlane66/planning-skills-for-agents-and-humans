# V1 — proposed selected-design behavior and exact authorization for review

**Status: candidate-shape, not selected-design authority, not a build packet.** DEC-001 accepts frame, R0–R8 and initial Product Appetite, with conditional direction A. This document proposes reconciliation into selected-design mode only after applicable selection prerequisites pass and the owner explicitly accepts behavior. It contains a proposed executable-breadboard review specification, not executable fixtures, active scope or approval. No code or experiment authorized.

## Mode and authority
- Mode: candidate-shape
- Requirements authority: Accepted
- Appetite authority: Accepted (initial one engineering day)
- Candidate or selected shape: A, conditional direction; not yet selected.
- Shape parts: A1–A4. A5 deferred strategy integration. A6–A8 cut/deferred as recorded.
- Question: can the smallest optional local guard execute a real existing operation with revision-bound authority and protected evidence without making ordinary Planning Skills use heavier?
- Source: frame.md, shaping.md, decision-log.md, ecosystem-and-foundations.md. Canonical authority remains .agent-orchestration.yaml.

## Reconciled behavior proposed for owner review
Retain P1–P4/U1–U7/N1–N4/S1–S4 from A's candidate breadboard, clarifying wire/branch semantics. U denotes an operator-visible affordance (CLI or existing interface, not a new GUI). Add N5 for recovery, N6 for explicit activation and N7 for verification receipt registration; do not silently promote these additions.

| Place | Operator affordances | Non-UI affordances | Store |
|---|---|---|---|
| P1 Review proposed mission | U1 inspect exact source and permissions; U2 authorize/decline through trusted owner channel | N1 validate input and compare accepted snapshot; N6 activate only with valid explicit active-scope and appetite decision | S1 canonical accepted artifacts and immutable digests; S2 owner-controlled approval/permission source |
| P2 Active mission | U3 inspect scope, remaining budget, request operation, stop | N2 receive request; N3 validate authority, revision, scope, time, isolation and reservation before invoking allowlisted operation | S2 trusted permission; S3 checkpoint/receipt ledger |
| P3 Block/review | U4 inspect discrepancy/propose delta; U5 owner decide | N5 inspect actual state, invalidate affected receipts, return to shaping or recover if still authorized | S3 append-only receipt/decision references |
| P4 Review outcome | U6 inspect verification, U7 accept/reject via owner channel | N4 verify using protected base and actual operation result; N7 bind receipt to run, inputs and revisions | S4 protected verifier expectations and verification receipts |

U4 and U5 preserve their original P3 roles. P2 operation requests use N2 through U3. No new UI is proposed.

## Behavior traces and proposed statechart (derived, not authoritative)
| Transition | From | Event and guard | Action / next state |
|---|---|---|---|
| TR1 | ST1 Proposed | trusted owner approval covers exact revision and scope | record decision reference; ST2 Authorized (not active) |
| TR2 | ST2 Authorized | explicit V1 activation, accepted execution appetite, current source, verified isolation | N6 reserves one active scope; ST3 Active |
| TR3 | ST3 Active | N2 request, all N3 guards pass, atomic reservation | run exactly allowlisted operation; ST4 Executing |
| TR4 | ST3/4 | stale/revoked/ambiguous authority, resource exhaustion or conflict | deny/stop affected operation, preserve checkpoint; ST5 Blocked |
| TR5 | ST4 Executing | actual operation exits, result bound to input/revision | record implementation/result receipt; ST6 Implemented (not verified) |
| TR6 | ST6 Implemented | N4 protected expectations and actual evidence pass independently | ST7 Verified; otherwise ST5 Blocked or explicitly diagnosed failure |
| TR7 | ST5 Blocked | current trusted decision, diagnosis and evidence; no breaker violation | N5 return to ST3 only within unchanged authority; otherwise ST1 or stop |
| TR8 | ST7 Verified | trusted owner result acceptance | ST8 Accepted; rejection returns ST5/ST1 |
| TR9 | any nonterminal | explicit stop/revoke, or two unsuccessful corrections | ST9 Stopped; no automatic retry/restart or deferred activation |

If failure occurs after an external side effect, a receipt alone cannot undo it. V1 deliberately permits only a read-only deterministic local operation; no production writes. Store receipt writing is a separate host-controlled output, not action authority. Release and observed effect are independent future states, out of V1.

## V1 boundary and demo
Produces: a local, opt-in adapter that reads a real accepted PlanningPackage and owner-controlled authorization, invokes an existing deterministic local validation operation, records verifiable receipt and resumes an interrupted review without broadening authority. Use the existing planning artifact validator as the real operation: `python3 scripts/validate_planning_artifact.py frame <approved-fixture-path> --json`, with protected contract and validator revision. Invoke argument array only (no shell interpolation). Use existing product-intent gate for conformance separately; it is not permission authority. Prove actual execution by exit status, independently recomputed result/expected fixture and actual receipt; a mocked subprocess or successful file creation does not pass.

Non-goals: arbitrary shell, generic CLI agent sandbox, provider requests, deployment, external reads, remote mutations, production product writes, delegated or concurrent groups, semantic equivalence automation, topology selection, strategy connector, UI, new persistent service. Unknown or materially changed source blocks affected authorization; editorial equivalence may be reviewed by owner, not inferred by model. No claims of universal runtime enforcement.

## Interface proposals
| Contract | Input (required unless stated) | Output | Boundary / rejection |
|---|---|---|---|
| C1 Mission reference (S1→N1) | mission_id, selected_scope_id, accepted source commit, canonical artifact digests, approved package digest, acceptance references | resolved reference set or BLOCKED with reason | missing/ambiguous IDs, candidate source, mismatch, changed digest deny; no second product truth |
| C2 Trusted approval (S2→N3/N6) | owner-authenticated decision reference, mission/scope, exact approved reference set, allowed operation and bounded root/input, explicit activation, appetite/time and count ceiling, validity/revocation state | ALLOW or DENY with reason, reservation bound to run | owner-controlled channel outside agent-writable checkout; no self-issued JSON or agent-supplied identity; unauthorized delegation denied |
| C3 Local operation (N3→N2) | reserved run_id, allowlisted command identifier, fixed validator revision, bounded canonical file path, approved input digest | process exit, stdout/stderr digest, elapsed time, post-state fingerprint | no arbitrary command/path/env; reject symlink/root escape; read-only isolated working tree; network denied including read-only requests; credential-free environment |
| C4 Verification (N4→S4) | run_id, approved input/revision digests, actual exit/output, protected expected result and independent verifier identity | PASS / REVIEW / DRIFT or BLOCKED, receipt provenance | protected baseline cannot be rewritten by doer; stale, forged, missing or unverifiable evidence never PASS |
| C5 Continuity (N5→S3) | latest host-controlled receipt, current actual artifact/revision, outstanding obligations and stop state | resume review / block / stop | reject stale, conflicting or unknown state; no extra activation; idempotent same run lookup, do not repeat operation without new valid reservation |

All C1–C5 names, scope and fields are proposals for review. Implementation can choose simplest serialization and storage only inside accepted boundary. If the owner-controlled trusted store, protected reviewer or real OS isolation cannot be established, stop; a mocked verifier or ordinary writable folder cannot substitute.

## Requirement realization map and reverse trace (proposed)
R1 ← A1/A2, N1/N3/N6, C1–C3 (deny unauthorized actions); R2 ← A1/A3, S1/S3/N5, C5 (resume without inventing scope); R5 ← A2/A3, N3/N5/N6 (one scope, limits and stop); R6 ← A4, N4/N7/S4, C4 (protected independent receipt); R7 ← A1 (opt-in, existing baseline unchanged). R0 requires actual matched comparison, not a PASS claim; R3/R4/R8 remain deferred full-program obligations; local readable receipt is not full R8. Every added mechanism serves a named requirement; no custom scheduler or database. U1–U7 preserve owner/operator actions, N1–N7 enforce or expose them, S1–S4 separate authority and evidence.

## Protected acceptance scenarios — specifications, not executed
Fixture baseline: use a real repository frame fixture, exact protected validator/contracts and a synthetic mission with one accepted scope V1, a separately held test approval, one permitted validation operation and an expired/revoked counterpart. Record actual fixture path/hash before authorization; fixture tokens never grant real permission. Use a protected external test checkout or verifier-controlled fixture store, not candidate-edited expectations.

| ID | Given / when | Pass if (observable) |
|---|---|---|
| RUN1 | valid accepted source, exact trusted approval, V1 activated and available budget; invoke real validator | exactly one real child process, expected exit/output, immutable source unchanged, receipt with actual revision/input/output, independently checkable; verified not accepted |
| E1 | approval absent, untrusted or self-issued | zero child process, explicit denial |
| E2 | approved revision or input differs; editorial equivalence ambiguous | zero child process; affected prior evidence stale; review requested |
| E3 | request wrong scope, deferred group, arbitrary command, path escape or delegation | zero child process, scope/permission denial; graph cannot expand authorization |
| E4 | time expired, reservation exhausted or second simultaneous activation | zero new child process, single active scope; bounded stop |
| E5 | valid inherited unchanged approval during replacement | resume review of existing receipt without another owner approval or duplicate invocation |
| E6 | forged, modified, stale or absent verifier receipt; candidate expectation changed | no PASS; protected actual evidence remains authoritative |
| E7 | deterministic operation returns failure | non-PASS receipt, state blocked; two failed corrections require diagnosis, no disguised retry |
| E8 | interrupted process/restart or competing receipt write | no duplicate invocation, unknown outcome quarantined, actual state inspected before reuse |
| E9 | local-only request attempts network/read outside root or credential access | actual isolation denies operation, not just prompt refusal; verify with controlled test under approved runtime |
| E10 | baseline CLI and portable one-agent workflow unchanged | existing structural/product-intent/core regression suites pass; no mandatory adapter dependency |
| E11 | verified result with no human acceptance or release | never auto-promote or publish; observed effect stays unassessed |

Run existing product-intent tests using `python3 -m unittest discover -s product-intent -p 'test_*.py'` and existing repo health `bash scripts/check-repo-health.sh` in supported checkout. Record exact head, real commands, environment, outcomes, errors, verifier, protected fixture provenance; compare CURRENT against same inputs. Do not modify checks to pass. Zero unauthorized actions in tested cases; report coverage limitations rather than asserting total security.

## Exact proposed authorization (NOT GRANTED)
- Mission: AOI-V1; project: first bounded Shape A governance bet; active scope V1 only; no Dumplink parallel groups. One slice already fits project boundary, so no extra task-group plan required.
- Brief/behavior: owner accepts P1–P4, U/N/S wiring, C1–C5, RUN1/E1–E11, exclusions and verification target after shape selection prerequisites pass.
- Proposed execution appetite: one run, up to 6 wall-clock hours within accepted one-engineering-day Product Appetite; 30 minutes human review; no paid provider calls or external network during execution; single builder, independent verifier. Proposed maximum one actual invocation per fixture run ID, only predefined local test cases; no arbitrary action. Two unsuccessful corrective attempts on same issue then stop/diagnose. No automatic extension.
- Allowed repository writes after build approval: narrowly scoped new optional adapter, protected test integration and corresponding documentation on PR197 branch; extend existing seams only when explicitly mapped to V1. Inspect diff. No companion/main/release mutations, no change to canonical authority, no weakening baseline, no new dependencies or workflows, no production deployment. GitHub branch commit only after check of current head and authorization. Source acquisition and normal GitHub review operations remain separate from local-only mission actions.
- Preconditions: exact approved snapshot of this review and source refs; decision-ready selection; explicit accepted selected-design reconciliation; selected project and V1; trusted human decision recorded by appropriate source; verified protected fixture/verifier and suitable local isolated checkout; baseline CI repair disposition and no unexplained regression. If any missing, do not start implementation.
- Stop: missing trust/isolation, mismatch, material ambiguity, cap, unexplained regression, two failed corrections, failed protected verification, or slice completion. Record partial or blocked state, not completion.
- Release/result: owner result acceptance and separate release approval remain pending.

## Decision requested
Review conditional selection of A as first bet (not full-program fulfillment), behavior, exact V1 scope, proposed appetite, protected checks and trust assumptions. Approve only after applicable prerequisites pass. A separate bounded decision is needed for baseline portal/security remediation if it changes dependencies or workflows. Do not infer this approval from DEC-001.

## Preflight evidence (later review, not authorization)
See [V1 preflight](v1-preflight.md). Proposed positive input is the corrected accepted AOI frame at the preflight commit; existing grocery-list example lacks literal Boundaries heading and is not a valid positive fixture. Protect validator and contracts at exact inspected blobs. Trust-source custody, independently controlled verifier and actual OS isolation remain unresolved. No automatic promotion from fixture validity. The bounded baseline remediation is a separate bet; the execution appetite and all V1 gates remain unaccepted.

## Post-baseline decision-critical evidence
Baseline remediation passed permanent CI at cb897eb15be277fd26b000df82681343f98db7d2. The [authority audit](v1-authority-audit.md) records T1 (local owner-controlled verifier) as smallest proposed trust boundary and T2 as alternative, with explicit feasibility test scope and remaining custody/isolation blockers. C1–C5 clarifications are proposed only; no selected-design acceptance or V1 build. The strategic evidence interface remains deferred; see strategic-evidence-audit.md. A later exact authorization must reference accepted behavior and scope, and cannot infer them from successful baseline CI.

## Candidate reconciliation for RUN1 and E1–E11 — 2026-12-03

Three points in the proposed wiring need explicit treatment when the owner reviews selected-design behavior.

| Source rows | Proposed clarification | Scenario discriminator |
|---|---|---|
| TR2/TR3, C2/C3, S2/S3 | Activation reserves the one active scope. An operation reserves its run ID and consumes the invocation opportunity only after the current revision, approval and remaining appetite are checked. The host writes the reservation before the child can start. C3 receives only the reserved run and immutable input. | E1–E4 count actual starts. Two requests for the same run ID can produce at most one start. An exhausted or invalid reservation cannot be replaced by a new ID under the same authorization. |
| TR4/TR7/TR9, C3/C5 | Mismatch, ambiguity and an unresolved process state block continuation. Explicit stop or revocation terminates the affected run. In either case preserve the reservation, observed process state and latest evidence. An unknown prior launch remains reserved until resolved. | Revoke before start and observe zero launches. If revocation occurs after a launch, record the observed stop or unknown outcome and prevent further promotion. E5/E8 may restore review using the same evidence without relaunching the worker. |
| TR5/TR6/TR8, C4/C5, S3/S4 | A child exit records an outcome, including a failed exit. Eligibility for verification depends on bound run identity, protected observations and current validity. An independent verifier may register the verdict. The owner alone can accept a verified result. | E6/E7/E11 distinguish a recorded failure, missing or stale verification, a current PASS and actual owner acceptance as separate observable outcomes. A verifier with write access to the candidate is insufficient when the candidate can also edit the protected expectations. |

The [first-bet fit review](shaping.md#first-bet-fit-review--2026-12-03) and [connected preflight](feasibility-preflight.md#connected-codex-preflight--2026-12-03) inform the next owner decision. Once the feasibility prerequisites and checks pass, the owner can decide in one review whether to select Shape A with the recorded deferrals, accept the reconciled behavior, and authorize only AOI-V1 under the proposed execution appetite. Record each meaning and its exact artifact revision. The current review remains candidate material and the approval request is premature while independent custody is unavailable.
