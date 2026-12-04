import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research/scripts"))
from companion_methods import BS, PINS, PREVIOUS_PINS, approved, envelope, execute, inspect, write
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

    def test_approved_previous_pin_remains_inspectable_as_stale(self):
        previous = next(iter(PREVIOUS_PINS[BS]))
        with patch.dict(PINS, {BS: previous}):
            self.allow(self.request, "CR7")
            execute(self.root, "CR7", self.request, [], "SYNTHETIC_SCENARIO",
                    self.root / "missing")
        [record] = inspect(self.root)
        self.assertEqual((record["status"], record["commit"]), ("STALE", previous))

    def test_phase_and_source_limits(self):
        with self.assertRaises(ValueError):
            envelope(self.root, "CR3", {"operation": "ppi_interval"}, [], "HUMAN_DERIVED")
        with self.assertRaises(ValueError):
            envelope(self.root, "CR3", self.request, ["E999"], "SYNTHETIC_SCENARIO")


@unittest.skipUnless(os.environ.get("LUR_BEHAVIORAL_CHECKOUT") and os.environ.get("LUR_SIDA_CHECKOUT"),
                     "Pinned companion clones required for actual cross-repository replay")
class ActualCompanionTests(CompanionTests):
    def decision_fixture(self, focus):
        scripts = Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"
        study = self.root / "decision-fixture"
        shutil.copytree(scripts.parent / "examples" / "reference-study", study)
        manifest_path = study / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest.update(phase="G", study_id="a" * 32)
        manifest_path.write_text(json.dumps(manifest))
        (study / "decision_outcome.json").write_text("{}")
        write(study / "research_focus.json", {"decision_if_resolved": "Check the synthetic control", **focus})
        return scripts / "run_research.py", study

    def run_decision_companion(self, controller, study, run_id, request, checkout):
        path = study / f"{run_id}.json"
        write(path, request)
        cli = [sys.executable, "-B", str(controller), "--workspace", str(study), "companion",
               "--request", str(path), "--run-id", run_id, "--basis", "SYNTHETIC_SCENARIO"]
        preview = subprocess.run(cli, capture_output=True, text=True, check=True)
        plan = json.loads(preview.stdout)
        self.assertEqual(plan["status"], "PREVIEW")
        invocation = [*cli, "--checkout", str(checkout.resolve())]
        denied = subprocess.run(invocation, capture_output=True, text=True)
        self.assertNotEqual(denied.returncode, 0)
        write(study / "companion-reviews.json", {plan["packet_digest"]: {
            "scope": "LOCAL_ONLY", "approval_ref": "fixture-only"}})
        actual = subprocess.run(invocation, capture_output=True, text=True, check=True)
        receipt = json.loads(actual.stdout)
        self.assertEqual(receipt["status"], "EXECUTED")
        self.assertEqual(receipt["packet_digest"], plan["packet_digest"])
        self.assertEqual(receipt["execution_usage"]["model_tokens"], 0)
        return json.loads((study / "companion-runs" / run_id / "result.json").read_text())

    def test_matched_companion_effectiveness_routes(self):
        controller, study = self.decision_fixture({
            "uncertainty": "HOLDOUT_OR_CALIBRATION", "tools": ["fidelity"],
            "inputs": ["independent_holdout"], "remaining": {},
        })
        design = {**dict.fromkeys(("holdout_predictions_attested", "common_units_attested",
                                   "group_definitions_frozen"), True),
                  **dict.fromkeys(("dataset_revision", "split_id", "provenance", "attribute"), "fixture"),
                  "baseline_model_revision": "baseline", "candidate_model_revision": "candidate"}
        request = {"operation": "socsci210_subgroup_parity", "design": design,
                   "groups": ["A", "B"], "min_group_cell_n": 2, "rows": [
                       {"unit_id": f"{g}{y}", "study_id": "s", "condition_id": "c", "outcome_id": "o",
                        "group": g, "human_outcome": y,
                        "baseline_prediction": y + 2 * (g == "B"), "candidate_prediction": y + 4}
                       for g in ("A", "B") for y in (0, 2)]}
        box = self.run_decision_companion(controller, study, "CR41", request,
                                          Path(os.environ["LUR_BEHAVIORAL_CHECKOUT"]))
        self.assertFalse(box["grade_promotion"])
        self.assertEqual(1.5, box["result"]["paired_accuracy"]["normalized_mae"]["absolute_change"])

        # Keep the second gated run in a separate workspace.
        original = self.root
        self.root = original / "interview"
        self.root.mkdir()
        try:
            controller, study = self.decision_fixture({
                "uncertainty": "GENERATED_ORDINAL_RESPONSE", "tools": ["ordinal_measurement"],
                "inputs": ["eligible_ordinal_run"], "remaining": {"model_calls": 1},
            })
        finally:
            self.root = original
        def split(concepts):
            return [{"unit_id": f"{c}/{i}", "concept_id": str(c), "rating": rating,
                     "features": {"fixed": 0, "added": x}} for c in concepts
                    for i, (x, rating) in enumerate(((-1, 1), (1, 5)))]
        design = dict.fromkeys(("held_out_concepts_attested", "real_outcomes_attested",
                                "frozen_features_attested", "independent_units_attested"), True)
        request = {"operation": "cross_concept_prediction", "input": {
            "design": design, "alpha": 1, "features": ["fixed", "added"], "baseline_features": ["fixed"],
            "train": split((0, 1)), "test": split((2, 3)),
        }}
        box = self.run_decision_companion(controller, study, "CR42", request, Path(os.environ["LUR_SIDA_CHECKOUT"]))
        self.assertFalse(box["grade_promotion"])
        self.assertAlmostEqual(1.6, box["result"]["matched_ablation"]["macro_mae_gain"])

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
        repo = Path(__file__).resolve().parents[1]
        command = [sys.executable, str(repo / "scripts/aoi_controller.py"), "compare",
                   str(repo / "tests/fixtures/aoi-controller.json"), "--companion-study", str(self.root)]
        report = json.loads(subprocess.check_output(command, text=True))
        advice = report["outcomes"]["adaptive"]["strategic_evidence"]["companion_runs"]
        self.assertEqual([item["input_basis"] for item in advice], ["SYNTHETIC_SCENARIO", "MODEL_DERIVED"])
        self.assertEqual(advice[1]["route_readiness"], ["NEED_SOURCE"])
        self.assertEqual([item["permission"] for item in advice], ["ADVISORY_ONLY", "ADVISORY_ONLY"])
        output = self.root / "companion-runs/CR11/result.json"
        output.write_text('{}', encoding="utf-8")
        changed = json.loads(subprocess.check_output(command, text=True))
        self.assertNotEqual(changed["fixture_digest"], report["fixture_digest"])
        quarantined = changed["outcomes"]["adaptive"]["strategic_evidence"]["companion_runs"][1]
        self.assertEqual(quarantined["status"], "QUARANTINED")
        self.assertNotIn("route_readiness", quarantined)

    def test_actual_synthetic_interview_pipeline_and_checkpoint(self):
        # The upstream checked-in synthetic case is explicit assurance data, not a human study.
        clone = Path(os.environ["LUR_SIDA_CHECKOUT"])
        case = clone / "examples/synthetic-study"
        names = ("sources", "interviews", "episodes", "segments", "evidence_bank",
                 "codebook", "evidence_mappings", "links")
        paths = {row["source"]: Path(row["source"]).name for row in
                 json.loads((case / "sources.json").read_text())}
        def rewrite(value):
            if isinstance(value, str):
                return paths.get(value, value)
            if isinstance(value, list):
                return [rewrite(v) for v in value]
            if isinstance(value, dict):
                return {k: rewrite(v) for k, v in value.items()}
            return value
        bundle = {name: rewrite(json.loads((case / f"{name}.json").read_text()))
                  for name in names}
        bundle["source_files"] = {name: (case / path).read_text() for path, name in paths.items()}
        manifest = self.root / "manifest.json"
        manifest.write_text(json.dumps({"phase": "C", "study_id": "a" * 32,
                                       "fixture_type": "SYNTHETIC_REFERENCE"}))
        req = {"operation": "interview_pipeline", "input": {
            "bundle": bundle, "clusters": "none", "include_checkpoint": True}}
        self.allow(req, "CR20")
        receipt = execute(self.root, "CR20", req, [], "SYNTHETIC_SCENARIO", clone)
        self.assertEqual(receipt["status"], "EXECUTED")
        result = json.loads((self.root / "companion-runs/CR20/result.json").read_text())["result"]
        self.assertTrue(result["valid"])
        self.assertIn("checkpoint_json", result)
        req = {"operation": "checkpoint_summary", "input": {},
               "checkpoint_json": result["checkpoint_json"]}
        self.allow(req, "CR21")
        self.assertEqual(execute(self.root, "CR21", req, [], "SYNTHETIC_SCENARIO", clone)["status"],
                         "EXECUTED")
        self.assertEqual([x["status"] for x in inspect(self.root)], ["CURRENT", "CURRENT"])

        # Verify the full CLI route using the checked-in synthetic decision state.
        controller, study = self.decision_fixture({
            "uncertainty": "GENERATED_ORDINAL_RESPONSE",
            "tools": ["ordinal_measurement"], "inputs": ["eligible_ordinal_run"],
            "remaining": {"model_calls": 1},
        })

        def digest(text):
            return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()

        checkpoint = result["checkpoint_json"]
        evidence = json.loads(checkpoint)["evidence_bank"][0]
        measurement = {"construct": "intent", "question": "How likely?",
                       "scale": "FIVE_POINT_LIKERT", "anchor_version": "test"}
        scenario = {"schema_version": "1.0", "scenario_id": "SIM001",
                    "source_checkpoint_sha256": digest(checkpoint), "decision": "Choose a test",
                    "decision_owner": "Test reviewer", "consequence_if_wrong": "Misroute the test",
                    "target": "Synthetic fixture", "mode": "PLAUSIBILITY_SPACE",
                    "target_grade": "L0_ROLEPLAY", "episode_refs": [evidence["episode"]],
                    "evidence_refs": [evidence["evidence"]], "time_context": "UNKNOWN",
                    "baseline": {"path_y": "Prior path", "observed_result": "UNKNOWN", "evidence_refs": []},
                    "intervention": {"variable": "effort", "from": "manual", "to": "assisted"},
                    "held_constant": [], "outcome_space": ["adopt", "defer"], "assumptions": [],
                    "counterfactual_distance": "UNKNOWN", "measurement": measurement,
                    "review": {"reviewer": "Fixture reviewer", "approved_at": "2026-01-01T00:00:00Z",
                               "approved_checkpoint_sha256": digest(checkpoint), "evidence_reviewed": True,
                               "codebook_links_reviewed": True, "clusters_reviewed": False,
                               "person_grounding_reviewed": False, "processing_permitted": True}}
        text = "I might try this."
        run = {"scenario_id": "SIM001", "run_id": "R001", "source_checkpoint_sha256": digest(checkpoint),
               "scenario_sha256": digest(json.dumps(scenario, sort_keys=True)), "mode": "PLAUSIBILITY_SPACE",
               "grade": "L0_ROLEPLAY", "evidence_type": "SIMULATED_ESTIMATE", "measurement": measurement,
               "responses": [{"text": text}]}
        # Cosines [1,-1,0,0,0] shifted by the unique minimum give [2,0,1,1,1]/5.
        anchors = [{"rating": i, "text": f"Fixture anchor {i}", "vector": v}
                   for i, v in enumerate(([1,0], [-1,0], [0,1], [0,-1], [0,2]), 1)]
        vectors = {"schema_version": "1.0", "run_id": "R001", "construct": "intent", "anchor_version": "test",
                   "embedding_model": "test", "epsilon": 0, "temperature": 1,
                   "transform": "MAIER_V3_SINGLE_MINIMUM",
                   "anchor_sets": [{"id": key, "anchors": anchors} for key in ("a", "b")],
                   "response_embeddings": [{"index": 0, "text_sha256": digest(text), "vector": [1,0]}]}
        request = {"operation": "ssr_measure", "checkpoint_json": checkpoint,
                   "input": {"scenario": scenario, "run": run, "vectors": vectors}}
        output = self.run_decision_companion(controller, study, "CR35", request, clone)
        self.assertFalse(output["grade_promotion"])
        self.assertEqual(output["result"]["evidence_type"], "SIMULATED_ESTIMATE")
        self.assertEqual(output["result"]["aggregate"], [.4, 0, .2, .2, .2])

    def test_pinned_ppi_simultaneous_confidence_cli(self):
        controller, study = self.decision_fixture({
            "uncertainty": "CORRECT_POPULATION_ESTIMATE", "tools": ["rectification"],
            "inputs": ["eligible_rectification_design"],
        })
        design = dict.fromkeys(("same_target_distribution", "independent_iid_samples",
                                "real_covariate_frame", "real_human_labels", "frozen_independent_predictor",
                                "tuning_rule_predeclared"), True)
        design.update(population="fixture", estimand="two group means", model_version="fixture",
                      provenance="synthetic control")
        request = {"operation": "ppi_linear_regression", "features": ["x", "y"], "weight": 0,
                   "joint_confidence": True, "confidence": .90, "design": design,
                   "labeled": [{"unit_id": f"l{i}", "x": x, "human_outcome": y, "prediction": 0}
                               for i, (x, y) in enumerate((([1,0], 1), ([1,0], 3), ([0,1], 3), ([0,1], 5)))],
                   "unlabeled": [{"unit_id": "u1", "x": [1,0], "prediction": 0},
                                 {"unit_id": "u2", "x": [0,1], "prediction": 0}]}
        out = self.run_decision_companion(controller, study, "CR36", request,
                                          Path(os.environ["LUR_BEHAVIORAL_CHECKOUT"]))
        joint = out["result"]["joint_confidence"]
        self.assertAlmostEqual(joint["ellipsoid"]["mahalanobis_squared_threshold"], -2 * math.log(.1))
        self.assertAlmostEqual(joint["bonferroni"]["intervals"][0][1], 2 + 1.959963984540054 / math.sqrt(2))
        self.assertFalse(out["grade_promotion"])

    def test_pinned_ppi_multiclass_exact_approval(self):
        controller, study = self.decision_fixture({
            "uncertainty": "CORRECT_POPULATION_ESTIMATE", "tools": ["rectification"],
            "inputs": ["eligible_rectification_design"],
        })
        design = dict.fromkeys(("same_target_distribution", "independent_iid_samples",
                                "real_covariate_frame", "real_human_labels", "frozen_independent_predictor",
                                "tuning_rule_predeclared"), True)
        design.update(population="fixture", estimand="multinomial log contrasts", model_version="fixture",
                      provenance="synthetic control")
        request = {"operation": "ppi_multiclass_regression", "features": ["intercept"],
                   "classes": ["A", "B", "C"], "weight": .5, "design": design,
                   "labeled": [{"unit_id": f"l{i}", "x": [1], "human_outcome": y, "prediction": p}
                               for i, (y, p) in enumerate(zip("AABBCC", "ABBCCC", strict=True))],
                   "unlabeled": [{"unit_id": f"u{i}", "x": [1], "prediction": p}
                                 for i, p in enumerate("AAABBC")]}
        output = self.run_decision_companion(controller, study, "CR37", request,
                                             Path(os.environ["LUR_BEHAVIORAL_CHECKOUT"]))
        self.assertEqual(output["result"]["reference_class"], "C")
        # Labeled thirds plus half the predictor mean differences give (1/2,1/3,1/6).
        for actual, expected in zip(output["result"]["coefficients"], (math.log(3), math.log(2)), strict=True):
            self.assertAlmostEqual(actual, expected)
        self.assertFalse(output["grade_promotion"])

    def test_actual_fixed_frame_design(self):
        manifest = self.root / "manifest.json"
        manifest.write_text(json.dumps({"phase":"G","study_id":"a"*32,
                                       "fixture_type":"SYNTHETIC_REFERENCE"}))
        req={"operation":"fixed_frame_design",
             "design":dict.fromkeys(("complete_frame_attested","srs_without_replacement_attested",
                         "weight_frozen_before_sampling","predictions_frozen_before_sampling"), True),
             "frame":[{"unit_id":str(i),"prediction":i} for i in range(5)],
             "labels":[{"unit_id":"0","human_outcome":2},{"unit_id":"2","human_outcome":4}],
             "weight":1}
        self.allow(req,"CR22")
        receipt=execute(self.root,"CR22",req,[],"SYNTHETIC_SCENARIO",
                        Path(os.environ["LUR_BEHAVIORAL_CHECKOUT"]))
        self.assertEqual(receipt["status"],"EXECUTED")
        out=json.loads((self.root/"companion-runs/CR22/result.json").read_text())
        self.assertFalse(out["grade_promotion"])
        self.assertAlmostEqual(out["result"]["estimate"],4.)
        self.assertIsNone(out["result"]["interval"])

    def test_actual_source_specific_metrics(self):
        from research_method import execution_route
        self.assertIn("socsci210_evaluate", execution_route("FIDELITY", "G")["companion_execution"]["operations"])
        manifest = self.root / "manifest.json"
        manifest.write_text(json.dumps({"phase":"G","study_id":"a"*32,
                                       "fixture_type":"SYNTHETIC_REFERENCE"}))
        clone = Path(os.environ["LUR_BEHAVIORAL_CHECKOUT"])
        design = dict.fromkeys(("same_target_distribution", "independent_iid_samples",
                                "real_covariate_frame", "real_human_labels",
                                "frozen_independent_predictor", "tuning_rule_predeclared"), True)
        design.update(population="fixture", estimand="mean", model_version="fixture",
                      provenance="synthetic arithmetic only")
        req = {"operation":"ppi_interval", "tuning_mode":"SAME_LABEL_PPI_PLUS_PLUS",
               "design":design,
               "labeled":[{"unit_id":"h1","prediction":0,"human_outcome":0},
                          {"unit_id":"h2","prediction":1,"human_outcome":10}],
               "unlabeled":[{"unit_id":"u1","prediction":0},{"unit_id":"u2","prediction":1}]}
        self.allow(req, "CR23")
        self.assertEqual(execute(self.root,"CR23",req,[],"SYNTHETIC_SCENARIO",clone)["status"],"EXECUTED")
        out = json.loads((self.root/"companion-runs/CR23/result.json").read_text())
        self.assertFalse(out["grade_promotion"])
        self.assertAlmostEqual(out["result"]["weight"],5.)
        self.assertAlmostEqual(out["result"]["rectified_mean"],5.)
        req = {"operation":"socsci210_evaluate",
               "design":{"holdout_predictions_attested":True, "dataset_revision":"fixture",
                         "model_revision":"fixture", "split_id":"fixture",
                         "provenance":"synthetic arithmetic only"},
               "rows":[{"unit_id":"a","study_id":"s","condition_id":"c","outcome_id":"o",
                        "human_outcome":0,"prediction":2},
                       {"unit_id":"b","study_id":"s","condition_id":"c","outcome_id":"o",
                        "human_outcome":2,"prediction":0}]}
        self.allow(req, "CR24")
        self.assertEqual(execute(self.root,"CR24",req,[],"SYNTHETIC_SCENARIO",clone)["status"],"EXECUTED")
        out = json.loads((self.root/"companion-runs/CR24/result.json").read_text())
        self.assertFalse(out["grade_promotion"])
        self.assertAlmostEqual(out["result"]["individual_accuracy"],0.)
        self.assertAlmostEqual(out["result"]["distribution_distance"],0.)

    def test_actual_stratified_frame_design(self):
        from research_method import execution_route
        self.assertIn("stratified_frame_design", execution_route("RECTIFICATION", "G")["companion_execution"]["operations"])
        manifest = self.root / "manifest.json"
        manifest.write_text(json.dumps({"phase":"G","study_id":"a"*32,
                                       "fixture_type":"SYNTHETIC_REFERENCE"}))
        req = {"operation":"stratified_frame_design",
               "frame":[{"unit_id":str(i),"stratum_id":"a" if i < 3 else "b",
                         "prediction":i} for i in range(5)],
               "labels":[{"unit_id":str(i),"human_outcome":i+2} for i in (0,2,3,4)],
               "sample_sizes":{"a":2,"b":2}, "weight":1,
               "design":dict.fromkeys(("complete_frame_attested","strata_frozen_before_sampling",
                   "sample_sizes_frozen_before_sampling","independent_stratum_srswor_attested",
                   "weight_frozen_before_sampling","predictions_frozen_before_sampling"), True)}
        self.allow(req, "CR25")
        receipt = execute(self.root, "CR25", req, [], "SYNTHETIC_SCENARIO",
                          Path(os.environ["LUR_BEHAVIORAL_CHECKOUT"]))
        self.assertEqual(receipt["status"], "EXECUTED")
        out = json.loads((self.root/"companion-runs/CR25/result.json").read_text())
        self.assertFalse(out["grade_promotion"])
        self.assertAlmostEqual(out["result"]["estimate"], 4.)
        self.assertIsNone(out["result"]["interval"])

    def test_pinned_source_reference_comparators_and_quadratic_rectifier(self):
        from research_method import execution_route
        self.assertIn("socsci210_reference_baselines",
                      execution_route("FIDELITY", "G")["companion_execution"]["operations"])
        self.assertIn("ppi_linear_regression",
                      execution_route("RECTIFICATION", "G")["companion_execution"]["operations"])
        (self.root / "manifest.json").write_text(json.dumps({
            "phase": "G", "study_id": "a" * 32, "fixture_type": "SYNTHETIC_REFERENCE",
        }))
        clone = Path(os.environ["LUR_BEHAVIORAL_CHECKOUT"])
        baselines = {"operation": "socsci210_reference_baselines", "seed": 12,
                     "cells": [{"study_id": "s", "condition_id": "c", "outcome_id": "o",
                                "responses": [4, 8]}]}
        design = {**dict.fromkeys(("same_target_distribution", "independent_iid_samples",
                                  "real_covariate_frame", "real_human_labels",
                                  "frozen_independent_predictor", "tuning_rule_predeclared"), True),
                  **dict.fromkeys(("population", "estimand", "model_version", "provenance"), "fixture")}
        quad = {"operation": "ppi_linear_regression", "features": ["x"], "weight": .5,
                "design": design,
                "labeled": [{"unit_id": str(i), "x": [x], "human_outcome": y, "prediction": p}
                            for i, (x, y, p) in enumerate([(1, 3, 1), (2, 2, 2), (3, 4, 5)])],
                "unlabeled": [{"unit_id": "u1", "x": [1], "prediction": 4},
                              {"unit_id": "u2", "x": [4], "prediction": 9}]}
        for run, request in (("CR26", baselines), ("CR27", quad)):
            self.allow(request, run)
            receipt = execute(self.root, run, request, [], "SYNTHETIC_SCENARIO", clone)
            self.assertEqual(receipt["status"], "EXECUTED")
        a = json.loads((self.root / "companion-runs/CR26/result.json").read_text())
        self.assertEqual(a["result"]["uniform_distribution_distance"], .25)
        b = json.loads((self.root / "companion-runs/CR27/result.json").read_text())
        self.assertAlmostEqual(b["result"]["coefficients"][0], 156 / 79)
        self.assertFalse(a["grade_promotion"] or b["grade_promotion"])

    def test_pinned_park_joint_dependence(self):
        (self.root / "manifest.json").write_text(json.dumps({
            "phase": "E", "study_id": "a" * 32, "fixture_type": "SYNTHETIC_REFERENCE",
        }))
        human = [(a, b) for a in ("0", "1") for b in ("0", "1") for _ in range(10)]
        model = [("0", "0")] * 20 + [("1", "1")] * 20
        request = {
            "operation": "joint_distortion",
            "dependence_mode": "PARK_V4_IPF_SMOOTHED_200",
            "rows": [{"unit_id": str(i), "human": list(a), "model": list(b)}
                     for i, (a, b) in enumerate(zip(human, model, strict=True))],
        }
        self.allow(request, "CR28")
        receipt = execute(self.root, "CR28", request, [], "SYNTHETIC_SCENARIO",
                          Path(os.environ["LUR_BEHAVIORAL_CHECKOUT"]))
        self.assertEqual(receipt["status"], "EXECUTED")
        output = json.loads((self.root / "companion-runs/CR28/result.json").read_text())
        self.assertAlmostEqual(output["result"]["dependence"]["dependence_tvd"], .5)
        self.assertFalse(output["grade_promotion"])

    def test_pinned_social_fork_and_logistic_rectification(self):
        import math
        from research_method import execution_route
        self.assertIn("social_thread_fork",
                      execution_route("SOCIAL_THREAD_FORK", "G")["companion_execution"]["operations"])
        self.assertIn("ppi_logistic_regression",
                      execution_route("RECTIFICATION", "G")["companion_execution"]["operations"])
        (self.root / "manifest.json").write_text(json.dumps({
            "phase": "G", "study_id": "a" * 32, "fixture_type": "SYNTHETIC_REFERENCE",
        }))
        clone = Path(os.environ["LUR_BEHAVIORAL_CHECKOUT"])
        branch = {"operation": "social_thread_fork",
                  "thread": [{"id": "root", "parent_id": None, "speaker": "base", "text": "frame"}],
                  "reply_to_id": "root", "variants": [{"kind": "WHAT_IF_PERSONA", "id": "v",
                                                      "reply_persona": "variant"}]}
        design = {**dict.fromkeys(("same_target_distribution", "independent_iid_samples",
                                  "real_covariate_frame", "real_human_labels",
                                  "frozen_independent_predictor", "tuning_rule_predeclared"), True),
                  **dict.fromkeys(("population", "estimand", "model_version", "provenance"), "fixture")}
        logit = {"operation": "ppi_logistic_regression", "features": ["intercept"], "weight": .5,
                 "design": design,
                 "labeled": [{"unit_id": str(i), "x": [1], "human_outcome": y, "prediction": p}
                             for i, (y, p) in enumerate([(0,.2),(1,.4),(1,.6),(0,.8)])],
                 "unlabeled": [{"unit_id": "u1", "x": [1], "prediction": .6},
                               {"unit_id": "u2", "x": [1], "prediction": .8}]}
        for run, request in (("CR29", branch), ("CR30", logit)):
            self.allow(request, run)
            receipt = execute(self.root, run, request, [], "SYNTHETIC_SCENARIO", clone)
            self.assertEqual(receipt["status"], "EXECUTED")
        a = json.loads((self.root / "companion-runs/CR29/result.json").read_text())
        self.assertEqual(a["result"]["alternatives"][0]["parent_id"], "root")
        b = json.loads((self.root / "companion-runs/CR30/result.json").read_text())
        self.assertAlmostEqual(b["result"]["coefficients"][0], math.log(1.5))
        self.assertFalse(a["grade_promotion"] or b["grade_promotion"])


    def test_latest_mathematical_routes_execute_with_exact_approval(self):
        import math
        from research_method import execution_route

        manifest = self.root / "manifest.json"
        manifest.write_text(json.dumps({"phase": "G", "study_id": "a" * 32,
                                       "fixture_type": "SYNTHETIC_REFERENCE"}))
        clone = Path(os.environ["LUR_BEHAVIORAL_CHECKOUT"])
        design = {**dict.fromkeys(("same_target_distribution", "independent_iid_samples",
                                  "real_covariate_frame", "real_human_labels",
                                  "frozen_independent_predictor", "tuning_rule_predeclared"), True),
                  **dict.fromkeys(("population", "estimand", "model_version", "provenance"), "fixture")}
        poisson = {
            "operation": "ppi_poisson_regression", "features": ["intercept"], "weight": .5, "design": design,
            "labeled": [{"unit_id": f"l{i}", "x": [1], "human_outcome": y, "prediction": p}
                        for i, (y, p) in enumerate(((1, 2), (3, 2), (2, 3), (6, 5)))],
            "unlabeled": [{"unit_id": f"u{i}", "x": [1], "prediction": p} for i, p in enumerate((6, 8))],
        }
        odds = {
            "operation": "ppi_odds_ratio",
            "design": {**design, "conditional_independence_given_strata": True},
            "labeled": [{"unit_id": f"l{i}", "stratum": i // 4, "human_outcome": y, "prediction": i // 4}
                        for i, y in enumerate((1, 0, 0, 0, 1, 1, 1, 0))],
            "unlabeled": [{"unit_id": f"u{i}", "stratum": i // 2, "prediction": i // 2}
                          for i in range(4)],
        }
        grid = {"operation": "smallville_grid_path", "grid": ["...", ".#.", "..."],
                "collision": "#", "start": [0, 0], "end": [2, 2]}
        tick = {"operation": "smallville_memory_tick", "now_hour": 4, "k": 1,
                "profile": {"recency_decay": .99, "recency_w": 1, "importance_w": 1, "relevance_w": 1,
                            "importance_trigger_max": 150, "importance_trigger_curr": 0, "importance_ele_n": 0},
                "memories": [], "focuses": [{"id": "a", "relevance": {}}]}
        cases = (
            ("CR31", "RECTIFICATION", poisson, lambda r: r["coefficients"][0], math.log(5)),
            ("CR32", "RECTIFICATION", odds, lambda r: r["odds_ratio"], 9),
            ("CR33", "SMALLVILLE_STATE_REPLAY", grid, lambda r: r["distance"], 4),
            ("CR34", "SMALLVILLE_STATE_REPLAY", tick, lambda r: r["reflection_due_before_completion"], False),
        )
        for run, route, request, field, expected in cases:
            with self.subTest(operation=request["operation"]):
                allowed = execution_route(route, "G")["companion_execution"]["operations"]
                self.assertIn(request["operation"], allowed)
                with self.assertRaises(ValueError):
                    execute(self.root, run, request, [], "SYNTHETIC_SCENARIO", clone)
                self.allow(request, run)
                receipt = execute(self.root, run, request, [], "SYNTHETIC_SCENARIO", clone)
                self.assertEqual(receipt["status"], "EXECUTED")
                output = json.loads((self.root / "companion-runs" / run / "result.json").read_text())
                self.assertAlmostEqual(field(output["result"]), expected)
                self.assertFalse(output["grade_promotion"])

    def test_pinned_subgroup_fidelity_approval_and_aggregation(self):
        from research_method import execution_route
        self.assertIn("socsci210_subgroup_parity",
                      execution_route("FIDELITY", "G")["companion_execution"]["operations"])
        controller, study = self.decision_fixture({
            "uncertainty": "HOLDOUT_OR_CALIBRATION",
            "tools": ["fidelity"], "inputs": ["independent_holdout"],
            "remaining": {}})
        rows = []
        for s, errors in (("s1", (0, 2)), ("s2", (2, 0))):
            for group, error in zip(("A", "B"), errors):
                for y in (0, 2):
                    rows.append({"unit_id": str(len(rows)), "study_id": s, "condition_id": "c",
                                 "outcome_id": "o", "group": group, "human_outcome": y,
                                 "baseline_prediction": y + error, "candidate_prediction": y + 1})
        request = {"operation": "socsci210_subgroup_parity", "groups": ["A", "B"],
                   "min_group_cell_n": 2, "rows": rows,
                   "design": {"holdout_predictions_attested": True, "common_units_attested": True,
                              "group_definitions_frozen": True, "dataset_revision": "fixture",
                              "baseline_model_revision": "b", "candidate_model_revision": "c",
                              "split_id": "fixture", "provenance": "synthetic", "attribute": "fixture"}}
        out = self.run_decision_companion(controller, study, "CR38", request,
                                         Path(os.environ["LUR_BEHAVIORAL_CHECKOUT"]))
        self.assertFalse(out["grade_promotion"])
        self.assertEqual(out["result"]["aggregate_then_gap"]["baseline"], 0)
        self.assertIsNone(out["result"]["aggregate_then_gap"]["relative_reduction"])
        self.assertEqual(out["result"]["gap_then_aggregate"]["relative_reduction"], 1)

    def test_remaining_scientific_kernels_exact_controller(self):
        from research_method import execution_route
        self.root.joinpath("manifest.json").write_text(json.dumps({
            "phase":"G","study_id":"a"*32,"fixture_type":"SYNTHETIC_REFERENCE"}))
        clone=Path(os.environ["LUR_BEHAVIORAL_CHECKOUT"])
        designs=dict.fromkeys(("complete_frame_attested","independent_cluster_bernoulli_attested",
            "probabilities_frozen_before_sampling","predictions_frozen_before_sampling","weight_frozen_before_sampling",
            "all_selected_cluster_labels_observed_attested"),True)
        probability={"operation":"bernoulli_cluster_frame_design","design":designs,"weight":.5,
            "frame":[{"unit_id":"a","cluster_id":"A","prediction":2},{"unit_id":"b","cluster_id":"B","prediction":4}],
            "cluster_inclusion_probabilities":{"A":.5,"B":.5},"selected_clusters":["A"],
            "labels":[{"unit_id":"a","human_outcome":3}]}
        rationale={"operation":"rationale_diagnostics","design":{"topic_basis":"fixture","embedding_basis":"fixture",
                   "population":"fixture","provenance":"fixture"},"topics":["a","b"],
            "rows":[{"id":"a","group":"h","score":10,"topic_weights":{"a":.25,"b":.75},"embedding":[1,0]},
                    {"id":"b","group":"h","score":30,"topic_weights":{"a":.5,"b":.5},"embedding":[0,1]}],
            "embedding_pairs":[{"left":"a","right":"b"}]}
        bt={"operation":"bradley_terry","items":["a","b"],"reference":"b",
            "pairs":[{"left":"a","right":"b","left_wins":3,"right_wins":1}]}
        transfer={"operation":"transfer_f1","classes":["a","b"],"cells":["test"],
            "design":{"heldout_units_attested":True,"class_mapping_frozen":True,"evaluation_cells_frozen":True,
                      "source_revision":"fixture","model_revision":"fixture","split_id":"fixture","contamination_audit_ref":"fixture"},
            "rows":[{"unit_id":str(i),"cell":"test","human_label":y,"prediction":"a"} for i,y in enumerate(["a","a","a","b"])]}
        social={"operation":"social_thread_continuation","execution_basis":"SYNTHETIC_SCENARIO","goal":"Fictional group",
                "rules":[],"model_configuration":"fixture","personas":[{"id":"a","description":"fictional A"},
                {"id":"b","description":"fictional B"}],"root":{"persona_id":"a","text":"Synthetic root"},
                "seed":0,"continuation_sd":0,"reply_cap":2,"context_character_budget":100,"responses":[]}
        cases=(("CR40","RECTIFICATION",probability,lambda r:r["estimate"],3.5),
               ("CR41","FIDELITY",rationale,lambda r:r["topics"]["h"]["a"]["normalized_topic_score"],70/3),
               ("CR42","FIDELITY",bt,lambda r:r["scores"]["a"],math.log(3)),
               ("CR43","FIDELITY",transfer,lambda r:r["cells"][0]["support_weighted_f1"],9/14),
               ("CR44","SOCIAL_THREAD_FORK",social,lambda r:r["continuation_probability"],.65))
        for run,method,request,get_value,expected in cases:
            with self.subTest(operation=request["operation"]):
                self.assertIn(request["operation"],execution_route(method,"G")["companion_execution"]["operations"])
                with self.assertRaises(ValueError):
                    execute(self.root,run,request,[],"SYNTHETIC_SCENARIO",clone)
                self.allow(request,run)
                self.assertEqual(execute(self.root,run,request,[],"SYNTHETIC_SCENARIO",clone)["status"],"EXECUTED")
                output=json.loads((self.root/"companion-runs"/run/"result.json").read_text())
                self.assertFalse(output["grade_promotion"]); self.assertAlmostEqual(get_value(output["result"]),expected,places=6)
        with self.assertRaises(ValueError):
            envelope(self.root,"CR45",social,[],"MODEL_DERIVED")

    def test_socsci210_objective_and_pair_audit_routes(self):
        from research_method import execution_route
        self.root.joinpath("manifest.json").write_text(json.dumps({"phase":"G","study_id":"a"*32,"fixture_type":"SYNTHETIC_REFERENCE"}))
        clone=Path(os.environ["LUR_BEHAVIORAL_CHECKOUT"])
        obj={"operation":"socsci210_training_objectives","mode":"DPO","beta":1,
             "design":{"model_revision":"fixture","reference_model_revision":"ref","reference_model_frozen":True,
                       "tokenization_basis":"fixture","split_id":"fixture","provenance":"fixture",
                       "sequence_log_probability_attested":True},
             "rows":[{"id":"a","chosen_policy":math.log(.75),"rejected_policy":math.log(.25),
                      "chosen_reference":math.log(.5),"rejected_reference":math.log(.5)}]}
        pairs={"operation":"socsci210_demographic_pairs","seed":1,
               "design":{"authorized_rows_attested":True,"training_split_frozen":True,"participant_holdout_attested":True,
                         "dataset_revision":"fixture","split_id":"fixture","response_coding_basis":"fixture"},
               "rows":[{"id":str(i),"study_id":"s","participant_id":str(i),"condition_id":"c","outcome_id":"o",
                        "response":v,"split":split} for i,(v,split) in enumerate([("yes","TRAIN"),("no","TRAIN"),("yes","HOLDOUT")])]}
        for run,request in (("CR46",obj),("CR47",pairs)):
            self.assertIn(request["operation"],execution_route("FIDELITY","G")["companion_execution"]["operations"])
            self.allow(request,run)
            self.assertEqual(execute(self.root,run,request,[],"SYNTHETIC_SCENARIO",clone)["status"],"EXECUTED")
        a=json.loads((self.root/"companion-runs/CR46/result.json").read_text())
        self.assertAlmostEqual(a["result"]["mean_sequence_loss"],-math.log(.75))
        b=json.loads((self.root/"companion-runs/CR47/result.json").read_text())
        self.assertEqual(len(b["result"]["pairs"]),2)
        self.assertFalse(a["grade_promotion"] or b["grade_promotion"])
