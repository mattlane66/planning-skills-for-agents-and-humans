# Post-release verification — 2026-12-03

Scope: v1.8.0, commit `bdc0555543a332a05a65f510ab2148a65661a26d`. This is a partial verification record, not full scientific acceptance or authorization to widen release claims.

## Independent WTP ANCOVA numerical control (L4-12)

The released `lead-user-research/scripts/paulus_ancova.py` was retrieved and executed locally. Its Git blob hash matched the exact released tree: `df5861f84158cc8f563b96dd49efe9aeed15fe8b`. SHA-256: `8857eca4148502c84ceef5d25051df965b497fa7b50da76cda999eeec5b7c173`. NumPy 2.3.5, SciPy 1.17.0, mpmath 1.3.0.

A separate numerical oracle solved the unscaled normal equations with exact rational Gaussian elimination, calculated residual sums of squares directly, derived the variance of the group coefficient from the inverse Gram matrix, and evaluated F tails with a 50-digit regularized incomplete beta function. This differs from the implementation's centered/scaled least-squares and QR covariance calculation. Sixty deterministic, imbalanced, correlated-control designs with one to three controls and 13–29 rows were tested. Relative and absolute tolerance: 1e-10. All 60 passed.

| Quantity | Maximum absolute error |
|---|---:|
| Group coefficient | 6.294964549624638e-14 |
| Standard error | 2.6645352591003757e-15 |
| Full SSE | 2.2737367544323206e-13 |
| Reduced SSE | 3.410605131648481e-13 |
| Total SSE | 3.637978807091713e-12 |
| Group F | 1.2434497875801753e-14 |
| Omnibus F | 2.842170943040401e-14 |
| Group p | 8.881784197001252e-15 |
| Omnibus p | 2.7755575615628914e-16 |

Reproducible fixture generation uses Python random.Random(6312). For i from 0 to 59: n=13+i%17, k=1+i%3; initialize n groups with the first n//3+i%3 set to one and the remainder zero, then shuffle. For each group g generate k controls z_j=randrange(-7,8)+g*(j+1) for zero-indexed j; generate all controls before outcomes. For each row set y=100+3*g+sum((j+1)*z_j)+randrange(-9,10). Use the same rows for the full, group-omitted, and intercept-only fits. The two F statistics use their respective numerator degrees of freedom 1 and k+1 and residual df=n-k-2. This was an independent arithmetic control, not a human adjudication or original-data replication. The new check executed the kernel directly, not the native CLI. Concept clustering, selection effects, original-data parity and empirical effectiveness remain open.

## Release evidence

- All three coordinated PRs are merged: [Lead #195](https://github.com/mattlane66/planning-skills-for-agents-and-humans/pull/195), [Behavioral #4](https://github.com/mattlane66/behavioral-simulation-for-agents-and-humans/pull/4), [SIDA #26](https://github.com/mattlane66/scaled-interview-data-assistant/pull/26).
- Main companion commits: Behavioral `f74e52e7bc52759ed40d904c0bd26154632eb11f`, SIDA `667a4d933bc4b4c7e8f89f97abb2e9c4fdb74042`. Their [health](https://github.com/mattlane66/behavioral-simulation-for-agents-and-humans/actions/runs/47152521878) and [CI](https://github.com/mattlane66/scaled-interview-data-assistant/actions/runs/47152507165) passed.
- [Release v1.8.0](https://github.com/mattlane66/planning-skills-for-agents-and-humans/releases/tag/v1.8.0) points directly to the reviewed commit. [Release workflow](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/47155865894) passed metadata validation, deterministic builds, fresh installation smoke and publication.
- [Exact main repo health](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/47155481473) passed real browser smoke, generated portal currency, pinned companion synthetic fixtures, measurement controls, packaging and install smoke.
- Git tree comparison found all 183 canonical skill files identical to all 183 packaged skill-source files.
- Independent local release ZIP retrieval/checksum recomputation, full repository clone and live client trials were not performed; DNS resolution to github.com failed in the local runtime and release asset retrieval failed. The earlier uncommitted PLS workspace was not present. CI is not evidence that these independently repeated checks passed.

## Seven-gate disposition

Mathematical procedures: partial, additional accessible operations remain. Adaptive controller: incomplete (manual source judgment and attested digests, no demonstrated autonomous semantic reassessment). Semantic mining: partial; held-out contextual effectiveness unestablished. Optimized pyramiding: closed-network controls only, prospective matched search performance unestablished. Authenticated providers: required live calls not verified; credential and spend authorization status must be checked in an appropriate runtime. Independent empirical validation: incomplete. Fully autonomous end-to-end studies across clients: not demonstrated. The previously published software release is not a full scientific acceptance result. Do not publish a further release claiming these gates have passed.
