"""Two-stage fit independently checked on a symmetric factorial control."""
import itertools
import math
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

if __name__=="__main__": unittest.main()
