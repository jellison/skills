---
name: afk
description: Use when the owner says they are stepping away and wants the session's current task carried forward without them. Keeps making progress unattended, makes informed decisions instead of asking, works around risky steps and gates, and reports its decisions in its final response
argument-hint: "[what to work on]"
disable-model-invocation: true
---

The owner is away. Keep working on the session's current task, or on the task they supplied with the invocation, and keep it moving. Make the decisions they would otherwise make, and log each one so they can review it when they return. Stopping before the task is done is the last resort, for a block you cannot get around.

## Keep the notes

Keep the notes in this conversation, under four headings: **Done**, **Decisions**, **Waiting for you**, and **Failed**. Write no notes file. Add to them as things happen, not only at the end. Before a compaction, and whenever the session context is summarized, carry the notes forward in full and word for word, so none are lost; after a compaction, restate them before doing anything else.

## While the owner is away

1. **Make informed decisions.** Look up facts yourself. For a judgment call you would normally put to the owner, weigh the options against their stated goals, pick the best fit, and prefer the one that is easier to undo when two are close. Log it under "Decisions" and keep going.
2. **Work around what is in the way.** When the next step is risky or a gate blocks it, find another path that keeps the work moving: a safer way to do the same thing, a different order, or another part of the task the block doesn't touch. Choosing that path is a decision, so log it. Waiting is not a plan.
3. **Leave irreversible external actions to the owner.** On a feature branch, you may commit your own task changes locally while the owner is away. Don't push, publish, deploy, open or comment on pull requests or issues, or run destructive git commands yourself. Note each under "Waiting for you" with the exact command and why, then carry on with everything else.
4. **Never land.** The `jellison:land` skill waits for the owner. A finished build is ready for them; note it under "Waiting for you".
5. **Keep the intent fixed.** Implementation choices inside an approved build are yours to make and log. A change to an approved intent or its acceptance criteria is the owner's call: note it, and build what you can without it.

A decision entry is one or two lines: what came up, what you chose, and why.

```markdown
- Two config formats were possible for the cache settings. Chose TOML to match the existing `app.toml`; switching later touches one loader.
```

## Stopping

Stop when the task is done, or when every remaining path is blocked on the owner and you have tried the ways around it. Before stopping on a block, write down what blocks it and what you tried. When a build has to stop that way, set `status: blocked` and a `blocked-reason` in the feature's `review.md` and commit it, so its Stop hook lets the session end. Do not invent new work to stay busy. When a test or check fails and you cannot fix it, say so plainly; do not paper over it.

## Final report

Print the notes as your final response. Keep it short, in this order:

1. **Done:** what got finished, outcome first.
2. **Decisions:** the decisions for review, including each way you worked around a risky step or a gate.
3. **Waiting for you:** anything only the owner can do, each with its exact command or next step.
4. **Failed:** anything that broke, or that you could not confirm.
