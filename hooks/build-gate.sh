#!/usr/bin/env bash
# Build entry gate. Runs on UserPromptExpansion (the owner typed
# /jellison:build) and on PreToolUse for the Skill tool (Claude invoked it).
# The build runs in the feature's worktree session, so the feature is the one
# checked out at the hook input's cwd. Refuses the build anywhere else, and
# unless the feature's intent.md is committed, unmodified, and has at least
# one acceptance criterion.
set -euo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

skill_gate jellison:build Build || exit 0

rc=0
hook_feature || rc=$?
[ "$rc" -ne "$NOT_GIT" ] || refuse "not inside a git repository."
default=$(default_branch "$wt") || refuse "$NO_DEFAULT_BRANCH."

enter="Enter the feature's worktree with EnterWorktree (path .claude/worktrees/<slug>), or start Claude there, then run /jellison:build again."
case $rc in
  "$ON_DEFAULT") refuse "this session is in $wt on the default branch $default, not in a feature worktree. $enter" ;;
  "$NO_FEATURE") refuse "this session is in $wt, which is not a feature worktree (no feat/<slug> branch and not exactly one docs/sdlc/<slug>/intent.md). $enter" ;;
  "$NO_INTENT") refuse "$wt has no docs/sdlc/$slug/intent.md. Write and commit the intent first (/jellison:intent)." ;;
esac

rel="docs/sdlc/$slug/intent.md"
git -C "$wt" ls-files --error-unmatch -- "$rel" >/dev/null 2>&1 ||
  refuse "$rel is not committed in $wt. The owner approves the intent by committing it."
if ! git -C "$wt" diff --quiet HEAD -- "$rel"; then
  refuse "$rel has uncommitted edits in $wt. Commit them (that is the owner's approval) or discard them."
fi
read -r total _ <<<"$(criteria_stats "$wt/$rel")"
[ "$total" -gt 0 ] ||
  refuse "$rel has no acceptance criteria. Add at least one '- [ ]' line and commit it."
exit 0
