#!/usr/bin/env python3
"""Run an explicitly bounded social discovery plan without changing study evidence."""

from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import date
import json
import os
from pathlib import Path

from social_providers import GitHub, HackerNews, Jev, Reddit, XSearch, YouTube
from social_research import QueryRoute, SearchHit, build_query_routes, run_discovery, sanitize_text
from search_grok_x import digest

CREDENTIALS = ("XAI_API_KEY", "X_API_BEARER_TOKEN", "X_BEARER_TOKEN", "TYPESAFE_API_KEY", "GITHUB_TOKEN", "REDDIT_ACCESS_TOKEN", "YOUTUBE_API_KEY")
PROVIDERS = {provider.name: provider for provider in (GitHub, HackerNews, Reddit, YouTube)}
MAX_PLAN_SIZE = 1_000_000
CONFIG_FIELDS = {"problem", "problem_terms", "solution_terms", "analogs", "attributes", "routes"}


class ImportedRecords:
    """Search a bounded export of authorized public records from another source."""

    name = "imported"

    def __init__(self, path):
        values = read_json(path)
        if not isinstance(values, list) or len(values) > 1000:
            raise ValueError("expected a bounded list of imported public records")
        fields = {"primary_url", "platform", "snippet", "original_url", "lineage",
                  "published_at", "thread_url", "public"}
        self.hits = []
        for value in values:
            if not isinstance(value, dict) or set(value) - fields or value.get("public") is not True:
                raise ValueError("each imported record requires public true and supported fields")
            if any(not isinstance(item, str) for name, item in value.items() if name != "public" and item is not None):
                raise ValueError("invalid imported public record")
            self.hits.append(SearchHit(retrieval_kind="PUBLIC_WEB_SEARCH", **value))

    def search(self, query, limit):
        tokens = {part.lower().strip('"?,.') for part in query.split() if len(part) > 4}
        return [
            hit for hit in self.hits
            if isinstance(hit.snippet, str) and any(token in hit.snippet.lower() for token in tokens)
        ][:limit]


def read_json(path):
    with Path(path).open("rb") as source:
        raw = source.read(MAX_PLAN_SIZE + 1)
    if len(raw) > MAX_PLAN_SIZE:
        raise ValueError("discovery plan or import exceeds input size limit")
    return json.loads(raw)


def read_plan(path):
    plan = read_json(path)
    if not isinstance(plan, dict) or set(plan) - CONFIG_FIELDS:
        raise ValueError("discovery plan has unexpected fields")
    topic = plan.get("problem", "")
    if not isinstance(topic, str) or not topic.strip() or len(topic) > 800:
        raise ValueError("discovery plan requires a bounded problem statement")
    explicit = plan.get("routes")
    if explicit is not None:
        if not isinstance(explicit, list) or any(not isinstance(row, dict) for row in explicit):
            raise ValueError("plan routes must be objects")
        return topic, [QueryRoute(**row) for row in explicit]
    kwargs = {}
    for name in ("problem_terms", "solution_terms", "analogs", "attributes"):
        values = plan.get(name, [])
        if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
            raise ValueError("semantic expansions must be lists of strings")
        kwargs[name] = values
    return topic, build_query_routes(topic, **kwargs)


def configure_x(args):
    if args.max_x_ticks is None or args.max_x_ticks <= 0:
        raise ValueError("native X Search requires a positive --max-x-ticks spend threshold")
    if not 0 <= args.max_x_lookups <= 120:
        raise ValueError("limit X post lookups to an allocation between 0 and 120 calls")
    if not args.x_from or not args.x_to or args.x_from >= args.x_to or args.x_to > date.today():
        raise ValueError("native X Search requires an explicit historical date window")
    return XSearch(args.x_model, args.max_x_ticks, args.max_x_lookups,
                   from_date=args.x_from.isoformat(), to_date=args.x_to.isoformat())


def x_approval_plan(args, routes):
    configure_x(args)
    return {
        "contract": "lur-social-native-x-v2", "routes": [asdict(route) for route in routes],
        "providers": args.provider, "all_providers": args.all_providers,
        "max_calls": args.max_calls, "max_results": args.max_results, "per_call": args.per_call,
        "model": args.x_model, "from_date": args.x_from.isoformat(), "to_date": args.x_to.isoformat(),
        "max_x_ticks": args.max_x_ticks, "max_x_lookups": args.max_x_lookups,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--provider", action="append", choices=["x", *PROVIDERS, "imported"], required=True)
    parser.add_argument("--import-file", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--max-calls", type=int, default=8)
    parser.add_argument("--max-results", type=int, default=24)
    parser.add_argument("--per-call", type=int, default=6)
    parser.add_argument("--all-providers", action="store_true", help="Inspect every configured platform for a route until the shared budget is spent.")
    parser.add_argument("--x-model", default="grok-4.7")
    parser.add_argument("--max-x-ticks", type=int, help="Stop starting X calls at this provider-reported spend. A call can exceed it.")
    parser.add_argument("--max-x-lookups", type=int, default=0, help="Opt into a separate X API allocation to retrieve original public post text.")
    parser.add_argument("--x-from", type=date.fromisoformat)
    parser.add_argument("--x-to", type=date.fromisoformat)
    parser.add_argument("--preview-x", action="store_true")
    parser.add_argument("--approve-x-digest")
    parser.add_argument("--jev", action="store_true", help="Screen exact excerpts approved through screen_discovery.py.")
    parser.add_argument("--jev-corpus", type=Path)
    parser.add_argument("--approve-jev-digest")
    parser.add_argument("--jev-model", default="jev-1.14.0")
    parser.add_argument("--max-classifications", type=int, default=8)
    args = parser.parse_args()

    try:
        _, routes = read_plan(args.plan)
        secrets = [os.environ.get(name, "").strip() for name in CREDENTIALS]
        if "x" in args.provider:
            if any(sanitize_text(route.query, secrets) != route.query for route in routes):
                raise ValueError("X approval only accepts normalized, credential-free queries")
            approved = x_approval_plan(args, routes)
            if args.preview_x:
                print(json.dumps({**approved, "approval_digest": digest(approved)}, indent=2))
                return 0
            if args.approve_x_digest != digest(approved):
                raise ValueError("native X approval must match the exact preview")
        elif args.preview_x:
            raise ValueError("X preview requires the X provider")
        providers = []
        for name in args.provider:
            if name == "x":
                provider = configure_x(args)
            elif name == "imported":
                if args.import_file is None:
                    raise ValueError("the imported provider requires --import-file")
                provider = ImportedRecords(args.import_file)
            else:
                provider = PROVIDERS[name]()
            providers.append(provider)
        if args.jev and not (args.jev_corpus and args.approve_jev_digest):
            raise ValueError("Jev requires an exact corpus approval prior to publication or processing")
        classifier = Jev(read_json(args.jev_corpus), args.approve_jev_digest,
                         model=args.jev_model, max_calls=args.max_classifications) if args.jev else None
        state = run_discovery(
            routes, providers, max_calls=args.max_calls, max_results=args.max_results, per_call=args.per_call,
            classifier=classifier, jev=args.jev, max_classifications=args.max_classifications,
            checkpoint=args.checkpoint, resume=args.resume, redactions=secrets, all_providers=args.all_providers,
        )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        # Provider errors can carry headers or request URLs. Preserve no arbitrary exception text.
        parser.error(f"unable to run discovery ({type(exc).__name__}); check the plan, credentials, budgets and checkpoint")
    print(json.dumps({
        "evidentiary_role": state["evidentiary_role"],
        "stop_reason": state["stop_reason"],
        "attempts": len(state["attempts"]),
        "discovery_leads": len(state["leads"]),
        "classifications_attempted": state["classifications_attempted"],
        "provider_statuses": sorted({(row["provider"], row["status"]) for row in state["attempts"]}),
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
