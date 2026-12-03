import itertools
import math
import random
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"))
from paulus_extreme_groups import paulus_extreme_groups


def packet(scores, k=2, policy="REJECT_CUTOFF_TIES"):
    return {"operation": "paulus_extreme_groups", "score_fit_frozen": True,
            "score_basis": "synthetic frozen keyed score, higher is more",
            "group_size": k, "tie_policy": policy,
            "rows": [{"creator_id": f"p{i}", "concept_id": f"c{i}",
                      "category": "a", "score": s} for i, s in enumerate(scores)]}


class ExtremeGroupsTests(unittest.TestCase):
    def test_exhaustive_disjoint_subset_oracle(self):
        # Independent oracle enumerates all disjoint groups and minimizes/maximizes sums.
        for scores in itertools.permutations(range(5)):
            request = packet(scores)
            result = paulus_extreme_groups(request)["categories"]["a"]
            candidates = [(sum(scores[i] for i in lo), sum(scores[i] for i in hi), lo, hi)
                          for lo in itertools.combinations(range(5), 2)
                          for hi in itertools.combinations(range(5), 2) if not set(lo) & set(hi)]
            minimum, maximum = min(x[0] for x in candidates), max(x[1] for x in candidates)
            self.assertEqual(result["lower"]["mean_score"], minimum / 2)
            self.assertEqual(result["upper"]["mean_score"], maximum / 2)
            self.assertEqual(result["mean_score"], 2)
            ids = lambda group: {m["concept_id"] for m in result[group]["members"]}
            self.assertFalse(ids("lower") & ids("upper"))
            self.assertEqual(ids("lower"), {f"c{i}" for i, v in enumerate(scores) if v <= 1})
            self.assertEqual(ids("upper"), {f"c{i}" for i, v in enumerate(scores) if v >= 3})

    def test_ties_input_order_and_affine_invariance(self):
        req = packet([1, 2, 2, 2, 4], policy="CONCEPT_ID_TOTAL_ORDER")
        result = paulus_extreme_groups(req)["categories"]["a"]
        self.assertTrue(result["lower_cutoff_tie"] and result["upper_cutoff_tie"])
        self.assertEqual([x["concept_id"] for x in result["lower"]["members"]], ["c0", "c1"])
        self.assertEqual([x["concept_id"] for x in result["upper"]["members"]], ["c3", "c4"])
        random.Random(42).shuffle(req["rows"])
        self.assertEqual(paulus_extreme_groups(req)["categories"]["a"], result)
        for row in req["rows"]:
            row["score"] = 3 * row["score"] - 8
        changed = paulus_extreme_groups(req)["categories"]["a"]
        for group in ("lower", "upper"):
            self.assertEqual([x["concept_id"] for x in changed[group]["members"]],
                             [x["concept_id"] for x in result[group]["members"]])
        with self.assertRaisesRegex(ValueError, "Cutoff tie"):
            paulus_extreme_groups({**req, "tie_policy": "REJECT_CUTOFF_TIES"})

    def test_exact_twenty_default_and_multiple_categories(self):
        req = packet(list(range(20)), k=10)
        del req["group_size"]
        req["rows"] += [{**row, "category": "b", "creator_id": "b"+row["creator_id"],
                         "concept_id": "b"+row["concept_id"], "score": -row["score"]}
                        for row in req["rows"][:]]
        categories = paulus_extreme_groups(req)["categories"]
        self.assertEqual(set(categories), {"a", "b"})
        for category in categories.values():
            self.assertEqual(category["lower"]["n"], 10)
            self.assertEqual(category["upper"]["n"], 10)
        self.assertEqual(categories["b"]["lower"]["mean_score"], -14.5)

    def test_rejects_invalid_cases(self):
        for req in (packet([1,2,3]), {**packet([1,2,3,4]), "score_fit_frozen": False},
                    {**packet([1,2,3,4]), "score_basis": ""},
                    {**packet([1,2,3,4]), "group_size": True},
                    {**packet([1,2,3,4]), "tie_policy": "unknown"},
                    packet([1,2,3,math.nan]), packet([1,2,3,True]), packet([1,2,3,10**400])):
            with self.subTest(req=req), self.assertRaises(ValueError):
                paulus_extreme_groups(req)
        for key in ("creator_id", "concept_id"):
            req = packet([1,2,3,4])
            req["rows"][1][key] = req["rows"][0][key]
            with self.assertRaisesRegex(ValueError, "globally unique"):
                paulus_extreme_groups(req)

    def test_large_finite_means(self):
        req = packet([-1e308, -1e308, 1e308, 1e308])
        result = paulus_extreme_groups(req)["categories"]["a"]
        self.assertEqual(result["mean_score"], 0)
        self.assertEqual(result["upper"]["mean_score"], 1e308)
        self.assertEqual(result["lower"]["mean_score"], -1e308)


if __name__ == "__main__":
    unittest.main()
