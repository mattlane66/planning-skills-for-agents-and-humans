import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"))
from decision_review import prepare, compile_review
from interview_portfolio import plan, render_private_html
from study_fingerprint import study_fingerprint


class DecisionReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        state = {
            "manifest": {"fixture_type": "NONE"},
            "decision": {"decision": "Investigate recovery"},
            "observability": [
                {"observability_id": "O1", "question": "How much recovery time?", "decision_critical": True,
                 "status": "NOT_OBSERVABLE", "resolution": "FIELDWORK_REFERRAL", "evidence_refs": ["E1"]},
                {"observability_id": "O2", "question": "Does appearance matter?", "decision_critical": True,
                 "status": "NOT_OBSERVABLE", "resolution": "OPEN", "evidence_refs": []}],
            "decision_outcome": {"status": "TEST", "action_now": [
                {"action_id": "A1", "test_design": {"observability_refs": ["O1"], "crux": "Recovery time"}}]},
            "sources": [{"source_id": "SRC1", "coverage": "FULL"}, {"source_id": "SRC2", "coverage": "FULL"}],
            "evidence": [
                {"evidence_id": "E1", "source_id": "SRC1", "evidence_basis": "REAL_HUMAN_TRACE",
                 "bounded_observation": "A reported recovery took 12 minutes.", "exact_location": "line 3"},
                {"evidence_id": "E2", "source_id": "SRC2", "evidence_basis": "REAL_HUMAN_TRACE",
                 "bounded_observation": "Recovery time unknown.", "exact_location": "line 8"}],
            "candidates": [{"candidate_id": "C1", "candidate_ref": "SRC1"}, {"candidate_id": "C2", "candidate_ref": "SRC2"}],
            "lu_episodes": [],
            "needs": [{"need_id": "N1"}, {"need_id": "N2"}]}
        for name, data in state.items():
            (self.root / (name + ".json")).write_text(json.dumps(data))
        self.packet = prepare(self.root)
        self.packet["original_reviews"] = [
            {"evidence_ref": "E1", "source_ref": "SRC1", "location": "line 3", "disposition": "USABLE",
             "rationale": "Fixture record states a time; source attribution reviewed in fixture."},
            {"evidence_ref": "E2", "source_ref": "SRC2", "location": "line 8", "disposition": "CONTEXT_ONLY",
             "rationale": "Time missing."}]
        comparison = {"comparison_id": "m1", "family": "BURDEN", "measure": "Recovery time", "unit": "minutes",
                      "denominator": "case", "sampling_frame": "Inspected case", "method": "Reported duration",
                      "measurement_basis": "REPORTED_QUANTITY", "direction": "LOWER_BETTER", "limit": "One report",
                      "action_refs": ["A1"], "observations": [
                          {"target_ref": "O1", "case_key": "opaque", "value": 12, "evidence_refs": ["E1"]}]}
        self.packet["question_reviews"][0].update(disposition="RENDER", rationale="Duration informs further investigation",
            family="BURDEN", decision_if_positive="Investigate recurrence", decision_if_negative="Defer",
            evidence_refs=["E1"], comparisons=[comparison])
        self.packet["question_reviews"][1].update(disposition="NO_CHART", rationale="No discriminating measurement")
        self.packet["candidate_reviews"] = [
            {"candidate_id": "C1", "question_ref": "O1", "disposition": "INTERVIEW",
             "rationale": "Reported recovery episode", "evidence_refs": ["E1"], "role": "CURRENT_NEED",
             "guide": {"episode_anchor": "Reported recovery", "participant_role": "Verify operator",
                       "observable_gap": "Steps and elapsed duration", "attribution_rationale": "Check actor in source",
                       "probe": "Walk me through your most recent recovery.",
                       "contrast_probe": "Recall a recovery that went differently.",
                       "artifact_probe": "Is there a permitted timestamped record?",
                       "refuter": "No consequential lost time", "privacy_note": "Check consent before naming records."}},
            {"candidate_id": "C2", "question_ref": "O1", "disposition": "DEFER", "evidence_refs": ["E2"],
             "rationale": "Insufficient evidence of direct role"}]

    def test_compile_selection_and_private_guide(self):
        before = study_fingerprint(self.root)
        result = compile_review(self.root, self.packet)
        self.assertEqual(before, study_fingerprint(self.root))
        self.assertEqual(["m1"], [x["comparison_id"] for x in result["measurement_packet_draft"]["comparisons"]])
        self.assertNotIn("review", result["measurement_packet_draft"])
        self.assertEqual(2, result["unassessed_candidate_question_pairs"])
        draft = result["interview_packet_draft"]
        self.assertFalse(draft["reviewed"])
        self.assertIsNone(draft["budget_minutes"])
        self.assertEqual(["O1", "O2"], [q["question_ref"] for q in draft["questions"]])
        draft.update(reviewed=True, review_rationale="Fixture", budget_minutes=30)
        for q in draft["questions"]:
            q.update(weight=1, rationale="Fixture")
        draft["candidates"][0].update(person_key="p1", cost_minutes=30, access="POSSIBLE")
        selected = plan(self.root, draft)
        self.assertIn("Walk me through your most recent recovery.", render_private_html(selected))
        self.assertIn("Recall a recovery that went differently.", render_private_html(selected))
        self.assertEqual(["O2"], selected["uncovered_questions"])

    def test_reject_wrong_source_and_cross_candidate_evidence(self):
        self.packet["original_reviews"][0]["location"] = "not the locator"
        with self.assertRaisesRegex(ValueError, "locator"):
            compile_review(self.root, self.packet)
        self.packet["original_reviews"][0]["location"] = "line 3"
        self.packet["candidate_reviews"][0]["evidence_refs"] = ["E2"]
        with self.assertRaisesRegex(ValueError, "attributed"):
            compile_review(self.root, self.packet)

    def test_missing_question_and_stale_review(self):
        missing = self.packet["question_reviews"].pop()
        with self.assertRaisesRegex(ValueError, "every eligible"):
            compile_review(self.root, self.packet)
        self.packet["question_reviews"].append(missing)
        (self.root / "decision.json").write_text('{"decision":"Revised"}')
        with self.assertRaisesRegex(ValueError, "Stale"):
            compile_review(self.root, self.packet)

    def test_deferred_chart_and_non_discriminating_measurement(self):
        q = self.packet["question_reviews"][0]
        q["decision_if_negative"] = q["decision_if_positive"]
        with self.assertRaisesRegex(ValueError, "different decision"):
            compile_review(self.root, self.packet)
        q.update(disposition="DEFER", comparisons=[], collection=None)
        result = compile_review(self.root, self.packet)
        self.assertIsNone(result["measurement_packet_draft"])


    def test_cross_need_comparison_requires_relevance(self):
        q = self.packet["question_reviews"][0]
        chart = q["comparisons"][0]
        chart["observations"][0]["target_ref"] = "N1"
        with self.assertRaisesRegex(ValueError, "explicit reviewed relevance"):
            compile_review(self.root, self.packet)
        q["target_rationales"] = {"N1": "This need describes the recovery burden"}
        result = compile_review(self.root, self.packet)
        self.assertEqual("N1", result["measurement_packet_draft"]["comparisons"][0]["observations"][0]["target_ref"])
        self.assertEqual(q["target_rationales"], result["question_decisions"][0]["target_rationales"])

    def test_collection_plan_keeps_observations_unestablished(self):
        q = self.packet["question_reviews"][0]
        q.update(disposition="COLLECT", comparisons=[], collection={
            "measure": "Recovery duration", "unit": "minutes", "denominator": "case",
            "sampling_frame": "Comparable observed cases", "method": "Timestamp audit",
            "missing_observation": "Recovery end", "comparison_condition": "Comparable workload",
            "stop_condition": "Stop if logs unavailable", "permission": "Ask first"})
        result = compile_review(self.root, self.packet)
        self.assertIsNone(result["measurement_packet_draft"])
        self.assertEqual("minutes", result["question_decisions"][0]["collection"]["unit"])
        q["collection"]["observations"] = []
        with self.assertRaisesRegex(ValueError, "manufacture observations"):
            compile_review(self.root, self.packet)


if __name__ == "__main__":
    unittest.main()
