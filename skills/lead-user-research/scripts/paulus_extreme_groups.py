"""Declared-score extreme selection; Paulus et al. (2025), §7.2 adaptation."""
from collections import defaultdict
from fractions import Fraction
import math


def paulus_extreme_groups(request):
    """Select disjoint extremes within category from a frozen, keyed score fit.

    Cutoff ties either reject or use an explicit total order on concept IDs.
    No refitting, normalization, qualification, or outcome inference is performed.
    """
    if request.get("score_fit_frozen") is not True:
        raise ValueError("Attest that the keyed score fit is frozen")
    basis = request.get("score_basis")
    if not isinstance(basis, str) or not basis.strip():
        raise ValueError("Declare score basis and orientation")
    k = request.get("group_size", 10)
    if type(k) is not int or k < 1:
        raise ValueError("group_size must be a positive integer")
    policy = request.get("tie_policy")
    if policy not in ("REJECT_CUTOFF_TIES", "CONCEPT_ID_TOTAL_ORDER"):
        raise ValueError("Declare a supported tie_policy")
    rows = request.get("rows")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Provide nonempty concept rows")
    creators, concepts = set(), set()
    groups = defaultdict(list)
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Each row must be an object")
        creator, concept, category = (row.get(key) for key in ("creator_id", "concept_id", "category"))
        if any(not isinstance(key, str) or not key.strip() for key in (creator, concept, category)):
            raise ValueError("Nonempty creator, concept and category IDs required")
        if creator in creators or concept in concepts:
            raise ValueError("Creator and concept IDs must each be globally unique")
        score = row.get("score")
        if type(score) not in (int, float):
            raise ValueError("Finite numeric score required")
        try:
            finite = math.isfinite(score)
        except OverflowError:
            finite = False
        if not finite:
            raise ValueError("Finite numeric score required")
        creators.add(creator)
        concepts.add(concept)
        groups[category].append((score, concept, creator))

    def describe(items):
        # Exact rational accumulation prevents overflow or cancellation for finite inputs.
        mean = float(sum((Fraction(item[0]) for item in items), Fraction(0)) / len(items))
        return {"n": len(items), "mean_score": mean,
                "members": [{"concept_id": concept, "creator_id": creator, "score": score}
                            for score, concept, creator in items]}

    result = {}
    for category, items in sorted(groups.items()):
        if len(items) < 2 * k:
            raise ValueError(f"Insufficient disjoint groups in category {category}")
        ranked = sorted(items)
        n = len(ranked)
        lower_tie = ranked[k-1][0] == ranked[k][0]
        upper_tie = ranked[n-k-1][0] == ranked[n-k][0]
        if policy == "REJECT_CUTOFF_TIES" and (lower_tie or upper_tie):
            raise ValueError(f"Cutoff tie in category {category}")
        result[category] = {"n": n, "mean_score": describe(ranked)["mean_score"],
                            "lower": describe(ranked[:k]), "upper": describe(ranked[-k:]),
                            "lower_cutoff_tie": lower_tie, "upper_cutoff_tie": upper_tie}
    return {"categories": result, "group_size": k, "tie_policy": policy,
            "score_basis": basis,
            "limitation": "Declared-score ranking control; not author-score reproduction, lead-user qualification, or evidence of population effects."}
