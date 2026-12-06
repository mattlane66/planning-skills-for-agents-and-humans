"""Read-only, revision-pinned monitoring across private research studies."""
from __future__ import annotations

import html
from pathlib import Path
from study_fingerprint import canonical_digest, study_fingerprint
from transfer_propagation import FILE, evaluate, load, summary


def diagnostic_row(program, identifier, revision, root):
    body = program["studies"][identifier]["revisions"][revision]
    row = {"study": identifier, "revision": revision,
           "evidence_gate": body.get("evidence_gate", "STRUCTURAL_ONLY")}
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
            elif not (root / FILE).exists():
                row["status"] = "NO_PACKET"
            else:
                try:
                    packet = load(root, FILE)
                    result = evaluate(root, packet)
                except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
                    row["status"] = "INVALID_PACKET"
                    return row, None
                if study_fingerprint(root) != before:
                    row["status"] = "WORKSPACE_CHANGED"
                else:
                    row["status"] = "DIAGNOSTIC_ONLY"
                    row["diagnostics"] = summary(result)
                    forecast = result["forecast"]
                    row["forecast"] = {
                        "status": forecast["status"], "scored": len(forecast["scored"]),
                        "pending": len(forecast["pending"]), "skipped": len(forecast["skipped"]),
                        "brier_gain": forecast["brier_gain"],
                        "false_positives": forecast["false_positives"],
                        "false_negatives": forecast["false_negatives"],
                        "diagnostics": forecast["diagnostics"],
                    }
                    row["registration_digest"] = packet["registration_digest"]
                    row["packet_digest"] = canonical_digest(packet)
                    row["unresolved_actions"] = [
                        {"kind": item["kind"], "route": item["route"], "phase": item["phase"]}
                        for item in result["actions"]
                    ]
                    return row, packet
        except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
            row["status"] = "WORKSPACE_UNREADABLE"
    return row, None


def monitor(program, workspaces, historical=()):
    supplied = {}
    for identifier, location in workspaces:
        if identifier not in program["studies"]:
            raise ValueError("unknown study ID")
        key = (identifier, program["studies"][identifier]["current"])
        if key in supplied:
            raise ValueError("duplicate study revision workspace")
        supplied[key] = Path(location).resolve()
    for identifier, revision, location in historical:
        if identifier not in program["studies"] or revision not in program["studies"][identifier]["revisions"]:
            raise ValueError("unknown study revision")
        key = (identifier, revision)
        if key in supplied:
            raise ValueError("duplicate study revision workspace")
        supplied[key] = Path(location).resolve()
    rows, history = [], []
    for identifier, study in sorted(program["studies"].items()):
        current = study["current"]
        sequence = study.get("sequence", [current])
        legacy = sorted(set(study["revisions"]) - set(sequence))
        revisions = []
        previous = None
        current_row = None
        for revision in sequence + legacy:
            row, packet = diagnostic_row(program, identifier, revision, supplied.get((identifier, revision)))
            lineage = "NO_VERIFIED_PREDECESSOR"
            if revision in legacy:
                lineage = "LEGACY_UNORDERED"
            elif previous is not None and packet is not None:
                if previous["registration_digest"] != packet["registration_digest"]:
                    lineage = "REGISTRATION_CHANGED"
                elif (len(packet["series"]) >= len(previous["series"])
                      and packet["series"][:len(previous["series"])] == previous["series"]):
                    lineage = "SAME_REGISTRATION_PRESERVED_INPUTS"
                else:
                    lineage = "HISTORICAL_INPUTS_CHANGED"
            row["lineage"] = lineage
            if revision not in legacy:
                previous = packet
            revisions.append(row)
            if revision == current:
                current_row = row
        rows.append(current_row)
        history.append({"study": identifier, "import_order": sequence,
                        "legacy_unordered": legacy, "revisions": revisions})
    return {"authority": "ANALYTICAL_ONLY", "studies": rows, "history": history,
            "limit": "No pooling across study populations, thresholds or horizons. "
                     "Import order is not event time. Changes in retrospective coverage or gain do not "
                     "establish improved prediction. No prospective validation, source ingestion or evidence promotion."}


def render_monitor(report):
    esc = lambda value: html.escape(str(value))
    sections = []
    for study in report["history"]:
        parts = ["<section><h2>" + esc(study["study"]) + "</h2>",
                 "<table><thead><tr><th>Revision</th><th>Evidence gate / status</th>"
                 "<th>Series lineage</th><th>Scored / pending / skipped</th><th>Paired Brier gain</th>"
                 "<th>False + / −</th></tr></thead><tbody>"]
        for row in study["revisions"]:
            f = row.get("forecast", {})
            counts = " / ".join(str(f[k]) for k in ("scored", "pending", "skipped")) if f else "—"
            errors = " / ".join(str(f[k]) for k in ("false_positives", "false_negatives")) if f else "—"
            cells = (row["revision"], row["evidence_gate"] + " / " + row["status"], row["lineage"],
                     counts, f.get("brier_gain", "—"), errors)
            parts.append("<tr>" + "".join("<td>" + esc(v) + "</td>" for v in cells) + "</tr>")
        parts.append("</tbody></table>")
        for row in study["revisions"]:
            if row.get("diagnostics"):
                parts.append("<details><summary>Diagnostics: " + esc(row["revision"]) + "</summary><ul>" +
                             "".join("<li>" + esc(line) + "</li>" for line in row["diagnostics"]) +
                             "</ul><p>Proposed investigations (not authorization):</p><ul>" +
                             "".join("<li>" + esc(a["kind"] + " / " + a["route"]) + "</li>"
                                     for a in row["unresolved_actions"]) + "</ul></details>")
        parts.append("</section>")
        sections.append("".join(parts))
    return ("<!doctype html><html lang='en'><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width'>"
            "<title>Cross-study propagation monitoring</title>"
            "<style>body{font:16px system-ui;max-width:80rem;margin:2rem auto;padding:1rem}"
            "section{border-top:1px solid #aaa;padding:1rem 0;overflow-x:auto}"
            "td,th{padding:.4rem;text-align:left;border-bottom:1px solid #bbb;overflow-wrap:anywhere}"
            "table{border-collapse:collapse}details{margin:.6rem 0}</style>"
            "<h1>Cross-study propagation monitoring</h1><p>Private; analytical only. " +
            esc(report["limit"]) + "</p>" + "".join(sections) + "</html>")
