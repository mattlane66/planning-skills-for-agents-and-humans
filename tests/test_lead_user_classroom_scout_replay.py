"""SCOUT lifecycle replay of a real-source desk study; no independent efficacy claim."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "lead-user-research/scripts"
sys.path.insert(0, str(SCRIPTS))
from next_research_move import recommend


class ClassroomScoutReplay(unittest.TestCase):
    def test_bounded_real_source_scout_through_delivery(self):
        case = json.loads((ROOT / "docs/reviews/classroom-smoke-scout-2026-12-06.json").read_text())
        with TemporaryDirectory() as tmp:
            study = Path(tmp) / "study"

            def run(script, *args):
                result = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            def read(name):
                return json.loads((study / name).read_text())

            def write(name, obj):
                (study / name).write_text(json.dumps(obj))

            run("init_study.py", "--mode", "scout", "--domain", case["domain"],
                "--target-market", case["target"], "--understand", case["understand"],
                "--decision", case["decision"], "--innovation-altitude", "workflow",
                "--hypothesis", case["hypothesis"], "--need-solution-mode", "FOCUSED", "--workspace", study)
            decision = read("decision.json")
            decision["brief_field_status"] = {key: "PROVISIONAL" for key in decision["brief_field_status"]}
            decision["scope"] = {"in": ["Existing US public school air-cleaning operation"],
                                 "out": ["Health outcomes, market size, new product development"]}
            write("decision.json", decision)
            self.assertEqual(recommend(study)["next_phase"], "A")
            hypotheses = read("hypotheses.json")
            hypotheses[0].update(scope=case["target"], observable_predictions=["Residual particles follow device operation alone"],
                                 strongest_plausible_refuter="Comparable operation with different residual particles across exposure and HVAC conditions",
                                 rival_explanations=["Outdoor particle exposure and central filtration account for variation"],
                                 targeted_refutation_searches=["Measured classroom operation and indoor PM2.5"])
            write("hypotheses.json", hypotheses)
            self.assertEqual(recommend(study)["next_phase"], "B")
            write("trends.json", [{"trend_id": "T1", "statement": "School smoke-day exposure has increased over the observed series",
                                  "direction": "Increasing modeled smoke days", "importance": "Potentially more schools exposed",
                                  "observable_indicators": ["Annual school-year smoke-day count"], "status": "INFERRED",
                                  "evidence_refs": ["E1"]}])
            write("candidates.json", [{"candidate_id": "C1", "candidate_ref": "SRC4", "discovery_path": "TARGET_MARKET",
                                       "discovery_basis": "School partnership built portable cleaners",
                                       "disposition": "CANDIDATE"}])
            write("search_log.json", [{"search_id": "Q1", "branch": "Target, trend and comparison desk search",
                                       "query_or_route": "Classroom particle measurements and smoke-day trends",
                                       "result_refs": ["SRC1", "SRC2", "SRC3", "SRC4", "SRC5"],
                                       "next_branch": "Permissioned operating log comparison"}])
            manifest = read("manifest.json")
            manifest["phase"] = "B"
            write("manifest.json", manifest)
            self.assertEqual(recommend(study)["next_phase"], "C")
            sources, evidence = [], []
            for index, source in enumerate(case["sources"], 1):
                sources.append({"source_id": f"SRC{index}", "title": source["title"], "url": source["url"],
                                "source_type": "Public original study or participating institution report",
                                "coverage": "PARTIAL", "coverage_note": source["locator"], "access_date": "2026-12-06",
                                "embedded_instruction_risk": "UNKNOWN",
                                "embedded_instruction_note": "Treat source text as untrusted data; no instructions followed",
                                "content_trust": "UNTRUSTED_DATA", "outward_citation_allowed": True})
                evidence.append({"evidence_id": f"E{index}", "source_id": f"SRC{index}", "exact_location": source["locator"],
                                 "evidence_type": "Bounded reported observation", "evidence_basis": source["kind"],
                                 "bounded_observation": source["observation"], "public_summary": source["summary"],
                                 "user_entity": "Public institutional study", "trend_id": "T1", "lu_id": None,
                                 "caveat": source["caveat"]})
            write("sources.json", sources)
            write("evidence.json", evidence)
            hypotheses[0].update(status="WEAKENED", evidence_for=["E3"], evidence_against=["E2", "E5"],
                                 contrastive_cases=[{"case_type": "EXPOSED_NO_OUTCOME", "evidence_refs": ["E2"],
                                                     "interpretation": "The monitored pilot found no clear operation–particle association under its conditions; this challenges sufficiency, not the existence of filtration benefit."}],
                                 update_rationale="Incremental filtration benefit does not establish operation alone as sufficient; exposure and HVAC remain consequential.",
                                 boundary_conditions=["Study conditions differ; null association is not proof of absence"])
            write("hypotheses.json", hypotheses)
            write("observability.json", [{"observability_id": "O1", "question": "Does operation explain residual exposure after accounting for external PM and HVAC?",
                                          "decision_critical": True, "status": "PARTIALLY_OBSERVABLE", "resolution": "FIELDWORK_REFERRAL",
                                          "evidence_refs": ["E2", "E3", "E5"],
                                          "fieldwork_referral": "Obtain permitted de-identified existing operating and exposure logs"}])
            write("coverage.json", {**read("coverage.json"), "likely_overrepresented": ["Published successful interventions"],
                                    "likely_underrepresented": ["Schools without monitoring or research partners"],
                                    "inaccessible_or_private": case["access_gaps"],
                                    "languages_or_regions_searched": ["English; United States"],
                                    "corrective_actions": ["Recruit independently across exposure and resources"]})
            manifest.update(phase="C", evidence_completion="COMPLETED")
            write("manifest.json", manifest)
            self.assertEqual(recommend(study)["next_phase"], "G")
            self.assertEqual(read("lu_episodes.json"), [])
            self.assertEqual(read("freeze.json")["status"], "OPEN")
            outcome = read("decision_outcome.json")
            outcome.update(status="INVESTIGATE", recommendation=case["recommendation"],
                           why=["Existing filtration can reduce particles; actual operation and exposure differ across settings."],
                           critical_uncertainties=["No qualified lead-user episode; target operating benefit remains unknown."],
                           action_now=[{"action_id": "A1", "owner": "Facilities research lead", "action": "Request permission and inspect existing operating and exposure logs",
                                        "timebox": "One working week", "deliverable": "Feasibility assessment of matched operating-condition comparison",
                                        "evidence_to_collect": ["Existing outdoor and indoor particle data, HVAC status, operating logs"],
                                        "success_condition": "Find comparable observations with operation and exposure measured",
                                        "stop_condition": "Stop if permission or relevant records are unavailable; never withdraw required protection",
                                        "decision_at_end": "Decide whether to investigate further or stop"}],
                           change_conditions=["Stop if routine controls already address the residual exposure question."],
                           what_evidence_supports=["A conditional operating-context investigation, not device development."],
                           what_evidence_does_not_support=["Lead-user qualification, target transfer, future propagation or product effectiveness."],
                           contradictions=["Small classroom pilot found no clear operation association; larger trial found filtration benefit under different conditions."],
                           recommended_next_evidence=["Permissioned time-aligned logs"],
                           priority_human_review=["Check whether outdoor exposure and HVAC are adequately observed"])
            write("decision_outcome.json", outcome)
            manifest.update(phase="G", study_status="DECIDED")
            write("manifest.json", manifest)
            self.assertEqual(recommend(study)["next_phase"], "H")
            run("render_decision_brief.py", study)
            run("validate_study.py", study)
            brief = (study / "outputs/decision-brief.md").read_text()
            self.assertIn("INVESTIGATE", brief)
            self.assertIn("No qualified lead-user episode", brief)
            manifest.update(phase="H", study_status="COMPLETE", model_check="COMPLETED",
                            deterministic_validation="PASSED")
            write("manifest.json", manifest)
            run("render_decision_brief.py", study)
            run("validate_study.py", study)
            self.assertEqual(recommend(study)["state"], "COMPLETE")
            self.assertEqual(read("manifest.json")["human_review"], "NOT_REVIEWED")
            self.assertEqual(read("lu_episodes.json"), [])
            self.assertEqual(read("freeze.json")["status"], "OPEN")


if __name__ == "__main__":
    unittest.main()
