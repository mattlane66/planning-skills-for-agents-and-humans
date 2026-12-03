"""Declared fixed-design WTP ANCOVA; Paulus et al. (2025), §7.3 adaptation."""
from __future__ import annotations

import math


def paulus_wtp_ancova(request):
    """Separate the adjusted binary-group contrast from the omnibus model test.

    One complete-case, fixed category/design. Classical independent homoskedastic
    errors assumed; concept clustering and selection are not modeled.
    """
    import numpy as np
    from scipy.stats import f, t

    if request.get("complete_case_attested") is not True:
        raise ValueError("Attest common complete cases")
    category = request.get("category")
    if not isinstance(category, str) or not category.strip():
        raise ValueError("Declare one category")
    controls = request.get("control_names")
    if (not isinstance(controls, list) or not controls or len(controls) > 30
            or any(not isinstance(x, str) or not x.strip() for x in controls)
            or len(set(controls)) != len(controls)):
        raise ValueError("Declare unique numeric control columns")
    rows = request.get("rows")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100000:
        raise ValueError("Provide bounded observed rows")
    ids, groups, outcomes, matrix = set(), [], [], []
    for row in rows:
        identifier = row.get("evaluator_id")
        if not isinstance(identifier, str) or not identifier.strip() or identifier in ids:
            raise ValueError("Unique evaluator IDs required within category")
        ids.add(identifier)
        group, values = row.get("group"), row.get("controls")
        if group not in ("LOWER", "UPPER") or not isinstance(values, dict) or set(values) != set(controls):
            raise ValueError("Supply group and every declared control")
        numbers = [row.get("wtp_eur"), *(values[x] for x in controls)]
        try:
            valid = all(type(x) in (int, float) and math.isfinite(x) for x in numbers)
        except OverflowError:
            valid = False
        if not valid or numbers[0] < 0:
            raise ValueError("Finite numeric controls and nonnegative WTP required")
        # Bounded physical/numeric domain; do not silently overflow sums of squares.
        if any(abs(x) > 1e100 for x in numbers):
            raise ValueError("Input outside declared numerical range")
        groups.append(int(group == "UPPER")); outcomes.append(numbers[0]); matrix.append(numbers[1:])
    n, p = len(rows), len(controls) + 2
    if n <= p or len(set(groups)) != 2:
        raise ValueError("Both groups and positive residual degrees of freedom required")
    y = np.asarray(outcomes, dtype=float)
    g = np.asarray(groups, dtype=float)
    z = np.asarray(matrix, dtype=float)
    z -= z.mean(axis=0)
    scale = z.std(axis=0)
    if np.any(scale == 0) or not np.all(np.isfinite(scale)):
        raise ValueError("Constant or numerically unstable control")
    z /= scale
    one = np.ones(n)
    x = np.column_stack((one, g, z))
    reduced = np.column_stack((one, z))
    centered_y = y - y.mean()

    def fit(design):
        beta, _, rank, singular = np.linalg.lstsq(design, centered_y, rcond=None)
        if rank != design.shape[1] or singular[-1] / singular[0] < 1e-10:
            raise ValueError("Rank-deficient or ill-conditioned design")
        resid = centered_y - design @ beta
        return beta, float(resid @ resid)

    beta, full = fit(x)
    _, without_group = fit(reduced)
    total = float(centered_y @ centered_y)
    df = n - p
    if total <= 0 or full <= total * 1e-24:
        raise ValueError("Constant outcome or effectively perfect fit: classical F undefined")
    mse = full / df

    def compare(sse, q):
        difference = sse - full
        if difference < -1e-10 * total:
            raise ValueError("Nested model SSE ordering failed")
        statistic = max(0., difference) / q / mse
        return {"numerator_df": q, "denominator_df": df, "f": statistic,
                "p_value": float(f.sf(statistic, q, df))}

    # QR covariance avoids squaring the condition number through X'X inversion.
    _, upper = np.linalg.qr(x, mode="reduced")
    inv = np.linalg.solve(upper, np.eye(p))
    se = float(math.sqrt(mse * float(inv[1] @ inv[1])))
    effect = float(beta[1])
    critical = float(t.ppf(.975, df))
    result = {"category": category, "n": n, "controls": controls,
              "group_summary": {label: {"n": int((g == val).sum()), "mean_wtp_eur": float(y[g == val].mean())}
                                for label, val in (("LOWER", 0), ("UPPER", 1))},
              "sse": {"full": full, "without_group": without_group, "intercept_only": total},
              "adjusted_upper_minus_lower_eur": effect, "standard_error_eur": se,
              "classical_95_ci_eur": [effect - critical * se, effect + critical * se],
              "group_test": compare(without_group, 1), "omnibus_test": compare(total, p-1),
              "limitation": "Fixed complete-case category; classical independent homoskedastic errors. Not original-data replication, clustered inference, or causal generalization to creators or categories."}
    return result
