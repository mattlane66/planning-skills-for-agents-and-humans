"""Public CLI acceptance scenarios for the synthetic AOI development slice."""

import copy
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CONTROLLER = ROOT / "scripts" / "aoi_controller.py"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "aoi-controller.json"


class ControllerTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.workspace = Path(workspace.name)
        self.fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        self.fixture_path = self.workspace / "fixture.json"
        self.state_path = self.workspace / "state.sqlite"

    def command(self, operation, *args):
        self.fixture_path.write_text(json.dumps(self.fixture), encoding="utf-8")
        return [sys.executable, str(CONTROLLER), operation, str(self.fixture_path), *args]

    def invoke(self, operation, *args, error=None):
        completed = subprocess.run(self.command(operation, *args), cwd=ROOT, text=True,
                                   capture_output=True, timeout=15)
        if error is not None:
            self.assertEqual(completed.returncode, 2, completed.stderr)
            self.assertIn(error, completed.stderr)
            return
        self.assertEqual(completed.returncode, 0, completed.stderr)
        return json.loads(completed.stdout)

    def simulate(self):
        report = self.invoke("compare")
        self.assertEqual(report["evidence_class"], "SYNTHETIC_DEVELOPMENT")
        return report["outcomes"]

    def run_state(self, *args, **kwargs):
        return self.invoke("run", "--state", str(self.state_path), *args, **kwargs)

    def test_selects_parallel_then_replans_at_shared_interface_change(self):
        outcomes = self.simulate()
        adaptive = outcomes["adaptive"]
        self.assertEqual(adaptive["status"], "COMPLETE")
        self.assertCountEqual(adaptive["verified_tasks"], self.fixture["tasks"])
        self.assertEqual([r["topology"] for r in adaptive["receipts"]], ["parallel", "single", "single"])
        first, changed, _ = adaptive["receipts"]
        self.assertEqual(first["interaction_recommendations"][0]["mode"], "x_as_a_service")
        self.assertGreater(first["incremental_modeled_value"], 0)
        self.assertEqual(first["review_wait_hours"], 2)
        self.assertEqual(first["intent_refs"]["TG1"], ["requirement:R1"])
        self.assertEqual(changed["interface_revisions"], {"I1": "2"})
        self.assertEqual(changed["interaction_recommendations"][0]["mode"], "collaboration")
        self.assertLess(adaptive["elapsed_hours"], outcomes["single"]["elapsed_hours"])
        self.assertEqual(adaptive["work_hours"], outcomes["single"]["work_hours"])

    def test_temporary_collaboration_returns_to_service_after_stabilization(self):
        graph = self.fixture["graph"]
        for key, template in (("TG5", "TG1"), ("TG6", "TG2")):
            graph["nodes"][key] = {"depends_on": ["TG3", "TG4"]}
            graph["edges"].extend({"from": parent, "to": key} for parent in ("TG3", "TG4"))
            self.fixture["tasks"][key] = copy.deepcopy(self.fixture["tasks"][template])
        self.fixture["budget"].update(elapsed_hours=80, cash=80)
        self.fixture["interface_changes"].append({
            "interface": "I1", "revision": "3", "stability": "stable",
            "after_verified": ["TG1", "TG2", "TG3", "TG4"],
        })
        result = self.simulate()["adaptive"]
        self.assertEqual(result["status"], "COMPLETE")
        self.assertEqual([r["topology"] for r in result["receipts"]],
                         ["parallel", "single", "single", "parallel"])
        final = result["receipts"][-1]
        self.assertCountEqual(final["tasks"], ["TG5", "TG6"])
        self.assertEqual(final["interface_revisions"], {"I1": "3"})
        self.assertEqual(final["interaction_recommendations"][0]["mode"], "x_as_a_service")
        self.assertEqual(self.run_state(), result)

    def test_rejects_ambiguous_interface_revision_history(self):
        changes = self.fixture["interface_changes"]
        changes.append({"interface": "I1", "revision": "3", "stability": "stable",
                        "after_verified": ["TG1", "TG3"]})
        self.invoke("compare", error="strictly include previous milestones")
        changes[-1]["after_verified"] = ["TG1", "TG2", "TG3"]
        changes[-1]["revision"] = "1"
        self.invoke("compare", error="fresh revision")
        changes[-1]["revision"] = "3"
        changes[-1]["stability"] = "unknown"
        self.invoke("compare", error="valid stability")

    def test_adaptive_declines_expensive_parallelism_and_respects_wip(self):
        self.fixture["coordination"]["cash"] = 100
        self.fixture["budget"]["cash"] = 200
        outcomes = self.simulate()
        adaptive = outcomes["adaptive"]
        self.assertEqual(adaptive["receipts"][0]["topology"], "single")
        self.assertLess(adaptive["receipts"][0]["alternative_parallel_values"][0], 0)
        self.assertEqual(outcomes["fixed_parallel"]["receipts"][0]["topology"], "parallel")
        self.assertLess(adaptive["cash"], outcomes["fixed_parallel"]["cash"])
        self.fixture["coordination"]["cash"] = 0
        self.fixture["budget"]["wip"] = 1
        self.assertTrue(all(len(item["tasks"]) == 1 for item in self.simulate()["adaptive"]["receipts"]))

    def test_adaptive_checks_non_greedy_compatible_batches(self):
        graph = self.fixture["graph"]
        for node in graph["nodes"].values():
            node["depends_on"] = []
        graph["edges"] = []
        self.fixture["interface_changes"] = []
        self.fixture["interfaces"]["I2"] = {
            "owner": "Shared platform", "stability": "stable", "revision": "1",
        }
        for index, (key, task) in enumerate(self.fixture["tasks"].items()):
            task.update(owner=key, work_hours=5, review_hours=2, cash=1,
                        delay_rate=6 - index, reads=[], writes=[])
        self.fixture["tasks"]["TG2"]["writes"] = ["I2"]
        for key in ("TG3", "TG4"):
            self.fixture["tasks"][key]["reads"] = ["I2"]
        self.fixture["budget"].update(workers=3, wip=3, cash=40, elapsed_hours=40)
        outcomes = self.simulate()
        fixed, adaptive = outcomes["fixed_parallel"], outcomes["adaptive"]
        self.assertEqual(fixed["receipts"][0]["tasks"], ["TG1", "TG2"])
        self.assertEqual(adaptive["receipts"][0]["tasks"], ["TG1", "TG3", "TG4"])
        self.assertEqual(fixed["receipts"][0]["incremental_modeled_value"], 40)
        self.assertEqual(adaptive["receipts"][0]["incremental_modeled_value"], 59)
        self.assertEqual(adaptive["status"], "COMPLETE")
        self.assertCountEqual(adaptive["verified_tasks"], self.fixture["tasks"])
        self.assertTrue(all(len(item["tasks"]) <= 3 for item in adaptive["receipts"]))
        self.assertEqual(self.run_state(), adaptive)

    def test_adaptive_prices_displacing_a_ready_task(self):
        graph = self.fixture["graph"]
        graph["nodes"] = {key: {"depends_on": []} for key in ("TG1", "TG2", "TG3")}
        graph["edges"] = []
        self.fixture["interface_changes"] = []
        self.fixture["tasks"].pop("TG4")
        self.fixture["coordination"] = {"hours": 0, "cash": 0}
        for key, owner, work, rate in (("TG1", "A", 1, 20), ("TG2", "B", 10, 1), ("TG3", "A", 1, 10)):
            self.fixture["tasks"][key].update(owner=owner, work_hours=work, review_hours=1, delay_rate=rate)
        outcomes = self.simulate()
        adaptive = outcomes["adaptive"]
        self.assertEqual(adaptive["receipts"][0]["tasks"], ["TG1"])
        self.assertEqual(adaptive["receipts"][0]["alternative_parallel_values"], [-86])
        self.assertEqual(adaptive["delay_cost"], 93)
        self.assertEqual(outcomes["single"]["delay_cost"], 95)
        self.assertEqual(outcomes["fixed_parallel"]["delay_cost"], 181)

    def test_adaptive_preserves_funded_completion(self):
        self.fixture["budget"]["cash"] = 11
        outcomes = self.simulate()
        self.assertEqual(outcomes["adaptive"]["status"], "COMPLETE")
        self.assertEqual(outcomes["adaptive"]["cash"], 11)
        self.assertEqual(outcomes["fixed_parallel"]["status"], "APPETITE_EXHAUSTED")

    def test_unknown_dependency_inventory_and_write_conflict_keep_work_serial(self):
        self.fixture["dependency_inventory_complete"] = False
        for outcome in self.simulate().values():
            self.assertTrue(all(receipt["topology"] == "single" for receipt in outcome["receipts"]))
        self.fixture["dependency_inventory_complete"] = True
        self.fixture["tasks"]["TG1"]["writes"] = ["I1"]
        receipt = self.simulate()["adaptive"]["receipts"][0]
        self.assertEqual(receipt["topology"], "single")
        self.assertEqual(receipt["interaction_recommendations"][0]["mode"], "collaboration")

    def test_single_verifier_schedule_prices_unlocking_a_dependency(self):
        graph = self.fixture["graph"]
        graph["nodes"] = {"TG1": {"depends_on": []}, "TG2": {"depends_on": ["TG1"]},
                          "TG3": {"depends_on": []}}
        graph["edges"] = [{"from": "TG1", "to": "TG2"}]
        self.fixture["tasks"].pop("TG4")
        for key, work, rate in (("TG1", 1, 1), ("TG2", 1, 20), ("TG3", 3, 5)):
            self.fixture["tasks"][key].update(work_hours=work, review_hours=1, delay_rate=rate)
        outcome = self.simulate()["single"]
        self.assertEqual(outcome["verified_tasks"], ["TG1", "TG2", "TG3"])
        self.assertEqual(outcome["delay_cost"], 122)

    def test_resume_and_reject_material_changes(self):
        reserved = self.run_state("--max-transitions", "1")
        self.assertEqual(reserved["status"], "RESERVED")
        self.assertEqual(reserved["receipts"], [])
        original = copy.deepcopy(self.fixture)
        db_before = self.state_path.read_bytes()
        self.fixture["tasks"]["TG1"]["cash"] += 1
        self.run_state(error="different fixture, policy or controller revision")
        self.assertEqual(self.state_path.read_bytes(), db_before)
        self.fixture = original
        final = self.run_state()
        self.assertEqual(final, self.simulate()["adaptive"])
        self.assertEqual(final["receipts"][0]["tasks"], reserved["reservation"]["tasks"])
        self.assertEqual(final, self.run_state())

    def test_concurrent_resumes_commit_each_outcome_once(self):
        self.run_state("--max-transitions", "1")
        command = self.command("run", "--state", str(self.state_path))
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as left:
            with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as right:
                for process in left, right:
                    out, err = process.communicate(timeout=15)
                    self.assertEqual(process.returncode, 0, err)
                    self.assertEqual(json.loads(out)["status"], "COMPLETE")
        state = self.run_state()
        self.assertEqual(state["verified_tasks"], list(dict.fromkeys(state["verified_tasks"])))
        self.assertEqual(len(state["receipts"]), 3)

    def test_failed_checks_block_consumers_and_preserve_unaffected_work(self):
        self.fixture["tasks"]["TG1"]["check"] = "fail"
        for state in self.simulate().values():
            self.assertEqual(state["status"], "BLOCKED")
            self.assertEqual(state["verified_tasks"], ["TG2"])
            self.assertEqual(state["failed_tasks"], ["TG1"])
            self.assertEqual(state["blocked_tasks"], ["TG3", "TG4"])
            self.assertEqual(state["cash"], 7 + state["coordination_cash"])

    def test_appetite_ends_run_without_reserving_more_work(self):
        self.fixture["budget"]["cash"] = 4
        state = self.run_state()
        self.assertEqual(state["status"], "APPETITE_EXHAUSTED")
        self.assertEqual(state["verified_tasks"], ["TG1"])
        self.assertEqual(state["cash"], 4)
        self.assertIsNone(state["reservation"])

    def test_reuses_canonical_graph_validation_and_protects_active_scope(self):
        graph = self.fixture["graph"]
        graph["nodes"]["TG1"]["depends_on"] = ["TG1"]
        graph["edges"].append({"from": "TG1", "to": "TG1"})
        self.run_state(error="execution graph dependency cycle")
        self.assertFalse(self.state_path.exists())
        graph["nodes"]["TG1"]["depends_on"] = []
        graph["edges"].pop()
        graph["execution_policy"]["max_active_groups"] = 2
        self.run_state(error="one explicitly activated group")
        self.assertFalse(self.state_path.exists())
        graph["execution_policy"]["max_active_groups"] = 1
        graph["nodes"]["TG1"]["state"] = "cut"
        self.run_state(error="only planned graph nodes")
        self.assertFalse(self.state_path.exists())

    def test_existing_database_is_left_alone(self):
        with sqlite3.connect(self.state_path) as connection:
            connection.execute("CREATE TABLE unrelated (value TEXT)")
            connection.execute("INSERT INTO unrelated VALUES ('preserve me')")
        self.run_state(error="dedicated AOI simulation database")
        with sqlite3.connect(self.state_path) as connection:
            self.assertEqual(connection.execute("SELECT value FROM unrelated").fetchone(), ("preserve me",))

    def test_real_research_fixture_retains_advisory_handoff(self):
        root = ROOT / "lead-user-research"
        workspace = root / "examples" / "buildmap-coordination" / "study"
        completed = subprocess.run([sys.executable, str(root / "scripts" / "validate_study.py"), str(workspace)],
                                   cwd=ROOT, capture_output=True, text=True, timeout=15)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.fixture["research"] = {
            "source_revision": "768fc04de7e9635cf4b6166df0f0dd27c67332f0",
            "manifest": json.loads((workspace / "manifest.json").read_text(encoding="utf-8")),
            "decision": json.loads((workspace / "decision_outcome.json").read_text(encoding="utf-8")),
        }
        state = self.run_state()
        advice = state["research_advice"]
        self.assertEqual(advice["recommendation_status"], "INVESTIGATE")
        self.assertEqual(advice["interpretive_status"], "PROVISIONAL")
        self.assertEqual(advice["execution_level"], "DESK_RESEARCH")
        self.assertEqual(advice["permission"], "ADVISORY_ONLY")
        self.assertTrue(advice["contradictions"])
        self.assertCountEqual(state["verified_tasks"], self.fixture["tasks"])
        self.fixture["research"]["decision"]["status"] = "ACT"
        self.invoke("compare", error="SCOUT evidence cannot propose this research outcome")

    def test_consumes_publisher_output_and_rejects_unaccepted_intent(self):
        planning = self.workspace / "planning"
        shutil.copytree(ROOT / "examples" / "simple-grocery-list", planning)
        (planning / "product-intent.json").write_text(json.dumps({
            "schema_version": 1, "product": "Synthetic grocery fixture", "records": [],
        }), encoding="utf-8")
        package = self.workspace / "planning-package.json"
        publish = [
            sys.executable, str(ROOT / "scripts" / "publish-shaped-work.py"),
            "--planning-dir", str(planning), "--output", str(self.workspace / "board.html"),
        ]
        published = subprocess.run([*publish, "--json-output", str(package)], cwd=ROOT,
                                   capture_output=True, text=True, timeout=15)
        self.assertEqual(published.returncode, 0, published.stdout + published.stderr)
        payload = json.loads(package.read_text(encoding="utf-8"))
        self.fixture["planning_package"] = payload
        self.assertEqual(self.simulate()["adaptive"]["status"], "COMPLETE")
        self.fixture["graph"]["project"]["id"] = "Synthetic <reviewer>"
        run_path = self.workspace / "run.json"
        run = self.run_state()
        run_path.write_text(json.dumps(run), encoding="utf-8")
        ontology = self.workspace / "ontology.html"
        publish_run = [*publish, "--ontology-output", str(ontology), "--aoi-run", str(run_path)]
        exported = subprocess.run(publish_run, cwd=ROOT, capture_output=True, text=True, timeout=15)
        self.assertEqual(exported.returncode, 0, exported.stderr)
        html = ontology.read_text(encoding="utf-8")
        self.assertIn('aria-labelledby="aoi-title"', html)
        self.assertIn('Synthetic &lt;reviewer&gt;', html)
        self.assertNotIn('Synthetic <reviewer>', html)
        self.assertIn('<summary>Dependencies</summary>', html)
        self.assertIn('requirement:R1', html)
        self.assertIn('Operational verification is pending', html)
        run_path.write_text(json.dumps({**run, "planning_package_digest": "wrong"}), encoding="utf-8")
        rejected = subprocess.run(publish_run, cwd=ROOT, capture_output=True, text=True, timeout=15)
        self.assertEqual(rejected.returncode, 2, rejected.stderr)
        self.assertIn('different PlanningPackage revision', rejected.stderr)
        self.assertEqual(ontology.read_text(encoding="utf-8"), html)
        for record in payload["product_intent"]["planning_records"]:
            if record["uid"] == "requirement:R1":
                record["status"] = "working"
        self.invoke("compare", error="must reference accepted fixture intent")

    def test_information_value_remains_advisory_after_acquisition_and_delay_cost(self):
        study = {
            "source": "declared synthetic payoffs", "prior": [7, 3],
            "likelihood": [[4, 1], [1, 4]], "payoffs": [[0, 0], [-40, 100]],
            "cash": 8, "delay_cost": 4,
        }
        self.fixture["information_study"] = study
        cheap = self.simulate()["adaptive"]
        self.assertEqual(cheap["information_advice"]["gross_value_dollars"], "82/5")
        self.assertEqual(cheap["information_advice"]["net_value_dollars"], "22/5")
        self.assertEqual(cheap["information_advice"]["recommendation"], "INVESTIGATE")
        self.assertEqual(cheap["information_advice"]["permission"], "ADVISORY_ONLY")
        study["delay_cost"] = 9
        expensive = self.simulate()["adaptive"]
        self.assertEqual(expensive["information_advice"]["recommendation"], "RETAIN_CURRENT_EVIDENCE")
        self.assertEqual(cheap["receipts"], expensive["receipts"])
        study["prior"] = [0, 0]
        self.invoke("compare", error="probability weights")

    @unittest.skipUnless(os.environ.get("AOI_UNDERWRITING_CHECKOUT"), "Actual pinned underwriting checkout required")
    def test_consumes_the_pinned_underwriting_route_without_promotion(self):
        checkout = Path(os.environ["AOI_UNDERWRITING_CHECKOUT"])
        workspace = self.workspace / "underwriting"
        created = subprocess.run([
            sys.executable, "-B", str(checkout / "market-opportunity-underwriting" / "scripts" / "init_study.py"),
            "--workspace", str(workspace), "--idea", "Synthetic work triage", "--customer", "Small teams",
            "--problem", "Costly manual review", "--geography", "United States",
            "--decision", "Should we test workflow support?", "--context", "napkin-stage", "--scrutiny-profile", "general",
        ], cwd=ROOT, capture_output=True, text=True, timeout=15)
        self.assertEqual(created.returncode, 0, created.stderr)
        flags = ("--underwriting-study", str(workspace), "--underwriting-checkout", str(checkout))
        originals = {path: path.read_bytes() for path in workspace.glob("*.json")}
        run = self.run_state(*flags)
        advice = run["strategic_evidence"]["underwriting"]
        self.assertEqual(advice["next_phase"], "CRUXES")
        self.assertEqual(advice["advisory_disposition"], "INVESTIGATE")
        self.assertEqual(advice["permission"], "ADVISORY_ONLY")
        self.assertIsNone(advice["underwriting_recommendation"])
        self.assertEqual(run["receipts"], self.simulate()["adaptive"]["receipts"])
        self.assertEqual({path: path.read_bytes() for path in originals}, originals)
        file = workspace / "research-state.json"
        state = json.loads(file.read_text(encoding="utf-8"))
        state["verdict"].update(status="FINAL", recommendation="PURSUE")
        file.write_text(json.dumps(state), encoding="utf-8")
        self.run_state(*flags, error="underwriting validation failed")
