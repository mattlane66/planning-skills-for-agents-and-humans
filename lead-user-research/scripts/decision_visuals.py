"""Decision graphics derived only from the outward-safe frontier projection."""

from html import escape
from decision_actions import render_html as render_actions, markdown_lines as action_lines
from decision_measurements import render_html as render_measurements, markdown_lines as measurement_lines
from decision_transfer_visuals import render_html as render_transfer, markdown_lines as transfer_lines


def refs(node, relation, nodes, kind, statuses=None):
    return sorted({anchor for anchor in node["refs"].get(relation, [])
                   if anchor in nodes and nodes[anchor]["kind"] == kind
                   and (statuses is None or nodes[anchor]["fields"].get("epistemic_label") in statuses)})


def select(study):
    """Return chart-ready rows; counts are record counts, never prevalence."""
    if not study.get("decision_result", {}).get("status"):
        return []
    nodes = {node["anchor"]: node for node in study["records"]}
    needs, hypotheses = [], []
    for node in nodes.values():
        fields = node["fields"]
        if node["kind"] == "Need":
            support = refs(node, "finding_ids", nodes, "Finding", {"VERIFIED", "INFERRED"})
            opposing = refs(node, "contradictions", nodes, "Finding")
            if support or opposing:
                needs.append({"anchor": node["anchor"], "label": fields.get("statement", node["id"]),
                              "status": fields.get("concept_gate_status", "UNKNOWN"),
                              "series": [support, opposing]})
        elif node["kind"] == "Hypothesis":
            support = refs(node, "evidence_for", nodes, "Evidence")
            opposing = refs(node, "evidence_against", nodes, "Evidence")
            if support or opposing:
                hypotheses.append({"anchor": node["anchor"], "label": fields.get("claim", node["id"]),
                                   "status": fields.get("status", "UNKNOWN"),
                                   "series": [support, opposing]})
    charts = []
    if needs:
        charts.append({
            "family": "need_evidence",
            "question": "Which needs have support, and where are there contradictions?",
            "unit": "Distinct linked finding records per need",
            "series": ["Verified or inferred supporting findings", "Recorded contradictory findings"],
            "rows": needs,
            "interpretation": "A larger bar means more linked finding records, not greater need intensity, prevalence or market demand. Findings may share original evidence; a record can occur on both sides. Zero means none recorded in the visible links.",
            "implication": "Compare the gate status and underlying findings before deciding which need merits concept work or further evidence.",
        })
    if hypotheses:
        charts.append({
            "family": "hypothesis_evidence",
            "question": "Which hypotheses have been challenged?",
            "unit": "Distinct linked evidence records per hypothesis",
            "series": ["Evidence for", "Evidence against"],
            "rows": hypotheses,
            "interpretation": "Counts show recorded references, not independent observations, causal strength, likelihood or confidence. A record may occur on both sides. Zero means none recorded in the visible links.",
            "implication": "Inspect contrary evidence and the recorded hypothesis status before choosing the next discriminating test.",
        })
    return charts


def render(studies, *, families=None):
    """Use the existing record anchors for evidence drill-down; no raw state or scripts."""
    out = []
    esc = lambda v: escape(str(v), quote=True)
    for study in studies:
        charts, fits = select(study), matrices(study)
        transfer = study.get("transfer_graphics")
        measurements = study.get("measurement_graphics")
        actions = study.get("action_graphics")
        if families is not None:
            charts = [chart for chart in charts if chart["family"] in families]
            fits = fits if "fit" in families else []
            transfer = transfer if "transfer" in families else None
            measurements = measurements if "measurements" in families else None
            actions = actions if "actions" in families else None
        if not charts and not fits and not transfer and not measurements and not actions:
            continue
        nodes = {n["anchor"]: n for n in study["records"]}
        out.append('<section class="decision-visuals" aria-label="Decision evidence graphics">')
        if families is None:
            out.append('<h2>Decision evidence graphics — ' + esc(study["decision"].get("domain", study["id"])) + '</h2>')
        if study.get("scope") != "LIVE_STUDY":
            out.append('<p><strong>Non-empirical or unclassified study. Do not interpret these counts as live evidence.</strong></p>')
        out.append(render_actions(actions))
        out.append(render_measurements(measurements))
        for chart in charts:
            rows = chart["rows"]
            scale = max(1, max(len(series) for row in rows for series in row["series"]))
            out.append('<figure class="decision-chart"><h3>' + esc(chart["question"]) + '</h3>')
            out.append('<p class="where">' + esc(chart["unit"]) + '</p>')
            for row in rows:
                out.append('<div class="decision-chart-row"><a href="#' + esc(row["anchor"]) + '">' + esc(row["label"]) +
                           '</a> <span class="where">— ' + esc(row["status"]) + '</span>')
                for index, series in enumerate(row["series"]):
                    count = len(series)
                    out.append('<div class="decision-chart-series"><span>' + esc(chart["series"][index]) + '</span> '
                               '<strong>' + str(count) + '</strong></div>')
                    out.append('<div class="decision-chart-track" aria-hidden="true"><div class="decision-chart-bar bar-' +
                               str(index) + '" style="width:' + str(round(100 * count / scale, 3)) + '%"></div></div>')
                    if series:
                        out.append('<p class="where decision-chart-links">' +
                                   ', '.join('<a href="#' + esc(anchor) + '">' + esc(nodes[anchor]["id"]) + '</a>'
                                             for anchor in series) + '</p>')
                out.append('</div>')
            out.append('<figcaption><p>' + esc(chart["interpretation"]) + '</p><p><strong>Decision use:</strong> ' +
                       esc(chart["implication"]) + '</p></figcaption></figure>')
        out.extend(render_matrix(fit, esc) for fit in fits)
        out.append(render_transfer(transfer))
        out.append('</section>')
    return "".join(out)


def matrices(study):
    """Compare recorded PASS requirements with explicitly recorded mechanism fit."""
    if not study.get("decision_result", {}).get("status"):
        return []
    nodes = {n["anchor"]: n for n in study["records"]}
    result = []
    for need in nodes.values():
        if need["kind"] != "Need" or need["fields"].get("concept_gate_status") != "PASS":
            continue
        anchor = need["anchor"]
        criteria = [n for n in nodes.values() if n["kind"] == "Research fit criterion"
                    and n["fields"].get("status") == "PASS" and anchor in n["refs"].get("need_id", [])]
        concepts = [n for n in nodes.values() if n["kind"] == "Research mechanism"
                    and anchor in n["refs"].get("need_id", [])]
        if not criteria or len(concepts) < 2:
            continue
        rows = []
        for criterion in criteria:
            cells = []
            for concept in concepts:
                positive = criterion["anchor"] in concept["refs"].get("requirement_ids", [])
                negative = criterion["anchor"] in concept["refs"].get("criteria_not_met", [])
                cells.append("MET" if positive and not negative else "NOT MET" if negative and not positive else "UNKNOWN")
            rows.append({"anchor": criterion["anchor"], "label": criterion["fields"].get("requirement", criterion["id"]),
                         "cells": cells})
        result.append({"anchor": anchor, "label": need["fields"].get("statement", need["id"]),
                       "concepts": [{"anchor": c["anchor"], "label": c["fields"].get("mechanism", c["id"]),
                                     "status": c["fields"].get("selection_status", "UNKNOWN")} for c in concepts],
                       "rows": rows})
    return result


FIT_LIMIT = ("Cells are recorded research-local fit judgments, not measured product performance. "
             "Unknown or conflicting links remain UNKNOWN. Do not sum cells or select a mechanism automatically.")
FIT_ACTION = "Compare unmet requirements, assumptions and evidence before human mechanism selection or a discriminating test."


def markdown_lines(study, esc):
    """The canonical brief records the same numbers and cells as the interactive view."""
    charts, fits = select(study), matrices(study)
    transfer = study.get("transfer_graphics")
    measurements = study.get("measurement_graphics")
    actions = study.get("action_graphics")
    if not charts and not fits and not transfer and not measurements and not actions:
        return []
    nodes = {n["anchor"]: n for n in study["records"]}
    lines = ["## Decision evidence comparisons", ""]
    if study.get("scope") != "LIVE_STUDY":
        lines += ["Non-empirical or unclassified study. Do not interpret these counts as live evidence.", ""]
    lines += action_lines(actions, esc)
    lines += measurement_lines(measurements, esc)
    for chart in charts:
        lines += ["### " + esc(chart["question"]), "", esc(chart["unit"]), "",
                  "| Record | Recorded status | " + " | ".join(esc(s) for s in chart["series"]) + " |",
                  "| --- | --- | --- | --- |"]
        for row in chart["rows"]:
            values = [esc(nodes[row["anchor"]]["id"] + " — " + row["label"]), esc(row["status"])]
            for series in row["series"]:
                values.append(str(len(series)) + (" (" + ", ".join(esc(nodes[a]["id"]) for a in series) + ")" if series else ""))
            lines.append("| " + " | ".join(values) + " |")
        lines += ["", esc(chart["interpretation"]), "", "**Decision use:** " + esc(chart["implication"]), ""]
    for fit in fits:
        lines += ["### Which mechanisms meet the recorded requirements?", "", esc(fit["label"]), "",
                  "| Requirement | " + " | ".join(esc(nodes[c["anchor"]]["id"] + " — " + c["label"] + " (" + c["status"] + ")") for c in fit["concepts"]) + " |",
                  "| --- |" + " --- |" * len(fit["concepts"])]
        for row in fit["rows"]:
            lines.append("| " + esc(nodes[row["anchor"]]["id"] + " — " + row["label"]) + " | " + " | ".join(row["cells"]) + " |")
        lines += ["", FIT_LIMIT, "", "**Decision use:** " + FIT_ACTION, ""]
    lines += transfer_lines(transfer, esc)
    return lines


def render_matrix(fit, esc):
    def link(anchor, label):
        return '<a href="#' + esc(anchor) + '">' + esc(label) + '</a>'
    out = ['<figure class="decision-chart"><h3>Which mechanisms meet the recorded requirements?</h3><p>' +
           link(fit["anchor"], fit["label"]) + '</p><div class="decision-matrix"><table><thead><tr><th scope="col">Requirement</th>']
    for concept in fit["concepts"]:
        out.append('<th scope="col">' + link(concept["anchor"], concept["label"]) + '<p class="where">' +
                   esc(concept["status"]) + '</p></th>')
    out.append('</tr></thead><tbody>')
    for row in fit["rows"]:
        out.append('<tr><th scope="row">' + link(row["anchor"], row["label"]) + '</th>')
        for value in row["cells"]:
            style = {"MET": "met", "NOT MET": "not-met", "UNKNOWN": "unknown"}[value]
            out.append('<td class="fit-' + style + '">' + value + '</td>')
        out.append('</tr>')
    out.append('</tbody></table></div><figcaption><p>' + FIT_LIMIT +
               '</p><p><strong>Decision use:</strong> ' + FIT_ACTION + '</p></figcaption></figure>')
    return "".join(out)
