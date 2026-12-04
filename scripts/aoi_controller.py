#!/usr/bin/env python3
"""Run the opt-in deterministic AOI controller on a synthetic development fixture."""

import argparse
from contextlib import closing
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sqlite3

from aoi_evidence import LUR_INSPECTOR, strategic_inputs
from aoi_flow import minimum_delay_cost, waiting_times
from aoi_model import CONTRACT, EVIDENCE_CLASS, Fixture, read_fixture


POLICIES = ("single", "fixed_parallel", "adaptive")
TERMINAL = {"COMPLETE", "BLOCKED", "APPETITE_EXHAUSTED"}
STATE_VERSION = 1


def mechanism_revision():
    directory = Path(__file__).resolve().parent
    paths = (Path(__file__), directory / "aoi_flow.py", directory / "aoi_model.py",
             directory / "aoi_evidence.py", directory / "orchestration_integrity.py", CONTRACT,
             LUR_INSPECTOR, LUR_INSPECTOR.with_name("study_fingerprint.py"))
    digest = hashlib.sha256()
    for path in paths:
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def initial_state(fixture, policy):
    return {
        "state_version": STATE_VERSION, "evidence_class": EVIDENCE_CLASS,
        "project": fixture.project, "fixture_revision": fixture.revision,
        "fixture_digest": fixture.digest, "policy": policy, "status": "ACTIVE",
        "planning_package_digest": fixture.planning_package_digest,
        "budget": fixture.budget, "dependencies": fixture.dependencies,
        "verified_tasks": [], "failed_tasks": [], "blocked_tasks": [],
        "elapsed_hours": 0, "work_hours": 0, "review_hours": 0, "review_wait_hours": 0,
        "cash": 0, "delay_cost": 0, "coordination_cash": 0, "coordination_hours": 0,
        "receipts": [], "reservation": None, "research_advice": fixture.research,
        "information_advice": fixture.information, "strategic_evidence": fixture.strategic_evidence,
    }


def serial_schedule(fixture, remaining):
    keys = sorted(remaining)
    positions = {key: index for index, key in enumerate(keys)}
    jobs = [
        (fixture.tasks[key]["work_hours"] + fixture.tasks[key]["review_hours"],
         fixture.tasks[key]["delay_rate"])
        for key in keys
    ]
    edges = [
        (positions[predecessor], positions[key])
        for key in keys for predecessor in fixture.dependencies[key]
        if predecessor in positions
    ]
    cost, order = minimum_delay_cost(jobs, edges)
    return cost, [keys[index] for index in order]


def estimate_batch(fixture, keys):
    """Model simultaneous work in one scope and one FIFO verification resource."""
    parallel = len(keys) > 1
    coordination_hours = fixture.coordination_hours if parallel else 0
    coordination_cash = fixture.coordination_cash if parallel else 0
    tasks = fixture.tasks
    review_order = sorted(keys, key=lambda key: tasks[key]["work_hours"])
    arrivals = [tasks[key]["work_hours"] + coordination_hours for key in review_order]
    services = [tasks[key]["review_hours"] for key in review_order]
    waits = waiting_times(arrivals, services)
    reviews = {
        key: {"arrival": arrival, "wait": wait, "completed": arrival + wait + service}
        for key, arrival, wait, service in zip(review_order, arrivals, waits, services)
    }
    return {
        "tasks": keys, "topology": "parallel" if parallel else "single",
        "elapsed_hours": max(review["completed"] for review in reviews.values()),
        "work_hours": sum(tasks[key]["work_hours"] for key in keys),
        "review_hours": sum(services), "review_wait_hours": sum(waits), "reviews": reviews,
        "cash": sum(tasks[key]["cash"] for key in keys) + coordination_cash,
        "coordination_cash": coordination_cash, "coordination_hours": coordination_hours,
        "owners": {key: tasks[key]["owner"] for key in keys},
    }


def incremental_value(fixture, pending, serial_cost, batch):
    """Compare a batch plus a serial tail with the same full serial baseline."""
    tail = pending - set(batch["tasks"])
    tail_cost, _ = serial_schedule(fixture, tail)
    tail_rate = sum(fixture.tasks[key]["delay_rate"] for key in tail)
    batch_cost = sum(review["completed"] * fixture.tasks[key]["delay_rate"]
                     for key, review in batch["reviews"].items())
    forecast = batch_cost + batch["elapsed_hours"] * tail_rate + tail_cost
    return serial_cost - forecast - batch["coordination_cash"]


def preserves_cash_for_completion(fixture, state, pending, batch):
    """Preserve a funded serial completion when considering extra coordination."""
    remaining = fixture.budget["cash"] - state["cash"]
    direct = sum(fixture.tasks[key]["cash"] for key in pending)
    return direct > remaining or direct + batch["coordination_cash"] <= remaining


def fits(fixture, state, batch):
    return (
        state["cash"] + batch["cash"] <= fixture.budget["cash"]
        and state["elapsed_hours"] + batch["elapsed_hours"] <= fixture.budget["elapsed_hours"]
    )


def plan_batch(fixture, state, pending, ready, serial_cost):
    feasible = [
        estimate_batch(fixture, [key]) for key in ready
        if fixture.tasks[key]["cash"] + state["cash"] <= fixture.budget["cash"]
    ]
    single = next((batch for batch in feasible if fits(fixture, state, batch)), None)
    if single is None:
        return None
    changed, changing = fixture.changing_interfaces(set(state["verified_tasks"]))
    candidates = []
    limit = min(fixture.budget["workers"], fixture.budget["wip"])
    compatible = single["tasks"].copy()
    if fixture.knowledge_complete and limit > 1 and state["policy"] == "adaptive":
        # Search compatible subsets anchored at the highest-ranked feasible
        # single task. The fixture's 12-task bound keeps this search finite.
        # This optimizes the local modeled gain, not the global schedule.
        anchor = single["tasks"][0]
        additional = [key for key in ready if key != anchor
                      and fixture.may_overlap(anchor, key, changing)]
        for size in range(1, min(len(additional), limit - 1) + 1):
            for others in combinations(additional, size):
                if not all(fixture.may_overlap(a, b, changing)
                           for a, b in combinations(others, 2)):
                    continue
                batch = estimate_batch(fixture, [anchor, *others])
                if fits(fixture, state, batch) and preserves_cash_for_completion(fixture, state, pending, batch):
                    candidates.append((incremental_value(fixture, pending, serial_cost, batch), batch))
    elif fixture.knowledge_complete and limit > 1 and state["policy"] == "fixed_parallel":
        # Keep the existing greedy compatible-fill policy as the comparator.
        for key in ready:
            if key in compatible or not all(fixture.may_overlap(key, other, changing) for other in compatible):
                continue
            batch = estimate_batch(fixture, compatible + [key])
            if fits(fixture, state, batch):
                compatible.append(key)
                candidates.append((incremental_value(fixture, pending, serial_cost, batch), batch))
            if len(compatible) == limit:
                break

    selected, reason = single, "single meets current readiness and appetite"
    gain = 0
    if candidates and state["policy"] == "fixed_parallel":
        gain, selected = candidates[-1]
        reason = "fixed parallel policy fills a compatible batch"
    elif candidates and state["policy"] == "adaptive":
        best_gain, best = max(candidates, key=lambda candidate: candidate[0])
        if best_gain > 0:
            gain, selected = best_gain, best
            reason = "batch followed by serial work improves modeled cost against serial execution"
        else:
            reason = "batch followed by serial work does not improve modeled cost against serial execution"
    elif not fixture.knowledge_complete:
        reason = "dependency inventory is incomplete"
    elif limit == 1 and len(ready) > 1:
        reason = "worker or WIP limit permits one task"
    elif state["policy"] != "single" and set(ready) - set(compatible):
        reason = "additional ready work conflicts with ownership, interface or appetite constraints"

    shared_interactions = []
    for interface, data in sorted(fixture.interfaces.items()):
        consumers = [key for key in ready if interface in fixture.used_interfaces(key)]
        if len(consumers) > 1 and len({fixture.tasks[key]["owner"] for key in consumers}) > 1:
            has_writer = any(interface in fixture.tasks[key]["writes"] for key in consumers)
            shared_interactions.append({
                "interface": interface, "owner": data["owner"], "tasks": consumers,
                "mode": "collaboration" if interface in changing or has_writer else "x_as_a_service",
            })
    used = set().union(*(fixture.used_interfaces(task) for task in selected["tasks"]))
    return {
        **selected, "batch": len(state["receipts"]) + 1, "reason": reason,
        "comparison_basis": "BATCH_THEN_SERIAL_VS_SERIAL",
        "incremental_modeled_value": gain, "interface_changes": changed,
        "intent_refs": {key: fixture.tasks[key]["intent_refs"] for key in selected["tasks"]},
        "interface_revisions": {
            key: changed.get(key, fixture.interfaces[key]["revision"]) for key in sorted(used)
        },
        "interaction_recommendations": shared_interactions,
        "alternative_parallel_values": [value for value, _ in candidates],
    }


def advance(fixture, state):
    if state["status"] in TERMINAL:
        return

    reservation = state["reservation"]
    if reservation is not None:
        verified, failed = [], []
        for key in reservation["tasks"]:
            task = fixture.tasks[key]
            (verified if task["check"] == "pass" else failed).append(key)
            completion = state["elapsed_hours"] + reservation["reviews"][key]["completed"]
            state["delay_cost"] += completion * task["delay_rate"]
        state["verified_tasks"].extend(verified)
        state["failed_tasks"].extend(failed)
        for field in ("elapsed_hours", "work_hours", "review_hours", "review_wait_hours",
                      "cash", "coordination_cash", "coordination_hours"):
            state[field] += reservation[field]
        state["receipts"].append({**reservation, "verified": verified, "failed": failed})
        state["reservation"] = None
        state["status"] = "ACTIVE"
        return

    verified = set(state["verified_tasks"])
    failed = set(state["failed_tasks"])
    blocked = set()
    _, dependency_order = serial_schedule(fixture, set(fixture.tasks) - verified)
    for key in dependency_order:
        if (failed | blocked).intersection(fixture.dependencies[key]):
            blocked.add(key)
    state["blocked_tasks"] = sorted(blocked)
    pending = set(fixture.tasks) - verified - failed - blocked
    if not pending:
        state["status"] = "BLOCKED" if failed or blocked else "COMPLETE"
        return
    serial_cost, order = serial_schedule(fixture, pending)
    ready = [key for key in order if verified.issuperset(fixture.dependencies[key])]
    if not ready:
        raise ValueError("execution state has pending work without ready dependencies")
    state["reservation"] = plan_batch(fixture, state, pending, ready, serial_cost)
    state["status"] = "RESERVED" if state["reservation"] else "APPETITE_EXHAUSTED"


def persistent_step(db, fixture, policy, revision):
    db.execute("BEGIN IMMEDIATE")
    with db:
        objects = db.execute("SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall()
        if objects and objects != [("table", "aoi_simulation")]:
            raise ValueError("state path must be a dedicated AOI simulation database")
        db.execute("""CREATE TABLE IF NOT EXISTS aoi_simulation (
            id INTEGER PRIMARY KEY CHECK(id = 1),
            mechanism TEXT NOT NULL,
            snapshot TEXT NOT NULL
        )""")
        saved = db.execute("SELECT mechanism, snapshot FROM aoi_simulation WHERE id = 1").fetchone()
        state = initial_state(fixture, policy) if saved is None else json.loads(saved[1])
        if saved is not None and (
            saved[0] != revision or state["state_version"] != STATE_VERSION or
            state["fixture_digest"] != fixture.digest or state["policy"] != policy
        ):
            raise ValueError("saved run belongs to a different fixture, policy or controller revision")
        advance(fixture, state)
        db.execute(
            "INSERT INTO aoi_simulation VALUES (1, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET snapshot = excluded.snapshot",
            (revision, json.dumps(state, sort_keys=True, allow_nan=False)),
        )
    return state


def run_persistent(fixture, policy, path, transitions):
    revision = mechanism_revision()
    if path.is_symlink() or path.suffix not in {".sqlite", ".sqlite3"}:
        raise ValueError("use a dedicated .sqlite or .sqlite3 state file")
    with closing(sqlite3.connect(path, timeout=10)) as db:
        for _ in range(transitions):
            state = persistent_step(db, fixture, policy, revision)
            if state["status"] in TERMINAL:
                break
    return state


def compare(fixture):
    outcomes = {}
    for policy in POLICIES:
        state = initial_state(fixture, policy)
        while state["status"] not in TERMINAL:
            advance(fixture, state)
        outcomes[policy] = state
    return {"evidence_class": EVIDENCE_CLASS, "fixture_digest": fixture.digest, "outcomes": outcomes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="run or resume a single local simulation")
    comparison = commands.add_parser("compare", help="replay all policies with the same fixture")
    for command in (run, comparison):
        command.add_argument("fixture", type=Path)
        command.add_argument("--companion-study", type=Path, help="inspect a Lead User Research companion workspace")
        command.add_argument("--underwriting-study", type=Path)
        command.add_argument("--underwriting-checkout", type=Path)
    run.add_argument("--state", type=Path, required=True)
    run.add_argument("--policy", choices=POLICIES, default="adaptive")
    run.add_argument("--max-transitions", type=int, default=25)
    args = parser.parse_args()
    try:
        value = read_fixture(args.fixture)
        evidence = strategic_inputs(args.companion_study, args.underwriting_study, args.underwriting_checkout)
        fixture = Fixture(value, evidence)
        if args.command == "compare":
            result = compare(fixture)
        else:
            if args.max_transitions < 1:
                raise ValueError("choose at least one transition")
            result = run_persistent(fixture, args.policy, args.state, args.max_transitions)
    except (OSError, sqlite3.Error, ValueError, KeyError) as error:
        parser.exit(2, f"AOI simulation error: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
