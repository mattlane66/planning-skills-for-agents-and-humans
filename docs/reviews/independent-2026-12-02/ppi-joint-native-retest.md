# Independent PPI++ joint confidence retest

Executed 2026-12-02 by a reviewer who did not implement the feature. Before inspecting implementation, the reviewer read arXiv:2311.01453v2 §4, following Corollary 3 on printed page 9, and wrote the independent correlated two-group oracle. The official v2 PDF inspected had SHA-256 `5c9dc26aa1a537785d34b1d690a7387cf21e0493f0a3f945905dc556d30e70bd`. [Versioned source PDF](https://arxiv.org/pdf/2311.01453v2)

With center `θ̂`, dimension `d`, and estimator covariance `V=Σ̂/n`, the ellipsoid contains displacements `δ` with `δᵀ V⁻¹ δ ≤ χ²(d,1−α)`. It needs invertible covariance and the paper's regular asymptotic conditions. The union-bound rectangle extends each coordinate by `z(1−α/(2d)) √Vⱼⱼ` on both sides. Its coverage guarantee uses the marginal asymptotic limits and does not require the covariance inverse. Both definitions apply to the estimator covariance without another sample-size division.

## Exact execution

Behavioral Simulation base `c4f1a735e98ae3f7de7a801972656044064ed069`, with local feature bytes. Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0.

| Script in `behavioral-simulation/scripts/` | SHA-256 |
| --- | --- |
| `mathematical_evaluation.py` | `8cd0d77e70b85131d76fe477223be673c984b661129e29b3e08578b106d471dc` |
| `ppi_joint.py` | `8ae319ec399ed8e10d13ffcec06ace374ab077dbdd176c5d0b4e22e68feea965` |
| `ppi_linear.py` | `a323c4281c137b6f39a372b0e0aba627102d0287ae598cf9eaf9e67f79254192` |
| `ppi_logistic.py` | `319ca2837bd02ae8b232b9258f2df632e4f5da611d422bdc22f3fe122e55f6ed` |
| `ppi_poisson.py` | `768d2e5df2294fd0f001b1ce2269d27b570321e6acabf10fafebd17606328935` |

The [oracle](ppi-joint-analytic-oracle.py) derived the quadratic model with intercept and group indicator from observations `[1,2,6]` in A and `[0,4,8]` in B at fixed `λ=0`. Group mean variances `14/9` and `32/9` transformed to correlated intercept/slope covariance `[[14,-14],[-14,46]]/9`. The fitted center was `(3,1)`. The two-dimensional chi-square cutoff at 90% has closed form `−2 log(.1)=4.605170185988091`. Returned standardized geometry gave Mahalanobis-squared values `2.5714285714285716`, `7.071428571428573`, and `4.605170185988091` on independently derived inside, outside, and boundary displacements. The rectangle used `z(.975)=1.9599639845400543` and returned approximately `[.5554954265,5.4445045735]` and `[−3.4310408327,5.4310408327]`.

- Constant B outcomes `[4,4,4]` yield rank-one covariance `[[14,-14],[-14,14]]/9`. The CLI withheld the ellipsoid with `SINGULAR_OR_ILL_CONDITIONED` and returned the independently calculated Bonferroni rectangle for both positive marginal variances.
- Constant-zero A outcomes and centered B outcomes `[-1,0,1]` yield diagonal covariance `diag(0,2/9)`. The CLI explicitly withheld both sets with `ZERO_MARGINAL_VARIANCE`, a declared boundary outside the regular marginal coverage guarantee.
- Independent correlated Bernoulli and Poisson controls also matched both coefficient estimates, all covariance entries, the Cholesky geometry and thresholds, and all Bonferroni endpoints. The Bernoulli oracle used group log odds and exact variance `1/(nⱼ pⱼ(1−pⱼ))`. The Poisson oracle used group log means and divided the group mean variance by the squared rate. Labeled and unlabeled group masses were matched for these pooled-Hessian controls.
- Five enabled and four disabled runs passed through the native JSON-file CLI. Disabled cases omitted the optional joint field. Every response retained the unassessed validation status and disallowed grade promotion.

[Native runner](ppi-joint-native-retest.py) · [Full execution output](ppi-joint-native-receipt.jsonlog). Receipt SHA-256 `542fcc5c098bd496713e5d1547d31f7cb175a1c32dfb3c6cdec5fffac61b1a5a`.

The test verifies the sampled two-dimensional mathematical geometry and native dispatch. It does not establish empirical coverage, reproduce original datasets, exercise §5 test inversion, or run the Lead controller at a published pin.

## Source inventory correction

The same official arXiv v2 PDF and HTML both contain Example 3.4, multiclass logistic regression, on printed page 7, §3.1 after Eq. (6). This corrects the contrary statement in the first source review. The K-block sufficient-statistic softmax procedure requires its own applicable disposition and an identified parameterization for the common-block-shift invariance. [Official HTML source](https://arxiv.org/html/2311.01453v2)
