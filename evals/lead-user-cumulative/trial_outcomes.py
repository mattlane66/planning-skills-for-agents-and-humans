"""Prespecified outcome, resource, and integrity accounting for expert-v2."""

from collections import Counter
import math

VERDICTS = ("PASS", "FAIL", "UNASSESSABLE")
COUNTS = ("valid_leads", "novel_opportunities", "counterexamples", "independent_origins",
          "evidence_audited", "evidence_pass", "transfer_audited", "transfer_pass",
          "conclusions", "unsupported", "references", "resolved")
COSTS = ("operator_minutes", "review_minutes", "wall_minutes", "direct_cents",
         "allocated_history_cents", "source_opens", "provider_calls")
FRACTIONS = ("confidence", "secondary_alpha", "minimum_agreement",
             "maximum_unsupported_rate", "minimum_provenance_rate")
RULES = set(FRACTIONS) | {"maximum_incremental_cents", "labor_cents_per_hour", "currency"}


def validate_rules(value):
    if not isinstance(value, dict) or set(value) != RULES:
        raise ValueError("register all analysis, economic and integrity limits before allocating")
    for key in FRACTIONS:
        if type(value[key]) not in (int, float) or not 0 <= value[key] <= 1:
            raise ValueError(f"{key} must be a proportion")
    if any(not 0 < value[key] < 1 for key in ("confidence", "secondary_alpha")):
        raise ValueError("confidence and secondary alpha must lie strictly inside (0, 1)")
    for key in ("maximum_incremental_cents", "labor_cents_per_hour"):
        if type(value[key]) is not int or value[key] < 0:
            raise ValueError(f"{key} must be a nonnegative amount in cents")
    currency = value["currency"]
    if not isinstance(currency, str) or not (len(currency) == 3 and currency.isascii()
                                            and currency.isalpha() and currency.isupper()):
        raise ValueError("declare a three-letter currency")


def assignment_bound(estimate, blocks, confidence):
    # Independent assignments yield paired block differences bounded by [-1, 1].
    radius = math.sqrt(2 * math.log(2 / (1 - confidence)) / blocks)
    return [max(-1.0, estimate - radius), min(1.0, estimate + radius)]


def holm(p_values):
    ranked = sorted(p_values, key=lambda key: (p_values[key], key))
    adjusted = {}
    running_max = 0.0
    for index, key in enumerate(ranked):
        running_max = max(running_max, p_values[key] * (len(ranked) - index))
        adjusted[key] = min(1.0, running_max)
    return adjusted


def fraction(numerator, denominator):
    return numerator / denominator if denominator else None


def independent_agreement(pairs):
    n = len(pairs)
    if n == 0:
        return {"rated_pairs": 0, "observed": None, "kappa": None}
    a, b = map(Counter, zip(*pairs, strict=True))
    observed = sum(first == second for first, second in pairs)
    expected_scaled = sum(a[grade] * b[grade] for grade in VERDICTS)
    return {"rated_pairs": n, "observed": observed / n,
            "kappa": fraction(n * observed - expected_scaled, n * n - expected_scaled)}


def validate_counts(counts, fields):
    if not isinstance(counts, dict) or set(counts) != set(fields) or any(
        type(amount) is not int or amount < 0 for amount in counts.values()
    ):
        raise ValueError("count and cost rows require complete nonnegative integer measures")


def final_review(row):
    if set(row) != {"blind_id", "initial", "consensus", "decisive_locator", "counts", "integrity_incident"}:
        raise ValueError("use masked source review fields only")
    if not isinstance(row["initial"], list) or len(row["initial"]) != 2:
        raise ValueError("two initial judgments are required")
    grades, slots = [], set()
    for initial in row["initial"]:
        if (set(initial) != {"reviewer_slot", "verdict"} or initial["verdict"] not in VERDICTS
                or not isinstance(initial["reviewer_slot"], str) or not initial["reviewer_slot"].strip()):
            raise ValueError("initial reviewer judgments require an opaque slot and verdict")
        grades.append(initial["verdict"])
        slots.add(initial["reviewer_slot"])
    if len(slots) != 2:
        raise ValueError("initial reviewer slots must be distinct")
    verdict = grades[0]
    consensus = row["consensus"]
    if grades[0] == grades[1]:
        if consensus is not None:
            raise ValueError("preserve matching initial judgments")
    else:
        if (not isinstance(consensus, dict) or set(consensus) != {"reviewer_slot", "verdict", "reason"}
                or not isinstance(consensus["reviewer_slot"], str) or not consensus["reviewer_slot"].strip()
                or consensus["reviewer_slot"] in slots or consensus["verdict"] not in VERDICTS
                or not isinstance(consensus["reason"], str) or not consensus["reason"].strip()):
            raise ValueError("discordant judgments need a third adjudicator and a reason")
        verdict = consensus["verdict"]
    if verdict != "UNASSESSABLE" and (
        not isinstance(row["decisive_locator"], str) or not row["decisive_locator"].strip()
    ):
        raise ValueError("a final review requires an original-source locator")
    checked = row["counts"]
    validate_counts(checked, COUNTS)
    for num, denom in (("evidence_pass", "evidence_audited"), ("transfer_pass", "transfer_audited"),
                       ("unsupported", "conclusions"), ("resolved", "references")):
        if checked[num] > checked[denom]:
            raise ValueError(f"{num} exceeds its audited denominator")
    if type(row["integrity_incident"]) is not bool:
        raise ValueError("declare whether an integrity incident occurred")
    return verdict, tuple(grades)


def indexed(rows, roster):
    index = {row["blind_id"]: row for row in rows}
    if len(index) != len(rows) or index.keys() - roster.keys():
        raise ValueError("receipt IDs must be unique and match the masked roster")
    return index


def evaluate_outcomes(value, roster, judgments, packet, paired):
    rules = value["acceptance"]
    registered = {row["blind_id"]: row for row in roster["private_assignment"]}
    if set(packet) != {"reviews", "costs"}:
        raise ValueError("supply masked reviews and cost records")
    reviews = indexed(packet["reviews"], registered)
    costs = indexed(packet["costs"], registered)
    decisions = indexed(judgments, registered)
    if reviews.keys() != decisions.keys():
        raise ValueError("every submitted judgment must reconcile with its masked review")
    groups = {arm: {"counts": Counter(dict.fromkeys(COUNTS, 0)), "costs": Counter(dict.fromkeys(COSTS, 0)),
                    "audited": 0, "material_incidents": 0} for arm in "ABCD"}
    agreements, labor = [], {}
    for key, row in registered.items():
        group = groups[row["arm"]]
        if key in reviews:
            review = reviews[key]
            verdict, grades = final_review(review)
            if verdict != decisions[key]["decision_usefulness"] or review["decisive_locator"] != decisions[key].get("decisive_locator"):
                raise ValueError("sealed consensus disagrees with final decision or locator")
            agreements.append(grades)
            group["counts"].update(review["counts"])
            group["audited"] += int(verdict != "UNASSESSABLE")
            group["material_incidents"] += int(review["integrity_incident"])
        if key in costs:
            receipt = costs[key]
            if set(receipt) != {"blind_id", "costs"}:
                raise ValueError("cost receipt must contain only an opaque ID and measures")
            cost = receipt["costs"]
            validate_counts(cost, COSTS)
            group["costs"].update(cost)
            labor[key] = (cost["operator_minutes"] + cost["review_minutes"]) * rules["labor_cents_per_hour"]
            labor[key] += 60 * (cost["direct_cents"] + cost["allocated_history_cents"])
    n = paired["blocks"]
    for group in groups.values():
        sizes = group["counts"]
        group["rates"] = {name: fraction(sizes[num], sizes[denom]) for name, num, denom in (
            ("unsupported", "unsupported", "conclusions"), ("provenance", "resolved", "references"),
            ("evidential_quality", "evidence_pass", "evidence_audited"), ("transferability", "transfer_pass", "transfer_audited"),
        )}
    cost_complete = len(costs) == len(registered)
    incremental = None
    if cost_complete:
        incremental = sum((1 if row["arm"] == "D" else -1) * labor[key]
                          for key, row in registered.items() if row["arm"] in {"D", "A"}) / (60 * n)
    agreement = independent_agreement(agreements)
    rates = groups["D"]["rates"]
    interval = assignment_bound(paired["paired_differences"]["D-A"], n, rules["confidence"])
    lower_missing, _ = paired["missingness_bounds_D-A"]
    guards = {
        "complete_costs": cost_complete,
        "complete_primary_reviews": not any(paired["unassessable_or_missing"].values()),
        "decision_gain": min(interval[0], lower_missing) >= value["minimum_worthwhile_difference"],
        "allowed_incremental_cost": incremental is not None and incremental <= rules["maximum_incremental_cents"],
        "review_agreement": agreement["observed"] is not None and agreement["observed"] >= rules["minimum_agreement"],
        "provenance": rates["provenance"] is not None and rates["provenance"] >= rules["minimum_provenance_rate"],
        "unsupported": rates["unsupported"] is not None and rates["unsupported"] <= rules["maximum_unsupported_rate"],
        "integrity": all(group["material_incidents"] == 0 for group in groups.values()),
    }
    return {"arms": groups, "currency": rules["currency"], "incremental_cents_per_block_D-A": incremental,
            "agreement": agreement, "primary_assignment_mean_interval": interval, "confidence": rules["confidence"],
            "secondary_rejections": {key: row["holm_p"] <= rules["secondary_alpha"]
                                     for key, row in paired["secondary_randomization_tests"].items()},
            "registered_checks": guards, "passes_registered_checks": all(guards.values())}
