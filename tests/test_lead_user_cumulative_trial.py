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


    def test_four_arm_expert_comparison_conditional_on_other_arms(self):
        spec = json.loads((EVAL / "registration.example.json").read_text())
        spec["design"] = "expert-v2"
        spec["blocks"] = spec["blocks"][:2]
        spec["registered_block_count"] = 2
        for block in spec["blocks"]:
            block["slots"].append(block["id"] + "-fourth")
        secret = b"synthetic fixture secret of at least 32 bytes"
        roster, blind = allocate(spec, secret)
        self.assertEqual((roster, blind), allocate(spec, secret))
        self.assertEqual(8, len(blind))
        self.assertEqual(8, len({row["blind_id"] for row in blind}))
        self.assertTrue(all(set(row) == {"blind_id"} for row in blind))
        for block in spec["blocks"]:
            self.assertEqual(set("ABCD"), {row["arm"] for row in roster["private_assignment"]
                                            if row["block"] == block["id"]})
        # Both discordant D/A pairs favor D: 2 of 4 sign assignments
        # are at least as extreme. B/C outcomes cannot change this test.
        def judgments(passing):
            return [{"blind_id": row["blind_id"], "decision_usefulness": "PASS" if row["arm"] in passing else "FAIL",
                     "decisive_locator": "Fixture record"} for row in roster["private_assignment"]]
        for passing in ("D", "BD", "CD", "BCD"):
            report = analyze(spec, roster, judgments(passing))
            self.assertEqual(1, report["paired_differences"]["D-A"])
            self.assertEqual(0.5, report["primary_randomization_test"]["two_sided_p"])
            self.assertEqual("EXACT_CONDITIONAL_PAIR", report["primary_randomization_test"]["procedure"])
            self.assertEqual({"D-A", "B-A", "C-B", "D-C", "D-B"}, set(report["paired_differences"]))
        self.assertEqual(1, analyze(spec, roster, judgments("AD"))["primary_randomization_test"]["two_sided_p"])
        omitted_id = next(row["blind_id"] for row in roster["private_assignment"] if row["arm"] == "A")
        omitted = [row for row in judgments("D") if row["blind_id"] != omitted_id]
        self.assertEqual([0.5, 1], analyze(spec, roster, omitted)["missingness_bounds_D-A"])
        with self.assertRaisesRegex(ValueError, "sealed registration"):
            analyze({**spec, "minimum_worthwhile_difference": 0.2}, roster, judgments("D"))
        with self.assertRaisesRegex(ValueError, "unknown registered trial design"):
            allocate({**spec, "design": "unknown"}, secret)
        with self.assertRaisesRegex(ValueError, "all arms"):
            allocate({**spec, "blocks": [{**block, "slots": block["slots"][:3]} for block in spec["blocks"]]}, secret)
        with self.assertRaisesRegex(ValueError, "reconcile"):
            analyze(spec, {**roster, "private_assignment": roster["private_assignment"][:-1]},
                    judgments("D"))


if __name__ == "__main__":
    unittest.main()
