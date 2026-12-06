#!/usr/bin/env bash
# Stop gate (Codex CLI): registered on the plugin and scoped to the active
# build session via codex-session in review.md.
set -euo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

INPUT=$(cat)

running=$(jq '[.background_tasks // [] | .[]
  | select((.status // "running") | test("^(completed|failed|killed|cancelled|canceled|stopped|done)$") | not)]
  | length' <<<"$INPUT")
[ "$running" -eq 0 ] || exit 0

hook_feature || exit 0

review="$wt/docs/sdlc/$slug/review.md"
[ "$(review_field "$review" status)" = building ] || exit 0

session=$(json_field .session_id)
[ -n "$session" ] && [ "$(review_field "$review" codex-session)" = "$session" ] || exit 0

note=""
if ! base=$(base_ref "$wt"); then
  base=""
  note="Skipped the check that the branch changes something outside docs/sdlc: $NO_DEFAULT_BRANCH."
fi
out=$(gate_failures "$wt" "$slug" "$base")
if [ -z "$out" ]; then
  [ -z "$note" ] || jq -n --arg m "Build gate for '$slug' passed. $note" '{systemMessage: $m}'
  exit 0
fi

jq -n --arg r "$(stop_gate_message "$slug" "$out" "$note")" '{decision: "block", reason: $r}'
