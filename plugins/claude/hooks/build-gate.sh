#!/usr/bin/env bash
# Build entry gate (Claude Code): UserPromptExpansion + PreToolUse(Skill).
set -euo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

INPUT=$(cat)
event=$(json_field .hook_event_name)
case $event in
  UserPromptExpansion)
    name=$(json_field .command_name)
    request=$(json_field .command_args) ;;
  PreToolUse)
    name=$(json_field .tool_input.skill)
    request=$(json_field .tool_input.args) ;;
  *) exit 0 ;;
esac
name=${name#/}
[ "$name" = "jellison:build" ] || exit 0

refuse() {
  local msg="Build refused: $1"
  if [ "$event" = PreToolUse ]; then
    jq -n --arg r "$msg" '{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: $r}}'
  else
    jq -n --arg r "$msg" '{decision: "block", reason: $r}'
  fi
  exit 0
}

check_build_entry "/jellison:" \
  "Enter the feature's worktree with EnterWorktree (path from git worktree list), or start Claude there, then run /jellison:build again." "$request"
