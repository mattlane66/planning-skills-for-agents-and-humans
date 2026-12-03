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

from adaptive_public import code_hit, scoped_queue, terms
from public_investigation import original_routes
from run_research import investigate
from social_providers import GitHub
from social_research import ProviderUnavailable, QueryRoute, SearchHit, run_discovery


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
            review_basis = json.loads(subprocess.run(self.base + ["review-public"], check=True, capture_output=True, text=True).stdout)
            self.assertEqual([row["source_ref"] for row in review_basis["originals"]], [original])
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

    def test_adaptive_reopens_and_repairs_scope_within_caps(self):
        self.args.adaptive = True
        self.args.inspection_budget = 4
        self.args.max_calls = 3
        self.args.plan = self.root / "plan.json"
        self.args.plan.write_text(json.dumps({
            "problem": "Bicycle repair workers improvise lifts.",
            "routes": [
                {"query": "bicycle repair lifts"},
                {"query": "bicycle repair alternative", "purpose": "REFUTATION"},
                {"query": "crowded bicycle repair lifts"},
                {"query": "constrained bicycle lifts workaround"},
            ],
        }))
        off = "https://github.com/example/aviary/issues/1"
        counter = "https://github.com/example/bikes/issues/2"
        scoped = "https://github.com/other/bikes/issues/3"
        records = {url: {"html_url": url, "body": body} for url, body in (
            (off, "We built an aviary when the old cage failed."),
            (counter, "A folding bicycle repair lift already works in my stall."),
            (scoped, "We built a mechanical lift to repair bicycles in our shop."),
        )}
        queries = {"bicycle repair lifts": off, "bicycle repair alternative": counter,
                   "constrained bicycle lifts workaround": scoped}
        calls = []

        def respond(url, **options):
            query = options.get("params", {}).get("q")
            calls.append(query or url)
            if query:
                return {"items": [records[queries[query]]]}
            if url.endswith("/comments"):
                return []
            return next(row for ref, row in records.items()
                        if url.endswith(ref.removeprefix("https://github.com/")))

        with patch("social_providers.request_json", side_effect=respond), patch("builtins.print") as output:
            investigate(self.args)
            value = json.loads(output.call_args.args[0])
            self.assertEqual(value["stop_reason"], "REVIEW_PROVISIONAL_ORIGINALS")
            route = next(row for row in value["operations"] if row["method"] == "adaptive-route-selection")
            self.assertEqual(route["selection_reason"], "LOW_TOPIC_COVERAGE")
            self.assertEqual(route["output"][:2],
                             ["bicycle repair alternative", "constrained bicycle lifts workaround"])
            self.assertEqual(value["reassessment"]["counterexample_cue_refs"], [counter])
            self.assertEqual(value["reassessment"]["distinct_candidate_origins"], 2)
            self.assertEqual(json.loads((self.root / "evidence.json").read_text()), [])
            self.assertFalse(any("private product decision" in call.lower() for call in calls))
            self.assertEqual(sum(not c.startswith("https://") for c in calls), 3)
            before = list(calls)
            self.args.resume = True
            investigate(self.args)
            self.assertEqual(json.loads(output.call_args.args[0]), value)
            self.assertEqual(calls, before)
            basis = json.loads(subprocess.run(self.base + ["review-public"], check=True, capture_output=True, text=True).stdout)
            self.assertIn(counter, [row["source_ref"] for row in basis["originals"]])
            request = {"basis_sha256": basis["basis_sha256"], "question": "When does the lift already work?",
                       "hypothesis": "A new lift is necessary", "reviewer_kind": "MODEL",
                       "rows": [{"source_ref": counter, "stance": "CONTRADICTS", "observed_episode": True,
                                 "reason": "Synthetic fixture reports an alternative that already works.",
                                 "locator": "issue body", "content_sha256": "sha256:" + "a" * 64,
                                 "decision_implication": "Reassess the proposed need."}]}
            packet = self.root / "review-request.json"
            packet.write_text(json.dumps(request), encoding="utf-8")
            command = self.base + ["review-public", "--request", str(packet), "--review-id", "RV1"]
            reviewed = json.loads(subprocess.run(command, check=True, capture_output=True, text=True).stdout)
            self.assertEqual(reviewed["next_move"], "REASSESS_HYPOTHESIS")
            self.assertFalse(reviewed["grade_promotion"] or reviewed["human_approval"])
            self.assertEqual(reviewed["basis"], basis)
            self.assertEqual(json.loads((self.root / "public-investigation/review-RV1.json").read_text()), reviewed)
            self.assertEqual(json.loads((self.root / "evidence.json").read_text()), [])
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            decision = self.root / "decision.json"
            old = decision.read_text()
            updated = json.loads(old)
            updated["domain"] += " Revised scope."
            decision.write_text(json.dumps(updated))
            stale = self.base + ["review-public", "--request", str(packet), "--review-id", "RV2"]
            self.assertNotEqual(subprocess.run(stale, capture_output=True).returncode, 0)
            self.assertFalse((self.root / "public-investigation/review-RV2.json").exists())
            decision.write_text(old)
            summary_path = self.root / "public-investigation/summary.json"
            saved_summary = summary_path.read_text()
            altered = json.loads(saved_summary)
            altered["operations"] = [s for s in altered["operations"] if s["method"] != "initial-originals"]
            summary_path.write_text(json.dumps(altered))
            self.assertNotEqual(subprocess.run(self.base + ["review-public"], capture_output=True).returncode, 0)
            summary_path.write_text(saved_summary)
            sidecar = self.root / "public-investigation/initial-originals-observations.json"
            sidecar.write_text("{}")
            self.assertNotEqual(subprocess.run(self.base + ["review-public"], capture_output=True).returncode, 0)
            with self.assertRaisesRegex(ValueError, "observations differ"):
                investigate(self.args)

    def test_scope_and_title_only_boundaries(self):
        url = "https://news.ycombinator.com/item?id=101"
        scope = terms("volunteer captioners synchronize live meeting transcripts speaker names audio delays")
        audio = SearchHit(url, "hn", snippet="Audio delay and speaker names in a music synthesizer.")
        self.assertFalse(code_hit(audio, "record:" + url, scope, [], {})["topic_cue"])
        title = "Volunteer captioners synchronize live meeting transcripts"
        linked = SearchHit(url, "hn", title, title=title, original_url="https://example.com/article")
        self.assertEqual(code_hit(linked, "record:" + url, scope, [], {})["reading"], "LINKED_RECORD_METADATA")
        story = "https://news.ycombinator.com/item?id=100"
        self.assertEqual(code_hit(audio, "record:" + url, scope, [], {url: story})["origin_ref"], story)

    def test_scoped_queue_reserves_refutation_slot(self):
        ordinary = "https://github.com/example/bikes/issues/1"
        counter = "https://github.com/example/bikes/issues/2"
        rows = [{"primary_url": ref, "platform": "github", "original_urls": [],
                 "thread_urls": [], "screening": {"signals": []}, "jev": {"status": "NOT_REQUESTED"}}
                for ref in (ordinary, counter)]
        observations = {ref: {"topic_cue": True, "origin_ref": ref} for ref in (ordinary, counter)}
        selected = scoped_queue({"leads": rows}, observations, 1, 0, 0, set(), lambda _: True, {counter})
        self.assertEqual(selected[0]["lane"], "adaptive_refutation")
        self.assertEqual(selected[0]["source_refs"], [counter])

    def test_resume_carries_unavailable_provider_state_when_requested(self):
        checkpoint = self.root / "interrupted-discovery.json"
        calls = []

        class FakeProvider:
            def __init__(self, name, error):
                self.name = name
                self.error = error

            def search(self, query, limit):
                calls.append((self.name, query))
                raise self.error

        routes = [QueryRoute("repair"), QueryRoute("alternative", purpose="REFUTATION")]
        providers = [FakeProvider("limited", ProviderUnavailable("RATE_LIMIT")),
                     FakeProvider("fallback", KeyboardInterrupt())]
        with self.assertRaises(KeyboardInterrupt):
            run_discovery(routes, providers, checkpoint=checkpoint, retain_unavailable=True)
        providers[1].search = lambda *_: []
        state = run_discovery(routes, providers, checkpoint=checkpoint, resume=True, retain_unavailable=True)
        self.assertEqual(calls, [("limited", "repair"), ("fallback", "repair")])
        self.assertEqual([attempt["status"] for attempt in state["attempts"]],
                         ["RATE_LIMIT", "INTERRUPTED", "EMPTY"])

    def test_adaptive_unavailable_provider_is_not_retried(self):
        self.args.adaptive = True
        with patch("social_providers.request_json", side_effect=ProviderUnavailable("RATE_LIMIT")) as provider:
            with patch("builtins.print") as output:
                investigate(self.args)
                value = json.loads(output.call_args.args[0])
        self.assertEqual(value["stop_reason"], "INSUFFICIENT_PROVISIONAL_COVERAGE")
        self.assertEqual(value["reassessment"]["unavailable_providers"], ["github"])
        self.assertFalse(value["reassessment"]["refutation_route_returned_leads"])
        provider.assert_called_once()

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
