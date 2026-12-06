#!/usr/bin/env python3
"""Recommend the next valid Lead User research move from persisted study state."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from evidence_followup import followup_actions
from transfer_propagation import FILE as TRANSFER_FILE, inspect as inspect_transfer
from study_fingerprint import study_fingerprint
from transfer_followup import route_actions
from need_solution import validate_need_solution
from research_method import select_method
from interview_portfolio import preparation_available
from research_intelligence import advisory as research_intelligence_advisory


from research_refinements import pivotal_claim_blockers

PHASE_COMMANDS = {
    "A": "/lead-user-frame",
    "B": "/lead-user-discover",
    "C": "/lead-user-evidence",
    "D": "/lead-user-freeze",
    "E": "/lead-user-interpret",
    "F": "/lead-user-shape",
    "G": "/lead-user-decide",
    "H": "/lead-user-deliver",
}

DISCOVERY_DIMENSIONS = {"trend_support", "pyramid_coverage"}


def load_json(root: Path, name: str, default: Any) -> Any:
    path = root / name
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read {name}: {exc}") from exc


def nonempty_list(value: Any) -> bool:
    return isinstance(value, list) and bool(value)


def result(
    *,
    current_phase: str,
    state: str,
    next_phase: str | None,
    reason: str,
    blockers: list[str] | None = None,
    human_gate: str = "None",
    conditional_next_skill: str | None = None,
    conditional_next_planning_skill: str | None = None,
) -> dict[str, Any]:
    return {
        "state": state,
        "current_phase": current_phase,
        "next_phase": next_phase,
        "next_skill": "lead-user-research" if next_phase else None,
        "recommended_command": PHASE_COMMANDS.get(next_phase),
        "reason": reason,
        "blockers": blockers or [],
        "human_gate": human_gate,
        # v1.x compatibility: some consumers expect this field and assume framing-doc.
        # New planning integrations should read conditional_next_planning_skill.
        "conditional_next_skill": conditional_next_skill,
        "conditional_next_planning_skill": conditional_next_planning_skill,
    }


def recommend(root: Path) -> dict[str, Any]:
    revision = study_fingerprint(root) if (root / TRANSFER_FILE).exists() else None
    gate = recommend_phase(root)
    gate["research_method"] = None
    gate["evidence_followups"] = followup_actions(
        load_json(root, "observability.json", []),
        load_json(root, "evidence.json", []),
        load_json(root, "sources.json", []),
    )
    if preparation_available(load_json(root, "manifest.json", {}),
                             load_json(root, "observability.json", []), load_json(root, "candidates.json", [])):
        gate["interview_portfolio"] = {"status": "PREPARE_REVIEW", "authority": "RECOMMENDATION_ONLY",
                                       "action": "Prepare a private candidate-question roster, inspect originals and review contrast slots, costs, access and probes before selection."}
    if gate["next_phase"] in ("B", "C", "E", "G", "H") or gate["state"] == "COMPLETE":
        proposal = research_intelligence_advisory(root)
        if proposal is not None:
            gate["research_intelligence"] = {**proposal, "semantic_review": "Prepare and compile decision_review.py with inspected original-span judgments; review resulting draft packets before use."}
    if gate["state"] == "READY":
        try:
            gate["research_method"] = select_method(
                gate, load_json(root, "research_focus.json", None), load_json(root, "trends.json", []),
            )
        except ValueError as exc:
            gate["research_method"] = {
                "status": "INVALID_FOCUS", "method": None,
                "reason": str(exc), "action": "Repair or remove the optional research focus before using it.",
            }
    transfer, transfer_errors = inspect_transfer(root)
    if transfer is not None:
        gate["transfer_followups"] = transfer["next_moves"]
        freeze = load_json(root, "freeze.json", {})
        if revision is None or study_fingerprint(root) != revision:
            raise ValueError("study changed while deriving transfer actions; refresh status")
        gate["transfer_actions"] = route_actions(
            transfer["actions"], gate, isinstance(freeze, dict) and freeze.get("status") == "FROZEN",
            revision=revision)
    elif transfer_errors:
        gate["transfer_followups"] = ["Repair or archive invalid or stale transfer diagnostic before use."]
        gate["transfer_actions"] = []
    return gate


def recommend_phase(root: Path) -> dict[str, Any]:
    manifest = load_json(root, "manifest.json", {})
    if not isinstance(manifest, dict):
        raise ValueError("manifest.json must contain an object")
    current_phase = manifest.get("phase", "A")
    if current_phase not in PHASE_COMMANDS:
        raise ValueError(f"manifest.json has invalid phase {current_phase!r}")

    decision = load_json(root, "decision.json", {})
    required_brief = [
        "domain",
        "target_market",
        "what_to_understand",
        "decision",
        "innovation_altitude",
    ]
    brief_status = decision.get("brief_field_status", {}) if isinstance(decision, dict) else {}
    missing_brief = [
        field
        for field in required_brief
        if (
            not isinstance(decision, dict)
            or not decision.get(field)
            or not isinstance(brief_status, dict)
            or brief_status.get(field) not in ("USER_SUPPLIED", "PROVISIONAL")
        )
    ]
    if missing_brief:
        return result(
            current_phase=current_phase,
            state="BLOCKED",
            next_phase="A",
            reason="The reusable research brief is incomplete.",
            blockers=[f"decision.json requires {field}" for field in missing_brief],
            human_gate="Confirm supplied or explicitly provisional research-brief fields before discovery.",
        )

    hypotheses = load_json(root, "hypotheses.json", [])
    incomplete_hypotheses = [
        row.get("hypothesis_id", "<unknown>")
        for row in hypotheses
        if isinstance(row, dict)
        and (
            not nonempty_list(row.get("observable_predictions"))
            or not isinstance(row.get("strongest_plausible_refuter"), str)
            or not row.get("strongest_plausible_refuter").strip()
        )
    ]
    if incomplete_hypotheses:
        return result(
            current_phase=current_phase,
            state="BLOCKED",
            next_phase="A",
            reason="Starting hypotheses must be made falsifiable before discovery begins.",
            blockers=[
                f"Define observable predictions and the strongest plausible refuter for {hypothesis_id}"
                for hypothesis_id in incomplete_hypotheses
            ],
            human_gate="Treat hypotheses as claims to challenge, never as assumptions to prove.",
        )

    trends = load_json(root, "trends.json", [])
    candidates = load_json(root, "candidates.json", [])
    search_log = load_json(root, "search_log.json", [])
    missing_discovery = [
        label
        for label, value in [
            ("a trend map", trends),
            ("candidate or referral paths", candidates),
            ("a search log", search_log),
        ]
        if not nonempty_list(value)
    ]
    if missing_discovery:
        return result(
            current_phase=current_phase,
            state="READY",
            next_phase="B",
            reason="Trend-first discovery is the smallest next move.",
            blockers=[f"Phase B has not yet recorded {item}" for item in missing_discovery],
        )

    sources = load_json(root, "sources.json", [])
    evidence = load_json(root, "evidence.json", [])
    episodes = load_json(root, "lu_episodes.json", [])
    missing_evidence = [
        label
        for label, value in [
            ("source records", sources),
            ("atomic evidence", evidence),
            ("Lead User Need Episodes", episodes),
        ]
        if not nonempty_list(value)
    ]
    if manifest.get("evidence_completion") != "COMPLETED":
        return result(
            current_phase=current_phase,
            state="READY",
            next_phase="C",
            reason="Inspect the next bounded evidence batch before judging sufficiency.",
            blockers=["Phase C has not been marked COMPLETED"]
            + [f"Phase C has not yet recorded {item}" for item in missing_evidence],
        )

    if decision.get("need_solution_mode") == "OPEN":
        pair_errors = validate_need_solution(
            decision, load_json(root, "coverage.json", {}), search_log, evidence,
            require_coverage=True,
        )
        if pair_errors:
            return result(current_phase=current_phase, state="READY", next_phase="B",
                          reason="Repair open need–solution discovery coverage or provenance.",
                          blockers=pair_errors)

    if manifest.get("mode") == "SCOUT":
        outcome = load_json(root, "decision_outcome.json", {})
        if not isinstance(outcome, dict) or not outcome.get("status"):
            return result(
                current_phase=current_phase,
                state="READY",
                next_phase="G",
                reason="The bounded SCOUT evidence pass is ready to answer whether further investigation is warranted.",
                blockers=[],
                human_gate="The agent prepares STOP, INVESTIGATE, or ESCALATE evidence; the human authorizes consequential follow-through.",
            )
        if manifest.get("study_status") != "COMPLETE":
            return result(
                current_phase=current_phase,
                state="READY",
                next_phase="H",
                reason="The SCOUT decision is recorded; validate and render the compact supported deliverable.",
                blockers=[],
                human_gate="Choose whether a proposed research-to-planning handoff is useful.",
            )
        return result(
            current_phase=current_phase,
            state="COMPLETE",
            next_phase=None,
            reason="The SCOUT study is complete. Its implications do not become accepted planning truth automatically.",
            blockers=[],
            human_gate="Accept, reject, or revise the proposed research-to-planning implications before downstream planning.",
            conditional_next_skill="framing-doc",
            conditional_next_planning_skill="framing-doc",
        )

    sufficiency = load_json(root, "sufficiency.json", {})
    freeze = load_json(root, "freeze.json", {})
    sufficiency_status = sufficiency.get("status") if isinstance(sufficiency, dict) else None
    dimensions = sufficiency.get("dimensions", {}) if isinstance(sufficiency, dict) else {}
    if sufficiency_status == "INSUFFICIENT":
        if sufficiency.get("repair_status") == "COMPLETED":
            return result(
                current_phase=current_phase,
                state="READY",
                next_phase="D",
                reason="The requested discovery or evidence repair is complete; reassess every sufficiency dimension before freezing or choosing another bounded repair.",
                blockers=[],
            )
        insufficient = {
            name
            for name, value in dimensions.items()
            if isinstance(value, dict) and value.get("status") == "INSUFFICIENT"
        }
        next_phase = "B" if insufficient.intersection(DISCOVERY_DIMENSIONS) else "C"
        return result(
            current_phase=current_phase,
            state="READY",
            next_phase=next_phase,
            reason=(
                "Research sufficiency requires another discovery branch."
                if next_phase == "B"
                else "Research sufficiency requires another bounded evidence batch."
            ),
            blockers=[f"Insufficient dimension: {name}" for name in sorted(insufficient)],
        )
    audit_blockers = pivotal_claim_blockers(evidence if isinstance(evidence, list) else [])
    if audit_blockers:
        return result(
            current_phase=current_phase, state="READY", next_phase="C",
            reason="Repair the pivotal source claims before assessing sufficiency or relying on the freeze.",
            blockers=[f"Unresolved pivotal claim: {ref}" for ref in audit_blockers],
        )

    if sufficiency_status != "SUFFICIENT" or not isinstance(freeze, dict) or freeze.get("status") != "FROZEN":
        return result(
            current_phase=current_phase,
            state="READY",
            next_phase="D",
            reason="Assess decision-relative sufficiency and freeze only if every dimension is sufficient.",
            blockers=[] if sufficiency_status == "NOT_ASSESSED" else ["Evidence Freeze is not complete"],
            human_gate="Do not freeze evidence merely because a source or user quota has been reached.",
        )

    findings = load_json(root, "findings.json", [])
    needs = load_json(root, "needs.json", [])
    principles = load_json(root, "principles.json", [])
    if manifest.get("interpretation_completion") != "COMPLETED":
        return result(
            current_phase=current_phase,
            state="READY",
            next_phase="E",
            reason="Frozen evidence is ready for interpretation. Record explicit completion even when the supported result contains no findings, needs, or principles.",
            blockers=[],
        )

    unassessed_needs = [
        row.get("need_id", "<unknown>")
        for row in needs
        if isinstance(row, dict) and row.get("concept_gate_status", "NOT_ASSESSED") == "NOT_ASSESSED"
    ]
    if unassessed_needs:
        return result(
            current_phase=current_phase,
            state="READY",
            next_phase="E",
            reason="Interpretation is incomplete until each need has an explicit Concept Generation Gate result.",
            blockers=[f"Concept Generation Gate not assessed: {need_id}" for need_id in unassessed_needs],
        )

    passing_need_ids = {
        row.get("need_id")
        for row in needs
        if isinstance(row, dict) and row.get("concept_gate_status") == "PASS"
    }
    shaping_frames = load_json(root, "shaping_frame.json", [])
    accepted_frame_need_ids = {
        row.get("need_id")
        for row in shaping_frames
        if isinstance(row, dict)
        and row.get("status") == "ACCEPTED"
        and row.get("accepted_by_human") is True
    }
    provisional_frame_need_ids = {
        row.get("need_id")
        for row in shaping_frames
        if isinstance(row, dict) and row.get("status") == "PROVISIONAL"
    }
    missing_frame = sorted(passing_need_ids - accepted_frame_need_ids - provisional_frame_need_ids)
    if missing_frame:
        return result(
            current_phase=current_phase,
            state="READY",
            next_phase="F",
            reason="At least one supported need passed the Concept Generation Gate and requires an evidence-backed x → f() → y research shaping frame for concept evaluation.",
            blockers=[f"Passing need lacks a research concept-evaluation frame: {need_id}" for need_id in missing_frame],
        )

    awaiting_frame_review = sorted(passing_need_ids & provisional_frame_need_ids)
    if awaiting_frame_review:
        return result(
            current_phase=current_phase,
            state="HUMAN_REVIEW",
            next_phase="F",
            reason="Phase F constructed a provisional research concept-evaluation frame; research-local fit criteria cannot be frozen until a human accepts or revises x, y, the gap, and boundaries.",
            blockers=[f"Human review required for provisional research concept-evaluation frame: {need_id}" for need_id in awaiting_frame_review],
            human_gate="Accept or revise the proposed x → f() → y research frame. The model must not self-accept it.",
        )

    criteria = load_json(root, "fit_criteria.json", [])
    concepts = load_json(root, "concepts.json", [])
    criteria_need_ids = {row.get("need_id") for row in criteria if isinstance(row, dict)}
    concept_need_ids = {row.get("need_id") for row in concepts if isinstance(row, dict)}
    incomplete_shape = sorted(
        need_id
        for need_id in passing_need_ids
        if need_id not in criteria_need_ids or need_id not in concept_need_ids
    )
    if incomplete_shape:
        return result(
            current_phase=current_phase,
            state="READY",
            next_phase="F",
            reason="At least one accepted research concept-evaluation frame still requires frozen research-local fit criteria and candidate-mechanism Fit Check work.",
            blockers=[f"Passing need lacks research-local criteria or materially distinct mechanisms: {need_id}" for need_id in incomplete_shape],
        )

    outcome = load_json(root, "decision_outcome.json", {})
    if not isinstance(outcome, dict) or not outcome.get("status"):
        return result(
            current_phase=current_phase,
            state="READY",
            next_phase="G",
            reason=(
                "No need passed the Concept Generation Gate; return to the original decision without inventing concepts."
                if not passing_need_ids
                else "The evidence and any justified research-local concept work are ready for a decision outcome."
            ),
            blockers=[],
            human_gate="The agent prepares decision-ready evidence; the human makes or authorizes the product decision.",
        )

    if manifest.get("study_status") != "COMPLETE":
        return result(
            current_phase=current_phase,
            state="READY",
            next_phase="H",
            reason="The decision is recorded; render and verify only the proportionate supported deliverables.",
            blockers=[],
            human_gate="Choose whether additional derived formats or a research-to-planning handoff are useful.",
        )

    has_phase_f_material = bool(shaping_frames or criteria or concepts)
    next_planning_skill = "shaping" if has_phase_f_material else "framing-doc"
    return result(
        current_phase=current_phase,
        state="COMPLETE",
        next_phase=None,
        reason="The research study is complete. Its research shaping frame and implications do not become accepted planning truth automatically.",
        blockers=[],
        human_gate="Accept, reject, or revise the proposed research-to-planning implications before downstream planning.",
        # Keep the v1.x field stable for existing consumers; the new field is authoritative.
        conditional_next_skill="framing-doc",
        conditional_next_planning_skill=next_planning_skill,
    )


def render_text(value: dict[str, Any]) -> str:
    blockers = value["blockers"] or ["None"]
    next_move = value["recommended_command"] or "None"
    conditional = value.get("conditional_next_planning_skill") or value.get("conditional_next_skill")
    if conditional:
        next_move = f"{next_move}; after explicit acceptance, {conditional}"
    lines = [
        f"Research status: {value['state']}",
        f"Current phase: {value['current_phase']}",
        f"Next recommended move: {next_move}",
        f"Why: {value['reason']}",
        "Required inputs or unresolved blockers:",
        *[f"- {item}" for item in blockers],
        f"Human gate: {value['human_gate']}",
    ]
    if method := value["research_method"]:
        lines.extend((f"Research method: {method['method'] or 'None'} ({method['status']})", method["action"], method["reason"]))
        lines.extend(f"- {name}: {reason}" for name, reason in method.get("deferred", {}).items())
    lines.extend(f"- Transfer diagnostic: {item}" for item in value.get("transfer_followups", []))
    for action in value.get("transfer_actions", []):
        lines.append(f"- Transfer action: {action['kind']} ({action['disposition']}) {action['action_id']}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace", help="Path to the Lead User study workspace")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    args = parser.parse_args()
    try:
        value = recommend(Path(args.workspace))
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(value, indent=2) if args.json else render_text(value))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
