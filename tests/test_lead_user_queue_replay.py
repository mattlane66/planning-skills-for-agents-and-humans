import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "lead-user-research/scripts"),
                str(ROOT / "evals/lead-user-comparison")]
from queue_replay import assess, prepare
from rank_discovery import inspection_queue
from screen_discovery import QUESTIONS, queue, source_buckets
from social_research import QueryRoute, SearchHit, run_discovery


def item(url, *, value=0, platform="GitHub", kind="UNRESOLVED"):
    scores = dict.fromkeys(QUESTIONS, 0)
    scores["workaround"] = value
    return {"source_ref": url, "original_ref": url, "platform": platform,
            "source_kind": kind, "status": "SCORED", "scores": scores}


def buildmap():
    return json.loads((ROOT / "tests/fixtures/lead-user-queue/buildmap-open.json").read_text())


class QueueTests(unittest.TestCase):
    def test_buildmap_observed_catalog_saturation(self):
        case = buildmap()
        original = case["previous_queue"]
        result = inspection_queue(case, 10, 2, 5764)
        self.assertEqual(sum(bool(source_buckets(r["original_ref"])[1]) for r in original), 7)
        self.assertEqual(len(result), len(original))
        self.assertEqual(sum(r["lane"] == "low_rank_audit" for r in result), 2)
        self.assertLessEqual(sum(bool(source_buckets(r["original_ref"])[1]) for r in result), 2)
        self.assertLessEqual(sum("/awesome-agent-orchestrators/" in r["original_ref"] for r in result), 1)
        self.assertNotIn("early_exposure", [r["lane"] for r in result])
        self.assertNotIn("investment", [r["lane"] for r in result])

    def test_zero_scores_can_only_fill_explicit_fallbacks(self):
        rows = [item(f"https://github.com/team{i}/app/issues/1") for i in range(15)]
        result = queue(rows, 10, 2, 57)
        self.assertEqual({r["lane"] for r in result}, {"retrieval_fallback", "low_rank_audit"})
        self.assertEqual(len(result), 10)

    def test_analog_search_route_alone_does_not_qualify_a_source(self):
        class Provider:
            name = "public-fixture"

            def search(self, query, limit):
                return [SearchHit("https://example.com/record", "Forum", "I tested this.")]

        state = run_discovery([QueryRoute("different situation", path="ADVANCED_ANALOG")], [Provider()])
        self.assertEqual(inspection_queue(state, 1, 0, 9)[0]["lane"], "retrieval_fallback")

    def test_fallback_prefers_available_preview_without_claiming_a_signal(self):
        rows = [dict(item("https://github.com/one/app/issues/1"), status="NOT_SCREENED"),
                item("https://github.com/two/app/issues/2")]
        result = queue(rows, 1, 0, 12)
        self.assertEqual(result[0]["original_ref"], rows[1]["original_ref"])
        self.assertEqual(result[0]["lane"], "retrieval_fallback")

    def test_diversity_or_explicit_relaxation(self):
        same_repo = [item(f"https://github.com/team/app/issues/{i}", value=1) for i in range(1, 9)]
        other_repo = [item(f"https://github.com/other/app/issues/{i}", value=.5) for i in range(1, 4)]
        other_provider = [item(f"https://news.ycombinator.com/item?id={i}", value=.2,
                               platform="Hacker_News") for i in range(1, 7)]
        result = queue(same_repo + other_repo + other_provider, 10, 2, 353)
        team_refs = {row["original_ref"] for row in same_repo}
        github_refs = team_refs | {row["original_ref"] for row in other_repo}
        self.assertEqual(sum(row["original_ref"] in team_refs for row in result), 2)
        self.assertLessEqual(sum(row["original_ref"] in github_refs for row in result), 6)
        self.assertTrue(all("diversity_relaxed" not in r for r in result))
        thin = queue(same_repo, 8, 2, 353)
        self.assertEqual(len(thin), 8)
        self.assertTrue(any(r.get("diversity_relaxed") for r in thin))

    def test_exact_subject_links_pool_catalog_crossposts(self):
        class Provider:
            name = "public-fixture"

            def search(self, query, limit):
                return [
                    SearchHit(f"https://github.com/test/{name}/pull/5", "GitHub",
                              "Add the tool https://github.com/team/primary", title="Add tool")
                    for name in ("awesome-tools", "tool-registry")
                ]

        state = run_discovery([QueryRoute("public sample")], [Provider()])
        self.assertEqual(len(state["leads"]), 2)
        self.assertEqual(len({r["event_ref"] for r in state["leads"]}), 1)
        result = inspection_queue(state, 5, 1, 72)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["lane"], "proposal_context")
        self.assertEqual(len(result[0]["source_refs"]), 2)
        self.assertNotIn("Add the tool", json.dumps(state))

    def test_replay_review_is_blind_and_measures_partial_judgments(self):
        state = buildmap()
        packet, key = prepare({"cases": [{
            "case_id": "buildmap", "question": "Which observations change the decision?",
            "budget": 10, "audit_count": 2, "seed": 5764,
            "discovery": state, "previous_queue": state["previous_queue"],
        }]})
        self.assertEqual(set(packet["cases"][0]["records"][0]), {"review_id", "original_url"})
        audit = key["cases"]["buildmap"]["queues"]["previous"][0]["review_id"]
        judgments = [{"review_id": audit, "reported_episode": "YES",
                      "decision_changing": "YES", "rare": True, "episode_ref": "shared-hook",
                      "source_locator": "Issue body"}]
        reviewers = [{"reviewer_id": f"Reviewer{i}", "kind": "HUMAN", "judgments": judgments}
                     for i in (1, 2)]
        report = assess(packet, key, {"reviewers": reviewers})
        previous = report["cases"]["buildmap"]["systems"]["previous"]
        self.assertEqual(previous["two_agreeing_human_reviews"], 1)
        self.assertEqual(previous["unknown_decision_value"], 9)
        self.assertEqual(previous["known_distinct_decision_changing_episodes"], 1)
        self.assertEqual(previous["known_rare_episodes_in_audit"], ["shared-hook"])
        packet["cases"][0]["decision_question"] = "Changed"
        with self.assertRaises(ValueError):
            assess(packet, key, {"reviewers": reviewers})
