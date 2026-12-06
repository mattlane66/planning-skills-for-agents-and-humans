"""Decision-action matrix from explicitly recorded cruxes and uncertainties."""

from html import escape
import re

STYLE = """
.action-comparison{margin:1.5rem 0;border-top:1px solid #bbbfb2;padding:1rem 0}
.action-comparison .action-table{overflow-x:auto}
.action-comparison table{border-collapse:collapse;width:100%}
.action-comparison th,.action-comparison td{padding:.6rem;border:1px solid #d7d9d0;text-align:left;vertical-align:top;min-width:6rem}
.action-comparison .targets{background:#e5eee4}.action-comparison .unlinked{background:#efefea}
.action-comparison article{padding-top:.8rem;border-top:1px solid #ddd;margin-top:1rem}
.action-comparison dl{margin:.5rem 0}.action-comparison dt{font-weight:bold}.action-comparison dd{margin:0 0 .6rem;overflow-wrap:anywhere}
"""

LIMIT = ("Links describe the recorded test design, not probability of success, measured decision impact, "
         "authorization, or a ranking. A blank relationship is not evidence that an action cannot address a question. "
         "An accepted unknown may be deliberately deferred.")
ACTION = ("Inspect the questions an action addresses, its refuter, costs and constraints, "
          "and what would change after each outcome. Review unmapped decision-critical questions before committing resources.")
FIELDS = (("crux", "Decision crux"), ("qualitative_priority", "Why this next"), ("observation", "Observation"),
          ("refuter", "Refuter"), ("cost", "Cost"), ("permission", "Permission"),
          ("feasibility", "Feasibility"), ("if_positive", "If positive"),
          ("if_negative", "If negative"), ("if_ambiguous", "If ambiguous"))


def project(state, projection, clean):
    """Only use explicitly mapped test designs; never fabricate links or scores."""
    if not projection.get("decision_result", {}).get("status"):
        return None
    outcome = state.get("decision_outcome", {})
    visible = {row["id"]: row for row in projection["records"]}
    questions = []
    for q in state.get("observability", []):
        ref = q.get("observability_id")
        if not (q.get("decision_critical") is True and q.get("resolution") != "RESOLVED_BY_TRACES"
                and ref in visible and visible[ref]["kind"] == "Observability"):
            continue
        node = visible[ref]
        questions.append({"id": ref, "anchor": node["anchor"], "question": node["fields"].get("question", "UNKNOWN"),
                          "status": node["fields"].get("status", "UNKNOWN"),
                          "resolution": node["fields"].get("resolution", "UNKNOWN")})
    actions = []
    if not questions:
        return None
    seen = set()
    for a in outcome.get("action_now", []):
        ref = a.get("action_id")
        if not isinstance(ref, str) or not re.fullmatch(r"A[0-9]+", ref) or ref in seen:
            continue
        seen.add(ref)
        design = a.get("test_design")
        if not isinstance(design, dict):
            continue
        refs = design.get("observability_refs")
        if not isinstance(refs, list) or not all(isinstance(x, str) for x in refs):
            continue
        targets = [q["id"] for q in questions if q["id"] in refs]
        hypotheses = [{"id": h, "anchor": visible[h]["anchor"]} for h in dict.fromkeys(design.get("hypothesis_refs", []))
                      if isinstance(h, str) and h in visible and visible[h]["kind"] == "Hypothesis"]
        fields = {key: clean(design.get(key)) or "UNKNOWN" for key, _ in FIELDS}
        actions.append({"id": ref, "action": clean(a.get("action")) or "UNKNOWN",
                        "timebox": clean(a.get("timebox")) or "UNKNOWN", "targets": targets,
                        "hypotheses": hypotheses, "fields": fields})
    if not actions:
        return None
    covered = {ref for a in actions for ref in a["targets"]}
    return {"questions": questions, "actions": actions,
            "unmapped": [q["id"] for q in questions if q["id"] not in covered]}


def render_html(data):
    if not data:
        return ""
    e = lambda v: escape(str(v), quote=True)
    out = ['<figure class="action-comparison"><h3>Which next actions resolve the decision-critical unknowns?</h3>',
           '<div class="action-table"><table><thead><tr><th scope="col">Recorded action</th>']
    for q in data["questions"]:
        out.append('<th scope="col"><a href="#' + e(q["anchor"]) + '">' + e(q["id"]) + '</a><br>' +
                   e(q["question"]) + '<br><small>' + e(q["status"] + " · " + q["resolution"]) + '</small></th>')
    out.append('</tr></thead><tbody>')
    for a in data["actions"]:
        out.append('<tr><th scope="row">' + e(a["id"] + " — " + a["action"]) + '</th>')
        for q in data["questions"]:
            target = q["id"] in a["targets"]
            out.append('<td class="' + ("targets" if target else "unlinked") + '">' +
                       ("TARGETED" if target else "NO RECORDED LINK") + '</td>')
        out.append('</tr>')
    out.append('</tbody></table></div>')
    if data["unmapped"]:
        out.append("<p>Unmapped decision-critical questions: " + e(", ".join(data["unmapped"])) + "</p>")
    for a in data["actions"]:
        out.append("<article><h4>" + e(a["id"] + " — " + a["action"]) + "</h4><p>Timebox: " +
                   e(a["timebox"]) + "</p>")
        if a["hypotheses"]:
            out.append("<p>Hypotheses: " + ", ".join('<a href="#' + e(h["anchor"]) + '">' + e(h["id"]) + '</a>'
                                                     for h in a["hypotheses"]) + "</p>")
        out.append("<dl>")
        for key, label in FIELDS:
            out.append("<dt>" + label + "</dt><dd>" + e(a["fields"][key]) + "</dd>")
        out.append("</dl></article>")
    out.append("<figcaption><p>" + LIMIT + "</p><p><strong>Decision use:</strong> " + ACTION + "</p></figcaption></figure>")
    return "".join(out)


def markdown_lines(data, esc):
    if not data:
        return []
    lines = ["### Which next actions resolve the decision-critical unknowns?", "",
             "| Recorded action | " + " | ".join(esc(q["id"] + " — " + q["question"] + " (" + q["status"] +
                                                   " · " + q["resolution"] + ")") for q in data["questions"]) + " |",
             "| --- |" + " --- |" * len(data["questions"])]
    for a in data["actions"]:
        lines.append("| " + esc(a["id"] + " — " + a["action"]) + " | " +
                     " | ".join("TARGETED" if q["id"] in a["targets"] else "NO RECORDED LINK"
                                for q in data["questions"]) + " |")
    if data["unmapped"]:
        lines += ["", "Unmapped decision-critical questions: " + esc(", ".join(data["unmapped"]))]
    for a in data["actions"]:
        lines += ["", "**" + esc(a["id"] + " — " + a["action"]) + "**", "",
                  "Timebox: " + esc(a["timebox"]), ""]
        if a["hypotheses"]:
            lines += ["Hypotheses: " + esc(", ".join(h["id"] for h in a["hypotheses"])), ""]
        lines += ["- **" + label + ":** " + esc(a["fields"][key]) for key, label in FIELDS]
    lines += ["", LIMIT, "", "**Decision use:** " + ACTION, ""]
    return lines
