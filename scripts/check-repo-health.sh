#!/usr/bin/env bash
set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR" || exit 1

failures=0

fail() {
  echo "✗ $1" >&2
  failures=$((failures + 1))
}

pass() {
  echo "✓ $1"
}

check_file_exists() {
  local file="$1"
  if [[ -f "$file" ]]; then
    pass "Found: $file"
    return 0
  fi
  fail "Missing: $file"
  return 1
}

check_json() {
  local file="$1"
  check_file_exists "$file" || return
  if python3 -m json.tool "$file" >/dev/null; then
    pass "Valid JSON: $file"
  else
    fail "Invalid JSON: $file"
  fi
}

check_toml() {
  local file="$1"
  check_file_exists "$file" || return
  if python3 - "$file" <<'PY'
import pathlib
import sys
import tomllib

path = pathlib.Path(sys.argv[1])
tomllib.loads(path.read_text(encoding="utf-8"))
PY
  then
    pass "Valid TOML: $file"
  else
    fail "Invalid TOML: $file"
  fi
}

check_skill_frontmatter() {
  local file="$1"
  check_file_exists "$file" || return
  if python3 scripts/validate-frontmatter.py --kind skill "$file"; then
    pass "Valid skill frontmatter: $file"
  else
    fail "Invalid skill frontmatter: $file"
  fi
}

check_claude_command_frontmatter() {
  local file="$1"
  check_file_exists "$file" || return
  if python3 scripts/validate-frontmatter.py --kind command "$file"; then
    pass "Valid Claude command frontmatter: $file"
  else
    fail "Invalid Claude command frontmatter: $file"
  fi
}

SKILLS=()
while IFS= read -r skill || [[ -n "$skill" ]]; do
  [[ -n "$skill" ]] && SKILLS+=("$skill")
done < skill-inventory.txt

CLAUDE_COMMANDS=(
  plan wayfind frame shape criteria appetite sketch-shapes fit-check spike select-shape reconcile-sketch reconcile-planning-changes breadboard statechart dumplink
  kickoff feed-context present-plan check-drift reflect-breadboard
  lead-user lead-user-frame lead-user-discover lead-user-evidence lead-user-freeze lead-user-interpret lead-user-shape lead-user-decide lead-user-deliver
)

BUNDLED_CLAUDE_COMMANDS=(
  plan wayfind frame shape criteria appetite sketch-shapes fit-check spike select-shape reconcile-sketch reconcile-planning-changes breadboard
  kickoff feed-context present-plan check-drift reflect-breadboard
  lead-user lead-user-frame lead-user-discover lead-user-evidence lead-user-freeze lead-user-interpret lead-user-shape lead-user-decide lead-user-deliver
)

GEMINI_COMMANDS=(
  plan wayfind frame shape criteria appetite sketch-shapes fit-check spike breadboard select-shape reconcile-sketch reconcile-planning-changes statechart dumplink
  kickoff feed-context present-plan check-drift reflect-breadboard
  lead-user lead-user-frame lead-user-discover lead-user-evidence lead-user-freeze lead-user-interpret lead-user-shape lead-user-decide lead-user-deliver
)

TEMPLATES=(
  wayfinding-map wayfinding-ticket frame shaping sketch-reconciliation planning-change-reconciliation breadboard statechart interface-contracts executable-breadboard dumplink
  slices context-packet kickoff breadboard-reflection drift-check agent-run-log
  orchestration-plan spike decision-log appetite-card
)

DOCS=(
  README.md AGENTS.md GEMINI.md PLANNING-PUBLISHER.md ASSURANCE.md CHANGELOG.md LICENSE CONTRIBUTING.md SECURITY.md CODE_OF_CONDUCT.md
  site/README.md site/index.html site/package.json site/package-lock.json
  docs/start-here.md docs/guided-whiteboard-capture.md docs/agent-workflow.md docs/agent-context-feeding.md
  docs/agent-loop-design.md docs/full-modern-agent-workflow.md
  docs/dumplink-usage.md docs/claude-slash-commands.md docs/gemini-usage.md
  docs/claude-code-plugin.md docs/codex-plugin.md docs/codex-usage.md
  docs/agent-invocation-matrix.md docs/agent-run-records.md docs/using-in-a-product-repo.md
  docs/lifecycle-hooks.md docs/human-decision-gates.md docs/plan-quality-rubric.md
  docs/statechart-usage.md docs/sketch-reconciliation.md docs/visual-hot-reload.md
  docs/canvas-export.md docs/ci-health-workflow.md docs/claude-design-skill-tests.md
  docs/claude-design-workflow.md docs/claude-skills-installation.md
  docs/executable-breadboards.md docs/interface-contracts.md docs/loop-prompting.md
  docs/runtime-adapters.md docs/skill-activation-testing.md docs/skill-behavior-evals.md
  integrations/gemini/README.md
  implementation-context.md skill-inventory.txt skill-metadata.json
  examples/existing-codebase-drift/02-implementation-reality.md
  examples/existing-codebase-drift/03-breadboard-reflection.md
  examples/statechart-retry-workflow/01-accepted-breadboard.md
  examples/statechart-retry-workflow/02-derived-statechart.md
  examples/sketch-reconciliation/README.md
  examples/sketch-reconciliation/02-availability-sketch.svg
  examples/sketch-reconciliation/03-reconciliation.md
  examples/solution-first-shaping/README.md
  examples/guided-whiteboard-capture/README.md
  examples/guided-whiteboard-capture/01-rough-whiteboard.svg
  examples/guided-whiteboard-capture/01-guided-tour.md
  examples/guided-whiteboard-capture/02-candidate-breadboard.md
  examples/guided-whiteboard-capture/03-private-review.md
)

check_file_exists requirements-dev.txt
check_file_exists scripts/release.py
check_file_exists scripts/publish-shaped-work.py
check_file_exists scripts/publish_shaped_work.py
check_file_exists scripts/planning_publisher_ext.py
check_file_exists scripts/planning_publisher_contract.py
check_file_exists scripts/validate-behavior-report.py
check_file_exists .github/dependabot.yml
check_file_exists .github/pull_request_template.md
check_file_exists .github/ISSUE_TEMPLATE/bug.yml
check_file_exists .github/ISSUE_TEMPLATE/improvement.yml

echo "Checking uploadable Claude skills..."
if python3 -m unittest discover -s tests -p 'test_*.py' -v && python3 scripts/build_claude_skills.py; then
  pass "Claude upload packager tests and package validation passed"
else
  fail "Claude upload packager tests or package validation failed"
fi

echo "Checking manifests and licensing..."
check_json .claude-plugin/plugin.json
check_json .codex-plugin/plugin.json
check_json .agents/plugins/marketplace.json
check_json visualizer/package.json
check_json skill-metadata.json
check_file_exists .agent-orchestration.yaml
check_file_exists LICENSE
check_file_exists visualizer/package-lock.json
if python3 - <<'PY'
import json
import pathlib

root = pathlib.Path.cwd().resolve()
codex = json.loads((root / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
marketplace = json.loads((root / ".agents/plugins/marketplace.json").read_text(encoding="utf-8"))

skills_path = (root / codex["skills"]).resolve()
if not skills_path.is_dir() or root not in (skills_path, *skills_path.parents):
    raise SystemExit("Codex skills path is missing or outside the plugin root")

inventory = [line.strip() for line in (root / "skill-inventory.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
if len(inventory) != len(set(inventory)):
    raise SystemExit("skill-inventory.txt contains duplicates")
packaged = sorted(path.parent.name for path in skills_path.glob("*/SKILL.md"))
if packaged != sorted(inventory):
    raise SystemExit(f"Codex skill inventory mismatch: expected {sorted(inventory)}, found {packaged}")

matching = [plugin for plugin in marketplace["plugins"] if plugin.get("name") == codex["name"]]
if len(matching) != 1:
    raise SystemExit("Marketplace must contain exactly one entry matching the Codex plugin name")
source = matching[0].get("source", {})
if source.get("source") != "local":
    raise SystemExit("Repo marketplace entry must use a local source")
source_value = source.get("path")
if not isinstance(source_value, str) or not source_value.startswith("./"):
    raise SystemExit("Marketplace source path must be an explicit ./-prefixed string")
source_path = (root / source_value).resolve()
if source_path != root:
    raise SystemExit(f"Marketplace source should resolve to plugin root, found {source_path}")
PY
then
  pass "Codex plugin inventory and marketplace paths resolve"
else
  fail "Codex plugin inventory or marketplace paths are invalid"
fi

echo
echo "Checking canonical and packaged skills..."
for skill in "${SKILLS[@]}"; do
  check_skill_frontmatter "$skill/SKILL.md"
  check_skill_frontmatter "skills/$skill/SKILL.md"
done
if python3 - <<'PY'
import json
import pathlib

root = pathlib.Path.cwd()
inventory = [line.strip() for line in (root / "skill-inventory.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
metadata = json.loads((root / "skill-metadata.json").read_text(encoding="utf-8"))
if set(metadata) != set(inventory):
    raise SystemExit(
        f"Skill metadata inventory mismatch; missing={sorted(set(inventory) - set(metadata))}, "
        f"extra={sorted(set(metadata) - set(inventory))}"
    )

for skill in inventory:
    entry = metadata[skill]
    if set(entry) != {"title", "description"} or not all(isinstance(entry[key], str) and entry[key].strip() for key in entry):
        raise SystemExit(f"Invalid canonical metadata for {skill}")
    lines = (root / skill / "SKILL.md").read_text(encoding="utf-8").splitlines()
    try:
        end = lines[1:].index("---") + 1
    except ValueError as exc:
        raise SystemExit(f"Missing frontmatter for {skill}") from exc
    fields = {}
    for line in lines[1:end]:
        if ":" not in line or line[0].isspace():
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if value.startswith('"') and value.endswith('"'):
            value = json.loads(value)
        fields[key.strip()] = value
    if fields.get("name") != skill:
        raise SystemExit(f"Frontmatter name mismatch for {skill}")
    if fields.get("description") != entry["description"]:
        raise SystemExit(f"Frontmatter description drift for {skill}")

mcp_source = (root / "mcp-server/src/server.ts").read_text(encoding="utf-8")
if "skill-metadata.json" not in mcp_source:
    raise SystemExit("MCP server does not load canonical skill metadata")
PY
then
  pass "Canonical skill metadata matches root frontmatter and feeds MCP"
else
  fail "Canonical skill metadata drifted across consumer surfaces"
fi
if bash scripts/sync-packaged-skills.sh --check; then
  pass "All packaged skills match their canonical root skills"
else
  fail "One or more packaged skills differ from their canonical root skills"
fi

echo
echo "Checking portable plugin manifest..."
check_json "plugin.json"
check_json "mcp.json"

echo
echo "Checking command wrappers..."
for command in "${CLAUDE_COMMANDS[@]}"; do
  check_claude_command_frontmatter ".claude/commands/$command.md"
done
if grep -ERq '(^|[^A-Za-z])(MultiEdit|LS)([^A-Za-z]|$)' .claude/commands hooks docs/lifecycle-hooks.md; then
  fail "Retired Claude tool names remain in commands or hooks"
else
  pass "Commands and hooks use current Claude tool names"
fi
for command in "${GEMINI_COMMANDS[@]}"; do
  check_toml ".gemini/commands/$command.toml"
done

echo
echo "Checking templates and orchestration references..."
for template in "${TEMPLATES[@]}"; do
  check_file_exists "templates/$template.md"
done
if python3 - <<'PY'
import pathlib
import re

manifest = pathlib.Path(".agent-orchestration.yaml").read_text(encoding="utf-8")
artifacts = manifest.split("\nartifacts:\n", 1)[1].split("\nhooks:\n", 1)[0]
paths = re.findall(r"^  [a-z_]+:\s+([^\s]+)$", artifacts, flags=re.MULTILINE)
missing = [path for path in paths if not pathlib.Path(path).is_file()]
if missing:
    raise SystemExit("Missing orchestration artifacts: " + ", ".join(missing))
mcp_source = pathlib.Path("mcp-server/src/server.ts").read_text(encoding="utf-8")
not_exposed = [path for path in paths if path not in mcp_source]
if not_exposed:
    raise SystemExit("Orchestration artifacts missing from MCP: " + ", ".join(not_exposed))
PY
then
  pass "Every orchestration artifact resolves and is exposed through MCP"
else
  fail "One or more orchestration artifacts are missing or absent from MCP"
fi

echo
echo "Checking documentation and discovery surfaces..."
for file in "${DOCS[@]}"; do
  check_file_exists "$file"
done
for required in "docs/start-here.md" "dumplink" "MIT"; do
  if grep -q "$required" README.md; then
    pass "README includes $required"
  else
    fail "README is missing $required"
  fi
done
if grep -q "statechart" AGENTS.md \
  && grep -q "skill: statechart" .agent-orchestration.yaml \
  && grep -q "templates/statechart.md" mcp-server/src/server.ts \
  && grep -q "statechart" .codex-plugin/plugin.json \
  && grep -q "statechart" skill-inventory.txt; then
  pass "Statechart is discoverable across canonical consumer surfaces"
else
  fail "Statechart is missing from one or more canonical consumer surfaces"
fi
if grep -q "sketch-reconciliation" AGENTS.md \
  && grep -q "skill: sketch-reconciliation" .agent-orchestration.yaml \
  && grep -q "templates/sketch-reconciliation.md" mcp-server/src/server.ts \
  && grep -q "sketch-reconciliation" .codex-plugin/plugin.json \
  && grep -q "sketch-reconciliation" skill-inventory.txt \
  && grep -q "reconcile-sketch" docs/claude-slash-commands.md; then
  pass "Sketch reconciliation is discoverable across canonical consumer surfaces"
else
  fail "Sketch reconciliation is missing from one or more canonical consumer surfaces"
fi
if grep -q "wayfinding" AGENTS.md \
  && grep -q "skill: wayfinding" .agent-orchestration.yaml \
  && grep -q "templates/wayfinding-map.md" mcp-server/src/server.ts \
  && grep -q "wayfinding" .codex-plugin/plugin.json \
  && grep -q "wayfinding" skill-inventory.txt \
  && grep -q "/wayfind" docs/claude-slash-commands.md; then
  pass "Wayfinding is discoverable across canonical consumer surfaces"
else
  fail "Wayfinding is missing from one or more canonical consumer surfaces"
fi
if grep -q "Appetite card" AGENTS.md \
  && grep -q "^  appetite:" .agent-orchestration.yaml \
  && grep -q "templates/appetite-card.md" mcp-server/src/server.ts \
  && grep -q "appetite-card.md" shaping/SKILL.md \
  && grep -q "/appetite" docs/claude-slash-commands.md \
  && grep -q "/appetite" docs/gemini-usage.md \
  && grep -q "### Appetite" docs/codex-usage.md; then
  pass "Appetite is discoverable and gated across canonical consumer surfaces"
else
  fail "Appetite is missing from one or more canonical consumer surfaces"
fi
if grep -q "Exploration is fluid" AGENTS.md \
  && grep -q "collaborative:" .agent-orchestration.yaml \
  && grep -q "gated:" .agent-orchestration.yaml \
  && grep -q "Start from S" shaping/SKILL.md \
  && grep -q "/spike" docs/claude-slash-commands.md \
  && grep -q "/spike" docs/gemini-usage.md \
  && grep -q "S-first" docs/codex-usage.md; then
  pass "Fluid shaping and gated promotion are discoverable across runtime surfaces"
else
  fail "Fluid shaping or gated promotion is missing from one or more runtime surfaces"
fi
if grep -q "watch-planning-diagrams.sh" README.md \
  && grep -q "watch-planning-diagrams.sh" docs/visual-hot-reload.md \
  && [[ -f visualizer/src/server.mjs ]] \
  && [[ -f visualizer/test/viewer.test.mjs ]]; then
  pass "Visual hot-reload viewer is documented and testable"
else
  fail "Visual hot-reload viewer is incomplete or undiscoverable"
fi
if python3 scripts/check-local-links.py; then
  pass "Local Markdown links resolve"
else
  fail "One or more local Markdown links are broken"
fi

echo
echo "Checking version parity..."
if python3 - <<'PY'
import json

with open("plugin.json", encoding="utf-8") as f:
    portable = json.load(f)["version"]
with open(".claude-plugin/plugin.json", encoding="utf-8") as f:
    claude = json.load(f)["version"]
with open(".codex-plugin/plugin.json", encoding="utf-8") as f:
    codex = json.load(f)["version"]
with open("mcp-server/package.json", encoding="utf-8") as f:
    mcp = json.load(f)["version"]
with open("mcp-server/package-lock.json", encoding="utf-8") as f:
    mcp_lock_payload = json.load(f)
mcp_lock = mcp_lock_payload["version"]
mcp_lock_root = mcp_lock_payload["packages"][""]["version"]
if len({portable, claude, codex, mcp, mcp_lock, mcp_lock_root}) != 1:
    raise SystemExit(
        f"Version mismatch: Portable={portable}, Claude={claude}, Codex={codex}, MCP={mcp}, "
        f"MCP lock={mcp_lock}, MCP lock root={mcp_lock_root}"
    )
PY
then
  pass "Claude, Codex, and MCP versions match"
else
  fail "Claude, Codex, and MCP versions do not match"
fi

echo
echo "Checking hooks and contract fixtures..."
check_file_exists hooks/planning-ripple.sh
check_file_exists hooks/pre-build-context-check.sh
check_file_exists hooks/planning-drift-check.sh
for executable in scripts/*.sh hooks/*.sh; do
  if [[ -x "$executable" ]]; then
    pass "Executable: $executable"
  else
    fail "Not executable: $executable"
  fi
  if bash -n "$executable"; then
    pass "Shell syntax: $executable"
  else
    fail "Shell syntax: $executable"
  fi
done
if shellcheck scripts/*.sh hooks/*.sh; then
  pass "ShellCheck passes for scripts and hooks"
else
  fail "ShellCheck failed; install requirements-dev.txt and fix the diagnostics"
fi
if actionlint -color; then
  pass "GitHub Actions workflows pass actionlint"
else
  fail "actionlint failed; install requirements-dev.txt and fix the diagnostics"
fi
hook_payload='{"tool_name":"Bash","tool_input":{"command":"npm run build"}}'
hook_output="$(printf '%s' "$hook_payload" | hooks/pre-build-context-check.sh 2>/dev/null)"
if HOOK_OUTPUT="$hook_output" python3 - <<'PY'
import json
import os

payload = json.loads(os.environ["HOOK_OUTPUT"])
output = payload["hookSpecificOutput"]
assert output["hookEventName"] == "PreToolUse"
assert "Pre-build context check" in output["additionalContext"]
PY
then
  pass "Pre-build hook emits Claude-visible JSON and remains non-blocking by default"
else
  fail "Pre-build hook should emit valid Claude-visible JSON in default mode"
fi
planning_payload='{"tool_name":"Write","tool_input":{"file_path":"/tmp/project/planning/execution-graph.yaml"}}'
if [[ -z "$(printf '%s' "$planning_payload" | hooks/pre-build-context-check.sh 2>&1)" ]]; then
  pass "Absolute planning paths do not trigger implementation reminders"
else
  fail "Absolute planning paths should not trigger implementation reminders"
fi
strict_status=0
printf '%s' "$hook_payload" | PLANNING_HOOK_STRICT=1 hooks/pre-build-context-check.sh >/dev/null 2>&1 || strict_status=$?
if [[ "$strict_status" -eq 2 ]]; then
  pass "Pre-build hook blocks with exit 2 only in strict mode"
else
  fail "Pre-build hook strict mode should exit 2"
fi
if bash scripts/check-golden-evals.sh; then
  pass "Contract fixture checks passed"
else
  fail "Contract fixture checks failed"
fi

echo
echo "Building generated Claude bundle..."
if ./scripts/build-claude-plugin.sh >/dev/null; then
  for skill in "${SKILLS[@]}"; do
    check_file_exists "dist/claude-code-plugin/skills/$skill/SKILL.md"
  done
  for command in "${BUNDLED_CLAUDE_COMMANDS[@]}"; do
    check_claude_command_frontmatter "dist/claude-code-plugin/commands/$command.md"
    # Match the installed plugin's literal runtime variable.
    # shellcheck disable=SC2016
    if grep -q '\${CLAUDE_PLUGIN_ROOT}' "dist/claude-code-plugin/commands/$command.md"; then
      pass "Bundle-local references: commands/$command.md"
    else
      fail "Bundled command lacks a bundle-local source reference: commands/$command.md"
    fi
  done
  for duplicate in statechart dumplink; do
    if [[ -e "dist/claude-code-plugin/commands/$duplicate.md" ]]; then
      fail "Bundled command duplicates the $duplicate directory skill"
    else
      pass "No duplicate bundled command: $duplicate"
    fi
  done
  check_file_exists dist/claude-code-plugin/AGENTS.md
  check_file_exists dist/claude-code-plugin/PLANNING-PUBLISHER.md
  check_file_exists dist/claude-code-plugin/scripts/publish-shaped-work.py
  check_file_exists dist/claude-code-plugin/scripts/publish_shaped_work.py
  check_file_exists dist/claude-code-plugin/scripts/planning_publisher_ext.py
  check_file_exists dist/claude-code-plugin/scripts/planning_publisher_contract.py
  check_file_exists dist/claude-code-plugin/LICENSE
  check_file_exists dist/claude-code-plugin/.agent-orchestration.yaml
  check_file_exists dist/claude-code-plugin/docs/agent-context-feeding.md
  check_file_exists dist/claude-code-plugin/docs/agent-run-records.md
  check_file_exists dist/claude-code-plugin/docs/human-decision-gates.md
  check_file_exists dist/claude-code-plugin/docs/lifecycle-hooks.md
  check_file_exists dist/claude-code-plugin/docs/loop-prompting.md
  for template in "${TEMPLATES[@]}"; do
    check_file_exists "dist/claude-code-plugin/templates/$template.md"
  done
  check_file_exists dist/claude-code-plugin/hooks/planning-ripple.sh
  check_file_exists dist/claude-code-plugin/hooks/pre-build-context-check.sh
  check_file_exists dist/claude-code-plugin/hooks/planning-drift-check.sh
  check_file_exists dist/claude-code-plugin/skills/breadboarding/references/behavior-tracing-and-verification.md
  check_file_exists dist/claude-code-plugin/skills/breadboarding/references/notation-rendering-and-slicing.md
  check_file_exists dist/claude-code-plugin/skills/dumplink/NOTICE.md
  check_file_exists dist/claude-code-plugin/examples/sketch-reconciliation/README.md
  check_file_exists dist/claude-code-plugin/examples/solution-first-shaping/README.md
  if python3 - <<'PY'
import pathlib
import re

bundle = pathlib.Path("dist/claude-code-plugin")
documents = sorted(bundle.rglob("*.md"))
pattern = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([A-Za-z0-9._/-]+)")
missing = []
for document in documents:
    text = document.read_text(encoding="utf-8")
    for relative in pattern.findall(text):
        relative = relative.rstrip(".,;:")
        if not (bundle / relative).exists():
            missing.append(f"{document.relative_to(bundle)} -> {relative}")
if missing:
    raise SystemExit("Missing bundle-local references: " + ", ".join(sorted(set(missing))))

required_rewrites = {
    bundle / "AGENTS.md": ["${CLAUDE_PLUGIN_ROOT}/.agent-orchestration.yaml", "${CLAUDE_PLUGIN_ROOT}/docs/agent-context-feeding.md", "${CLAUDE_PLUGIN_ROOT}/hooks/"],
    bundle / "skills/sketch-reconciliation/SKILL.md": ["${CLAUDE_PLUGIN_ROOT}/templates/sketch-reconciliation.md"],
    bundle / "skills/wayfinding/SKILL.md": ["${CLAUDE_PLUGIN_ROOT}/AGENTS.md"],
    bundle / "commands/lead-user-interpret.md": ["${CLAUDE_PLUGIN_ROOT}/skills/lead-user-research/prompts/phase-e-interpret.md"],
    bundle / "skills/lead-user-research/prompts/phase-g-decide.md": ["${CLAUDE_PLUGIN_ROOT}/skills/lead-user-research/scripts/render_decision_brief.py"],
}
for document, expected in required_rewrites.items():
    text = document.read_text(encoding="utf-8")
    absent = [value for value in expected if value not in text]
    if absent:
        raise SystemExit(f"Missing rewritten references in {document}: {absent}")

bare_lead_user_refs = []
for document in bundle.glob("commands/lead-user*.md"):
    for line_number, line in enumerate(document.read_text(encoding="utf-8").splitlines(), start=1):
        if "lead-user-research/" in line and "${CLAUDE_PLUGIN_ROOT}/skills/lead-user-research/" not in line:
            bare_lead_user_refs.append(f"{document.relative_to(bundle)}:{line_number}")
if bare_lead_user_refs:
    raise SystemExit(
        "Bare Lead User repository paths remain in bundled commands: "
        + ", ".join(bare_lead_user_refs)
    )

for project_document in [
    bundle / "AGENTS.md",
    bundle / "skills/shaping/SKILL.md",
    bundle / "skills/feed-planning-context/SKILL.md",
]:
    text = project_document.read_text(encoding="utf-8")
    if "${CLAUDE_PLUGIN_ROOT}/AGENTS.md" in text:
        raise SystemExit(f"Target-project AGENTS.md was incorrectly rebound in {project_document}")

link_pattern = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
broken_links = []
for document in documents:
    for raw_target in link_pattern.findall(document.read_text(encoding="utf-8")):
        target = raw_target.strip().strip("<>")
        if (
            not target
            or target.startswith(("http://", "https://", "mailto:", "#"))
            or "${CLAUDE_PLUGIN_ROOT}" in target
        ):
            continue
        target = target.split("#", 1)[0].split("?", 1)[0]
        if target:
            candidate = (document.parent / target).resolve()
            if bundle.resolve() not in candidate.parents or not candidate.exists():
                broken_links.append(f"{document.relative_to(bundle)} -> {raw_target}")
if broken_links:
    raise SystemExit("Broken bundled Markdown links: " + ", ".join(broken_links))
PY
  then
    pass "Claude bundle support references are self-contained"
  else
    fail "Claude bundle has missing or non-local support references"
  fi
  check_json dist/claude-code-plugin/.claude-plugin/plugin.json
else
  fail "Claude plugin bundle failed to build"
fi

echo
echo "Checking Python dependencies..."
if python3 -m pip_audit --strict --cache-dir "${TMPDIR:-/tmp}/planning-skills-pip-audit-cache" -r requirements-dev.txt; then
  pass "Python validation dependencies pass vulnerability audit"
else
  fail "Python validation dependency audit failed"
fi

echo
echo "Checking interactive documentation portal..."
if command -v npm >/dev/null 2>&1; then
  # Each package intentionally gets an isolated subshell environment.
  # shellcheck disable=SC2030,SC2031
  if (
    export NPM_CONFIG_CACHE="${TMPDIR:-/tmp}/planning-skills-npm-cache"
    cd site &&
    npm ci --ignore-scripts &&
    npm run check &&
    npm audit --audit-level=moderate &&
    git diff --exit-code -- index.html
  ); then
    pass "Documentation portal installs, rebuilds reproducibly, passes tests, and passes dependency audit"
  else
    fail "Documentation portal verification failed"
  fi
else
  fail "npm is required to verify the documentation portal"
fi

echo
echo "Checking visual hot-reload viewer..."
if command -v npm >/dev/null 2>&1; then
  # Each package intentionally gets an isolated subshell environment.
  # shellcheck disable=SC2030,SC2031
  if (
    export NPM_CONFIG_CACHE="${TMPDIR:-/tmp}/planning-skills-npm-cache"
    cd visualizer &&
    npm ci --ignore-scripts &&
    npm run check &&
    npm audit --audit-level=moderate
  ); then
    pass "Visual viewer installs, passes tests, and passes dependency audit"
  else
    fail "Visual viewer verification failed"
  fi
else
  fail "npm is required to verify the visual viewer"
fi

echo
echo "Checking MCP server..."
if command -v npm >/dev/null 2>&1; then
  # Each package intentionally gets an isolated subshell environment.
  # shellcheck disable=SC2030,SC2031
  if (
    export NPM_CONFIG_CACHE="${TMPDIR:-/tmp}/planning-skills-npm-cache"
    cd mcp-server &&
    npm ci --ignore-scripts &&
    npm run check &&
    npm audit --audit-level=moderate
  ); then
    pass "MCP server installs, builds, passes tests, and passes dependency audit"
  else
    fail "MCP server verification failed"
  fi
else
  fail "npm is required to verify the MCP server"
fi

echo
if [[ "$failures" -eq 0 ]]; then
  echo "Repo health check passed."
else
  echo "Repo health check failed with $failures issue(s)." >&2
  exit 1
fi
