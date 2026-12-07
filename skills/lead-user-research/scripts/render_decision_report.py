#!/usr/bin/env python3
"""Static evidence-linked decision report and optional local Chromium PDF."""
from __future__ import annotations

import argparse
from html import escape
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from decision_visuals import render as render_charts
from decision_actions import STYLE as ACTION_STYLE
from decision_measurements import STYLE as MEASUREMENT_STYLE
from decision_transfer_visuals import STYLE as TRANSFER_STYLE
from render_decision_brief import render as render_brief
from report_safety import safe_outward_url
from research_frontier import OutwardText, project_workspace, read_state
from study_fingerprint import study_fingerprint

STYLE = """
:root{color-scheme:light;background:#f7f6f1;color:#222820;font:16px/1.55 system-ui,sans-serif}
body{margin:auto;max-width:900px;padding:clamp(1rem,4vw,3rem);overflow-wrap:anywhere}
header{border-bottom:2px solid #253e35;margin-bottom:1.4rem;padding-bottom:1rem}
h1,h2,h3,h4{line-height:1.24}h1{font:600 clamp(1.8rem,4vw,2.7rem)/1.12 Georgia,serif;margin:.4rem 0}
h2{margin:2rem 0 .65rem;border-bottom:1px solid #c8ccc3;padding-bottom:.3rem;font-size:1.45rem}
h3{margin:1.1rem 0 .45rem;font-size:1.16rem}h4{margin:1rem 0 .3rem;font-size:1rem}
p{margin:.5rem 0 1rem}ul{padding-left:1.3rem}li{margin:.25rem 0}
a{color:#195840;text-decoration:underline;text-underline-offset:2px}
a:focus-visible{outline:2px solid #195840;outline-offset:2px}
nav{display:flex;gap:.8rem;flex-wrap:wrap;font-size:.9rem}blockquote{border-left:3px solid #a56b3d;margin:1rem 0;padding:.5rem 1rem;background:#fff}
.where,.report-meta{font-size:.83rem;color:#46534b}
.report-table,.decision-matrix,.measure-table,.transfer-table,.action-table{max-width:100%;overflow-x:auto}
table{border-collapse:collapse;width:100%;table-layout:fixed}
th,td{text-align:left;vertical-align:top;padding:.45rem;border-bottom:1px solid #c8ccc3;overflow-wrap:anywhere}
th{background:#eceee7;font-weight:600}td{font-variant-numeric:tabular-nums}
.decision-chart,.measure-chart,.transfer-chart,.action-comparison{margin:1.3rem 0;padding:.8rem 0;border-top:1px solid #bbbfb2}
.decision-chart-row{margin:.9rem 0;overflow-wrap:anywhere}
.decision-chart-series{display:flex;justify-content:space-between;gap:1rem;font-size:.88rem;margin:.35rem 0}
.decision-chart-track{height:.7rem;background:#e4e4df}.decision-chart-bar{height:100%;background:#507991}
.decision-chart-bar.bar-1{background:#a56b3d}.decision-chart-links{margin:.2rem 0}
figcaption{font-size:.88rem}.decision-matrix .fit-met{background:#e5eee4}
.decision-matrix .fit-not-met{background:#f8e6d9}.decision-matrix .fit-unknown{background:#efefea}
.record{border-top:1px solid #ddd;margin:1.1rem 0;padding:.5rem 0}
dt{font-weight:600}dd{margin:0 0 .45rem}svg{max-width:100%;height:auto}
@media(max-width:480px){th,td{padding:.3rem;font-size:.78rem}}
@page{size:A4;margin:16mm 15mm 17mm}
@media print{
  :root{background:white;font-size:10.5pt;-webkit-print-color-adjust:exact;print-color-adjust:exact}
  body{max-width:none;margin:0;padding:0}
  h1{font-size:22pt}h2{font-size:15pt}h3{font-size:12pt}
  h1,h2,h3,h4,summary{break-after:avoid}
  p,li,dd{orphans:3;widows:3}thead{display:table-header-group}
  tr,.decision-chart-row,.measure-label,.measure-track,.transfer-track{break-inside:avoid}
  figure{break-inside:auto}figcaption{break-before:avoid}
  .report-table,.decision-matrix,.measure-table,.transfer-table,.action-table{overflow:visible}
  th,td{min-width:0!important;font-size:9pt}
  nav{display:none}#visual-evidence,#record-index{break-before:page}
  a{color:#164a39}header{margin-bottom:.7rem}
}
""" + ACTION_STYLE + MEASUREMENT_STYLE + TRANSFER_STYLE + """
@media print{.decision-matrix,.measure-table,.transfer-table,.action-comparison .action-table{overflow:visible}
.action-comparison th,.action-comparison td{min-width:0} }
"""

STYLE += """
/* HTML-first decision report: reading path, then evidence on demand. */
:root{background:#f6f5f1;color:#202a25}
body{max-width:1060px;padding:0 clamp(1rem,4vw,3rem) 3rem}
header{padding:2rem 0 1rem;margin:0;border-bottom:0}
header h1{font:600 clamp(1.4rem,3vw,2rem)/1.15 system-ui,sans-serif}
nav.report-nav{position:sticky;top:0;z-index:2;background:#f6f5f1;border-top:1px solid #c8ccc3;border-bottom:1px solid #c8ccc3;padding:.7rem 0;gap:.5rem 1.4rem}
nav.report-nav a{font-weight:600;text-decoration:none}
section[id],article[id],span[id],h3[id],div[id]{scroll-margin-top:8rem}
section.report-panel{padding:clamp(1rem,3vw,1.7rem);margin:1.2rem 0;background:#fff;border:1px solid #d6dbd2;border-radius:9px;min-width:0}
.report-panel>h2{margin:0 0 1rem;border:0;font-size:1.6rem}
.report-panel h3{font-size:1.1rem}
.kicker{font-size:.77rem;font-weight:650;letter-spacing:.08em;text-transform:uppercase;color:#46534b;margin:0 0 .45rem}
.decision-question{color:#46534b;font-size:1rem;margin:0 0 1rem}
.recommendation{border-left:4px solid #38634f;padding:0 0 0 1rem;margin:1rem 0 1.4rem}
.recommendation h2{margin:0 0 .5rem;font-size:1rem;border:0;color:#365947}
.recommendation p{font:600 clamp(1.35rem,3.4vw,2.1rem)/1.28 Georgia,serif;margin:0}
.report-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.4rem}
.report-grid>div{min-width:0}
.report-grid h2,.report-panel .brief-part h2{font-size:1.08rem;margin:1rem 0 .5rem;border:0;padding:0}
.next-preview{border-top:1px solid #c8ccc3;padding-top:1rem;margin-top:1rem}
.next-preview p{margin:.4rem 0}
.scope-note{font-size:.85rem;color:#46534b;margin:.6rem 0 0}
.insight-list{padding:0;list-style:none}
.insight-list>li{border-top:1px solid #d6dbd2;padding:.8rem 0;margin:0}
.insight-list p{margin:.3rem 0}
.evidence-link{font-size:.82rem}
.episode-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:1rem;margin:1rem 0}
.episode-card{border:1px solid #d6dbd2;border-radius:6px;padding:1rem;min-width:0}
.episode-card h4{margin:0 0 .45rem}
.episode-card dl{font-size:.9rem;margin:.65rem 0}
.episode-card dt{color:#46534b;font-size:.8rem}
.frame-flow{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.6rem;margin:1rem 0}
.frame-flow>div{background:#f2f3ef;padding:.8rem;border-radius:5px;min-width:0}
.frame-flow>div:nth-child(2){background:#f5ece1}
.frame-flow p{margin:.45rem 0;font-size:.92rem}
figure{margin-left:0;margin-right:0}
.decision-chart,.measure-chart,.transfer-chart,.action-comparison{border:1px solid #d6dbd2;border-radius:6px;padding:1rem;margin:1rem 0;background:#fff;min-width:0}
.decision-chart h3,.measure-chart h3,.transfer-chart h3,.action-comparison h3{margin-top:0}
figcaption{color:#46534b;border-top:1px solid #e2e5de;padding-top:.65rem;margin-top:.85rem}
details{border-top:1px solid #d6dbd2;padding:.6rem 0;margin:.5rem 0}
summary{cursor:pointer;font-weight:600;color:#195840}
summary:focus-visible{outline:2px solid #195840;outline-offset:3px}
.record-directory{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:.8rem;margin:1rem 0;font-size:.88rem}
.record-directory p{margin:.3rem 0;line-height:1.7}
.record-directory a{display:inline-block;margin-right:.5rem}
.record:target,span:target+.record{outline:2px solid #a56b3d;outline-offset:4px}
@media(max-width:650px){.report-grid,.frame-flow{grid-template-columns:1fr}nav.report-nav{font-size:.8rem;gap:.45rem .9rem}}
@media print{
 body{padding:0}header{padding:0}nav.report-nav{display:none}
 section.report-panel{padding:0;border:0;margin:1rem 0;background:transparent}
 .report-grid{display:block}.recommendation p{font-size:18pt}
 .episode-grid{display:block}.episode-card{break-inside:avoid;margin:.5rem 0}
 .frame-flow>div{break-inside:avoid}
 .record-directory{display:none}
 #visual-evidence{break-before:auto}#record-index{break-before:auto}
 #evidence-appendix{break-before:page}
 details{border:0}summary{color:#222}
 .decision-chart,.measure-chart,.transfer-chart,.action-comparison{border:0;padding:.4rem 0}
}
"""

# Parse only the canonical renderer's small Markdown subset. Raw HTML is never trusted.
TOKEN = re.compile(r"\\([\\\x60*_{}\[\]()<>#!|~])|\[([^\]\n]+)\]\(([^)\n]+)\)|\*\*([^*\n]+)\*\*")
SEP = re.compile(r"^:?-{3,}:?$")
ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")


def inline(value):
    result, pos = [], 0
    for match in TOKEN.finditer(value):
        result.append(escape(value[pos:match.start()]))
        literal, label, href, bold = match.groups()
        if literal is not None:
            result.append(escape(literal))
        elif label is not None:
            destination = href if href.startswith("#") and ID.fullmatch(href[1:]) else safe_outward_url(href)
            result.append('<a href="' + escape(destination, quote=True) + '">' + inline(label) + '</a>'
                          if destination else inline(label))
        else:
            result.append("<strong>" + inline(bold) + "</strong>")
        pos = match.end()
    result.append(escape(value[pos:]))
    return "".join(result)


def cells(line):
    # Escaped pipe after an even number of backslashes is a real delimiter.
    value = line.strip()[1:-1]
    result, start, slashes = [], 0, 0
    for i, char in enumerate(value):
        if char == "|" and slashes % 2 == 0:
            result.append(value[start:i].strip())
            start = i + 1
        slashes = slashes + 1 if char == "\\" else 0
    return result + [value[start:].strip()]


def heading_id(text):
    return text.lower() if re.fullmatch(r"[A-Z]+[0-9]+", text) else None


def brief_html(markdown, anchors=None):
    lines = markdown.splitlines()
    anchors = set() if anchors is None else anchors
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        header = re.match(r"^(#{1,6}) (.+)$", line)
        if header:
            level, label = len(header[1]), header[2]
            if level == 1:
                i += 1
                continue
            anchor = heading_id(label)
            attr = ""
            if anchor and anchor not in anchors:
                anchors.add(anchor)
                attr = ' id="' + anchor + '"'
            out.append(f"<h{level}{attr}>" + inline(label) + f"</h{level}>")
        elif line.startswith("|") and line.endswith("|") and i+1 < len(lines) and lines[i+1].startswith("|"):
            head, separator = cells(line), cells(lines[i+1])
            if len(head) == len(separator) and all(SEP.fullmatch(c) for c in separator):
                out.append('<div class="report-table"><table><thead><tr>' +
                           "".join('<th scope="col">' + inline(c) + '</th>' for c in head) + '</tr></thead><tbody>')
                i += 2
                while i < len(lines) and lines[i].startswith("|") and lines[i].endswith("|"):
                    row = cells(lines[i])
                    if len(row) != len(head):
                        raise ValueError("Canonical report table has inconsistent width")
                    out.append("<tr>" + "".join("<td>" + inline(c) + "</td>" for c in row) + "</tr>")
                    i += 1
                out.append("</tbody></table></div>")
                continue
            out.append("<p>" + inline(line) + "</p>")
        elif line.startswith("- "):
            out.append("<ul>")
            while i < len(lines) and lines[i].startswith("- "):
                out.append("<li>" + inline(lines[i][2:]) + "</li>")
                i += 1
            out.append("</ul>")
            continue
        elif line.startswith("> "):
            out.append("<blockquote>" + inline(line[2:]) + "</blockquote>")
        else:
            out.append("<p>" + inline(line) + "</p>")
        i += 1
    return "".join(out), anchors


def record_index(projection, existing):
    e = lambda value: escape(str(value), quote=True)
    nodes = {n["anchor"]: n for n in projection["records"]}
    out = ['<section id="record-index"><h2>Evidence and record index</h2>',
           '<p class="where">Outward-safe record details and source links; no private source excerpts.</p>']
    for node in nodes.values():
        alias = heading_id(node["id"])
        extra = '<span id="' + alias + '"></span>' if alias and alias not in existing else ""
        out.append('<article class="record" id="' + e(node["anchor"]) + '">' + extra +
                   '<h3>' + e(node["id"] + " · " + node["kind"]) + '</h3><dl>')
        for field, value in node["fields"].items():
            content = " · ".join(map(str, value)) if isinstance(value, list) else str(value)
            out.append("<dt>" + e(field.replace("_", " ")) + "</dt><dd>" + e(content) + "</dd>")
        for field, refs in node["refs"].items():
            out.append("<dt>" + e(field.replace("_", " ")) + "</dt><dd>" +
                       ", ".join('<a href="#' + e(ref) + '">' + e(nodes[ref]["id"]) + '</a>' for ref in refs if ref in nodes) + "</dd>")
        out.append("</dl>")
        url = safe_outward_url(node.get("citation"))
        if url:
            out.append('<p><a href="' + e(url) + '">Open original source</a></p>')
        out.append("</article>")
    out.append("</section>")
    return "".join(out)


def split_brief(markdown):
    """Separate only renderer-owned H2 headings; retain every section and its order."""
    parts = []
    preamble = []
    current = None
    for line in markdown.splitlines():
        if line.startswith("## "):
            current = [line[3:], []]
            parts.append(current)
        elif current is not None:
            current[1].append(line)
        elif not line.startswith("# "):
            preamble.append(line)
    return "\n".join(preamble), [(title, "\n".join(lines)) for title, lines in parts]


def outward_value(value):
    if isinstance(value, list):
        return "; ".join(str(item) for item in value) or "Not recorded"
    return str(value) if value is not None and value != "" else "Not recorded"


def node_link(node):
    return '<a href="#' + escape(node["anchor"], quote=True) + '">' + escape(node["id"]) + '</a>'


def related_links(node, records, fields):
    targets = dict.fromkeys(ref for field in fields for ref in node["refs"].get(field, []) if ref in records)
    return ", ".join(node_link(records[ref]) for ref in targets)


def qualitative_views(projection, family):
    """Use visible recorded relationships, never infer a measurement or rank a person."""
    records = {node["anchor"]: node for node in projection["records"]}
    out = []
    # Every outward-safe episode remains accessible; decisive cases lead the reading path.
    decisive = [records[ref] for ref in projection["decisive_refs"]
                if ref in records and records[ref]["kind"] == "Episode"]
    additional = [node for node in records.values() if node["kind"] == "Episode" and node not in decisive]
    groups = (("Decisive cases", decisive), ("Other recorded cases and contrasts", additional))
    for label, episodes in groups if family == "episodes" else ():
        if not episodes:
            continue
        if label != "Decisive cases" and decisive:
            out.append('<details><summary>Other recorded cases and contrasts</summary>')
        else:
            out.append('<h3>' + label + '</h3>')
        out.append('<p class="where">Recorded episodes; qualification status, advancement and expected own-use benefit are separate judgments. Candidate and rejected cases are not qualified lead users. These are not comparable scores or market demand.</p><div class="episode-grid">')
        for node in episodes:
            f = node["fields"]
            out.append('<article class="episode-card"><p class="kicker">' + node_link(node) + " · " +
                       escape(outward_value(f.get("status"))) + '</p><h4>' +
                       escape(outward_value(f.get("public_label"))) + '</h4><dl>')
            for key, label in (("need_statement", "Need"), ("baseline", "Current approach"),
                               ("advancement_indicator", "LU1 · Advancement on trend"), ("lu1_rationale", "LU1 · Qualification rationale"),
                               ("benefit_signal", "LU2 · Expected own-use benefit"), ("lu2_rationale", "LU2 · Qualification rationale"),
                               ("observed_result", "Recorded result"), ("qualification_caveats", "Limitations"),
                               ("unknowns", "Unknowns")):
                if f.get(key):
                    out.append('<dt>' + label + '</dt><dd>' + escape(outward_value(f[key])) + '</dd>')
            out.append('</dl>')
            for label, key in (("Trend", "trend_id"), ("LU1 evidence", "lu1_evidence"),
                               ("LU2 evidence", "lu2_evidence"), ("Recorded trace", "sequence")):
                links = related_links(node, records, (key,))
                if links:
                    out.append('<p class="evidence-link">' + label + ': ' + links + '</p>')
            out.append('</article>')
        out.append('</div>')
        if label != "Decisive cases" and decisive:
            out.append('</details>')
    frames = [node for node in records.values() if node["kind"] == "Research frame"] if family == "frames" else []
    for node in frames:
        f = node["fields"]
        out.append('<figure class="decision-chart"><h3>What must change? — ' + node_link(node) +
                   '</h3><p class="where">Recorded research frame · ' + escape(outward_value(f.get("status"))) +
                   '</p><div class="frame-flow">')
        for label, keys in (("Current situation", ("x.trigger_or_context", "x.current_approach", "x.current_result")),
                            ("Breakdown / gap", ("x.breakdowns", "gap")),
                            ("Desired outcome", ("y.desired_outcome",))):
            out.append('<div><h4>' + label + '</h4>')
            for key in keys:
                if f.get(key):
                    out.append('<p>' + escape(outward_value(f[key])) + '</p>')
            if not any(f.get(key) for key in keys):
                out.append('<p>Not recorded</p>')
            out.append('</div>')
        out.append('</div><figcaption>Recorded qualitative comparison, not measured effect or solution validation.')
        links = related_links(node, records, ("need_id", "evidence_refs"))
        if links:
            out.append(' Linked records: ' + links + '.')
        out.append('</figcaption></figure>')
    return "".join(out)


def record_summaries(projection, kind, title, fields, refs, missing):
    """Surface only recorded outward-safe fields and explicit links, without inferring maturity."""
    records = {node["anchor"]: node for node in projection["records"]}
    nodes = [node for node in records.values() if node["kind"] == kind]
    if not nodes:
        return '<p class="where">' + escape(missing) + '</p>'
    out = ['<h3>' + escape(title) + '</h3><ul class="insight-list">']
    for node in nodes:
        out.append('<li><p><strong>' + node_link(node) + '</strong></p>')
        for key, label in fields:
            if node["fields"].get(key):
                out.append('<p><strong>' + escape(label) + ':</strong> ' +
                           escape(outward_value(node["fields"][key])) + '</p>')
        for key, label in refs:
            links = related_links(node, records, (key,))
            if links:
                out.append('<p class="evidence-link">' + escape(label) + ': ' + links + '</p>')
        out.append('</li>')
    out.append('</ul>')
    return "".join(out)


def record_directory(projection):
    groups = {}
    for node in projection["records"]:
        groups.setdefault(node["kind"], []).append(node)
    out = ['<div class="record-directory" aria-label="Record directory">']
    for kind, nodes in groups.items():
        out.append('<div><strong>' + escape(kind) + '</strong><p>' +
                   " ".join(node_link(node) for node in nodes) + '</p></div>')
    out.append('</div>')
    return "".join(out)


def render(root, *, print_mode=False):
    before = study_fingerprint(root)
    markdown = render_brief(root)
    state = read_state(root)
    projection = project_workspace(root, state, OutwardText([state]), "study-1")
    preamble, parts = split_brief(markdown)
    used = set()
    anchors = set()

    def take(*titles, heading=True):
        out = []
        for i, (title, body) in enumerate(parts):
            if i in used or not any(title == t or (t.endswith(" —") and title.startswith(t + " ")) for t in titles):
                continue
            used.add(i)
            text = ("## " + title + "\n\n" if heading else "") + body
            out.append(brief_html(text, anchors)[0])
        return "".join(out)

    def panel(id_, number, title, content):
        return ('<section class="report-panel" id="' + id_ + '"><p class="kicker">' + number +
                '</p><h2>' + title + '</h2>' + content + '</section>')

    def details(label, body):
        return '<details><summary>' + label + '</summary>' + body + '</details>' if body else ""

    def chart(*families):
        return render_charts([projection], families=set(families))

    title = "Lead User Research — Decision Brief"
    domain = escape(str(projection["decision"].get("domain", "")))
    scope = projection["scope"]
    study = projection["study_state"]
    status = " · ".join(escape(outward_value(study.get(key))) for key in
                        ("study_execution_level", "interpretive_status", "human_review"))
    caution = brief_html(preamble, anchors)[0]
    if scope == "UNKNOWN":
        caution += '<p>Study provenance is unknown; do not treat it as empirical evidence.</p>'
    summary = ('<div class="decision-question">' + take("Decision", heading=False) + '</div>'
               '<div class="recommendation">' + take("Recommendation —") + '</div>'
               '<div class="report-grid"><div>' + take("Why") + '</div><div>' +
               take("Critical uncertainty") + '</div></div>')
    # Use the recorded action heading, not a generated or newly ranked recommendation.
    action_body = next((body for heading, body in parts if heading == "Action now"), "")
    action_titles = [line[4:] for line in action_body.splitlines() if line.startswith("### ")]
    summary += ('<div class="next-preview"><p class="kicker">Next action</p>' +
                ("".join("<p>" + inline(action) + "</p>" for action in action_titles[:1])
                 if action_titles else "<p>No operational action recorded.</p>") +
                '<a href="#next-actions">See action plan and decision conditions' +
                (" · " + str(len(action_titles)) + " recorded actions" if len(action_titles) > 1 else "") +
                '</a></div><p class="scope-note">' + status + '</p>')
    summary = panel("brief", "01 · Decision summary", "Decision at a glance", caution + summary)

    trends = record_summaries(projection, "Trend", "Recorded trends",
                              (("statement", "Trend"), ("status", "Evidence status"),
                               ("direction", "Direction"), ("importance", "Why it matters")),
                              (("evidence_refs", "Evidence"),), "No outward-safe trend record is available.")
    trends += take("Transfer and propagation diagnostics")
    transfer = chart("transfer")
    if not transfer:
        transfer = ('<p class="where">No eligible reviewed cohort or longitudinal comparisons are available in this report. '
                    'Generalization and change over time remain unquantified.</p>')
    trends += transfer
    episodes = qualitative_views(projection, "episodes") or '<p class="where">No outward-safe user episode is available.</p>'
    episodes += take("Decisive evidence")
    findings = take("What the evidence supports", "What the evidence does not support")
    opportunity = findings + record_summaries(
        projection, "Need", "Recorded unmet needs",
        (("statement", "Need"), ("concept_gate_status", "Concept gate"),
         ("concept_gate_rationale", "Gate rationale"), ("propagation_status", "Propagation"),
         ("transferability_assessment.rationale", "Transfer limits")),
        (("finding_ids", "Findings"), ("relevant_trends", "Trends"), ("trace_refs", "User traces"),
         ("contradictions", "Contradictory findings"), ("transferability_assessment.evidence_refs", "Transfer evidence")),
        "No outward-safe synthesized need is recorded; do not infer a qualified invention opportunity.")
    opportunity += qualitative_views(projection, "frames")
    opportunity += record_summaries(
        projection, "Solution principle", "Principles derived from research",
        (("principle", "Principle"), ("status", "Recorded status")),
        (("need_id", "Need"), ("evidence_refs", "Evidence")),
        "No outward-safe solution principle is recorded.")
    opportunity += take("Transfer assumptions")
    measured = chart("measurements")
    if not measured:
        measured = ('<p class="where">No eligible reviewed comparable burden, outcome or workaround measures are available in this report. '
                    'Do not infer opportunity size from evidence counts. Collect or review comparable observations if magnitude would change the decision.</p>')
    opportunity += measured
    concepts = record_summaries(
        projection, "Research mechanism", "Research-local candidate mechanisms",
        (("mechanism", "Mechanism"), ("selection_status", "Selection status"),
         ("assumptions", "Assumptions"), ("risks", "Risks"), ("evidence_needed_next", "Evidence needed")),
        (("need_id", "Need"), ("requirement_ids", "Requirements")),
        "No outward-safe research-local candidate mechanism is recorded. Do not infer concept validation.")
    concepts += chart("fit") + take("Opportunity shaping", "Intervention comparisons")
    # Record-count plots are audit views, adjacent to the hypothesis and evidence limitations.
    uncertainty = take("What could make us wrong", "Hypothesis challenge", "Working inferences and rivals")
    uncertainty += chart("hypothesis_evidence", "need_evidence")
    uncertainty += take("Observability / fieldwork gate", "Behavioral Simulation status", "AI analysis validation")
    actions = take("Action now") + chart("actions") + take("What would change this decision", "Recommended next evidence", "Priority human review")
    uncertainty += '<div id="next-actions"><h3>What to do next</h3>' + actions + '</div>'
    uncertainty += '<h3>Who should we learn from next?</h3>'
    if scope == "LIVE_STUDY":
        uncertainty += ('<p>Use the private reviewed interview portfolio to select a complementary mix of qualified lead users, '
                        'candidate lead users, current-need users and contrasting or analogous cases as applicable. '
                        'The main report does not establish a reviewed shortlist or permission to contact anyone. '
                        'The private artifact can include explicitly reviewed public professional profiles and contact routes '
                        'with source provenance. Missing contact details remain unknown.</p>')
        uncertainty += record_summaries(
            projection, "Discovery candidate", "Recorded discovery candidates — not an interview shortlist",
            (("discovery_path", "Discovery path"), ("disposition", "Disposition"),
             ("target_attribute", "Target attribute"), ("discovery_basis", "Discovery basis")),
            (("candidate_ref", "Linked record"),),
            "No outward-safe candidate record is available; further discovery may be needed.")
    else:
        uncertainty += '<p class="where">This report does not establish a live recruitment roster.</p>'
    synthesis = ('<section id="visual-evidence" aria-label="Research synthesis">' +
                 panel("trends", "02 · Research synthesis", "Trends and emerging needs", trends) +
                 panel("findings", "03 · Research synthesis", "Lead users and user innovations", episodes) +
                 panel("opportunity", "04 · Research synthesis", "Opportunity synthesis", '<p class="decision-question">Where value might be created</p>' + opportunity) +
                 panel("concepts", "05 · Research synthesis", "Concepts and evaluation", concepts) +
                 panel("uncertainty", "06 · Research synthesis", "Uncertainty and next research", uncertainty) +
                 '</section>')

    # Canonical tables and all additional current or future brief sections are preserved.
    remainder = take("Study execution", "Verification state", "Discovery coverage", "Companion method execution")
    remainder = ('<p class="where">Recorded execution and review statuses describe this study, not completion of every applicable lead-user methodology activity. Missing or unverified work must not be inferred from an artifact.</p>' + remainder)
    remainder += "".join(brief_html("## " + title + "\n\n" + body, anchors)[0]
                         for i, (title, body) in enumerate(parts) if i not in used and title not in
                         ("Decision evidence comparisons", "Evidence drill-down"))
    comparison = take("Decision evidence comparisons")
    drill = take("Evidence drill-down")
    index = record_index(projection, anchors)
    appendix = panel("evidence-appendix", "07 · Evidence and methodology", "Evidence, methodology and research coverage",
                     details("Study coverage, methods and verification", remainder) +
                     details("Canonical comparison tables and recorded values", comparison) +
                     details("Canonical evidence drill-down", drill) +
                     record_directory(projection) + details("Full linked record index", index))
    if study_fingerprint(root) != before:
        raise ValueError("Study changed during report generation")
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>' + title + '</title><style>' + STYLE + '</style></head><body>'
            '<header><p class="kicker">Lead User Research · ' + escape(scope) + '</p>'
            '<h1>' + title + '</h1><p>' + domain + '</p></header>'
            '<nav class="report-nav" aria-label="Report sections"><a href="#brief">Decision</a>'
            '<a href="#trends">Trends</a><a href="#findings">Lead users</a><a href="#opportunity">Opportunity</a>'
            '<a href="#concepts">Concepts</a><a href="#uncertainty">Next research</a>'
            '<a href="#evidence-appendix">Evidence</a></nav>'
            '<main>' + summary + synthesis + appendix + '</main></body></html>')
    return html.replace("<details>", "<details open>") if print_mode else html

def write_exclusive(output, data):
    fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as file:
        file.write(data)


def make_pdf(html, chrome=None):
    executable = chrome or next((path for candidate in ("google-chrome", "chromium", "chromium-browser")
                                 if (path := shutil.which(candidate))), None)
    if not executable:
        raise ValueError("Local Chrome/Chromium required; alternatively print the static HTML to PDF")
    with tempfile.TemporaryDirectory(prefix="lur-report-") as temp:
        folder = Path(temp)
        source, target = folder / "report.html", folder / "report.pdf"
        source.write_text(html, encoding="utf-8")
        cmd = [executable, "--headless=new", "--disable-gpu", "--disable-dev-shm-usage",
               "--disable-background-networking", "--disable-extensions", "--disable-sync",
               "--no-first-run", "--no-pdf-header-footer", "--user-data-dir=" + str(folder / "profile"),
               "--print-to-pdf=" + str(target), source.as_uri()]
        result = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
        if result.returncode or not target.is_file():
            raise ValueError("Local browser PDF rendering failed; use static HTML print or check browser setup")
        data = target.read_bytes()
        if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
            raise ValueError("Local browser did not generate a complete PDF")
        return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--format", choices=("html", "pdf"), default="html")
    parser.add_argument("--chrome", help="Explicit local Chrome/Chromium executable")
    args = parser.parse_args()
    root, output = args.workspace.resolve(), args.output.resolve()
    try:
        if output.is_relative_to(root):
            raise ValueError("Report output must be outside canonical study workspace")
        if output.suffix.lower() != "." + args.format:
            raise ValueError("Output extension must match format")
        before = study_fingerprint(root)
        check = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_study.py")),
                                str(root), "--state-only"], capture_output=True, text=True)
        if check.returncode:
            raise ValueError("Canonical study must pass state-only validation")
        html = render(root, print_mode=args.format == "pdf")
        data = make_pdf(html, args.chrome) if args.format == "pdf" else html.encode("utf-8")
        if study_fingerprint(root) != before:
            raise ValueError("Study changed during export")
        write_exclusive(output, data)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
