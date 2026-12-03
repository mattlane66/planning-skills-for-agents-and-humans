# Field-naturalist public source replay — 2026-12-03

Status: unblinded operational replay candidate; scientific validation open.

Earlier public runner trials for field observation retrieved no direct qualifying case. Domain-specific host web discovery opened the four sources recorded below. A model selected and judged them, then constructed two local capture rounds for the actual runner. The [capture and judgments](field-public-source-replay-2026-12-03.json) retain only short excerpts, source locators, the revised hypothesis and limitations. They are not independent reference labels.

| Round | Source and observation | Judgment |
|---|---|---|
| 1 | [iNaturalist, June 13 2022, posts 1 and 3](https://forum.inaturalist.org/t/adding-to-a-project-from-offline-observations/32736): offline observations and GPS capture worked; project association was repaired by correcting the mapped location. | Counterexample to a generic inability to record offline. |
| 1 | [iNaturalist, June 26 2023, post 4](https://forum.inaturalist.org/t/allow-projects-to-add-observation-fields-offline/42801): an author reports a usable airplane-mode workflow on iPhone with preloaded projects, but describes Android project-field limitations. | Counterexample; investigate platform and structured metadata separately. |
| 2 | [iNaturalist, June 11 2025, post 1](https://forum.inaturalist.org/t/uploads-failing-id-offline/66261): reported upload failure even with working WiFi; the same discussion later reports desktop upload as a workaround. | Supports investigating synchronization separately from coverage. Not a verified technical diagnosis. |
| 2 | [eBird, Save and Submit](https://support.ebird.org/en/support/solutions/articles/48000957940-enter-sightings-with-ebird-mobile): product documentation describes local checklist storage until connectivity is restored. | Context and baseline mechanism, not observed performance. |

First hypothesis: ordinary field observations cannot be recorded without mobile connectivity. Revised hypothesis: ordinary offline capture is possible, but synchronization can fail even with connectivity.

**Decision:** do not pursue generic offline capture based on these accounts. Test project-specific metadata, location assignment and reliable synchronization under controlled network conditions. Preserve separate platform/version constraints. Compare against existing offline save and submission workflows. Collect permissioned user traces and measure task completion, data loss, recovery time and observed effort; this is needed to assess high benefit and qualification. Do not infer demand or prevalence.

## Execution

The CLI acceptance test `tests/test_lead_user_field_public_replay.py` initializes the study, previews and approves each exact capture, reopens the two originals per round, records the model review, requires the revised hypothesis and explicit second route, and verifies unchanged canonical evidence and qualification registries. It expects two initial contradictory origins, one later supporting origin, and one context-only record. Every original is replayed locally, not fetched anew by the runner. External acquisition effort is unmeasured.

The test is committed for repository CI. Record actual test outcome from the exact head; do not treat this file as an execution receipt. Neither equal local caps nor this retrospective convenience replay establishes comparative scientific effectiveness.

## Next prospective acceptance

Use the existing [blinded comparison harness](../../evals/lead-user-comparison/README.md) and [empirical protocol](../../lead-user-research/references/empirical-evaluation.md) for a separate, prospective test. Independently choose previously unseen research tasks and freeze their briefs before any arm sees them. Compare the released v1.8.0 baseline, the new candidate and a conventional research baseline under identical source access, measured time, paid compute and source-open ceilings. Predeclare an economically meaningful improvement, sample size from pilot variability, outcome rubric and rollback rules before outcomes; retain failures, missing sources and uncompleted tasks. Independently score LU1/LU2 qualification, grounded counterexamples, decision usefulness, stopping quality and observed follow-up. Model judgments must remain separate from independent human adjudication. This replay is development data and must not enter the confirmatory holdout.
