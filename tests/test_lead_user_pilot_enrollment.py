"""Pilot allocator controls on fictional IDs and empty-source fixtures."""
import copy
import hashlib
import json
import sys
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals" / "lead-user-comparison"))
from pilot_enrollment import allocate, finalize, DOMAINS, MODES, PINS, ASSET_DIGESTS, RECEIPTS
from compare import (PROSPECTIVE_ARMS, fingerprint, load_case, freeze, guarded_logs,
                     open_record, lock_case, read_json)
from prospective_analysis import analyze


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

    def test_twelve_block_forty_eight_run_rehearsal(self):
        # Fictional sources, operators and reviewers. This executes the actual
        # comparison primitives, not the research methods or human trial.
        plan = fixture()
        with TemporaryDirectory() as temp:
            root = Path(temp)
            cases = []
            for i, row in enumerate(plan["tasks"]):
                task_dir = root / row["case_id"]
                task_dir.mkdir()
                brief = {"situation": f"Fictional situation {i}.", "decision": f"Fictional decision {i}?"}
                raw = f"Fictional record {i} reports a synthetic repair.".encode()
                (task_dir / "record.txt").write_bytes(raw)
                record = {"record_id": "S1", "title": f"Fictional title {i}", "path": "record.txt",
                          "words": len(raw.decode().split()), "sha256": hashlib.sha256(raw).hexdigest()}
                row["brief_sha256"] = fingerprint(brief)
                row["corpus_sha256"] = fingerprint([record])
                case = {"case_id": row["case_id"], "design": "PROSPECTIVE",
                        "frozen_at": datetime.now(timezone.utc).isoformat(),
                        "decision_question": brief["decision"], "brief": brief,
                        "brief_sha256": row["brief_sha256"], "records": [record],
                        "budgets": {"max_source_opens": 20, "max_words": 20000,
                                    "max_nominations": 5, "max_refutations": 3,
                                    "max_operator_seconds": 3600, "max_model_tokens": 10000,
                                    "max_external_calls": 20, "max_cash_usd": 0}}
                cases.append((task_dir / "case.json", case))
            allocation = allocate(plan, 19)
            for path, case in cases:
                case["trial_contract"] = {
                    "schema": "lur-prospective-comparison-v1", "execution_basis": "SYNTHETIC_FIXTURE",
                    "protocol_sha256": plan["protocol_sha256"], "allocation_sha256": fingerprint(allocation),
                    "arms": [{"arm_id": arm, "method": method,
                              "runtime": "human" if arm == "A" else "runtime",
                              "model": "none" if arm == "A" else "model",
                              "revision": {"A": "handbook", "B": "prompt", **PINS}[arm],
                              "configuration_sha256": "c" * 64}
                             for arm, method in PROSPECTIVE_ARMS.items()]}
                path.write_text(json.dumps(case))
            manifest = finalize(plan, allocation, [path for path, _ in cases])
            forged = copy.deepcopy(allocation)
            forged["tasks"][0]["operators"]["A"] = "UnauthorisedOperator"
            with self.assertRaises(ValueError):
                finalize(plan, forged, [path for path, _ in cases])
            receipts = []
            for path, _ in cases:
                case, records, targets = load_case(path)
                logs = path.parent / "logs"
                locked = path.parent / "locked"
                with guarded_logs(logs):
                    freeze(path, case, records, logs)
                submissions = []
                for arm in "ABCD":
                    with guarded_logs(logs):
                        text = open_record(path, case, records, logs, arm, "S1")
                    self.assertIn("Fictional", text)
                    submissions.append({"arm_id": arm,
                                        "nominations": [{"claim": "Synthetic episode", "lu1": "Fixture LU1",
                                                         "lu2": "Fixture LU2", "record_ids": ["S1"]}],
                                        "effort": {"operator_seconds": 10, "model_tokens": 0,
                                                   "external_calls": 0, "cash_usd": 0, "elapsed_seconds": 10,
                                                   "run_status": "COMPLETED", "receipt_sha256": "d" * 64}})
                with guarded_logs(logs):
                    lock_case(path, case, records, targets, logs, submissions, locked, 31)
                lock = read_json(locked / "private-lock.json")
                packet = read_json(locked / "review.json")
                self.assertNotIn("trial_contract", packet)
                self.assertNotIn("operators", packet)
                self.assertNotIn("brief_sha256", packet)
                assigned = next(row for row in allocation["tasks"] if row["case_id"] == case["case_id"])
                reviews = [{"reviewer_id": reviewer, "reviewer_kind": "HUMAN", "review_role": "PRIMARY",
                            "independence_receipt_sha256": "e" * 64, "lock_sha256": fingerprint(lock),
                            "judgments": [{"claim_id": claim["claim_id"], "verdict": "UNKNOWN",
                                           "reason": "Synthetic fixture has no observed behavior."}
                                          for claim in packet["claims"]]}
                           for reviewer in assigned["primary_reviewers"]]
                receipts.append({"lock": lock, "packet": packet, "reviews": reviews})
            self.assertEqual(sum(len(row["lock"]["arms"]) for row in receipts), 48)
            self.assertEqual(analyze(manifest, receipts[:-1])["status"], "AWAITING_COMPLETE_ADJUDICATION")
            result = analyze(manifest, receipts)
            self.assertEqual(result["status"], "FEASIBILITY_ONLY")
            self.assertEqual(result["adjudicated_tasks"], 12)
            self.assertEqual(result["execution_basis"], "SYNTHETIC_FIXTURE")
            self.assertEqual(result["scientific_acceptance"], "NOT_ESTABLISHED")
            self.assertNotIn("paired_estimates", result)
            (cases[0][0].parent / "record.txt").write_text("Altered source.")
            with self.assertRaises(ValueError):
                finalize(plan, allocation, [path for path, _ in cases])


if __name__ == "__main__":
    unittest.main()
