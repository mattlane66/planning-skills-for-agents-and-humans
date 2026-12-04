#!/usr/bin/env python3
"""Local, opt-in program index. Never changes canonical study records."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from research_frontier import OutwardText, RECORDS, TRACE_RECORDS, project, records
from research_refinements import claim_can_support_decision
from social_research import normalize_primary_url
from study_fingerprint import (
    STATE_FILES, VALIDATOR_MANAGED_MANIFEST_FIELDS, _normalized_state, canonical_digest, study_fingerprint,
)
from validation_schema import EVIDENCE_BASIS, REGISTRY_CONTAINERS

VERSION = 2
STUDY_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
DIGEST = re.compile(r"sha256:[a-f0-9]{64}")
RELATIONS = (
    "RELATED_TO", "GENERALIZES", "SPECIALIZES", "ADDRESSES", "TRANSFERS_TO",
    "DEPENDS_ON", "DERIVES_FROM", "SHARES_ORIGIN_WITH", "SUPPORTS", "CONTRADICTS",
)
RECORD_ID = re.compile(r"[A-Z]+[0-9]+(?::(?:S[0-9]+|FP[0-9]+|hop-[0-9]+|pair-[0-9]+))?")
SCOPES = {"LIVE_STUDY", "SYNTHETIC_REFERENCE"}
OBSERVED_BASES = EVIDENCE_BASIS - {"NONHUMAN_CONTEXT", "SYNTHETIC_OR_SIMULATED"}
CLOCKS = ("event_time", "observation_time", "retrieval_time")
KINDS = {spec.kind for spec in RECORDS} | {spec[2] for spec in TRACE_RECORDS} | {
    "Pyramid hop", "Candidate need–solution pairing",
}
REF_FIELDS = {key for spec in RECORDS for key in spec.links} | {
    "hops", "pyramid", "supporting_refs", "criteria_not_met", "candidate_pairs", "search",
    "origin_refs", "trace_evidence_refs", "sequence", "fit_points", "episode", "step_ref",
}
REVISION_FIELDS = {"study_fingerprint", "scope", "records", "source_keys",
                   "generated_or_dependent_records_omitted"}
SNAPSHOT_FIELDS = {"workspace_id", "evidence_gate", "observations", "qualified_episodes"}


def new_program():
    return {"schema_version": VERSION, "studies": {}, "candidate_links": [],
            "contract": None, "withdrawals": {}, "entries": {}}


def json_document(path):
    def unique(pairs):
        value = dict(pairs)
        if len(pairs) != len(value):
            raise ValueError("JSON object has duplicate keys")
        return value

    def reject_constant(_value):
        raise ValueError("JSON contains a nonfinite number")

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=reject_constant)


def digest(value):
    return isinstance(value, str) and DIGEST.fullmatch(value) is not None


def a_time(value):
    if not isinstance(value, str) or "T" not in value:
        raise ValueError("time must include date, time and time zone")
    date = datetime.fromisoformat(value)
    if date.tzinfo is None:
        raise ValueError("time must include a time zone")
    return date


def workspace_id(value):
    # The canonical initializer generates UUID4 hex and legacy studies omit it.
    if value is not None and (not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{32}", value)):
        raise ValueError("unexpected canonical study identity")
    return value


def validate_revision(revision, body):
    if (set(body) not in (REVISION_FIELDS, REVISION_FIELDS | SNAPSHOT_FIELDS)
            or canonical_digest(body) != revision or not digest(body["study_fingerprint"])):
        raise ValueError("study revision digest or structure mismatch")
    graph = body["records"]
    if body["scope"] not in SCOPES or not isinstance(graph, dict):
        raise ValueError("invalid study scope or records")
    if type(body["generated_or_dependent_records_omitted"]) is not int or body["generated_or_dependent_records_omitted"] < 0:
        raise ValueError("invalid omission count")
    for record_id, node in graph.items():
        if (not RECORD_ID.fullmatch(record_id) or set(node) != {"kind", "refs"}
                or node["kind"] not in KINDS or not isinstance(node["refs"], dict)
                or set(node["refs"]) - REF_FIELDS
                or any(not isinstance(refs, list) or set(refs) - graph.keys()
                       for refs in node["refs"].values())):
            raise ValueError("invalid structural record or reference")
    for source, key in body["source_keys"].items():
        if body["scope"] != "LIVE_STUDY" or graph[source]["kind"] != "Source" or not digest(key):
            raise ValueError("invalid public origin key")
    if "observations" in body:
        workspace_id(body["workspace_id"])
        if body["evidence_gate"] not in {"STRUCTURAL_ONLY", "FROZEN_VALIDATED", "FIXTURE_ONLY"}:
            raise ValueError("invalid study evidence gate")
        if (body["evidence_gate"] == "FIXTURE_ONLY") != (body["scope"] == "SYNTHETIC_REFERENCE"):
            raise ValueError("study evidence gate conflicts with fixture scope")
        for record_id, observation in body["observations"].items():
            if graph[record_id]["kind"] != "Evidence" or set(observation) != {"basis", "clocks", "observation_digest", "claim_eligible"}:
                raise ValueError("invalid observation metadata")
            if (observation["basis"] not in OBSERVED_BASES | {"OTHER"}
                    or set(observation["clocks"]) != set(CLOCKS) or not digest(observation["observation_digest"])
                    or type(observation["claim_eligible"]) is not bool):
                raise ValueError("invalid observation basis or clocks")
            for clock in observation["clocks"].values():
                if clock is not None:
                    a_time(clock)
        if (not isinstance(body["qualified_episodes"], list)
                or any(graph[ref]["kind"] != "Episode" for ref in body["qualified_episodes"])):
            raise ValueError("invalid qualified episode refs")


def resolve(program, end):
    if not isinstance(end, dict) or set(end) != {"study", "revision", "record"}:
        raise ValueError("endpoint must pin a study, revision and record")
    try:
        body = program["studies"][end["study"]]["revisions"][end["revision"]]
        return body, body["records"][end["record"]]
    except (KeyError, TypeError) as exc:
        raise ValueError("endpoint references an absent historical record") from exc


def load_program(path):
    value = json_document(path)
    if not isinstance(value, dict) or type(value.get("schema_version")) is not int:
        raise ValueError("malformed program index")
    if value["schema_version"] == 1 and set(value) == {"schema_version", "studies", "candidate_links"}:
        value = {**new_program(), "studies": value["studies"], "candidate_links": value["candidate_links"]}
    if (value["schema_version"] != VERSION or set(value) != set(new_program())
            or not isinstance(value["studies"], dict) or not isinstance(value["candidate_links"], list)
            or not isinstance(value["withdrawals"], dict) or not isinstance(value["entries"], dict)):
        raise ValueError("unsupported or malformed program index")
    identities, fingerprints = {}, {}
    for study_id, study in value["studies"].items():
        if (not STUDY_ID.fullmatch(study_id) or study["current"] not in study["revisions"]
                or set(study) not in ({"current", "revisions"}, {"current", "revisions", "sequence"})):
            raise ValueError("invalid study ID or current revision")
        order = study.setdefault("sequence", [study["current"]])
        if (not isinstance(order, list) or not order or order[-1] != study["current"]
                or len(set(order)) != len(order) or set(order) - study["revisions"].keys()):
            raise ValueError("invalid study revision history")
        scopes = set()
        for revision, body in study["revisions"].items():
            validate_revision(revision, body)
            scopes.add(body["scope"])
            for index, key in ((identities, body.get("workspace_id")), (fingerprints, body["study_fingerprint"])):
                if key is not None and index.setdefault(key, study_id) != study_id:
                    raise ValueError("duplicate study identity")
        if len(scopes) != 1:
            raise ValueError("study fixture scope changes across revisions")
    seen = set()
    for link in value["candidate_links"]:
        body = {key: item for key, item in link.items() if key != "id"}
        if (set(body) != {"relation", "source", "target", "epistemic_status"}
                or link["id"] in seen or canonical_digest(body) != link["id"]
                or link["relation"] not in RELATIONS
                or link["epistemic_status"] != "UNREVIEWED_CANDIDATE"):
            raise ValueError("invalid candidate link")
        a, a_node = resolve(value, link["source"])
        b, b_node = resolve(value, link["target"])
        validate_link(link["relation"], link["source"], link["target"], a, b, a_node, b_node)
        seen.add(link["id"])
    for identifier, item in value["withdrawals"].items():
        if canonical_digest(item) != identifier or set(item) != {"endpoint", "reason"}:
            raise ValueError("invalid withdrawal")
        resolve(value, item["endpoint"])
        if item["reason"] not in WITHDRAWAL_REASONS:
            raise ValueError("invalid withdrawal reason")
    for identifier, entry in value["entries"].items():
        if (not isinstance(entry, dict) or set(entry) != {"kind", "data"}
                or entry["kind"] not in {"HYPOTHESIS", "DISCOVERY", "INVESTIGATION", "ORIGIN", "ENTITY", "RELATION", "PROPOSALS"}
                or canonical_digest(entry) != identifier):
            raise ValueError("invalid program history entry")
    return value


@contextmanager
def locked(path):
    # The stable writer file must survive process exit. Kernel locks do not.
    # Honor any lock from a version 1 process during a local upgrade.
    if path.with_name(path.name + ".lock").exists():
        raise ValueError("version 1 program lock exists; verify the old writer has exited")
    lock = path.with_name(path.name + ".writer")
    flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(lock, flags, 0o600), "rb+") as writer:
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(writer.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(writer, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError("program writer is active; retry") from exc
        yield


def write_program(path, value):
    fd, name = tempfile.mkstemp(prefix=".program-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(value, file, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(name, path)
        if os.name == "posix":
            directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def snapshot(workspace, *, include_projection=False):
    for name in STATE_FILES:
        if (workspace / name).is_symlink():
            raise ValueError("study registries cannot be symbolic links")
    before = study_fingerprint(workspace)
    raw = {}
    for name, expected in REGISTRY_CONTAINERS.items():
        path = workspace / name
        if name != "manifest.json" and not path.exists():
            continue
        data = json_document(path)
        if not isinstance(data, expected):
            raise ValueError(f"{name} must contain a JSON {expected.__name__}")
        raw[path.stem] = data
    if raw["manifest"].get("fixture_type") not in {"NONE", "SYNTHETIC_REFERENCE"}:
        raise ValueError("study must explicitly declare its fixture type")
    # Use the established outward projection to exclude generated/dependent records.
    # Do not persist any projected free text, identities, or citation URLs.
    # Companion run identifiers are not study registry IDs. Keep this index
    # structural and exclude arbitrary labels/trace identifiers.
    stable_id = workspace_id(raw["manifest"].get("study_id"))
    gate = "STRUCTURAL_ONLY"
    if raw["manifest"]["fixture_type"] == "SYNTHETIC_REFERENCE":
        gate = "FIXTURE_ONLY"
    elif raw.get("freeze", {}).get("status") == "FROZEN":
        # Run the existing validator as a read-only subprocess. Do not copy its
        # messages into the program: source fields can contain private text.
        validator = Path(__file__).with_name("validate_study.py")
        checked = subprocess.run([sys.executable, str(validator), str(workspace), "--state-only"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        if checked.returncode == 0:
            gate = "FROZEN_VALIDATED"
    projected = project(raw, OutwardText([raw]), "study-local")
    visible = [row for row in projected["records"] if RECORD_ID.fullmatch(row["id"])]
    anchors = {row["anchor"]: row["id"] for row in visible}
    graph = {
        row["id"]: {
            "kind": row["kind"],
            "refs": {rel: sorted(anchors[target] for target in targets if target in anchors)
                     for rel, targets in row["refs"].items()},
        }
        for row in visible
    }
    origin_keys = {}
    if projected["scope"] == "LIVE_STUDY":
        for row in visible:
            if row["kind"] != "Source":
                continue
            # Use only the already privacy-screened outward citation.
            url = normalize_primary_url(row.get("citation"))
            if url:
                # A matching URL is a conservative duplicate-source signal, not
                # proof of independence, identity, truth, or equivalent observations.
                origin_keys[row["id"]] = canonical_digest({"url": url})
    observations = {}
    source_rows = {row.get("source_id"): row for row in records(raw.get("sources"))}
    for row in records(raw.get("evidence")):
        ref = row.get("evidence_id")
        if ref not in graph:
            continue
        source = source_rows.get(row.get("source_id"), {})
        times = {key: row.get(key) if key in row else source.get(key) if key == "retrieval_time" else None
                 for key in CLOCKS}
        for clock in times.values():
            if clock is not None:
                a_time(clock)
        basis = row.get("evidence_basis")
        content = {key: item for key, item in row.items()
                   if key not in {"evidence_id", "retrieval_time", "observation_time"}}
        observations[ref] = {"basis": basis if isinstance(basis, str) and basis in OBSERVED_BASES else "OTHER", "clocks": times,
                             "observation_digest": canonical_digest(content),
                             "claim_eligible": claim_can_support_decision(row)}
    # Compare the registry values used for projection with the normalized
    # state, as well as the before/after fingerprints.
    projection_state = {name: raw[Path(name).stem] for name in REGISTRY_CONTAINERS if Path(name).stem in raw}
    projection_state["manifest.json"] = {
        key: value for key, value in raw["manifest"].items() if key not in VALIDATOR_MANAGED_MANIFEST_FIELDS
    }
    if _normalized_state(workspace, tuple(REGISTRY_CONTAINERS)) != projection_state:
        raise ValueError("study changed while projecting its registries")
    after = study_fingerprint(workspace)
    if before != after:
        raise ValueError("study changed while importing; retry from a stable workspace")
    body = {
        "study_fingerprint": before,
        "scope": projected["scope"],
        "records": graph,
        "source_keys": origin_keys,
        "generated_or_dependent_records_omitted": projected["generated_or_dependent_records_omitted"],
    }
    body.update(workspace_id=stable_id, evidence_gate=gate, observations=observations,
                qualified_episodes=sorted(row["lu_id"] for row in records(raw.get("lu_episodes"))
                                          if row.get("lu_id") in graph and row.get("status") == "QUALIFIED"))
    revision = canonical_digest(body)
    validate_revision(revision, body)
    if include_projection:
        return revision, body, raw
    return revision, body


def import_study(program, study_id, workspace, expected=None):
    if not STUDY_ID.fullmatch(study_id):
        raise ValueError("study ID must be a stable lowercase slug (not a person's name)")
    revision, body = snapshot(workspace)
    studies = program["studies"]
    for other_id, other in studies.items():
        if other_id != study_id and any(
            old["study_fingerprint"] == body["study_fingerprint"]
            or (body["workspace_id"] is not None and old.get("workspace_id") == body["workspace_id"])
            for old in other["revisions"].values()
        ):
            raise ValueError("identical study fingerprint already belongs to another study ID")
    current = studies.get(study_id)
    if current is None:
        if expected is not None:
            raise ValueError("new study cannot have an expected previous revision")
        studies[study_id] = {"current": revision, "revisions": {revision: body}, "sequence": [revision]}
    elif current["current"] == revision:
        return revision
    else:
        previous = current["revisions"][current["current"]]
        if previous["scope"] != body["scope"]:
            raise ValueError("study fixture scope cannot change")
        if previous.get("workspace_id") and previous["workspace_id"] != body["workspace_id"]:
            raise ValueError("revision belongs to a different canonical study")
        if (expected is None and "evidence_gate" not in previous
                and previous["study_fingerprint"] == body["study_fingerprint"]):
            return current["current"]
        if expected != current["current"]:
            raise ValueError("revision changed or missing expected previous revision")
        if revision in current["revisions"]:
            raise ValueError("historical revision cannot silently become current")
        current["revisions"][revision] = body
        current["sequence"].append(revision)
        current["current"] = revision
    return revision


WITHDRAWAL_REASONS = {"SOURCE_WITHDRAWN", "CONSENT_WITHDRAWN", "RETRACTED", "DATA_ERROR"}


def endpoint(program, study_id, revision, record_id):
    end = {"study": study_id, "revision": revision, "record": record_id}
    if revision_status(program, end) != "CURRENT":
        raise ValueError("endpoint must pin a current, available study record")
    return end


def revision_status(program, end):
    body, _ = resolve(program, end)
    study_id, revision = end["study"], end["revision"]
    study = program["studies"][study_id]
    order = study.get("sequence", [study["current"]])
    predecessors = set(order[:order.index(revision) + 1]) if revision in order else {revision}
    withdrawn = {item["endpoint"]["record"] for item in program["withdrawals"].values()
                 if item["endpoint"]["study"] == study_id and item["endpoint"]["revision"] in predecessors}
    pending = [end["record"]]
    seen = set()
    while pending:
        ref = pending.pop()
        if ref in withdrawn:
            return "INVALIDATED"
        if ref not in seen:
            seen.add(ref)
            # Follow evidential dependencies. Back-pointers such as E→LU/T
            # and contradiction/candidate links do not carry support.
            current = body["records"][ref]
            current_refs = current["refs"]
            dependencies = {key for spec in RECORDS if spec.kind == current["kind"] for key in spec.depends_on}
            dependencies |= {
                "Pyramid hop": {"supporting_refs"},
                "Pyramid": {"hops"},
                "Candidate need–solution pairing": {"evidence_refs", "origin_refs"},
                "Episode trace step": {"episode", "evidence_refs"},
                "Episode fit point": {"episode", "evidence_refs", "step_ref"},
            }.get(current["kind"], set())
            pending.extend(target for key in dependencies for target in current_refs.get(key, ()))
    return "CURRENT" if program["studies"][study_id]["current"] == revision else "STALE"


def withdraw(program, end, reason):
    resolve(program, end)
    if reason not in WITHDRAWAL_REASONS:
        raise ValueError("withdrawal requires a recognized reason")
    body = {"endpoint": end, "reason": reason}
    identifier = canonical_digest(body)
    program["withdrawals"][identifier] = body
    return identifier


def validate_link(relation, a, b, a_body, b_body, a_node, b_node):
    if a["study"] == b["study"]:
        raise ValueError("cross-study link requires distinct studies")
    if a_body["scope"] != b_body["scope"]:
        raise ValueError("synthetic and live study candidates cannot be linked")
    if relation == "SUPPORTS" and a_node["kind"] != "Evidence":
        raise ValueError("support candidates must originate in an atomic observation")
    if relation == "SHARES_ORIGIN_WITH" and {a_node["kind"], b_node["kind"]} != {"Source"}:
        raise ValueError("shared origin relates two source records")


def add_link(program, relation, source, target):
    if relation not in RELATIONS:
        raise ValueError("unsupported candidate relation")
    a, b = endpoint(program, *source), endpoint(program, *target)
    a_body, a_node = resolve(program, a)
    b_body, b_node = resolve(program, b)
    validate_link(relation, a, b, a_body, b_body, a_node, b_node)
    body = {"relation": relation, "source": a, "target": b,
            "epistemic_status": "UNREVIEWED_CANDIDATE"}
    identifier = canonical_digest(body)
    if not any(row["id"] == identifier for row in program["candidate_links"]):
        program["candidate_links"].append({"id": identifier, **body})
    return identifier


def view(program):
    """Private structural graph. Never a qualification or evidence-confidence score."""
    current = {}
    origins = {}
    for study_id, study in sorted(program["studies"].items()):
        revision = study["current"]
        data = study["revisions"][revision]
        current[study_id] = {"revision": revision, **data}
        for source_id, key in data["source_keys"].items():
            end = {"study": study_id, "revision": revision, "record": source_id}
            if revision_status(program, end) == "CURRENT":
                origins.setdefault(key, []).append(end)
    duplicates = [
        {"source_key": key, "members": members, "status": "MATCHING_URL_NOT_INDEPENDENT_CORROBORATION"}
        for key, members in sorted(origins.items())
        if len({member["study"] for member in members}) > 1
    ]
    links = []
    for row in program["candidate_links"]:
        statuses = {revision_status(program, row[side]) for side in ("source", "target")}
        status = "INVALIDATED" if "INVALIDATED" in statuses else "STALE" if "STALE" in statuses else "CURRENT"
        links.append({**row, "revision_status": status})
    return {"schema_version": VERSION, "studies": current, "candidate_links": links,
            "shared_source_candidates": duplicates,
            "interpretation": "STRUCTURAL_INDEX_ONLY; NO CROSS_STUDY EVIDENCE PROMOTION"}
