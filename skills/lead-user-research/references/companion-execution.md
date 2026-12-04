# Execute companion research methods

Lead User Research owns the question, real evidence and research decision. Behavioral Simulation and Scaled Interview Data Assistant (SIDA) own their respective algorithms and contracts. This local bridge complements the existing reviewed counterfactual handoff; it is not a new provider integration.

Use clean, trusted clones at these exact commits:
- [Behavioral Simulation](https://github.com/mattlane66/behavioral-simulation-for-agents-and-humans/tree/e6c3b6736266ce257b945b38dcd56cb79a9a11c3).
- [SIDA](https://github.com/mattlane66/scaled-interview-data-assistant/tree/956f1d81eba47375c09d372153859ce9ff2f3f6f). Install its dependencies into a separate virtual environment; keep the clone clean, including ignored files.

The adapter uses the current Python executable and only allowlisted local deterministic commands. It does not install dependencies, clone repositories, call providers, send research material to external services or run an LLM. A local subprocess is not a security sandbox; use a trusted offline environment. The exact pin and clean checkout are checked before and after execution. Keep approval and study folders under the human research custodian's control.

## Route by uncertainty

| Uncertainty | Companion execution |
|---|---|
| Unclear past decision or missing evidence | SIDA interview_route, checkpoint_summary. When source-linked coded registries are ready, execute interview_pipeline; use SIDA's actual reconstruction and coding procedure for missing registries, not invented transcripts. |
| Conditional mechanism | SIDA draft_mechanism, inspect_mechanism, compile_mechanism; existing human review gate and checkpoint validation apply. |
| Counterfactual | SIDA counterfactual_brief or existing reviewed simulation_handoff. No provider-backed run without separate approval. |
| Propagation, interaction or independent reinvention | Behavioral Simulation branch_diffusion or memory_retrieval, explicitly conditional synthetic scenario. |
| Ordinal elicitation | SIDA ssr_benchmark, compare_elicitation, cross_concept_prediction, maier_lightgbm (requires the optional Appendix D extra); real held-out data needed to evaluate prediction. |
| Rectification | Behavioral Simulation ppi_interval (including explicit same-label PPI++ mode for independent i.i.d. samples), ppi_allocation, fixed_frame_replay, fixed_frame_design or stratified_frame_design, bernoulli_cluster_frame_design (independent SRSWOR in frozen strata); preserve sampling-design restrictions. |
| Fidelity or calibration | Behavioral Simulation item_distortion, retest_accuracy, joint_distortion, association_distortion, dimensional_distortion, coefficient_distortion, intervention_effect, subgroup_error, socsci210_evaluate, socsci210_subgroup_parity, empirical_sampling_baseline, measurement_artifacts, brier_reliability, risk_coverage, grouped_error_bootstrap, isotonic_error_calibration, rationale_diagnostics, bradley_terry, transfer_f1, socsci210_training_objectives, socsci210_demographic_pairs. |

## Run lifecycle

Choose an appropriate method via next_research_move and the recorded uncertainty. Prepare the exact request according to the companion's input contract. SIDA requests use operation, input, and optional exact checkpoint_json; Behavioral Simulation requests use the mathematical_evaluation operation and its fields. Use source IDs from the local registries, pseudonymized IDs and minimized material. For human-derived input require evidence refs, for synthetic scenarios label assumptions; model-derived calculations are not human outcomes. A reviewed local checkpoint is not permission to transmit it to any provider.

```bash
python lead-user-research/scripts/companion_methods.py STUDY prepare --run-id CR1 \
  --request REQUEST.json --basis HUMAN_DERIVED --source-ref E1
```

The packet binds the exact input digest, study identity, evidence fingerprint, phase, references, owner, pinned commit and local-only scope. Have the human inspect the exact request, record permission and put an entry in STUDY/companion-reviews.json keyed by packet_digest, with scope LOCAL_ONLY and approval_ref identifying the real authorization. Never generate this receipt on behalf of the reviewer. Preview is not approval.

```bash
python lead-user-research/scripts/companion_methods.py STUDY run --run-id CR1 \
  --request REQUEST.json --basis HUMAN_DERIVED --source-ref E1 --checkout /trusted/sida
python lead-user-research/scripts/companion_methods.py STUDY inspect
```

Each unique run preserves the request, result and receipt locally; do not commit real research payloads. Missing runtime is UNAVAILABLE; execution or provenance failure is QUARANTINED. Changed evidence makes prior results STALE. Current means the local hashes and approval agree, not that the data or research result is correct. The brief/frontier show only status and allowlisted identifiers; raw input and output remain local. Companion results never enter sources/evidence, qualify a lead user, pass a transfer gate or accept a decision. For a useful result, record a provisional implication and next empirical observation using existing H/N/P or counterfactual workflows, and independently inspect real human outcomes. Keep substantive interpretation separate from the mechanical receipt.

The existing simulation handoff remains the gate for provider-assisted counterfactuals and L3/L4 claims. This bridge does not weaken its freeze/review requirements. Phase E/F/G companion execution requires a current freeze in non-fixture studies. A failed or unavailable companion never prevents the ordinary human-evidence method from proceeding.

For CODED_INTERVIEW_SYNTHESIS the controller exposes the canonical interview_pipeline operation. Supply SIDA's validated source bundle (including permissioned inline source texts), clusters and explicit include_checkpoint under input. An invalid pipeline result is quarantined. Extract a valid local checkpoint only after review; use it for the subsequent checkpoint_summary or reviewed mechanism workflow, not as automatic LU qualification. The cross-repository CI fixture runs the pinned upstream synthetic study through the actual pipeline and then validates its checkpoint.

For the new fixed-frame design estimator, declare and verify SRS without replacement, complete frozen frame predictions and pre-sampling fixed weight. It estimates design variance, not a population confidence interval. Purposive desk-research corpora do not meet that design. SIDA's SSR benchmark also accepts `cohort_design: "PER_CONCEPT_HALF"` with no common split_size; original source data remain unavailable.

## Local quantitative execution

For selected local methods, `run_research.py status` exposes `local_execution`. Preview with `run_research.py --workspace STUDY quantitative --request FILE --run-id CR1 --basis BASIS`. Record the exact packet digest in `companion-reviews.json` as with a companion, then rerun with `--execute`. The same immutable `companion-runs/CR1` receipt and frontier/decision-brief inspection are used. Local packet `commit` is a SHA-256 digest of installed Python/R scripts and declared runtime metadata, not a Git SHA. A changed code or runtime digest makes prior receipts stale. Direct `quantitative_methods.py` remains an exploratory low-level interface. For the native RSKC dependency, configure one absolute installed `R_LIBS_USER` if needed; the installed package version is checked and the library path is included in the revision digest. The code digest is not a sandbox or proof of dependency binary integrity. No evidence promotion, paid provider calls or model calls occur in these numerical routes.
