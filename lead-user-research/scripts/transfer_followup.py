"""Decision-relative, evidence-bound follow-up proposals. No external execution."""
from __future__ import annotations

from study_fingerprint import canonical_digest
from transfer_propagation import GROUPS, DIMENSIONS


def proposals(packet, result):
    """Return small discriminating investigations, not new evidence or qualification."""
    actions = []
    binding = canonical_digest(packet)

    def add(kind, phase, subject, observation, refuter, route, refs=()):
        body = {"kind": kind, "phase": phase, "subject": subject,
                "observation": observation, "refuter": refuter, "route": route,
                "evidence_refs": sorted(set(refs)), "packet_digest": binding,
                "authority": "PROPOSAL_ONLY"}
        actions.append({**body, "action_id": canonical_digest(body)})

    strata = {}
    for row in packet["cohorts"]:
        strata.setdefault(row["stratum"], []).append(row)
    if not strata:
        add("RECRUIT_COHORTS", "C", {"groups": list(GROUPS)},
            "Define the eligible sampling frame and recruit separately; collect comparable recent episodes.",
            "No independent eligible participants or comparable exposure can be established.", "PERMISSIONED_FIELDWORK")
    for stratum, rows in sorted(strata.items()):
        by_group = {group: [r for r in rows if r["group"] == group] for group in GROUPS}
        refs = [ref for row in rows for ref in row["evidence_refs"]]
        missing = [group for group, members in by_group.items() if not members]
        if missing:
            add("RECRUIT_COHORTS", "C", {"stratum": stratum, "groups": missing},
                "Recruit the missing groups independently at comparable exposure and code the same dimensions.",
                "Comparable eligible episodes cannot be obtained; keep the stratum unmatched.", "PERMISSIONED_FIELDWORK", refs)
        for dimension in packet["registration"].get("comparison_dimensions", []):
            observed = {g: {r["codes"][dimension] for r in members} for g, members in by_group.items()}
            unknown = [g for g in GROUPS if "UNKNOWN" in observed[g]]
            if unknown:
                add("RESOLVE_COHORT_CODE", "C", {"stratum": stratum, "dimension": dimension, "groups": unknown},
                    "Inspect the original episode or obtain the missing observation using the common coding guide.",
                    "Originals remain insufficient or independent coding contradicts the proposed code.", "REVIEW_OR_FIELDWORK", refs)
            if not missing and any("PRESENT" in observed[g] and "ABSENT" in observed[h]
                                   for g, h in (("LEAD", "CURRENT_NEED"), ("CURRENT_NEED", "LEAD"),
                                                ("CURRENT_NEED", "COMPARISON"), ("COMPARISON", "CURRENT_NEED"))):
                add("TEST_TRANSFER_BOUNDARY", "C", {"stratum": stratum, "dimension": dimension},
                    "Compare matched exposure and actual consequences; seek a negative case and a rival constraint explanation.",
                    "The pattern disappears after matching, or the mechanism fails under target constraints.", "PERMISSIONED_FIELDWORK", refs)

    analog_rows = sorted(packet["analogs"], key=lambda row: row["domain_key"])
    if not analog_rows or all(any(row["dimensions"][d]["status"] == "CONTRADICTED" for d in DIMENSIONS)
                              for row in analog_rows):
        add("DISCOVER_ANALOG_DOMAINS", "B", {},
            "Abstract the condition-action-consequence; generate near and far domains independently, compare constraint intensity and seek referrals.",
            "Proposed domains lack the same causal relationship or a more demanding relevant constraint.", "REVIEWED_SEARCH_PLAN")
    for row in analog_rows:
        dimensions = row["dimensions"]
        if any(dimensions[d]["status"] == "CONTRADICTED" for d in DIMENSIONS):
            continue
        # Unknown dimensions may have no reviewed evidence; never surface unchecked refs.
        refs = [ref for d in DIMENSIONS if dimensions[d]["status"] == "SUPPORTED"
                for ref in dimensions[d]["evidence_refs"]]
        unknown = [d for d in DIMENSIONS if dimensions[d]["status"] == "UNKNOWN"]
        if unknown:
            add("REFUTE_OR_MAP_ANALOG", "B", {"domain_key": row["domain_key"], "dimensions": unknown},
                "Inspect original accounts for the unresolved correspondences and the declared disanalogy and break condition.",
                "A load-bearing relationship, constraint or target-fit condition is contradicted.", "REVIEWED_SEARCH_PLAN", refs)
        else:
            add("TEST_ANALOG_IN_TARGET", "C", {"domain_key": row["domain_key"]},
                "Extract the principle and compare actual target-user behavior with the existing alternative, using independently recruited cohorts.",
                "The principle fails under target constraints or its advantage is limited to the originating domain.", "PERMISSIONED_FIELDWORK", refs)

    forecast = result["forecast"]
    if forecast["pending"]:
        pending = min(forecast["pending"], key=lambda row: row["target"])
        add("OBSERVE_FORECAST_OUTCOME", "H", {"origin": pending["origin"], "target": pending["target"]},
            "Retain the original prediction receipt with independent custody before outcome observation; collect the registered mainstream event and denominator when due.",
            "Observed incidence misses the registered threshold or the receipt cannot establish prospective custody.", "REGISTERED_LONGITUDINAL")
    reasons = sorted({row["reason"] for row in forecast["skipped"]})
    if reasons or not (forecast["scored"] or forecast["pending"]):
        add("REPAIR_FORECAST_COVERAGE", "H", {"skip_reasons": reasons},
            "Inspect source coverage, reporting delays and missing eligible observations; retain omitted origins without imputation.",
            "Required observation windows or denominators are not comparable or available.", "REVIEWED_DATA_EXPORT")
    diagnostics = forecast.get("diagnostics", {})
    if diagnostics.get("drift", {}).get("status") == "REVIEW_DETERIORATION":
        add("INVESTIGATE_FORECAST_DETERIORATION", "H", {"flags": diagnostics["drift"]["flags"]},
            "Check source changes, exposure mix and rival explanations for recent loss or gain deterioration; keep the prior registration intact.",
            "The apparent deterioration is sampling variation, changed measurement, or disappears under a separate prospective comparison.", "REGISTERED_LONGITUDINAL")
    if forecast["scored"]:
        add("CHALLENGE_PROPAGATION", "H", {"status": forecast["status"],
                                         "false_positives": forecast["false_positives"],
                                         "false_negatives": forecast["false_negatives"]},
            "Review failed predictions and competing explanations against the same mainstream baseline; retain nulls and test a separately registered successor prospectively.",
            "Lead evidence adds no incremental predictive value, or apparent gain disappears under credible baselines or drift.", "REGISTERED_LONGITUDINAL")
    return actions


def route_actions(actions, gate, frozen=False, revision=None):
    """Preserve canonical phase authority even when an analytical action is useful."""
    routed = []
    for action in actions:
        phase = action["phase"]
        if gate["state"] in ("BLOCKED", "HUMAN_REVIEW"):
            disposition = "DEFER_TO_CANONICAL_GATE"
        elif frozen or gate["state"] == "COMPLETE":
            disposition = "SUCCESSOR_OR_AUTHORIZED_POST_FREEZE"
        elif gate["state"] == "READY" and gate["next_phase"] == phase:
            disposition = "REVIEW_BOUNDED_PROPOSAL"
        else:
            disposition = "DEFER_TO_CANONICAL_GATE"
        body = {**action, "disposition": disposition, "canonical_state": gate["state"],
                "canonical_next_phase": gate["next_phase"], "study_revision": revision}
        routed.append({**body, "approval_digest": canonical_digest(body)})
    return routed


def select(actions, action_id, expected):
    matches = [a for a in actions if a["action_id"] == action_id]
    if len(matches) != 1 or matches[0]["approval_digest"] != expected:
        raise ValueError("transfer action is missing or stale; refresh controller status")
    action = matches[0]
    if action["disposition"] != "REVIEW_BOUNDED_PROPOSAL":
        raise ValueError("canonical gate requires another move or a successor study")
    return {"status": "PREVIEW_ONLY", "action": action, "external_calls": 0,
            "next": "Use the existing reviewed public plan or permissioned evidence workflow; no execution or approval is implied."}
