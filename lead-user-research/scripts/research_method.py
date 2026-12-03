"""Decision-bound method routing inside the existing Lead User phase gates."""

from __future__ import annotations

from dataclasses import dataclass

from companion_methods import OPERATIONS, PINS, LOCAL_METHODS, LOCAL, local_revision


@dataclass(frozen=True)
class Method:
    phases: str
    tool: str | None
    resource: str | None
    prerequisite: str | None
    action: str
    owner: str = "lead-user-research"


METHODS = {
    "TREND": Method("B", "retrieval", "source_opens", None,
                    "Find an independent dated indicator and a comparison for advancement."),
    "QUALIFICATION": Method("C", None, None, None,
                            "Inspect timing relative to the trend and the user’s own effort, stakes or observed benefit separately."),
    "PYRAMID": Method("B", "retrieval", "source_opens", "visible_attribute",
                      "Follow a bounded, attribute-specific referral chain. Change entry points when the trail shares a clique or origin."),
    "ANALOG": Method("BC", "retrieval", "source_opens", "functional_problem",
                     "Search a setting where the same functional problem is more extreme. Record the constraint that may prevent transfer."),
    "NEED_SOLUTION": Method("BC", "retrieval", "source_opens", None,
                            "Search for the problem and an attempted response, including rejection and abandonment. Inspect the original source."),
    "SOLUTION_LED": Method("B", "retrieval", "source_opens", None,
                           "Inspect an enabling capability or unusual practice; seek previously unrecognized human uses, actual baselines and counterexamples."),
    "PAIR_LED": Method("B", "retrieval", "source_opens", None,
                       "Browse successful or abandoned arrangements without a prescribed problem; trace adoption and test transfer."),
    "POSITIVE_DEVIANCE": Method("BC", "retrieval", "source_opens", None,
                                "Find unusually good observed outcomes under comparable constraints; inspect rival causes and costs."),
    "QUANTITATIVE_SEARCH": Method("B", "quantitative_analysis", None, "audited_search_sessions",
                                  "Compare observed yield. For complete closed-roster ratings use pyramiding_reputation and compare historical routes with pyramiding_policy_comparison; decision_information requires elicited utilities and likelihoods."),
    "QUANTITATIVE_SCREENING": Method("BC", "quantitative_analysis", None, "independent_screening_labels",
                                     "Measure screening errors and rare-case misses on independently labeled originals."),
    "QUANTITATIVE_CLUSTERING": Method("E", "quantitative_analysis", None, "coded_episode_matrix",
                                      "Run Ward and compare alternative codings; inspect contradictory episodes."),
    "QUANTITATIVE_NETWORK": Method("BE", "quantitative_analysis", None, "dated_relations",
                                   "Compute observed-network brokerage and edge deletion sensitivity; inspect provenance."),
    "KEYED_MEASUREMENT": Method("C", "quantitative_analysis", None, "authorized_real_scale_responses",
                                "Use authorized keys and real responses. Distinguish item selection, reflective fit, discriminant diagnostics, and repeated-indicator PLS before applying the corresponding local calculation."),
    "INTERVIEW_ROUTE": Method("BCE", "interview_analysis", None, None,
                              "Use the companion interview router to identify the next source-bound episode or contrast.",
                              "scaled-interview-data-assistant"),
    "INTERVIEW_PIPELINE": Method("CE", "interview_analysis", None, "permissioned_coded_interviews",
                                 "Run the canonical source-bound interview pipeline; verify source locators, not merely code counts.",
                                 "scaled-interview-data-assistant"),
    "INTERVIEW_COUNTERFACTUAL": Method("EFG", "interview_analysis", None, "permissioned_checkpoint",
                                       "Compile a checkpoint-grounded intervention scenario for review.",
                                       "scaled-interview-data-assistant"),
    "INTERVIEW_MECHANISM": Method("CE", "interview_analysis", None, "permissioned_checkpoint",
                                  "Use the companion mechanism inventory and reviewed map; do not infer missing evidence.",
                                  "scaled-interview-data-assistant"),
    "NETWORK": Method("BCE", None, None, "dated_relations",
                      "Distinguish independent branches, copied approaches, documented referrals and gaps in visibility."),
    "MECHANISM": Method("CE", None, None, "observed_sequence",
                        "Compare observed triggers, actions and consequences with a counterexample and a rival explanation."),
    "PLAUSIBILITY_SPACE": Method("BCEFG", "simulation", "model_calls", "empirical_follow_up",
                                "Generate overlooked contexts and contrasting search probes. Keep all scenarios provisional.", "behavioral-simulation"),
    "SOCIAL_THREAD_FORK": Method("EG", "simulation", None, "thread_fork_context",
                                "Prepare source-bound WhatIf or Multiverse branches with a frozen ancestor path.",
                                "behavioral-simulation"),
    "SMALLVILLE_STATE_REPLAY": Method("EG", "simulation", None, "smallville_state_inputs",
                                      "Replay a declared memory tick or grid route under the source convention.",
                                      "behavioral-simulation"),
    "INDIVIDUAL_PROXY": Method("CEFG", "simulation", "model_calls", "permissioned_profile",
                              "Specify an unseen, observable response to a changed condition and the real follow-up that could disconfirm it.", "behavioral-simulation"),
    "POPULATION_PREDICTION": Method("G", "simulation", "model_calls", "independent_sampling_frame",
                                   "Define the target population, outcome and sampling design in a separate study. Validate on independent human outcomes.", "behavioral-simulation"),
    "MULTI_AGENT_DYNAMICS": Method("BEFG", "simulation", "model_calls", "network_and_event_design",
                                  "Compare conditional transmission, independent reinvention and non-use under specified exposure, time and action rules.", "behavioral-simulation"),
    "SSR": Method("FG", "ordinal_measurement", "model_calls", "eligible_ordinal_run",
                  "Fix the construct and anchors before measuring generated responses. Preserve the transform version and anchor sensitivity.", "scaled-interview-data-assistant"),
    "RECTIFICATION": Method("G", "rectification", None, "eligible_rectification_design",
                            "Check paired human outcomes, disjoint samples, target and design. Compare with an equally resourced human-only estimate.", "behavioral-simulation"),
    "FIDELITY": Method("EG", "fidelity", None, "independent_holdout",
                       "Compare matched outcomes and baselines for error, spread and conditional distortions. Use a separate held-out set for calibration.", "behavioral-simulation"),
}

TOOLS = {method.tool for method in METHODS.values() if method.tool}
REQUIREMENTS = {method.prerequisite for method in METHODS.values() if method.prerequisite}
RESOURCES = {method.resource for method in METHODS.values() if method.resource}

QUESTIONS = {
    "TREND_ADVANCEMENT": ("TREND",),
    "INTERVIEW_EVIDENCE_GAP": ("INTERVIEW_ROUTE", "NEED_SOLUTION"),
    "CROSS_EPISODE_MECHANISM": ("INTERVIEW_MECHANISM", "MECHANISM"),
    "CODED_INTERVIEW_SYNTHESIS": ("INTERVIEW_PIPELINE", "INTERVIEW_ROUTE"),
    "SEARCH_ROUTE_EFFICIENCY": ("QUANTITATIVE_SEARCH", "PYRAMID", "NEED_SOLUTION"),
    "SCREENING_ERROR": ("QUANTITATIVE_SCREENING", "NEED_SOLUTION"),
    "EPISODE_STRUCTURE": ("QUANTITATIVE_CLUSTERING",),
    "NETWORK_BROKERAGE": ("QUANTITATIVE_NETWORK", "NETWORK"),
    "SCALE_RELIABILITY": ("KEYED_MEASUREMENT", "QUALIFICATION"),
    "UNRECOGNIZED_NEED": ("SOLUTION_LED", "PAIR_LED", "PLAUSIBILITY_SPACE"),
    "NOVEL_PAIR": ("PAIR_LED", "SOLUTION_LED", "PLAUSIBILITY_SPACE"),
    "UNUSUALLY_GOOD_OUTCOME": ("POSITIVE_DEVIANCE", "PAIR_LED", "MECHANISM"),
    "OWN_USE_BENEFIT": ("QUALIFICATION",),
    "FIND_AHEAD_ON_ATTRIBUTE": ("PYRAMID", "ANALOG", "NEED_SOLUTION", "PLAUSIBILITY_SPACE"),
    "FIND_EXTREME_COMPARISON": ("ANALOG", "NEED_SOLUTION", "PLAUSIBILITY_SPACE"),
    "MISSED_WORKAROUND": ("NEED_SOLUTION", "PLAUSIBILITY_SPACE"),
    "SEARCH_EXHAUSTED": ("PLAUSIBILITY_SPACE",),
    "SHARED_ORIGIN": ("NETWORK", "PYRAMID"),
    "RIVAL_MECHANISMS": ("MECHANISM", "NEED_SOLUTION", "PLAUSIBILITY_SPACE"),
    "UNSEEN_INDIVIDUAL_RESPONSE": ("INDIVIDUAL_PROXY", "PLAUSIBILITY_SPACE"),
    "SMALLVILLE_STATE_RECONSTRUCTION": ("SMALLVILLE_STATE_REPLAY",),
    "SOCIAL_THREAD_RECONSTRUCTION": ("SOCIAL_THREAD_FORK",),
    "CONDITIONAL_PROPAGATION": ("NETWORK", "MULTI_AGENT_DYNAMICS", "PLAUSIBILITY_SPACE"),
    "POPULATION_OUTCOME": ("POPULATION_PREDICTION",),
    "GENERATED_ORDINAL_RESPONSE": ("SSR",),
    "CORRECT_POPULATION_ESTIMATE": ("RECTIFICATION",),
    "HOLDOUT_OR_CALIBRATION": ("FIDELITY",),
    "INTERVENTION_COUNTERFACTUAL": ("INTERVIEW_COUNTERFACTUAL", "PLAUSIBILITY_SPACE"),
}


COMPANION_OPERATIONS = {
    "INTERVIEW_ROUTE": ("interview_route", "checkpoint_summary"),
    "INTERVIEW_PIPELINE": ("interview_pipeline",),
    "INTERVIEW_COUNTERFACTUAL": ("counterfactual_brief",),
    "INTERVIEW_MECHANISM": ("draft_mechanism", "inspect_mechanism", "compile_mechanism"),
    "SOCIAL_THREAD_FORK": ("social_thread_fork", "social_thread_continuation"),
    "MULTI_AGENT_DYNAMICS": ("branch_diffusion", "memory_retrieval"),
    "SMALLVILLE_STATE_REPLAY": ("smallville_memory_tick", "smallville_grid_path"),
    "SSR": ("ssr_measure", "ssr_benchmark", "compare_elicitation", "cross_concept_prediction", "maier_lightgbm"),
    "RECTIFICATION": ("ppi_interval", "ppi_linear_regression", "ppi_logistic_regression", "ppi_poisson_regression",
                      "ppi_multiclass_regression", "ppi_odds_ratio",
                      "ppi_allocation", "fixed_frame_replay", "fixed_frame_design", "stratified_frame_design", "bernoulli_cluster_frame_design"),
    "FIDELITY": ("item_distortion", "retest_accuracy", "joint_distortion",
                 "association_distortion", "dimensional_distortion", "coefficient_distortion",
                 "intervention_effect", "subgroup_error", "socsci210_evaluate", "socsci210_subgroup_parity", "socsci210_reference_baselines", "empirical_sampling_baseline",
                 "measurement_artifacts", "brier_reliability", "risk_coverage",
                 "grouped_error_bootstrap", "isotonic_error_calibration",
                 "rationale_diagnostics", "bradley_terry", "transfer_f1",
                 "socsci210_training_objectives", "socsci210_demographic_pairs"),
}


def execution_route(name, phase):
    local = [op for op, (method, phases) in LOCAL_METHODS.items() if method == name and phase in phases]
    if local:
        return {"local_execution": {"script": "lead-user-research/scripts/quantitative_methods.py",
                "owner": LOCAL, "revision": local_revision(), "operations": local,
                "authorization": "EXACT_LOCAL_PACKET_REQUIRED", "status": "NOT_EXECUTED"}}
    operations = [op for op in COMPANION_OPERATIONS.get(name, ()) if phase in OPERATIONS[op][1]]
    if not operations:
        return {}
    owner = METHODS[name].owner
    return {"companion_execution": {
        "script": "lead-user-research/scripts/companion_methods.py",
        "owner": owner, "commit": PINS[owner], "operations": operations,
        "authorization": "EXACT_LOCAL_PACKET_REQUIRED", "status": "NOT_EXECUTED",
    }}


def select_method(gate: dict, focus: dict | None, trends: list) -> dict | None:
    """Return one inspectable recommendation, with no authority to advance state."""
    phase = gate["next_phase"]
    if gate["state"] != "READY" or not phase:
        return None
    if focus is None:
        default = {"B": "NEED_SOLUTION" if trends else "TREND", "C": "QUALIFICATION"}.get(phase)
        if default is None:
            return None
        spec = METHODS[default]
        return {
            "status": "GUIDANCE", "method": default, "owner": spec.owner, "tool": spec.tool,
            "action": spec.action, "reason": "Use the basic move for the next research phase.",
        }

    if not isinstance(focus, dict) or set(focus) - {"uncertainty", "decision_if_resolved", "tools", "inputs", "remaining"}:
        raise ValueError("research_focus.json accepts uncertainty, decision_if_resolved, tools, inputs and remaining")
    question = focus.get("uncertainty")
    if not isinstance(question, str) or question not in QUESTIONS:
        raise ValueError("research_focus.json has an unknown uncertainty")
    update = focus.get("decision_if_resolved")
    if not isinstance(update, str) or not update.strip():
        raise ValueError("research_focus.json requires decision_if_resolved")
    tools = checked_list(focus.get("tools", []), TOOLS, "tools")
    inputs = checked_list(focus.get("inputs", []), REQUIREMENTS, "inputs")
    remaining = focus.get("remaining", {})
    if not isinstance(remaining, dict) or any(
        name not in RESOURCES or type(value) is not int or value < 0 for name, value in remaining.items()
    ):
        raise ValueError("research_focus.json remaining limits must be nonnegative integers for known resources")

    deferred = {}
    for name in QUESTIONS[question]:
        spec = METHODS[name]
        if phase not in spec.phases:
            deferred[name] = f"The current phase is {phase}. This method applies in {', '.join(spec.phases)}."
        elif spec.tool and spec.tool not in tools:
            deferred[name] = f"Required tool is unavailable or undeclared: {spec.tool}."
        elif spec.resource and remaining.get(spec.resource, 0) == 0:
            deferred[name] = f"No remaining allocation was recorded for {spec.resource}."
        elif spec.prerequisite and spec.prerequisite not in inputs:
            deferred[name] = f"Required input is missing: {spec.prerequisite}."
        else:
            return {
                "status": "RECOMMENDED", "method": name, "owner": spec.owner, "tool": spec.tool,
                "reason": "The declared inputs and budget allow this method within the current phase.",
                "action": spec.action, "decision_if_resolved": update, "deferred": deferred,
                "candidate_order": list(QUESTIONS[question]),
                **execution_route(name, phase),
            }
    return {
        "status": "DEFERRED", "method": None, "owner": None, "deferred": deferred,
        "candidate_order": list(QUESTIONS[question]),
        "reason": "No method fits the current phase, available inputs and remaining allocation.",
        "action": "Continue with the current phase and record the unresolved gap.", "decision_if_resolved": update,
    }


def checked_list(value: object, allowed: set[str], name: str) -> set[str]:
    if not isinstance(value, list) or any(not isinstance(item, str) or item not in allowed for item in value):
        raise ValueError(f"research_focus.json {name} must be a list of known values")
    return set(value)
