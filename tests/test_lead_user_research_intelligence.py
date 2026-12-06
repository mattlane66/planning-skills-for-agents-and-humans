import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"))
from research_intelligence import review_dossier, advisory
from study_fingerprint import study_fingerprint


class ResearchIntelligenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        state = {
            "manifest": {"fixture_type": "NONE"},
            "decision": {"decision": "Investigate recovery effort"},
            "observability": [
                {"observability_id": "O1", "question": "How much recovery time is lost?",
                 "decision_critical": True, "status": "NOT_OBSERVABLE", "resolution": "FIELDWORK_REFERRAL",
                 "evidence_refs": ["E1"]},
                {"observability_id": "O2", "question": "Does the color match?",
                 "decision_critical": True, "status": "NOT_OBSERVABLE", "resolution": "OPEN",
                 "evidence_refs": []},
                {"observability_id": "O3", "question": "Future adoption trend",
                 "decision_critical": False, "status": "UNKNOWN", "resolution": "OPEN"},
                {"observability_id": "O4", "question": "Known costs",
                 "decision_critical": True, "status": "TRACE_OBSERVABLE", "resolution": "RESOLVED_BY_TRACES"}],
            "decision_outcome": {"status": "TEST", "action_now": [
                {"action_id": "A1", "test_design": {"observability_refs": ["O1"], "crux": "Recovery time",
                                                    "hypothesis_refs": ["H1"]}}]},
            "hypotheses": [{"hypothesis_id": "H1", "evidence_for": ["E1"], "evidence_against": ["E2"]}],
            "sources": [{"source_id": "SRC1", "coverage": "FULL"}, {"source_id": "SRC2", "coverage": "PARTIAL"},
                        {"source_id": "SRC3", "coverage": "UNREADABLE"}],
            "evidence": [
                {"evidence_id": "E1", "source_id": "SRC1", "evidence_basis": "REAL_HUMAN_TRACE",
                 "bounded_observation": "Recovery time varied.", "exact_location": "line 3"},
                {"evidence_id": "E2", "source_id": "SRC2", "evidence_basis": "REAL_HUMAN_STATEMENT",
                 "bounded_observation": "A contrasting occasion."},
                {"evidence_id": "E3", "source_id": "SRC1", "evidence_basis": "SYNTHETIC_OR_SIMULATED",
                 "bounded_observation": "Recovery time"},
                {"evidence_id": "E4", "source_id": "SRC3", "evidence_basis": "REAL_HUMAN_TRACE",
                 "bounded_observation": "Recovery time"}],
            "candidates": [{"candidate_id": "C1", "candidate_ref": "SRC1"}, {"candidate_id": "C2", "candidate_ref": "SRC2"},
                           {"candidate_id": "C3", "candidate_ref": "SRC3"}],
            "lu_episodes": []}
        for name, data in state.items():
            (self.root / (name + ".json")).write_text(json.dumps(data))

    def test_decision_bound_and_no_invented_data(self):
        before = study_fingerprint(self.root)
        result = review_dossier(self.root)
        self.assertEqual(before, result["study_fingerprint"])
        self.assertEqual(before, study_fingerprint(self.root))
        self.assertEqual(["O1", "O2"], [q["question_ref"] for q in result["questions"]])
        q = result["questions"][0]
        self.assertEqual(["A1"], q["decision_action_refs"])
        self.assertEqual(["E1", "E2"], [r["evidence_ref"] for r in q["review_originals"]])
        self.assertEqual("BURDEN", q["chart_proposals"][0]["family"])
        self.assertIsNone(q["chart_proposals"][0]["draft"]["unit"])
        self.assertEqual([], q["chart_proposals"][0]["draft"]["observations"])
        self.assertEqual([], result["questions"][1]["chart_proposals"])
        roster = result["interview_review_packet"]
        self.assertFalse(roster["reviewed"])
        self.assertEqual(["E1"], roster["candidates"][0]["proposed_mappings"][0]["evidence_refs"])
        self.assertEqual(["E2"], roster["candidates"][1]["proposed_mappings"][0]["evidence_refs"])
        self.assertEqual([], roster["candidates"][2]["proposed_mappings"])
        self.assertTrue(all(not c["questions"] and c["access"] == "UNKNOWN" for c in roster["candidates"]))
        self.assertNotIn("E3", json.dumps(result))
        self.assertNotIn("E4", json.dumps(result))
        self.assertEqual("PROPOSAL_ONLY", advisory(self.root)["authority"])

    def test_bounded_retrieval_and_fixture_rejection(self):
        result = review_dossier(self.root, 1)
        self.assertEqual(1, result["questions"][0]["additional_retrieval_hits"])
        with self.assertRaises(ValueError):
            review_dossier(self.root, 0)
        (self.root / "manifest.json").write_text('{"fixture_type":"SYNTHETIC_REFERENCE"}')
        self.assertIsNone(advisory(self.root))
        with self.assertRaisesRegex(ValueError, "Live study"):
            review_dossier(self.root)


if __name__ == "__main__":
    unittest.main()
