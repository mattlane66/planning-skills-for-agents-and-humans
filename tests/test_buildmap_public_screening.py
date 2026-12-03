"""Replay the exploratory public screening computations with canonical kernels.

The records are document leads, not observed human outcomes. This test checks
arithmetic and input accounting, not classification validity or market demand.
"""
import json
import math
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lead-user-research" / "scripts"))
from quantitative_methods import betweenness, semantic_neighbors, ward


class PublicScreeningReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "docs/reviews/buildmap-public-screening-2026-11-30.json").read_text())
        cls.rows = cls.data["records"]

    def test_accounting_and_title_codes(self):
        self.assertEqual(len(self.rows), 286)
        self.assertEqual(sum(q["returned"] for q in self.data["lanes"]), 300)
        self.assertEqual(sum(len(x["memberships"]) for x in self.rows), 300)
        for row in self.rows:
            tags = [k for k, p in self.data["tag_definitions"].items()
                    if re.search(p, row["title"], re.I)]
            self.assertEqual(tags, row["tags"])
        for arm in ("OPEN", "FOCUSED"):
            rows = [r for r in self.rows if any(m["arm"] == arm for m in r["memberships"])]
            self.assertEqual(len(rows), self.data["armStats"][arm]["unique"])
            self.assertEqual(sum(bool(r["tags"]) for r in rows),
                             self.data["armStats"][arm]["title_flagged"])

    def test_canonical_ward_total_sse(self):
        keys = list(self.data["tag_definitions"])
        rows = [{"id": r["url"], "vector": [int(k in r["tags"]) for k in keys]}
                for r in self.rows if r["tags"]]
        self.assertEqual(len(rows), 178)
        out = ward(rows)
        center = [sum(r["vector"][i] for r in rows)/len(rows) for i in range(len(keys))]
        expected = math.fsum((v - c)**2 for row in rows
                             for v, c in zip(row["vector"], center, strict=True))
        self.assertAlmostEqual(math.fsum(m["delta_sse"] for m in out["merges"]), expected)
        self.assertEqual(len(out["merges"]), len(rows) - 1)
        # Independent implementation may resolve equal Ward costs differently.
        # Do not assert the analyst-selected six-cluster partition is unique.

    def test_canonical_lexical_cosine(self):
        stop = set("a an and the of for to in on with when is are be by as from at not does can cannot how no issue bug feature request support add".split())
        tokens = [[t for t in re.findall(r"[a-z][a-z0-9-]{2,}", r["title"].lower()) if t not in stop]
                  for r in self.rows]
        df = Counter(t for ts in tokens for t in set(ts))
        vocab = sorted(df)
        rows = []
        for record, ts in zip(self.rows, tokens, strict=True):
            if ts:
                counts = Counter(ts)
                rows.append({"id": record["url"], "vector": [
                    counts[t] * (1 + math.log((1 + len(self.rows))/(1 + df[t]))) for t in vocab]})
        actual = semantic_neighbors(rows, 3)
        for row in self.data["neighbors"]:
            expected = [n["cosine"] for n in row["neighbors"]]
            if row["url"] not in actual:
                self.assertFalse(expected)
                continue
            got = [n["cosine"] for n in actual[row["url"]] if n["cosine"] > 0]
            self.assertEqual(len(got), len(expected))
            for a, b in zip(got, expected, strict=True):
                self.assertAlmostEqual(a, b, places=10)

    def test_canonical_document_graph(self):
        nodes = [r["url"] for r in self.rows]
        edges = self.data["graph"]["edges"]
        out = betweenness(nodes, edges, directed=True)
        self.assertEqual(len(edges), 3)
        self.assertTrue(all(v == 0 for v in out["raw"].values()))
        self.assertFalse(self.data["graph"]["centrality"])


if __name__ == "__main__":
    unittest.main()
