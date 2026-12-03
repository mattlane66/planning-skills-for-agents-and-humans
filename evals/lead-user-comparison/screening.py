"""Compute paired social-screening metrics from held-out judgments and provider receipts."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import median

from compare import require, unique_rows

BASELINES = {"JEV", "CONVENTIONAL_LLM"}


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def measurement(value, label):
    require(value is None or type(value) in {int, float} and math.isfinite(value) and value >= 0,
            f"invalid {label}")
    return value


def assess(document):
    cases = unique_rows(document["cases"], "record_id")
    require(cases, "empty screening cohort")
    basis = document["adjudication_basis"]
    require(basis in {"HUMAN", "MODEL", "SYNTHETIC_FIXTURE"}, "unknown adjudication basis")
    for case in cases.values():
        require(case.get("eligible") in {"YES", "NO", "UNKNOWN"}, "invalid reference eligibility")
        require(type(case.get("rare")) is bool, "rare stratum must be predefined")
        require(isinstance(case.get("cohort"), str) and case["cohort"].strip(), "cohort required")
    systems = document["systems"]
    require(set(systems) == BASELINES, "provide matched JEV and CONVENTIONAL_LLM systems")
    return {
        "adjudication_basis": basis,
        "matched_records": len(cases),
        "reference_unknown": sum(case["eligible"] == "UNKNOWN" for case in cases.values()),
        "systems": {name: assess_system(cases, result) for name, result in systems.items()},
    }


def assess_system(cases, result):
    rows = unique_rows(result, "record_id")
    require(rows.keys() == cases.keys(), "all methods must use the same held-out record IDs")
    decisions = {"ESCALATE", "DISCARD", "ABSTAIN"}
    require(all(row.get("decision") in decisions for row in rows.values()), "invalid screening decision")
    latencies = [measurement(row.get("latency_ms"), "latency") for row in rows.values()]
    costs = [measurement(row.get("cost_usd"), "cost in USD") for row in rows.values()]
    observed_latency = sorted(x for x in latencies if x is not None)
    positives = [key for key, case in cases.items() if case["eligible"] == "YES"]
    rare = [key for key in positives if cases[key]["rare"]]
    escalated = {key for key, row in rows.items() if row["decision"] == "ESCALATE"}
    escalated_known = {key for key in escalated if cases[key]["eligible"] != "UNKNOWN"}
    correct = set(positives) & escalated
    return {
        "true_relevant_advanced": len(correct),
        "precision": ratio(len(correct), len(escalated_known)),
        "recall": ratio(len(correct), len(positives)),
        "discovery_yield_per_record": ratio(len(correct), len(cases)),
        "rare_cases_missed": sorted(set(rare) - correct),
        "rare_recall": ratio(len(set(rare) & correct), len(rare)),
        "abstentions": sum(row["decision"] == "ABSTAIN" for row in rows.values()),
        "escalated_unknown": len(escalated - escalated_known),
        "measured_latency_records": len(observed_latency),
        "latency_median_ms": median(observed_latency) if observed_latency else None,
        "latency_p95_ms": observed_latency[math.ceil(.95 * len(observed_latency)) - 1] if observed_latency else None,
        "measured_cost_records": sum(x is not None for x in costs),
        "total_cost_usd": math.fsum(costs) if all(x is not None for x in costs) else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("benchmark", type=Path)
    args = parser.parse_args()
    try:
        document = json.loads(args.benchmark.read_text(encoding="utf-8"))
        report = assess(document)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
