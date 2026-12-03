"""Paulus et al. 2025 §6: fixed-score OLS and supplied model-specific scores.
Not SmartPLS fitting, author bootstrap, or predictive validation.
"""
import math
import hashlib
import json


def paulus_inventory_comparison(request):
    import numpy as np
    from scipy.stats import t
    mode = request.get("mode")
    if mode not in ("FIXED_SCORES", "DECLARED_MODEL_SPECIFIC_SCORES") or request.get("complete_case_attested") is not True:
        raise ValueError("Declare score mode and attest common complete cases")
    def names(key, lo, hi):
        a = request.get(key)
        if not isinstance(a,list) or not lo<=len(a)<=hi or any(not isinstance(x,str) or not x.strip() for x in a) or len(set(a))!=len(a):
            raise ValueError("Invalid column names: "+key)
        return a
    invs=names("inventories",2,8)
    controls=names("control_names",1,20)
    outcomes=names("outcome_names",1,2)
    if "HLU" not in invs or any("+" in k for k in invs) or len(set(invs+controls+outcomes))!=len(invs+controls+outcomes):
        raise ValueError("Require HLU and disjoint column names")
    models={k:[k] for k in invs}
    models.update({"HLU+"+k:["HLU",k] for k in invs if k!="HLU"})
    rows=request.get("rows")
    if not isinstance(rows,list) or not len(controls)+3<len(rows)<=100000:
        raise ValueError("Require residual degrees of freedom and bounded rows")
    basis=request.get("score_basis")
    def nonblank(x): return isinstance(x,str) and bool(x.strip())
    if mode=="FIXED_SCORES":
        if not nonblank(basis): raise ValueError("Declare frozen score basis")
    elif not isinstance(basis,dict) or set(basis)!=set(models) or not all(nonblank(x) for x in basis.values()):
        raise ValueError("Declare upstream score basis for every model")
    def read(obj,keys):
        if not isinstance(obj,dict) or set(obj)!=set(keys): raise ValueError("Supply exact declared columns")
        try:
            if any(type(obj[k]) not in (int,float) or not math.isfinite(obj[k]) or abs(obj[k])>1e100 for k in keys):
                raise ValueError("Finite bounded scores required")
        except OverflowError as e: raise ValueError("Finite bounded scores required") from e
        return [float(obj[k]) for k in keys]
    ids=set(); zs=[]; xs={k:[] for k in models}; ys={k:[] for k in models}
    for row in rows:
        ident=row.get("respondent_id")
        if not nonblank(ident) or ident in ids: raise ValueError("Unique respondent IDs required")
        ids.add(ident); zs.append(read(row.get("controls"),controls))
        if mode=="FIXED_SCORES":
            vals=dict(zip(invs,read(row.get("inventories"),invs),strict=True))
            y=read(row.get("outcomes"),outcomes)
            for k,cols in models.items():
                xs[k].append([vals[c] for c in cols]); ys[k].append(y)
        else:
            supplied=row.get("model_scores")
            if not isinstance(supplied,dict) or set(supplied)!=set(models): raise ValueError("Supply every model on common rows")
            for k,cols in models.items():
                xs[k].append(read(supplied[k].get("inventories"),cols)); ys[k].append(read(supplied[k].get("outcomes"),outcomes))
    n=len(rows)
    def standardize(a):
        a=np.array(a,dtype=float); scale=np.max(np.abs(a),axis=0)
        if np.any(scale==0): raise ValueError("Constant column")
        a/=scale; a-=a.mean(axis=0); sd=np.sqrt(np.mean(a*a,axis=0))
        if np.any(sd<=1e-14): raise ValueError("Constant or unresolved column")
        return a/sd
    z=standardize(zs)
    def fit(x,y):
        beta,_,rank,s=np.linalg.lstsq(x,y,rcond=None)
        if rank!=x.shape[1] or s[-1]/s[0]<1e-10: raise ValueError("Rank-deficient or ill-conditioned model")
        err=y-x@beta; total=float(y@y); sse=float(err@err)
        if sse<=total*1e-24: raise ValueError("Effect size and classical t undefined for effectively perfect fit")
        return beta,sse,total,n-x.shape[1]
    result={}
    for key,cols in models.items():
        x=np.column_stack((np.ones(n),z,standardize(xs[key])))
        ymat=standardize(ys[key])
        per={}
        for j,outcome in enumerate(outcomes):
            y=ymat[:,j]; b,sse,sst,df=fit(x,y)
            _,upper=np.linalg.qr(x,mode="reduced"); inv=np.linalg.solve(upper,np.eye(x.shape[1]))
            _,ctrl,_,_=fit(x[:,:1+len(controls)],y)
            paths={}
            for i,name in enumerate(cols,1+len(controls)):
                _,red,_,_=fit(np.delete(x,i,axis=1),y)
                if red-sse < -1e-10*sst: raise ValueError("Nested SSE ordering failed")
                se=math.sqrt(sse/df*float(inv[i]@inv[i])); stat=float(b[i])/se
                paths[name]={"standardized_beta":float(b[i]),"classical_t":stat,
                             "classical_p":float(2*t.sf(abs(stat),df)),
                             "f2_within_fixed_model_scores":max(0.,red-sse)/sse,
                             "r2_without_inventory":1-red/sst}
            digest=hashlib.sha256(json.dumps([row[j] for row in ys[key]],separators=(",",":")).encode()).hexdigest()
            per[outcome]={"r2":1-sse/sst,"controls_only_r2":1-ctrl/sst,"residual_df":df,"paths":paths,"outcome_score_sha256":digest}
        result[key]={"inventories":cols,"score_basis":basis if mode=="FIXED_SCORES" else basis[key],"outcomes":per}
    comparisons={}
    for other in invs:
        if other=="HLU": continue
        key="HLU+"+other; comparisons[key]={}
        for outcome in outcomes:
            a=result[key]["outcomes"][outcome]; b=result["HLU"]["outcomes"][outcome]; delta=a["r2"]-b["r2"]
            fixed=mode=="FIXED_SCORES"
            if fixed and delta < -1e-10: raise ValueError("Fixed-score nesting failed")
            comparisons[key][outcome]={"descriptive_joint_minus_hlu_r2":delta,
                "same_raw_outcome_scores":a["outcome_score_sha256"]==b["outcome_score_sha256"],
                "nested_fixed_score_comparison":fixed,
                "cross_model_f2":a["paths"][other]["f2_within_fixed_model_scores"] if fixed else None}
    return {"method":"PAULUS_SECTION_6_STANDARDIZED_OLS_ADAPTATION","mode":mode,"n":n,"model_count":len(models),
            "models":result,"comparisons":comparisons,"grade_promotion":False,
            "limitation":"In-sample OLS on declared scores, classical independent homoskedastic errors. Model-specific upstream scores are supplied, not fitted. Cross-model refit differences are descriptive, not nested f2. No SmartPLS, bootstrap or predictive/source-data reproduction."}
