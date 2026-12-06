"""Run a two-round operational replay on short cited public source captures.

The same model selected and judged these sources. This is not a blinded
comparison, human adjudication, or proof of lead-user qualification.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "lead-user-research" / "scripts" / "run_research.py"
sys.path.insert(0, str(SCRIPT.parent))
from study_fingerprint import canonical_digest


class PublicFieldReplay(unittest.TestCase):
    def test_structured_real_source_continuation(self):
        # Reuse previously inspected sources: operational replay, not an unseen trial.
        case = json.loads((ROOT / "docs/reviews/field-public-source-replay-2026-12-03.json").read_text())
        first, second = case["rounds"]
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            study = folder / "study"
            base = [sys.executable, str(SCRIPT), "--workspace", str(study)]

            def run(*args, fail=False):
                result = subprocess.run(base + list(map(str, args)), capture_output=True, text=True)
                if fail:
                    self.assertEqual(result.returncode, 2, result.stderr)
                    return result.stderr
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(result.stdout) if result.stdout.strip().startswith("{") else None

            run("start", "--situation", case["situation"], "--decision", case["decision"])
            evidence = (study / "evidence.json").read_bytes()
            def packet(stage, number):
                capture, plan = folder / f"capture{number}.json", folder / f"plan{number}.json"
                capture.write_text(json.dumps(stage["capture"]))
                plan.write_text(json.dumps({"problem": case["situation"], "routes": [
                    {"query": stage["query"], "purpose": stage["purpose"]}]}))
                return ["investigate", "--round", number, "--plan", plan, "--public-snapshot", capture,
                        "--max-calls", 1, "--max-results", 2, "--per-call", 2,
                        "--inspection-budget", 2, "--audit-count", 1]
            args = packet(first, 1)
            preview = run(*args, "--preview")
            run(*args, "--allow-public-search", "--approve-plan-digest", preview["approval_digest"])
            basis = run("review-public")
            a, b = first["capture"]["records"]
            rows = [{"source_ref": a["source_ref"], "stance": "CONTRADICTS", "observed_episode": True,
                     "reason": "Explicit first-person successful GPS capture without mobile data",
                     "decision_implication": "Separate capture from subsequent synchronization",
                     "observation": {"kind": "FIRST_PERSON_EPISODE", "event": "Recorded observations on a non-data GPS device",
                                     "result": "Coordinates were captured correctly"}},
                    {"source_ref": b["source_ref"], "stance": "CONTEXT_ONLY", "observed_episode": False,
                     "reason": "Captured excerpt gives advice, not a bounded observed episode",
                     "observation": {"kind": "GUIDANCE", "event": None, "result": None}}]
            for row, record in zip(rows, (a, b)):
                row.update(content_sha256=canonical_digest(record["excerpt"]), locator=record["locator"])
            request = {"basis_sha256": basis["basis_sha256"], "reviewer_kind": "MODEL",
                       "question": case["question"], "hypothesis": first["hypothesis"], "rows": rows}
            path = folder / "review.json"
            path.write_text(json.dumps(request))
            run("review-public", "--request", path, "--review-id", "RV1")
            args = packet(second, 2)
            continuation = args + ["--after-review", "RV1", "--revised-hypothesis", second["hypothesis"]]
            run(*continuation, "--preview", fail=True)
            self.assertFalse((study / "public-investigation/round-2/plan.json").exists())
            request["investigation"] = {
                "source_refs": [a["source_ref"]], "gap": "Whether failures occur at upload despite working connectivity",
                "hypothesis": second["hypothesis"], "rival": "Uploads only fail when connectivity is absent",
                "observation": "A concrete failed upload under reported working connectivity",
                "if_hypothesis": "A failed upload can occur with working connectivity",
                "if_rival": "Failed upload requires absent connectivity",
                "decision_effect": "Investigate synchronization separately, without asserting network causality",
                "route": "PUBLIC_SEARCH", "query_sha256": canonical_digest(second["query"])}
            path.write_text(json.dumps(request))
            review = run("review-public", "--request", path, "--review-id", "RV2")
            self.assertEqual(len(review["contradicting_origins"]), 1)
            queue = run("prepare-evidence", "--review-id", "RV2")
            self.assertEqual(len(queue["candidates"]), 1)
            self.assertEqual(queue["investigation"], request["investigation"])
            continuation = args + ["--after-review", "RV2", "--revised-hypothesis", second["hypothesis"]]
            preview = run(*continuation, "--preview")
            self.assertEqual(preview["plan"]["continuation"]["investigation_sha256"],
                             canonical_digest(request["investigation"]))
            run(*continuation, "--allow-public-search", "--approve-plan-digest", preview["approval_digest"])
            second_basis = run("review-public", "--round", 2)
            self.assertEqual(len(second_basis["originals"]), 2)
            self.assertEqual((study / "evidence.json").read_bytes(), evidence)

    def test_real_source_capture_reassessment_and_followup(self):
        case = json.loads((ROOT / "docs" / "reviews" / "field-public-source-replay-2026-12-03.json").read_text())
        self.assertEqual(case["study_kind"], "UNBLINDED_PUBLIC_SOURCE_REPLAY")
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            study = directory / "study"
            base = [sys.executable, str(SCRIPT), "--workspace", str(study)]

            def run(*args):
                result = subprocess.run(base + list(map(str, args)), capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(result.stdout) if result.stdout.strip().startswith("{") else None

            run("start", "--situation", case["situation"], "--decision", case["decision"])
            fingerprint = (study / "evidence.json").read_bytes()
            first_summary = None
            for number, stage in enumerate(case["rounds"], 1):
                capture = directory / f"capture-{number}.json"
                plan = directory / f"plan-{number}.json"
                capture.write_text(json.dumps(stage["capture"]))
                plan.write_text(json.dumps({"problem": case["situation"], "routes": [
                    {"query": stage["query"], "purpose": stage["purpose"]}]}))
                args = ["investigate", "--round", number, "--plan", plan, "--public-snapshot", capture,
                        "--max-calls", 1, "--max-results", 2, "--per-call", 2,
                        "--inspection-budget", 2, "--audit-count", 1]
                if number > 1:
                    args += ["--after-review", f"RV{number - 1}", "--revised-hypothesis", stage["hypothesis"]]
                preview = run(*args, "--preview")
                result = run(*args, "--allow-public-search", "--approve-plan-digest", preview["approval_digest"])
                self.assertEqual(result["stop_reason"], "REVIEW_ORIGINALS")
                self.assertEqual(sum(op.get("provider_attempts", 0) for op in result["operations"]), 3)
                self.assertTrue(all(op.get("paid_provider_calls", 0) == 0 for op in result["operations"]))
                basis = run("review-public", "--round", number)
                records = {row["source_ref"]: row for row in stage["capture"]["records"]}
                self.assertEqual({row["source_ref"] for row in basis["originals"]}, set(records))
                judgments = []
                for declared in stage["judgments"]:
                    original = records[declared["source_ref"]]
                    judgments.append({**declared, "content_sha256": canonical_digest(original["excerpt"]),
                                      "locator": original["locator"]})
                request = directory / f"review-{number}.json"
                request.write_text(json.dumps({"basis_sha256": basis["basis_sha256"],
                                    "reviewer_kind": "MODEL", "question": case["question"],
                                    "hypothesis": stage["hypothesis"], "rows": judgments}))
                review = run("review-public", "--round", number, "--request", request, "--review-id", f"RV{number}")
                self.assertEqual(review["next_move"], stage["expected_move"])
                self.assertFalse(review["grade_promotion"])
                self.assertFalse(review["human_approval"])
                queue = run("prepare-evidence", "--round", number, "--review-id", f"RV{number}")
                self.assertEqual("REVIEW_DISCOVERY_PROVENANCE", queue["supported_next_action"])
                self.assertEqual("B", queue["canonical_next_move"]["next_phase"])
                self.assertEqual(canonical_digest(review), queue["review_sha256"])
                expected = "CONTRADICTS" if number == 1 else "SUPPORTS"
                self.assertTrue(queue["candidates"])
                for candidate in queue["candidates"]:
                    self.assertEqual(expected, candidate["stance"])
                    self.assertEqual("PENDING", candidate["qualification"])
                    self.assertEqual("EXCERPT_MATCHED", candidate["content_basis"])
                    self.assertEqual(canonical_digest(records[candidate["source_ref"]]["excerpt"]),
                                     candidate["content_sha256"])
                self.assertFalse(queue["grade_promotion"])
                # Audit the real capture with explicitly model-derived judgments.
                # This verifies plumbing, not independent human entailment.
                ref=next(iter(records))
                original=records[ref]
                audit_packet=directory/f"audit-{number}.json"
                audit_packet.write_text(json.dumps({"basis_sha256":basis["basis_sha256"],
                    "execution_basis":"REVIEWER_ATTESTED_PUBLIC_CAPTURE",
                    "sources":[{k:original[k] for k in ("source_ref","excerpt","locator")}],
                    "claims":[{"claim_id":"C1","text":stage["hypothesis"],"citations":[ref]}]}))
                frozen=run("audit-claims","--round",number,"--packet",audit_packet)
                self.assertNotIn("predictions",frozen["review_packet"])
                review_rows=directory/f"audit-reviews-{number}.json"
                review_rows.write_text(json.dumps([{"reviewer_id":"fixture-model","reviewer_kind":"MODEL",
                    "role":"PRIMARY","audit_sha256":frozen["audit_sha256"],
                    "independence_receipt_sha256":canonical_digest("not independent; fixture"),
                    "pairs":[{"claim_id":"C1","source_ref":ref,"label":"UNKNOWN","reason":"No independent review"}],
                    "claims":[{"claim_id":"C1","label":"UNKNOWN","reason":"No independent review"}]}]))
                result_audit=run("audit-claims","--round",number,"--packet",audit_packet,
                                 "--reviews",review_rows,"--audit-id",f"CA{number}")
                self.assertEqual(result_audit["review_basis"],"DIAGNOSTIC_ONLY")
                self.assertEqual(result_audit["claim_counts"],{"UNRESOLVED":1})
                self.assertFalse(result_audit["grade_promotion"])
                self.assertEqual((study / "evidence.json").read_bytes(), fingerprint)
                summary = study / "public-investigation" / "summary.json"
                if number == 1:
                    self.assertEqual(len(review["contradicting_origins"]), 2)
                    first_summary = summary.read_bytes()
                else:
                    self.assertEqual(len(review["supporting_origins"]), 1)
                    self.assertEqual(summary.read_bytes(), first_summary)
                    self.assertEqual(preview["plan"]["continuation"]["next_move"], "REASSESS_HYPOTHESIS")
            self.assertEqual(json.loads((study / "evidence.json").read_text()), [])
            self.assertEqual(json.loads((study / "lu_episodes.json").read_text()), [])
            decision_path = study / "decision.json"
            decision_data = json.loads(decision_path.read_text())
            decision_data["decision"] = "A later decision with a different evidence basis."
            decision_path.write_text(json.dumps(decision_data))
            result = subprocess.run(base + ["prepare-evidence", "--round", "2", "--review-id", "RV2"],
                                    capture_output=True, text=True)
            self.assertEqual(2, result.returncode)
            refreshed_basis = run("review-public", "--round", 2)
            self.assertNotEqual(basis["basis_sha256"], refreshed_basis["basis_sha256"])
            refreshed_request = json.loads(request.read_text())
            refreshed_request["basis_sha256"] = refreshed_basis["basis_sha256"]
            request.write_text(json.dumps(refreshed_request))
            run("review-public", "--round", 2, "--request", request, "--review-id", "RV3")
            refreshed_queue = run("prepare-evidence", "--round", 2, "--review-id", "RV3")
            self.assertEqual(refreshed_basis["evidence_sha256"], refreshed_queue["evidence_sha256"])




if __name__ == "__main__":
    unittest.main()
