#!/usr/bin/env python3
"""Render a privacy-safe, evidence-linked Lead User Decision Brief."""

from __future__ import annotations

import argparse
from functools import partial
import json
import re
from pathlib import Path
from typing import Any, Callable

from report_safety import (
    identifying_report_excerpt,
    identity_pattern,
    markdown_escape,
    redact_sensitive_text,
    safe_outward_url,
)
from companion_methods import inspect as inspect_companions
from counterfactuals import inspect as inspect_counterfactuals
from transfer_propagation import inspect as inspect_transfer, summary as transfer_summary
from simulation_handoff import inspect as inspect_simulation
from study_fingerprint import study_fingerprint
from decision_visuals import markdown_lines as decision_comparison_lines
from research_frontier import OutwardText, project_workspace, read_state


def load(root: Path, name: str, default: Any) -> Any:
    path = root / name
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


Escape = Callable[[object], str]


def bullets(
    values: list[Any],
    empty: str = "None recorded.",
    *,
    trusted_markdown: bool = False,
    escape: Escape = markdown_escape,
) -> str:
    if not values:
        return f"- {escape(empty)}"
    return "\n".join(
        f"- {value if trusted_markdown else escape(value)}"
        for value in values
    )


def safe_join(values: Any, separator: str = ", ", empty: str = "none", *,
              escape: Escape = markdown_escape) -> str:
    if not isinstance(values, list) or not values:
        return escape(empty)
    return separator.join(escape(value) for value in values)


def safe_token(value: object) -> str:
    token = str(value)
    if re.fullmatch(r"[A-Za-z0-9_-]+", token):
        return token
    return markdown_escape(token)


def indexed(rows: list[dict[str, Any]], key: str) -> dict[str, dict[str, Any]]:
    return {
        row[key]: row
        for row in rows
        if isinstance(row, dict) and isinstance(row.get(key), str) and row.get(key)
    }


def ref_link(ref: str) -> str:
    anchor = re.sub(r"[^a-z0-9_-]", "", ref.lower()) or "record"
    return f"[{markdown_escape(ref)}](#{anchor})"


def evidence_links(refs: list[str]) -> str:
    return ", ".join(ref_link(ref) for ref in dict.fromkeys(refs)) or "none recorded"


def public_lu_label(row: dict[str, Any]) -> str:
    label = row.get("public_label")
    if isinstance(label, str) and label.strip():
        return label.strip()
    return "Anonymized Lead User episode"


def source_citation(source: dict[str, Any], escape: Escape) -> str:
    title = str(source.get("title") or source.get("source_id") or "Source")
    url = safe_outward_url(source.get("url"))
    if source.get("outward_citation_allowed") is True and url:
        return f"[{escape(title)}]({url})"
    return f"{markdown_escape(source.get('source_id', 'Source'))} (citation withheld)"


def render_action(action: dict[str, Any], escape: Escape) -> list[str]:
    action_id = markdown_escape(action.get("action_id", "A?"))
    lines = [f"### {action_id} — {escape(action.get('action', 'Action missing'))}", ""]
    lines += [
        f"- **Owner:** {escape(action.get('owner', 'UNKNOWN'))}",
        f"- **Timebox:** {escape(action.get('timebox', 'UNKNOWN'))}",
        f"- **Deliverable:** {escape(action.get('deliverable', 'UNKNOWN'))}",
        f"- **Success condition:** {escape(action.get('success_condition', 'UNKNOWN'))}",
        f"- **Stop condition:** {escape(action.get('stop_condition', 'UNKNOWN'))}",
        f"- **Decision at end:** {escape(action.get('decision_at_end', 'UNKNOWN'))}",
        "",
        "**Evidence to collect**",
        "",
        bullets(action.get("evidence_to_collect", []), escape=escape),
        "",
    ]
    design = action.get("test_design")
    if isinstance(design, dict):
        labels = (
            ("Crux", "crux"), ("Observation", "observation"), ("Refuter", "refuter"),
            ("Why this next", "qualitative_priority"), ("Cost", "cost"),
            ("Feasibility", "feasibility"), ("Permission", "permission"),
            ("If positive", "if_positive"), ("If negative", "if_negative"),
            ("If ambiguous", "if_ambiguous"),
        )
        lines += [f"- **{label}:** {escape(design.get(key, 'UNKNOWN'))}" for label, key in labels]
        lines.append("")
    return lines


def redact_private_entities(rendered: str, episodes: list[dict[str, Any]]) -> str:
    """Prevent an exact internal identity from leaking through free-text fields."""
    for row in episodes:
        if row.get("identity_surface_allowed") is True:
            continue
        internal = row.get("user_entity")
        if not isinstance(internal, str) or not internal.strip():
            continue
        replacement = markdown_escape(public_lu_label(row))
        rendered = identity_pattern(internal).sub(lambda _match: replacement, rendered)
        escaped_internal = markdown_escape(internal)
        if escaped_internal != internal:
            rendered = identity_pattern(escaped_internal).sub(
                lambda _match: replacement,
                rendered,
            )
    return rendered


def redact_withheld_sources(rendered: str, sources: list[dict[str, Any]]) -> str:
    """Remove withheld citation locations and identifiers from outward prose."""
    for source in sources:
        if not isinstance(source, dict) or source.get("outward_citation_allowed") is True:
            continue
        source_id = markdown_escape(source.get("source_id", "Source"))
        for field in ("url", "immutable_identifier"):
            value = source.get(field)
            if isinstance(value, str) and value.strip():
                rendered = redact_sensitive_text(rendered, value, f"{source_id} (citation withheld)")
    return rendered


SIMULATION_HEADING = "## Behavioral Simulation status"


def simulation_lines(root: Path) -> list[str]:
    results = inspect_simulation(root)
    if not results:
        return []
    lines = [SIMULATION_HEADING, "",
             "Model-derived material may suggest an empirical test. It carries no human evidence or gate authority.", ""]
    for result in results:
        status = result["status"]
        if status == "MODEL_DERIVED":
            lines.append(f'- {safe_token(result["scenario_id"])} — {safe_token(result["grade"])}; '
                         f'{safe_token(result["validation"])}. Use: suggest a real-world test.')
        else:
            lines.append(f"- {status}")
    return lines + [""]


def optional_analysis_lines(root: Path, hypotheses: list, needs: list, principles: list,
                            escape: Escape) -> list[str]:
    sections: list[str] = []
    contrasts = [
        (row.get("hypothesis_id"), row["contrast"]) for row in hypotheses
        if isinstance(row.get("contrast"), dict)
    ]
    mechanisms = [
        (row.get("principle_id"), row["conditional_mechanism"]) for row in principles
        if isinstance(row.get("conditional_mechanism"), dict)
    ]
    if contrasts or mechanisms:
        sections += ["## Working inferences and rivals", ""]
        for ref, row in contrasts:
            if row.get("kind") == "NOT_APPLICABLE":
                sections.append(f'- {safe_token(ref)} — {escape(row.get("rationale", "UNKNOWN"))}')
            else:
                differs = escape(row.get("discriminating_observation", "UNKNOWN"))
                sections.append(f'- {safe_token(ref)} — {escape(row.get("alternative", "UNKNOWN"))}. '
                                f'Distinguish by observing {differs}.')
        for ref, row in mechanisms:
            sections.append(f'- {safe_token(ref)} — Proposed M: {escape(row.get("condition", "UNKNOWN"))}. '
                            f'{escape(row.get("behavioral_relation", "UNKNOWN"))}.')
        sections.append("")

    transfer = [
        (row.get("need_id"), contrast) for row in needs
        for contrast in (row.get("transferability_assessment") or {}).get("contrasts", [])
        if isinstance(contrast, dict)
    ]
    if transfer:
        sections += ["## Transfer assumptions", ""]
        for ref, row in transfer:
            sections.append(f'- {safe_token(ref)} — {escape(row.get("dimension", "UNKNOWN"))}: '
                            f'{safe_token(row.get("status", "UNKNOWN"))}. '
                            f'Refuter: {escape(row.get("refuter", "UNKNOWN"))}.')
        sections.append("")

    comparisons, errors = inspect_counterfactuals(root)
    if comparisons or errors:
        sections += ["## Intervention comparisons", "",
                     "Analyst hypotheses over the recorded baseline. Test the predicted behavior in the real workflow.", ""]
        if errors:
            sections.append("- Review the local comparison state before using it.")
        else:
            for result in comparisons:
                row = result["scenario"]
                status = result["status"]
                prefix = f'- {safe_token(row["scenario_id"])} — {status}'
                if status == "CURRENT":
                    prefix += (f': {escape(row["intervention"])}. '
                               f'Refuter: {escape(row["refuter"])}. '
                               f'Next test: {escape(row["smallest_test"])}.')
                sections.append(prefix)
        sections.append("")
    companion_rows = inspect_companions(root)
    if companion_rows:
        sections += ["## Companion method execution", "",
                     "Local analytical receipts only; no human evidence or decision authority.", ""]
        for row in companion_rows:
            sections.append(f'- {safe_token(row["run_id"])} — {safe_token(row["status"])}; '
                            f'{safe_token(row.get("operation", "UNKNOWN"))}.')
        sections.append("")
    transfer, transfer_errors = inspect_transfer(root)
    if transfer is not None or transfer_errors:
        sections += ["## Transfer and propagation diagnostics", "", "Analytical only; not population or decision evidence.", ""]
        sections.extend([f"- {escape(line)}" for line in transfer_summary(transfer)] if transfer is not None else ["- Repair or archive the invalid or stale diagnostic packet."])
        sections.append("")
    return sections + simulation_lines(root)


def render(root: Path) -> str:
    manifest = load(root, "manifest.json", {})
    decision = load(root, "decision.json", {})
    outcome = load(root, "decision_outcome.json", {})
    coverage = load(root, "coverage.json", {})
    findings = load(root, "findings.json", [])
    episodes = load(root, "lu_episodes.json", [])
    evidence = load(root, "evidence.json", [])
    sources = load(root, "sources.json", [])
    needs = load(root, "needs.json", [])
    shaping_frames = load(root, "shaping_frame.json", [])
    criteria = load(root, "fit_criteria.json", [])
    concepts = load(root, "concepts.json", [])
    hypotheses = load(root, "hypotheses.json", [])
    observability = load(root, "observability.json", [])
    analysis_runs = load(root, "analysis_runs.json", [])

    excerpts = [
        row["verbatim_excerpt"] for row in evidence
        if identifying_report_excerpt(row.get("verbatim_excerpt"))
    ]

    def outward(value: object) -> str:
        text = str(value)
        for excerpt in excerpts:
            text = redact_sensitive_text(text, excerpt, "source excerpt withheld")
        return markdown_escape(text)

    public_bullets = partial(bullets, escape=outward)
    public_join = partial(safe_join, escape=outward)

    finding_by_id = indexed(findings, "finding_id")
    lu_by_id = indexed(episodes, "lu_id")
    evidence_by_id = indexed(evidence, "evidence_id")
    source_by_id = indexed(sources, "source_id")

    lines: list[str] = ["# Lead User Research — Decision Brief", ""]
    if manifest.get("fixture_type") == "SYNTHETIC_REFERENCE":
        lines += [
            "> **Synthetic reference fixture — not empirical human or market evidence.**",
            "",
        ]
    lines += ["## Decision", "", outward(decision.get("decision") or "UNKNOWN"), ""]
    status = outcome.get("status") or "NOT_DECIDED"
    lines += [
        f"## Recommendation — {safe_token(status)}",
        "",
        outward(outcome.get("recommendation") or "No recommendation recorded."),
        "",
    ]
    lines += ["## Why", "", public_bullets(outcome.get("why", [])), ""]

    lines += ["## Decisive evidence", ""]
    decisive_rows: list[str] = []
    for ref in outcome.get("decisive_finding_refs", []):
        row = finding_by_id.get(ref, {})
        decisive_rows.append(
            f"**{ref_link(ref)} — {outward(row.get('epistemic_label', 'UNKNOWN'))}** — "
            f"{outward(row.get('claim', 'Missing finding text'))}"
        )
    for ref in outcome.get("decisive_lu_refs", []):
        row = lu_by_id.get(ref, {})
        decisive_rows.append(
            f"**{ref_link(ref)} — {outward(row.get('status', 'UNKNOWN'))}** — "
            f"{outward(row.get('need_statement', 'Missing LU need statement'))} "
            f"({outward(public_lu_label(row))})"
        )
    lines += [
        public_bullets(
            decisive_rows,
            "No decisive evidence refs recorded.",
            trusted_markdown=True,
        ),
        "",
    ]

    lines += ["## Critical uncertainty", "", public_bullets(outcome.get("critical_uncertainties", [])), ""]
    lines += ["## Action now", ""]
    actions = outcome.get("action_now", [])
    if actions:
        for action in actions:
            if isinstance(action, dict):
                lines += render_action(action, outward)
    else:
        lines += ["- No operational action recorded.", ""]
    lines += ["## What would change this decision", "", public_bullets(outcome.get("change_conditions", [])), ""]

    lines += ["## What the evidence supports", "", public_bullets(outcome.get("what_evidence_supports", [])), ""]
    lines += ["## What the evidence does not support", "", public_bullets(outcome.get("what_evidence_does_not_support", [])), ""]
    lines += ["## What could make us wrong", "", public_bullets(outcome.get("contradictions", [])), ""]

    if hypotheses:
        lines += ["## Hypothesis challenge", ""]
        lines += [
            public_bullets(
                [
                    f"{safe_token(row.get('hypothesis_id', 'H?'))} — {safe_token(row.get('status', 'UNTESTED'))} — "
                    f"{outward(row.get('claim', 'Missing hypothesis'))}"
                    + (
                        f" — {outward(row.get('update_rationale'))}"
                        if row.get("update_rationale")
                        else ""
                    )
                    for row in hypotheses
                    if isinstance(row, dict)
                ],
                trusted_markdown=True,
            ),
            "",
        ]

    critical_observability = [
        row for row in observability
        if isinstance(row, dict) and row.get("decision_critical") is True
    ]
    if critical_observability:
        lines += ["## Observability / fieldwork gate", ""]
        lines += [
            public_bullets(
                [
                    f"{safe_token(row.get('observability_id', 'O?'))} — {safe_token(row.get('status', 'UNKNOWN'))} — "
                    f"{outward(row.get('question', 'Missing question'))}"
                    + (
                        f" — Fieldwork: {outward(row.get('fieldwork_referral'))}"
                        if row.get("fieldwork_referral")
                        else ""
                    )
                    for row in critical_observability
                ],
                trusted_markdown=True,
            ),
            "",
        ]

    if analysis_runs:
        lines += ["## AI analysis validation", ""]
        lines += [
            public_bullets(
                [
                    f"{safe_token(row.get('analysis_run_id', 'AR?'))} — "
                    f"{outward(row.get('model', 'UNKNOWN'))} {outward(row.get('model_version', ''))}".strip()
                    + f" — sampled validation: "
                    f"{safe_token((row.get('sampled_validation') or {}).get('status', 'NOT_ASSESSED'))}"
                    for row in analysis_runs
                    if isinstance(row, dict)
                    and isinstance(row.get("sampled_validation") or {}, dict)
                ],
                trusted_markdown=True,
            ),
            "",
        ]

    shaped = [
        need
        for need in needs
        if isinstance(need, dict) and need.get("concept_gate_status") == "PASS"
    ]
    if shaped or criteria or concepts:
        lines += ["## Opportunity shaping", ""]
        for need in shaped:
            need_id = need.get("need_id")
            lines += [
                f"### {safe_token(need_id)} — {outward(need.get('statement', 'Need statement missing'))}",
                "",
            ]
            frames = [
                row
                for row in shaping_frames
                if isinstance(row, dict) and row.get("need_id") == need_id
            ]
            reqs = [
                row
                for row in criteria
                if isinstance(row, dict) and row.get("need_id") == need_id
            ]
            mechanisms = [
                row
                for row in concepts
                if isinstance(row, dict) and row.get("need_id") == need_id
            ]
            passing_reqs = [row for row in reqs if row.get("status") == "PASS"]
            nonpassing_reqs = [row for row in reqs if row.get("status") != "PASS"]
            if frames:
                lines += ["**Shaping frame (x → f() → y)**", ""]
                for frame in frames:
                    x = frame.get("x") if isinstance(frame.get("x"), dict) else {}
                    f_value = frame.get("f") if isinstance(frame.get("f"), dict) else {}
                    y = frame.get("y") if isinstance(frame.get("y"), dict) else {}
                    lines += [
                        f"- Frame: {safe_token(frame.get('frame_id', 'SF?'))} — {safe_token(frame.get('status', 'UNKNOWN'))}",
                        f"- x — trigger/context: {outward(x.get('trigger_or_context', 'UNKNOWN'))}",
                        f"- x — current approach: {outward(x.get('current_approach', 'UNKNOWN'))}",
                        f"- x — current result: {outward(x.get('current_result', 'UNKNOWN'))}",
                        f"- x — breakdowns: {public_join(x.get('breakdowns', []), '; ', 'none recorded')}",
                        f"- f(): {safe_token(f_value.get('status', 'UNKNOWN'))}",
                        f"- y — desired outcome: {outward(y.get('desired_outcome', 'UNKNOWN'))}",
                        f"- Gap: {outward(frame.get('gap', 'UNKNOWN'))}",
                        f"- Boundaries: {public_join(frame.get('boundaries', []), '; ', 'none recorded')}",
                        f"- Human acceptance: {safe_token(frame.get('accepted_by_human', False))}",
                        f"- Acceptance note: {outward(frame.get('acceptance_note') or 'none recorded')}",
                        "",
                    ]
            lines += ["**Passing fitness conditions**", ""]
            lines += [
                public_bullets(
                    [
                        f"{row.get('requirement_id')} — {row.get('requirement')}"
                        for row in passing_reqs
                    ],
                    "No PASS fitness conditions recorded.",
                ),
                "",
            ]
            if nonpassing_reqs:
                lines += ["**Provisional or failed criteria**", ""]
                lines += [
                    public_bullets(
                        [
                            f"{row.get('requirement_id')} — {row.get('status')} — "
                            f"{row.get('requirement')}"
                            for row in nonpassing_reqs
                        ]
                    ),
                    "",
                ]
            if mechanisms:
                lines += ["**Candidate and selected mechanisms**", ""]
                for mechanism in mechanisms:
                    lines += [
                        f"#### {safe_token(mechanism.get('concept_id', 'M?'))} — {outward(mechanism.get('mechanism'))}",
                        "",
                        f"- Selection status: {safe_token(mechanism.get('selection_status', 'UNKNOWN'))}",
                        f"- Selected by human: {safe_token(mechanism.get('selected_by_human', False))}",
                        f"- Selection note: {outward(mechanism.get('selection_note') or 'none recorded')}",
                        f"- Rotation status: {safe_token(mechanism.get('rotation_status', 'UNKNOWN'))}",
                        f"- Requirements: {public_join(mechanism.get('requirement_ids', []))}",
                        f"- Assumptions: {public_join(mechanism.get('assumptions', []), '; ', 'none recorded')}",
                        f"- Risks: {public_join(mechanism.get('risks', []), '; ', 'none recorded')}",
                        f"- Evidence needed next: {public_join(mechanism.get('evidence_needed_next', []), '; ', 'none recorded')}",
                        "",
                    ]
                    parts = mechanism.get("parts", [])
                    if isinstance(parts, list) and parts:
                        lines += ["**Rotated parts × requirements**", ""]
                        lines += [
                            public_bullets(
                                [
                                    f"{part.get('part_id', 'P?')} — {part.get('mechanism', 'Missing mechanism')} — requirements: {', '.join(part.get('requirement_ids', [])) or 'none'}"
                                    for part in parts
                                    if isinstance(part, dict)
                                ]
                            ),
                            "",
                        ]

    lines += ["## Discovery coverage", ""]
    routes = coverage.get("need_solution_routes")
    if isinstance(routes, dict):
        lines += ["### Need–solution discovery routes", "",
                  "Route completion is not validation of a pairing or demand.", ""]
        for direction in ("NEED_LED", "SOLUTION_LED", "PAIR_LED"):
            route = routes.get(direction)
            if isinstance(route, dict):
                lines.append(f"- {direction}: {outward(route.get('status', 'UNKNOWN'))} "
                             f"({public_join(route.get('search_refs', []))}).")
        lines.append("")
    lines += ["### Likely overrepresented", "", public_bullets(coverage.get("likely_overrepresented", [])), ""]
    lines += ["### Likely underrepresented", "", public_bullets(coverage.get("likely_underrepresented", [])), ""]
    lines += ["### Inaccessible / private areas", "", public_bullets(coverage.get("inaccessible_or_private", [])), ""]
    lines += ["### Corrective discovery", "", public_bullets(coverage.get("corrective_actions", [])), ""]
    lines += ["### Fieldwork referrals", "", public_bullets(coverage.get("fieldwork_referrals", [])), ""]
    branch_independence = coverage.get("branch_independence")
    if isinstance(branch_independence, dict):
        lines += [
            "### Discovery branch independence",
            "",
            f"- Status: {safe_token(branch_independence.get('status', 'NOT_ASSESSED'))}",
            f"- Rationale: {outward(branch_independence.get('rationale', 'None recorded'))}",
            f"- Branches: {public_join(branch_independence.get('branches'), '; ')}",
            f"- Shared visibility: {public_join(branch_independence.get('correlated_or_shared_visibility'), '; ')}",
            f"- Next actions: {public_join(branch_independence.get('next_actions'), '; ')}",
            "",
        ]

    lines += ["## Recommended next evidence", "", public_bullets(outcome.get("recommended_next_evidence", [])), ""]
    lines += ["## Priority human review", "", public_bullets(outcome.get("priority_human_review", [])), ""]

    lines += ["## Study execution", ""]
    lines += [
        f"- Fixture type: {safe_token(manifest.get('fixture_type', 'UNKNOWN'))}",
        f"- Run mode: {safe_token(manifest.get('mode', 'UNKNOWN'))}",
        f"- Current phase: {safe_token(manifest.get('phase', 'UNKNOWN'))}",
        f"- Study status: {safe_token(manifest.get('study_status', 'UNKNOWN'))}",
        f"- Execution level: {safe_token(manifest.get('study_execution_level', 'UNKNOWN'))}",
        f"- Basis: {public_join(manifest.get('study_execution_basis', []), ', ', 'none recorded')}",
        "",
    ]

    lines += ["## Verification state", ""]
    lines += [
        f"- Human review: {safe_token(manifest.get('human_review', 'UNKNOWN'))}",
        f"- Deterministic validation: {safe_token(manifest.get('deterministic_validation', 'UNKNOWN'))}",
        f"- Interpretation completion: {safe_token(manifest.get('interpretation_completion', 'UNKNOWN'))}",
        f"- Interpretive status: {safe_token(manifest.get('interpretive_status', 'UNKNOWN'))}",
        f"- Model checklist: {safe_token(manifest.get('model_check', 'UNKNOWN'))}",
        f"- State fingerprint: {study_fingerprint(root)}",
        "",
    ]

    principles = load(root, "principles.json", [])
    lines += optional_analysis_lines(root, hypotheses, needs, principles, outward)

    if outcome.get("status") and (root / "manifest.json").is_file():
        state = read_state(root)
        projection = project_workspace(root, state, OutwardText([state]), "study-1")
        lines += decision_comparison_lines(projection, outward)

    lines += ["## Evidence drill-down", ""]
    drill_evidence_refs: list[str] = []
    for ref in outcome.get("decisive_finding_refs", []):
        row = finding_by_id.get(ref, {})
        finding_evidence = list(row.get("evidence_refs", []))
        for lu_ref in row.get("lu_refs", []):
            episode = lu_by_id.get(lu_ref, {})
            finding_evidence.extend(episode.get("lu1_evidence", []))
            finding_evidence.extend(episode.get("lu2_evidence", []))
        finding_evidence = [item for item in finding_evidence if item in evidence_by_id]
        lines += [f"### {safe_token(ref)}", ""]
        lines += [
            f"- Epistemic label: {outward(row.get('epistemic_label', 'UNKNOWN'))}",
            f"- Claim: {outward(row.get('claim', 'Missing finding text'))}",
            f"- Confidence rationale: {outward(row.get('confidence_rationale', 'None recorded'))}",
            f"- LU refs: {public_join(row.get('lu_refs', []))}",
            f"- Evidence: {evidence_links(finding_evidence)}",
            f"- Contradictions: {public_join(row.get('contradictions', []), '; ', 'none recorded')}",
            "",
        ]
        drill_evidence_refs.extend(finding_evidence)

    for ref in outcome.get("decisive_lu_refs", []):
        row = lu_by_id.get(ref, {})
        lu1_evidence = [item for item in row.get("lu1_evidence", []) if item in evidence_by_id]
        lu2_evidence = [item for item in row.get("lu2_evidence", []) if item in evidence_by_id]
        lines += [f"### {safe_token(ref)}", ""]
        lines += [
            f"- Public label: {outward(public_lu_label(row))}",
            f"- Status: {outward(row.get('status', 'UNKNOWN'))}",
            f"- Trend: {outward(row.get('trend_id', 'UNKNOWN'))}",
            f"- Emerging need: {outward(row.get('need_statement', 'UNKNOWN'))}",
            f"- Advancement indicator: {outward(row.get('advancement_indicator', 'UNKNOWN'))}",
            f"- LU1 rationale: {outward(row.get('lu1_rationale', 'UNKNOWN'))}",
            f"- LU1 evidence: {evidence_links(lu1_evidence)}",
            f"- Benefit signal: {outward(row.get('benefit_signal', 'UNKNOWN'))}",
            f"- LU2 rationale: {outward(row.get('lu2_rationale', 'UNKNOWN'))}",
            f"- LU2 evidence: {evidence_links(lu2_evidence)}",
            f"- Qualification caveats: {public_join(row.get('qualification_caveats', []), '; ', 'none recorded')}",
            "",
        ]
        drill_evidence_refs.extend(lu1_evidence)
        drill_evidence_refs.extend(lu2_evidence)

    seen: set[str] = set()
    for ref in drill_evidence_refs:
        if ref in seen:
            continue
        seen.add(ref)
        row = evidence_by_id.get(ref, {})
        source = source_by_id.get(row.get("source_id"), {})
        lines += [f"#### {safe_token(ref)}", ""]
        lines += [
            f"- Public summary: {outward(row.get('public_summary') or 'See the structured evidence record; raw source content is not reproduced outwardly.')}",
            f"- Evidence type: {outward(row.get('evidence_type', 'UNKNOWN'))}",
            f"- Evidence basis: {safe_token(row.get('evidence_basis', 'UNKNOWN'))}",
            f"- Source: {source_citation(source, outward)}",
            f"- Source coverage: {outward(source.get('coverage', 'UNKNOWN'))}",
            f"- Source ref: {outward(row.get('source_id', 'UNKNOWN'))}",
            "",
        ]

    rendered = "\n".join(lines).rstrip() + "\n"
    rendered = redact_private_entities(rendered, episodes)
    rendered = redact_withheld_sources(rendered, sources)
    return rendered


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace")
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    root = Path(args.workspace)
    rendered = render(root)
    output = Path(args.output) if args.output else root / "outputs" / "decision-brief.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(rendered, encoding="utf-8")
    print(f"Rendered Decision Brief to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
