"""Exhaustive voting controls with independent resolution of unknown ties."""

from collections import Counter
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"))
from quantitative_methods import run


class NeedEnsembleTests(unittest.TestCase):
    def test_all_binary_inputs(self):
        def choices(group, tie):
            counts = Counter(group)
            labels = {label for label, amount in counts.items() if amount == max(counts.values())}
            return labels if len(labels) == 1 or tie is None else {tie}

        def expected(groups, tie):
            possible = set().union(*(choices(resolution, tie) for resolution in
                                     product(*(choices(group, tie) for group in groups))))
            return next(iter(possible)) if len(possible) == 1 else None

        for values in product((0, 1), repeat=6):
            a, b, c, d, e, f = values
            predictions = [[a, b, c], [d, e, f]]
            for threshold in (1, 2, 3, 4):
                for policy, tie in (("ABSTAIN", None), ("NEGATIVE", 0), ("POSITIVE", 1)):
                    with self.subTest(values=values, threshold=threshold, tie=policy):
                        out = run({"operation": "huang_need_vote", "predictions": predictions,
                                   "flat_min_positives": threshold, "hierarchical_tie_policy": policy})
                        value = out["result"]
                        self.assertEqual(value["flat"]["label"], int(Counter(values)[1] >= threshold))
                        self.assertEqual(value["hierarchy"]["within_rows"]["label"],
                                         expected(predictions, tie))
                        self.assertEqual(value["hierarchy"]["within_columns"]["label"],
                                         expected([(a, d), (b, e), (c, f)], tie))
                        self.assertFalse(out["grade_promotion"])

    def test_defaults_and_invalid_labels(self):
        request = {"operation": "huang_need_vote", "predictions": [[1, 1, 0], [1, 0, 0]]}
        result = run(request)["result"]
        self.assertEqual(result["flat"]["label"], 1)
        self.assertEqual(result["hierarchy"]["within_columns"]["group_votes"], [1, None, 0])
        self.assertIsNone(result["hierarchy"]["within_columns"]["label"])
        for invalid in ([[0, 1, True], [0, 0, 0]], [[0, 1, None], [0, 0, 0]], [[0], [0]]):
            with self.assertRaisesRegex(ValueError, "binary classifier labels"):
                run({**request, "predictions": invalid})
