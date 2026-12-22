#!/usr/bin/env bash
# Build entry gate (Codex CLI): UserPromptSubmit hook or --check preflight.
set -euo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

mode=hook
request=""
if [ "${1:-}" = --check ]; then
  mode=check
  if [ "${2:-}" = --direct ]; then request=--direct; fi
  INPUT=$(jq -n --arg cwd "$PWD" '{cwd: $cwd}')
else
  INPUT=$(cat)
  [ "$(json_field .hook_event_name)" = "UserPromptSubmit" ] || exit 0
  prompt=$(json_field .prompt)
  # Only a leading invocation is a build command. Codex can send the selected
  # skill as a Markdown link or as a plain $skill mention.
  # shellcheck disable=SC2016 # The dollar sign is Codex skill syntax.
  invocation='^[[:space:]]*(\$build|\$jellison:build|\[\$jellison:build\]\([^)]+\))([[:space:]]|$)'
  [[ "$prompt" =~ $invocation ]] || exit 0
  invoked_as=${BASH_REMATCH[1]}
  request=${prompt#"${BASH_REMATCH[0]}"}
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
  'Use /cd <feature-worktree> in Codex or start codex -C <feature-worktree>, then run $jellison:build.' "$request"

if [ "$mode" = check ]; then
  [ -n "${CODEX_THREAD_ID:-}" ] || refuse "run the entry check in the main Codex session."
  printf 'codex-session: %s\n' "$CODEX_THREAD_ID"
elif [ "$invoked_as" = "\$build" ]; then
  # Codex registers this skill under its plugin name. Route only the plain
  # shorthand here, since a Markdown link may select another plugin's build.
  skill=$(CDPATH='' cd -- "$(dirname "$0")/../skills/build" && pwd -P)
  jq -n --arg path "$skill/SKILL.md" '{hookSpecificOutput: {
    hookEventName: "UserPromptSubmit",
    additionalContext: "Read and follow `jellison:build` at `\($path)`. Use the text after `$build` as the request. With no request, start or resume the committed intent."
  }}'
fi
