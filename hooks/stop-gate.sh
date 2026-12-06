#!/usr/bin/env bash
# Stop gate for a build session. Declared in the build skill's front matter,
# so only a session that ran /jellison:build ever runs it. While a build is in
# progress, it holds the session until the build gate passes for the feature
# checked out where the session is: the hook input's cwd, which follows the
# session into the worktree it entered.
#
# A build is in progress only while the feature's review.md says
# status: building. Any other status (none yet, blocked, done) lets the session
# end, so the same session can write a new feature's intent or land a finished
# one without being pushed back into a build. It also steps aside while
# background tasks are running, because their notifications wake the session
# again. When the session is in no feature at all, it lets the session end.
#
# Claude Code itself ends a run of stop-hook continuations after a cap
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

# Outside a feature (not git, no feature, the default branch, or a feat/
# branch whose intent a land squashed away) there is nothing to hold.
hook_feature || exit 0

review="$wt/docs/sdlc/$slug/review.md"
[ "$(review_field "$review" status)" = building ] || exit 0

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

emit_block "The build for '$slug' is not done:
$(printf '%s\n' "$out" | sed 's/^/- /')${note:+
$note}
Keep going. If only the owner can unblock it, or they asked to pause, set 'status: blocked' and a 'blocked-reason' in docs/sdlc/$slug/review.md, commit it, and stop."
