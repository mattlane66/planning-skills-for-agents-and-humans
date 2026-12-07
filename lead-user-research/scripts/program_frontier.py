"""Render program history in the existing Lead User frontier."""

from collections import defaultdict

from program_store import revision_status, snapshot, view
from program_learning import synthesis, render_synthesis
from program_synthesis import entry_refs, entry_status
from research_frontier import OutwardText, project, render_html
from study_fingerprint import canonical_digest


def anchor(*parts):
    return "program-" + canonical_digest(parts).split(":")[1]


def record_anchor(ref):
    return anchor(ref["study"], ref["revision"], ref["record"])


def printable(value):
    if isinstance(value, dict):
        return " · ".join(f"{key.replace('_', ' ')} {printable(item)}" for key, item in sorted(value.items()))
    if isinstance(value, (tuple, list)):
        return " · ".join(printable(item) for item in value)
    return "Unknown" if value is None else str(value)


def make_node(identifier, heading, kind, fields=None, refs=None, citation=None):
    item = {"id": heading, "anchor": identifier, "heading": heading, "kind": kind,
            "fields": fields or {}, "refs": refs or {}}
    if citation:
        item["citation"] = citation
    return item


def program_data(program, workspaces=(), proposals=None):
    raw = {}
    for study_id, path in workspaces:
        revision, _, state = snapshot(path, include_projection=True)
        if revision not in program["studies"][study_id]["revisions"]:
            raise ValueError("frontier workspace does not match an imported revision")
        raw[(study_id, revision)] = state
    privacy = OutwardText(list(raw.values()))
    current = view(program)
    nodes = []
    summary = make_node(anchor("root"), "Research program", "Program")
    nodes.append(summary)
    contract = program["contract"] or {}
    if contract:
        summary["fields"] = {key: printable(value) for key, value in contract.items()}
    for study_id, study in sorted(program["studies"].items()):
        container = make_node(anchor(study_id), study_id, "Study", {"revisions": len(study["revisions"])})
        nodes.append(container)
        summary["refs"].setdefault("studies", []).append(container["anchor"])
        for revision, body in sorted(study["revisions"].items()):
            current_rev = revision == study["current"]
            visible = {}
            if (study_id, revision) in raw:
                visible = {row["id"]: row for row in project(raw[study_id, revision], privacy, study_id)["records"]}
            revision_anchor = anchor(study_id, revision)
            container["refs"].setdefault("current revision" if current_rev else "history", []).append(revision_anchor)
            info = {"revision": revision, "state": "CURRENT" if current_rev else "HISTORICAL", "scope": body["scope"],
                    "evidence gate": body.get("evidence_gate", "LEGACY_STRUCTURAL_ONLY")}
            revision_node = make_node(revision_anchor, f"{study_id} · {revision[7:19]}", "Study revision", info)
            nodes.append(revision_node)
            for record_id, record in sorted(body["records"].items()):
                ref = {"study": study_id, "revision": revision, "record": record_id}
                ref_anchor = record_anchor(ref)
                revision_node["refs"].setdefault("records", []).append(ref_anchor)
                status = revision_status(program, ref)
                details = {} if status == "INVALIDATED" else visible.get(record_id, {})
                metadata = body.get("observations", {}).get(record_id)
                fields = {"status": status, "study revision": revision, "scope": body["scope"], **details.get("fields", {})}
                if metadata is not None and status != "INVALIDATED":
                    fields.update({key: value for key, value in metadata["clocks"].items() if value})
                    fields["evidence basis"] = metadata["basis"]
                if record_id in body.get("qualified_episodes", []):
                    fields["study qualification"] = "QUALIFIED_IN_STUDY"
                links = {kind: [record_anchor({**ref, "record": target}) for target in targets]
                         for kind, targets in record["refs"].items()}
                nodes.append(make_node(ref_anchor, f"{study_id} · {record_id} · {revision[7:15]}",
                                       record["kind"], fields, links, details.get("citation")))
    for link in current["candidate_links"]:
        status = {"status": link["revision_status"], "review status": link["epistemic_status"],
                  "relationship": link["relation"]}
        nodes.append(make_node(anchor(link["id"]), link["relation"], "Candidate study relationship", status,
                               {"from": [record_anchor(link["source"])], "to": [record_anchor(link["target"])]}))
        summary["refs"].setdefault("candidate study relationships", []).append(anchor(link["id"]))
    for group in current["shared_source_candidates"]:
        target = anchor(group["source_key"])
        nodes.append(make_node(target, "Matching public source", "Shared-origin candidate",
                               {"status": group["status"]}, {"sources": [record_anchor(ref) for ref in group["members"]]}))
        summary["refs"].setdefault("shared-origin candidates", []).append(target)
    superseded = {entry["data"]["supersedes"] for entry in program["entries"].values()
                  if entry["kind"] == "HYPOTHESIS" and entry["data"]["supersedes"]}
    for identifier, entry in sorted(program["entries"].items()):
        item = entry["data"]
        kind = entry["kind"]
        state = entry_status(program, entry)
        refs = {"basis records": [record_anchor(ref) for ref in entry_refs(entry)]}
        if kind == "HYPOTHESIS":
            for judgment in item["observations"]:
                refs.setdefault(judgment["stance"].lower(), []).append(record_anchor(judgment["ref"]))
            if item["supersedes"]:
                refs["supersedes"] = [anchor(item["supersedes"])]
            if item["discovery"]:
                refs["discovery"] = [anchor(item["discovery"])]
        elif kind == "RELATION":
            for side in ("source", "target"):
                end = item[side]
                refs[side] = [anchor(end["entry"]) if "entry" in end else record_anchor(end["record"])]
        elif kind == "INVESTIGATION" and item["previous"]:
            refs["previous investigation"] = [anchor(item["previous"])]
        heading = item.get("claim") or item.get("label") or item.get("relation") or f"{kind.title()} · {identifier[7:19]}"
        fields = {}
        if state != "INVALIDATED":
            fields = {key: printable(value) for key, value in item.items() if key not in {
                "basis_refs", "components", "observations", "source", "target", "supersedes", "discovery",
                "rows", "sources", "previous", "claim", "label",
            }}
        else:
            heading = f"{kind.title()} · {identifier[7:19]}"
        fields["revision status"] = state
        if identifier in superseded:
            fields["lifecycle"] = "SUPERSEDED"
        nodes.append(make_node(anchor(identifier), heading, item.get("kind", kind.title()),
                               fields, refs))
        summary["refs"].setdefault(kind.lower(), []).append(anchor(identifier))
    if proposals:
        for proposal in proposals["proposals"]:
            identifier = anchor("proposal", proposal["id"])
            refs = {"basis records": [record_anchor(ref) for ref in proposal["basis_refs"]]}
            if proposal["hypothesis"]:
                refs["hypothesis"] = [anchor(proposal["hypothesis"])]
            nodes.append(make_node(identifier, proposal["id"], "Proposed investigation",
                                   {key: printable(value) for key, value in proposal.items()
                                    if key not in {"basis_refs", "hypothesis", "id"}}, refs))
            summary["refs"].setdefault("proposed investigations", []).append(identifier)
    backlinks = defaultdict(list)
    for node in nodes:
        for target in set(target for values in node["refs"].values() for target in values):
            backlinks[target].append(node["anchor"])
    for node in nodes:
        if node["anchor"] in backlinks:
            node["refs"]["referenced by"] = backlinks[node["anchor"]]
    return [{
        "id": contract.get("program_id", "program"), "scope": "PROGRAM",
        "decision": {"domain": contract.get("objective", "Research program"),
                     "decision": contract.get("decision_context", "")},
        "decision_result": {}, "study_state": {}, "uncertainty": {},
        "decisive_refs": [summary["anchor"]], "records": nodes,
    }]


def render_program(program, workspaces=(), proposals=None):
    return render_html(program_data(program, workspaces, proposals),
                       program_graphics=render_synthesis(synthesis(program), anchor, record_anchor))
