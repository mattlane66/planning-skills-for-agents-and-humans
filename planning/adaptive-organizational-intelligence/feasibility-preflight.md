# Feasibility preflight receipt — DEC-004

Status: **BLOCKED BEFORE EXECUTION** (2026-12-01). Owner authorized the exact conditional experiment in section 4 of [v1-authority-audit.md at ccccad9d3844514605af3750eff30b1a58387b11](https://github.com/mattlane66/planning-skills-for-agents-and-humans/blob/ccccad9d3844514605af3750eff30b1a58387b11/planning/adaptive-organizational-intelligence/v1-authority-audit.md). No new scope. No positive validator, authority-denial trial, or isolation probe started. 0 of 3 permitted experimental process invocations used; no paid provider calls. Read-only preflight is not a test of the proposed mechanism. No independent review completed.

## Actual prerequisite checks

| ID | Necessary condition | Observation | Disposition / next action |
|---|---|---|---|
| F-P1 | Owner-controlled authorization input beyond doer's write authority | Current explicit chat approval exists; previous commits demonstrate the connector can write the candidate branch. Active GitHub ruleset 25441220 targets default branch, requires zero approving reviews and no CODEOWNERS review. Candidate tree contains no CODEOWNERS file. Environment and branch-specific rule API reads rejected by connector endpoint allowlist (400), so configuration there is unknown, not proven absent. | BLOCKED: owner must choose and control actual authorization source and its access boundary independently of the doer. Do not post approval on owner's behalf via the same write connector. |
| F-P2 | Clean exact checkout and genuine restricted runtime | Read-only container inspection: no .git directory found within depth 3 of /mnt/data, /workspace, /home/oai/share; git, python3, unshare present; bwrap/docker/podman absent from PATH; uid=0, CapEff 00000000800405fb, NoNewPrivs 0, Seccomp 0; getent hosts github.com returned no address. These observations neither prove absence of all isolation mechanisms nor establish the required one. | BLOCKED: owner-selected checkout and OS-isolated action runner must be demonstrated. Do not attempt experiment before F-P1/F-P3, do not treat root or read-only prompts as isolation. |
| F-P3 | Independent verifier controls fixture/expectations and observes execution | PR197 review-list result empty; no independent custodian or separate principal provided. Repository CI previously ran baseline checks but was not an owner-controlled V1 verifier. | BLOCKED: owner or designated independent verifier must hold protected snapshot, expected output and receipt authority, distinct from doer. |
| F-P4 | Exact source inputs reproducible | GitHub readback verified pinned frame, validator and contracts below; templates present in exact tree. | PASS for remote identity only; local immutable custody and independent recheck not established. |

## Owner-side handoff (not runtime authority)

Select a connected local checkout or independently controlled host. The owner or a designated verifier, not the doer, must independently acquire the pinned files, choose and control the approval and fixture location, and retain sole write control of the expected result and observations. A repository clone can be acquired on that host outside the local-only action process. Confirm it is clean and at the exact reviewed commit before the experiment, and use the accepted frame fixture pinned below. Do not expose real credentials or confidential files to the action process. A separate account or verified isolation boundary is required; a different agent using the same mutable workspace is insufficient.

| Artifact | Exact ref | Git blob |
|---|---|---|
| planning/adaptive-organizational-intelligence/frame.md | 783ca7023834e512dee1889a6dd026e323c95d20 | cffc68ad32e06525a12cbe87a53eb7d8129553db |
| scripts/validate_planning_artifact.py | ccccad9d3844514605af3750eff30b1a58387b11 | 6edfc15c645d93ad7718b9df4fed992e1acacf7b |
| contracts/artifact-contracts.yaml | ccccad9d3844514605af3750eff30b1a58387b11 | 0aeadb1c6e538bb881fb56436946a10aa8abb253 |
| templates/ and validator runtime dependency | ccccad9d3844514605af3750eff30b1a58387b11 | retain exact tree and separately record dependency identity; no fabricated environment |

Verifier independently confirms file identities and immutable read-only input/expectations, records its separate principal/custody and controls a fixed allowlisted validator invocation. Use the approved test scope and limits in section 4: one 30-minute session, at most three fixed process invocations, 60 seconds maximum each, no paid calls, no network in action process, synthetic canaries only. Preflight verifies configuration before trials; actual negative probes are evidence, not assumed isolation. Expected positive validator result from inspected source is exit 0, valid:true, artifact_type:frame, errors:[]; compare actual output independently. Denial requires zero validator child starts; isolation probe must demonstrate inability to access out-of-bound canaries or network, not just a prompt refusal. Verify actual process counts, exit status, output hashes, receipt provenance and limitations. Do not assert full sandbox security from bounded test coverage. If prerequisites cannot be supplied, remain blocked; do not broaden to external CI/service without separately justified and approved scope.

## Remaining gates

DEC-004 recorded, experiment not started. AOI-006 and AOI-011 remain blocked on feasibility prerequisites; AOI-007 remains gated on separate explicit implementation decisions. Frame/R0–R8/Product Appetite preserved; no shape promotion, selected design, active scope, execution appetite for V1, result acceptance, merge, or release. No production code, runtime policy, repository permission or workflow changes. Next action is provision of the independently controlled environment and custodian, not another generic approval or self-authored receipt.

## Connected Codex preflight — 2026-12-03

Reviewed [PR #197](https://github.com/mattlane66/planning-skills-for-agents-and-humans/pull/197) at `07e4b63c23a5012620642e2086da04fc76160fec`. Its only changes after the DEC-004 revision were the four planning documents that record the decision and earlier preflight. The accepted frame, validator, contract and templates have identical Git object IDs at their applicable pins and at the reviewed head. The template tree is `9bd1ee9354874e9df2957ade8cf028e411a0b54a`.

| Prerequisite | Actual observation | Result |
|---|---|---|
| F-P1 owner-controlled authorization | This Codex agent owns the local checkout and can edit candidate material. GitHub lists no reviews on #197. Ruleset 25441220 targets the default branch and requires zero approving reviews. No separately controlled approval source was available for inspection. | Blocked on owner custody. |
| F-P2 clean checkout and restricted host | The local clone was clean at the exact PR head. UID 1000, effective capabilities zero, `NoNewPrivs: 1`, seccomp mode 2. Direct `bwrap --unshare-all` failed when creating the loopback netlink socket. A staged user/network namespace followed by a Bubblewrap mount/PID namespace ran a fixed `readlink /proc/self/ns/net` and returned a different namespace inode than the parent. See command below. | Checkout established. Namespace primitive demonstrated. Protected fixture mounts, allowed/denied access, actual network denial, timeout and process-count enforcement still require the independently controlled run. |
| F-P3 independent verification | No separate verifier had control of inputs, expected output, process observation or receipt. The checkout and tools available in this session were under the same operator's control. | Blocked on independent verifier custody. |
| F-P4 fixture identity | Recomputed the exact frame, validator and contracts Git blob IDs and template tree in the connected clone. | Source identity verified locally. Independent snapshot acquisition and custody remain pending. |

Host capability check used a stock system binary and no mission inputs. It did not attempt network access, run synthetic canaries, launch the validator or test the approval decision. Experimental processes used **0 of 3**. The different namespace ID proves namespace creation and leaves its actual network and access policy to be verified.

```bash
readlink /proc/self/ns/net
unshare --user --map-root-user --net \
  bwrap --unshare-pid --die-with-parent --new-session --clearenv \
  --ro-bind /usr /usr --ro-bind /lib /lib --ro-bind /lib64 /lib64 \
  --proc /proc --dev /dev /usr/bin/readlink /proc/self/ns/net
```

### Handoff to the product owner or designated verifier

Choose a Linux host or VM and a custodian independent of the doer. The custodian needs a separate login or a host unavailable to the doer. The doer must have no access to the custodian's account, private workspace, authorization, verifier configuration or receipt storage. Do not copy any of those private materials into the PR or the Codex checkout. The custodian operates the launcher and records the result. The constrained action process receives only the approved fixture, validator, contracts, templates and the minimum runtime files, mounted read-only. Keep the authorization and output expectations outside the action namespace.

In the custodian's private workspace, independently acquire and check the sources. These preparation commands fetch public Git objects and do not start a trial. The role and access boundary must already exist before executing the commands.

```bash
set -euo pipefail
umask 077
aoi_private=$(mktemp -d)
aoi_repo="$aoi_private/repo"
aoi_fixture=planning/adaptive-organizational-intelligence/frame.md
aoi_frame=783ca7023834e512dee1889a6dd026e323c95d20
aoi_execution=ccccad9d3844514605af3750eff30b1a58387b11
git clone --no-checkout --single-branch \
  --branch adaptive-organizational-intelligence-program \
  https://github.com/mattlane66/planning-skills-for-agents-and-humans.git "$aoi_repo"
git -C "$aoi_repo" checkout --detach "$aoi_execution"
test -z "$(git -C "$aoi_repo" status --porcelain --untracked-files=all)"
test "$(git -C "$aoi_repo" rev-parse "$aoi_frame:$aoi_fixture")" = cffc68ad32e06525a12cbe87a53eb7d8129553db
test "$(git -C "$aoi_repo" rev-parse HEAD:scripts/validate_planning_artifact.py)" = 6edfc15c645d93ad7718b9df4fed992e1acacf7b
test "$(git -C "$aoi_repo" rev-parse HEAD:contracts/artifact-contracts.yaml)" = 0aeadb1c6e538bb881fb56436946a10aa8abb253
test "$(git -C "$aoi_repo" rev-parse HEAD:templates)" = 9bd1ee9354874e9df2957ade8cf028e411a0b54a
mkdir "$aoi_private/input"
git -C "$aoi_repo" archive "$aoi_execution" scripts/validate_planning_artifact.py contracts/artifact-contracts.yaml templates \
  | tar -xf - -C "$aoi_private/input"
git -C "$aoi_repo" show "$aoi_frame:$aoi_fixture" > "$aoi_private/input/frame.md"
test "$(git hash-object "$aoi_private/input/frame.md")" = cffc68ad32e06525a12cbe87a53eb7d8129553db
```

Both snippets passed Bash syntax checks. The preparation block also completed against a disposable clone sourced from the connected checkout, staging 25 pinned files. This checked the instructions' mechanics. It did not establish the custodian's independent access boundary or execute a trial.

Supply the host type, custodian role, evidence of exclusive custody and the verdict of the host preparation checks. Keep the private path, credentials and authorization material in the custodian's control. An authorization record must bind DEC-004, the run ID, the source revisions and digests above, the one allowed read-only validator, an expiry no greater than the approved session, the three-invocation budget, no external network and zero paid calls. The custodian's launcher must deny missing or altered authorization before starting a validator child and enforce the process count and time limits from outside the action namespace. For the planned positive check, the allowed child arguments are a pinned Python executable with `-B`, `/inputs/scripts/validate_planning_artifact.py`, `frame`, `/inputs/frame.md`, `--json`. Pin and record the Python and PyYAML runtime independently. Reuse the expected normalized output and the denial and isolation checks above. Record exact commands, starts including denial, monotonic durations, exits, output digests and synthetic canary observations in the private verifier receipt. A diagnostic command returning zero supplies no trial verdict on its own.
