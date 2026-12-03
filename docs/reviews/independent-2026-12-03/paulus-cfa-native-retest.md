# Independent Paulus reflective CFA verification

Executed 2026-12-02 by a reviewer who did not implement the method. This report and its numeric receipt were reconstructed from verified original tool output on 2026-12-03 after a workspace reset. The original full matrix receipt was lost. Its SHA-256, `9f6a372d60771b7bf94cf9a989293eb215759be1064852f019f414bf95437c3e`, identifies the original execution artifact. [Restored receipt summary](paulus-cfa-native-receipt-restored.json)

Paulus, Jordanow, Heidenreich and Janz (2025), version of record pp. 949–950, §4.3 describes a 30-item measurement inventory with five indicators for each of six first-order reflective facets. Exploratory and confirmatory samples had 148 and 149 respondents respectively. The CFA used Basic CB-SEM in SmartPLS 4.0 and referenced supplemental Tables A5–A8. The local operation verified here fits the six correlated first-order reflective factors using explicitly named Gaussian Wishart ML on standardized covariance. It estimates no formative AoT, HBE or overall lead-userness weights. The authors describe those higher-order formative constructs elsewhere in the paper. Neither the original respondent sample nor the SmartPLS project was used in these controls. [Version of record](https://publikationen.sulb.uni-saarland.de/bitstream/20.500.11880/40817/1/Creat%20Innov%20Manage%20-%202025%20-%20Paulus%20-%20Measuring%20Lead%20Userness%20%20Development%20and%20Validation%20of%20a%20Hierarchical%20Scale.pdf#page=7)

## Exact native execution

Lead User Research base `13873cef2a881483db96378a97c608c4f4cccacb` with local feature bytes. The JSON-file CLI `lead-user-research/scripts/quantitative_methods.py` dispatches operation `paulus_reflective_cfa` through `paper_procedures.OPERATIONS`. The two packaged copies of the CFA source had the same hash when reviewed.

| Script | SHA-256 |
| --- | --- |
| `paulus_cfa.py` | `83f79dbcb0b1727ef66338183520f4d485ca0b9dbc6ab6d71eeeddb3bf1d52db` |
| `paper_procedures.py` | `2fda3c4e561a5ed1e9c648cde67ecddb5d498d4d7ba531ae6f413e3098505a63` |
| `quantitative_methods.py` | `240cf64c7d5baa393beac82cc1ddc2797dcfbb84590e991774a245e6b593558a` |

Before inspecting the runtime the reviewer generated a full-rank known covariance `R=ΛΦΛᵀ+Ψ`. It has heterogeneous positive loadings, six correlated unit-variance factors with both positive and negative correlations, and unequal positive diagonal error variances `1−λᵢ²`. It yields 30 loadings, 30 error variances and 15 factor correlations. The model degrees of freedom are `465−75=390`. The independent perfect-fit metrics are zero normal-theory discrepancy, RMSEA and SRMR, and CFI one. The complete-case (n=181) is a test input. The reviewer fit this control and a version with permuted components and item scales from .25 to 16. Both matched with the same maximum differences. Standardized loadings differed by `2.06e-8`, factor correlations by `2.61e-8`, uniquenesses by `3.07e-8` and implied covariance by `3.34e-8`. RMSEA was zero, CFI one and SRMR approximately `7.51e-9`.

The second analytical control introduces a rank-two cross-facet residual perturbation orthogonal to the model tangent directions at the known fitted covariance. Unit-normalized residual contrasts produce whitened eigenvalues `±.12`, so the independently computed stationary ML discrepancy is `−log(1−.12²)`. This is a stationary-target check on this fixture. It does not characterize global optimizer convergence. A synthetic `n=100001` makes the excess fit chi square positive so that all reported indices have informative nonzero values.

| Metric | Independent calculation | Native CLI |
| --- | ---: | ---: |
| ML discrepancy | 0.014504686202881721 | 0.014504686202890582 |
| Chi square | 1450.4686202881721 | 1450.4686202890582 |
| RMSEA | 0.005214547255928563 | 0.005214547255930742 |
| SRMR with diagonal included | 0.00342423948525364 | 0.0034242394859819794 |
| CFI | 0.999007956038249 | 0.9990079560382481 |

The native CLI rejected the singular/unattested covariance, zero indicator variance, and duplicate indicator order cases without an output file. Successful results kept the exploratory evidence role and disallowed grade promotion.

[Analytic covariance oracle](paulus-cfa-analytic-oracle.py) · [Native oracle and replay](paulus-cfa-native-retest.py). This execution supports numerical correctness of the sampled first-order adaptation. The original SmartPLS fit, original data reproduction and empirical validity require separate evidence.
