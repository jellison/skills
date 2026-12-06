#!/usr/bin/env bash
# Structural checks for the plugin, runnable in CI without an API key:
# the manifests validate, the plugin loads cleanly, its inventory lists every
# skill, the agent, and the hook events, every hook script it names exists and
# is executable, and the session-start hook runs.
#
# Usage: scripts/ci-check.sh   (from anywhere; needs claude, jq, and git)
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
plugin=jellison
fail=0
pass() { printf 'ok    %s\n' "$*"; }
bad() { printf 'FAIL  %s\n' "$*"; fail=1; }

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Check the checkout even if the user already has jellison installed.
export CLAUDE_CONFIG_DIR="$tmp/claude"

# 1. Manifests and components validate, warnings included.
if claude plugin validate . --strict >"$tmp/validate.txt" 2>&1; then
  pass "claude plugin validate . --strict"
else
  cat "$tmp/validate.txt"
  bad "claude plugin validate . --strict"
fi

# 2. The plugin loads with no errors.
claude --plugin-dir . plugin list --json >"$tmp/list.json" 2>"$tmp/list.err" || true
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

# 3. The inventory lists every skill, the agent, and each hook event.
claude --plugin-dir . plugin details "$plugin" >"$tmp/details.txt" 2>&1 || true
inventory_has() { # <section> <name>
  grep -E "^[[:space:]]*$1 \([0-9]+\)" "$tmp/details.txt" | grep -qw -- "$2"
}
for dir in skills/*/; do
  name=$(basename "$dir")
  if inventory_has Skills "$name"; then pass "inventory lists skill $name"; else bad "inventory lists skill $name"; fi
done
for file in agents/*.md; do
  name=$(basename "$file" .md)
  if inventory_has Agents "$name"; then pass "inventory lists agent $name"; else bad "inventory lists agent $name"; fi
done
for event in $(jq -r '.hooks | keys[]' hooks/hooks.json); do
  if inventory_has Hooks "$event"; then pass "inventory lists hook $event"; else bad "inventory lists hook $event"; fi
done
[ "$fail" -eq 0 ] || cat "$tmp/details.txt"

# 4. Every hook script named in hooks.json or in skill front matter exists
#    and is executable.
{
  jq -r '.. | objects | select(has("command")) | .command' hooks/hooks.json
  for skill in skills/*/SKILL.md; do
    awk 'NR == 1 && $0 != "---" { exit } NR > 1 && $0 == "---" { exit } /command:/' "$skill"
  done
} | grep -oE '\$\{CLAUDE_PLUGIN_ROOT\}"?/[^"'"'"' ]+' | sed -E 's/^\$\{CLAUDE_PLUGIN_ROOT\}"?\///' | sort -u >"$tmp/scripts.txt"
[ -s "$tmp/scripts.txt" ] || bad "found hook scripts to check"
while read -r script; do
  if [ -f "$script" ] && [ -x "$script" ]; then pass "hook script $script is executable"; else bad "hook script $script exists and is executable"; fi
done <"$tmp/scripts.txt"

# 5. A session starts with the plugin and its session-start hook runs.
claude --plugin-dir . --init-only --debug-file "$tmp/debug.log" </dev/null >"$tmp/init.txt" 2>&1 || true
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
