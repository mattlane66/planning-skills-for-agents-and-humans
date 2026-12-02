"""Finite-frame referral policy replay and corrected item-total diagnostics."""

from fractions import Fraction
from functools import lru_cache
import math
import statistics

from quantitative_extensions import num


def pyramiding_policy_comparison(request):
    """Compare predeclared referral policies exactly on a small historical roster."""
    referrals = request["referrals"]
    if (not isinstance(referrals, dict) or not 1 <= len(referrals) <= 14
            or any(not isinstance(node, str) or not node for node in referrals)):
        raise ValueError("Provide a closed roster of 1–14 nonempty member IDs")
    if any(v is not None and (not isinstance(v, str) or v not in referrals)
           for v in referrals.values()):
        raise ValueError("Referrals must point within the closed roster")
    targets = request["targets"]
    if not isinstance(targets, list) or not targets or any(
        not isinstance(id_, str) or id_ not in referrals for id_ in targets
    ):
        raise ValueError("Retrospective targets must belong to the roster")
    n = len(referrals)
    budget, cut = request["contact_budget"], request["chain_limit"]
    if any(type(x) is not int or not 1 <= x <= n for x in (budget, cut)):
        raise ValueError("Contact budget and chain limit must be within roster size")
    scores = request.get("frozen_start_scores")
    if scores is not None:
        provenance = request.get("score_source")
        if (not isinstance(scores, dict) or set(scores) != set(referrals)
                or not isinstance(provenance, str) or not provenance.strip()):
            raise ValueError("Ranked starts require complete pre-contact scores and their source")
        scores = {key: num(value) for key, value in scores.items()}
    keys = sorted(referrals)
    indices = {node: i for i, node in enumerate(keys)}
    successors = [indices.get(referrals[node], -1) for node in keys]
    target_indices = {indices[node] for node in targets}

    def evaluate(chain_limit, rank=None):
        @lru_cache(maxsize=None)
        def from_remaining(remaining):
            spent = n - remaining.bit_count()
            if spent == budget:
                return Fraction(0), Fraction(0)
            starts = [i for i in range(n) if remaining & (1 << i)]
            if rank is not None:
                maximum = max(rank[keys[i]] for i in starts)
                starts = [i for i in starts if rank[keys[i]] == maximum]
            successes = contacts = Fraction(0)
            for node in starts:
                left = remaining
                used = 0
                while node >= 0 and left & (1 << node) and used < min(chain_limit, budget - spent):
                    left ^= 1 << node
                    used += 1
                    if node in target_indices:
                        successes += 1
                        contacts += used
                        break
                    node = successors[node]
                else:
                    probability, additional = from_remaining(left)
                    successes += probability
                    contacts += used + additional
            return successes / len(starts), contacts / len(starts)

        probability, contacts = from_remaining((1 << n) - 1)
        return {"success_probability": float(probability),
                "expected_unique_contacts": float(contacts),
                "success_probability_fraction": str(probability),
                "expected_unique_contacts_fraction": str(contacts)}

    policies = {"SEQUENTIAL_RANDOM_SCREENING": evaluate(1),
                "RANDOM_START_REFERRAL": evaluate(n),
                "RANDOM_START_CHAIN_CUT": evaluate(cut)}
    if scores is not None:
        policies["RANKED_START_REFERRAL"] = evaluate(n, scores)
        policies["RANKED_START_CHAIN_CUT"] = evaluate(cut, scores)
    return {"roster_n": n, "contact_budget": budget, "chain_limit": cut, "policies": policies,
            "score_source": request.get("score_source") if scores is not None else None,
            "note": "Historical target labels, unit contact costs and predeclared policies. "
                    "No policy fitting or live target identification."}


def pyramiding_reputation(request):
    """Von Hippel, Franke and Prügl, working paper §4.4, Eq. (1)."""
    ratings = request["ratings"]
    if not isinstance(ratings, dict) or len(ratings) < 2 or any(
        not isinstance(member, str) or not member.strip() for member in ratings
    ):
        raise ValueError("An explicit closed roster of at least two people is required")
    roster = set(ratings)
    totals = dict.fromkeys(ratings, 0)
    for rater, outgoing in ratings.items():
        if not isinstance(outgoing, dict) or outgoing.keys() != roster - {rater}:
            raise ValueError("Each rater must explicitly score every other member and omit self")
        for member, strength in outgoing.items():
            if type(strength) is not int or not 0 <= strength <= 4:
                raise ValueError("Tie strengths must be integers from 0 to 4, including explicit zeros")
            totals[member] += strength
    denominator = (len(roster) - 1) * 4
    return {
        "roster_n": len(roster), "declared_q_max": 4,
        "reputation": {member: total / denominator for member, total in sorted(totals.items())},
        "note": "Incoming familiarity-weighted reputation on a closed roster. This does not measure expertise.",
    }


def item_total_selection(request):
    """Paulus et al. §4.2, on complete pre-keyed expert-retained items."""
    facets, rows = request["facets"], request["rows"]
    if not isinstance(facets, dict) or not facets or not isinstance(rows, list) or len(rows) < 3:
        raise ValueError("Provide facets and at least three complete respondent records")
    if any(not isinstance(items, list) or len(items) < 5
           or any(not isinstance(item, str) or not item for item in items) for items in facets.values()):
        raise ValueError("Declare at least five item IDs in each facet")
    ids = [item for items in facets.values() for item in items]
    if len(set(ids)) != len(ids):
        raise ValueError("Item IDs must be unique across facets")
    seen = set()
    columns = {item: [] for item in ids}
    for row in rows:
        key, values = row["respondent_id"], row["keyed_responses"]
        if (not isinstance(key, str) or not key or key in seen
                or not isinstance(values, dict) or values.keys() != columns.keys()):
            raise ValueError("Unique respondent IDs and complete pre-keyed item records required")
        seen.add(key)
        for item, value in values.items():
            columns[item].append(num(value))

    results = {}
    for facet, items in facets.items():
        correlations = {}
        for item in items:
            other = [columns[k] for k in items if k != item]
            total = [math.fsum(values) for values in zip(*other, strict=True)]
            try:
                correlations[item] = statistics.correlation(columns[item], total)
            except statistics.StatisticsError:
                correlations[item] = None
        eligible = sorted((item for item in items if correlations[item] is not None
                           and correlations[item] > .4),
                          key=lambda item: (-correlations[item], item))
        results[facet] = {"corrected_correlations": correlations,
                          "full_form_ids": eligible[:5], "short_form_ids": eligible[:1],
                          "full_form_requirement_met": len(eligible) >= 5}
    return {"respondents": len(rows), "facets": results,
            "note": "Ties use item ID. Item selection assumes prior expert review and authorized "
                    "keying. Scale development diagnostic only."}
