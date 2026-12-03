"""Fang-inspired classifier comparison: native estimators, temporal leakage and metric oracle."""
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"lead-user-research"/"scripts"))
from fang_screening import fang_candidate_screening

def fixture():
    rows=[]
    for split,n,when in (("TRAIN",60,"2025-01-01"),("HOLDOUT",20,"2025-02-01"),("CANDIDATE",4,"2025-02-02")):
        for i in range(n):
            y=i%2
            row={"entity_id":f"{split}-{i:03d}","split":split,"vector":[10*y+(i%3)*.1,(i%7)*.1],
                 "feature_as_of":when,"label":None if split=="CANDIDATE" else y,
                 "label_as_of":None if split=="CANDIDATE" else when}
            rows.append(row)
    return {"operation":"fang_candidate_screening","feature_names":["x","z"],"seed":43,"threshold":.5,"rows":rows,
            "design":{"authorized_feature_coding":True,"independent_labels_attested":True,
                      "feature_availability_attested":True,"split_frozen_before_evaluation":True,
                      "feature_basis":"synthetic","label_basis":"synthetic","split_id":"synthetic",
                      "training_cutoff":"2025-01-31","evaluation_cutoff":"2025-03-01"}}

class FangScreeningTests(unittest.TestCase):
    def test_leakage_and_unknown_rejected(self):
        for case in ("entity","time","label","feature","candidate","attestation"):
            q=fixture()
            if case=="entity": q["rows"][60]["entity_id"]=q["rows"][0]["entity_id"]
            elif case=="time": q["rows"][0]["feature_as_of"]="2025-02-01"
            elif case=="label": q["rows"][0]["label_as_of"]="2025-02-01"
            elif case=="feature": q["rows"][0]["vector"][0]=None
            elif case=="candidate": q["rows"][-1]["label"]=1
            else: q["design"]["independent_labels_attested"]=False
            with self.subTest(case=case),self.assertRaises(ValueError): fang_candidate_screening(q)

    def test_actual_estimators_and_independent_pairwise_auc(self):
        try: import lightgbm, sklearn
        except ImportError: self.skipTest("science dependencies required")
        q=fixture(); result=fang_candidate_screening(q)
        self.assertFalse(result["grade_promotion"])
        self.assertEqual(result["n"],{"TRAIN":60,"HOLDOUT":20,"CANDIDATE":4})
        self.assertEqual(result,fang_candidate_screening(q))
        for model in result["models"].values():
            h=model["holdout"]; rows=h["rows"]
            pos=[r["routing_score"] for r in rows if r["label"]==1]
            neg=[r["routing_score"] for r in rows if r["label"]==0]
            auc=sum((a>b)+.5*(a==b) for a in pos for b in neg)/(len(pos)*len(neg))
            self.assertAlmostEqual(h["roc_auc"],auc)
            self.assertAlmostEqual(h["brier"],sum((r["routing_score"]-r["label"])**2 for r in rows)/20)
            self.assertEqual((h["tp"],h["tn"],h["fp"],h["fn"]),(10,10,0,0))
            self.assertEqual(len(model["candidate_ranking"]),4)
            self.assertEqual({r["entity_id"] for r in model["candidate_ranking"]},{"CANDIDATE-000","CANDIDATE-001","CANDIDATE-002","CANDIDATE-003"})

    def test_both_cli_surfaces(self):
        try: import lightgbm, sklearn
        except ImportError: self.skipTest("science dependencies required")
        with tempfile.TemporaryDirectory() as tmp:
            inp=Path(tmp)/"in.json"; inp.write_text(json.dumps(fixture())); results=[]
            for i,skill in enumerate(("lead-user-research","skills/lead-user-research")):
                out=Path(tmp)/f"out-{i}.json"
                subprocess.run([sys.executable,str(ROOT/skill/"scripts"/"quantitative_methods.py"),str(inp),str(out)],check=True,capture_output=True)
                result=json.loads(out.read_text()); self.assertFalse(result["grade_promotion"]); results.append(result)
            self.assertEqual(results[0],results[1])

if __name__=="__main__": unittest.main()
