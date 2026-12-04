"""Predeclared task-cluster analysis of independently reviewed comparison receipts.

No human independence, source correctness or scientific acceptance is established
by this local arithmetic. Fixtures are explicitly excluded from research claims.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import random
from statistics import mean, stdev

from compare import (PROSPECTIVE_ARMS, fingerprint, finite_nonnegative, is_digest,
                     read_json, require, review_counts, trial_contract, unique_rows)


def percentile(values, fraction):
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lo = math.floor(position)
    hi = math.ceil(position)
    return ordered[lo] + (position - lo) * (ordered[hi] - ordered[lo])


def measure(rows):
    def yield_for(arm):
        return mean(row["arms"][arm]["qualified"] for row in rows)

    def false_rate(arm, worst=False):
        count = sum(row["arms"][arm]["submitted"] for row in rows)
        bad = sum(row["arms"][arm]["rejected"] + (row["arms"][arm]["unknown"] if worst else 0)
                  for row in rows)
        return bad / count if count else None

    b, d = false_rate("B"), false_rate("D")
    dw = false_rate("D", worst=True)
    return {"D_minus_B": yield_for("D") - yield_for("B"),
            "D_minus_C": yield_for("D") - yield_for("C"),
            "D_minus_A": yield_for("D") - yield_for("A"),
            "false_B": b, "false_D": d,
            "worst_false_difference": dw - b if b is not None and dw is not None else None}


def analyze(manifest, receipts):
    require(isinstance(manifest, dict) and manifest.get("schema") == "lur-prospective-analysis-v1",
            "invalid prospective analysis manifest")
    stage = manifest.get("stage")
    basis = manifest.get("execution_basis")
    require(stage in {"FEASIBILITY", "CONFIRMATORY"} and
            basis in {"SYNTHETIC_FIXTURE", "PROSPECTIVE_HUMAN_RESEARCH"}, "invalid analysis basis")
    require(all(is_digest(manifest.get(key)) for key in
                ("protocol_sha256", "allocation_sha256", "custody_receipt_sha256")),
            "bind frozen protocol, allocation and independent custody receipt")
    roster = unique_rows(manifest["tasks"], "case_id")
    require(roster, "freeze a nonempty task roster")
    clusters = {}
    for case in roster.values():
        require(is_digest(case.get("case_sha256")) and isinstance(case.get("stratum"), str)
                and case["stratum"].strip() and isinstance(case.get("cluster"), str)
                and case["cluster"].strip(), "freeze case digest, cluster and stratum")
        prior = clusters.setdefault(case["cluster"], case["stratum"])
        require(prior == case["stratum"], "a dependency cluster must stay within its stratum")

    by_case = unique_rows([{"case_id": item["lock"]["case_id"], **item} for item in receipts], "case_id")
    require(set(by_case) <= set(roster), "receipt outside frozen task roster")
    pending, rows, configurations = [], [], set()
    for case_id, case in roster.items():
        if case_id not in by_case:
            pending.append(case_id)
            continue
        receipt = by_case[case_id]
        lock, reviews = receipt["lock"], receipt["reviews"]
        require(lock["case_sha256"] == case["case_sha256"] and lock["design"] == "PROSPECTIVE",
                "locked case differs from frozen roster")
        contract = trial_contract({"design": lock["design"], "trial_contract": lock["trial_contract"],
                                   "budgets": lock["public_case"]["budgets"]})
        require(contract and all(contract[key] == manifest[key] for key in
                ("execution_basis", "protocol_sha256", "allocation_sha256")), "wrong trial configuration")
        configurations.add(fingerprint(contract["arms"]))
        packet = receipt["packet"]
        report = review_counts(lock, packet, reviews)
        adjudication = report["trial_adjudication"]
        if adjudication["status"] != "ADJUDICATED":
            pending.append(case_id)
            continue
        arms = {}
        for arm in PROSPECTIVE_ARMS:
            result = adjudication["arms"][arm]["nominations"]
            effort = report["arms"][arm]["effort"]
            arms[arm] = {**result, "qualified": result["accepted"] if effort["run_status"] == "COMPLETED" else 0,
                         "budget_violations": effort["budget_violations"], "run_status": effort["run_status"]}
        rows.append({"case_id": case_id, "stratum": case["stratum"], "cluster": case["cluster"], "arms": arms})
    require(len(configurations) <= 1, "runtime or arm configuration changed across task blocks")
    out = {"stage": stage, "execution_basis": basis, "manifest_sha256": fingerprint(manifest),
           "planned_tasks": len(roster), "adjudicated_tasks": len(rows),
           "planned_clusters": len(clusters), "pending_cases": sorted(pending),
           "scientific_acceptance": "NOT_ESTABLISHED",
           "limitation": "Independent custody, reviewer independence, source validity, safety and field outcomes require external verification."}
    if pending:
        return {**out, "status": "AWAITING_COMPLETE_ADJUDICATION"}
    deviations = sum(bool(arm["budget_violations"]) for row in rows for arm in row["arms"].values())
    failures = sum(arm["run_status"] != "COMPLETED" for row in rows for arm in row["arms"].values())
    out.update(effort_deviation_runs=deviations, failed_or_abstained_runs=failures)
    if stage == "FEASIBILITY":
        # Pooled SD of all six within-task pairwise contrasts; does not expose
        # the direction or variability of the named primary contrast alone.
        pair_sds = []
        for i, arm in enumerate(PROSPECTIVE_ARMS):
            for other in list(PROSPECTIVE_ARMS)[i+1:]:
                differences = [row["arms"][arm]["qualified"] - row["arms"][other]["qualified"] for row in rows]
                if len(differences) > 1:
                    pair_sds.append(stdev(differences))
        return {**out, "status": "FEASIBILITY_ONLY",
                "paired_sd_for_sizing": math.sqrt(mean([value**2 for value in pair_sds])) if pair_sds else None,
                "sizing_basis": "POOLED_ALL_SIX_PAIRED_CONTRASTS", "sizing_requires_external_review": True}

    policy = manifest["analysis"]
    minimum, margin = policy["min_effect"], policy["false_margin"]
    draws, seed = policy["bootstrap_draws"], policy["seed"]
    min_clusters = policy["min_independent_clusters"]
    require(finite_nonnegative(minimum) and minimum > 0 and finite_nonnegative(margin)
            and 0 < margin <= 1, "freeze meaningful effect and false-qualification margin")
    require(type(draws) is int and 2000 <= draws <= 100000 and type(seed) is int
            and type(min_clusters) is int and min_clusters >= 2, "freeze bootstrap and sample-size policy")
    require(len(clusters) >= min_clusters, "independent cluster count below frozen sample-size target")
    grouped = defaultdict(lambda: defaultdict(list))
    for row in rows:
        grouped[row["stratum"]][row["cluster"]].append(row)
    require(all(len(group) >= 2 for group in grouped.values()), "need at least two independent clusters per stratum")
    rng = random.Random(seed)
    point = measure(rows)
    effects, guards = [], []
    for _ in range(draws):
        sample = []
        for stratum in sorted(grouped):
            units = sorted(grouped[stratum])
            for _ in units:
                sample.extend(grouped[stratum][rng.choice(units)])
        result = measure(sample)
        effects.append(result["D_minus_B"])
        guards.append(result["worst_false_difference"])
    ci = [percentile(effects, .025), percentile(effects, .975)]
    guard_defined = all(value is not None for value in guards)
    upper = percentile(guards, .95) if guard_defined else None
    # A percentile bootstrap degenerates at zero observed errors or at
    # identical cluster effects. That does not establish a population bound.
    # Preserve the numerical summary, but refuse to pass a real trial on it.
    degenerate_guard = guard_defined and min(guards) == max(guards)
    degenerate_effect = min(effects) == max(effects)
    inference_supported = not (degenerate_guard or degenerate_effect)
    numerical = (ci[0] > 0 and point["D_minus_B"] >= minimum and upper is not None and upper < margin)
    return {**out, "status": "SYNTHETIC_FIXTURE_ONLY" if basis == "SYNTHETIC_FIXTURE" else "NUMERICAL_ANALYSIS_ONLY",
            "paired_estimates": point, "effect_ci_95": ci, "worst_false_upper_95": upper,
            "undefined_guardrail_bootstraps": sum(value is None for value in guards),
            "degenerate_guardrail_bootstrap": degenerate_guard,
            "degenerate_effect_bootstrap": degenerate_effect,
            "numerical_gate_met": bool(numerical and not deviations and (inference_supported or basis == "SYNTHETIC_FIXTURE")),
            "inference_requires_external_review": not inference_supported,
            "scientific_acceptance": "NOT_ESTABLISHED"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--receipts", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = analyze(read_json(args.manifest), read_json(args.receipts))
    except (ValueError, KeyError, TypeError, OSError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
