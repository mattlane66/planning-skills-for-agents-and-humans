"""Declared local two-stage composite PLS and complete-case respondent bootstrap.

Paulus et al. (2025) §§5.4–5.5 motivation. Stage 1 is the existing
repeated-indicator null model. Stage 2 replaces HLU's repeated indicators
with two fitted dimension scores and fits a formative Mode B HLU composite
connected to supplied single-score antecedents and outcomes. This explicitly
specified local convention is not the unpublished SmartPLS project.
"""
from __future__ import annotations

import math
from collections import Counter
from paulus_pls import paulus_repeated_indicator_pls


def paulus_two_stage_pls(request):
    try:
        import numpy as np
    except ImportError as error:
        raise ValueError('Two-stage PLS requires NumPy') from error
    if request.get("complete_case_attested") is not True:
        raise ValueError("Attest common complete cases")
    if request.get("independent_respondents_attested") is not True:
        raise ValueError("Independent respondent sampling required for this bootstrap")
    if not isinstance(request.get("score_basis"),str) or not request["score_basis"].strip():
        raise ValueError("Declare authorized indicator and external score basis")
    order=request.get("indicator_order")
    ante=request.get("antecedent_names")
    outcomes=request.get("outcome_names")
    for labels,lo,hi in ((order,6,30),(ante,0,20),(outcomes,1,20)):
        if not isinstance(labels,list) or not lo<=len(labels)<=hi or any(not isinstance(k,str) or not k.strip() for k in labels) or len(set(labels))!=len(labels):
            raise ValueError("Invalid column declaration")
    if len(set(order+ante+outcomes))!=len(order+ante+outcomes) or set(ante+outcomes)&{"AOT","HBE","LEAD_USERNESS"}:
        raise ValueError("Distinct indicator and external columns required")
    rows=request.get("rows")
    n=len(rows) if isinstance(rows,list) else 0
    p=len(order)+len(ante)+len(outcomes)
    draws=request.get("bootstrap_draws",5000)
    seed=request.get("seed")
    if not p+2<n<=10000 or type(draws) is not int or not 0<=draws<=5000 or type(seed) is not int or n*p*max(1,draws)>100000000:
        raise ValueError("Bounded sample, explicit seed and 0–5000 bootstrap draws required")
    ids=set(); raw=[]
    for row in rows:
        ident=row.get("respondent_id")
        if not isinstance(ident,str) or not ident.strip() or ident in ids: raise ValueError("Unique respondent IDs required")
        ids.add(ident); vals=[]
        for key,labels in (("indicators",order),("antecedents",ante),("outcomes",outcomes)):
            a=row.get(key)
            if not isinstance(a,dict) or set(a)!=set(labels): raise ValueError("Supply exact complete-case columns")
            try:
                if any(type(a[k]) not in (int,float) or not math.isfinite(a[k]) or abs(a[k])>1e100 for k in labels):
                    raise ValueError("Finite bounded response scores required")
            except OverflowError as e: raise ValueError("Finite bounded response scores required") from e
            vals.extend(a[k] for k in labels)
        raw.append(vals)
    raw=np.array(raw,dtype=float)
    m=len(order); a=len(ante)
    names=["AOT","HBE"]
    stage1_spec={key:request.get(key) for key in ("form","facets","dimensions","indicator_order")}
    def std(x):
        scale=np.max(np.abs(x),axis=0)
        if np.any(scale==0): raise ValueError("Constant column")
        x=x/scale; x-=x.mean(axis=0); sd=np.sqrt(np.mean(x*x,axis=0))
        if np.any(sd<=1e-14): raise ValueError("Constant or unresolved column")
        return x/sd
    def reg(x,y):
        if not x.shape[1]: return np.empty(0)
        b,_,rank,s=np.linalg.lstsq(x,y,rcond=None)
        if rank!=x.shape[1] or s[-1]/s[0]<1e-10: raise ValueError("Rank-deficient structural design")
        return b
    def fit(sample):
        z=std(sample)
        indicators=z[:,:m]; ext=z[:,m:]
        corr=indicators.T@indicators/n
        first=paulus_repeated_indicator_pls({**stage1_spec,"sample_size":n,
                    "complete_case_attested":True,"correlation":corr.tolist()})
        position={key:i for i,key in enumerate(order)}
        dims=[]
        for name in names:
            items=first["components"][name]["indicators"]
            w=np.zeros(m)
            for item in items: w[position[item["indicator"]]]=item["weight"]
            dims.append(indicators@w)
        d=std(np.column_stack(dims)); dc=d.T@d/n
        if np.linalg.eigvalsh(dc)[0]<=1e-10: raise ValueError("Singular dimension scores")
        x=ext[:,:a]; y=ext[:,a:]
        def orient(w):
            variance=float(w@dc@w)
            if variance<=1e-24: raise ValueError("No second-stage proxy variance")
            w=w/math.sqrt(variance); direction=float(np.sum(dc@w))
            if abs(direction)<=1e-10: raise ValueError("Ambiguous keyed score orientation")
            return w if direction>0 else -w
        w=orient(np.ones(2))
        for iteration in range(1,2001):
            hlu=d@w
            incoming=reg(x,hlu)
            # Path weighting: incoming partial regression coefficients,
            # outgoing bivariate correlations. Single-score external nodes.
            proxy=x@incoming + y@(y.T@hlu/n)
            updated=orient(reg(d,proxy))
            change=float(np.max(np.abs(updated-w))); w=updated
            if change<=1e-10: break
        else: raise ValueError("Second-stage PLS failed to converge")
        hlu=d@w; incoming=reg(x,hlu); outgoing=y.T@hlu/n
        values={"dimension_weight.AOT":float(w[0]),"dimension_weight.HBE":float(w[1])}
        values.update({"antecedent_path."+key:float(v) for key,v in zip(ante,incoming,strict=True)})
        values.update({"outcome_path."+key:float(v) for key,v in zip(outcomes,outgoing,strict=True)})
        values.update({"outcome_r2."+key:float(v*v) for key,v in zip(outcomes,outgoing,strict=True)})
        values["antecedent_r2"]=float(1-np.mean((hlu-x@incoming)**2)) if a else 0.
        for name in names:
            for item in first["components"][name]["indicators"]:
                values["stage1_weight."+name+"."+item["indicator"]]=item["weight"]
        return values,first,iteration,change,dc
    estimate,first,iterations,change,dc=fit(raw)
    samples={key:[] for key in estimate}; failures=Counter()
    rng=np.random.default_rng(seed)
    for _ in range(draws):
        try:
            values,_,_,_,_=fit(raw[rng.integers(0,n,size=n)])
            for k,v in values.items(): samples[k].append(v)
        except (ValueError,np.linalg.LinAlgError) as error:
            failures[str(error)]+=1
    # Failed draws are not silently dropped or replaced. Suppress nominal
    # inference on any failed draw; a separate prespecified policy is needed.
    valid=draws-sum(failures.values()); intervals=None
    if draws>=2 and valid==draws:
        intervals={key:{"percentile_95_ci":[float(v) for v in np.quantile(values,[.025,.975])],
                        "bootstrap_se":float(np.std(values,ddof=1)),
                        "bootstrap_t":float(estimate[key]/np.std(values,ddof=1)) if np.std(values,ddof=1)>1e-15 else None}
                   for key,values in samples.items()}
    return {"method":"PAULUS_LOCAL_REPEATED_NULL_THEN_DISJOINT_HLU_MODE_B",
            "form":request.get("form"),"sample_size":n,"stage1":first,
            "stage2":{"iterations":iterations,"max_weight_change":change,
                      "dimension_correlation":dc.tolist(),"estimate":estimate},
            "bootstrap":{"requested":draws,"valid":valid,"failures":dict(failures),"seed":seed,
                         "intervals":intervals,"sign_policy":"POSITIVE_KEYED_SUM_EACH_REFIT",
                         "resampling_unit":"COMPLETE_RESPONDENT_ROW",
                         "inference_status":"COMPLETE_PERCENTILE_BOOTSTRAP" if intervals is not None else "NOT_ESTABLISHED"},
            "limitation":"Explicit local two-stage convention, fixed external single scores, no original SmartPLS project, item keys, preprocessing or author bootstrap parity. In-sample structural association, not causal or predictive validation.",
            "grade_promotion":False}
