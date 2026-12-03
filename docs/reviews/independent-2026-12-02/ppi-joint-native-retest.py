"""Call the Behavioral Simulation mathematical CLI using independent controls."""
from copy import deepcopy
from fractions import Fraction as F
from math import isclose, log, sqrt
from pathlib import Path
from statistics import NormalDist
from subprocess import run
from sys import argv, executable
from tempfile import TemporaryDirectory
import json

from importlib import import_module

a = import_module("ppi-joint-analytic-oracle")
cli = Path(argv[1]).resolve()

def attached(operation, groups, unlabeled_counts):
    attestation = dict.fromkeys(("same_target_distribution", "independent_iid_samples",
                                "real_covariate_frame", "real_human_labels",
                                "frozen_independent_predictor", "tuning_rule_predeclared"), True)
    attestation.update(population="synthetic control", estimand="intercept and binary slope",
                       model_version="zero fixed weight", provenance="independently authored arithmetic control")
    labeled, unlabeled = [], []
    for group, outcomes in enumerate(groups):
        for j, y in enumerate(outcomes):
            labeled.append({"unit_id": f"l{group}-{j}", "x": [1, group], "prediction": 0.5,
                            "human_outcome": y})
        for j in range(unlabeled_counts[group]):
            unlabeled.append({"unit_id": f"u{group}-{j}", "x": [1, group], "prediction": 0.5})
    return {"operation": operation, "features": ["intercept", "group"], "weight": 0,
            "joint_confidence": True, "confidence": float(a.CONFIDENCE), "design": attestation,
            "labeled": labeled, "unlabeled": unlabeled}

def submit(q):
    with TemporaryDirectory() as directory:
        source, target = (Path(directory) / n for n in ("in.json", "out.json"))
        source.write_text(json.dumps(q))
        p = run([executable, str(cli), str(source), str(target)], capture_output=True, check=False, text=True)
        if p.returncode:
            raise RuntimeError(f"Native CLI failed: {p.stderr}")
        raw = json.loads(target.read_text())
    assert raw["validation_status"] == "NOT_ASSESSED" and not raw["grade_promotion"]
    assert not raw["result"]["grade_promotion"]
    return raw["result"]

def close(observed, expected, tolerance=2e-8):
    assert isclose(observed, expected, rel_tol=tolerance, abs_tol=tolerance), (observed, expected)

def expected_by_group(operation, groups):
    means = [F(sum(g), len(g)) for g in groups]
    va, vb = [sum((y - mean)**2 for y in group) / len(group)**2
              for group, mean in zip(groups, means)]
    if operation == "ppi_logistic_regression":
        coeff = [log(float(m/(1-m))) for m in means]
        va, vb = [1 / (len(g)*m*(1-m)) for g, m in zip(groups, means)]
    elif operation == "ppi_poisson_regression":
        coeff = [log(float(m)) for m in means]
        va, vb = va/means[0]**2, vb/means[1]**2
    else:
        coeff = means
    center = (coeff[0], coeff[1]-coeff[0])
    covariance = ((va, -va), (-va, va+vb))
    return center, covariance, va, vb

def verify(q, groups):
    out = submit(q)
    joint = out["joint_confidence"]
    center, covariance, va, vb = expected_by_group(q["operation"], groups)
    for i, j in ((0,0),(0,1),(1,0),(1,1)):
        close(out["coefficients"][i], center[i])
        close(out["covariance"][i][j], covariance[i][j])
    assert joint["dimension"] == 2 and joint["confidence"] == .9
    ellipsoid, rectangle = joint["ellipsoid"], joint["bonferroni"]
    close(rectangle["critical_value"], a.BONFERRONI_Z)
    for i, (low, high) in enumerate(rectangle["intervals"]):
        radius = a.BONFERRONI_Z * sqrt(covariance[i][i])
        close(low, center[i] - radius)
        close(high, center[i] + radius)
    distances = None
    if vb == 0:
        assert ellipsoid is None
        assert joint["ellipsoid_status"] == "SINGULAR_OR_ILL_CONDITIONED"
    else:
        assert joint["ellipsoid_status"] == "AVAILABLE"
        close(ellipsoid["mahalanobis_squared_threshold"], a.CHI2_2)
        d0, d1 = ellipsoid["marginal_scales"]
        close(d0, sqrt(va))
        close(d1, sqrt(va+vb))
        lower = ellipsoid["correlation_cholesky_lower"]
        rho = -sqrt(va/(va+vb))
        close(lower[0][0], 1)
        close(lower[0][1], 0)
        close(lower[1][0], rho)
        close(lower[1][1], sqrt(1-rho*rho))
        distances = []
        for u,v in ((2,-2),(2,2),(0,sqrt(float(vb)*a.CHI2_2))):
            w0 = (u/d0) / lower[0][0]
            w1 = (v/d1 - lower[1][0]*w0) / lower[1][1]
            observed = w0*w0 + w1*w1
            close(observed, u*u/va + (u+v)*(u+v)/vb)
            distances.append(observed)
        close(distances[-1], ellipsoid["mahalanobis_squared_threshold"])
        if q["operation"] == "ppi_linear_regression":
            assert distances[0] < a.CHI2_2 < distances[1]
    result = {"operation": q["operation"], "coefficients": out["coefficients"], 
              "covariance": out["covariance"], "joint_confidence": joint, 
              "mahalanobis_squared_controls": distances}
    print(json.dumps(result, indent=2))

for op, groups, unlabeled_sizes in (
    ("ppi_linear_regression", a.GROUPS, (2,2)),
    ("ppi_linear_regression", a.SINGULAR_GROUPS, (2,2)),
    ("ppi_logistic_regression", ((0,0,0,1),(0,1,1,1,1,1)), (2,3)),
    ("ppi_poisson_regression", a.GROUPS, (3,3)),
):
    q = attached(op, groups, unlabeled_sizes)
    verify(q, groups)
    q_disabled = deepcopy(q)
    del q_disabled["joint_confidence"]
    assert "joint_confidence" not in submit(q_disabled)
zero = attached("ppi_linear_regression", ((0,0,0),(-1,0,1)), (2,2))
zero_out = submit(zero)
assert zero_out["covariance"][0][0] == 0
close(zero_out["covariance"][1][1], F(2,9))
zero_joint = zero_out["joint_confidence"]
assert zero_joint["ellipsoid_status"] == "ZERO_MARGINAL_VARIANCE"
assert zero_joint["ellipsoid"] is None and zero_joint["bonferroni"] is None
print(json.dumps({"operation": zero["operation"], "covariance": zero_out["covariance"],
                  "joint_confidence": zero_joint}, indent=2))
print("PASS: native CLI, 5 joint-on and 4 joint-off runs")
