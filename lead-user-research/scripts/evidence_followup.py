"""Turn recorded observability gaps into the smallest actionable follow-up."""

from __future__ import annotations

import re
from urllib.parse import urlsplit, parse_qs

from social_providers import ISSUE_PATH
from social_research import normalize_primary_url
from stack_source import question_url


def supported_original(url):
    """The built-in public runner can reopen only explicit supported records."""
    safe = normalize_primary_url(url)
    if not safe:
        return None
    parsed = urlsplit(safe)
    if parsed.scheme != "https":
        return None
    if parsed.netloc == "github.com" and ISSUE_PATH.fullmatch(parsed.path):
        return safe
    if parsed.netloc == "news.ycombinator.com" and parsed.path == "/item":
        item = parse_qs(parsed.query).get("id", [""])[0]
        if re.fullmatch(r"[1-9][0-9]{0,12}", item):
            return safe
    question = question_url(safe)
    if question is not None:
        site, identifier = question
        return f"https://{site}.stackexchange.com/questions/{identifier}"
    return None


def followup_actions(observability, evidence, sources):
    if not all(isinstance(record, list) for record in (observability, evidence, sources)):
        return []
    evidence_by_id = {row["evidence_id"]: row for row in evidence
                      if isinstance(row, dict) and isinstance(row.get("evidence_id"), str)}
    sources_by_id = {row["source_id"]: row for row in sources
                     if isinstance(row, dict) and isinstance(row.get("source_id"), str)}
    actions = []
    for row in observability:
        if (not isinstance(row, dict) or row.get("decision_critical") is not True
                or row.get("resolution") not in ("OPEN", "FIELDWORK_REFERRAL")):
            continue
        identifier, question = row.get("observability_id"), row.get("question")
        if not isinstance(identifier, str) or not re.fullmatch(r"O[0-9]+", identifier):
            continue
        if not isinstance(question, str) or not question.strip():
            continue
        evidence_refs, links = [], {}
        for ref in row.get("evidence_refs", []) if isinstance(row.get("evidence_refs"), list) else []:
            if not isinstance(ref, str) or ref not in evidence_by_id:
                continue
            evidence_refs.append(ref)
            sid = evidence_by_id[ref].get("source_id")
            source = sources_by_id.get(sid, {}) if isinstance(sid, str) else {}
            if source.get("outward_citation_allowed") is not True:
                continue
            for field in ("url", "thread_or_context"):
                url = supported_original(source.get(field))
                if url:
                    links[url] = sid
        recorded = row.get("next_observation")
        if not isinstance(recorded, dict):
            recorded = {}
        observation = recorded.get("observation") or row.get("fieldwork_referral") or (
            "Ask for one recent concrete episode and the artifact or timestamp that would answer: " + question
        )
        actions.append({
            "observability_id": identifier,
            "missing_fact": question,
            "resolution": row["resolution"],
            "observability": row.get("status"),
            "evidence_refs": list(dict.fromkeys(evidence_refs)),
            "public_originals": [{"url": url, "source_id": sid} for url, sid in links.items()],
            "smallest_observation": {
                "route": recorded.get("route", "UNKNOWN"),
                "observation": observation,
                "permission": recorded.get("permission") or "Obtain permission before fieldwork.",
            },
            "next_action": ("INSPECT_ORIGINAL_DISCUSSIONS" if links and row["resolution"] == "OPEN"
                            and row.get("status") != "NOT_OBSERVABLE" else "PLAN_PERMISSIONED_OBSERVATION"),
        })
    return sorted(actions, key=lambda action: action["next_action"] != "INSPECT_ORIGINAL_DISCUSSIONS")
