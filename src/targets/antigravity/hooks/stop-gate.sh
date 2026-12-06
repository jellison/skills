#!/usr/bin/env bash
# Stop gate (Antigravity): registered in root hooks.json and scoped to the
# active build conversation via agy-session in review.md.
set -euo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

INPUT=$(cat)

# Do not block while background tasks or subagents are still running.
fully_idle=$(jq -r 'if has("fullyIdle") then (.fullyIdle | tostring) else "true" end' <<<"$INPUT")
if [ "$fully_idle" != "true" ]; then
  echo '{}'
  exit 0
fi

# Only hold normal turn completion; never trap cancellations, errors, or limits.
reason=$(json_field .terminationReason)
if [ -n "$reason" ] && [ "$reason" != "NO_TOOL_CALL" ]; then
  echo '{}'
  exit 0
fi

if ! hook_feature; then
  echo '{}'
  exit 0
fi

review="$wt/docs/sdlc/$slug/review.md"
if [ "$(review_field "$review" status)" != building ]; then
  echo '{}'
  exit 0
fi

conv_id=$(json_field .conversationId)
if [ -z "$conv_id" ] || [ "$(review_field "$review" agy-session)" != "$conv_id" ]; then
  echo '{}'
  exit 0
fi

note=""
if ! base=$(base_ref "$wt"); then
  base=""
  note="Skipped the check that the branch changes something outside docs/sdlc: $NO_DEFAULT_BRANCH."
fi
out=$(gate_failures "$wt" "$slug" "$base")
if [ -z "$out" ]; then
  echo '{}'
  exit 0
fi

jq -n --arg r "$(stop_gate_message "$slug" "$out" "$note")" '{decision: "continue", reason: $r}'
