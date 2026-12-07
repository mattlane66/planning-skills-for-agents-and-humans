"""Private source-linked preparation of decision measurements and interview probes.

Deterministic retrieval proposes material to inspect; it is not semantic adjudication.
No provider calls, numerical ratings, evidence changes, or permission grants.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from decision_measurements import inspect as inspect_measurements, approved
from interview_portfolio import fieldwork_eligible, prepare as prepare_portfolio, usable_evidence
from study_fingerprint import study_fingerprint, decision_measurement_basis

STOP = frozenset("a an the of and or to in on for from with without by as is are was were be been "
                 "do does did how what which when where who why whether can could should would will "
                 "this that these those it its they their them user users people person need needs "
                 "case cases question questions outcome outcomes evidence observed observation "
                 "research study decision unknown existing actual current real reported".split())


def load(root, name, default):
    path = root / name
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def terms(value):
    if not isinstance(value, str):
        return set()
    return {token for token in re.findall(r"[^\W\d_][^\W_]*", value.casefold())
            if len(token) >= 3 and token not in STOP}


def joined_terms(row, fields):
    result = set()
    for field in fields:
        value = row.get(field, "")
        for item in value if isinstance(value, list) else [value]:
            result.update(terms(item))
    return result


def evidence_terms(row):
    return joined_terms(row, ("bounded_observation", "public_summary", "verbatim_excerpt"))


def source_pointer(e, sources):
    s = sources[e["source_id"]]
    return {"evidence_ref": e["evidence_id"], "source_ref": e["source_id"],
            "location": e.get("exact_location", "UNKNOWN"), "basis": e["evidence_basis"],
            "coverage": s.get("coverage", "UNKNOWN")}


# These are retrieval cues, not classification of a need or a score of importance.
CUES = {
    "BURDEN": frozenset("cost costs time minutes hours effort losses loss delay delays expense expenses frequency burden severity errors failures".split()),
    "PAIRED_OUTCOME": frozenset("baseline before after improvement benefit reduction reduced compare comparison effectiveness performance adequacy savings change".split()),
    "WORKAROUND": frozenset("workaround workarounds workaround-built built building manual abandoned abandonment alternatives alternative improvised combined adapted tried".split()),
    "COHORT_CONTRAST": frozenset("transfer transferability mainstream generalize generalization cohort cohorts analogous comparison target differences".split()),
    "PROPAGATION": frozenset("trend trends adoption diffusion spread propagation forecast future longitudinal time-series leading indicator".split()),
}
METHOD = {
    "BURDEN": "Find measured or reported burden using a common unit and exposure denominator; keep zero and missing distinct.",
    "PAIRED_OUTCOME": "Find matched within-case baseline and subsequent outcome under comparable conditions; preserve confounders and incomplete pairs.",
    "WORKAROUND": "Inspect actual behavior and code a declared roster under a common mutually exclusive rule; retain UNKNOWN and abandonment.",
    "COHORT_CONTRAST": "Recruit or inspect separate comparable lead, current-need and contrasting cases; register common codes, stratum and sampling frame.",
    "PROPAGATION": "Register an observable series with stable channel, eligible denominator, period and availability; distinguish measured observations from forecasts.",
}


def review_dossier(root, per_question=12):
    if type(per_question) is not int or not 1 <= per_question <= 40:
        raise ValueError("per_question must be 1–40")
    revision = study_fingerprint(root)
    if load(root, "manifest.json", {}).get("fixture_type") != "NONE":
        raise ValueError("Live study required")
    decision = load(root, "decision.json", {})
    outcome = load(root, "decision_outcome.json", {})
    questions = load(root, "observability.json", [])
    hypotheses = {h["hypothesis_id"]: h for h in load(root, "hypotheses.json", [])}
    sources = {s["source_id"]: s for s in load(root, "sources.json", [])}
    evidence = {e["evidence_id"]: e for e in load(root, "evidence.json", []) if usable_evidence(e, sources)}
    token_index = {ref: evidence_terms(e) for ref, e in evidence.items()}
    action_map = {}
    for action in outcome.get("action_now", []):
        design = action.get("test_design")
        if not isinstance(design, dict):
            continue
        for ref in design.get("observability_refs", []):
            action_map.setdefault(ref, []).append(action)
    measurements, errors = inspect_measurements(root)
    existing = {}
    if measurements is not None:
        packet, charts = measurements
        for chart in charts:
            for row in chart["observations"]:
                # A present packet is not proof that the question was answered.
                existing.setdefault((row["target_ref"], chart["family"]), set()).add(chart["comparison_id"])
        measurement_status = "REVIEWED" if approved(packet) else "REVIEW_REQUIRED"
    else:
        measurement_status = "INVALID_OR_STALE" if errors else "ABSENT"
    entries = []
    for q in questions:
        if q.get("decision_critical") is not True or q.get("resolution") not in {"OPEN", "FIELDWORK_REFERRAL"}:
            continue
        qid = q["observability_id"]
        actions = action_map.get(qid, [])
        obs = q.get("next_observation") or {}
        hids = set(obs.get("hypothesis_refs", []))
        for a in actions:
            hids.update(a["test_design"].get("hypothesis_refs", []))
        hrows = [hypotheses[h] for h in sorted(hids) if h in hypotheses]
        qterms = joined_terms(q, ("question",))
        qterms.update(joined_terms(obs, ("observation",)))
        for a in actions:
            qterms.update(joined_terms(a["test_design"], ("crux", "observation", "refuter")))
        # Rank original record pointers, keeping explicit links ahead of lexical leads.
        explicit = set(q.get("evidence_refs", []))
        for h in hrows:
            explicit.update(h.get("evidence_for", []))
            explicit.update(h.get("evidence_against", []))
        hits = []
        for ref in evidence:
            overlap = sorted(qterms & token_index[ref])
            if ref in explicit or overlap:
                hits.append((ref, ref in explicit, overlap))
        hits.sort(key=lambda hit: (not hit[1], -len(hit[2]), hit[0]))
        review_refs = [{**source_pointer(evidence[ref], sources),
                        "route": "RECORDED_LINK" if linked else "LEXICAL_LEAD",
                        "shared_terms": overlap} for ref, linked, overlap in hits[:per_question]]
        # A family is proposed only from a decision-critical question or explicit test crux;
        # no global keyword scan of the study or numerical extraction.
        chart_proposals = []
        for family, cues in CUES.items():
            matched = sorted(qterms & cues)
            if not matched:
                continue
            covered = sorted(existing.get((qid, family), set()))
            chart_proposals.append({"family": family, "matched_cues": matched,
                                    "status": "CHECK_EXISTING_COMPARISON" if covered else "MEASUREMENT_NOT_ESTABLISHED",
                                    "existing_comparison_ids": covered, "requirements": METHOD[family],
                                    "draft": {"target_ref": qid, "action_refs": [a["action_id"] for a in actions],
                                              "measure": None, "unit": None, "denominator": None,
                                              "sampling_frame": None, "method": None, "observations": []}})
        entries.append({"question_ref": qid, "question": q.get("question", "UNKNOWN"),
                        "observability": q.get("status", "UNKNOWN"), "resolution": q.get("resolution"),
                        "observation_route": obs.get("route", "UNKNOWN"),
                        "decision_action_refs": [a["action_id"] for a in actions],
                        "hypothesis_refs": [h["hypothesis_id"] for h in hrows],
                        "review_originals": review_refs, "additional_retrieval_hits": max(0, len(hits)-per_question),
                        "chart_proposals": chart_proposals,
                        "disposition": "REVIEW_MEASUREMENT" if chart_proposals else "REVIEW_NO_AUTOMATIC_CHART",
                        "review_instructions": "Inspect the originals and determine what observation could change the decision. Confirm or reject each cue-based proposal; use no quantitative chart when measurement is unsuitable."})
    roster = prepare_portfolio(root) if load(root, "candidates.json", []) and any(fieldwork_eligible(q) for q in questions) else None
    if roster:
        by_question = {entry["question_ref"]: entry for entry in entries}
        for candidate in roster["candidates"]:
            candidate_refs = set(candidate["candidate_evidence_refs"])
            proposals = []
            for q in roster["questions"]:
                entry = by_question[q["question_ref"]]
                # Use only candidate-linked records. Even an exact pointer can refer to
                # an institution or group; the actual interviewee still needs review.
                refs = [row for row in entry["review_originals"] if row["evidence_ref"] in candidate_refs]
                # A bounded retrieval list must not silently hide exact shared links.
                for seed in candidate["question_seeds"]:
                    if seed["question_ref"] != q["question_ref"]:
                        continue
                    have = {r["evidence_ref"] for r in refs}
                    refs.extend({**source_pointer(evidence[e], sources), "route": "RECORDED_LINK",
                                 "shared_terms": []} for e in seed["evidence_refs"] if e in evidence and e not in have)
                if not refs:
                    continue
                proposals.append({"question_ref": q["question_ref"], "evidence_refs": [r["evidence_ref"] for r in refs],
                                  "source_pointers": refs, "status": "PROVISIONAL_REVIEW_REQUIRED",
                                  "rationale": "Candidate-linked evidence intersects recorded question support or retrieval cues; verify relevance, role, attribution and what this person could actually observe.",
                                  "interviewer_context": {"research_question": q["question"],
                                                          "hypothesis_refs": entry["hypothesis_refs"],
                                                          "action_refs": entry["decision_action_refs"]},
                                  "draft_probes": [
                                      "Can you recall a specific occasion related to the source record we reviewed? What happened, in order?",
                                      "What did you do before, during and after that occasion? What changed, if anything?",
                                      "Can you recall a comparable occasion with a different outcome? What was different?",
                                      "What record or artifact, if available and permitted, would help check your recollection?"],
                                  "review_requirement": "Adapt to the actual source episode and person's role, avoiding assumptions, disclosure of another participant's information, or leading questions."})
            candidate["proposed_mappings"] = proposals
    if study_fingerprint(root) != revision:
        raise ValueError("Study changed during preparation")
    return {"authority": "PROPOSAL_ONLY", "study_fingerprint": revision,
            "measurement_basis_digest": decision_measurement_basis(root), "decision": decision.get("decision"),
            "measurement_packet_status": measurement_status,
            "questions": entries, "interview_review_packet": roster,
            "limitations": "Deterministic reference and lexical retrieval, not semantic qualification, numerical extraction, interview value prediction or consent. Private output; review source attribution, competing explanations, missing populations and disconfirming cases. All draft measurements and candidate mappings require review."}


def advisory(root):
    """Small controller hint; no retrieval or private data exposed in reports."""
    manifest = load(root, "manifest.json", {})
    questions = load(root, "observability.json", [])
    if not isinstance(manifest, dict) or manifest.get("fixture_type") != "NONE" or not isinstance(questions, list):
        return None
    if not any(isinstance(q, dict) and q.get("decision_critical") is True
               and q.get("resolution") in {"OPEN", "FIELDWORK_REFERRAL"} for q in questions):
        return None
    return {"status": "PREPARE_PRIVATE_REVIEW", "authority": "PROPOSAL_ONLY",
            "action": "Use research_intelligence.py to prepare source-linked measurement and interview proposals for the recorded decision-critical questions. Review originals before accepting or coding any proposal."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("workspace", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--per-question", type=int, default=12)
    args = p.parse_args()
    root, output = args.workspace.resolve(), args.output.resolve()
    try:
        if output.is_relative_to(root):
            raise ValueError("Private preparation output must be outside the study")
        check = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_study.py")),
                                str(root), "--state-only"], capture_output=True, text=True)
        if check.returncode != 0:
            raise ValueError("Canonical study must pass state-only validation before preparation")
        result = review_dossier(root, args.per_question)
        fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
            f.write("\n")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
