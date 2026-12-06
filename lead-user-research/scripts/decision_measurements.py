"""Reviewed measured decision comparisons; no inferred scores or evidence promotion."""
from __future__ import annotations

from html import escape
import json
import math
from statistics import median

from research_refinements import claim_can_support_decision
from study_fingerprint import canonical_digest, decision_measurement_basis

FILE = "decision-measurements.json"
FAMILIES = {"BURDEN", "PAIRED_OUTCOME", "WORKAROUND"}
RESPONSES = ("BUILT", "COMBINED", "MANUAL", "ABANDONED", "ACCEPTED", "OTHER", "UNKNOWN")
BASES = {"REAL_HUMAN_TRACE", "REAL_HUMAN_STATEMENT", "REAL_HUMAN_ARTIFACT",
         "INDEPENDENT_OBSERVATION", "EVENT_LOG"}
STYLE = """
.measure-chart{margin:1.5rem 0;padding:1rem 0;border-top:1px solid #bbbfb2}
.measure-chart figcaption{font-size:.9rem}.measure-chart p{overflow-wrap:anywhere}
.measure-track{background:#eee;height:.7rem}.measure-bar{background:#507991;height:100%}
.measure-bar.after{background:#729987}.measure-label{display:flex;justify-content:space-between;gap:1rem;font-size:.9rem;margin:.3rem 0}
.measure-table{overflow-x:auto}.measure-table table{border-collapse:collapse;width:100%}
.measure-table th,.measure-table td{padding:.4rem;border-bottom:1px solid #bbb;text-align:left;vertical-align:top}
"""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 1000


def load(root, name, default):
    path = root / name
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def number(value):
    return (type(value) in (float, int) and math.isfinite(value)
            and 0 <= value <= 1e12)


def approved(packet):
    review = packet.get("review")
    return (isinstance(review, dict) and review.get("approved_by_human") is True
            and text(review.get("rationale"))
            and review.get("packet_digest") == canonical_digest({k: v for k, v in packet.items() if k != "review"}))


def evaluate(root, packet):
    """Validate explicit coding, common measures and provenance against the current study."""
    require(type(packet.get("version")) is int and packet["version"] == 1, "Unsupported measurement version")
    require(packet.get("basis_digest") == decision_measurement_basis(root), "Stale measurement basis")
    require(load(root, "manifest.json", {}).get("fixture_type") == "NONE", "Measured comparisons require live study")
    outcome = load(root, "decision_outcome.json", {})
    actions = {a["action_id"] for a in outcome.get("action_now", [])}
    require(outcome.get("status") and actions, "Recorded decision and action required")
    targets = {row[key] for name, key in (("needs.json", "need_id"), ("findings.json", "finding_id"),
               ("hypotheses.json", "hypothesis_id"), ("observability.json", "observability_id"))
               for row in load(root, name, [])}
    evidence = {e["evidence_id"]: e for e in load(root, "evidence.json", [])}
    sources = {s["source_id"]: s for s in load(root, "sources.json", [])}
    charts = packet["comparisons"]
    require(isinstance(charts, list) and 0 < len(charts) <= 12, "One to twelve comparisons required")
    seen = set()
    for chart in charts:
        cid = chart["comparison_id"]
        family = chart["family"]
        require(text(cid) and cid not in seen and family in FAMILIES, "Invalid or duplicate comparison")
        seen.add(cid)
        require(all(text(chart.get(k)) for k in ("measure", "unit", "denominator", "sampling_frame", "method", "limit")),
                "Common measure, unit, denominator, sampling frame, method and limit required")
        require(chart.get("measurement_basis") in {"OBSERVED_QUANTITY", "REPORTED_QUANTITY", "REVIEWED_BEHAVIOR_CODE"},
                "Explicit measurement basis required")
        require((family == "WORKAROUND") == (chart["measurement_basis"] == "REVIEWED_BEHAVIOR_CODE"),
                "Measurement basis does not match family")
        require(chart.get("direction") in {"LOWER_BETTER", "HIGHER_BETTER", "DESCRIPTIVE_ONLY"},
                "Explicit interpretation direction required")
        if family == "WORKAROUND":
            require(chart["direction"] == "DESCRIPTIVE_ONLY" and chart["unit"] == "episodes",
                    "Workaround codes require descriptive episode counts")
        action_refs = chart["action_refs"]
        require(isinstance(action_refs, list) and action_refs and len(set(action_refs)) == len(action_refs)
                and all(a in actions for a in action_refs), "Comparison must support an existing recorded action")
        rows = chart["observations"]
        require(isinstance(rows, list) and 0 < len(rows) <= 160, "Bounded observed roster required")
        keys, used = set(), set()
        for row in rows:
            target, case = row["target_ref"], row["case_key"]
            require(target in targets and text(case) and (target, case) not in keys,
                    "Unknown target or repeated case within target")
            keys.add((target, case))
            refs = row["evidence_refs"]
            require(isinstance(refs, list) and refs and len(set(refs)) == len(refs)
                    and not used.intersection(refs), "Distinct evidence per observation required")
            used.update(refs)
            for eid in refs:
                ev = evidence.get(eid, {})
                require(ev.get("evidence_basis") in BASES and claim_can_support_decision(ev)
                        and sources.get(ev.get("source_id"), {}).get("coverage") in {"FULL", "PARTIAL"},
                        "Measurement requires real human evidence from an accessible source")
            if family == "BURDEN":
                require("value" in row and (row["value"] is None or number(row["value"])),
                        "Burden requires measured nonnegative quantity or explicit null")
            elif family == "PAIRED_OUTCOME":
                require(all(k in row and (row[k] is None or number(row[k])) for k in ("before", "after")),
                        "Paired outcome requires measured quantities or explicit null")
                require(text(row.get("pair_context")), "Comparable within-case before/after context required")
            else:
                require(row.get("response") in RESPONSES, "Unknown workaround code")
    return charts


def inspect(root):
    if not (root / FILE).exists():
        return None, []
    try:
        packet = load(root, FILE, {})
        return (packet, evaluate(root, packet)), []
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
        return None, ["Decision measurement packet invalid or stale; repair or archive before use."]


def project(root, nodes, clean):
    """Publish only explicitly approved, visible comparisons. Never export private case keys."""
    inspected, errors = inspect(root)
    if errors:
        return {"status": "INVALID_OR_STALE"}
    if inspected is None:
        return None
    packet, charts = inspected
    if not approved(packet):
        return {"status": "REPORTING_REVIEW_REQUIRED"}
    visible = {node["id"]: node for node in nodes}
    result, omissions = [], 0
    for chart in charts:
        labels = {k: clean(chart[k]) for k in ("measure", "unit", "denominator", "sampling_frame", "method", "limit")}
        if any(not v or v == "Withheld" or v != chart[k] for k, v in labels.items()):
            omissions += 1
            continue
        rows = chart["observations"]
        if any(row["target_ref"] not in visible or any(e not in visible or visible[e]["kind"] != "Evidence"
                                                       for e in row["evidence_refs"]) for row in rows):
            omissions += 1
            continue
        groups = {}
        for row in rows:
            target = row["target_ref"]
            node = visible[target]
            label = next((node["fields"].get(k) for k in ("statement", "claim", "question")
                          if node["fields"].get(k)), target)
            group = groups.setdefault(target, {"id": target, "anchor": node["anchor"], "label": label, "rows": []})
            projected = {"refs": [{"id": e, "anchor": visible[e]["anchor"]} for e in sorted(row["evidence_refs"])]}
            family = chart["family"]
            for key in {"BURDEN": ("value",), "PAIRED_OUTCOME": ("before", "after"), "WORKAROUND": ("response",)}[family]:
                projected[key] = row[key]
            group["rows"].append(projected)
        summaries = []
        for group in groups.values():
            roster = group["rows"]
            group["n"] = len(roster)
            if chart["family"] == "BURDEN":
                vals = [row["value"] for row in roster if row["value"] is not None]
                group.update(known=len(vals), unknown=len(roster)-len(vals), values=[median(vals)] if vals else [None])
            elif chart["family"] == "PAIRED_OUTCOME":
                complete = [row for row in roster if row["before"] is not None and row["after"] is not None]
                group.update(known=len(complete), unknown=len(roster)-len(complete),
                             values=[median([r[k] for r in complete]) for k in ("before", "after")] if complete else [None, None],
                             paired_delta=median([r["after"]-r["before"] for r in complete]) if complete else None)
            else:
                counts = {k: sum(row["response"] == k for row in roster) for k in RESPONSES}
                group.update(known=len(roster)-counts["UNKNOWN"], unknown=counts["UNKNOWN"],
                             values=[counts[k] for k in RESPONSES])
            summaries.append(group)
        result.append({**labels, "family": chart["family"], "measurement_basis": chart["measurement_basis"],
                       "direction": chart["direction"], "action_refs": sorted(chart["action_refs"]), "groups": summaries})
    return {"status": "ANALYTICAL_ONLY", "charts": result, "omitted": omissions}


QUESTIONS = {
    "BURDEN": "How large is the recorded burden?",
    "PAIRED_OUTCOME": "How do observed outcomes differ before and after the response?",
    "WORKAROUND": "What responses have people actually tried?",
}
LIMITS = {
    "BURDEN": "Median of known recorded case quantities. Unknown cases are not zero. Purposive case data do not establish market prevalence, importance or willingness to pay.",
    "PAIRED_OUTCOME": "Before and after medians use the same complete pairs; the median within-case change is reported separately. Incomplete pairs are excluded from both medians, not imputed. Observational changes do not establish causal effects or future product value.",
    "WORKAROUND": "One reviewed response code per recorded case per target. Counts include explicit unknowns; cases may overlap across targets and do not establish population prevalence or demand.",
}
ACTIONS = {
    "BURDEN": "Use the measured burden to decide whether further investigation of the recorded problem is warranted.",
    "PAIRED_OUTCOME": "Compare actual changes and contextual limits before deciding which existing response warrants a discriminating test.",
    "WORKAROUND": "Inspect costly or abandoned responses and the conditions under which they occurred before selecting another research activity.",
}


def fmt(value):
    return "UNKNOWN" if value is None else str(value)


def labels(family):
    return {"BURDEN": ("Median",), "PAIRED_OUTCOME": ("Before median", "After median"),
            "WORKAROUND": RESPONSES}[family]


def message(data):
    return {"INVALID_OR_STALE": "Measured decision comparisons unavailable: invalid or stale packet.",
            "REPORTING_REVIEW_REQUIRED": "Measured decision comparisons omitted: exact-packet human reporting review required."}.get(data["status"])


def render_html(data):
    if not data:
        return ""
    e = lambda v: escape(str(v), quote=True)
    if message(data):
        return "<p>" + message(data) + "</p>"
    out = []
    for chart in data["charts"]:
        family = chart["family"]
        scale = max([v for group in chart["groups"] for v in group["values"] if v is not None] + [0]) or 1
        out.append('<figure class="measure-chart"><h3>' + QUESTIONS[family] + '</h3>')
        out.append("<p><strong>" + e(chart["measure"]) + "</strong> · " + e(chart["unit"]) + " per " +
                   e(chart["denominator"]) + " · " + e(chart["measurement_basis"]) + "</p>")
        out.append("<p>" + e(chart["sampling_frame"]) + " · " + e(chart["method"]) + " · " + e(chart["direction"]) + "</p>")
        for group in chart["groups"]:
            out.append('<h4><a href="#' + e(group["anchor"]) + '">' + e(group["label"]) + "</a></h4>")
            out.append("<p>Recorded cases: " + str(group["n"]) + " · known/complete: " + str(group["known"]) +
                       " · unknown/incomplete: " + str(group["unknown"]) + "</p>")
            for i, (name, value) in enumerate(zip(labels(family), group["values"])):
                out.append('<div class="measure-label"><span>' + e(name) + '</span><strong>' + e(fmt(value)) + '</strong></div>')
                if value is not None:
                    out.append('<div class="measure-track" aria-hidden="true"><div class="measure-bar' +
                               (' after' if i == 1 and family == "PAIRED_OUTCOME" else '') + '" style="width:' +
                               str(round(100*value/scale, 4)) + '%"></div></div>')
            if family == "PAIRED_OUTCOME":
                out.append("<p>Median within-case change (after − before): " + e(fmt(group["paired_delta"])) + "</p>")
            out.append('<details><summary>Recorded values and evidence</summary><div class="measure-table"><table><thead><tr><th>Case</th>')
            keys = {"BURDEN": ("value",), "PAIRED_OUTCOME": ("before", "after"), "WORKAROUND": ("response",)}[family]
            out.extend("<th>" + e(key) + "</th>" for key in keys)
            out.append("<th>Evidence</th></tr></thead><tbody>")
            for i, row in enumerate(group["rows"], 1):
                links = ", ".join('<a href="#' + e(ref["anchor"]) + '">' + e(ref["id"]) + '</a>' for ref in row["refs"])
                out.append("<tr><td>" + str(i) + "</td>" + "".join("<td>" + e(fmt(row[k])) + "</td>" for k in keys) +
                           "<td>" + links + "</td></tr>")
            out.append("</tbody></table></div></details>")
        out.append("<figcaption><p>" + LIMITS[family] + " " + e(chart["limit"]) + "</p><p><strong>Decision use:</strong> " +
                   ACTIONS[family] + " Recorded action(s): " + e(", ".join(chart["action_refs"])) + "</p></figcaption></figure>")
    if data["omitted"]:
        out.append("<p>" + str(data["omitted"]) + " measured comparisons omitted because labels or evidence were not outward-visible.</p>")
    return "".join(out)


def markdown_lines(data, esc):
    if not data:
        return []
    if message(data):
        return [message(data), ""]
    lines = []
    for chart in data["charts"]:
        family = chart["family"]
        lines += ["### " + QUESTIONS[family], "",
                  esc(chart["measure"] + " · " + chart["unit"] + " per " + chart["denominator"] + " · " + chart["measurement_basis"]), "",
                  esc(chart["sampling_frame"] + " · " + chart["method"] + " · " + chart["direction"]), "",
                  "| Target | Cases | Known/complete | Unknown/incomplete | " + " | ".join(labels(family)) +
                  (" | Median within-case change" if family == "PAIRED_OUTCOME" else "") + " |",
                  "| --- | --- | --- | --- |" + " --- |" * (len(labels(family)) + (family == "PAIRED_OUTCOME"))]
        for group in chart["groups"]:
            vals = [esc(group["id"] + " — " + group["label"]), str(group["n"]), str(group["known"]), str(group["unknown"])]
            vals += [fmt(v) for v in group["values"]]
            if family == "PAIRED_OUTCOME":
                vals.append(fmt(group["paired_delta"]))
            lines.append("| " + " | ".join(vals) + " |")
        keys = {"BURDEN": ("value",), "PAIRED_OUTCOME": ("before", "after"), "WORKAROUND": ("response",)}[family]
        for group in chart["groups"]:
            lines += ["", "**Recorded values and evidence — " + esc(group["id"]) + "**", "",
                      "| Case | " + " | ".join(keys) + " | Evidence |",
                      "| --- |" + " --- |" * (len(keys)+1)]
            for i, row in enumerate(group["rows"], 1):
                lines.append("| " + " | ".join([str(i)] + [fmt(row[k]) for k in keys] +
                             [", ".join(esc(ref["id"]) for ref in row["refs"])]) + " |")
        lines += ["", LIMITS[family] + " " + esc(chart["limit"]), "",
                  "**Decision use:** " + ACTIONS[family] + " Recorded action(s): " + esc(", ".join(chart["action_refs"])), ""]
    if data["omitted"]:
        lines += [str(data["omitted"]) + " measured comparisons omitted because labels or evidence were not outward-visible.", ""]
    return lines
