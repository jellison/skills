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

repo=$(hook_repo)
[ -n "$repo" ] || refuse "not inside a git repository."
default=$(default_branch "$repo") || refuse "$NO_DEFAULT_BRANCH."

enter="Enter the feature's worktree with EnterWorktree (path .claude/worktrees/<slug>), or start Claude there, then run /jellison:build again."
branch=$(git -C "$repo" symbolic-ref --quiet --short HEAD 2>/dev/null || true)
[ "$branch" != "$default" ] ||
  refuse "this session is in $repo on the default branch $default, not in a feature worktree. $enter"
feature=$(feature_at "$repo") ||
  refuse "this session is in $repo, which is not a feature worktree (no feat/<slug> branch and not exactly one docs/sdlc/<slug>/intent.md). $enter"
wt=${feature%%$'\t'*}
slug=${feature#*$'\t'}

rel="docs/sdlc/$slug/intent.md"
[ -f "$wt/$rel" ] ||
  refuse "$wt has no $rel. Write and commit the intent first (/jellison:intent)."
git -C "$wt" ls-files --error-unmatch -- "$rel" >/dev/null 2>&1 ||
  refuse "$rel is not committed in $wt. The owner approves the intent by committing it."
if ! git -C "$wt" diff --quiet HEAD -- "$rel"; then
  refuse "$rel has uncommitted edits in $wt. Commit them (that is the owner's approval) or discard them."
fi
read -r total _ <<<"$(criteria_stats "$wt/$rel")"
[ "$total" -gt 0 ] ||
  refuse "$rel has no acceptance criteria. Add at least one '- [ ]' line and commit it."
exit 0
