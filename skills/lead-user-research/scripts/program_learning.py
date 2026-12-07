"""Revision-bound private interview feedback and cumulative decision synthesis."""

from __future__ import annotations

from html import escape
from pathlib import Path

from interview_portfolio import plan, usable_evidence
from program_investigation import changes
from program_store import revision_status, snapshot
from program_synthesis import entry_status, origin_groups, resolve
from research_intelligence import review_dossier, load
from study_fingerprint import canonical_digest, study_fingerprint

OUTCOMES = {"COMPLETED", "PARTIAL", "DECLINED", "NO_SHOW", "NOT_ATTEMPTED"}
JUDGMENTS = {"NEW_EVIDENCE", "CONTRADICTS", "CONFIRMS", "NO_NEW_EVIDENCE", "UNRESOLVED"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def text(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 4000


def mins(value):
    return type(value) is int and value >= 0


def bind(program, study, root, expected):
    revision, body = snapshot(root)
    require(revision == expected and program["studies"][study]["revisions"].get(revision) == body,
            "Workspace must match the exact imported revision")
    require(body["scope"] == "LIVE_STUDY", "Interview feedback requires a live study")
    return body


def feedback(program, study, previous_root, current_root, packet):
    """Recompute the old shortlist and reconcile reviewed fieldwork to a successor.

    No source acquisition, interpretation or evidence promotion. Result remains
    private and advisory; a fresh portfolio requires its ordinary review.
    """
    record = program["studies"][study]
    old, new = packet["previous_revision"], packet["new_revision"]
    sequence = record["sequence"]
    require(new == record["current"] and old in sequence and new in sequence
            and sequence.index(new) == sequence.index(old) + 1,
            "Feedback requires consecutive imported revisions ending at current")
    left = bind(program, study, previous_root, old)
    right = bind(program, study, current_root, new)
    require(left.get("workspace_id") and left["workspace_id"] == right.get("workspace_id"),
            "Feedback requires stable canonical study identity")
    require(packet.get("reviewed") is True and text(packet.get("review_rationale")),
            "Explicit reviewed fieldwork reconciliation required")
    old_packet = packet["portfolio_packet"]
    old_plan = plan(previous_root, old_packet)
    require(packet.get("portfolio_digest") == canonical_digest(old_plan),
            "Prior portfolio digest does not match recomputed plan")
    selected = {row["candidate_id"]: row for row in old_plan["selected"]}
    require(bool(selected), "No selected participants to reconcile")
    observations = changes(program, study, old, new)["observations"]
    changed = {row["record"]: row for row in observations}
    sources = {s["source_id"]: s for s in load(current_root, "sources.json", [])}
    evidence = {e["evidence_id"]: e for e in load(current_root, "evidence.json", [])}
    questions = {q["observability_id"]: q for q in load(current_root, "observability.json", [])}
    seen, used, total, outcomes = set(), set(), 0, []
    prior_digests = {meta["observation_digest"] for meta in left.get("observations", {}).values()}
    for row in packet["outcomes"]:
        cid, status = row["candidate_id"], row["status"]
        require(cid in selected and cid not in seen and status in OUTCOMES, "Unknown or repeated fieldwork outcome")
        seen.add(cid)
        require(mins(row["actual_minutes"]) and text(row.get("rationale")), "Record actual minutes and outcome rationale")
        total += row["actual_minutes"]
        attempted = status in {"COMPLETED", "PARTIAL"}
        require((attempted and row["actual_minutes"] > 0) or not attempted, "Completed/partial interviews require actual time")
        planned = {q["question_ref"] for q in selected[cid]["questions"]}
        qseen, judgments = set(), []
        for item in row["questions"]:
            qid, judgment = item["question_ref"], item["judgment"]
            require(qid in planned and qid not in qseen and judgment in JUDGMENTS
                    and text(item.get("rationale")), "Invalid interview question reconciliation")
            qseen.add(qid)
            refs = item["evidence_refs"]
            require(isinstance(refs, list) and all(isinstance(e, str) for e in refs)
                    and len(refs) == len(set(refs)), "Evidence references must be distinct")
            if judgment in {"NEW_EVIDENCE", "CONFIRMS", "CONTRADICTS"}:
                require(attempted and row.get("permission_confirmed") is True and refs,
                        "Learning claims require completed/partial permissioned fieldwork and evidence")
            else:
                require(not refs, "Unresolved or no-new-evidence outcomes cannot claim new evidence")
            for eid in refs:
                current = changed.get(eid, {})
                end = {"study": study, "revision": new, "record": eid}
                meta = right.get("observations", {}).get(eid, {})
                digest = meta.get("observation_digest")
                require(current.get("status") == "NEW_OBSERVATION" and digest and digest not in prior_digests
                        and digest not in used and meta.get("claim_eligible") is True
                        and revision_status(program, end) == "CURRENT"
                        and usable_evidence(evidence.get(eid, {}), sources),
                        "Learning requires distinct, new, available human observations; copied, revised, or withdrawn records cannot count")
                used.add(digest)
            # A fieldwork judgment is not a canonical resolution or confirmation.
            judgments.append({"question_ref": qid, "judgment": judgment, "evidence_refs": sorted(refs),
                              "rationale": item["rationale"],
                              "current_resolution": questions.get(qid, {}).get("resolution", "ABSENT_REQUIRES_REVIEW")})
        require(qseen == planned, "Reconcile every selected question, including no-shows and unknowns")
        outcomes.append({"candidate_id": cid, "status": status, "actual_minutes": row["actual_minutes"],
                         "rationale": row["rationale"], "questions": judgments})
    require(seen == selected.keys(), "Reconcile every selected participant")
    remaining = max(0, old_plan["budget_minutes"] - total)
    dossier = review_dossier(current_root)
    # Preserve the remaining cap as a recommendation, not a new approval.
    roster = dossier["interview_review_packet"]
    if roster is not None:
        roster["budget_minutes"] = remaining if remaining else None
        for candidate in roster["candidates"]:
            candidate["previous_round_outcome"] = next((row["status"] for row in outcomes
                                                        if row["candidate_id"] == candidate["candidate_id"]), None)
    require(study_fingerprint(previous_root) == left["study_fingerprint"]
            and study_fingerprint(current_root) == right["study_fingerprint"],
            "Study changed during reconciliation")
    return {"authority": "RECOMMENDATION_ONLY", "study": study, "previous_revision": old, "new_revision": new,
            "portfolio_digest": packet["portfolio_digest"], "review_digest": canonical_digest(packet),
            "actual_minutes": total, "previous_round_budget_minutes": old_plan["budget_minutes"],
            "remaining_round_budget_minutes": remaining, "over_budget_minutes": max(0, total-old_plan["budget_minutes"]),
            "outcomes": outcomes, "distinct_new_observation_records": len(used),
            "next_step": "REVIEW_NEW_DOSSIER" if remaining else "STOP_OR_APPROVE_NEW_BUDGET",
            "successor_dossier": dossier,
            "limit": "Reviewed interview judgments are not independent corroboration, evidence promotion or canonical question closure. Budget is the prior portfolio's remaining round allowance only, not a cumulative program budget. Candidate IDs may not identify the same person across revisions; recheck identity, consent, role, cost and priorities before planning. No outreach authorized."}


def synthesis(program):
    """Review-oriented program graphics, not pooled evidence strength."""
    studies, hypotheses = [], []
    for sid, study in sorted(program["studies"].items()):
        order = study["sequence"]
        current = study["revisions"][study["current"]]
        if current["scope"] != "LIVE_STUDY":
            continue
        transitions = []
        for older, newer in zip(order, order[1:]):
            if not all("observations" in study["revisions"][rev] for rev in (older, newer)):
                transitions.append({"older": older, "newer": newer, "status": "UNAVAILABLE", "counts": {}})
                continue
            counts = {}
            for row in changes(program, sid, older, newer)["observations"]:
                status = row["status"]
                # A subsequent withdrawal also invalidates earlier plotted
                # record IDs/dependencies; never imply current availability.
                latest = {"study": sid, "revision": study["current"], "record": row["record"]}
                if row["record"] in current["records"] and revision_status(program, latest) == "INVALIDATED":
                    status = "INVALIDATED"
                counts[status] = counts.get(status, 0) + 1
            transitions.append({"older": older, "newer": newer, "status": "AVAILABLE", "counts": counts})
        studies.append({"study": sid, "current": study["current"], "evidence_gate": current.get("evidence_gate", "LEGACY"),
                        "transitions": transitions})
    superseded = {entry["data"]["supersedes"] for entry in program["entries"].values()
                  if entry["kind"] == "HYPOTHESIS" and entry["data"].get("supersedes")}
    for identifier, entry in sorted(program["entries"].items()):
        if entry["kind"] != "HYPOTHESIS" or identifier in superseded:
            continue
        data = entry["data"]
        if data.get("fixture_scope") != "LIVE_STUDY":
            continue
        status = entry_status(program, entry)
        rows = {}
        if status == "CURRENT":
            for obs in data["observations"]:
                ref = obs["ref"]
                group = rows.setdefault(ref["study"], {"SUPPORTS": [], "CONTRADICTS": [], "CONTEXT": []})
                group[obs["stance"]].append(ref)
        atoms = [obs["ref"] for obs in data["observations"]] if status == "CURRENT" else []
        origins = origin_groups(program, [(ref, resolve(program, ref)) for ref in atoms]) if atoms else []
        hypotheses.append({"id": identifier, "status": status,
                           "assessment": data["assessment"] if status == "CURRENT" else "REVIEW_REQUIRED",
                           "opposition_assessment": data["opposition_assessment"] if status == "CURRENT" else "UNKNOWN",
                           "claim": data["claim"] if status == "CURRENT" else None,
                           "studies": rows, "origin_components": len(origins),
                           "possible_shared_components": sum(group["dependence"] == "SHARED_OR_POSSIBLY_DERIVATIVE"
                                                            for group in origins)})
    return {"studies": studies, "hypotheses": hypotheses,
            "limit": "Recorded observation changes and reviewed stance assignments only. Reobservations are not new observations. Neither counts nor origin components establish independent people, confidence, effect size, prevalence or validation. Different study populations are not pooled. Stale or invalidated judgments are not current support."}


def render_synthesis(data, anchor, record_anchor):
    if not data["studies"] and not data["hypotheses"]:
        return ""
    e = lambda value: escape(str(value), quote=True)
    out = ['<section class="decision-visuals" aria-label="Cumulative research synthesis"><h2>How has the research changed?</h2>']
    for study in data["studies"]:
        out.append('<figure class="decision-chart"><h3>' + e(study["study"]) + '</h3><p>Current evidence gate: ' +
                   e(study["evidence_gate"]) + '</p>')
        if not study["transitions"]:
            out.append("<p>No successor revision imported; change is unknown.</p>")
        scale = max([1, *(count for transition in study["transitions"] for count in transition["counts"].values())])
        for transition in study["transitions"]:
            newer = transition["newer"]
            out.append('<h4><a href="#' + e(anchor(study["study"], newer)) + '">' +
                       e(transition["older"][7:19] + " → " + newer[7:19]) + '</a></h4>')
            if transition["status"] != "AVAILABLE":
                out.append("<p>Unavailable: legacy snapshot.</p>")
                continue
            counts = transition["counts"]
            for status, count in sorted(counts.items()):
                out.append('<div class="decision-chart-series"><span>' + e(status.replace("_", " ")) +
                           '</span><strong>' + str(count) + '</strong></div><div class="decision-chart-track" aria-hidden="true">'
                           '<div class="decision-chart-bar" style="width:' + str(round(100*count/scale, 3)) + '%"></div></div>')
            if not counts:
                out.append("<p>No recorded observations in this transition.</p>")
        out.append("<figcaption>Revision-level record changes. Inspect newly added, changed or invalidated records before relying on prior conclusions.</figcaption></figure>")
    out.append("<h2>Which cross-study hypotheses have been challenged?</h2>")
    for h in data["hypotheses"]:
        heading = h["claim"] or "Hypothesis " + h["id"][7:19]
        out.append('<figure class="decision-chart"><h3><a href="#' + e(anchor(h["id"])) + '">' + e(heading) +
                   '</a></h3><p>' + e(h["status"] + " · " + h["assessment"]) + '</p>')
        if h["status"] != "CURRENT":
            out.append("<p>Revisit before relying on this assessment; previous evidence is not shown as current support.</p></figure>")
            continue
        scale = max([1, *(len(refs) for group in h["studies"].values() for refs in group.values())])
        for sid, group in sorted(h["studies"].items()):
            out.append("<h4>" + e(sid) + "</h4>")
            for i, (stance, refs) in enumerate(group.items()):
                out.append('<div class="decision-chart-series"><span>' + e(stance) + '</span><strong>' + str(len(refs)) +
                           '</strong></div><div class="decision-chart-track" aria-hidden="true"><div class="decision-chart-bar bar-' +
                           str(i) + '" style="width:' + str(round(100*len(refs)/scale, 3)) + '%"></div></div>')
                if refs:
                    out.append('<p class="where">' + ', '.join('<a href="#' + e(record_anchor(ref)) + '">' +
                               e(ref["record"]) + '</a>' for ref in refs) + '</p>')
        out.append("<p>Origin components: " + str(h["origin_components"]) + "; possibly shared: " +
                   str(h["possible_shared_components"]) + ". Singleton independence remains unresolved.</p>")
        out.append("<figcaption>Review the opposition and transfer boundaries before deciding whether to continue, redirect or revisit.</figcaption></figure>")
    out.append("<p>" + e(data["limit"]) + "</p></section>")
    return "".join(out)
