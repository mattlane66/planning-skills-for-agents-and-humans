"""Reflective discriminant diagnostics with named correlation conventions."""

from itertools import combinations
import math
from statistics import mean

from paulus_cfa import paulus_reflective_cfa


def pair_diagnostics(groups, correlations, ave, factor_correlations, threshold):
    """Use validated disjoint index groups with an observed correlation matrix."""
    pair_values = []
    within = []
    for group in groups:
        values = [correlations[i][j] for i, j in combinations(group, 2)]
        within.append((mean(values), mean(map(abs, values))))

    def ratio(cross, left, right):
        if left <= 0 or right <= 0:
            return None
        denominator = math.sqrt(left) * math.sqrt(right)
        result = cross / denominator
        return result if math.isfinite(result) else None

    for i, j in combinations(range(len(groups)), 2):
        cross = [correlations[a][b] for a in groups[i] for b in groups[j]]
        signed = ratio(mean(cross), within[i][0], within[j][0])
        absolute = ratio(mean(map(abs, cross)), within[i][1], within[j][1])
        shared_variance = factor_correlations[i][j]**2
        pair_values.append({"indices": [i, j], "signed_htmt_2015": signed, "absolute_htmt_plus": absolute,
                            "htmt_plus_below_threshold": absolute < threshold if absolute is not None else None,
                            "squared_factor_correlation": shared_variance,
                            "fornell_larcker_pass": min(ave[i], ave[j]) > shared_variance})
    return pair_values


def paulus_discriminant_validity(request):
    """Fit the reflective submodel then calculate both diagnostics in §4.3."""
    from paper_procedures import reflective_measurement

    fit = paulus_reflective_cfa(request)
    facets = request["facets"]
    order = request["indicator_order"]
    covariance = request["covariance"]
    scales = [math.sqrt(row[i]) for i, row in enumerate(covariance)]
    correlation = [[(row[j] / scales[i]) / scales[j] for j in range(len(order))]
                   for i, row in enumerate(covariance)]
    for i, j in combinations(range(len(order)), 2):
        correlation[i][j] = correlation[j][i] = .5 * correlation[i][j] + .5 * correlation[j][i]
    indexes = {label: i for i, label in enumerate(order)}
    loads = fit["standardized_loadings"]
    metrics = reflective_measurement({"loadings": {facet: [loads[k] for k in keys] for facet, keys in facets.items()}})
    labels = fit["facet_order"]
    ave = [metrics["facets"][label]["ave"] for label in labels]
    rows = pair_diagnostics([[indexes[k] for k in facets[label]] for label in labels],
                            correlation, ave, fit["factor_correlation"], .85)
    for row in rows:
        row["facets"] = [labels[i] for i in row.pop("indices")]
    return {"method": "PAULUS_REFLECTIVE_DISCRIMINANT_DIAGNOSTICS", "htmt_plus_threshold": .85,
            "reflective_fit_method": fit["method"], "sample_size": fit["sample_size"],
            "facet_metrics": metrics["facets"], "pairs": rows, "grade_promotion": False}
