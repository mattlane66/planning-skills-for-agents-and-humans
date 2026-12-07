import json
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from decision_visuals import select, render, matrices, markdown_lines
from interview_portfolio import plan, prepare, render_private_html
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


    def test_matrix_preserves_unknowns_and_markdown_parity(self):
        study = {"id": "s", "decision": {}, "scope": "LIVE_STUDY",
                 "decision_result": {"status": "TEST"}, "records": [
            node("n", "Need", {"concept_gate_status": "PASS", "statement": "Gap"}),
            node("r1", "Research fit criterion", {"status": "PASS", "requirement": "Criterion one"}, {"need_id": ["n"]}),
            node("r2", "Research fit criterion", {"status": "PASS"}, {"need_id": ["n"]}),
            node("r3", "Research fit criterion", {"status": "PROVISIONAL"}, {"need_id": ["n"]}),
            node("m1", "Research mechanism", {"mechanism": "One"}, {"need_id": ["n"], "requirement_ids": ["r1"]}),
            node("m2", "Research mechanism", {"mechanism": "Two"}, {"need_id": ["n"], "criteria_not_met": ["r1", "r2"],
                                                                 "requirement_ids": ["r2"]})]}
        fits = matrices(study)
        self.assertEqual([["MET", "NOT MET"], ["UNKNOWN", "UNKNOWN"]], [r["cells"] for r in fits[0]["rows"]])
        self.assertIn("fit-not-met", render([study]))
        md = "\n".join(markdown_lines(study, str))
        self.assertIn("| r1 — Criterion one | MET | NOT MET |", md)
        self.assertIn("| r2 — r2 | UNKNOWN | UNKNOWN |", md)
        self.assertNotIn("r3", md)
        study["records"][0]["fields"]["concept_gate_status"] = "FAIL"
        self.assertEqual([], matrices(study))


class PortfolioTests(unittest.TestCase):
    def test_complementarity_budget_stale_and_access(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            state = {"manifest": {"fixture_type": "NONE"},
                     "observability": [{"observability_id": q, "decision_critical": True,
                                        "status": "NOT_OBSERVABLE", "resolution": "FIELDWORK_REFERRAL"}
                                       for q in ("O1", "O2", "O3")],
                     "candidates": [{"candidate_id": c, "candidate_ref": "E1"} for c in ("C1", "C2", "C3", "C4")],
                     "evidence": [{"evidence_id": "E1", "source_id": "SRC1",
                                   "evidence_basis": "REAL_HUMAN_TRACE"}],
                     "sources": [{"source_id": "SRC1", "coverage": "FULL"}]}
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
            # Profile/contact data are private, optional, reviewed and source-linked.
            state["sources"][0].update({"url": "https://example.org/professional-profile",
                                         "outward_citation_allowed": True})
            (root / "sources.json").write_text(json.dumps(state["sources"]))
            packet["study_fingerprint"] = study_fingerprint(root)
            profile = {"name": "Fixture Person", "professional_context": "Fixture role",
                       "attribution_rationale": "Reviewed original", "checked_on": "2026-12-07",
                       "profile_source_refs": ["SRC1"],
                       "contact_routes": [{"kind": "PROFESSIONAL_PROFILE", "source_ref": "SRC1",
                                           "rationale": "Public professional route"}]}
            packet["candidates"][0]["professional_profile"] = profile
            with self.assertRaisesRegex(ValueError, "opt-in"):
                plan(root, packet)
            packet["include_private_candidate_profiles"] = True
            result = plan(root, packet)
            self.assertEqual(12, result["covered_weight"])
            self.assertEqual("Fixture Person", result["selected"][0]["professional_profile"]["name"])
            html = render_private_html(result)
            self.assertIn('href="https://example.org/professional-profile"', html)
            self.assertIn("not independently verified identity", html)
            self.assertNotIn("person_key", html)
            profile["contact_routes"][0]["source_ref"] = "SRC999"
            with self.assertRaisesRegex(ValueError, "accessible public source"):
                plan(root, packet)
            del packet["candidates"][0]["professional_profile"]
            del packet["include_private_candidate_profiles"]
            packet["candidates"][2]["person_key"] = "p1"
            result = plan(root, packet)
            self.assertEqual(["C3"], [r["candidate_id"] for r in result["selected"]])
            self.assertEqual(["O1"], result["uncovered_questions"])

            seeds = prepare(root)
            self.assertFalse(seeds["reviewed"])
            self.assertEqual(["E1"], seeds["candidates"][0]["candidate_evidence_refs"])
            self.assertIsNone(seeds["candidates"][0]["person_key"])
            self.assertIsNone(seeds["questions"][0]["weight"])
            self.assertIn("Who should we learn from next?", render_private_html(plan(root, packet)))
            packet["candidates"][2]["person_key"] = "p3"
            # Explicit contrast roles require distinct information targets.
            packet["questions"] = [{"question_ref": "O1", "weight": 6, "rationale": "Contrast",
                                    "role_weights": {"LEAD_USER_CANDIDATE": 3, "CURRENT_NEED": 3}}]
            first = candidate("C1", "p1", ["O1"])
            first["role"] = "LEAD_USER_CANDIDATE"
            packet["candidates"] = [first, candidate("C3", "p3", ["O1"])]
            result = plan(root, packet)
            self.assertEqual(["C1", "C3"], [r["candidate_id"] for r in result["selected"]])
            self.assertEqual(["O1"], result["covered_questions"])
            packet["budget_minutes"] = 30
            result = plan(root, packet)
            self.assertEqual([], result["covered_questions"])
            self.assertEqual(1, len(result["uncovered_slots"]))
            (root / "decision.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "Stale"):
                plan(root, packet)


if __name__ == "__main__":
    unittest.main()
