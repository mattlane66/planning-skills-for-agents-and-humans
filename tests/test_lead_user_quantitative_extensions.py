import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"lead-user-research"/"scripts"))
from quantitative_extensions import *


class QuantitativeExtensionTests(unittest.TestCase):
    def test_clusters(self):
        rows=[{"id":str(i),"vector":[i]} for i in (0,1,8,9)]
        self.assertEqual(cluster_sensitivity({"rows":rows,"alternative_rows":rows,"k":2})["adjusted_rand"],1)
    def test_graph(self):
        r=graph_sensitivity({"nodes":["a","b","c"],"edges":[["a","b"],["b","c"]]})
        self.assertEqual(r["bounds"]["b"],[0,1])
    def test_screening(self):
        rows=[{"id":str(i),"selected":p,"label":y,"stratum":"rare"} for i,(p,y) in enumerate([(True,True),(False,True),(True,None)])]
        r=screening_audit({"rows":rows})["adjudicated_only"]
        self.assertEqual(r["recall"],.5)
        self.assertEqual(r["unknown"],1)
    def test_evsi(self):
        req={"states":["a","b"],"prior":{"a":.5,"b":.5},
             "utilities":{"a":{"a":1,"b":0},"b":{"a":0,"b":1}},"utility_unit":"points",
             "tests":[{"id":"perfect","cost":.1,"likelihood":{"a":{"a":1,"b":0},"b":{"a":0,"b":1}}}]}
        self.assertAlmostEqual(decision_information(req)["tests"]["perfect"]["net_value"],.4)
    def test_scale(self):
        req={"authorized_key_and_actual_responses_attested":True,"range":[1,5],
             "facets":{"f":{"a":False,"b":True}},
             "respondents":[{"id":"1","items":{"a":1,"b":5}},{"id":"2","items":{"a":5,"b":1}}]}
        r=keyed_scale(req)
        self.assertEqual(r["reliability"]["f"]["alpha"],1)
        self.assertEqual(r["respondents"][0]["facets"]["f"],1)
    def test_route_bootstrap(self):
        rows=[{"trial_id":str(i),"route":"r","session_id":str(i),"cost":2,"success":True,"cost_unit":"hours"} for i in range(3)]
        self.assertEqual(route_bootstrap({"rows":rows,"independent_sessions_attested":True,"draws":100,"seed":1})["routes"]["r"]["percentile_95"],[.5,.5])
    def test_matched_review(self):
        rows=[{"id":str(i),"candidate":{"novelty":2},"baseline":{"novelty":1}} for i in range(4)]
        self.assertEqual(matched_review({"rows":rows,"metrics":["novelty"]})["metrics"]["novelty"]["two_sided_sign_p"],.125)
