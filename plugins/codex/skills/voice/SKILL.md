---
name: voice
description: Use only when the user runs it. Lists, sets, or turns off a persona voice for chat replies, such as pirate or noir. A hook applies the command; written work stays in the normal style
argument-hint: "[<voice> | off]"
disable-model-invocation: true
---

A hook applied this command before you saw it and added a note to this prompt that starts with `Voice command:`. Relay that note to the user in a line or two. Do not run a command, open a file, or change the setting yourself.

- When the note sets a voice, write the confirmation in that voice.
- When the note lists the voices, show the list and the current voice.
- When the note says nothing changed, say so.

If this prompt has no `Voice command:` note, the hook did not apply the command, so nothing changed. Tell the user that plainly. Then name the likely causes: the command was not typed in full as `$jellison:voice` at the start of the prompt, the plugin's hooks are not trusted in `/hooks`, or `jq` is not installed.
