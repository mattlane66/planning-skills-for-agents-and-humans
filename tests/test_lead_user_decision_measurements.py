from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"))
from decision_measurements import evaluate, project, render_html, markdown_lines, inspect, FILE
from study_fingerprint import canonical_digest, decision_measurement_basis, evidence_fingerprint, study_fingerprint


class DecisionMeasurementTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.write("manifest.json", {"fixture_type": "NONE"})
        self.write("needs.json", [{"need_id": "N1"}])
        self.write("decision_outcome.json", {"status": "TEST", "action_now": [{"action_id": "A1"}]})
        self.write("sources.json", [{"source_id": "SRC1", "coverage": "FULL"}])
        self.write("evidence.json", [{"evidence_id": "E"+str(i), "source_id": "SRC1",
                                     "evidence_basis": "REAL_HUMAN_TRACE"} for i in range(1, 5)])
        self.nodes = [{"id": "N1", "anchor": "study-n1", "kind": "Need", "fields": {"statement": "Need"}}] + [
            {"id": "E"+str(i), "anchor": "study-e"+str(i), "kind": "Evidence", "fields": {}} for i in range(1, 5)]
        self.packet = {"version": 1, "basis_digest": decision_measurement_basis(self.root), "comparisons": [
            {"comparison_id": "m1", "family": "PAIRED_OUTCOME", "measure": "Recovery time", "unit": "minutes",
             "denominator": "case", "sampling_frame": "Inspected cases", "method": "Recorded times",
             "measurement_basis": "OBSERVED_QUANTITY", "direction": "LOWER_BETTER", "limit": "Purposive cases",
             "action_refs": ["A1"], "observations": [
                 {"target_ref": "N1", "case_key": "PRIVATE_1", "evidence_refs": ["E1"],
                  "before": 12, "after": 4, "pair_context": "Same task"},
                 {"target_ref": "N1", "case_key": "PRIVATE_2", "evidence_refs": ["E2"],
                  "before": 8, "after": 6, "pair_context": "Same task"},
                 {"target_ref": "N1", "case_key": "PRIVATE_3", "evidence_refs": ["E3"],
                  "before": 1000, "after": None, "pair_context": "Incomplete"}]}]}

    def write(self, name, data):
        (self.root / name).write_text(json.dumps(data))

    def approve(self):
        self.packet.pop("review", None)
        self.packet["review"] = {"approved_by_human": True, "rationale": "Fixture review",
                                 "packet_digest": canonical_digest(self.packet)}
        self.write(FILE, self.packet)

    def test_paired_complete_cases_and_parity(self):
        before = evidence_fingerprint(self.root)
        full_before = study_fingerprint(self.root)
        self.approve()
        result = project(self.root, self.nodes, str)
        group = result["charts"][0]["groups"][0]
        self.assertEqual([10.0, 5.0], group["values"])
        self.assertEqual(-5.0, group["paired_delta"])
        self.assertEqual((3, 2, 1), (group["n"], group["known"], group["unknown"]))
        html = render_html(result)
        md = "\n".join(markdown_lines(result, str))
        self.assertIn("10.0", html)
        self.assertIn("10.0 | 5.0 | -5.0", md)
        self.assertIn('href="#study-e1"', html)
        self.assertIn("A1", md)
        self.assertNotIn("PRIVATE_", html + md + json.dumps(result))
        self.assertEqual(before, evidence_fingerprint(self.root))
        self.assertNotEqual(full_before, study_fingerprint(self.root))
        self.write("manifest.json", {"fixture_type": "NONE", "phase": "H", "study_status": "COMPLETE"})
        self.assertEqual("ANALYTICAL_ONLY", project(self.root, self.nodes, str)["status"])

    def test_review_stale_visibility_and_no_duplicate(self):
        self.write(FILE, self.packet)
        self.assertEqual("REPORTING_REVIEW_REQUIRED", project(self.root, self.nodes, str)["status"])
        self.approve()
        self.assertEqual(1, project(self.root, self.nodes[:-2], str)["omitted"])
        self.packet["comparisons"][0]["observations"][1]["evidence_refs"] = ["E1"]
        with self.assertRaisesRegex(ValueError, "Distinct evidence"):
            evaluate(self.root, self.packet)
        self.packet["comparisons"][0]["observations"][1]["evidence_refs"] = ["E2"]
        self.approve()
        self.write("decision_outcome.json", {"status": "HOLD", "action_now": [{"action_id": "A1"}]})
        self.assertEqual("INVALID_OR_STALE", project(self.root, self.nodes, str)["status"])
        self.assertTrue(inspect(self.root)[1])

    def test_zero_and_unknown_are_distinct(self):
        chart = self.packet["comparisons"][0]
        chart["family"] = "BURDEN"
        for row, value in zip(chart["observations"], [0, None, 4]):
            row["value"] = value
        self.approve()
        group = project(self.root, self.nodes, str)["charts"][0]["groups"][0]
        self.assertEqual([2.0], group["values"])
        self.assertEqual(1, group["unknown"])
        chart.update(family="WORKAROUND", unit="episodes", measurement_basis="REVIEWED_BEHAVIOR_CODE",
                     direction="DESCRIPTIVE_ONLY")
        for row, response in zip(chart["observations"], ["BUILT", "UNKNOWN", "BUILT"]):
            row["response"] = response
        self.approve()
        group = project(self.root, self.nodes, str)["charts"][0]["groups"][0]
        self.assertEqual([2, 0, 0, 0, 0, 0, 1], group["values"])
        self.assertEqual(3, sum(group["values"]))


if __name__ == "__main__":
    unittest.main()
