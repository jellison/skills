#!/usr/bin/env bash
# Voice (Codex CLI): UserPromptSubmit. Applies a leading $jellison:voice
# command, or restates the saved voice on any other prompt. Codex sends the
# selected skill as a plain $skill mention or as a Markdown link to it.
#
# This hook runs on every prompt for every user of the plugin, so it must never
# block one. Codex blocks the prompt on exit 2, which jq returns for malformed
# input, so the EXIT trap turns every exit into 0. It sources voice-lib.sh
# alone, not lib.sh, so it runs under the bash 3.2 that macOS ships.
trap 'exit 0' EXIT
set -euo pipefail
# shellcheck source=voice-lib.sh
. "$(dirname "$0")/voice-lib.sh"

# shellcheck disable=SC2016 # The dollar sign is Codex skill syntax.
voice_hook '^[[:space:]]*(\$jellison:voice|\[\$jellison:voice\]\([^)]+\))([[:space:]]|$)'
