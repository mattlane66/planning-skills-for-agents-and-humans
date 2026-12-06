"""File-backed Lead User comparison behavior at the CLI boundary."""

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import importlib.util
from unittest.mock import patch


CLI = Path(__file__).resolve().parents[1] / "evals" / "lead-user-comparison" / "compare.py"


def write_json(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def snapshot(path, content):
    data = content.encode("utf-8")
    path.write_bytes(data)
    return {"path": path.name, "sha256": hashlib.sha256(data).hexdigest(), "words": len(content.split())}


class LeadUserComparisonTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.case_path = self.directory / "case.json"
        self.logs = self.directory / "logs"
        self.locked = self.directory / "locked"
        self.submissions = self.directory / "submissions.json"
        self.reviews = self.directory / "reviews.json"
        self.case = {
            "case_id": "AuditExample",
            "design": "RETROSPECTIVE",
            "frozen_at": "2000-01-01T00:00:00Z",
            "decision_question": "What change was worth sustained own-use effort?",
            "budgets": {"max_source_opens": 3, "max_words": 8, "max_nominations": 2, "max_refutations": 1},
            "records": [
                {"record_id": "S1", "title": "First", **snapshot(self.directory / "first.txt", "First trace text.")},
                {"record_id": "S2", "title": "Second", **snapshot(self.directory / "second.txt", "Another trace.")},
            ],
        }
        write_json(self.case_path, self.case)
        self.results = [{"arm_id": arm} for arm in "ABCD"]

    def cli(self, *arguments, ok=True):
        proc = subprocess.run(
            [sys.executable, str(CLI), *map(str, arguments)],
            capture_output=True,
            text=True,
            check=False,
        )
        if ok:
            self.assertEqual(proc.returncode, 0, proc.stderr)
        else:
            self.assertNotEqual(proc.returncode, 0, proc.stdout)
        return proc

    def open_source(self, arm, record, *, ok=True):
        return self.cli("open", "--case", self.case_path, "--logs", self.logs, "--arm", arm, "--record", record, ok=ok)

    def lock(self, *, ok=True):
        write_json(self.submissions, self.results)
        return self.cli(
            "lock", "--case", self.case_path, "--logs", self.logs, "--submissions", self.submissions,
            "--out", self.locked, "--seed", 23, ok=ok,
        )

    def score(self, *, ok=True):
        return self.cli(
            "score", "--lock", self.locked / "private-lock.json", "--packet", self.locked / "review.json",
            "--reviews", self.reviews, ok=ok,
        )

    def reveal(self, outcomes=None, *, ok=True):
        options = ["--outcomes", outcomes] if outcomes else []
        return self.cli("reveal", "--case", self.case_path, "--lock", self.locked / "private-lock.json", *options, ok=ok)

    def test_catalog_does_not_leak_content_and_reopen_uses_both_budgets(self):
        public = self.cli("catalog", "--case", self.case_path).stdout
        self.assertNotIn("first.txt", public)
        self.assertNotIn("First trace text.", public)
        self.assertEqual(self.open_source("A", "S1").stdout, "First trace text.")
        self.open_source("A", "S1")
        self.assertIn("word budget", self.open_source("A", "S1", ok=False).stderr)
        self.open_source("A", "S2")
        self.assertIn("open budget", self.open_source("A", "S2", ok=False).stderr)
        events = [json.loads(line) for line in (self.logs / "A.jsonl").read_text().splitlines()]
        self.assertEqual(["SOURCE_OPEN", "SOURCE_REOPEN", "SOURCE_OPEN"], [row["act"] for row in events])
        self.lock()
        self.assertIn("locked", self.open_source("B", "S1", ok=False).stderr)

    def test_lock_rejects_unopened_source_and_changed_contents(self):
        self.results[0]["nominations"] = [{
            "claim": "An episode", "lu1": "An advancement", "lu2": "Own-use effort", "record_ids": ["S1"],
        }]
        self.assertIn("only sources it opened", self.lock(ok=False).stderr)
        self.open_source("A", "S1")
        (self.directory / "first.txt").write_text("Different file.", encoding="utf-8")
        self.assertIn("checksum mismatch", self.lock(ok=False).stderr)

    def test_packet_and_report_keep_human_and_model_adjudication_distinct(self):
        self.open_source("A", "S1")
        self.open_source("D", "S2")
        self.results[0]["nominations"] = [{
            "claim": "An episode", "lu1": "An advancement", "lu2": "Own-use effort", "record_ids": ["S1"],
        }]
        self.results[3]["refutations"] = [{"claim": "Contradicted assumption", "record_ids": ["S2"]}]
        self.lock()
        packet = read_json(self.locked / "review.json")
        self.assertTrue(all("arm_id" not in claim for claim in packet["claims"]))
        self.assertNotIn("arms", packet)
        claims = [{"claim_id": row["claim_id"], "verdict": "ACCEPTED", "reason": "Source supports it."}
                  for row in packet["claims"]]
        write_json(self.reviews, [
            {"reviewer_id": identifier, "reviewer_kind": basis, "lock_sha256": packet["lock_sha256"], "judgments": claims}
            for identifier, basis in [("H1", "HUMAN"), ("M1", "MODEL"), ("M2", "MODEL")]
        ])
        report = json.loads(self.score().stdout)
        self.assertEqual(report["adjudication"]["HUMAN"]["reviewers"], 1)
        self.assertIsNone(report["adjudication"]["HUMAN"]["arms"]["A"]["nominations"]["unanimously_accepted"])
        self.assertEqual(report["adjudication"]["MODEL"]["arms"]["A"]["nominations"]["unanimously_accepted"], 1)
        self.assertEqual(report["adjudication"]["MODEL"]["arms"]["D"]["refutations"]["unanimously_accepted"], 1)
        packet["case"]["decision_question"] = "A different question."
        write_json(self.locked / "review.json", packet)
        self.assertIn("different frozen corpus", self.score(ok=False).stderr)

    def test_prospective_receipt_pending_and_observed_outcome_gate(self):
        self.case.update(design="PROSPECTIVE", outcome_targets=[{"outcome_id": "O1", "description": "A later report"}])
        write_json(self.case_path, self.case)
        self.results[0]["predictions"] = [{"claim": "A distinct deployment will report it.", "outcome_id": "O1"}]
        self.assertIn("freeze command", self.lock(ok=False).stderr)
        self.cli("freeze", "--case", self.case_path, "--logs", self.logs)
        self.results[0]["predictions"].append({"claim": "A distinct deployment won't report it.", "outcome_id": "O1"})
        self.assertIn("one prediction per outcome target", self.lock(ok=False).stderr)
        self.results[0]["predictions"].pop()
        self.lock()
        packet = read_json(self.locked / "review.json")
        self.assertEqual(packet["claims"], [])
        pending = json.loads(self.reveal().stdout)
        self.assertEqual(pending["pending_outcome_ids"], ["O1"])
        self.assertEqual(pending["observed_outcomes"], [])
        outcomes_path = self.directory / "outcomes.json"
        outcome = {
            **snapshot(self.directory / "later.txt", "Observed event record."),
            "outcome_id": "O1",
            "citation": "Public archive locator",
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "evidence_basis": "MODEL",
        }
        write_json(outcomes_path, [outcome])
        self.assertIn("observed evidence", self.reveal(outcomes_path, ok=False).stderr)
        outcome.update(evidence_basis="OBSERVED", observed_at="2000-01-02T00:00:00Z")
        write_json(outcomes_path, [outcome])
        self.assertIn("follow prediction lock", self.reveal(outcomes_path, ok=False).stderr)
        outcome["observed_at"] = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        write_json(outcomes_path, [outcome])
        self.assertIn("future outcomes", self.reveal(outcomes_path, ok=False).stderr)
        outcome["observed_at"] = datetime.now(timezone.utc).isoformat()
        write_json(outcomes_path, [outcome])
        revealed = json.loads(self.reveal(outcomes_path).stdout)
        self.assertEqual(revealed["pending_outcome_ids"], [])
        self.assertEqual(revealed["observed_outcomes"][0]["record_text"], "Observed event record.")

    def trial_setup(self):
        methods = ["Human-led best-practice Lead User Method", "AI-assisted best-practice Lead User Method",
                   "Published v1.8.0", "New integrated release"]
        self.case["design"] = "PROSPECTIVE"
        self.case["trial_contract"] = {"schema": "lur-prospective-comparison-v1",
            "protocol_sha256": "a" * 64, "allocation_sha256": "b" * 64,
            "execution_basis": "SYNTHETIC_FIXTURE",
            "arms": [{"arm_id": arm, "method": method,
                      "runtime": "human" if arm == "A" else "runtime-1",
                      "model": "none" if arm == "A" else "model-1",
                      "revision": {"A": "handbook", "B": "baseline-prompt", "C": "c" * 40, "D": "d" * 40}[arm],
                      "configuration_sha256": "e" * 64} for arm, method in zip("ABCD", methods)]}
        self.case["budgets"].update(max_operator_seconds=3600, max_model_tokens=10000,
                                    max_external_calls=20, max_cash_usd=0)
        write_json(self.case_path, self.case)
        for row in self.results:
            row["effort"] = {"operator_seconds": 300, "model_tokens": 0, "external_calls": 0,
                             "cash_usd": 0, "elapsed_seconds": 500, "run_status": "COMPLETED",
                             "receipt_sha256": "f" * 64}

    def test_prospective_methods_effort_and_blind_tie_break(self):
        self.trial_setup()
        self.cli("freeze", "--case", self.case_path, "--logs", self.logs)
        self.open_source("D", "S1")
        self.results[3]["nominations"] = [{"claim": "An episode", "lu1": "Advancement",
                                           "lu2": "Own-use cost", "record_ids": ["S1"]}]
        self.results[1]["effort"]["model_tokens"] = 10001
        self.lock()
        packet = read_json(self.locked / "review.json")
        self.assertNotIn("trial_contract", packet)
        self.assertNotIn("New integrated release", json.dumps(packet))
        identity = packet["claims"][0]["claim_id"]

        def human(identifier, role, verdict):
            return {"reviewer_id": identifier, "reviewer_kind": "HUMAN", "review_role": role,
                    "independence_receipt_sha256": "a" * 64, "lock_sha256": packet["lock_sha256"],
                    "judgments": [{"claim_id": identity, "verdict": verdict, "reason": "Fixture judgment."}]}

        first, second = human("H1", "PRIMARY", "ACCEPTED"), human("H2", "PRIMARY", "REJECTED")
        write_json(self.reviews, [first])
        report = json.loads(self.score().stdout)
        self.assertEqual(report["trial_adjudication"]["status"], "AWAITING_INDEPENDENT_PRIMARY_REVIEWS")
        self.assertIsNone(report["trial_adjudication"]["arms"])
        self.assertEqual(report["arms"]["D"]["method"], "New integrated release")
        self.assertEqual(report["arms"]["B"]["effort"]["budget_violations"], ["model_tokens"])
        write_json(self.reviews, [first, second])
        report = json.loads(self.score().stdout)
        self.assertEqual(report["trial_adjudication"]["status"], "UNRESOLVED")
        self.assertEqual(report["trial_adjudication"]["arms"]["D"]["nominations"]["unresolved"], 1)
        write_json(self.reviews, [first, second, human("H3", "TIE_BREAKER", "ACCEPTED")])
        report = json.loads(self.score().stdout)
        self.assertEqual(report["trial_adjudication"]["status"], "ADJUDICATED")
        self.assertEqual(report["trial_adjudication"]["arms"]["D"]["nominations"]["accepted"], 1)
        self.assertEqual(report["trial_adjudication"]["primary_disagreements"], 1)

    def test_transfer_claims_locked_and_separately_adjudicated(self):
        self.trial_setup()
        self.case["transfer_review"] = {"schema":"lur-transfer-review-v1","max_per_kind":{
            "TRANSFER_NEED":1,"TRANSFER_PRINCIPLE":1,"ANALOG_DISCOVERY":1,"ANALOG_REJECTION":1}}
        write_json(self.case_path, self.case)
        self.cli("freeze", "--case", self.case_path, "--logs", self.logs)
        for arm in self.results:
            arm["transfer_claims"] = []
        self.results[3]["transfer_claims"] = [{"kind":"ANALOG_DISCOVERY","claim":"A structural analogy",
                                                 "record_ids":["S1"]}]
        self.assertIn("distinct opened sources", self.lock(ok=False).stderr)
        self.open_source("D","S1")
        self.lock()
        packet_path = self.locked/"transfer-review.json"
        packet = read_json(packet_path)
        self.assertNotIn("New integrated release",json.dumps(packet))
        self.assertNotIn("arms",packet)
        self.assertEqual(read_json(self.locked/"review.json")["claims"],[])
        claim = packet["claims"][0]
        def review(identifier, role, novelty):
            return {"reviewer_id":identifier,"reviewer_kind":"HUMAN","review_role":role,
                    "independence_receipt_sha256":hashlib.sha256(identifier.encode()).hexdigest(),
                    "lock_sha256":packet["lock_sha256"],"judgments":[{"claim_id":claim["claim_id"],
                    "criteria":{key:{"verdict":novelty if key=="novelty" else "PASS",
                                     "reason":"Fixture judgment","locator":"S1"}
                                for key in packet["rubric"][claim["kind"]]}}]}
        def score(ok=True):
            return self.cli("score-transfer","--lock",self.locked/"private-lock.json",
                            "--packet",packet_path,"--reviews",self.reviews,ok=ok)
        first, second = review("H1","PRIMARY","PASS"), review("H2","PRIMARY","FAIL")
        write_json(self.reviews,[first])
        self.assertEqual(json.loads(score().stdout)["status"],"AWAITING_INDEPENDENT_PRIMARY_REVIEWS")
        write_json(self.reviews,[first,second])
        self.assertEqual(json.loads(score().stdout)["status"],"UNRESOLVED")
        write_json(self.reviews,[first,second,review("H3","TIE_BREAKER","FAIL")])
        report=json.loads(score().stdout)
        self.assertEqual(report["status"],"ADJUDICATED_DESCRIPTIVE")
        counts=report["arms"]["D"]["kinds"]["ANALOG_DISCOVERY"]
        self.assertEqual(counts["criteria"]["novelty"]["fail"],1)
        self.assertEqual(counts["criteria"]["applicability"]["pass"],1)
        self.assertEqual(counts["all_criteria_pass"],0)
        self.assertEqual(report["scientific_acceptance"],"NOT_ESTABLISHED")
        packet["claims"][0]["claim"]="changed"
        write_json(packet_path,packet)
        self.assertIn("differs from locked claims",score(ok=False).stderr)

    def test_binary_forecasts_bound_to_blind_observed_outcomes(self):
        self.trial_setup()
        start = datetime.now(timezone.utc)+timedelta(days=1)
        end = start+timedelta(days=1)
        self.case["outcome_targets"]=[{"outcome_id":"O1","description":"Observed repeated use",
            "binary_event":{"window_start":start.isoformat(),"window_end":end.isoformat(),
                            "baseline_probability":.5,"baseline_definition":"Frozen comparator",
                            "event_rule":"At least one recorded repeated use",
                            "negative_coverage_rule":"Complete eligible exposure log"}}]
        write_json(self.case_path,self.case)
        self.cli("freeze","--case",self.case_path,"--logs",self.logs)
        for arm,p in zip(self.results,(.1,.5,None,.9)):
            arm["predictions"]=[{"claim":"Registered probability","outcome_id":"O1","probability":p}]
        self.results[0]["predictions"][0]["probability"]=True
        self.assertIn("invalid event probability",self.lock(ok=False).stderr)
        self.results[0]["predictions"][0]["probability"]=.1
        self.lock()
        lock=read_json(self.locked/"private-lock.json")
        spec=importlib.util.spec_from_file_location("forecast_compare_fixture",CLI)
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        targets={"O1":self.case["outcome_targets"][0]}
        outcome_path=self.directory/"outcomes.json"
        row={"outcome_id":"O1","evidence_basis":"OBSERVED","citation":"Fixture outcome",
             "observed_at":end.isoformat(),**snapshot(self.directory/"outcome.txt","Repeated use recorded.")}
        write_json(outcome_path,[row])
        with patch.object(mod,"now",return_value=end+timedelta(days=1)):
            packet=mod.forecast_packet(self.case,targets,lock,outcome_path)
            self.assertNotIn("baseline_probability",json.dumps(packet))
            self.assertNotIn("Registered probability",json.dumps(packet))
            def review(identifier,verdict):
                return {"reviewer_id":identifier,"reviewer_kind":"HUMAN","review_role":"PRIMARY",
                        "independence_receipt_sha256":hashlib.sha256(identifier.encode()).hexdigest(),
                        "packet_sha256":packet["packet_sha256"],"judgments":[{"outcome_id":"O1",
                        "verdict":verdict,"reason":"Fixture","locator":"Line 1"}]}
            first,second=review("H1","EVENT"),review("H2","EVENT")
            pending=mod.score_forecasts(self.case,targets,lock,outcome_path,packet,[first])
            self.assertEqual(pending["resolved_n"],0)
            report=mod.score_forecasts(self.case,targets,lock,outcome_path,packet,[first,second])
            self.assertEqual(report["resolved_n"],1)
            self.assertAlmostEqual(report["arms"]["D"]["brier"],.01)
            self.assertAlmostEqual(report["arms"]["D"]["paired_gain"],.24)
            self.assertEqual(report["arms"]["C"]["abstained"],1)
            self.assertEqual(report["all_arm_matched_n"],0)
            self.assertIsNone(report["common_baseline_brier"])
            second["judgments"][0]["verdict"]="NO_EVENT"
            self.assertEqual(mod.score_forecasts(self.case,targets,lock,outcome_path,packet,[first,second])
                             ["outcomes"]["O1"],"UNRESOLVED")
            row["observed_at"]=start.isoformat()
            write_json(outcome_path,[row])
            with self.assertRaisesRegex(ValueError,"completed observation window"):
                mod.forecast_packet(self.case,targets,lock,outcome_path)

    def test_prospective_contract_rejects_mismatched_runtime_and_missing_effort(self):
        self.trial_setup()
        self.case["trial_contract"]["arms"][3]["model"] = "different-model"
        write_json(self.case_path, self.case)
        self.assertIn("same runtime and model", self.cli("catalog", "--case", self.case_path, ok=False).stderr)
        self.case["trial_contract"]["arms"][3]["model"] = "model-1"
        write_json(self.case_path, self.case)
        self.cli("freeze", "--case", self.case_path, "--logs", self.logs)
        self.results[0].pop("effort")
        self.assertIn("effort receipt", self.lock(ok=False).stderr)


if __name__ == "__main__":
    unittest.main()
