"""Review-driven continuation must use the existing public runner, not a second research engine."""
from argparse import Namespace
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from run_research import investigate
from public_review import run_review

A = "https://github.com/example/bikes/issues/17"
B = "https://github.com/example/bikes/issues/18"


class ContinuationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "study"
        subprocess.run([sys.executable, str(SCRIPTS / "run_research.py"), "--workspace", str(self.root),
                        "start", "--situation", "Bicycle repair workers improvise lifts.",
                        "--decision", "Can a smaller lift help?"], check=True, capture_output=True)
        self.args = Namespace(workspace=self.root, plan=None, provider=["github"], preview=False,
                              allow_public_search=True, resume=False, max_calls=2, max_results=12,
                              per_call=6, inspection_budget=2, audit_count=1, seed=1, local_corpus=None,
                              research_round=1, after_review=None, revised_hypothesis=None,
                              approve_plan_digest=None)
        self.calls = []
        self.original = A

    def respond(self, url, **kwargs):
        self.calls.append(url)
        row = {"html_url": self.original, "title": "Bicycle repair lifts",
               "body": "I made a smaller lift and used it for repairs."}
        if url.endswith("/search/issues"):
            return {"items": [row]}
        if url.endswith("/comments"):
            return []
        return row

    def run_investigation(self):
        with redirect_stdout(StringIO()) as output:
            investigate(self.args)
        return json.loads(output.getvalue())

    def review(self, stance):
        basis = run_review(self.root)
        request = {"basis_sha256": basis["basis_sha256"], "question": "Does the smaller lift help?",
                   "hypothesis": "Smaller lifts are necessary", "reviewer_kind": "MODEL",
                   "rows": [{"source_ref": A, "stance": stance, "observed_episode": True,
                             "reason": "Synthetic observed-use fixture", "locator": "issue body",
                             "content_sha256": "sha256:" + "a" * 64,
                             "decision_implication": "Reconsider necessity"}]}
        path = self.root / "review-input.json"
        path.write_text(json.dumps(request))
        return run_review(self.root, path, "RV1")

    def prepare(self, purpose="REFUTATION"):
        self.args.research_round = 2
        self.args.after_review = "RV1"
        self.args.plan = self.root / "next-plan.json"
        self.args.plan.write_text(json.dumps({"problem": "Bicycle repair",
                            "routes": [{"query": "bicycle repair existing full size lift",
                                        "purpose": purpose}]}))
        self.args.preview = True

    def test_refutation_preview_approval_execution_resume_and_review(self):
        with patch("social_providers.request_json", side_effect=self.respond):
            self.run_investigation()
            self.assertEqual(self.review("SUPPORTS")["next_move"], "SEEK_CONTEXTUAL_REFUTATION")
            basis_before_resume = run_review(self.root)
            self.args.resume = True
            self.run_investigation()
            self.args.resume = False
            self.assertEqual(run_review(self.root), basis_before_resume)
            first = (self.root / "public-investigation" / "summary.json").read_bytes()
            evidence = (self.root / "evidence.json").read_bytes()
            self.prepare("NEED_SOLUTION")
            with self.assertRaises(ValueError):
                self.run_investigation()
            self.prepare()
            before = len(self.calls)
            preview = self.run_investigation()
            self.assertEqual(preview["plan"]["continuation"]["next_move"], "SEEK_CONTEXTUAL_REFUTATION")
            self.assertEqual(len(self.calls), before)
            self.args.preview = False
            with self.assertRaises(ValueError):
                self.run_investigation()
            self.assertEqual(len(self.calls), before)
            self.args.approve_plan_digest = preview["approval_digest"]
            self.original = B
            result = self.run_investigation()
            self.assertEqual(result["stop_reason"], "REVIEW_ORIGINALS")
            basis2 = run_review(self.root, number=2)
            self.assertEqual([x["source_ref"] for x in basis2["originals"]], [B])
            request = {"basis_sha256": basis2["basis_sha256"], "question": "Unrelated question?",
                       "hypothesis": "Smaller lifts are necessary", "reviewer_kind": "MODEL", "rows": []}
            review_path = self.root / "review-input2.json"
            review_path.write_text(json.dumps(request))
            with self.assertRaises(ValueError):
                run_review(self.root, review_path, "RV2", number=2)
            request["question"] = "Does the smaller lift help?"
            review_path.write_text(json.dumps(request))
            second_review = run_review(self.root, review_path, "RV2", number=2)
            self.assertEqual(second_review["next_move"], "REVIEW_REMAINING_ORIGINALS")
            self.assertEqual((self.root / "public-investigation" / "summary.json").read_bytes(), first)
            self.assertEqual((self.root / "evidence.json").read_bytes(), evidence)
            after = len(self.calls)
            self.args.resume = True
            self.run_investigation()
            self.assertEqual(len(self.calls), after)
            self.assertEqual(run_review(self.root, number=2), basis2)
            self.args.research_round = 3
            self.args.after_review = "RV2"
            self.args.preview = True
            self.args.resume = False
            with self.assertRaises(ValueError):
                self.run_investigation()

    def test_contradiction_requires_revision_and_rejects_stale_basis(self):
        with patch("social_providers.request_json", side_effect=self.respond):
            self.run_investigation()
            self.review("CONTRADICTS")
            self.prepare()
            with self.assertRaises(ValueError):
                self.run_investigation()
            self.args.revised_hypothesis = "Smaller lifts are necessary"
            with self.assertRaises(ValueError):
                self.run_investigation()
            self.args.revised_hypothesis = "Workspace constraints may favor smaller lifts"
            preview = self.run_investigation()
            self.assertNotIn(self.args.revised_hypothesis, json.dumps(preview))
            self.args.max_calls = 120
            with self.assertRaises(ValueError):
                self.run_investigation()
            self.args.max_calls = 2
            decision = self.root / "decision.json"
            value = json.loads(decision.read_text())
            value["domain"] += " Changed."
            decision.write_text(json.dumps(value))
            with self.assertRaises(ValueError):
                self.run_investigation()


if __name__ == "__main__":
    unittest.main()
