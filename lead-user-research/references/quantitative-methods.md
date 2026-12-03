# Quantitative research tools — first implementation slice

Run `python lead-user-research/scripts/quantitative_methods.py request.json output.json`. This is a read-only analysis of a supplied, permissioned corpus; it writes a new output only. Record source IDs, coding provenance, missingness, units, version, assumptions and independent inspection in the existing analysis-run records. No output establishes LU1/LU2 or need qualification.

| Operation | Input | Method and limit |
|---|---|---|
| ward | rows [{id,vector}] | Ward (1963), DOI 10.1080/01621459.1963.10500845; increase in Euclidean SSE. No Jaccard or unknown-to-zero conversion. Explicitly bounded reference implementation; inspect dendrogram, alternative coding and stability separately. |
| semantic_neighbors | rows [{id,vector}], k | Exact cosine neighbors; modern exploratory extension inspired by von Hippel/Kaulartz, DOI 10.1016/j.respol.2020.104056. Not a reproduction of Descartes or a trained need extractor. Record encoder/version and audit independent labels and misses. |
| betweenness | nodes, edges [[a,b]], directed | Unweighted observed network betweenness, inspired by Kratzer et al. DOI 10.1111/jpim.12291; Brandes algorithm DOI 10.1080/0022250X.2001.9990249. Declare edge meaning, graph boundary, time and missing edges. |
| route_yield | rows [{trial_id,route,cost,cost_unit,success}] | Descriptive observed search yield per common measured cost, not expected value or a proven optimal policy. |

For a relevant uncertainty use these in Phase B (network, retrieval and referral comparison) or E (clustering). Do not invoke indiscriminately. In Phase B never treat score or a cluster as evidence. In E compare alternatives and retain contradictory episodes.

Remaining: scalable search/indexing and validated extraction, search optimization with measured uncertainty and independent benchmark, graph robustness/community detection, Ward stability and sensitivity, Fang exact method replication, Paulus authorized instrument and scoring, controlled analogue novelty/applicability and hypothesis-testing experiments. See the cross-repository program ledger. Tests are arithmetic fixtures, not proof of research efficacy.

## Extended methods

The same CLI dispatches these operations. The exact input fields are in quantitative_extensions.py and its tests; retain actual source refs and audit labels in the analysis record. These are explicit adaptations, not reproduction of inaccessible paper-specific models.

| Operation | Procedure |
|---|---|
| cluster_sensitivity | Ward cut and adjusted Rand index across two predeclared complete encodings of the same episode IDs |
| graph_sensitivity | normalized betweenness under each observed edge deletion; bounded graph |
| screening_audit | precision/recall/F1 on adjudicated originals by stratum, unknown count retained |
| route_bootstrap | search sessions resampled within route, descriptive yield percentile intervals; independent sessions must be attested |
| decision_information | finite expected value of sample information less cost, using explicitly supplied state probabilities, likelihoods, utilities in one unit |
| keyed_scale | generic authorized reverse-keyed facet means and complete-case Cronbach alpha, no Paulus-specific item key or factor model |
| matched_review | paired novelty/applicability or other separate metrics, exact sign test conditional on independent pairs |

Controller uncertainties SEARCH_ROUTE_EFFICIENCY, SCREENING_ERROR, EPISODE_STRUCTURE, NETWORK_BROKERAGE, SCALE_RELIABILITY opt into quantitative_analysis only with their declared inputs. A recommendation does not execute or validate data. Use the existing analysis_runs.json and source/evidence references, not scores as evidence. Exact reference models and controlled comparisons remain open.

## Closer source-procedure implementations (2026-11-29)

Primary documents rechecked: [von Hippel, Franke & Prügl working paper](https://research.wu.ac.at/ws/files/19803900/vonhippel_franke_pruegl_pyramiding.pdf) §§4.4–4.5 (published DOI 10.1016/j.respol.2009.07.005); [von Hippel & Kaulartz](https://sites.insead.edu/facultyresearch/research/file.cfm?fid=66983) Table 3, §5.5 and filtering appendix; [Paulus et al.](https://doi.org/10.1111/caim.70006) §§5.3–5.5. The latter uses reflective first-order facets but formative higher-order constructs; the short form has single formative indicators. A generic facet mean or alpha is not the published hierarchy or a universal scoring key.

- pyramiding_replay: referrals mapping all roster members to one nominated member/self/null; targets known independently, draws and seed. Follow unvisited referrals and restart randomly on dead ends/cycles. Report unique contacts and paper-style extra confirmation step separately. Compare against full parallel screening and sequential random screening's exact expected first-hit position. Cannot reconstruct published 18 cells without original referral matrices.
- innovation_filter: rows with id/text, domain-expanded innovation_terms, first_person terms, max_token_gap. Two-stage concept then first-person proximity filter, with all selected IDs and source expert-review boundary. Approximation of their semantic/syntactic filtering, not the original trained word-space model. Preserve low-rank and negative samples.
- indexed_interest: term, period, comparison_id, index, benchmark_index, posts. Common benchmark ratio; zero denominator remains unknown. Counts and relative interest remain distinct from need, demand and adoption.
- reflective_measurement: supply fitted standardized loadings by reflective facet; AVE and composite reliability under uncorrelated-error assumption. No fitting of higher-order PLS or reproduction of factor weights. Keep formative VIF/weights, CFA/HTMT and predictive tests separate.

## Paulus §6 inventory comparison

`paulus_inventory_comparison` compares HLU with one to seven declared comparator inventories on one or two outcomes and common complete respondent rows with numeric controls. Declare mode FIXED_SCORES or DECLARED_MODEL_SPECIFIC_SCORES, complete_case_attested, score_basis, inventories, control_names, outcome_names, rows. Fixed rows contain respondent_id, controls, inventories and outcomes. Model-specific rows instead contain model_scores keyed by each singleton inventory and each HLU+comparator; each value contains inventories and outcomes, and score_basis maps model keys to upstream provenance. Standardized OLS R², coefficient, classical t and within-model nested f² are computed. Cross-model refit score differences are descriptive only. Not a SmartPLS refit, bootstrap, out-of-sample validation, or original-data reproduction. [Paulus et al. §6 Table 2](https://doi.org/10.1111/caim.70006). Use independently authorized keyed scores.

## Paulus local two-stage structural comparison

`paulus_two_stage_pls`: explicit local stage 1 repeated-indicator null model followed by a disjoint two-indicator HLU Mode B composite connected to declared fixed single-score antecedents and outcomes. Provide form FULL_30 or SHORT_6, indicator_order, facets, dimensions, antecedent_names, outcome_names, score_basis, complete_case_attested, independent_respondents_attested, rows with unique respondent_id and indicators/antecedents/outcomes mappings, bootstrap_draws (default 5000, 0 for point fit), and seed. Both stages are refitted per complete respondent-row draw with positive keyed orientation. Failed draws are counted, never replaced; any failure suppresses the nominal bootstrap intervals. This is a declared adaptation of §§5.4–5.5, not the original SmartPLS project or authorization to invent item keys. Structural associations are in-sample, and not qualification or predictive evidence.
