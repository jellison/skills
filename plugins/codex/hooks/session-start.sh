#!/usr/bin/env bash
# SessionStart (Codex CLI): inject workflow guidance, default branch, and
# features in flight.
set -euo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

INPUT=$(cat)

# shellcheck disable=SC2016 # $jellison: is Codex skill syntax.
context=$(session_guidance \
  '$jellison:' \
  "After approval use /cd <worktree> in the CLI or start codex -C <worktree> before building." \
  "Any agent that writes files works in its own worktree, so concurrent writers never share a checkout.")

# shellcheck disable=SC2016 # $jellison: is Codex skill syntax.
repo_context=$(session_repo_context '$jellison:')
if [ -n "$repo_context" ]; then
  context+=$'\n\n'"$repo_context"
fi

jq -n --arg c "$context" '{hookSpecificOutput: {hookEventName: "SessionStart", additionalContext: $c}}'
