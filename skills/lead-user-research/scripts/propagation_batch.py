#!/usr/bin/env python3
"""Collect a fixed approved batch of private longitudinal exports and stage a successor."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from propagation_ingest import stage_batch, read_capture, require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("successor", type=Path)
    parser.add_argument("--inbox", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--expected", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        output = args.output.resolve()
        require(not any(output.is_relative_to(root.resolve()) for root in
                        (args.previous, args.successor, args.inbox)),
                "output must be outside both workspaces and the export directory")
        require(output != args.manifest.resolve(), "output cannot replace the manifest")
        manifest = json.loads(read_capture(args.manifest))
        candidate, receipt = stage_batch(args.previous, args.successor, args.inbox, manifest, args.expected)
        with output.open("x", encoding="utf-8") as handle:
            json.dump({"packet": candidate, "receipt": receipt}, handle, indent=2, allow_nan=False)
            handle.write("\n")
        print(json.dumps(receipt, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
