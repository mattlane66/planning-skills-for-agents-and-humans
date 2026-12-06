"""Execute the public portion of a study without promoting retrieved leads."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
from time import monotonic

from adaptive_public import run_adaptive, terms
from companion_methods import load
from evidence_followup import supported_original
from next_research_move import recommend
from social_research import (
    MAX_CALLS, MAX_HITS, MAX_PER_CALL, QueryRoute, _bounded, _checkpoint_lock, _route_record,
    load_checkpoint, normalize_primary_url, run_discovery,
)
from study_fingerprint import canonical_digest
from transfer_followup import select as select_transfer_action


def original_routes(queue, secrets, leads=(), snapshot=None):
    """Resolve only supported exact records. External URLs stay in the queue."""
    parents = {lead["primary_url"]: lead["thread_urls"] for lead in leads}
    targets = {}
    for row in queue:
        for ref in [row["original_ref"], *row["source_refs"]]:
            url = supported_original(ref)
            if url is None and snapshot is not None and snapshot.supports_record(ref):
                url = ref
            if not url or normalize_primary_url(url, secrets) != url:
                continue
            parent = url.split("#", 1)[0]
            if url.startswith("https://news.ycombinator.com/"):
                linked_threads = [thread for thread in parents.get(url, ())
                                  if thread.startswith("https://news.ycombinator.com/")
                                  and supported_original(thread) == normalize_primary_url(thread, secrets) == thread]
                if len(linked_threads) == 1:
                    parent = linked_threads[0]
            targets.setdefault(f"record:{url}", row["lane"])
            targets.setdefault(f"thread:{parent}", row["lane"])
            break
    return [QueryRoute(query, rationale=f"Follow the {lane} inspection lane.")
            for query, lane in targets.items()]

def investigation_plan(args, routes, providers, secrets, continuation=None):
    _bounded(args.max_calls, "max_calls", MAX_CALLS)
    _bounded(args.max_results, "max_results", MAX_HITS)
    _bounded(args.per_call, "per_call", MAX_PER_CALL)
    _bounded(args.inspection_budget, "inspection_budget", MAX_CALLS // 2)
    _bounded(args.audit_count, "audit_count", args.inspection_budget - 1, 0)
    plan = {
        "queries": [_route_record(route, number, secrets) for number, route in enumerate(routes, 1)],
        "providers": [provider.name for provider in providers],
        "search_caps": {"calls": args.max_calls, "results": args.max_results, "per_call": args.per_call},
        "inspection_caps": {"originals": args.inspection_budget, "audit": args.audit_count,
                            "calls": 2 * args.inspection_budget, "results_per_call": 4},
        "seed": args.seed,
    }
    if getattr(args, "adaptive", False):
        initial = next((route for route in routes if route.purpose != "REFUTATION"
                        and not route.query.startswith(("record:", "thread:"))), None)
        scope = terms(initial.query)[:12] if initial else []
        if not scope:
            raise ValueError("Adaptive investigations need an approved topical search")
        plan["adaptive"] = {"version": 2, "topic_terms": scope, "maximum_passes": 2}
    snapshots = [provider for provider in providers if hasattr(provider, "snapshot_receipt")]
    if snapshots:
        if len(providers) != 1 or any(not snapshots[0].accepts(route.query) or route.query.startswith(("record:", "thread:"))
                                     for route in routes):
            raise ValueError("Every discovery query must be present in the exclusive local capture")
        plan["snapshot"] = snapshots[0].snapshot_receipt()
    if continuation is not None:
        plan["continuation"] = continuation
    action_id = getattr(args, "transfer_action", None)
    expected = getattr(args, "transfer_expected", None)
    if action_id is not None or expected is not None:
        if not action_id or not expected or not getattr(args, "plan", None):
            raise ValueError("Transfer investigation requires both action digests and an explicit minimized search plan")
        gate = recommend(args.workspace)
        action = select_transfer_action(gate.get("transfer_actions", []), action_id, expected)["action"]
        if action["route"] != "REVIEWED_SEARCH_PLAN":
            raise ValueError("This transfer action requires permissioned observation, not public search")
        if action["kind"] == "REFUTE_OR_MAP_ANALOG" and not any(route.purpose == "REFUTATION" for route in routes):
            raise ValueError("Analog refutation requires an explicit refutation query")
        # Store only binding digests, not private subjects, episode labels or evidence text.
        plan["transfer"] = {"action_id": action_id, "approval_digest": expected,
                            "study_revision": action["study_revision"], "kind": action["kind"],
                            "evidence_role": "DISCOVERY_SIGNAL"}
    return plan


def execute_public(args, routes, providers, secrets, screening, continuation=None):
    """Run discovery, rank it, fetch bounded originals, and return the next gate."""
    plan = investigation_plan(args, routes, providers, secrets, continuation)
    run = args.workspace / "public-investigation"
    if continuation is not None:
        from public_review import round_folder
        run = round_folder(args.workspace, continuation["round"], existing=False)
    if continuation is not None or "snapshot" in plan or "transfer" in plan:
        if getattr(args, "approve_plan_digest", None) != canonical_digest(plan):
            raise ValueError("Approve the exact review continuation, snapshot or transfer plan digest before execution")
    if run.is_symlink():
        raise ValueError("Public investigation must be inside the study")
    run.mkdir(mode=0o700, exist_ok=True)
    if run.is_symlink() or not run.is_dir() or (os.name == "posix" and run.stat().st_mode & 0o077):
        raise ValueError("Public investigation requires a private directory")
    with _checkpoint_lock(run / "investigation"):
        return public_steps(args, run, routes, providers, secrets, screening, plan)


def public_steps(args, run, routes, providers, secrets, screening, plan):
    # Use the start of the ledger as a durable plan lock. Never re-run a
    # completed stage merely because the process exited before returning JSON.
    ledger = run / "plan.json"
    if ledger.exists() or ledger.is_symlink():
        saved = load(ledger)
        if "adaptive" in plan and args.resume:
            legacy = {**plan, "adaptive": {**plan["adaptive"], "version": 1}}
            if saved == {"plan_sha256": canonical_digest(legacy), "plan": legacy}:
                plan = legacy
        if not args.resume or saved != {"plan_sha256": canonical_digest(plan), "plan": plan}:
            raise ValueError("Resume with the original public investigation plan and limits")
    elif args.resume:
        raise ValueError("There is no public investigation to resume")
    else:
        # A staged receipt is durable before any outgoing request.
        write_receipt(ledger, {"plan_sha256": canonical_digest(plan), "plan": plan})
    identity = canonical_digest(plan)
    gate = recommend(args.workspace)
    method = gate.get("research_method") or {}
    stages = []
    snapshot = providers[0] if "snapshot" in plan else None

    def select_original_routes(queue, redactions, leads=()):
        return original_routes(queue, redactions, leads, snapshot=snapshot)

    def retrieve(name, query_routes, caps, rationale, *, all_providers=False, observed=None):
        path = run / f"{name}.json"
        receipt = run / f"{name}-receipt.json"
        if receipt.exists() or receipt.is_symlink():
            saved = load(receipt)
            state = load_checkpoint(path)
            if saved["output_digest"] != canonical_digest(state):
                raise ValueError("Public investigation output differs from its receipt")
            if observed and saved.get("observation_digest") != canonical_digest(observed[2]):
                raise ValueError("Public routing observations differ from their receipt")
            stages.append(saved)
            return state
        before = datetime.now(timezone.utc).isoformat()
        timer = monotonic()
        state = run_discovery(
            query_routes, observed[0] if observed else providers, checkpoint=path,
            resume=path.exists() or path.is_symlink(), redactions=secrets,
            retain_unavailable=plan.get("adaptive", {}).get("version") == 2,
            all_providers=all_providers, max_calls=caps["calls"],
            max_results=caps["results"], per_call=caps["per_call"],
        )
        attempts = state["attempts"]
        status = "NO_PROVIDER_ATTEMPT"
        if any(row["status"] in {"RETURNED", "EMPTY", "NO_PUBLIC_HITS"} for row in attempts):
            status = "EXECUTED"
        elif attempts:
            status = "ATTEMPTED_WITHOUT_COMPLETION"
        saved = {
            "method": name, "selection_reason": rationale,
            "operation_status": status, "started_at": before,
            "elapsed_seconds": round(monotonic() - timer, 6),
            "timing_scope": "CURRENT_PROCESS_ONLY",
            "token_usage": None, "paid_provider_calls": 0,
            **({"execution": "LOCAL_SNAPSHOT_REPLAY", "external_acquisition_cost": "UNKNOWN",
                "external_acquisition_calls": "UNKNOWN"} if snapshot is not None else {}),
            "inputs": {"queries": state["routes"], "providers": state["providers"], "caps": caps},
            "output_ref": path.name, "output_digest": canonical_digest(state),
            "output_status": state["stop_reason"], "evidentiary_role": "DISCOVERY_SIGNAL",
            "provider_statuses": [row["status"] for row in attempts],
            "provider_attempts": len(attempts), "returned_records": sum(row["result_count"] for row in attempts),
            "record_refs": [row["primary_url"] for row in state["leads"]],
        }
        if observed:
            write_receipt(observed[1], observed[2])
            saved["observation_ref"] = observed[1].name
            saved["observation_digest"] = canonical_digest(observed[2])
        write_receipt(receipt, saved)
        stages.append(saved)
        return state

    if (method.get("status") in {"DEFERRED", "INVALID_FOCUS"}
            or (method.get("status") == "RECOMMENDED" and method.get("tool") != "retrieval")):
        return {"stop_reason": "CONTROLLER_REQUIRES_OTHER_WORK", "next_move": gate, "operations": stages}

    if "adaptive" in plan:
        result = run_adaptive(
            args, run, routes, plan, providers, secrets, stages, retrieve, select_original_routes, write_receipt,
        )
        result.update(plan_sha256=identity, considered_controller_method=method,
                      operations=stages, next_move=recommend(args.workspace))
        write_receipt(run / "summary.json", result)
        return result

    search = retrieve(
        "discovery", routes, plan["search_caps"],
        "Use the approved public search plan to find candidate records and refutation leads.",
        all_providers=True,
    )
    screening_started = monotonic()
    queue = screening(args, search)["inspection_queue"]
    # Preserve the measured local-screening receipt on a completed, identical
    # resume. Re-timing a deterministic replay would change the review basis.
    old_summary = run / "summary.json"
    old_screening = None
    if args.resume and (old_summary.exists() or old_summary.is_symlink()):
        saved_summary = load(old_summary)
        if saved_summary["plan_sha256"] != identity:
            raise ValueError("Existing summary differs from the plan")
        old_screening = next((stage for stage in saved_summary["operations"]
                              if stage["method"] == "local-screening"), None)
    originals = [route for route in select_original_routes(queue, secrets, search["leads"])
                 if any(provider.accepts(route.query) for provider in providers)]
    screen_receipt = {
        "method": "local-screening", "operation_status": "EXECUTED",
        "selection_reason": "Rank provisional public signals, collapse shared origins and reserve rare-case audits.",
        "inputs": {"discovery_digest": canonical_digest(search), "caps": plan["inspection_caps"], "seed": args.seed},
        "output": queue, "evidentiary_role": "DISCOVERY_SIGNAL",
        "elapsed_seconds": round(monotonic() - screening_started, 6),
        "decision_effect": "Ranked records for inspection.",
    }
    if old_screening is not None:
        comparable = {key: value for key, value in screen_receipt.items() if key != "elapsed_seconds"}
        if comparable != {key: value for key, value in old_screening.items() if key != "elapsed_seconds"}:
            raise ValueError("Resumed screening differs from its completed receipt")
        screen_receipt = old_screening
    stages.append(screen_receipt)
    fetched = None
    if originals:
        fetched = retrieve(
            "original-retrieval", originals,
            {"calls": len(originals), "results": len(originals) * 4, "per_call": 4},
            "Use the ranked, deduplicated queue and reserved audit slots to fetch exact public records and comments.",
        )
    if fetched and fetched["leads"]:
        stop = "REVIEW_ORIGINALS"
    elif originals:
        stop = "ORIGINALS_UNAVAILABLE"
    else:
        stop = "NO_SUPPORTED_ORIGINALS"
        stages.append({"method": "original-retrieval", "operation_status": "SKIPPED",
                       "selection_reason": "No queued original is supported by a configured public adapter."})
    result = {
        "plan_sha256": identity, "considered_controller_method": method,
        "operations": stages, "inspection_queue": queue,
        "stop_reason": stop,
        "decision_effect": "None recorded. Review original accounts before coding evidence or changing the decision.",
        "next_move": recommend(args.workspace),
    }
    write_receipt(run / "summary.json", result)
    return result


def write_receipt(path: Path, value):
    """Atomically commit a private receipt, including on interruption."""
    if path.is_symlink():
        raise ValueError("Investigation receipts must be regular files")
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as target:
            json.dump(value, target, indent=2, ensure_ascii=True, allow_nan=False)
            target.write("\n")
            target.flush()
            os.fsync(target.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)
