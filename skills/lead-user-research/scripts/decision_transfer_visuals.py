"""Decision-focused visual comparisons of validated transfer/propagation records."""

from html import escape
from study_fingerprint import canonical_digest

GROUPS = ("LEAD", "CURRENT_NEED", "COMPARISON")
CODES = ("PRESENT", "ABSENT", "UNKNOWN")
STYLE = """
.transfer-chart{margin:1.5rem 0;padding:1rem 0;border-top:1px solid #bbbfb2}
.transfer-chart figcaption{font-size:.9rem}.transfer-chart h4{margin:1rem 0 .35rem}
.transfer-track{display:flex;height:1rem;background:#eee}.transfer-track span{display:block;height:100%}
.transfer-present{background:#507991}.transfer-absent{background:#b5bfb8}.transfer-unknown{background:#c89c63}
.transfer-chart .row-label{margin:.4rem 0;font-size:.9rem;overflow-wrap:anywhere}
.transfer-chart svg{width:100%;height:auto;display:block;max-width:700px}
.transfer-table{overflow-x:auto}.transfer-table table{border-collapse:collapse;width:100%}
.transfer-table th,.transfer-table td{border-bottom:1px solid #bbb;padding:.4rem;text-align:left;vertical-align:top}
.transfer-chart .transfer-brier{height:.65rem;background:#507991}
"""


def approval_valid(packet):
    review = packet.get("decision_reporting")
    if not isinstance(review, dict):
        return False
    rationale = review.get("rationale")
    return (review.get("approved_by_human") is True and isinstance(rationale, str) and bool(rationale.strip())
            and review.get("basis_digest") == canonical_digest({k: v for k, v in packet.items()
                                                                  if k != "decision_reporting"}))


def project_transfer(packet, result, visible=None, clean=None):
    """Use evaluated packet/result, with no person, source-channel or episode keys in the projection.

    When visible is supplied, every cited record must be a visible evidence node.
    Outward figures additionally require an exact, explicit reporting approval.
    """
    if visible is not None and not approval_valid(packet):
        return {"status": "REPORTING_REVIEW_REQUIRED"}
    clean = clean or (lambda text: text)
    def label(value):
        return clean(value) or "Withheld"
    def supported(refs):
        return visible is None or all(ref in visible for ref in refs)
    def links(refs):
        return [{"id": ref, "anchor": visible[ref] if visible is not None else None}
                for ref in sorted(set(refs))]

    cohorts, omissions = [], []
    for stratum, dimensions in sorted(result["population"]["stratum_codes"].items()):
        for dimension, groups in sorted(dimensions.items()):
            slabel, dlabel = label(stratum), label(dimension)
            if "Withheld" in (slabel, dlabel):
                omissions.append("Cohort labels withheld.")
                continue
            rows = []
            for group in GROUPS:
                if group not in groups:
                    continue
                counts = groups[group]
                refs = [ref for row in packet["cohorts"]
                        if row["stratum"] == stratum and row["group"] == group
                        for ref in row["evidence_refs"]]
                if not supported(refs):
                    rows = []
                    omissions.append("A cohort comparison has non-visible evidence.")
                    break
                rows.append({"group": group, "counts": {k: counts[k] for k in CODES},
                             "n": sum(counts[k] for k in CODES), "refs": links(refs)})
            if rows:
                cohorts.append({"stratum": slabel, "dimension": dlabel, "rows": rows,
                                "missing": [group for group in GROUPS if group not in groups]})

    reg = packet["registration"]
    series = []
    for key in ("lead", "mainstream"):
        measure = label(reg[key + "_measure"])
        if measure == "Withheld":
            omissions.append("A registered measure label was withheld.")
            continue
        rows = sorted(packet["series"], key=lambda row: row["period"])
        if not rows:
            continue
        if not all(supported(row[key]["evidence_refs"]) for row in rows):
            omissions.append("A time series has non-visible evidence.")
            continue
        series.append({"channel": key, "measure": measure, "period_unit": reg["period_unit"],
                       "rows": [{"period": row["period"], "count": row[key]["count"],
                                 "eligible": row[key]["eligible"], "available": row[key]["available"],
                                 "refs": links(row[key]["evidence_refs"])} for row in rows]})

    diagnostic = result["forecast"]
    forecast = None
    all_refs = [ref for row in packet["series"] for key in ("lead", "mainstream")
                for ref in row[key]["evidence_refs"]]
    if diagnostic["scored"] and supported(all_refs):
        forecast = {"n": len(diagnostic["scored"]), "pending": len(diagnostic["pending"]),
                    "skipped": len(diagnostic["skipped"]), "refs": links(all_refs),
                    "scores": [{"label": title, "score": diagnostic[key]} for title, key in (
                        ("Mainstream only", "baseline_brier"), ("Lead-user augmented", "augmented_brier"),
                        ("Persistence", "persistence_brier"), ("Climatology", "climatology_brier"))
                               if diagnostic.get(key) is not None]}
    elif diagnostic["scored"]:
        omissions.append("Forecast comparison has non-visible evidence.")
    return {"status": "ANALYTICAL_ONLY", "cohorts": cohorts, "series": series,
            "forecast": forecast, "omissions": sorted(set(omissions))}


COHORT_LIMIT = ("Purposively recruited, outcome-defined groups. Bars partition all recorded episodes "
                "within a group/stratum/code; unknown is explicit, and missing groups are not zeros. "
                "These proportions do not estimate need prevalence, effects or population representativeness.")
COHORT_ACTION = ("Inspect shared and contrasting characteristics and recruit missing comparison cases "
                 "before asserting that a lead-user finding transfers to the target market.")
SERIES_LIMIT = ("Observed recorded numerator / eligible denominator per registered channel, not market prevalence "
                "or forecasts. Channels may measure different things. Missing periods are not connected.")
SERIES_ACTION = ("Inspect whether the registered signals move in a way that warrants a prospective propagation test.")
FORECAST_LIMIT = ("Retrospective paired rolling-origin Brier loss, rounded to four decimals; lower is better. "
                  "This is not prospective predictive validity or evidence of causation.")
FORECAST_ACTION = "Prefer an independently adjudicated prospective comparison before relying on a lead-user forecast."


def render_html(data):
    if not data:
        return ""
    e = lambda value: escape(str(value), quote=True)
    if data["status"] == "REPORTING_REVIEW_REQUIRED":
        return "<p>Measured transfer graphics omitted: explicit reporting review of the exact packet is required. Private diagnostics remain available.</p>"
    if data["status"] != "ANALYTICAL_ONLY":
        return "<p>Measured transfer graphics unavailable: inspect the invalid or stale diagnostic packet.</p>"
    def cite(refs):
        return ", ".join('<a href="#' + e(ref["anchor"]) + '">' + e(ref["id"]) + '</a>'
                         if ref["anchor"] else e(ref["id"]) for ref in refs)
    out = []
    for chart in data["cohorts"]:
        out.append('<figure class="transfer-chart"><h3>Which characteristics are shared across cohorts?</h3><p>' +
                   e(chart["stratum"]) + " · " + e(chart["dimension"]) + "</p>")
        for row in chart["rows"]:
            n = row["n"]
            out.append('<p class="row-label"><strong>' + e(row["group"]) + '</strong> — n=' + str(n) +
                       " · " + " · ".join(k + " " + str(row["counts"][k]) for k in CODES) + "</p>")
            out.append('<div class="transfer-track" aria-hidden="true">' + "".join(
                '<span class="transfer-' + k.lower() + '" style="width:' +
                str(round(100 * row["counts"][k] / n, 4)) + '%"></span>' for k in CODES) + '</div>')
            out.append('<p class="row-label">Evidence: ' + cite(row["refs"]) + "</p>")
        if chart["missing"]:
            out.append("<p>Missing comparison groups: " + e(", ".join(chart["missing"])) + "</p>")
        out.append("<figcaption>" + COHORT_LIMIT + "<p><strong>Decision use:</strong> " + COHORT_ACTION +
                   "</p></figcaption></figure>")
    for chart in data["series"]:
        rows = chart["rows"]
        first, last = rows[0]["period"], rows[-1]["period"]
        def xy(row):
            x = 42 + 620 * (row["period"] - first) / max(1, last - first)
            y = 160 - 140 * row["count"] / row["eligible"]
            return round(x, 3), round(y, 3)
        out.append('<figure class="transfer-chart"><h3>How has the recorded signal changed?</h3><p>' +
                   e(chart["channel"]) + " · " + e(chart["measure"]) + "</p>")
        out.append('<svg viewBox="0 0 700 200" role="img" aria-label="Observed recorded rate over registered periods; exact data in table below">')
        for value in (0, .25, .5, .75, 1):
            y = 160 - 140 * value
            out.append(f'<path d="M42 {y}H662" stroke="#ddd"/><text x="36" y="{y+4}" text-anchor="end" font-size="10">{int(value*100)}%</text>')
        for a, b in zip(rows, rows[1:]):
            if b["period"] == a["period"] + 1:
                x1,y1 = xy(a)
                x2,y2 = xy(b)
                out.append(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="#507991" stroke-width="2" fill="none"/>')
        for row in rows:
            x,y = xy(row)
            out.append(f'<circle cx="{x}" cy="{y}" r="3.5" fill="#507991"/>')
        out.append(f'<text x="42" y="179" font-size="11">{first}</text>')
        if last != first:
            out.append(f'<text x="662" y="179" font-size="11" text-anchor="end">{last}</text>')
        out.append('<text x="352" y="196" font-size="11" text-anchor="middle">Registered ' +
                   e(chart["period_unit"]) + ' index</text></svg>')
        out.append('<details><summary>Exact observations and evidence</summary><div class="transfer-table"><table><thead><tr>'
                   '<th>Period</th><th>Count / eligible</th><th>Available</th><th>Evidence</th></tr></thead><tbody>')
        for row in rows:
            out.append("<tr><td>" + str(row["period"]) + "</td><td>" + str(row["count"]) + " / " +
                       str(row["eligible"]) + "</td><td>" + str(row["available"]) + "</td><td>" +
                       cite(row["refs"]) + "</td></tr>")
        out.append("</tbody></table></div></details><figcaption>" + SERIES_LIMIT +
                   "<p><strong>Decision use:</strong> " + SERIES_ACTION + "</p></figcaption></figure>")
    forecast = data["forecast"]
    if forecast:
        out.append('<figure class="transfer-chart"><h3>Did the lead-user signal improve retrospective prediction?</h3><p>' +
                   str(forecast["n"]) + " paired scored origins · " + str(forecast["pending"]) +
                   " pending · " + str(forecast["skipped"]) + " skipped</p>")
        for row in forecast["scores"]:
            out.append('<p class="row-label">' + e(row["label"]) + " — " + format(row["score"], ".4f") +
                       '</p><div class="transfer-track" aria-hidden="true"><span class="transfer-brier" style="width:' +
                       str(round(100 * row["score"], 4)) + '%"></span></div>')
        out.append("<details><summary>Input and outcome evidence</summary><p>" + cite(forecast["refs"]) +
                   "</p></details><figcaption>" + FORECAST_LIMIT +
                   "<p><strong>Decision use:</strong> " + FORECAST_ACTION + "</p></figcaption></figure>")
    out.extend("<p>" + e(message) + "</p>" for message in data["omissions"])
    return "".join(out)


def markdown_lines(data, esc):
    if not data:
        return []
    if data["status"] == "REPORTING_REVIEW_REQUIRED":
        return ["Measured transfer graphics omitted: explicit reporting review of the exact packet is required. Private diagnostics remain available.", ""]
    if data["status"] != "ANALYTICAL_ONLY":
        return ["Measured transfer graphics unavailable: inspect the invalid or stale diagnostic packet.", ""]
    lines = []
    def cites(refs):
        return ", ".join(esc(ref["id"]) for ref in refs)
    for chart in data["cohorts"]:
        lines += ["### Which characteristics are shared across cohorts?", "",
                  esc(chart["stratum"] + " · " + chart["dimension"]), "",
                  "| Group | n | PRESENT | ABSENT | UNKNOWN | Evidence |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for row in chart["rows"]:
            lines.append("| " + " | ".join([esc(row["group"]), str(row["n"])] +
                         [str(row["counts"][k]) for k in CODES] + [cites(row["refs"])]) + " |")
        if chart["missing"]:
            lines += ["", "Missing comparison groups: " + esc(", ".join(chart["missing"]))]
        lines += ["", COHORT_LIMIT, "", "**Decision use:** " + COHORT_ACTION, ""]
    for chart in data["series"]:
        lines += ["### How has the recorded signal changed?", "",
                  esc(chart["channel"] + " · " + chart["measure"] + " · " + chart["period_unit"]), "",
                  "| Period | Count / eligible | Available | Evidence |", "| --- | --- | --- | --- |"]
        for row in chart["rows"]:
            lines.append(f'| {row["period"]} | {row["count"]} / {row["eligible"]} | {row["available"]} | ' +
                         cites(row["refs"]) + " |")
        lines += ["", SERIES_LIMIT, "", "**Decision use:** " + SERIES_ACTION, ""]
    forecast = data["forecast"]
    if forecast:
        lines += ["### Did the lead-user signal improve retrospective prediction?", "",
                  f'{forecast["n"]} paired scored origins · {forecast["pending"]} pending · {forecast["skipped"]} skipped', "",
                  "| Model | Brier loss |", "| --- | --- |"]
        lines.extend("| " + esc(row["label"]) + " | " + format(row["score"], ".4f") + " |"
                     for row in forecast["scores"])
        lines += ["", "Input and outcome evidence: " + cites(forecast["refs"]), "", FORECAST_LIMIT,
                  "", "**Decision use:** " + FORECAST_ACTION, ""]
    for message in data["omissions"]:
        lines += [esc(message), ""]
    return lines
