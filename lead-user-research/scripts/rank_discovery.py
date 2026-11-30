#!/usr/bin/env python3
"""Rank public discovery leads for bounded original-source inspection."""

from __future__ import annotations

from collections import Counter, defaultdict
import math
import re

from screen_discovery import QUESTIONS, queue
import search_grok_x
import search_x
from social_research import normalize_primary_url


def terms(text):
    return re.findall(r"[^\W\d_]{2,}", text.casefold())


class ExcerptIndex:
    """Inverted TF-IDF cosine index for local, authorized source excerpts."""

    def __init__(self, excerpts):
        self.postings = defaultdict(list)
        counts = {ref: Counter(terms(excerpt)) for ref, excerpt in excerpts.items()}
        frequencies = Counter(term for counts_for_ref in counts.values() for term in counts_for_ref)
        self.idf = {term: 1 + math.log((1 + len(counts)) / (1 + frequency))
                    for term, frequency in frequencies.items()}
        for ref, counts_for_ref in counts.items():
            for term, weight in self.weights(counts_for_ref).items():
                self.postings[term].append((ref, weight))

    def weights(self, counts):
        weights = {term: (1 + math.log(count)) * self.idf[term]
                   for term, count in counts.items() if term in self.idf}
        norm = math.hypot(*weights.values())
        return {term: weight / norm for term, weight in weights.items()}

    def similarities(self, query):
        scores = defaultdict(float)
        for term, weight in self.weights(Counter(terms(query))).items():
            for ref, document_weight in self.postings[term]:
                scores[ref] += weight * document_weight
        return dict(scores)


def post_links(receipt):
    """Accept the two existing X receipt formats as uninspected lead lists."""
    adapters = {search_x.CONTRACT: search_x, search_grok_x.CONTRACT: search_grok_x}
    adapter = adapters.get(receipt.get("contract"))
    if adapter is None or receipt.get("evidentiary_role") != "DISCOVERY_SIGNAL":
        raise ValueError("Expected a direct or native X discovery receipt")
    manifest = adapter.plan(receipt["config"])
    if receipt.get("approval_digest") != adapter.digest(manifest):
        raise ValueError("X receipt does not match its approved plan")
    native_queries = set()
    if adapter is search_grok_x:
        native_queries = {
            query["id"] for query in receipt["queries"]
            if query["status"] in {"CITATIONS_RETURNED", "SPEND_THRESHOLD_REACHED"}
            and query.get("counts", {}).get("x_search_calls", 0) > 0
        }
    for row in receipt["results"]:
        url = row["source_ref"]
        post = row["post_id"]
        if (not isinstance(post, str) or not re.fullmatch(r"[0-9]{1,19}", post)
                or url != f"https://x.com/i/web/status/{post}"
                or row.get("inspection_status") != "NOT_INSPECTED"
                or row.get("evidentiary_role") != "DISCOVERY_SIGNAL"):
            raise ValueError("Invalid X discovery lead")
        if adapter is search_grok_x and not native_queries.intersection(row["matches"]):
            continue
        yield url


def inspection_queue(state, budget, audit_count, seed, *, context="", excerpts=None, extra_links=()):
    """Reuse the inspection lane and audit policy for Jev and local signals."""
    similarities = ExcerptIndex(excerpts).similarities(context) if excerpts else {}
    route_info = {route["route_id"]: route for route in state["routes"]}
    rows = []
    for lead in state["leads"]:
        paths = [route_info[route["route_id"]] for route in lead["routes"]]
        screening = lead["screening"]
        signals = set(screening["signals"])
        jev = lead["jev"]
        url = lead["primary_url"]
        originals = lead["original_urls"]
        # Conflicting lineage cannot establish a common origin.
        original = (normalize_primary_url(originals[0]) or url) if len(originals) == 1 else url
        has_excerpt = bool(signals or url in similarities)
        if jev.get("status") == "COMPLETED" and "scores" in jev:
            scores = jev["scores"]
            method = "JEV_EXCERPT"
        elif has_excerpt:
            scores = {key: 0.0 for key in QUESTIONS}
            scores.update(
                relevance=similarities.get(url, 0.0),
                unusual_constraint=float(any(route["path"] == "ATTRIBUTE_SPECIFIC" for route in paths)),
                workaround=float("WORKAROUND" in signals),
                contradiction=float("ABANDONMENT" in signals),
                analog=float(any(route["path"] == "ADVANCED_ANALOG" for route in paths)),
                referral=float(bool(lead["thread_urls"])),
            )
            method = "LOCAL_CUES"
        else:
            scores = {}
            method = "NO_SCREENABLE_SIGNAL"
        rows.append({
            "source_ref": url,
            "original_ref": original,
            "status": "SCORED" if scores else "NOT_SCREENED",
            "scores": scores,
            "method": method,
        })
    seen = {row["source_ref"] for row in rows}
    for url in extra_links:
        if url not in seen:
            rows.append({
                "source_ref": url,
                "original_ref": url,
                "status": "NOT_SCREENED",
                "scores": {},
                "method": "X_CITATION_ONLY",
            })
            seen.add(url)
    selected = queue(rows, budget, audit_count, seed)
    methods = {row["source_ref"]: row["method"] for row in rows}
    for row in selected:
        row["screening_methods"] = sorted({methods[ref] for ref in row["source_refs"]})
    return selected
