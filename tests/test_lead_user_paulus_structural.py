"""Analytical respondent-level controls for the declared two-stage adaptation."""

from itertools import product
import json
from math import sqrt
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

LEAD = Path(__file__).resolve().parents[1] / "lead-user-research"
sys.path.insert(0, str(LEAD / "scripts"))
from paulus_structural import paulus_proxy_structural


def fixture():
    keys = [f"i{i}" for i in range(6)]
    names = [f"f{i}" for i in range(6)]
    respondents = []
    for u, q, *errors in product((-1, 1), repeat=8):
        items = {name: 4 + .8 * u + .2 * error for name, error in zip(keys, errors, strict=True)}
        respondents.append({**items, "predictor": u + q, "control": q, "outcome": u + 2 * q})
    return {"operation": "paulus_proxy_structural", "measurement": {
        "form": "SHORT_6", "facets": {k: [v] for k, v in zip(names, keys, strict=True)},
        "dimensions": {"AOT": names[:3], "HBE": names[3:]}, "indicator_order": keys[::-1]},
        "antecedents": ["predictor"], "outcomes": ["outcome"], "controls": ["control"],
        "complete_case_attested": True, "scoring_provenance": "Full-factorial analytical fixture", "rows": respondents}


class PaulusStructuralTests(unittest.TestCase):
    def setUp(self):
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("NumPy is required for the structural adaptation")

    def test_native_cli_matches_independent_correlation_and_ols(self):
        with tempfile.TemporaryDirectory() as folder:
            inputs, output = (Path(folder) / name for name in ("in.json", "out.json"))
            inputs.write_text(json.dumps(fixture()), encoding="utf-8")
            subprocess.run([sys.executable, str(LEAD / "scripts" / "quantitative_methods.py"),
                            str(inputs), str(output)], check=True)
            result = json.loads(output.read_text())["result"]
        # Exchangeable keyed indicators give the unit-variance sum score.
        r = sqrt(96 / 97)
        for key, expected in {"predictor->LEAD_USERNESS": sqrt(2) * r,
                              "control->LEAD_USERNESS": -r,
                              "LEAD_USERNESS->outcome": r / sqrt(5),
                              "control->outcome": 2 / sqrt(5)}.items():
            self.assertAlmostEqual(expected, result["paths"][key], places=9)
        self.assertFalse(result["grade_promotion"])

    def test_bootstrap_refits_and_rejects_bad_inputs(self):
        request = {**fixture(), "bootstrap_draws": 8, "seed": 13, "independent_respondents_attested": True}
        result = paulus_proxy_structural(request)
        self.assertEqual(result, paulus_proxy_structural(request))
        self.assertEqual(8, result["valid_draws"])
        self.assertGreater(result["uncertainty"]["LEAD_USERNESS->outcome"]["standard_error"], 0)
        with self.assertRaisesRegex(ValueError, "independently sampled"):
            paulus_proxy_structural({**request, "independent_respondents_attested": False})
        request["rows"][0]["i0"] = 0
        with self.assertRaisesRegex(ValueError, "1–7 item scale"):
            paulus_proxy_structural(request)
