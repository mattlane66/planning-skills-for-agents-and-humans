# Baseline remediation execution receipt — DEC-002

Authorized reference: 783ca7023834e512dee1889a6dd026e323c95d20, PFL-01. Exact head verified draft/unmerged before repair. Local git ls-remote still failed DNS resolution; registry.npmjs.org did not resolve; npm cache had no package entries. No local npm install or full test possible.

## Portal — generated, verified artifact, transfer blocked

Existing exact-head GitHub Actions run [46666141367](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/46666141367), minimum Node job 142708487413, generated portal artifact 15497130874. ZIP downloaded into the working container and read successfully. site/index.html bytes 5,542,551; SHA-256 dfefc3c7c1a7904581b4f15d300036d250fafa3e56ec4b63cf6c269a5480bec6; Git blob 49eb5add6ce447bb3e79dd43b26102d2aa81f7e4. Patch 53,312 bytes, SHA-256 afc0f7427aa1433a2a87f5c9d08dbccf68d46ed30d0cf76f6e013e07c9359ad7. Reconstructed full candidate from exact old blob fcce983f8a7e73314855a2124bd9888f1b2e6cc9 and actual CI log patch, checked all seven original lines and 190 replacement lines, then attempted transfer via create_blob and create_tree. Both returned h2 protocol error reading body from connection; after first attempt GitHub expected blob lookup returned 404 and PR remained unchanged. No portal commit made. Two attempts exhausted; do not retry same transfer path. A connected checkout with normal Git push or explicitly authorized alternative workflow is required. After lock changes regenerate for the new exact head rather than assuming old bytes remain valid. No hand editing of generated HTML, no workflow or check modification.

## Compatible dependency candidate

The latest Lead User Research draft [#195](https://github.com/mattlane66/planning-skills-for-agents-and-humans/pull/195) at exact 1fca9fb57726d2f9cd12631b853726c8c21d49dc contains existing security remediation entries. Its prior exact-head repo health run [46526743910](https://github.com/mattlane66/planning-skills-for-agents-and-humans/actions/runs/46526743910) passed, but that is not new-head or present-advisory evidence. Reused the complete site package-lock from that revision after confirming only undici record changed (7.30.0 → 7.30.2); site manifest identical. November upstream advisories including [GHSA-mqg3-3v4r-cm32](https://github.com/advisories/GHSA-mqg3-3v4r-cm32) require 7.30.2 rather than 7.30.1. MCP candidate copies exact resolved/integrity/dependency metadata for the following records, uses the corresponding compatible existing overrides and SDK patch range, and retains original root version and Zod 3.

| Record | Old | Candidate |
|---|---|---|
| node_modules/@hono/node-server | 2.0.11 | 2.1.6 |
| node_modules/@modelcontextprotocol/sdk | 1.32.0 | 1.32.2 |
| node_modules/body-parser | 2.3.0 | 2.4.0 |
| node_modules/body-parser/node_modules/content-type | 2.0.0 | 2.1.0 |
| node_modules/fast-uri | 3.1.8 | 3.1.9 |
| node_modules/hono | 4.13.13 | 4.13.18 |
| node_modules/qs | 6.16.0 | 6.16.1 |

Body-parser 2.4.0 depends on iconv-lite ^0.7.3, which is already locked at 0.7.3, and qs ^6.16.1, copied from the exact source. SDK 1.32.2 still declares Zod ^3.25 or ^4.0 and compatible dependency ranges. No package scripts, runtime source, verification thresholds, or unrelated project version changes. Reused registry metadata from an existing repo branch; did not run npm resolution or assert authenticity beyond inspected source. Exact combined lock consistency and security remain subject to unchanged npm ci/check/audit and all repo health jobs. No companion changes.

## Outstanding separate decisions and blockers

- Zod 3.25.76 unchanged. [GHSA-mrhx-c7xc-m3w5](https://github.com/advisories/GHSA-mrhx-c7xc-m3w5) requires 4.6.6 or higher per upstream. Existing Dependabot #159 and LUR #195 have Zod 4.6.7 candidates; review compatibility and behavior under separate explicit approval. Do not force migration or weaken audit.
- cross-spawn 7.0.6 unchanged. [GHSA-ghv9-86vm-4v8m](https://github.com/advisories/GHSA-ghv9-86vm-4v8m), updated 2026-12-01, identifies patched 7.x version 7.1.0, not guessed 7.0.7. [Upstream release](https://github.com/moxystudio/node-cross-spawn/releases/tag/v7.1.0) documents consequential Windows batch/argument semantics changes, so require review and Windows-sensitive acceptance. Registry metadata unavailable in this environment, #195 still locks 7.0.6. Do not invent lock integrity or assert patched.
- Full current repo health remains expected nonpassing until portal and residual security findings fixed; inspect actual candidate CI rather than assuming. No verified outcome claimed yet. Continue independent static review while blocked. V1 authority, trust/fixture custody, independent verification and runtime isolation unchanged.
