"""Custodian-only enrollment for the 12-task desk feasibility pilot.

No task briefs or labels are included here. This tool does not verify human
identity or consent. Run it in the custodian's separate private workspace.
"""
from __future__ import annotations

import argparse
from collections import Counter
import itertools
import json
import os
from pathlib import Path
import random
import secrets

from compare import (PROSPECTIVE_ARMS, fingerprint, is_digest, load_case,
                     read_json, require, save_json, source_text, valid_id)

DOMAINS = ("software-coordination", "industrial-operations", "physical-repair",
           "agriculture-environment", "accessibility", "logistics-services")
MODES = ("OPEN", "FOCUSED")
PINS = {"C": "bdc0555543a332a05a65f510ab2148a65661a26d",
        "D": "399c61b0758c5988467aa5306869b1bb8ca8861b"}
ASSET_DIGESTS = {"C": "498b0f83c8b34eb6bdb053fd6a69245c434aaba3e2fa74c00208eeca458baa46",
                 "D": "5bdaa79d7c9a2e85639bd459e1adb9be03fe7c082d7c44302342145fab35de4f"}
RECEIPTS = ("method_approval_sha256", "budget_approval_sha256", "custodian_receipt_sha256",
            "source_permission_sha256", "isolation_check_sha256", "ethics_review_sha256",
            "release_install_receipt_sha256", "development_exclusion_sha256")


def allocate(plan, seed):
    require(plan.get("schema") == "lur-pilot-enrollment-v1", "invalid pilot enrollment plan")
    require(plan.get("stage") == "FEASIBILITY", "this allocator is only for feasibility")
    require(plan.get("execution_basis") in {"PROSPECTIVE_HUMAN_RESEARCH", "SYNTHETIC_FIXTURE"},
            "declare research or fixture basis")
    require(is_digest(plan.get("protocol_sha256")), "bind approved protocol")
    require(all(is_digest(plan.get(key)) for key in RECEIPTS),
            "all independent enrollment prerequisites must have retained receipts")
    require(plan.get("release_pins") == PINS and plan.get("release_asset_sha256") == ASSET_DIGESTS,
            "use the verified published release pins and archive digests")
    require(valid_id(plan.get("custodian_id")), "declare independent custodian identifier")
    tasks = plan.get("tasks", [])
    require(isinstance(tasks, list) and len(tasks) == 12, "exactly twelve feasibility tasks")
    require(all(isinstance(row, dict) and set(row) == {"case_id", "domain", "mode", "brief_sha256",
                "corpus_sha256", "cluster", "operators", "reviewers"} for row in tasks),
            "task rows must use the minimized enrollment schema")
    require(Counter((row["domain"], row["mode"]) for row in tasks)
            == Counter(itertools.product(DOMAINS, MODES)), "require one OPEN and one FOCUSED task per domain")
    for field in ("case_id", "brief_sha256", "corpus_sha256", "cluster"):
        require(len({row[field] for row in tasks}) == 12, f"distinct {field} required for independent pilot blocks")
    participants = set()
    for task in tasks:
        require(valid_id(task["case_id"]) and valid_id(task["cluster"])
                and is_digest(task["brief_sha256"]) and is_digest(task["corpus_sha256"]),
                "freeze task and corpus identifiers")
        operators, reviewers = task["operators"], task["reviewers"]
        require(isinstance(operators, list) and len(operators) == 4 and len(set(operators)) == 4
                and all(valid_id(x) for x in operators), "four distinct task operators")
        require(isinstance(reviewers, list) and len(reviewers) == 3 and len(set(reviewers)) == 3
                and all(valid_id(x) for x in reviewers), "two primary reviewers and an independent reserve")
        require(not set(operators) & set(reviewers), "research operators cannot review their own task")
        participants.update(operators + reviewers)
    require(plan["custodian_id"] not in participants, "custodian cannot operate or adjudicate an arm")
    require(not ({op for task in tasks for op in task["operators"]}
                 & {rv for task in tasks for rv in task["reviewers"]}),
            "research operators and reviewers must be separate pools throughout the pilot")
    rng = random.Random(seed)
    # A randomized Latin square repeated three times balances arm order exactly.
    labels = list(PROSPECTIVE_ARMS)
    rng.shuffle(labels)
    schedules = [labels[i:] + labels[:i] for i in range(4)] * 3
    rng.shuffle(schedules)
    rng.shuffle(tasks := list(tasks))
    rows = []
    for task, order in zip(tasks, schedules, strict=True):
        ops = list(task["operators"])
        rng.shuffle(ops)
        mapping = dict(zip(order, ops, strict=True))
        rows.append({"case_id": task["case_id"], "domain": task["domain"], "mode": task["mode"],
                     "brief_sha256": task["brief_sha256"], "corpus_sha256": task["corpus_sha256"],
                     "cluster": task["cluster"], "arm_order": order, "operators": mapping,
                     "primary_reviewers": task["reviewers"][:2], "reserve_reviewer": task["reviewers"][2]})
    return {"schema": "lur-pilot-allocation-v1", "execution_basis": plan["execution_basis"],
            "protocol_sha256": plan["protocol_sha256"], "enrollment_plan_sha256": fingerprint(plan),
            "private_seed": seed, "seed_commitment": fingerprint(seed), "tasks": rows,
            "status": "ALLOCATION_PREPARED_NOT_RESEARCH_EXECUTION"}


def finalize(plan, allocation, case_paths):
    """Check twelve actual frozen-case manifests against the private allocation."""
    require(type(allocation.get("private_seed")) is int and allocation == allocate(plan, allocation["private_seed"]),
            "allocation differs from reproducible private draw or enrollment plan")
    by_case = {row["case_id"]: row for row in allocation["tasks"]}
    require(len(by_case) == 12, "allocation has duplicate or missing task IDs")
    tasks = []
    configurations = set()
    budgets = set()
    for path in case_paths:
        case, records, _ = load_case(path)
        key = case["case_id"]
        require(key in by_case and key not in {row["case_id"] for row in tasks}, "unknown or repeated case")
        row = by_case[key]
        contract = case["trial_contract"]
        require(contract["protocol_sha256"] == plan["protocol_sha256"]
                and contract["allocation_sha256"] == fingerprint(allocation)
                and contract["execution_basis"] == plan["execution_basis"], "case not bound to allocation")
        require({arm["arm_id"]: arm["revision"] for arm in contract["arms"] if arm["arm_id"] in PINS}
                == PINS, "case release revisions differ from published pins")
        brief = case.get("brief")
        require(isinstance(brief, dict) and set(brief) == {"situation", "decision"}
                and all(isinstance(value, str) and value.strip() for value in brief.values())
                and case["decision_question"] == brief["decision"]
                and fingerprint(brief) == case.get("brief_sha256") == row["brief_sha256"],
                "case brief content differs from frozen brief digest")
        corpus_digest = fingerprint([records[k] for k in sorted(records)])
        require(corpus_digest == row["corpus_sha256"], "case corpus digest differs")
        for record in records.values():
            source_text(path.resolve().parent, record)
        configurations.add(fingerprint(contract["arms"]))
        budgets.add(fingerprint(case["budgets"]))
        tasks.append({"case_id": key, "case_sha256": fingerprint(case),
                      "stratum": row["domain"], "cluster": row["cluster"]})
    require(len(tasks) == 12 and len(configurations) == 1 and len(budgets) == 1,
            "require twelve cases with identical frozen configurations and budgets")
    return {"schema": "lur-prospective-analysis-v1", "stage": "FEASIBILITY",
            "execution_basis": plan["execution_basis"], "protocol_sha256": plan["protocol_sha256"],
            "allocation_sha256": fingerprint(allocation),
            "custody_receipt_sha256": plan["custodian_receipt_sha256"],
            "tasks": sorted(tasks, key=lambda x: x["case_id"])}


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--allocation", type=Path)
    parser.add_argument("--cases", nargs="+", type=Path)
    parser.add_argument("--fixture-seed", type=int)
    args = parser.parse_args()
    try:
        plan = read_json(args.plan)
        if args.allocation:
            require(args.cases and args.fixture_seed is None, "finalize requires case manifests")
            result = finalize(plan, read_json(args.allocation), args.cases)
        else:
            require(not args.cases, "case manifests require an existing allocation")
            require(args.fixture_seed is None or plan["execution_basis"] == "SYNTHETIC_FIXTURE",
                    "fixed fixture seeds are prohibited for actual enrollment")
            seed = args.fixture_seed if args.fixture_seed is not None else secrets.randbits(256)
            result = allocate(plan, seed)
        save_json(args.out, result)
        print(json.dumps({"sha256": fingerprint(result), "task_count": len(result["tasks"]),
                          "execution_basis": plan["execution_basis"]}))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
