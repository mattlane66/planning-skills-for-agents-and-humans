"""Nonstationary respondent-level QR oracle for each path-weighted PLS null model."""
from collections import defaultdict
from importlib import import_module
import json
from statistics import correlation
import numpy as np

native=import_module("paulus-pls-native-retest")
a=native.a

def qr_ols(design, response):
    q,r=np.linalg.qr(design, mode="reduced")
    return np.linalg.solve(r,q.T@response)

def standardized(data):
    return (data-data.mean(axis=0))/data.std(axis=0,ddof=1)

def compute(fixture, rows):
    groups=fixture["blocks"]
    mothers=fixture["paths"]
    frame={name:standardized(np.asarray([[row[k] for k in keys] for row in rows]))
           for name,keys in groups.items()}
    w={name:np.ones(data.shape[1])/(data @ np.ones(data.shape[1])).std(ddof=1)
       for name,data in frame.items()}
    initial={k:v.copy() for k,v in w.items()}
    def latent(weight):
        return {k:x@weight[k] for k,x in frame.items()}
    def matrices(scores,parent):
        return np.column_stack([scores[k] for k in parent])
    def children(group):
        return [k for k,p in mothers.items() if group in p]
    def path(scores,target):
        source=matrices(scores,mothers[target])
        return source,qr_ols(source,scores[target])
    for iteration in range(1,3001):
        lv=latent(w)
        next_w={}
        for name,data in frame.items():
            inside=np.zeros(len(rows))
            if name in mothers:
                source,b=path(lv,name)
                inside+=source@b
            for child in children(name):
                inside+=correlation(lv[name],lv[child])*lv[child]
            if name in a.FACETS:
                raw=np.asarray([qr_ols(inside[:,None],col)[0] for col in data.T])
            else:
                raw=qr_ols(data,inside)
            score=data@raw
            if (data.sum(axis=1)@score)<0:
                raw=-raw
            next_w[name]=raw/score.std(ddof=1)
        change=max(np.max(np.abs(w[k]-next_w[k])) for k in frame)
        w=next_w
        if change<5e-13:
            break
    else:
        raise AssertionError("independent QR method failed to converge")
    return initial,w,latent(w),path,frame,iteration

def direct_vif(design,i):
    v=design[:,i]
    p=qr_ols(np.delete(design,i,axis=1),v)
    e=v-np.delete(design,i,axis=1)@p
    return (v@v)/(e@e)

def check(mode):
    fixture=a.control(mode=="FULL_30")
    # Keep a known full-rank base, introduce unequal item coefficients on a
    # common orthogonal contrast so the Mode A/B update cannot stay at its seed.
    rows=[]
    for row_i,row in enumerate(fixture["rows"]):
        h=lambda j: 1 if (row_i&j).bit_count()%2==0 else -1
        rows.append({j:x + .7*((i%5)-2)*h(42)/2 + .09*(i%3)*h(43)
                     for i,(j,x) in enumerate(row.items())})
    q=native.request(mode,fixture,rows)
    initial,w,scores,path,frame,iter_qr=compute(fixture,rows)
    out=native.submit(q)
    assert out["iterations"]>1 and iter_qr>1
    assert out["max_weight_change"]<=1e-10
    movement=float(max(np.max(np.abs(w[k]-initial[k])) for k in w))
    assert movement>1e-3
    errors=defaultdict(list)
    for k in fixture["blocks"]:
        component=out["components"][native.impl(k)]
        for idx,r in enumerate(component["indicators"]):
            assert r["indicator"]==fixture["blocks"][k][idx]
            errors["weight"].append(abs(r["weight"]-w[k][idx]))
            errors["loading"].append(abs(r["loading"]-correlation(frame[k][:,idx],scores[k])))
            if r.get("indicator_vif") is not None:
                errors["indicator_vif"].append(abs(r["indicator_vif"]-direct_vif(frame[k],idx)))
        if k in fixture["paths"]:
            predictors,b=path(scores,k)
            for i,r in enumerate(component["paths"]):
                errors["path"].append(abs(r["coefficient"]-b[i]))
                errors["antecedent_vif"].append(abs(r["antecedent_vif"]-direct_vif(predictors,i)))
            resid=scores[k]-predictors@b
            r2=1-(resid@resid)/(scores[k]@scores[k])
            errors["r2"].append(abs(component["in_sample_r2"]-r2))
    names=list(fixture["blocks"])
    for i,k in enumerate(names):
        for j,l in enumerate(names):
            errors["construct_correlation"].append(abs(out["construct_correlation"][i][j]-correlation(scores[k],scores[l])))
    errors={k:max(v) for k,v in errors.items()}
    assert max(errors.values())<2e-8,errors
    return {"iterations_native":out["iterations"],"iterations_oracle":iter_qr,
            "maximum_weight_movement_from_initial":movement,"max_abs_errors":errors,
            "paths":{k:x["paths"] for k,x in out["components"].items() if x["paths"]},
            "r_squared":{k:x["in_sample_r2"] for k,x in out["components"].items() if x["paths"]}}
print(json.dumps({mode:check(mode) for mode in ("FULL_30","SHORT_6")},indent=2))
