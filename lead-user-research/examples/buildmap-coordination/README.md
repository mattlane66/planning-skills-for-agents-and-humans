# BuildMap coordination research

**Decision** — Investigate whether a shared intent and dependency check helps
when agents or people make genuinely coupled changes at the same time. Compare
ordinary worktrees plus CI and review with Foremerge and the smallest usable
BuildMap check. Start with paired changes and observe where the warning first
appears.

[Interactive frontier](frontier.html) · [Decision brief](study/outputs/decision-brief.md) ·
[Retrieval and cost receipt](retrieval-receipt.json) · [Source registry](study/sources.json)

## What the study observed

| Record | Count or status |
| --- | --- |
| GitHub public issue searches | 6 requests, 48 hits, 47 distinct leads |
| Hacker News Algolia searches | 6 requests, 42 hits, 41 distinct leads |
| Original issue and item opens | 8 GitHub issues and 17 HN items, including one documentary referral |
| Evidence retained | 19 registered sources, including 3 screened-out tail records, 15 linked evidence records and 13 assessed episodes |
| Qualification | Two provisional direct-market episodes and one advanced analog. Independent human adjudication pending. |
| Provider charges | No paid API dispatch. Public tool, model and research time costs were unmetered. |
| Provider readiness | Public GitHub and HN executed. No authenticated Grok, official X or TypeSafe run. |

The direct episodes describe recoverability and attribution across sessions, and
an incompatible change to shared behavior across isolated branches. The advanced
analog describes coordination in an unusually concurrent engineering setting.
A public first-person report describes six independently assigned tasks working
with ordinary worktrees. A vendor retrospective reports that several edits to the
same file merged cleanly. Independent verification of population frequency,
transfer to other teams and commercial demand remains open.

## What simulation contributed

An in-session plausibility exercise contrasted independent tasks, shared-checkout
collisions and isolated changes coupled through a shared interface. The last
scenario prompted a targeted search for a clean merge with a broken behavioral
assumption. The search found Foremerge's firsthand account and retrospective.
Those source records support a follow-up. The scenario supplies zero evidence
rows. It supplied no outcome probabilities and did not run a Behavioral
Simulation model. The study did not measure whether the probe improved yield
over an equally resourced search.

The public corpus overrepresents tool builders, issue reporters and launches.
Many preview hits were off topic. The linked receipt records provider
availability, the failed first validation and the corrected frontier projection.
The decision is provisional. The next observation requires permissioned team
records and independent review.

## Reproduce the local outputs

From the repository root:

```bash
study=lead-user-research/examples/buildmap-coordination/study
python3 lead-user-research/scripts/validate_study.py "$study"
python3 lead-user-research/scripts/render_decision_brief.py "$study"
python3 lead-user-research/scripts/research_frontier.py "$study" --format html
```

### Expanded public-source pilot (draft, 2026-11-30)

The [expanded OPEN/FOCUSED review](https://github.com/mattlane66/planning-skills-for-agents-and-humans/blob/lead-user-quantitative-methods/docs/reviews/buildmap-expanded-2026-11-30.md) and [interactive frontier](https://github.com/mattlane66/planning-skills-for-agents-and-humans/blob/lead-user-quantitative-methods/docs/reviews/buildmap-frontier-2026-11-30.html) are separate from this frozen example. They retain 286 distinct public issue leads, heuristic title codes, lexical and network analyses, reviewed source notes and a separately labeled synthetic sensitivity run. Do not treat them as new approved evidence in this study or as confirmed lead users.
