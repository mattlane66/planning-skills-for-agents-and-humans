import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research/scripts"))
from companion_methods import approved, envelope, execute, inspect, write
from study_fingerprint import canonical_digest, study_fingerprint


class CompanionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        write(self.root / "manifest.json", {"phase": "B", "study_id": "a" * 32,
                                             "fixture_type": "SYNTHETIC_REFERENCE"})
        self.request = {"operation": "branch_diffusion", "nodes": ["a", "b"],
                        "edges": [["a", "b"]], "steps": 1, "seed": 1,
                        "initial_adopters": ["a"], "branches": [{"id": "test",
                        "transmission": 1, "independent_adoption": 0, "abandonment": 0}]}

    def allow(self, req, run_id, basis="SYNTHETIC_SCENARIO"):
        packet = envelope(self.root, run_id, req, [], basis)
        path = self.root / "companion-reviews.json"
        current = json.loads(path.read_text()) if path.exists() else {}
        current[canonical_digest(packet)] = {"scope": "LOCAL_ONLY", "approval_ref": "fixture-only"}
        path.write_text(json.dumps(current))
        return packet

    def test_exact_approval_and_unavailable(self):
        packet = self.allow(self.request, "CR1")
        self.assertTrue(approved(self.root, packet))
        with self.assertRaises(ValueError):
            execute(self.root, "CR1", dict(self.request, seed=2), [], "SYNTHETIC_SCENARIO",
                    self.root / "missing")
        before = study_fingerprint(self.root)
        receipt = execute(self.root, "CR1", self.request, [], "SYNTHETIC_SCENARIO",
                          self.root / "missing")
        self.assertEqual(receipt["status"], "UNAVAILABLE")
        self.assertEqual(inspect(self.root)[0]["status"], "UNAVAILABLE")
        self.assertNotEqual(before, study_fingerprint(self.root))

    def test_actual_companion_contract_and_stale(self):
        self.allow(self.request, "CR2")
        def fake_run(cmd, **kwargs):
            write(Path(cmd[-1]), {"operation": "branch_diffusion", "grade_promotion": False,
                                  "result": {"synthetic": True}})
        with patch("companion_methods.checkout_ok", return_value=True), patch(
                "companion_methods.subprocess.run", side_effect=fake_run):
            self.assertEqual(execute(self.root, "CR2", self.request, [], "SYNTHETIC_SCENARIO",
                                     self.root)["status"], "EXECUTED")
        self.assertEqual(inspect(self.root)[0]["status"], "CURRENT")
        output = self.root / "companion-runs/CR2/result.json"
        original = output.read_text()
        output.write_text("{}")
        self.assertEqual(inspect(self.root)[0]["status"], "QUARANTINED")
        output.write_text(original)
        write(self.root / "decision.json", {"changed": True})
        self.assertEqual(inspect(self.root)[0]["status"], "STALE")

    def test_phase_and_source_limits(self):
        with self.assertRaises(ValueError):
            envelope(self.root, "CR3", {"operation": "ppi_interval"}, [], "HUMAN_DERIVED")
        with self.assertRaises(ValueError):
            envelope(self.root, "CR3", self.request, ["E999"], "SYNTHETIC_SCENARIO")


@unittest.skipUnless(os.environ.get("LUR_BEHAVIORAL_CHECKOUT") and os.environ.get("LUR_SIDA_CHECKOUT"),
                     "Pinned companion clones required for actual cross-repository replay")
class ActualCompanionTests(CompanionTests):
    def test_cross_repo_execution(self):
        self.allow(self.request, "CR10")
        result = execute(self.root, "CR10", self.request, [], "SYNTHETIC_SCENARIO",
                         Path(os.environ["LUR_BEHAVIORAL_CHECKOUT"]))
        self.assertEqual(result["status"], "EXECUTED")
        data = json.loads((self.root / "companion-runs/CR10/result.json").read_text())
        self.assertEqual(data["result"]["branches"]["test"][0]["active"], ["a", "b"])
        req = {"operation": "interview_route", "input": {
            "research_question": "What happened in the switch?",
            "decision": "Choose the next observation",
            "goals": [{"type": "CURRENT_DECISION", "question": "What triggered it?"}],
            "evidence": {"transcript_coverage": "NONE"}}}
        self.allow(req, "CR11", "MODEL_DERIVED")
        result = execute(self.root, "CR11", req, [], "MODEL_DERIVED",
                         Path(os.environ["LUR_SIDA_CHECKOUT"]))
        self.assertEqual(result["status"], "EXECUTED")
        data = json.loads((self.root / "companion-runs/CR11/result.json").read_text())
        self.assertEqual(data["result"]["routes"][0]["readiness"], "NEED_SOURCE")
        self.assertEqual([x["status"] for x in inspect(self.root)], ["CURRENT", "CURRENT"])
