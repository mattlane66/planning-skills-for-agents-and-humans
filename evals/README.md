# Planning eval fixtures

These files provide lightweight structural contracts plus scenario corpora for testing routing and workflow behavior.

They are not universal model benchmarks. Structural checks catch repository drift; scenario cases describe expected skill selection and authority behavior that can be exercised in a specific runtime or model harness.

Run the deterministic structural checks with:

```bash
bash scripts/check-golden-evals.sh
```

## What the structural fixtures cover

- collaborative shaping is allowed to start from S as well as R
- promotion gates remain explicit even when exploration is fluid
- candidate breadboards stay exploratory and selected-design authority stays gated
- breadboards preserve causal integrity from entry through observable consequence
- observable consequences are reverse-traced through every incoming wire
- current-state maps stay grounded in concrete evidence and selected designs omit low-value plumbing
- context packets include execution contracts
- Dumplink clusters vertically instead of by discipline
- Statechart output stays traceable to and subordinate to the accepted breadboard
- sketch reconciliation separates observations from interpretations and keeps visuals subordinate to accepted planning decisions
- drift checks use the strict output format

## Scenario corpora

`skill-activation-cases.json` tests near-neighbor routing, including:

- solution-first work routes to `shaping`, not automatically back to framing
- focused spike requests stay inside `shaping`
- candidate behavioral questions route to `breadboarding`

`workflow-behavior-cases.json` tests method behavior, including:

- S-first shaping extracts Working R without selecting the shape
- Working fit checks can improve R/S before Appetite is accepted
- collaborative candidate breadboarding may use provisional judging inputs while keeping final claims provisional
- current-state breadboards cite actual code evidence instead of inventing generic architecture
- breadboards detect dangling wires, source-less displays, and branches without consequences
- breadboards discover alternate writers and unresolved predecessors by reverse reachability
- selected-design breadboards include product-relevant seams while omitting wrappers and forwarding-only calls
- focused spikes return explicit R/S/fit/Appetite implications without deciding the product direction
- the gated/orchestrated profile still enforces deterministic prerequisites
- final shape selection still requires Accepted R, Accepted Appetite, decision-ready evidence, and explicit human choice

When changing canonical descriptions, profile behavior, command wrappers, or packaging, update these corpora in the same change and rerun the relevant runtime-specific activation tests.

## Blind model-output checks

Use `scripts/run-skill-behavior-evals.py` with a command adapter to exercise a real runtime. The runner sends only the case ID and prompt, stages a fresh runtime-facing workspace without `evals/` for every case, and scores the adapter result against expectations kept in the parent process.

The fake adapter validates schema and scorer plumbing only. See [Skill Behavior Evaluations](../docs/skill-behavior-evals.md) for the blind command protocol and focused `--case-id` runs.

`lead-user-assurance-cases.json` is scored differently: the runtime must write a complete
study workspace, and the scorer independently inspects and validates those artifacts.
See [Lead User v1.7 Assurance Evaluations](../lead-user-research/references/assurance-evals.md).

## Outcome benchmark (new)

The [outcome evaluation guide](./EVALUATION.md) describes a 12-case, hidden-artifact graded comparison of the same agent **with and without Planning Skills**. It measures safe task completion, accepted-invariant preservation, critical violations, elapsed time, and externally recorded human review effort. The [offline scorecard generator](./render_report.py) renders an inspectable JSON report. Real model results are not asserted by fixture runs.

Validate the new corpus without credentials with `python3 evals/compare.py --validate`; run the graders' unit tests with `python3 -m unittest discover -s tests -p 'test_outcome_benchmarks.py'`. Real comparisons require a trusted write-capable runtime adapter and isolated execution. This is separate from the read-only skill-behavior evals.

## Breadboard-specific comparative study

See [Breadboard quality study](BREADBOARD-STUDY.md) for a separate, paired A/B/C production and source-blind reconstruction protocol with adjudicated fact scoring. The credential-free scorer fixture is not a model or human trial.
