"""Validate the planning inputs of the opt-in synthetic AOI controller."""

import hashlib
import json
from pathlib import Path

from aoi_flow import sample_information_value
from orchestration_integrity import load_yaml_unique, validate_execution_graph


EVIDENCE_CLASS = "SYNTHETIC_DEVELOPMENT"
MAX_TASKS = 12
CONTRACT = Path(__file__).resolve().parents[1] / "contracts" / "planning-integrity.yaml"


def snapshot_digest(value):
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def read_fixture(path):
    def unique_fields(items):
        fields = {}
        for name, value in items:
            if name in fields:
                raise ValueError(f"duplicate fixture field: {name}")
            fields[name] = value
        return fields

    with Path(path).open(encoding="utf-8") as source:
        return json.load(source, object_pairs_hook=unique_fields)


def mapping(value, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object")
    return value


def text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a nonempty string")
    return value


def strings(value, label):
    if not isinstance(value, list):
        raise ValueError(f"{label} must be a list of strings")
    return [text(item, label) for item in value]


def integer(value, label, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label} must be an integer >= {minimum}")
    return value


def accepted_intents(package):
    model = mapping(package.get("product_intent"), "compiled Product Intent")
    accepted, seen = set(), set()
    for collection in ("planning_records", "extension_records"):
        records = model.get(collection, [])
        if not isinstance(records, list):
            raise ValueError(f"{collection} must be a list")
        for record in records:
            uid = text(mapping(record, collection).get("uid"), "intent UID")
            if uid in seen:
                raise ValueError(f"duplicate intent UID: {uid}")
            seen.add(uid)
            if record.get("status") == "accepted":
                accepted.add(uid)
    return accepted


def project_research(research):
    if research is None:
        return None
    research = mapping(research, "research evidence")
    manifest = mapping(research.get("manifest"), "research manifest")
    decision = mapping(research.get("decision"), "research decision")
    mode = text(manifest.get("mode"), "research mode")
    outcome = text(decision.get("status"), "research decision status")
    if mode == "SCOUT" and outcome not in {"STOP", "INVESTIGATE", "ESCALATE"}:
        raise ValueError("SCOUT evidence cannot propose this research outcome")
    return {
        "source": "Lead User Research",
        "source_revision": text(research.get("source_revision"), "research source revision"),
        "study_id": text(manifest.get("study_id"), "research study ID"),
        "mode": mode,
        "study_status": text(manifest.get("study_status"), "research study status"),
        "execution_level": text(manifest.get("study_execution_level"), "research execution level"),
        "deterministic_validation": text(manifest.get("deterministic_validation"), "research validation"),
        "human_review": text(manifest.get("human_review"), "research human review"),
        "interpretive_status": text(manifest.get("interpretive_status"), "research interpretation"),
        "recommendation_status": outcome,
        "recommendation": text(decision.get("recommendation"), "research recommendation"),
        "finding_refs": strings(decision.get("decisive_finding_refs", []), "finding refs"),
        "contradictions": strings(decision.get("contradictions", []), "contradictions"),
        "critical_uncertainties": strings(decision.get("critical_uncertainties", []), "critical uncertainties"),
        "limitations": strings(decision.get("what_evidence_does_not_support", []), "research limitations"),
        "permission": "ADVISORY_ONLY",
    }


def information_advice(study):
    if study is None:
        return None
    study = mapping(study, "information study")
    gross = sample_information_value(study.get("prior"), study.get("likelihood"), study.get("payoffs"))
    cash = integer(study.get("cash"), "information cost")
    delay = integer(study.get("delay_cost"), "information delay cost")
    net = gross - cash - delay
    return {
        "source": text(study.get("source"), "information inputs source"),
        "gross_value_dollars": str(gross), "net_value_dollars": str(net),
        "recommendation": "INVESTIGATE" if net > 0 else "RETAIN_CURRENT_EVIDENCE",
        "permission": "ADVISORY_ONLY",
    }


class Fixture:
    """Read-only view over a bounded synthetic project with one selected scope."""

    def __init__(self, value, strategic_evidence=None):
        value = mapping(value, "fixture")
        if value.get("evidence_class") != EVIDENCE_CLASS or type(value.get("version")) is not int or value["version"] != 1:
            raise ValueError("controller accepts version 1 synthetic development fixtures only")
        self.strategic_evidence = strategic_evidence or {}
        self.digest = snapshot_digest({"fixture": value, "strategic_evidence": self.strategic_evidence})
        self.revision = text(value.get("revision"), "fixture revision")
        self.graph = mapping(value.get("graph"), "derived execution graph")
        if type(self.graph.get("version")) is not int or self.graph["version"] != 1:
            raise ValueError("unsupported execution graph version")
        errors = validate_execution_graph(self.graph, load_yaml_unique(CONTRACT))
        if errors:
            raise ValueError("; ".join(errors))
        authority = mapping(self.graph.get("authority"), "graph authority")
        if any(authority.get(field) is not True for field in (
            "graph_is_derived", "graph_may_not_change_scope", "graph_may_not_create_product_truth",
        )):
            raise ValueError("fixture requires a derived graph with read-only planning authority")
        if self.graph["execution_policy"] != {
            "max_active_groups": 1, "require_human_activation": True, "parallel_execution": "explicit_only",
        }:
            raise ValueError("fixture graph must preserve one explicitly activated group")
        self.project = text(mapping(self.graph.get("project"), "graph project").get("id"), "project ID")
        nodes = self.graph["nodes"]
        if not 1 <= len(nodes) <= MAX_TASKS or any(self.graph["runtime_state"].values()):
            raise ValueError(f"fixture requires 1–{MAX_TASKS} nodes and empty canonical runtime state")
        if any(node.get("state", "planned") != "planned" for node in nodes.values()):
            raise ValueError("fixture may simulate only planned graph nodes")
        self.tasks = mapping(value.get("tasks"), "synthetic tasks")
        if self.tasks.keys() != nodes.keys():
            raise ValueError("synthetic tasks must cover exactly the graph nodes")
        self.dependencies = {key: tuple(node.get("depends_on", [])) for key, node in nodes.items()}
        self.interfaces = mapping(value.get("interfaces", {}), "interfaces")
        for interface_id, interface in self.interfaces.items():
            text(interface_id, "interface ID")
            text(mapping(interface, interface_id).get("owner"), "interface owner")
            text(interface.get("revision"), "interface revision")
            if interface.get("stability") not in {"stable", "changing"}:
                raise ValueError("each interface needs an explicit stability")
        self.knowledge_complete = value.get("dependency_inventory_complete")
        if type(self.knowledge_complete) is not bool:
            raise ValueError("fixture must declare whether its dependency inventory is complete")
        package = mapping(value.get("planning_package"), "PlanningPackage")
        self.planning_package_digest = snapshot_digest(package)
        intents = accepted_intents(package)
        for key, task in self.tasks.items():
            mapping(task, key)
            text(task.get("owner"), "task owner")
            for field in ("work_hours", "review_hours", "cash", "delay_rate"):
                integer(task.get(field), f"{key}.{field}", int(field.endswith("hours")))
            refs = strings(task.get("intent_refs"), f"{key}.intent_refs")
            if not refs or set(refs) - intents:
                raise ValueError(f"{key} must reference accepted fixture intent")
            for field in ("reads", "writes"):
                if set(strings(task.get(field), f"{key}.{field}")) - self.interfaces.keys():
                    raise ValueError(f"{key} reads or writes an undeclared interface")
            if task.get("check") not in {"pass", "fail"}:
                raise ValueError(f"{key} must declare a synthetic check result")
        self.budget = mapping(value.get("budget"), "budget")
        for field in ("workers", "wip", "elapsed_hours", "cash"):
            integer(self.budget.get(field), f"budget.{field}", int(field in {"workers", "wip"}))
        coordination = mapping(value.get("coordination"), "coordination")
        self.coordination_hours = integer(coordination.get("hours"), "coordination hours")
        self.coordination_cash = integer(coordination.get("cash"), "coordination cash")
        self.changes = value.get("interface_changes", [])
        if not isinstance(self.changes, list):
            raise ValueError("interface_changes must be a list")
        # Each interface has an ordered history. Later milestones must strictly
        # include earlier ones so that simultaneous/ambiguous revisions cannot
        # be resolved by arbitrary fixture ordering. A repeated revision is
        # invalid even if the interface's declared stability has changed.
        histories = {
            key: (set(), {data["revision"]}) for key, data in self.interfaces.items()
        }
        for change in self.changes:
            mapping(change, "interface change")
            key = text(change.get("interface"), "changed interface")
            revision = text(change.get("revision"), "changed revision")
            after = set(strings(change.get("after_verified"), "interface change milestone"))
            if not after or after - self.tasks.keys():
                raise ValueError("interface change must name a verified-task milestone")
            if key not in histories:
                raise ValueError("interface change must name a known interface")
            previous, revisions = histories[key]
            if revision in revisions:
                raise ValueError("each interface change needs one fresh revision")
            if not previous < after:
                raise ValueError("successive interface change milestones must strictly include previous milestones")
            if change.get("stability", "changing") not in {"stable", "changing"}:
                raise ValueError("each interface change needs explicit valid stability")
            histories[key] = (after, revisions | {revision})
        self.research = project_research(value.get("research"))
        self.information = information_advice(value.get("information_study"))

    def changing_interfaces(self, verified):
        """Project the latest applicable synthetic interface revision and stability."""
        changed = {}
        stability = {key: data["stability"] for key, data in self.interfaces.items()}
        for event in self.changes:
            if verified.issuperset(event["after_verified"]):
                key = event["interface"]
                changed[key] = event["revision"]
                stability[key] = event.get("stability", "changing")
        return changed, {key for key, status in stability.items() if status == "changing"}

    def used_interfaces(self, key):
        task = self.tasks[key]
        return set(task["reads"]) | set(task["writes"])

    def may_overlap(self, left, right, changing):
        a, b = self.tasks[left], self.tasks[right]
        if a["owner"] == b["owner"]:
            return False
        shared = self.used_interfaces(left) & self.used_interfaces(right)
        return not (shared & changing or shared & (set(a["writes"]) | set(b["writes"])))
