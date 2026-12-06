# Regression skip reconciliation — 2026-12-06

Exact baseline `c35911c5781634079f6567a8e894e3439020bd10`, [general suite](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/47640007318/job/146051992963),
[companion job](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/47640007318/job/146051993255),
[R reference job](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/47640007318/job/146051993151).

559 collected: 507 passed, 52 skipped, 0 failed. The new public-connection
development replay passed. Overall health and minimum Node remain blocked by
tracked portal drift; release install, browser, both companion jobs, privacy and
CodeQL passed. Do not conflate aggregate CI failure with test failure.

The 52 individually named skips were matched against verbose specialized job
output. Forty-five had inline 'ok' outcomes. The remaining Fang estimator test
emitted scikit-learn feature-name warnings before its separate 'ok' line; the
three-test Fang suite completed OK. Thus 46 have separately executed passes:
19 pinned companion, 26 scientific Python dependency (3 science dependencies,
12 SciPy, 11 NumPy), 1 native R reference. These are software checks, not
empirical scientific acceptance.

Six tests remain unexecuted at this revision:

| Test | Required authorization or environment |
|---|---|
| test_aoi_controller.ControllerTests.test_consumes_the_pinned_underwriting_route_without_promotion | Actual pinned underwriting checkout |
| test_lead_user_search_x.XTests.test_live_authenticated_official_x | Authorized official X API credentials and exact approved plan |
| test_lead_user_social_providers.SocialProviderTests.test_live_authenticated_jev | Opted-in TypeSafe credential |
| test_lead_user_social_providers.SocialProviderTests.test_live_authenticated_native_x | Opted-in X credential |
| test_lead_user_social_providers.SocialProviderTests.test_live_end_to_end_x_and_jev | Separate opt-in retrieval and exact excerpt processing approval |
| test_lead_user_social_providers.SocialProviderTests.test_live_public_github_and_hacker_news | Opt-in public API smoke |

No credential has been provisioned or live test fabricated. Retain all existing
skip conditions, approvals, and release criteria. The skip census is for the
exact cited baseline, not a claim about later commits or all runtime environments.
