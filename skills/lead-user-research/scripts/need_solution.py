"""Structural checks for open need–solution discovery, not empirical certification."""
from __future__ import annotations

DIRECTIONS = ("NEED_LED", "SOLUTION_LED", "PAIR_LED")
HUMAN_BASES = {"REAL_HUMAN_TRACE", "REAL_HUMAN_STATEMENT", "REAL_HUMAN_ARTIFACT",
               "INDEPENDENT_OBSERVATION", "EVENT_LOG"}
PAIR_FIELDS = ("need", "solution", "context", "baseline", "incremental_benefit",
               "cost_and_effort", "transfer_constraints", "externalities",
               "rival_explanation", "next_empirical_test")


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def validate_need_solution(decision, coverage, search_log, evidence, *, require_coverage=False):
    """Check optional Q provenance and OPEN coverage; preserve legacy studies."""
    errors = []
    decision = decision if isinstance(decision, dict) else {}
    coverage = coverage if isinstance(coverage, dict) else {}
    mode = decision.get("need_solution_mode")
    if mode is not None and mode not in ("OPEN", "FOCUSED"):
        errors.append("need_solution_mode must be OPEN or FOCUSED")
    rows = search_log if isinstance(search_log, list) else []
    by_id = {r["evidence_id"]: r for r in evidence if isinstance(r, dict)
             and isinstance(r.get("evidence_id"), str)} if isinstance(evidence, list) else {}
    routed = {direction: set() for direction in DIRECTIONS}

    def refs(value, owner, human=False, required=False):
        if not isinstance(value, list) or any(not isinstance(ref, str) for ref in value):
            errors.append(f"{owner} requires a list of evidence refs")
            return
        if required and not value:
            errors.append(f"{owner} requires evidence refs")
        for ref in value:
            item = by_id.get(ref)
            if item is None:
                errors.append(f"{owner} unknown evidence ref {ref}")
            elif human and item.get("evidence_basis") not in HUMAN_BASES:
                errors.append(f"{owner} requires human evidence; {ref} is not eligible")

    for row in rows:
        if not isinstance(row, dict) or "pair_discovery" not in row:
            continue
        owner = str(row.get("search_id", "search row"))
        data = row["pair_discovery"]
        if not isinstance(data, dict) or not nonempty(row.get("search_id")):
            errors.append(f"{owner} pair_discovery must be an object on a Q search row")
            continue
        direction = data.get("direction")
        if direction not in DIRECTIONS:
            errors.append(f"{owner} invalid pair discovery direction")
        elif row.get("evidentiary_role") not in ("DISCOVERY_SIGNAL", "CONTEXT"):
            errors.append(f"{owner} pair discovery requires discovery/context role")
        elif nonempty(row.get("query_or_route")):
            routed[direction].add(owner)
        for key in ("clue", "result_or_limitation"):
            if not nonempty(data.get(key)):
                errors.append(f"{owner} missing {key}")
        pairs = data.get("pairs")
        if not isinstance(pairs, list):
            errors.append(f"{owner} pairs must be a list (empty for negative results)")
            continue
        for index, pair in enumerate(pairs, 1):
            label = f"{owner}:pair-{index}"
            if not isinstance(pair, dict):
                errors.append(f"{label} must be an object")
                continue
            for key in PAIR_FIELDS:
                if not nonempty(pair.get(key)):
                    errors.append(f"{label} missing {key}; use explicit UNKNOWN if unavailable")
            kind = pair.get("kind")
            if kind not in ("OBSERVED", "HYPOTHESIS"):
                errors.append(f"{label} invalid kind")
            refs(pair.get("evidence_refs"), label, human=kind == "OBSERVED", required=kind == "OBSERVED")
            origin = pair.get("prior_problem")
            if origin not in ("FORMULATED", "NOT_FORMULATED", "UNKNOWN"):
                errors.append(f"{label} invalid prior_problem")
            refs(pair.get("origin_refs"), label + " origin", human=True,
                 required=origin in ("FORMULATED", "NOT_FORMULATED"))
            if origin != "UNKNOWN" and kind != "OBSERVED":
                errors.append(f"{label} hypothetical pairing cannot establish innovation origin")
            if pair.get("viability") not in ("UNKNOWN", "PLAUSIBLE", "CONTRADICTED", "OBSERVED_CONTEXT_ONLY"):
                errors.append(f"{label} invalid viability")
            if pair.get("viability") == "OBSERVED_CONTEXT_ONLY" and kind != "OBSERVED":
                errors.append(f"{label} observed viability requires an observed pairing")
            alternatives = pair.get("alternative_formulations")
            if not isinstance(alternatives, list) or not alternatives or not all(nonempty(x) for x in alternatives):
                errors.append(f"{label} requires alternative formulations or explicit limitation")
    assessment = coverage.get("need_solution_routes")
    required = require_coverage and mode == "OPEN"
    if assessment is None and not required:
        return errors
    if not isinstance(assessment, dict):
        return errors + ["OPEN discovery requires coverage.need_solution_routes"]
    if set(assessment) - set(DIRECTIONS):
        errors.append("unknown need_solution_routes direction")
    for direction in DIRECTIONS:
        route = assessment.get(direction)
        if route is None and not required:
            continue
        if not isinstance(route, dict):
            errors.append(f"missing route assessment: {direction}")
            continue
        status = route.get("status")
        if status not in ("SEARCHED", "DEFERRED") or not nonempty(route.get("rationale")):
            errors.append(f"{direction} requires SEARCHED or DEFERRED and a rationale")
        search_refs = route.get("search_refs")
        if not isinstance(search_refs, list) or any(not isinstance(x, str) for x in search_refs):
            errors.append(f"{direction} requires search_refs list")
        elif status == "SEARCHED" and (not search_refs or not set(search_refs) <= routed[direction]):
            errors.append(f"{direction} SEARCHED requires matching executed Q records")
        elif status == "DEFERRED" and search_refs:
            errors.append(f"{direction} DEFERRED cannot claim executed search refs")
    return errors
