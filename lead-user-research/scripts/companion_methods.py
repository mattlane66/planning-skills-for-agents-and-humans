"""Pinned local companion execution, with digest-bound authorization and no gate authority."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import re
import subprocess
import sys
import tempfile
from time import monotonic
from pathlib import Path

from study_fingerprint import canonical_digest, evidence_fingerprint

CONTRACT = "lur-companion-run-v1"
PINS = {
    "behavioral-simulation": "64c923cbadd9245c315ea99e1747c2f980bb3a74",
    "scaled-interview-data-assistant": "dfc19d9cc45b9f076929a5c67c02242bbe1849fe",
}
BS = "behavioral-simulation"
SIDA = "scaled-interview-data-assistant"
LOCAL = "lead-user-research"
# Old approved receipts remain inspectable after updating an executable pin.
# These revisions are accepted only by the reader and can never be executed.
PREVIOUS_PINS = {
    BS: {"e6c3b6736266ce257b945b38dcd56cb79a9a11c3", "715e7867f407268af515ddf50ec0ea0a23e2c8ae", "c47f4878818c0ae6eca8c7fb95510b8952292144", "87fbdaf63159466c5d39064ec1c8d3ad2657186f", "38596c2360638ac669a83dab62c4aaf2e836561b", "1136431e0ab2701f398a213509fa1a06a23ab16e",
         "59458ebd5563f12160d79c84b79960063bf95cbf", "9d6a885f4ad9bbdec5746336298ebd5bcf6fc68e",
         "c4f1a735e98ae3f7de7a801972656044064ed069", "4f2d7b978773f012687aab50261f850338b88233"},
    SIDA: {"956f1d81eba47375c09d372153859ce9ff2f3f6f", "93ef4566f3e56edd1593abd0fff0394e71390861", "b191f9d4280060ac35d50dffdf76e6ca24e11434",
           "0d00ab18683d4264f404aeac2301f685aa26d969"},
}
# Each operation has one owner and a declared research phase. Numerical operations
# never perform provider requests, invoke a model or promote a study decision.
OPERATIONS = {
    "social_thread_fork": (BS, "EG"),
    "social_thread_continuation": (BS, "EG"),
    "branch_diffusion": (BS, "BEG"),
    "memory_retrieval": (BS, "BCEG"),
    "smallville_memory_tick": (BS, "EG"),
    "smallville_grid_path": (BS, "EG"),
    "item_distortion": (BS, "EG"),
    "retest_accuracy": (BS, "EG"),
    "joint_distortion": (BS, "EG"),
    "intervention_effect": (BS, "G"),
    "subgroup_error": (BS, "EG"),
    "socsci210_evaluate": (BS, "EG"),
    "socsci210_subgroup_parity": (BS, "EG"),
    "socsci210_training_objectives": (BS, "EG"),
    "socsci210_demographic_pairs": (BS, "EG"),
    "rationale_diagnostics": (BS, "EG"),
    "bradley_terry": (BS, "EG"),
    "transfer_f1": (BS, "EG"),
    "socsci210_reference_baselines": (BS, "EG"),
    "empirical_sampling_baseline": (BS, "EG"),
    "measurement_artifacts": (BS, "EG"),
    "ppi_allocation": (BS, "FG"),
    "ppi_interval": (BS, "G"),
    "ppi_logistic_regression": (BS, "G"),
    "ppi_poisson_regression": (BS, "G"),
    "ppi_multiclass_regression": (BS, "G"),
    "ppi_odds_ratio": (BS, "G"),
    "ppi_linear_regression": (BS, "G"),
    "fixed_frame_replay": (BS, "G"),
    "fixed_frame_design": (BS, "G"),
    "stratified_frame_design": (BS, "G"),
    "bernoulli_cluster_frame_design": (BS, "G"),
    "association_distortion": (BS, "EG"),
    "dimensional_distortion": (BS, "EG"),
    "coefficient_distortion": (BS, "EG"),
    "brier_reliability": (BS, "EG"),
    "risk_coverage": (BS, "EG"),
    "grouped_error_bootstrap": (BS, "EG"),
    "isotonic_error_calibration": (BS, "EG"),
    "interview_route": (SIDA, "BCE"),
    "interview_pipeline": (SIDA, "CE"),
    "checkpoint_summary": (SIDA, "BCE"),
    "draft_mechanism": (SIDA, "CE"),
    "inspect_mechanism": (SIDA, "CE"),
    "compile_mechanism": (SIDA, "E"),
    "counterfactual_brief": (SIDA, "EFG"),
    "ssr_measure": (SIDA, "FG"),
    "ssr_benchmark": (SIDA, "FG"),
    "compare_elicitation": (SIDA, "FG"),
    "cross_concept_prediction": (SIDA, "G"),
    "maier_lightgbm": (SIDA, "G"),
}
# Local operations use the same receipt and phase contract. The revision is
# a digest of installed scripts and declared runtime metadata, not a Git SHA.
LOCAL_METHODS = {
    "ward": ("QUANTITATIVE_CLUSTERING", "E"),
    "semantic_neighbors": ("NEED_SOLUTION", "BC"),
    "betweenness": ("QUANTITATIVE_NETWORK", "BE"),
    "route_yield": ("QUANTITATIVE_SEARCH", "B"),
    "cluster_sensitivity": ("QUANTITATIVE_CLUSTERING", "E"),
    "graph_sensitivity": ("QUANTITATIVE_NETWORK", "BE"),
    "screening_audit": ("QUANTITATIVE_SCREENING", "BC"),
    "route_bootstrap": ("QUANTITATIVE_SEARCH", "B"),
    "decision_information": ("QUANTITATIVE_SEARCH", "B"),
    "keyed_scale": ("KEYED_MEASUREMENT", "C"),
    "matched_review": ("ANALOG", "BC"),
    "pyramiding_replay": ("PYRAMID", "B"),
    "innovation_filter": ("NEED_SOLUTION", "BC"),
    "indexed_interest": ("TREND", "B"),
    "reflective_measurement": ("KEYED_MEASUREMENT", "C"),
    "pyramiding_policy_comparison": ("QUANTITATIVE_SEARCH", "B"),
    "item_total_selection": ("KEYED_MEASUREMENT", "C"),
    "pyramiding_reputation": ("QUANTITATIVE_SEARCH", "B"),
    "huang_need_vote": ("QUANTITATIVE_SCREENING", "BC"),
    "paulus_reflective_cfa": ("KEYED_MEASUREMENT", "C"),
    "paulus_discriminant_validity": ("KEYED_MEASUREMENT", "C"),
    "paulus_repeated_indicator_pls": ("KEYED_MEASUREMENT", "C"),
    "paulus_extreme_groups": ("KEYED_MEASUREMENT", "C"),
    "paulus_wtp_ancova": ("KEYED_MEASUREMENT", "C"),
    "paulus_inventory_comparison": ("KEYED_MEASUREMENT", "C"),
    "paulus_proxy_structural": ("KEYED_MEASUREMENT", "C"),
    "paulus_two_stage_pls": ("KEYED_MEASUREMENT", "C"),
    "robust_sparse_need_clusters": ("QUANTITATIVE_CLUSTERING", "E"),
    "fang_candidate_screening": ("QUANTITATIVE_SCREENING", "BC"),
}
OPERATIONS.update({op: (LOCAL, phases) for op, (_, phases) in LOCAL_METHODS.items()})


def local_checkout():
    return Path(__file__).resolve().parent.parent


def r_library():
    value = os.environ.get("R_LIBS_USER")
    if not value:
        return None
    path = Path(value)
    # Accept an explicitly configured trusted local library directory only.
    # This is runtime configuration, not a path supplied in a research packet.
    if not path.is_absolute() or not path.is_dir():
        raise ValueError("R_LIBS_USER must be one absolute installed library directory")
    return str(path.resolve())


def local_revision():
    folder = local_checkout() / "scripts"
    files = {}
    for path in sorted(folder.iterdir()):
        if path.suffix not in (".py", ".R"):
            continue
        if not path.is_file() or path.is_symlink():
            raise ValueError("Local analytical scripts must be regular files")
        files[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    versions = {}
    for package in ("numpy", "scipy", "scikit-learn", "lightgbm"):
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = None
    return canonical_digest({"scripts": files, "python": list(sys.version_info[:3]),
                             "dependencies": versions, "r_library": canonical_digest(r_library())})


def revision(owner):
    return local_revision() if owner == LOCAL else PINS[owner]


def known_revision(owner, value):
    if owner == LOCAL:
        return isinstance(value, str) and bool(SHA.fullmatch(value))
    return value in (PREVIOUS_PINS[owner] | {PINS[owner]})


RUN_ID = re.compile(r"CR[0-9]{1,8}\Z")
REF = re.compile(r"(?:SRC|E|LU)[0-9]+\Z")
SHA = re.compile(r"sha256:[0-9a-f]{64}\Z")
LIMIT = 2_000_000


def load(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > LIMIT:
        raise ValueError("Missing, oversized or nonregular local JSON file")
    return json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_constant)


def reject_constant(_value):
    raise ValueError("Nonfinite JSON is not allowed")


def write(path, value):
    with path.open("x", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")


def actual_refs(root):
    refs = set()
    for filename, key in (("sources.json", "source_id"), ("evidence.json", "evidence_id"),
                          ("lu_episodes.json", "lu_id")):
        path = root / filename
        if not path.exists():
            continue
        rows = load(path)
        if not isinstance(rows, list):
            raise ValueError("Invalid source registry")
        refs.update(row[key] for row in rows if isinstance(row, dict)
                    and isinstance(row.get(key), str))
    return refs


def envelope(root, run_id, request, refs, basis):
    if not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id):
        raise ValueError("Use a unique CR<number> run ID")
    if not isinstance(request, dict) or request.get("operation") not in OPERATIONS:
        raise ValueError("Operation must be on the local allowlist")
    owner, phases = OPERATIONS[request["operation"]]
    manifest = load(root / "manifest.json")
    phase = manifest.get("phase")
    if not isinstance(phase, str) or phase not in phases:
        raise ValueError("Operation is not appropriate to the current research phase")
    if basis not in ("HUMAN_DERIVED", "MODEL_DERIVED", "SYNTHETIC_SCENARIO"):
        raise ValueError("Declare the input basis")
    if not isinstance(refs, list) or any(not isinstance(x, str) or not REF.fullmatch(x) for x in refs):
        raise ValueError("Use local source, evidence or episode references")
    if len(set(refs)) != len(refs) or not set(refs) <= actual_refs(root):
        raise ValueError("Source references must exist and be unique")
    if basis == "HUMAN_DERIVED" and not any(re.fullmatch(r"E[0-9]+", x) for x in refs):
        raise ValueError("Human-derived analysis requires source-linked evidence references")
    if request["operation"] in {"branch_diffusion", "social_thread_continuation"} and basis != "SYNTHETIC_SCENARIO":
        raise ValueError("Imposed scenario probabilities are synthetic assumptions")
    # Keep interpretation and decisions downstream of the existing evidence freeze.
    if phase in "EFG" and manifest.get("fixture_type") != "SYNTHETIC_REFERENCE":
        from counterfactuals import StudyBasis
        if not StudyBasis.load(root).freeze_current:
            raise ValueError("A current evidence freeze is required for downstream companion work")
    study_id = manifest.get("study_id")
    if not isinstance(study_id, str) or not re.fullmatch(r"[a-f0-9]{32}", study_id):
        raise ValueError("Study must have a stable study_id")
    return {"contract": CONTRACT, "run_id": run_id, "study_ref": "LUR:" + study_id,
            "phase": phase, "owner": owner, "commit": revision(owner),
            "operation": request["operation"], "basis": basis, "source_refs": sorted(refs),
            "evidence_fingerprint": evidence_fingerprint(root),
            "request_digest": canonical_digest(request), "scope": "LOCAL_ONLY"}


def approved(root, packet):
    path = root / "companion-reviews.json"
    if not path.exists():
        return False
    receipts = load(path)
    if not isinstance(receipts, dict):
        return False
    approval = receipts.get(canonical_digest(packet))
    return (isinstance(approval, dict) and approval.get("scope") == "LOCAL_ONLY"
            and isinstance(approval.get("approval_ref"), str) and bool(approval["approval_ref"].strip()))


def checkout_ok(checkout, owner):
    # A pin is not a sandbox. Only use a trusted, clean local clone. Reject
    # alternate roots and dirty/untracked files instead of executing a moving branch.
    if owner == LOCAL:
        return checkout.resolve() == local_checkout() and checkout.is_dir()
    if not checkout.is_dir():
        return False
    env = {"PATH": os.environ.get("PATH", ""), "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_OPTIONAL_LOCKS": "0", "LC_ALL": "C"}
    def git(*args):
        return subprocess.check_output(["git", "-C", str(checkout), *args],
                                       env=env, stderr=subprocess.DEVNULL, timeout=15, text=True).strip()
    try:
        return (Path(git("rev-parse", "--show-toplevel")).resolve() == checkout.resolve()
                and git("rev-parse", "HEAD") == PINS[owner]
                and not git("status", "--porcelain", "--untracked-files=all", "--ignored"))
    except (OSError, subprocess.SubprocessError):
        return False


def command(owner, checkout, input_path, output_path):
    # Isolated Python startup and an explicit pinned import path. No shell,
    # arbitrary module names or inherited Python/provider environment variables.
    if owner in (BS, LOCAL):
        entry = (checkout / "behavioral-simulation/scripts/mathematical_evaluation.py"
                 if owner == BS else checkout / "scripts/quantitative_methods.py")
        program = ("import runpy,sys; p=sys.argv.pop(1); "
                   "sys.path.insert(0,p.rsplit('/',1)[0]); sys.argv[0]=p; "
                   "runpy.run_path(p,run_name='__main__')")
        target = entry
    else:
        program = ("import runpy,sys; p=sys.argv.pop(1); sys.path.insert(0,p); "
                   "sys.argv[0]='simulation.lead_user_bridge'; "
                   "runpy.run_module('simulation.lead_user_bridge',run_name='__main__')")
        target = checkout
    return [sys.executable, "-I", "-B", "-c", program, str(target),
            str(input_path), str(output_path)]


def execute(root, run_id, request, refs, basis, checkout):
    started = monotonic()
    root, checkout = root.resolve(), checkout.resolve()
    packet = envelope(root, run_id, request, refs, basis)
    if not approved(root, packet):
        raise ValueError("Approval must bind the exact current packet")
    folder = root / "companion-runs"
    if folder.is_symlink():
        raise ValueError("Companion directory must not be a symlink")
    folder.mkdir(mode=0o700, exist_ok=True)
    run = folder / run_id
    run.mkdir(mode=0o700)  # immutable run ID, no retries overwriting a receipt
    write(run / "request.json", request)
    result = {"packet": packet, "packet_digest": canonical_digest(packet),
              "status": "UNAVAILABLE", "output_digest": None,
              "grade_promotion": False, "decision_authority": "HUMAN"}
    if checkout_ok(checkout, packet["owner"]) and revision(packet["owner"]) == packet["commit"]:
        with tempfile.TemporaryDirectory(prefix="lur-companion-") as temp:
            path = Path(temp)
            input_path, output_path = path / "request.json", path / "result.json"
            write(input_path, request)
            env = {"PATH": os.environ.get("PATH", ""), "HOME": temp, "TMPDIR": temp,
                   "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "OPENBLAS_NUM_THREADS": "1",
                   "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
            try:
                if packet["owner"] == LOCAL and r_library():
                    env["R_LIBS_USER"] = r_library()
                subprocess.run(command(packet["owner"], checkout, input_path, output_path),
                               cwd=path, env=env, timeout=120, check=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                value = load(output_path)
                if (not isinstance(value, dict) or value.get("operation") != packet["operation"]
                        or value.get("grade_promotion") is not False
                        or (packet["operation"] == "interview_pipeline"
                            and value.get("result", {}).get("valid") is not True)):
                    raise ValueError("Unexpected companion result contract")
                if (not checkout_ok(checkout, packet["owner"])
                        or revision(packet["owner"]) != packet["commit"]):
                    raise ValueError("Checkout changed during execution")
                if evidence_fingerprint(root) != packet["evidence_fingerprint"] or not approved(root, packet):
                    raise ValueError("Study basis or approval changed during execution")
                write(run / "result.json", value)
                result.update(status="EXECUTED", output_digest=canonical_digest(value))
            except (OSError, ValueError, subprocess.SubprocessError):
                result["status"] = "QUARANTINED"
    result["execution_usage"] = {
        "elapsed_seconds": round(monotonic() - started, 6),
        "provider_calls": 0,
        "model_tokens": 0,
    }
    write(run / "receipt.json", result)
    return result


def inspect(root):
    """Only allowlisted status/IDs are returned, never request or result contents."""
    folder = root / "companion-runs"
    if not folder.exists():
        return []
    if folder.is_symlink() or not folder.is_dir():
        return [{"run_id": "UNKNOWN", "status": "QUARANTINED"}]
    results = []
    for run in sorted(folder.iterdir()):
        if not RUN_ID.fullmatch(run.name):
            continue
        status = "QUARANTINED"
        summary = {"run_id": run.name}
        try:
            if run.is_symlink() or not run.is_dir():
                raise ValueError("Invalid run directory")
            record = load(run / "receipt.json")
            packet = record["packet"]
            operation = packet["operation"]
            owner = OPERATIONS[operation][0]
            if (packet["contract"] != CONTRACT or packet["run_id"] != run.name
                    or packet["owner"] != owner
                    or not known_revision(owner, packet["commit"])
                    or packet.get("scope") != "LOCAL_ONLY"
                    or record.get("grade_promotion") is not False
                    or record.get("decision_authority") != "HUMAN"
                    or packet["study_ref"] != "LUR:" + load(root / "manifest.json")["study_id"]
                    or canonical_digest(packet) != record["packet_digest"]
                    or canonical_digest(load(run / "request.json")) != packet["request_digest"]):
                raise ValueError("Receipt mismatch")
            summary.update(operation=operation, owner=owner, commit=packet["commit"])
            if not approved(root, packet):
                raise ValueError("Missing exact approval")
            if packet["commit"] != revision(owner) or packet["evidence_fingerprint"] != evidence_fingerprint(root):
                status = "STALE"
            elif not set(packet["source_refs"]) <= actual_refs(root):
                raise ValueError("Missing source references")
            elif record["status"] == "EXECUTED":
                value = load(run / "result.json")
                if (canonical_digest(value) != record["output_digest"]
                        or value.get("operation") != operation or value.get("grade_promotion") is not False):
                    raise ValueError("Result mismatch")
                status = "CURRENT"
                summary["source_refs"] = [ref for ref in packet["source_refs"] if REF.fullmatch(ref)]
            elif record["status"] in ("UNAVAILABLE", "QUARANTINED") and record["output_digest"] is None:
                status = record["status"]
            else:
                raise ValueError("Invalid status")
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            status = "QUARANTINED"
        results.append({**summary, "status": status})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("action", choices=("prepare", "run", "inspect"))
    parser.add_argument("--run-id")
    parser.add_argument("--request", type=Path)
    parser.add_argument("--source-ref", action="append", default=[])
    parser.add_argument("--basis", choices=("HUMAN_DERIVED", "MODEL_DERIVED", "SYNTHETIC_SCENARIO"))
    parser.add_argument("--checkout", type=Path)
    args = parser.parse_args()
    try:
        root = args.workspace.resolve()
        if args.action == "inspect":
            value = inspect(root)
        else:
            if not args.request or not args.run_id or not args.basis:
                raise ValueError("Declare request, run ID and input basis")
            request = load(args.request)
            if args.action == "prepare":
                packet = envelope(root, args.run_id, request, args.source_ref, args.basis)
                value = {"packet": packet, "packet_digest": canonical_digest(packet)}
            else:
                if not args.checkout:
                    raise ValueError("Declare the trusted pinned local checkout")
                value = execute(root, args.run_id, request, args.source_ref, args.basis, args.checkout)
        print(json.dumps(value, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
