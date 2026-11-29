import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"))
from need_solution import DIRECTIONS, PAIR_FIELDS, validate_need_solution
from research_method import select_method


class NeedSolutionTests(unittest.TestCase):
    def setUp(self):
        self.decision = {"need_solution_mode": "OPEN"}
        self.coverage = {"need_solution_routes": {
            direction: {"status": "DEFERRED", "rationale": "Bounded access", "search_refs": []}
            for direction in DIRECTIONS
        }}
        self.pair = {key: "UNKNOWN" for key in PAIR_FIELDS}
        self.pair.update(kind="HYPOTHESIS", evidence_refs=[], origin_refs=[],
                         prior_problem="UNKNOWN", viability="UNKNOWN",
                         alternative_formulations=["Substitute activity"])
        self.search = {"search_id": "Q01", "query_or_route": "Inspect an enabling technology",
                       "evidentiary_role": "CONTEXT",
                       "pair_discovery": {"direction": "SOLUTION_LED", "clue": "Capability",
                                          "result_or_limitation": "One hypothesis",
                                          "pairs": [self.pair]}}
        self.coverage["need_solution_routes"]["SOLUTION_LED"] = {
            "status": "SEARCHED", "rationale": "Inspected a capability", "search_refs": ["Q01"]
        }

    def check(self, evidence=(), required=True):
        return validate_need_solution(self.decision, self.coverage, [self.search], list(evidence),
                                      require_coverage=required)

    def test_hypothesis_and_deferred_routes_are_valid(self):
        self.assertEqual(self.check(), [])

    def test_open_requires_all_routes_and_matching_receipt(self):
        del self.coverage["need_solution_routes"]["PAIR_LED"]
        self.assertTrue(any("PAIR_LED" in error for error in self.check()))
        self.coverage["need_solution_routes"]["SOLUTION_LED"]["search_refs"] = ["Q02"]
        self.assertTrue(any("matching" in error for error in self.check()))

    def test_capability_is_not_observed_human_pair(self):
        self.pair.update(kind="OBSERVED", evidence_refs=["E001"])
        self.assertTrue(any("not eligible" in error for error in self.check(
            [{"evidence_id": "E001", "evidence_basis": "NONHUMAN_CONTEXT"}])))
        self.assertEqual(self.check([{"evidence_id": "E001", "evidence_basis": "REAL_HUMAN_TRACE"}]), [])

    def test_unknown_origin_is_not_proof_of_no_formulation(self):
        self.pair["prior_problem"] = "NOT_FORMULATED"
        self.assertTrue(self.check())
        self.pair.update(kind="OBSERVED", evidence_refs=["E001"], origin_refs=["E001"])
        self.assertEqual(self.check([{"evidence_id": "E001", "evidence_basis": "REAL_HUMAN_STATEMENT"}]), [])

    def test_missing_baseline_and_hypothetical_observed_viability_rejected(self):
        del self.pair["baseline"]
        self.pair["viability"] = "OBSERVED_CONTEXT_ONLY"
        self.assertTrue(any("baseline" in error for error in self.check()))
        self.assertTrue(any("observed viability" in error for error in self.check()))

    def test_legacy_and_negative_result(self):
        self.assertEqual(validate_need_solution({}, {}, [], [], require_coverage=True), [])
        self.search["pair_discovery"]["pairs"] = []
        self.assertEqual(self.check(), [])

    def test_controller_distinct_routes_and_budget(self):
        for question, method in [("UNRECOGNIZED_NEED", "SOLUTION_LED"),
                                 ("NOVEL_PAIR", "PAIR_LED"),
                                 ("UNUSUALLY_GOOD_OUTCOME", "POSITIVE_DEVIANCE")]:
            focus = {"uncertainty": question, "decision_if_resolved": "Choose investigation",
                     "tools": ["retrieval"], "inputs": [], "remaining": {"source_opens": 1}}
            gate = {"state": "READY", "next_phase": "B"}
            self.assertEqual(select_method(gate, focus, [])["method"], method)
            focus["remaining"]["source_opens"] = 0
            self.assertEqual(select_method(gate, focus, [])["status"], "DEFERRED")
