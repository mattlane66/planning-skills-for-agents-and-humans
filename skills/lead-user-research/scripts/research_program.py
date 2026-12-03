#!/usr/bin/env python3
"""Local, opt-in program index. Never changes canonical study records."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import tempfile

from research_frontier import OutwardText, project, read_state
from social_research import normalize_primary_url
from study_fingerprint import canonical_digest, study_fingerprint

VERSION = 1
STUDY_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
RELATIONS = ("RELATED_TO", "GENERALIZES", "CONTRADICTS", "ADDRESSES")
RECORD_ID = re.compile(r"[A-Z]+[0-9]+(?::(?:S[0-9]+|FP[0-9]+|hop-[0-9]+|pair-[0-9]+))?")


def new_program():
    return {"schema_version": VERSION, "studies": {}, "candidate_links": []}


def load_program(path):
    value = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(value, dict) or value.get("schema_version") != VERSION
            or not isinstance(value.get("studies"), dict)
            or not isinstance(value.get("candidate_links"), list)):
        raise ValueError("unsupported or malformed program index")
    # Historical records are content addressed; refuse an edited or corrupt index.
    for study_id, study in value["studies"].items():
        if not STUDY_ID.fullmatch(study_id) or study["current"] not in study["revisions"]:
            raise ValueError("invalid study ID or current revision")
        for revision, body in study["revisions"].items():
            if canonical_digest(body) != revision:
                raise ValueError("study revision digest mismatch")
    seen = set()
    for link in value["candidate_links"]:
        body = {key: item for key, item in link.items() if key != "id"}
        if (link["id"] in seen or canonical_digest(body) != link["id"]
                or link["relation"] not in RELATIONS
                or link["epistemic_status"] != "UNREVIEWED_CANDIDATE"):
            raise ValueError("invalid candidate link")
        for side in ("source", "target"):
            end = link[side]
            if end["record"] not in value["studies"][end["study"]]["revisions"][end["revision"]]["records"]:
                raise ValueError("candidate link references an absent historical record")
        seen.add(link["id"])
    return value


@contextmanager
def locked(path):
    # Exclusive, local single-writer lease. Do not recover a stale lock automatically.
    lock = path.with_name(path.name + ".lock")
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise ValueError("program is locked; verify no writer is active before recovery") from exc
    os.close(fd)
    try:
        yield
    finally:
        lock.unlink()


def write_program(path, value):
    fd, name = tempfile.mkstemp(prefix=".program-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(value, file, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def snapshot(workspace):
    before = study_fingerprint(workspace)
    raw = read_state(workspace)
    if raw["manifest"].get("fixture_type") not in {"NONE", "SYNTHETIC_REFERENCE"}:
        raise ValueError("study must explicitly declare its fixture type")
    # Use the established outward projection to exclude generated/dependent records.
    # Do not persist any projected free text, identities, or citation URLs.
    # Companion run identifiers are not study registry IDs. Keep this index
    # structural and exclude arbitrary labels/trace identifiers.
    raw["companion_runs"] = []
    projected = project(raw, OutwardText([raw]), "study-local")
    visible = [row for row in projected["records"] if RECORD_ID.fullmatch(row["id"])]
    anchors = {row["anchor"]: row["id"] for row in visible}
    records = {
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
    after = study_fingerprint(workspace)
    if before != after:
        raise ValueError("study changed while importing; retry from a stable workspace")
    body = {
        "study_fingerprint": before,
        "scope": projected["scope"],
        "records": records,
        "source_keys": origin_keys,
        "generated_or_dependent_records_omitted": projected["generated_or_dependent_records_omitted"],
    }
    return canonical_digest(body), body


def import_study(program, study_id, workspace, expected=None):
    if not STUDY_ID.fullmatch(study_id):
        raise ValueError("study ID must be a stable lowercase slug (not a person's name)")
    revision, body = snapshot(workspace)
    studies = program["studies"]
    for other_id, other in studies.items():
        if other_id != study_id and any(
            old["study_fingerprint"] == body["study_fingerprint"]
            for old in other["revisions"].values()
        ):
            raise ValueError("identical study fingerprint already belongs to another study ID")
    current = studies.get(study_id)
    if current is None:
        if expected is not None:
            raise ValueError("new study cannot have an expected previous revision")
        studies[study_id] = {"current": revision, "revisions": {revision: body}}
    elif current["current"] == revision:
        return revision
    else:
        if expected != current["current"]:
            raise ValueError("revision changed or missing expected previous revision")
        if revision in current["revisions"]:
            raise ValueError("historical revision cannot silently become current")
        current["revisions"][revision] = body
        current["current"] = revision
    return revision


def endpoint(program, study_id, revision, record_id):
    study = program["studies"].get(study_id)
    if study is None or study["current"] != revision:
        raise ValueError("endpoint must pin a current study revision")
    if record_id not in study["revisions"][revision]["records"]:
        raise ValueError("unknown or omitted record")
    return {"study": study_id, "revision": revision, "record": record_id}


def add_link(program, relation, source, target):
    if relation not in RELATIONS:
        raise ValueError("unsupported candidate relation")
    a = endpoint(program, *source)
    b = endpoint(program, *target)
    if a["study"] == b["study"]:
        raise ValueError("cross-study link requires distinct studies")
    scopes = {program["studies"][end["study"]]["revisions"][end["revision"]]["scope"]
              for end in (a, b)}
    if len(scopes) != 1:
        raise ValueError("synthetic and live study candidates cannot be linked")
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
            origins.setdefault(key, []).append({"study": study_id, "revision": revision, "record": source_id})
    duplicates = [
        {"source_key": key, "members": members, "status": "MATCHING_URL_NOT_INDEPENDENT_CORROBORATION"}
        for key, members in sorted(origins.items())
        if len({member["study"] for member in members}) > 1
    ]
    links = []
    for row in program["candidate_links"]:
        active = all(
            current.get(row[side]["study"], {}).get("revision") == row[side]["revision"]
            for side in ("source", "target")
        )
        links.append({**row, "revision_status": "CURRENT" if active else "STALE"})
    return {"schema_version": VERSION, "studies": current, "candidate_links": links,
            "shared_source_candidates": duplicates,
            "interpretation": "STRUCTURAL_INDEX_ONLY; NO CROSS_STUDY EVIDENCE PROMOTION"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path, help="private program index JSON, outside study workspaces")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("init")
    importer = sub.add_parser("import")
    importer.add_argument("study_id")
    importer.add_argument("workspace", type=Path)
    importer.add_argument("--expected")
    linker = sub.add_parser("link")
    linker.add_argument("relation", choices=RELATIONS)
    linker.add_argument("source", nargs=3, metavar="FROM")
    linker.add_argument("target", nargs=3, metavar="TO")
    sub.add_parser("view")
    args = parser.parse_args()
    try:
        path = args.program.absolute()
        if path.is_symlink():
            raise ValueError("program index cannot be a symbolic link")
        path = path.resolve()
        if args.action == "view":
            print(json.dumps(view(load_program(path)), indent=2, ensure_ascii=False))
            return 0
        if args.action == "import":
            workspace = args.workspace.resolve()
            if path.is_relative_to(workspace):
                raise ValueError("program index must be outside the study workspace")
        with locked(path):
            if args.action == "init":
                if path.exists():
                    raise ValueError("program already exists")
                value = new_program()
                result = {"status": "INITIALIZED"}
            else:
                value = load_program(path)
                if args.action == "import":
                    result = {"revision": import_study(value, args.study_id, workspace, args.expected)}
                else:
                    result = {"candidate_link": add_link(value, args.relation, args.source, args.target)}
            write_program(path, value)
        print(json.dumps(result))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
