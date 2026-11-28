# Social discovery and screening

Use this optional discovery lane when public user accounts might contain the
problem, an actual response to it, or a counterexample. Search for what people
attempted, stopped doing, paid to avoid, or built for their own use. Treat every
result and screening label as a lead requiring original-source inspection.

## Plan and run one bounded search

Save a small plan in a file outside the empirical registries.

```json
{
  "problem": "Notebook execution continuity after a disconnect",
  "routes": [
    {"query": "repo:jupyterlab/jupyter-collaboration reconnect duplicate", "path": "TARGET_MARKET"},
    {"query": "recover notebook after closing tab", "path": "TARGET_MARKET"},
    {"query": "durable job output after client loss", "path": "ADVANCED_ANALOG"}
  ]
}
```

```bash
python lead-user-research/scripts/run_social_discovery.py \
  --plan search-plan.json --checkpoint discovery.json \
  --provider github --provider hacker-news --all-providers \
  --max-calls 6 --max-results 18
```

For term-based planning supply `problem_terms`, `solution_terms`, `analogs`,
and `attributes` in place of explicit routes. Keep the expansion specific. A
refutation can be a separate route with `purpose: REFUTATION`. The router increases
priority of a refutation when a plausible need–solution preview appears and can
switch paths after empty results. A plausibility run can suggest missed conditions
or candidate profiles. Translate its useful output into a targeted public query.
Persist that query as a discovery hypothesis. Use a new plan for material changes.

Where a clue gives a relevant thread, insert an explicit `thread:PUBLIC_URL` as
the next query. The adapter inspects a bounded page or subset. Record any missing
context, inaccessible replies, deletions or platform coverage constraints. Use
source links to open the relevant original and verify date, actor, behavior,
context, role and independence. A copied intervention and its source count as
related until original evidence supports a separate discovery.

## Adapters and authorization

| Provider | How to enable | What it returns |
|---|---|---|
| GitHub | `--provider github` | Public issue search or public issue comments. Anonymous API access excludes private results. |
| Hacker News | `--provider hacker-news` | Public Algolia search of stories and comments, or comments for an item. |
| X | `--provider x`, `XAI_API_KEY`, `--max-x-ticks` | Grok Responses API with [native X Search](https://docs.x.ai/developers/tools/x-search). Prefix a query with `semantic:`, `keyword:`, `user:` or `thread:`. These direct Grok's lookup. The service chooses the actual internal tool actions. A native tool receipt and public citations are required. |
| Reddit | `--provider reddit`, `REDDIT_ACCESS_TOKEN`, `REDDIT_USER_AGENT` | OAuth search and bounded comments for posts confirmed by the API as public. Use a token and user agent authorized for this research. |
| YouTube | `--provider youtube`, `YOUTUBE_API_KEY` | Public video description search and top-level comments from a video confirmed public. Thread lookup has a separate visibility request. |
| Forums and exports | `--provider imported --import-file records.json` | Bounded local search of prepared authorized public records with `public: true`, `primary_url`, `platform` and optional `snippet`, `published_at`, `original_url`, `lineage`, `thread_url`. `SearchProvider` is the callable adapter boundary. |

The default provider sequence falls back after an empty or unavailable result.
`--all-providers` intentionally spends the shared result and search allocations
across platforms. An unavailable provider leaves a status. An explicit thread
only uses matching platform adapters. The caller retrieves publicly visible
material only. Team exports need a separate permission and redaction decision
before use. Never pass provider keys on the command line or in the plan.

The checkpoint is private and atomically updated. Within one run, concurrent
workers sharing the checkpoint are excluded, rate limits disable that adapter
and other eligible adapters can continue. Use `--resume` with the same plan and
providers. Prior paid or interrupted work counts against the caps where recorded.
A response with unknown X charges blocks further paid X calls until billing is
reconciled. X measures completed-response costs in ticks and may fetch multiple
posts per request. The CLI spend threshold stops subsequent calls and cannot
guarantee a hard monetary ceiling on the call in flight. Set an account-side
limit when the amount is consequential. Logical call counts can differ from HTTP
requests, platform quota and provider-internal tool calls.

## Optional high-volume screening

Add `--jev --max-classifications N` and supply `TYPESAFE_API_KEY` to evaluate
eligible redacted public excerpts with [TypeSafe System One](https://docs.typesafe.ai/introduction/quickstart).
The request carries the research topic and excerpt within size caps. A single
typed question set flags relevance and candidate signals for firsthand behavior,
emerging needs, innovation, advanced practice, unusual benefit, counterexamples
and referral paths. The checkpoint stores the model, controlled rationale, labels
and available usage. Ambiguous and consequential leads go to deeper inspection.
Provider credentials, raw snippets, and arbitrary provider errors are not stored.

X citations contain links. To classify their original public post text in the
same run, set `X_API_BEARER_TOKEN` and add an explicit positive
`--max-x-lookups` allocation. The adapter batches the cited IDs in the official
[post lookup](https://docs.x.com/x-api/posts/get-posts-by-ids) and passes text only
when the API confirms the returned author account is public. The separate API
allocation limits lookup calls, and any X API charges are separate from Grok's
reported ticks. Without post access, keep X links as leads and inspect the
original through an authorized source path. Model-written narrative never goes
to Jev as original text. Preserve unverified dates as unknown.

With no Jev credential, use the default lexical cues and real source inspection.
Output is a separate discovery checkpoint. Classifications never establish
authorship, LU1, LU2, qualified evidence, independence, prevalence or sufficiency.
See [release checks and limits](release-readiness.md) for executed versus pending
verification.
