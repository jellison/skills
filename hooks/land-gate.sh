#!/usr/bin/env bash
# Land entry gate. Runs on UserPromptExpansion when the owner types
# /jellison:land; land is owner-only, so Claude never invokes it through the
# Skill tool. The land runs in the feature's worktree session, so the feature
# is the one checked out at the hook input's cwd. Refuses unless a passing
# review in the feature's review.md covers its current code and its worktree
# has nothing uncommitted.
set -euo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

skill_gate jellison:land Land || exit 0

repo=$(hook_repo)
[ -n "$repo" ] || refuse "not inside a git repository."

feature=$(feature_at "$repo") ||
  refuse "this session is in $repo, which is not a feature worktree. Enter the feature's worktree with EnterWorktree (path .claude/worktrees/<slug>), or start Claude there, then run /jellison:land again."
wt=${feature%%$'\t'*}
slug=${feature#*$'\t'}
[ -f "$wt/docs/sdlc/$slug/intent.md" ] ||
  refuse "$wt has no docs/sdlc/$slug/intent.md. If a land already squashed it, finish its remaining steps directly."

problems=""
[ -z "$(git -C "$wt" status --porcelain)" ] || problems="the worktree $wt has uncommitted changes. "
if ! review_current "$wt" "$slug"; then
  base=$(base_ref "$wt") || base=""
  problems="${problems}no passing review in docs/sdlc/$slug/review.md covers HEAD $(git -C "$wt" rev-parse --short=12 HEAD). Finish /jellison:build first. $(next_round "$wt" "$slug" "$base")"
fi
[ -z "$problems" ] || refuse "$problems"
exit 0
