"""Exercise the actual quantitative CLI and byte-identical packaged route."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ExtremeGroupsCliTests(unittest.TestCase):
    def test_native_and_packaged_cli_and_rejection(self):
        packet = {"operation": "paulus_extreme_groups", "score_fit_frozen": True,
                  "score_basis": "synthetic frozen keyed score, higher is more",
                  "tie_policy": "REJECT_CUTOFF_TIES",
                  "rows": [{"creator_id": f"p{i}", "concept_id": f"c{i}",
                            "category": "a", "score": i} for i in range(20)]}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            req = path / "request.json"
            req.write_text(json.dumps(packet), encoding="utf-8")
            results = []
            for name in ("lead-user-research", "skills/lead-user-research"):
                with self.subTest(name=name):
                    script = ROOT / name / "scripts" / "quantitative_methods.py"
                    out = path / ("canonical.json" if name == "lead-user-research" else "packaged.json")
                    subprocess.run([sys.executable, str(script), str(req), str(out)],
                                   check=True, capture_output=True, text=True)
                    data = json.loads(out.read_text(encoding="utf-8"))
                    self.assertFalse(data["grade_promotion"])
                    self.assertEqual(data["evidence_role"], "EXPLORATORY_ANALYSIS")
                    group = data["result"]["categories"]["a"]
                    self.assertEqual(group["lower"]["mean_score"], 4.5)
                    self.assertEqual(group["upper"]["mean_score"], 14.5)
                    results.append(data)
                    repeated = subprocess.run([sys.executable, str(script), str(req), str(out)],
                                              capture_output=True, text=True)
                    self.assertNotEqual(repeated.returncode, 0)
                    self.assertEqual(json.loads(out.read_text(encoding="utf-8")), data)
                    bad = path / "bad.json"
                    bad.write_text(json.dumps({**packet, "score_fit_frozen": False}), encoding="utf-8")
                    rejected = path / ("bad-canonical.json" if name == "lead-user-research" else "bad-packaged.json")
                    run = subprocess.run([sys.executable, str(script), str(bad), str(rejected)],
                                         capture_output=True, text=True)
                    self.assertNotEqual(run.returncode, 0)
                    self.assertFalse(rejected.exists())
            self.assertEqual(results[0], results[1])


if __name__ == "__main__":
    unittest.main()
