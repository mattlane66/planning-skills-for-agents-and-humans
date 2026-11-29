from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

SCRIPTS = Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import social_providers as providers
import provider_http
import screen_discovery
from social_research import ProviderFailure, ProviderUnavailable, QueryRoute, SearchHit, run_discovery


def approved_jev(excerpt, context="notebook continuity"):
    corpus = {"context": context, "items": [{"source_ref": "R1", "original_ref": "R1", "platform": "test",
                                               "excerpt": excerpt, "permission": "PUBLIC_APPROVED"}]}
    approval = screen_discovery.digest(screen_discovery.plan(corpus, "jev-1.14.0", 1))
    return providers.Jev(corpus, approval, max_calls=1)


def jev_receipt():
    return {"model": "jev-1.14.0", "usage": {"input_tokens": 93},
            "answers": {key: {"type": "noul", "noul": .65} for key in screen_discovery.QUESTIONS}}


def native_receipt(urls, ticks=20):
    return {"status": "completed", "output": [], "citations": urls,
            "usage": {"cost_in_usd_ticks": ticks, "server_side_tool_usage_details": {
                "x_search_calls": 1, "x_posts_fetched": len(urls), "x_users_fetched": 0,
            }}}


class SocialProviderTests(unittest.TestCase):
    def test_github_is_anonymous_even_if_a_token_exists(self):
        payload = {"items": [{"html_url": "https://github.com/jupyterlab/jupyterlab/issues/1",
                             "title": "Jupyter Lab", "body": "We wrote a workaround to stop losing work",
                             "created_at": "2026-01-01T11:00:00Z"}]}
        with patch.dict(os.environ, {"GITHUB_TOKEN": "unused"}), patch.object(providers, "request_json", return_value=payload) as request:
            hit, = providers.GitHub().search("repo:jupyterlab/jupyterlab", 1)
        self.assertNotIn("token", request.call_args.kwargs)
        self.assertEqual(hit.published_at, "2026-01-01T11:00:00Z")
        self.assertEqual(hit.retrieval_kind, "issue_search")

    def test_github_and_reddit_thread_receipts(self):
        comment = {"html_url": "https://github.com/org/repo/issues/1#issuecomment-21", "body": "I wrote a patch"}
        with patch.object(providers, "request_json", return_value=[comment]) as request:
            hit, = providers.GitHub().search("thread:https://github.com/org/repo/issues/1", 2)
            self.assertIn("/issues/1/comments", request.call_args.args[0])
        self.assertEqual(hit.thread_url, "https://github.com/org/repo/issues/1")
        listing = {"data": {"children": [{"kind": "t1", "data": {
            "body": "I stopped using it", "permalink": "/r/work/comments/abc/topic/def/", "created_utc": 1234,
        }}]}}
        parent = {"data": {"children": [{"kind": "t3", "data": {"subreddit_type": "public"}}]}}
        with patch.dict(os.environ, {"REDDIT_ACCESS_TOKEN": "fixture-key"}), patch.object(
            providers, "request_json", return_value=[parent, listing]
        ) as request:
            hit, = providers.Reddit().search("thread:https://www.reddit.com/comments/abc", 2)
            self.assertTrue(request.call_args.args[0].endswith("/comments/abc"))
        self.assertEqual(hit.published_at, datetime.fromtimestamp(1234, tz=timezone.utc).isoformat())

    def test_youtube_metadata_and_hacker_news_thread_ids(self):
        with patch.dict(os.environ, {"YOUTUBE_API_KEY": "fixture-key"}), patch.object(providers, "request_json", return_value={
            "items": [{"id": {"videoId": "QMWPxAv9kBw"}, "snippet": {"description": "We built a workaround"}}]
        }) as request:
            hit, = providers.YouTube().search("jupyter", 1)
        self.assertNotIn("key", request.call_args.kwargs["params"])
        self.assertEqual(hit.primary_url, "https://www.youtube.com/watch?v=QMWPxAv9kBw")
        with patch.object(providers, "request_json", return_value={"hits": [
            {"objectID": "1234", "comment_text": "We stopped using it"},
        ]}) as request:
            hit, = providers.HackerNews().search("thread:https://news.ycombinator.com/item?id=123", 1)
        self.assertEqual(request.call_args.kwargs["params"]["tags"], "comment,story_123")
        self.assertEqual(hit.primary_url, "https://news.ycombinator.com/item?id=1234")

    def test_x_requires_native_trace_and_excludes_generated_text(self):
        response = native_receipt(["https://twitter.com/operator/status/12345", "https://irrelevant.example.com/a"])
        with patch.dict(os.environ, {"XAI_API_KEY": "fixture-key"}), patch.object(
            providers, "request_json", return_value=response,
        ) as request:
            adapter = providers.XSearch(max_ticks=15)
            with self.assertRaises(ProviderFailure):
                adapter.search("thread:https://x.com/operator/status/12345?auth=do-not-forward", 2)
            request.assert_not_called()
            hit, = adapter.search("thread:https://x.com/operator/status/12345", 2)
            self.assertEqual(request.call_args.kwargs["body"]["tools"][0]["type"], "x_search")
            self.assertEqual(adapter.last_usage["x_search_calls"], 1)
            with self.assertRaises(ProviderUnavailable):
                adapter.search("keyword:Jupyter", 2)
        self.assertEqual(hit.snippet, "")
        self.assertEqual(hit.primary_url, "https://x.com/i/web/status/12345")

        with patch.dict(os.environ, {"XAI_API_KEY": "fixture-key"}), patch.object(
            providers, "request_json", return_value={"citations": response["citations"]},
        ), self.assertRaises(ProviderFailure):
            providers.XSearch().search("user:Jupyter", 2)

    def test_jev_typesafe_choice_is_preserved_as_provisional(self):
        class Source:
            name = "fixture"
            def search(self, query, limit):
                return [SearchHit("https://example.com/post/1", "Fixture", "We lost work and built a workaround.")]

        typed = jev_receipt()
        with patch.dict(os.environ, {"TYPESAFE_API_KEY": "fixture-key"}), patch.object(
            providers, "request_json", return_value=typed,
        ) as request:
            result = run_discovery([QueryRoute("notebook workaround")], [Source()],
                                   classifier=approved_jev("We lost work and built a workaround.", "notebooks"), jev=True)
        self.assertEqual(request.call_args.args[0], "https://api.typesafe.ai/v1/systemone")
        self.assertEqual(request.call_args.kwargs["body"]["state"]["research_context"], "notebooks")
        label = result["leads"][0]["jev"]
        self.assertEqual(label["status"], "COMPLETED")
        self.assertEqual(label["scores"]["workaround"], .65)
        self.assertEqual(set(label["scores"]), set(screen_discovery.QUESTIONS))
        self.assertTrue(label["provisional"])
        self.assertTrue(result["leads"][0]["primary_inspection_required"])

    def test_native_x_and_authorized_original_post_can_feed_jev(self):
        x = native_receipt(["https://x.com/operator/status/12345", "https://x.com/other/status/67890"])
        lookup = {"data": [
            {"id": "12345", "author_id": "1", "text": "We built a log workaround.", "created_at": "2026-11-01T00:00:00Z"},
            {"id": "67890", "author_id": "2", "text": "Protected author's text."},
        ], "includes": {"users": [{"id": "1", "protected": False}, {"id": "2", "protected": True}]}}
        typed = jev_receipt()
        keys = {"XAI_API_KEY": "fixture-grok", "X_API_BEARER_TOKEN": "fixture-x", "TYPESAFE_API_KEY": "fixture-jev"}
        with patch.dict(os.environ, keys), patch.object(providers, "request_json", side_effect=[x, lookup, typed]) as request:
            result = run_discovery([QueryRoute("keyword:notebook recovery")], [providers.XSearch(max_lookups=1)],
                                   classifier=approved_jev("We built a log workaround."), jev=True)
        self.assertEqual(result["attempts"][0]["usage"]["x_lookup_calls"], 1)
        self.assertEqual(result["classifications_attempted"], 1)
        self.assertIn("We built a log workaround.", str(request.call_args.kwargs["body"]))
        self.assertNotIn("Protected author's text", str(request.call_args.kwargs["body"]))
        self.assertNotIn("We built a log workaround.", json.dumps(result))
        self.assertEqual(result["leads"][0]["published_at"], "2026-11-01T00:00:00Z")

    def test_http_429_never_retries_or_echoes_response(self):
        headers = {"Retry-After": "80"}
        with patch.object(provider_http, "build_opener") as opener:
            opener.return_value.open.side_effect = HTTPError("https://example.com/", 429, "private",
                                                             headers, BytesIO(b"secret"))
            with self.assertRaises(ProviderUnavailable) as err:
                providers.request_json("https://example.com/", token="secret")
        self.assertEqual(str(err.exception), "RATE_LIMIT")
        self.assertEqual(opener.return_value.open.call_count, 1)

    def test_private_subreddit_and_unlisted_video_never_return_comments(self):
        parent = {"data": {"children": [{"kind": "t3", "data": {"subreddit_type": "private"}}]}}
        with patch.dict(os.environ, {"REDDIT_ACCESS_TOKEN": "fixture-key"}), patch.object(
            providers, "request_json", return_value=[parent, {"data": {"children": []}}]
        ):
            self.assertEqual(providers.Reddit().search("thread:https://www.reddit.com/comments/abc", 2), [])
        video = "QMWPxAv9kBw"
        with patch.dict(os.environ, {"YOUTUBE_API_KEY": "fixture-key"}), patch.object(
            providers, "request_json", return_value={"items": [{"id": video, "status": {"privacyStatus": "unlisted"}}]},
        ) as request:
            self.assertEqual(providers.YouTube().search(f"thread:https://www.youtube.com/watch?v={video}", 2), [])
            self.assertTrue(request.call_args.args[0].endswith("/videos"))
            self.assertEqual(request.call_count, 1)

    def test_thread_uses_its_platform_without_charging_incompatible_adapters(self):
        with patch.object(providers, "request_json", return_value={"hits": [{"objectID": "1234"}]}) as request:
            result = run_discovery(
                [QueryRoute("thread:https://news.ycombinator.com/item?id=123")],
                [providers.GitHub(), providers.HackerNews()], max_calls=1,
            )
        self.assertEqual(result["stop_reason"], "COMPLETE")
        self.assertEqual(result["attempts"][0]["provider"], "hacker-news")
        self.assertIn("hn.algolia.com", request.call_args.args[0])

    def test_resume_preserves_paid_x_spend_from_checkpoint(self):
        routes = [QueryRoute("keyword:one"), QueryRoute("keyword:two")]
        response = native_receipt(["https://x.com/operator/status/12345"], ticks=80)
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"XAI_API_KEY": "fixture-key"}), patch.object(
            providers, "request_json", return_value=response,
        ) as request:
            path = Path(folder) / "checkpoint.json"
            run_discovery(routes, [providers.XSearch(max_ticks=80)], max_calls=1, checkpoint=path)
            result = run_discovery(routes, [providers.XSearch(max_ticks=80)], max_calls=2, checkpoint=path, resume=True)
        request.assert_called_once()
        self.assertEqual(result["attempts"][-1]["status"], "BUDGET_EXHAUSTED")

    def test_imported_cli_keeps_a_separate_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "plan.json").write_text(json.dumps({"problem": "notebook continuity",
                                                        "routes": [{"query": "notebook continuity"}]}))
            (root / "import.json").write_text(json.dumps([{
                "primary_url": "https://example.com/post/1", "platform": "Forum",
                "snippet": "Notebook continuity was a problem. We built a fix.", "public": True,
            }]))
            output = subprocess.run([sys.executable, str(SCRIPTS / "run_social_discovery.py"),
                                     "--plan", str(root / "plan.json"), "--provider", "imported",
                                     "--import-file", str(root / "import.json"), "--checkpoint", str(root / "check.json")],
                                    capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(output.stdout)["discovery_leads"], 1)
            self.assertNotIn("We built a fix", (root / "check.json").read_text())

    @unittest.skipUnless(os.getenv("LUR_LIVE_PUBLIC_SOCIAL") == "1", "opt-in public API smoke")
    def test_live_public_github_and_hacker_news(self):
        gh = providers.GitHub().search("thread:https://github.com/jupyterlab/jupyter-collaboration/issues/627", 2)
        hn = providers.HackerNews().search("jupyter notebook", 2)
        self.assertTrue(gh and hn)
        self.assertTrue(all(hit.primary_url for hit in [*gh, *hn]))

    @unittest.skipUnless(os.getenv("LUR_LIVE_X") == "1" and os.getenv("XAI_API_KEY"), "requires opted-in X credential")
    def test_live_authenticated_native_x(self):
        search = providers.XSearch(max_ticks=100_000_000)
        hits = search.search("keyword:Jupyter notebook", 2)
        self.assertTrue(hits)
        self.assertGreater(search.last_usage["x_search_calls"], 0)

    @unittest.skipUnless(os.getenv("LUR_LIVE_JEV") == "1" and os.getenv("TYPESAFE_API_KEY"), "requires opted-in TypeSafe credential")
    def test_live_authenticated_jev(self):
        text = "We kept losing notebook output after a drop, so we wrote a separate log."
        prediction = approved_jev(text)(SearchHit("", "Fixture", text))
        self.assertEqual(set(prediction["scores"]), set(screen_discovery.QUESTIONS))

    @unittest.skipUnless(os.getenv("LUR_LIVE_X_JEV") == "1" and all(
        os.getenv(key) for key in ("XAI_API_KEY", "X_API_BEARER_TOKEN", "TYPESAFE_API_KEY", "LUR_APPROVED_JEV_CORPUS", "LUR_APPROVED_JEV_DIGEST")
    ), "requires separate opt-in retrieval and exact excerpt processing approval")
    def test_live_end_to_end_x_and_jev(self):
        corpus = json.loads(Path(os.environ["LUR_APPROVED_JEV_CORPUS"]).read_text(encoding="utf-8"))
        classifier = providers.Jev(corpus, os.environ["LUR_APPROVED_JEV_DIGEST"], max_calls=1)
        result = run_discovery([QueryRoute("keyword:Jupyter notebook")], [providers.XSearch(max_lookups=1)],
                               max_calls=1, per_call=6, jev=True, classifier=classifier,
                               max_classifications=1)
        self.assertEqual(result["attempts"][0]["usage"]["x_lookup_calls"], 1)
        self.assertTrue(any(lead["jev"]["status"] == "COMPLETED" for lead in result["leads"]))
