"""Compile open functional search probes and review source-bound domain hypotheses."""
from __future__ import annotations

from study_fingerprint import canonical_digest
from social_research import sanitize_text
from transfer_propagation import DIMENSIONS, require

FIELDS = ("condition", "action", "consequence", "extreme_constraint")
STATES = ("SUPPORTED", "CONTRADICTED", "UNKNOWN")


def public_phrase(value, secrets=()):
    require(isinstance(value, str) and 1 <= len(value) <= 120
            and value == " ".join(value.split()) and sanitize_text(value, secrets) == value
            and not value.startswith(("record:", "thread:")),
            "use a bounded, explicitly minimized public phrase")
    return value


def open_plan(request, secrets=()):
    """No target/analog names are required. Semantic abstraction is caller supplied."""
    require(isinstance(request, dict) and set(request) in (set(FIELDS), set(FIELDS) | {"evidence_anchors"}),
            "provide four functional abstraction fields and optional evidence anchors")
    c, a, y, x = (public_phrase(request[k], secrets) for k in FIELDS)
    routes = [
        {"query": f"{a} {x} {y}", "path": "ADVANCED_ANALOG",
         "purpose": "NEED_SOLUTION", "rationale": "Find the same action and consequence at extreme constraint."},
        {"query": f"{c} {y} workaround", "path": "ADVANCED_ANALOG",
         "purpose": "NEED_SOLUTION", "rationale": "Find alternative responses to the same consequence."},
        {"query": f"{a} {x} failure", "path": "ADVANCED_ANALOG",
         "purpose": "REFUTATION", "rationale": "Seek failures and consequential disanalogies."},
        {"query": f"{x} {y}", "path": "ATTRIBUTE_SPECIFIC", "target_attribute": x,
         "purpose": "NEED_SOLUTION", "rationale": "Find more extreme exposure on the declared attribute."},
    ]
    # Keep the same four-route ceiling. Replace two vague routes, not the
    # open exploratory lane or the extreme-attribute lane. Anchors must be
    # reviewed observable language, not an automatically inferred domain.
    if "evidence_anchors" in request:
        anchors = request["evidence_anchors"]
        require(isinstance(anchors, dict) and set(anchors) ==
                {"activity", "failure", "exposure", "counterexample"},
                "provide observable activity, failure, exposure and counterexample")
        activity, failure, exposure, counter = (public_phrase(anchors[k], secrets)
                for k in ("activity", "failure", "exposure", "counterexample"))
        require(failure.casefold() != counter.casefold(),
                "counterexample must be distinct from failure")
        routes[1] = {"query": f"{activity} {failure} {exposure} observed study", "path": "ADVANCED_ANALOG",
                     "purpose": "NEED_SOLUTION", "rationale": "Seek observed episodes using concrete activity, failure and exposure terms."}
        routes[2] = {"query": f"{activity} {counter} {exposure} observation", "path": "ADVANCED_ANALOG",
                     "purpose": "REFUTATION", "rationale": "Seek a counterexample or competing mechanism under comparable exposure."}
    require(len({row["query"].casefold() for row in routes}) == len(routes),
            "functional abstraction does not yield distinct probes")
    require(all(sanitize_text(row["query"], secrets) == row["query"] for row in routes),
            "generated probe is not safe for public review")
    return {"problem": f"{c} — {a} — {y}", "routes": routes}


def domain_review(review, request):
    """Validate a semantic domain mapping against exact, already reviewed originals."""
    require(isinstance(request, dict) and set(request) == {"review_digest", "domains"}
            and request["review_digest"] == canonical_digest(review),
            "domain mapping must bind the verified contextual review")
    require(not review["unreviewed_refs"], "finish contextual review first")
    originals = {j["source_ref"]: j for j in review["judgments"]
                 if j["stance"] not in ("UNAVAILABLE", "UNRELATED")}
    require(isinstance(request["domains"], list) and len(request["domains"]) <= 24,
            "provide at most 24 candidate domain hypotheses")
    result, names = [], set()
    for row in request["domains"]:
        require(isinstance(row, dict) and set(row) == {"domain", "relationship", "extremity", "break_condition", "dimensions"},
                "domain mapping requires relationship, extremity and break condition")
        for field in ("domain", "relationship", "extremity", "break_condition"):
            require(isinstance(row[field], str) and 0 < len(row[field].strip()) <= 500, "missing bounded domain description")
        name = " ".join(row["domain"].casefold().split())
        require(name not in names, "duplicate domain hypothesis")
        names.add(name)
        dimensions = row["dimensions"]
        require(isinstance(dimensions, dict) and set(dimensions) == set(DIMENSIONS), "compare all structural dimensions")
        origins = set()
        for field, judgment in dimensions.items():
            require(isinstance(judgment, dict) and set(judgment) == {"status", "reason", "source_refs"}
                    and judgment["status"] in STATES and isinstance(judgment["reason"], str)
                    and 0 < len(judgment["reason"].strip()) <= 1500, "invalid structural judgment")
            refs = judgment["source_refs"]
            require(isinstance(refs, list) and all(isinstance(ref, str) and ref in originals for ref in refs)
                    and len(set(refs)) == len(refs), "cite only distinct reviewed original records")
            if judgment["status"] != "UNKNOWN":
                require(refs and all(originals[ref]["observed_episode"] for ref in refs),
                        "resolved structural judgment needs an observed original episode")
            origins.update(originals[ref]["origin_ref"] for ref in refs)
        require(origins, "candidate domain must cite at least one reviewed original")
        states = [dimensions[d]["status"] for d in DIMENSIONS]
        if "CONTRADICTED" in states:
            disposition = "REJECT_PROVISIONALLY"
        elif "UNKNOWN" in states:
            disposition = "INVESTIGATE_UNRESOLVED"
        else:
            disposition = "TEST_TARGET_APPLICABILITY"
        result.append({**row, "disposition": disposition, "distinct_reviewed_origins": len(origins),
                       "unresolved": [d for d in DIMENSIONS if dimensions[d]["status"] == "UNKNOWN"]})
    next_move = ("REVIEW_UNRESOLVED_DIMENSIONS" if any(r["disposition"] == "INVESTIGATE_UNRESOLVED" for r in result)
                 else "PLAN_TARGET_BEHAVIOR_TEST" if any(r["disposition"] == "TEST_TARGET_APPLICABILITY" for r in result)
                 else "GENERATE_NEW_FUNCTIONAL_SEARCH")
    return {"contract": "lur-analog-domain-review-v1", "review_digest": request["review_digest"],
            "domains": result, "next_move": next_move, "authority": "PROVISIONAL_REVIEW_ONLY",
            "grade_promotion": False, "reviewer_kind": review["reviewer_kind"],
            "limit": "Semantic judgments are reviewer attestations, not independent verification; no unseeded-discovery or transfer claim is established."}


def run_domain_review(root, number, review_id, request_path=None, mapping_id=None):
    """Preview, save once, or replay a source-bound semantic mapping."""
    import re
    from companion_methods import load
    from public_review import round_folder, verified_review
    from public_investigation import write_receipt
    from social_research import _checkpoint_lock

    folder = round_folder(root, number)
    require(request_path is not None or mapping_id is not None,
            "supply mapping input or an existing mapping ID")
    if mapping_id is not None:
        require(isinstance(mapping_id, str) and re.fullmatch(r"AM[1-9][0-9]{0,8}", mapping_id),
                "use a unique AM<number> mapping ID")
    with _checkpoint_lock(folder / "investigation"):
        review = verified_review(root, number, review_id)
        if mapping_id is None:
            return domain_review(review, load(request_path))
        path = folder / f"analog-map-{mapping_id}.json"
        saved = load(path) if request_path is None else None
        request = saved["request"] if saved is not None else load(request_path)
        result = domain_review(review, request)
        plan = load(folder / "plan.json")
        require(canonical_digest(plan["plan"]) == plan["plan_sha256"] == review["basis"]["plan_sha256"],
                "mapping must bind the source investigation plan")
        body = {"schema": "lur-analog-mapping-receipt-v1", "mapping_id": mapping_id,
                "round": number, "review_id": review_id, "review_digest": canonical_digest(review),
                "plan_digest": plan["plan_sha256"],
                "route_paths": sorted({r["path"] for r in plan["plan"]["queries"]}),
                "transfer_action_kind": (plan["plan"].get("transfer") or {}).get("kind"),
                "request": request, "result": result}
        receipt = {**body, "receipt_digest": canonical_digest(body)}
        if saved is not None:
            require(receipt == saved, "saved mapping differs from current verified inputs")
        else:
            require(not path.exists() and not path.is_symlink(), "mapping IDs cannot overwrite existing receipts")
            write_receipt(path, receipt)
        return receipt
