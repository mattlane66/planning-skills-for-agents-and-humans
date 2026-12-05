#!/usr/bin/env python3
"""Convert canonical Planning Skills Markdown into editable Shaping Board JSON.

Read-only adapter: never modifies a planning artifact or promotes its authority.
Missing candidate breadboards remain empty/placeholder, not invented mechanisms.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from planning_publisher_contract import discover, parse_frame, parse_shaping, parse_breadboard, first_table, section, ContractError


def value(row, *names):
    return next((str(row[key]).strip() for key in names if row.get(key)), "")


def refs(text):
    return re.findall(r"\b(?:P|U|N|S)\d+(?:\.\d+)?\b", text or "")


def directional_refs(text):
    """Interpret the explicit return direction relative to the table row.

    A comma-separated continuation inherits the most recent arrow. An
    unmarked return uses the historical outward convention.
    """
    direction = "out"
    for token in re.findall(r"←|→|<-|->|\b(?:P|U|N|S)\d+(?:\.\d+)?\b", text or ""):
        if token in ("←", "<-"):
            direction = "in"
        elif token in ("→", "->"):
            direction = "out"
        else:
            yield direction, token


def selected_realization(path, shape, requirements):
    """Read explicit selected-design lineage; never infer missing node mappings."""
    bb, text = parse_breadboard(path)
    if bb["mode"] != "selected-design":
        return {}
    rows = first_table(section(text, r"Requirement realization map(?:\s*—\s*selected-design mode)?"))
    known_nodes = {value(row, "ID") for key in ("places", "ui", "non_ui", "stores") for row in bb[key]}
    known_parts = {value(row, "Part") for row in shape["parts"]}
    known_requirements = {value(row, "ID") for row in requirements}
    mapped, seen = {}, set()
    for row in rows:
        rid = value(row, "Req")
        if rid not in known_requirements or rid in seen:
            raise SystemExit(f"Shaping Board import: invalid or duplicate realization requirement {rid}")
        seen.add(rid)
        if value(row, "Embedded?") != "✅":
            continue
        parts = re.findall(r"\b[A-Z][A-Z0-9_-]*\d+(?:\.\d+)?\b", value(row, "Selected shape part(s)"))
        nodes = refs(value(row, "Breadboard IDs"))
        if not parts or not nodes or set(parts) - known_parts or set(nodes) - known_nodes:
            raise SystemExit(f"Shaping Board import: invalid realization references for {rid}")
        mapped[rid] = (list(dict.fromkeys(parts)), list(dict.fromkeys(nodes)))
    return mapped


def candidate_diagram(path):
    """Project existing source tables into an inspection diagram, retaining IDs."""
    bb, _ = parse_breadboard(path)
    nodes, edges, seen = [], set(), set()
    def put(ident, kind, title, detail, system):
        if not ident or ident in seen:
            return
        seen.add(ident)
        def safe(x):
            return str(x or "").replace("|", "/").replace("\n", " ").strip()
        nodes.append(f"{ident} | {kind} | {safe(title) or ident} | {safe(detail)} | {safe(system)}")

    for place in bb["places"]:
        put(value(place, "ID"), "place", value(place, "Place"), value(place, "Description"), "Existing planning")
    for ui in bb["ui"]:
        put(value(ui, "ID"), "action", value(ui, "Affordance"), value(ui, "Control"), "UI")
        p = value(ui, "Place")
        if p and p != "—":
            edges.add((p, value(ui, "ID"), "contains"))
    for non in bb["non_ui"]:
        put(value(non, "ID"), "action", value(non, "Affordance"), value(non, "Control"), "System")
    for store in bb["stores"]:
        put(value(store, "ID"), "store", value(store, "Store"), value(store, "Description"), "State")

    for row in [*bb["ui"], *bb["non_ui"]]:
        src = value(row, "ID")
        for target in refs(value(row, "Wires Out")):
            if src in seen and target in seen:
                edges.add((src, target, ""))
        for direction, target in directional_refs(value(row, "Returns To")):
            if src in seen and target in seen:
                edges.add((target, src, "return") if direction == "in" else (src, target, "return"))
    # Behavior traces describe paths through canonical wires. They do not
    # create new wires (a list of parallel IDs is not a sequential path).
    lines = nodes + [f"{a} -> {b}" + (f" : {label}" if label else "")
                     for a, b, label in sorted(edges)]
    return "\n".join(lines), bb


def build(directory):
    directory = Path(directory).resolve()
    try:
        frame, _ = parse_frame(discover(directory, "frame"))
        shaping, _ = parse_shaping(discover(directory, "shaping"))
    except ContractError as exc:
        raise SystemExit(f"Shaping Board import: {exc}") from exc

    shapes = list(shaping["shapes"])
    if not any(s["id"] != "CURRENT" for s in shapes):
        raise SystemExit("Shaping Board import: shaping.md has no candidate shapes")
    if len([s for s in shapes if s["id"] != "CURRENT"]) > 10:
        raise SystemExit("Shaping Board supports at most 10 candidates")
    if any(not re.fullmatch(r"(?:CURRENT|[A-J])", s["id"]) for s in shapes):
        raise SystemExit("Candidate shape IDs must be A through J for the current board")

    existing = []
    for path in directory.glob("*.md"):
        if "breadboard" not in path.name.lower() or "reflection" in path.name.lower():
            continue
        try:
            bb, _ = parse_breadboard(path)
        except (ValueError, OSError):
            continue
        if bb["mode"] in ("current-state", "candidate-shape", "selected-design"):
            existing.append((path, bb))
    options = []
    candidate_source = {}
    for s in shapes:
        if s["id"] == "CURRENT":
            current = [p for p, bb in existing if bb["mode"] == "current-state"]
            if current:
                candidate_source["CURRENT"] = current[0]
        for path, bb in existing:
            name = path.stem
            if (s["id"] != "CURRENT" and re.search(r"(?:candidate[-_]?|breadboard[-_]?)(%s)(?:[-_]|$)" % s["id"], name, re.I)):
                candidate_source[s["id"]] = path
                break
        if s["id"] == shaping["selected_shape"] and s["id"] not in candidate_source:
            selected = [p for p, bb in existing if bb["mode"] == "selected-design"]
            if selected:
                candidate_source[s["id"]] = selected[0]
        dsl = candidate_diagram(candidate_source[s["id"]])[0] if s["id"] in candidate_source else ""
        options.append(dict(id=s["id"], title=s["name"], baseline=s["id"]=="CURRENT", promise="", risk="",
                            cuts="", placeholder=not bool(dsl), dsl=dsl))
    required = shaping["requirements"]
    selected_id = shaping["selected_shape"]
    selected_shape = next((s for s in shapes if s["id"] == selected_id), None)
    realization = (
        selected_realization(candidate_source[selected_id], selected_shape, required)
        if selected_shape and selected_id in candidate_source else {}
    )
    fit_map = {row.get("Req", ""): row for row in shaping["fit"]}
    requirements = []
    reverse = shaping.get("reverse_fit", [])
    for i, row in enumerate(required):
        rid = value(row, "ID") or f"R{i+1}"
        values = []
        for opt in options:
            mark = fit_map.get(rid, {}).get(opt["id"], "")
            values.append("y" if "✅" in mark else "n" if "❌" in mark else "u")
        part_refs = {}
        for opt in options:
            refs_for_candidate = []
            for rf in reverse:
                served = set(re.findall(r"\bR\d+(?:\.\d+)?\b", value(rf, "Requirement served", "Requirement(s) served")))
                part = value(rf, "Shape part", "Part").split(" ", 1)[0]
                if rid in served and part.startswith(opt["id"]) and (opt["id"] != "CURRENT" or part.startswith("CURRENT")):
                    refs_for_candidate.append(part)
            if refs_for_candidate:
                part_refs[opt["id"]] = list(dict.fromkeys(refs_for_candidate))
        node_refs = [""] * len(options)
        if rid in realization:
            parts, nodes = realization[rid]
            selected_index = next(j for j, opt in enumerate(options) if opt["id"] == selected_id)
            part_refs[selected_id] = parts
            node_refs[selected_index] = " ".join(nodes)
        requirements.append(dict(id=rid, text=value(row, "Requirement"),
            status=value(row, "Status") or "Undecided",
            auth=value(row, "Authority") or "Working",
            src=value(row, "Origin"), why=value(row, "Notes"),
            chk=value(row, "Evidence refs"), part_refs=part_refs, star=False, f="".join(values),
            l=node_refs))
    appetite = shaping["appetite"]
    selected = shaping["selected_shape"] or None
    frame_status = str(frame["meta"].get("status", "")).lower()
    return dict(
        schema_version=3,
        name=shaping["title"].replace(" — Shaping", ""),
        problem=frame["problem"], outcome=frame["outcome"],
        appetite=value(appetite, "Time budget"),
        appetiteAuthority=shaping["appetite_authority"] if shaping["appetite_authority"] in ("Unset", "Working", "Accepted") else "Working",
        frameAuthority="Accepted" if frame_status == "accepted" else "Working",
        cut=value(appetite, "Cut line"), slice="", why="; ".join(shaping["decision_rationale"]),
        pick=selected,
        selectionAuthority="Accepted" if selected and shaping["requirements_authority"] == "Accepted" and shaping["appetite_authority"] == "Accepted" else "Working",
        options=options, stories=[], reqs=requirements,
        things=[], slices=[], drift=[], rel=[],
        import_note="Read-only projection of planning Markdown. Re-exported Markdown is a proposal; review changes against existing source files. Missing candidate diagrams and requirement-to-node traces have not been fabricated.",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--planning-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = build(args.planning_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {len(result['options'])} candidate shapes to {args.output}")


if __name__ == "__main__":
    main()
