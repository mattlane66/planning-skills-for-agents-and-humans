"""Two-stage fit independently checked on a symmetric factorial control."""
import itertools
import math
import json
import subprocess
import tempfile
from unittest.mock import patch
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"lead-user-research"/"scripts"))
from paulus_two_stage import paulus_two_stage_pls

def fixture(draws=0):
    # Six indicators: g + unique independent +/-1 noise. Within and
    # between dimensions covariance=1; each indicator variance=2.
    # A and B have equal variance, positive correlation. Symmetry gives
    # equal weights, HLU=(sum raw indicators)/sqrt(42).
    keys=[f"I{i}" for i in range(6)]
    facets={f"F{i}":[k] for i,k in enumerate(keys)}
    rows=[]
    for i,bits in enumerate(itertools.product((-1,1),repeat=9)):
        g,*rest=bits; eps=rest[:6]; e1,e2=rest[6:]
        items=[g+e for e in eps]; hlu=sum(items)/math.sqrt(42)
        rows.append({"respondent_id":str(i),"indicators":dict(zip(keys,items)),
                     "antecedents":{"X":hlu+e1},"outcomes":{"Y":2*hlu+e2}})
    return {"operation":"paulus_two_stage_pls","form":"SHORT_6","indicator_order":keys,
            "facets":facets,"dimensions":{"AOT":["F0","F1","F2"],"HBE":["F3","F4","F5"]},
            "antecedent_names":["X"],"outcome_names":["Y"],"score_basis":"synthetic",
            "complete_case_attested":True,"independent_respondents_attested":True,
            "rows":rows,"bootstrap_draws":draws,"seed":32}

class TwoStageTests(unittest.TestCase):
    def setUp(self):
        try: import numpy
        except ImportError: self.skipTest('NumPy required')

    def test_symmetric_closed_form(self):
        r=paulus_two_stage_pls(fixture()); v=r["stage2"]["estimate"]
        self.assertAlmostEqual(r["stage2"]["dimension_correlation"][0][1],.75)
        self.assertAlmostEqual(v["dimension_weight.AOT"],1/math.sqrt(3.5))
        self.assertAlmostEqual(v["dimension_weight.HBE"],1/math.sqrt(3.5))
        self.assertAlmostEqual(v["antecedent_path.X"],1/math.sqrt(2))
        self.assertAlmostEqual(v["outcome_path.Y"],2/math.sqrt(5))
        self.assertAlmostEqual(v["outcome_r2.Y"],.8)
        self.assertIsNone(r["bootstrap"]["intervals"])
        self.assertFalse(r["grade_promotion"])

    def test_refit_bootstrap_reproducibility(self):
        q=fixture(12); a=paulus_two_stage_pls(q); b=paulus_two_stage_pls(q)
        self.assertEqual(a,b); self.assertEqual(a["bootstrap"]["valid"],12)
        self.assertEqual(a["bootstrap"]["inference_status"],"COMPLETE_PERCENTILE_BOOTSTRAP")
        self.assertGreater(a["bootstrap"]["intervals"]["outcome_path.Y"]["bootstrap_se"],0)

    def test_reject_duplicate_missing_and_singular(self):
        for kind in ("duplicate","missing","singular","attestation"):
            q=fixture()
            if kind=="duplicate": q["rows"][1]["respondent_id"]="0"
            elif kind=="missing": q["rows"][0]["indicators"].pop("I0")
            elif kind=="singular":
                for row in q["rows"]: row["indicators"]["I1"]=row["indicators"]["I0"]
            else: q["independent_respondents_attested"]=False
            with self.subTest(kind=kind),self.assertRaises(ValueError): paulus_two_stage_pls(q)

    def test_full_form_orthogonal_oracle(self):
        q=fixture()
        keys=[f"I{i}" for i in range(30)]
        q["form"]="FULL_30"; q["indicator_order"]=keys
        q["facets"]={f"F{i}":keys[i*5:(i+1)*5] for i in range(6)}
        # Distinct nonconstant Walsh columns are orthogonal on 64 rows.
        q["rows"]=[]
        for i in range(64):
            signs=[1 if (i & k).bit_count()%2==0 else -1 for k in range(1,34)]
            g=signs[0]; items=[g+e for e in signs[1:31]]
            hlu=sum(items)/math.sqrt(930)
            q["rows"].append({"respondent_id":str(i),"indicators":dict(zip(keys,items)),
                              "antecedents":{"X":hlu+signs[31]},"outcomes":{"Y":2*hlu+signs[32]}})
        r=paulus_two_stage_pls(q); v=r["stage2"]["estimate"]
        self.assertAlmostEqual(r["stage2"]["dimension_correlation"][0][1],.9375)
        self.assertAlmostEqual(v["dimension_weight.AOT"],1/math.sqrt(3.875))
        self.assertAlmostEqual(v["outcome_path.Y"],2/math.sqrt(5))
        self.assertAlmostEqual(v["outcome_r2.Y"],.8)

    def test_bootstrap_failure_retained(self):
        from paulus_pls import paulus_repeated_indicator_pls
        calls=0
        def fail_second(request):
            nonlocal calls
            calls+=1
            if calls==2: raise ValueError("Synthetic failed draw")
            return paulus_repeated_indicator_pls(request)
        with patch("paulus_two_stage.paulus_repeated_indicator_pls",side_effect=fail_second):
            r=paulus_two_stage_pls(fixture(3))
        self.assertEqual(r["bootstrap"]["valid"],2)
        self.assertEqual(r["bootstrap"]["failures"],{"Synthetic failed draw":1})
        self.assertIsNone(r["bootstrap"]["intervals"])
        self.assertEqual(r["bootstrap"]["inference_status"],"NOT_ESTABLISHED")

    def test_canonical_and_packaged_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp); inp=path/"request.json"; inp.write_text(json.dumps(fixture()))
            results=[]
            for i,skill in enumerate(("lead-user-research","skills/lead-user-research")):
                script=ROOT/skill/"scripts"/"quantitative_methods.py"; out=path/f"result-{i}.json"
                subprocess.run([sys.executable,str(script),str(inp),str(out)],check=True,capture_output=True)
                result=json.loads(out.read_text()); self.assertFalse(result["grade_promotion"])
                self.assertAlmostEqual(result["result"]["stage2"]["estimate"]["outcome_r2.Y"],.8)
                results.append(result)
            self.assertEqual(results[0],results[1])

if __name__=="__main__": unittest.main()
