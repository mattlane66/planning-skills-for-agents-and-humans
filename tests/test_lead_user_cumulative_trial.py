"""Reproducibility and analytical controls for the cumulative evaluation."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

EVAL = Path(__file__).resolve().parents[1] / "evals" / "lead-user-cumulative"
sys.path.insert(0, str(EVAL))
from trial import allocate, analyze


class CumulativeTrialTests(unittest.TestCase):
    def test_equal_budget_fixture_replay_matches_checked_in_result(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "receipt.json"
            subprocess.run([sys.executable, str(EVAL / "run.py"), "--out", str(path)], check=True)
            self.assertEqual((EVAL / "replay-receipt.json").read_bytes(), path.read_bytes())

    def test_sealed_allocation_and_exact_primary_outcome(self):
        spec = json.loads((EVAL / "registration.example.json").read_text())
        spec["blocks"] = spec["blocks"][:1]
        spec["registered_block_count"] = 1
        secret = b"synthetic fixture secret of at least 32 bytes"
        roster, blind = allocate(spec, secret)
        self.assertEqual((roster, blind), allocate(spec, secret))
        self.assertTrue(all(set(row) == {"blind_id"} for row in blind))
        rows = [{"blind_id": row["blind_id"], "decision_usefulness": "PASS" if row["arm"] == "C" else "FAIL",
                 "decisive_locator": "Fixture record"} for row in roster["private_assignment"]]
        result = analyze(spec, roster, rows)
        self.assertEqual(1, result["paired_differences"]["C-A"])
        self.assertEqual(2 / 3, result["primary_randomization_test"]["two_sided_p"])
        omitted = [row for row in rows if row["blind_id"] != next(
            item["blind_id"] for item in roster["private_assignment"] if item["arm"] == "A")]
        self.assertEqual([0, 1], analyze(spec, roster, omitted)["missingness_bounds_C-A"])
        with self.assertRaisesRegex(ValueError, "sealed registration"):
            analyze({**spec, "minimum_worthwhile_difference": 0.2}, roster, rows)


if __name__ == "__main__":
    unittest.main()
