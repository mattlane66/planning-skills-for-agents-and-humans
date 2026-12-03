# Compare original-source inspection queues

Use the same frozen discovery checkpoint and inspection budget for both
queues. Save the previous queue from its original receipt. The revised
queue leaves unsupported evidence categories empty, reserves a lower-ranked
audit, and considers source diversity and known origin. Catalog submissions
and announcements can use a proposal slot. A repository or provider preference
may relax when the pool is thin. Shared original and proposal caps remain in
effect. The queue labels relaxed slots explicitly.

## Follow up on an evidence gap

Record the missing fact in the existing observability ledger as an unresolved
decision-critical question. Link existing evidence IDs and specify the
smallest useful observation, recording permission and feasibility when known.
The runner lists these questions in `status`.

```sh
python lead-user-research/scripts/run_research.py --workspace STUDY followup --question O1
python lead-user-research/scripts/run_research.py --workspace STUDY followup --question O1 --allow-public-search
```

The preview shows supported publicly citable originals and the next observation.
For an unresolved public gap, the second command reads the recorded GitHub or
Hacker News originals and their discussion under a small fixed cap. Supply a
public follow-up link explicitly with `--related-url` when it was located during
review. Use `--resume` to resume the same lookup. The lookup writes a separate
checkpoint with leads for inspection. It leaves the observability and evidence
ledgers unchanged. A question routed to fieldwork retains its permissioned
observation or interview step.

## Prepare a blind review

Give `queue_replay.py prepare` a JSON object with `cases`. Each case has a
`case_id`, `question`, `budget`, `audit_count`, `seed`, `discovery` checkpoint,
and receipt's `previous_queue`. Preserve the original review budget and seed.
The script computes the revised queue and creates a shuffled review packet.
Give reviewers only `review.json`. Retain `private-key.json` for scoring.
The packet identifies each original URL and the decision question.

```sh
python evals/lead-user-comparison/queue_replay.py prepare cases.json REVIEW
python evals/lead-user-comparison/queue_replay.py score REVIEW/review.json REVIEW/private-key.json reviewers.json
```

The reviews JSON has a `reviewers` list. Each reviewer gives an ID, a kind
(`HUMAN`, `MODEL`, or `SYNTHETIC_FIXTURE`), and `judgments`. Each judgment has
the blind `review_id`, `reported_episode` and `decision_changing` as
`YES`, `NO`, or `UNKNOWN`, and a `rare` Boolean. Supply a shared `episode_ref`
for copies of one incident and a `source_locator` for each reported episode.
Agree on the scope, meaning of decision change, and rare strata before review.
Each reviewer independently marks whether the original would change a
specified decision, comparator, or next experiment and cites its exact passage.

The score reports distinct reported and decision-changing episodes and known
rare cases per queue. It counts unknowns explicitly. Human judgments take
precedence when present and disagreement is left unresolved. Counts describe
the reviewed union and do not estimate recall across all search results.

## Frozen-receipt engineering replay

Replayed the BuildMap public trial's two arms and the first saved GitHub route
in each offline field-observation arm. Each comparison used ten source opens
and two audit slots per queue. The original and revised queues used the same
checkpoint and seed within each case. The 52 case records in the union were
coded by a single model reviewer, with the earlier source review reused where
available. The queue was revised after inspecting these results, so this is
an engineering replay. An independent review and an untouched corpus are
still needed for a research-quality claim.

| Case | Catalog slots, old → revised | Distinct reported episodes, old → revised | Known decision-changing episodes, old → revised |
|---|---:|---:|---:|
| BuildMap OPEN | 7 → 0 | 2 → 6 | 1 → 1 |
| BuildMap FOCUSED | 0 → 0 | 6 → 5 | 2 → 3 |
| Field observation OPEN | 0 → 0 | 3 → 3 | 2 → 2 |
| Field observation FOCUSED | 0 → 0 | 7 → 7 | 4 → 4 |

The revised OPEN audit retained the shared-hook episode. FOCUSED picked up a
report of crossed dev stacks despite separate worktrees. The initial patch
displaced the shared-hook audit case and dropped an offline photo-loss
account by treating a scored preview and an unscored fallback alike. The final revision preserves eligible seeded audit draws and
prioritizes available previews during fallback. The original BuildMap
decision about residual failures under all baseline controls remains open.

A live public follow-up reopened the [shared-hook issue](https://github.com/emerald-pham/funsidething/issues/2368)
and its discussion in two successful GitHub lookups. It returned two leads and
made no evidence promotion.
