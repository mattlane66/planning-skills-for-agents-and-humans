# BuildMap decision review

As of 2026-12-03

**Hold at problem validation.** Test the narrow hypothesis that a team can miss consequential changes to accepted product behavior even when work is isolated, ownership is clear and combined checks pass.

| Observation | Decision implication | Limit |
|---|---|---|
| A builder's agents collided in a shared checkout. The builder used worktrees to isolate edits and wrote a wrapper for session management. [wt author report](https://news.ycombinator.com/item?id=46765489) | Compare a session-management problem separately from file overlap. | One operator's experience. |
| Another operator reported isolated worktrees pointing at each other's development services. [Lich author report](https://news.ycombinator.com/item?id=48413888) | Include isolated ports, backends and databases in the baseline. | Development environment, with production impact unmeasured. |
| Two Firecrawl branches combined cleanly. The resulting TypeScript file failed a duplicate-key check. [Public replay](https://gitta.io/research/replay-agent-pull-requests) · [PR 72](https://github.com/firecrawl/firecrawl-mcp-server/pull/72) · [PR 73](https://github.com/firecrawl/firecrawl-mcp-server/pull/73) | Run combined CI before attributing incremental value to BuildMap. | Retrospective merge and compile behavior. |
| A Reflectt developer describes cross-repository task boards and explicit approvals. [Original discussion](https://news.ycombinator.com/item?id=47267105) | Investigate handoffs and decision rights across repositories. | Organizational boundary, incidence and effects unknown. |

Public original-source coverage is strongest for one operator directing multiple
agents. Evidence for teams inside an organization is indirect and the review
establishes no cross-organization production episode. Independent model
judgments remain provisional. [Blinded source review](independent-2026-12-02/public-screening-notes.md)

For a decision-changing observation, reconstruct a consented, dated delivery
trace with accepted product behavior, concurrent work, a clean merge, passing
combined checks, a later divergence and measured rework or decision cost. Compare
the ordinary baseline and a minimal intent check under the same conditions. A
human reviewer should apply the same rubric to both. Stop the broad bet if a
matched test finds little incremental value.

## Follow-up from the independently screened OPEN arm

A pre-merge review attributed to Claude Code reported green combined checks and
flagged a concrete reversal of an existing product rule. One unsupported object
would interrupt synchronization for every client instead of being isolated to
that object. The linked inline review records the same discrepancy. GitHub lists
the reviewed PR as closed and unmerged. This case establishes a coverage gap in
the reported checks and an existing review catch. A shipped regression, measured
downstream cost, recurrence and incremental value from BuildMap remain unobserved.
The finding came from OPEN. None of the screened FOCUSED records linked parallel
changes, passing checks and a real product-intent divergence. [Original review](https://github.com/waaberi/calhacks13/issues/133#issuecomment-6385539853) · [Inline finding](https://github.com/waaberi/calhacks13/pull/132#discussion_r4367447971) · [Reviewed PR](https://github.com/waaberi/calhacks13/pull/132) · [Blinded adjudication](independent-2026-12-03/public-dec03-adjudication-notes.md)
