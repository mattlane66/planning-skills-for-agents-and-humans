"""Vote over the six binary screening outputs described by Huang et al."""


def huang_need_vote(request):
    predictions = request.get("predictions")
    if (not isinstance(predictions, list) or len(predictions) != 2
            or any(not isinstance(row, list) or len(row) != 3 for row in predictions)
            or any(type(v) is not int or v not in (0, 1) for row in predictions for v in row)):
        raise ValueError("Provide a 2 by 3 matrix of binary classifier labels")
    threshold = request.get("flat_min_positives", 3)
    if type(threshold) is not int or not 1 <= threshold <= 4:
        raise ValueError("Use a flat threshold from 1 to 4, as compared in Table 6")
    tie = request.get("hierarchical_tie_policy", "ABSTAIN")
    if tie not in ("ABSTAIN", "NEGATIVE", "POSITIVE"):
        raise ValueError("Use ABSTAIN, NEGATIVE, or POSITIVE for hierarchical ties")

    def vote(group):
        difference = 2 * sum(group) - len(group)
        if difference:
            return int(difference > 0)
        return {"ABSTAIN": None, "NEGATIVE": 0, "POSITIVE": 1}[tie]

    def hierarchical(groups):
        first = [vote(group) for group in groups]
        # A monotone final vote only needs the least and greatest resolutions
        # of abstaining first-stage groups to determine any forced label.
        lower = vote([0 if x is None else x for x in first])
        upper = vote([1 if x is None else x for x in first])
        return {"group_votes": first, "label": lower if lower == upper else None}

    positives = sum(map(sum, predictions))
    return {"flat": {"convention": "HUANG_TABLE_6_FLAT_MIN_POSITIVES", "min_positives": threshold,
                     "positive_votes": positives, "label": int(positives >= threshold)},
            "hierarchy": {"convention": "EXPLICIT_2X3_GROUPING_WITH_DECLARED_TIES", "tie_policy": tie,
                          "within_rows": hierarchical(predictions),
                          "within_columns": hierarchical(list(zip(*predictions, strict=True)))},
            "role": "SCREENING_ONLY"}
