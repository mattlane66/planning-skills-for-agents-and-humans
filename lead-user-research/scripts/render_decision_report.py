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


def brief_html(markdown):
    lines = markdown.splitlines()
    out, anchors, i = [], set(), 0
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


def render(root):
    before = study_fingerprint(root)
    markdown = render_brief(root)
    state = read_state(root)
    projection = project_workspace(root, state, OutwardText([state]), "study-1")
    body, anchors = brief_html(markdown)
    graphics = render_charts([projection]).replace("<details>", "<details open>")
    index = record_index(projection, anchors)
    if study_fingerprint(root) != before:
        raise ValueError("Study changed during report generation")
    title = "Lead User Research — Decision Brief"
    domain = escape(str(projection["decision"].get("domain", "")))
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>' + title + '</title><style>' + STYLE + '</style></head><body>'
            '<header><p class="report-meta">Decision report · ' + escape(projection["scope"]) + '</p>'
            '<h1>' + title + '</h1><p>' + domain + '</p>'
            '<nav aria-label="Report sections"><a href="#brief">Decision brief</a>'
            '<a href="#visual-evidence">Visual evidence</a><a href="#record-index">Record index</a></nav></header>'
            '<main><section id="brief">' + body + '</section><section id="visual-evidence"><h2>Visual evidence</h2>' +
            (graphics or '<p>No eligible decision graphics are recorded for this study.</p>') +
            '</section>' + index + '</main></body></html>')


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
        html = render(root)
        data = make_pdf(html, args.chrome) if args.format == "pdf" else html.encode("utf-8")
        if study_fingerprint(root) != before:
            raise ValueError("Study changed during export")
        write_exclusive(output, data)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
