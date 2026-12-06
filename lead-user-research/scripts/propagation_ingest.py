#!/usr/bin/env python3
"""Stage a private append-only forecast packet from reviewed observation exports."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

from study_fingerprint import STATE_FILES, canonical_digest, evidence_fingerprint, study_fingerprint
from transfer_propagation import FILE, evaluate, load, require


CHANNELS = ("mainstream", "lead")
FIELDS = ("period", "evidence_refs") + tuple(
    f"{channel}_{field}" for channel in CHANNELS
    for field in ("count", "eligible", "available", "source_key", "evidence_refs")
)


def parse_capture(raw):
    """Strict normalized CSV; no inference of incidence, availability, or provenance."""
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    require(reader.fieldnames == list(FIELDS), "capture header must match the documented schema")
    rows = []
    def integer(value):
        require(value is not None and value.isascii() and value.isdecimal()
                and len(value) <= 12, "invalid capture integer")
        return int(value)
    def refs(value):
        require(isinstance(value, str), "missing capture evidence references")
        result = [item.strip() for item in value.split(";")]
        require(all(result) and len(result) == len(set(result)), "empty or duplicate capture reference")
        return result
    for record in reader:
        require(None not in record and all(value is not None for value in record.values()),
                "wrong capture row width")
        row = {"period": integer(record["period"]), "evidence_refs": refs(record["evidence_refs"])}
        for channel in CHANNELS:
            row[channel] = {
                **{field: integer(record[f"{channel}_{field}"]) for field in ("count", "eligible", "available")},
                "source_key": record[f"{channel}_source_key"].strip(),
                "evidence_refs": refs(record[f"{channel}_evidence_refs"]),
            }
        rows.append(row)
    require(bool(rows), "capture contains no observations")
    require(all(a["period"] < b["period"] for a, b in zip(rows, rows[1:])),
            "capture periods must be unique and increasing")
    return rows


def indexed(root, name, key):
    rows = load(root, name)
    require(isinstance(rows, list), "invalid registry")
    result = {}
    for row in rows:
        identifier = row[key]
        require(isinstance(identifier, str) and identifier and identifier not in result,
                "missing or duplicate registry identifier")
        result[identifier] = row
    return result


def stage(previous, successor, raw, expected_prior, expected_evidence):
    previous, successor = Path(previous).resolve(), Path(successor).resolve()
    require(previous != successor, "retain a separate immutable prior workspace")
    for root in (previous, successor):
        require(not any((root / name).is_symlink() for name in STATE_FILES),
                "study registries cannot be symbolic links")
    before, after = study_fingerprint(previous), study_fingerprint(successor)
    prior = load(previous, FILE)
    require(canonical_digest(prior) == expected_prior, "prior packet digest mismatch")
    require(evidence_fingerprint(successor) == expected_evidence, "successor evidence digest mismatch")
    evaluate(previous, prior)
    # Preserve all prior source/evidence records, not only the rows used in the series.
    # Withdrawals, corrections, and changed provenance require explicit manual review.
    for name, key in (("sources.json", "source_id"), ("evidence.json", "evidence_id")):
        old, new = indexed(previous, name, key), indexed(successor, name, key)
        require(all(new.get(k) == value for k, value in old.items()),
                "prior source or evidence registry changed; review a successor registration")
    rows = parse_capture(raw)
    last = max((row["period"] for row in prior["series"]), default=-1)
    require(rows[0]["period"] > last, "capture must append new periods without revising sealed inputs")
    candidate = {**prior, "evidence_digest": expected_evidence, "series": prior["series"] + rows}
    evaluate(successor, candidate)
    require(study_fingerprint(previous) == before and study_fingerprint(successor) == after,
            "workspace changed during staging")
    receipt = {
        "authority": "STAGED_ANALYTICAL_ONLY",
        "prior_packet_digest": expected_prior,
        "successor_evidence_digest": expected_evidence,
        "registration_digest": candidate["registration_digest"],
        "capture_sha256": hashlib.sha256(raw).hexdigest(),
        "candidate_packet_digest": canonical_digest(candidate),
        "appended_periods": [row["period"] for row in rows],
        "limit": "Reviewed local export only; no source acquisition, timestamp custody, or evidence promotion.",
    }
    return candidate, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("successor", type=Path)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--expected-prior", required=True)
    parser.add_argument("--expected-evidence", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        output = args.output.resolve()
        require(not any(output.is_relative_to(root.resolve()) for root in (args.previous, args.successor)),
                "stage output must be outside both workspaces")
        require(output != args.capture.resolve(), "stage output cannot replace capture")
        candidate, receipt = stage(args.previous, args.successor, args.capture.read_bytes(),
                                   args.expected_prior, args.expected_evidence)
        with output.open("x", encoding="utf-8") as handle:
            json.dump({"packet": candidate, "receipt": receipt}, handle, indent=2, allow_nan=False)
            handle.write("\n")
        print(json.dumps(receipt, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
