#!/usr/bin/env python3
"""Record equal-budget Lead User comparison runs and blind their adjudication."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
import random
import re
import sys


ARMS = {
    "A": "Conventional Lead User Research",
    "B": "Conventional plus generic AI",
    "C": "Structured behavioral simulation",
    "D": "Integrated adaptive research system",
}
PROSPECTIVE_ARMS = {
    "A": "Human-led best-practice Lead User Method",
    "B": "AI-assisted best-practice Lead User Method",
    "C": "Published v1.8.0",
    "D": "New integrated release",
}
EFFORT_LIMITS = {"operator_seconds": "max_operator_seconds", "model_tokens": "max_model_tokens",
                 "external_calls": "max_external_calls", "cash_usd": "max_cash_usd"}
KINDS = ("nominations", "refutations", "predictions")
LIMITS = ("max_source_opens", "max_words", "max_nominations", "max_refutations")
VERDICTS = {"ACCEPTED", "REJECTED", "DUPLICATE", "UNKNOWN"}
REVIEW_BASES = ("HUMAN", "MODEL")
TRANSFER_CRITERIA = {
    "TRANSFER_NEED": ("independent_recruitment", "comparable_episodes", "shared_need", "transfer_boundary"),
    "TRANSFER_PRINCIPLE": ("structural_mechanism", "target_constraints", "observed_target_behavior"),
    "ANALOG_DISCOVERY": ("unseeded_domain", "structural_correspondence", "novelty", "applicability"),
    "ANALOG_REJECTION": ("structural_disanalogy", "consequential_break_condition"),
}
TRANSFER_VERDICTS = ("PASS", "FAIL", "UNKNOWN")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path, value):
    with path.open("x", encoding="utf-8") as output:
        json.dump(value, output, ensure_ascii=False, indent=2)
        output.write("\n")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def now():
    return datetime.now(timezone.utc)


def timestamp(value):
    result = datetime.fromisoformat(value)
    require(result.utcoffset() == timezone.utc.utcoffset(None), "timestamps must be UTC")
    return result


def valid_id(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", value))


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def unique_rows(rows, key):
    require(isinstance(rows, list), f"{key} rows must be a list")
    by_key = {}
    for row in rows:
        identity = row.get(key) if isinstance(row, dict) else None
        require(valid_id(identity) and identity not in by_key, f"Invalid or repeated {key}")
        by_key[identity] = row
    return by_key


def is_digest(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[a-f0-9]{64}", value))


def finite_nonnegative(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def trial_contract(value):
    """Validate the explicitly versioned prospective arm and budget design."""
    contract = value.get("trial_contract")
    if contract is None:
        return None
    require(value.get("design") == "PROSPECTIVE", "trial contract requires prospective design")
    require(isinstance(contract, dict) and set(contract) == {
        "schema", "protocol_sha256", "allocation_sha256", "execution_basis", "arms"
    } and contract["schema"] == "lur-prospective-comparison-v1", "invalid prospective trial contract")
    require(contract["execution_basis"] in {"SYNTHETIC_FIXTURE", "PROSPECTIVE_HUMAN_RESEARCH"},
            "declare fixture or prospective research basis")
    require(all(is_digest(contract[key]) for key in ("protocol_sha256", "allocation_sha256")),
            "freeze protocol and allocation digests")
    arms = unique_rows(contract["arms"], "arm_id")
    require(set(arms) == set(PROSPECTIVE_ARMS), "declare all prospective arms")
    for identity, row in arms.items():
        require(set(row) == {"arm_id", "method", "runtime", "model", "revision", "configuration_sha256"},
                "unexpected or missing arm configuration field")
        require(row["method"] == PROSPECTIVE_ARMS[identity], "prospective method label mismatch")
        require(all(nonempty(row[key]) for key in ("runtime", "model", "revision")),
                "declare runtime, model and revision")
        require(is_digest(row["configuration_sha256"]), "freeze configuration digest")
        if identity in {"C", "D"}:
            require(bool(re.fullmatch(r"[a-f0-9]{40}", row["revision"])), "pin exact executable commit")
    require(arms["C"]["revision"] != arms["D"]["revision"], "release comparison requires distinct revisions")
    require(len({(arms[i]["runtime"], arms[i]["model"]) for i in "BCD"}) == 1,
            "AI arms require the same runtime and model")
    for key in EFFORT_LIMITS.values():
        amount = value["budgets"].get(key)
        require(finite_nonnegative(amount) and (key == "max_cash_usd" or type(amount) is int),
                "freeze measured effort ceilings")
    return contract


def recorded_effort(value, budgets):
    require(isinstance(value, dict) and set(value) == {
        *EFFORT_LIMITS, "elapsed_seconds", "run_status", "receipt_sha256"
    }, "require a complete independent effort receipt")
    require(value["run_status"] in {"COMPLETED", "ABSTAINED", "FAILED"}, "invalid allocated run status")
    require(is_digest(value["receipt_sha256"]), "bind independently retained effort receipt")
    for field in (*EFFORT_LIMITS, "elapsed_seconds"):
        require(finite_nonnegative(value[field]), "effort measurements must be finite and nonnegative")
    require(type(value["model_tokens"]) is int and type(value["external_calls"]) is int,
            "token and call measurements must be integers")
    # Keep deviations in the allocated sample; never silently drop over-budget runs.
    return {**value, "budget_violations": [key for key, limit in EFFORT_LIMITS.items()
                                           if value[key] > budgets[limit]]}


def transfer_contract(value):
    contract = value.get("transfer_review")
    if contract is None:
        return None
    require(trial_contract(value) is not None, "transfer review requires prospective trial contract")
    require(isinstance(contract, dict) and set(contract) == {"schema", "max_per_kind"}
            and contract["schema"] == "lur-transfer-review-v1", "invalid transfer review contract")
    caps = contract["max_per_kind"]
    require(isinstance(caps, dict) and set(caps) == set(TRANSFER_CRITERIA)
            and all(type(n) is int and 0 <= n <= 10 for n in caps.values())
            and any(caps.values()), "freeze nonempty transfer review claim ceilings")
    return contract


def forecast_targets(value, targets):
    binary = {key: row["binary_event"] for key, row in targets.items() if "binary_event" in row}
    if binary:
        require(trial_contract(value) is not None, "binary forecasts require prospective trial contract")
    for event in binary.values():
        require(isinstance(event, dict) and set(event) == {"window_start", "window_end", "baseline_probability",
                "baseline_definition", "event_rule", "negative_coverage_rule"}, "freeze complete binary event contract")
        require(timestamp(value["frozen_at"]) < timestamp(event["window_start"]) < timestamp(event["window_end"]),
                "invalid forecast observation window")
        require(probability(event["baseline_probability"]) and all(nonempty(event[key]) for key in
                ("baseline_definition", "event_rule", "negative_coverage_rule")), "invalid binary forecast definition")
    return binary


def probability(value):
    return type(value) in (int, float) and finite_nonnegative(value) and value <= 1


def load_case(path):
    value = read_json(path)
    require(isinstance(value, dict) and valid_id(value.get("case_id")), "invalid case ID")
    require(value.get("design") in {"RETROSPECTIVE", "PROSPECTIVE"}, "invalid case design")
    require(nonempty(value.get("decision_question")), "decision question required")
    require(timestamp(value["frozen_at"]) <= now(), "corpus freeze must precede access")
    require("outcomes" not in value, "provide observed outcomes separately after prediction lock")
    budgets = value.get("budgets", {})
    for key in LIMITS:
        amount = budgets.get(key)
        require(type(amount) is int and amount >= 0, f"invalid budget {key}")
    trial_contract(value)
    transfer_contract(value)
    records = unique_rows(value.get("records"), "record_id")
    require(records, "a case must contain at least one frozen record")
    for record in records.values():
        require(nonempty(record.get("title")), "record title required")
        require(type(record.get("words")) is int and record["words"] >= 0, "invalid word count")
        require(nonempty(record.get("path")), "record path required")
        require(
            isinstance(record.get("sha256"), str) and re.fullmatch(r"[a-f0-9]{64}", record["sha256"]),
            "invalid record SHA-256",
        )
    targets = unique_rows(value.get("outcome_targets", []), "outcome_id")
    for row in targets.values():
        require(nonempty(row.get("description")), "outcome description required")
    forecast_targets(value, targets)
    return value, records, targets


def source_text(root, record):
    path = (root / record["path"]).resolve()
    require(path.is_relative_to(root), "record path escapes its manifest directory")
    data = path.read_bytes()
    require(sha(data) == record["sha256"], f"source checksum mismatch: {path.name}")
    content = data.decode("utf-8")
    require(len(content.split()) == record["words"], f"source word count mismatch: {path.name}")
    return content


def public_case(value, records, targets):
    result = {
        "case_id": value["case_id"],
        "design": value["design"],
        "frozen_at": value["frozen_at"],
        "case_sha256": fingerprint(value),
        "decision_question": value["decision_question"],
        "budgets": value["budgets"],
        "records": [
            {key: row[key] for key in ("record_id", "title", "words")}
            for row in records.values()
        ],
        "outcome_targets": [
            {key: row[key] for key in ("outcome_id", "description", "binary_event") if key in row}
            for row in targets.values()
        ],
    }
    if value.get("transfer_review") is not None:
        result["transfer_review"] = value["transfer_review"]
    return result


@contextmanager
def guarded_logs(logs):
    logs.mkdir(parents=True, exist_ok=True)
    with (logs / ".guard").open("a", encoding="utf-8") as guard:
        fcntl.flock(guard, fcntl.LOCK_EX)
        require(not (logs / "locked.json").exists(), "source access and submissions are locked")
        yield


def freeze(path, value, records, logs):
    require(not any(logs.glob("*.jsonl")), "freeze must precede source access")
    for row in records.values():
        source_text(path.resolve().parent, row)
    receipt = {"case_sha256": fingerprint(value), "recorded_at": now().isoformat()}
    save_json(logs / "freeze.json", receipt)
    return receipt


def freeze_time(value, logs):
    receipt_file = logs / "freeze.json"
    declared = timestamp(value["frozen_at"])
    if not receipt_file.exists():
        require(value["design"] != "PROSPECTIVE", "freeze command required before prospective access or lock")
        return declared
    receipt = read_json(receipt_file)
    recorded = timestamp(receipt["recorded_at"])
    require(receipt["case_sha256"] == fingerprint(value) and declared <= recorded <= now(),
            "freeze receipt disagrees with the frozen case")
    return recorded


def read_access(log_file, value, records, arm, frozen_at):
    events = [json.loads(line) for line in log_file if line.strip()]
    words_read = 0
    previous = frozen_at
    case_sha = fingerprint(value)
    opened = set()
    for event in events:
        record = records.get(event.get("record_id"))
        require(record, "access log contains a record outside the frozen corpus")
        when = timestamp(event["at"])
        require(previous <= when <= now(), "access log has an invalid or nonchronological time")
        previous = when
        require(
            event.get("case_sha256") == case_sha and event.get("arm_id") == arm
            and event.get("source_sha256") == record["sha256"]
            and event.get("words") == record["words"],
            "access log disagrees with the frozen corpus or arm",
        )
        expected_act = "SOURCE_REOPEN" if event["record_id"] in opened else "SOURCE_OPEN"
        require(event.get("act") == expected_act, "access log has an invalid source action")
        opened.add(event["record_id"])
        words_read += record["words"]
    require(len(events) <= value["budgets"]["max_source_opens"], "source-open budget exceeded")
    require(words_read <= value["budgets"]["max_words"], "source-word budget exceeded")
    return events, words_read


def open_record(path, value, records, logs, arm, record_id):
    require(record_id in records, "record is outside the frozen corpus")
    frozen_at = freeze_time(value, logs)
    with (logs / f"{arm}.jsonl").open("a+", encoding="utf-8") as log_file:
        log_file.seek(0)
        events, words = read_access(log_file, value, records, arm, frozen_at)
        require(len(events) < value["budgets"]["max_source_opens"], "source-open budget exhausted")
        row = records[record_id]
        require(words + row["words"] <= value["budgets"]["max_words"], "source-word budget exhausted")
        body = source_text(path.resolve().parent, row)
        previously_opened = any(event["record_id"] == record_id for event in events)
        log_file.write(json.dumps({
            "case_sha256": fingerprint(value),
            "arm_id": arm,
            "at": now().isoformat(),
            "record_id": record_id,
            "source_sha256": row["sha256"],
            "act": "SOURCE_REOPEN" if previously_opened else "SOURCE_OPEN",
            "words": row["words"],
        }) + "\n")
        log_file.flush()
    return body


def lock_case(path, value, records, targets, logs, submissions, output, seed):
    frozen_at = freeze_time(value, logs)
    for row in records.values():
        source_text(path.resolve().parent, row)
    contract = trial_contract(value)
    transfer = transfer_contract(value)
    binary = forecast_targets(value, targets)
    by_arm = unique_rows(submissions, "arm_id")
    require(set(by_arm) == set(ARMS), "submit exactly one run for each arm A–D")
    locked_arms = {}
    packet_rows, transfer_rows = [], []
    rng = random.Random(seed) if seed is not None else random.SystemRandom()
    blind_groups = list("WXYZ")
    rng.shuffle(blind_groups)
    for arm, group in zip(ARMS, blind_groups, strict=True):
        row = by_arm[arm]
        allowed = {"arm_id", *KINDS} | ({"effort"} if contract else set())
        if transfer:
            allowed.add("transfer_claims")
        require(set(row) <= allowed, f"{arm} has unexpected submission fields")
        access = logs / f"{arm}.jsonl"
        events, words = [], 0
        if access.is_file():
            with access.open(encoding="utf-8") as log_file:
                events, words = read_access(log_file, value, records, arm, frozen_at)
        opened = {event["record_id"] for event in events}
        locked_arms[arm] = {
            "group": group, "access": events, "charged_opens": len(events),
            "unique_sources": len(opened), "charged_words": words,
        }
        if contract:
            locked_arms[arm]["effort"] = recorded_effort(row.get("effort"), value["budgets"])
        if transfer:
            claims = row.get("transfer_claims")
            require(isinstance(claims, list), "each arm must explicitly submit transfer claims or an empty list")
            counts = dict.fromkeys(TRANSFER_CRITERIA, 0)
            seen = set()
            for claim in claims:
                require(isinstance(claim, dict) and set(claim) == {"kind", "claim", "record_ids"}
                        and claim["kind"] in TRANSFER_CRITERIA and nonempty(claim["claim"]),
                        "invalid transfer claim")
                kind = claim["kind"]
                counts[kind] += 1
                require(counts[kind] <= transfer["max_per_kind"][kind], "transfer claim ceiling exceeded")
                key = (kind, " ".join(claim["claim"].casefold().split()))
                require(key not in seen, "repeated transfer claim")
                seen.add(key)
                refs = claim["record_ids"]
                require(isinstance(refs, list) and refs and
                        all(valid_id(ref) and ref in opened for ref in refs)
                        and len(refs) == len(set(refs)),
                        "transfer claim must cite distinct opened sources")
                transfer_rows.append({"group": group, **claim})
        predicted_targets = set()
        for kind in KINDS:
            claims = row.get(kind, [])
            require(isinstance(claims, list), f"{arm} requires a {kind} list")
            if kind != "predictions":
                require(len(claims) <= value["budgets"][f"max_{kind}"], f"{arm} {kind} budget exceeded")
            for claim in claims:
                require(isinstance(claim, dict) and nonempty(claim.get("claim")), f"empty {kind} claim")
                item = {"group": group, "kind": kind, "claim": claim["claim"]}
                if kind == "predictions":
                    target = claim.get("outcome_id")
                    require(valid_id(target) and target in targets, "prediction needs a frozen outcome target")
                    require(target not in predicted_targets, "each arm can submit one prediction per outcome target")
                    predicted_targets.add(target)
                    item["outcome_id"] = target
                    if target in binary:
                        require("probability" in claim, "submit probability or explicit null abstention")
                        p = claim["probability"]
                        require(p is None or probability(p), "invalid event probability")
                        item["probability"] = p
                    else:
                        require("probability" not in claim, "numeric predictions require a binary event contract")
                else:
                    refs = claim.get("record_ids")
                    require(
                        isinstance(refs, list) and refs and all(valid_id(ref) and ref in opened for ref in refs),
                        f"{arm} {kind} must cite only sources it opened",
                    )
                    require(len(refs) == len(set(refs)), "repeated citation in a claim")
                    item["record_ids"] = refs
                    if kind == "nominations":
                        require(all(nonempty(claim.get(key)) for key in ("lu1", "lu2")), "both LU criteria required")
                        item.update(lu1=claim["lu1"], lu2=claim["lu2"])
                packet_rows.append(item)
        require(set(binary) <= predicted_targets, "every arm must submit each binary forecast or abstain")
    rng.shuffle(packet_rows)
    for index, item in enumerate(packet_rows, 1):
        item["claim_id"] = f"Q{index:03d}"
    value_lock = {
        "case_sha256": fingerprint(value),
        "case_id": value["case_id"],
        "design": value["design"],
        "frozen_at": frozen_at.isoformat(),
        "locked_at": now().isoformat(),
        "arms": locked_arms,
        "public_case": public_case(value, records, targets),
        "claims": packet_rows,
    }
    require(all(timestamp(value_lock["locked_at"]) < timestamp(event["window_start"]) for event in binary.values()),
            "binary forecast lock must precede every observation window")
    if contract:
        value_lock["trial_contract"] = contract
    if transfer:
        rng.shuffle(transfer_rows)
        for index, item in enumerate(transfer_rows, 1):
            item["claim_id"] = f"T{index:03d}"
        value_lock["transfer_claims"] = transfer_rows
    packet = {
        "case": value_lock["public_case"],
        "lock_sha256": fingerprint(value_lock),
        "claims": [row for row in packet_rows if row["kind"] != "predictions"],
    }
    output.mkdir(parents=True)
    save_json(output / "private-lock.json", value_lock)
    save_json(output / "review.json", packet)
    if transfer:
        save_json(output / "transfer-review.json", transfer_packet(value_lock))
    save_json(logs / "locked.json", {"lock_sha256": packet["lock_sha256"]})


def reveal(value, targets, lock, outcomes_path):
    require(lock.get("case_sha256") == fingerprint(value), "lock belongs to a different corpus version")
    locked_at = timestamp(lock["locked_at"])
    require(timestamp(value["frozen_at"]) <= timestamp(lock["frozen_at"]) <= locked_at <= now(),
            "invalid lock time")
    outcomes = unique_rows(read_json(outcomes_path) if outcomes_path else [], "outcome_id")
    require(set(outcomes) <= set(targets), "outcome was not declared before prediction lock")
    verified = []
    for key, row in outcomes.items():
        require(row.get("evidence_basis") == "OBSERVED", "outcomes require observed evidence")
        require(nonempty(row.get("citation")), "outcome requires an inspectable citation")
        observed_at = timestamp(row["observed_at"])
        require(observed_at <= now(), "future outcomes cannot be recorded as observed")
        if value["design"] == "PROSPECTIVE":
            require(observed_at > locked_at, "prospective outcome must follow prediction lock")
        content = source_text(outcomes_path.resolve().parent, row)
        verified.append({
            "outcome_id": key, "observed_at": row["observed_at"], "citation": row["citation"],
            "sha256": row["sha256"], "evidence_basis": "OBSERVED", "record_text": content,
        })
    return {
        "case_id": value["case_id"],
        "design": value["design"],
        "lock_sha256": fingerprint(lock),
        "predictions": [row for row in lock["claims"] if row["kind"] == "predictions"],
        "observed_outcomes": verified,
        "pending_outcome_ids": sorted(set(targets) - outcomes.keys()),
    }


def review_counts(lock, packet, reviews):
    require(packet.get("lock_sha256") == fingerprint(lock), "review packet does not match private lock")
    scoreable = {row["claim_id"]: row for row in lock["claims"] if row["kind"] != "predictions"}
    require(packet["claims"] == list(scoreable.values()), "blinded packet differs from locked claims")
    require(packet["case"] == lock["public_case"], "review packet has a different frozen corpus")
    assessors = unique_rows(reviews, "reviewer_id")
    accepted_by = {basis: [] for basis in REVIEW_BASES}
    contract = lock.get("trial_contract")
    trial_humans = {"PRIMARY": [], "TIE_BREAKER": []}
    for reviewer in assessors.values():
        basis = reviewer.get("reviewer_kind")
        require(basis in REVIEW_BASES, "reviewer_kind must be HUMAN or MODEL")
        require(reviewer.get("lock_sha256") == fingerprint(lock), "review belongs to a different lock")
        judgments = unique_rows(reviewer.get("judgments"), "claim_id")
        require(judgments.keys() == scoreable.keys(), "review must cover every blinded claim exactly once")
        for identity, judgment in judgments.items():
            verdict = judgment.get("verdict")
            require(verdict in VERDICTS and nonempty(judgment.get("reason")), "invalid review verdict or reason")
            duplicate = judgment.get("duplicate_of")
            if verdict == "DUPLICATE":
                other = scoreable.get(duplicate, {})
                claim = scoreable[identity]
                require(
                    claim["kind"] == other.get("kind") == "nominations"
                    and duplicate != identity and claim["group"] == other["group"]
                    and judgments[duplicate].get("verdict") == "ACCEPTED",
                    "duplicate must identify an accepted nomination in the same blind group",
                )
            else:
                require(duplicate is None, "duplicate_of is only valid for DUPLICATE")
        accepted_by[basis].append(judgments)
        if contract and basis == "HUMAN":
            role = reviewer.get("review_role")
            require(role in trial_humans, "declare primary or independent tie-break reviewer")
            require(is_digest(reviewer.get("independence_receipt_sha256")),
                    "bind custodian-held reviewer independence attestation")
            trial_humans[role].append(judgments)
    results = {}
    for basis, ratings in accepted_by.items():
        counts = {}
        for arm, run in lock["arms"].items():
            counts[arm] = {}
            for kind in ("nominations", "refutations"):
                relevant = [row for row in scoreable.values() if row["group"] == run["group"] and row["kind"] == kind]
                verdicts = [set(each[row["claim_id"]]["verdict"] for each in ratings) for row in relevant]
                counts[arm][kind] = {
                    "submitted": len(relevant),
                    "unanimously_accepted": sum(status == {"ACCEPTED"} for status in verdicts) if len(ratings) >= 2 else None,
                    "disagreements": sum(len(status) > 1 for status in verdicts) if len(ratings) >= 2 else None,
                }
        results[basis] = {"reviewers": len(ratings), "arms": counts}
    report = {
        "case_id": lock["case_id"], "design": lock["design"], "lock_sha256": fingerprint(lock),
        "arms": {
            arm: {"method": ARMS[arm], **{key: run[key] for key in ("charged_opens", "unique_sources", "charged_words")}}
            for arm, run in lock["arms"].items()
        },
        "adjudication": results,
        "predictions_locked": sum(row["kind"] == "predictions" for row in lock["claims"]),
    }
    if contract:
        require(len(trial_humans["PRIMARY"]) <= 2 and len(trial_humans["TIE_BREAKER"]) <= 1,
                "prospective trial requires two primary reviewers and at most one tie-breaker")
        require(not trial_humans["TIE_BREAKER"] or len(trial_humans["PRIMARY"]) == 2,
                "tie-breaker requires both primary reviews")
        methods = {row["arm_id"]: row for row in contract["arms"]}
        for arm, row in report["arms"].items():
            row["method"] = methods[arm]["method"]
            row["effort"] = lock["arms"][arm]["effort"]
        report["trial_adjudication"] = prospective_adjudication(lock, scoreable, trial_humans)
        report["trial_contract"] = contract
        report["case_sha256"] = lock["case_sha256"]
        report["scientific_acceptance"] = "NOT_ESTABLISHED_BY_CASE_SCORE"
    return report


def prospective_adjudication(lock, scoreable, humans):
    """Keep unknown and unresolved judgments distinct; never infer missing labels."""
    primary = humans["PRIMARY"]
    tie = humans["TIE_BREAKER"]
    if len(primary) != 2:
        return {"status": "AWAITING_INDEPENDENT_PRIMARY_REVIEWS", "arms": None,
                "primary_review_count": len(primary), "tie_breaker_count": len(tie)}
    final = {}
    disagreements = 0

    def choice(judgment):
        return judgment["verdict"], judgment.get("duplicate_of")

    for identity in scoreable:
        first, second = (choice(review[identity]) for review in primary)
        if first == second:
            final[identity] = first
        else:
            disagreements += 1
            if tie:
                third = choice(tie[0][identity])
                final[identity] = third if third in (first, second) else ("UNRESOLVED", None)
            else:
                final[identity] = ("UNRESOLVED", None)
    # A duplicate cannot be resolved against a nomination that is itself
    # rejected, unknown or unresolved under the final cross-review judgment.
    for identity, (verdict, duplicate) in list(final.items()):
        if verdict == "DUPLICATE" and final.get(duplicate, (None,))[0] != "ACCEPTED":
            final[identity] = ("UNRESOLVED", None)
    arms = {}
    for arm, run in lock["arms"].items():
        arms[arm] = {}
        for kind in ("nominations", "refutations"):
            claims = [identity for identity, row in scoreable.items()
                      if row["group"] == run["group"] and row["kind"] == kind]
            counts = {verdict.lower(): sum(final[identity][0] == verdict for identity in claims)
                      for verdict in (*sorted(VERDICTS), "UNRESOLVED")}
            arms[arm][kind] = {"submitted": len(claims), **counts}
    unresolved = sum(verdict == "UNRESOLVED" for verdict, _ in final.values())
    return {"status": "UNRESOLVED" if unresolved else "ADJUDICATED",
            "primary_review_count": len(primary), "tie_breaker_count": len(tie),
            "primary_disagreements": disagreements, "unresolved": unresolved, "arms": arms,
            "limitation": "Reviewer independence and evidence correctness require external verification."}


def transfer_packet(lock):
    require("transfer_claims" in lock and "transfer_review" in lock["public_case"]
            and lock.get("trial_contract"), "lock has no transfer review")
    return {"case": lock["public_case"], "lock_sha256": fingerprint(lock),
            "rubric": {kind: list(criteria) for kind, criteria in TRANSFER_CRITERIA.items()},
            "claims": lock["transfer_claims"]}


def score_transfer(lock, packet, reviews):
    require(packet == transfer_packet(lock), "transfer packet differs from locked claims or rubric")
    claims = unique_rows(packet["claims"], "claim_id")
    reviewers = unique_rows(reviews, "reviewer_id")
    humans = {"PRIMARY": [], "TIE_BREAKER": []}
    model_count = 0
    attestations = set()
    for reviewer in reviewers.values():
        require(reviewer.get("lock_sha256") == packet["lock_sha256"], "review belongs to a different lock")
        require(reviewer.get("reviewer_kind") in REVIEW_BASES, "invalid reviewer kind")
        ratings = unique_rows(reviewer["judgments"], "claim_id")
        require(ratings.keys() == claims.keys(), "review must cover every transfer claim")
        for identity, rating in ratings.items():
            criteria = rating.get("criteria")
            require(isinstance(criteria, dict) and set(criteria) == set(TRANSFER_CRITERIA[claims[identity]["kind"]]),
                    "review must cover every criterion")
            for judgment in criteria.values():
                require(isinstance(judgment, dict) and set(judgment) == {"verdict", "reason", "locator"}
                        and judgment["verdict"] in TRANSFER_VERDICTS
                        and nonempty(judgment["reason"]) and nonempty(judgment["locator"]),
                        "criterion requires a verdict, reason and evidence locator")
        if reviewer["reviewer_kind"] == "MODEL":
            model_count += 1
            continue
        role = reviewer.get("review_role")
        attestation = reviewer.get("independence_receipt_sha256")
        require(role in humans and is_digest(attestation) and attestation not in attestations,
                "distinct custodian-held reviewer independence receipts required")
        attestations.add(attestation)
        humans[role].append(ratings)
    primary, tie = humans["PRIMARY"], humans["TIE_BREAKER"]
    require(len(primary) <= 2 and len(tie) <= 1 and (not tie or len(primary) == 2),
            "require two primary reviews before one independent tie-breaker")
    report = {"scientific_acceptance": "NOT_ESTABLISHED", "execution_basis": lock["trial_contract"]["execution_basis"],
              "lock_sha256": packet["lock_sha256"], "primary_review_count": len(primary),
              "tie_breaker_count": len(tie), "model_review_count": model_count,
              "limit": "Descriptive secondary judgments only; no claim of independence, generalization or efficacy."}
    if len(primary) != 2:
        return {**report, "status": "AWAITING_INDEPENDENT_PRIMARY_REVIEWS", "arms": None}
    final = {}
    disagreements = unresolved = 0
    for identity, claim in claims.items():
        final[identity] = {}
        for criterion in TRANSFER_CRITERIA[claim["kind"]]:
            first, second = (review[identity]["criteria"][criterion]["verdict"] for review in primary)
            if first == second:
                verdict = first
            else:
                disagreements += 1
                third = tie[0][identity]["criteria"][criterion]["verdict"] if tie else None
                verdict = third if third in (first, second) else "UNRESOLVED"
            final[identity][criterion] = verdict
            unresolved += verdict == "UNRESOLVED"
    arms = {}
    for arm, run in lock["arms"].items():
        effort = run["effort"]
        kinds = {}
        for kind, criteria in TRANSFER_CRITERIA.items():
            selected = [final[i] for i, claim in claims.items() if claim["group"] == run["group"] and claim["kind"] == kind]
            kinds[kind] = {"submitted": len(selected),
                           "all_criteria_pass": sum(all(v == "PASS" for v in row.values()) for row in selected),
                           "criteria": {criterion: {verdict.lower(): sum(row[criterion] == verdict for row in selected)
                                                    for verdict in (*TRANSFER_VERDICTS, "UNRESOLVED")}
                                        for criterion in criteria}}
        arms[arm] = {"run_status": effort["run_status"], "budget_violations": effort["budget_violations"], "kinds": kinds}
    return {**report, "status": "UNRESOLVED" if unresolved else "ADJUDICATED_DESCRIPTIVE",
            "primary_disagreements": disagreements, "unresolved_criteria": unresolved, "arms": arms}


def forecast_packet(value, targets, lock, outcomes_path):
    binary = forecast_targets(value, targets)
    require(binary, "case has no frozen binary events")
    revealed = reveal(value, targets, lock, outcomes_path)
    require(all(timestamp(lock["locked_at"]) < timestamp(event["window_start"]) for event in binary.values()),
            "forecast lock must precede every observation window")
    observed = []
    for row in revealed["observed_outcomes"]:
        key = row["outcome_id"]
        if key not in binary:
            continue
        require(timestamp(row["observed_at"]) >= timestamp(binary[key]["window_end"]),
                "binary outcome assessment requires the completed observation window")
        observed.append(row)
    definitions = [{"outcome_id": key, **{k: event[k] for k in
                    ("event_rule", "negative_coverage_rule", "window_start", "window_end")}}
                   for key, event in sorted(binary.items())]
    body = {"schema":"lur-binary-outcomes-v1", "lock_sha256": fingerprint(lock),
            "targets": definitions, "observations": sorted(observed, key=lambda row: row["outcome_id"])}
    return {**body, "packet_sha256": fingerprint(body)}


def score_forecasts(value, targets, lock, outcomes_path, packet, reviews):
    require(packet == forecast_packet(value, targets, lock, outcomes_path),
            "outcome review packet differs from current locked sources")
    binary = forecast_targets(value, targets)
    observed = {row["outcome_id"] for row in packet["observations"]}
    reviewers = unique_rows(reviews, "reviewer_id")
    primaries, ties, attestations = [], [], set()
    for reviewer in reviewers.values():
        require(reviewer.get("reviewer_kind") == "HUMAN" and reviewer.get("packet_sha256") == packet["packet_sha256"],
                "binary outcomes require human review of the exact packet")
        attestation = reviewer.get("independence_receipt_sha256")
        require(is_digest(attestation) and attestation not in attestations, "distinct reviewer independence receipts required")
        attestations.add(attestation)
        role = reviewer.get("review_role")
        require(role in ("PRIMARY", "TIE_BREAKER"), "invalid outcome reviewer role")
        ratings = unique_rows(reviewer["judgments"], "outcome_id")
        require(set(ratings) == observed, "review every observed outcome")
        for judgment in ratings.values():
            require(judgment.get("verdict") in ("EVENT", "NO_EVENT", "UNKNOWN")
                    and nonempty(judgment.get("reason")) and nonempty(judgment.get("locator")),
                    "outcome review requires verdict, reason and source locator")
        (primaries if role == "PRIMARY" else ties).append(ratings)
    require(len(primaries) <= 2 and len(ties) <= 1 and (not ties or len(primaries) == 2),
            "require two primary reviews before one tie-breaker")
    outcomes = {}
    for key in sorted(binary):
        status = "AWAITING_OBSERVATION"
        if key in observed:
            status = "AWAITING_PRIMARY_REVIEWS"
            if len(primaries) == 2:
                a, b = (ratings[key]["verdict"] for ratings in primaries)
                third = ties[0][key]["verdict"] if ties else None
                status = a if a == b else third if third in (a,b) else "UNRESOLVED"
        outcomes[key] = status
    require(set(lock["arms"]) == set(ARMS), "locked arm roster differs")
    groups = {run["group"]: arm for arm, run in lock["arms"].items()}
    require(len(groups) == len(ARMS), "duplicate blind group")
    predictions = {arm: {} for arm in lock["arms"]}
    for claim in lock["claims"]:
        if claim["kind"] != "predictions" or claim["outcome_id"] not in binary:
            continue
        arm, key = groups[claim["group"]], claim["outcome_id"]
        p = claim["probability"]
        require(key not in predictions[arm] and (p is None or probability(p)), "invalid locked binary prediction")
        predictions[arm][key] = p
    require(all(set(rows) == set(binary) for rows in predictions.values()), "incomplete locked forecast roster")
    resolved = {key: int(status == "EVENT") for key, status in outcomes.items() if status in ("EVENT","NO_EVENT")}
    completed = {arm for arm, run in lock["arms"].items() if run["effort"]["run_status"] == "COMPLETED"}
    matched = [key for key in sorted(resolved) if completed == set(predictions)
               and all(rows[key] is not None for rows in predictions.values())]
    arms = {}
    for arm, rows in predictions.items():
        eligible = [key for key in sorted(resolved) if arm in completed and rows[key] is not None]
        losses = [(rows[k]-resolved[k])**2 for k in eligible]
        baseline = [(binary[k]["baseline_probability"]-resolved[k])**2 for k in eligible]
        arms[arm] = {"submitted": len(rows), "abstained": sum(p is None for p in rows.values()),
                     "run_status": lock["arms"][arm]["effort"]["run_status"],
                     "budget_violations": lock["arms"][arm]["effort"]["budget_violations"],
                     "scored_n": len(eligible), "brier": mean(losses) if losses else None,
                     "matched_baseline_brier": mean(baseline) if baseline else None,
                     "paired_gain": mean(b-a for a,b in zip(losses, baseline)) if losses else None,
                     "common_roster_brier": mean((rows[k]-resolved[k])**2 for k in matched) if matched else None}
    return {"status":"DESCRIPTIVE_ONLY", "scientific_acceptance":"NOT_ESTABLISHED",
            "execution_basis":lock["trial_contract"]["execution_basis"], "lock_sha256":fingerprint(lock),
            "outcomes":outcomes, "planned_n":len(binary), "resolved_n":len(resolved),
            "all_arm_matched_n":len(matched), "arms":arms,
            "common_baseline_brier":mean((binary[k]["baseline_probability"]-resolved[k])**2 for k in matched) if matched else None,
            "limit":"No population inference or custody verification. Missing, unknown, abstained and failed runs are retained; complete-case losses may be selective. Independent source and reviewer verification required."}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    for action in ("catalog", "freeze", "open", "lock", "reveal", "forecast-packet", "score-forecasts"):
        command = subparsers.add_parser(action)
        command.add_argument("--case", type=Path, required=True)
        if action in {"freeze", "open", "lock"}:
            command.add_argument("--logs", type=Path, required=True)
        if action == "open":
            command.add_argument("--arm", choices=ARMS, required=True)
            command.add_argument("--record", required=True)
        if action == "lock":
            command.add_argument("--submissions", type=Path, required=True)
            command.add_argument("--out", type=Path, required=True)
            command.add_argument("--seed", type=int)
        if action in ("reveal", "forecast-packet", "score-forecasts"):
            command.add_argument("--lock", type=Path, required=True)
            command.add_argument("--outcomes", type=Path)
        if action == "score-forecasts":
            command.add_argument("--packet", type=Path, required=True)
            command.add_argument("--reviews", type=Path, required=True)
    score = subparsers.add_parser("score")
    score.add_argument("--lock", type=Path)
    score.add_argument("--packet", type=Path)
    score.add_argument("--reviews", type=Path)
    score.add_argument("--receipt", type=Path, help="Replay saved lock and review inputs in a single file")
    transfer = subparsers.add_parser("score-transfer")
    transfer.add_argument("--lock", type=Path, required=True)
    transfer.add_argument("--packet", type=Path, required=True)
    transfer.add_argument("--reviews", type=Path, required=True)
    return parser, parser.parse_args()


def main():
    parser, args = parse_args()
    try:
        if args.action == "score-transfer":
            result = score_transfer(read_json(args.lock), read_json(args.packet), read_json(args.reviews))
        elif args.action == "score":
            if args.receipt:
                require(not any((args.lock, args.packet, args.reviews)), "receipt cannot be combined with separate score inputs")
                receipt = read_json(args.receipt)
                lock = receipt["lock"]
                packet = {"case": lock["public_case"], "lock_sha256": fingerprint(lock),
                          "claims": [row for row in lock["claims"] if row["kind"] != "predictions"]}
                result = review_counts(lock, packet, receipt["reviews"])
            else:
                require(all((args.lock, args.packet, args.reviews)), "provide a receipt or all three separate score inputs")
                result = review_counts(read_json(args.lock), read_json(args.packet), read_json(args.reviews))
        else:
            value, records, targets = load_case(args.case)
            if args.action == "catalog":
                result = public_case(value, records, targets)
            elif args.action == "freeze":
                with guarded_logs(args.logs):
                    result = freeze(args.case, value, records, args.logs)
            elif args.action == "open":
                with guarded_logs(args.logs):
                    body = open_record(args.case, value, records, args.logs, args.arm, args.record)
                sys.stdout.write(body)
                return
            elif args.action == "lock":
                with guarded_logs(args.logs):
                    lock_case(args.case, value, records, targets, args.logs, read_json(args.submissions), args.out, args.seed)
                return
            elif args.action == "forecast-packet":
                result = forecast_packet(value, targets, read_json(args.lock), args.outcomes)
            elif args.action == "score-forecasts":
                result = score_forecasts(value, targets, read_json(args.lock), args.outcomes,
                                         read_json(args.packet), read_json(args.reviews))
            else:
                result = reveal(value, targets, read_json(args.lock), args.outcomes)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
