#!/usr/bin/env python3
"""Start, resume and export a Lead User study from a short research brief."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from companion_methods import envelope, execute, load, local_checkout, LOCAL
from evidence_followup import supported_original
from init_study import write_json
from next_research_move import recommend
from transfer_followup import select as select_transfer_action
from analog_discovery import open_plan as analog_open_plan, run_domain_review
from public_investigation import execute_public, investigation_plan
from public_review import evidence_queue, continuation_context, run_review
from claim_audit import run_claim_audit
from public_snapshot import PublicSnapshot
from rank_discovery import inspection_queue, post_links
from run_social_discovery import CREDENTIALS, read_json, read_plan
from screen_discovery import validate_input
from social_providers import GitHub, HackerNews
from social_research import QueryRoute, load_checkpoint, normalize_primary_url, run_discovery, sanitize_text
from stack_source import COMMUNITIES, StackExchange, question_url, route_communities
from study_fingerprint import canonical_digest

HERE = Path(__file__).resolve().parent
STOP_WORDS = set(
    "about after are can could does from how into likely might often should that the their then "
    "these they this those want were what when whether which while will with without would you".split()
)


def call_script(name, *args):
    subprocess.run([sys.executable, str(HERE / name), *map(str, args)], check=True)


def brief_routes(situation, investigation, *, adaptive=False):
    # Provider input is a lexical query, without an implied product or buyer.
    # Keep the decision local by default.
    words = list(dict.fromkeys(
        token for token in re.findall(r"[^\W_]{3,}", situation.casefold())
        if token not in STOP_WORDS
    ))
    if not words:
        raise ValueError("Supply a subject with at least one searchable term")
    topic = " ".join(words[:8])
    broad = " ".join(words[:min(3, len(words))])
    if adaptive:
        topic = " ".join(words if len(words) <= 12 else words[:7] + words[-5:])
        first = QueryRoute(topic, rationale="Keep scope and late constraints from the approved situation.")
        core = " ".join(dict.fromkeys(words[:2] + words[-2:]))
        detail = " ".join(words[-min(4, len(words)):])
        counter = QueryRoute(f"{core} {('alternative' if investigation == 'OPEN' else 'without')}",
                             purpose="REFUTATION", rationale="Probe a competing practice or an exception.")
        narrower = QueryRoute(f"{detail} workaround", rationale="Search the declared constraint with reported changes.")
        recovery = QueryRoute(core, rationale="Recover precision without requiring every word in the situation.")
        unique = {}
        for route in (first, counter, recovery, narrower):
            unique.setdefault(route.query, route)
        return list(unique.values())
    routes = [QueryRoute(topic, rationale="Start with terms from the described situation.")]
    if broad != topic:
        routes.append(QueryRoute(broad, rationale="Relax the query to the opening subject terms."))
    routes.extend([
        QueryRoute(f"{broad} workaround", rationale="Find reported workarounds and changes in use."),
        QueryRoute(f"{broad} {('alternative' if investigation == 'OPEN' else 'failed')}",
                   purpose="REFUTATION", rationale="Look for alternatives and adverse cases."),
    ])
    return routes


def start(args):
    for text in (args.situation, args.decision):
        if not isinstance(text, str) or not text.strip() or len(text) > 800:
            raise ValueError("Supply two brief fields, each 1–800 characters")
    root = args.workspace
    call_script(
        "init_study.py", "--workspace", root, "--mode", args.mode,
        "--domain", args.situation, "--decision", args.decision,
        "--need-solution-mode", args.investigation,
    )
    path = root / "decision.json"
    decision = json.loads(path.read_text(encoding="utf-8"))
    provisional = {
        "target_market": "People working in the situation described in the brief",
        "what_to_understand": "Which documented needs, workarounds and exceptions matter to the stated decision",
        "innovation_altitude": "Need or workflow",
    }
    decision.update(provisional)
    decision["brief_field_status"].update(dict.fromkeys(provisional, "PROVISIONAL"))
    write_json(path, decision)


def research_routes(args):
    decision = json.loads((args.workspace / "decision.json").read_text(encoding="utf-8"))
    gate = recommend(args.workspace)
    if gate["state"] != "READY" or gate["next_phase"] not in {"B", "C"}:
        raise ValueError("The study controller requires another move before discovery")
    secrets = [os.environ.get(name, "").strip() for name in CREDENTIALS]
    if args.plan:
        _, routes = read_plan(args.plan)
    else:
        situation = decision["domain"]
        if sanitize_text(situation, secrets) != " ".join(situation.split()):
            raise ValueError("Use a minimized public search plan for this brief")
        routes = brief_routes(situation, decision.get("need_solution_mode"), adaptive=getattr(args, "adaptive", False))
    if getattr(args, "domain_aware", False) and not args.plan and not args.provider:
        matches = route_communities(decision["domain"])
        if matches:
            subject = matches[0][1]
            routes = [QueryRoute(subject, rationale="Search the domain community by its matched subject."),
                      QueryRoute(f"{subject} workaround", rationale="Look for unusual constraints and adaptations."),
                      QueryRoute(f"{subject} alternative", purpose="REFUTATION", rationale="Seek alternative practices.")]
    for route in routes:
        if route.query.startswith("thread:"):
            public = normalize_primary_url(route.query[7:], secrets)
            if public and "thread:" + public == route.query:
                continue
        if sanitize_text(route.query, secrets) != route.query:
            raise ValueError("Review search queries for identifying data or unsupported formatting")
    return routes, secrets


def discovery_summary(args, state):
    context, excerpts = "", {}
    if args.local_corpus:
        corpus = read_json(args.local_corpus)
        context = corpus["context"]
        for item in validate_input(corpus):
            url = normalize_primary_url(item["source_ref"])
            if not url or url in excerpts:
                raise ValueError("Use unique normalized public URLs as source references")
            excerpts[url] = item["excerpt"]
    x_links = {
        link: None for path in getattr(args, "x_receipt", ())
        for link in post_links(read_json(path))
    }
    return {
        "status": state["stop_reason"],
        "evidentiary_role": state["evidentiary_role"],
        "retrieved_records": sum(attempt["result_count"] for attempt in state["attempts"]),
        "unique_leads": len(state["leads"]),
        "distinct_x_receipt_links": len(x_links),
        "inspection_queue": inspection_queue(
            state, args.inspection_budget, args.audit_count, args.seed,
            context=context, excerpts=excerpts, extra_links=x_links,
        ),
        "next_move": recommend(args.workspace),
    }


def discover(args):
    routes, secrets = research_routes(args)
    if args.preview:
        print(json.dumps({"queries": [route.query for route in routes]}, indent=2))
        return
    if not args.allow_public_search:
        raise ValueError("Public discovery requires --allow-public-search for the exact query terms")
    if not 0 <= args.audit_count < args.inspection_budget:
        raise ValueError("Inspection budget must exceed reserved audit count")
    state = run_discovery(
        routes, selected_public_providers(args),
        max_calls=args.max_calls, max_results=args.max_results, per_call=args.per_call,
        all_providers=True, checkpoint=args.workspace / "public-discovery.json",
        resume=args.resume, redactions=secrets,
    )
    # Derive the queue from the checkpoint, leaving canonical sources and evidence alone.
    print(json.dumps(discovery_summary(args, state), indent=2))


def public_providers(names):
    names = names or ("github", "hacker-news")
    direct = {"github": GitHub, "hacker-news": HackerNews}
    return [direct[name]() if name in direct else StackExchange(name.removeprefix("stackexchange-")) for name in names]


def selected_public_providers(args):
    if getattr(args, "domain_aware", False) and not args.provider and not args.plan:
        brief = json.loads((args.workspace / "decision.json").read_text(encoding="utf-8"))
        sites = dict.fromkeys(site for site, _ in route_communities(brief["domain"]))
        if sites:
            return [StackExchange(site) for site in sites]
    return public_providers(args.provider)


def investigate(args):
    routes, secrets = research_routes(args)
    snapshot_path = getattr(args, "public_snapshot", None)
    if snapshot_path is not None:
        if args.provider or not args.plan:
            raise ValueError("A local public snapshot requires an explicit plan and no live providers")
        providers = [PublicSnapshot(snapshot_path, secrets)]
    else:
        providers = selected_public_providers(args)
    number = getattr(args, "research_round", 1)
    after = getattr(args, "after_review", None)
    revision = getattr(args, "revised_hypothesis", None)
    approval = getattr(args, "approve_plan_digest", None)
    transfer_requested = getattr(args, "transfer_action", None) is not None or getattr(args, "transfer_expected", None) is not None
    continuation = None
    if number != 1:
        if not args.plan or not after:
            raise ValueError("A continuation requires an explicit semantic search plan and preceding review")
        continuation = continuation_context(args.workspace, number, after, revision, routes, args)
    elif after is not None or revision is not None or (approval is not None and snapshot_path is None and not transfer_requested):
        raise ValueError("Continuation options require a later research round")
    if args.preview:
        result = investigation_plan(args, routes, providers, secrets, continuation)
        if continuation is not None or snapshot_path is not None or transfer_requested:
            result = {"plan": result, "approval_digest": canonical_digest(result)}
    else:
        if not args.allow_public_search:
            raise ValueError("Public investigation requires --allow-public-search for the exact query terms")
        result = execute_public(args, routes, providers, secrets, discovery_summary, continuation)
    print(json.dumps(result, indent=2))


def followup(args):
    actions = recommend(args.workspace)["evidence_followups"]
    action = next((row for row in actions if row["observability_id"] == args.question), None)
    if action is None:
        raise ValueError("No unresolved decision-critical question with that ID")
    originals = [row["url"] for row in action["public_originals"]]
    linked_originals = []
    for url in args.related_url:
        linked = supported_original(url)
        if not linked:
            raise ValueError("Use an exact supported public record")
        linked_originals.append(linked)
    originals = list(dict.fromkeys(linked_originals + originals))[:3]
    output = {"followup": action, "planned_originals": originals, "lookup_status": "PREVIEW"}
    if args.allow_public_search:
        if action["next_action"] != "INSPECT_ORIGINAL_DISCUSSIONS" and (
            action["resolution"] != "OPEN" or action["observability"] == "NOT_OBSERVABLE"
            or not args.related_url
        ):
            raise ValueError("This question is routed to permissioned observation")
        secrets = [os.environ.get(name, "").strip() for name in CREDENTIALS]
        if not originals or any(normalize_primary_url(url, secrets) != url for url in originals):
            raise ValueError("Public follow-up requires credential-free original links")
        routes = [QueryRoute(f"{route}:{url}", rationale="Inspect the recorded public source for the unresolved fact.")
                  for url in originals for route in ("record", "thread")]
        key = canonical_digest({"question": action, "originals": originals}).rsplit(":", 1)[-1][:12]
        path = args.workspace / f"followup-{args.question}-{key}.json"
        sites = dict.fromkeys(match[0] for url in originals if (match := question_url(url)))
        adapters = [GitHub(), HackerNews(), *(StackExchange(site) for site in sites)]
        state = run_discovery(routes, adapters, max_calls=len(routes),
                              max_results=len(originals) * 8, per_call=4,
                              checkpoint=path, resume=args.resume, redactions=secrets)
        output.update(lookup_status=state["stop_reason"], checkpoint=path.name,
                      evidence_role=state["evidentiary_role"],
                      leads=[{"url": lead["primary_url"], "original_urls": lead["original_urls"],
                              "thread_urls": lead["thread_urls"]} for lead in state["leads"]])
    print(json.dumps(output, indent=2))


def export(root):
    outputs = root / "outputs"
    names = ("research-frontier.html", "decision-brief.md")
    if outputs.is_symlink() or any((outputs / name).is_symlink() for name in names):
        raise ValueError("Deliverables must be regular files inside the study outputs directory")
    call_script("validate_study.py", root, "--state-only")
    gate = recommend(root)
    if gate["state"] == "COMPLETE" or (gate["next_phase"] == "H" and gate["state"] == "READY"):
        call_script("render_decision_brief.py", root)
    call_script("research_frontier.py", root, "--format", "html",
                "--output", outputs / "research-frontier.html")
    print(json.dumps(gate, indent=2))


def companion(args):
    gate = recommend(args.workspace)
    method = gate.get("research_method") or {}
    route = method.get("companion_execution") or {}
    request = load(args.request)
    if request.get("operation") not in route.get("operations", []):
        raise ValueError("The controller did not select this companion operation")
    packet = envelope(args.workspace, args.run_id, request, args.source_ref, args.basis)
    if packet["phase"] != gate["next_phase"]:
        raise ValueError("Persist the applicable research phase before requesting its companion")
    if args.checkout:
        result = execute(
            args.workspace, args.run_id, request, args.source_ref, args.basis, args.checkout,
        )
    else:
        result = {"status": "PREVIEW", "packet": packet, "packet_digest": canonical_digest(packet)}
    print(json.dumps(result, indent=2))


def quantitative(args):
    gate = recommend(args.workspace)
    route = (gate.get("research_method") or {}).get("local_execution") or {}
    request = load(args.request)
    if request.get("operation") not in route.get("operations", []):
        raise ValueError("The controller did not select this local quantitative operation")
    packet = envelope(args.workspace, args.run_id, request, args.source_ref, args.basis)
    if packet["owner"] != LOCAL or packet["phase"] != gate["next_phase"]:
        raise ValueError("Persist the applicable phase before quantitative execution")
    result = execute(args.workspace, args.run_id, request, args.source_ref, args.basis, local_checkout()) if args.execute else {
        "status": "PREVIEW", "packet": packet, "packet_digest": canonical_digest(packet)}
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("start")
    setup.add_argument("--situation", required=True)
    setup.add_argument("--decision", required=True)
    setup.add_argument("--investigation", choices=("OPEN", "FOCUSED"), default="OPEN")
    setup.add_argument("--mode", choices=("scout", "standard", "full"), default="standard")
    search = commands.add_parser("discover")
    investigation = commands.add_parser("investigate", help="Discover and retrieve bounded public originals.")
    for command in (search, investigation):
        command.add_argument("--allow-public-search", action="store_true")
        command.add_argument("--preview", action="store_true")
        command.add_argument("--plan", type=Path)
        command.add_argument("--provider", action="append",
                             choices=("github", "hacker-news", *(f"stackexchange-{site}" for site in COMMUNITIES)))
        command.add_argument("--domain-aware", action="store_true", help="Route matched domains to public communities.")
        command.add_argument("--resume", action="store_true")
        command.add_argument("--max-calls", type=int, default=6)
        command.add_argument("--max-results", type=int, default=60)
        command.add_argument("--per-call", type=int, default=10)
    investigation.add_argument("--adaptive", action="store_true",
                               help="Reserve a bounded second pass for refutation and scope repair.")
    investigation.add_argument("--public-snapshot", type=Path,
                               help="Replay a local minimized source capture instead of using live providers.")
    investigation.add_argument("--round", dest="research_round", type=int, default=1)
    investigation.add_argument("--after-review")
    investigation.add_argument("--revised-hypothesis")
    investigation.add_argument("--approve-plan-digest")
    investigation.add_argument("--transfer-action", help="Current reviewed-search transfer action ID")
    investigation.add_argument("--transfer-expected", help="Current transfer action approval digest")
    ranking = commands.add_parser("rank")
    ranking.add_argument("--checkpoint", type=Path)
    ranking.add_argument("--x-receipt", type=Path, action="append", default=[])
    for command in (search, ranking):
        command.add_argument("--local-corpus", type=Path)
    for command in (search, ranking, investigation):
        command.set_defaults(local_corpus=None)
        command.add_argument("--inspection-budget", type=int, default=10)
        command.add_argument("--audit-count", type=int, default=2)
        command.add_argument("--seed", type=int, default=0)
    commands.add_parser("status")
    analog = commands.add_parser("analog-plan", help="Compile reviewed public functional terms into open analog probes.")
    analog.add_argument("--abstraction", required=True, type=Path)
    mapping = commands.add_parser("analog-review", help="Review candidate structural analogs against a verified original-source review.")
    mapping.add_argument("--request", type=Path)
    mapping.add_argument("--mapping-id", help="Save or replay an AM<number> semantic mapping receipt")
    mapping.add_argument("--review-id", required=True)
    mapping.add_argument("--round", dest="research_round", type=int, default=1)
    transfer = commands.add_parser("transfer-followup", help="Preview an exact current transfer investigation proposal.")
    transfer.add_argument("--action", required=True)
    transfer.add_argument("--expected", required=True, help="Current action approval_digest from status")
    probe = commands.add_parser("followup", help="Preview or inspect public originals for an unresolved observability question.")
    probe.add_argument("--question", required=True, help="Decision-critical observability ID, for example O1.")
    probe.add_argument("--related-url", action="append", default=[], help="Explicit public original linked from the reviewed discussion.")
    probe.add_argument("--allow-public-search", action="store_true", help="Read the planned public records and comments.")
    probe.add_argument("--resume", action="store_true")
    review = commands.add_parser("review-public", help="Preview or record source-bound contextual judgments.")
    review.add_argument("--request", type=Path)
    review.add_argument("--review-id")
    review.add_argument("--round", dest="research_round", type=int, default=1)
    queue = commands.add_parser("prepare-evidence", help="Inspect a validated contextual review for Phase B/C follow-up.")
    queue.add_argument("--review-id", required=True)
    queue.add_argument("--round", dest="research_round", type=int, default=1)
    audit = commands.add_parser("audit-claims", help="Freeze or score a claim/citation audit on an exact public capture.")
    audit.add_argument("--packet", type=Path, required=True)
    audit.add_argument("--reviews", type=Path)
    audit.add_argument("--audit-id")
    audit.add_argument("--round", dest="research_round", type=int, default=1)
    commands.add_parser("export")
    tool = commands.add_parser("companion")
    tool.add_argument("--request", required=True, type=Path)
    tool.add_argument("--run-id", required=True)
    tool.add_argument("--source-ref", action="append", default=[])
    tool.add_argument("--basis", required=True,
                      choices=("HUMAN_DERIVED", "MODEL_DERIVED", "SYNTHETIC_SCENARIO"))
    tool.add_argument("--checkout", type=Path)
    quantitative_tool = commands.add_parser("quantitative", help="Run a selected local calculation with exact approval.")
    quantitative_tool.add_argument("--request", required=True, type=Path)
    quantitative_tool.add_argument("--run-id", required=True)
    quantitative_tool.add_argument("--source-ref", action="append", default=[])
    quantitative_tool.add_argument("--basis", required=True, choices=("HUMAN_DERIVED", "MODEL_DERIVED", "SYNTHETIC_SCENARIO"))
    quantitative_tool.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "start":
            start(args)
        elif args.command == "discover":
            discover(args)
            return 0
        elif args.command == "investigate":
            investigate(args)
            return 0
        elif args.command == "rank":
            checkpoint = args.checkpoint or args.workspace / "public-discovery.json"
            state = (load_checkpoint(checkpoint) if args.checkpoint or checkpoint.exists() or not args.x_receipt
                     else {"routes": [], "attempts": [], "leads": [],
                           "stop_reason": "X_RECEIPT_ONLY", "evidentiary_role": "DISCOVERY_SIGNAL"})
            print(json.dumps(discovery_summary(args, state), indent=2))
            return 0
        elif args.command == "analog-plan":
            secrets = [os.environ.get(name, "").strip() for name in CREDENTIALS]
            print(json.dumps(analog_open_plan(read_json(args.abstraction), secrets), indent=2))
            return 0
        elif args.command == "analog-review":
            print(json.dumps(run_domain_review(args.workspace, args.research_round, args.review_id,
                                               args.request, args.mapping_id), indent=2))
            return 0
        elif args.command == "transfer-followup":
            actions = recommend(args.workspace).get("transfer_actions", [])
            print(json.dumps(select_transfer_action(actions, args.action, args.expected), indent=2))
            return 0
        elif args.command == "followup":
            followup(args)
            return 0
        elif args.command == "review-public":
            print(json.dumps(run_review(args.workspace, args.request, args.review_id, args.research_round), indent=2))
            return 0
        elif args.command == "prepare-evidence":
            print(json.dumps(evidence_queue(args.workspace, args.research_round, args.review_id), indent=2))
            return 0
        elif args.command == "audit-claims":
            print(json.dumps(run_claim_audit(args.workspace, args.packet, args.reviews, args.audit_id, args.research_round), indent=2))
            return 0
        elif args.command == "export":
            export(args.workspace)
            return 0
        elif args.command == "companion":
            companion(args)
            return 0
        elif args.command == "quantitative":
            quantitative(args)
            return 0
        print(json.dumps(recommend(args.workspace), indent=2))
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError):
        parser.error("Unable to complete the requested move. Check the study, inputs, and controller status.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
