# Lead User Research — Decision Brief

## Decision

Should BuildMap test shared task intent and dependency coordination, and for which workflow first?

## Recommendation — INVESTIGATE

Test a small shared intent and dependency check on paired, genuinely concurrent changes. Keep individual worktree management outside the first test.

## Why

- Existing worktree tools already handle many independent jobs.
- A reported clean merge still broke an assumption another isolated task depended on.
- Foremerge implements an adjacent approach. Compare it alongside ordinary worktrees plus CI before investing.

## Decisive evidence

- **[F1](#f1) — INFERRED** — Clear task boundaries, worktree isolation and ordinary workflow aids can be sufficient for separable work.
- **[F2](#f2) — INFERRED** — Ownership and semantic dependency costs can remain after basic isolation, with different mechanisms and remedies.
- **[F3](#f3) — INFERRED** — The initial testable opportunity is narrower than agent coordination in general.
- **[LU2](#lu2) — QUALIFIED** — Keep concurrent code changes attributable and recoverable across agent sessions. (Session checkpoint tool author)
- **[LU3](#lu3) — QUALIFIED** — Detect incompatible changes to shared behavior across separately isolated branches. (GPTree coordination tool team)
- **[LU4](#lu4) — QUALIFIED** — Break coordination stalls when many agents work on the same evolving project. (Autonomous browser research team)

## Critical uncertainty

- Incremental benefit versus existing guardrails and Foremerge.
- Frequency, prevented rework and willingness to adopt in small teams.

## Action now

### A1 — Observe paired real changes and compare intervention with existing tools.

- **Owner:** Product researcher plus participating engineering leads
- **Timebox:** Two weeks
- **Deliverable:** Six source-linked paired work episodes from at least three teams, with pre-merge alerts and outcomes.
- **Success condition:** At least two teams uncover an actionable dependency before implementation that the existing workflow missed at the same cutoff. Predefine acceptable review time and false-alert rates with participating teams.
- **Stop condition:** Existing workflows catch consequential overlaps at comparable effort, or the proposed step mainly generates false alerts.
- **Decision at end:** Decide whether to run a paid pilot or stop. No selection authority follows from this desk study.

**Evidence to collect**

- Intent, dependency and reviewer notes before editing
- Existing CI and worktree coverage
- Alert timing, prevented rework, false alerts, and adoption effort
- Comparator alert timestamp and precision recorded before showing proposed alerts

- **Crux:** Pre-edit declaration catches a consequential dependency earlier than the comparison workflow.
- **Observation:** Observe the same work pair using timestamped intent, interface and review artifacts.
- **Refuter:** Existing worktrees, CI and owners catch all comparable consequential overlaps before work is repeated.
- **Why this next:** High. It directly changes the first BuildMap wedge.
- **Cost:** Two weeks. Actual onboarding effort and spend unknown.
- **Feasibility:** Requires frequent genuinely concurrent work and willing engineering leads.
- **Permission:** Team approval for non-public records. No records requested yet.
- **If positive:** Try a narrow intent-check pilot in that workflow.
- **If negative:** Stop the intent wedge for those teams.
- **If ambiguous:** Review original records and separate independent and coupled task pairs before expanding.

## What would change this decision

- Choose a different wedge if most high-cost incidents concern checkout lifecycle or if existing tools cover the same intent flow.

## What the evidence supports

- A narrow comparative fieldwork test for shared behavior that crosses task boundaries.

## What the evidence does not support

- Population prevalence, causal product effect, enterprise demand, or customer willingness to pay.

## What could make us wrong

- Ordinary separated work is reported to go well.
- Same-file overlap frequently merged cleanly within one limited vendor retrospective.
- Mechanically enforced boundaries can reduce review burden without another product.

## Hypothesis challenge

- H1 — SURVIVED_CURRENT_TESTS — Independent tasks with ordinary worktree isolation often need little additional coordination. — A first-person independent-task case supports the narrow claim. The clean-merge event concerns coupled intent.
- H2 — SURVIVED_CURRENT_TESTS — A small set of meaningful intent and contract dependencies creates a need before change sets collide. — The claimed failure is concrete. Product differentiation and net benefit stay open.

## Observability / fieldwork gate

- O1 — TRACE_OBSERVABLE — How often did two tasks have incompatible assumptions before a merge and what did current tools surface? — Fieldwork: Collect timestamped task briefs, branch protection decisions, review comments and CI outcomes from real episodes.

## Discovery coverage

### Likely overrepresented

- Problem reporters, vendor-authored studies and commercially motivated launch posts.
- Advanced engineering users of chosen agent tools.

### Likely underrepresented

- Teams with few or no collisions, private enterprise incidents, non-engineering builders and conflicts across repositories.

### Inaccessible / private areas

- Unshared integration traces, internal budgets and actual decision rights.

### Corrective discovery

- Deliberate independent-task and architecture-guardrail comparators.
- Sampled original HN records beyond top ranked hits.

### Fieldwork referrals

- Recruit teams with concrete parallel changes and inspect before/after artifacts with permission.

### Discovery branch independence

- Status: INSUFFICIENT
- Rationale: GitHub reports, firsthand HN launches and engineering articles supply separate routes. Several launch and report records are the same origin.
- Branches: GitHub incidents; HN firsthand workarounds; engineering analogs; targeted semantic failure
- Shared visibility: GitHub and HN both select motivated public technical users.; Vendor case series share originating teams.
- Next actions: Seek private records and participants outside vendor launches, with permission.

## Recommended next evidence

- Compare with a strong existing-workflow baseline and the directly adjacent implementation.

## Priority human review

- Audit the three bounded qualification judgments and choose participating teams with independent deployment histories.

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
- Interpretation completion: COMPLETED
- Interpretive status: PROVISIONAL
- Model checklist: COMPLETED
- State fingerprint: sha256:d02de0595a07a845a1555242c0cf26eb51817d2eddd496145ecf27c6284388f8

## Working inferences and rivals

- H2 — The apparent need is ordinary test and dependency hygiene already handled by existing workflows.. Distinguish by observing Compare alert timing and actionable rework on the same paired tasks..

## Decision evidence comparisons

### Which hypotheses have been challenged?

Distinct linked evidence records per hypothesis

| Record | Recorded status | Evidence for | Evidence against |
| --- | --- | --- | --- |
| H1 — Independent tasks with ordinary worktree isolation often need little additional coordination. | SURVIVED\_CURRENT\_TESTS | 2 (E13, E4) | 0 |
| H2 — A small set of meaningful intent and contract dependencies creates a need before change sets collide. | SURVIVED\_CURRENT\_TESTS | 2 (E10, E11) | 1 (E12) |

Counts show recorded references, not independent observations, causal strength, likelihood or confidence. A record may occur on both sides. Zero means none recorded in the visible links.

**Decision use:** Inspect contrary evidence and the recorded hypothesis status before choosing the next discriminating test.

## Evidence drill-down

### F1

- Epistemic label: INFERRED
- Claim: Clear task boundaries, worktree isolation and ordinary workflow aids can be sufficient for separable work.
- Confidence rationale: Two first-person workflow descriptions and one team practice constrain scope.
- LU refs: LU5, LU10, LU11
- Evidence: [E4](#e4), [E13](#e13), [E12](#e12)
- Contradictions: none recorded

### F2

- Epistemic label: INFERRED
- Claim: Ownership and semantic dependency costs can remain after basic isolation, with different mechanisms and remedies.
- Confidence rationale: Shared-checkout and shared-branch reports show isolation failures. Only the clean-merge case and its related vendor retrospective directly address cross-branch semantic dependency.
- LU refs: LU3, LU7, LU8, LU9
- Evidence: [E6](#e6), [E7](#e7), [E8](#e8), [E10](#e10), [E11](#e11)
- Contradictions: none recorded

### F3

- Epistemic label: INFERRED
- Claim: The initial testable opportunity is narrower than agent coordination in general.
- Confidence rationale: Multiple tools already address isolated worktree setup and recovery. There is a concrete pre-merge intent coordination competitor.
- LU refs: LU1, LU2, LU3
- Evidence: [E1](#e1), [E2](#e2), [E3](#e3), [E10](#e10), [E11](#e11), [E15](#e15)
- Contradictions: none recorded

### LU2

- Public label: Session checkpoint tool author
- Status: QUALIFIED
- Trend: T1
- Emerging need: Keep concurrent code changes attributable and recoverable across agent sessions.
- Advancement indicator: Built automatic per-session isolation and work-in-progress checkpointing beyond manual worktree setup.
- LU1 rationale: Built automatic per-session isolation and work-in-progress checkpointing beyond manual worktree setup.
- LU1 evidence: [E2](#e2), [E3](#e3)
- Benefit signal: Reported real overwrites, invested in an executable tool, and adopted it daily. This establishes unusually high expected own-use benefit for the reported workflow.
- LU2 rationale: Reported real overwrites, invested in an executable tool, and adopted it daily. This establishes unusually high expected own-use benefit for the reported workflow.
- LU2 evidence: [E2](#e2)
- Qualification caveats: Evidence is limited to the cited actor and setting. Public vendor claims and self-selection are retained.

### LU3

- Public label: GPTree coordination tool team
- Status: QUALIFIED
- Trend: T1
- Emerging need: Detect incompatible changes to shared behavior across separately isolated branches.
- Advancement indicator: Implemented explicit intent registration after a clean merge disrupted a counterpart change.
- LU1 rationale: Implemented explicit intent registration after a clean merge disrupted a counterpart change.
- LU1 evidence: [E10](#e10), [E11](#e11)
- Benefit signal: Experience of post-merge rework and investment in tooling plus a retrospective on their own 76 intents indicate substantial expected own-use benefit.
- LU2 rationale: Experience of post-merge rework and investment in tooling plus a retrospective on their own 76 intents indicate substantial expected own-use benefit.
- LU2 evidence: [E10](#e10), [E11](#e11)
- Qualification caveats: Evidence is limited to the cited actor and setting. Public vendor claims and self-selection are retained.

### LU4

- Public label: Autonomous browser research team
- Status: QUALIFIED
- Trend: T1
- Emerging need: Break coordination stalls when many agents work on the same evolving project.
- Advancement indicator: Replaced a flat shared claiming loop with a planner, focused worker and judge pipeline.
- LU1 rationale: Replaced a flat shared claiming loop with a planner, focused worker and judge pipeline.
- LU1 evidence: [E9](#e9)
- Benefit signal: Reported effective throughput of two to three from twenty under lock contention and invested in alternative architecture. Exceptional scale supplies the own-use stakes.
- LU2 rationale: Reported effective throughput of two to three from twenty under lock contention and invested in alternative architecture. Exceptional scale supplies the own-use stakes.
- LU2 evidence: [E9](#e9)
- Qualification caveats: Evidence is limited to the cited actor and setting. Public vendor claims and self-selection are retained.

#### E4

- Public summary: One practitioner said six fairly independent tasks ran productively with ordinary worktrees and described using an existing organizer.
- Evidence type: Source-linked paraphrase
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Independent tasks with worktree isolation](https://news.ycombinator.com/item?id=47622664)
- Source coverage: PARTIAL
- Source ref: SRC4

#### E13

- Public summary: An agent-tool author described using separate panes for roles and separate worktrees for independent features, with a single oversight pane.
- Evidence type: Source-linked paraphrase
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Terminal tool for separated agent roles](https://news.ycombinator.com/item?id=47204677)
- Source coverage: PARTIAL
- Source ref: SRC13

#### E12

- Public summary: An OpenAI engineering team described strict architecture checks, short-lived pull requests and few blocking merge gates in a codebase developed by agents.
- Evidence type: Source-linked paraphrase
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Architecture gates and short-lived pull requests](https://openai.com/index/harness-engineering/)
- Source coverage: PARTIAL
- Source ref: SRC12

#### E6

- Public summary: In a five-session shared checkout, a rebase was blocked by uncommitted changes. A request for file ownership went to four peers rather than the responsible session.
- Evidence type: Source-linked paraphrase
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Ownership queries broadcast in shared checkout](https://github.com/anthropics/claude-code/issues/103647)
- Source coverage: PARTIAL
- Source ref: SRC6

#### E7

- Public summary: A practitioner working on a shared integration branch reported needless stops for unrelated edits and described using local conventions for real conflicts.
- Evidence type: Source-linked paraphrase
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Unrelated change treated as a blocker](https://github.com/openai/codex/issues/16195)
- Source coverage: PARTIAL
- Source ref: SRC7

#### E8

- Public summary: The compiler experiment first used repository task locks. When work converged on one kernel build, agents attempted the same bug and overwrote fixes. A known-good compiler and split test harness separated work.
- Evidence type: Source-linked paraphrase
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Shared task locks and better task partitions](https://www.anthropic.com/research/building-c-compiler)
- Source coverage: PARTIAL
- Source ref: SRC8

#### E10

- Public summary: The GPTree team reported two isolated agent changes that merged cleanly while a replacement invalidated an extension. The team built a tool to declare and detect overlapping intent.
- Evidence type: Source-linked paraphrase
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [A clean merge that broke integration](https://foremerge.com/blog/parallel-coding-agents-without-the-carnage/)
- Source coverage: PARTIAL
- Source ref: SRC10

#### E11

- Public summary: The same team reported five same-file branch pairs that merged cleanly during a 76-intent retrospective, and a missed class-to-method scope relation in its software.
- Evidence type: Source-linked paraphrase
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Replay of parallel task intents](https://foremerge.com/blog/running-multiple-claude-code-agents-in-parallel/)
- Source coverage: PARTIAL
- Source ref: SRC11

#### E1

- Public summary: A developer running multiple Claude sessions in a large monorepo used a reusable worktree pool they built after repeatedly tracking branch assignment and incurring bootstrap friction.
- Evidence type: Source-linked paraphrase
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Worktree pool built for a large monorepo](https://news.ycombinator.com/item?id=47156674)
- Source coverage: PARTIAL
- Source ref: SRC1

#### E2

- Public summary: The author reported overwrites in parallel same-branch work, built per-session worktree and checkpoint tooling, and reported daily use across their projects.
- Evidence type: Source-linked paraphrase
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Session isolation and checkpointing in daily personal work](https://news.ycombinator.com/item?id=47222581)
- Source coverage: PARTIAL
- Source ref: SRC2

#### E3

- Public summary: The public project README describes per-session branches, isolated builds and tests, and checkpoint behavior.
- Evidence type: Source-linked paraphrase
- Evidence basis: REAL_HUMAN_ARTIFACT
- Source: [Public git-stint artifact](https://github.com/rchaz/git-stint)
- Source coverage: PARTIAL
- Source ref: SRC3

#### E15

- Public summary: A user described stale worktree directories and branch references persisting after sessions were interrupted, blocking normal branch removal.
- Evidence type: Source-linked paraphrase
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [Worktree lifecycle cleanup report](https://github.com/anthropics/claude-code/issues/26725)
- Source coverage: PARTIAL
- Source ref: SRC15

#### E9

- Public summary: Cursor reported that its first global task-lock design blocked workers and reduced effective throughput. It introduced planners, scoped workers and a judge, and reported scaling to many same-branch workers with fewer conflicts.
- Evidence type: Source-linked paraphrase
- Evidence basis: REAL_HUMAN_STATEMENT
- Source: [From shared locks to planners and workers](https://cursor.com/blog/scaling-agents)
- Source coverage: PARTIAL
- Source ref: SRC9
