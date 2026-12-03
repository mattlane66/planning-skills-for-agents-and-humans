"""Six-facet reflective CFA for the covariance specification in Paulus §4.3."""

import math

from quantitative_extensions import num


def paulus_reflective_cfa(request):
    """Fit the reflective submodel with an explicitly named Gaussian ML convention."""
    try:
        import numpy as np
        from scipy.linalg import cho_factor, cho_solve
        from scipy.optimize import minimize
        from scipy.stats import chi2
    except ImportError as error:
        raise ValueError("Reflective CFA requires NumPy and SciPy") from error

    groups = request.get("facets")
    if not isinstance(groups, dict) or len(groups) != 6 or any(
        not isinstance(label, str) or not label.strip() or not isinstance(items, list) or len(items) != 5
        for label, items in groups.items()
    ):
        raise ValueError("Declare six named facets with five indicators each")
    keys = [name for items in groups.values() for name in items]
    if any(not isinstance(key, str) or not key.strip() for key in keys) or len(set(keys)) != 30:
        raise ValueError("Declare 30 distinct nonblank indicator names")
    n = request.get("sample_size")
    if type(n) is not int or not 31 <= n <= 10_000_000 or request.get("complete_case_attested") is not True:
        raise ValueError("Declare a complete-case covariance sample of 31 to 10,000,000 cases")
    order = request.get("indicator_order")
    if not isinstance(order, list) or len(order) != 30 or any(not isinstance(key, str) for key in order) or set(order) != set(keys):
        raise ValueError("Covariance order must contain each declared indicator once")
    covariance = request.get("covariance")
    if not isinstance(covariance, list) or len(covariance) != 30 or any(
        not isinstance(row, list) or len(row) != 30 for row in covariance
    ):
        raise ValueError("Provide a finite 30 by 30 indicator covariance matrix")
    matrix = np.array([[num(value) for value in row] for row in covariance])
    position = [order.index(key) for key in keys]
    matrix = matrix[np.ix_(position, position)]
    if np.any(np.diag(matrix) <= 0):
        raise ValueError("Each indicator must have positive observed variance")
    scales = np.sqrt(np.diag(matrix))
    observed = (matrix / scales[:, None]) / scales[None, :]
    if not np.all(np.isfinite(observed)) or not np.allclose(observed, observed.T, rtol=1e-10, atol=1e-12):
        raise ValueError("Covariance must be finite and symmetric in indicator units")
    observed = .5 * observed + .5 * observed.T
    if np.linalg.eigvalsh(observed)[0] <= 1e-10:
        raise ValueError("Sample covariance is singular or ill-conditioned")
    log_observed = np.linalg.slogdet(observed)[1]
    item = np.arange(30)
    facet = np.repeat(np.arange(6), 5)
    lower = np.tril_indices(6, -1)
    tri = np.tril_indices(30)

    def evaluate(theta):
        loadings = np.zeros((30, 6))
        loadings[item, facet] = theta[:30]
        errors = np.exp(theta[30:60])
        raw = np.eye(6)
        raw[lower] = theta[60:]
        scale = np.linalg.norm(raw, axis=1, keepdims=True)
        factor = raw / scale
        phi = factor @ factor.T
        fitted = loadings @ phi @ loadings.T + np.diag(errors)
        chol, _ = cho_factor(fitted, lower=True, check_finite=False)
        precision = cho_solve((chol, True), np.eye(30), check_finite=False)
        weighted = precision @ observed
        loss = 2 * np.log(np.diag(chol)).sum() + np.trace(weighted) - log_observed - 30
        matrix_gradient = precision - weighted @ precision
        gradient_load = 2 * (matrix_gradient @ loadings @ phi)[item, facet]
        gradient_error = np.diag(matrix_gradient) * errors
        gradient_factor = 2 * (loadings.T @ matrix_gradient @ loadings @ factor)
        tangent = (gradient_factor - factor * np.sum(gradient_factor * factor, axis=1, keepdims=True)) / scale
        return float(loss), np.r_[gradient_load, gradient_error, tangent[lower]], fitted, phi

    def objective(theta):
        loss, gradient, _, _ = evaluate(theta)
        return loss, gradient

    bounds = [(1e-4 if k % 5 == 0 else -2., 2.) for k in range(30)]
    bounds += [(-14., math.log(2.))] * 30 + [(-30., 30.)] * 15
    initial = np.r_[np.full(30, .65), np.full(30, math.log(1 - .65**2)), np.zeros(15)]
    fit = minimize(objective, initial, jac=True, method="L-BFGS-B", bounds=bounds,
                   options={"ftol": 1e-13, "gtol": 1e-8, "maxiter": 2000, "maxfun": 5000})
    loss, gradient, fitted, phi = evaluate(fit.x)
    if (not fit.success or not math.isfinite(loss) or loss < -1e-9
            or np.max(np.abs(gradient)) > 2e-5
            or any(min(x - lo, hi - x) <= 1e-8 for x, (lo, hi) in zip(fit.x, bounds, strict=True))):
        raise ValueError("Reflective CFA did not find a finite stationary interior fit")
    df = 30 * 31 // 2 - len(initial)
    chi = (n - 1) * max(0., loss)
    null_chi = -(n - 1) * log_observed
    null_df = 30 * 29 // 2
    excess = max(0., chi - df)
    reference = max(0., null_chi - null_df, excess)
    standardized = fit.x[:30] / np.sqrt(np.diag(fitted))
    return {"method": "PAULUS_SIX_FACET_REFLECTIVE_CFA_GAUSSIAN_WISHART",
            "indicator_order": keys, "facet_order": list(groups), "sample_size": n,
            "fitted_covariance_in_standardized_input_units": fitted.tolist(),
            "standardized_loadings": {key: float(value) for key, value in zip(keys, standardized, strict=True)},
            "factor_correlation": phi.tolist(), "free_parameters": len(initial),
            "fit": {"ml_discrepancy": max(0., loss), "chi_square": chi, "degrees_of_freedom": df,
                    "p_value_normal_theory": float(chi2.sf(chi, df)),
                    "rmsea": math.sqrt(excess / (df * (n - 1))),
                    "srmr_observed_scale_includes_diagonal": float(np.sqrt(np.mean((observed - fitted)[tri]**2))),
                    "cfi": float(1 - excess / reference) if reference else None},
            "estimated_formative_weights": False, "grade_promotion": False}
