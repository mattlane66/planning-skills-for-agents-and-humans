import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "lead-user-research" / "scripts"
REFERENCE = ROOT / "lead-user-research" / "examples" / "reference-study"


def run(script, *args):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                          capture_output=True, text=True)


class SynthesisTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "study"

    def start(self, *args):
        return run("run_research.py", "--workspace", self.root, "start",
                   "--situation", "  Bicycle repair\nconditions  ", "--decision", "Decide whether to investigate.",
                   "--mode", "scout", *args)

    def export(self, *args):
        result = run("run_research.py", "--workspace", self.root, "export", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return self.read("outputs/research-synthesis.json")

    def read(self, name):
        return json.loads((self.root / name).read_text(encoding="utf-8"))

    def write(self, name, value):
        (self.root / name).write_text(json.dumps(value), encoding="utf-8")

    def test_partial_original_visibility_and_verbatim_capture(self):
        request = self.root.parent / "request.txt"
        request.write_bytes(b"First line\r\n  Second line\r\n")
        result = self.start("--request-file", request, "--hypothesis", "First idea",
                            "--hypothesis", "Second idea", "--search-constraint", "Public sources only")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read("original-input.json")["request_text"], request.read_bytes().decode())
        packet = self.export()
        self.assertEqual(packet["brief"]["original"], {"status": "WITHHELD"})
        packet = self.export("--include-original-input")
        self.assertEqual(packet["brief"]["original"]["fields"]["domain"], "  Bicycle repair\nconditions  ")
        self.assertEqual(packet["brief"]["original"]["starting_hypotheses"], ["First idea", "Second idea"])
        self.assertEqual(packet["brief"]["field_status"]["target_market"], "PROVISIONAL")
        self.assertEqual(packet["study"]["study_status"], "IN_PROGRESS")
        self.assertEqual(packet["evidence_coverage"], {"registered": 0, "shown": 0, "withheld": 0})
        self.assertEqual(packet["design"], {"criteria": [], "frames": [], "concepts": []})

    def test_existing_study_reproducibility_and_stale_outputs(self):
        shutil.copytree(REFERENCE, self.root)
        packet = self.export()
        self.assertEqual(packet["brief"]["original"]["status"], "LEGACY_MISSING")
        self.assertEqual(packet["study"]["scope"], "SYNTHETIC_REFERENCE")
        self.assertTrue(packet["design"]["criteria"])
        evidence = {row["id"] for row in packet["evidence"]}
        for finding in packet["findings"]:
            self.assertEqual(evidence, {value for items in finding["dispositions"].values() for value in items})
        html = self.root / "outputs/research-synthesis.html"
        rendered = html.read_bytes()
        self.assertEqual(self.export(), packet)
        self.assertEqual(html.read_bytes(), rendered)
        self.assertEqual(run("validate_study.py", self.root).returncode, 0)
        decision = self.read("decision_outcome.json")
        decision["recommendation"] += " Later revision."
        self.write("decision_outcome.json", decision)
        self.assertNotEqual(run("validate_study.py", self.root).returncode, 0)
        self.assertNotEqual(run("render_research_synthesis.py", self.root).returncode, 0)
        self.assertNotEqual(self.export()["study_revision"], packet["study_revision"])
        html.write_text("<p>Altered output</p>", encoding="utf-8")
        self.assertNotEqual(run("render_research_synthesis.py", self.root).returncode, 0)

    def test_revision_and_original_tampering(self):
        self.assertEqual(self.start("--hypothesis", "Original test").returncode, 0)
        hypotheses = self.read("hypotheses.json")
        hypotheses[0]["claim"] = "Revised test"
        self.write("hypotheses.json", hypotheses)
        self.write("change_log.json", [{
            "change_id": "CH1", "changed_at": "2026-12-04T12:00:00+00:00", "phase": "A",
            "change": "Narrowed the test.", "reason": "Limit the inquiry.",
            "brief_revision": {"target": "H1", "before": "Original test", "after": "Revised test",
                               "authority": "WORKING", "evidence_refs": [], "implication": "Narrower scope."},
        }])
        decision = self.read("decision.json")
        decision["starting_hypotheses"] = ["Revised test"]
        self.write("decision.json", decision)
        packet = self.export("--include-original-input")
        self.assertEqual(packet["hypotheses"][0]["origin"], "CAPTURED")
        self.assertEqual(packet["changes"][0]["revision"]["authority"], "WORKING")
        original = self.read("original-input.json")
        original["starting_hypotheses"] = ["Revised test"]
        self.write("original-input.json", original)
        result = run("validate_study.py", self.root, "--state-only")
        self.assertIn("Original research input failed provenance validation", result.stderr)

    def test_input_is_inert_outward_content(self):
        request = self.root.parent / "request.txt"
        request.write_text('<img src=x onerror=alert(1)>', encoding="utf-8")
        self.assertEqual(self.start("--request-file", request).returncode, 0)
        self.export("--include-original-input")
        html = (self.root / "outputs/research-synthesis.html").read_text(encoding="utf-8")
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", html)
        self.assertNotIn("<img src=x onerror=alert(1)>", html)
        self.assertIn("Content-Security-Policy", html)


if __name__ == "__main__":
    unittest.main()
