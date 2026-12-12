"""Private original research input and versioned changes to that framing."""

import json

from study_fingerprint import canonical_digest
from validation_schema import ID_PATTERNS

FIELDS = {
    "domain": "Situation or problem space",
    "target_market": "People or market in scope",
    "what_to_understand": "Learning objective",
    "decision": "Decision to inform",
    "innovation_altitude": "Innovation altitude",
}
LISTS = {
    "starting_hypotheses": "Starting hypotheses",
    "discovery_seeds": "Discovery seeds",
    "candidate_profile_hypotheses": "Candidate profiles",
    "search_constraints": "Search constraints",
}


def read_original(root, manifest):
    path = root / "original-input.json"
    if not path.exists() and not path.is_symlink() and "original_input_sha256" not in manifest:
        return None
    if path.is_symlink() or not path.is_file():
        raise ValueError("Original input capture is missing or is not a regular file")
    data = json.loads(path.read_text(encoding="utf-8"))
    required = {"contract", "source", "fields", "options", *LISTS}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"request_text"}:
        raise ValueError("Invalid original input capture fields")
    if data["contract"] != "lur-original-input-v1" or data["source"] != "STUDY_INITIALIZATION":
        raise ValueError("Invalid original input provenance")
    if (not isinstance(data["fields"], dict) or set(data["fields"]) - FIELDS.keys()
            or any(not isinstance(value, str) for value in data["fields"].values())
            or not isinstance(data["fields"].get("decision"), str)
            or not isinstance(data.get("request_text", ""), str)):
        raise ValueError("Invalid original brief fields")
    if any(not isinstance(data[name], list) or not all(isinstance(item, str) for item in data[name])
           for name in LISTS):
        raise ValueError("Invalid original input options")
    options = data["options"]
    if (not isinstance(options, dict) or set(options) - {"mode", "investigation"}
            or options.get("mode") not in ("scout", "standard", "full")
            or options.get("investigation") not in (None, "OPEN", "FOCUSED")):
        raise ValueError("Invalid original mode selection")
    if canonical_digest(data) != manifest.get("original_input_sha256"):
        raise ValueError("Original input differs from its initialization digest")
    return data


def validate_revisions(changes, original, decision, hypotheses, evidence_ids, errors):
    """Check structured change events without inferring anything from legacy notes."""
    current = {**decision, **{row["hypothesis_id"]: row.get("claim") for row in hypotheses
                            if isinstance(row, dict) and isinstance(row.get("hypothesis_id"), str)}}
    captured = original or {}
    initial = {**captured.get("fields", {}), **{
        f"H{index}": value for index, value in enumerate(captured.get("starting_hypotheses", []), 1)
    }}
    values = {}
    for row in changes:
        if not isinstance(row, dict) or "brief_revision" not in row:
            continue
        change = row["brief_revision"]
        keys = {"target", "before", "after", "authority", "evidence_refs", "implication"}
        if not isinstance(change, dict) or set(change) not in (keys, keys | {"approval_ref"}):
            errors.append("Invalid brief_revision fields")
            continue
        target = change["target"]
        if not isinstance(target, str) or (target not in FIELDS
                                         and not ID_PATTERNS["hypothesis_id"].fullmatch(target)):
            errors.append("Invalid brief_revision target")
            continue
        before, after = change["before"], change["after"]
        if (before is not None and not isinstance(before, str)
                or not isinstance(after, str) or not after.strip() or before == after):
            errors.append(f"{target} requires distinct revision values")
            continue
        if target in values or target in initial:
            if before != values.get(target, initial.get(target)):
                errors.append(f"{target} revision chain differs from its preceding value")
        values[target] = after
        authority = change["authority"]
        approval = change.get("approval_ref")
        if authority not in ("WORKING", "HUMAN_ACCEPTED") or (
            authority == "HUMAN_ACCEPTED" and not (isinstance(approval, str) and approval.strip())
        ) or (authority == "WORKING" and "approval_ref" in change):
            errors.append(f"{target} requires a recorded basis for its authority")
        if not isinstance(change["implication"], str) or not change["implication"].strip():
            errors.append(f"{target} requires a revision implication")
        refs = change["evidence_refs"]
        if not isinstance(refs, list) or any(not isinstance(ref, str) or ref not in evidence_ids for ref in refs):
            errors.append(f"{target} references missing revision evidence")
    for target, final in values.items():
        if current.get(target) != final:
            errors.append(f"{target} latest revision differs from current study state")
