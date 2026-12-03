"""Run the native reference and compare both shipped adapters with direct R."""
import copy
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"lead-user-research"/"scripts"))
from rskc_reference import robust_sparse_need_clusters

def fixture(missing=False):
    rows=[]
    for i in range(24):
        group=-1 if i<12 else 1
        rows.append({"id":str(i),"vector":[group*8+(i%3)*.1, group*4+(i%4)*.1, (i%5)*.1]})
    rows.extend([{"id":"outlierA","vector":[0,0,50]},{"id":"outlierB","vector":[30,20,0]}])
    if missing: rows[2]["vector"][2]=None
    return {"operation":"robust_sparse_need_clusters","coding_basis_attested":True,
            "coding_basis":"synthetic","feature_names":["a","b","c"],"rows":rows,
            "k":2,"alpha":2/26,"l1":1.3,"nstart":20,"seed":37,"scaling":False,"correlation":False}

class RSKCReferenceTests(unittest.TestCase):
    def test_invalid_inputs_before_runtime(self):
        for case in ("duplicate","missing","alpha","attestation"):
            q=fixture()
            if case=="duplicate": q["rows"][1]["id"]="0"
            elif case=="missing": q["rows"][0]["vector"]=[None,None,None]
            elif case=="alpha": q["alpha"]=0
            else: q["coding_basis_attested"]=False
            with self.subTest(case=case),self.assertRaises(ValueError): robust_sparse_need_clusters(q)

    def test_reference_parity_and_packaged_cli(self):
        exe=shutil.which("Rscript")
        if not exe: self.skipTest("Rscript required")
        check=subprocess.run([exe,"--vanilla","-e",'quit(status=if(requireNamespace("RSKC",quietly=TRUE)&&as.character(packageVersion("RSKC"))=="2.4.2") 0 else 1)'],capture_output=True)
        if check.returncode: self.skipTest("RSKC 2.4.2 required")
        for missing in (False,True):
            with self.subTest(missing=missing),tempfile.TemporaryDirectory() as temp:
                q=fixture(missing); path=Path(temp); inp=path/"request.json"; inp.write_text(json.dumps(q))
                result=robust_sparse_need_clusters(q)
                self.assertFalse(result["grade_promotion"]); self.assertEqual(len(result["labels"]),26)
                self.assertEqual(sum(r["weighted_trim"] for r in result["labels"]),2)
                self.assertEqual(sum(r["unweighted_trim"] for r in result["labels"]),2)
                # Independent R call (not the adapter helper), same exact inputs.
                mat=",".join("NA" if x is None else repr(x) for row in q["rows"] for x in row["vector"])
                script=f'RNGkind("Mersenne-Twister","Inversion","Rejection");set.seed(37); invisible(capture.output(z<-RSKC::RSKC(matrix(c({mat}),ncol=3,byrow=TRUE),2,2/26,L1=1.3,nstart=20)));cat(paste(z$labels,collapse=","),"\\n");cat(paste(format(z$weights,digits=16),collapse=","),"\\n");cat(paste(z$oW,collapse=","),"\\n");cat(paste(z$oE,collapse=","),"\\n")'
                direct=subprocess.run([exe,"--vanilla","-e",script],check=True,capture_output=True,text=True,timeout=120).stdout.strip().splitlines()
                self.assertEqual([x["cluster"] for x in result["labels"]],[int(v) for v in direct[0].strip().split(",")])
                for a,b in zip(result["feature_weights"].values(),map(float,direct[1].strip().split(",")),strict=True):
                    self.assertAlmostEqual(a,b,places=10)
                self.assertEqual({i+1 for i,x in enumerate(result["labels"]) if x["weighted_trim"]},set(map(int,direct[2].strip().split(","))))
                self.assertEqual({i+1 for i,x in enumerate(result["labels"]) if x["unweighted_trim"]},set(map(int,direct[3].strip().split(","))))
                for i,skill in enumerate(("lead-user-research","skills/lead-user-research")):
                    out=path/f"result-{i}.json"
                    subprocess.run([sys.executable,str(ROOT/skill/"scripts"/"quantitative_methods.py"),str(inp),str(out)],check=True,capture_output=True)
                    v=json.loads(out.read_text()); self.assertFalse(v["grade_promotion"])
                    self.assertEqual(v["result"],result)

if __name__=="__main__": unittest.main()
