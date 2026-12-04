"""Reconcile native research entry points against the declared acceptance inventory."""

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lead-user-research" / "scripts"))
from companion_methods import OPERATIONS as COMPANIONS, PINS
from paper_procedures import OPERATIONS as PAPERS
from quantitative_extensions import OPERATIONS as EXTENSIONS
from research_method import COMPANION_OPERATIONS, METHODS


class CapabilityInventoryTests(unittest.TestCase):
    def test_native_dispatch_coverage_and_pins(self):
        registry = json.loads((ROOT / "docs" / "reviews" / "research-capabilities.json").read_text())
        index = {row["id"]: row for row in registry["capabilities"]}
        self.assertEqual(len(index), len(registry["capabilities"]))
        self.assertEqual(PINS, registry["companion_pins"])
        operations = set(COMPANIONS) | set(PAPERS) | set(EXTENSIONS) | {"ward", "betweenness", "semantic_neighbors", "route_yield"}
        self.assertEqual(set(), (set(METHODS) | operations) - index.keys())
        for method, expected in COMPANION_OPERATIONS.items():
            listed = set(index[method]["executable_operations"])
            self.assertEqual(set(expected), listed, method)
