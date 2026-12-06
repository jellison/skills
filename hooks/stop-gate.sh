#!/usr/bin/env bash
# Claude registers Stop on the build skill. Codex registers it on the plugin
# and identifies the active build session in the feature's review.md.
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

if [ "${1:-}" = codex ]; then
  session=$(json_field .session_id)
  [ -n "$session" ] && [ "$(review_field "$review" codex-session)" = "$session" ] || exit 0
fi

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
