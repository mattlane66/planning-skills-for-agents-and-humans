"""Measure bounded local replay under heavy overlap and retry."""

import json
from pathlib import Path
import tempfile
from time import perf_counter

from run import canonical_digest
from program_allocation import ADAPTIVE
from program_investigation import execute_investigation, investigation_plan
from program_store import new_program
from program_synthesis import set_contract


def main():
    program = new_program()
    set_contract(program, {
        "program_id": "local-overlap-stress", "objective": "Measure replay overlap",
        "decision_context": "Test the bounded local store and scheduler", "local_replay": True,
        "stop_at": "2099-12-31T23:59:59Z", "stop_condition": "Stop on cap or when captured paths are exhausted",
        "scope": {"population": "Fixture operators", "construct": "Shared origin", "context": "Local capture",
                  "window_start": "2025-01-01", "window_end": "2025-12-31"},
        "budget": {"source_opens": 120, "branches": 32, "rounds": 1},
    })
    urls = [f"https://example.com/fixture/{i:03d}" for i in range(200)]
    records = [{"source_ref": url, "origin_ref": urls[i % 100], "title": f"Source {i}",
                "excerpt": "A shared terminal accepts a batch label.", "locator": "Invented observation"}
               for i, url in enumerate(urls)]
    branches = [{"id": f"branch-{i}", "direction": "NEED", "query": f"terminal route {i}",
                 "question": "How does the shared terminal accept a batch?"} for i in range(32)]
    capture = {"contract": "lur-public-snapshot-v1", "captured_at": "2025-12-01T10:00:00Z",
               "acquisition_basis": "SYNTHETIC_FIXTURE", "records": records,
               "routes": [{"query": row["query"], "source_refs": urls} for row in branches]}
    report = {}
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "capture.json"
        path.write_text(json.dumps(capture), encoding="utf-8")
        for policy in ("PARALLEL_PYRAMID", ADAPTIVE):
            state = {**program, "entries": {}}
            packet = {"capture_sha256": canonical_digest(capture), "source_opens": 120, "policy": policy,
                      "basis_refs": [], "branches": branches}
            plan, _ = investigation_plan(state, packet, path)
            approval = canonical_digest(plan)
            started = perf_counter()
            identifier = execute_investigation(state, packet, path, approval)
            elapsed = perf_counter() - started
            result = state["entries"][identifier]["data"]
            outputs = [row for branch in result["branches"] for row in branch["outputs"]]
            again = execute_investigation(state, packet, path, approval)
            assert again == identifier and len(state["entries"]) == 1
            report[policy] = {"elapsed_seconds": elapsed, "opens": result["source_opens"],
                              "distinct_sources": len({row["source"] for row in outputs}),
                              "declared_distinct_origins": len({row["origin"] for row in outputs}),
                              "stop_reason": result["stop_reason"], "retry_idempotent": True,
                              "paid_provider_calls": result["external_provider_calls"]}
    assert report[ADAPTIVE]["opens"] == report[ADAPTIVE]["declared_distinct_origins"] == 100
    assert report["PARALLEL_PYRAMID"]["opens"] == 120
    print(json.dumps({"scope": "LOCAL_SYNTHETIC", "record_count": 200, "branch_count": 32,
                      "source_open_cap_per_policy": 120, "capture_sha256": canonical_digest(capture),
                      "policies": report}, indent=2))


if __name__ == "__main__":
    main()
