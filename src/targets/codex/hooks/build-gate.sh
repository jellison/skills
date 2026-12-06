#!/usr/bin/env bash
# Build entry gate (Codex CLI): UserPromptSubmit hook or --check preflight.
set -euo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

mode=hook
if [ "${1:-}" = --check ]; then
  mode=check
  INPUT=$(jq -n --arg cwd "$PWD" '{cwd: $cwd}')
else
  INPUT=$(cat)
  [ "$(json_field .hook_event_name)" = "UserPromptSubmit" ] || exit 0
  prompt=$(json_field .prompt)
  # Only a leading invocation is a build command. Codex can send the selected
  # skill as a Markdown link or as a plain $skill mention.
  # shellcheck disable=SC2016 # The dollar sign is Codex skill syntax.
  invocation='^[[:space:]]*(\$jellison:build|\[\$jellison:build\]\([^)]+\))([[:space:]]|$)'
  [[ "$prompt" =~ $invocation ]] || exit 0
fi

refuse() {
  local msg="Build refused: $1"
  if [ "$mode" = check ]; then
    printf '%s\n' "$msg" >&2
    exit 1
  fi
  jq -n --arg r "$msg" '{decision: "block", reason: $r}'
  exit 0
}

# shellcheck disable=SC2016 # $jellison: is Codex skill syntax.
check_build_entry '$jellison:' \
  'Use /cd <feature-worktree> in Codex or start codex -C <feature-worktree>, then run $jellison:build.'

if [ "$mode" = check ]; then
  [ -n "${CODEX_THREAD_ID:-}" ] || refuse "run the entry check in the main Codex session."
  printf 'codex-session: %s\n' "$CODEX_THREAD_ID"
fi
