"""Native reference RSKC 2.4.2 (Kondo et al. 2016), Fang et al. 2024 §5 component.

External R runtime; no installation, remote calls or source data collection.
The source algorithm labels trimmed rows; preserve both trim sets and do
not treat rare/outlying observations as disqualified lead users.
"""
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

PIN="2.4.2"
SOURCE_SHA="d2937c0f910d31731c8784eeee7da92f0911dfd7"


def robust_sparse_need_clusters(request):
    if request.get("coding_basis_attested") is not True:
        raise ValueError("Attest authorized coding and explicit missingness")
    features=request.get("feature_names")
    rows=request.get("rows")
    def nonblank(s): return isinstance(s,str) and bool(s.strip())
    if not nonblank(request.get("coding_basis")): raise ValueError("Declare coding basis")
    if not isinstance(features,list) or not 2<=len(features)<=100 or not all(nonblank(x) for x in features) or len(set(features))!=len(features):
        raise ValueError("Declare unique ordered feature columns")
    if not isinstance(rows,list) or not 4<=len(rows)<=2000: raise ValueError("Bounded nonempty coded rows required")
    n,p=len(rows),len(features)
    k,starts,seed=request.get("k"),request.get("nstart"),request.get("seed")
    alpha,l1=request.get("alpha"),request.get("l1")
    if (type(k) is not int or not 2<=k<=min(20,n-2)
            or type(starts) is not int or not 1<=starts<=200
            or type(seed) is not int or not 0<=seed<=2147483647
            or n*p*k*starts>10000000):
        raise ValueError("Bound clusters, starts and seed")
    if (type(alpha) not in (int,float) or not math.isfinite(alpha) or not 0<alpha<.5
            or type(l1) not in (int,float) or not math.isfinite(l1) or not 1<l1<=math.sqrt(p)):
        raise ValueError("Declare robust sparse alpha and nondegenerate L1 bound")
    trimmed=math.floor(n*alpha)
    if trimmed<1 or n-2*trimmed<k: raise ValueError("Insufficient retained rows after both trim stages")
    scaling,correlation=request.get("scaling"),request.get("correlation")
    if type(scaling) is not bool or type(correlation) is not bool:
        raise ValueError("Declare source scaling and correlation options")
    ids=[]; seen=set(); matrix=[]
    for row in rows:
        ident=row.get("id"); vals=row.get("vector")
        if not nonblank(ident) or ident in seen or not isinstance(vals,list) or len(vals)!=p:
            raise ValueError("Unique row IDs and aligned feature vectors required")
        seen.add(ident); ids.append(ident); valid=[]
        for x in vals:
            if x is None: continue
            try:
                if type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1e50: raise ValueError("Finite bounded numeric features or null")
            except OverflowError as e: raise ValueError("Finite bounded numeric features or null") from e
            valid.append(x)
        if not valid or (correlation and len(set(valid))<2): raise ValueError("Row has no usable features or correlation variance")
        matrix.append(vals)
    for col in zip(*matrix,strict=True):
        if len(set(v for v in col if v is not None))<2: raise ValueError("Each feature must have observed variation")
    rscript=shutil.which("Rscript")
    if not rscript: raise ValueError("Reference RSKC requires Rscript and installed RSKC 2.4.2")
    helper=Path(__file__).with_name("rskc_reference.R")
    with tempfile.TemporaryDirectory(prefix="lur-rskc-") as tmp:
        path=Path(tmp); inp=path/"matrix.tsv"
        inp.write_text("\n".join("\t".join("NA" if v is None else repr(float(v)) for v in row) for row in matrix)+"\n",encoding="utf-8")
        args=[rscript,"--vanilla",str(helper),str(inp),str(path),str(k),str(alpha),str(l1),str(starts),str(seed),
              "TRUE" if scaling else "FALSE","TRUE" if correlation else "FALSE"]
        try: run=subprocess.run(args,capture_output=True,text=True,timeout=120,check=False)
        except subprocess.TimeoutExpired as e: raise ValueError("Reference RSKC timed out") from e
        if run.returncode: raise ValueError("Reference RSKC failed: "+run.stderr[-500:])
        def numbers(name,convert):
            return [convert(v) for v in (path/name).read_text(encoding="utf-8").split()]
        labels=numbers("labels.tsv",int); weights=numbers("weights.tsv",float)
        ow=numbers("ow.tsv",int); oe=numbers("oe.tsv",int); wbss=numbers("wbss.tsv",float)
        versions=(path/"versions.tsv").read_text(encoding="utf-8").splitlines()
        status=(path/"status.tsv").read_text(encoding="utf-8").strip()
        if (len(labels)!=n or any(v<1 or v>k for v in labels) or len(weights)!=p
                or any(not math.isfinite(v) or v<0 for v in weights)
                or abs(math.sqrt(sum(v*v for v in weights))-1)>1e-6
                or any(not math.isfinite(v) for v in wbss)
                or any(len(set(v))!=trimmed or len(v)!=trimmed or any(i<1 or i>n for i in v) for v in (ow,oe))
                or len(versions)!=3 or versions[0]!=PIN
                or status not in {"REFERENCE_RETURNED","REFERENCE_MAX_ITERATION_MESSAGE"}):
            raise ValueError("Invalid native RSKC output")
        retained=set(range(1,n+1))-set(ow)-set(oe)
        if len({labels[i-1] for i in retained})!=k:
            raise ValueError("Reference fit leaves an empty cluster after trim union")
        return {"method":"KONDO_RSKC_NATIVE_REFERENCE","package_version":versions[0],
                "reference_source_commit":SOURCE_SHA,"runtime_version":versions[1],"flexclust_version":versions[2],
                "parameters":{"k":k,"alpha":alpha,"l1":l1,"nstart":starts,"seed":seed,"scaling":scaling,"correlation":correlation},
                "feature_weights":dict(zip(features,weights,strict=True)),"weight_l1":sum(weights),
                "weight_l2":math.sqrt(sum(v*v for v in weights)),"reference_wbss_trace":wbss,"reference_status":status,
                "labels":[{"id":ident,"cluster":label,"weighted_trim":i in ow,"unweighted_trim":i in oe}
                          for i,(ident,label) in enumerate(zip(ids,labels,strict=True),1)],
                "retained_n":len(retained),"missing_cells":sum(x is None for row in matrix for x in row),
                "limitation":"Native package version check, not original Fang corpus or preprocessing reproduction. Local optimum; reference WBSS trace is not necessarily the objective of returned partition. Trim flags are analytical sensitivity markers, not permission to discard research evidence.",
                "grade_promotion":False}
