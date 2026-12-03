# Cumulative Lead User Research — experimental foundation

Status: implementation slice, not scientific acceptance. Existing single-study
protocol, validation, freeze, qualification, companion boundaries, and planning
handoff remain authoritative and unchanged.

## Try the local structural program index

Use a private directory outside the canonical study workspaces. The program
file is a derived index, not a backup or a source of research truth.

```sh
python lead-user-research/scripts/research_program.py program.json init
python lead-user-research/scripts/research_program.py program.json import study-a research/study-a
python lead-user-research/scripts/research_program.py program.json import study-b research/study-b
python lead-user-research/scripts/research_program.py program.json view
```

Choose stable non-identifying study IDs. Reimport of the same revision is
idempotent; use the current revision printed by view with --expected when
importing an updated study. Historical revisions stay recorded. Copies of an
identical study cannot be assigned a second ID. The index retains record IDs,
kinds, links and opaque source keys, not raw observations or source URLs.
Keep the index private nevertheless: hashes are not anonymization. Keep
original workspaces and source artifacts under their own retention policies.

Cross-study candidate links are explicit and revision-bound:

```sh
python lead-user-research/scripts/research_program.py program.json link CONTRADICTS study-a REVISION_A T1 study-b REVISION_B T1
```

Replace REVISION_A and REVISION_B with the exact sha256 revisions returned by
view. A link is always an UNREVIEWED_CANDIDATE, never a support count or
validated claim. When either endpoint changes revision the link becomes STALE.
The index recognizes a matching normalized, outward-authorized public source
URL across live studies as a duplicate-source candidate. Different URLs do not
establish independent origins; matching URLs do not establish identical
observations. Synthetic studies are excluded from cross-study source groups.
Generated/dependent live records are excluded by the existing frontier
projection. Mixed synthetic/live cross-study links are rejected. Companion
run IDs and nonstandard structural identifiers are omitted. A live scope is
only the declared fixture type, not a claim that the study is valid or empirical.
The structural projection is not a replacement for validate_study.py; it can
inspect incomplete studies. Historical revision digests and candidate links are
checked on load, but these checks are not signatures or authorization. The existing multi-workspace research_frontier.py can separately
render human-readable study records using its established privacy controls.

This prototype is local, single-writer, with atomic index replacement and an
exclusive lock file. Do not edit the study concurrently during import. If a
process dies and leaves a lock, verify no writer is active before removing the
lock. No automatic recovery or distributed locking is claimed. The index is
not an authorization to publish or schedule research. There is no automated
inference, scoring, or empirical validation in this slice.

## Shaped next work and gates

1. **Foundation acceptance.** Run focused tests, existing Lead User tests,
   packaging/mirror checks and installation smoke. Test corruption, interrupted
   writes, stable IDs, revision rollover, duplicate and derivative origins,
   privacy, generated evidence, and revision invalidation. Verify no study is
   modified by import. Keep canonical study files and package ownership.
2. **Evidence and synthesis.** Develop an inspectable, revision-bound graph
   with typed assertions and explicitly reviewed support/refutation, origin
   equivalence, scope and transfer conditions. Audit existing methods before
   adding others. Propose higher-order hypotheses with counterexamples, rival
   mechanisms, and traceable evidence; similarity is not corroboration. Do
   not combine incompatible populations, scopes, time windows or constructs.
   No confidence from degree or raw study count.
3. **Parallel pyramiding.** Use current research methods and provider adapters
   to propose bounded, distinct research branches, log dependence, convergence,
   cost and negative results; compare sequential and parallel search under
   equal budgets. Keep all existing qualification and freeze gates.
4. **Longitudinal/adaptive work.** Preserve event time, observation time,
   retrieval time, revisions and supersession. Distinguish re-observation
   from new evidence, and absence from negative observations. Recommend the
   next investigation against decision uncertainty and cost; use qualitative
   priorities where probabilities/utilities cannot be defensibly estimated.
   Require explicit authorization for external execution and scheduling.
5. **Dashboard.** Extend the existing frontier with program navigation,
   current/historical claims, evidence drill-down, counterexamples and
   reverse dependencies. Test keyboard, privacy, mobile, direct-file and
   packaging behavior. Use real program output rather than invented metrics.
6. **Prospective evaluation.** Freeze briefs, source access, budgets,
   exclusions, hypotheses, outcomes and adjudication rubric before runs.
   Compare A (isolated studies), B (cumulative synthesis), C (B plus adaptive
   parallel search); use matched domains with both positive and negative
   transfer cases. Blind independent adjudicators to treatment where feasible;
   assess valid lead-user episodes, novel defensible opportunities, evidence
   quality, false discoveries, counterexamples, cost and decision utility.
   Prevent source leakage and post-hoc criteria changes. Report negative
   results and uncertainty. Synthetic fixtures establish mechanics only.
   Scientific acceptance requires independent adjudication and appropriate
   empirical evidence, not CI success.

Keep the pre-existing scientific-completion program separate. Use the actual
dependencies and comparative results to justify targeted refactoring of state,
validation, phase-transition policy and orchestration. Do not rewrite the
controller or introduce hosted storage merely to implement this experiment.
