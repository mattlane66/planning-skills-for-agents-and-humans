# Prospective evaluation of cumulative Lead User Research

## Decision and claims

Decide whether cumulative research and adaptive routing earn their setup and review costs. The primary comparison is C versus A. B versus A estimates the incremental value of study reuse and C versus B isolates the added routing policy. The deterministic exercise in this directory checks mechanics using invented cases. Treat its routing differences as design feedback.

| Arm | Study and evidence access | Research procedure |
| --- | --- | --- |
| A | New brief and common current-period acquisition window | Current Lead User Research skill, isolated study, current standalone search procedures |
| B | A plus the assigned frozen historical studies | Same Lead User study and acquisition policy plus revision-bound program synthesis |
| C | Same source access and frozen history as B | Same Lead User study plus cumulative synthesis, adaptive recommendations, and parallel referrals |

A data custodian freezes the full source window, the historical study corpus and the withheld audit originals before assignment. Record the historical corpus's acquisition and maintenance cost once. Charge access, reading, and review to B and C as incurred. Report both marginal and fully allocated costs under a declared amortization rule. Hold search permissions, providers, search limits, human review time, model versions, tool versions, and elapsed-time cap constant. Match briefs, acquisition frame, and deadlines across arms. Verify achieved effort with receipts.

## Cases, allocation and leakage

Use a held-out BuildMap block plus at least two unrelated domains. Include one positive transfer, one plausible but misleading similarity, and one setting in which cumulative work should have little value. BuildMap contrasts solo work, one person directing several agents, within-organization production work, and cross-organization work. Include interdependent and separable work, short-lived prototypes and production work. Freeze the evidence available to every arm before opening the historical treatment corpus.

The independent custodian will:

1. Record case IDs, inclusion rules, primary endpoint, sample-size basis, decision thresholds, substitutions, version hashes, budgets and analysis code in a timestamped registration before anyone sees outcomes.
2. Within each brief block, assign the three arms without replacement to three independent operator or runtime slots. Draw from all six permutations using a sequestered seed. Rotate slots across briefs, stratified by domain and viability of transfer. Keep all assigned slots in the analysis and record timeouts and failures.
3. Isolate operator accounts, session histories, local workspaces, search caches and research outputs. Screen the historical corpus for shared origins and temporally contaminated items. Give adjudicators the references needed to verify claims and keep treatment-specific labels, UI and run ledgers in a separate packet.
4. Hold back the original-source truth rows and subsequent observations. Do not provide outcome labels, specialist identities, future references, or adjudicator records to the operators. Record every emergency unblinding or common-outcome exposure.
5. Freeze outputs and costs before adjudication. Export fixed-format claim, evidence and decision packets using random case and item IDs. Audit for arm-identifying phrasing. Have raters guess assignment after scoring to measure the quality of blinding.

A statistician should choose the number of blocks using the smallest worthwhile change in the endpoint, a plausible paired-difference distribution, and precision or power targets. Use a small operational pilot to estimate workload and missingness before freezing the final sample. Keep pilot and prospective outcome pools disjoint.

## Adjudication packet

Two domain-capable adjudicators work independently. They inspect original source anchors and report PASS, FAIL, or UNASSESSABLE with the decisive locator and reason. A third adjudicator resolves disagreement before treatment is revealed. Record each initial rating, consensus, exclusion and disagreement. Research authors and fixture authors cannot serve as independent adjudicators.

| Outcome | Passing judgment or calculation |
| --- | --- |
| Valid lead-user discovery | One nonduplicate episode with an important trend, evidence of advancement relative to a baseline, and unusually high expected benefit. Record LU1 and LU2 separately. |
| Novelty | A specific mechanism or opportunity absent from the predeclared accessible comparison baseline. Require an accountable search of that baseline. |
| Evidence quality | Original supports the stated participant, setting, observed behavior, chronology and strength of inference. Flag hearsay, copied episodes, missing provenance, and inferred demand. |
| Transferability | The target domain shares the mechanism and required conditions. Document mismatches and evidence that varies context. |
| Counterexample | Original observably refutes or narrows the claim. A missing result or title is insufficient. |
| Unsupported conclusion rate | Unsupported consequential conclusions divided by all consequential conclusions. Report raw counts and empty denominators separately. |
| Provenance integrity | Successful source and revision resolution divided by audited consequential references. Preserve dependence among repeated origins. |
| Decision usefulness | Primary endpoint. A defensible recommendation or stop decision that would change, narrow, or avoid a concrete research or product decision under the common brief. |
| Cost | Unique originals inspected, total attempts, operator and re-review minutes, wall time, external calls and dollars. Retain acquisition and amortized history costs. |

An evidence-free plausible idea can be a discovery signal and should not receive empirical credit. An appropriate stop can pass decision usefulness. Record material privacy or gate violations as failures and review whether they invalidate the run.

## Analysis plan to register

Use the brief block as the unit. Report A/B/C counts, paired absolute differences and uncertainty for the primary endpoint. Use assignment-valid within-block permutation inference when the registered sample and actual randomization permit. Report B−A and C−B as secondary contrasts with a prespecified multiplicity policy. Report each domain and negative control descriptively. Preserve zero denominators and missing runs, and show both assignment-based and achieved-effort sensitivity estimates. Keep distinct origins together in sensitivity analyses.

Report costs jointly with decision usefulness, unsupported conclusions, and provenance integrity. A gain in novel output should not compensate for an integrity regression. Freeze quantitative acceptance margins, decision rules, missingness handling, minimum agreement, and stopping before recruitment. Publish the outcomes only under the data-use and consent terms agreed by the custodian.

## Release prerequisites

Before enrollment the custodian must verify participant and source permissions, allocate independent operators and adjudicators, seal the preregistration, and test the packet and analysis implementation using a separate fixture. This repository provides the protocol and operational harness. The empirical study, external enrollment, independent scoring, statistical sample-size assumptions, and registration are pending.

## Allocation and primary analysis commands

The independent custodian can fill a sealed registration using registration.example.json as a field example. Store the secret and outputs in a private directory. Use a newly generated 32-byte random secret. The allocator emits separate treatment assignments and opaque blind IDs. The custodian attaches the blinded original-source packets to those IDs before sending them for review.

~~~sh
python evals/lead-user-cumulative/trial.py allocate registration.json custodian-secret private-assignment.json blind-roster.json
python evals/lead-user-cumulative/trial.py analyze registration.json private-assignment.json adjudication.json primary-analysis.json
~~~

Each final adjudication row supplies blind_id, decision_usefulness, and decisive_locator. The analysis retains all assigned blocks, reports paired risk differences, computes a two-sided randomization test for C−A, and reports worst-case missingness bounds for that difference. The custodian should register separate procedures for the secondary outcomes and analyses. The example uses independent within-block assignment. A restricted allocation across blocks needs a permutation test that reproduces that restriction.


## Expert-led comparison (expert-v2; proposed successor design, not registered)

The original three-arm design above remains available as software-v1. The four-arm design is the intended next prospective effectiveness experiment. Do not mix arm letters between designs, pool their outcomes, or reinterpret a software-v1 allocation as expert-v2.

| Arm | Assigned workflow |
| --- | --- |
| A | Conventional expert-led Lead User Research using the same research brief and acquisition window; no agentic research controller or historical treatment corpus. |
| B | Standalone agentic Lead User Research, with current approved standalone methods and no historical treatment corpus. |
| C | B plus the frozen historical treatment corpus and reviewed cumulative synthesis, without adaptive routing. |
| D | C plus the frozen adaptive allocation policy choosing sequential referrals, parallel referrals, other eligible methods and stopping. |

Assign all four workflows without replacement within each brief block, using four independent operator slots eligible for **every** assignment. Match researcher expertise and access permissions; train all operators on their assigned workflow using disjoint practice cases. Do not assign experts exclusively to A and then analyze as if assignment were exchangeable. Record operator and model time separately and apply a common predeclared resource envelope, including human review, labor and amortized history cost. Report achievable cost as well as achieved effort. If operators cannot be randomized to every workflow, redesign the allocation and inference before registration.

The primary contrast is D−A in the proportion of briefs with independently adjudicated useful decisions, on an all-assigned-block basis. Report B−A (agentic workflow), C−B (cumulative history), D−C (adaptive allocation), and D−B (cumulative plus allocation) as secondary contrasts. The four-arm trial cannot isolate parallelization from other adaptive decisions: conduct a disjoint, matched-budget routing-policy experiment against sequential and parallel comparators before freezing D, or preregister a separately powered randomized component experiment. Do not select or tune D on the held-out prospective cases. Preserve counterexamples and unsupported claims as integrity outcomes.

The expert-v2 test conditions each pairwise comparison on the assignments to the other two arms. Under the pairwise sharp null, each discordant pair contributes an independent fair sign. For k discordant blocks with w wins and l losses, the exact two-sided probability is twice the lower Binomial(k, 1/2) tail through min(w, l), capped at one. This requires independent uniform assignment within blocks, no interference, and the registered missing-as-no-credit endpoint. The secondary family uses Holm adjustment. See the [conditional multi-arm randomization design](https://cran.csail.mit.edu/web/packages/ri2/vignettes/ri2_vignette.html#why-conditioning-on-the-two-arm-comparison-matters).

Register the extended analysis by supplying acceptance in the expert-v2 registration. Define confidence, secondary_alpha, minimum_agreement, maximum_unsupported_rate, minimum_provenance_rate, maximum_incremental_cents, labor_cents_per_hour, and currency. Independently justify the numbers, eligible roster, sample size, resource envelope, and smallest worthwhile difference before sealing. There are no trial defaults for these decisions. Keep each operator in a distinct block slot and independently establish that the roster prevents cross-workflow interference.

Use analyze with --verify-secret and --outcomes for the registered analysis. The custodian recomputes the private assignment from the sequestered seed, reconciles each final adjudication with two masked initial judgments and any third adjudicator, and supplies a separate masked cost ledger. The input field contracts are in trial_outcomes.py. Unknown denominators and missing cost records remain unknown. Labor and review cents are computed from separately recorded minutes and the registered common rate, plus direct expenditure and allocated historical cost. A conservative Hoeffding interval covers the assignment-mean paired contrast for independent blocks, conditional on the registered roster. It does not extrapolate to new domains. Missingness bounds separately show the effect of assigning credit to all unresolved outcomes in either arm. A gain in decision usefulness must clear the registered minimum and the cost, privacy, provenance and unsupported-claim checks. Independent custody and approval of the primary and secondary analyses remain prerequisites for live use.

Use registration.expert.example.json as an explicitly synthetic format example with four slots per block and design expert-v2. The same allocation and analysis CLI commands apply. The custodian must verify exact receipt, assignment, blinded packet, source permissions and analysis code independently before any live run; registration hashes are local bindings, not external preregistration receipts.

Use the mask operation after the independent custodian has screened operator prose and source locators for identifying details and treatment cues. It recomputes the private assignment, rejects unknown or duplicate slots, emits only opaque IDs, decisions, claims and source locators, and hashes the masked packet. The companion receipt records omitted slots. Screen the actual exported text before circulation: structural masking cannot establish effective blinding or human consent.

~~~sh
python evals/lead-user-cumulative/trial.py mask registration.json custodian-secret private-assignment.json submissions.json masked.json packet-receipt.json
~~~

Each operator submission includes the registered block, assigned slot, decision statement, and claims. Each claim contains claim and source_locators. Keep all private files with the custodian.
