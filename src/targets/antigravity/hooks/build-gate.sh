#!/usr/bin/env bash
# Build entry gate (Antigravity): PreInvocation hook or --check preflight.
set -euo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

mode=hook
request=""
if [ "${1:-}" = --check ]; then
  mode=check
  if [ "${2:-}" = --direct ]; then request=--direct; fi
  INPUT=$(jq -n --arg cwd "$PWD" '{cwd: $cwd}')
else
  INPUT=$(cat)
  if [ "$(json_field .hookEventName)" != "PreInvocation" ]; then
    echo '{}'
    exit 0
  fi
  prompt=$(json_field .lastUserInput)
  invocation='^[[:space:]]*/(jellison:)?build([[:space:]]|$)'
  if [[ ! "$prompt" =~ $invocation ]]; then
    echo '{}'
    exit 0
  fi
  request=${prompt#"${BASH_REMATCH[0]}"}

  # PreInvocation fires before every model call in the turn while lastUserInput
  # still holds the slash command. Once this conversation has already entered
  # the build (status: building with matching agy-session), do not re-block on
  # mid-build edits to intent.md.
  conv_id=$(json_field .conversationId)
  if [ -n "$conv_id" ] && hook_feature; then
    review="$wt/docs/sdlc/$slug/review.md"
    if [ "$(review_field "$review" status)" = building ] &&
      [ "$(review_field "$review" agy-session)" = "$conv_id" ]; then
      echo '{}'
      exit 0
    fi
  fi
fi

refuse() {
  local msg="Build refused: $1"
  if [ "$mode" = check ]; then
    printf '%s\n' "$msg" >&2
    exit 1
  fi
  jq -n --arg r "$msg" '{injectSteps: [{errorMessage: {userMessage: $r}}], terminationBehavior: "terminate"}'
  exit 0
}

check_build_entry "/jellison:" \
  "Start an Antigravity session in the feature worktree (cd <feature-worktree> && agy), then run /jellison:build." "$request"

if [ "$mode" = hook ]; then
  echo '{}'
fi
