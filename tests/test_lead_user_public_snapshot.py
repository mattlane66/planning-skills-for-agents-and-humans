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

    def test_public_connection_research_development_replay(self):
        # Original public reports inspected 2026-12-06; this is curated,
        # model-reviewed desk development, NOT a prospective unseen trial.
        from analog_discovery import run_domain_review
        from public_review import evidence_queue
        from social_research import normalize_primary_url
        self.root = self.root.with_name("connection-study")
        subprocess.run([sys.executable,str(SCRIPTS/"run_research.py"),"--workspace",str(self.root),
                        "start","--situation","Small workshops reconnect interchangeable fluid hoses during maintenance.",
                        "--decision","Which connection error mechanisms warrant target research?"],check=True,capture_output=True)
        self.args.workspace = self.root
        q1 = "wrong connection identical fittings prevent misconnections field incident physical keying incompatible connectors"
        q2 = "wrong hose connection incident interchangeable coupling failure report wrong line"
        specs = [
            ("https://patientsafety.pa.gov/ADVISORIES/Pages/201006_41.aspx",
             "Tubing Misconnections","The physician was notified and discovered that the tube feeding was connected to the sump instead of the jejunal feeding tube",
             "Reported sump-drain incident before Prevention Methods","SUPPORTS"),
            ("https://s3.eu-west-1.amazonaws.com/assets.stepchangeinsafety.net/Alerts-and-Moments/762-Safety-Alert.pdf",
             "Cross Connection of Air/Hydraulic Hoses","the fittings on the different lines were no longer compatible and hence physically impossible to cross connect in future.",
             "PDF page 20, incident 181, Description","SUPPORTS"),
            ("https://www.imca-int.com/resources/safety/safety-flashes/0423-electrolytic-corrosion-failure-of-fire-hose-couplings/",
             "Electrolytic corrosion: Failure of fire hose couplings","But due to corrosion, the floating part was tightly seized on the hose barb shaft.",
             "What went wrong?","CONTRADICTS"),
        ]
        records = [{"source_ref":normalize_primary_url(url),"origin_ref":normalize_primary_url(url),
                    "title":title,"excerpt":excerpt,"locator":locator}
                   for url,title,excerpt,locator,stance in specs]
        refs = [r["source_ref"] for r in records]
        self.plan.write_text(json.dumps({"problem":"Incorrect hose connection",
            "routes":[{"query":q1,"path":"ADVANCED_ANALOG"},{"query":q2,"path":"ADVANCED_ANALOG","purpose":"REFUTATION"}]}))
        self.snapshot.write_text(json.dumps({"contract":"lur-public-snapshot-v1","acquisition_basis":"PUBLIC_SOURCE_CAPTURE",
            "captured_at":"2026-12-06T00:00:00Z","records":records,
            "routes":[{"query":q1,"source_refs":refs[:2]},{"query":q2,"source_refs":[refs[1],refs[2]]}]}))
        self.args.inspection_budget=4
        self.args.max_calls=4
        before=study_fingerprint(self.root)
        with patch("social_providers.request_json") as network:
            preview=self.invoke()
            self.args.preview=False
            self.args.approve_plan_digest=preview["approval_digest"]
            self.invoke()
            basis=run_review(self.root)
            self.assertEqual({r["source_ref"] for r in basis["originals"]},set(refs))
            judgments=[]
            reasons=["Wrong destination documented; source is a case report, not a recruited target user.",
                     "Reported implemented prevention after cross connection; no recurrence denominator.",
                     "Material degradation is a distinct failure mechanism, not wrong destination."]
            for record,spec,reason in zip(records,specs,reasons):
                judgments.append({"source_ref":record["source_ref"],"stance":spec[-1],"observed_episode":True,
                    "reason":reason,"decision_implication":reason,
                    "locator":record["locator"],"content_sha256":canonical_digest(record["excerpt"])})
            request=self.root/"review-input.json"
            request.write_text(json.dumps({"basis_sha256":basis["basis_sha256"],
                "question":"Does physical connection ambiguity explain all relevant coupling failures?",
                "hypothesis":"Wrong destination or compatibility explains the selected failures",
                "reviewer_kind":"MODEL","rows":judgments}))
            review=run_review(self.root,request,"RV1")
            self.assertEqual(review["next_move"],"REASSESS_HYPOTHESIS")
            def candidate(name,ref,relation,reason):
                dimensions={key:{"status":"UNKNOWN","reason":"Independent target evidence absent","source_refs":[ref]}
                            for key in ("relationship","constraint_intensity","incentive","access","target_fit")}
                dimensions["relationship"]={"status":relation,"reason":reason,"source_refs":[ref]}
                return {"domain":name,"relationship":reason,"extremity":"Potential severe operational consequence",
                        "break_condition":"A mechanism other than destination ambiguity","dimensions":dimensions}
            mapping=self.root/"mapping-input.json"
            mapping.write_text(json.dumps({"review_digest":canonical_digest(review),"domains":[
                candidate("Clinical tubing",refs[0],"SUPPORTED",reasons[0]),
                candidate("Offshore fluid transfer",refs[1],"SUPPORTED",reasons[1]),
                candidate("Fire hose corrosion",refs[2],"CONTRADICTED",reasons[2])]}))
            result=run_domain_review(self.root,1,"RV1",mapping,"AM1")["result"]
            self.assertEqual([r["disposition"] for r in result["domains"]],
                             ["INVESTIGATE_UNRESOLVED","INVESTIGATE_UNRESOLVED","REJECT_PROVISIONALLY"])
            self.assertFalse(result["grade_promotion"])
            self.assertFalse(evidence_queue(self.root,1,"RV1")["grade_promotion"])
            self.assertEqual(study_fingerprint(self.root),before)
            self.assertEqual(json.loads((self.root/"evidence.json").read_text()),[])
            network.assert_not_called()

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
