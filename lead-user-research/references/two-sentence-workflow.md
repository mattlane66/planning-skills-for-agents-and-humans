# Start a study from two sentences

Describe the situation and the decision it should inform. For example, “Field
naturalists record observations where mobile data is unavailable. Should we test
offline record recovery, or a faster way to capture the observation?”

Use an agent and a file-backed workspace for the complete guided investigation.
The local entry point initializes canonical state, runs bounded public
discovery, exposes the controller's next move, executes eligible approved
companions, and exports the current frontier. An agent or researcher still
inspects original accounts, judges what they support, and records findings.
When evidence is insufficient, the controller retains the open uncertainty.

```bash
python lead-user-research/scripts/run_research.py --workspace study start \
  --situation "Field naturalists record observations where mobile data is unavailable." \
  --decision "Should we test offline record recovery or faster capture?"
python lead-user-research/scripts/run_research.py --workspace study discover --preview
python lead-user-research/scripts/run_research.py --workspace study discover --allow-public-search
python lead-user-research/scripts/run_research.py --workspace study status
python lead-user-research/scripts/run_research.py --workspace study export
```

The decision sentence stays local in the default query plan. Set narrow,
public-safe query terms in a [custom plan](social-discovery.md) if the situation
contains sensitive information or the default keywords miss the domain.
Initialization marks inferred brief fields provisional. OPEN is the default.
For testing a specified claim, use FOCUSED and record observable predictions,
refuters and search constraints in the normal Phase A state. The default
queries are a starting search. Complete the remaining OPEN discovery routes
outlined in the protocol where relevant.

Discovery persists a checkpoint, charges each attempted query against the
budget, changes paths after empty or duplicate-only results and seeks
refutation. The inspection queue reserves an audit allocation for lower-ranked
or unscored records. Local cues and optional TF-IDF weighting are routing aids.
TF-IDF only ranks lexical overlap in the supplied corpus and cannot detect an
unseen synonym. Use evidence-backed analogs, alternative vocabulary and
[provider-assisted discovery](social-discovery.md) when warranted.

To rank an existing Jev-enabled discovery checkpoint, use `rank --checkpoint
DISCOVERY.json`. Add a redacted, authorized local excerpt corpus with
`--local-corpus CORPUS.json` to compute TF-IDF cosine with no provider calls.
The corpus uses the screener schema with normalized public URLs as source refs.
Add `--x-receipt DIRECT_OR_GROK.json` once per official X or native Grok run.
The X adapters have separate authorization and spend controls. X citations go
into the original-source queue with inspection pending.

Use `companion --request REQUEST.json --run-id CR1 --basis HUMAN_DERIVED
--source-ref E1` to preview an operation selected by the controller.
With a current [local approval](companion-execution.md), pass its trusted
`--checkout` to execute the exact request. The controller and companion apply
their phase and provenance checks. The remote MCP serves these instructions and
resources, while execution requires a local runtime with study files.

Use the phase prompts to turn inspected documents into source-linked evidence,
capture rival explanations, and complete the decision. The exporter validates
structured state, writes the interactive frontier and renders the canonical
Decision Brief when the controller reaches delivery. Reserve human gates for
the stated approvals and real-evidence judgments.

## Prepare Phase B or C evidence work

Run `prepare-evidence --review-id RV1` after recording a contextual review.
For later rounds, pass `--round N`. The queue rechecks the exact original
receipts, review, and current evidence state. It preserves opposing findings
and tells you which canonical phase is open. Use the existing Phase B and C
prompts to review discovery, original-source coverage, lineage, LU1
advancement, and LU2 benefit. The queue stays provisional and local.
Record the normal phase artifacts, and use the existing sufficiency, freeze,
and planning approval gates.

## Continue after contextual review

After a bounded `investigate`, use `review-public` to preview the exact source
basis and record a contextual review. A contradiction requires a revised local
hypothesis. Use an explicit minimized query plan and preview the next round:

```sh
python lead-user-research/scripts/run_research.py --workspace study investigate --round 2 --after-review RV1 --plan next.json --preview
```

For reassessment pass `--revised-hypothesis` as well. Execute only the exact
previewed plan with `--allow-public-search --approve-plan-digest DIGEST`.
Review that round with `review-public --round 2`. Each continuation preserves
previous receipts and canonical evidence; cumulative ceilings remain in force.

For non-software domains, prepare an authorized minimized public source capture
and pass `--public-snapshot capture.json` with the explicit query plan. Preview
and approve its exact digest. This local replay does not search the web or verify
source authenticity. Record external acquisition effort separately. The capture
schema is `lur-public-snapshot-v1`: acquisition_basis, captured_at, records
(source_ref, origin_ref, title, excerpt, locator) and routes (query, source_refs).
Use PUBLIC_SOURCE_CAPTURE only for actually retrieved sources; SYNTHETIC_FIXTURE
cannot attest observed episodes. Review the original and retain uncertainty.
