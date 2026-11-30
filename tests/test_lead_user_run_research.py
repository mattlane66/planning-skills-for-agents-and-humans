from argparse import Namespace
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import math
import subprocess
import sys
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from rank_discovery import ExcerptIndex, inspection_queue, post_links
from search_grok_x import digest, plan
from run_research import brief_routes, followup
from evidence_followup import followup_actions
from social_research import QueryRoute, SearchHit, run_discovery


class TrialProvider:
    name = "public-fixture"

    def __init__(self):
        self.queries = []

    def search(self, query, limit):
        self.queries.append(query)
        return [SearchHit("https://example.com/public-record", "Forum",
                          "We wrote a workaround and then stopped using it")]


class ResearchSessionTests(unittest.TestCase):
    def test_brief_stays_local_and_opens_at_discovery(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "study"
            base = [sys.executable, str(SCRIPTS / "run_research.py"), "--workspace", str(root)]
            subprocess.run(
                base + ["start", "--situation", "Transit operators repair bicycle lifts.",
                        "--decision", "Can our private prototype reduce one repeat visit?"],
                check=True, capture_output=True,
            )
            brief = json.loads((root / "decision.json").read_text())
            self.assertEqual(brief["brief_field_status"]["domain"], "USER_SUPPLIED")
            self.assertEqual(brief["brief_field_status"]["target_market"], "PROVISIONAL")
            preview = subprocess.check_output(base + ["discover", "--preview"], text=True)
            self.assertNotIn("prototype", preview)
            self.assertIn("bicycle", preview)
            self.assertFalse((root / "public-discovery.json").exists())
            self.assertEqual(json.loads((root / "evidence.json").read_text()), [])

    def test_brief_terms_keep_the_constraint_at_the_end(self):
        routes = brief_routes("Field staff often work without mobile data.", "OPEN")
        self.assertIn("mobile data", routes[0].query)

    def test_sparse_index_matches_direct_cosine(self):
        index = ExcerptIndex({"A": "lift repair repair", "B": "lift bicycle", "C": ""})
        rare = 1 + math.log(4 / 2)
        common = 1 + math.log(4 / 3)
        for key, vec in {
            "A": (common, (1 + math.log(2)) * rare, 0),
            "B": (common, 0, rare),
        }.items():
            query = (common, rare, 0)
            expect = sum(a * b for a, b in zip(vec, query)) / (math.hypot(*vec) * math.hypot(*query))
            self.assertAlmostEqual(index.similarities("lift repair absent")[key], expect)
        self.assertNotIn("C", index.similarities("lift repair"))

    def test_native_receipt_requires_completed_native_search(self):
        config = {"model": "grok-4.7", "from_date": "2026-11-01", "to_date": "2026-11-25",
                  "max_requests": 2, "max_turns": 1, "max_output_tokens": 512,
                  "stop_after_usd": "1.00",
                  "queries": [{"id": f"Q{i}", "lane": "need", "query": f"test query {i}"}
                              for i in (1, 2)]}
        manifest = plan(config)
        receipt = {**manifest, "approval_digest": digest(manifest),
                   "evidentiary_role": "DISCOVERY_SIGNAL",
                   "queries": [{"id": "Q1", "status": "CITATIONS_RETURNED",
                                "counts": {"x_search_calls": 1}},
                               {"id": "Q2", "status": "NO_NATIVE_SEARCH",
                                "counts": {"x_search_calls": 0}}],
                   "results": [{"post_id": str(i), "source_ref": f"https://x.com/i/web/status/{i}",
                                "inspection_status": "NOT_INSPECTED",
                                "evidentiary_role": "DISCOVERY_SIGNAL", "matches": [f"Q{i}"]}
                               for i in (1, 2)]}
        self.assertEqual(list(post_links(receipt)), ["https://x.com/i/web/status/1"])
        with self.assertRaises(ValueError):
            list(post_links(dict(receipt, approval_digest="different")))

    def test_duplicate_retreats_to_an_untried_path(self):
        provider = TrialProvider()
        routes = [QueryRoute(term) for term in ("first", "second", "third")]
        routes.append(QueryRoute("analog", path="ADVANCED_ANALOG"))
        result = run_discovery(routes, [provider], max_calls=3)
        self.assertEqual(provider.queries, ["first", "second", "analog"])
        queue = inspection_queue(result, 2, 1, 12)
        self.assertEqual(len(queue), 1)
        self.assertEqual(queue[0]["original_ref"], "https://example.com/public-record")
        self.assertFalse(result["leads"][0]["outward_citation_allowed"])

    def test_decision_critical_gap_reopens_public_record_and_discussion(self):
        issue = "https://github.com/team/app/issues/3"
        private = "https://github.com/private/app/issues/5"
        evidence = [{"evidence_id": "E1", "source_id": "SRC1"},
                    {"evidence_id": "E2", "source_id": "SRC2"}]
        sources = [{"source_id": "SRC1", "url": issue, "outward_citation_allowed": True},
                   {"source_id": "SRC2", "url": private, "outward_citation_allowed": False}]
        questions = [{
            "observability_id": "O1", "decision_critical": True, "resolution": "OPEN",
            "status": "PARTIALLY_OBSERVABLE", "question": "Were scoped approvals in place?",
            "evidence_refs": ["E1", "E2"], "next_observation": {
                "route": "INTERVIEW", "observation": "Ask for the approval rule on one incident.",
                "permission": "Ask the operator first.",
            },
        }, {
            "observability_id": "O2", "decision_critical": True, "resolution": "FIELDWORK_REFERRAL",
            "status": "NOT_OBSERVABLE", "question": "What private decision was made?",
            "evidence_refs": ["E2"],
        }]
        moves = followup_actions(questions, evidence, sources)
        self.assertEqual(moves[0]["public_originals"], [{"url": issue, "source_id": "SRC1"}])
        self.assertEqual(moves[0]["smallest_observation"]["permission"], "Ask the operator first.")
        self.assertEqual(moves[1]["next_action"], "PLAN_PERMISSIONED_OBSERVATION")

        def respond(url, **kwargs):
            requests.append(url)
            if url.endswith("/comments"):
                return [{"html_url": issue + "#issuecomment-1", "body": "I enabled scoped approvals."}]
            return {"html_url": issue, "title": "Shared rule", "body": "I found another constraint."}

        requests = []
        with TemporaryDirectory() as temp, patch("run_research.recommend", return_value={
            "evidence_followups": moves,
        }), patch("social_providers.request_json", side_effect=respond):
            root = Path(temp)
            args = Namespace(workspace=root, question="O1", related_url=[], allow_public_search=False, resume=False)
            with redirect_stdout(StringIO()) as preview:
                followup(args)
            self.assertEqual(json.loads(preview.getvalue())["lookup_status"], "PREVIEW")
            self.assertEqual(requests, [])
            args.allow_public_search = True
            with redirect_stdout(StringIO()) as output:
                followup(args)
            report = json.loads(output.getvalue())
            self.assertEqual(report["evidence_role"], "DISCOVERY_SIGNAL")
            self.assertEqual(requests, ["https://api.github.com/repos/team/app/issues/3",
                                        "https://api.github.com/repos/team/app/issues/3/comments"])
            self.assertTrue((root / report["checkpoint"]).exists())
            self.assertFalse((root / "evidence.json").exists())
            args.question = "O2"
            args.related_url = [issue]
            with self.assertRaises(ValueError):
                followup(args)


if __name__ == "__main__":
    unittest.main()
