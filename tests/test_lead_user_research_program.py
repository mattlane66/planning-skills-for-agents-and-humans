import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

LEAD = Path(__file__).resolve().parents[1] / "lead-user-research"
sys.path.insert(0, str(LEAD / "scripts"))
from research_program import add_link, import_study, new_program, snapshot, view
from study_fingerprint import study_fingerprint


class ResearchProgramTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def study(self, name, url="https://example.com/report", fixture="NONE"):
        root = self.root / name
        root.mkdir()
        data = {
            "manifest": {"fixture_type": fixture, "study_status": "IN_PROGRESS"},
            "decision": {"domain": name, "decision": "PRIVATE_TEXT"},
            "sources": [{"source_id": "SRC1", "url": url, "outward_citation_allowed": True}],
            "evidence": [{"evidence_id": "E1", "source_id": "SRC1",
                          "evidence_basis": "REAL_HUMAN_ARTIFACT",
                          "bounded_observation": "PRIVATE_TEXT"}],
            "trends": [{"trend_id": "T1", "statement": name, "evidence_refs": ["E1"]}],
        }
        for key, rows in data.items():
            (root / (key + ".json")).write_text(json.dumps(rows), encoding="utf-8")
        return root

    def test_import_idempotent_and_copy_rejected(self):
        root = self.study("one")
        copy = self.root / "copy"
        shutil.copytree(root, copy)
        program = new_program()
        before = study_fingerprint(root)
        rev = import_study(program, "one", root)
        self.assertEqual(rev, import_study(program, "one", copy))
        self.assertEqual(1, len(program["studies"]["one"]["revisions"]))
        with self.assertRaises(ValueError):
            import_study(program, "other", copy)
        self.assertEqual(before, study_fingerprint(root))
        self.assertNotIn("PRIVATE_TEXT", json.dumps(program))
        self.assertNotIn("https://example.com", json.dumps(program))

    def test_shared_url_not_strength_and_fixture_excluded(self):
        program = new_program()
        for name, fixture in [("one", "NONE"), ("two", "NONE"), ("three", "SYNTHETIC_REFERENCE")]:
            import_study(program, name, self.study(name, fixture=fixture))
        result = view(program)
        group, = result["shared_source_candidates"]
        self.assertEqual({"one", "two"}, {row["study"] for row in group["members"]})
        self.assertEqual("MATCHING_URL_NOT_INDEPENDENT_CORROBORATION", group["status"])
        self.assertEqual({}, result["studies"]["three"]["source_keys"])

    def test_links_revision_pinned_and_stale(self):
        program = new_program()
        a, b = self.study("a"), self.study("b")
        r1 = import_study(program, "a", a)
        r2 = import_study(program, "b", b)
        source, target = ("a", r1, "T1"), ("b", r2, "T1")
        link = add_link(program, "CONTRADICTS", source, target)
        self.assertEqual(link, add_link(program, "CONTRADICTS", source, target))
        self.assertEqual(1, len(program["candidate_links"]))
        self.assertEqual("CURRENT", view(program)["candidate_links"][0]["revision_status"])
        self.assertEqual("UNREVIEWED_CANDIDATE", view(program)["candidate_links"][0]["epistemic_status"])
        (a / "trends.json").write_text(json.dumps([{"trend_id": "T1", "statement": "revised"}]))
        with self.assertRaises(ValueError):
            import_study(program, "a", a)
        r3 = import_study(program, "a", a, r1)
        self.assertNotEqual(r1, r3)
        self.assertEqual("STALE", view(program)["candidate_links"][0]["revision_status"])
        self.assertIn(r1, program["studies"]["a"]["revisions"])
        with self.assertRaises(ValueError):
            add_link(program, "RELATED_TO", source, target)

    def test_generated_records_do_not_enter_live_graph(self):
        a = self.study("a")
        (a / "evidence.json").write_text(json.dumps([
            {"evidence_id": "E1", "source_id": "SRC1", "evidence_basis": "SYNTHETIC_OR_SIMULATED"}
        ]))
        _, body = snapshot(a)
        self.assertNotIn("E1", body["records"])
        self.assertNotIn("T1", body["records"])

    def test_synthetic_live_link_rejected(self):
        program = new_program()
        a = import_study(program, "a", self.study("a"))
        b = import_study(program, "b", self.study("b", fixture="SYNTHETIC_REFERENCE"))
        with self.assertRaises(ValueError):
            add_link(program, "GENERALIZES", ("a", a, "T1"), ("b", b, "T1"))

    def test_cli_and_synthetic_reference(self):
        path = self.root / "program.json"
        script = LEAD / "scripts" / "research_program.py"
        def run(*args, check=True):
            return subprocess.run([sys.executable, str(script), str(path), *map(str, args)],
                                  check=check, capture_output=True, text=True)
        run("init")
        run("import", "reference", LEAD / "examples" / "reference-study")
        result = json.loads(run("view").stdout)
        self.assertEqual("SYNTHETIC_REFERENCE", result["studies"]["reference"]["scope"])
        self.assertNotIn("Alpha", json.dumps(result))
        self.assertNotEqual(0, run("init", check=False).returncode)
        lock = path.with_name(path.name + ".lock")
        lock.touch()
        self.assertNotEqual(0, run("import", "reference", LEAD / "examples" / "reference-study",
                                   check=False).returncode)
        lock.unlink()
        corrupt = json.loads(path.read_text())
        study = corrupt["studies"]["reference"]
        study["revisions"][study["current"]]["scope"] = "LIVE_STUDY"
        path.write_text(json.dumps(corrupt))
        self.assertNotEqual(0, run("view", check=False).returncode)


if __name__ == "__main__":
    unittest.main()
