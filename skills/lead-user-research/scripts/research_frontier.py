#!/usr/bin/env python3
"""Inspect Lead User study registries as linked Markdown, JSON, or HTML."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from html import unescape
import ipaddress
import json
from pathlib import Path
import re
from typing import Any
from urllib.parse import unquote, urlsplit

from companion_methods import inspect as inspect_companions
from decision_visuals import render as render_decision_visuals
from decision_actions import STYLE as ACTION_STYLE, project as project_actions
from decision_measurements import STYLE as MEASUREMENT_STYLE, project as project_measurements
from decision_transfer_visuals import STYLE as TRANSFER_STYLE, project_transfer
from report_safety import identity_pattern, markdown_escape, safe_outward_url
from study_fingerprint import STATE_FILES
from validation_schema import ID_PATTERNS, REGISTRY_CONTAINERS


GENERATED_TYPES = {
    "MODEL_ASSISTED_STATISTICAL_ESTIMATE",
    "SIMULATED_ESTIMATE",
    "SYNTHETIC_OR_SIMULATED",
}
# Free-text fields never supply links. Approved citations come from sources.json.
PRIVATE_ADDRESS = re.compile(
    r"(?:[a-z][a-z0-9+.-]*://|\b(?:mailto|file):|\bwww\.)[^\s<>]+"
    r"|[\w.+-]+@[\w.-]+\.[a-z]{2,}",
    re.IGNORECASE,
)
GENERIC_IDENTITY_WORDS = {
    "anonymous", "author", "case", "customer", "editor", "engineer", "example", "fictional",
    "fixture", "interviewee", "internal", "operator", "participant", "private", "sample",
    "source", "synthetic", "team", "user",
}
ROLE_PREFIXES = {"author", "case", "customer", "editor", "engineer", "interviewee", "operator", "participant", "user"}
PUBLIC_HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z][a-z0-9-]*[a-z0-9]")


@dataclass(frozen=True)
class Record:
    registry: str
    key: str
    kind: str
    fields: tuple[str, ...]
    links: tuple[str, ...] = ()
    depends_on: tuple[str, ...] = ()


RECORDS = (
    Record("trends", "trend_id", "Trend",
           ("statement", "status", "direction", "observable_indicators", "importance"),
           ("evidence_refs",), ("evidence_refs",)),
    Record("lu_episodes", "lu_id", "Episode",
           ("public_label", "status", "need_statement", "advancement_indicator", "lu1_rationale",
            "benefit_signal", "lu2_rationale", "baseline", "observed_result", "qualification_caveats",
            "unknowns"),
           ("trend_id", "lu1_evidence", "lu2_evidence"), ("trend_id", "lu1_evidence", "lu2_evidence")),
    Record("candidates", "candidate_id", "Discovery candidate",
           ("discovery_path", "disposition", "target_attribute", "discovery_basis"),
           ("candidate_ref",), ("candidate_ref",)),
    Record("search_log", "search_id", "Search route",
           ("branch", "evidentiary_role", "search_type", "next_branch"),
           ("result_refs",), ("result_refs",)),
    Record("search_log", "pyramid_id", "Pyramid",
           ("target_attribute", "network_visibility", "termination_criterion", "termination_reason")),
    Record("lineage", "lineage_id", "Lineage",
           ("independence", "relationship", "rationale"),
           ("member_refs", "evidence_refs"), ("member_refs", "evidence_refs")),
    Record("findings", "finding_id", "Finding",
           ("claim", "epistemic_label", "confidence_rationale"),
           ("evidence_refs", "lu_refs", "trace_refs", "contradictions"),
           ("evidence_refs", "lu_refs", "trace_refs")),
    Record("needs", "need_id", "Need",
           ("statement", "concept_gate_status", "concept_gate_rationale", "propagation_status",
            "transferability_assessment.status", "transferability_assessment.rationale"),
           ("finding_ids", "relevant_trends", "trace_refs", "contradictions",
            "transferability_assessment.evidence_refs"),
           ("finding_ids", "relevant_trends", "trace_refs", "transferability_assessment.evidence_refs")),
    Record("principles", "principle_id", "Solution principle",
           ("principle", "status"), ("need_id", "evidence_refs"), ("need_id", "evidence_refs")),
    Record("shaping_frame", "frame_id", "Research frame",
           ("status", "x.trigger_or_context", "x.current_approach", "x.current_result",
            "x.breakdowns", "y.desired_outcome", "gap"),
           ("need_id", "evidence_refs"), ("need_id", "evidence_refs")),
    Record("fit_criteria", "requirement_id", "Research fit criterion",
           ("requirement", "status", "origin"),
           ("need_id", "frame_ref", "evidence_refs"), ("need_id", "frame_ref", "evidence_refs")),
    Record("concepts", "concept_id", "Research mechanism",
           ("mechanism", "selection_status", "rotation_status", "assumptions", "risks",
            "evidence_needed_next", "rejection_record.layer", "rejection_record.rationale"),
           ("need_id", "requirement_ids", "rejection_record.evidence_refs"),
           ("need_id", "requirement_ids", "rejection_record.evidence_refs")),
    Record("hypotheses", "hypothesis_id", "Hypothesis",
           ("claim", "status", "strongest_plausible_refuter", "update_rationale"),
           ("evidence_for", "evidence_against"), ("evidence_for", "evidence_against")),
    Record("observability", "observability_id", "Observability",
           ("question", "status", "resolution", "acceptance_rationale"),
           ("evidence_refs",), ("evidence_refs",)),
    Record("evidence", "evidence_id", "Evidence", ("public_summary", "evidence_basis"),
           ("source_id", "trend_id", "lu_id"), ("source_id",)),
    Record("sources", "source_id", "Source", ("coverage", "embedded_instruction_risk")),
)

TRACE_RECORDS = (
    ("sequence", "step_id", "Episode trace step", ("action", "context", "result")),
    ("fit_points", "fit_point_id", "Episode fit point",
     ("observed_behavior", "compensating_behavior", "stated_purpose", "inferred_purpose", "unknowns")),
)


def read_state(workspace: Path) -> dict[str, Any]:
    """Read only recognized registries, including partially populated workspaces."""
    state = {}
    for filename, expected in REGISTRY_CONTAINERS.items():
        path = workspace / filename
        if filename != "manifest.json" and not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, expected):
            raise ValueError(f"{filename} must contain a JSON {expected.__name__}")
        state[path.stem] = data
    state["companion_runs"] = inspect_companions(workspace)
    return state


def records(value: Any) -> list[dict]:
    return [row for row in value if isinstance(row, dict)] if isinstance(value, list) else []


def string_values(value: Any) -> list[str]:
    values = value if isinstance(value, list) else [value]
    return [item.strip() for item in values if isinstance(item, str) and item.strip()]


def field_value(row: dict, field: str) -> Any:
    value = row
    for key in field.split("."):
        value = value.get(key) if isinstance(value, dict) else None
    return value


def normalized_text(value: str) -> str:
    return " ".join(unescape(unquote(value)).replace("\\", "").split())


def identity_aliases(value: str) -> list[str]:
    words = value.split()
    if len(words) == 2 and words[0].casefold() in ROLE_PREFIXES:
        words = words[1:]
    elif len(words) not in (2, 3) or not all(word[:1].isupper() and word.isalpha() for word in words):
        return []
    return [word for word in words if len(word) >= 3 and word.casefold() not in GENERIC_IDENTITY_WORDS]


class OutwardText:
    """Withhold known private values even when copied into a projected field."""

    def __init__(self, studies: list[dict]):
        sources = [row for state in studies for row in records(state.get("sources"))]
        evidence = [row for state in studies for row in records(state.get("evidence"))]
        episodes = [row for state in studies for row in records(state.get("lu_episodes"))]
        identities = {
            identity for row in [*evidence, *episodes, *sources]
            for key in ("user_entity", "creator") for identity in string_values(row.get(key))
        }
        aliases = {alias for identity in identities for alias in identity_aliases(identity)}
        self.identities = [
            identity_pattern(identity)
            for identity in sorted(identities | aliases, key=lambda name: (-len(name), name))
        ]
        private_text = {
            normalized_text(value) for row in [*sources, *evidence]
            for key in ("url", "immutable_identifier", "bounded_observation", "verbatim_excerpt",
                        "exact_location", "embedded_instruction_note")
            if key != "url" or row.get("outward_citation_allowed") is not True
            for value in string_values(row.get(key))
        }
        self.private_text = [identity_pattern(value) for value in sorted(private_text) if value]

    def clean(self, value: Any) -> str | None:
        if not isinstance(value, str) or not value.strip():
            return None
        normalized = normalized_text(value)
        if PRIVATE_ADDRESS.search(normalized) or any(pattern.search(normalized) for pattern in self.private_text):
            return "Withheld"
        if any(pattern.search(normalized) for pattern in self.identities):
            for pattern in self.identities:
                normalized = pattern.sub("[withheld identity]", normalized)
            return normalized
        return " ".join(value.split())

    def fields(self, row: dict, keys: tuple[str, ...]) -> dict:
        values = {}
        for key in keys:
            value = field_value(row, key)
            safe = [self.clean(item) for item in string_values(value)]
            if safe:
                values[key] = safe if isinstance(value, list) else safe[0]
        return values

    def citation(self, row: dict) -> str | None:
        if row.get("outward_citation_allowed") is not True:
            return None
        try:
            url = safe_outward_url(row.get("url"))
            if not url:
                return None
            parsed = urlsplit(url)
            hostname = (parsed.hostname or "").rstrip(".").lower()
            port = parsed.port
        except ValueError:
            return None
        if parsed.username is not None or parsed.password is not None or "%" in hostname or port == 0:
            return None
        normalized = normalized_text(url)
        if any(pattern.search(normalized) for pattern in [*self.private_text, *self.identities]):
            return None
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            return url if PUBLIC_HOST.fullmatch(hostname) and hostname.rsplit(".", 1)[-1] not in {
                "localhost", "local", "internal", "lan", "home", "onion"
            } else None
        return url if address.is_global else None


def explicit_generated(row: dict) -> bool:
    return any(
        item.upper() in GENERATED_TYPES
        for key in ("source_type", "evidence_basis", "evidence_type", "evidentiary_role")
        for item in string_values(row.get(key))
    )


def collect(state: dict, privacy: OutwardText) -> tuple[dict, dict[str, set[str]], set[str]]:
    nodes, dependencies, generated = {}, {}, set()

    def add(ref: str, kind: str, row: dict, fields: tuple[str, ...], links: dict, bases: set[str]):
        if ref in nodes:
            raise ValueError(f"duplicate study ref {ref}")
        nodes[ref] = {"id": ref, "kind": kind, "fields": privacy.fields(row, fields), "refs": links}
        dependencies[ref] = bases
        if explicit_generated(row):
            generated.add(ref)

    for spec in RECORDS:
        for row in records(state.get(spec.registry)):
            ref = row.get(spec.key)
            if not isinstance(ref, str) or not ID_PATTERNS[spec.key].fullmatch(ref):
                continue
            links = {field: string_values(field_value(row, field)) for field in spec.links}
            bases = {target for field in spec.depends_on for target in links[field]}
            if spec.kind == "Pyramid":
                hops = records(row.get("hops"))
                links["hops"] = [f"{ref}:hop-{index}" for index in range(1, len(hops) + 1)]
                bases.update(links["hops"])
            fit = row.get("requirement_fit")
            if spec.kind == "Research mechanism" and isinstance(fit, dict):
                links["criteria_not_met"] = [criterion for criterion, meets in fit.items() if meets is False]
                bases.update(links["criteria_not_met"])
            add(ref, spec.kind, row, spec.fields, links, bases)
            if spec.kind == "Pyramid":
                for hop_ref, hop in zip(links["hops"], hops):
                    support = string_values(hop.get("supporting_refs"))
                    add(hop_ref, "Pyramid hop", hop, ("hop_type", "referral_rationale", "advancement_rationale"),
                        {"pyramid": [ref], "supporting_refs": support}, set(support))
            if spec.kind == "Search route" and isinstance(row.get("pair_discovery"), dict):
                discovery = row["pair_discovery"]
                nodes[ref]["fields"].update(privacy.fields(discovery, ("direction", "result_or_limitation")))
                for index, pair in enumerate(records(discovery.get("pairs")), 1):
                    pair_ref = f"{ref}:pair-{index}"
                    support = string_values(pair.get("evidence_refs"))
                    origins = string_values(pair.get("origin_refs"))
                    add(pair_ref, "Candidate need–solution pairing", pair,
                        ("kind", "need", "solution", "context", "baseline", "viability",
                         "incremental_benefit", "cost_and_effort", "transfer_constraints",
                         "externalities", "rival_explanation", "prior_problem",
                         "alternative_formulations", "next_empirical_test"),
                        {"search": [ref], "evidence_refs": support, "origin_refs": origins},
                        set(support + origins))
                    nodes[ref]["refs"].setdefault("candidate_pairs", []).append(pair_ref)
            if spec.kind == "Source":
                citation = privacy.citation(row)
                if citation:
                    nodes[ref]["citation"] = citation
            if spec.kind != "Episode":
                continue
            trace = row.get("trace")
            if not isinstance(trace, dict):
                continue
            nodes[ref]["fields"].update({
                "trace." + key: value for key, value in
                privacy.fields(trace, ("status", "trace_basis", "unknowns")).items()
            })
            trace_refs = string_values(trace.get("evidence_refs"))
            nodes[ref]["refs"]["trace_evidence_refs"] = trace_refs
            dependencies[ref].update(trace_refs)
            for trace_list, id_field, kind, fields in TRACE_RECORDS:
                for detail in records(trace.get(trace_list)):
                    detail_id = detail.get(id_field)
                    if not isinstance(detail_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", detail_id):
                        continue
                    trace_ref = f"{ref}:{detail_id}"
                    refs = {"episode": [ref], "evidence_refs": string_values(detail.get("evidence_refs"))}
                    step_ref = detail.get("step_ref")
                    if isinstance(step_ref, str):
                        refs["step_ref"] = [f"{ref}:{step_ref}"]
                    add(trace_ref, kind, detail, fields, refs, {target for group in refs.values() for target in group})
                    nodes[ref]["refs"].setdefault(trace_list, []).append(trace_ref)
                    dependencies[ref].update(refs["evidence_refs"])
    for row in records(state.get("companion_runs")):
        ref = row.get("run_id")
        if not isinstance(ref, str) or ref == "UNKNOWN" or ref in nodes:
            continue
        support = string_values(row.get("source_refs"))
        add(ref, "Local companion analysis (not human evidence)", row,
            ("status", "operation", "owner", "commit"), {"source_refs": support}, set())
    return nodes, dependencies, generated


def project(state: dict, privacy: OutwardText, study_id: str) -> dict:
    nodes, dependencies, generated = collect(state, privacy)
    fixture_type = state["manifest"].get("fixture_type")
    fixture = fixture_type == "SYNTHETIC_REFERENCE"
    excluded = set()
    if not fixture:
        excluded = set(generated)
        while True:
            next_excluded = excluded | {ref for ref, bases in dependencies.items() if bases & excluded}
            if next_excluded == excluded:
                break
            excluded = next_excluded

    study_number = study_id.removeprefix("study-")
    anchors = set()
    for ref, node in nodes.items():
        # Trace IDs can differ only in case. Headings and JSON use the same unique anchor.
        heading = f"Study {study_number} {ref.replace(':', ' ')}"
        base = heading.lower().replace(" ", "-")
        anchor = base
        suffix = 2
        while anchor in anchors:
            anchor = f"{base}-{suffix}"
            suffix += 1
        node["anchor"] = anchor
        node["heading"] = heading + anchor.removeprefix(base).replace("-", " ")
        anchors.add(anchor)

    def linked(refs: list[str]) -> list[str]:
        return [ref for ref in dict.fromkeys(refs) if ref in nodes and ref not in excluded]

    visible = []
    for ref, node in nodes.items():
        if ref in excluded:
            continue
        node["refs"] = {
            relation: [nodes[target]["anchor"] for target in linked(targets)]
            for relation, targets in node["refs"].items() if linked(targets)
        }
        visible.append(node)
    manifest = state["manifest"]
    outcome = state.get("decision_outcome", {})
    coverage = state.get("coverage", {})
    return {
        "id": study_id,
        "scope": "SYNTHETIC_REFERENCE" if fixture else "LIVE_STUDY" if fixture_type == "NONE" else "UNKNOWN",
        "study_state": privacy.fields(manifest, (
            "mode", "phase", "study_status", "study_execution_level", "interpretive_status",
            "human_review", "deterministic_validation",
        )),
        "decision": privacy.fields(state.get("decision", {}), ("domain", "decision")),
        "decision_result": privacy.fields(outcome, ("status", "recommendation")),
        "decisive_refs": [nodes[ref]["anchor"] for ref in linked([
            *string_values(outcome.get("decisive_finding_refs")),
            *string_values(outcome.get("decisive_lu_refs")),
        ])],
        "uncertainty": {
            **privacy.fields(outcome, ("critical_uncertainties", "contradictions", "change_conditions")),
            **privacy.fields(state.get("freeze", {}), ("unresolved_gaps",)),
            **privacy.fields(coverage, ("likely_underrepresented", "branch_independence.status",
                                        "branch_independence.branches",
                                        "branch_independence.correlated_or_shared_visibility")),
        },
        "generated_or_dependent_records_omitted": len(excluded),
        "records": visible,
    }


def project_workspace(root, state, privacy, study_id):
    projection = project(state, privacy, study_id)
    packet_path = root / "transfer-propagation.json"
    if projection["scope"] == "LIVE_STUDY" and projection["decision_result"].get("status") and packet_path.is_file():
        from transfer_propagation import evaluate
        try:
            packet = json.loads(packet_path.read_text(encoding="utf-8"))
            result = evaluate(root, packet)
            visible = {row["id"]: row["anchor"] for row in projection["records"] if row["kind"] == "Evidence"}
            projection["transfer_graphics"] = project_transfer(packet, result, visible, privacy.clean)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
            projection["transfer_graphics"] = {"status": "INVALID_OR_STALE"}
    if projection["scope"] == "LIVE_STUDY" and projection["decision_result"].get("status"):
        measurements = project_measurements(root, projection["records"], privacy.clean)
        if measurements is not None:
            projection["measurement_graphics"] = measurements
    action_graphics = project_actions(state, projection, privacy.clean)
    if action_graphics is not None:
        projection["action_graphics"] = action_graphics
    return projection


def render_markdown(studies: list[dict]) -> str:
    def cell(value: Any) -> str:
        items = string_values(value)
        return ", ".join(markdown_escape(item) for item in items) or "UNKNOWN"

    def label(field: str) -> str:
        return field.replace(".", " / ").replace("_", " ").capitalize()

    lines = [
        "# Lead User Research Frontier", "",
        "Inspection view of recorded research. Discovery routes and research mechanisms retain their study-local status. "
        "Advancement and benefit are shown separately using recorded descriptions. Verification status comes from the study.",
        "",
    ]
    for study in studies:
        study_number = study["id"].removeprefix("study-")
        lines += [f"## Study {study_number}", ""]
        if study["scope"] == "SYNTHETIC_REFERENCE":
            lines += ["> **Synthetic reference study. Its records are fictional and provide no empirical evidence.**", ""]
        elif study["scope"] == "UNKNOWN":
            lines += ["> **The source study has an unknown fixture type.**", ""]
        if study["generated_or_dependent_records_omitted"]:
            lines += ["> Recognized generated records and records that depend on them are omitted.", ""]
        index = {node["anchor"]: node["id"] for node in study["records"]}

        def link(target: str) -> str:
            return f"[{index[target]}](#{target})"

        for key, value in {**study["study_state"], **study["decision"]}.items():
            lines.append(f"- **{label(key)}** · {cell(value)}")
        if study["decisive_refs"]:
            lines.append(f"- **Decisive refs** · {', '.join(map(link, study['decisive_refs']))}")
        lines += ["", "### Uncertainty and coverage", ""]
        if study["uncertainty"]:
            for key, value in study["uncertainty"].items():
                lines.append(f"- **{label(key)}** · {cell(value)}")
        else:
            lines.append("No uncertainty or coverage assessment recorded.")
        lines += ["", "### Trends and indicators", ""]
        trends = [node for node in study["records"] if node["kind"] == "Trend"]
        if trends:
            lines += ["| Trend | Direction | Observable indicators |", "| --- | --- | --- |"]
            for node in trends:
                values = node["fields"]
                lines.append(
                    f"| {link(node['anchor'])} | {cell(values.get('direction'))} | "
                    f"{cell(values.get('observable_indicators'))} |"
                )
        else:
            lines.append("No trends recorded in this view.")
        lines += ["", "### Relative advancement and benefit", ""]
        episodes = [node for node in study["records"] if node["kind"] == "Episode"]
        if episodes:
            lines += [
                "| Episode | Status | Trend | Advancement | Benefit |",
                "| --- | --- | --- | --- | --- |",
            ]
            for node in episodes:
                values = node["fields"]
                trend = ", ".join(map(link, node["refs"].get("trend_id", []))) or "UNKNOWN"
                lines.append(
                    f"| {link(node['anchor'])} | {cell(values.get('status'))} | {trend} | "
                    f"{cell(values.get('advancement_indicator'))} | {cell(values.get('benefit_signal'))} |"
                )
        else:
            lines.append("No episodes recorded in this view.")
        record_groups: dict[str, list[str]] = {}
        for node in study["records"]:
            record_groups.setdefault(node["kind"], []).append(link(node["anchor"]))
        if record_groups:
            lines += ["", "### Linked records", "", "| Record type | References |", "| --- | --- |"]
            for kind, refs in record_groups.items():
                lines.append(f"| {kind} | {', '.join(refs)} |")
        lines.append("")
        for node in study["records"]:
            # This heading intentionally produces the same fragment as the JSON graph.
            lines += [f"### {markdown_escape(node['heading'])}", "", node["kind"], ""]
            for key, value in node["fields"].items():
                lines.append(f"- **{label(key)}** · {cell(value)}")
            for key, targets in node["refs"].items():
                lines.append(f"- **{label(key)}** · {', '.join(map(link, targets))}")
            if "citation" in node:
                lines.append(f"- [Approved source citation]({node['citation']})")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_html(studies: list[dict], *, program_graphics: str = "") -> str:
    data = json.dumps({"studies": studies}, ensure_ascii=True).replace("<", "\\u003c")
    template = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lead User Research Frontier</title>
<style>
:root{color-scheme:light;background:#f7f6f1;color:#222820;font:16px/1.55 system-ui,sans-serif}
body{margin:auto;max-width:1160px;padding:clamp(1rem,4vw,3.2rem)}h1,h2,h3{line-height:1.18}h1{font:600 clamp(2rem,5vw,3.5rem)/1.05 Georgia,serif;margin:.4rem 0 1rem}
header{padding-bottom:1rem;border-bottom:1px solid #bbbfb2} a{color:#195840} a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #25694c;outline-offset:3px}
.grid{display:grid;grid-template-columns:minmax(230px,1fr) minmax(0,2fr);gap:1.4rem;margin-top:1rem}.panel{background:white;border:1px solid #d7d9d0;border-radius:6px;padding:1rem;min-width:0}
label{display:block;font-weight:600;margin-top:.5rem}input,select{width:100%;box-sizing:border-box;padding:.55rem;background:white;color:#222820;border:1px solid #888d80;border-radius:3px;font:inherit}ul{padding-left:1.3rem}#list{max-height:60vh;overflow:auto;margin-bottom:0}li{margin:.25rem 0;overflow-wrap:anywhere}dt{font-weight:650}dd{margin:0 0 .6rem;overflow-wrap:anywhere}
#focus:focus{outline:2px solid #25694c;outline-offset:2px}.where{font-size:.9rem;color:#4c584e} @media(max-width:720px){.grid{grid-template-columns:1fr}#list{max-height:30vh}}
.decision-visuals{margin:1.5rem 0}.decision-chart{margin:1.5rem 0;padding:1rem 0;border-top:1px solid #bbbfb2}.decision-chart-row{margin:1.1rem 0;overflow-wrap:anywhere}.decision-chart-series{display:flex;justify-content:space-between;gap:1rem;font-size:.85rem;margin-top:.35rem}.decision-chart-track{height:.7rem;background:#e4e4df}.decision-chart-bar{height:100%;background:#507991}.decision-chart-bar.bar-1{background:#a56b3d}.decision-chart-links{margin:.2rem 0}.decision-chart figcaption{font-size:.9rem}.decision-chart a{overflow-wrap:anywhere}.decision-matrix{overflow-x:auto}.decision-matrix table{border-collapse:collapse;width:100%}.decision-matrix th,.decision-matrix td{padding:.5rem;text-align:left;border:1px solid #d7d9d0;min-width:7rem;vertical-align:top}.decision-matrix .fit-met{background:#e5eee4}.decision-matrix .fit-not-met{background:#f8e6d9}.decision-matrix .fit-unknown{background:#efefea}
__TRANSFER_STYLE__
__MEASUREMENT_STYLE__
__ACTION_STYLE__
</style></head><body>
<header><h1>Lead User Research Frontier</h1><div id="summary"></div></header>
__PROGRAM_GRAPHICS__
__DECISION_VISUALS__
<main class="grid"><nav class="panel" aria-label="Records"><label for="kind">Record type</label><select id="kind"><option value="">All records</option></select>
<label for="search">Filter by text or ID</label><input id="search" type="search"><p id="count" class="where" role="status"></p><ul id="list"></ul></nav>
<article id="focus" class="panel" tabindex="-1" aria-labelledby="record-title"><h2 id="record-title">Select a record</h2><div id="record"></div></article></main>
<noscript>Enable JavaScript to inspect the linked records.</noscript>
<script id="frontier-data" type="application/json">__STUDIES__</script>
<script>
const studies=JSON.parse(document.getElementById('frontier-data').textContent).studies;
const records=studies.flatMap(s=>s.records), nodes=new Map(records.map(n=>[n.anchor,n]));
const get=id=>document.getElementById(id);
function add(parent,tag,value){const el=document.createElement(tag);el.textContent=value;parent.append(el);return el;}
function label(key){return key.replaceAll('_',' ').replaceAll('.',' / ');}
function link(parent,node){const a=add(parent,'a',node.heading||node.id);a.href='#'+encodeURIComponent(node.anchor);return a;}
for(const s of studies){
  const part=add(get('summary'),'section','');
  add(part,'h2',s.decision.domain||s.id);
  add(part,'p',s.decision.decision||'');
  if(s.decision_result.status) add(part,'p',s.decision_result.status+' · '+(s.decision_result.recommendation||''));
  if(s.scope==='SYNTHETIC_REFERENCE') add(part,'p','Synthetic reference study. Its records do not supply empirical evidence.');
  const state=s.study_state, uncertainty=s.uncertainty;
  const status=[
    ['Study',state.study_execution_level],['Interpretation',state.interpretive_status],
    ['Human review',state.human_review],['Discovery branch independence',uncertainty['branch_independence.status']],
  ].filter(([,value])=>value).map(([key,value])=>key+' '+label(value).toLowerCase());
  if(status.length) add(part,'p',status.join(' · ')).className='where';
  if(Object.keys(uncertainty).length){const details=add(part,'details','');
    add(details,'summary','Uncertainties and coverage');
    const items=add(details,'dl','');
    for(const [key,value] of Object.entries(uncertainty)){
      add(items,'dt',label(key));
      add(items,'dd',Array.isArray(value)?value.join(' · '):String(value));
    }
  }
  if(s.decisive_refs.length){const p=add(part,'p','Decisive records: '); s.decisive_refs.forEach((a,i)=>{if(i)p.append(', ');link(p,nodes.get(a));});}
}
for(const value of [...new Set(records.map(row=>row.kind))].sort()) add(get('kind'),'option',value).value=value;
function filter(){
  const term=get('search').value.trim().toLowerCase(), kind=get('kind').value;
  const rows=records.filter(n=>(!kind||n.kind===kind)&&(!term||JSON.stringify([n.id,n.kind,n.fields]).toLowerCase().includes(term)));
  get('list').replaceChildren();for(const n of rows) link(add(get('list'),'li',''),n);
  get('count').textContent=rows.length+' of '+records.length+' records';
}
function detail(moveFocus){
  const node=nodes.get(location.hash.slice(1)); if(!node) return;
  get('record-title').textContent=node.heading||node.id;
  const body=get('record');body.replaceChildren(); add(body,'p',node.kind).className='where';
  const items=add(body,'dl','');
  for(const [key,value] of Object.entries(node.fields)){add(items,'dt',label(key));add(items,'dd',Array.isArray(value)?value.join(' · '):String(value));}
  for(const [key,refs] of Object.entries(node.refs)){add(items,'dt',label(key));const dd=add(items,'dd','');refs.forEach((a,i)=>{if(i)dd.append(', ');link(dd,nodes.get(a));});}
  if(node.citation&&/^https?:\\/\\//i.test(node.citation)){const a=add(body,'a','Open original source');a.href=node.citation;}
  if(moveFocus)get('focus').focus();
}
get('search').addEventListener('input',filter);get('kind').addEventListener('change',filter);
window.addEventListener('hashchange',()=>detail(true));filter();detail(false);
</script></body></html>
"""
    replacements = {"__TRANSFER_STYLE__": TRANSFER_STYLE, "__MEASUREMENT_STYLE__": MEASUREMENT_STYLE,
                    "__ACTION_STYLE__": ACTION_STYLE, "__STUDIES__": data,
                    "__PROGRAM_GRAPHICS__": program_graphics, "__DECISION_VISUALS__": render_decision_visuals(studies)}
    return re.sub("|".join(re.escape(key) for key in replacements), lambda match: replacements[match.group()], template)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", nargs="+", type=Path, help="Lead User study workspace(s)")
    parser.add_argument("--format", choices=("markdown", "json", "html"), default="markdown")
    parser.add_argument("--output", type=Path, help="Write the view to a file (default: stdout)")
    args = parser.parse_args()
    workspaces = [workspace.resolve() for workspace in args.workspace]
    if len(set(workspaces)) != len(workspaces):
        parser.error("specify each workspace only once")
    if args.output:
        protected = {root / name for root in workspaces for name in (*STATE_FILES, "outputs/decision-brief.md")}
        if args.output.resolve() in {path.resolve() for path in protected}:
            parser.error("output must be separate from canonical study state and the Decision Brief")
    try:
        raw_studies = [read_state(workspace) for workspace in workspaces]
        privacy = OutwardText(raw_studies)
        studies = [project_workspace(workspace, state, privacy, f"study-{i}")
                   for i, (workspace, state) in enumerate(zip(workspaces, raw_studies), 1)]
        if args.format == "json":
            view = json.dumps({"studies": studies}, indent=2, ensure_ascii=False) + "\n"
        else:
            view = render_html(studies) if args.format == "html" else render_markdown(studies)
        if args.output:
            args.output.write_text(view, encoding="utf-8")
        else:
            print(view, end="")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
