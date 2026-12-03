"""Path-weighted repeated-indicator null models from Paulus §§5.4–5.5."""

import math

from quantitative_extensions import num


def paulus_repeated_indicator_pls(request):
    """Fit either declared measurement hierarchy under explicit PLS conventions."""
    try:
        import numpy as np
    except ImportError as error:
        raise ValueError("Repeated-indicator PLS requires NumPy") from error

    form = request.get("form")
    if form not in ("FULL_30", "SHORT_6"):
        raise ValueError("Declare the FULL_30 or SHORT_6 measurement form")
    full = form == "FULL_30"
    facets = request.get("facets")
    width = 5 if full else 1
    if not isinstance(facets, dict) or len(facets) != 6 or any(
        not isinstance(label, str) or not label.strip() or not isinstance(keys, list) or len(keys) != width
        for label, keys in facets.items()
    ):
        raise ValueError("Declare six named facets with the required number of keyed indicators")
    keys = [key for group in facets.values() for key in group]
    if any(not isinstance(key, str) or not key.strip() for key in keys) or len(set(keys)) != len(keys):
        raise ValueError("Keyed indicator names must be distinct and nonblank")
    dimensions = request.get("dimensions")
    if (not isinstance(dimensions, dict) or dimensions.keys() != {"AOT", "HBE"}
            or any(not isinstance(group, list) or len(group) != 3 for group in dimensions.values())):
        raise ValueError("Assign three source facets each to AOT and HBE")
    assignment = dimensions["AOT"] + dimensions["HBE"]
    if any(not isinstance(label, str) for label in assignment) or set(assignment) != set(facets):
        raise ValueError("Each facet must belong to exactly one dimension")
    if set(facets) & {"AOT", "HBE", "LEAD_USERNESS"}:
        raise ValueError("Use distinct labels for the six facet constructs")
    order = request.get("indicator_order")
    if (not isinstance(order, list) or len(order) != len(keys) or any(not isinstance(k, str) for k in order)
            or set(order) != set(keys)):
        raise ValueError("Correlation order must contain each keyed indicator once")
    n = request.get("sample_size")
    if type(n) is not int or n <= len(keys) or request.get("complete_case_attested") is not True:
        raise ValueError("Attest an eligible complete-case sample larger than the indicator count")
    raw = request.get("correlation")
    if not isinstance(raw, list) or len(raw) != len(keys) or any(
        not isinstance(row, list) or len(row) != len(keys) for row in raw
    ):
        raise ValueError("Supply the complete-case standardized indicator correlation matrix")
    corr = np.asarray([[num(value) for value in row] for row in raw])
    if not np.allclose(corr, corr.T, atol=1e-12, rtol=0) or not np.allclose(np.diag(corr), 1, atol=1e-12, rtol=0):
        raise ValueError("Indicator correlations must be symmetric with a unit diagonal")
    corr = .5 * corr + .5 * corr.T
    tol = 1e-10
    if np.linalg.eigvalsh(corr)[0] <= tol:
        raise ValueError("Indicator correlation is singular or ill-conditioned")

    indicator = {key: i for i, key in enumerate(order)}
    aot, hbe = ([indicator[k] for label in dimensions[dim] for k in facets[label]] for dim in ("AOT", "HBE"))
    paths = {"AOT": dimensions["AOT"] if full else [], "HBE": dimensions["HBE"] if full else [],
             "LEAD_USERNESS": ["AOT", "HBE"]}
    names = (assignment if full else []) + ["AOT", "HBE", "LEAD_USERNESS"]
    blocks = ([[indicator[key] for key in facets[label]] for label in assignment] if full else []) + [aot, hbe, aot + hbe]
    modes = ["A"] * (6 if full else 0) + ["B"] * 3
    blocks_corr = [corr[np.ix_(indexes, indexes)] for indexes in blocks]
    index = {name: i for i, name in enumerate(names)}
    antecedents = [[index[label] for label in paths.get(name, [])] for name in names]

    def normalized(vector, block):
        variance = float(vector @ block @ vector)
        if variance <= 1e-24:
            raise ValueError("A PLS block has no usable update variance")
        scale = math.sqrt(variance)
        direction = float(np.sum(block @ vector) / scale)
        if abs(direction) < tol:
            raise ValueError("A PLS block has ambiguous orientation against its keyed indicators")
        return vector / (scale if direction > 0 else -scale)

    def score_weights(weights):
        score_corr = weights.T @ corr @ weights
        inner = np.zeros_like(score_corr)
        for target, sources in enumerate(antecedents):
            if sources:
                parents = score_corr[np.ix_(sources, sources)]
                if np.linalg.eigvalsh(parents)[0] <= tol:
                    raise ValueError("Antecedent scores are singular or ill-conditioned")
                inner[sources, target] = np.linalg.solve(parents, score_corr[sources, target])
                inner[target, sources] = score_corr[target, sources]
        return score_corr, inner

    weights = np.zeros((len(order), len(names)))
    for column, (indexes, block) in enumerate(zip(blocks, blocks_corr, strict=True)):
        weights[indexes, column] = normalized(np.ones(len(indexes)), block)
    for iteration in range(1, 2001):
        _, inner = score_weights(weights)
        covariances = corr @ weights @ inner
        updated = np.zeros_like(weights)
        for column, (indexes, block, mode) in enumerate(zip(blocks, blocks_corr, modes, strict=True)):
            values = covariances[indexes, column]
            vector = values if mode == "A" else np.linalg.solve(block, values)
            updated[indexes, column] = normalized(vector, block)
        change = float(np.max(np.abs(updated - weights)))
        weights = updated
        if change <= tol:
            break
    else:
        raise ValueError("Path-weighted PLS did not converge to the declared tolerance")

    score_corr, inner = score_weights(weights)
    loadings = corr @ weights
    components = {}
    for column, (name, indexes, block, mode) in enumerate(zip(names, blocks, blocks_corr, modes, strict=True)):
        item_rows = [{"indicator": order[i], "weight": float(weights[i, column]),
                      "loading": float(loadings[i, column])} for i in indexes]
        if mode == "B":
            # For a standardized complete block the inverse diagonal equals 1/(1-R²_j).
            vif = np.diag(np.linalg.solve(block, np.eye(len(indexes))))
            for row, value in zip(item_rows, vif, strict=True):
                row["indicator_vif"] = float(value)
        sources = antecedents[column]
        path_rows = []
        if sources:
            score_vif = np.diag(np.linalg.solve(score_corr[np.ix_(sources, sources)], np.eye(len(sources))))
            path_rows = [{"antecedent": names[i], "coefficient": float(inner[i, column]), "antecedent_vif": float(v)}
                         for i, v in zip(sources, score_vif, strict=True)]
        components[name] = {"mode": mode, "indicators": item_rows, "paths": path_rows,
                            "in_sample_r2": float(score_corr[column, sources] @ inner[sources, column]) if sources else None}
    return {"method": "PAULUS_REPEATED_INDICATORS_PATH_WEIGHTED_PLS_NULL_MODEL", "form": form,
            "normalization": "UNIT_SAMPLE_SCORE_VARIANCE_AND_POSITIVE_KEYED_SUM",
            "sample_size": n, "iterations": iteration, "max_weight_change": change,
            "components": components, "construct_order": names, "construct_correlation": score_corr.tolist(),
            "interpretation": "Repeated item reuse can make in-sample fit mechanical. No structural outcome or bootstrap inference.",
            "grade_promotion": False}
