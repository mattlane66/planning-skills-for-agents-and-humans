"""Read-only, revision-pinned monitoring across private research studies."""
from __future__ import annotations

import html
from pathlib import Path
from study_fingerprint import study_fingerprint
from transfer_propagation import inspect, summary


def monitor(program, workspaces):
    supplied = {}
    for identifier, location in workspaces:
        if identifier in supplied or identifier not in program["studies"]:
            raise ValueError("duplicate or unknown study ID")
        supplied[identifier] = Path(location).resolve()
    rows = []
    for identifier, study in sorted(program["studies"].items()):
        revision = study["current"]
        body = study["revisions"][revision]
        row = {"study": identifier, "revision": revision,
               "evidence_gate": body.get("evidence_gate", "STRUCTURAL_ONLY")}
        root = supplied.get(identifier)
        # Conservative: any withdrawal in the study requires explicit review.
        if any(w["endpoint"]["study"] == identifier for w in program["withdrawals"].values()):
            row["status"] = "WITHDRAWAL_REVIEW_REQUIRED"
        elif root is None:
            row["status"] = "WORKSPACE_NOT_SUPPLIED"
        elif not root.is_dir():
            row["status"] = "WORKSPACE_UNAVAILABLE"
        else:
            try:
                before = study_fingerprint(root)
                if before != body["study_fingerprint"]:
                    row["status"] = "REVISION_MISMATCH"
                else:
                    result, errors = inspect(root)
                    if study_fingerprint(root) != before:
                        row["status"] = "WORKSPACE_CHANGED"
                    elif errors:
                        row["status"] = "INVALID_PACKET"
                    elif result is None:
                        row["status"] = "NO_PACKET"
                    else:
                        row["status"] = "DIAGNOSTIC_ONLY"
                        row["diagnostics"] = summary(result)
                        forecast = result["forecast"]
                        row["forecast"] = {
                            "status": forecast["status"],
                            "scored": len(forecast["scored"]),
                            "pending": len(forecast["pending"]),
                            "skipped": len(forecast["skipped"]),
                            "brier_gain": forecast["brier_gain"],
                            "false_positives": forecast["false_positives"],
                            "false_negatives": forecast["false_negatives"],
                            "diagnostics": forecast["diagnostics"],
                        }
            except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
                row["status"] = "WORKSPACE_UNREADABLE"
        rows.append(row)
    return {"authority": "ANALYTICAL_ONLY", "studies": rows,
            "limit": "No pooling across study populations, thresholds or horizons. "
                     "No prospective validation, source ingestion or evidence promotion."}


def render_monitor(report):
    esc = lambda value: html.escape(str(value))
    sections = []
    for row in report["studies"]:
        sections.append("<section><h2>" + esc(row["study"]) + "</h2><p>" +
                        esc(row["status"]) + " | " + esc(row["evidence_gate"]) +
                        "</p><p>Revision: <code>" + esc(row["revision"]) + "</code></p><ul>" +
                        "".join("<li>" + esc(line) + "</li>" for line in row.get("diagnostics", [])) +
                        "</ul></section>")
    return ("<!doctype html><html lang='en'><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width'>"
            "<title>Cross-study propagation monitoring</title>"
            "<style>body{font:16px system-ui;max-width:65rem;margin:2rem auto;padding:1rem}"
            "section{border-top:1px solid #aaa;padding:1rem 0}code{overflow-wrap:anywhere}</style>"
            "<h1>Cross-study propagation monitoring</h1><p>Private; analytical only. " +
            esc(report["limit"]) + "</p>" + "".join(sections) + "</html>")
