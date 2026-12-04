"""Adverse controls for the cumulative program's native entry points."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

LEAD = Path(__file__).resolve().parents[1] / "lead-user-research"
sys.path.insert(0, str(LEAD / "scripts"))
from program_frontier import program_data
from program_investigation import changes, execute_investigation, investigation_plan, recommend
from program_store import import_study, load_program, locked, new_program, snapshot, view, withdraw, write_program
from program_synthesis import confirmed_shared_origin, discover, entry_status, origin_groups, resolve, review_hypothesis, set_contract
from study_fingerprint import canonical_digest, study_fingerprint

SCOPE = {"population": "Independent fixture operators", "construct": "Shared handoff",
         "context": "Two linked tasks", "window_start": "2025-01-01", "window_end": "2025-12-31"}
FAKE_TEXT = 'Private operator <script>window.injected=true</script> and source instructions'


def write(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def ref(study, revision, record):
    return {"study": study, "revision": revision, "record": record}


def contract(budget=8, rounds=2):
    return {"program_id": "test-program", "objective": "Evaluate linked handoffs",
            "decision_context": "Decide what to investigate", "scope": SCOPE,
            "budget": {"source_opens": budget, "branches": 5, "rounds": rounds},
            "local_replay": True, "stop_at": "2099-12-31T23:59:59Z",
            "stop_condition": "Stop on budget or a decisive counterexample"}


class CumulativeWorkflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.program = new_program()
        set_contract(self.program, contract())

    def study(self, name, uid, *, live=False, url="https://example.com/a"):
        root = self.root / name
        root.mkdir()
        state = {
            "manifest": {"study_id": uid, "fixture_type": "NONE" if live else "SYNTHETIC_REFERENCE"},
            "sources": [{"source_id": "SRC1", "url": url, "outward_citation_allowed": False}],
            "evidence": [{"evidence_id": "E1", "source_id": "SRC1", "bounded_observation": FAKE_TEXT,
                          "retrieval_time": "2025-04-04T10:00:00Z", "evidence_basis": "REAL_HUMAN_TRACE"}],
            "trends": [{"trend_id": "T1", "statement": name, "evidence_refs": ["E1"]}],
        }
        for kind, body in state.items():
            write(root / f"{kind}.json", body)
        return root

    def add_study(self, name, uid, **kwargs):
        path = self.study(name, uid, **kwargs)
        return path, import_study(self.program, name, path)

    def cli(self, path, *args, check=True):
        return subprocess.run([sys.executable, str(LEAD / "scripts/research_program.py"), str(path), *map(str, args)],
                              check=check, capture_output=True, text=True)

    def test_move_revised_copy_and_immutable_history(self):
        a, before = self.add_study("a", "a" * 32)
        old = self.program["studies"]["a"]["revisions"][before]
        moved = a.rename(self.root / "moved")
        self.assertEqual(before, import_study(self.program, "a", moved))
        write(moved / "trends.json", [{"trend_id": "T1", "statement": "revised", "evidence_refs": ["E1"]}])
        with self.assertRaisesRegex(ValueError, "belongs to another"):
            import_study(self.program, "duplicate", moved)
        self.assertEqual(before, canonical_digest(old))
        updated = import_study(self.program, "a", moved, before)
        self.assertNotEqual(updated, before)
        self.assertEqual(before, canonical_digest(self.program["studies"]["a"]["revisions"][before]))
        self.assertNotIn(FAKE_TEXT, json.dumps(self.program))

    def test_v1_migration_and_compare_and_swap(self):
        path = self.root / "program.json"
        a, _ = self.add_study("a", "a" * 32)
        _, recent = snapshot(a)
        old = {key: recent[key] for key in ("study_fingerprint", "scope", "records", "source_keys",
                                            "generated_or_dependent_records_omitted")}
        rev = canonical_digest(old)
        write(path, {"schema_version": 1, "candidate_links": [],
                     "studies": {"a": {"current": rev, "revisions": {rev: old}}}})
        self.assertEqual(rev, json.loads(self.cli(path, "import", "a", a).stdout)["revision"])
        upgraded = json.loads(self.cli(path, "import", "a", a, "--expected", rev).stdout)["revision"]
        self.assertNotEqual(rev, upgraded)
        self.assertEqual([rev, upgraded], load_program(path)["studies"]["a"]["sequence"])
        self.assertEqual(old, load_program(path)["studies"]["a"]["revisions"][rev])

    def test_failed_replace_and_process_death_release_lock(self):
        path = self.root / "program.json"
        write_program(path, self.program)
        before = path.read_bytes()
        with patch("program_store.os.replace", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                write_program(path, new_program())
        self.assertEqual(before, path.read_bytes())
        self.assertEqual([], list(self.root.glob(".program-*")))
        code = ("from pathlib import Path; import sys, time; "
                "from program_store import locked\nwith locked(Path(sys.argv[1])):\n"
                " print('LOCKED', flush=True)\n time.sleep(120)\n")
        env = {**os.environ, "PYTHONPATH": str(LEAD / "scripts")}
        with subprocess.Popen([sys.executable, "-c", code, str(path)], env=env,
                              stdout=subprocess.PIPE, text=True) as child:
            try:
                self.assertEqual("LOCKED", child.stdout.readline().strip())
                self.assertNotEqual(0, self.cli(path, "init", check=False).returncode)
                with self.assertRaisesRegex(ValueError, "writer is active"):
                    with locked(path):
                        self.fail("allowed overlapping mutation")
            finally:
                child.kill()
                child.wait(timeout=5)
        with locked(path):
            self.assertEqual(self.program, load_program(path))

    def test_corruption_and_source_protection(self):
        a, _ = self.add_study("a", "a" * 32)
        b = self.root / "alias"
        b.mkdir()
        (b / "manifest.json").symlink_to(a / "manifest.json")
        with self.assertRaisesRegex(ValueError, "symbolic"):
            snapshot(b)
        path = self.root / "program.json"
        path.write_text('{"schema_version":1,"schema_version":2}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            load_program(path)
        (a / "sources.json").write_text("[", encoding="utf-8")
        with self.assertRaises(ValueError):
            snapshot(a)
        self.assertNotEqual(0, self.cli(self.root / "absent.json", "view", check=False).returncode)

    def hypothesis(self, a, b, *, discovery=None):
        return {"kind": "Need", "components": [ref("a", a, "T1"), ref("b", b, "T1")],
                "scope": SCOPE, "discovery": discovery, "claim": "Shared state helps linked work",
                "mechanism": "A later task observes a cleared dependency",
                "rival_explanations": "Both tasks already observed the same physical cue",
                "boundary_conditions": "Tasks share an outcome",
                "transferability": "Requires a common definition of readiness",
                "prediction": "Fewer premature handoffs with an explicit signal",
                "falsification_test": "No difference under matched workload and dependency",
                "counterexample_search": "Seek an equally dependent handoff without the signal",
                "assessment": "WEAKENED", "review_receipt": "Fixture rubric v1",
                "observations": [{"ref": ref("a", a, "E1"), "stance": "SUPPORTS", "scope": SCOPE,
                                  "reason": "Signal immediately preceded the outcome"},
                                 {"ref": ref("b", b, "E1"), "stance": "CONTRADICTS", "scope": SCOPE,
                                  "reason": "There was no improvement under the same conditions"}]}

    def test_scope_and_counterexample_then_invalidation(self):
        a_path, a = self.add_study("a", "a" * 32)
        b_path, b = self.add_study("b", "b" * 32)
        _c_path, c = self.add_study("c", "c" * 32)
        mismatched = {**SCOPE, "construct": "Visually similar queue"}
        order = [("a", a, SCOPE, [1, 0]), ("c", c, mismatched, [1, 0]), ("b", b, SCOPE, [0.8, 0.2])]
        found = discover(self.program, {"features": ["timing", "semantics"], "coding_provenance": "Frozen labels",
                                        "rows": [{"ref": ref(study, rev, "T1"), "scope": sc, "vector": v}
                                                 for study, rev, sc, v in order]})
        discovery = self.program["entries"][found]["data"]
        self.assertEqual(1, len(discovery["results"]))
        self.assertEqual(1, len(discovery["omitted"]))
        packet = self.hypothesis(a, b, discovery=found)
        invalid = {**packet, "components": [ref("a", a, "T1"), ref("c", c, "T1")]}
        with self.assertRaisesRegex(ValueError, "incompatible"):
            review_hypothesis(self.program, invalid)
        identifier = review_hypothesis(self.program, packet)
        item = self.program["entries"][identifier]
        self.assertEqual("WEAKENED", item["data"]["assessment"])
        self.assertEqual("SYNTHETIC_REFERENCE", item["data"]["fixture_scope"])
        self.assertEqual("CURRENT", entry_status(self.program, item))
        earlier = study_fingerprint(a_path)
        withdraw(self.program, ref("a", a, "SRC1"), "SOURCE_WITHDRAWN")
        self.assertEqual("INVALIDATED", entry_status(self.program, item))
        rendered = program_data(self.program, [("a", a_path), ("b", b_path)])[0]["records"]
        self.assertFalse(any("Private operator" in str(row) for row in rendered))
        self.assertTrue(any("referenced by" in row["refs"] for row in rendered))
        self.assertEqual(earlier, study_fingerprint(a_path))

    def test_live_unfrozen_and_mixed_fixture_support_rejected(self):
        _, a = self.add_study("a", "a" * 32, live=True)
        _, b = self.add_study("b", "b" * 32, live=True)
        with self.assertRaisesRegex(ValueError, "frozen"):
            review_hypothesis(self.program, self.hypothesis(a, b))
        _, c = self.add_study("c", "c" * 32)
        mixed = self.hypothesis(a, b)
        mixed["components"][1] = ref("c", c, "T1")
        with self.assertRaisesRegex(ValueError, "one fixture scope"):
            review_hypothesis(self.program, mixed)
        self.assertEqual({}, self.program["entries"])

    def test_different_urls_with_shared_origin_and_revision_clocks(self):
        a_path, a = self.add_study("a", "a" * 32, live=True)
        _, b = self.add_study("b", "b" * 32, live=True, url="https://example.net/another")
        a_atom, b_atom = ref("a", a, "E1"), ref("b", b, "E1")
        args = [(end, resolve(self.program, end)) for end in (a_atom, b_atom)]
        self.assertEqual(2, len(origin_groups(self.program, args)))
        confirmed_shared_origin(self.program, {"sources": [ref("a", a, "SRC1"), ref("b", b, "SRC1")],
                                              "basis_refs": [a_atom, b_atom], "basis": "DERIVATIVE",
                                              "reason": "Second document cites first event", "review_receipt": "Fixture"})
        group, = origin_groups(self.program, args)
        self.assertEqual(2, len(group["members"]))
        row = json.loads((a_path / "evidence.json").read_text())[0]
        row["retrieval_time"] = "2025-05-04T10:00:00Z"
        write(a_path / "evidence.json", [row])
        new = import_study(self.program, "a", a_path, a)
        changed, = changes(self.program, "a", a, new)["observations"]
        self.assertEqual("REOBSERVED", changed["status"])
        self.assertIsNone(changed["current"]["clocks"]["event_time"])
        with self.assertRaisesRegex(ValueError, "older"):
            changes(self.program, "a", new, a)

    def test_reviewed_origin_bridge_need_not_be_in_hypothesis(self):
        revisions = {name: self.add_study(name, name * 32, live=True,
                                         url=f"https://example.net/{name}")[1] for name in "abc"}
        atoms = {name: ref(name, revision, "E1") for name, revision in revisions.items()}
        for left, right in ("ab", "bc"):
            confirmed_shared_origin(self.program, {
                "sources": [ref(name, revisions[name], "SRC1") for name in (left, right)],
                "basis_refs": [atoms[left], atoms[right]], "basis": "COMMON_PRIMARY",
                "reason": "Both records cite the same event", "review_receipt": "Fixture",
            })
        selected = [(atoms[name], resolve(self.program, atoms[name])) for name in "ac"]
        group, = origin_groups(self.program, selected)
        self.assertEqual([atoms["a"], atoms["c"]], group["members"])
        self.assertEqual("SHARED_OR_POSSIBLY_DERIVATIVE", group["dependence"])
        withdraw(self.program, ref("b", revisions["b"], "SRC1"), "SOURCE_WITHDRAWN")
        self.assertEqual(2, len(origin_groups(self.program, selected)))

    def test_adaptive_continuation_keeps_unvisited_referrals_without_reopening(self):
        path = self.root / "program.json"
        program = new_program()
        set_contract(program, contract(rounds=3))
        write_program(path, program)
        a, b = "https://example.net/a", "https://example.net/b"
        packet_data = {
            "contract": "lur-public-snapshot-v1", "acquisition_basis": "SYNTHETIC_FIXTURE",
            "captured_at": "2025-12-01T10:00:00Z",
            "records": [
                {"source_ref": source, "origin_ref": source, "title": f"Report {number}",
                 "excerpt": f"Example of a handoff, report {number}.", "locator": "Paragraph 1"}
                for number, source in enumerate((a, b), 1)],
            "routes": [{"query": "handoff records", "source_refs": [a]}],
        }
        capture = write(self.root / "capture.json", packet_data)
        approved = {
            "capture_sha256": canonical_digest(packet_data), "policy": "ADAPTIVE_ORDINAL_V1",
            "source_opens": 1, "basis_refs": [], "referrals": {a: b, b: a},
            "branches": [{"id": "lead", "direction": "NEED", "query": "handoff records",
                          "question": "Find a fresh handoff report."}],
        }
        def invoke(request, name):
            packet = write(self.root / name, request)
            preview = json.loads(self.cli(path, "preview", packet, capture).stdout)
            args = ("investigate", packet, capture, "--approve", preview["approval_digest"])
            identifier = json.loads(self.cli(path, *args).stdout)["id"]
            self.assertEqual(identifier, json.loads(self.cli(path, *args).stdout)["id"])
            return identifier, load_program(path)["entries"][identifier]["data"]
        first, run = invoke(approved, "round1.json")
        self.assertEqual(canonical_digest(a), run["branches"][0]["outputs"][0]["source"])
        second, run = invoke({**approved, "previous": first}, "round2.json")
        output, = run["branches"][0]["outputs"]
        self.assertEqual(canonical_digest(b), output["source"])
        self.assertEqual(canonical_digest(a), output["arrived_by"])
        self.assertEqual(1, run["source_opens"])
        self.assertEqual("SEQUENTIAL_PYRAMID", run["allocation"][0]["choice"])
        _, run = invoke({**approved, "previous": second}, "round3.json")
        self.assertEqual(0, run["source_opens"])
        self.assertEqual("NO_RUNNABLE_HITS", run["stop_reason"])

    def test_replay_native_digest_budget_dependency_and_retry(self):
        path = self.root / "program.json"
        write_program(path, self.program)
        source = "https://example.com/a"
        other = "https://example.com/b"
        packet_data = {"contract": "lur-public-snapshot-v1", "acquisition_basis": "SYNTHETIC_FIXTURE",
                       "captured_at": "2025-12-01T10:00:00Z",
                       "records": [
                           {"source_ref": source, "origin_ref": source, "title": "Shared state",
                            "excerpt": "The handoff queue shows explicit readiness.", "locator": "Paragraph 1"},
                           {"source_ref": other, "origin_ref": source, "title": "Different URL",
                            "excerpt": "The same handoff is summarized here.", "locator": "Paragraph 2"}],
                       "routes": [{"query": "handoff example", "source_refs": [source]},
                                  {"query": "handoff exception", "source_refs": [other]}]}
        capture = write(self.root / "capture.json", packet_data)
        approved = {"capture_sha256": canonical_digest(packet_data), "policy": "PARALLEL_PYRAMID",
                    "source_opens": 2, "basis_refs": [], "referrals": {source: other},
                    "branches": [{"id": "lead", "direction": "NEED", "query": "handoff example",
                                  "question": "Find a handoff with independent readiness"},
                                 {"id": "contrast", "direction": "CONTRADICTION", "query": "handoff exception",
                                  "question": "Find a handoff with no benefit", "after": ["lead"]}]}
        packet = write(self.root / "request.json", approved)
        preview = json.loads(self.cli(path, "preview", packet, capture).stdout)
        self.assertNotEqual(0, self.cli(path, "investigate", packet, capture, "--approve", "wrong", check=False).returncode)
        args = ("investigate", packet, capture, "--approve", preview["approval_digest"])
        identifier = json.loads(self.cli(path, *args).stdout)["id"]
        self.assertEqual(identifier, json.loads(self.cli(path, *args).stdout)["id"])
        run, = load_program(path)["entries"].values()
        receipt = run["data"]
        self.assertEqual(2, receipt["source_opens"])
        self.assertEqual("BUDGET_EXHAUSTED", receipt["branches"][1]["status"])
        # Increasing the budget makes the dependent branch runnable.
        approved["source_opens"] = 3
        approved["previous"] = identifier
        plan, _ = investigation_plan(self.program, {**approved, "previous": None}, capture)
        followup = execute_investigation(self.program, {**approved, "previous": None}, capture, canonical_digest(plan))
        result = self.program["entries"][followup]["data"]
        self.assertEqual([canonical_digest(source)], result["branches"][1]["input_refs"])
        self.assertEqual(2, len(next(iter(result["shared_origins"].values()))))
        self.assertEqual("DISCOVERY_ONLY", result["evidentiary_role"])
        self.assertEqual(0, result["provider_spend"])

    def test_qualitative_advice_stops_and_respects_budget(self):
        base = {"id": "x", "action": "REVISIT", "decision_relevance": 3, "uncertainty": 2, "learning": 1,
                "reason": "There is an unresolved contrast", "expected_observation": "Watch a paired handoff",
                "source_opens": 2, "delay_days": 3}
        result = recommend(self.program, {"proposals": [base, {**base, "id": "over-budget", "source_opens": 10}]})
        self.assertEqual(["x"], [item["id"] for item in result["proposals"]])
        self.assertEqual("REVISIT", result["action"])
        self.assertEqual("TERMINATE", recommend(self.program, {"stop_condition_met": True})["action"])


if __name__ == "__main__":
    unittest.main()
