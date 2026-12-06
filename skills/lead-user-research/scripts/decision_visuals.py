"""Decision graphics derived only from the outward-safe frontier projection."""

from html import escape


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
            "question": "Which needs have support, and where are there contradictions?",
            "unit": "Distinct linked finding records per need",
            "series": ["Verified or inferred supporting findings", "Recorded contradictory findings"],
            "rows": needs,
            "interpretation": "A larger bar means more linked finding records, not greater need intensity, prevalence or market demand. Findings may share original evidence; a record can occur on both sides. Zero means none recorded in the visible links.",
            "implication": "Compare the gate status and underlying findings before deciding which need merits concept work or further evidence.",
        })
    if hypotheses:
        charts.append({
            "question": "Which hypotheses have been challenged?",
            "unit": "Distinct linked evidence records per hypothesis",
            "series": ["Evidence for", "Evidence against"],
            "rows": hypotheses,
            "interpretation": "Counts show recorded references, not independent observations, causal strength, likelihood or confidence. A record may occur on both sides. Zero means none recorded in the visible links.",
            "implication": "Inspect contrary evidence and the recorded hypothesis status before choosing the next discriminating test.",
        })
    return charts


def render(studies):
    """Use the existing record anchors for evidence drill-down; no raw state or scripts."""
    out = []
    esc = lambda v: escape(str(v), quote=True)
    for study in studies:
        charts = select(study)
        if not charts:
            continue
        nodes = {n["anchor"]: n for n in study["records"]}
        out.append('<section class="decision-visuals" aria-label="Decision evidence graphics">')
        out.append('<h2>Decision evidence graphics — ' + esc(study["decision"].get("domain", study["id"])) + '</h2>')
        if study.get("scope") != "LIVE_STUDY":
            out.append('<p><strong>Non-empirical or unclassified study. Do not interpret these counts as live evidence.</strong></p>')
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
        out.append('</section>')
    return "".join(out)
