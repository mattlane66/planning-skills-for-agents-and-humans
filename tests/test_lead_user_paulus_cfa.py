"""Known covariance and invariance checks for the reflective CFA submodel."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"))
from paulus_diagnostics import pair_diagnostics
from quantitative_methods import run


class DiscriminantDiagnosticsTests(unittest.TestCase):
    def test_signed_cancellation_and_absolute_score_above_one(self):
        # Means within the two blocks are .05, so |cross|=.10 gives HTMT+=2.
        # The signed cross-block correlations sum to zero. A squared factor
        # correlation of .25 must be below both AVEs, including at the boundary.
        correlation = [[1., .05, .1, -.1], [.05, 1., -.1, .1],
                       [.1, -.1, 1., .05], [-.1, .1, .05, 1.]]
        [result] = pair_diagnostics([[0, 1], [2, 3]], correlation, [.3, .25], [[1, -.5], [-.5, 1]], .85)
        self.assertEqual(result["signed_htmt_2015"], 0.)
        self.assertAlmostEqual(result["absolute_htmt_plus"], 2.)
        self.assertFalse(result["htmt_plus_below_threshold"])
        self.assertFalse(result["fornell_larcker_pass"])
        correlation[0][1] = correlation[1][0] = -.05
        [negative] = pair_diagnostics([[0, 1], [2, 3]], correlation, [.3, .26], [[1, -.5], [-.5, 1]], .85)
        self.assertIsNone(negative["signed_htmt_2015"])
        self.assertAlmostEqual(negative["absolute_htmt_plus"], 2.)
        self.assertTrue(negative["fornell_larcker_pass"])
        correlation[0][1] = correlation[1][0] = 0.
        [zero] = pair_diagnostics([[0, 1], [2, 3]], correlation, [.3, .26], [[1, -.5], [-.5, 1]], .85)
        self.assertIsNone(zero["absolute_htmt_plus"])
        self.assertIsNone(zero["htmt_plus_below_threshold"])


class ReflectiveCFATests(unittest.TestCase):
    def setUp(self):
        try:
            import scipy.optimize  # noqa: F401
        except ImportError:
            self.skipTest("SciPy is required")
        self.facets = {label: [f"{label}_{i}" for i in range(5)] for label in (
            "ideas", "information", "experience", "problems", "needs", "gains",
        )}
        self.keys = [key for group in self.facets.values() for key in group]
        self.loadings = [0.55 + 0.02 * (i % 5) + 0.03 * (i // 5) for i in range(30)]
        self.loadings[9] *= -1
        self.factor = [[1. if i == j else (.22 if (i // 3) == (j // 3) else -.12)
                        for j in range(6)] for i in range(6)]
        self.matrix = [[1. if i == j else self.loadings[i] * self.loadings[j] * self.factor[i//5][j//5]
                        for j in range(30)] for i in range(30)]
        self.request = {"operation": "paulus_reflective_cfa", "facets": self.facets, "indicator_order": self.keys,
                        "covariance": self.matrix, "sample_size": 149, "complete_case_attested": True}

    def test_exact_implied_covariance_recovers_analytic_loadings(self):
        output = run(self.request)
        self.assertFalse(output["grade_promotion"])
        result = output["result"]
        self.assertFalse(result["estimated_formative_weights"])
        self.assertEqual(result["fit"]["degrees_of_freedom"], 390)
        self.assertLess(result["fit"]["chi_square"], 1e-8)
        self.assertLess(result["fit"]["srmr_observed_scale_includes_diagonal"], 1e-6)
        self.assertEqual(result["fit"]["rmsea"], 0)
        self.assertEqual(result["fit"]["cfi"], 1)
        for key, expected in zip(self.keys, self.loadings, strict=True):
            self.assertAlmostEqual(result["standardized_loadings"][key], expected, places=5)
        for i in range(6):
            for j in range(6):
                self.assertAlmostEqual(result["factor_correlation"][i][j], self.factor[i][j], places=5)

    def test_scaled_permuted_and_incomplete_covariances(self):
        sequence = list(reversed(range(30)))
        scales = [1e-120 if i % 2 else 1e120 for i in range(30)]
        matrix = [[self.matrix[i][j] * scales[i] * scales[j] for j in sequence] for i in sequence]
        result = run({**self.request, "covariance": matrix,
                      "indicator_order": [self.keys[i] for i in sequence]})["result"]
        for key, expected in zip(self.keys, self.loadings, strict=True):
            self.assertAlmostEqual(result["standardized_loadings"][key], expected, places=5)
        with self.assertRaisesRegex(ValueError, "complete-case"):
            run({**self.request, "complete_case_attested": False})
        with self.assertRaisesRegex(ValueError, "singular"):
            run({**self.request, "covariance": [[1.] * 30 for _ in range(30)]})

    def test_misspecified_control_reports_positive_discrepancy(self):
        matrix = [row[:] for row in self.matrix]
        matrix[1][11] += .2
        matrix[11][1] += .2
        result = run({**self.request, "covariance": matrix, "sample_size": 30_000})["result"]
        self.assertGreater(result["fit"]["chi_square"], 390)
        self.assertGreater(result["fit"]["rmsea"], 0.)
        self.assertLess(result["fit"]["cfi"], 1.)

    def test_native_discriminant_diagnostics_use_independent_covariance(self):
        # With one positive loading .7 per indicator, a negative factor
        # correlation -.12 produces every cross-item value -.0588.
        covariance = [[1. if i == j else .49 * self.factor[i//5][j//5] for j in range(30)]
                      for i in range(30)]
        out = run({**self.request, "operation": "paulus_discriminant_validity", "covariance": covariance})
        self.assertFalse(out["grade_promotion"])
        result = out["result"]
        self.assertEqual(len(result["pairs"]), 15)
        for pair in result["pairs"]:
            i, j = (list(self.facets).index(label) for label in pair["facets"])
            expected = self.factor[i][j]
            self.assertAlmostEqual(pair["signed_htmt_2015"], expected)
            self.assertAlmostEqual(pair["absolute_htmt_plus"], abs(expected))
            self.assertTrue(pair["htmt_plus_below_threshold"])
            self.assertTrue(pair["fornell_larcker_pass"])
