"""Analytical exchangeable-branch controls for the repeated-indicator PLS null model."""
from itertools import product
from math import sqrt
import json

FACETS=("ideas","information","experience","problems","needs","gains")
N=64

def control(full):
    per_facet=5 if full else 1
    per_branch=3*per_facet
    facet_items={f:[f"{f}_{i+1}" for i in range(per_facet)] for f in FACETS}
    order=[v for f in FACETS for v in facet_items[f]]
    blocks={f:v for f,v in facet_items.items()} if full else {}
    blocks["AoT"]=order[:per_branch]
    blocks["HBE"]=order[per_branch:]
    blocks["Lead userness"]=order
    index={v:i for i,v in enumerate(order)}
    branch=lambda v: int(index[v]>=per_branch)
    branch_r=(.2,.5)
    def rho(a,b):
        if a==b: return 1.
        return branch_r[branch(a)] if branch(a)==branch(b) else .1
    # Positive within-branch exchangeability forces equal provisional weights
    # at each follower block. The root is an exact weighted sum of its two
    # immediate component scores and its Mode B update reproduces its initial
    # equal item weights. Thus normalized equal weights are an analytic fixed point.
    sums={k:sqrt(sum(rho(x,y) for x,y in product(v,repeat=2))) for k,v in blocks.items()}
    compound={k:{i:1/sums[k] for i in v} for k,v in blocks.items()}
    loadings={k:{i:sum(rho(i,j) for j in v)/sums[k] for i in v} for k,v in blocks.items()}
    def corr(a,b): return sum(rho(x,y) for x,y in product(blocks[a],blocks[b]))/(sums[a]*sums[b])
    parents={"Lead userness":["AoT","HBE"]}
    if full:
        parents.update(AoT=list(FACETS[:3]),HBE=list(FACETS[3:]))
    paths={k:{j:sums[j]/sums[k] for j in pred} for k,pred in parents.items()}
    r2={k:1. for k in parents}
    path_vif={}
    for k,pred in parents.items():
        p=len(pred)
        c=corr(*pred[:2])
        # Every incoming predictor Gram is exchangeable (automatically for two).
        path_vif[k]={j:(1+(p-2)*c)/((1-c)*(1+(p-1)*c)) for j in pred}
    item_vif={}
    for k,v in blocks.items():
        if k=="Lead userness":
            a=1+(per_branch-1)*branch_r[0]
            b=1+(per_branch-1)*branch_r[1]
            cross=.1*per_branch
            diag=[b/(a*b-cross**2),a/(a*b-cross**2)]
            item_vif[k]={j:(1-1/per_branch)/(1-branch_r[branch(j)])+diag[branch(j)]/per_branch for j in v}
        elif k in parents:
            r=branch_r[branch(v[0])]
            length=len(v)
            item_vif[k]={j:(1+(length-2)*r)/((1-r)*(1+(length-1)*r)) for j in v}
    quality={}
    if full:
        for f in FACETS:
            vals=list(loadings[f].values())
            quality[f]={"ave":sum(x*x for x in vals)/len(vals),
                        "composite_reliability":sum(vals)**2/(sum(vals)**2+sum(1-x*x for x in vals))}
    rows=[]
    for i in range(N):
        h=lambda j: 1 if (i&j).bit_count()%2==0 else -1
        data={j:4+1.5*(sqrt(.1)*h(1) + sqrt(branch_r[branch(j)]-.1)*h(2+branch(j))
                        + sqrt(1-branch_r[branch(j)])*h(index[j]+4)) for j in order}
        rows.append(data)
    scores={k:[sum(((row[j]-4)/1.5)/sums[k] for j in v) for row in rows] for k,v in blocks.items()}
    return {"facets":facet_items,"rows":rows,"blocks":blocks,"weights":compound,"loadings":loadings,
            "paths":paths,"r_squared":r2,"vif_incoming":path_vif,"vif_items":item_vif,"quality":quality,
            "scores":scores}
if __name__=="__main__":
    result={mode: {k:v for k,v in control(mode=="FULL_30").items() if k not in {"rows","scores"}}
            for mode in ("FULL_30","SHORT_6")}
    print(json.dumps(result,indent=2))
