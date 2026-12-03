"""Run independent PLS controls through the native quantitative JSON CLI."""
from collections import defaultdict
from copy import deepcopy
from importlib import import_module
import json
from math import sqrt
from pathlib import Path
from statistics import correlation
from subprocess import run
from sys import argv, executable
from tempfile import TemporaryDirectory

a=import_module("paulus-pls-analytic-oracle")
cli=Path(argv[1]).resolve()

def impl(name):
    return {"AoT":"AOT","HBE":"HBE","Lead userness":"LEAD_USERNESS"}.get(name,name)
def request(mode, fixture, rows=None):
    if rows is None:
        rows=fixture["rows"]
    order=list(reversed(fixture["blocks"]["Lead userness"]))
    columns={name:[row[name] for row in rows] for name in order}
    corr=[[correlation(columns[x],columns[y]) for y in order] for x in order]
    return {"operation":"paulus_repeated_indicator_pls","form":mode,"facets":fixture["facets"],
            "dimensions":{"AOT":list(a.FACETS[:3]),"HBE":list(a.FACETS[3:])},
            "indicator_order":order,"sample_size":len(rows),"complete_case_attested":True,
            "correlation":corr}

def submit(q,error=None):
    with TemporaryDirectory() as d:
        source,target=(Path(d)/n for n in ("in.json","out.json"))
        source.write_text(json.dumps(q))
        p=run([executable,str(cli),str(source),str(target)],capture_output=True,check=False,text=True)
        if error is not None:
            assert p.returncode and error in p.stderr and not target.exists(),p.stderr
            return dict(rejection=p.stderr.splitlines()[-1], exit_code=p.returncode)
        assert not p.returncode,p.stderr
        raw=json.loads(target.read_text())
    assert raw["operation"]==q["operation"] and raw["evidence_role"]=="EXPLORATORY_ANALYSIS" and not raw["grade_promotion"]
    assert not raw["result"]["grade_promotion"]
    return raw["result"]

def compare_analytic(mode):
    fixture=a.control(mode=="FULL_30")
    q=request(mode,fixture)
    out=submit(q)
    assert out["form"]==mode and out["sample_size"]==a.N
    assert out["construct_order"]==list(map(impl,fixture["blocks"]))
    assert out["iterations"]==1 and out["max_weight_change"]<1e-10
    errors=defaultdict(list)
    for k, wanted in fixture["blocks"].items():
        comp=out["components"][impl(k)]
        assert comp["mode"]==("A" if k in a.FACETS else "B")
        v={r["indicator"]:r for r in comp["indicators"]}
        assert set(v)==set(wanted)
        for j in wanted:
            for field,target in (("weight",fixture["weights"]),("loading",fixture["loadings"])):
                errors[field].append(abs(v[j][field]-target[k][j]))
            if k in fixture["vif_items"]:
                errors["indicator_vif"].append(abs(v[j]["indicator_vif"]-fixture["vif_items"][k][j]))
        if k in fixture["paths"]:
            p={r["antecedent"]:r for r in comp["paths"]}
            for parent, value in fixture["paths"][k].items():
                errors["path"].append(abs(p[impl(parent)]["coefficient"]-value))
                errors["antecedent_vif"].append(abs(p[impl(parent)]["antecedent_vif"]-fixture["vif_incoming"][k][parent]))
            errors["r2"].append(abs(comp["in_sample_r2"]-fixture["r_squared"][k]))
        else:
            assert comp["paths"]==[] and comp["in_sample_r2"] is None
    for i,k in enumerate(fixture["blocks"]):
        for j,l in enumerate(fixture["blocks"]):
            observed=out["construct_correlation"][i][j]
            expected=correlation(fixture["scores"][k],fixture["scores"][l])
            errors["construct_correlation"].append(abs(observed-expected))
    errors={k:max(v) for k,v in errors.items()}
    assert max(errors.values())<2e-10,errors
    result={"max_abs_errors":errors,"iterations":out["iterations"],"max_weight_change":out["max_weight_change"],
            "paths":{k:x["paths"] for k,x in out["components"].items() if x["paths"]},
            "r_squared":{k:x["in_sample_r2"] for k,x in out["components"].items() if x["paths"]},
            "normalization":out["normalization"]}
    return q,result

if __name__=="__main__":
    q_full,full=compare_analytic("FULL_30")
    q_short,short=compare_analytic("SHORT_6")

    singular=deepcopy(q_full)
    singular["correlation"]=[[1. for _ in range(30)] for _ in range(30)]
    nearly=deepcopy(q_short)
    nearly["correlation"]=[[1. if i==j else 1.-1e-12 for j in range(6)] for i in range(6)]
    zero=deepcopy(q_short)
    zero["correlation"][0][0]=0
    unattested=deepcopy(q_short)
    unattested["complete_case_attested"]=False
    out={"FULL_30_analytic":full,"SHORT_6_analytic":short,
         "singular":submit(singular,"Indicator correlation is singular or ill-conditioned"),
         "positive_but_ill_conditioned":submit(nearly,"Indicator correlation is singular or ill-conditioned"),
         "zero_variance_ineligible":submit(zero,"Indicator correlations must be symmetric with a unit diagonal"),
         "unattested":submit(unattested,"Attest an eligible complete-case sample")}
    print(json.dumps(out,indent=2))
