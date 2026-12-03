"""Bind reviewer-attested original-source judgments to a public investigation."""
from __future__ import annotations

import os
import re

STAGES = ("original-retrieval", "initial-originals", "adaptive-originals")
STANCES = {"SUPPORTS", "CONTRADICTS", "CONTEXT_ONLY", "UNRELATED", "UNAVAILABLE"}
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")


def _text(value, label, maximum=2000):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"Declare {label}")
    return value.strip()


def exact_records(state, observations=None):
    """Use returned record routes, never discovery or thread-only hits."""
    routes = {row["route_id"]: row["query"] for row in state["routes"]}
    leads = {row["lead_id"]: row for row in state["leads"]}
    result = {}
    for attempt in state["attempts"]:
        query = routes[attempt["route_id"]]
        if attempt["status"] != "RETURNED" or not query.startswith("record:"):
            continue
        ref = query[7:]
        for lead_id in attempt["lead_ids"]:
            lead = leads[lead_id]
            if lead["primary_url"] != ref:
                continue
            origin = ref.split("#", 1)[0].rstrip("/")
            if ref.startswith("https://news.ycombinator.com/"):
                parents = [url for url in lead.get("thread_urls", [])
                           if url.startswith("https://news.ycombinator.com/")]
                if len(parents) == 1:
                    origin = parents[0]
            if observations is not None:
                record = observations.get(ref, {})
                if record.get("reading") != "EXACT_PUBLIC_RECORD":
                    continue
                if record.get("source_ref") != ref:
                    raise ValueError("Observation source mismatch")
                origin = record["origin_ref"]
            result[ref] = {"source_ref": ref, "origin_ref": origin}
    return result


def review_outcome(basis, request):
    """Validate declared judgments and choose a provisional next research move."""
    if not isinstance(request, dict) or request.get("basis_sha256") != basis["basis_sha256"]:
        raise ValueError("Review must bind to the current investigation and evidence basis")
    question = _text(request.get("question"), "decision-critical question")
    hypothesis = _text(request.get("hypothesis"), "testable hypothesis")
    kind = request.get("reviewer_kind")
    if kind not in ("MODEL", "HUMAN"):
        raise ValueError("Declare reviewer kind")
    candidates = {row["source_ref"]: row["origin_ref"] for row in basis["originals"]}
    rows = request.get("rows")
    if not isinstance(rows, list):
        raise ValueError("Provide a review row list")
    seen, judgments = set(), []
    direct = {"SUPPORTS": set(), "CONTRADICTS": set()}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Review rows must be objects")
        ref, stance = row.get("source_ref"), row.get("stance")
        if not isinstance(ref, str) or ref not in candidates or ref in seen:
            raise ValueError("Review each returned exact record at most once")
        if not isinstance(stance, str) or stance not in STANCES:
            raise ValueError("Unknown review stance")
        seen.add(ref)
        reason = _text(row.get("reason"), "contextual reason")
        observed = row.get("observed_episode")
        if type(observed) is not bool:
            raise ValueError("Attest whether the source describes an observed episode")
        value = {"source_ref": ref, "origin_ref": candidates[ref], "stance": stance,
                 "observed_episode": observed, "reason": reason}
        if stance == "UNAVAILABLE":
            if observed or row.get("content_sha256") is not None:
                raise ValueError("Unavailable originals cannot supply content or observations")
        else:
            digest = row.get("content_sha256")
            if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
                raise ValueError("Declare reviewed original content digest")
            value.update(content_sha256=digest, locator=_text(row.get("locator"), "source locator", 500))
        if stance in direct:
            if not observed:
                raise ValueError("A proposal or topical context cannot be direct support or refutation")
            value["decision_implication"] = _text(row.get("decision_implication"), "decision implication")
            direct[stance].add(candidates[ref])
        judgments.append(value)
    unreviewed = sorted(set(candidates) - seen)
    unavailable = sorted(row["source_ref"] for row in judgments if row["stance"] == "UNAVAILABLE")
    if direct["CONTRADICTS"]:
        move = "REASSESS_HYPOTHESIS"
    elif unreviewed:
        move = "REVIEW_REMAINING_ORIGINALS"
    elif unavailable:
        move = "RECOVER_OR_REPLACE_UNAVAILABLE_ORIGINALS"
    elif not direct["SUPPORTS"]:
        move = "REPAIR_SCOPE_OR_SEEK_FIELDWORK"
    else:
        move = "SEEK_CONTEXTUAL_REFUTATION"
    return {"contract": "lur-public-review-v1", "basis_sha256": basis["basis_sha256"],
            "question": question, "hypothesis": hypothesis, "reviewer_kind": kind,
            "judgments": judgments, "unreviewed_refs": unreviewed, "unavailable_refs": unavailable,
            "supporting_origins": sorted(direct["SUPPORTS"]),
            "contradicting_origins": sorted(direct["CONTRADICTS"]), "next_move": move,
            "evidence_role": "REVIEWER_ATTESTED_ANALYSIS", "grade_promotion": False,
            "decision_authority": "HUMAN", "human_approval": False,
            "limitation": "Content digests and contextual judgments are reviewer attestations, not independently verified evidence. No qualification, sufficiency, or decision is established."}


def _private_folder(root):
    folder = root / "public-investigation"
    if (folder.is_symlink() or not folder.is_dir()
            or (os.name == "posix" and folder.stat().st_mode & 0o077)):
        raise ValueError("Require a private local public investigation directory")
    return folder


def review_basis(root):
    from companion_methods import load
    from social_research import load_checkpoint
    from study_fingerprint import canonical_digest, evidence_fingerprint

    folder = _private_folder(root)
    plan, summary = load(folder / "plan.json"), load(folder / "summary.json")
    identity = canonical_digest(plan["plan"])
    if plan["plan_sha256"] != identity or summary["plan_sha256"] != identity:
        raise ValueError("Public investigation plan differs from its receipt")
    originals = {}
    indexed = {}
    for stage in summary["operations"]:
        name = stage["method"]
        if name in STAGES:
            if name in indexed:
                raise ValueError("Duplicate original stage")
            indexed[name] = stage
    for name in STAGES:
        receipt_path = folder / f"{name}-receipt.json"
        if not receipt_path.exists() and not receipt_path.is_symlink():
            if name in indexed and indexed[name].get("operation_status") != "SKIPPED":
                raise ValueError("Missing original stage receipt")
            continue
        stage = indexed.get(name)
        if stage is None or load(receipt_path) != stage or stage["output_ref"] != f"{name}.json":
            raise ValueError("Public original stage differs from its receipt")
        output = folder / stage["output_ref"]
        if output.is_symlink():
            raise ValueError("Original checkpoint must be a regular file")
        state = load_checkpoint(output)
        if canonical_digest(state) != stage["output_digest"]:
            raise ValueError("Public original output differs from its receipt")
        observations = None
        if name != "original-retrieval":
            if stage.get("observation_ref") != f"{name}-observations.json":
                raise ValueError("Missing adaptive observation receipt")
            observations = load(folder / stage["observation_ref"])
            if canonical_digest(observations) != stage["observation_digest"]:
                raise ValueError("Public observations differ from their receipt")
        for ref, row in exact_records(state, observations).items():
            if ref in originals and originals[ref] != row:
                raise ValueError("Conflicting original-source lineage")
            originals[ref] = row
    value = {"contract": "lur-public-review-v1", "plan_sha256": identity,
             "summary_sha256": canonical_digest(summary), "evidence_sha256": evidence_fingerprint(root),
             "originals": [originals[ref] for ref in sorted(originals)]}
    return {**value, "basis_sha256": canonical_digest(value)}


def run_review(root, request_path=None, review_id=None):
    from companion_methods import load
    from public_investigation import write_receipt
    from social_research import _checkpoint_lock

    folder = _private_folder(root)
    with _checkpoint_lock(folder / "investigation"):
        basis = review_basis(root)
        if request_path is None:
            if review_id is not None:
                raise ValueError("Preview does not require a review ID")
            return basis
        if not isinstance(review_id, str) or not re.fullmatch(r"RV[1-9][0-9]{0,8}", review_id):
            raise ValueError("Use a unique RV<number> review ID")
        path = folder / f"review-{review_id}.json"
        if path.exists() or path.is_symlink():
            raise ValueError("Review IDs cannot overwrite existing receipts")
        result = {**review_outcome(basis, load(request_path)), "review_id": review_id, "basis": basis}
        write_receipt(path, result)
        return result
