# Choose the next investigation

Begin with what you want to understand and the decision it should improve.

```bash
python lead-user-research/scripts/init_study.py \
  --understand "How do teams recover notebook work across interruptions?" \
  --decision "Which interruption should we investigate before investing?"
python lead-user-research/scripts/next_research_move.py research/lead-user-study
```

Phase A proposes any missing domain, market and innovation altitude. Make these
assumptions visible. Use SCOUT when the decision is whether to investigate further.
Existing study modes and human approval gates apply. A proposal never changes the
research state. In a chat-only runtime, use the same decision logic and mark
deterministic validation unavailable.

## When a basic search stalls

First name the one unknown whose resolution could change the research decision.
For a file-backed study, `research_focus.json` can keep that choice across turns.
This optional routing input is separate from evidence and never included in an
Evidence Freeze.

```json
{
  "uncertainty": "FIND_AHEAD_ON_ATTRIBUTE",
  "decision_if_resolved": "Choose which recovery workaround to investigate first",
  "tools": ["retrieval", "simulation"],
  "inputs": ["visible_attribute", "functional_problem", "empirical_follow_up"],
  "remaining": {"source_opens": 2, "model_calls": 1}
}
```

Run the normal controller with `--json` for the selected method and why earlier
options were deferred. Tools and inputs are declared by the researcher or agent.
Before it starts an external action, the agent verifies permissions, current
input provenance, account scope and actual remaining budget. The controller
does not call external services or validate consent, data quality or statistical design.
Update remaining allocations from actual activity. Treat a missing allocation as
unavailable for an optional external method.

| Current uncertainty | Eligible routes in order |
|---|---|
| `UNRECOGNIZED_NEED` | Capability-led search, pair-led search, empirical follow-up probes |
| `NOVEL_PAIR` | Pair-led search, capability-led search, empirical follow-up probes |
| `UNUSUALLY_GOOD_OUTCOME` | Positive-deviance inspection, pair-led search, observed mechanism comparison |
| `TREND_ADVANCEMENT` | Dated trend indicators and a contemporaneous comparison |
| `OWN_USE_BENEFIT` | Direct LU1/LU2 inspection, including expected net benefit and counterevidence |
| `FIND_AHEAD_ON_ATTRIBUTE` | Pyramiding on a visible attribute, advanced analog, need–solution search, plausibility probes |
| `FIND_EXTREME_COMPARISON` | Functional analog search, need–solution search, plausibility probes |
| `MISSED_WORKAROUND`, `SEARCH_EXHAUSTED` | Search for an actual attempt if viable. Use simulation for a new empirical search probe when the original route is exhausted. |
| `SHARED_ORIGIN`, `RIVAL_MECHANISMS` | Compare dated relationships or observed action sequences. Follow a targeted evidence route or use provisional rivals to choose the next test. |
| `UNSEEN_INDIVIDUAL_RESPONSE` | Permissioned person-specific proxy with a falsifiable follow-up, or generic plausibility probes |
| `CONDITIONAL_PROPAGATION` | Inspect dated ties and receipts, then test conditional agent dynamics or use a smaller generative contrast when parameters are missing |
| `POPULATION_OUTCOME`, `CORRECT_POPULATION_ESTIMATE` | Separate eligible sampling and statistical studies. Use the companion estimators only with their documented data and design requirements. |
| `GENERATED_ORDINAL_RESPONSE`, `HOLDOUT_OR_CALIBRATION`, `INTERVENTION_COUNTERFACTUAL` | SSR for an eligible ordinal run, fidelity for a held-out dataset, or a small counterfactual followed by a real test |

This is an ordered comparison of moves with different evidence affordances.
There is no composite score. The decision-change statement gives the reason to
spend effort. Record source IDs, failed routes, and the observation that would
disconfirm the leading explanation. If the move is low value or a prerequisite
is missing, retain that uncertainty in the ordinary study state. The companion
methods and evidence boundaries are in [simulation methods](simulation-methods.md).

## Inspect the frontier

```bash
python lead-user-research/scripts/research_frontier.py research/lead-user-study
```

The view reads the authoritative registries, links their evidence and records
the observed distinctions the study supports. It works before qualification
and accepts multiple study paths for side-by-side inspection. Use `--format json`
for the same graph as nodes and edges. It does not compute a candidate score,
promote cases, or overwrite any study file. Use the unresolved branch, gap or
mechanism in the view to choose the next focused move. See the
[Jupyter worked study](../examples/jupyter-notebook-continuity/README.md) for a case
with real evidence, candidate episodes and a bounded investigation decision.
