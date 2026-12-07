"""Private, reviewed interview-portfolio recommendation. No recruitment or evidence promotion."""

import argparse
from datetime import date
from html import escape
from urllib.parse import urlsplit
from itertools import combinations
import json
import os
from pathlib import Path
import subprocess
import sys

from study_fingerprint import study_fingerprint
from research_refinements import claim_can_support_decision
from report_safety import safe_outward_url

HUMAN_BASES = {"REAL_HUMAN_TRACE", "REAL_HUMAN_STATEMENT", "REAL_HUMAN_ARTIFACT",
               "INDEPENDENT_OBSERVATION", "EVENT_LOG"}
ROLES = {"QUALIFIED_LEAD", "LEAD_USER_CANDIDATE", "CURRENT_NEED", "COMPARISON", "REFERRAL", "ADVANCED_ANALOG"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(root, name, default=None):
    path = root / name
    if default is not None and not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def index(rows, key):
    result = {row[key]: row for row in rows}
    require(len(result) == len(rows), "Duplicate registry identity")
    return result


def positive(value):
    return type(value) is int and value > 0


def fieldwork_eligible(q):
    return (q.get("decision_critical") is True
            and q.get("resolution") in {"OPEN", "FIELDWORK_REFERRAL"}
            and q.get("status") in {"PARTIALLY_OBSERVABLE", "NOT_OBSERVABLE"})


def usable_evidence(row, sources):
    return (row.get("evidence_basis") in HUMAN_BASES and claim_can_support_decision(row)
            and sources.get(row.get("source_id"), {}).get("coverage") in {"FULL", "PARTIAL"})


def preparation_available(manifest, questions, candidates):
    """Advisory only; never advances a phase or grants permission."""
    return (isinstance(manifest, dict) and manifest.get("fixture_type") == "NONE"
            and isinstance(candidates, list) and bool(candidates) and isinstance(questions, list)
            and any(isinstance(q, dict) and fieldwork_eligible(q) for q in questions))


def prepare(root):
    """Expose source-linked seed mappings for review, not a scored shortlist."""
    revision = study_fingerprint(root)
    require(read(root, "manifest.json").get("fixture_type") == "NONE", "Live study required")
    questions = [q for q in read(root, "observability.json") if fieldwork_eligible(q)]
    candidates = index(read(root, "candidates.json"), "candidate_id")
    evidence = index(read(root, "evidence.json"), "evidence_id")
    sources = index(read(root, "sources.json"), "source_id")
    episodes = index(read(root, "lu_episodes.json", []), "lu_id")
    known = {ref: row for ref, row in evidence.items() if usable_evidence(row, sources)}
    roster = []
    for ref, row in sorted(candidates.items()):
        pointer = row.get("candidate_ref")
        require(isinstance(pointer, str) and pointer.strip(), "Candidate reference required")
        ep = episodes.get(pointer, {})
        links = set()
        if pointer in known:
            links.add(pointer)
        if ep:
            links.update(e for e in ep.get("lu1_evidence", []) + ep.get("lu2_evidence", []) if e in known)
        links.update(e for e, data in known.items()
                     if data.get("lu_id") == pointer or data.get("source_id") == pointer
                     or data.get("user_entity") == pointer)
        if ep:
            links.update(e for e, data in known.items() if data.get("lu_id") == ep.get("lu_id"))
        suggestions = []
        for q in questions:
            overlap = sorted(links.intersection(q.get("evidence_refs", [])))
            if overlap:
                suggestions.append({"question_ref": q["observability_id"], "evidence_refs": overlap,
                                    "basis": "SHARED_RECORDED_EVIDENCE_NOT_INFORMATION_GAIN"})
        roster.append({"candidate_id": ref, "disposition": row.get("disposition", "UNKNOWN"),
                       "discovery_path": row.get("discovery_path", "UNKNOWN"),
                       "qualification": ep.get("status", "UNKNOWN"),
                       "candidate_evidence_refs": sorted(links), "question_seeds": suggestions,
                       "role": None, "access": "UNKNOWN", "cost_minutes": None,
                       "person_key": None, "questions": []})
    require(study_fingerprint(root) == revision, "Study changed during preparation")
    return {"study_fingerprint": revision, "reviewed": False, "review_rationale": "",
            "budget_minutes": None, "authority": "REVIEW_REQUIRED",
            "limit": "Exact reference and shared-evidence seeds are not proof of relevance, accessibility, identity or interview information value. Review originals; investigate unlinked and contrasting cases. No automatic weights, person grouping, probes or permission.",
            "questions": [{"question_ref": q["observability_id"], "question": q.get("question", "UNKNOWN"),
                           "weight": None, "rationale": "", "role_weights": {}} for q in questions],
            "candidates": roster}


def reviewed_profile(profile, sources):
    """Compile explicitly reviewed public professional routes, not guessed identities."""
    require(isinstance(profile, dict), "Invalid private candidate profile")
    fields = ("name", "professional_context", "attribution_rationale", "checked_on")
    require(all(isinstance(profile.get(k), str) and profile[k].strip() for k in fields),
            "Profile name, professional context, attribution rationale and check date required")
    require(date.fromisoformat(profile["checked_on"]).isoformat() == profile["checked_on"],
            "Profile check date must use ISO date")
    refs = profile.get("profile_source_refs")
    require(isinstance(refs, list) and refs and all(isinstance(x, str) for x in refs)
            and len(refs) == len(set(refs)), "Profile requires distinct reviewed source refs")
    def public_source(ref):
        source = sources.get(ref, {})
        require(source.get("coverage") in {"FULL", "PARTIAL"}
                and source.get("outward_citation_allowed") is True,
                "Professional profile or route requires an accessible public source")
        url = safe_outward_url(source.get("url"))
        require(url is not None, "Professional source requires a safe HTTP(S) URL")
        parsed = urlsplit(url)
        require(parsed.hostname and parsed.username is None and parsed.password is None
                and not parsed.query and not parsed.fragment,
                "Use a public professional page without credentials, query or fragment")
        return url
    urls = [{"source_ref": ref, "url": public_source(ref)} for ref in refs]
    routes = profile.get("contact_routes", [])
    require(isinstance(routes, list), "Contact routes must be a list")
    seen = set()
    compiled = []
    for route in routes:
        require(isinstance(route, dict) and route.get("kind") in
                {"PROFESSIONAL_PROFILE", "PUBLIC_CONTACT_PAGE", "ORGANIZATION_CONTACT_PAGE"}
                and isinstance(route.get("source_ref"), str)
                and isinstance(route.get("rationale"), str) and route["rationale"].strip(),
                "Contact route requires a reviewed professional channel and rationale")
        key = (route["kind"], route["source_ref"])
        require(key not in seen, "Duplicate professional contact route")
        seen.add(key)
        compiled.append({"kind": route["kind"], "source_ref": route["source_ref"],
                         "url": public_source(route["source_ref"]), "rationale": route["rationale"]})
    return {k: profile[k] for k in fields} | {"profile_sources": urls, "contact_routes": compiled}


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
    episodes = index(read(root, "lu_episodes.json", []), "lu_id")
    weights = {}
    slots_by_question = {}
    for row in packet["questions"]:
        ref = row["question_ref"]
        q = questions.get(ref, {})
        require(ref not in slots_by_question and fieldwork_eligible(q),
                "Question is not an unresolved, fieldwork-eligible decision-critical gap")
        require(positive(row["weight"]) and isinstance(row.get("rationale"), str)
                and row["rationale"].strip(), "Explicit reviewed relative question priority required")
        role_weights = row.get("role_weights", {})
        require(isinstance(role_weights, dict), "Role weights must be a mapping")
        if role_weights:
            require(all(role in ROLES and positive(w) for role, w in role_weights.items())
                    and sum(role_weights.values()) == row["weight"],
                    "Declared contrast-role weights must be positive and sum to the question weight")
            slots = {(ref, role): w for role, w in role_weights.items()}
        else:
            slots = {(ref, "ANY"): row["weight"]}
        weights.update(slots)
        slots_by_question[ref] = set(slots)
    require(weights, "At least one fieldwork question required")
    eligible, excluded, seen = [], [], set()
    profiles = {}
    include_profiles = packet.get("include_private_candidate_profiles") is True
    roster = packet["candidates"]
    require(len(roster) <= 16, "Bounded exact portfolio supports at most 16 reviewed candidates")
    for row in roster:
        ref = row["candidate_id"]
        require(ref in candidates and ref not in seen, "Unknown or repeated candidate")
        seen.add(ref)
        if "professional_profile" in row:
            require(include_profiles, "Private professional profiles require explicit opt-in")
            profiles[ref] = reviewed_profile(row["professional_profile"], sources)
        require(isinstance(row.get("person_key"), str) and row["person_key"].strip(),
                "Reviewed same-person grouping is required")
        role = row.get("role")
        require(role in ROLES and positive(row.get("cost_minutes")), "Invalid role or cost")
        ep = episodes.get(candidates[ref].get("candidate_ref"), {})
        if role == "QUALIFIED_LEAD":
            require(ep.get("status") == "QUALIFIED", "Qualified lead role requires an existing qualified episode reference")
        require(row.get("access") in {"POSSIBLE", "UNKNOWN", "UNAVAILABLE"}, "Invalid access status")
        mapping, coverage = {}, set()
        for item in row["questions"]:
            qref = item["question_ref"]
            require(qref in slots_by_question and qref not in mapping, "Unknown or repeated candidate question")
            slot = (qref, "ANY") if (qref, "ANY") in weights else (qref, role)
            require(slot in weights, "Candidate role is outside the declared question contrast")
            refs = item["evidence_refs"]
            require(isinstance(refs, list) and refs and all(isinstance(x, str) for x in refs)
                    and len(set(refs)) == len(refs), "Distinct evidence references required")
            require(all(usable_evidence(evidence.get(x, {}), sources) for x in refs),
                    "Candidate-question mapping must cite real human evidence from accessible sources")
            require(isinstance(item.get("rationale"), str) and item["rationale"].strip()
                    and isinstance(item.get("probe"), str) and item["probe"].strip(),
                    "Reviewed information rationale and neutral interview probe required")
            mapping[qref] = {"question_ref": qref, "question": questions[qref].get("question", "UNKNOWN"),
                             "evidence_refs": sorted(refs),
                             "rationale": item["rationale"], "probe": item["probe"]}
            guide = item.get("guide")
            if guide is not None:
                fields = ("episode_anchor", "participant_role", "observable_gap", "attribution_rationale",
                          "probe", "contrast_probe", "artifact_probe", "refuter", "privacy_note")
                require(isinstance(guide, dict) and all(isinstance(guide.get(k), str) and guide[k].strip() for k in fields)
                        and guide["probe"] == item["probe"], "Invalid reviewed source-specific guide")
                mapping[qref]["guide"] = {k: guide[k] for k in fields}
            coverage.add(slot)
        require(mapping, "Candidate must address an eligible question")
        if row["access"] != "POSSIBLE":
            excluded.append({"candidate_id": ref, "reason": "ACCESS_" + row["access"]})
        elif row["cost_minutes"] > budget:
            excluded.append({"candidate_id": ref, "reason": "OVER_BUDGET"})
        else:
            eligible.append({"candidate_id": ref, "person_key": row["person_key"], "role": role,
                             "qualification": ep.get("status", "UNKNOWN"), "cost_minutes": row["cost_minutes"],
                             "questions": mapping, "coverage": coverage})
    eligible.sort(key=lambda row: row["candidate_id"])
    best_key, best, covered = (0, 0, 0), (), set()
    for size in range(1, len(eligible) + 1):
        for group in combinations(eligible, size):
            cost = sum(row["cost_minutes"] for row in group)
            if cost > budget or len({row["person_key"] for row in group}) != size:
                continue
            targets = {slot for row in group for slot in row["coverage"]}
            key = (sum(weights[slot] for slot in targets), -cost, -size)
            if key > best_key:
                best_key, best, covered = key, group, targets
    selected_ids = {row["candidate_id"] for row in best}
    selected = [{k: row[k] for k in ("candidate_id", "role", "qualification", "cost_minutes")} |
                {"questions": [row["questions"][q] for q in sorted(row["questions"])]} for row in best]
    if packet.get("include_private_candidate_ref") is True:
        for row in selected:
            row["private_candidate_ref"] = candidates[row["candidate_id"]]["candidate_ref"]
    if include_profiles:
        for row in selected:
            row["access"] = "POSSIBLE"
            if row["candidate_id"] in profiles:
                row["professional_profile"] = profiles[row["candidate_id"]]
    require(study_fingerprint(root) == revision, "Study changed during planning")
    full = {q for q, slots in slots_by_question.items() if slots <= covered}
    return {"study_fingerprint": revision, "authority": "RECOMMENDATION_ONLY",
            "objective": "Maximum reviewed weighted unique question/contrast-slot coverage under minute budget; ties prefer lower cost, fewer people, then stable ID order.",
            "limit": "Coverage is a reviewed possibility, not predicted interview success, qualification, measured information gain or permission to contact. Weights, grouping, accessibility, cost and probe neutrality require human review.",
            "budget_minutes": budget, "selected_minutes": -best_key[1],
            "covered_weight": best_key[0], "covered_questions": sorted(full),
            "uncovered_questions": sorted(slots_by_question.keys() - full),
            "uncovered_slots": [{"question_ref": q, "role": role, "weight": weights[q, role]}
                                for q, role in sorted(weights.keys() - covered)],
            "selected": selected, "excluded": excluded + [
                {"candidate_id": row["candidate_id"], "reason": "NOT_IN_MAX_COVERAGE_PORTFOLIO"}
                for row in eligible if row["candidate_id"] not in selected_ids]}


def render_private_html(result):
    e = lambda value: escape(str(value), quote=True)
    out = ["<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width'>",
           "<title>Private interview portfolio</title><style>body{max-width:56rem;margin:2rem auto;padding:1rem;font:16px/1.5 system-ui}"
           "article{border-top:1px solid #aaa;padding-top:1rem;margin:1rem 0;overflow-wrap:anywhere}dt{font-weight:bold}dd{margin:0 0 .5rem}</style>",
           "<h1>Who should we learn from next?</h1><p>Private · recommendation only · no consent or outreach granted.</p>",
           "<p>" + e(result["objective"]) + "</p><p>" + e(result["limit"]) + "</p>",
           "<p>Selected minutes: " + str(result["selected_minutes"]) + " / " + str(result["budget_minutes"]) +
           " · reviewed coverage weight: " + str(result["covered_weight"]) + "</p>"]
    for row in result["selected"]:
        out.append("<article><h2>" + e(row["candidate_id"]) + "</h2><p>" + e(row["role"]) + " · " +
                   e(row["qualification"]) + " · " + str(row["cost_minutes"]) + " min</p>")
        if "private_candidate_ref" in row:
            out.append("<p>Private candidate reference: " + e(row["private_candidate_ref"]) + "</p>")
        profile = row.get("professional_profile")
        if profile:
            out.append("<h3>Reviewed professional profile</h3><dl><dt>Name</dt><dd>" +
                       e(profile["name"]) + "</dd><dt>Professional context</dt><dd>" +
                       e(profile["professional_context"]) + "</dd><dt>Attribution rationale</dt><dd>" +
                       e(profile["attribution_rationale"]) + "</dd><dt>Recorded review date</dt><dd>" +
                       e(profile["checked_on"]) + "</dd><dt>Profile sources</dt><dd>")
            for source in profile["profile_sources"]:
                out.append('<p><a href="' + e(source["url"]) + '">' + e(source["source_ref"]) + '</a></p>')
            out.append("</dd></dl><h3>Public professional contact routes</h3>")
            for route in profile["contact_routes"]:
                out.append('<p><a href="' + e(route["url"]) + '">' + e(route["kind"]) + '</a> · ' +
                           e(route["source_ref"]) + ' · ' + e(route["rationale"]) + '</p>')
            if not profile["contact_routes"]:
                out.append("<p>No reviewed public professional contact route recorded.</p>")
            out.append("<p>Reviewed attribution and access possibility, not independently verified identity, consent or permission to contact.</p>")
        else:
            out.append("<p>No reviewed professional profile or contact route included.</p>")
        for item in row["questions"]:
            out.append("<h3>" + e(item["question_ref"]) + "</h3><dl><dt>Why this person?</dt><dd>" +
                       e(item["rationale"]) + "</dd><dt>Research question</dt><dd>" + e(item["question"]) + "</dd><dt>Evidence</dt><dd>" + e(", ".join(item["evidence_refs"])) +
                       "</dd><dt>Neutral probe</dt><dd>" + e(item["probe"]) + "</dd></dl>")
            if item.get("guide"):
                guide = item["guide"]
                out.append("<h4>Private interviewer preparation</h4><dl>")
                for key, label in (("episode_anchor", "Episode to reconstruct"), ("participant_role", "Role to verify"),
                                   ("observable_gap", "Missing observation"), ("attribution_rationale", "Attribution check"),
                                   ("contrast_probe", "Contrast probe"), ("artifact_probe", "Permitted artifact check"),
                                   ("refuter", "What would challenge the interpretation"), ("privacy_note", "Privacy / neutrality check")):
                    out.append("<dt>" + label + "</dt><dd>" + e(guide[key]) + "</dd>")
                out.append("</dl>")
        out.append("</article>")
    out.append("<h2>Still to learn</h2><ul>")
    out.extend("<li>" + e(row["question_ref"] + " · " + row["role"]) + "</li>" for row in result["uncovered_slots"])
    out.append("</ul><h2>Not selected or inaccessible</h2><ul>")
    out.extend("<li>" + e(row["candidate_id"] + " · " + row["reason"]) + "</li>" for row in result["excluded"])
    out.append("</ul></html>")
    return "".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("packet", type=Path, help="Reviewed packet, or output path with --prepare")
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--html", action="store_true")
    args = parser.parse_args()
    try:
        root = args.workspace.resolve()
        require((args.output is None and not args.html) if args.prepare else args.output is not None,
                "Use STUDY OUTPUT --prepare, or STUDY PACKET OUTPUT [--html]")
        output = (args.packet if args.prepare else args.output).resolve()
        require(not output.is_relative_to(root), "Private output must be outside the study")
        check = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_study.py")),
                                str(root), "--state-only"], capture_output=True, text=True)
        require(check.returncode == 0, "Canonical study must pass state-only validation before portfolio work")
        result = prepare(root) if args.prepare else plan(root, json.loads(args.packet.read_text(encoding="utf-8")))
        fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            if args.html:
                f.write(render_private_html(result))
            else:
                json.dump(result, f, indent=2, ensure_ascii=False)
                f.write("\n")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
