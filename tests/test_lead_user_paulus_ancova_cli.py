"""Test actual canonical and packaged WTP ANCOVA dispatch."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from test_lead_user_paulus_ancova import packet

ROOT = Path(__file__).resolve().parents[1]


class ANCOVACliTests(unittest.TestCase):
    def setUp(self):
        try:
            import scipy.stats  # noqa: F401
        except ImportError:
            self.skipTest("SciPy is required")

    def test_native_and_packaged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            request = root / "request.json"
            request.write_text(json.dumps(packet()), encoding="utf-8")
            results = []
            for index, name in enumerate(("lead-user-research", "skills/lead-user-research")):
                script = ROOT / name / "scripts" / "quantitative_methods.py"
                out = root / f"result-{index}.json"
                subprocess.run([sys.executable, str(script), str(request), str(out)],
                               check=True, capture_output=True, text=True)
                output = json.loads(out.read_text(encoding="utf-8"))
                self.assertFalse(output["grade_promotion"])
                self.assertEqual(output["evidence_role"], "EXPLORATORY_ANALYSIS")
                self.assertAlmostEqual(output["result"]["group_test"]["f"], 5)
                self.assertAlmostEqual(output["result"]["omnibus_test"]["f"], 8.125)
                results.append(output)
                bad = root / "invalid.json"
                bad.write_text(json.dumps({**packet(), "complete_case_attested": False}), encoding="utf-8")
                rejected = root / f"invalid-result-{index}.json"
                attempt = subprocess.run([sys.executable, str(script), str(bad), str(rejected)],
                                         capture_output=True)
                self.assertNotEqual(attempt.returncode, 0)
                self.assertFalse(rejected.exists())
            self.assertEqual(results[0], results[1])


if __name__ == "__main__":
    unittest.main()
