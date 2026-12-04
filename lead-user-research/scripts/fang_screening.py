"""Fang-inspired candidate-screening comparison with explicit temporal holdout.

Source preview names RF, NB and LightGBM, not the original feature definitions
or settings. This is a declared local comparison, not a reconstruction.
"""
from datetime import date
import math


def fang_candidate_screening(request):
    design=request.get("design",{})
    for k in ("authorized_feature_coding","independent_labels_attested","feature_availability_attested","split_frozen_before_evaluation"):
        if design.get(k) is not True: raise ValueError("Missing design attestation: "+k)
    def name(x): return isinstance(x,str) and bool(x.strip())
    for k in ("feature_basis","label_basis","split_id"):
        if not name(design.get(k)): raise ValueError("Declare "+k)
    def day(x):
        if not isinstance(x,str): raise ValueError("ISO date required")
        d=date.fromisoformat(x)
        if d.isoformat()!=x: raise ValueError("Canonical ISO date required")
        return d
    cutoff=day(design.get("training_cutoff")); asof=day(design.get("evaluation_cutoff"))
    if cutoff>=asof: raise ValueError("Require strictly later evaluation window")
    features=request.get("feature_names")
    if not isinstance(features,list) or not 1<=len(features)<=100 or not all(name(x) for x in features) or len(set(features))!=len(features):
        raise ValueError("Unique declared numeric feature names required")
    seed=request.get("seed"); threshold=request.get("threshold")
    if type(seed) is not int or not 0<=seed<=2147483647 or type(threshold) not in (int,float) or not math.isfinite(threshold) or not 0<threshold<1:
        raise ValueError("Declare seed and threshold in (0,1)")
    rows=request.get("rows")
    if not isinstance(rows,list) or not 12<=len(rows)<=20000: raise ValueError("Bounded screening rows required")
    seen=set(); buckets={k:[] for k in ("TRAIN","HOLDOUT","CANDIDATE")}
    for row in rows:
        ident=row.get("entity_id"); split=row.get("split"); vector=row.get("vector")
        if not name(ident) or ident in seen or split not in buckets:
            raise ValueError("One row per entity across all splits; unique IDs required")
        seen.add(ident)
        if not isinstance(vector,list) or len(vector)!=len(features):
            raise ValueError("Aligned features required")
        try:
            if any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1e12 for x in vector):
                raise ValueError("Finite bounded complete features required; unknown is not zero")
        except OverflowError as e: raise ValueError("Finite bounded complete features required") from e
        when=day(row.get("feature_as_of"))
        if split=="TRAIN" and when>cutoff or split!="TRAIN" and not cutoff<when<=asof:
            raise ValueError("Feature dates violate frozen temporal split")
        label=row.get("label")
        if split=="CANDIDATE":
            if label is not None or row.get("label_as_of") is not None: raise ValueError("Candidates cannot include labels")
        else:
            if type(label) is not int or label not in (0,1): raise ValueError("Externally adjudicated binary labels required")
            label_day=day(row.get("label_as_of"))
            if not when<=label_day<=(cutoff if split=="TRAIN" else asof):
                raise ValueError("Label dates violate temporal availability")
        buckets[split].append((ident,vector,label))
    for split in ("TRAIN","HOLDOUT"):
        if len(buckets[split])<6 or set(r[2] for r in buckets[split])!={0,1}:
            raise ValueError("Both classes required in separate train and holdout")
    try:
        import numpy as np
        import sklearn
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.naive_bayes import GaussianNB
        from sklearn.metrics import roc_auc_score, average_precision_score
        import lightgbm
        from lightgbm import LGBMClassifier
    except ImportError as e:
        raise ValueError("Screening comparison requires scikit-learn and LightGBM") from e
    train,held,candidates=[sorted(buckets[k]) for k in ("TRAIN","HOLDOUT","CANDIDATE")]
    X=np.asarray([r[1] for r in train]); y=np.asarray([r[2] for r in train])
    H=np.asarray([r[1] for r in held]); truth=[r[2] for r in held]
    C=np.asarray([r[1] for r in candidates])
    if not np.any(np.ptp(X,axis=0)>0): raise ValueError("Training features have no variation")
    models={
        "RANDOM_FOREST":RandomForestClassifier(n_estimators=100,max_depth=8,min_samples_leaf=2,random_state=seed,n_jobs=1),
        "GAUSSIAN_NB":GaussianNB(var_smoothing=1e-9),
        "LIGHTGBM":LGBMClassifier(n_estimators=100,max_depth=8,num_leaves=31,min_child_samples=5,
                                  random_state=seed,n_jobs=1,verbosity=-1,deterministic=True,force_col_wise=True)}
    def scores(model,data):
        values=model.predict_proba(data)[:,list(model.classes_).index(1)].tolist()
        if any(not math.isfinite(v) or not 0<=v<=1 for v in values): raise ValueError("Invalid native classifier score")
        return values
    def divide(a,b): return a/b if b else None
    results={}
    for key,model in models.items():
        model.fit(X,y)
        s=scores(model,H)
        predicted=[int(v>=threshold) for v in s]
        tp=sum(a==b==1 for a,b in zip(truth,predicted,strict=True))
        tn=sum(a==b==0 for a,b in zip(truth,predicted,strict=True))
        fp=sum(a==0 and b==1 for a,b in zip(truth,predicted,strict=True))
        fn=sum(a==1 and b==0 for a,b in zip(truth,predicted,strict=True))
        ranked=[] if not candidates else sorted(
            [{"entity_id":r[0],"routing_score":v} for r,v in zip(candidates,scores(model,C),strict=True)],
            key=lambda r:(-r["routing_score"],r["entity_id"]))
        results[key]={"holdout":{"tp":tp,"tn":tn,"fp":fp,"fn":fn,"precision":divide(tp,tp+fp),
                       "recall":divide(tp,tp+fn),"f1":divide(2*tp,2*tp+fp+fn),
                       "roc_auc":float(roc_auc_score(truth,s)),
                       "average_precision":float(average_precision_score(truth,s)),
                       "brier":sum((a-b)**2 for a,b in zip(truth,s,strict=True))/len(s),
                       "rows":[{"entity_id":r[0],"label":r[2],"routing_score":v} for r,v in zip(held,s,strict=True)]},
                      "candidate_ranking":ranked}
    return {"method":"FANG_INSPIRED_DECLARED_FEATURE_CLASSIFIER_COMPARISON",
            "versions":{"scikit_learn":sklearn.__version__,"lightgbm":lightgbm.__version__,"numpy":np.__version__},
            "n":{k:len(v) for k,v in buckets.items()},"seed":seed,"threshold":threshold,
            "holdout_prevalence":sum(truth)/len(truth),"models":results,
            "limitation":"Fixed local RF/Gaussian NB/LightGBM settings, not author features or settings. Temporal/entity split and independent labels are attested, not proven; label validity and leakage require review. Scores route inspection only, never LU1/LU2 qualification or calibrated probability.",
            "grade_promotion":False}
