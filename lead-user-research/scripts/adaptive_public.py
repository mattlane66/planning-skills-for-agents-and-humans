"""Bounded second-pass routing from provisional public observations."""

from __future__ import annotations

from itertools import islice
from math import ceil
import re

from companion_methods import load
from rank_discovery import inspection_queue
from social_research import UNAVAILABLE_REASONS, normalize_primary_url, sanitize_text
from study_fingerprint import canonical_digest


GENERIC = frozenset(
    "after also and are because before being can could does during from have into more often only "
    "people should some than that their them there these they thing this those using want were what "
    "when where whether which while will with without would".split()
)
COUNTER_CUE = re.compile(
    r"\b(?:already (?:works?|solved|handled)|no (?:need|conflicts?|coordination)\b|"
    r"without (?:conflicts?|collisions?|coordination)|stopped using|rolled back|reverted)\b",
    re.IGNORECASE,
)
EXACT = {"EXACT_PUBLIC_RECORD", "LINKED_RECORD_METADATA"}


def terms(value):
    tokens = re.findall(r"[^\W_]{3,}", value.casefold())
    return list(dict.fromkeys(
        token.removesuffix("s") if len(token) > 4 and not token.endswith(("ss", "is", "us"))
        else token for token in tokens if token not in GENERIC
    ))


def origin_key(url):
    return url.split("#", 1)[0].rstrip("/")


def code_hit(hit, query, topic, secrets, lineage):
    if hit.public is not True:
        return None
    ref = normalize_primary_url(hit.primary_url, secrets)
    if not ref:
        return None
    original = normalize_primary_url(hit.original_url, secrets)
    thread = normalize_primary_url(hit.thread_url, secrets)
    origin = origin_key(original or thread or lineage.get(ref, ref))
    preview = sanitize_text(f"{hit.title[:600]} {hit.snippet[:1500]}", secrets)
    tokens = set(terms(preview))
    matches = [term for term in topic if term in tokens]
    minimum = min(4, max(2, ceil(len(topic) / 3)), len(topic))
    anchors = topic[:3]
    enough_anchors = sum(term in tokens for term in anchors) >= min(2, len(anchors))
    reading = "DISCUSSION_EXCERPT" if query.startswith("thread:") else "DISCOVERY_EXCERPT"
    if query == f"record:{ref}":
        reading = ("LINKED_RECORD_METADATA" if original and original != ref
                   and hit.snippet == hit.title else "EXACT_PUBLIC_RECORD")
    return {
        "source_ref": ref, "origin_ref": origin, "reading": reading, "matches": matches,
        "topic_cue": len(matches) >= minimum and enough_anchors,
        "counterexample_cue": bool(COUNTER_CUE.search(preview)),
        "excerpt_digest": canonical_digest(preview),
    }


class ObservedProvider:
    """Observe bounded text locally and retain only routing cues and their digest."""

    def __init__(self, adapter, code, observations, persist):
        self.adapter = adapter
        self.name = adapter.name
        self.code = code
        self.observations = observations
        self.persist = persist

    @property
    def last_usage(self):
        return getattr(self.adapter, "last_usage", None)

    def accepts(self, query):
        return self.adapter.accepts(query)

    def search(self, query, limit):
        rows = list(islice(self.adapter.search(query, limit), limit))
        for hit in rows:
            coded = self.code(hit, query)
            if coded:
                ref = coded["source_ref"]
                previous = self.observations.get(ref)
                if previous is None or coded["reading"] in EXACT:
                    self.observations[ref] = coded
        self.persist()
        return rows


def scoped_queue(state, observations, budget, audit, seed, excluded, eligible, refutation_refs=()):
    pool, origins = [], set(excluded)
    # Reserve lower-ranked cases for audit while preferring the declared topic.
    def priority(row):
        ref = row["primary_url"]
        return (not observations.get(ref, {}).get("topic_cue"), ref not in refutation_refs)

    rows = sorted(state["leads"], key=priority)
    for row in rows:
        ref = row["primary_url"]
        coded = observations.get(ref)
        if coded and eligible(ref) and coded["origin_ref"] not in origins and origin_key(ref) not in origins:
            origins.add(coded["origin_ref"])
            origins.add(origin_key(ref))
            pool.append(row)
    if not budget or not pool:
        return []
    matches = [r for r in pool if observations[r["primary_url"]]["topic_cue"]]
    refutation = [r for r in matches if r["primary_url"] in refutation_refs]
    reserved = inspection_queue({**state, "leads": refutation}, 1, 0, seed) if refutation else []
    selected = [{**row, "lane": "adaptive_refutation"} for row in reserved]
    reserved_refs = {ref for row in selected for ref in row["source_refs"]}
    ordinary_slots = budget - audit - len(selected)
    if ordinary_slots:
        ordinary = [r for r in matches if r["primary_url"] not in reserved_refs]
        selected.extend(inspection_queue({**state, "leads": ordinary}, ordinary_slots, 0, seed))
    chosen = {ref for row in selected for ref in row["source_refs"]}
    remaining = [row for row in pool if row["primary_url"] not in chosen]
    slots = budget - len(selected)
    if slots and remaining:
        extra = inspection_queue({**state, "leads": remaining}, slots, slots - 1, seed)
        selected.extend({**row, "lane": "adaptive_audit"} for row in extra)
    return selected


def run_adaptive(args, folder, routes, plan, providers, secrets, stages, retrieve, original_routes,
                 write_receipt):
    topic = plan["adaptive"]["topic_terms"]
    initial = next((route for route in routes if route.purpose != "REFUTATION"
                    and not route.query.startswith(("record:", "thread:"))), routes[0])
    rest = [route for route in routes if route != initial]
    total, inspection = plan["search_caps"], plan["inspection_caps"]
    two_passes = bool(rest and total["calls"] > 1 and total["results"] > 1)
    first_calls = min(len(providers), total["calls"] - 1) if two_passes else total["calls"]
    first_results = min(total["results"] - 1, total["per_call"] * first_calls) if two_passes else total["results"]
    first_slots = max(1, inspection["originals"] // 2) if two_passes else inspection["originals"]
    first_audit = min(first_slots - 1, inspection["audit"] // 2) if two_passes else inspection["audit"]
    unavailable, excluded, attempted, returned = set(), set(), set(), set()
    observed, queue, refutation_inspected = {}, [], set()

    def available():
        return [p for p in providers if p.name not in unavailable]

    def read(name, selected, caps, rationale, lineage, *, all_providers=False):
        sidecar = folder / f"{name}-observations.json"
        values = load(sidecar) if sidecar.exists() or sidecar.is_symlink() else {}
        if not isinstance(values, dict):
            raise ValueError("Invalid local observation sidecar")

        def code(hit, query):
            return code_hit(hit, query, topic, secrets, lineage)

        def persist():
            write_receipt(sidecar, values)

        adapters = [ObservedProvider(p, code, values, persist) for p in available()]
        state = retrieve(name, selected, caps, rationale, all_providers=all_providers,
                         observed=(adapters, sidecar, values))
        for row in state["attempts"]:
            if row["status"] in UNAVAILABLE_REASONS:
                unavailable.add(row["provider"])
        kept = {row["primary_url"]: values[row["primary_url"]] for row in state["leads"]
                if row["primary_url"] in values}
        return state, kept

    def stage(label, queries, calls, results, slots, audit, rationale, *, all_providers=False):
        state, found = read(
            f"{label}-discovery", queries, {"calls": calls, "results": results, "per_call": total["per_call"]},
            rationale, {}, all_providers=all_providers,
        )
        purposes = {row["route_id"]: row["purpose"] for row in state["routes"]}
        attempted.update(purposes[r["route_id"]] for r in state["attempts"])
        successful = [r for r in state["attempts"] if r["status"] == "RETURNED"]
        returned.update(purposes[r["route_id"]] for r in successful)
        refutation_ids = {lead_id for r in successful if purposes[r["route_id"]] == "REFUTATION"
                          for lead_id in r["lead_ids"]}
        refutation_refs = {r["primary_url"] for r in state["leads"] if r["lead_id"] in refutation_ids}
        current = available()
        def eligible(ref):
            return any(p.accepts(f"record:{ref}") for p in current)
        priority_refs = refutation_refs if plan["adaptive"]["version"] >= 2 else ()
        selected = scoped_queue(state, found, slots, audit, args.seed, excluded, eligible, priority_refs)
        queue.extend(selected)
        for row in selected:
            for ref in row["source_refs"]:
                excluded.update((origin_key(ref), found[ref]["origin_ref"]))
        original = [r for r in original_routes(selected, secrets, state["leads"])
                    if any(p.accepts(r.query) for p in current)]
        stages.append({"method": "provisional-scope-screen", "operation_status": "EXECUTED",
                       "selection_reason": "Check topic cues and shared origins, then reserve a lower-ranked audit.",
                       "inputs": {"observation_count": len(found), "original_budget": slots, "reserved_audit": audit},
                       "output": selected, "decision_effect": "Selected records to reopen for provisional review."})
        if original:
            lineage = {ref: row["origin_ref"] for ref, row in found.items()}
            _, details = read(f"{label}-originals", original,
                              {"calls": len(original), "results": len(original) * 4, "per_call": 4},
                              "Reopen exact originals and bounded discussion context.", lineage)
            for ref, row in details.items():
                if row["reading"] == "EXACT_PUBLIC_RECORD" and row["topic_cue"] and ref in refutation_refs:
                    refutation_inspected.add(ref)
                if ref not in observed or row["reading"] in EXACT:
                    observed[ref] = row
        return state, found

    first, initial_found = stage("initial", [initial], first_calls, first_results, first_slots, first_audit,
                                 "Start with the preapproved scope.", all_providers=True)
    relevant = [row for row in observed.values() if row["reading"] == "EXACT_PUBLIC_RECORD" and row["topic_cue"]]
    origins = {row["origin_ref"] for row in relevant}
    found_origins = [row["origin_ref"] for row in initial_found.values() if row["topic_cue"]]
    shared = len(origins) < len(relevant) or len(set(found_origins)) < len(found_origins)
    contrary = any(row["counterexample_cue"] for row in relevant)
    reason = ("LOW_TOPIC_COVERAGE" if not relevant else "SHARED_ORIGIN" if shared
              else "COUNTEREXAMPLE_CUE" if contrary else "SEEK_DISCONFIRMING_ORIGINALS")
    calls_left = total["calls"] - len(first["attempts"])
    results_left = total["results"] - sum(a["limit"] if a["status"] in {"STARTED", "INTERRUPTED"}
                                          else a["result_count"] for a in first["attempts"])
    second = []
    if two_passes and calls_left and results_left and available():
        contrary_routes = [r for r in rest if r.purpose == "REFUTATION"]
        ordinary = [r for r in rest if r.purpose != "REFUTATION"]
        if not relevant and len(ordinary) > 1:
            ordinary = ordinary[1:] + ordinary[:1]
        elif shared:
            ordinary.sort(key=lambda route: route.path == initial.path)
        second = contrary_routes + ordinary if contrary else contrary_routes[:1] + ordinary + contrary_routes[1:]
    stages.append({"method": "adaptive-route-selection", "operation_status": "EXECUTED",
                   "selection_reason": reason, "inputs": {"on_topic_exact": len(relevant),
                       "distinct_candidate_origins": len(origins), "counterexample_cue": contrary},
                   "output": [r.query for r in second],
                   "decision_effect": ("Ordered a bounded second pass." if second else "Stopped inside approved limits.")})
    if second:
        other_slots = inspection["originals"] - first_slots
        other_audit = min(max(0, other_slots - 1), inspection["audit"] - first_audit)
        stage("adaptive", second, calls_left, results_left, other_slots, other_audit,
              "Probe refutation and approved alternate routes. Routing reason: " + reason)

    relevant = [r for r in observed.values() if r["reading"] == "EXACT_PUBLIC_RECORD" and r["topic_cue"]]
    distinct = {r["origin_ref"] for r in relevant}
    stop = ("REVIEW_PROVISIONAL_ORIGINALS" if len(distinct) >= 2 and refutation_inspected
            else "INSUFFICIENT_PROVISIONAL_COVERAGE")
    return {"stop_reason": stop, "inspection_queue": queue, "provisional_observations": list(observed.values()),
            "reassessment": {"on_topic_exact_records": len(relevant), "distinct_candidate_origins": len(distinct),
                "refutation_route_attempted": "REFUTATION" in attempted,
                "refutation_route_returned_leads": "REFUTATION" in returned,
                "refutation_on_topic_exact_refs": sorted(refutation_inspected),
                "unavailable_providers": sorted(unavailable),
                "counterexample_cue_refs": [r["source_ref"] for r in relevant if r["counterexample_cue"]]},
            "decision_effect": "Public routing cues only. Review exact records before entering evidence or deciding."}
