#!/usr/bin/env python3
"""Read-only integrated transfer and forecasting diagnostics; never promotes evidence."""
from __future__ import annotations

import argparse
import html
import json
import math
import os
from pathlib import Path
from statistics import mean

from study_fingerprint import canonical_digest, evidence_fingerprint
from research_refinements import claim_can_support_decision
from forecast_diagnostics import policy as diagnostic_policy, diagnose

FILE = "transfer-propagation.json"
GROUPS = ("LEAD", "CURRENT_NEED", "COMPARISON")
DIMENSIONS = ("relationship", "constraint_intensity", "incentive", "access", "target_fit")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(x, lo=0, hi=1):
    return type(x) in (int, float) and math.isfinite(x) and lo <= x <= hi


def integer(x):
    return type(x) is int and x >= 0


def nonempty(x):
    return isinstance(x, str) and bool(x.strip())


def load(root, name):
    return json.loads((root / name).read_text(encoding="utf-8"))


def references(row, known):
    refs = row.get("evidence_refs")
    require(isinstance(refs, list) and bool(refs) and
            all(isinstance(ref, str) and ref in known for ref in refs),
            "missing or unknown atomic evidence references")
    return refs


def population(rows, known, qualified, dimensions=()):
    require(isinstance(rows, list), "cohorts must be a list")
    people = set()
    episodes = set()
    lead_episodes = set()
    used_evidence = set()
    strata = {}
    coded = {}
    require(len(dimensions) == len(set(dimensions)) and all(nonempty(d) for d in dimensions),
            "comparison dimensions must be unique named variables")
    for row in rows:
        refs = set(references(row, known))
        require(not refs & used_evidence, "repeated atomic evidence across cohort episodes")
        used_evidence.update(refs)
        group = row["group"]
        require(group in GROUPS and nonempty(row["stratum"]) and
                nonempty(row["episode_key"]) and nonempty(row["participant_key"]),
                "invalid cohort record")
        require(row["participant_key"] not in people, "duplicate participant across cohorts")
        people.add(row["participant_key"])
        require(row["episode_key"] not in episodes, "duplicate cohort episode")
        episodes.add(row["episode_key"])
        require(type(row["need_observed"]) is bool and
                row["need_observed"] == (group != "COMPARISON"), "cohort outcome mismatch")
        if group == "LEAD":
            require(row.get("lu_ref") in qualified, "lead cohort requires qualified episode")
            require(row["lu_ref"] not in lead_episodes, "duplicate qualified lead episode")
            lead_episodes.add(row["lu_ref"])
        else:
            require(row.get("lu_ref") is None and row.get("independent_recruitment") is True,
                    "target cohort requires separate recruitment")
        require(nonempty(row["exposure"]) and nonempty(row["constraint"]) and
                nonempty(row["outcome"]), "missing comparable episode coding")
        bucket = strata.setdefault(row["stratum"], dict.fromkeys(GROUPS, 0))
        bucket[group] += 1
        values = row.get("codes", {})
        require(set(values) == set(dimensions), "common cohort coding required")
        for key, value in values.items():
            require(value in ("PRESENT", "ABSENT", "UNKNOWN"), "invalid cohort code")
            tally = coded.setdefault(row["stratum"], {}).setdefault(key, {}).setdefault(group, dict.fromkeys(("PRESENT", "ABSENT", "UNKNOWN"), 0))
            tally[value] += 1
    complete = sum(all(v > 0 for v in bucket.values()) for bucket in strata.values())
    return {"counts": {g: sum(b[g] for b in strata.values()) for g in GROUPS},
            "matched_strata": complete, "strata": len(strata),
            "stratum_codes": coded,
            "status": "COMPARE_EPISODES" if complete else "RECRUIT_MISSING_GROUPS",
            "limit": "Purposive, outcome-defined groups; counts are not incidence or effect estimates."}


def analogs(rows, known):
    require(isinstance(rows, list), "analogs must be a list")
    seen = set()
    counts = dict.fromkeys(("INVESTIGATE", "REJECT", "UNKNOWN"), 0)
    for row in rows:
        require(nonempty(row["domain_key"]) and row["domain_key"] not in seen,
                "duplicate or empty analog domain")
        seen.add(row["domain_key"])
        for key in ("abstraction", "relationship", "break_condition", "referral_route",
                    "disanalogy", "adaptation"):
            require(nonempty(row.get(key)), "missing structural mapping: " + key)
        dimensions = row["dimensions"]
        require(set(dimensions) == set(DIMENSIONS), "incomplete domain comparison")
        for item in dimensions.values():
            require(item["status"] in ("SUPPORTED", "CONTRADICTED", "UNKNOWN"),
                    "invalid analogy dimension")
            if item["status"] != "UNKNOWN":
                references(item, known)
        states = [v["status"] for v in dimensions.values()]
        disposition = ("REJECT" if "CONTRADICTED" in states else
                       "UNKNOWN" if "UNKNOWN" in states else "INVESTIGATE")
        counts[disposition] += 1
    return {"counts": counts, "domains": len(seen),
            "limit": "Investigation priority only; even a supported analogy is not target transfer."}


def ridge_predict(train, x, penalty):
    # Solve (X'X + lambda I) beta = X'y, with intercept unpenalized.
    n = len(x)
    a = [[sum(v[i]*v[j] for v, _ in train) + (penalty if i == j and i else 0)
          for j in range(n)] + [sum(v[i]*y for v, y in train)] for i in range(n)]
    for i in range(n):
        k = max(range(i, n), key=lambda j: abs(a[j][i]))
        a[i], a[k] = a[k], a[i]
        require(abs(a[i][i]) > 1e-12, "singular model")
        pivot = a[i][i]
        a[i] = [v/pivot for v in a[i]]
        for j in range(n):
            if j != i:
                f = a[j][i]
                a[j] = [v-f*w for v, w in zip(a[j], a[i])]
    return max(0., min(1., sum(v*a[i][-1] for i, v in enumerate(x))))


def forecasts(reg, rows, known):
    require(isinstance(rows, list), "series must be a list")
    for key in ("population", "need_definition", "mainstream_measure", "lead_measure",
                "period_unit", "coverage_rule", "confounders", "rejection_rule"):
        require(nonempty(reg.get(key)), "missing registration field: " + key)
    h, first, minimum, penalty, threshold, margin = (
        reg[k] for k in ("horizon", "first_origin", "min_train", "ridge", "threshold", "min_brier_gain"))
    require(integer(h) and h > 0 and integer(first) and integer(minimum) and minimum >= 3
            and number(penalty, 1e-6, 1000) and number(threshold) and threshold > 0
            and number(margin) and margin > 0, "invalid forecast registration")
    require(reg["period_unit"] in ("WEEK", "MONTH", "QUARTER"), "unsupported period unit")
    lags = reg.get("history_lags", [])
    require(isinstance(lags, list) and len(lags) <= 24 and
            all(integer(lag) and lag > 0 for lag in lags) and
            len(set(lags)) == len(lags), "invalid registered mainstream history lags")
    seasonal_period = reg.get("seasonal_period")
    require(seasonal_period is None or (integer(seasonal_period) and seasonal_period >= h),
            "invalid seasonal period")
    block_size = reg.get("evaluation_block_size")
    require(block_size is None or (integer(block_size) and block_size >= h),
            "invalid registered evaluation block size")
    diagnostic_policy(reg)
    data = {}
    source_keys = {}
    for row in rows:
        references(row, known)
        p = row["period"]
        require(integer(p) and p not in data, "invalid or duplicate period")
        for prefix in ("mainstream", "lead"):
            v = row[prefix]
            require(integer(v["count"]) and integer(v["eligible"]) and
                    0 <= v["count"] <= v["eligible"] and v["eligible"] > 0
                    and integer(v["available"]) and v["available"] >= p,
                    "invalid counts, denominator or availability")
            references(v, known)
            require(nonempty(v["source_key"]), "missing channel identity")
            require(source_keys.setdefault(prefix, v["source_key"]) == v["source_key"],
                    "channel identity changed; use a successor registration")
        require(row["mainstream"]["source_key"] != row["lead"]["source_key"] and
                not set(row["mainstream"]["evidence_refs"]) & set(row["lead"]["evidence_refs"]),
                "lead and mainstream channels must be distinct")
        data[p] = row
    def features(p, origin):
        row = data.get(p)
        if not row or any(row[k]["available"] > origin for k in ("mainstream", "lead")):
            return None
        history = []
        for lag in lags:
            prior = data.get(p-lag)
            if prior is None or prior["mainstream"]["available"] > origin:
                return None
            value = prior["mainstream"]
            history.append(value["count"]/value["eligible"])
        return [1.] + [row[k]["count"]/row[k]["eligible"] for k in ("mainstream", "lead")] + history

    scored, pending, skipped = [], [], []
    for origin in sorted(p for p in data if p >= first):
        x = features(origin, origin)
        if x is None:
            skipped.append({"origin": origin, "reason": "PREDICTORS_UNAVAILABLE"})
            continue
        train = []
        for p in sorted(k for k in data if k < origin and k+h <= origin):
            fx, target = features(p, p), data.get(p+h)
            if fx is None or target is None or target["mainstream"]["available"] > origin:
                continue
            v = target["mainstream"]
            train.append((fx, int(v["count"]/v["eligible"] >= threshold)))
        if len(train) < minimum:
            skipped.append({"origin": origin, "reason": "INSUFFICIENT_TRAINING"})
            continue
        # Both models train on precisely the same eligible origins and outcomes.
        # The registered mainstream history appears in both models.
        baseline = ridge_predict([(v[:2]+v[3:], y) for v, y in train], x[:2]+x[3:], penalty)
        augmented = ridge_predict(train, x, penalty)
        climatology = mean(y for _, y in train)
        target = data.get(origin+h)
        persistence = float(x[1] >= threshold)
        seasonal = None
        if seasonal_period is not None:
            prior = data.get(origin + h - seasonal_period)
            if prior and prior["mainstream"]["available"] <= origin:
                pv = prior["mainstream"]
                seasonal = float(pv["count"]/pv["eligible"] >= threshold)
        result = {"origin": origin, "target": origin+h, "train_n": len(train),
                  "baseline": baseline, "augmented": augmented, "persistence": persistence,
                  "seasonal": seasonal, "climatology": climatology}
        if target is None:
            pending.append(result)
            continue
        v = target["mainstream"]
        y = int(v["count"]/v["eligible"] >= threshold)
        result.update(outcome=y, baseline_loss=(baseline-y)**2, augmented_loss=(augmented-y)**2,
                      persistence_loss=(persistence-y)**2,
                      climatology_loss=(climatology-y)**2,
                      seasonal_loss=None if seasonal is None else (seasonal-y)**2,
                      false_positive=augmented >= .5 and y == 0,
                      false_negative=augmented < .5 and y == 1)
        scored.append(result)
    gain = mean(r["baseline_loss"]-r["augmented_loss"] for r in scored) if scored else None
    # Calendar-anchored, non-overlapping descriptive blocks, not independent trials.
    # Missing or unresolved origins are never counted as successes or imputed.
    blocks = {}
    if block_size is not None:
        for state, items in (("scored", scored), ("pending", pending), ("skipped", skipped)):
            for item in items:
                start = first + ((item["origin"]-first)//block_size)*block_size
                block = blocks.setdefault(start, {"start": start, "end": start+block_size-1,
                                                  "scored": 0, "pending": 0, "skipped": 0,
                                                  "gains": []})
                block[state] += 1
                if state == "scored":
                    block["gains"].append(item["baseline_loss"]-item["augmented_loss"])
        for block in blocks.values():
            values = block.pop("gains")
            block["brier_gain"] = mean(values) if values else None
            block["complete"] = block["scored"] == block_size
    return {"scored": scored, "pending": pending, "skipped": skipped, "brier_gain": gain,
            "history_lags": lags, "evaluation_block_size": block_size,
            "diagnostics": diagnose(reg, data, scored, pending, skipped),
            "evaluation_blocks": [blocks[k] for k in sorted(blocks)],
            "climatology_brier": mean(r["climatology_loss"] for r in scored) if scored else None,
            "baseline_brier": mean(r["baseline_loss"] for r in scored) if scored else None,
            "augmented_brier": mean(r["augmented_loss"] for r in scored) if scored else None,
            "persistence_brier": mean(r["persistence_loss"] for r in scored) if scored else None,
            "seasonal_paired_n": sum(r["seasonal_loss"] is not None for r in scored),
            "seasonal_brier": mean(r["seasonal_loss"] for r in scored if r["seasonal_loss"] is not None) if any(r["seasonal_loss"] is not None for r in scored) else None,
            "augmented_seasonal_paired_brier": mean(r["augmented_loss"] for r in scored if r["seasonal_loss"] is not None) if any(r["seasonal_loss"] is not None for r in scored) else None,
            "false_positives": sum(r["false_positive"] for r in scored),
            "false_negatives": sum(r["false_negative"] for r in scored),
            "status": ("NO_SCORED_ORIGINS" if gain is None else
                       "DESCRIPTIVE_GAIN" if gain >= margin else "NO_MINIMUM_GAIN"),
            "limit": "Retrospective rolling-origin diagnostic, not a calibrated probability, causal effect, or prospective acceptance."}


def evaluate(root, packet):
    require(packet["version"] == 1, "unsupported packet version")
    require(packet["evidence_digest"] == evidence_fingerprint(root), "stale study evidence binding")
    evidence = load(root, "evidence.json")
    known = {row["evidence_id"]: row for row in evidence
             if row.get("evidence_basis") in ("REAL_HUMAN_TRACE", "REAL_HUMAN_STATEMENT",
                                               "REAL_HUMAN_ARTIFACT", "INDEPENDENT_OBSERVATION", "EVENT_LOG")
             and claim_can_support_decision(row)}
    qualified = {r["lu_id"]: r for r in load(root, "lu_episodes.json") if r.get("status") == "QUALIFIED"}
    reg = packet["registration"]
    require(packet["registration_digest"] == canonical_digest(reg), "registration digest mismatch")
    require(nonempty(reg.get("need_key")) and nonempty(reg.get("sampling_frame")) and
            nonempty(reg.get("recruitment_rule")), "missing need or sampling definition")
    for row in packet["cohorts"]:
        refs = references(row, known)
        if row["group"] == "LEAD":
            require(any(known[ref].get("lu_id") == row.get("lu_ref") for ref in refs),
                    "lead cohort evidence must reference its qualified episode")
        else:
            require(not any(known[ref].get("lu_id") in qualified for ref in refs),
                    "target comparison cannot reuse qualified lead episodes")
    channel_sources = {"mainstream": set(), "lead": set()}
    for row in packet["series"]:
        for k in channel_sources:
            sources = {known[r].get("source_id") for r in references(row[k], known)}
            require(all(nonempty(source) for source in sources), "forecast evidence requires source IDs")
            channel_sources[k].update(sources)
    require(not channel_sources["mainstream"] & channel_sources["lead"],
            "forecast channels require different underlying source IDs across all periods")
    dimensions = reg.get("comparison_dimensions", [])
    require(isinstance(dimensions, list) and (not packet["cohorts"] or bool(dimensions)),
            "cohort comparison requires registered coding dimensions")
    pop = population(packet["cohorts"], known, qualified, dimensions)
    analog = analogs(packet["analogs"], known)
    forecast = forecasts(reg, packet["series"], known)
    next_moves = []
    if pop["matched_strata"] == 0:
        next_moves.append("Recruit missing independently sampled comparison episodes.")
    else:
        next_moves.append("Review comparable episodes and record load-bearing transfer contrasts in needs.json.")
    if analog["counts"]["UNKNOWN"] or not analog["domains"]:
        next_moves.append("Investigate structural analog candidates and disanalogies.")
    if forecast["status"] != "DESCRIPTIVE_GAIN":
        next_moves.append("Investigate missing observations or revise the forecast in a successor registration; retain failures.")
    else:
        next_moves.append("Seek independent prospective replication; descriptive gain is not predictive acceptance.")
    result = {"population": pop, "analogs": analog, "forecast": forecast,
              "next_moves": next_moves, "authority": "ANALYTICAL_ONLY"}
    # Import here to avoid an initialization cycle; actions are purely analytical.
    from transfer_followup import proposals
    result["actions"] = proposals(packet, result)
    return result


def vintage_evidence(root, series):
    """Bind actual referenced evidence/source contents, not just numerical series rows."""
    refs = {ref for row in series for item in (row, row["mainstream"], row["lead"])
            for ref in item["evidence_refs"]}
    evidence = load(root, "evidence.json")
    selected = [row for row in evidence if row["evidence_id"] in refs]
    require(len(selected) == len(refs) and {row["evidence_id"] for row in selected} == refs,
            "sealed evidence references must resolve uniquely")
    source_ids = {row.get("source_id") for row in selected}
    require(all(nonempty(key) for key in source_ids), "sealed evidence requires source IDs")
    sources_path = root / "sources.json"
    sources = None
    if sources_path.exists():
        sources = [row for row in load(root, "sources.json") if row["source_id"] in source_ids]
        require(len(sources) == len(source_ids) and {row["source_id"] for row in sources} == source_ids,
                "sealed source references must resolve uniquely")
        sources.sort(key=lambda row: row["source_id"])
    return {"evidence": canonical_digest(sorted(selected, key=lambda row: row["evidence_id"])),
            "sources": canonical_digest(sources) if sources is not None else None}


def seal_prediction(root, packet, origin):
    """Capture one not-yet-resolved forecast without writing to canonical state."""
    require(integer(origin), "invalid origin")
    result = evaluate(root, packet)
    require(all(row["period"] <= origin and all(row[k]["available"] <= origin
                for k in ("mainstream", "lead")) for row in packet["series"]),
            "seal requires an as-of-only packet")
    matches = [r for r in result["forecast"]["pending"] if r["origin"] == origin]
    require(len(matches) == 1, "origin must be eligible and unresolved")
    body = {"version": 2, "registration": packet["registration"],
            "registration_digest": packet["registration_digest"],
            "evidence_digest": packet["evidence_digest"],
            "input_digest": canonical_digest(packet["series"]),
            "vintage_evidence": vintage_evidence(root, packet["series"]),
            "prediction": matches[0], "custody": "LOCAL_DIGEST_ONLY"}
    return {"receipt": body, "digest": canonical_digest(body)}


def score_prediction(root, packet, sealed, expected):
    """Score stored predictions without refitting; later evidence can be a successor."""
    evaluate(root, packet)
    body = sealed["receipt"]
    require(sealed["digest"] == expected == canonical_digest(body), "forecast receipt digest mismatch")
    require(body["registration_digest"] == packet["registration_digest"] ==
            canonical_digest(body["registration"]), "registration changed")
    require(type(body.get("version")) is int and body["version"] in (1, 2), "unsupported forecast receipt version")
    prediction = body["prediction"]
    origin = prediction["origin"]
    # Refuse revised/missing original vintages; corrections need a new, separately scored registration.
    original = [row for row in packet["series"] if row["period"] <= origin]
    require(canonical_digest(original) == body["input_digest"], "sealed input vintages changed")
    if body["version"] == 2:
        require(vintage_evidence(root, original) == body["vintage_evidence"],
                "sealed evidence or source contents changed")
    provenance = ("BOUND_EVIDENCE_AND_SOURCES" if body["version"] == 2 and body["vintage_evidence"]["sources"] is not None
                  else "BOUND_EVIDENCE_ONLY" if body["version"] == 2 else "LEGACY_SERIES_ONLY")
    require(prediction["target"] == origin + packet["registration"]["horizon"], "target changed")
    target = next((row["mainstream"] for row in packet["series"] if row["period"] == prediction["target"]), None)
    if target is None:
        return {"status": "PENDING", "forecast_digest": expected, "vintage_provenance": provenance}
    y = int(target["count"]/target["eligible"] >= packet["registration"]["threshold"])
    return {"status": "SCORED_LOCAL_RECEIPT", "forecast_digest": expected, "outcome": y,
            "vintage_provenance": provenance,
            "outcome_evidence_digest": packet["evidence_digest"], "outcome_available": target["available"],
            "losses": {k: (prediction[k]-y)**2 for k in ("baseline","augmented","persistence","seasonal","climatology")
                       if prediction.get(k) is not None},
            "custody": "LOCAL_DIGEST_ONLY",
            "limit": "Independent timestamp, origin custody and outcome adjudication still required."}


def inspect(root):
    if not (root / FILE).exists():
        return None, []
    try:
        return evaluate(root, load(root, FILE)), []
    except (ValueError, OSError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        return None, ["transfer-propagation packet invalid or stale: " + str(exc)]


def summary(result):
    pop, analog, forecast = (result[k] for k in ("population", "analogs", "forecast"))
    return [
        "Cohort counts (not prevalence): " + ", ".join(f"{k} {v}" for k,v in pop["counts"].items()),
        f"Matched strata: {pop['matched_strata']} of {pop['strata']}",
        "Analog routes: " + ", ".join(f"{k} {v}" for k,v in analog["counts"].items()),
        f"Forecast: {forecast['status']}; scored {len(forecast['scored'])}; pending {len(forecast['pending'])}; skipped {len(forecast['skipped'])}",
        f"Paired Brier gain: {forecast['brier_gain']}; false positives: {forecast['false_positives']}; false negatives: {forecast['false_negatives']}",
        f"Persistence Brier: {forecast['persistence_brier']}; seasonal paired N: {forecast['seasonal_paired_n']}",
        f"Climatology Brier: {forecast['climatology_brier']}; registered mainstream lags: {forecast['history_lags']}",
        f"Descriptive evaluation blocks: {len(forecast['evaluation_blocks'])}; complete: {sum(b['complete'] for b in forecast['evaluation_blocks'])}",
        f"Calibration (sample only): augmented binned absolute error {forecast['diagnostics']['calibration']['augmented']['binned_absolute_error']}",
        f"Forecast coverage: missing origin periods {forecast['diagnostics']['coverage']['missing_origin_periods']}; missing historical targets {forecast['diagnostics']['coverage']['missing_historical_targets']}",
        f"Window deterioration: {forecast['diagnostics']['drift']['status']}; dependence sensitivity: {forecast['diagnostics']['dependence']['status']}",
        *result["next_moves"],
    ]


def dashboard(result, packet=None):
    from decision_transfer_visuals import STYLE, project_transfer, render_html
    graphics = render_html(project_transfer(packet, result)) if packet is not None else ""
    lines = "".join("<li>"+html.escape(s)+"</li>" for s in summary(result))
    rows = "".join("<tr>"+"".join("<td>"+html.escape(str(r[k]))+"</td>" for k in
                                   ("origin", "target", "baseline", "augmented", "outcome"))+"</tr>"
                   for r in result["forecast"]["scored"])
    return ("<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
            "<title>Transfer and propagation diagnostics</title><style>body{font:16px system-ui;max-width:60rem;margin:2rem auto;padding:1rem}"
            "td,th{padding:.4rem;text-align:left;border-bottom:1px solid #bbb}table{border-collapse:collapse}" + STYLE + "</style>"
            "<h1>Transfer and propagation diagnostics</h1><p>Analytical only; not population or decision evidence.</p><ul>"+lines+
            "</ul>" + graphics + "<table><thead><tr><th>Origin</th><th>Target</th><th>Baseline</th><th>Augmented</th><th>Outcome</th>"
            "</tr></thead><tbody>"+rows+"</tbody></table></html>")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--html", type=Path)
    actions.add_argument("--seal", type=int, metavar="ORIGIN")
    actions.add_argument("--score", type=Path, metavar="RECEIPT")
    parser.add_argument("--receipt", type=Path, help="New private receipt output for --seal")
    parser.add_argument("--expected", help="Independently retained receipt digest for --score")
    args = parser.parse_args()
    result, errors = inspect(args.workspace)
    if errors or result is None:
        parser.error("; ".join(errors) or "no transfer-propagation packet")
    if args.seal is not None:
        if not args.receipt:
            parser.error("--seal requires --receipt")
        out = args.receipt.resolve()
        require(not out.is_relative_to(args.workspace.resolve()), "receipt must be outside the study")
        receipt = seal_prediction(args.workspace, load(args.workspace, FILE), args.seal)
        with out.open("x", encoding="utf-8") as f:
            json.dump(receipt, f, indent=2, allow_nan=False)
        print(receipt["digest"])
    elif args.score:
        if not args.expected:
            parser.error("--score requires --expected")
        sealed = json.loads(args.score.read_text(encoding="utf-8"))
        print(json.dumps(score_prediction(args.workspace, load(args.workspace, FILE), sealed, args.expected), indent=2, allow_nan=False))
    elif args.html:
        out = args.html.resolve()
        require(not out.is_relative_to(args.workspace.resolve()), "dashboard must be outside the study")
        packet = load(args.workspace, FILE)
        result = evaluate(args.workspace, packet)
        fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(dashboard(result, packet))
    else:
        print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
