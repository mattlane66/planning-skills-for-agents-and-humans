"""Declared observed-proxy adaptation of the Paulus §5.4 two-stage analysis."""

from collections import Counter

from paulus_pls import paulus_repeated_indicator_pls
from quantitative_extensions import num


def paulus_proxy_structural(request):
    """Refit keyed PLS scores, then fit declared standardized proxy path models.

    External constructs are pre-scored columns. This routine makes no claim to
    reproduce the paper's jointly estimated outer models or SmartPLS options.
    """
    try:
        import numpy as np
    except ImportError as error:
        raise ValueError("the two-stage structural adaptation requires NumPy") from error

    specification = request["measurement"]
    columns = specification["indicator_order"]
    antecedents, outcomes, controls = (request[key] for key in ("antecedents", "outcomes", "controls"))
    if any(not isinstance(names, list) for names in (columns, antecedents, outcomes, controls)):
        raise ValueError("declare indicator, outcome, antecedent and control columns as lists")
    names = columns + antecedents + outcomes + controls
    if (not antecedents or not outcomes or len(names) > 100 or
            any(not isinstance(name, str) or not name.strip() for name in names) or len(set(names)) != len(names)):
        raise ValueError("declare unique columns and a nonempty antecedent and outcome model")
    records = request["rows"]
    if (not isinstance(records, list) or not len(columns) < len(records) <= 5000 or any(
        not isinstance(row, dict) or set(row) != set(names) for row in records
    )):
        raise ValueError("provide complete keyed and pre-scored respondent records")
    if request.get("complete_case_attested") is not True:
        raise ValueError("complete-case data and preprocessing must be attested")
    if not isinstance(request.get("scoring_provenance"), str) or not request["scoring_provenance"].strip():
        raise ValueError("declare the preparation of keyed items and external proxy scores")
    raw = np.asarray([[num(row[name]) for name in names] for row in records])
    if not np.all((raw[:, :len(columns)] >= 1) & (raw[:, :len(columns)] <= 7)):
        raise ValueError("keyed indicators must be within the declared 1–7 item scale")
    n = len(raw)
    if n <= max(len(antecedents) + len(controls), 1 + len(controls)) + 1:
        raise ValueError("require residual degrees of freedom for all structural regressions")
    draws, seed = request.get("bootstrap_draws", 0), request.get("seed")
    if (type(draws) is not int or not 0 <= draws <= 5000 or draws * n > 2_500_000
            or (draws and (type(seed) is not int or seed < 0))):
        raise ValueError("bounded bootstrap requires a nonnegative integer seed and 0–5000 draws")
    if draws and request.get("independent_respondents_attested") is not True:
        raise ValueError("row bootstrap requires independently sampled respondents")

    def fit(sample):
        sd = sample.std(axis=0, ddof=1)
        if not np.all(np.isfinite(sd)) or np.any(sd <= 1e-12):
            raise ValueError("constant or invalid resampled column")
        z = (sample - sample.mean(axis=0)) / sd
        items = z[:, :len(columns)]
        corr = items.T @ items / (n - 1)
        result = paulus_repeated_indicator_pls({
            **specification, "sample_size": n, "complete_case_attested": True,
            "correlation": corr.tolist(),
        })
        root = result["components"]["LEAD_USERNESS"]["indicators"]
        weights = {row["indicator"]: row["weight"] for row in root}
        score = items @ np.asarray([weights[name] for name in columns])
        lookup = {name: z[:, k] for k, name in enumerate(names)}
        lookup["LEAD_USERNESS"] = score

        def regression(predictors, target):
            x = np.column_stack([lookup[k] for k in predictors])
            y = lookup[target]
            beta, _, rank, singular = np.linalg.lstsq(x, y, rcond=1e-10)
            if rank != x.shape[1] or singular[-1] <= 1e-10 * singular[0]:
                raise ValueError("aliased structural predictors")
            return {f"{name}->{target}": float(b) for name, b in zip(predictors, beta, strict=True)}

        coefficients = regression(antecedents + controls, "LEAD_USERNESS")
        for target in outcomes:
            coefficients.update(regression(["LEAD_USERNESS", *controls], target))
        return coefficients

    if "LEAD_USERNESS" in names:
        raise ValueError("LEAD_USERNESS is reserved for the derived score")
    estimate = fit(raw)
    rng = np.random.default_rng(seed) if draws else None
    samples = []
    failures = Counter()
    for _ in range(draws):
        try:
            samples.append(fit(raw[rng.integers(0, n, size=n)]))
        except (ValueError, np.linalg.LinAlgError) as error:
            failures[str(error)] += 1
    # Incomplete bootstrap support may be informative. Keep draws and avoid
    # conditioning the result on only the successful resamples.
    uncertainty = None
    if draws >= 2 and not failures:
        uncertainty = {}
        for key in estimate:
            values = [row[key] for row in samples]
            uncertainty[key] = {"standard_error": float(np.std(values, ddof=1)),
                                "percentile_95": np.quantile(values, [.025, .975]).tolist()}
    return {"method": "PAULUS_SECTION_5_4_TWO_STAGE_OBSERVED_PROXY_ADAPTATION",
            "sample_size": n, "paths": estimate, "bootstrap_draws": draws, "seed": seed,
            "valid_draws": len(samples), "discarded_draws": dict(failures), "uncertainty": uncertainty,
            "scoring_provenance": request["scoring_provenance"], "grade_promotion": False}
