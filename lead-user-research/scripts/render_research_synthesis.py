"""Write and verify the native direct-file research synthesis."""

from __future__ import annotations

import argparse
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
import os
import subprocess
import sys
from pathlib import Path
import tempfile

from original_research_input import FIELDS as BRIEF_FIELDS, LISTS as BRIEF_LISTS
from research_synthesis import INDEX, REPORT, compose
from study_fingerprint import study_fingerprint

STYLE = Path(__file__).with_name("research_synthesis.css").read_text(encoding="utf-8")
SCRIPT = """
const search = document.querySelector('#evidence-filter');
const entries = [...document.querySelectorAll('#evidence .ev')];
const count = document.querySelector('#evidence-count');
function filterEvidence() {
  const query = search.value.toLowerCase();
  for (const entry of entries) entry.hidden = !entry.textContent.toLowerCase().includes(query);
  count.textContent = entries.filter(entry => !entry.hidden).length + ' of ' + entries.length + ' records';
}
function revealTarget() {
  const target = document.getElementById(location.hash.slice(1));
  if (!target) return;
  if (target.hidden && target.classList.contains('ev')) {
    search.value = '';
    filterEvidence();
  }
  for (let parent = target.parentElement; parent; parent = parent.parentElement) {
    if (parent.tagName === 'DETAILS') parent.open = true;
  }
  target.focus({preventScroll: true});
  target.scrollIntoView();
}
search.addEventListener('input', filterEvidence);
window.addEventListener('hashchange', revealTarget);
document.addEventListener('click', event => {
  const link = event.target.closest('a[href^="#"]');
  if (link && link.hash === location.hash) revealTarget();
});
filterEvidence();
if (location.hash) revealTarget();
"""
SCRIPT_HASH = b64encode(sha256(SCRIPT.encode()).digest()).decode()


def text(value):
    return escape(str(value if value is not None else "Unknown"), quote=True)


def paragraphs(value):
    if isinstance(value, list):
        return "<ul>" + "".join(f"<li>{text(item)}</li>" for item in value) + "</ul>" if value else ""
    return f"<p>{text(value)}</p>" if value else ""


def fields(row, entries):
    return "".join(f"<h4>{text(label)}</h4>{paragraphs(row[key])}"
                   for key, label in entries if row.get(key))


def links(refs):
    return '<span class="refs">' + "".join(
        f'<a class="ref" href="#record-{text(ref)}">{text(ref)}</a>' for ref in dict.fromkeys(refs)
    ) + "</span>" if refs else ""


def link_fields(row, entries):
    return "".join(f"<h4>{text(label)}</h4>{links(row[key])}"
                   for key, label in entries if row.get(key))


def card(ref, title, body, class_name="card"):
    return (f'<article class="{class_name}" id="record-{text(ref)}" tabindex="-1">'
            f'<h3>{text(title)}</h3>{body}</article>')


def detail(title, body):
    if not body:
        return ""
    return f'<details><summary>{text(title)}</summary><div class="detailbody">{body}</div></details>'


def table(title, columns, rows):
    if not rows:
        return ""
    return (f'<div class="tablewrap" tabindex="0" role="region" aria-label="{text(title)}"><table>'
            f'<caption>{text(title)}</caption><thead><tr>'
            + "".join(f'<th scope="col">{text(label)}</th>' for label in columns)
            + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{value}</td>" for value in row) + "</tr>" for row in rows)
            + "</tbody></table></div>")


def render_brief(brief):
    original = brief["original"]
    status = original["status"]
    supplied = original.get("fields", {})
    if status == "CAPTURED":
        body = '<div class="brief-grid verbatim">' + fields(supplied, BRIEF_FIELDS.items()) + "</div>"
        body += detail("Original request and supplied options",
                       '<div class="verbatim">' + paragraphs(original.get("request_text"))
                       + fields(original, BRIEF_LISTS.items())
                       + fields(original["options"], (("mode", "Mode"), ("investigation", "Investigation"))) + "</div>")
    elif status == "WITHHELD":
        body = '<p class="brief-origin">The original input is available in the private study workspace.</p>'
    else:
        body = '<p class="brief-origin">Original input was not captured for this study.</p>'
    current = [
        (text(label), text(value), text(brief["field_status"].get(key)))
        for key, label in BRIEF_FIELDS.items() if (value := brief["current"].get(key))
        and (status != "CAPTURED" or value != " ".join(supplied.get(key, "").split()))
    ]
    return body + detail("Recorded study framing", table("Current research brief", ("Field", "Value", "Provenance"), current))


def render_findings(findings):
    body = []
    for row in findings:
        recorded = link_fields(row["dispositions"], (
            ("supports", "Supporting observations"),
            ("contradicts", "Observations behind conflicting findings"),
            ("contextualizes", "Context"),
        )) + link_fields(row, (("contradictions", "Conflicting findings"),
                               ("lu_refs", "Cases"), ("trace_refs", "Episode traces")))
        if row["withheld_conflicts"]:
            recorded += paragraphs("Some linked conflicting findings are withheld from this view.")
        unassessed = row["dispositions"]["unassessed"]
        recorded += detail(f"Unassessed against this claim ({len(unassessed)})", links(unassessed))
        body.append(card(row["id"], row.get("claim") or row["id"],
                         paragraphs(row.get("epistemic_label")) + paragraphs(row.get("confidence_rationale"))
                         + detail("Evidence and conflicts", recorded)))
    return "".join(body) or paragraphs("No findings have been recorded.")


def render_history(hypotheses, changes):
    body = []
    for row in hypotheses:
        origin = "Captured starting hypothesis" if row["origin"] == "CAPTURED" else "Recorded hypothesis"
        content = paragraphs(f"{origin} · {row.get('status', 'UNKNOWN')}")
        content += fields(row, (
            ("update_rationale", "Assessment"), ("scope", "Scope"),
            ("observable_predictions", "Predictions"), ("strongest_plausible_refuter", "What could refute it"),
            ("rival_explanations", "Rivals"), ("boundary_conditions", "Boundary conditions"),
        ))
        content += fields(row["contrast"], (("alternative", "Competing explanation"),
                                             ("discriminating_observation", "What would distinguish them")))
        content += link_fields(row, (("evidence_for", "Evidence for"), ("evidence_against", "Evidence against")))
        content += "".join(fields(case, (("type", "Case type"), ("rationale", "Rationale"),
                                         ("implication", "Implication"))) + links(case["evidence_refs"])
                           for case in row["cases"])
        body.append(card(row["id"], row.get("claim") or row["id"], content))
    history = "".join(paragraphs(row.get("change")) + paragraphs(row.get("reason"))
                      + paragraphs(row.get("changed_at")) + fields(row["revision"], (
                          ("target", "Changed field"), ("before", "Before"), ("after", "After"),
                          ("authority", "Recorded authority"), ("implication", "Implication"),
                      )) + links(row["revision"]["evidence_refs"]) for row in changes)
    return "".join(body) + detail("Recorded changes", history)


def render_next(outcome):
    body = fields(outcome, (("critical_uncertainties", "What remains uncertain"),
                            ("change_conditions", "What could change the decision"),
                            ("recommended_next_evidence", "Evidence to seek")))
    for action in outcome["actions"]:
        body += '<article class="card"><h3>' + text(action.get("action") or "Recorded action") + "</h3>"
        body += fields(action, (
            ("owner", "Responsible role"), ("timebox", "Timebox"), ("deliverable", "Deliverable"),
            ("evidence_to_collect", "Evidence to collect"), ("success_condition", "Success"),
            ("stop_condition", "Stop condition"), ("decision_at_end", "Decision at end"),
        ))
        trial = action["test"]
        body += detail("What each result would imply", fields(trial, (
            ("crux", "Decision-critical question"), ("observation", "Observation"), ("refuter", "Refuter"),
            ("permission", "Permission"), ("feasibility", "Feasibility"), ("cost", "Cost"),
            ("if_positive", "Positive result"), ("if_negative", "Negative result"),
            ("if_ambiguous", "Ambiguous result"),
        )) + links(trial["hypothesis_refs"] + trial["observability_refs"]))
        body += "</article>"
    return body or paragraphs("No next action has been recorded.")


def render_opportunities(packet):
    parts = []
    for row in packet["needs"]:
        transfer = "".join(fields(contrast, (("dimension", "Condition"), ("lead_user_situation", "Lead-user case"),
                                             ("target_situation", "Target case"), ("status", "Evidence status"),
                                             ("refuter", "What would refute transfer")))
                           + links(contrast["evidence_refs"]) for contrast in row["transfer"])
        parts.append(card(row["id"], row.get("statement") or row["id"],
                          fields(row, (("transferability_assessment.status", "Transfer"),
                                       ("transferability_assessment.rationale", "Transfer rationale"),
                                       ("propagation_status", "Propagation"), ("concept_gate_status", "Gate")))
                          + links(row["finding_ids"] + row["contradictions"]) + detail("Transfer contrasts", transfer)))
    for row in packet["pairs"]:
        parts.append(card(row["id"], row.get("need") or row["id"],
                          fields(row, (("solution", "Practice"), ("kind", "Evidence status"), ("context", "Situation"),
                                       ("baseline", "Incumbent"), ("viability", "Relative viability"),
                                       ("transfer_constraints", "Transfer limits"), ("prior_problem", "Prior formulation"),
                                       ("rival_explanation", "Rival"), ("next_empirical_test", "Next test")))
                          + links(row.get("evidence_refs", []) + row.get("origin_refs", []))))
    for row in packet["principles"]:
        mechanism = row["mechanism"]
        conditions = fields(mechanism, (
            ("status", "Interpretation status"), ("condition", "Condition"), ("behavioral_relation", "Proposed relation"),
            ("discriminating_observation", "What would distinguish the explanations"),
        )) + link_fields(mechanism, (("supporting_episodes", "Supporting cases"), ("conflicting_episodes", "Conflicting cases"),
                                     ("unassessed_episodes", "Unassessed cases"), ("rival_hypothesis_refs", "Rivals")))
        parts.append(card(row["id"], row.get("principle") or row["id"], paragraphs(row.get("status"))
                          + links(row["evidence_refs"]) + detail("Proposed mechanism", conditions)))
    return "".join(parts)


def render_design(design):
    parts = []
    for row in design["frames"]:
        situation = fields(row["x"], (("trigger_or_context", "Situation"), ("current_approach", "Incumbent approach"),
                                      ("current_result", "Current outcome"), ("breakdowns", "Breakdowns")))
        outcome = fields(row["y"], (("desired_outcome", "Desired outcome"), ("success_condition", "Success")))
        frame = f'<div class="grid two"><div>{situation}</div><div>{outcome}</div></div>'
        parts.append(card(row["id"], f"{row['id']} · {row.get('status', 'UNKNOWN')}", frame
                          + fields(row, (("gap", "Gap"), ("boundaries", "Boundaries"))) + links(row["evidence_refs"])))
    for row in design["criteria"]:
        parts.append(card(row["id"], row.get("requirement") or row["id"],
                          fields(row, (("status", "Research criterion status"), ("origin", "Derived from")))
                          + links(row["evidence_refs"])))
    for row in design["concepts"]:
        fit = table("Recorded criterion assessment", ("Criterion", "Judgment"),
                    [(links([ref]), text("Meets" if value is True else "Does not meet" if value is False else "Unknown"))
                     for ref, value in row["requirement_fit"].items()])
        parts.append(card(row["id"], row.get("mechanism") or row["id"],
                          fields(row, (("selection_status", "Research selection status"), ("selection_note", "Selection record")))
                          + links(row["requirement_ids"]) + fit))
    if not parts:
        return ""
    return paragraphs("These records describe research-local design work. Fit checks assess criteria. "
                      "Field evidence is needed to assess the effect of deployment.") + "".join(parts)


def render_science(packet):
    episodes = packet["episodes"]
    comparisons = table("Recorded case comparison", ("Case", "Conditions", "Incumbent", "Observed result", "Qualification"), [
        (links([r["id"]]), text(r.get("context")), text(r.get("baseline")), text(r.get("observed_result")),
         text(r.get("status"))) for r in episodes
    ])
    episode_cards = "".join(card(row["id"], row.get("public_label") or row["id"],
                                 fields(row, (("status", "Qualification"), ("lu1_rationale", "Ahead of the trend")))
                                 + links(row["lu1_evidence"]) + fields(row, (("lu2_rationale", "Expected benefit"),))
                                 + links(row["lu2_evidence"]) + links(row["relations"].get("trend_id", []))
                                 + fields(row, (("qualification_caveats", "Caveats"), ("unknowns", "Unknowns"))))
                            for row in episodes)
    trends = "".join(card(row["id"], row.get("statement") or row["id"],
                          paragraphs(row.get("status")) + links(row["evidence_refs"])) for row in packet["trends"])
    lineage = "".join(card(row["id"], row.get("relationship") or row["id"],
                           fields(row, (("independence", "Independence"), ("rationale", "Rationale")))
                           + links(row["member_refs"] + row["evidence_refs"])) for row in packet["lineage"])
    observability = "".join(card(row["id"], row.get("question") or row["id"],
                                 fields(row, (("status", "Observability"), ("resolution", "Resolution"),
                                              ("fieldwork_referral", "Fieldwork referral"))) + links(row["evidence_refs"]))
                            for row in packet["observability"])
    methods = table("Companion receipts", ("Run", "Operation", "State", "Sources"), [
        (text(row["id"]), text(row.get("operation")), text(row.get("status")), links(row["source_refs"]))
        for row in packet["methods"]
    ])
    methods += table("Recorded analysis runs", ("Run", "Task", "Reviewed status"), [
        (text(row["id"]), text(row.get("task")), text(row.get("sampled_validation.status"))) for row in packet["analyses"]
    ])
    simulations = table("Model-derived simulation status", ("Scenario", "State", "Validation"), [
        (text(row.get("scenario_id")), text(row.get("status")), text(row.get("validation")))
        for row in packet["simulations"]
    ])
    coverage = fields(packet["sufficiency"], (("status", "Sufficiency"), ("overall_rationale", "Rationale"),
                                               ("unresolved_actions", "Open actions"))) + fields(packet["coverage"], (
        ("likely_overrepresented", "Likely overrepresented"), ("likely_underrepresented", "Likely underrepresented"),
        ("inaccessible_or_private", "Unavailable"), ("fieldwork_referrals", "Fieldwork referrals"),
        ("corrective_actions", "Coverage repairs"),
    ))
    frontier = "".join(f'<li id="record-{text(row["id"])}" tabindex="-1">'
                       f'<a href="research-frontier.html#{text(row["anchor"])}">{text(row["id"])} · {text(row["kind"])}</a></li>'
                       for row in packet["reference_index"])
    return (detail("Cases, trends and qualification", comparisons + episode_cards + trends)
            + detail("Lineage and shared origins", lineage) + detail("Coverage and sufficiency", coverage)
            + detail("Decision-critical observability", observability) + detail("Recorded analysis and methods", methods)
            + detail("Simulation status", simulations)
            + detail("More study records in the Research Frontier", f"<ul>{frontier}</ul>" if frontier else ""))


def render(packet):
    study = packet["study"]
    outcome = packet["outcome"]
    coverage = packet["evidence_coverage"]
    title = packet["brief"]["current"].get("decision") or "Research synthesis"
    recommendation = outcome.get("recommendation") or ("The decision basis is withheld from this view."
                                                         if outcome["status"] == "BASIS_WITHHELD"
                                                         else "No recommendation has been recorded.")
    hero = ('<div class="hero"><div><h3>Decision at a glance</h3>' + paragraphs(recommendation)
            + '</div><div class="decision">' + paragraphs(outcome.get("status") or "Decision pending")
            + paragraphs(outcome.get("why")) + links(outcome["decisive_refs"]) + "</div></div>")
    hero += fields(outcome, (("what_evidence_does_not_support", "What the evidence leaves open"),
                             ("contradictions", "Recorded contradictions")))
    if study.get("study_status") != "COMPLETE":
        hero = '<p class="warning">Research in progress. Conclusions may change as evidence is reviewed.</p>' + hero
    if study["scope"] == "SYNTHETIC_REFERENCE":
        hero = '<p class="warning">Synthetic reference study.</p>' + hero

    evidence = '<label for="evidence-filter">Filter evidence</label><input id="evidence-filter" type="search">'
    evidence += '<p id="evidence-count" aria-live="polite"></p>'
    evidence += paragraphs(f'{coverage["shown"]} of {coverage["registered"]} registered evidence records are shown.')
    for row in packet["evidence"]:
        cite = (f'<a href="{text(row["citation"])}" rel="noopener noreferrer">Original source</a>'
                if row["citation"] else "Source link withheld or unavailable")
        body = f'<p class="caption">{text(row["id"])} · {text(row.get("evidence_basis"))} · {cite}</p>'
        body += paragraphs(row.get("caveat")) + links(row["episodes"])
        for ref, roles in row["findings"].items():
            body += paragraphs(", ".join(roles).capitalize()) + links([ref])
        if not row["findings"]:
            body += paragraphs("Unassessed against the recorded findings.")
        evidence += card(row["id"], row.get("public_summary") or "Public summary unavailable", body, "ev")

    sections = [
        ("brief", "What we set out to understand", render_brief(packet["brief"])),
        ("findings", "What we learned", hero + render_findings(packet["findings"])),
        ("history", "How our understanding changed", render_history(packet["hypotheses"], packet["changes"])),
        ("opportunities", "Where opportunities may exist", render_opportunities(packet)),
        ("next", "What we should do next", render_next(outcome)),
        ("design", "What an answer must accomplish", render_design(packet["design"])),
        ("evidence", "Inspect the evidence", evidence),
        ("science", "Scientific detail", render_science(packet)),
    ]
    sections = [(anchor, heading, body) for anchor, heading, body in sections if body]
    menu = "".join(f'<a href="#{anchor}">{text(heading)}</a>' for anchor, heading, _ in sections)
    status = " · ".join(str(item) for item in (study.get("mode"), packet["brief"]["investigation"],
                                             study.get("study_execution_level"), study.get("human_review")) if item)
    csp = ("default-src 'none'; base-uri 'none'; form-action 'none'; "
           f"style-src 'unsafe-inline'; script-src 'sha256-{SCRIPT_HASH}'")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f'<meta http-equiv="Content-Security-Policy" content="{text(csp)}"><title>{text(title)}</title>'
            f'<style>{STYLE}</style></head><body><a class="skip" href="#report">Skip to report</a>'
            f'<aside><a class="brand" href="#report">Lead User Research</a><p class="aside-sub">Scientific synthesis</p>'
            f'<nav aria-label="Report sections">{menu}</nav></aside><main id="report" tabindex="-1">'
            f'<div class="topline">{text(status)}</div><h1>{text(title)}</h1>'
            + "".join(f'<section id="{anchor}" tabindex="-1"><h2>{text(heading)}</h2>{body}</section>'
                      for anchor, heading, body in sections)
            + f'<footer>Study revision {text(packet["study_revision"])} '
              f'· <a href="{INDEX}" download>Download the evidence index</a> '
              '· <a href="research-frontier.html">Research Frontier</a></footer>'
            + f'</main><script>{SCRIPT}</script></body></html>\n')


def paths(root):
    outputs = root / "outputs"
    html = outputs / REPORT
    data = outputs / INDEX
    if outputs.is_symlink() or any(path.is_symlink() for path in (html, data)):
        raise ValueError("Synthesis outputs must be regular files inside the workspace")
    return html, data


def write_output(root, include_original=False):
    html, data = paths(root)
    packet = compose(root, include_original=include_original)
    content = render(packet)
    html.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=html.parent) as stage:
        staged_html = Path(stage) / REPORT
        staged_data = Path(stage) / INDEX
        staged_html.write_text(content, encoding="utf-8")
        staged_data.write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if study_fingerprint(root) != packet["study_revision"]:
            raise ValueError("Study changed during report delivery")
        os.replace(staged_data, data)
        os.replace(staged_html, html)


def verify_output(root):
    html, data = paths(root)
    packet = json.loads(data.read_text(encoding="utf-8"))
    include_original = packet["publication"]["include_original"]
    if type(include_original) is not bool:
        raise ValueError("Invalid original-input publication option")
    current = compose(root, include_original=include_original)
    if packet != current or html.read_text(encoding="utf-8") != render(current):
        raise ValueError("Research synthesis is stale or differs from canonical study state")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    args = parser.parse_args()
    try:
        subprocess.run([sys.executable, str(Path(__file__).with_name("validate_study.py")),
                        str(args.workspace), "--state-only"], check=True)
        verify_output(args.workspace)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError):
        parser.exit(1, "The synthesis is missing, stale or invalid. Run the study export again.\n")
    print("Research synthesis matches the current study state.")


if __name__ == "__main__":
    main()
