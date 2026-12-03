# Independent multiclass PPI++ verification

Executed 2026-12-02 by a reviewer who did not implement the operation. The intercept-only oracle and its expected outputs were written from the original paper before the local implementation was inspected. The paper is arXiv:2311.01453v2, printed p. 7, §3.1 Eq. (6) and Example 3.4, with pooled inference under §3 Algorithm 1 and signed tuning under §6.2 Eq. (8) and the one-step expression following it. This report was restored in the 2026-12-03 workspace. The two native receipts were recovered byte-for-byte, as verified by their original file hashes. [Official v2 paper](https://arxiv.org/html/2311.01453v2)

Example 3.4 uses the class-specific feature block as sufficient statistic and log-sum-exp as the partition. Adding one common coefficient vector to all class blocks leaves every fitted probability unchanged, so the checked operation sets the last declared class block to zero. This identifies the reported class contrasts while preserving the original softmax probabilities. The implementation uses the declared reference coordinates for trace tuning, whose metric can change with a different reference. Its optional probability-vector predictions use expected one-hot sufficient statistics, a linear extension of the paper's class-valued predictor.

## Exact native execution

Behavioral Simulation base `4f2d7b978773f012687aab50261f850338b88233` with local feature bytes. The native entry was `python behavioral-simulation/scripts/mathematical_evaluation.py input.json output.json`. Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0.

| Reviewed script | SHA-256 |
| --- | --- |
| `mathematical_evaluation.py` | `402d829cd504c70e4e8f514bdfcaa87accee5873a796205f7c83cc4c7994e45c` |
| `ppi_multiclass.py` | `4504c7407e95ea3ce88695b710c2809a7ceaddacc0970b2436c0456b57a4d011` |
| `ppi_linear.py` | `5c906f08b49efb351ef02406d7ff4c789b13c03ba52f4ca49290fe16e969668c` |
| `ppi_joint.py` | `8ae319ec399ed8e10d13ffcec06ace374ab077dbdd176c5d0b4e22e68feea965` |

For intercept-only hard predictions, the oracle computes the fitted probabilities by adding the fixed-weight prediction mean difference to the human class fractions. It obtains log contrasts and their Jacobian directly from probability ratios and builds the labeled and pooled-prediction sandwich terms using exact rational covariance. The fixed control has ten labeled and eight unlabeled units with weight .4. It yields the same fitted probabilities `(A=.57, B=.20, C=.23)` using either reference B or C. Under reference B, the expected coefficients are `(1.0473189942805592,.13976194237515863)` and the covariance is approximately `[[1.255011608510,1.253635901348],[1.253635901348,2.029689140937]]`. Both reference choices matched coefficients, covariance, implied probabilities and all marginal interval endpoints. The same fixture encoded as nearly normalized probability vectors matched the hard-prediction calculation.

A balanced three-class control with cyclic predictions and seven unlabeled units has signed trace weight `−.18865248226950354`. Applying one Newton step at the classical equal-probability fit gives expected coefficients `(−.16170212765957448,.08085106382978724)`. The CLI matched these, the negative signed weight, the sandwich covariance and the intervals. With one class absent in human outcomes and fixed weight zero, the finite solution does not exist. The CLI refused the separated case and wrote no output. It also refused a supplied probability vector totaling .6. Successful runs retained the unassessed validation status and disallowed grade promotion.

The distinct saturated two-stratum control used 18 labeled and 19 unlabeled rows, unequal group masses across samples, genuinely soft probability vectors with entries .8/.1/.1, and a group indicator scaled by 16. The oracle solves separate group sufficient-statistic equations and analytically maps the grouped inverse Hessian to class-major intercept/slope coordinates. It uses exact pairwise differences for the covariance, with the pooled group masses in the inference Hessian. The maximum absolute discrepancies were `5.02e-15` for all four coefficients, `1.78e-15` for all sixteen covariance entries, and `5.77e-15` for all eight marginal interval endpoints. The dispatcher returned the four-dimensional optional joint region. Its geometry was outside this multiclass oracle.

| Fixture | Labeled outcomes | Labeled predictions | Unlabeled predictions |
| --- | --- | --- | --- |
| Fixed intercept | `AAAABBBCCC` | `ABBCABCBBC` | `AAAAABBC` |
| Signed intercept | `ABCABCABCABC` | `BCABCABCABCA` | `AAAABBC` |
| Separated intercept | `AAAAABBBBB` | `ABBCABCBBC` | `AAAAABBC` |
| Saturated stratum 0 | `AAAABBBCCC` | `ABBCABCBBC` | `AAAAABBC` |
| Saturated stratum 1 | `AABBBCCC` | `ABBBBACC` | `AABBCCCCCCC` |

The outcome and prediction strings are row orders. Intercept-only designs use `X=(1)`. The saturated designs use `X=(1,16g)` for stratum `g=0,1`. Its listed predictions denote the class receiving .8, with .1 for the other classes. All calculations are over distinct disjoint rows. Fixed weights are .4 except for the separated intercept case, which uses zero.

| Artifact | SHA-256 |
| --- | --- |
| [Intercept native receipt](ppi-multiclass-native-receipt.json) | `e7adec878fc12b15affd517859c2f13134621bdce6294cdde36713ba525d33e3` |
| [Two-stratum native receipt](ppi-multiclass-group-receipt.json) | `3834e4186222875b9f93d569584858362515ed4198ef1513a4b20e7489118718` |

These tests verify the sampled local computation, identified reference-class contrasts, covariance, and native dispatch. Original-data reproduction, empirical coverage, and execution by the exact-pinned Lead controller require separate evidence.
