# Independent Paulus repeated-indicator PLS null-model verification

Executed 2026-12-03 by a reviewer who did not implement the operation. The reviewer read Paulus, Jordanow, Heidenreich and Janz (2025), version of record pp. 952–953, §§5.4–5.5 and derived the analytical fixture before opening the local runtime. §5.4 specifies a full Type II measure with six first-order reflective facets, then formative AoT, HBE and lead userness. §5.5 specifies a separate Type IV short form with six selected indicators, directly formative for AoT or HBE, which in turn form lead userness. Both specify repeated-indicator null models. The subsequent two-stage models with antecedents and outcomes are distinct. [Version of record](https://doi.org/10.1111/caim.70006)

## Versioned local convention

The checked method is `PAULUS_REPEATED_INDICATORS_PATH_WEIGHTED_PLS_NULL_MODEL` with `UNIT_SAMPLE_SCORE_VARIANCE_AND_POSITIVE_KEYED_SUM`. It instantiates the declared graph and repeats indicators in the parent and top blocks. The full form uses Mode A for the six reflective blocks and Mode B for the three formative blocks. The short form uses Mode B for all three blocks. Both forms initialize the standardized indicator blocks with equal weights, take incoming inner weights from regression on all of the current target's parent scores and outgoing weights from score correlations, then convert the adjacent weighted scores to an inside estimate. For Mode A, indicator-on-inside simple regression is proportional to covariance across indicators in a block. For Mode B, the inside estimate is regressed on the jointly included indicators. After each outer update the score is normalized to sample variance one and oriented to correlate positively with the keyed item sum. Updates are simultaneous, with maximum coordinate change tolerance `1e-10` and 2,000-iteration cap on the reviewed bytes. This path-weighting variant follows standard PLS mechanics. The exact SmartPLS 4 configuration for the reported fit was outside the available inputs. [Path weighting Eq. C.4](https://cits.tamiu.edu/kock/pubs/journals/2018/Kock_Hadaya_2018_ISJ_SampleSizePLS.pdf#page=29) · [Lohmöller algorithm reproduced by SmartPLS](https://smartpls.com/documentation/algorithms-and-techniques/core-algorithm/pls/)

## Native execution

Lead User Research base `354f5e010579bdd0071fb4261e02ac2edbb6837a` with feature working bytes. The local native JSON entry `lead-user-research/scripts/quantitative_methods.py` dispatches `paulus_repeated_indicator_pls`. Python 3.12.16 and NumPy 2.3.5. The ready-to-install skill copy of the runtime had the same hash.

| Script | SHA-256 |
| --- | --- |
| `paulus_pls.py` | `477bb22fa6cb098bef0267006e728f0e9d8b209439ce3a9d418ba1570a6f2220` |
| `quantitative_methods.py` | `240cf64c7d5baa393beac82cc1ddc2797dcfbb84590e991774a245e6b593558a` |
| `paper_procedures.py` | `269596ada6cf130d4fd8938b40d72cf2f912a15f376e2f01d111f595e8d376ca` |

**Analytical fixed-point control.** The 64 independently constructed rows have indicator correlations of .2 within the ahead-of-trend branch, .5 within the high-benefit-expectation branch, and .1 across branches. Hadamard contrasts create these correlations without simulation error beyond roundoff. For an indicator block `j`, let `sⱼ²=∑ₐ∑ᵦ Rₐᵦ` over the block. The repeated equal weights `1/sⱼ` give unit scores and are an analytical fixed point under exchangeability within each branch. Each parent score is the sum of its children scaled by coefficients `s_child/s_parent`, so its analytical in-sample `R²` is one. The native output matched all weights, loadings, construct correlations, inner paths, indicator VIFs, antecedent VIFs and `R²` values to a maximum absolute difference of `2.67e-15`. In the full form, the top-level AoT/HBE coefficients were `.5067117097095323/.7352146220938073`. In the short form, they were `.5916079783099617/.7071067811865475`. Some exact-reuse cases printed `R²=1.0000000000000004`, the observed float roundoff scale.

**Nonstationary respondent-level control.** Additional independent orthogonal contrasts make individual indicators nonexchangeable. The reference works directly on participant score rows and uses QR regressions for incoming weights, the Mode A/B outer steps and direct residual-regression VIFs. It standardizes scores from actual row variance. The native fixed point and the independently computed one agree within the tabled absolute errors. The stricter oracle convergence tolerance was `5e-13`.

| Form | Native / reference iterations | Maximum movement from equal seed | Maximum weight error | Maximum loading error | Maximum path error |
| --- | ---: | ---: | ---: | ---: | ---: |
| FULL_30 | 294 / 396 | 0.0308121 | 1.83e-9 | 9.32e-10 | 6.34e-9 |
| SHORT_6 | 276 / 346 | 0.907435 | 9.14e-10 | 1.16e-9 | 1.97e-14 |

The CLI rejected a singular matrix, a positive definite but ill-conditioned matrix with minimum eigenvalue about `1e-12`, a zero unit-diagonal entry and an unattested complete-case sample. Every rejection exited nonzero and produced no JSON result. Every successful case retained the exploratory evidence role and disallowed grade promotion.

[Analytical oracle](paulus-pls-analytic-oracle.py) · [Native checks](paulus-pls-native-retest.py) · [Native analytical receipt](paulus-pls-native-receipt.json) · [Independent respondent-level QR replay](paulus-pls-qr-retest.py) · [Native QR receipt](paulus-pls-qr-receipt.json)

This verifies the named adaptation on controlled input through the local native entry point. Exact original reproduction would require the original complete questionnaire data, authorized item keys and SmartPLS project settings. The operation has no respondent-level preprocessing or bootstrap uncertainty, implements no structural outcome analysis, and provides no empirical evidence about the published sample. High in-sample fit in these controls follows from repeated reuse of indicators and has no independent predictive implication.
