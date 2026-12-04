"""Inspectable resource selection for bounded ordinal research replay."""

from study_fingerprint import canonical_digest

ADAPTIVE = "ADAPTIVE_ORDINAL_V1"


def previously_opened(history):
    return ({row["source"] for run in history for branch in run["branches"] for row in branch["outputs"]},
            {row["origin"] for run in history for branch in run["branches"] for row in branch["outputs"]})


def choose_wave(plan, capture, queues, report, remaining, sources, origins):
    """Choose a bounded operation using declared origins and observed referrals."""
    eligible, deferred = [], []
    for order, branch in enumerate(plan["branches"]):
        key = branch["id"]
        if any(not report[parent]["outputs"] for parent in branch["after"]):
            deferred.append({"branch": key, "reason": "WAITING_FOR_PARENT"})
            continue
        queue = queues[key]
        for url, arrived in list(queue):
            candidate = capture.records[url]
            source = canonical_digest(url)
            origin = canonical_digest(candidate.original_url or url)
            if source in sources or origin in origins:
                queue.remove((url, arrived))
                reason = "ALREADY_OPENED_SOURCE" if source in sources else "SHARED_ORIGIN"
                deferred.append({"branch": key, "source": source, "origin": origin, "reason": reason})
        if not queue:
            deferred.append({"branch": key, "reason": "NO_NEW_SOURCE"})
            continue
        url, arrived = queue[0]
        origin = canonical_digest(capture.records[url].original_url or url)
        unseen_contradiction = branch["direction"] == "CONTRADICTION" and not report[key]["outputs"]
        eligible.append((branch, url, arrived, origin, unseen_contradiction, order))
    if not eligible:
        return [], {"choice": "STOP", "reason": "No eligible captured source can add a distinct origin.",
                    "alternatives": deferred}
    priority = sorted(eligible, key=lambda row: (
        not row[4], row[2] == "CAPTURED_QUERY", report[row[0]["id"]]["source_opens"], row[5],
    ))
    first = priority[0]
    choice, why = "SEMANTIC_DISCOVERY", "Highest-priority fresh branch has no ready referral."
    picked = [first]
    if first[4]:
        choice, why = "COUNTEREXAMPLE_DISCOVERY", "Protect the first open on the stated contradiction."
    elif first[2] != "CAPTURED_QUERY":
        choice, why = "SEQUENTIAL_PYRAMID", "Follow a ready referral before opening another branch."
    elif len(priority) > 1 and remaining >= 2:
        second = next((row for row in priority[1:] if row[3] != first[3]), None)
        if second is not None:
            picked.append(second)
            choice, why = "PARALLEL_PYRAMID", "Two ready branches can open different declared origins."
    for row in priority:
        if row not in picked:
            deferred.append({"branch": row[0]["id"], "source": canonical_digest(row[1]),
                             "reason": "LOWER_ORDINAL_PRIORITY_OR_OVERLAP"})
    wave = [(branch, url, arrived) for branch, url, arrived, *_ in picked]
    for branch, _, _ in wave:
        queues[branch["id"]].popleft()
    return wave, {"choice": choice, "reason": why, "branches": [row[0]["id"] for row in picked],
                  "alternatives": deferred}
