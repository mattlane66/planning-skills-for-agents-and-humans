#!/usr/bin/env python3
"""Stage a private append-only forecast packet from reviewed observation exports."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import stat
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


MAX_CAPTURE_BYTES = 4 * 1024 * 1024
MAX_BATCH_BYTES = 16 * 1024 * 1024
MAX_CAPTURES = 32


def read_capture(path):
    """Read a bounded regular file without following symlinks or blocking on FIFOs."""
    require(not path.is_symlink(), "capture must not be a symlink")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as handle:
        metadata = os.fstat(handle.fileno())
        require(stat.S_ISREG(metadata.st_mode) and metadata.st_size <= MAX_CAPTURE_BYTES,
                "capture must be a bounded regular file")
        raw = handle.read(MAX_CAPTURE_BYTES + 1)
        require(len(raw) <= MAX_CAPTURE_BYTES, "capture exceeds size limit")
    return raw


def collect_batch(inbox, manifest, expected_manifest):
    """Acquire an exact reviewed local export batch, never scan or contact a provider."""
    require(isinstance(manifest, dict) and set(manifest) == {
        "schema", "prior_packet_digest", "successor_evidence_digest", "captures"
    } and manifest["schema"] == "lur-reviewed-export-batch-v1", "invalid reviewed batch manifest")
    require(canonical_digest(manifest) == expected_manifest, "batch manifest digest mismatch")
    require(all(isinstance(manifest[k], str) and re.fullmatch(r"sha256:[0-9a-f]{64}", manifest[k])
                for k in ("prior_packet_digest", "successor_evidence_digest")), "invalid bound study digest")
    files = manifest["captures"]
    require(isinstance(files, list) and 1 <= len(files) <= MAX_CAPTURES, "invalid capture count")
    require(not inbox.is_symlink() and inbox.is_dir(), "require a private local export directory")
    require(os.name != "posix" or not inbox.stat().st_mode & 0o077, "export directory must be private")
    names, digests, rows, receipts = set(), set(), [], []
    total = 0
    for item in files:
        require(isinstance(item, dict) and set(item) == {"filename", "sha256"}, "invalid capture manifest row")
        name, digest = item["filename"], item["sha256"]
        require(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,120}\.csv", name)
                and name not in names, "invalid or repeated capture filename")
        require(isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest) and digest not in digests,
                "invalid or duplicate capture digest")
        names.add(name)
        digests.add(digest)
        raw = read_capture(inbox / name)
        total += len(raw)
        require(total <= MAX_BATCH_BYTES, "batch exceeds byte limit")
        require(hashlib.sha256(raw).hexdigest() == digest, "capture checksum mismatch")
        captured = parse_capture(raw)
        require(not rows or captured[0]["period"] > rows[-1]["period"],
                "batch captures must be in increasing non-overlapping calendar order")
        rows.extend(captured)
        receipts.append({"filename": name, "sha256": digest, "bytes": len(raw),
                         "periods": [r["period"] for r in captured]})
    return rows, receipts


def stage(previous, successor, raw, expected_prior, expected_evidence):
    candidate, receipt = stage_rows(previous, successor, parse_capture(raw), expected_prior, expected_evidence)
    return candidate, {**receipt, "capture_sha256": hashlib.sha256(raw).hexdigest()}


def stage_batch(previous, successor, inbox, manifest, expected_manifest):
    rows, captures = collect_batch(Path(inbox), manifest, expected_manifest)
    candidate, receipt = stage_rows(previous, successor, rows, manifest["prior_packet_digest"],
                                    manifest["successor_evidence_digest"])
    return candidate, {**receipt, "manifest_digest": expected_manifest, "captures": captures,
                       "collection_basis": "EXACT_REVIEWED_LOCAL_EXPORT_BATCH"}


def stage_rows(previous, successor, rows, expected_prior, expected_evidence):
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
    require(isinstance(rows, list) and rows and all(a["period"] < b["period"] for a,b in zip(rows,rows[1:])),
            "staged periods must be unique and increasing")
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
        candidate, receipt = stage(args.previous, args.successor, read_capture(args.capture),
                                   args.expected_prior, args.expected_evidence)
        with output.open("x", encoding="utf-8") as handle:
            json.dump({"packet": candidate, "receipt": receipt}, handle, indent=2, allow_nan=False)
            handle.write("\n")
        print(json.dumps(receipt, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
