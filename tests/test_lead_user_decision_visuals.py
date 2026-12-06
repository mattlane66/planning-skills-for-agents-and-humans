import json
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from decision_visuals import select, render
from interview_portfolio import plan
from study_fingerprint import study_fingerprint


def node(anchor, kind, fields, refs=None):
    return {"anchor": anchor, "id": anchor, "kind": kind, "fields": fields, "refs": refs or {}}


class DecisionVisualTests(unittest.TestCase):
    def test_counts_deduplicate_and_keep_overlap(self):
        study = {"id": "study-1", "scope": "LIVE_STUDY", "decision": {"domain": "test"},
                 "decision_result": {"status": "TEST"}, "records": [
            node("n1", "Need", {"statement": "<script>x</script>", "concept_gate_status": "FAIL"},
                 {"finding_ids": ["f1", "f1", "f2", "missing"], "contradictions": ["f1"]}),
            node("f1", "Finding", {"epistemic_label": "VERIFIED"}),
            node("f2", "Finding", {"epistemic_label": "SPECULATIVE"}),
            node("h1", "Hypothesis", {"status": "WEAKENED"},
                 {"evidence_for": ["e1", "e1"], "evidence_against": ["e1", "e2"]}),
            node("e1", "Evidence", {}), node("e2", "Evidence", {})]}
        charts = select(study)
        self.assertEqual([["f1"], ["f1"]], charts[0]["rows"][0]["series"])
        self.assertEqual([["e1"], ["e1", "e2"]], charts[1]["rows"][0]["series"])
        html = render([study])
        self.assertIn('href="#f1"', html)
        self.assertNotIn("<script>x</script>", html)
        self.assertIn("not greater need intensity", html)
        study["decision_result"] = {}
        self.assertEqual([], select(study))

    def test_fixture_and_empty(self):
        study = {"id": "s", "decision": {}, "scope": "SYNTHETIC_REFERENCE",
                 "decision_result": {"status": "TEST"}, "records": []}
        self.assertEqual("", render([study]))
        study["records"] = [node("h", "Hypothesis", {}, {"evidence_for": ["e"]}),
                            node("e", "Evidence", {})]
        self.assertIn("Non-empirical", render([study]))


class PortfolioTests(unittest.TestCase):
    def test_complementarity_budget_stale_and_access(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            state = {"manifest": {"fixture_type": "NONE"},
                     "observability": [{"observability_id": q, "decision_critical": True,
                                        "status": "NOT_OBSERVABLE", "resolution": "FIELDWORK_REFERRAL"}
                                       for q in ("O1", "O2", "O3")],
                     "candidates": [{"candidate_id": c} for c in ("C1", "C2", "C3", "C4")],
                     "evidence": [{"evidence_id": "E1", "source_id": "SRC1",
                                   "evidence_basis": "REAL_HUMAN_TRACE"}],
                     "sources": [{"source_id": "SRC1"}]}
            for name, value in state.items():
                (root / (name + ".json")).write_text(json.dumps(value))
            def candidate(c, person, qs, access="POSSIBLE"):
                return {"candidate_id": c, "person_key": person, "role": "CURRENT_NEED",
                        "cost_minutes": 30, "access": access, "questions": [
                    {"question_ref": q, "evidence_refs": ["E1"], "rationale": "Reviewed case",
                     "probe": "What happened next?"} for q in qs]}
            packet = {"study_fingerprint": study_fingerprint(root), "reviewed": True,
                      "review_rationale": "Fixture review", "budget_minutes": 60,
                      "questions": [{"question_ref": q, "weight": w, "rationale": "Fixture priority"}
                                    for q, w in (("O1", 5), ("O2", 4), ("O3", 3))],
                      "candidates": [candidate("C1", "p1", ["O1"]), candidate("C2", "p1", ["O2"]),
                                     candidate("C3", "p3", ["O2", "O3"]),
                                     candidate("C4", "p4", ["O1", "O2", "O3"], "UNKNOWN")]}
            result = plan(root, packet)
            self.assertEqual(["C1", "C3"], [r["candidate_id"] for r in result["selected"]])
            self.assertEqual(12, result["covered_weight"])
            self.assertEqual(60, result["selected_minutes"])
            self.assertEqual([], result["uncovered_questions"])
            self.assertNotIn("person_key", json.dumps(result))
            packet["candidates"][2]["person_key"] = "p1"
            result = plan(root, packet)
            self.assertEqual(["C3"], [r["candidate_id"] for r in result["selected"]])
            self.assertEqual(["O1"], result["uncovered_questions"])
            (root / "decision.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "Stale"):
                plan(root, packet)


if __name__ == "__main__":
    unittest.main()
