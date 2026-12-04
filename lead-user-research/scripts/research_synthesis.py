"""Compose the outward research report from validated canonical study records."""

from original_research_input import FIELDS as BRIEF_FIELDS, LISTS as BRIEF_LISTS, read_original
from research_frontier import OutwardText, project, read_state, records
from simulation_handoff import inspect as inspect_simulation
from study_fingerprint import study_fingerprint

CONTRACT = "lur-native-research-synthesis-v1"
REPORT = "research-synthesis.html"
INDEX = "research-synthesis.json"


def compose(root, *, include_original=False):
    revision = study_fingerprint(root)
    state = read_state(root)
    manifest = state["manifest"]
    privacy = OutwardText([state])
    frontier = project(state, privacy, "study-1")
    nodes = {item["id"]: item for item in frontier["records"]}
    anchors = {item["anchor"]: ref for ref, item in nodes.items()}

    def safe(row, fields):
        return privacy.fields(row, tuple(fields.split()))

    def refs(values):
        return list(dict.fromkeys(ref for ref in values if isinstance(ref, str) and ref in nodes))

    def item(row, fields, links=""):
        return {**safe(row, fields), **{key: refs(row.get(key, [])) for key in links.split()}}

    def registry(name, key, fields, links=""):
        return [{"id": row[key], **item(row, fields, links)}
                for row in records(state.get(name)) if row[key] in nodes]

    original = read_original(root, manifest)
    original_view = {"status": "LEGACY_MISSING" if original is None else "WITHHELD"}
    if original and include_original:
        def verbatim(value):
            if value.strip() and privacy.clean(value) != " ".join(value.split()):
                return "[Withheld]"
            return value

        original_view = {
            "status": "CAPTURED",
            "fields": {key: verbatim(value) for key, value in original["fields"].items()},
            "options": original["options"],
            **{name: [verbatim(value) for value in original[name]] for name in BRIEF_LISTS},
        }
        if "request_text" in original:
            original_view["request_text"] = verbatim(original["request_text"])

    decision = state.get("decision", {})
    brief = {
        "original": original_view,
        "current": safe(decision, " ".join(BRIEF_FIELDS)),
        "field_status": safe(decision.get("brief_field_status", {}), " ".join(BRIEF_FIELDS)),
        "investigation": decision.get("need_solution_mode"),
    }

    findings = registry("findings", "finding_id", "claim epistemic_label confidence_rationale",
                        "evidence_refs contradictions lu_refs trace_refs context_evidence_refs")
    findings_by_id = {row["id"]: row for row in findings}
    evidence = registry("evidence", "evidence_id", "public_summary evidence_basis caveat")
    evidence_ids = {row["id"] for row in evidence}
    raw_evidence = {row["evidence_id"]: row for row in state.get("evidence", [])}
    raw_findings = {row["finding_id"]: row for row in state.get("findings", [])}
    evaluations = {ref: {} for ref in evidence_ids}
    conflicting = {row["id"]: set(row["contradictions"]) for row in findings}
    for ref, rivals in conflicting.items():
        for rival in tuple(rivals):
            conflicting[rival].add(ref)
    for row in findings:
        ref = row["id"]
        rivals = conflicting[ref]
        support = set(row["evidence_refs"])
        opposition = {value for rival in rivals for value in findings_by_id[rival]["evidence_refs"]}
        context = set(row.pop("context_evidence_refs"))
        row["dispositions"] = {
            "supports": sorted(support),
            "contradicts": sorted(opposition),
            "contextualizes": sorted(context),
        }
        for disposition, values in row["dispositions"].items():
            for value in values:
                evaluations[value].setdefault(ref, []).append(disposition)
        row["dispositions"]["unassessed"] = sorted(evidence_ids - support - opposition - context)
        row["contradictions"] = sorted(rivals)
        row["withheld_conflicts"] = len(set(raw_findings[ref].get("contradictions", [])) - nodes.keys())
    for row in evidence:
        raw = raw_evidence[row["id"]]
        source = nodes[raw["source_id"]]
        row.update(source_id=source["id"], coverage=source["fields"].get("coverage"),
                   citation=source.get("citation"), episodes=refs([raw.get("lu_id")]),
                   findings=evaluations[row["id"]])

    changes = [
        {**safe(row, "change_id changed_at phase change reason"),
         "revision": item(row.get("brief_revision") or {},
                          "target before after authority implication", "evidence_refs")}
        for row in state.get("change_log", [])
    ]
    hypotheses = []
    starting = {f"H{index}": value for index, value in enumerate(
        (original or {}).get("starting_hypotheses", []), 1)}
    for row in state.get("hypotheses", []):
        ref = row["hypothesis_id"]
        if ref not in nodes:
            continue
        chain = [entry["brief_revision"] for entry in state.get("change_log", [])
                 if (entry.get("brief_revision") or {}).get("target") == ref]
        captured = ref in starting and starting[ref] == (chain[0]["before"] if chain else row["claim"])
        hypotheses.append({
            "id": ref,
            **item(row, "claim status scope update_rationale observable_predictions "
                        "strongest_plausible_refuter rival_explanations boundary_conditions",
                   "evidence_for evidence_against"),
            "origin": "CAPTURED" if captured else "RECORDED",
            "contrast": safe(row.get("contrast") or {}, "alternative rationale discriminating_observation"),
            "cases": [item(case, "type rationale implication", "evidence_refs")
                      for case in records(row.get("contrastive_cases"))],
        })

    outcome = state.get("decision_outcome", {})
    decisive = outcome.get("decisive_finding_refs", []) + outcome.get("decisive_lu_refs", [])
    result = {"status": outcome.get("status"), "decisive_refs": refs(decisive), "actions": []}
    if set(decisive) - nodes.keys():
        result["status"] = "BASIS_WITHHELD"
    else:
        result.update(safe(outcome, "recommendation why critical_uncertainties change_conditions "
                           "what_evidence_supports what_evidence_does_not_support contradictions recommended_next_evidence"))
        result["actions"] = [
            {**safe(row, "action_id action owner timebox deliverable evidence_to_collect "
                         "success_condition stop_condition decision_at_end"),
             "test": item(row.get("test_design") or {},
                          "crux observation refuter qualitative_priority cost permission feasibility "
                          "if_positive if_negative if_ambiguous", "hypothesis_refs observability_refs")}
            for row in records(outcome.get("action_now"))
        ]

    episodes = registry("lu_episodes", "lu_id", "public_label status context baseline user_response observed_result "
                        "advancement_indicator lu1_rationale benefit_signal lu2_rationale unknowns need_statement "
                        "qualification_caveats", "lu1_evidence lu2_evidence")
    for row in episodes:
        row["relations"] = {name: [anchors[anchor] for anchor in values]
                            for name, values in nodes[row["id"]]["refs"].items()}
    principles = [
        {"id": row["principle_id"], **item(row, "principle status", "evidence_refs"),
         "mechanism": item(row.get("conditional_mechanism") or {},
                           "status condition behavioral_relation discriminating_observation",
                           "supporting_episodes conflicting_episodes unassessed_episodes rival_hypothesis_refs")}
        for row in state.get("principles", []) if row["principle_id"] in nodes
    ]
    needs = [
        {"id": row["need_id"],
         **item(row, "statement concept_gate_status concept_gate_rationale propagation_status "
                "transferability_assessment.status transferability_assessment.rationale", "finding_ids contradictions"),
         "transfer": [item(contrast, "dimension lead_user_situation target_situation status refuter", "evidence_refs")
                      for contrast in records((row.get("transferability_assessment") or {}).get("contrasts"))]}
        for row in state.get("needs", []) if row["need_id"] in nodes
    ]
    pairs = [
        {"id": row["id"], **row["fields"], **{
            name: [anchors[anchor] for anchor in values] for name, values in row["refs"].items()}}
        for row in nodes.values() if row["kind"] == "Candidate need–solution pairing"
    ]
    frames = [
        {"id": row["frame_id"], **item(row, "status gap boundaries acceptance_note", "evidence_refs"),
         "x": safe(row.get("x") or {}, "trigger_or_context current_approach current_result breakdowns"),
         "y": safe(row.get("y") or {}, "desired_outcome success_condition")}
        for row in state.get("shaping_frame", []) if row["frame_id"] in nodes
    ]
    concepts = [
        {"id": row["concept_id"], **item(row, "mechanism selection_status rotation_status assumptions risks "
                                       "evidence_needed_next selection_note", "requirement_ids"),
         "requirement_fit": {ref: fit for ref, fit in row.get("requirement_fit", {}).items() if ref in nodes}}
        for row in state.get("concepts", []) if row["concept_id"] in nodes
    ]

    packet = {
        "contract": CONTRACT,
        "study_revision": revision,
        "publication": {"include_original": include_original},
        "study": {**frontier["study_state"], "scope": frontier["scope"]},
        "brief": brief,
        "outcome": result,
        "findings": findings,
        "hypotheses": hypotheses,
        "changes": changes,
        "evidence": evidence,
        "evidence_coverage": {"registered": len(raw_evidence), "shown": len(evidence),
                              "withheld": len(raw_evidence) - len(evidence)},
        "episodes": episodes,
        "trends": registry("trends", "trend_id", "statement status direction importance", "evidence_refs"),
        "lineage": registry("lineage", "lineage_id", "relationship independence rationale", "member_refs evidence_refs"),
        "observability": registry("observability", "observability_id", "question status resolution fieldwork_referral",
                                  "evidence_refs"),
        "needs": needs,
        "pairs": pairs,
        "principles": principles,
        "coverage": safe(state.get("coverage", {}), "likely_overrepresented likely_underrepresented "
                         "inaccessible_or_private languages_or_regions_searched corrective_actions fieldwork_referrals"),
        "sufficiency": safe(state.get("sufficiency", {}), "status overall_rationale unresolved_actions"),
        "analyses": [
            {"id": row["analysis_run_id"], **safe(row, "task model model_version extraction_schema sampled_validation.status")}
            for row in state.get("analysis_runs", [])
        ],
        "methods": [
            {"id": privacy.clean(row.get("run_id")), **item(row, "status operation owner commit", "source_refs")}
            for row in state.get("companion_runs", [])
        ],
        "simulations": [safe(row, "scenario_id status grade validation") for row in inspect_simulation(root)],
        "design": {"frames": frames, "concepts": concepts,
                   "criteria": registry("fit_criteria", "requirement_id", "requirement origin status", "evidence_refs")},
    }
    displayed = {row["id"] for rows in (
        findings, hypotheses, evidence, episodes, needs, pairs, principles, frames,
        concepts, packet["trends"], packet["lineage"], packet["observability"], packet["design"]["criteria"],
    ) for row in rows}
    packet["reference_index"] = [
        {"id": ref, "kind": nodes[ref]["kind"], "anchor": nodes[ref]["anchor"]}
        for ref in sorted(nodes.keys() - displayed)
    ]
    if study_fingerprint(root) != revision:
        raise ValueError("Study changed during synthesis. Retry from a stable workspace.")
    return packet
