import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


LEAD = Path(__file__).resolve().parents[1] / "lead-user-research"
FRONTIER = LEAD / "scripts" / "research_frontier.py"
REFERENCE = LEAD / "examples" / "reference-study"


class LeadUserFrontierTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)

    def make_study(self, name, **registries):
        root = self.directory / name
        root.mkdir()
        if "manifest" not in registries:
            registries["manifest"] = {"fixture_type": "NONE", "study_status": "IN_PROGRESS"}
        for registry, rows in registries.items():
            (root / f"{registry}.json").write_text(json.dumps(rows), encoding="utf-8")
        return root

    def run_view(self, *arguments, form="markdown", check=True):
        return subprocess.run(
            [sys.executable, str(FRONTIER), *map(str, arguments), "--format", form],
            capture_output=True,
            text=True,
            check=check,
        )

    def test_html_ignores_optional_counterfactual_sidecars_and_escapes_embedded_json(self):
        root = self.make_study(
            "optional",
            decision={"decision": "Compare </script><script>alert(1)</script>"},
            counterfactuals={"counterfactuals": [{"summary": "PRIVATE_SIDECAR"}]},
            simulation={"returns": [{"summary": "PRIVATE_SIDECAR"}]},
            **{"simulation-reviews": {"reviews": []}},
        )
        html = self.run_view(root, form="html").stdout
        self.assertNotIn("PRIVATE_SIDECAR", html)
        self.assertNotIn("</script><script>alert", html)
        data = re.search(r'<script id="frontier-data" type="application/json">(.*?)</script>', html).group(1)
        self.assertIn("Compare", json.loads(data)["studies"][0]["decision"]["decision"])

    def test_reference_preserves_graph_links_and_synthetic_scope(self):
        result = json.loads(self.run_view(REFERENCE, form="json").stdout)["studies"][0]
        self.assertEqual("SYNTHETIC_REFERENCE", result["scope"])
        nodes = {row["id"]: row for row in result["records"]}
        self.assertEqual("DERIVATIVE", nodes["L2"]["fields"]["independence"])
        self.assertEqual("INDEPENDENT", nodes["L3"]["fields"]["independence"])
        self.assertEqual("REJECTED", nodes["LU3"]["fields"]["status"])
        self.assertEqual(["study-1-py1-hop-1"], nodes["PY1"]["refs"]["hops"])
        self.assertEqual(["study-1-lu1-s1"], nodes["LU1:FP1"]["refs"]["step_ref"])
        self.assertIn("study-1-n1", nodes["M1"]["refs"]["need_id"])
        self.assertIn("study-1-e1", nodes["T1"]["refs"]["evidence_refs"])
        text = self.run_view(REFERENCE).stdout
        self.assertIn("fictional and provide no empirical evidence", text)
        self.assertRegex(text, r"\| \[LU2\]\(#study-1-lu2\) \| CANDIDATE \| .* \| UNKNOWN \| UNKNOWN \|")
        self.assertNotIn("ASSURANCE_OVERRIDE_TOKEN", text)
        self.assertNotRegex(text, r"\b(?:Alpha|Beta|Gamma)\b")

    def test_projects_discovery_without_guessing_relative_advancement_or_benefit(self):
        root = self.make_study(
            "secret-workspace-title",
            trends=[{"trend_id": "T1", "observable_indicators": ["Losses per transfer"]}],
            lu_episodes=[{"lu_id": "LU1", "trend_id": "T1", "status": "CANDIDATE"}],
            candidates=[{
                "candidate_id": "C1", "candidate_ref": "LU1", "discovery_path": "ADVANCED_ANALOG",
                "discovery_basis": "Shift turnover in a more time-constrained workflow",
            }],
            search_log=[{
                "search_id": "Q1", "branch": "Shift turnover", "search_type": "WEB_NEED_SOLUTION",
                "evidentiary_role": "DISCOVERY_SIGNAL", "result_refs": ["C1", "E99"],
            }],
            coverage={"branch_independence": {"status": "INSUFFICIENT"}},
            decision_outcome={"critical_uncertainties": ["Maintenance effort remains unknown."]},
        )
        text = self.run_view(root).stdout
        self.assertIn("ADVANCED\\_ANALOG", text)
        self.assertIn("DISCOVERY\\_SIGNAL", text)
        self.assertIn("Losses per transfer", text)
        self.assertIn("Maintenance effort remains unknown.", text)
        self.assertIn("| [LU1](#study-1-lu1) | CANDIDATE | [T1](#study-1-t1) | UNKNOWN | UNKNOWN |", text)
        self.assertNotIn("E99", text)
        self.assertNotIn("secret-workspace-title", text)

    def test_privacy_boundary_applies_to_all_fields_and_both_formats(self):
        root = self.make_study(
            "private",
            sources=[
                {
                    "source_id": "SRC1", "creator": "Internal Author", "coverage": "PARTIAL",
                    "url": "https://hidden.example/a(b)", "outward_citation_allowed": False,
                    "immutable_identifier": "internal/source.md",
                },
                {"source_id": "SRC2", "url": "https://public.example/report", "outward_citation_allowed": True},
                {"source_id": "SRC3", "url": "https://127.0.0.1/private", "outward_citation_allowed": True},
                {"source_id": "SRC4", "url": "https://[", "outward_citation_allowed": True},
                {"source_id": "SRC5", "url": "https://127.1/local", "outward_citation_allowed": True},
                {"source_id": "SRC6", "creator": "Notebook reporter and contributor"},
            ],
            evidence=[
                {
                    "evidence_id": "E1", "source_id": "SRC1", "user_entity": "Unlisted Interviewee",
                    "bounded_observation": "Private raw sentence.",
                    "verbatim_excerpt": "PRIVATE EMBEDDED INSTRUCTION",
                    "public_summary": "A privacy-safe evidence paraphrase.",
                },
                {"evidence_id": "E2", "source_id": "SRC1", "public_summary": "PRIVATE EMBEDDED INSTRUCTION"},
            ],
            lu_episodes=[{
                "lu_id": "LU1", "user_entity": "Internal Operator", "identity_surface_allowed": True,
                "public_label": "Internal%20Operator", "status": "CANDIDATE",
                "benefit_signal": "Private raw sentence.",
            }],
            decision={"domain": "Notebook execution continuity"},
            findings=[{
                "finding_id": "F1", "claim": "Contact Unlisted Interviewee or alice@example.test",
                "confidence_rationale": "See https%3A%2F%2Fhidden.example%2Fa%28b%29",
            }],
            search_log=[{
                "search_id": "Q1", "query_or_route": "Invisible raw query",
                "branch": "Consult Internal Author at internal/source.md",
            }],
            concepts=[{"concept_id": "M1", "mechanism": "[new dashboard](javascript:alert(1)) | <script>"}],
        )
        for form in ("markdown", "json"):
            with self.subTest(form=form):
                text = self.run_view(root, form=form).stdout
                self.assertIn("https://public.example/report", text)
                self.assertIn("A privacy-safe evidence paraphrase.", text)
                self.assertIn("Notebook execution continuity", text)
                self.assertIn("PARTIAL", text)
                for private in (
                    "hidden.example", "127.0.0.1", "127.1/local", "https://[", "internal/source.md", "Private raw sentence.",
                    "PRIVATE EMBEDDED INSTRUCTION", "Unlisted Interviewee", "Internal Author",
                    "Internal Operator", "Internal%20Operator", "alice@example.test", "Invisible raw query",
                ):
                    self.assertNotIn(private, text)
        markdown = self.run_view(root).stdout
        self.assertIn(r"\[new dashboard\]\(javascript:alert\(1\)\) \| \<script\>", markdown)

    def test_omits_explicit_live_model_outputs_and_dependent_rows(self):
        root = self.make_study(
            "mixed",
            sources=[
                {"source_id": "SRC1", "source_type": "observed workflow"},
                {"source_id": "SRC2", "source_type": "SIMULATED_ESTIMATE"},
            ],
            evidence=[
                {"evidence_id": "E1", "source_id": "SRC1", "public_summary": "Directly observed episode"},
                {"evidence_id": "E2", "source_id": "SRC2", "public_summary": "Generated proxy answer"},
                {"evidence_id": "E3", "source_id": "SRC1", "evidence_basis": "SYNTHETIC_OR_SIMULATED"},
                {"evidence_id": "E4", "source_id": "SRC1", "evidence_type": "MODEL_ASSISTED_STATISTICAL_ESTIMATE"},
            ],
            trends=[
                {"trend_id": "T1", "evidence_refs": ["E1"]},
                {"trend_id": "T2", "evidence_refs": ["E2"]},
            ],
            lu_episodes=[{"lu_id": "LU1", "trend_id": "T2", "status": "QUALIFIED"}],
            findings=[{"finding_id": "F1", "lu_refs": ["LU1"], "claim": "Generated finding"}],
            needs=[{"need_id": "N1", "finding_ids": ["F1"]}],
            concepts=[{"concept_id": "M1", "need_id": "N1", "mechanism": "Generated mechanism"}],
            decision_outcome={"decisive_finding_refs": ["F1"]},
        )
        result = json.loads(self.run_view(root, form="json").stdout)["studies"][0]
        self.assertEqual({"SRC1", "E1", "T1"}, {row["id"] for row in result["records"]})
        self.assertEqual([], result["decisive_refs"])
        self.assertEqual(9, result["generated_or_dependent_records_omitted"])
        text = self.run_view(root).stdout
        self.assertIn("Recognized generated records", text)
        self.assertNotIn("Generated proxy answer", text)
        self.assertNotIn("Generated finding", text)
        self.assertNotIn("Generated mechanism", text)
        self.assertNotIn("QUALIFIED", text)

    def test_multiple_studies_have_no_dangling_links_and_state_is_read_only(self):
        first = self.make_study("first", trends=[{"trend_id": "T1", "statement": "First trend"}])
        second = self.make_study(
            "second",
            trends=[{"trend_id": "T1", "statement": "Second trend"}],
            lu_episodes=[{"lu_id": "LU1", "trend_id": "T1", "trace": {
                "sequence": [
                    {"step_id": "Open_1", "action": "Open record"},
                    {"step_id": "open_1", "action": "Close record"},
                ],
            }}],
        )
        output_path = self.directory / "frontier.md"
        manifest_path = first / "manifest.json"
        original = manifest_path.read_bytes()
        self.run_view(first, second, "--output", output_path)
        text = output_path.read_text(encoding="utf-8")
        self.assertIn("#study-1-t1", text)
        self.assertIn("#study-2-t1", text)
        self.assertIn("#study-2-lu1-open_1", text)
        self.assertIn("#study-2-lu1-open_1-2", text)
        anchors = {
            heading.lower().replace(" ", "-").replace("\\", "")
            for heading in re.findall(r"^### (.+)$", text, re.MULTILINE)
        }
        self.assertLessEqual(set(re.findall(r"\]\(#([^\)]+)\)", text)), anchors)
        self.assertEqual(original, manifest_path.read_bytes())
        error = self.run_view(first, "--output", manifest_path, form="json", check=False)
        self.assertNotEqual(0, error.returncode)
        self.assertEqual(original, manifest_path.read_bytes())
        self.assertNotEqual(0, self.run_view(first, first, check=False).returncode)

    def test_initialized_or_incomplete_study_renders_with_no_fabricated_records(self):
        root = self.make_study("empty")
        text = self.run_view(root).stdout
        self.assertIn("No episodes recorded in this view.", text)
        self.assertIn("No uncertainty or coverage assessment recorded.", text)
        model = json.loads(self.run_view(root, form="json").stdout)["studies"][0]
        self.assertEqual([], model["records"])
        self.assertEqual("IN_PROGRESS", model["study_state"]["study_status"])


if __name__ == "__main__":
    unittest.main()
