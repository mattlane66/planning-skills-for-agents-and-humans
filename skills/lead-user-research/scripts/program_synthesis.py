"""Revision-bound candidate discovery and structured cross-study review."""

from collections import defaultdict
from datetime import date

from program_store import OBSERVED_BASES, RELATIONS, STUDY_ID, a_time, endpoint, resolve, revision_status
from quantitative_methods import semantic_neighbors, ward
from study_fingerprint import canonical_digest

ENTITY_KINDS = {"Solution", "Constraint", "Enabler", "Analogous domain", "Candidate opportunity"}
ABSTRACTION_KINDS = {"Trend", "Need", "Solution principle", "Candidate opportunity"}
DECISIONS = {"CONTINUE", "REDIRECT", "REVISIT", "EXPAND", "PAUSE", "TERMINATE"}
CLAIM_FIELDS = ("claim", "mechanism", "rival_explanations", "boundary_conditions",
                "transferability", "prediction", "falsification_test")
SCOPE_FIELDS = ("population", "construct", "context", "window_start", "window_end")


def text(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 4000:
        raise ValueError("review fields require 1–4000 characters of program-owned text")
    return value.strip()


def count(value, low=0, high=10000):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"expected integer between {low} and {high}")
    return value


def slug(value):
    if not isinstance(value, str) or not STUDY_ID.fullmatch(value):
        raise ValueError("expected a non-identifying lowercase ID")
    return value


def flags(value):
    if type(value) is not bool:
        raise ValueError("expected explicit true or false")
    return value


def scope(value):
    if not isinstance(value, dict) or set(value) != set(SCOPE_FIELDS):
        raise ValueError("declare population, construct, context and the observation window")
    clean = {key: text(value[key]) for key in SCOPE_FIELDS}
    for key in ("window_start", "window_end"):
        clean[key] = date.fromisoformat(clean[key]).isoformat()
    if clean["window_start"] > clean["window_end"]:
        raise ValueError("observation window has reversed bounds")
    return clean


def set_contract(program, packet):
    budget = packet["budget"]
    if set(budget) != {"source_opens", "branches", "rounds"}:
        raise ValueError("declare local source, branch and round caps")
    stop_at = a_time(packet["stop_at"]).isoformat()
    contract = {
        "program_id": slug(packet["program_id"]),
        "objective": text(packet["objective"]),
        "decision_context": text(packet["decision_context"]),
        "scope": scope(packet["scope"]),
        "budget": {key: count(value, 1, 200) for key, value in budget.items()},
        "stop_at": stop_at,
        "stop_condition": text(packet["stop_condition"]),
        "permissions": {"local_replay": flags(packet["local_replay"]),
                        "external_providers": False, "unattended": False},
    }
    if program["contract"] is not None and program["contract"] != contract:
        raise ValueError("program contract is immutable; start a new program to change its decision or budget")
    program["contract"] = contract
    return canonical_digest(contract)


def require_contract(program):
    if program["contract"] is None:
        raise ValueError("configure the program before running synthesis or investigations")
    return program["contract"]


def save_entry(program, kind, body):
    entry = {"kind": kind, "data": body}
    identifier = canonical_digest(entry)
    program["entries"].setdefault(identifier, entry)
    return identifier


def entry_by_id(program, identifier, kind):
    entry = program["entries"].get(identifier)
    if entry is None or entry["kind"] != kind:
        raise ValueError(f"unknown {kind.lower()} entry")
    return entry["data"]


def current_ref(program, ref):
    resolve(program, ref)
    return endpoint(program, ref["study"], ref["revision"], ref["record"])


def ref_key(ref):
    return ref["study"], ref["revision"], ref["record"]


def refs(program, items):
    if not isinstance(items, list):
        raise ValueError("provide a list of revision-bound records")
    ends = [current_ref(program, item) for item in items]
    unique = {ref_key(end): end for end in ends}
    return [unique[key] for key in sorted(unique)]


def one_scope(program, items):
    scopes = {resolve(program, ref)[0]["scope"] for ref in items}
    if len(scopes) != 1:
        raise ValueError("program assertion must pin one fixture scope")
    return scopes.pop()


def proposed_entity(program, packet):
    require_contract(program)
    kind = packet["kind"]
    if kind not in ENTITY_KINDS:
        raise ValueError("unsupported program entity kind")
    bases = refs(program, packet["bases"])
    return save_entry(program, "ENTITY", {
        "kind": kind, "label": text(packet["label"]), "description": text(packet["description"]),
        "basis_refs": bases, "scope": scope(packet["scope"]),
        "fixture_scope": one_scope(program, bases), "status": "PROVISIONAL",
    })


def confirmed_shared_origin(program, packet):
    require_contract(program)
    sources = refs(program, packet["sources"])
    if len(sources) < 2 or any(resolve(program, end)[1]["kind"] != "Source" for end in sources):
        raise ValueError("shared origin review requires at least two distinct source records")
    basis = refs(program, packet["basis_refs"])
    if not basis or any(resolve(program, end)[1]["kind"] != "Evidence" for end in basis):
        raise ValueError("shared origin review needs traceable atomic observations")
    if packet["basis"] not in {"DERIVATIVE", "COMMON_PRIMARY", "SAME_ORIGIN"}:
        raise ValueError("state how the sources share an underlying origin")
    return save_entry(program, "ORIGIN", {"sources": sources, "basis_refs": basis,
                      "basis": packet["basis"], "reason": text(packet["reason"]),
                      "review_receipt": text(packet["review_receipt"]),
                      "fixture_scope": one_scope(program, sources + basis)})


def origin_groups(program, atoms):
    """Report known dependence components. Singletons have unresolved independence."""
    source_keys = {}
    groups = []
    reviewed_links = defaultdict(set)
    for item in program["entries"].values():
        if item["kind"] == "ORIGIN" and entry_status(program, item) == "CURRENT":
            anchor, *others = map(ref_key, item["data"]["sources"])
            for other in others:
                reviewed_links[anchor].add(other)
                reviewed_links[other].add(anchor)
    reviewed_components = {}
    for anchor in reviewed_links:
        pending = [anchor]
        while pending:
            key = pending.pop()
            if key not in reviewed_components:
                reviewed_components[key] = anchor
                pending.extend(reviewed_links[key])
    urls = defaultdict(set)
    for ref, (_body, record) in atoms:
        sources = set(record["refs"].get("source_id", []))
        for source in sources:
            end = {**ref, "record": source}
            key = ref_key(end)
            source_keys.setdefault(ref_key(ref), set()).add(key)
            public_key = resolve(program, end)[0]["source_keys"].get(source)
            if public_key:
                urls[public_key].add(key)
    url_keys = {key: url for url, keys in urls.items() for key in keys}
    for atom, _ in atoms:
        keys = source_keys.get(ref_key(atom), set())
        labels = {("source", key) for key in keys}
        labels |= {("public_url_candidate", url_keys[key]) for key in keys if key in url_keys}
        labels |= {("reviewed_origin", reviewed_components[key]) for key in keys if key in reviewed_components}
        members = [atom]
        remaining = []
        # Existing groups are disjoint by label. The new row may bridge groups.
        for other, group in groups:
            if labels & other:
                labels.update(other)
                members.extend(group)
            else:
                remaining.append((other, group))
        remaining.append((labels, members))
        groups = remaining
    return [{"members": sorted(group, key=ref_key),
             "dependence": "SHARED_OR_POSSIBLY_DERIVATIVE" if len(group) > 1 else "INDEPENDENCE_UNRESOLVED"}
            for _, group in groups]


def discover(program, packet):
    """Search and cluster review-coded comparable records. Results are candidate links."""
    require_contract(program)
    items = packet["rows"]
    if not isinstance(items, list) or not 2 <= len(items) <= 64:
        raise ValueError("select 2–64 coded, revision-bound records")
    dimensions = [text(value) for value in packet["features"]]
    if not 1 <= len(dimensions) <= 64 or len(set(dimensions)) != len(dimensions):
        raise ValueError("declare 1–64 unique coding dimensions")
    rows, metadata = [], {}
    for item in items:
        ref = current_ref(program, item["ref"])
        _, node = resolve(program, ref)
        if node["kind"] not in ABSTRACTION_KINDS:
            raise ValueError("cluster trends, needs or solution principles")
        key = "/".join(ref_key(ref))
        if key in metadata or len(item["vector"]) != len(dimensions):
            raise ValueError("use unique rows with one value per coding dimension")
        metadata[key] = {"ref": ref, "kind": node["kind"], "scope": scope(item["scope"])}
        rows.append({"id": key, "vector": item["vector"]})
    fixture = one_scope(program, [row["ref"] for row in metadata.values()])
    strata = defaultdict(list)
    for row in rows:
        meta = metadata[row["id"]]
        strata[(meta["kind"], canonical_digest(meta["scope"]))].append(row)
    results, omitted = [], []
    for group in strata.values():
        group.sort(key=lambda row: row["id"])
        if len(group) == 1:
            omitted.append({"row": group[0]["id"], "reason": "NO_COMPARABLE_ROWS"})
            continue
        tree = ward(group)
        try:
            neighbors = semantic_neighbors(group, min(len(group) - 1, 3))
        except ValueError as exc:
            if not any(all(value == 0 for value in row["vector"]) for row in group):
                raise
            neighbors = {"omitted": str(exc)}
        results.append({"scope": metadata[group[0]["id"]]["scope"], "kind": metadata[group[0]["id"]]["kind"],
                        "tree": tree, "neighbors": neighbors})
    return save_entry(program, "DISCOVERY", {
        "fixture_scope": fixture, "status": "DISCOVERY_ONLY", "features": dimensions,
        "coding_provenance": text(packet["coding_provenance"]),
        "rows": [{**row, **metadata[row["id"]]} for row in sorted(rows, key=lambda row: row["id"])],
        "results": results, "omitted": omitted,
        "methods": ["quantitative_methods.ward", "quantitative_methods.semantic_neighbors"],
    })


def review_hypothesis(program, packet):
    """Keep abstraction, evidence assessment and human review separate from clustering."""
    require_contract(program)
    components = refs(program, packet["components"])
    if len({end["study"] for end in components}) < 2:
        raise ValueError("a higher-order hypothesis needs components from two studies")
    kind = packet["kind"]
    if kind not in ABSTRACTION_KINDS:
        raise ValueError("unsupported abstraction kind")
    if any(resolve(program, ref)[1]["kind"] not in ABSTRACTION_KINDS for ref in components):
        raise ValueError("hypothesis components must be trends, needs or solution principles")
    submitted_scope = scope(packet["scope"])
    discovery = packet.get("discovery")
    if discovery is not None:
        data = entry_by_id(program, discovery, "DISCOVERY")
        if entry_status(program, program["entries"][discovery]) != "CURRENT":
            raise ValueError("candidate discovery has stale or withdrawn inputs")
        compatible = {ref_key(row["ref"]) for row in data["rows"] if row["scope"] == submitted_scope}
        if not {ref_key(ref) for ref in components} <= compatible:
            raise ValueError("components cross incompatible coding scopes")
    fixture = one_scope(program, components)
    seen = set()
    observations = []
    for judgment in packet["observations"]:
        ref = current_ref(program, judgment["ref"])
        body, node = resolve(program, ref)
        stance = judgment["stance"]
        if stance not in {"SUPPORTS", "CONTRADICTS", "CONTEXT"} or ref_key(ref) in seen:
            raise ValueError("record exactly one reviewed role per observation")
        seen.add(ref_key(ref))
        if body["scope"] != fixture or node["kind"] != "Evidence":
            raise ValueError("hypothesis evidence must use atomic observations in the same fixture scope")
        metadata = body.get("observations", {}).get(ref["record"], {})
        if stance != "CONTEXT" and fixture == "LIVE_STUDY" and (
            body.get("evidence_gate") != "FROZEN_VALIDATED"
            or metadata.get("basis") not in OBSERVED_BASES
            or metadata.get("claim_eligible") is not True
            or not node["refs"].get("source_id")
        ):
            raise ValueError("live support and contradiction need a frozen, validated, source-bound observation")
        if stance == "SUPPORTS" and scope(judgment["scope"]) != submitted_scope:
            raise ValueError("support cannot silently widen population, construct, context or time window")
        observations.append({"ref": ref, "stance": stance, "scope": scope(judgment["scope"]),
                             "reason": text(judgment["reason"])})
    observations.sort(key=lambda row: (row["stance"], ref_key(row["ref"])))
    support = [item["ref"] for item in observations if item["stance"] == "SUPPORTS"]
    opposition = [item["ref"] for item in observations if item["stance"] == "CONTRADICTS"]
    disposition = packet["assessment"]
    if disposition not in {"PROVISIONAL", "WEAKENED", "REJECTED", "UNTESTABLE"}:
        raise ValueError("invalid hypothesis assessment")
    review = packet.get("review_receipt")
    if any(row["stance"] != "CONTEXT" for row in observations) and not review:
        raise ValueError("mapped support and counterevidence require a review receipt")
    if disposition in {"WEAKENED", "REJECTED"} and not opposition:
        raise ValueError("weakening or rejecting a hypothesis needs opposition and a review receipt")
    supersedes = packet.get("supersedes")
    if supersedes is not None:
        previous = entry_by_id(program, supersedes, "HYPOTHESIS")
        if previous["kind"] != kind or previous["fixture_scope"] != fixture:
            raise ValueError("hypothesis reassessment changes kind or fixture scope")
    content = {field: text(packet[field]) for field in CLAIM_FIELDS}
    submitted = {
        **content, "kind": kind, "components": components, "scope": submitted_scope,
        "fixture_scope": fixture, "observations": observations, "discovery": discovery,
        "supersedes": supersedes, "support_assessment": "RECORDED" if support else "UNSUPPORTED",
        "counterexample_search": text(packet["counterexample_search"]),
        "opposition_assessment": "RECORDED" if opposition else "UNRESOLVED",
        "assessment": disposition, "review_receipt": text(review) if review is not None else None,
    }
    if supersedes is not None and any(
        item["kind"] == "HYPOTHESIS" and item["data"]["supersedes"] == supersedes and item["data"] != submitted
        for item in program["entries"].values()
    ):
        raise ValueError("hypothesis revision already superseded")
    return save_entry(program, "HYPOTHESIS", submitted)


def entry_refs(entry):
    kind, body = entry["kind"], entry["data"]
    if kind == "DISCOVERY":
        return [row["ref"] for row in body["rows"]]
    if kind == "HYPOTHESIS":
        return body["components"] + [row["ref"] for row in body["observations"]]
    if kind == "ORIGIN":
        return body["sources"] + body["basis_refs"]
    if kind == "ENTITY":
        return body["basis_refs"]
    if kind == "INVESTIGATION":
        return body["basis_refs"]
    if kind == "PROPOSALS":
        return [ref for proposal in body["proposals"] for ref in proposal["basis_refs"]]
    if kind == "RELATION":
        return [side["record"] for side in (body["source"], body["target"]) if "record" in side]
    raise ValueError("unknown history entry kind")


def entry_status(program, entry, seen=None):
    seen = set() if seen is None else seen
    status = {revision_status(program, ref) for ref in entry_refs(entry)}
    kind, body = entry["kind"], entry["data"]
    parents = ([side["entry"] for side in (body["source"], body["target"]) if "entry" in side]
               if kind == "RELATION" else [body["discovery"]] if kind == "HYPOTHESIS" and body["discovery"] else [])
    for parent in parents:
        if parent in seen:
            raise ValueError("cyclic program dependency")
        status.add(entry_status(program, program["entries"][parent], seen | {parent}))
    if "INVALIDATED" in status:
        return "INVALIDATED"
    if "STALE" in status:
        return "STALE"
    return "CURRENT"


def proposed_relation(program, packet):
    require_contract(program)
    relation = packet["relation"]
    if relation not in RELATIONS or relation in {"SUPPORTS", "CONTRADICTS", "SHARES_ORIGIN_WITH"}:
        raise ValueError("use hypothesis review or origin review for evidential relations")
    pair = []
    for side in ("source", "target"):
        node = packet[side]
        if set(node) == {"record"}:
            end = current_ref(program, node["record"])
            pair.append(({"record": end}, resolve(program, end)[0]["scope"]))
        elif set(node) == {"entry"}:
            item = program["entries"].get(node["entry"])
            if item is None or item["kind"] not in {"ENTITY", "HYPOTHESIS"} or entry_status(program, item) != "CURRENT":
                raise ValueError("semantic relation depends on a current entity or hypothesis")
            pair.append((node, item["data"]["fixture_scope"]))
        else:
            raise ValueError("relation endpoint must be a study record or program entity")
    (a, a_scope), (b, b_scope) = pair
    if a == b or a_scope != b_scope:
        raise ValueError("semantic relation requires distinct endpoints in the same fixture scope")
    return save_entry(program, "RELATION", {"relation": relation, "source": a, "target": b,
                       "reason": text(packet["reason"]), "status": "UNREVIEWED_CANDIDATE"})
