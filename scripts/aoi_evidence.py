"""Read advisory outputs through their owning, local research interfaces."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys

from aoi_model import mapping, read_fixture, text


LUR_INSPECTOR = Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts" / "companion_methods.py"
UNDERWRITING_REVISION = "945dbadd3f531f36d3981d1e34ae2259ec08564a"
UNDERWRITING_FILES = (
    "input.json", "research-state.json", "evidence-ledger.json",
    "search-plan.json", "search-log.json", "calculations.json",
)


def run_read_only(arguments, label):
    try:
        result = subprocess.run(arguments, text=True, capture_output=True, timeout=30)
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"{label} timed out") from error
    if result.returncode:
        raise ValueError(f"{label} failed (exit {result.returncode})")
    return result.stdout


def producer_digest(value):
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def inspect_companions(workspace):
    inspected = json.loads(run_read_only(
        [sys.executable, "-B", str(LUR_INSPECTOR), str(workspace), "inspect"], "companion inspection",
    ))
    results = []
    for row in inspected:
        projected = {**row, "permission": "ADVISORY_ONLY"}
        if row["status"] == "CURRENT":
            directory = workspace / "companion-runs" / row["run_id"]
            receipt = read_fixture(directory / "receipt.json")
            packet = receipt["packet"]
            output = read_fixture(directory / "result.json")
            if (
                any(packet[field] != row[field] for field in ("run_id", "owner", "commit", "operation"))
                or packet["source_refs"] != row["source_refs"]
                or receipt["packet_digest"] != producer_digest(packet)
                or receipt["output_digest"] != producer_digest(output)
                or output["operation"] != row["operation"]
                or output.get("grade_promotion") is not False
            ):
                raise ValueError("companion records changed during inspection")
            raw = mapping(output["result"], "companion output")
            routes = raw.get("routes", []) if row["operation"] == "interview_route" else []
            projected.update(
                advisory_disposition="INVESTIGATE",
                input_basis=packet["basis"],
                evidence_fingerprint=packet["evidence_fingerprint"],
                output_digest=receipt["output_digest"],
                study_ref=packet["study_ref"],
                reported_evidence_type=raw.get("evidence_type"),
                reported_validation=output.get("validation_status"),
                route_readiness=[route["readiness"] for route in routes],
            )
        results.append(projected)
    return results


def underwriting_snapshot(workspace):
    return {name: read_fixture(workspace / name) for name in UNDERWRITING_FILES}


def inspect_underwriting(workspace, checkout):
    command = ["git", "--no-optional-locks", "-C", str(checkout)]
    revision = run_read_only([*command, "rev-parse", "HEAD"], "underwriting revision").strip()
    if revision != UNDERWRITING_REVISION:
        raise ValueError("underwriting checkout must match the pinned revision")
    status = run_read_only([*command, "status", "--porcelain", "--untracked-files=all", "--ignored"],
                           "underwriting checkout status")
    if status.strip():
        raise ValueError("underwriting checkout must be clean")
    scripts = checkout / "market-opportunity-underwriting" / "scripts"
    snapshot = underwriting_snapshot(workspace)
    run_read_only([sys.executable, "-B", str(scripts / "validate_study.py"), str(workspace)],
                  "underwriting validation")
    move = json.loads(run_read_only(
        [sys.executable, "-B", str(scripts / "next_research_move.py"), str(workspace)], "underwriting routing",
    ))
    digest = producer_digest(snapshot)
    if digest != producer_digest(underwriting_snapshot(workspace)):
        raise ValueError("underwriting inputs changed during inspection")
    if revision != run_read_only([*command, "rev-parse", "HEAD"], "underwriting revision").strip() or run_read_only(
        [*command, "status", "--porcelain", "--untracked-files=all", "--ignored"], "underwriting checkout status",
    ).strip():
        raise ValueError("underwriting checkout changed during inspection")
    state = snapshot["research-state.json"]
    verdict = state["verdict"]
    issued = verdict["status"] == "FINAL" and move["state"] == "COMPLETE"
    recommendation = ({"PURSUE": "PURSUE", "TEST": "INVESTIGATE", "HOLD": "DEFER", "REJECT": "REJECT"}
                      .get(verdict["recommendation"]) if issued else None)
    if recommendation is None:
        recommendation = "DEFER" if move["state"] == "BLOCKED" else "INVESTIGATE"
    return {
        "source_revision": revision,
        "state_digest": digest,
        "decision": text(snapshot["input.json"]["decision"], "underwriting decision"),
        "workflow_state": move["state"],
        "next_phase": move["next_phase"],
        "reason": move["reason"],
        "blockers": move["blockers"],
        "underwriting_recommendation": verdict["recommendation"] if issued else None,
        "confidence": verdict["confidence"] if issued else None,
        "advisory_disposition": recommendation,
        "cruxes": [
            {key: item[key] for key in ("id", "importance", "support_status", "evidence_ids")}
            for item in state["cruxes"]
        ],
        "contradictions": state["falsification"]["contradictions"],
        "evidence_refs": [
            {key: item.get(key) for key in ("id", "epistemic_state", "lineage_id", "contradiction_evidence_ids")}
            for item in snapshot["evidence-ledger.json"]["entries"]
        ],
        "permission": "ADVISORY_ONLY",
    }


def strategic_inputs(companion_workspace, underwriting_workspace, underwriting_checkout):
    if (underwriting_workspace is None) != (underwriting_checkout is None):
        raise ValueError("provide both an underwriting workspace and its pinned checkout")
    result = {}
    if companion_workspace is not None:
        result["companion_runs"] = inspect_companions(companion_workspace.resolve())
    if underwriting_workspace is not None:
        result["underwriting"] = inspect_underwriting(underwriting_workspace.resolve(), underwriting_checkout.resolve())
    return result
