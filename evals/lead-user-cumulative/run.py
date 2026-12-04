#!/usr/bin/env python3
"""Compare bounded replay routes and study reuse on deterministic, synthetic cases."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1] / "lead-user-research" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from program_investigation import compare_referral_policies, execute_investigation, investigation_plan, recommend
from program_store import import_study, new_program
from program_synthesis import discover, review_hypothesis, set_contract
from public_snapshot import PublicSnapshot
from rank_discovery import ExcerptIndex
from study_fingerprint import canonical_digest


def json_at(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def ref(study, revision, record):
    return {"study": study, "revision": revision, "record": record}


def workspace(root, name, statement):
    root.mkdir()
    json_at(root / "manifest.json", {"fixture_type": "SYNTHETIC_REFERENCE"})
    json_at(root / "sources.json", [{"source_id": "SRC1"}])
    json_at(root / "evidence.json", [{"evidence_id": "E1", "source_id": "SRC1",
                                     "public_summary": statement, "evidence_basis": "SYNTHETIC_OR_SIMULATED"}])
    json_at(root / "trends.json", [{"trend_id": "T1", "statement": name, "evidence_refs": ["E1"]}])


def independent_search(capture, branches, budget):
    # The standalone retrieval primitives see the same local acquisition
    # manifest and ranking fields as the cumulative arms.
    ranked = {}
    for branch in branches:
        hits = capture.search(branch["query"], len(capture.records))
        scores = ExcerptIndex({hit.primary_url: hit.snippet for hit in hits}).similarities(branch["question"])
        ranked[branch["id"]] = iter(sorted(hits, key=lambda hit: (-scores.get(hit.primary_url, 0), hit.primary_url)))
    opens = []
    while len(opens) < budget:
        wave = [next(rows, None) for rows in ranked.values()]
        available = [hit for hit in wave if hit is not None]
        if not available:
            break
        for hit in available[:budget - len(opens)]:
            hit, = capture.search("record:" + hit.primary_url, 1)
            opens.append({"source": canonical_digest(hit.primary_url),
                          "origin": canonical_digest(hit.original_url or hit.primary_url)})
    return {"opened": opens, "candidate": None, "source_opens": len(opens), "external_provider_calls": 0}


def prepare(case, cap, work):
    scope = {"population": "Fixture operators", "construct": "Cross-task handoff",
             "context": case["context"], "window_start": "2025-01-01", "window_end": "2025-12-31"}
    program = new_program()
    set_contract(program, {"program_id": case["id"], "objective": case["brief"], "decision_context": "Plan a test",
                           "scope": scope, "budget": {"source_opens": cap, "rounds": 1, "branches": len(case["routes"])},
                           "local_replay": True, "stop_at": "2099-12-31T23:59:59Z",
                           "stop_condition": "Stop on cap or when captured paths are exhausted"})
    synthetic = []
    for name in ("prior-alpha", "prior-beta"):
        root = work / name
        workspace(root, name, case["mechanism"])
        revision = import_study(program, name, root)
        synthetic.append(ref(name, revision, "T1"))
    cluster = discover(program, {"features": ["handoff", "boundary"],
                                 "coding_provenance": "Fixed synthetic prior case coding",
                                 "rows": [{"ref": item, "scope": scope, "vector": [1, 0]} for item in synthetic]})
    hypothesis = review_hypothesis(program, {"kind": "Candidate opportunity", "claim": case["transfer_candidate"],
                                           "mechanism": case["mechanism"], "components": synthetic,
                                           "scope": scope, "discovery": cluster, "assessment": "PROVISIONAL",
                                           "observations": [], "rival_explanations": "An existing signal suffices",
                                           "boundary_conditions": case["context"],
                                           "transferability": "Look for a comparable linked task and counterexample",
                                           "prediction": "The next operator sees the changed condition",
                                           "falsification_test": "Look for a comparable case that uses an existing signal",
                                           "counterexample_search": "Hold candidate until boundary investigation returns"})
    stem = "https://example.com/" + case["id"] + "/"
    raw = {"contract": "lur-public-snapshot-v1", "captured_at": "2025-12-01T10:00:00Z",
           "acquisition_basis": "SYNTHETIC_FIXTURE",
           "records": [{"source_ref": stem + key, "title": title, "excerpt": body,
                        "origin_ref": stem + origin, "locator": "Synthetic fixture utterance"}
                       for key, title, body, origin in case["rows"]],
           "routes": [{"query": key + " " + case["id"], "source_refs": [stem + row for row in keys]}
                      for key, _, keys in case["routes"]]}
    capture_path = json_at(work / "capture.json", raw)
    branches = [{"id": key, "direction": direction, "query": key + " " + case["id"], "question": case["brief"]}
                for key, direction, _ in case["routes"]]
    inputs = {"capture_sha256": canonical_digest(raw), "source_opens": cap,
              "basis_refs": synthetic, "branches": branches,
              "referrals": {stem + item: stem + next_ for item, next_ in case["referrals"].items()}}
    lookup = {canonical_digest(stem + key): (key, canonical_digest(stem + origin))
              for key, _, _, origin in case["rows"]}
    return program, capture_path, hypothesis, inputs, lookup


def arm_run(case, cap, root):
    program, capture_path, hypothesis, inputs, lookup = prepare(case, cap, root)
    a = independent_search(PublicSnapshot(capture_path), inputs["branches"], cap)
    candidate = program["entries"][hypothesis]["data"]
    b = {**a, "candidate": candidate}
    advice = recommend(program, {})
    # A request to find counterevidence supplies the target branch. Both arms
    # still have the same roster, captured routes, and access allowance.
    branches = inputs["branches"]
    if advice["action"] == "CONTINUE":
        branches = sorted(branches, key=lambda branch: branch["direction"] != "CONTRADICTION")
    outputs = {"A": a, "B": b}
    for key, arm, routes in [("C", "PARALLEL_PYRAMID", branches),
                             ("sequential_comparator", "SEQUENTIAL_PYRAMID", inputs["branches"])]:
        packet = {**inputs, "policy": arm, "branches": routes}
        run_state = {**program, "entries": program["entries"].copy()}
        plan, _capture = investigation_plan(run_state, packet, capture_path)
        identifier = execute_investigation(run_state, packet, capture_path, canonical_digest(plan))
        ledger = run_state["entries"][identifier]["data"]
        outputs[key] = {"opened": [item for branch in ledger["branches"] for item in branch["outputs"]],
                        "candidate": candidate, "source_opens": ledger["source_opens"],
                        "external_provider_calls": ledger["external_provider_calls"], "method_receipt": ledger}
    return outputs, lookup


def score(outputs, lookup, labels):
    result = {}
    for name, arm in outputs.items():
        resolved = {lookup[item["source"]][0] for item in arm["opened"]}
        valid = sum(lookup[item["source"]][1] == item["origin"] for item in arm["opened"])
        leads, counterexamples = resolved.intersection(labels["lead"]), resolved.intersection(labels["refutation"])
        candidate = arm["candidate"] is not None
        result[name] = {
            "valid_fixture_leads": len(leads), "counterexamples": len(counterexamples),
            "candidate_novelty_fixture_credit": int(candidate and bool(leads) and labels["supports_transfer"]),
            "transferability_fixture_credit": int(candidate and bool(leads) and labels["supports_transfer"]),
            "unsupported_candidate_count": int(candidate and (not leads or not labels["supports_transfer"])),
            "evidential_quality_proxy": "ORIGINAL_WITH_FIXTURE_LABEL" if leads or counterexamples else "CONTEXT_ONLY",
            "decision_usefulness_proxy": bool(counterexamples or (candidate and leads and labels["supports_transfer"])),
            "provenance_integrity": {"valid_links": valid, "opened_links": len(arm["opened"])},
            "source_opens": arm["source_opens"], "external_provider_calls": arm["external_provider_calls"],
            "opened_fixture_records": sorted(resolved),
        }
        assert result[name]["provenance_integrity"]["valid_links"] == arm["source_opens"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--frontier", type=Path)
    args = parser.parse_args()
    fixture = json.loads((HERE / "cases.json").read_text())
    cap = fixture["source_opens_per_arm"]
    results = {}
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for case in fixture["cases"]:
            workspace_root = root / case["id"]
            workspace_root.mkdir()
            results[case["id"]] = arm_run(case, cap, workspace_root)
        if args.frontier:
            work = root / "frontier"
            work.mkdir()
            program, _, _, _, _ = prepare(fixture["cases"][0], cap, work)
            path = json_at(work / "program.json", program)
            subprocess.run([sys.executable, str(SCRIPTS / "research_program.py"), str(path), "frontier",
                            "--study", "prior-alpha", str(work / "prior-alpha"),
                            "--study", "prior-beta", str(work / "prior-beta"),
                            "--output", str(args.frontier.resolve())], check=True)
    # The scoring oracle is loaded only after end-of-run outputs are fixed.
    oracle = json.loads((HERE / "oracle.json").read_text())
    cases, receipts = {}, {}
    for case, (outputs, lookup) in results.items():
        cases[case] = score(outputs, lookup, oracle["cases"][case])
        receipts[case] = {name: arm["method_receipt"] for name, arm in outputs.items() if "method_receipt" in arm}
        assert all(arm["source_opens"] == cap for arm in outputs.values()), f"Unequal achieved budgets in {case}"
    exact_comparator = compare_referral_policies(
        {"referrals": {"x": "y", "y": None, "z": None}, "targets": ["y"], "contact_budget": 2, "chain_limit": 2})
    report = {"fixture_sha256": canonical_digest(fixture), "oracle_sha256": canonical_digest(oracle),
              "evidence_scope": "SYNTHETIC_OPERATIONAL_COMPARISON", "source_open_cap_per_arm": cap,
              "cases": cases, "receipts": receipts, "exact_closed_roster_comparator": exact_comparator}
    json_at(args.out, report)


if __name__ == "__main__":
    main()
