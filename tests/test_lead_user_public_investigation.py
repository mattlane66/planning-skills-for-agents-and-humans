from argparse import Namespace
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from public_investigation import original_routes
from run_research import investigate
from social_providers import GitHub
from social_research import ProviderUnavailable


class PublicInvestigationTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "study"
        self.base = [sys.executable, str(SCRIPTS / "run_research.py"), "--workspace", str(self.root)]
        subprocess.run(self.base + ["start", "--situation", "Bicycle repair workers improvise lifts.",
                                    "--decision", "A private product decision is pending."],
                       check=True, capture_output=True)
        self.args = Namespace(workspace=self.root, plan=None, provider=["github"], preview=False,
                              allow_public_search=True, resume=False, max_calls=3, max_results=24,
                              per_call=6, inspection_budget=3, audit_count=1, seed=1, local_corpus=None)

    def test_executes_original_lookup_and_can_resume_without_new_requests(self):
        original = "https://github.com/example/bikes/issues/17"
        calls = []

        def respond(url, **_):
            calls.append(url)
            row = {"html_url": original, "title": "Repair workflow",
                   "body": "I built a workaround for a crowded workspace."}
            if url.endswith("/search/issues"):
                return {"items": [row]}
            if url.endswith("/comments"):
                return [{"html_url": original + "#issuecomment-1", "body": "We switched to a simpler lift."}]
            return row

        with patch("social_providers.request_json", side_effect=respond), patch("builtins.print") as output:
            investigate(self.args)
            summary = json.loads(output.call_args.args[0])
            self.assertEqual(summary["stop_reason"], "REVIEW_ORIGINALS")
            self.assertEqual([s["operation_status"] for s in summary["operations"]], ["EXECUTED"] * 3)
            self.assertEqual(calls[-2:], ["https://api.github.com/repos/example/bikes/issues/17",
                                         "https://api.github.com/repos/example/bikes/issues/17/comments"])
            self.assertEqual(json.loads((self.root / "evidence.json").read_text()), [])
            before = list(calls)
            self.args.resume = True
            investigate(self.args)
            self.assertEqual(calls, before)
            self.args.max_calls = 4
            with self.assertRaises(ValueError):
                investigate(self.args)
            receipt = self.root / "public-investigation" / "discovery.json"
            receipt.write_text("{}", encoding="utf-8")
            self.args.max_calls = 3
            with self.assertRaises(ValueError):
                investigate(self.args)

    def test_preview_and_provider_failure_preserve_evidence_boundary(self):
        self.args.preview = True
        with patch("social_providers.request_json", side_effect=ProviderUnavailable("RATE_LIMIT")) as provider:
            with patch("builtins.print") as output:
                investigate(self.args)
                preview = output.call_args.args[0]
                self.assertNotIn("private product decision", preview.lower())
                provider.assert_not_called()
                self.assertFalse((self.root / "public-investigation").exists())
                self.args.preview = False
                self.args.allow_public_search = False
                with self.assertRaises(ValueError):
                    investigate(self.args)
                self.args.allow_public_search = True
                investigate(self.args)
                result = json.loads(output.call_args.args[0])
                self.assertEqual(result["stop_reason"], "NO_SUPPORTED_ORIGINALS")
                self.assertEqual(result["operations"][0]["operation_status"], "ATTEMPTED_WITHOUT_COMPLETION")
                self.assertEqual(result["operations"][0]["provider_statuses"], ["RATE_LIMIT"])
                self.assertEqual(result["operations"][-1]["operation_status"], "SKIPPED")

    def test_exact_original_routes_preserve_comments_and_reject_other_hosts(self):
        issue = "https://github.com/example/bikes/issues/17"
        rows = [
            {"source_refs": [issue + "#issuecomment-1"], "original_ref": "https://example.com/redirect", "lane": "audit"},
            {"source_refs": [issue], "original_ref": issue, "lane": "relevance"},
            {"source_refs": [], "original_ref": "https://other.example.com/other", "lane": "audit"},
        ]
        self.assertEqual([route.query for route in original_routes(rows, [])],
                         ["record:" + issue + "#issuecomment-1", "thread:" + issue,
                          "record:" + issue])


    def test_exact_issue_comment_must_match_requested_original(self):
        issue = "https://github.com/example/bikes/issues/17"
        comment = issue + "#issuecomment-1"
        with patch("social_providers.request_json", return_value={"html_url": comment}) as fetch:
            result = GitHub().search("record:" + comment, 1)
            self.assertEqual([(row.primary_url, row.thread_url) for row in result], [(comment, issue)])
            self.assertTrue(fetch.call_args.args[0].endswith("/issues/comments/1"))
            fetch.return_value = {"html_url": issue + "0#issuecomment-1"}
            self.assertEqual(GitHub().search("record:" + comment, 1), [])

    def test_hacker_news_comment_traverses_its_story(self):
        comment = "https://news.ycombinator.com/item?id=101"
        story = "https://news.ycombinator.com/item?id=100"
        queue = [{"source_refs": [comment], "original_ref": comment, "lane": "audit"}]
        leads = [{"primary_url": comment, "thread_urls": [story]}]
        self.assertEqual([route.query for route in original_routes(queue, [], leads)],
                         ["record:" + comment, "thread:" + story])
