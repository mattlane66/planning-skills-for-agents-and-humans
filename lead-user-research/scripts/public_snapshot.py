"""Replay explicitly supplied, minimized public source captures without network I/O."""
from __future__ import annotations

from datetime import datetime, timezone

from companion_methods import load
from social_research import SearchHit, normalize_primary_url, sanitize_text
from study_fingerprint import canonical_digest


def _text(value, label, maximum, secrets):
    if (not isinstance(value, str) or not value.strip() or len(value) > maximum
            or sanitize_text(value, secrets) != value):
        raise ValueError(f"Provide bounded, minimized {label}")
    return value


def _url(value, secrets):
    if (not isinstance(value, str) or not value.startswith("https://")
            or normalize_primary_url(value, secrets) != value):
        raise ValueError("Use exact normalized public HTTPS references")
    return value


class PublicSnapshot:
    """A local replay adapter, not an external search or proof of authenticity."""

    name = "public-snapshot"

    def __init__(self, path, secrets=()):
        value = load(path)
        fields = {"contract", "acquisition_basis", "captured_at", "records", "routes"}
        if not isinstance(value, dict) or set(value) != fields or value["contract"] != "lur-public-snapshot-v1":
            raise ValueError("Invalid public snapshot manifest")
        basis = value["acquisition_basis"]
        if basis not in ("PUBLIC_SOURCE_CAPTURE", "SYNTHETIC_FIXTURE"):
            raise ValueError("Declare the acquisition basis")
        stamp = datetime.fromisoformat(value["captured_at"])
        if stamp.tzinfo is None or stamp > datetime.now(timezone.utc):
            raise ValueError("Use a nonfuture offset-aware capture timestamp")
        records = value["records"]
        if not isinstance(records, list) or not 1 <= len(records) <= 200:
            raise ValueError("Provide 1–200 minimized public record captures")
        self.records, metadata = {}, {}
        for record in records:
            if not isinstance(record, dict) or set(record) != {"source_ref", "origin_ref", "title", "excerpt", "locator"}:
                raise ValueError("Invalid capture fields")
            ref = _url(record["source_ref"], secrets)
            origin = _url(record["origin_ref"], secrets)
            if ref in self.records:
                raise ValueError("Duplicate captured record")
            title = _text(record["title"], "title", 600, secrets)
            excerpt = _text(record["excerpt"], "excerpt", 1500, secrets)
            locator = _text(record["locator"], "locator", 500, secrets)
            if title == excerpt:
                raise ValueError("A title is not a content-bearing excerpt")
            self.records[ref] = SearchHit(ref, "public-snapshot", snippet=excerpt, title=title,
                                          original_url=origin if origin != ref else None,
                                          retrieval_kind="IMPORTED_SNAPSHOT")
            metadata[ref] = {"origin_ref": origin, "excerpt_sha256": canonical_digest(excerpt),
                             "locator_sha256": canonical_digest(locator)}
        routes = value["routes"]
        if not isinstance(routes, list) or not 1 <= len(routes) <= 120:
            raise ValueError("Provide 1–120 explicit captured search routes")
        self.routes = {}
        for row in routes:
            if not isinstance(row, dict) or set(row) != {"query", "source_refs"}:
                raise ValueError("Invalid captured route")
            query = _text(row["query"], "search query", 1200, secrets)
            refs = row["source_refs"]
            if query in self.routes or query.startswith(("record:", "thread:")):
                raise ValueError("Use distinct captured discovery queries")
            if (not isinstance(refs, list) or any(not isinstance(ref, str) or ref not in self.records for ref in refs)
                    or len(refs) != len(set(refs))):
                raise ValueError("Captured route refers to an unknown or duplicate source")
            self.routes[query] = refs
        self._receipt = {"contract": value["contract"], "packet_sha256": canonical_digest(value),
                         "acquisition_basis": basis, "captured_at": stamp.isoformat(),
                         "capture_metadata": metadata, "external_acquisition_cost": "UNKNOWN",
                         "external_acquisition_calls": "UNKNOWN", "execution": "LOCAL_REPLAY"}

    def snapshot_receipt(self):
        return self._receipt

    def supports_record(self, ref):
        return ref in self.records

    def accepts(self, query):
        if query.startswith("record:"):
            return self.supports_record(query[7:])
        return query in self.routes

    def search(self, query, limit):
        if query.startswith("record:"):
            ref = query[7:]
            return [self.records[ref]] if ref in self.records and limit else []
        return [self.records[ref] for ref in self.routes.get(query, [])[:limit]]
