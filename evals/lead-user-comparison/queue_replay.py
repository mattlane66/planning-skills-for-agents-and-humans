"""Replay a saved inspection queue and prepare method-blind original-source review."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import sys

from compare import fingerprint, nonempty, require, unique_rows

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "lead-user-research/scripts"))
from rank_discovery import inspection_queue
from screen_discovery import source_buckets
from social_research import normalize_primary_url


def prepare(document):
    """Do not put ranks, selector names, or audit assignments in the review packet."""
    cases = unique_rows(document["cases"], "case_id")
    require(cases, "empty replay")
    public = []
    private = {}
    for case_id, case in cases.items():
        require(nonempty(case.get("question")), "each case needs a decision question")
        budget, audits, seed = (case[key] for key in ("budget", "audit_count", "seed"))
        state = case["discovery"]
        old = case["previous_queue"]
        new = inspection_queue(state, budget, audits, seed)
        allowed = {lead["primary_url"] for lead in state["leads"]}
        allowed.update(url for lead in state["leads"] for url in lead["original_urls"])
        routes = {"previous": old, "revised": new}
        refs = sorted({row["original_ref"] for picked in routes.values() for row in picked})
        require(all(normalize_primary_url(ref) == ref and ref in allowed for ref in refs),
                "queue must reference the same frozen public corpus")
        for queue in routes.values():
            require(len(queue) <= budget and len(queue) == len({row["original_ref"] for row in queue}),
                    "queue exceeds budget or repeats an original")
        rng = random.Random(seed)
        rng.shuffle(refs)
        ids = {ref: "R" + sha256(f"{case_id}\0{seed}\0{i}".encode()).hexdigest()[:16]
               for i, ref in enumerate(refs)}
        public.append({"case_id": case_id, "decision_question": case["question"],
                       "records": [{"review_id": ids[ref], "original_url": ref} for ref in refs]})
        private[case_id] = {
            "budget": budget,
            "corpus_digest": fingerprint(state),
            "queues": {method: [{"review_id": ids[row["original_ref"]], "lane": row["lane"]}
                                for row in queue] for method, queue in routes.items()},
        }
    packet = {"cases": public}
    return packet, {"packet_digest": fingerprint(packet), "cases": private}


def assess(packet, key, reviews):
    require(key["packet_digest"] == fingerprint(packet), "review packet differs from replay")
    cases = unique_rows(packet["cases"], "case_id")
    reviewers = unique_rows(reviews["reviewers"], "reviewer_id")
    require(reviewers, "provide at least one reviewer")
    records = {row["review_id"]: (case_id, row["original_url"])
               for case_id, case in cases.items() for row in case["records"]}
    labels = {identifier: [] for identifier in records}
    for reviewer in reviewers.values():
        kind = reviewer["kind"]
        require(kind in {"HUMAN", "MODEL", "SYNTHETIC_FIXTURE"}, "invalid reviewer kind")
        judgments = unique_rows(reviewer["judgments"], "review_id")
        require(judgments.keys() <= records.keys(), "unknown review ID")
        for identifier, row in judgments.items():
            require(row["decision_changing"] in {"YES", "NO", "UNKNOWN"}, "invalid decision-change label")
            require(row["reported_episode"] in {"YES", "NO", "UNKNOWN"}, "invalid episode label")
            require(type(row["rare"]) is bool, "rare must be a flag")
            if row["decision_changing"] == "YES" or row["rare"]:
                require(row["reported_episode"] == "YES", "a qualifying judgment requires a reported episode")
            if row["reported_episode"] == "YES":
                require(nonempty(row.get("episode_ref")) and nonempty(row.get("source_locator")),
                        "reported episodes require a deduplication ID and source locator")
            labels[identifier].append((kind, row))

    scores = {}
    for case_id in cases:
        queue_case = key["cases"][case_id]
        case_ids = {identifier for identifier, (case, _) in records.items() if case == case_id}
        agreed = {}
        verdicts = {}
        for identifier in case_ids:
            choices = labels[identifier]
            human = [row for kind, row in choices if kind == "HUMAN"]
            selected = human or [row for _, row in choices]
            values = {(row["reported_episode"], row["decision_changing"], row["rare"], row.get("episode_ref"))
                      for row in selected}
            if len(values) == 1:
                agreed[identifier] = next(iter(values))
                verdicts[identifier] = len(human) >= 2
        confirmed_rare = {episode for reported, _, rare, episode in agreed.values()
                          if reported == "YES" and rare}
        scores[case_id] = {
            "budget": queue_case["budget"],
            "systems": {},
        }
        for name, queue in queue_case["queues"].items():
            picked = {row["review_id"] for row in queue}
            require(picked <= case_ids and len(picked) == len(queue), "invalid review IDs in queue")
            seen = [agreed[identifier] for identifier in picked if identifier in agreed]
            positive = {episode for reported, change, _, episode in seen
                        if reported == "YES" and change == "YES"}
            reported = {episode for status, _, _, episode in seen if status == "YES"}
            audited = {row["review_id"] for row in queue if row["lane"] == "low_rank_audit"}
            audit_rare = {agreed[identifier][3] for identifier in audited & agreed.keys()
                          if agreed[identifier][0] == "YES" and agreed[identifier][2]}
            known_decision = sum(label[1] != "UNKNOWN" for label in seen)
            scores[case_id]["systems"][name] = {
                "originals_selected": len(picked),
                "catalog_originals": sum(bool(source_buckets(records[identifier][1])[1]) for identifier in picked),
                "two_agreeing_human_reviews": sum(verdicts.get(identifier, False) for identifier in picked),
                "unknown_decision_value": len(picked) - known_decision,
                "known_distinct_reported_episodes": len(reported),
                "known_distinct_decision_changing_episodes": len(positive),
                "known_decision_changing_per_ten_opens": 10 * len(positive) / len(picked) if picked else None,
                "known_rare_episodes_in_audit": sorted(audit_rare),
                "known_rare_episodes_missed_in_review_union": sorted(confirmed_rare - reported),
            }
    return {"reviewers_by_kind": dict(Counter(row["kind"] for row in reviewers.values())),
            "cases": scores,
            "limits": "Rates count known episodes only. The reviewed union cannot estimate corpus recall."}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, document):
    with path.open("x", encoding="utf-8") as target:
        json.dump(document, target, indent=2, sort_keys=True, allow_nan=False)
        target.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prep = commands.add_parser("prepare")
    prep.add_argument("input", type=Path)
    prep.add_argument("output_directory", type=Path)
    score = commands.add_parser("score")
    score.add_argument("review_packet", type=Path)
    score.add_argument("private_key", type=Path)
    score.add_argument("reviews", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            packet, key = prepare(read(args.input))
            args.output_directory.mkdir()
            write(args.output_directory / "review.json", packet)
            write(args.output_directory / "private-key.json", key)
        else:
            print(json.dumps(assess(read(args.review_packet), read(args.private_key), read(args.reviews)),
                             indent=2, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
