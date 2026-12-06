"""Bind reviewer-attested original-source judgments to a public investigation."""
from __future__ import annotations

import os
import re

STAGES = ("original-retrieval", "initial-originals", "adaptive-originals")
STANCES = {"SUPPORTS", "CONTRADICTS", "CONTEXT_ONLY", "UNRELATED", "UNAVAILABLE"}
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")


OBSERVED_KINDS = {"FIRST_PERSON_EPISODE", "DIRECT_OBSERVATION", "MEASURED_STUDY", "EVENT_RECORD"}
CONTEXT_KINDS = {"GUIDANCE", "HYPOTHETICAL", "SECONDARY_REPORT", "UNCLEAR", "UNAVAILABLE"}


def observation_selection(judgments):
    """Conservative same-origin or identical-excerpt grouping; not independence proof."""
    groups = []
    for row in judgments:
        if not row["observed_episode"] or row["stance"] in {"UNRELATED", "UNAVAILABLE"}:
            continue
        origin, digest = row["origin_ref"], row["content_sha256"]
        matches = [g for g in groups if origin in g["origins"] or digest in g["digests"]]
        merged = {"origins": {origin}, "digests": {digest},
                  "source_refs": {row["source_ref"]}, "stances": {row["stance"]}}
        for group in matches:
            for key in merged:
                merged[key].update(group[key])
            groups.remove(group)
        groups.append(merged)
    return [{"source_refs": sorted(g["source_refs"]), "declared_origins": sorted(g["origins"]),
             "stances": sorted(g["stances"]), "shared_or_identical": len(g["source_refs"]) > 1}
            for g in sorted(groups, key=lambda g: min(g["source_refs"]))]


def _text(value, label, maximum=2000):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"Declare {label}")
    return value.strip()


def discriminating_investigation(value, judgments, unreviewed, hypothesis, move):
    """Validate a reviewer-authored test, not the truth of its semantic predictions."""
    fields = {"source_refs", "gap", "hypothesis", "rival", "observation",
              "if_hypothesis", "if_rival", "decision_effect", "route", "query_sha256"}
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError("Declare a bounded discriminating investigation")
    if unreviewed:
        raise ValueError("Finish original review before proposing the investigation")
    known = {row["source_ref"] for row in judgments if row["stance"] != "UNRELATED"}
    refs = value["source_refs"]
    if (not isinstance(refs, list) or any(not isinstance(ref, str) or ref not in known for ref in refs)
            or len(set(refs)) != len(refs) or (known and not refs)):
        raise ValueError("Bind the investigation to relevant reviewed records")
    result = {key: _text(value[key], key, 1500) for key in
              ("gap", "hypothesis", "rival", "observation", "if_hypothesis", "if_rival", "decision_effect")}
    def normalized(text):
        return " ".join(text.casefold().split())
    if any(normalized(text) == "unknown" for text in result.values()):
        raise ValueError("Specify a concrete discriminating observation and predictions")
    if normalized(result["hypothesis"]) == normalized(result["rival"]):
        raise ValueError("Rival must differ from the proposed hypothesis")
    if normalized(result["if_hypothesis"]) == normalized(result["if_rival"]):
        raise ValueError("Predicted observations must differ")
    if (normalized(result["hypothesis"]) == normalized(hypothesis)) == (move == "REASSESS_HYPOTHESIS"):
        raise ValueError("Revise the hypothesis only when contextual contradiction requires it")
    if move == "REASSESS_HYPOTHESIS" and not any(
            row["source_ref"] in refs and row["stance"] == "CONTRADICTS" for row in judgments):
        raise ValueError("Address at least one reviewed contradiction")
    route, digest = value["route"], value["query_sha256"]
    if route == "PUBLIC_SEARCH":
        if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
            raise ValueError("Bind the separately minimized public query by digest")
    elif route == "PERMISSIONED_OBSERVATION":
        if digest is not None:
            raise ValueError("Permissioned observation cannot authorize public search")
    else:
        raise ValueError("Unknown investigation route")
    return {**result, "source_refs": refs, "route": route, "query_sha256": digest}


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
    continuation = basis.get("continuation")
    if continuation is not None:
        from study_fingerprint import canonical_digest
        if (canonical_digest(question) != continuation["question_sha256"]
                or canonical_digest(hypothesis) != continuation["hypothesis_sha256"]):
            raise ValueError("Review must address the question and hypothesis bound to this round")
    kind = request.get("reviewer_kind")
    if kind not in ("MODEL", "HUMAN"):
        raise ValueError("Declare reviewer kind")
    candidates = {row["source_ref"]: row["origin_ref"] for row in basis["originals"]}
    metadata = {row["source_ref"]: row for row in basis["originals"]}
    rows = request.get("rows")
    if not isinstance(rows, list):
        raise ValueError("Provide a review row list")
    typed = any(isinstance(row, dict) and "observation" in row for row in rows)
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
        if typed:
            observation = row.get("observation")
            if not isinstance(observation, dict) or set(observation) != {"kind", "event", "result"}:
                raise ValueError("Classify every reviewed source with kind, event and result")
            category = observation["kind"]
            if not isinstance(category, str) or category not in OBSERVED_KINDS | CONTEXT_KINDS:
                raise ValueError("Unknown observation kind")
            if observed != (category in OBSERVED_KINDS):
                raise ValueError("Observation kind contradicts observed_episode")
            if (category == "UNAVAILABLE") != (stance == "UNAVAILABLE"):
                raise ValueError("Unavailable classification must match access")
            if observed:
                event = _text(observation["event"], "actual reported activity or measurement", 1000)
                result = _text(observation["result"], "reported observed result or recorded action", 1000)
                if event.upper() == "UNKNOWN" or result.upper() == "UNKNOWN":
                    raise ValueError("Observed classification requires a bounded event and result")
            else:
                if observation["event"] is not None or observation["result"] is not None:
                    raise ValueError("Non-observed classification cannot assert an observed event or result")
                event = result = None
            value["observation"] = {"kind": category, "event": event, "result": result}
        if stance == "UNAVAILABLE":
            if observed or row.get("content_sha256") is not None:
                raise ValueError("Unavailable originals cannot supply content or observations")
        else:
            digest = row.get("content_sha256")
            if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
                raise ValueError("Declare reviewed original content digest")
            value.update(content_sha256=digest, locator=_text(row.get("locator"), "source locator", 500))
            capture = metadata[ref].get("snapshot_capture")
            if capture is not None:
                from study_fingerprint import canonical_digest
                if digest != capture["excerpt_sha256"] or canonical_digest(value["locator"]) != capture["locator_sha256"]:
                    raise ValueError("Review differs from the bound captured excerpt or locator")
                if capture["acquisition_basis"] == "SYNTHETIC_FIXTURE" and observed:
                    raise ValueError("Synthetic captures cannot attest observed episodes")
                value["content_basis"] = "MATCHED_IMPORTED_EXCERPT"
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
    selection = {}
    if typed:
        groups = observation_selection(judgments)
        selection = {"observation_selection": {
            "groups": groups,
            "unresolved_originals": sorted(row["source_ref"] for row in judgments
                                           if row["observation"]["kind"] in {"SECONDARY_REPORT", "UNCLEAR"}),
            "limit": "Reviewer-attested categories and grouping; shared origins or identical excerpts are not independent corroboration. Distinct groups do not prove independence."
        }}
    if "investigation" in request:
        if not typed:
            raise ValueError("Discriminating investigations require structured observation review")
        selection["investigation"] = discriminating_investigation(
            request["investigation"], judgments, unreviewed, hypothesis, move)
    return {"contract": "lur-public-review-v1", **selection, "basis_sha256": basis["basis_sha256"],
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


def round_folder(root, number=1, *, existing=True):
    if type(number) is not int or not 1 <= number <= 8:
        raise ValueError("Research round must be between 1 and 8")
    base = _private_folder(root)
    folder = base if number == 1 else base / f"round-{number}"
    if folder.is_symlink() or (folder.exists() and (not folder.is_dir()
            or (os.name == "posix" and folder.stat().st_mode & 0o077))):
        raise ValueError("Require a private local research round")
    if existing and not folder.is_dir():
        raise ValueError("Research round does not exist")
    return folder


def review_basis(root, number=1, *, historical_evidence=None):
    from companion_methods import load
    from social_research import load_checkpoint
    from study_fingerprint import canonical_digest, evidence_fingerprint

    folder = round_folder(root, number)
    plan, summary = load(folder / "plan.json"), load(folder / "summary.json")
    identity = canonical_digest(plan["plan"])
    if plan["plan_sha256"] != identity or summary["plan_sha256"] != identity:
        raise ValueError("Public investigation plan differs from its receipt")
    continuation = plan["plan"].get("continuation")
    if number > 1:
        if not isinstance(continuation, dict) or continuation.get("round") != number:
            raise ValueError("Continuation lineage missing from later round")
        previous = round_folder(root, number - 1)
        previous_plan = load(previous / "plan.json")
        prior_id = continuation.get("prior_review_id")
        if not isinstance(prior_id, str) or not re.fullmatch(r"RV[1-9][0-9]{0,8}", prior_id):
            raise ValueError("Invalid continuation review ID")
        previous_review = load(previous / f"review-{prior_id}.json")
        prior_evidence = previous_review["basis"]["evidence_sha256"]
        if not isinstance(prior_evidence, str) or not DIGEST.fullmatch(prior_evidence):
            raise ValueError("Invalid predecessor evidence fingerprint")
        previous_basis = review_basis(root, number - 1, historical_evidence=prior_evidence)
        if (continuation["prior_plan_sha256"] != previous_plan["plan_sha256"]
                or continuation["prior_review_sha256"] != canonical_digest(previous_review)
                or continuation["prior_basis_sha256"] != previous_basis["basis_sha256"]
                or previous_review["basis_sha256"] != previous_basis["basis_sha256"]):
            raise ValueError("Continuation predecessor is stale or differs from its receipt")
    elif continuation is not None:
        raise ValueError("Initial round cannot have a continuation predecessor")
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
    capture = plan["plan"].get("snapshot")
    if capture is not None:
        for ref, row in originals.items():
            meta = capture["capture_metadata"].get(ref)
            if meta is None:
                raise ValueError("Returned snapshot record was not in the approved capture")
            row["origin_ref"] = meta["origin_ref"]
            row["snapshot_capture"] = {"excerpt_sha256": meta["excerpt_sha256"],
                                       "locator_sha256": meta["locator_sha256"],
                                       "acquisition_basis": capture["acquisition_basis"]}
    value = {"contract": "lur-public-review-v1", "plan_sha256": identity,
             "summary_sha256": canonical_digest(summary),
             "evidence_sha256": historical_evidence or evidence_fingerprint(root),
             "originals": [originals[ref] for ref in sorted(originals)]}
    if continuation is not None:
        value["continuation"] = {key: continuation[key] for key in ("round", "prior_review_sha256",
                                 "question_sha256", "hypothesis_sha256")}
    return {**value, "basis_sha256": canonical_digest(value)}


def run_review(root, request_path=None, review_id=None, number=1):
    from companion_methods import load
    from public_investigation import write_receipt
    from social_research import _checkpoint_lock

    folder = round_folder(root, number)
    with _checkpoint_lock(folder / "investigation"):
        basis = review_basis(root, number)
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


def verified_review(root, number, review_id):
    from companion_methods import load

    if not isinstance(review_id, str) or not re.fullmatch(r"RV[1-9][0-9]{0,8}", review_id):
        raise ValueError("Use an existing RV<number> review ID")
    folder = round_folder(root, number)
    receipt = load(folder / f"review-{review_id}.json")
    basis = review_basis(root, number)
    request = {key: receipt[key] for key in ("basis_sha256", "question", "hypothesis", "reviewer_kind")}
    request["rows"] = receipt["judgments"]
    if "investigation" in receipt:
        request["investigation"] = receipt["investigation"]
    expected = {**review_outcome(basis, request), "review_id": review_id, "basis": basis}
    if expected != receipt:
        raise ValueError("Prior review is stale or differs from its validated judgment")
    return expected


def evidence_queue(root, number, review_id):
    """Prepare a qualification queue without modifying canonical study records."""
    from next_research_move import recommend
    from study_fingerprint import canonical_digest

    review = verified_review(root, number, review_id)
    originals = {row["source_ref"]: row for row in review["basis"]["originals"]}
    candidates, excluded = [], []
    for judgment in review["judgments"]:
        ref = judgment["source_ref"]
        if judgment["stance"] not in {"SUPPORTS", "CONTRADICTS"} or not judgment["observed_episode"]:
            excluded.append({"source_ref": ref, "reason": judgment["stance"]})
            continue
        capture = originals[ref].get("snapshot_capture")
        candidates.append({
            "source_ref": ref, "declared_origin_ref": judgment["origin_ref"],
            "reviewed_locator": judgment["locator"], "content_sha256": judgment["content_sha256"],
            "content_basis": ("EXCERPT_MATCHED" if capture is not None else "REVIEWER_ATTESTED"),
            "stance": judgment["stance"], "qualification": "PENDING",
        })
    # Retain all source locators, including conflicting accounts.
    if "observation_selection" in review:
        groups = review["observation_selection"]["groups"]
        by_ref = {ref: index for index, group in enumerate(groups, 1) for ref in group["source_refs"]}
        by_judgment = {row["source_ref"]: row for row in review["judgments"]}
        for candidate in candidates:
            ref = candidate["source_ref"]
            candidate["observation"] = by_judgment[ref]["observation"]
            candidate["observation_group"] = by_ref[ref]
    phase = recommend(root)
    if review["unreviewed_refs"]:
        action = "COMPLETE_CONTEXTUAL_REVIEW"
    elif phase["state"] != "READY" or phase["next_phase"] not in {"B", "C"}:
        action = "FOLLOW_CANONICAL_CONTROLLER"
    elif candidates and phase["next_phase"] == "B":
        action = "REVIEW_DISCOVERY_PROVENANCE"
    elif candidates:
        action = "CHECK_SOURCE_AND_QUALIFY_EPISODES"
    else:
        action = review["next_move"]
    return {
        "contract": "lur-public-evidence-queue-v1", "round": number,
        "review_id": review_id, "review_sha256": canonical_digest(review),
        "reviewer_kind": review["reviewer_kind"], "basis_sha256": review["basis_sha256"],
        "evidence_sha256": review["basis"]["evidence_sha256"],
        "supported_next_action": action, "contextual_next_move": review["next_move"],
        "canonical_next_move": {key: phase[key] for key in ("state", "next_phase", "reason", "blockers", "human_gate")},
        "candidates": candidates, "excluded": excluded,
        **({"investigation": review["investigation"]} if "investigation" in review else {}),
        **({"observation_selection": review["observation_selection"]} if "observation_selection" in review else {}),
        "unreviewed_refs": review["unreviewed_refs"], "unavailable_refs": review["unavailable_refs"],
        "required_qualification_checks": ["Confirm exact original, coverage and permitted use.",
                                           "Record LU1 advancement and LU2 benefit separately.",
                                           "Check common origin, alternatives and contradictory behavior."],
        "evidence_role": "PROVISIONAL_REVIEW_QUEUE", "grade_promotion": False, "decision_authority": "HUMAN",
    }


def continuation_context(root, number, review_id, revised_hypothesis, routes, args):
    """Bind the next bounded round to the exact previous contextual review.

    No semantic judgment or authority is manufactured by this function.
    All prior plan allocations are charged, even for incomplete rounds.
    """
    from companion_methods import load
    from social_research import MAX_CALLS, MAX_HITS
    from study_fingerprint import canonical_digest

    if type(number) is not int or not 2 <= number <= 8:
        raise ValueError("Continuation requires round 2 through 8")
    plans = []
    for index in range(1, number):
        previous = round_folder(root, index)
        saved = load(previous / "plan.json")
        if saved["plan_sha256"] != canonical_digest(saved["plan"]):
            raise ValueError("Prior plan differs from its digest")
        plans.append(saved)
    expected = verified_review(root, number - 1, review_id)
    basis = expected["basis"]
    move = expected["next_move"]
    if move == "REVIEW_REMAINING_ORIGINALS" or ("observation_selection" in expected and expected["unreviewed_refs"]):
        raise ValueError("Finish the original-source review before starting a new round")
    revision = None
    if move == "REASSESS_HYPOTHESIS":
        revision = _text(revised_hypothesis, "revised hypothesis")
        if revision.casefold() == expected["hypothesis"].strip().casefold():
            raise ValueError("A contextual contradiction requires a revised hypothesis")
    elif revised_hypothesis is not None:
        raise ValueError("Declare a revised hypothesis only for reassessment")
    if move == "SEEK_CONTEXTUAL_REFUTATION" and not any(r.purpose == "REFUTATION" for r in routes):
        raise ValueError("The continuation must include an explicit refutation route")
    investigation_binding = {}
    if "observation_selection" in expected:
        investigation = expected.get("investigation")
        if not investigation:
            raise ValueError("Structured reviews require a discriminating investigation before continuing")
        if investigation["route"] != "PUBLIC_SEARCH":
            raise ValueError("This investigation requires permissioned observation, not public search")
        if (investigation["hypothesis"] != (revision or expected["hypothesis"])):
            raise ValueError("Continuation hypothesis differs from the reviewed investigation")
        bound = [route for route in routes if canonical_digest(route.query) == investigation["query_sha256"]]
        if not bound:
            raise ValueError("Continuation must include the exact reviewed public query")
        if move in {"REASSESS_HYPOTHESIS", "SEEK_CONTEXTUAL_REFUTATION"} and not any(
                route.purpose == "REFUTATION" for route in bound):
            raise ValueError("The reviewed discriminating query must be a refutation route")
        investigation_binding = {"investigation_sha256": canonical_digest(investigation)}
    past = {q["query"] for saved in plans for q in saved["plan"]["queries"]}
    if move != "RECOVER_OR_REPLACE_UNAVAILABLE_ORIGINALS" and not any(r.query not in past for r in routes):
        raise ValueError("The continuation must include an untried query")
    used_calls = sum(s["plan"]["search_caps"]["calls"] + s["plan"]["inspection_caps"]["calls"] for s in plans)
    used_results = sum(s["plan"]["search_caps"]["results"] +
                       s["plan"]["inspection_caps"]["calls"] * s["plan"]["inspection_caps"]["results_per_call"]
                       for s in plans)
    next_calls = args.max_calls + 2 * args.inspection_budget
    next_results = args.max_results + 8 * args.inspection_budget
    if used_calls + next_calls > MAX_CALLS or used_results + next_results > MAX_HITS:
        raise ValueError("Cumulative continuation allocations exceed the public study limits")
    return {"contract": "lur-public-continuation-v1", **investigation_binding, "round": number,
            "prior_plan_sha256": plans[-1]["plan_sha256"],
            "prior_review_id": review_id, "prior_review_sha256": canonical_digest(expected),
            "prior_basis_sha256": basis["basis_sha256"], "next_move": move,
            "question_sha256": canonical_digest(expected["question"]),
            "hypothesis_sha256": canonical_digest(revision or expected["hypothesis"]),
            "revised_hypothesis_sha256": canonical_digest(revision) if revision else None,
            "allocated_calls_including_round": used_calls + next_calls,
            "allocated_results_including_round": used_results + next_results,
            "evidence_role": "DISCOVERY_SIGNAL", "decision_authority": "HUMAN"}
