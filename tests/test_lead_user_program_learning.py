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


    def test_current_cross_study_stances_and_stale_suppression(self):
        # This is a constructed structural receipt, not a real reviewed hypothesis.
        other = self.old.parent / "other"
        shutil.copytree(self.old, other)
        (other / "manifest.json").write_text(json.dumps({"fixture_type": "NONE", "study_id": "b"*32}))
        rev = import_study(self.program, "two", other)
        ref1 = {"study": "one", "revision": self.r2, "record": "E1"}
        ref2 = {"study": "two", "revision": rev, "record": "E1"}
        data = {"fixture_scope": "LIVE_STUDY", "claim": "Provisional comparison",
                "assessment": "PROVISIONAL", "opposition_assessment": "RECORDED",
                "components": [], "discovery": None, "supersedes": None,
                "observations": [{"ref": ref1, "stance": "SUPPORTS"},
                                 {"ref": ref2, "stance": "CONTRADICTS"}]}
        entry = {"kind": "HYPOTHESIS", "data": data}
        self.program["entries"][canonical_digest(entry)] = entry
        h, = synthesis(self.program)["hypotheses"]
        self.assertEqual("CURRENT", h["status"])
        self.assertEqual([ref1], h["studies"]["one"]["SUPPORTS"])
        self.assertEqual([ref2], h["studies"]["two"]["CONTRADICTS"])
        self.assertEqual(2, h["origin_components"])
        self.assertEqual(0, h["possible_shared_components"])
        (other / "decision.json").write_text('{"decision":"Changed"}')
        import_study(self.program, "two", other, rev)
        h, = synthesis(self.program)["hypotheses"]
        self.assertEqual("STALE", h["status"])
        self.assertEqual({}, h["studies"])
        self.assertIsNone(h["claim"])

    def test_reobserved_copy_cannot_count_as_new_learning(self):
        next_root = self.old.parent / "copy-observation"
        shutil.copytree(self.old, next_root)
        rows = json.loads((next_root / "evidence.json").read_text())
        rows.append({**rows[0], "evidence_id": "E2"})
        (next_root / "evidence.json").write_text(json.dumps(rows))
        program = new_program()
        older = import_study(program, "one", self.old)
        newer = import_study(program, "one", next_root, older)
        self.packet.update(previous_revision=older, new_revision=newer)
        with self.assertRaisesRegex(ValueError, "new, available"):
            feedback(program, "one", self.old, next_root, self.packet)
        self.assertEqual(1, synthesis(program)["studies"][0]["transitions"][0]["counts"]["REOBSERVED"])


if __name__ == "__main__":
    unittest.main()
