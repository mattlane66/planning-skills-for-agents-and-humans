"""Actual local approval route and complete numerical-operation inventory."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
SKILL=ROOT/"lead-user-research"
sys.path.insert(0,str(SKILL/"scripts"))
from companion_methods import LOCAL, LOCAL_METHODS, OPERATIONS, envelope, execute, inspect, local_checkout, local_revision
from quantitative_extensions import OPERATIONS as extensions
from paper_procedures import OPERATIONS as paper
from research_method import execution_route, METHODS
from study_fingerprint import canonical_digest


class LocalQuantitativeTests(unittest.TestCase):
    def test_inventory_matches_actual_dispatch_and_phase_routes(self):
        actual={"ward","semantic_neighbors","betweenness","route_yield",*extensions,*paper}
        self.assertEqual(set(LOCAL_METHODS),actual)
        for op,(method,phases) in LOCAL_METHODS.items():
            self.assertEqual(OPERATIONS[op],(LOCAL,phases))
            self.assertLessEqual(set(phases),set(METHODS[method].phases))
            for phase in phases:
                self.assertIn(op,execution_route(method,phase)["local_execution"]["operations"])
        self.assertEqual(local_revision(),local_revision())

    def test_exact_local_controller_route(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/"study"
            def cmd(script,*args,ok=True):
                result=subprocess.run([sys.executable,str(SKILL/"scripts"/script),*map(str,args)],
                                      capture_output=True,text=True)
                self.assertEqual(result.returncode==0,ok,result.stderr)
                return json.loads(result.stdout) if result.stdout.strip().startswith("{") else None
            cmd("init_study.py","--workspace",root,"--decision","Choose route","--understand","How do users recover?",
                "--domain","Notebooks","--target-market","Collaborative operators","--innovation-altitude","workflow")
            manifest=json.loads((root/"manifest.json").read_text()); manifest["phase"]="B"
            (root/"manifest.json").write_text(json.dumps(manifest))
            (root/"research_focus.json").write_text(json.dumps({"uncertainty":"SEARCH_ROUTE_EFFICIENCY",
                "decision_if_resolved":"Choose route","tools":["quantitative_analysis"],"inputs":["audited_search_sessions"],"remaining":{}}))
            req=Path(temp)/"req.json"
            value={"operation":"route_yield","rows":[{"trial_id":"1","route":"a","cost":2,"success":True,"cost_unit":"contact"}]}
            req.write_text(json.dumps(value))
            args=("--workspace",root,"quantitative","--request",req,"--run-id","CR91","--basis","SYNTHETIC_SCENARIO")
            preview=cmd("run_research.py",*args)
            self.assertEqual(preview["status"],"PREVIEW")
            self.assertEqual(preview["packet"]["owner"],LOCAL)
            cmd("run_research.py",*args,"--execute",ok=False)
            (root/"companion-reviews.json").write_text(json.dumps({preview["packet_digest"]:{"scope":"LOCAL_ONLY","approval_ref":"synthetic fixture"}}))
            receipt=cmd("run_research.py",*args,"--execute")
            self.assertEqual(receipt["status"],"EXECUTED")
            result=json.loads((root/"companion-runs/CR91/result.json").read_text())
            self.assertEqual(result["result"]["routes"]["a"]["successes_per_cost"],.5)
            self.assertFalse(result["grade_promotion"])
            self.assertEqual(inspect(root)[0]["status"],"CURRENT")
            with patch("companion_methods.local_revision",return_value="sha256:"+"f"*64):
                self.assertEqual(inspect(root)[0]["status"],"STALE")
            result["result"]["routes"]["a"]["successes_per_cost"]=1
            (root/"companion-runs/CR91/result.json").write_text(json.dumps(result))
            self.assertEqual(inspect(root)[0]["status"],"QUARANTINED")

    def test_actual_native_method_receipts(self):
        # Direct approved local dispatch on existing independent analytical
        # fixtures; optional runtime requirements tested in science jobs.
        import importlib.util
        from test_lead_user_paulus_inventory import fixture as inventory
        from test_lead_user_paulus_two_stage import fixture as two_stage
        from test_lead_user_fang_screening import fixture as fang
        cases=[]
        if importlib.util.find_spec("scipy") and importlib.util.find_spec("numpy"):
            cases += [("C",inventory(),lambda r:r["models"]["HLU+LU_SC"]["outcomes"]["experience"]["r2"],6/7),
                      ("C",two_stage(),lambda r:r["stage2"]["estimate"]["outcome_r2.Y"],.8)]
        if importlib.util.find_spec("lightgbm") and importlib.util.find_spec("sklearn"):
            cases += [("B",fang(),lambda r:r["models"]["RANDOM_FOREST"]["holdout"]["roc_auc"],1)]
        if not cases: self.skipTest("science dependencies required")
        for phase,request,read,expected in cases:
            with self.subTest(operation=request["operation"]),tempfile.TemporaryDirectory() as temp:
                root=Path(temp)
                (root/"manifest.json").write_text(json.dumps({"phase":phase,"study_id":"a"*32,"fixture_type":"SYNTHETIC_REFERENCE"}))
                packet=envelope(root,"CR92",request,[],"SYNTHETIC_SCENARIO")
                (root/"companion-reviews.json").write_text(json.dumps({canonical_digest(packet):{"scope":"LOCAL_ONLY","approval_ref":"fixture"}}))
                self.assertEqual(execute(root,"CR92",request,[],"SYNTHETIC_SCENARIO",local_checkout())["status"],"EXECUTED")
                output=json.loads((root/"companion-runs/CR92/result.json").read_text())
                self.assertAlmostEqual(read(output["result"]),expected,places=7)
                self.assertFalse(output["grade_promotion"])

if __name__=="__main__": unittest.main()
