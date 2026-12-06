"""Compile private, source-bound semantic judgments into existing research contracts.

An agent can draft these judgments; the compiler checks references and consistency,
not semantic truth or human approval. No source retrieval, outreach or study writes.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from decision_measurements import FAMILIES, evaluate as evaluate_measurements, inspect as inspect_measurements
from interview_portfolio import ROLES, fieldwork_eligible, usable_evidence
from research_intelligence import CUES, review_dossier, load
from study_fingerprint import canonical_digest, decision_measurement_basis, study_fingerprint

CHART_MOVES = {"RENDER", "COLLECT", "NO_CHART", "DEFER"}
CANDIDATE_MOVES = {"INTERVIEW", "DEFER", "REJECT"}
GUIDE_FIELDS = ("episode_anchor", "participant_role", "observable_gap", "attribution_rationale",
                "probe", "contrast_probe", "artifact_probe", "refuter", "privacy_note")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def text(value):
    return isinstance(value, str) and 0 < len(value.strip()) <= 4000 and value.strip().upper() != "UNKNOWN"


def distinct_refs(value, known, message, nonempty=True):
    require(isinstance(value, list) and (bool(value) or not nonempty)
            and all(isinstance(ref, str) and ref in known for ref in value)
            and len(value) == len(set(value)), message)
    return set(value)


def prepare(root, per_question=12):
    dossier = review_dossier(root, per_question)
    # The dossier stays private. Do not copy source quotations into participant prompts.
    return {
        "version": 1, "authority": "DRAFT_ONLY",
        "study_fingerprint": dossier["study_fingerprint"], "per_question": per_question,
        "dossier_digest": canonical_digest(dossier),
        "original_reviews": [],
        "question_reviews": [{"question_ref": q["question_ref"], "disposition": None,
                              "rationale": None, "decision_if_positive": None,
                              "decision_if_negative": None, "evidence_refs": [],
                              "family": None, "comparisons": [], "target_rationales": {}, "collection": None}
                             for q in dossier["questions"]],
        "candidate_reviews": [],
        "dossier": dossier,
    }


def compile_review(root, packet):
    revision = study_fingerprint(root)
    require(type(packet.get("version")) is int and packet["version"] == 1, "Unsupported semantic review version")
    require(packet.get("study_fingerprint") == revision, "Stale semantic review")
    dossier = review_dossier(root, packet["per_question"])
    require(packet.get("dossier_digest") == canonical_digest(dossier), "Review dossier changed")
    require("dossier" not in packet or canonical_digest(packet["dossier"]) == packet["dossier_digest"],
            "Embedded review dossier changed")
    questions = {q["question_ref"]: q for q in dossier["questions"]}
    source_index = {s["source_id"]: s for s in load(root, "sources.json", [])}
    evidence = {e["evidence_id"]: e for e in load(root, "evidence.json", []) if usable_evidence(e, source_index)}
    reviewed = {}
    for row in packet["original_reviews"]:
        ref = row["evidence_ref"]
        ev = evidence.get(ref, {})
        require(ref not in reviewed and ev and row.get("source_ref") == ev.get("source_id")
                and text(ev.get("exact_location")) and row.get("location") == ev["exact_location"],
                "Original review requires exact accessible evidence and source locator")
        require(row.get("disposition") in {"USABLE", "CONTEXT_ONLY", "REJECTED"}
                and text(row.get("rationale")), "Original review requires a bounded judgment")
        reviewed[ref] = row
    usable = {ref for ref, row in reviewed.items() if row["disposition"] == "USABLE"}
    outcome = load(root, "decision_outcome.json", {})
    action_map = {a["action_id"]: a for a in outcome.get("action_now", [])}
    prior, _ = inspect_measurements(root)
    prior_charts = {c["comparison_id"]: c for c in prior[1]} if prior else {}
    selected, selected_by_id, moves, seen_q = [], {}, [], set()
    measured_targets = {row[key] for name, key in (("needs.json", "need_id"), ("findings.json", "finding_id"),
                        ("hypotheses.json", "hypothesis_id"), ("observability.json", "observability_id"))
                        for row in load(root, name, [])}
    for row in packet["question_reviews"]:
        qid, move = row["question_ref"], row["disposition"]
        require(qid in questions and qid not in seen_q and move in CHART_MOVES, "Unknown or repeated question or chart disposition")
        seen_q.add(qid)
        require(text(row.get("rationale")), "Question judgment needs rationale")
        refs = distinct_refs(row.get("evidence_refs"), reviewed, "Question evidence must have an original review", False)
        result = {"question_ref": qid, "disposition": move, "rationale": row["rationale"],
                  "evidence_refs": sorted(refs)}
        if move in {"RENDER", "COLLECT"}:
            family = row["family"]
            require(family in CUES, "Unknown comparison family")
            require(text(row.get("decision_if_positive")) and text(row.get("decision_if_negative"))
                    and row["decision_if_positive"].strip().casefold() != row["decision_if_negative"].strip().casefold(),
                    "A useful comparison needs different decision consequences")
            result.update(family=family, decision_if_positive=row["decision_if_positive"],
                          decision_if_negative=row["decision_if_negative"])
            if move == "RENDER":
                require(family in FAMILIES, "This compiler renders measured comparisons only; use validated transfer diagnostics for cohort or propagation")
                require(refs and refs <= usable, "Rendering requires inspected usable evidence")
                choices = row["comparisons"]
                require(isinstance(choices, list) and choices, "Select at least one exact comparison")
                target_rationales = row.get("target_rationales", {})
                require(isinstance(target_rationales, dict) and all(k in measured_targets and text(v)
                        for k, v in target_rationales.items()), "Invalid reviewed target rationales")
                for item in choices:
                    # Existing reviewed data can be reused, or a newly coded comparison
                    # supplied. In either case it must pass the ordinary measurement gate.
                    chart = prior_charts.get(item) if isinstance(item, str) else item
                    require(isinstance(chart, dict) and chart.get("family") == family,
                            "Selected comparison is absent or has a different family")
                    cid = chart["comparison_id"]
                    require(cid not in selected_by_id or canonical_digest(selected_by_id[cid]) == canonical_digest(chart),
                            "Conflicting definitions of the same comparison")
                    chart_refs = {e for obs in chart["observations"] for e in obs["evidence_refs"]}
                    targets = {obs["target_ref"] for obs in chart["observations"]}
                    require(bool(targets) and targets <= measured_targets
                            and all(target == qid or target in target_rationales for target in targets),
                            "Comparison targets need explicit reviewed relevance to the decision question")
                    require(set(chart["action_refs"]) <= set(questions[qid]["decision_action_refs"])
                            and bool(chart["action_refs"]) and set(chart["action_refs"]) <= action_map.keys(),
                            "Comparison must address actions explicitly linked to the question")
                    require(chart_refs <= refs and chart_refs <= usable, "Comparison contains unreviewed or rejected evidence")
                    if cid not in selected_by_id:
                        selected_by_id[cid] = chart
                        selected.append(chart)
                result["target_rationales"] = target_rationales
                result["selected_comparison_ids"] = [item if isinstance(item, str) else item["comparison_id"] for item in choices]
            else:
                require(not row.get("comparisons"), "Collection plan cannot select existing chart data")
                collection = row["collection"]
                require(isinstance(collection, dict) and all(text(collection.get(k)) for k in
                        ("measure", "unit", "denominator", "sampling_frame", "method", "missing_observation",
                         "comparison_condition", "stop_condition", "permission")),
                        "Collection requires an explicit measurement and stopping/permission plan")
                require("observations" not in collection, "Collection plans cannot manufacture observations")
                result["collection"] = {k: collection[k] for k in
                                        ("measure", "unit", "denominator", "sampling_frame", "method",
                                         "missing_observation", "comparison_condition", "stop_condition", "permission")}
        else:
            require(not row.get("comparisons") and not row.get("collection"), "Deferred/no-chart question cannot select data")
        moves.append(result)
    require(seen_q == questions.keys(), "Review must disposition every eligible decision question")
    # A chart cannot silently include a target that was explicitly deferred.
    render_questions = {m["question_ref"] for m in moves if m["disposition"] == "RENDER"}
    require(all(all(o["target_ref"] not in questions or o["target_ref"] in render_questions for o in c["observations"]) for c in selected),
            "Selected comparison includes a non-rendered question")
    measurement_packet = None
    if selected:
        measurement_packet = {"version": 1, "basis_digest": decision_measurement_basis(root),
                              "comparisons": selected}
        evaluate_measurements(root, measurement_packet)

    roster = dossier["interview_review_packet"]
    candidates = {c["candidate_id"]: c for c in roster["candidates"]} if roster else {}
    eligible_q = {q["question_ref"] for q in roster["questions"]} if roster else set()
    mapped, candidate_moves, seen_pairs, roles = {}, [], set(), {}
    for row in packet["candidate_reviews"]:
        cid, qid, move = row["candidate_id"], row["question_ref"], row["disposition"]
        require(cid in candidates and qid in eligible_q and (cid, qid) not in seen_pairs and move in CANDIDATE_MOVES,
                "Unknown or repeated candidate/question judgment")
        seen_pairs.add((cid, qid))
        require(text(row.get("rationale")), "Candidate judgment needs rationale")
        refs = distinct_refs(row.get("evidence_refs"), reviewed, "Candidate references must have original review", False)
        result = {"candidate_id": cid, "question_ref": qid, "disposition": move,
                  "rationale": row["rationale"], "evidence_refs": sorted(refs)}
        if move == "INTERVIEW":
            require(refs and refs <= usable and refs <= set(candidates[cid]["candidate_evidence_refs"]),
                    "Interview requires usable evidence attributed to this candidate in the study")
            role = row["role"]
            require(role in ROLES and (role != "QUALIFIED_LEAD" or candidates[cid]["qualification"] == "QUALIFIED"),
                    "Invalid role or unqualified lead")
            require(cid not in roles or roles[cid] == role, "Conflicting roles for one candidate")
            roles[cid] = role
            guide = row["guide"]
            require(isinstance(guide, dict) and all(text(guide.get(k)) for k in GUIDE_FIELDS),
                    "Source-specific guide requires episode, attribution, observation, neutral probes, refuter and privacy review")
            require(len({guide[k].strip().casefold() for k in ("probe", "contrast_probe", "artifact_probe")}) == 3,
                    "Distinct interview probes required")
            result.update(role=role, guide={k: guide[k] for k in GUIDE_FIELDS})
            mapped.setdefault(cid, []).append({"question_ref": qid, "evidence_refs": sorted(refs),
                                               "rationale": row["rationale"], "probe": guide["probe"],
                                               "guide": result["guide"]})
        candidate_moves.append(result)
    interview_packet = None
    if mapped:
        # Preserve all fieldwork questions (including gaps with no candidate).
        interview_packet = {"study_fingerprint": revision, "reviewed": False, "review_rationale": "",
                            "budget_minutes": None, "questions": roster["questions"],
                            "candidates": [{"candidate_id": cid, "role": roles[cid], "person_key": None,
                                            "access": "UNKNOWN", "cost_minutes": None, "questions": mapped[cid]}
                                           for cid in sorted(mapped)]}
    require(study_fingerprint(root) == revision, "Study changed while compiling review")
    return {"authority": "DRAFT_ONLY", "study_fingerprint": revision, "review_digest": canonical_digest(packet),
            "question_decisions": moves, "candidate_decisions": candidate_moves,
            "unassessed_candidate_question_pairs": len(candidates)*len(eligible_q)-len(seen_pairs),
            "measurement_packet_draft": measurement_packet, "interview_packet_draft": interview_packet,
            "limit": "Agent/researcher judgments, not independent evidence or human consent. Verify original-span meaning, measurement comparability, identity, neutrality and privacy; separately approve the exact outward measurement packet and private interview budget/weights/access/grouping. No draft is installed or approved."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--review", type=Path, help="Compile a completed private review; otherwise prepare the review template")
    parser.add_argument("--per-question", type=int, default=12)
    args = parser.parse_args()
    root, output = args.workspace.resolve(), args.output.resolve()
    try:
        require(not output.is_relative_to(root), "Private output must be outside study")
        check = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_study.py")),
                                str(root), "--state-only"], capture_output=True, text=True)
        require(check.returncode == 0, "Canonical study must pass state-only validation")
        result = compile_review(root, json.loads(args.review.read_text(encoding="utf-8"))) if args.review else prepare(root, args.per_question)
        fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
