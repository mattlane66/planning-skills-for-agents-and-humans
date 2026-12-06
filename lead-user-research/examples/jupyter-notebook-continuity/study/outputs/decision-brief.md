# Lead User Research — Decision Brief

## Decision

On the public record through May 31, 2023, did notebook execution continuity merit bounded follow-up research?

## Recommendation — INVESTIGATE

Run a bounded follow-up on recovery of useful run progress after client interruption. Include operator culling as a separate failure condition.

## Why

- The historical reports show that a process can keep running while its progress becomes invisible.
- Actual external logging use shows effort to retain progress, and the PyTorch account documents a tradeoff.
- A dated cull log and the independently sourced scheduled-work analog supply two distinct comparisons.

## Decisive evidence

- **[LU1](#lu1) — CANDIDATE** — Check training progress when the launching notebook page is gone. (Keras training user)
- **[LU2](#lu2) — CANDIDATE** — See progress for a long remote run after losing access to notebook output. (Remote PyTorch user)
- **[LU4](#lu4) — QUALIFIED** — Run notebooks without an interactive client and leave an output record for debugging and reuse. (Scheduled notebook platform team)

## Critical uncertainty

- Operational benefit for target users after accounting for setup, output fidelity and compute policy.
- Transfer from scheduled production notebooks to interactive remote work.

## Action now

### A1 — Reconstruct interruption events and compare recovery with actual workflows.

- **Owner:** Research lead with a notebook platform operator
- **Timebox:** Two weeks
- **Deliverable:** Three to five dated, privacy-safe event traces and a decision on whether to expand research.
- **Success condition:** Find a repeatable, consequential recovery gap in two unrelated target workflows and record what each workaround recovers at what cost.
- **Stop condition:** Stop or redefine the question if observed loss is confined to document saves or one operator setting, or if ordinary reconnect offers useful recovery with acceptable effort.
- **Decision at end:** Decide whether to run a STANDARD study or close the SCOUT; any product framing remains a separate human decision.

**Evidence to collect**

- At least two separately recruited long-running workflows and one managed-hub operator.
- For each event, identify browser state, kernel/server lifetime, saved edits, live output, durable artifacts, and whether the user reran or left the workflow.
- Record setup effort, missed output types, resource cost if observable, and a case where ordinary reconnect was enough.

## What would change this decision

- Escalate when the same recoverability gap and evidence of unusually strong benefit recur across independent target workflows.
- Stop or narrow the scope if dated traces separate into unrelated routine configuration or save problems.

## What the evidence supports

- Historical follow-up on continuity of inspectable remote work and a separate test case for server culling.
- Scheduled notebooks offer an advanced analog for external output artifacts.

## What the evidence does not support

- Prevalence, quantitative savings, changes in market demand, current Jupyter behavior, or a selected implementation.

## What could make us wrong

- External text logging can lose inline images.
- A developer reported moving tests away from notebooks. The cause is unspecified.
- An active terminal did not prevent one managed-server cull.

## Hypothesis challenge

- H1 — SURVIVED_CURRENT_TESTS — A live process can become invisible to the client without stopping. — The symptoms can occur with a running process in reported cases. Configuration and frequency remain unsettled.
- H2 — REJECTED — A process started in another terminal on the same hosted server is sufficient to avoid lost overnight run continuity. — The claim of sufficiency fails for the documented configuration. Other configurations remain open.
- H3 — WEAKENED — Durable text progress alone serves the complete run-continuity need for long remote notebooks. — Observed variants support partial value, but the narrow outputs and workflow exit rule out assuming full coverage.

## Observability / fieldwork gate

- O1 — TRACE_OBSERVABLE — Can a successful run continue without updated client output?
- O2 — PARTIALLY_OBSERVABLE — What do target users recover, and what is the net benefit after setup and compute cost? — Fieldwork: Reconstruct actual disconnect and cull events with independently recruited researchers and operators. Compare their original and adapted workflows.

## Discovery coverage

### Likely overrepresented

- Public power users and users with broken workflows
- English-language GitHub issue reporters
- Engineering teams publicizing their successful platform work

### Likely underrepresented

- People who did not file an issue
- Institutional and clinical research workflows using private support
- Users who changed tools without public follow-up

### Inaccessible / private areas

- Run histories
- Actual resource bills
- Private IT support and interview traces

### Corrective discovery

- Search alternate frontend and operator records for rivals
- Treat duplicate issue participation as a single actor episode
- Log a no-result search and exclude post-cutoff items

### Fieldwork referrals

- A remote training user, a notebook-dependent workflow that did not need a workaround, and a shared-hub operator with activity or culling logs

## Recommended next evidence

- A comparison based on actual event logs and primary user descriptions.

## Priority human review

- Audit the expected-benefit threshold for the PyTorch and Keras candidates.
- Review transfer boundaries and validate any proposed expansion before planning.

## Study execution

- Fixture type: NONE
- Run mode: SCOUT
- Current phase: H
- Study status: COMPLETE
- Execution level: DESK_RESEARCH
- Basis: none recorded

## Verification state

- Human review: NOT_REVIEWED
- Deterministic validation: PASSED
- Interpretation completion: NOT_STARTED
- Interpretive status: PROVISIONAL
- Model checklist: COMPLETED
- State fingerprint: sha256:8c37dbee7eb9fa22d660cbc63d218f5bd03f2f40eab62cec3096023b3143d714

## Decision evidence comparisons

### Which hypotheses have been challenged?

Distinct linked evidence records per hypothesis

| Record | Recorded status | Evidence for | Evidence against |
| --- | --- | --- | --- |
| H1 — A live process can become invisible to the client without stopping. | SURVIVED\_CURRENT\_TESTS | 3 (E1, E11, E7) | 0 |
| H2 — A process started in another terminal on the same hosted server is sufficient to avoid lost overnight run continuity. | REJECTED | 0 | 1 (E12) |
| H3 — Durable text progress alone serves the complete run-continuity need for long remote notebooks. | WEAKENED | 2 (E2, E3) | 2 (E4, E5) |

Counts show recorded references, not independent observations, causal strength, likelihood or confidence. A record may occur on both sides. Zero means none recorded in the visible links.

**Decision use:** Inspect contrary evidence and the recorded hypothesis status before choosing the next discriminating test.

## Evidence drill-down

### LU1

- Public label: Keras training user
- Status: CANDIDATE
- Trend: T1
- Emerging need: Check training progress when the launching notebook page is gone.
- Advancement indicator: An adopted callback writes external progress artifacts.
- LU1 rationale: It shifts visibility beyond the browser-bound baseline reported within the thread.
- LU1 evidence: [E1](#e1), [E2](#e2), [E3](#e3)
- Benefit signal: The actor reported adopting a workaround and later advocated ongoing output writes.
- LU2 rationale: The evidence establishes adoption and effort, but frequency, run stakes, and material benefit for this actor remain unclear.
- LU2 evidence: [E2](#e2), [E3](#e3), [E6](#e6)
- Qualification caveats: The same actor links the two issue threads.; Model weights and metrics are distinct artifacts.

### LU2

- Public label: Remote PyTorch user
- Status: CANDIDATE
- Trend: T1
- Emerging need: See progress for a long remote run after losing access to notebook output.
- Advancement indicator: A dual-output logger persists text outside the live notebook.
- LU1 rationale: It goes beyond dependence on the browser for text progress in the cited workflow.
- LU1 evidence: [E1](#e1), [E4](#e4)
- Benefit signal: The user called the interruption critical for long remote runs and accepted loss of inline images.
- LU2 rationale: This is a strong expected benefit and tradeoff signal, but magnitude, recurrence, and actual output recovery are unconfirmed.
- LU2 evidence: [E4](#e4)
- Qualification caveats: Partial text visibility, without evidence of complete recovery.; Exact posting day unavailable.; Same public thread as the Keras user.

### LU4

- Public label: Scheduled notebook platform team
- Status: QUALIFIED
- Trend: T1
- Emerging need: Run notebooks without an interactive client and leave an output record for debugging and reuse.
- Advancement indicator: A separately executed notebook writes durable, isolated output artifacts.
- LU1 rationale: The team built a workflow ahead of browser-bound progress and kept the notebook as a reusable input and output format.
- LU1 evidence: [E13](#e13)
- Benefit signal: Reported platform engineering investment, durable output use for debugging, and an ongoing migration involving 10,000 scheduled jobs.
- LU2 rationale: For the analog team, the scope of work and explicit engineering investment support unusually high expected operational benefit.
- LU2 evidence: [E13](#e13), [E14](#e14)
- Qualification caveats: Qualified for the advanced analog episode. Transfer to interactive notebook sessions is unresolved.; Team-authored source. The projected future volume is excluded.

#### E1

- Public summary: The client could stop showing output even though the run was reported still active.
- Evidence type: Public, bounded source observation
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Jupyter training output after tab closure](https://github.com/jupyter/jupyter/issues/83)
- Source coverage: PARTIAL
- Source ref: SRC1

#### E2

- Public summary: The user described applying a CSV progress callback to training.
- Evidence type: Public, bounded source observation
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Keras CSV progress workaround](https://github.com/jupyter/jupyter/issues/83#issuecomment-667314789)
- Source coverage: PARTIAL
- Source ref: SRC2

#### E3

- Public summary: The same actor advised saving a separate progress artifact after each training interval.
- Evidence type: Public, bounded source observation
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Keras CSV follow-up](https://github.com/jupyter/jupyter/issues/83#issuecomment-1450460626)
- Source coverage: PARTIAL
- Source ref: SRC3

#### E6

- Public summary: The workaround report links to the same discussion and does not identify which variant was used.
- Evidence type: Public, bounded source observation
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Remote running-cell updates and workflow change](https://github.com/jupyter/notebook/issues/4822)
- Source coverage: PARTIAL
- Source ref: SRC5

#### E4

- Public summary: The user used an external log to keep text progress accessible and gave up inline images.
- Evidence type: Public, bounded source observation
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [PyTorch progress and logger tradeoff](https://github.com/jupyter/jupyter/issues/83#issuecomment-671007933)
- Source coverage: PARTIAL
- Source ref: SRC4

#### E13

- Public summary: The scheduled platform used a separate runner and stored notebooks with outputs where users could inspect them.
- Evidence type: Public, bounded source observation
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Separately scheduled Notebook work](https://netflixtechblog.com/scheduling-notebooks-348e6c14cfd6)
- Source coverage: PARTIAL
- Source ref: SRC12

#### E14

- Public summary: The engineering account reports an ongoing platform migration and substantial workflow infrastructure.
- Evidence type: Public, bounded source observation
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Separately scheduled Notebook work](https://netflixtechblog.com/scheduling-notebooks-348e6c14cfd6)
- Source coverage: PARTIAL
- Source ref: SRC12
