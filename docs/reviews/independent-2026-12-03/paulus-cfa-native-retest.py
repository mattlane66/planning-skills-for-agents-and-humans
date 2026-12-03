"""Known-population Paulus CFA controls through the native JSON-file CLI."""
from copy import deepcopy
from importlib import import_module
import json
from math import isclose, log1p, sqrt
from pathlib import Path
from subprocess import run
from sys import argv, executable
from tempfile import TemporaryDirectory

a=import_module("paulus-cfa-analytic-oracle")
cli=Path(argv[1]).resolve()

facets={f:[f"{f}_{i+1}" for i in range(a.FACET_SIZE)] for f in a.FACETS}
base={"operation":"paulus_reflective_cfa", "sample_size":a.N, "facets":facets, "indicator_order":a.ITEMS,
      "complete_case_attested":True, "covariance":a.COVARIANCE}

def submit(q, error=None):
    with TemporaryDirectory() as directory:
        source,target=(Path(directory)/n for n in ("in.json","out.json"))
        source.write_text(json.dumps(q))
        p=run([executable,str(cli),str(source),str(target)],capture_output=True,check=False,text=True)
        if error is not None:
            assert p.returncode and error in p.stderr and not target.exists(), (p.stderr, target.exists())
            return dict(rejection=p.stderr.splitlines()[-1], exit_code=p.returncode)
        assert not p.returncode,p.stderr
        data=json.loads(target.read_text())
    assert data["operation"]==q["operation"] and data["evidence_role"]=="EXPLORATORY_ANALYSIS" and not data["grade_promotion"]
    assert not data["result"]["grade_promotion"] and not data["result"]["estimated_formative_weights"]
    return data["result"]

def compare(q, metrics, tolerance=8e-6):
    out=submit(q)
    assert out["sample_size"]==q["sample_size"] and out["free_parameters"]==75
    assert out["indicator_order"]==a.ITEMS and out["facet_order"]==list(a.FACETS)
    errors={}
    items=[out["standardized_loadings"][k] for k in a.ITEMS]
    errors["loadings"]=max(abs(x-y) for x,y in zip(items,a.LOADINGS,strict=True))
    for key, actual, expected in (("factor_correlation",out["factor_correlation"],a.PHI),
                                  ("fitted_covariance_in_standardized_input_units",out["fitted_covariance_in_standardized_input_units"],a.COVARIANCE)):
        errors[key]=max(abs(x-y) for o,e in zip(actual,expected,strict=True) for x,y in zip(o,e,strict=True))
    diag=[row[i] for i,row in enumerate(out["fitted_covariance_in_standardized_input_units"])]
    errors["uniqueness"]=max(abs(d*(1-l*l)-u) for d,l,u in zip(diag,items,a.UNIQUENESS,strict=True))
    assert max(errors.values()) < tolerance, errors
    for name,value in metrics.items():
        lhs=out["fit"][name]
        assert isclose(lhs,value,rel_tol=3e-7,abs_tol=3e-7),(name,lhs,value)
    return dict(maximum_errors=errors,output=out)

perfect_metrics={"ml_discrepancy":0.,"chi_square":0.,"degrees_of_freedom":390,"p_value_normal_theory":1.,
                 "rmsea":0.,"srmr_observed_scale_includes_diagonal":0.,"cfi":1.}
scaled=deepcopy(base)
permutation=[(7*i+11)%30 for i in range(30)]
assert sorted(permutation)==list(range(30))
scaled["indicator_order"]=[a.ITEMS[i] for i in permutation]
scaled["covariance"]=[[a.SCALED_COVARIANCE[i][j] for j in permutation] for i in permutation]

# Off-diagonal rank-two perturbation that gives an exactly known stationary
# target but nonzero indices. Both contrast vectors are orthogonal to the
# generating loading pattern. Thus the perturbation lies in the normal
# space of all simple-structure model covariance directions at the target.
vectors=[]
for i,j in ((0,1),(20,21)):
    v=[0.]*30
    v[i]=a.LOADINGS[j]
    v[j]=-a.LOADINGS[i]
    normalizer=sqrt(sum(u*x*x for u,x in zip(a.UNIQUENESS,v,strict=True)))
    vectors.append([u*x/normalizer for u,x in zip(a.UNIQUENESS,v,strict=True)])
left,right=vectors
rho=.12
E=[[rho*(left[i]*right[j]+right[i]*left[j]) for j in range(30)] for i in range(30)]
perturbed=deepcopy(base)
perturbed["sample_size"]=100_001
perturbed["covariance"]=[[x+d for x,d in zip(r,s,strict=True)] for r,s in zip(a.COVARIANCE,E,strict=True)]
# The perturbation's whitened eigenvalues are +rho/-rho. It preserves
# observed variances, and det(S)=det(Sigma)*(1-rho^2).
f=-log1p(-rho*rho)
n1=perturbed["sample_size"]-1
chi=n1*f
null_chi=n1*(a.negative_log_det(a.COVARIANCE)+f)
excess=chi-a.DF
bad_fit_metrics={"ml_discrepancy":f,"chi_square":chi,"degrees_of_freedom":a.DF,
                 "rmsea":sqrt(excess/(a.DF*n1)),
                 "srmr_observed_scale_includes_diagonal":sqrt(sum(E[i][j]**2 for i in range(30) for j in range(i+1))/465),
                 "cfi":1-excess/(null_chi-a.BASE_DF)}

singular=deepcopy(base)
singular["covariance"]=[[1. for _ in range(30)] for _ in range(30)]
unattested=deepcopy(base)
unattested["complete_case_attested"]=False
negative=deepcopy(base)
negative["covariance"][0][0]=0
bad_order=deepcopy(base)
bad_order["indicator_order"][-1]=bad_order["indicator_order"][0]

out={
    "perfect":compare(base,perfect_metrics),
    "scaled_reordered":compare(scaled,perfect_metrics),
    "rank_two_perturbation_expected_fit":bad_fit_metrics,
    "rank_two_perturbation":compare(perturbed,bad_fit_metrics),
    "singular_covariance":submit(singular,"Sample covariance is singular or ill-conditioned"),
    "unattested_sample":submit(unattested,"Declare a complete-case covariance sample"),
    "zero_variance":submit(negative,"Each indicator must have positive observed variance"),
    "duplicated_indicator":submit(bad_order,"Covariance order must contain each declared indicator once"),
}
print(json.dumps(out,indent=2))
