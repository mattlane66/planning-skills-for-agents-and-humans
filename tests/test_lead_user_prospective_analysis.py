"""Synthetic only: check prospective analysis on locked two-review fixtures."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals" / "lead-user-comparison"))
from compare import PROSPECTIVE_ARMS, fingerprint
from prospective_analysis import analyze, percentile


def fixture():
    contract = {"schema": "lur-prospective-comparison-v1", "execution_basis": "SYNTHETIC_FIXTURE",
                "protocol_sha256": "a"*64, "allocation_sha256": "b"*64,
                "arms": [{"arm_id": arm, "method": method, "runtime": "human" if arm=="A" else "runtime",
                          "model": "none" if arm=="A" else "model", "revision": {"A":"handbook","B":"prompt","C":"c"*40,"D":"d"*40}[arm],
                          "configuration_sha256": "e"*64} for arm,method in PROSPECTIVE_ARMS.items()]}
    budgets = {"max_source_opens": 20, "max_words": 20000, "max_nominations": 5, "max_refutations": 3,
               "max_operator_seconds": 3600, "max_model_tokens": 1000, "max_external_calls": 20, "max_cash_usd": 0}
    manifest = {"schema": "lur-prospective-analysis-v1", "stage": "CONFIRMATORY", "execution_basis": "SYNTHETIC_FIXTURE",
                "protocol_sha256": "a"*64, "allocation_sha256": "b"*64, "custody_receipt_sha256": "f"*64,
                "analysis": {"min_effect": .5, "false_margin": .1, "bootstrap_draws": 2000, "seed": 17,
                             "min_independent_clusters": 2}, "tasks": []}
    receipts = []
    for n in range(2):
        cid = f"T{n}"
        case_sha = str(n)*64
        manifest["tasks"].append({"case_id": cid, "case_sha256": case_sha, "stratum": "one", "cluster": cid})
        claims = [{"claim_id": f"Q{i}", "group": group, "kind": "nominations", "claim": "Fixture", "record_ids": ["S1"],
                   "lu1": "Fixture", "lu2": "Fixture"} for i,group in enumerate("WXYZ")]
        lock = {"case_id": cid, "case_sha256": case_sha, "design": "PROSPECTIVE",
                "public_case": {"budgets": budgets}, "claims": claims, "trial_contract": contract,
                "arms": {arm: {"group": group, "charged_opens": 1, "unique_sources": 1, "charged_words": 10,
                    "effort": {"operator_seconds": 10,"model_tokens": 0,"external_calls": 0,"cash_usd": 0,
                               "elapsed_seconds": 10,"run_status": "COMPLETED","receipt_sha256": "a"*64,"budget_violations": []}}
                    for arm,group in zip("ABCD","WXYZ")}}
        packet = {"case": lock["public_case"], "claims": claims, "lock_sha256": fingerprint(lock)}
        reviews = [{"reviewer_id": f"H{i}", "reviewer_kind": "HUMAN", "review_role": "PRIMARY",
                    "independence_receipt_sha256": "e"*64, "lock_sha256": fingerprint(lock),
                    "judgments": [{"claim_id": claim["claim_id"], "verdict": "ACCEPTED" if claim["group"]=="Z" else "REJECTED",
                                   "reason": "Synthetic fixture"} for claim in claims]} for i in range(2)]
        receipts.append({"lock": lock, "packet": packet, "reviews": reviews})
    return manifest, receipts


class ProspectiveAnalysisTest(unittest.TestCase):
    def test_constant_paired_effect_and_fixture_boundary(self):
        manifest, receipts = fixture()
        result = analyze(manifest, receipts)
        self.assertEqual(result["status"], "SYNTHETIC_FIXTURE_ONLY")
        self.assertEqual(result["paired_estimates"]["D_minus_B"], 1)
        self.assertEqual(result["effect_ci_95"], [1,1])
        self.assertEqual(result["worst_false_upper_95"], -1)
        self.assertTrue(result["numerical_gate_met"])
        self.assertTrue(result["degenerate_guardrail_bootstrap"])
        self.assertTrue(result["inference_requires_external_review"])
        self.assertEqual(result["scientific_acceptance"], "NOT_ESTABLISHED")
        self.assertEqual(percentile([0,2],.25), .5)

    def test_missing_and_feasibility_are_not_efficacy(self):
        manifest, receipts = fixture()
        self.assertEqual(analyze(manifest, receipts[:1])["status"], "AWAITING_COMPLETE_ADJUDICATION")
        manifest["stage"] = "FEASIBILITY"
        result = analyze(manifest, receipts)
        self.assertEqual(result["status"], "FEASIBILITY_ONLY")
        self.assertNotIn("paired_estimates", result)
        self.assertEqual(result["paired_sd_for_sizing"], 0)

    def test_wrong_roster_and_unreviewed_rejected(self):
        manifest, receipts = fixture()
        receipts[0]["reviews"].pop()
        self.assertEqual(analyze(manifest, receipts)["pending_cases"], ["T0"])
        manifest["tasks"][0]["case_sha256"] = "f"*64
        with self.assertRaises(ValueError):
            analyze(manifest, receipts)


if __name__ == "__main__":
    unittest.main()
