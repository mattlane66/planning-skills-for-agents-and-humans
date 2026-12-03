# Host-agent public source capture

The public investigation runner previously reopened exact originals only from GitHub and Hacker News. These sources are inappropriate for many research domains. An opt-in local replay adapter now lets a host agent supply minimized excerpts of public originals that it retrieved using domain-appropriate sources, while retaining the same ranking, inspection, review, continuation, and evidence boundaries.

A capture is **not** an independent retrieval, an authenticated original, a scientific replication, or a semantic model. The host agent must actually acquire and inspect relevant sources and record its external effort separately. The runner reports external acquisition cost and calls as unknown; its zero paid calls describe only the local replay. Do not copy raw or restricted source collections into a repository.

Prepare a local JSON file (maximum 200 records, 120 search routes):

```json
{
  "contract": "lur-public-snapshot-v1",
  "acquisition_basis": "PUBLIC_SOURCE_CAPTURE",
  "captured_at": "2026-12-03T10:00:00Z",
  "records": [
    {
      "source_ref": "https://example.org/field-report",
      "origin_ref": "https://example.org/field-report",
      "title": "Example public report",
      "excerpt": "Minimized and authorized content from a particular original.",
      "locator": "Section 2, paragraph 3"
    }
  ],
  "routes": [
    {"query": "domain specific query", "source_refs": ["https://example.org/field-report"]}
  ]
}
```

The example is illustrative, not a real source. A source must use an exact normalized public HTTPS reference, bounded sanitized text, a declared capture time, and explicit query membership. Shared origins are declared, not independently established. Use SYNTHETIC_FIXTURE for artificial controls; synthetic captures cannot attest observed episodes.

Use an explicit discovery plan containing the captured queries:

```sh
python lead-user-research/scripts/run_research.py --workspace study investigate --plan search.json --public-snapshot capture.json --preview
python lead-user-research/scripts/run_research.py --workspace study investigate --plan search.json --public-snapshot capture.json --allow-public-search --approve-plan-digest DIGEST
python lead-user-research/scripts/run_research.py --workspace study review-public
```

The plan binds the capture manifest digest and the per-source excerpt and locator digests. The replay makes no network requests and does not persist the raw excerpt or title in investigation receipts. Supply the bound excerpt digest as the review row's content_sha256 and the capture's locator. A successful match checks the integrity of the supplied excerpt, not the authenticity of the underlying website or the semantic judgment. The existing independent evidence and human decision gates remain.

The same opt-in adapter can be used in a later review-bound round. Each round is previewed and explicitly approved. The host's search and acquisition costs must be included in any matched-budget scientific comparison.

Acceptance fixtures test non-software source routing, exact approval, digest binding, no-network execution, refusal of synthetic observations, evidence preservation, stale capture and unavailable-query rejection. These are software fixtures, not a demonstrated improvement in natural research.
