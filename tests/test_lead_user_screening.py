from pathlib import Path
import importlib.util
import sys
import unittest

EVAL_ROOT = Path(__file__).resolve().parents[1] / "evals" / "lead-user-comparison"
sys.path.insert(0, str(EVAL_ROOT))
spec = importlib.util.spec_from_file_location("lur_screening_eval", EVAL_ROOT / "screening.py")
screening = importlib.util.module_from_spec(spec)
spec.loader.exec_module(screening)


class ScreeningBenchmarkTests(unittest.TestCase):
    def test_matched_precision_recall_rare_misses_and_unknown_cost(self):
        def make(decisions):
            return [{"record_id": key, "decision": decision, "latency_ms": index}
                    for index, (key, decision) in enumerate(zip("ABCD", decisions, strict=True), start=1)]

        data = {
            "adjudication_basis": "SYNTHETIC_FIXTURE",
            "cases": [{"record_id": key, "eligible": eligible, "cohort": "public-forum", "rare": key == "B"}
                      for key, eligible in zip("ABCD", ["YES", "YES", "NO", "UNKNOWN"], strict=True)],
            "systems": {
                "JEV": make(["ESCALATE", "ABSTAIN", "ESCALATE", "ESCALATE"]),
                "CONVENTIONAL_LLM": make(["ESCALATE", "ESCALATE", "DISCARD", "DISCARD"]),
            },
        }
        result = screening.assess(data)["systems"]
        jev = result["JEV"]
        self.assertEqual((jev["precision"], jev["recall"], jev["rare_recall"]), (.5, .5, 0))
        self.assertEqual(jev["rare_cases_missed"], ["B"])
        self.assertEqual(jev["escalated_unknown"], 1)
        self.assertEqual(jev["latency_p95_ms"], 4)
        self.assertIsNone(jev["total_cost_usd"])
        self.assertEqual(result["CONVENTIONAL_LLM"]["recall"], 1)
        data["systems"]["JEV"].pop()
        with self.assertRaises(ValueError):
            screening.assess(data)
