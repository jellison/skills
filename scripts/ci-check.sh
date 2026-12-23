#!/usr/bin/env bash
# Structural checks for the Claude Code plugin, runnable in CI without an API
# key: generated bundles match src/, the manifests validate, the plugin loads
# cleanly, its inventory lists every skill, the agents, and the hook events,
# every hook script it names exists and is executable, and the session-start
# hook runs.
#
# Usage: scripts/ci-check.sh   (from anywhere; needs claude, jq, git, python3)
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
plugin=jellison
plugin_dir="$root/plugins/claude"
fail=0
pass() { printf 'ok    %s\n' "$*"; }
bad() { printf 'FAIL  %s\n' "$*"; fail=1; }

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Check the checkout even if the user already has jellison installed.
export CLAUDE_CONFIG_DIR="$tmp/claude"

# 0. Generated bundles match src/.
if python3 scripts/build.py --check >"$tmp/build.txt" 2>&1; then
  pass "scripts/build.py --check"
else
  cat "$tmp/build.txt"
  bad "scripts/build.py --check"
fi

# 1. Manifests and components validate, warnings included.
if claude plugin validate "$plugin_dir" --strict >"$tmp/validate.txt" 2>&1; then
  pass "claude plugin validate plugins/claude --strict"
else
  cat "$tmp/validate.txt"
  bad "claude plugin validate plugins/claude --strict"
fi

if claude plugin validate . --strict >"$tmp/validate-mp.txt" 2>&1; then
  pass "claude plugin validate . --strict (marketplace)"
else
  cat "$tmp/validate-mp.txt"
  bad "claude plugin validate . --strict (marketplace)"
fi

# 2. The plugin loads with no errors.
claude --plugin-dir "$plugin_dir" plugin list --json >"$tmp/list.json" 2>"$tmp/list.err" || true
entry=$(jq -c --arg p "$plugin@" '[.[] | select(.id | startswith($p))] | first // empty' "$tmp/list.json" 2>/dev/null || true)
if [ -z "$entry" ]; then
  cat "$tmp/list.json" "$tmp/list.err"
  bad "plugin list shows $plugin"
elif [ "$(jq '(.errors // []) | length' <<<"$entry")" -ne 0 ]; then
  jq -r '.errors[]' <<<"$entry"
  bad "$plugin loads without errors"
else
  pass "$plugin loads without errors ($(jq -r .id <<<"$entry"))"
fi

# 3. The inventory lists every skill, each agent, and each hook event.
claude --plugin-dir "$plugin_dir" plugin details "$plugin" >"$tmp/details.txt" 2>&1 || true
inventory_has() { # <section> <name>
  grep -E "^[[:space:]]*$1 \([0-9]+\)" "$tmp/details.txt" | grep -qw -- "$2"
}
for dir in "$plugin_dir"/skills/*/; do
  name=$(basename "$dir")
  if inventory_has Skills "$name"; then pass "inventory lists skill $name"; else bad "inventory lists skill $name"; fi
done
for file in "$plugin_dir"/agents/*.md; do
  name=$(basename "$file" .md)
  if inventory_has Agents "$name"; then pass "inventory lists agent $name"; else bad "inventory lists agent $name"; fi
done
for event in $(jq -r '.hooks | keys[]' "$plugin_dir/hooks/hooks.json"); do
  if inventory_has Hooks "$event"; then pass "inventory lists hook $event"; else bad "inventory lists hook $event"; fi
done
[ "$fail" -eq 0 ] || cat "$tmp/details.txt"

# 4. Every hook script named in hooks.json or in skill front matter exists
#    and is executable.
{
  jq -r '.. | objects | select(has("command")) | .command' "$plugin_dir/hooks/hooks.json"
  for skill in "$plugin_dir"/skills/*/SKILL.md; do
    awk 'NR == 1 && $0 != "---" { exit } NR > 1 && $0 == "---" { exit } /command:/' "$skill"
  done
} | grep -oE '\$\{CLAUDE_PLUGIN_ROOT\}"?/[^"'"'"' ]+' | sed -E 's/^\$\{CLAUDE_PLUGIN_ROOT\}"?\///' | sort -u >"$tmp/scripts.txt"
[ -s "$tmp/scripts.txt" ] || bad "found hook scripts to check"
while read -r script; do
  if [ -f "$plugin_dir/$script" ] && [ -x "$plugin_dir/$script" ]; then
    pass "hook script $script is executable"
  else
    bad "hook script $script exists and is executable"
  fi
done <"$tmp/scripts.txt"

# 5. A session starts with the plugin and its session-start hook runs.
claude --plugin-dir "$plugin_dir" --init-only --debug-file "$tmp/debug.log" </dev/null >"$tmp/init.txt" 2>&1 || true
if grep -q 'hooks/session-start.sh.*finished with status 0' "$tmp/debug.log" 2>/dev/null &&
  grep -q 'provided additionalContext' "$tmp/debug.log"; then
  pass "session-start hook runs and adds context"
else
  cat "$tmp/init.txt"
  grep -i 'hook' "$tmp/debug.log" 2>/dev/null | tail -20 || true
  bad "session-start hook runs and adds context"
fi

if [ "$fail" -ne 0 ]; then
  echo "ci-check: FAILED"
  exit 1
fi
echo "ci-check: all checks passed"
