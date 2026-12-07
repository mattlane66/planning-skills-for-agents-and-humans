from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"))
from decision_transfer_visuals import approval_valid, project_transfer, render_html, markdown_lines
from study_fingerprint import canonical_digest


class DecisionTransferVisualTests(unittest.TestCase):
    def fixture(self):
        packet = {"registration": {"lead_measure": "Lead measure", "mainstream_measure": "Current measure", "period_unit": "MONTH"},
                  "cohorts": [
                      {"stratum": "s", "group": "LEAD", "participant_key": "PRIVATE_NAME", "evidence_refs": ["E1"]},
                      {"stratum": "s", "group": "CURRENT_NEED", "evidence_refs": ["E2"]}],
                  "series": [{"period": p, "lead": {"count": 1, "eligible": 4, "available": p, "evidence_refs": ["E1"]},
                              "mainstream": {"count": 2, "eligible": 5, "available": p, "evidence_refs": ["E2"]}}
                             for p in (1, 3)]}
        result = {"population": {"stratum_codes": {"s": {"code": {"LEAD": {"PRESENT": 0, "ABSENT": 0, "UNKNOWN": 1},
                                                                   "CURRENT_NEED": {"PRESENT": 1, "ABSENT": 0, "UNKNOWN": 0}}}}},
                  "forecast": {"scored": [{}], "pending": [], "skipped": [], "baseline_brier": .25,
                               "augmented_brier": .1, "persistence_brier": .2, "climatology_brier": .24}}
        return packet, result

    def test_missing_unknown_and_observed_values(self):
        packet, result = self.fixture()
        data = project_transfer(packet, result)
        self.assertEqual(["COMPARISON"], data["cohorts"][0]["missing"])
        self.assertEqual(1, data["cohorts"][0]["rows"][0]["counts"]["UNKNOWN"])
        html = render_html(data)
        self.assertIn("Missing comparison groups: COMPARISON", html)
        self.assertIn("1 / 4", html)
        self.assertIn("0.1000", html)
        self.assertNotIn("PRIVATE_NAME", html)
        self.assertNotIn('stroke-width="2"', html)  # gaps must not be interpolated
        md = "\n".join(markdown_lines(data, str))
        self.assertIn("| LEAD | 1 | 0 | 0 | 1 | E1 |", md)
        self.assertIn("| 1 | 1 / 4 | 1 | E1 |", md)
        self.assertIn("| Lead-user augmented | 0.1000 |", md)

    def test_outward_review_binding_and_visible_sources(self):
        packet, result = self.fixture()
        visible = {"E1": "study-e1", "E2": "study-e2"}
        self.assertEqual("REPORTING_REVIEW_REQUIRED", project_transfer(packet, result, visible)["status"])
        packet["decision_reporting"] = {"approved_by_human": True, "rationale": "Review", "basis_digest": canonical_digest(packet)}
        self.assertTrue(approval_valid(packet))
        html = render_html(project_transfer(packet, result, visible))
        self.assertIn('href="#study-e1"', html)
        hidden = project_transfer(packet, result, {"E1": "study-e1"})
        self.assertFalse(hidden["cohorts"])
        self.assertIsNone(hidden["forecast"])
        self.assertEqual(["lead"], [chart["channel"] for chart in hidden["series"]])
        self.assertNotIn("E2", render_html(hidden))
        packet["series"][0]["lead"]["count"] = 2
        self.assertFalse(approval_valid(packet))


if __name__ == "__main__":
    unittest.main()
