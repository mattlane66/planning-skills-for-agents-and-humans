from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"


class ResearchMethodControllerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.study = Path(folder.name) / "study"

    def run_script(self, script, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), *map(str, args)],
            capture_output=True, text=True, check=True,
        ).stdout

    def init(self, *args):
        self.run_script("init_study.py", "--workspace", self.study, "--decision", "Choose the next investigation", *args)

    def route(self):
        return json.loads(self.run_script("next_research_move.py", self.study, "--json"))

    def write(self, name, value):
        (self.study / name).write_text(json.dumps(value), encoding="utf-8")

    def init_at_discovery(self):
        self.init("--understand", "How do long-running users recover?", "--domain", "Notebooks",
                  "--target-market", "Collaborative operators", "--innovation-altitude", "workflow")

    def test_two_question_start_preserves_unknown_scope_and_blocks_discovery(self):
        self.init("--understand", "How do users recover?")
        decision = json.loads((self.study / "decision.json").read_text(encoding="utf-8"))
        self.assertEqual(decision["brief_field_status"]["domain"], "UNKNOWN")
        self.assertEqual(decision["brief_field_status"]["what_to_understand"], "USER_SUPPLIED")
        result = self.route()
        self.assertEqual(result["next_phase"], "A")
        self.assertIsNone(result["research_method"])

    def test_focus_prefers_direct_search_when_inputs_allow_it(self):
        self.init_at_discovery()
        self.write("research_focus.json", {
            "uncertainty": "FIND_AHEAD_ON_ATTRIBUTE",
            "decision_if_resolved": "Choose which adaptation to investigate",
            "tools": ["retrieval", "simulation"],
            "inputs": ["functional_problem", "empirical_follow_up"],
            "remaining": {"source_opens": 1, "model_calls": 1},
        })
        result = self.route()["research_method"]
        self.assertEqual(result["method"], "ANALOG")
        self.assertIn("PYRAMID", result["deferred"])

    def test_scarcity_routes_to_plausibility_with_a_real_follow_up(self):
        self.init_at_discovery()
        focus = {
            "uncertainty": "MISSED_WORKAROUND",
            "decision_if_resolved": "Select one short evidence probe",
            "tools": ["simulation"],
            "inputs": ["empirical_follow_up"],
            "remaining": {"model_calls": 1},
        }
        self.write("research_focus.json", focus)
        self.assertEqual(self.route()["research_method"]["method"], "PLAUSIBILITY_SPACE")
        focus["remaining"]["model_calls"] = 0
        self.write("research_focus.json", focus)
        self.assertEqual(self.route()["research_method"]["status"], "DEFERRED")
        self.assertEqual(json.loads((self.study / "evidence.json").read_text()), [])

    def test_focus_failure_and_wrong_phase_preserve_phase_gate(self):
        self.init_at_discovery()
        self.write("research_focus.json", {"uncertainty": "something else"})
        result = self.route()
        self.assertEqual((result["next_phase"], result["research_method"]["status"]), ("B", "INVALID_FOCUS"))
        self.write("research_focus.json", {"uncertainty": "POPULATION_OUTCOME",
                                            "decision_if_resolved": "Which cohort should we contact?"})
        result = self.route()
        self.assertEqual((result["next_phase"], result["research_method"]["status"]), ("B", "DEFERRED"))
        self.assertIn("current phase", result["research_method"]["deferred"]["POPULATION_PREDICTION"])
