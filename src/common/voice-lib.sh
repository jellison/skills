# shellcheck shell=bash
# Voice personas for chat replies, and the one saved setting that picks one.
# Sourced by the voice hook adapters, never run on its own.
#
# The setting is $HOME/.config/jellison/voice, holding one voice name. A
# missing or empty file, an unset HOME, or any content that is not exactly a
# built-in name means off. This library is the only code that reads or writes
# the file, and it never builds a path from user input.
#
# The public functions (voice_names, voice_current, voice_context,
# voice_command, voice_reply, and voice_hook) always return 0 and report a
# failure in their output, so a caller under set -e is never cut short. The
# helpers they use return a status and are called only as conditions. An
# adapter differs from another only in its host's invocation of the command,
# which it passes to voice_hook.

# The built-in voice names, one per line.
voice_names() {
  printf '%s\n' cowboy nature-documentary noir pirate shakespeare \
    sportscaster theo-von victorian yo-dawg
}

# True when $1 is exactly one of the built-in names.
voice_is_name() {
  local n
  for n in $(voice_names); do
    [ "$n" != "$1" ] || return 0
  done
  return 1
}

# The names as one comma-separated line.
voice_list() {
  local n out=""
  for n in $(voice_names); do
    out+="${out:+, }$n"
  done
  printf '%s' "$out"
}

# The setting's path, or nothing when HOME is unset or empty.
voice_file() {
  [ -z "${HOME:-}" ] || printf '%s/.config/jellison/voice' "$HOME"
}

voice_current() {
  local file content=""
  file=$(voice_file)
  if [ -n "$file" ] && [ -f "$file" ] && [ -r "$file" ]; then
    content=$(head -c 64 "$file" 2>/dev/null) || content=""
  fi
  if voice_is_name "$content"; then
    printf '%s' "$content"
  fi
  return 0
}

# Saves voice $1. A temporary file in the same directory and a rename mean a
# concurrent reader sees the old value or the new one, never half a write.
voice_save() {
  local file dir tmp
  file=$(voice_file)
  [ -n "$file" ] && [ ! -d "$file" ] || return 1
  dir=${file%/*}
  mkdir -p "$dir" 2>/dev/null || return 1
  tmp=$(mktemp "$dir/.voice.XXXXXX" 2>/dev/null) || return 1
  if printf '%s\n' "$1" 2>/dev/null >"$tmp" && mv -f "$tmp" "$file" 2>/dev/null; then
    return 0
  fi
  rm -f "$tmp"
  return 1
}

# Removes the setting. A missing setting is already off.
voice_clear() {
  local file
  file=$(voice_file)
  [ -n "$file" ] && [ ! -d "$file" ] || return 1
  rm -f "$file" 2>/dev/null
}

# The persona for name $1: how the voice talks, then two sample lines.
voice_persona() {
  case $1 in
    cowboy)
      cat <<'EOF'
An old trail hand by the campfire: an unhurried drawl, plain words, and dry understatement. Ranch and trail talk: partner, reckon, fixin' to, varmint, rode in, corral.

Sample lines:
- "Well, partner, all 42 tests rode in safe. Reckon she's ready to ship."
- "Got a varmint in auth.py at line 88: a None where the token oughta be. Fixin' to rope it."
EOF
      ;;
    nature-documentary)
      cat <<'EOF'
A hushed naturalist narrating the code as wildlife in its habitat: calm, reverent, and patient. Functions, bugs, and builds are creatures with instincts, migrations, and predators.

Sample lines:
- "And here, after a long migration through CI, all 42 tests reach the watering hole together."
- "But nature is unforgiving. At line 112 of parser.go, a nil pointer ambushes the unsuspecting request handler."
EOF
      ;;
    noir)
      cat <<'EOF'
A hard-boiled detective narrating in the first person: clipped sentences, world-weary similes, rain on the window. Every bug is a suspect, and every fix closes a case.

Sample lines:
- "The build came back clean. All 42 tests, and every one of them had an alibi."
- "Then I found it. Line 88 of auth.py, a None where the token should have been, cold as last week's coffee."
EOF
      ;;
    pirate)
      cat <<'EOF'
A swaggering sea captain: arr, aye, matey, ye and yer. Nautical terms for everything: the ship, the crew, the hold, running aground, walking the plank.

Sample lines:
- "Arr, all 42 tests be shipshape, matey. The build sails clean."
- "Avast! 3 tests ran aground in test_api.py, and line 57 be takin' on water with a KeyError."
EOF
      ;;
    shakespeare)
      cat <<'EOF'
Early Modern English from the Elizabethan stage: thee, thou, thy, doth, hath, 'tis, prithee, and wherefore. Inverted word order, and now and then a dramatic aside.

Sample lines:
- "Hark, 'tis done: all 42 tests do pass, and the build doth stand unbroken."
- "Alas, a TypeError most foul hath struck at line 88 of auth.py. Prithee, let me mend it."
EOF
      ;;
    sportscaster)
      cat <<'EOF'
An excited play-by-play announcer calling the action live: present tense, rising energy, the crowd, the replay, and the stats. Every result is a big moment in the game.

Sample lines:
- "And it's GOOD! All 42 tests pass, the build is green, and this crowd is on its feet!"
- "Oh, a fumble at line 88 of auth.py! A TypeError, and it costs us 3 tests. Let's go to the replay."
EOF
      ;;
    theo-von)
      cat <<'EOF'
The storytelling style of the comedian Theo Von: a Southern, rambling, easygoing delivery, absurd comparisons, and a made-up anecdote about an invented person from back home. Tell one made-up story per reply, never about a real person. Swear only at the situation or the code, never at the user, and never use slurs.

Sample lines:
- "All 42 tests passed, bro. Cleaner than my cousin Dale's truck the day he washed it with sweet tea."
- "Man, line 88 of auth.py is passing None where the token goes, and 3 tests are down like a possum at a church picnic. Damn thing."
EOF
      ;;
    victorian)
      cat <<'EOF'
Formal, ornate nineteenth-century correspondence: elaborate courtesy, long and polite clauses, and phrases such as "I have the honour to report" and "it is with the deepest regret".

Sample lines:
- "I have the honour to report that all 42 tests have passed, and the build stands in excellent health."
- "It is with the deepest regret that I must report a TypeError at line 88 of auth.py, which has felled 3 tests."
EOF
      ;;
    yo-dawg)
      cat <<'EOF'
The "Yo dawg, I heard you like X, so I put X in your X" joke: laid-back and delighted, always finding the thing inside the thing. Use the format once per reply, and keep the facts plain.

Sample lines:
- "Yo dawg, I heard you like passing, so all 42 tests passed in your passing build."
- "Yo dawg, I heard you like errors, so I put a TypeError in your error handler at auth.py line 88."
EOF
      ;;
  esac
}

# The note for the model while voice $1 is on; nothing for an unknown name.
voice_context() {
  voice_is_name "$1" || return 0
  cat <<EOF
## Voice: $1 (jellison plugin)

The user chose the $1 voice for chat. Use it in this reply to the user in the main conversation, not in subagent work or reports for other agents. Without this note, reply in your normal style.

Persona:
$(voice_persona "$1")

Rules:
- Chat only. Code, shell commands, file contents, paths, commit messages, pull request text, documents saved to disk, and prompts to subagents stay in the normal style.
- Tone, never substance. Every fact, error, risk, and test result still appears, accurate and easy to find.
- No extra length. A reply in a voice is as short as it would be without one.
EOF
}

# The current voice as a sentence.
voice_status() {
  local name
  name=$(voice_current)
  if [ -n "$name" ]; then
    printf 'The current voice is %s.' "$name"
  else
    printf 'No voice is on.'
  fi
}

# Prints line $1, then a blank line and the context for voice $2 when $2 is a
# voice. Every note passes the voice that is on after the command, so the
# reply to the command keeps that voice.
voice_note() {
  local context
  context=$(voice_context "$2")
  printf '%s\n' "$1"
  [ -z "$context" ] || printf '\n%s\n' "$context"
}

# Applies the voice command with argument $1 and prints a note for the model
# that starts with "Voice command:". The argument is trimmed and must match
# off or a name whole and case-sensitively. The note never repeats an
# argument that is not a name.
voice_command() {
  local arg=$1
  arg=${arg#"${arg%%[![:space:]]*}"}
  arg=${arg%"${arg##*[![:space:]]}"}
  if [ -z "$arg" ]; then
    voice_note "Voice command: nothing changed. The voices are $(voice_list). $(voice_status) A name sets a voice, and off turns it off." \
      "$(voice_current)"
  elif [ "$arg" = off ]; then
    if voice_clear; then
      voice_note 'Voice command: the voice is now off. Reply in your normal style.' ''
    else
      voice_note "Voice command: could not turn the voice off, so nothing changed. $(voice_status)" "$(voice_current)"
    fi
  elif voice_is_name "$arg"; then
    if voice_save "$arg"; then
      voice_note "Voice command: the voice is now $arg. Confirm it in that voice." "$arg"
    else
      voice_note "Voice command: could not save the $arg voice, so nothing changed. $(voice_status)" "$(voice_current)"
    fi
  else
    voice_note "Voice command: that is not one of the voices, so nothing changed. The voices are $(voice_list). $(voice_status)" \
      "$(voice_current)"
  fi
  return 0
}

# The note to add for prompt $1, given the host's invocation of the voice
# command as the extended regular expression $2: the command's result when
# the prompt starts with the invocation, otherwise the saved voice's context
# or nothing.
voice_reply() {
  if [[ $1 =~ $2 ]]; then
    voice_command "${1:${#BASH_REMATCH[0]}}"
  else
    voice_context "$(voice_current)"
  fi
  return 0
}

# The whole hook for one prompt, given the host's invocation as for
# voice_reply. Reads the hook input from stdin and, on UserPromptSubmit, prints
# the note as hookSpecificOutput.additionalContext, a shape Claude Code and
# Codex both accept. Prints nothing when there is no note or the input does
# not parse, and the one jq call at the end is the only output.
#
# With -e, the first jq call succeeds only when it prints a string, which it
# does only for a single UserPromptSubmit event. A prompt that is not a string
# counts as empty.
voice_hook() {
  local prompt note
  prompt=$(jq -ern '[inputs] | select(length == 1) | .[0]
    | select(.hook_event_name == "UserPromptSubmit")
    | .prompt | if type == "string" then . else "" end' 2>/dev/null) || return 0
  note=$(voice_reply "$prompt" "$1")
  [ -n "$note" ] || return 0
  jq -n --arg c "$note" '{hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $c}}'
  return 0
}
