"""Known covariance and invariance checks for the reflective CFA submodel."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"))
from quantitative_methods import run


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
