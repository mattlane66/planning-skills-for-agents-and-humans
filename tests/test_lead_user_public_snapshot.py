"""Exercise non-software source capture through the actual public investigation runner."""
from argparse import Namespace
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from run_research import investigate
from next_research_move import recommend
from study_fingerprint import evidence_fingerprint, study_fingerprint
from public_review import run_review
from study_fingerprint import canonical_digest

REF = "https://example.org/field-reports/1"
EXCERPT = "The grower repaired a grain storage lid and recorded moisture before and after."
LOCATOR = "Report paragraph 2"


class PublicSnapshotTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "study"
        subprocess.run([sys.executable, str(SCRIPTS / "run_research.py"), "--workspace", str(self.root),
                        "start", "--situation", "Growers store grain during humid weather.",
                        "--decision", "What storage problem needs further investigation?"], check=True, capture_output=True)
        self.plan = Path(temp.name) / "plan.json"
        self.plan.write_text(json.dumps({"problem": "Grain storage", "routes": [{"query": "grain storage moisture"}]}))
        self.snapshot = Path(temp.name) / "capture.json"
        self.data = {"contract": "lur-public-snapshot-v1", "acquisition_basis": "SYNTHETIC_FIXTURE",
                     "captured_at": "2025-01-01T00:00:00Z",
                     "records": [{"source_ref": REF, "origin_ref": REF, "title": "Grain storage report",
                                  "excerpt": EXCERPT, "locator": LOCATOR}],
                     "routes": [{"query": "grain storage moisture", "source_refs": [REF]}]}
        self.snapshot.write_text(json.dumps(self.data))
        self.args = Namespace(workspace=self.root, plan=self.plan, provider=None, preview=True,
                              allow_public_search=True, resume=False, max_calls=2, max_results=12,
                              per_call=6, inspection_budget=2, audit_count=1, seed=1, local_corpus=None,
                              research_round=1, after_review=None, revised_hypothesis=None,
                              approve_plan_digest=None, public_snapshot=self.snapshot)

    def invoke(self):
        with redirect_stdout(StringIO()) as output:
            investigate(self.args)
        return json.loads(output.getvalue())

    def test_exact_capture_replay_no_network_and_bound_review(self):
        with patch("social_providers.request_json") as network:
            preview = self.invoke()
            self.assertEqual(preview["plan"]["providers"], ["public-snapshot"])
            self.assertEqual(preview["plan"]["snapshot"]["external_acquisition_cost"], "UNKNOWN")
            self.assertNotIn(EXCERPT, json.dumps(preview))
            self.args.preview = False
            with self.assertRaises(ValueError):
                self.invoke()
            self.args.approve_plan_digest = preview["approval_digest"]
            summary = self.invoke()
            self.assertEqual(summary["stop_reason"], "REVIEW_ORIGINALS")
            self.assertEqual(summary["operations"][0]["execution"], "LOCAL_SNAPSHOT_REPLAY")
            self.assertNotIn(EXCERPT, json.dumps(summary))
            basis = run_review(self.root)
            self.assertEqual(basis["originals"][0]["snapshot_capture"]["excerpt_sha256"], canonical_digest(EXCERPT))
            packet = {"basis_sha256": basis["basis_sha256"], "question": "What failed?",
                      "hypothesis": "Humidity damages storage", "reviewer_kind": "MODEL",
                      "rows": [{"source_ref": REF, "stance": "CONTEXT_ONLY", "observed_episode": False,
                                "reason": "Synthetic fixture only", "locator": LOCATOR,
                                "content_sha256": "sha256:" + "a" * 64}]}
            request = self.root / "review-input.json"
            request.write_text(json.dumps(packet))
            with self.assertRaises(ValueError):
                run_review(self.root, request, "RV1")
            packet["rows"][0]["content_sha256"] = canonical_digest(EXCERPT)
            packet["rows"][0]["observed_episode"] = True
            request.write_text(json.dumps(packet))
            with self.assertRaises(ValueError):
                run_review(self.root, request, "RV1")
            packet["rows"][0]["observed_episode"] = False
            request.write_text(json.dumps(packet))
            review = run_review(self.root, request, "RV1")
            self.assertEqual(review["judgments"][0]["content_basis"], "MATCHED_IMPORTED_EXCERPT")
            self.assertFalse(review["grade_promotion"])
            self.assertEqual(json.loads((self.root / "evidence.json").read_text()), [])
            self.args.resume = True
            self.invoke()
            self.assertEqual(run_review(self.root), basis)
            self.data["records"][0]["excerpt"] += " Another sentence."
            self.snapshot.write_text(json.dumps(self.data))
            with self.assertRaises(ValueError):
                self.invoke()
            network.assert_not_called()

    def test_transfer_action_executes_exact_approved_snapshot_and_does_not_promote(self):
        registration = dict(need_key="N1", sampling_frame="eligible growers", recruitment_rule="independent",
                            population="growers", need_definition="moisture", mainstream_measure="incidents",
                            lead_measure="advanced incidents", period_unit="MONTH", coverage_rule="same denominator",
                            confounders="seasonality", rejection_rule="no gain", horizon=1, first_origin=4,
                            min_train=3, ridge=.01, threshold=.5, min_brier_gain=.01)
        packet = dict(version=1, evidence_digest=evidence_fingerprint(self.root), registration=registration,
                      registration_digest=canonical_digest(registration), cohorts=[], analogs=[], series=[])
        (self.root/"transfer-propagation.json").write_text(json.dumps(packet))
        status = recommend(self.root)
        self.assertEqual(status["next_phase"],"B")
        action = next(a for a in status["transfer_actions"] if a["kind"]=="DISCOVER_ANALOG_DOMAINS")
        self.args.transfer_action = action["action_id"]
        self.args.transfer_expected = action["approval_digest"]
        before = study_fingerprint(self.root)
        with patch("social_providers.request_json") as network:
            preview = self.invoke()
            self.assertEqual(preview["plan"]["transfer"]["action_id"],action["action_id"])
            self.assertEqual(preview["plan"]["transfer"]["study_revision"],before)
            self.assertNotIn("subject",preview["plan"]["transfer"])
            self.args.preview = False
            with self.assertRaises(ValueError):
                self.invoke()
            self.args.approve_plan_digest = preview["approval_digest"]
            summary = self.invoke()
            self.assertEqual(summary["stop_reason"],"REVIEW_ORIGINALS")
            self.assertEqual(study_fingerprint(self.root),before)
            self.assertEqual(json.loads((self.root/"evidence.json").read_text()),[])
            self.assertEqual(json.loads((self.root/"public-investigation"/"plan.json").read_text())
                             ["plan"]["transfer"]["action_id"],action["action_id"])
            network.assert_not_called()
            (self.root/"needs.json").write_text('[{"need_id":"N9"}]')
            self.args.resume = True
            with self.assertRaises(ValueError):
                self.invoke()

    def test_analog_review_cli_binds_original_receipt(self):
        preview = self.invoke()
        self.args.preview = False
        self.args.approve_plan_digest = preview["approval_digest"]
        self.invoke()
        basis = run_review(self.root)
        request = self.root/"context-review-input.json"
        request.write_text(json.dumps({"basis_sha256":basis["basis_sha256"],
            "question":"What comparable conditions exist?", "hypothesis":"Moisture changes the constraint",
            "reviewer_kind":"MODEL","rows":[{"source_ref":REF,"stance":"CONTEXT_ONLY",
            "observed_episode":False,"reason":"Synthetic contextual example",
            "content_sha256":canonical_digest(EXCERPT),"locator":LOCATOR}]}))
        review = run_review(self.root,request,"RV1")
        mapping = self.root/"analog-review-input.json"
        dimensions = {key:{"status":"UNKNOWN","reason":"Fixture only","source_refs":[REF]}
                      for key in ("relationship","constraint_intensity","incentive","access","target_fit")}
        data = {"review_digest":canonical_digest(review),"domains":[{"domain":"grain storage",
            "relationship":"isolate moisture", "extremity":"humidity","break_condition":"different mechanism",
            "dimensions":dimensions}]}
        def call():
            mapping.write_text(json.dumps(data))
            return subprocess.run([sys.executable,str(SCRIPTS/"run_research.py"),"--workspace",str(self.root),
                "analog-review","--review-id","RV1","--request",str(mapping)],capture_output=True,text=True)
        before = study_fingerprint(self.root)
        proc = call()
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["next_move"],"REVIEW_UNRESOLVED_DIMENSIONS")
        self.assertEqual(study_fingerprint(self.root),before)
        command=[sys.executable,str(SCRIPTS/"run_research.py"),"--workspace",str(self.root),
                 "analog-review","--review-id","RV1","--mapping-id","AM1"]
        saved=subprocess.run(command+["--request",str(mapping)],capture_output=True,text=True)
        self.assertEqual(saved.returncode,0,saved.stderr)
        receipt=json.loads(saved.stdout)
        self.assertEqual(receipt["result"]["next_move"],"REVIEW_UNRESOLVED_DIMENSIONS")
        self.assertEqual(receipt["plan_digest"],basis["plan_sha256"])
        self.assertEqual(receipt["review_digest"],canonical_digest(review))
        replay=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(replay.returncode,0,replay.stderr)
        self.assertEqual(json.loads(replay.stdout),receipt)
        self.assertNotEqual(subprocess.run(command+["--request",str(mapping)],
                                          capture_output=True).returncode,0)
        stored=self.root/"public-investigation"/"analog-map-AM1.json"
        tampered=json.loads(stored.read_text())
        tampered["result"]["next_move"]="PLAN_TARGET_BEHAVIOR_TEST"
        stored.write_text(json.dumps(tampered))
        self.assertNotEqual(subprocess.run(command,capture_output=True).returncode,0)
        dimensions["relationship"]["status"]="SUPPORTED"
        self.assertNotEqual(call().returncode,0)
        dimensions["relationship"]["status"]="UNKNOWN"
        data["review_digest"]="stale"
        self.assertNotEqual(call().returncode,0)
        data["review_digest"]=canonical_digest(review)
        (self.root/"evidence.json").write_text('[{"evidence_id":"E1"}]')
        self.assertNotEqual(call().returncode,0)

    def test_rejects_mixed_providers_and_uncaptured_query(self):
        self.args.provider = ["github"]
        with self.assertRaises(ValueError):
            self.invoke()
        self.args.provider = None
        self.plan.write_text(json.dumps({"problem": "Grain storage", "routes": [{"query": "uncaptured query"}]}))
        with self.assertRaises(ValueError):
            self.invoke()


if __name__ == "__main__":
    unittest.main()
