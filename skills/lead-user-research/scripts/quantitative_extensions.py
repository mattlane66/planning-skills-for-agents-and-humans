"""Research measurement extensions. All inputs are declared and no score qualifies a lead user."""
from __future__ import annotations
import math
import random
import statistics as st
from collections import defaultdict
from quantitative_methods import ward, vectors, betweenness, observed_route_yield


def num(x):
    if type(x) not in (int,float) or not math.isfinite(x):
        raise ValueError("Expected finite number")
    return float(x)


def quantile(values,p):
    x=sorted(values)
    i=p*(len(x)-1)
    lo,hi=math.floor(i),math.ceil(i)
    return x[lo]+(i-lo)*(x[hi]-x[lo])


def sampling(request):
    draws,seed=request["draws"],request["seed"]
    if type(draws) is not int or not 100<=draws<=20000 or type(seed) is not int:
        raise ValueError("Declare seed and 100–20000 draws")
    return draws,random.Random(seed)


def ward_cut(rows,k):
    tree=ward(rows)
    n=len(tree["leaves"])
    if type(k) is not int or not 1<=k<=n:
        raise ValueError("Invalid cluster count")
    clusters={i:{key} for i,key in enumerate(tree["leaves"])}
    for m in tree["merges"][:n-k]:
        clusters[m["id"]]=clusters.pop(m["left"])|clusters.pop(m["right"])
    return {key:min(group) for group in clusters.values() for key in group}


def cluster_sensitivity(request):
    """Compare predeclared feature encodings with adjusted Rand agreement."""
    rows=request["rows"]
    alt=request["alternative_rows"]
    a,b=ward_cut(rows,request["k"]),ward_cut(alt,request["k"])
    if set(a)!=set(b):
        raise ValueError("Same episode IDs required")
    counts=defaultdict(int)
    aa=defaultdict(int)
    bb=defaultdict(int)
    for key in a:
        counts[a[key],b[key]]+=1
        aa[a[key]]+=1
        bb[b[key]]+=1
    def pairs(n): return n*(n-1)/2
    n=pairs(len(a))
    s=sum(pairs(v) for v in counts.values())
    x,y=sum(pairs(v) for v in aa.values()),sum(pairs(v) for v in bb.values())
    expected=x*y/n if n else 0
    denom=(x+y)/2-expected
    return {"baseline":a,"alternative":b,"adjusted_rand":(s-expected)/denom if denom else 1.,
            "n":len(a),"note":"Sensitivity to supplied encodings, not a population-stability guarantee."}


def graph_sensitivity(request):
    """Remove each declared edge in turn; compare rankings and brokerage bounds."""
    nodes,edges=request["nodes"],request["edges"]
    if len(nodes)>100 or len(edges)>300:
        raise ValueError("Bounded leave-one-edge-out reference calculation")
    directed=request.get("directed",False)
    baseline=betweenness(nodes,edges,directed)["normalized"]
    canonical=[tuple(e) if directed else tuple(sorted(e)) for e in edges]
    if len(set(canonical))!=len(canonical):
        raise ValueError("Deduplicate edges first")
    runs=[baseline]+[betweenness(nodes,edges[:i]+edges[i+1:],directed)["normalized"]
                     for i in range(len(edges))]
    return {"n_edges":len(edges),"baseline":baseline,"bounds":{
        key:[min(r[key] for r in runs),max(r[key] for r in runs)] for key in nodes},
        "note":"Observed-edge deletion sensitivity, not missing-network identification."}


def screening_audit(request):
    """Independent binary labels with explicit unknowns and rare-case stratum."""
    rows=request["rows"]
    seen=set()
    strata=defaultdict(lambda:[0,0,0,0,0])
    for r in rows:
        key=r["id"]
        if not isinstance(key,str) or not key or key in seen:
            raise ValueError("Unique row IDs required")
        seen.add(key)
        pred,truth=r["selected"],r["label"]
        if type(pred) is not bool or truth is not None and type(truth) is not bool:
            raise ValueError("Boolean selection; label boolean or null")
        group=r["stratum"]
        if not isinstance(group,str) or not group: raise ValueError("Declare stratum")
        idx=4 if truth is None else 0 if pred and truth else 1 if pred else 2 if truth else 3
        strata[group][idx]+=1
    def summary(v):
        tp,fp,fn,tn,u=v
        return {"tp":tp,"fp":fp,"fn":fn,"tn":tn,"unknown":u,
                "precision":tp/(tp+fp) if tp+fp else None,
                "recall":tp/(tp+fn) if tp+fn else None,
                "f1":2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None}
    if not strata: raise ValueError("No audit rows")
    return {"strata":{k:summary(v) for k,v in sorted(strata.items())},
            "adjudicated_only":summary([sum(v[i] for v in strata.values()) for i in range(5)]),
            "note":"Metrics conditional on adjudicated rows; not population recall under selective labeling."}


def route_bootstrap(request):
    """Compare actual route yields using independent whole search sessions."""
    rows=request["rows"]
    if request["independent_sessions_attested"] is not True:
        raise ValueError("Independent sessions required")
    overall=observed_route_yield(rows)
    draws,rng=sampling(request)
    groups=defaultdict(lambda:defaultdict(list))
    for row in rows:
        session=row["session_id"]
        if not isinstance(session,str) or not session: raise ValueError("Declare session_id")
        groups[row["route"]][session].append(row)
    results={}
    for route,sessions in sorted(groups.items()):
        s=[(sum(r["success"] for r in rr),sum(r["cost"] for r in rr)) for _,rr in sorted(sessions.items())]
        values=[]
        if len(s)>=2:
            for _ in range(draws):
                sample=rng.choices(s,k=len(s))
                values.append(sum(a for a,b in sample)/sum(b for a,b in sample))
        results[route]={"independent_sessions":len(s),"yield":overall["routes"][route]["successes_per_cost"],
                        "percentile_95":[quantile(values,.025),quantile(values,.975)] if values else None}
    return {"routes":results,"cost_unit":overall["cost_unit"],"draws":draws,"seed":request["seed"],
            "note":"Descriptive per-route intervals. Not a causal or adaptive-policy comparison."}


def decision_information(request):
    """Finite predeclared Bayesian decision problem: EVSI and net value in common units."""
    states=request["states"]
    prior=request["prior"]
    actions=request["utilities"]
    if not states or len(set(states))!=len(states) or set(prior)!=set(states) or not actions:
        raise ValueError("Declare unique states, prior and action utilities")
    p={s:num(prior[s]) for s in states}
    if min(p.values())<0 or not math.isclose(sum(p.values()),1,abs_tol=1e-9):
        raise ValueError("Prior must sum to one")
    u={}
    for a,v in actions.items():
        if set(v)!=set(states): raise ValueError("Utilities must span states")
        u[a]={s:num(v[s]) for s in states}
    baseline=max(sum(p[s]*v[s] for s in states) for v in u.values())
    out={}
    for test in request["tests"]:
        name=test["id"]
        if name in out: raise ValueError("Duplicate test")
        likelihood=test["likelihood"]
        if set(likelihood)!=set(states): raise ValueError("Likelihood must span states")
        outcomes=set(likelihood[states[0]])
        if not outcomes: raise ValueError("Empty observations")
        for s in states:
            if set(likelihood[s])!=outcomes: raise ValueError("Outcome sets differ")
            ll=[num(x) for x in likelihood[s].values()]
            if min(ll)<0 or not math.isclose(sum(ll),1,abs_tol=1e-9): raise ValueError("Invalid likelihood")
        value=sum(max(sum(p[s]*likelihood[s][o]*v[s] for s in states) for v in u.values())
                  for o in sorted(outcomes))
        cost=num(test["cost"])
        if cost<0: raise ValueError("Negative cost")
        evsi=max(0.,value-baseline)
        out[name]={"evsi":evsi,"net_value":evsi-cost,"cost":cost}
    return {"baseline_expected_utility":baseline,"tests":out,"units":request["utility_unit"],
            "note":"Conditional on explicitly supplied prior, likelihood and utilities; not measured truth or a paper replication."}


def keyed_scale(request):
    """Generic authorized keyed item means and complete-case alpha; not a Paulus scoring claim."""
    if request["authorized_key_and_actual_responses_attested"] is not True:
        raise ValueError("Authorized scoring key and real responses required")
    low,high=map(num,request["range"])
    if low>=high: raise ValueError("Invalid response range")
    facets=request["facets"]
    keys={}
    for facet,items in facets.items():
        if not isinstance(items,dict) or not items: raise ValueError("Facet requires item keys")
        for item,reverse in items.items():
            if item in keys or type(reverse) is not bool: raise ValueError("Unique item keys and boolean reversal")
            keys[item]=reverse
    seen=set()
    values=[]
    summaries=[]
    for r in request["respondents"]:
        key=r["id"]
        if not isinstance(key,str) or not key or key in seen: raise ValueError("Unique respondent IDs")
        seen.add(key)
        if set(r["items"])-set(keys): raise ValueError("Unknown item")
        row={}
        for item,reverse in keys.items():
            v=r["items"].get(item)
            if v is not None:
                v=num(v)
                if not low<=v<=high: raise ValueError("Out-of-range response")
                row[item]=low+high-v if reverse else v
        values.append(row)
        summaries.append({"id":key,"facets":{f:st.mean(row[i] for i in items) if set(items)<=set(row) else None
                                            for f,items in facets.items()}})
    reliability={}
    for f,items in facets.items():
        complete=[r for r in values if set(items)<=set(r)]
        alpha=None
        if len(complete)>=2 and len(items)>=2:
            var=st.variance(sum(r[i] for i in items) for r in complete)
            if var>0:
                alpha=len(items)/(len(items)-1)*(1-sum(st.variance(r[i] for r in complete) for i in items)/var)
        reliability[f]={"n_complete":len(complete),"alpha":alpha}
    return {"respondents":summaries,"reliability":reliability,
            "note":"Generic keyed means and alpha only. Use exact published instrument/scoring separately; no qualification or factor validity."}


def matched_review(request):
    """Paired independent reviewer outcomes with separate novelty/applicability and exact sign test."""
    rows=request["rows"]
    seen=set()
    results={}
    for row in rows:
        key=row["id"]
        if not isinstance(key,str) or not key or key in seen: raise ValueError("Unique review pair IDs")
        seen.add(key)
    for metric in request["metrics"]:
        diffs=[num(r["candidate"][metric])-num(r["baseline"][metric]) for r in rows]
        if not diffs: raise ValueError("Empty paired comparison")
        wins=sum(d>0 for d in diffs); losses=sum(d<0 for d in diffs); n=wins+losses
        p=min(1.,2*sum(math.comb(n,i) for i in range(min(wins,losses)+1))/2**n) if n else None
        results[metric]={"n":len(diffs),"mean_difference":st.mean(diffs),"wins":wins,"losses":losses,
                         "ties":len(diffs)-n,"two_sided_sign_p":p}
    return {"metrics":results,"note":"Independent matched units and preregistered endpoints needed; no multiple-testing correction."}


OPERATIONS={"cluster_sensitivity":cluster_sensitivity,"graph_sensitivity":graph_sensitivity,
            "screening_audit":screening_audit,"route_bootstrap":route_bootstrap,
            "decision_information":decision_information,"keyed_scale":keyed_scale,"matched_review":matched_review}
