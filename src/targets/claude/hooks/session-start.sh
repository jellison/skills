#!/usr/bin/env bash
# SessionStart (Claude Code): inject workflow guidance, default branch, and
# features in flight. Runs on startup, resume, clear, and compact.
set -euo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

INPUT=$(cat)

context=$(session_guidance \
  "/jellison:" \
  "It creates that worktree and enters it with EnterWorktree." \
  "Any agent that writes files works in its own worktree, so concurrent writers never share a checkout.")

repo_context=$(session_repo_context "/jellison:")
if [ -n "$repo_context" ]; then
  context+=$'\n\n'"$repo_context"
fi

jq -n --arg c "$context" '{hookSpecificOutput: {hookEventName: "SessionStart", additionalContext: $c}}'
