"""Descriptive calibration, time-window deterioration and dependence sensitivity.

These diagnostics never fit, tune or recalibrate a prediction. They do not
provide prospective acceptance, independent samples or a population confidence bound.
"""
from __future__ import annotations

import math
import random
from statistics import mean


def require(ok, message):
    if not ok:
        raise ValueError(message)


def policy(reg):
    value = reg.get("diagnostics")
    if value is None:
        return None
    require(isinstance(value, dict) and set(value) == {
        "calibration_bins", "drift_window", "brier_deterioration", "gain_deterioration",
        "bootstrap_block", "bootstrap_draws", "seed"
    }, "freeze all forecast diagnostic policy fields")
    bounds = {"calibration_bins": (2, 20), "drift_window": (2, 1000),
              "bootstrap_block": (2, 1000), "bootstrap_draws": (2000, 10000)}
    for key, (lo, hi) in bounds.items():
        require(type(value[key]) is int and lo <= value[key] <= hi, "invalid diagnostic " + key)
    require(value["bootstrap_block"] >= reg["horizon"] and value["drift_window"] >= reg["horizon"],
            "diagnostic blocks and windows must cover the forecast horizon")
    for key in ("brier_deterioration", "gain_deterioration"):
        n = value[key]
        require(type(n) in (int, float) and math.isfinite(n) and 0 < n <= 1, "invalid diagnostic " + key)
    require(type(value["seed"]) is int and 0 <= value["seed"] < 2**64, "invalid diagnostic seed")
    return value


def calibration(rows, channel, count):
    bins = [{"lower": i/count, "upper": (i+1)/count, "n": 0,
             "mean_prediction": None, "observed_frequency": None} for i in range(count)]
    grouped = [[] for _ in bins]
    for row in rows:
        p = row[channel]
        grouped[min(count-1, int(p*count))].append((p, row["outcome"]))
    for bin_, values in zip(bins, grouped):
        if values:
            bin_.update(n=len(values), mean_prediction=mean(p for p, _ in values),
                        observed_frequency=mean(y for _, y in values))
    n = len(rows)
    return {"n": n, "bins": bins, "events": sum(row["outcome"] for row in rows),
            "mean_prediction": mean(row[channel] for row in rows) if n else None,
            "observed_frequency": mean(row["outcome"] for row in rows) if n else None,
            "signed_error": mean(row[channel]-row["outcome"] for row in rows) if n else None,
            "binned_absolute_error": sum(b["n"]*abs(b["mean_prediction"]-b["observed_frequency"])
                                         for b in bins if b["n"])/n if n else None}


def gain(row):
    return row["baseline_loss"] - row["augmented_loss"]


def percentile(values, q):
    ordered = sorted(values)
    index = (len(ordered)-1)*q
    lo = int(index)
    return ordered[lo] + (index-lo)*(ordered[min(lo+1, len(ordered)-1)]-ordered[lo])


def dependence_sensitivity(rows, config):
    """Paired moving-block bootstrap on a single complete observed run."""
    b, draws = config["bootstrap_block"], config["bootstrap_draws"]
    n = len(rows)
    result = {"n": n, "block_length": b, "draws": draws,
              "interval": None, "interpretation": "DESCRIPTIVE_RESAMPLING_ONLY"}
    if n < 8*b:
        return {**result, "status": "INSUFFICIENT_BLOCK_COVERAGE"}
    if any(r["origin"] != l["origin"]+1 for l,r in zip(rows, rows[1:])):
        return {**result, "status": "NONCONTIGUOUS_SCORED_ORIGINS"}
    values = [gain(row) for row in rows]
    if max(values)-min(values) <= 1e-12:
        return {**result, "status": "DEGENERATE_GAIN"}
    # Prefix sums keep the paired loss contrast together and preserve local ordering.
    cumulative = [0.]
    for v in values:
        cumulative.append(cumulative[-1]+v)
    full = [cumulative[i+b]-cumulative[i] for i in range(n-b+1)]
    k, rem = divmod(n, b)
    tail = [cumulative[i+rem]-cumulative[i] for i in range(n-b+1)] if rem else []
    # Bound arithmetic effort without silently thinning observations or draws.
    if draws*(k+bool(rem)) > 5_000_000:
        return {**result, "status": "RESAMPLING_BUDGET_EXCEEDED"}
    rng = random.Random(config["seed"])
    sample = [(sum(rng.choice(full) for _ in range(k)) + (rng.choice(tail) if rem else 0))/n
              for _ in range(draws)]
    interval = [percentile(sample, .025), percentile(sample, .975)]
    if interval[1]-interval[0] <= 1e-12:
        return {**result, "status": "DEGENERATE_RESAMPLING"}
    return {**result, "status": "DESCRIPTIVE_INTERVAL", "interval": interval}


def drift(rows, config):
    """Compare two adjacent registered calendar windows ending at latest scored origin."""
    w = config["drift_window"]
    result = {"window": w, "anchor": rows[-1]["origin"] if rows else None,
              "brier_change": None, "gain_change": None, "frequency_change": None}
    if len(rows) < 2*w:
        return {**result, "status": "INSUFFICIENT_WINDOW_COVERAGE"}
    selected = rows[-2*w:]
    if any(r["origin"] != l["origin"]+1 for l,r in zip(selected, selected[1:])):
        return {**result, "status": "INCOMPLETE_CALENDAR_WINDOWS"}
    def metrics(items):
        return {"start": items[0]["origin"], "end": items[-1]["origin"], "n": len(items),
                "augmented_brier": mean(r["augmented_loss"] for r in items),
                "gain": mean(gain(r) for r in items),
                "observed_frequency": mean(r["outcome"] for r in items)}
    prior, recent = metrics(selected[:w]), metrics(selected[w:])
    brier_change = recent["augmented_brier"]-prior["augmented_brier"]
    gain_change = recent["gain"]-prior["gain"]
    flags = []
    if brier_change >= config["brier_deterioration"]:
        flags.append("AUGMENTED_LOSS_DETERIORATED")
    if gain_change <= -config["gain_deterioration"]:
        flags.append("INCREMENTAL_GAIN_DETERIORATED")
    return {**result, "status": "REVIEW_DETERIORATION" if flags else "NO_REGISTERED_DETERIORATION_FLAG",
            "prior": prior, "recent": recent, "flags": flags, "brier_change": brier_change,
            "gain_change": gain_change, "frequency_change": recent["observed_frequency"]-prior["observed_frequency"]}


def diagnose(reg, data, scored, pending, skipped):
    config = policy(reg)
    first = reg["first_origin"]
    latest = max(data, default=first-1)
    expected = max(0, latest-first+1)
    coverage = {"first_origin": first, "last_observed_period": latest if data else None,
                "calendar_origins": expected, "missing_origin_periods": expected-len(scored)-len(pending)-len(skipped),
                "scored": len(scored), "skipped": len(skipped),
                "missing_historical_targets": sum(row["target"] <= latest for row in pending),
                "future_targets": sum(row["target"] > latest for row in pending)}
    count = config["calibration_bins"] if config else 5
    return {"authority": "DESCRIPTIVE_ONLY", "coverage": coverage,
            "calibration": {k: calibration(scored,k,count) for k in ("baseline","augmented","climatology")},
            "calibration_policy": "REGISTERED" if config else "DEFAULT_DESCRIPTIVE_FIVE_BINS",
            "dependence": dependence_sensitivity(scored,config) if config else {"status":"NOT_REGISTERED","interval":None},
            "drift": drift(scored,config) if config else {"status":"NOT_REGISTERED"},
            "limit": "Reliability bins are sample descriptions. The moving-block percentile range is a sensitivity diagnostic, not a confidence bound. Window flags are not tests of statistical significance; verify source and exposure changes. No prospective or scientific acceptance is established."}
