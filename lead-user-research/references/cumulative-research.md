# Cumulative Lead User Research

A local research program can retain revisions of standalone studies, compare evidence across studies, and propose another bounded investigation. The study protocol governs qualification, evidence freeze, sufficiency, and the handoff to planning. A program assertion remains research-local.

## Import and inspect

Use a private directory outside the canonical study workspaces.

~~~sh
python lead-user-research/scripts/research_program.py program.json init
python lead-user-research/scripts/research_program.py program.json import study-a research/study-a
python lead-user-research/scripts/research_program.py program.json import study-b research/study-b
python lead-user-research/scripts/research_program.py program.json view
~~~

Use stable, non-identifying study slugs. Importing the same state is idempotent. Import a revision with --expected followed by the current revision digest. The canonical workspace ID follows initialized studies when they move. Older workspaces without a canonical ID retain the supplied slug and exact-copy detection. Version 1 program files remain readable. Pass --expected with the existing digest to upgrade a study's current projection on demand.

The program file stores structural evidence references, opaque digests, restricted observation metadata, and author-entered program review. It can contain private material. Retain the original workspaces under their own retention policies to reopen the underlying evidence. Historical import order predating the version 1 upgrade is unknown. A local kernel lock coordinates writers. Atomic replacement keeps the previous or complete new file after an interrupted write. A version 1 lock requires the old writer to exit before its lock is cleared. Keep programs on a local disk.

## Compare and review

These commands read JSON packets. The field contracts and complete runnable examples are in the repository's cumulative evaluation and tests.

| Command | Input and result |
| --- | --- |
| configure PACKET | Record objective, decision, observation scope, source-open and round limits, local replay permission, and stopping conditions. |
| cluster PACKET | Run Ward and cosine comparison on revision-pinned rows with declared numeric coding. Compare like record kinds and identical declared scopes. |
| hypothesis PACKET | Record an inspectable higher-order claim, mechanism, rivals, scope, transfer boundary, prediction and falsification test. Map separately reviewed supporting, opposing and contextual observations. |
| entity PACKET | Record a candidate solution, enabler, constraint, analogous domain or opportunity with basis records. |
| relate PACKET | Record a typed semantic connection among program entities and study records. |
| origin PACKET | Record a reviewed common or derivative source origin with atomic provenance. |
| link RELATION STUDY REVISION RECORD STUDY REVISION RECORD | Record a revision-bound cross-study candidate. |
| withdraw STUDY REVISION RECORD REASON | Withdraw a source or record and invalidate its dependent claims without rewriting their history. |
| changes STUDY OLDER NEWER | Compare event, observation, and retrieval clocks and distinguish changes, re-observation, missing records, and invalidation. |
| recommend PACKET | Review next moves against the budget. An empty object derives proposals from open hypotheses and counterexamples. |
| propose PACKET | Save a version of recommendations to program history. |

A frozen, validator-passing live study with source-bound atomic observations can supply reviewed live support or opposition. A partially populated workspace supplies structural context. A synthetic workspace supplies fixture material. Semantic similarity and matching URLs identify candidates. Reviewed shared origins preserve dependence even when the URLs differ. Unresolved independence remains visible. The view reports stale and invalidated dependencies and keeps historical assertions.

## Execute and navigate

~~~sh
python lead-user-research/scripts/research_program.py program.json preview request.json capture.json
python lead-user-research/scripts/research_program.py program.json investigate request.json capture.json --approve APPROVAL_DIGEST
python lead-user-research/scripts/research_program.py program.json frontier --study study-a research/study-a --output program-frontier.html
~~~

The approval pins the program state, exact acquisition manifest, branch directions, referrals, and budget. The local adapter works with a fixed set of captured sources and declared referral links. Independent branches run in bounded waves and dependent branches wait for the required observations. The receipt records inspection attempts, shared origins, dependencies, omissions, and zero external calls. A repeat of the same accepted operation returns the existing receipt. Provider execution and scheduling use their existing authorization paths.

The frontier uses the existing direct-file research view. It links program claims to revision-bound records and supplies reverse references. Supplying a matching workspace adds its privacy-screened evidence details. A historical workspace must match the imported snapshot. Generated or dependent live-study records are omitted under the existing projection rules.

For consequential longitudinal need hypotheses, use [transfer and propagation](transfer-propagation.md). Preserve dated registrations, study revision, forecast receipts and failures across successor studies; diagnostic gains never promote structural-only imports to verified evidence. The private HTML dashboard is generated with `scripts/transfer_propagation.py STUDY --html NEW_FILE`.

## Monitor transfer and propagation across studies

Run from a private program using current, imported workspaces:

~~~sh
python lead-user-research/scripts/research_program.py program.json propagation --study study-a research/study-a --study study-b research/study-b --output program-propagation.html
~~~

Omit --output for JSON. All indexed studies appear, including missing workspaces, stale revisions, invalid or absent packets, and studies requiring withdrawal review. The monitor checks the current imported fingerprint before and after inspection, labels the existing evidence gate, and shows diagnostic results separately by study. It never pools rates or predictive scores across registrations or promotes evidence. Re-import successor revisions explicitly using the existing expected-revision gate. A withdrawal anywhere in a study conservatively blocks its diagnostic display pending review. This is local monitoring of supplied workspaces, not unattended data collection, independent timestamp custody, or empirical validation. Keep output private; an existing file is never overwritten.

### Revision history in the private propagation monitor

The existing propagation command accepts explicit historical workspace paths:
`--revision STUDY_ID REVISION WORKSPACE` (repeatable), alongside
`--study STUDY_ID CURRENT_WORKSPACE`. Each imported revision appears in import order,
even if its workspace is unavailable. Legacy unordered revisions remain separate
and are labeled as such. Only exact fingerprint-matched workspaces yield
diagnostics; any study withdrawal conservatively suppresses all its revision
diagnostics. The monitor never retrieves or reconstructs missing historical data.

The history table includes registration/packet bindings in JSON, paired Brier
gain, outcome errors, coverage and descriptive diagnostics. It identifies
registration changes and whether the immediately preceding supplied revision's
series is an exact prefix of the next. This is a local structural check, not a
source-independence or provenance certification. Unavailable predecessors prevent
a lineage comparison. Changed historical inputs are not silently interpreted as
new observations. Import order is not event time; retrospective gain changes
may merely reflect different scored origins. Do not pool revisions or studies.
Proposed investigation kinds are shown separately from evidence and execution
authority. HTML output is newly created with private permissions on POSIX.
