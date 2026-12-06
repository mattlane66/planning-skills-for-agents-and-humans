import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"))
from decision_actions import project, render_html, markdown_lines


class DecisionActionTests(unittest.TestCase):
    def test_explicit_links_and_unmapped_questions(self):
        state = {"observability": [
            {"observability_id": "O1", "decision_critical": True, "resolution": "FIELDWORK_REFERRAL"},
            {"observability_id": "O2", "decision_critical": True, "resolution": "ACCEPTED_UNKNOWN"},
            {"observability_id": "O3", "decision_critical": True, "resolution": "RESOLVED_BY_TRACES"},
            {"observability_id": "O4", "decision_critical": False, "resolution": "OPEN"},
            {"observability_id": "O5", "decision_critical": True, "resolution": "OPEN"}],
            "decision_outcome": {"action_now": [
                {"action_id": "A1", "action": "Inspect logs", "timebox": "One day",
                 "test_design": {"observability_refs": ["O1", "O5"], "hypothesis_refs": ["H1", "H99"],
                                 "crux": "Actual loss", "if_positive": "Test",
                                 "if_negative": "Stop", "if_ambiguous": "Hold", "permission": "PRIVATE_NAME"}},
                {"action_id": "A2", "action": "No structured design"}]}}
        projection = {"decision_result": {"status": "TEST"}, "records": [
            {"id": f"O{i}", "anchor": f"study-o{i}", "kind": "Observability",
             "fields": {"question": f"Question {i}", "resolution": "UNKNOWN", "status": "UNKNOWN"}}
            for i in range(1, 5)] + [{"id": "H1", "anchor": "study-h1", "kind": "Hypothesis", "fields": {}}]}
        data = project(state, projection, lambda v: "Withheld" if v == "PRIVATE_NAME" else v)
        self.assertEqual(["O1", "O2"], [q["id"] for q in data["questions"]])
        self.assertEqual(["O1"], data["actions"][0]["targets"])
        self.assertEqual(["O2"], data["unmapped"])
        self.assertEqual(["H1"], [h["id"] for h in data["actions"][0]["hypotheses"]])
        html = render_html(data)
        md = "\n".join(markdown_lines(data, str))
        self.assertIn("TARGETED | NO RECORDED LINK", md)
        self.assertIn('href="#study-o1"', html)
        self.assertIn('href="#study-h1"', html)
        self.assertIn("If ambiguous", html)
        self.assertIn("Withheld", md)
        self.assertNotIn("PRIVATE_NAME", html + md + json.dumps(data))
        self.assertNotIn("O5", html + md)
        projection["decision_result"] = {}
        self.assertIsNone(project(state, projection, str))


if __name__ == "__main__":
    unittest.main()
