# Independent behavioral mathematics and state retest

Executed 2026-12-01 through `mathematical_evaluation.run` on local working bytes. The local retest copy had no Git metadata. This report was restored on 2026-12-02 from the review records.

| Checked script | SHA-256 |
| --- | --- |
| mathematical_evaluation.py | `8cd0d77e70b85131d76fe477223be673c984b661129e29b3e08578b106d471dc` |
| smallville_state.py | `7a9cd3517bf4f49b848b405535533cd2bd8e4d5efa1ec909fbc482a6fa0b385d` |
| ppi_odds.py | `43fdff7f5a56b8c88cee3e11e7c42255b85dfae64f73c6ff59346e2d59f3949b` |
| ppi_poisson.py | `63631e26f1c3fbe7018f5bbd170dda26c1f2b17de4e52ff9db651cf5d7e7e1fd` |

- **PPI++ scalar rescaling.** A rational oracle independently verified weight, mean, variance, and degeneracy on the IR-01 counterexample at nine signed scales `[-1e308,-1e170,-1e-200,-1e-308,1e-308,1e-200,1,1e170,1e308]`. It also verified translation by `2^52` with unit gaps around the base. All passed.
- **Conditional odds.** From seed 208, 500 seeded unequal labeled/unlabeled by-stratum fixtures used group sizes (4,3)/(5,6). An exact-Fraction oracle independently calculated point estimate, tuned mean variance with pooled prediction samples, and the delta transformation. 401 passed, including 396 nonzero weights. 99 were correctly rejected for rectified rates outside the open interval (0,1).
- **Canonical Poisson.** From seed 274, 60 fixed and 60 one-step unequal-mass saturated two-feature cases matched the exact group sufficient statistics, trace weights, one Newton step where applicable, all covariance entries, and interval endpoints. The one-step set included 32 negative trace weights.
- **Smallville state.** 500 randomized three-focus traces matched code extracted from the pinned author implementation at `fe05a71d3e4ed7d10bf68aa4eda6dd995ec070f4`. Both sides received known relevance alongside tied timestamps and mixed events and thoughts. 359 separately computed due-reflection traces matched. Grid parity was exhaustive for 3×3, 4×2, and 2×4 obstacle masks and ordered passable endpoints. All 16,272 connected paths matched exactly, and all 4,464 unreachable pairs returned the local explicit unreachable convention. Distances 149–153 matched the author path cap at 151 with explicit local null in place of the author’s end-only sentinel. [Pinned author code](https://github.com/joonspk-research/generative_agents/tree/fe05a71d3e4ed7d10bf68aa4eda6dd995ec070f4)
- **Additional Poisson finding.** Fixed weight .2 and indicator columns A and B. Five labeled A counts `[2,4,3,5,6]*s`, three labeled B counts `[9,10,7]*s`, three unlabeled A and seven unlabeled B, all proxy counts 1. Analytic rates `(2.5s-.065)/.56` and `(3.25s+.065)/.44`. Ordinary scales and `1e12` pass. At `1e18` the solver fails to find finite descent, and at `1e25` the unscaled feasibility check falsely reports that no finite interior solution exists. Bound the initial log-rate trial change and normalize the right-hand side of the feasibility check, or define the supported numerical range explicitly. See the 2026-12-02 cap receipt for checked later bytes.

These controls establish mathematical and deterministic author-state parity in the sampled operations. Empirical coverage, provider-driven Smallville execution, full original-data reproduction, and the exact-pinned Lead controller are outside this retest receipt.
