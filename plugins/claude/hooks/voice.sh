#!/usr/bin/env bash
# Voice (Claude Code): UserPromptSubmit. Applies a typed /jellison:voice
# command, or restates the saved voice on any other prompt.
#
# This hook runs on every prompt for every user of the plugin, so it must never
# block one. Claude Code blocks the prompt on exit 2, which jq returns for
# malformed input, so the EXIT trap turns every exit into 0. It sources
# voice-lib.sh alone, not lib.sh, so it runs under the bash 3.2 that macOS
# ships.
trap 'exit 0' EXIT
set -euo pipefail
# shellcheck source=voice-lib.sh
. "$(dirname "$0")/voice-lib.sh"

voice_hook '^[[:space:]]*/jellison:voice([[:space:]]|$)'
