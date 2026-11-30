from pathlib import Path
from tempfile import TemporaryDirectory
import json
import math
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from rank_discovery import ExcerptIndex, inspection_queue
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


if __name__ == "__main__":
    unittest.main()
