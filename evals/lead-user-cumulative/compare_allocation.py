"""Run four matched-cap replay policies on separately specified development cases."""

import argparse
import json
from pathlib import Path
import tempfile

from run import HERE, prepare, score
from program_allocation import ADAPTIVE
from program_investigation import execute_investigation, investigation_plan
from study_fingerprint import canonical_digest

POLICIES = ("SEMANTIC_SEARCH", "SEQUENTIAL_PYRAMID", "PARALLEL_PYRAMID", ADAPTIVE)


def evaluate():
    fixture = json.loads((HERE / "allocation.dev.json").read_text())
    cap = fixture["source_opens_per_arm"]
    pending = {}
    with tempfile.TemporaryDirectory() as folder:
        for case in fixture["cases"]:
            workspace = Path(folder) / case["id"]
            workspace.mkdir()
            program, capture, hypothesis, inputs, lookup = prepare(case, cap, workspace)
            outputs = {}
            for policy in POLICIES:
                state = {**program, "entries": program["entries"].copy()}
                packet = {**inputs, "policy": policy}
                plan, _ = investigation_plan(state, packet, capture)
                key = execute_investigation(state, packet, capture, canonical_digest(plan))
                receipt = state["entries"][key]["data"]
                opened = [row for branch in receipt["branches"] for row in branch["outputs"]]
                outputs[policy] = {"opened": opened, "source_opens": receipt["source_opens"],
                                   "external_provider_calls": receipt["external_provider_calls"],
                                   "candidate": state["entries"][hypothesis]["data"], "receipt": receipt}
            pending[case["id"]] = outputs, lookup
    oracle = json.loads((HERE / "allocation.oracle.json").read_text())
    result = {}
    for case, (outputs, lookup) in pending.items():
        scores = score(outputs, lookup, oracle[case])
        for policy, value in scores.items():
            value["declared_distinct_origins"] = len({row["origin"] for row in outputs[policy]["opened"]})
            value["within_source_open_cap"] = value["source_opens"] <= cap
            value["policy_receipt"] = outputs[policy]["receipt"]
        result[case] = scores
    return {"scope": fixture["scope"], "source_opens_per_arm": cap,
            "fixture_sha256": canonical_digest(fixture), "oracle_sha256": canonical_digest(oracle), "cases": result}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    with args.out.open("x", encoding="utf-8") as file:
        json.dump(evaluate(), file, indent=2, allow_nan=False)
        file.write("\n")
