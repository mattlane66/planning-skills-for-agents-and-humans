"""Independent permutation and analytical oracles for the two phase-local operations."""

import itertools
from fractions import Fraction
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research/scripts"))
from quantitative_methods import run


def exhaustive(referrals, targets, budget, limit, scores=None):
    hits, costs = [], []
    for permutation in itertools.permutations(referrals):
        order = sorted(permutation, key=scores.__getitem__, reverse=True) if scores else permutation
        history = []
        for seed in order:
            for _ in range(limit):
                if seed is None or seed in history or len(history) >= budget:
                    break
                history.append(seed)
                if seed in targets:
                    break
                seed = referrals[seed]
            if history and (history[-1] in targets or len(history) == budget):
                break
        hits.append(int(history[-1] in targets))
        costs.append(len(history))
    return Fraction(sum(hits), len(hits)), Fraction(sum(costs), len(costs))


class SourceSearchTests(unittest.TestCase):
    def test_all_three_node_graphs_and_budgets(self):
        ids = ("a", "b", "c")
        scores = {"a": 0, "b": 2, "c": 2}
        for edges in itertools.product((*ids, None), repeat=3):
            refs = dict(zip(ids, edges))
            for targets in (["c"], ["a", "c"]):
                for budget in (1, 2, 3):
                    request = {"operation": "pyramiding_policy_comparison", "referrals": refs,
                               "targets": targets, "contact_budget": budget, "chain_limit": 2,
                               "score_source": "frozen scores", "frozen_start_scores": scores}
                    policies = run(request)["result"]["policies"]
                    for name, limit, rank in (("SEQUENTIAL_RANDOM_SCREENING", 1, None),
                                              ("RANDOM_START_REFERRAL", 3, None),
                                              ("RANDOM_START_CHAIN_CUT", 2, None),
                                              ("RANKED_START_REFERRAL", 3, scores),
                                              ("RANKED_START_CHAIN_CUT", 2, scores)):
                        probability, cost = exhaustive(refs, targets, budget, limit, rank)
                        self.assertEqual(Fraction(policies[name]["success_probability_fraction"]), probability)
                        self.assertEqual(Fraction(policies[name]["expected_unique_contacts_fraction"]), cost)

    def test_rejects_partial_roster_and_unprovenanced_scores(self):
        request = {"operation": "pyramiding_policy_comparison", "referrals": {"a": "b"},
                   "targets": ["a"], "contact_budget": 1, "chain_limit": 1}
        with self.assertRaisesRegex(ValueError, "closed roster"):
            run(request)
        request.update(referrals={"a": "a"}, frozen_start_scores={"a": 1})
        with self.assertRaisesRegex(ValueError, "pre-contact"):
            run(request)

    def test_item_total_excludes_target(self):
        ids = ["target", "a", "b", "c", "d", "e"]
        rows = [{"respondent_id": str(i), "keyed_responses": dict.fromkeys(ids, [-1, 1, -1, 1][i])
                 | {"target": [-10, -10, 10, 10][i]}} for i in range(4)]
        request = {"operation": "item_total_selection", "facets": {"facet": ids}, "rows": rows}
        outcome = run(request)["result"]["facets"]["facet"]
        self.assertEqual(outcome["corrected_correlations"]["target"], 0)
        self.assertFalse(outcome["full_form_requirement_met"])
        rows[0]["keyed_responses"].pop("target")
        with self.assertRaisesRegex(ValueError, "complete"):
            run(request)

    def test_item_total_constant_reversed_and_tied_columns(self):
        ids = ["z", "b", "a", "m", "c", "n", "rev", "constant"]
        rows = [{"respondent_id": str(i), "keyed_responses": dict.fromkeys(ids, i)
                 | {"rev": 4-i, "constant": 2}} for i in range(5)]
        request = {"operation": "item_total_selection", "facets": {"ideas": ids}, "rows": rows}
        result = run(request)["result"]["facets"]["ideas"]
        self.assertEqual(result["full_form_ids"], ["a", "b", "c", "m", "n"])
        self.assertEqual(result["short_form_ids"], ["a"])
        self.assertAlmostEqual(result["corrected_correlations"]["rev"], -1)
        self.assertIsNone(result["corrected_correlations"]["constant"])
