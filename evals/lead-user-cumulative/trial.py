#!/usr/bin/env python3
"""Allocate a registered matched-block trial and score its frozen adjudication."""

import argparse
import hashlib
import hmac
from itertools import permutations, product
import json
import os
from pathlib import Path
import random

from trial_outcomes import evaluate_outcomes, holm, validate_rules

ARMS = ("A", "B", "C")
ASSIGNMENTS = tuple(permutations(ARMS))
DESIGNS = {"software-v1": (ARMS, "C", "A", (("B", "A"), ("C", "B"))),
           "expert-v2": (("A", "B", "C", "D"), "D", "A",
                         (("B", "A"), ("C", "B"), ("D", "C"), ("D", "B")))}


def design(value):
    name = value.get("design", "software-v1")
    if name not in DESIGNS:
        raise ValueError("unknown registered trial design")
    return DESIGNS[name]


def registration(value):
    arms, _, _, _ = design(value)
    blocks = value["blocks"]
    margin = value["minimum_worthwhile_difference"]
    if (not isinstance(value["registration_receipt"], str) or not value["registration_receipt"].strip()
            or type(margin) not in (int, float) or not 0 < margin <= 1):
        raise ValueError("the sealed registration must specify a positive minimum worthwhile difference")
    if type(value["permutation_draws"]) is not int or not 1 <= value["permutation_draws"] <= 100000:
        raise ValueError("specify a bounded number of Monte Carlo permutations")
    if (not isinstance(blocks, list) or not blocks or type(value["registered_block_count"]) is not int
            or len(blocks) != value["registered_block_count"]):
        raise ValueError("expected the declared nonempty block roster")
    if type(value["analysis_seed"]) is not int:
        raise ValueError("analysis seed must be an integer")
    if "acceptance" in value:
        if value.get("design") != "expert-v2":
            raise ValueError("extended registered outcomes require expert-v2")
        validate_rules(value["acceptance"])
    names, operators = set(), set()
    for block in blocks:
        if (block["id"] in names or not block["domain"] or len(block["slots"]) != len(arms)
                or len(set(block["slots"])) != len(arms) or not all(isinstance(slot, str) and slot for slot in block["slots"])):
            raise ValueError("each distinct block needs a domain and independent operator slots for all arms")
        if (not isinstance(block["id"], str) or not block["id"].strip()
                or not isinstance(block["domain"], str) or not block["domain"].strip()):
            raise ValueError("block ID and domain must be nonempty strings")
        if "acceptance" in value and operators.intersection(block["slots"]):
            raise ValueError("registered extended analysis requires distinct operator slots across blocks")
        names.add(block["id"])
        operators.update(block["slots"])
    return blocks


def allocate(value, secret):
    blocks = registration(value)
    labels, _, _, _ = design(value)
    assignments = tuple(permutations(labels))
    if len(secret) < 32:
        raise ValueError("custodian secret must be at least 32 bytes")
    private, blind = [], []
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    registration_hash = hashlib.sha256(encoded).hexdigest()
    for block in blocks:
        message = (registration_hash + "/" + block["id"]).encode()
        seed = int.from_bytes(hmac.digest(secret, b"allocation/" + message, "sha256"), "big")
        arms = random.Random(seed).choice(assignments)
        for slot, arm in zip(block["slots"], arms, strict=True):
            token = hmac.new(secret, b"blind/" + message + b"/" + slot.encode(), "sha256").hexdigest()[:32]
            private.append({"blind_id": token, "block": block["id"], "domain": block["domain"], "slot": slot, "arm": arm})
            blind.append({"blind_id": token})
    return {"registration_sha256": registration_hash, "private_assignment": private}, sorted(blind, key=lambda x: x["blind_id"])


def analyze(value, roster, judgments, *, secret=None, outcomes=None):
    registered = registration(value)
    arms, treatment, control, secondary = design(value)
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    if roster["registration_sha256"] != hashlib.sha256(encoded).hexdigest():
        raise ValueError("allocation does not match the sealed registration")
    verified = secret is not None
    if verified and roster != allocate(value, secret)[0]:
        raise ValueError("assignment does not match the sequestered allocation seed")
    if "acceptance" in value and (not verified or outcomes is None):
        raise ValueError("registered analysis requires private allocation verification and sealed outcomes")
    if outcomes is not None and "acceptance" not in value:
        raise ValueError("register analysis limits before evaluating additional outcomes")
    ratings = {row["blind_id"]: row for row in judgments}
    if len(ratings) != len(judgments):
        raise ValueError("duplicate final adjudication")
    slots = {block["id"]: set(block["slots"]) for block in registered}
    domains = {block["id"]: block["domain"] for block in registered}
    by_block = {block["id"]: {} for block in registered}
    recorded_slots = {block["id"]: set() for block in registered}
    recorded_ids = set()
    missing, counts = dict.fromkeys(arms, 0), dict.fromkeys(arms, 0)
    for row in roster["private_assignment"]:
        blind_id, block, slot, arm = (row[key] for key in ("blind_id", "block", "slot", "arm"))
        if (block not in slots or slot not in slots[block] or slot in recorded_slots[block] or arm not in arms
                or arm in by_block[block] or blind_id in recorded_ids or row["domain"] != domains[block]):
            raise ValueError("allocation does not contain one registered operator per arm per block")
        recorded_ids.add(blind_id)
        recorded_slots[block].add(slot)
        item = ratings.get(blind_id, {})
        verdict = item.get("decision_usefulness", "MISSING")
        if verdict not in {"PASS", "FAIL", "UNASSESSABLE", "MISSING"}:
            raise ValueError("record PASS, FAIL, UNASSESSABLE, or MISSING")
        if verdict in {"PASS", "FAIL"} and not item.get("decisive_locator"):
            raise ValueError("adjudication requires a decisive locator")
        success = int(verdict == "PASS")
        if verdict in {"UNASSESSABLE", "MISSING"}:
            missing[arm] += 1
        counts[arm] += success
        by_block[block][arm] = success
    if ratings.keys() - recorded_ids or any(set(row) != set(arms) for row in by_block.values()):
        raise ValueError("registered and adjudicated slots do not reconcile")
    vectors = [tuple(row[arm] for arm in arms) for row in by_block.values()]
    n = len(vectors)
    difference = counts[treatment] - counts[control]
    if value.get("design") == "expert-v2":
        p = binary_pair_p_value([row[treatment] - row[control] for row in by_block.values()])
        procedure = "EXACT_CONDITIONAL_PAIR"
    elif n <= 6:
        test = product(ASSIGNMENTS, repeat=n)
        hits = sum(abs(statistic(vectors, assignments)) >= abs(difference) for assignments in test)
        p = hits / (len(ASSIGNMENTS) ** n)
        procedure = "EXACT"
    else:
        rng = random.Random(value["analysis_seed"])
        draws = value["permutation_draws"]
        hits = 0
        for _ in range(draws):
            choices = [rng.choice(ASSIGNMENTS) for _ in range(n)]
            hits += int(abs(statistic(vectors, choices)) >= abs(difference))
        p = (hits + 1) / (draws + 1)
        procedure = "MONTE_CARLO_PLUS_ONE"
    primary = treatment + "-" + control
    contrasts = ((treatment, control),) + secondary
    report = {"blocks": n, "pass_count": counts, "unassessable_or_missing": missing,
            "paired_differences": {a + "-" + b: (counts[a] - counts[b]) / n for a, b in contrasts},
            "missingness_bounds_" + primary: [(difference - missing[control]) / n, (difference + missing[treatment]) / n],
            "primary_randomization_test": {"two_sided_p": p, "procedure": procedure},
            "minimum_worthwhile_difference": value["minimum_worthwhile_difference"],
            "analysis_population": "ALL_ASSIGNED_BLOCKS; UNASSESSABLE OR MISSING COUNTS AS NO CREDIT"}

    if value.get("design") == "expert-v2":
        tests = {a + "-" + b: binary_pair_p_value([row[a] - row[b] for row in by_block.values()])
                 for a, b in secondary}
        adjusted = holm(tests)
        report["secondary_randomization_tests"] = {
            key: {"two_sided_p": p_value, "holm_p": adjusted[key]} for key, p_value in tests.items()
        }
        report["allocation_verified_by_custodian_seed"] = verified
    if outcomes is not None:
        report["registered_outcomes"] = evaluate_outcomes(value, roster, judgments, outcomes, report)
    return report


def binary_pair_p_value(deltas):
    """Condition on the other two arms, then enumerate by binomial mass."""
    wins, losses = deltas.count(1), deltas.count(-1)
    if wins == losses:
        return 1.0
    pairs = wins + losses
    term = tail = 1
    for index in range(1, min(wins, losses) + 1):
        term = term * (pairs - index + 1) // index
        tail += term
    return (2 * tail) / (1 << pairs)


def statistic(vectors, assignments):
    return sum(row[choice.index("C")] - row[choice.index("A")] for row, choice in zip(vectors, assignments, strict=True))


def make_masked_packets(value, secret, roster, submissions):
    """Emit blinded contents and a private receipt after exact allocation attestation."""
    expected, _ = allocate(value, secret)
    if roster != expected:
        raise ValueError("assignment does not match the sequestered allocation seed")
    if not isinstance(submissions, list):
        raise ValueError("submit a list of operator packets")
    by_slot = {(row["block"], row["slot"]): row for row in roster["private_assignment"]}
    filled = set()
    rows = []
    for item in submissions:
        if set(item) != {"block", "slot", "decision", "claims"}:
            raise ValueError("unapproved field in operator packet")
        slot = item["block"], item["slot"]
        if slot not in by_slot or slot in filled:
            raise ValueError("operator packet must belong to one unique allocated slot")
        filled.add(slot)
        if not isinstance(item["decision"], str) or not item["decision"].strip() or not isinstance(item["claims"], list):
            raise ValueError("supply a bounded decision and structured claims")
        claims = []
        for claim in item["claims"]:
            if set(claim) != {"claim", "source_locators"} or not isinstance(claim["claim"], str) or not claim["claim"].strip():
                raise ValueError("use a claim with original-source locators")
            refs = claim["source_locators"]
            if not isinstance(refs, list) or not all(isinstance(ref, str) and ref.strip() for ref in refs):
                raise ValueError("source locators must be nonempty strings")
            claims.append({"claim": claim["claim"], "source_locators": refs})
        rows.append({"blind_id": by_slot[slot]["blind_id"], "decision": item["decision"], "claims": claims})
    rows.sort(key=lambda row: row["blind_id"])
    sealed = json.dumps(rows, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return rows, {"packet_sha256": hashlib.sha256(sealed).hexdigest(),
                  "registration_sha256": roster["registration_sha256"],
                  "missing_blind_ids": sorted(row["blind_id"] for slot, row in by_slot.items() if slot not in filled)}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_new(path, value):
    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        json.dump(value, file, indent=2, allow_nan=False)
        file.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = parser.add_subparsers(dest="action", required=True)
    allocation = tasks.add_parser("allocate")
    for field in ("registration", "custodian_secret", "private_assignment", "blind_roster"):
        allocation.add_argument(field, type=Path)
    mask = tasks.add_parser("mask")
    for field in ("registration", "custodian_secret", "private_assignment", "submissions", "masked", "packet_receipt"):
        mask.add_argument(field, type=Path)
    analysis = tasks.add_parser("analyze")
    for field in ("registration", "private_assignment", "judgments", "analysis"):
        analysis.add_argument(field, type=Path)
    analysis.add_argument("--verify-secret", type=Path)
    analysis.add_argument("--outcomes", type=Path)
    args = parser.parse_args()
    try:
        value = read(args.registration)
        if args.action == "allocate":
            if args.private_assignment.exists() or args.blind_roster.exists() or args.private_assignment.resolve() == args.blind_roster.resolve():
                raise ValueError("use distinct new output files for the offline private and blind packets")
            private, blind = allocate(value, args.custodian_secret.read_bytes())
            write_new(args.private_assignment, private)
            write_new(args.blind_roster, blind)
        elif args.action == "mask":
            if args.masked.exists() or args.packet_receipt.exists() or args.masked.resolve() == args.packet_receipt.resolve():
                raise ValueError("use distinct new output files for the masked packet and receipt")
            packet, receipt = make_masked_packets(value, args.custodian_secret.read_bytes(),
                                                  read(args.private_assignment), read(args.submissions))
            write_new(args.masked, packet)
            write_new(args.packet_receipt, receipt)
        else:
            report = analyze(value, read(args.private_assignment), read(args.judgments),
                             secret=args.verify_secret.read_bytes() if args.verify_secret else None,
                             outcomes=read(args.outcomes) if args.outcomes else None)
            write_new(args.analysis, report)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
