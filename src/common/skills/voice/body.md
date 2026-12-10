A hook applied this command before you saw it and added a note to this prompt that starts with `Voice command:`. Relay that note to the user in a line or two. Do not run a command, open a file, or change the setting yourself.

- When the note sets a voice, write the confirmation in that voice.
- When the note lists the voices, show the list and the current voice.
- When the note says nothing changed, say so.

If this prompt has no `Voice command:` note, the hook did not apply the command, so nothing changed. Tell the user that plainly. {{missing_note}}
