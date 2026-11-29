import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"lead-user-research"/"scripts"))
from quantitative_methods import ward, semantic_neighbors, betweenness, observed_route_yield


class QuantitativeTests(unittest.TestCase):
    def test_ward(self):
        r=ward([{"id":"a","vector":[0.]},{"id":"b","vector":[2.]},{"id":"c","vector":[8.]}])
        self.assertEqual(r["merges"][0]["delta_sse"],2.)
        self.assertAlmostEqual(r["merges"][1]["delta_sse"],98/3)
        self.assertEqual(r["merges"][1]["size"],3)

    def test_semantic(self):
        rows=[{"id":"a","vector":[1,0]},{"id":"b","vector":[1,1]},{"id":"c","vector":[-1,0]}]
        self.assertEqual(semantic_neighbors(rows,1)["a"][0]["id"],"b")
        with self.assertRaises(ValueError): semantic_neighbors([{"id":"a","vector":[0]},{"id":"b","vector":[1]}],1)

    def test_network(self):
        r=betweenness(["a","b","c","d"],[["a","b"],["b","c"],["c","d"]])
        self.assertEqual(r["raw"],{"a":0.,"b":2.,"c":2.,"d":0.})
        self.assertAlmostEqual(r["normalized"]["b"],2/3)
        self.assertEqual(betweenness(["a","b"],[],True)["raw"],{"a":0.,"b":0.})

    def test_yield(self):
        r=observed_route_yield([{"trial_id":"1","route":"screen","cost":2,"success":True,"cost_unit":"hours"},
                                {"trial_id":"2","route":"screen","cost":3,"success":False,"cost_unit":"hours"}])
        self.assertEqual(r["routes"]["screen"]["successes_per_cost"],.2)
