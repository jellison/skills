#!/usr/bin/env bash
# Build entry gate. Runs on UserPromptExpansion (the owner typed
# /jellison:build) and on PreToolUse for the Skill tool (Claude invoked it).
# Refuses the build unless the feature's intent.md is committed, unmodified,
# and has at least one acceptance criterion. When it lets the build start, it
# records the feature for this session so the build skill's Stop hook knows
# which feature to hold the session for, and refuses the build when it can't.
set -euo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

skill_gate jellison:build Build || exit 0

repo=$(hook_repo)
[ -n "$repo" ] || refuse "not inside a git repository."
base_ref "$repo" >/dev/null || refuse "$NO_DEFAULT_BRANCH."

slug=${args%%[[:space:]]*}
if [ -z "$slug" ]; then
  slug=$(branch_slug "$repo") || refuse "name the feature: /jellison:build <slug>, or run it from the feature's worktree on feat/<slug>."
fi

wt=$(feature_worktree "$repo" "$slug") ||
  refuse "no worktree has feat/$slug checked out or holds docs/sdlc/$slug/intent.md. Write and commit the intent first (/jellison:intent)."

rel="docs/sdlc/$slug/intent.md"
git -C "$wt" ls-files --error-unmatch -- "$rel" >/dev/null 2>&1 ||
  refuse "$rel is not committed in $wt. The owner approves the intent by committing it."
if ! git -C "$wt" diff --quiet HEAD -- "$rel"; then
  refuse "$rel has uncommitted edits in $wt. Commit them (that is the owner's approval) or discard them."
fi
read -r total _ <<<"$(criteria_stats "$wt/$rel")"
[ "$total" -gt 0 ] ||
  refuse "$rel has no acceptance criteria. Add at least one '- [ ]' line and commit it."

session=$(json_field .session_id)
[ -n "$session" ] || exit 0
cant_record="can't record the build session at $(marker_dir_path); the stop gate would not hold it. Check that the directory is yours, is not a symlink, and is writable."
marker=$(session_marker "$session") || refuse "$cant_record"
printf '%s\n%s\n' "$(common_dir "$repo")" "$slug" 2>/dev/null >"$marker" || refuse "$cant_record"
exit 0
