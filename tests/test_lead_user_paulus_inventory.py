"""Orthogonal closed-form controls and shipped CLI checks (synthetic only)."""
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"lead-user-research"/"scripts"))
from paulus_inventory import paulus_inventory_comparison

def fixture():
    rows=[{"respondent_id":str(i),"controls":{"age":z},"inventories":{"HLU":h,"LU_SC":c},
           "outcomes":{"experience":2*h+c+z+e}} for i,(h,c,z,e) in enumerate(itertools.product((-1,1),repeat=4))]
    return {"operation":"paulus_inventory_comparison","mode":"FIXED_SCORES","complete_case_attested":True,
            "score_basis":"synthetic","inventories":["HLU","LU_SC"],"control_names":["age"],"outcome_names":["experience"],"rows":rows}

class InventoryTests(unittest.TestCase):
    def setUp(self):
        try: import scipy.stats
        except ImportError: self.skipTest("SciPy required")

    def test_exact_oracle(self):
        # y=2h+c+z+e, orthogonal columns: SST=7n, SSE=2n or n.
        r=paulus_inventory_comparison(fixture())
        self.assertEqual(r["model_count"],3)
        a=r["models"]["HLU"]["outcomes"]["experience"]; b=r["models"]["HLU+LU_SC"]["outcomes"]["experience"]
        self.assertAlmostEqual(a["r2"],5/7); self.assertAlmostEqual(a["controls_only_r2"],1/7)
        self.assertAlmostEqual(a["paths"]["HLU"]["f2_within_fixed_model_scores"],2)
        self.assertAlmostEqual(b["r2"],6/7); self.assertAlmostEqual(b["paths"]["HLU"]["standardized_beta"],2/math.sqrt(7))
        self.assertAlmostEqual(b["paths"]["HLU"]["classical_t"],math.sqrt(48))
        self.assertAlmostEqual(b["paths"]["HLU"]["f2_within_fixed_model_scores"],4)
        self.assertAlmostEqual(r["comparisons"]["HLU+LU_SC"]["experience"]["cross_model_f2"],1)

    def test_supplied_model_specific_scores(self):
        req=fixture(); req["mode"]="DECLARED_MODEL_SPECIFIC_SCORES"
        req["score_basis"]={k:k for k in ("HLU","LU_SC","HLU+LU_SC")}
        for row in req["rows"]:
            h,c=row.pop("inventories").values(); y=row.pop("outcomes")
            row["model_scores"]={"HLU":{"inventories":{"HLU":h},"outcomes":y},
                                 "LU_SC":{"inventories":{"LU_SC":c},"outcomes":y},
                                 "HLU+LU_SC":{"inventories":{"HLU":h*c,"LU_SC":c},"outcomes":y}}
        a=paulus_inventory_comparison(req)["comparisons"]["HLU+LU_SC"]["experience"]
        self.assertAlmostEqual(a["descriptive_joint_minus_hlu_r2"],-3/7)
        self.assertFalse(a["nested_fixed_score_comparison"]); self.assertIsNone(a["cross_model_f2"])
        self.assertTrue(a["same_raw_outcome_scores"])
        for row in req["rows"]:
            row["model_scores"]["HLU+LU_SC"]["outcomes"]={"experience":2*row["model_scores"]["HLU"]["outcomes"]["experience"]}
        self.assertFalse(paulus_inventory_comparison(req)["comparisons"]["HLU+LU_SC"]["experience"]["same_raw_outcome_scores"])

    def test_invariance_and_failures(self):
        req=fixture()
        for row in req["rows"]:
            row["inventories"]["HLU"]=100+20*row["inventories"]["HLU"]
            row["outcomes"]["experience"]=9+3*row["outcomes"]["experience"]
        self.assertAlmostEqual(paulus_inventory_comparison(req)["models"]["HLU"]["outcomes"]["experience"]["r2"],5/7)
        for condition in ("duplicate","rank","missing","perfect","attestation"):
            bad=fixture()
            if condition=="duplicate": bad["rows"][1]["respondent_id"]="0"
            elif condition=="rank":
                for row in bad["rows"]: row["inventories"]["LU_SC"]=row["inventories"]["HLU"]
            elif condition=="missing": bad["rows"][0]["inventories"].pop("HLU")
            elif condition=="perfect":
                for row in bad["rows"]: row["outcomes"]["experience"]=row["inventories"]["HLU"]
            else: bad["complete_case_attested"]=False
            with self.subTest(condition=condition),self.assertRaises(ValueError): paulus_inventory_comparison(bad)

    def test_both_cli_surfaces(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp); packet=path/"request.json"; packet.write_text(json.dumps(fixture()))
            results=[]
            for i,skill in enumerate(("lead-user-research","skills/lead-user-research")):
                script=ROOT/skill/"scripts"/"quantitative_methods.py"; out=path/f"result-{i}.json"
                subprocess.run([sys.executable,str(script),str(packet),str(out)],check=True,capture_output=True)
                result=json.loads(out.read_text()); self.assertFalse(result["grade_promotion"])
                self.assertEqual(result["evidence_role"],"EXPLORATORY_ANALYSIS")
                self.assertAlmostEqual(result["result"]["models"]["HLU+LU_SC"]["outcomes"]["experience"]["r2"],6/7)
                results.append(result)
            self.assertEqual(results[0],results[1])

if __name__=="__main__": unittest.main()
