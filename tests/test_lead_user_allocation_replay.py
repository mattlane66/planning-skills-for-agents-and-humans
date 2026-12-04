"""Reproduce the disjoint development policy comparison."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

EVAL = Path(__file__).resolve().parents[1] / "evals" / "lead-user-cumulative"


class AllocationReplayTests(unittest.TestCase):
    def test_matched_caps_and_negative_result_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "comparison.json"
            subprocess.run([sys.executable, str(EVAL / "compare_allocation.py"), "--out", str(path)], check=True)
            self.assertEqual((EVAL / "allocation-receipt.json").read_bytes(), path.read_bytes())
            result = json.loads(path.read_text())
        self.assertTrue(all(arm["source_opens"] == 3 for case in result["cases"].values() for arm in case.values()))
        pottery = result["cases"]["ceramic-firing"]
        adaptive = pottery["ADAPTIVE_ORDINAL_V1"]
        self.assertEqual(0, adaptive["valid_fixture_leads"])
        self.assertEqual(1, pottery["SEQUENTIAL_PYRAMID"]["valid_fixture_leads"])
        self.assertEqual(3, adaptive["declared_distinct_origins"])
        self.assertTrue(any(row["reason"] == "SHARED_ORIGIN" for wave in adaptive["policy_receipt"]["allocation"]
                            for row in wave["alternatives"]))
