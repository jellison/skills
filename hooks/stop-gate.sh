#!/usr/bin/env bash
# Stop gate for a build session. Declared in the build skill's front matter,
# so only a session that ran /jellison:build ever runs it. Holds the session
# until the build gate passes for the feature that session started.
#
# It steps aside when the feature's review.md says status: blocked, and while
# background tasks are running, because their notifications wake the session
# again. Claude Code itself ends a run of stop-hook continuations after a cap
# (eight by default, reset by each tool call), so stop_hook_active needs no
# special case here: a session making progress keeps being held, and one stuck
# in a loop is let go by the harness.
set -euo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

INPUT=$(cat)

running=$(jq '[.background_tasks // [] | .[]
  | select((.status // "running") | test("^(completed|failed|killed|cancelled|canceled|stopped|done)$") | not)]
  | length' <<<"$INPUT")
[ "$running" -eq 0 ] || exit 0

session=$(json_field .session_id)
[ -n "$session" ] || exit 0
marker=$(session_marker "$session") || exit 0
[ -f "$marker" ] || exit 0
# The marker names the repository, so this works wherever the session's cwd is.
repo=$(sed -n 1p "$marker")
slug=$(sed -n 2p "$marker")

# The feature is gone (landed, its worktree or repository removed): nothing to
# hold.
if [ -z "$slug" ] || [ ! -d "$repo" ] ||
  ! wt=$(feature_worktree "$repo" "$slug") || [ ! -f "$wt/docs/sdlc/$slug/intent.md" ]; then
  rm -f "$marker"
  exit 0
fi

review="$wt/docs/sdlc/$slug/review.md"
[ "$(review_field "$review" status)" != blocked ] || exit 0

note=""
if ! base=$(base_ref "$wt"); then
  base=""
  note="Skipped the check that the branch changes something outside docs/sdlc: $NO_DEFAULT_BRANCH."
fi
out=$(gate_failures "$wt" "$slug" "$base")
if [ -z "$out" ]; then
  rm -f "$marker"
  [ -z "$note" ] || jq -n --arg m "Build gate for '$slug' passed. $note" '{systemMessage: $m}'
  exit 0
fi

emit_block "The build for '$slug' is not done:
$(printf '%s\n' "$out" | sed 's/^/- /')${note:+
$note}
Keep going. If only the owner can unblock it, or they asked to pause, set 'status: blocked' and a 'blocked-reason' in docs/sdlc/$slug/review.md, commit it, and stop."
