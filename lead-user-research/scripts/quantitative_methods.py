"""Auditable exploratory kernels; no result confers LU or evidence authority."""
from __future__ import annotations
import argparse
import json
import math
import statistics
from collections import deque
from pathlib import Path


def vectors(rows):
    if not isinstance(rows, list) or not rows or len(rows) > 500:
        raise ValueError("Provide 1–500 explicitly selected rows")
    result = {}
    width = None
    for row in rows:
        key, x = row["id"], row["vector"]
        if not isinstance(key, str) or not key or key in result:
            raise ValueError("Unique nonempty row IDs required")
        if not isinstance(x, list) or not x or any(type(v) not in (int, float) or not math.isfinite(v) for v in x):
            raise ValueError("Complete finite numeric vectors required; unknown is not zero")
        width = len(x) if width is None else width
        if len(x) != width:
            raise ValueError("Vector dimensions differ")
        result[key] = tuple(map(float, x))
    return result


def ward(rows):
    """Ward increase in within-cluster SSE, Euclidean feature space only."""
    data = vectors(rows)
    groups = {i: (1, data[key]) for i, key in enumerate(sorted(data))}
    leaves = sorted(data)
    merges = []
    # A bounded reference implementation, not a large-corpus index.
    while len(groups) > 1:
        keys = sorted(groups)
        def delta(a, b):
            n, x = groups[a]
            m, y = groups[b]
            return n*m/(n+m)*math.fsum((u-v)**2 for u,v in zip(x,y))
        cost, a, b = min((delta(a,b),a,b) for i,a in enumerate(keys) for b in keys[i+1:])
        n,x = groups.pop(a)
        m,y = groups.pop(b)
        parent = len(leaves)+len(merges)
        groups[parent] = (n+m, tuple((n*u+m*v)/(n+m) for u,v in zip(x,y)))
        merges.append({"left":a,"right":b,"id":parent,"delta_sse":cost,
                       "scipy_ward_height":math.sqrt(2*cost),"size":n+m})
    return {"leaves":leaves,"merges":merges,"metric":"squared_euclidean_increase_in_SSE"}


def semantic_neighbors(rows, k):
    """Exact cosine neighbors with deterministic ties; descriptive, not Descartes replication."""
    data = vectors(rows)
    if type(k) is not int or not 1 <= k <= len(data)-1:
        raise ValueError("k must be 1..n-1")
    unit = {}
    for key,x in data.items():
        norm = math.hypot(*x)
        if not norm or not math.isfinite(norm):
            raise ValueError("Zero or nonfinite vector norm")
        unit[key] = tuple(v/norm for v in x)
    return {a:[{"id":b,"cosine":score} for score,b in sorted(
        ((max(-1.,min(1.,math.fsum(x*y for x,y in zip(unit[a],unit[b])))),b)
         for b in unit if a!=b),key=lambda p:(-p[0],p[1]))[:k]] for a in sorted(unit)}


def betweenness(nodes, edges, directed=False):
    """Brandes unweighted shortest-path betweenness; explicit observed graph."""
    if type(directed) is not bool or not isinstance(nodes,list) or not nodes or any(
        not isinstance(x,str) or not x for x in nodes) or len(set(nodes))!=len(nodes):
        raise ValueError("Unique explicit node IDs and boolean directed required")
    adj={x:set() for x in nodes}
    for a,b in edges:
        if a not in adj or b not in adj or a==b:
            raise ValueError("Invalid edge")
        adj[a].add(b)
        if not directed: adj[b].add(a)
    out=dict.fromkeys(nodes,0.)
    for s in sorted(nodes):
        pred={x:[] for x in nodes}
        sigma=dict.fromkeys(nodes,0)
        sigma[s]=1
        dist={s:0}
        queue=deque([s])
        stack=[]
        while queue:
            v=queue.popleft()
            stack.append(v)
            for w in sorted(adj[v]):
                if w not in dist:
                    dist[w]=dist[v]+1
                    queue.append(w)
                if dist[w]==dist[v]+1:
                    sigma[w]+=sigma[v]
                    pred[w].append(v)
        dep=dict.fromkeys(nodes,0.)
        while stack:
            w=stack.pop()
            for v in pred[w]:
                dep[v]+=sigma[v]/sigma[w]*(1+dep[w])
            if w!=s: out[w]+=dep[w]
    n=len(nodes)
    denom=(n-1)*(n-2)
    return {"raw":{k:v if directed else v/2 for k,v in out.items()},
            "normalized":{k:v/denom if denom>0 else 0. for k,v in out.items()},
            "directed":directed,"node_count":n}


def observed_route_yield(rows):
    """Descriptive success/cost comparison; no imputed EV or claim of optimality."""
    routes={}
    seen=set()
    units=set()
    for r in rows:
        key,route,cost,success=r["trial_id"],r["route"],r["cost"],r["success"]
        if not isinstance(key,str) or not key or key in seen or not isinstance(route,str) or not route:
            raise ValueError("Unique trial IDs and route required")
        if type(cost) not in (int,float) or not math.isfinite(cost) or cost<=0 or type(success) is not bool:
            raise ValueError("Positive measured cost and independently adjudicated boolean success required")
        if not isinstance(r["cost_unit"],str) or not r["cost_unit"]:
            raise ValueError("Declare cost unit")
        units.add(r["cost_unit"])
        seen.add(key)
        routes.setdefault(route,[]).append((cost,success))
    if len(units)!=1:
        raise ValueError("Use one common cost unit; no empty comparison")
    return {"cost_unit":next(iter(units)),"routes":{k:{"n":len(v),"successes":sum(s for _,s in v),
        "cost":math.fsum(c for c,_ in v),"successes_per_cost":sum(s for _,s in v)/math.fsum(c for c,_ in v)}
        for k,v in sorted(routes.items())},"limitation":"Descriptive yield; selection, dependence, information value and uncertainty not resolved."}


def run(request):
    op=request["operation"]
    if op=="ward": result=ward(request["rows"])
    elif op=="semantic_neighbors": result=semantic_neighbors(request["rows"],request["k"])
    elif op=="betweenness": result=betweenness(request["nodes"],request["edges"],request.get("directed",False))
    elif op=="route_yield": result=observed_route_yield(request["rows"])
    else:
        from quantitative_extensions import OPERATIONS
        from paper_procedures import OPERATIONS as paper_ops
        ops={**OPERATIONS,**paper_ops}
        if op not in ops: raise ValueError("Unknown operation")
        result=ops[op](request)
    return {"operation":op,"evidence_role":"EXPLORATORY_ANALYSIS","grade_promotion":False,"result":result}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    result=run(json.loads(args.input.read_text(encoding="utf-8")))
    with args.output.open("x",encoding="utf-8") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__": main()
