import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"))
from program_learning import feedback, synthesis
from program_store import new_program, import_study, withdraw
from program_frontier import render_program
from interview_portfolio import plan
from study_fingerprint import canonical_digest


class ProgramLearningTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.old = Path(tmp.name) / "old"
        self.old.mkdir()
        data = {
            "manifest": {"fixture_type": "NONE", "study_id": "a" * 32},
            "decision": {"decision": "Investigate delay"},
            "sources": [{"source_id": "SRC1", "coverage": "FULL"}],
            "evidence": [{"evidence_id": "E1", "source_id": "SRC1", "evidence_basis": "REAL_HUMAN_TRACE",
                          "bounded_observation": "Delay reported", "exact_location": "line 1"}],
            "observability": [{"observability_id": "O1", "question": "How much delay?",
                               "decision_critical": True, "resolution": "OPEN", "status": "NOT_OBSERVABLE",
                               "evidence_refs": ["E1"]}],
            "candidates": [{"candidate_id": "C1", "candidate_ref": "SRC1"}],
            "lu_episodes": []}
        for name, value in data.items():
            (self.old / (name + ".json")).write_text(json.dumps(value))
        self.new = self.old.parent / "new"
        shutil.copytree(self.old, self.new)
        data["evidence"].append({"evidence_id": "E2", "source_id": "SRC1", "evidence_basis": "REAL_HUMAN_TRACE",
                                 "bounded_observation": "A later timestamp", "exact_location": "line 2"})
        (self.new / "evidence.json").write_text(json.dumps(data["evidence"]))
        self.program = new_program()
        self.r1 = import_study(self.program, "one", self.old)
        self.r2 = import_study(self.program, "one", self.new, self.r1)
        from study_fingerprint import study_fingerprint
        prior = {"study_fingerprint": study_fingerprint(self.old), "reviewed": True,
                 "review_rationale": "Fixture review", "budget_minutes": 60,
                 "questions": [{"question_ref": "O1", "weight": 1, "rationale": "Fixture"}],
                 "candidates": [{"candidate_id": "C1", "person_key": "opaque", "role": "CURRENT_NEED",
                                 "access": "POSSIBLE", "cost_minutes": 30, "questions": [
                                     {"question_ref": "O1", "evidence_refs": ["E1"], "rationale": "Fixture",
                                      "probe": "What happened?"}]}]}
        self.packet = {"previous_revision": self.r1, "new_revision": self.r2, "reviewed": True,
                       "review_rationale": "Fixture", "portfolio_packet": prior,
                       "portfolio_digest": canonical_digest(plan(self.old, prior)),
                       "outcomes": [{"candidate_id": "C1", "status": "COMPLETED", "actual_minutes": 25,
                                     "permission_confirmed": True, "rationale": "Fixture interview",
                                     "questions": [{"question_ref": "O1", "judgment": "NEW_EVIDENCE",
                                                    "evidence_refs": ["E2"], "rationale": "Fixture"}]}]}

    def test_feedback_replans_without_authority_or_state_changes(self):
        before = canonical_digest(self.program)
        result = feedback(self.program, "one", self.old, self.new, self.packet)
        self.assertEqual(before, canonical_digest(self.program))
        self.assertEqual(35, result["remaining_round_budget_minutes"])
        self.assertEqual(1, result["distinct_new_observation_records"])
        self.assertEqual("OPEN", result["outcomes"][0]["questions"][0]["current_resolution"])
        draft = result["successor_dossier"]["interview_review_packet"]
        self.assertFalse(draft["reviewed"])
        self.assertEqual(35, draft["budget_minutes"])
        self.assertEqual("UNKNOWN", draft["candidates"][0]["access"])
        self.assertEqual("COMPLETED", draft["candidates"][0]["previous_round_outcome"])

    def test_reject_old_evidence_and_unpermissioned_learning(self):
        self.packet["outcomes"][0]["questions"][0]["evidence_refs"] = ["E1"]
        with self.assertRaisesRegex(ValueError, "new, available"):
            feedback(self.program, "one", self.old, self.new, self.packet)
        self.packet["outcomes"][0]["questions"][0]["evidence_refs"] = ["E2"]
        self.packet["outcomes"][0]["permission_confirmed"] = False
        with self.assertRaisesRegex(ValueError, "permissioned"):
            feedback(self.program, "one", self.old, self.new, self.packet)

    def test_budget_and_withdrawal(self):
        self.packet["outcomes"][0]["actual_minutes"] = 65
        result = feedback(self.program, "one", self.old, self.new, self.packet)
        self.assertEqual(5, result["over_budget_minutes"])
        self.assertEqual("STOP_OR_APPROVE_NEW_BUDGET", result["next_step"])
        withdraw(self.program, {"study": "one", "revision": self.r2, "record": "E2"}, "CONSENT_WITHDRAWN")
        with self.assertRaisesRegex(ValueError, "new, available"):
            feedback(self.program, "one", self.old, self.new, self.packet)
        counts = synthesis(self.program)["studies"][0]["transitions"][0]["counts"]
        self.assertEqual(1, counts["INVALIDATED"])
        self.assertNotIn("NEW_OBSERVATION", counts)

    def test_revision_graphic_links_and_no_pooling(self):
        data = synthesis(self.program)
        counts = data["studies"][0]["transitions"][0]["counts"]
        self.assertEqual(1, counts["NEW_OBSERVATION"])
        self.assertEqual(1, counts["UNCHANGED"])
        html = render_program(self.program)
        self.assertIn("How has the research changed?", html)
        self.assertIn("NEW OBSERVATION", html)
        self.assertIn("Different study populations are not pooled", html)
        self.assertNotIn("Delay reported", html)


if __name__ == "__main__":
    unittest.main()
