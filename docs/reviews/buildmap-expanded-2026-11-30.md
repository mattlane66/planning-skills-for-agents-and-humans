# BuildMap expanded public-source study — 2026-11-30

**Decision: INVESTIGATE, not build/scale.** This is an exploratory public-source extension, not a prospective matched-budget trial. Preserve the previous BuildMap study, its freeze, and its decision status. The new data are a separate discovery ledger and do not enter an approved study evidence registry or qualify a lead user.

## Two arms

OPEN: What are people building or attempting to coordinate with agents, and which workarounds reveal unmet needs? FOCUSED: When simultaneous changes to a shared system are interdependent, do existing isolation, planning, and integration tools fail in a way that requires a shared intent/dependency mechanism?

Six final search lanes in two public repositories, top 50 each; three calls per arm. An initial exploratory batch of the same lanes preceded this logged batch. OPEN is broad relative to the coding sample, not a universal population of builders. Additional cross-domain search was purposive. The search terms and coding categories were chosen after exploratory inspection. No randomized or independent blinded comparison, no complete sampling frame, no independent user deduplication.

| Metric | OPEN | FOCUSED |
|---|---:|---:|
| Returned rows | 150 | 150 |
| Distinct issue URLs within arm | 148 | 146 |
| At least one heuristic title code | 82 | 103 |
| Title flag rate (not precision) | 55.4% | 70.5% |
| Dependency title flags | 1 | 11 |
| Isolation flags | 3 | 39 |
| Handoff flags | 46 | 18 |
| Orchestration flags | 23 | 39 |
| Original head/tail sample reviewed | 6 | 6 |
| Core sample records (single analyst; includes proposal) | 1 | 1 |
| Adjacent sample records | 4 | 2 |
| Outside core sample records | 1 | 3 |
| Measured token, monetary, analyst-time cost | Unknown | Unknown |

286 distinct URL records total, eight overlap across arms. Tag counts overlap. Two sources can have the same author, and independence was not checked. The head/tail sample deliberately inspects both ranking extremes; its ratios are not representative precision, recall or discovery yield. Three additional purposive original issue documents were examined. Zero authenticated paid-provider calls. Public connector and analyst costs were not instrumented; do not report $0 total research cost. The opening web searches included failed original-page fetches; excluded as evidence (including Hiscox and ServiceNow customer-story pages). No X/Grok/Jev credentials or spending limits supplied or tested.

## Operational analysis

- Actual quantitative clustering: Ward increase in squared error on seven binary, deterministic title codes. 178 flagged titles, six descriptive clusters of sizes 48, 47, 26, 23, 21, 13; 108 uncategorized titles excluded from clustering. Codes chosen exploratorily, not human episode features. Six is an analyst-chosen cut, not an optimum. Multiple code memberships and Ward tie sensitivity matter.
- Actual lexical mining: title TF-IDF (smooth IDF, normalized vectors, cosine), top three positive neighbors, retained in JSON. It is not a learned semantic embedding, original Descartes implementation, or validated rare-case classifier.
- Actual document-link network: 286 nodes, three explicit within-corpus directed URL edges; no positive shortest-path betweenness. This excludes shorthand references and out-of-frame links; not a social network or real nominations. No valid optimized-pyramiding replay or routing-performance claim from this sparse graph. No invented referral edges.
- Synthetic behavioral computation: standalone copy of the exact pinned branch_diffusion function and finite-number helper executed 2,400 seeded scenarios (3 graphs × 4 imposed transmission parameters × 200 seeds). 12 nodes, 12 synchronous steps, one initial adopter, independent adoption .01, abandonment .05. At transmission .1, mean final active counts: ring 3.84, two modules 7.74, fully connected 11.07. At .3: 8.215, 11.045, 11.39. This demonstrates sensitivity to assumed graph and transition parameters only; no human outcomes or predicted adoption. Two limiting-case assertions passed. The run is not an approved LUR companion receipt; no approval packet was fabricated. Actual pinned cross-repository CI tests are separate.
- SIDA interview pipeline, checkpoint and SSR operations remain callable and pinned; no consented interview corpus or independently observed held-out ratings for this expanded study, so no artificial transcripts or purchase-intent scores were generated.

## Source-reviewed issue sample and purposive follow-up

| Arm | Selection | Classification | Original | Finding / limitation |
|---|---|---|---|---|
| OPEN | head | ADJACENT_PROPOSAL | [codex/issues/59356](https://github.com/openai/codex/issues/59356) | Managed persistent agent teams proposed; not an observed buyer or failure episode. |
| OPEN | tail | ADJACENT_REPORTED_EPISODE | [codex/issues/62646](https://github.com/openai/codex/issues/62646) | Delegated overnight work stalled at approvals; initiator did not see required action. Cause of final failed handoff unresolved. |
| OPEN | head | CORE_REPORTED_WORKAROUND | [claude-code/issues/104568](https://github.com/anthropics/claude-code/issues/104568) | Reporter describes manually partitioning agent work by file and scripting branch/PR/review/merge; proposed semantic reconciliation is not demonstrated. |
| OPEN | tail | OUTSIDE_CORE | [claude-code/issues/111636](https://github.com/anthropics/claude-code/issues/111636) | PR attribution footer issue; author reports workflow friction, not concurrent-change coordination. |
| OPEN | head | ADJACENT_REPORTED_EPISODE | [codex/issues/60826](https://github.com/openai/codex/issues/60826) | Reported inability to use same visible terminal for agent/human authorization. Shared execution identity, not overlapping code decisions. |
| OPEN | tail | ADJACENT_REPORTED_EPISODE | [codex/issues/64533](https://github.com/openai/codex/issues/64533) | Report identifies missing collaboration events in machine-readable logs. Observability need; code and reproduction not independently run. |
| FOCUSED | head | OUTSIDE_CORE | [codex/issues/36973](https://github.com/openai/codex/issues/36973) | Conflicting delegation instructions within a harness, not a conflict between separate builders' changes. |
| FOCUSED | tail | OUTSIDE_CORE | [codex/issues/54441](https://github.com/openai/codex/issues/54441) | Repeated Windows sandbox provisioning prompts; not cross-builder code coordination. |
| FOCUSED | head | CORE_PROPOSAL | [claude-code/issues/112717](https://github.com/anthropics/claude-code/issues/112717) | Cross-session context sync and early warning of interface changes proposed. Example is illustrative; priority marked low. |
| FOCUSED | tail | OUTSIDE_CORE | [claude-code/issues/95901](https://github.com/anthropics/claude-code/issues/95901) | Installer failure after interruption; not concurrent-change coordination. |
| FOCUSED | head | ADJACENT_REPORTED_EPISODE | [codex/issues/56957](https://github.com/openai/codex/issues/56957) | Cannot retire current managed worktree from same chat; older worktree removal succeeds. Lifecycle issue, not semantic conflict. |
| FOCUSED | tail | ADJACENT_PROPOSAL | [codex/issues/28424](https://github.com/openai/codex/issues/28424) | Safe branch refresh proposed, with explicit divergence and dirty-state stopping rules. Standard Git workflow competitor. |
| OPEN | purposive | CORE_REPORTED_EPISODE | [claude-code/issues/109708](https://github.com/anthropics/claude-code/issues/109708) | New cross-team request arrived after static task graph; dependent work was repeatedly verified against missing input and then skipped. One self-report, not reproduced. |
| FOCUSED | purposive | CORE_REPORTED_EPISODE | [codex/issues/60065](https://github.com/openai/codex/issues/60065) | Independent module tasks reportedly interfere when concurrent sessions share a working directory; author explicitly cannot confirm causal mechanism. Worktree isolation is a plausible competing explanation. |
| OPEN | purposive | CORE_REPORTED_WORKFLOW | [codex/issues/48339](https://github.com/openai/codex/issues/48339) | Cross-account flight-computer, ground-software and dashboard project reportedly lacks durable shared verified decisions and contract handoffs. Proposed MVP is not observed product demand; author independence unverified. |

## Additional public primary sources

- **OPEN / FIRST_PARTY_CASE:** [Notion: internal custom agents](https://www.notion.com/en-gb/blog/how-notion-uses-custom-agents). Reports reuse of team-built Q&A agents and feedback-routing agents; adjacent opportunity in discovery and ownership routing. Vendor self-report, no independent willingness-to-pay measure.
- **OPEN / FIRST_PARTY_CASE:** [Microsoft: employee-built agents and governance](https://www.microsoft.com/insidetrack/blog/becoming-a-frontier-firm-a-guide-for-deploying-ai-agents-based-on-our-experience-at-microsoft/). Describes agent sprawl, catalog search before building, risk-based review and lifecycle controls. Existing platform capabilities may substitute for a new product. Vendor self-report.
- **FOCUSED / EXTERNAL_AGENT_BENCHMARK:** [ParallACT](https://arxiv.org/abs/2611.00314). In the reported Opus configuration, joint success declined from 62% to 16% for contradictory tasks and 86% to 57% for complementary tasks versus a single-agent oracle. Peer awareness and messaging were not sufficient. External preprint; not replicated here.
- **FOCUSED / EXTERNAL_AGENT_BENCHMARK:** [AsynCodeBench](https://arxiv.org/abs/2609.32662). 19 tasks, 52 directed dependencies; distinguishes dependency satisfaction and resolution step from final task success. External preprint; useful measurement design, not demand evidence.
- **FOCUSED / EXTERNAL_AGENT_BENCHMARK:** [The Specification Gap](https://arxiv.org/abs/2603.24284). Restoring full specification reportedly recovered single-agent ceiling (89%); additional conflict reports did not measurably help. Strong alternative explanation: better specifications may suffice. External preprint, not reproduced.
- **FOCUSED / EXTERNAL_AGENT_BENCHMARK:** [When Agents Coordinate](https://arxiv.org/abs/2608.16801). 1,902 synthetic coding runs and 244 sealed follow-up runs. File-mediated coordination reduced output tokens about 42% on message-heavy eight-agent task but increased overhead on another; named coordinator showed no reliable gain. Hidden-grader access in initial runs limits interpretation. External preprint, not human observations.

## Decision brief

1. Shared decision versions and dependency-specific early checks are worth testing on genuinely interdependent changes, not all parallel work. Existing worktrees, CI, shared specifications and ordinary sequential handoffs remain serious alternatives.
2. OPEN also surfaced a different need: human approval visibility, agent lifecycle, agent catalog/reuse and governance. These may be served by incumbent platforms, and should not be automatically bundled into BuildMap.
3. FOCUSED surfaced a stronger technical measurement opportunity: dependency pass rate, time to resolution, specification mismatch, and rework. External benchmarks show coordination failures, not purchase demand.
4. Counter-hypotheses: modularity removes the need to coordinate; shared specification is sufficient; sequencing is cheaper than added orchestration; existing tools absorb the problem; incidents are narrow harness bugs. Search explicitly for successful independent parallel work and teams declining additional tooling.
5. Next admissible experiment: recruit independent teams with actual parallel changes and obtain consented episode evidence. Freeze task pairs, interfaces, success tests and time/token/monetary budget. Compare worktree+CI, improved shared specifications, sequencing, and BuildMap intent/dependency checks on matched tasks; counterbalance assignment; use independent outcome adjudication. Measure dependency pass rate, unresolved contradictory specifications, time to resolution, rework and cost. Separately test a paid pilot and renewal; do not infer payment from GitHub feature requests or benchmarks.

## Release / scientific status

Public screening JSON and interactive frontier are draft, non-authoritative review artifacts. No source-specific empirical replication, high-volume X screening, validated lead-user sample, calibrated behavioral forecast, or scientific superiority of either search arm. No merge or publication. Canonical and packaged companion code are synchronized; portal regeneration and final collective review are tracked in the mathematical program ledger.
