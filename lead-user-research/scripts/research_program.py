#!/usr/bin/env python3
"""Operate a private research program without changing canonical study records."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from program_frontier import render_program
from program_learning import feedback, synthesis
from program_propagation import monitor, render_monitor
from program_investigation import changes, compare_referral_policies, execute_investigation, investigation_plan, recommend, save_proposals
from program_store import (
    RELATIONS, WITHDRAWAL_REASONS, add_link, import_study, json_document,
    load_program, locked, new_program, snapshot, view, withdraw, write_program,
)
from program_synthesis import (
    confirmed_shared_origin, discover, entry_status, origin_groups, proposed_entity, proposed_relation,
    resolve, review_hypothesis, set_contract,
)
from study_fingerprint import canonical_digest

RECORD_COMMANDS = {
    "configure": set_contract, "entity": proposed_entity, "relate": proposed_relation,
    "origin": confirmed_shared_origin, "cluster": discover, "hypothesis": review_hypothesis,
    "propose": save_proposals,
}
READ_COMMANDS = {"view", "frontier", "changes", "recommend", "preview", "referral-comparison", "propagation", "learning", "interview-feedback"}


def full_view(program):
    data = view(program)
    data["contract"] = program["contract"]
    data["withdrawals"] = program["withdrawals"]
    data["history"] = {study_id: {"import_order": study["sequence"],
                                  "legacy_unordered": sorted(study["revisions"].keys() - set(study["sequence"]))}
                       for study_id, study in program["studies"].items()}
    entries = {}
    for identifier, item in program["entries"].items():
        result = {**item, "revision_status": entry_status(program, item)}
        if item["kind"] == "HYPOTHESIS":
            observations = [row["ref"] for row in item["data"]["observations"]]
            result["origin_groups"] = origin_groups(program, [(ref, resolve(program, ref)) for ref in observations])
        entries[identifier] = result
    data["entries"] = entries
    return data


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
    withdrawal = sub.add_parser("withdraw")
    withdrawal.add_argument("endpoint", nargs=3, metavar="RECORD")
    withdrawal.add_argument("reason", choices=sorted(WITHDRAWAL_REASONS))
    sub.add_parser("view")
    change = sub.add_parser("changes")
    change.add_argument("study")
    change.add_argument("older")
    change.add_argument("newer")
    for action in (*RECORD_COMMANDS, "recommend", "preview", "investigate", "referral-comparison"):
        command = sub.add_parser(action)
        command.add_argument("packet", type=Path)
        if action in {"preview", "investigate"}:
            command.add_argument("capture", type=Path)
        if action == "investigate":
            command.add_argument("--approve", required=True)
    propagation = sub.add_parser("propagation")
    propagation.add_argument("--study", nargs=2, metavar=("ID", "WORKSPACE"), action="append", default=[])
    propagation.add_argument("--revision", nargs=3, metavar=("ID", "REVISION", "WORKSPACE"), action="append", default=[])
    propagation.add_argument("--output", type=Path)
    sub.add_parser("learning", help="Compare current reviewed cross-study judgments and revision changes")
    feedback_cmd = sub.add_parser("interview-feedback", help="Reconcile a reviewed portfolio against a successor study revision")
    feedback_cmd.add_argument("study")
    feedback_cmd.add_argument("previous", type=Path)
    feedback_cmd.add_argument("current", type=Path)
    feedback_cmd.add_argument("packet", type=Path)
    feedback_cmd.add_argument("--output", type=Path, required=True)
    frontier = sub.add_parser("frontier")
    frontier.add_argument("--study", nargs=2, metavar=("ID", "WORKSPACE"), action="append", default=[])
    frontier.add_argument("--proposals", type=Path)
    frontier.add_argument("--output", type=Path)
    args = parser.parse_args()
    action = args.action
    try:
        path = args.program.absolute()
        if path.is_symlink():
            raise ValueError("program index cannot be a symbolic link")
        path = path.resolve()
        if action in READ_COMMANDS:
            result = read_action(load_program(path), args, path)
        else:
            if action == "import":
                workspace = args.workspace.resolve()
                if path.is_relative_to(workspace):
                    raise ValueError("program index must be outside the study workspace")
            with locked(path):
                if action == "init":
                    if path.exists():
                        raise ValueError("program already exists")
                    value, result = new_program(), {"status": "INITIALIZED"}
                else:
                    value = load_program(path)
                    result = write_action(value, args)
                write_program(path, value)
        if result is not None:
            print(json.dumps(result, indent=2, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError) as exc:
        parser.error(str(exc))
    return 0


def read_action(program, args, path):
    action = args.action
    if action == "view":
        return full_view(program)
    if action == "changes":
        return changes(program, args.study, args.older, args.newer)
    if action == "learning":
        return synthesis(program)
    if action == "interview-feedback":
        previous, current, output = args.previous.resolve(), args.current.resolve(), args.output.resolve()
        if output == path or output.is_relative_to(previous) or output.is_relative_to(current):
            raise ValueError("Feedback output must be outside the program file and study workspaces")
        import subprocess
        import sys
        for root in (previous, current):
            check = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_study.py")),
                                    str(root), "--state-only"], capture_output=True, text=True)
            if check.returncode != 0:
                raise ValueError("Both study workspaces must pass state-only validation")
        result = feedback(program, args.study, previous, current, json_document(args.packet))
        fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(result, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.write("\n")
        return {"status": "PRIVATE_FEEDBACK_CREATED", "next_step": result["next_step"]}
    if action == "propagation":
        workspaces = [(identifier, Path(location).resolve()) for identifier, location in args.study]
        historical = [(identifier, revision, Path(location).resolve()) for identifier, revision, location in args.revision]
        report = monitor(program, workspaces, historical)
        if args.output:
            output = args.output.resolve()
            roots = [root for _, root in workspaces] + [root for _, _, root in historical]
            if output == path or any(output.is_relative_to(root) for root in roots):
                raise ValueError("monitor must be outside the program file and study workspaces")
            fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                file.write(render_monitor(report))
            return None
        return report
    if action == "frontier":
        workspaces = [(identifier, Path(location).resolve()) for identifier, location in args.study]
        proposals = recommend(program, json_document(args.proposals)) if args.proposals else None
        html = render_program(program, workspaces, proposals)
        if args.output:
            output = args.output.resolve()
            if output == path or any(output.is_relative_to(root) for _, root in workspaces):
                raise ValueError("frontier must be outside the program file and the study workspaces")
            # Refuse to replace an already existing file, including canonical
            # state belonging to a study that was not passed to this command.
            fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                file.write(html)
        else:
            print(html)
        return None
    packet = json_document(args.packet)
    if action == "recommend":
        return recommend(program, packet)
    if action == "referral-comparison":
        return compare_referral_policies(packet)
    plan, _capture = investigation_plan(program, packet, args.capture)
    return {"approval_digest": canonical_digest(plan), "plan": plan}


def write_action(program, args):
    if args.action == "import":
        return {"revision": import_study(program, args.study_id, args.workspace, args.expected)}
    if args.action == "link":
        return {"candidate_link": add_link(program, args.relation, args.source, args.target)}
    if args.action == "withdraw":
        record = dict(zip(("study", "revision", "record"), args.endpoint))
        return {"withdrawal": withdraw(program, record, args.reason)}
    packet = json_document(args.packet)
    if args.action == "investigate":
        identifier = execute_investigation(program, packet, args.capture, args.approve)
    else:
        identifier = RECORD_COMMANDS[args.action](program, packet)
    return {"id": identifier}


if __name__ == "__main__":
    raise SystemExit(main())
