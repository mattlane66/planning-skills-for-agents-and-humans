"""Bounded local replay and longitudinal research advice."""

from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from program_allocation import ADAPTIVE, choose_wave, previously_opened
from program_store import a_time, digest, revision_status
from program_synthesis import DECISIONS, count, entry_by_id, entry_status, refs, require_contract, save_entry, slug, text
from public_snapshot import PublicSnapshot
from rank_discovery import ExcerptIndex
from research_method import METHODS
from source_search import pyramiding_policy_comparison
from study_fingerprint import canonical_digest

ROUTES = {"NEED": "PYRAMID", "SOLUTION": "SOLUTION_LED", "CONSTRAINT": "ANALOG",
          "ENABLER": "PAIR_LED", "CONTRADICTION": "NEED_SOLUTION",
          "NETWORK": "NETWORK", "OBSERVATION": "QUALIFICATION"}
POLICIES = {"SEMANTIC_SEARCH", "SEQUENTIAL_PYRAMID", "PARALLEL_PYRAMID", ADAPTIVE}


def investigation_plan(program, packet, capture_path, *, now=None):
    contract = require_contract(program)
    now = datetime.now(timezone.utc) if now is None else now
    if not contract["permissions"]["local_replay"] or now >= a_time(contract["stop_at"]):
        raise ValueError("the program has no current local replay permission")
    capture = PublicSnapshot(capture_path)
    receipt = capture.snapshot_receipt()
    if packet["capture_sha256"] != receipt["packet_sha256"]:
        raise ValueError("local capture differs from the declared snapshot")
    policy = packet["policy"]
    if policy not in POLICIES:
        raise ValueError("choose a bounded replay policy")
    history = [item["data"] for item in program["entries"].values() if item["kind"] == "INVESTIGATION"]
    basis = refs(program, packet["basis_refs"])
    scopes = {program["studies"][ref["study"]]["revisions"][ref["revision"]]["scope"] for ref in basis}
    expected_scope = ("SYNTHETIC_REFERENCE" if receipt["acquisition_basis"] == "SYNTHETIC_FIXTURE"
                      else "LIVE_STUDY")
    if scopes - {expected_scope}:
        raise ValueError("investigation mixes empirical and synthetic inputs")
    previous = packet.get("previous")
    prior = None
    if previous is not None:
        prior = entry_by_id(program, previous, "INVESTIGATION")
        if prior["acquisition_basis"] != receipt["acquisition_basis"]:
            raise ValueError("cannot continue a run with a different evidence scope")
    rounds_left = contract["budget"]["rounds"] - len(history)
    opens_left = contract["budget"]["source_opens"] - sum(item["source_opens"] for item in history)
    if rounds_left <= 0 or opens_left <= 0:
        raise ValueError("program investigation budget exhausted")
    source_limit = count(packet["source_opens"], 1, opens_left)
    branches = packet["branches"]
    if not isinstance(branches, list) or not 1 <= len(branches) <= contract["budget"]["branches"]:
        raise ValueError("branch count exceeds program cap")
    plan = []
    known = set()
    for raw in branches:
        identifier = slug(raw["id"])
        dependencies = raw.get("after", [])
        query, direction = text(raw["query"]), raw["direction"]
        if (identifier in known or not isinstance(dependencies, list) or set(dependencies) - known
                or direction not in ROUTES or query not in capture.routes):
            raise ValueError("branches need unique IDs, earlier dependencies and captured queries")
        known.add(identifier)
        method = ROUTES[direction]
        plan.append({"id": identifier, "direction": direction, "method": method,
                     "resource": METHODS[method].resource,
                     "query": query, "after": sorted(set(dependencies)),
                     "question": text(raw["question"])})
    referrals = packet.get("referrals", {})
    if not isinstance(referrals, dict) or set(referrals) - capture.records.keys() or any(
        target is not None and target not in capture.records for target in referrals.values()
    ):
        raise ValueError("referrals must use the frozen capture roster")
    manifest = {"contract": "lur-program-replay-v1", "program_sha256": canonical_digest(program),
                "capture_sha256": receipt["packet_sha256"], "acquisition_basis": receipt["acquisition_basis"],
                "captured_at": receipt["captured_at"], "policy": policy, "source_limit": source_limit,
                "branches": plan, "referrals": referrals, "basis_refs": basis, "previous": previous}
    if policy == ADAPTIVE:
        sources, origins = previously_opened(
            [item for item in history if item["acquisition_basis"] == receipt["acquisition_basis"]])
        manifest.update(prior_sources=sorted(sources), prior_origins=sorted(origins))
        if prior is not None and prior["capture_sha256"] == manifest["capture_sha256"]:
            prior_branches = {row["branch"]: row for row in prior["branches"]}
            source_urls = {canonical_digest(url): url for url in capture.records}
            resumed = {}
            for branch in plan:
                old = prior_branches.get(branch["id"])
                if (old is None or old["direction"] != branch["direction"]
                        or old["after"] != branch["after"] or old["question"] != branch["question"]
                        or old["route_sha256"] != canonical_digest(branch["query"])):
                    continue
                # Resume only from actually opened records, using the newly approved
                # referral map and the same frozen capture. No source open is charged.
                pending_referrals = {}
                for output in reversed(old["outputs"]):
                    target = referrals.get(source_urls[output["source"]])
                    if target is not None and canonical_digest(target) not in sources:
                        pending_referrals.setdefault(target, output["source"])
                if pending_referrals:
                    resumed[branch["id"]] = list(pending_referrals.items())
            if resumed:
                manifest["resumed_referrals"] = resumed
    return manifest, capture


def execute_investigation(program, packet, capture_path, approval, *, now=None):
    # A retried, already committed approval cannot charge the budget again.
    for identifier, item in program["entries"].items():
        if item["kind"] == "INVESTIGATION" and item["data"]["approval"] == approval:
            if item["data"]["request_sha256"] != canonical_digest(packet):
                raise ValueError("approval already belongs to a different request")
            if PublicSnapshot(capture_path).snapshot_receipt()["packet_sha256"] != item["data"]["capture_sha256"]:
                raise ValueError("approved replay is bound to a different capture")
            return identifier
    plan, capture = investigation_plan(program, packet, capture_path, now=now)
    if not digest(approval) or approval != canonical_digest(plan):
        raise ValueError("execute only the current, exactly approved program replay")
    policy = plan["policy"]
    report = {branch["id"]: {"branch": branch["id"], "direction": branch["direction"],
                             "method": branch["method"], "after": branch["after"],
                             "route_sha256": canonical_digest(branch["query"]),
                             "question": branch["question"], "source_opens": 0, "outputs": [],
                             "status": "NOT_STARTED"} for branch in plan["branches"]}
    pending, visited = {}, {}
    overlaps = defaultdict(set)
    origin_members = defaultdict(set)
    for branch in plan["branches"]:
        identifier = branch["id"]
        hits = capture.search(branch["query"], len(capture.records))
        scores = ExcerptIndex({hit.primary_url: hit.snippet for hit in hits}).similarities(branch["question"])
        ordered = sorted(hits, key=lambda hit: (-scores.get(hit.primary_url, 0), hit.primary_url))
        resumed = dict(plan.get("resumed_referrals", {}).get(identifier, []))
        pending[identifier] = deque(resumed.items())
        pending[identifier].extend((hit.primary_url, "CAPTURED_QUERY") for hit in ordered
                                   if hit.primary_url not in resumed)
        visited[identifier] = set()
    # Schedule ready routes in bounded waves. Commit outputs in route order
    # regardless of worker completion order, so an exact replay is deterministic.
    opened = 0
    allocations = []
    opened_sources, opened_origins = set(plan.get("prior_sources", [])), set(plan.get("prior_origins", []))
    with ThreadPoolExecutor(max_workers=min(8, len(report))) as workers:
        while opened < plan["source_limit"]:
            wave = []
            remaining = plan["source_limit"] - opened
            if policy == ADAPTIVE:
                wave, choice = choose_wave(
                    plan, capture, pending, report, remaining, opened_sources, opened_origins)
                allocations.append(choice)
            else:
                for branch in plan["branches"]:
                    identifier = branch["id"]
                    if any(not report[parent]["outputs"] for parent in branch["after"]):
                        continue
                    queue = pending[identifier]
                    while queue and queue[0][0] in visited[identifier]:
                        queue.popleft()
                    if not queue:
                        continue
                    url, arrived_by = queue.popleft()
                    visited[identifier].add(url)
                    wave.append((branch, url, arrived_by))
                    if policy == "SEQUENTIAL_PYRAMID" or len(wave) == remaining:
                        break
            if not wave:
                break
            opened_records = workers.map(lambda item: capture.search("record:" + item[1], 1), wave)
            for (branch, url, arrived_by), (hit,) in zip(wave, opened_records, strict=True):
                identifier = branch["id"]
                receipt = report[identifier]
                key = canonical_digest(url)
                origin = canonical_digest(hit.original_url or hit.primary_url)
                opened_sources.add(key)
                opened_origins.add(origin)
                overlaps[key].add(identifier)
                origin_members[origin].add(identifier)
                receipt["input_refs"] = [report[parent]["outputs"][0]["source"] for parent in branch["after"]]
                receipt["source_opens"] += 1
                receipt["status"] = "EXECUTED"
                receipt["outputs"].append({"source": key, "origin": origin, "arrived_by": arrived_by})
                opened += 1
                referral = plan["referrals"].get(url)
                if policy != "SEMANTIC_SEARCH" and referral is not None:
                    pending[identifier].appendleft((referral, key))
    for branch in report.values():
        if branch["status"] == "NOT_STARTED":
            branch["status"] = ("DEPENDENCY_NOT_MET" if any(not report[parent]["outputs"] for parent in branch["after"])
                                else ("NO_NEW_CAPTURED_ORIGIN" if policy == ADAPTIVE else "NO_CAPTURED_HITS")
                                if not pending[branch["branch"]] else "BUDGET_EXHAUSTED")
    opens = sum(row["source_opens"] for row in report.values())
    result = {"approval": approval, "request_sha256": canonical_digest(packet), "policy": policy,
              "previous": plan["previous"], "basis_refs": plan["basis_refs"],
              "capture_sha256": plan["capture_sha256"], "captured_at": plan["captured_at"],
              "acquisition_basis": plan["acquisition_basis"], "source_limit": plan["source_limit"],
              "source_opens": opens, "external_provider_calls": 0, "provider_spend": 0,
              "stop_reason": "SOURCE_LIMIT" if opens == plan["source_limit"] else "NO_RUNNABLE_HITS",
              "methods": ["PublicSnapshot.search", "ExcerptIndex.similarities", "observed_referral_following"],
              "branches": list(report.values()), "evidentiary_role": "DISCOVERY_ONLY",
              "shared_sources": {key: sorted(branches) for key, branches in overlaps.items() if len(branches) > 1},
              "shared_origins": {key: sorted(branches) for key, branches in origin_members.items() if len(branches) > 1}}
    if policy == ADAPTIVE:
        result.update(
            allocation=allocations, declared_distinct_origins=len(origin_members),
            uninvoked_methods=[
                {"method": "BEHAVIORAL_SIMULATION", "reason": "No separately approved evidence-bound invocation in replay."},
                {"method": "SCALED_INTERVIEW", "reason": "No permissioned interview packet and companion approval in replay."},
            ],
        )
    return save_entry(program, "INVESTIGATION", result)


def compare_referral_policies(packet):
    return pyramiding_policy_comparison(packet)


def changes(program, study, older, newer):
    record = program["studies"][study]
    revisions, order = record["revisions"], record["sequence"]
    if older not in order or newer not in order or order.index(older) >= order.index(newer):
        raise ValueError("compare an older imported revision with a later imported revision")
    left, right = revisions[older], revisions[newer]
    if "observations" not in left or "observations" not in right:
        raise ValueError("longitudinal comparison requires two upgraded observations snapshots")
    a, b = left["observations"], right["observations"]
    older_keys = {item["observation_digest"] for item in a.values()}
    rows = []
    updated = {ref for ref in a.keys() & b.keys() if a[ref]["observation_digest"] != b[ref]["observation_digest"]}
    for ref in sorted(a.keys() | b.keys()):
        old, new = a.get(ref), b.get(ref)
        prior = {"study": study, "revision": older, "record": ref}
        after = {"study": study, "revision": newer, "record": ref}
        if (old and revision_status(program, prior) == "INVALIDATED"
                or new and revision_status(program, after) == "INVALIDATED"):
            status = "INVALIDATED"
        elif new is None:
            status = "MISSING_FROM_NEW_REVISION"
        elif old is None:
            status = "REOBSERVED" if new["observation_digest"] in older_keys else "NEW_OBSERVATION"
        elif ref in updated:
            status = "CHANGED_RECORD_REQUIRES_REVIEW"
        elif old["clocks"] != new["clocks"]:
            status = "REOBSERVED"
        else:
            status = "UNCHANGED"
        rows.append({"record": ref, "status": status, "previous": old, "current": new})
    refutation = [identifier for identifier, item in program["entries"].items()
                  if item["kind"] == "HYPOTHESIS" and any(term["stance"] == "CONTRADICTS"
                     and term["ref"]["study"] == study and term["ref"]["revision"] == newer
                     for term in item["data"]["observations"])]
    return {"study": study, "previous_revision": older, "new_revision": newer, "observations": rows,
            "reviewed_contradictions": refutation}


def recommend(program, packet, *, now=None):
    """Rank declared investigations qualitatively, with explicit costs and delays."""
    contract = require_contract(program)
    now = datetime.now(timezone.utc) if now is None else now
    runs = [item["data"] for item in program["entries"].values() if item["kind"] == "INVESTIGATION"]
    left = contract["budget"]["source_opens"] - sum(item["source_opens"] for item in runs)
    if packet.get("stop_condition_met") is True or now >= a_time(contract["stop_at"]):
        return {"action": "TERMINATE", "reason": "declared stop condition or deadline reached", "proposals": []}
    if not contract["permissions"]["local_replay"] or left <= 0 or len(runs) >= contract["budget"]["rounds"]:
        return {"action": "PAUSE", "reason": "remaining replay permission or budget is insufficient", "proposals": []}
    proposals = []
    identifiers = set()
    for item in packet["proposals"] if "proposals" in packet else draft_proposals(program):
        identifier = slug(item["id"])
        if identifier in identifiers:
            raise ValueError("proposal IDs must be unique")
        identifiers.add(identifier)
        if item["action"] not in DECISIONS - {"PAUSE", "TERMINATE"}:
            raise ValueError("select an investigation action")
        hypothesis = item.get("hypothesis")
        if hypothesis:
            entry_by_id(program, hypothesis, "HYPOTHESIS")
        status = entry_status(program, program["entries"][hypothesis]) if hypothesis else "UNLINKED"
        cost = count(item["source_opens"], 1)
        if cost > left:
            continue
        if status != "CURRENT" and hypothesis and item["action"] not in {"REVISIT", "REDIRECT"}:
            continue
        priority = tuple(count(item[key], 1, 3) for key in ("decision_relevance", "uncertainty", "learning"))
        proposals.append({"id": identifier, "action": item["action"], "hypothesis": hypothesis,
                          "basis_refs": refs(program, item.get("basis_refs", [])),
                          "hypothesis_status": status, "reason": text(item["reason"]),
                          "expected_observation": text(item["expected_observation"]),
                          "source_opens": cost, "delay_days": count(item["delay_days"]),
                          "priority": priority})
    proposals.sort(key=lambda item: (*(-rank for rank in item["priority"]), item["source_opens"],
                                     item["delay_days"], item["id"]))
    return {"action": proposals[0]["action"] if proposals else "PAUSE", "proposals": proposals,
            "remaining_source_opens": left, "basis": "DECLARED_ORDINAL_PRIORITIES", "automatic_execution": False}


def draft_proposals(program):
    """Derive reviewable leads from current gaps or stale and contradicted hypotheses."""
    superseded = {entry["data"]["supersedes"] for entry in program["entries"].values()
                  if entry["kind"] == "HYPOTHESIS"}
    proposals = []
    for identifier, item in sorted(program["entries"].items()):
        if item["kind"] != "HYPOTHESIS" or identifier in superseded:
            continue
        body = item["data"]
        status = entry_status(program, item)
        if status != "CURRENT":
            action, reason = "REVISIT", "An input was revised or withdrawn."
        elif body["assessment"] in {"WEAKENED", "REJECTED"}:
            action, reason = "REDIRECT", "A reviewed counterexample challenges the proposed mechanism."
        elif body["opposition_assessment"] == "UNRESOLVED":
            action, reason = "CONTINUE", "Look for a counterexample before relying on the proposed mechanism."
        else:
            action, reason = "EXPAND", "Test the declared transfer boundary in a new setting."
        proposals.append({"id": "test-" + identifier[7:23], "action": action, "hypothesis": identifier,
                          "reason": reason, "expected_observation": body["falsification_test"],
                          "decision_relevance": 1, "uncertainty": 1, "learning": 1,
                          "source_opens": 1, "delay_days": 0})
    return proposals


def save_proposals(program, packet):
    return save_entry(program, "PROPOSALS", recommend(program, packet))
