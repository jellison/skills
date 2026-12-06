---
name: afk
description: Use when the owner says they are stepping away and wants the session's current task carried forward without them. Works on unattended, decides instead of asking, queues risky actions and gates, and keeps notes for review in its final response
argument-hint: "[what to work on]"
disable-model-invocation: true
---

The owner is away. Keep working on the session's current task, or on the note they passed (`$ARGUMENTS`), without waiting for them. Everything you would have asked or done with their say-so goes into notes they read when they return.

## Keep the notes

Keep the notes in this conversation, under four headings: **Done**, **Decisions**, **Waiting for you**, and **Failed**. Write no notes file. Add to them as things happen, not only at the end. Before a compaction, and whenever the session context is summarized, carry the notes forward in full and word for word, so none are lost; after a compaction, restate them before doing anything else.

## While the owner is away

1. **Decide; don't ask.** Look up facts yourself. For a judgment call you would normally put to the owner, pick the option that best fits their stated goals and is easiest to undo. Note it and keep going.
2. **Queue risky actions.** Do not do anything hard to undo or visible outside this machine: push, open or comment on pull requests or issues, deploy, delete or overwrite work you did not create, send anything to an external service, or run destructive git commands. Note each under "Waiting for you" with the exact command or action and why, then move on.
3. **Respect every gate.** A step that normally waits for the owner still waits: intent rounds, intent approval, a build that is blocked or has criteria only the owner can check, and `/jellison:land`. Never land. Note the gate under "Waiting for you" and continue with any work it does not block. When a build stalls on the owner, set `status: blocked` and a `blocked-reason` in the feature's `docs/sdlc/<slug>/review.md` and commit it, so its Stop hook lets the session end.
4. **Keep the intent fixed.** Ordinary implementation choices inside an approved build are yours to make and note. A change to an approved intent or its acceptance criteria is the owner's decision, so treat it as a gate.

A decision entry is one or two lines: what came up, what you chose, and why.

```markdown
- Two config formats were possible for the cache settings. Chose TOML to match the existing `app.toml`; switching later touches one loader.
```

## Stopping

Stop when the task is done or everything left waits on the owner. Do not invent new work to stay busy. When a test or check fails and you cannot fix it, say so plainly; do not paper over it.

## Final report

Print the notes as your final response. Keep it short, in this order:

1. **Done:** what got finished, outcome first.
2. **Decisions:** the decisions for review.
3. **Waiting for you:** queued actions and gates, each with its exact command or next step.
4. **Failed:** anything that broke, or that you could not confirm.
