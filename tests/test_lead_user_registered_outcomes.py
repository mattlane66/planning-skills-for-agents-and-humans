"""Independent enumeration and end-to-end registered analysis controls."""

from itertools import product
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

EVAL = Path(__file__).resolve().parents[1] / "evals" / "lead-user-cumulative"
sys.path.insert(0, str(EVAL))
from trial import allocate, analyze, binary_pair_p_value, main, make_masked_packets
from trial_outcomes import COSTS, COUNTS, holm


class RegisteredOutcomesTests(unittest.TestCase):
    def test_exact_conditional_pair_matches_exhaustive_assignment(self):
        for size in range(9):
            for wins in range(size + 1):
                observed = abs(2 * wins - size)
                values = [abs(sum(draw)) for draw in product((-1, 1), repeat=size)]
                oracle = sum(value >= observed for value in values) / len(values)
                self.assertEqual(oracle, binary_pair_p_value([1] * wins + [-1] * (size - wins) + [0]))
        self.assertEqual(2 ** -99, binary_pair_p_value([1] * 100))
        self.assertEqual({"x": .03, "y": .08, "z": .08}, holm({"x": .01, "y": .04, "z": .06}))

    def test_mask_reconciles_slots_and_hides_allocation_metadata(self):
        spec = json.loads((EVAL / "registration.expert.example.json").read_text())
        secret = b"synthetic assay only; thirty two bytes"
        roster, _ = allocate(spec, secret)
        selected = roster["private_assignment"][0]
        submission = {"block": selected["block"], "slot": selected["slot"], "decision": "Pause",
                      "claims": [{"claim": "No decisive observation", "source_locators": []}]}
        rows, receipt = make_masked_packets(spec, secret, roster, [submission])
        self.assertEqual({"blind_id", "decision", "claims"}, set(rows[0]))
        self.assertEqual(len(roster["private_assignment"]) - 1, len(receipt["missing_blind_ids"]))
        with self.assertRaisesRegex(ValueError, "unapproved field"):
            make_masked_packets(spec, secret, roster, [{**submission, "arm": selected["arm"]}])

    def test_native_cli_registration_integrity_and_missing_measurements(self):
        spec = json.loads((EVAL / "registration.expert.example.json").read_text())
        spec["acceptance"] = {"confidence": .95, "secondary_alpha": .05, "minimum_agreement": .8,
                              "maximum_unsupported_rate": .1, "minimum_provenance_rate": .9,
                              "maximum_incremental_cents": 0, "labor_cents_per_hour": 6000, "currency": "USD"}
        secret = b"synthetic assay only; thirty two bytes"
        roster, _ = allocate(spec, secret)
        records, judgments, costs = [], [], []
        for slot in roster["private_assignment"]:
            verdict = "PASS" if slot["arm"] == "D" else "FAIL"
            key = slot["blind_id"]
            judgments.append({"blind_id": key, "decision_usefulness": verdict, "decisive_locator": "fixture/1"})
            counts = {**dict.fromkeys(COUNTS, 0), "conclusions": 1, "references": 1, "resolved": 1}
            records.append({"blind_id": key, "initial": [{"reviewer_slot": label, "verdict": verdict}
                            for label in ("one", "two")], "consensus": None, "decisive_locator": "fixture/1",
                            "counts": counts, "integrity_incident": False})
            amount = 5 if slot["arm"] == "D" else 1
            costs.append({"blind_id": key, "costs": {**dict.fromkeys(COSTS, 0), "operator_minutes": amount}})
        packet = {"costs": costs, "reviews": records}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name, value in (("registration", spec), ("assignment", roster), ("judgments", judgments), ("outcomes", packet)):
                (root / name).write_text(json.dumps(value), encoding="utf-8")
            args = ["trial.py", "analyze", str(root / "registration"), str(root / "assignment"),
                    str(root / "judgments"), str(root / "result"), "--verify-secret",
                    str(root / "custodian-seed"), "--outcomes", str(root / "outcomes")]
            with patch.object(sys, "argv", args), patch.object(Path, "read_bytes", autospec=True, return_value=secret) as load_seed:
                main()
            load_seed.assert_called_once_with(root / "custodian-seed")
            self.assertFalse((root / "custodian-seed").exists())
            result = json.loads((root / "result").read_text())
        self.assertEqual(.25, result["primary_randomization_test"]["two_sided_p"])
        self.assertEqual(400, result["registered_outcomes"]["incremental_cents_per_block_D-A"])
        self.assertEqual(1, result["registered_outcomes"]["agreement"]["kappa"])
        self.assertFalse(result["registered_outcomes"]["passes_registered_checks"])
        repeated = [dict(entry) for entry in roster["private_assignment"]]
        repeated[0]["arm"], repeated[1]["arm"] = repeated[1]["arm"], repeated[0]["arm"]
        with self.assertRaisesRegex(ValueError, "sequestered allocation seed"):
            analyze(spec, {**roster, "private_assignment": repeated}, judgments, secret=secret, outcomes=packet)
        missing = analyze(spec, roster, judgments, secret=secret, outcomes={**packet, "costs": costs[:-1]})
        self.assertIsNone(missing["registered_outcomes"]["incremental_cents_per_block_D-A"])


if __name__ == "__main__":
    unittest.main()
