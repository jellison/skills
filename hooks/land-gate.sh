#!/usr/bin/env bash
# Land entry gate. Runs on UserPromptExpansion when the owner types
# /jellison:land; land is owner-only, so Claude never invokes it through the
# Skill tool. Refuses unless a passing review in the feature's review.md covers the
# feature's current code and its worktree has nothing uncommitted.
#
# The feature is, in order: one whose slug appears among the arguments, the
# feat/<slug> branch checked out where the session is, or the only feature in
# flight.
set -euo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

skill_gate jellison:land Land || exit 0

repo=$(hook_repo)
[ -n "$repo" ] || refuse "not inside a git repository."

all=$(features "$repo")
slug=""
set -f
for word in $args; do
  if printf '%s\n' "$all" | cut -f1 | grep -qxF -- "$word"; then
    slug=$word
    break
  fi
done
set +f
[ -n "$slug" ] || slug=$(branch_slug "$repo") || true
if [ -z "$slug" ]; then
  slugs=$(printf '%s\n' "$all" | cut -f1 | grep . | sort -u || true)
  n=$(printf '%s' "$slugs" | grep -c . || true)
  case $n in
    0) refuse "no feature is in flight here (no docs/sdlc/<slug>/intent.md in any worktree). If a land already squashed it, finish its remaining steps directly." ;;
    1) slug=$slugs ;;
    *) refuse "several features are in flight ($(printf '%s\n' "$slugs" | paste -sd, - | sed 's/,/, /g')). Name one: /jellison:land $args <slug>, or run it from the feature's worktree." ;;
  esac
fi

wt=$(feature_worktree "$repo" "$slug") || refuse "no worktree holds the feature '$slug'."
[ -f "$wt/docs/sdlc/$slug/intent.md" ] ||
  refuse "$wt has no docs/sdlc/$slug/intent.md. If a land already squashed it, finish its remaining steps directly."

problems=""
[ -z "$(git -C "$wt" status --porcelain)" ] || problems="the worktree $wt has uncommitted changes. "
if ! review_current "$wt" "$slug"; then
  base=$(base_ref "$repo") || base=""
  problems="${problems}no passing review in docs/sdlc/$slug/review.md covers HEAD $(git -C "$wt" rev-parse --short=12 HEAD). Finish /jellison:build $slug first. $(next_round "$wt" "$slug" "$base")"
fi
[ -z "$problems" ] || refuse "$problems"
exit 0
