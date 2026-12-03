"""Pilot allocator controls on fictional IDs and empty-source fixtures."""
import copy
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals" / "lead-user-comparison"))
from pilot_enrollment import allocate, DOMAINS, MODES, PINS, ASSET_DIGESTS, RECEIPTS


def fixture():
    plan = {"schema": "lur-pilot-enrollment-v1", "stage": "FEASIBILITY", "execution_basis": "SYNTHETIC_FIXTURE",
            "protocol_sha256": "a"*64, "custodian_id": "custodian",
            "release_pins": PINS.copy(), "release_asset_sha256": ASSET_DIGESTS.copy(),
            **{name: "b"*64 for name in RECEIPTS}, "tasks": []}
    for i, (domain, mode) in enumerate((d,m) for d in DOMAINS for m in MODES):
        plan["tasks"].append({"case_id": f"T{i}", "domain": domain, "mode": mode,
                              "brief_sha256": f"{i:064x}", "corpus_sha256": f"{i+100:064x}",
                              "cluster": f"C{i}", "operators": [f"O{i}-{a}" for a in "ABCD"],
                              "reviewers": [f"R{i}-{j}" for j in range(3)]})
    return plan


class PilotEnrollmentTest(unittest.TestCase):
    def test_exact_balance_and_separate_roles(self):
        plan = fixture()
        first = allocate(plan, 23)
        self.assertEqual(first, allocate(plan, 23))
        self.assertNotEqual(first, allocate(plan, 24))
        self.assertEqual(len(first["tasks"]), 12)
        for pos in range(4):
            self.assertEqual(Counter(row["arm_order"][pos] for row in first["tasks"]),
                             Counter({arm: 3 for arm in "ABCD"}))
        for row in first["tasks"]:
            self.assertEqual(set(row["operators"]), set("ABCD"))
            self.assertFalse(set(row["operators"].values()) & set(row["primary_reviewers"]))
        self.assertEqual(first["status"], "ALLOCATION_PREPARED_NOT_RESEARCH_EXECUTION")

    def test_rejects_missing_approval_and_development_contamination(self):
        plan = fixture()
        plan.pop("development_exclusion_sha256")
        with self.assertRaises(ValueError):
            allocate(plan, 23)
        plan = fixture()
        plan["tasks"][1]["corpus_sha256"] = plan["tasks"][0]["corpus_sha256"]
        with self.assertRaises(ValueError):
            allocate(plan, 23)

    def test_rejects_cross_task_role_overlap_and_release_drift(self):
        plan = fixture()
        plan["tasks"][1]["reviewers"][0] = plan["tasks"][0]["operators"][0]
        with self.assertRaises(ValueError):
            allocate(plan, 23)
        plan = fixture()
        plan["release_pins"]["D"] = "0"*40
        with self.assertRaises(ValueError):
            allocate(plan, 23)


if __name__ == "__main__":
    unittest.main()
