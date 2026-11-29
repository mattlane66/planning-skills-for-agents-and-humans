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
