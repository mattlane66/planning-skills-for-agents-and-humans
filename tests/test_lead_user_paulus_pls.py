"""Independent symmetric and respondent-row oracles for the two null models."""

import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"))
from quantitative_methods import run


def packet(full):
    width = 5 if full else 1
    facets = {f"F{i}": [f"X{i}_{j}" for j in range(width)] for i in range(6)}
    keys = [key for group in facets.values() for key in group]
    return {"operation": "paulus_repeated_indicator_pls", "form": "FULL_30" if full else "SHORT_6",
            "facets": facets, "dimensions": {"AOT": ["F0", "F1", "F2"], "HBE": ["F3", "F4", "F5"]},
            "indicator_order": keys, "complete_case_attested": True, "sample_size": 240}


class RepeatedIndicatorTests(unittest.TestCase):
    def setUp(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("NumPy is required")
        self.np = np

    def test_symmetric_full_and_short_have_analytic_weights_and_vif(self):
        r = .3
        for full in (True, False):
            with self.subTest(full=full):
                request = packet(full)
                size = len(request["indicator_order"])
                request["correlation"] = [[1. if i == j else r for j in range(size)] for i in range(size)]
                output = run(request)
                self.assertFalse(output["grade_promotion"])
                values = output["result"]["components"]
                self.assertEqual(len(values), 9 if full else 3)
                for block in values.values():
                    m = len(block["indicators"])
                    m_sd = math.sqrt(m * (1+(m-1)*r))
                    for row in block["indicators"]:
                        self.assertAlmostEqual(row["weight"], 1/m_sd)
                        self.assertAlmostEqual(row["loading"], m_sd/m)
                        if block["mode"] == "B":
                            # Regressing one standardized item on the remaining exchangeable items.
                            explained = (m-1)*r*r/(1+(m-2)*r)
                            self.assertAlmostEqual(row["indicator_vif"], 1/(1-explained))
                    for path in block["paths"]:
                        subitems = len(values[path["antecedent"]]["indicators"])
                        self.assertAlmostEqual(path["coefficient"], math.sqrt(subitems*(1+(subitems-1)*r))/m_sd)
                    if block["paths"]:
                        self.assertAlmostEqual(block["in_sample_r2"], 1)

    def test_full_model_compares_to_independent_respondent_row_regressions(self):
        np = self.np
        rng = np.random.default_rng(20261203)
        request = packet(True)
        common = rng.normal(size=(240, 1))
        facet = rng.normal(size=(240, 6))
        raw = .65*common + np.repeat(facet, 5, axis=1)*.45 + rng.normal(size=(240, 30))*.6
        values = (raw - raw.mean(0)) / raw.std(0)
        request["correlation"] = np.corrcoef(raw, rowvar=False).tolist()
        data = run(request)["result"]
        blocks = [values[:, i:i+5] for i in range(0,30,5)] + [values[:,:15], values[:,15:], values]
        nodes = [f"F{i}" for i in range(6)] + ["AOT", "HBE", "LEAD_USERNESS"]
        incoming = {6: [0,1,2], 7:[3,4,5], 8:[6,7]}
        outgoing = {0:6,1:6,2:6,3:7,4:7,5:7,6:8,7:8}
        previous = [np.full(block.shape[1], 1/block.sum(1).std()) for block in blocks]
        for _ in range(2000):
            scores = np.stack([x @ w for x,w in zip(blocks, previous, strict=True)], axis=1)
            weights = []
            for j, x in enumerate(blocks):
                proxy = np.zeros(len(x))
                if j in incoming:
                    parents = scores[:, incoming[j]]
                    proxy += parents @ np.linalg.lstsq(parents, scores[:,j], rcond=None)[0]
                if j in outgoing:
                    child = scores[:,outgoing[j]]
                    proxy += np.corrcoef(scores[:,j], child)[0,1] * child
                w = x.T @ proxy / len(x) if j < 6 else np.linalg.lstsq(x, proxy, rcond=None)[0]
                score = x @ w
                weights.append(w * np.sign(score @ x.sum(1)) / score.std())
            change = max(np.max(np.abs(a-b)) for a,b in zip(previous, weights, strict=True))
            previous = weights
            if change <= 1e-12:
                break
        else:
            self.fail("Independent respondent-row oracle did not converge")
        for j, node in enumerate(nodes):
            obtained = [row["weight"] for row in data["components"][node]["indicators"]]
            np.testing.assert_allclose(obtained, previous[j], atol=1e-8, rtol=0)

    def test_rejects_complete_case_and_collinearity_failures(self):
        request = packet(False)
        request["correlation"] = [[1.] * 6 for _ in range(6)]
        with self.assertRaisesRegex(ValueError, "singular"):
            run(request)
        with self.assertRaisesRegex(ValueError, "complete-case"):
            run({**request, "complete_case_attested": False})
        request["dimensions"]["AOT"] = ["F0", "F0", "F2"]
        with self.assertRaisesRegex(ValueError, "exactly one dimension"):
            run(request)
