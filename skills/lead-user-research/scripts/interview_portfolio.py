"""Private, reviewed interview-portfolio recommendation. No recruitment or evidence promotion."""

import argparse
from itertools import combinations
import json
import os
from pathlib import Path

from study_fingerprint import study_fingerprint

HUMAN_BASES = {"REAL_HUMAN_TRACE", "REAL_HUMAN_STATEMENT", "REAL_HUMAN_ARTIFACT",
               "INDEPENDENT_OBSERVATION", "EVENT_LOG"}
ROLES = {"LEAD_USER_CANDIDATE", "CURRENT_NEED", "COMPARISON", "REFERRAL", "ADVANCED_ANALOG"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(root, name):
    return json.loads((root / name).read_text(encoding="utf-8"))


def index(rows, key):
    result = {row[key]: row for row in rows}
    require(len(result) == len(rows), "Duplicate registry identity")
    return result


def positive(value):
    return type(value) is int and value > 0


def plan(root, packet):
    revision = study_fingerprint(root)
    require(packet.get("study_fingerprint") == revision, "Stale study revision")
    require(read(root, "manifest.json").get("fixture_type") == "NONE", "Live study required")
    require(packet.get("reviewed") is True and isinstance(packet.get("review_rationale"), str)
            and packet["review_rationale"].strip(), "Reviewed candidate-question mapping required")
    budget = packet["budget_minutes"]
    require(positive(budget), "Positive interview budget required")
    questions = index(read(root, "observability.json"), "observability_id")
    candidates = index(read(root, "candidates.json"), "candidate_id")
    evidence = index(read(root, "evidence.json"), "evidence_id")
    sources = index(read(root, "sources.json"), "source_id")
    weights = {}
    for row in packet["questions"]:
        ref = row["question_ref"]
        q = questions.get(ref, {})
        require(ref not in weights and q.get("decision_critical") is True
                and q.get("resolution") in {"OPEN", "FIELDWORK_REFERRAL"}
                and q.get("status") in {"PARTIALLY_OBSERVABLE", "NOT_OBSERVABLE"},
                "Question is not an unresolved, fieldwork-eligible decision-critical gap")
        require(positive(row["weight"]) and isinstance(row.get("rationale"), str)
                and row["rationale"].strip(), "Explicit reviewed relative question priority required")
        weights[ref] = row["weight"]
    require(weights, "At least one fieldwork question required")
    eligible, excluded, seen = [], [], set()
    roster = packet["candidates"]
    require(len(roster) <= 16, "Bounded exact portfolio supports at most 16 reviewed candidates")
    for row in roster:
        ref = row["candidate_id"]
        require(ref in candidates and ref not in seen, "Unknown or repeated candidate")
        seen.add(ref)
        require(isinstance(row.get("person_key"), str) and row["person_key"].strip(),
                "Reviewed same-person grouping is required")
        require(row.get("role") in ROLES and positive(row.get("cost_minutes")), "Invalid role or cost")
        require(row.get("access") in {"POSSIBLE", "UNKNOWN", "UNAVAILABLE"}, "Invalid access status")
        mapping = {}
        for item in row["questions"]:
            qref = item["question_ref"]
            require(qref in weights and qref not in mapping, "Unknown or repeated candidate question")
            refs = item["evidence_refs"]
            require(isinstance(refs, list) and refs and all(isinstance(x, str) for x in refs)
                    and len(set(refs)) == len(refs), "Distinct evidence references required")
            require(all(evidence.get(x, {}).get("evidence_basis") in HUMAN_BASES
                        and evidence[x].get("source_id") in sources for x in refs),
                    "Candidate-question mapping must cite real human evidence")
            require(isinstance(item.get("rationale"), str) and item["rationale"].strip()
                    and isinstance(item.get("probe"), str) and item["probe"].strip(),
                    "Reviewed information rationale and neutral interview probe required")
            mapping[qref] = {"question_ref": qref, "evidence_refs": sorted(refs),
                             "rationale": item["rationale"], "probe": item["probe"]}
        require(mapping, "Candidate must address an eligible question")
        if row["access"] != "POSSIBLE":
            excluded.append({"candidate_id": ref, "reason": "ACCESS_" + row["access"]})
        elif row["cost_minutes"] > budget:
            excluded.append({"candidate_id": ref, "reason": "OVER_BUDGET"})
        else:
            eligible.append({"candidate_id": ref, "person_key": row["person_key"],
                             "role": row["role"], "cost_minutes": row["cost_minutes"],
                             "questions": mapping})
    eligible.sort(key=lambda row: row["candidate_id"])
    best_key, best, covered = (0, 0, 0), (), set()
    for size in range(1, len(eligible) + 1):
        for group in combinations(eligible, size):
            cost = sum(row["cost_minutes"] for row in group)
            if cost > budget or len({row["person_key"] for row in group}) != size:
                continue
            qs = {q for row in group for q in row["questions"]}
            key = (sum(weights[q] for q in qs), -cost, -size)
            if key > best_key:
                best_key, best, covered = key, group, qs
    selected_ids = {row["candidate_id"] for row in best}
    selected = [{k: row[k] for k in ("candidate_id", "role", "cost_minutes")} |
                {"questions": [row["questions"][q] for q in sorted(row["questions"])]} for row in best]
    require(study_fingerprint(root) == revision, "Study changed during planning")
    return {"study_fingerprint": revision, "authority": "RECOMMENDATION_ONLY",
            "objective": "Maximum reviewed weighted unique question coverage under minute budget; ties prefer lower cost, fewer people, then stable ID order.",
            "limit": "Coverage is a reviewed possibility, not predicted interview success, qualification, measured information gain or permission to contact. Weights, grouping, accessibility, cost and probe neutrality require human review.",
            "budget_minutes": budget, "selected_minutes": -best_key[1],
            "covered_weight": best_key[0], "covered_questions": sorted(covered),
            "uncovered_questions": sorted(weights.keys() - covered),
            "selected": selected, "excluded": excluded + [
                {"candidate_id": row["candidate_id"], "reason": "NOT_IN_MAX_COVERAGE_PORTFOLIO"}
                for row in eligible if row["candidate_id"] not in selected_ids]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("packet", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        root = args.workspace.resolve()
        output = args.output.resolve()
        require(not output.is_relative_to(root), "Private output must be outside the study")
        result = plan(root, json.loads(args.packet.read_text(encoding="utf-8")))
        fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
            f.write("\n")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
