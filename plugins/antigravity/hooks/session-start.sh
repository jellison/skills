#!/usr/bin/env bash
# SessionStart (Antigravity): inject workflow guidance, session ID, default
# branch, and features in flight.
set -euo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

INPUT=$(cat)

# shellcheck disable=SC2016 # Markdown backticks, not command substitution.
context=$(session_guidance \
  "/jellison:" \
  "After approval, start a new Antigravity session inside that worktree before building." \
  'Any agent that writes files runs with `Workspace: "branch"`, so concurrent writers never share a checkout.')

conv_id=$(json_field .conversationId)
if [ -n "$conv_id" ]; then
  context+=$'\n\n'"## This session"$'\n\n'"Antigravity conversation ID: \`$conv_id\`."
fi

repo_context=$(session_repo_context "/jellison:")
if [ -n "$repo_context" ]; then
  context+=$'\n\n'"$repo_context"
fi

jq -n --arg c "$context" '{injectSteps: [{systemMessage: {systemMessage: $c}}]}'
