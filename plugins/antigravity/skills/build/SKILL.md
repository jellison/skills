---
name: build
description: Use when an approved intent.md is committed and the owner says to build it. Runs the implement-review loop until every acceptance criterion holds
---

Build the intent where this session is. The intent is the `docs/sdlc/*/intent.md` in this checkout, and its review state is the `review.md` next to it. If there is no intent here, tell the owner and stop: there is nothing to build.

Don't `cd` elsewhere during the build: the hooks read where the session is to know which feature to gate. Subagents you start work here too; don't give them worktrees of their own.

First run the installed plugin's `../../hooks/build-gate.sh --check`, resolving the script relative to this SKILL.md and leaving the command's working directory at the session root. Run it on every invocation, including when you selected the skill from the owner's request. If it fails, relay its reason and stop before editing anything.

## Start the loop

At entry, including on resume, create or update `review.md` with `status: building` and an empty `blocked-reason`. Include `agy-session: <conversationId>` in the front matter (using this session's conversation ID from `<user_information>` or the startup context), and remove any previous `codex-session` field. The plugin uses `agy-session` to run its Stop gate only for the session doing the build. Invoke implementation and fixer subagents with `Workspace: "inherit"`. Commit the update. A new file starts like this:

```markdown
---
status: building
blocked-reason:
round: 1
round-start:
reviewed:
---
```

While `review.md` says `status: building`, a Stop hook holds this session until the build gate passes. Any other status lets the session end, so the same session can go on to land this feature or write the next intent. The gate:

- every criterion in `intent.md` is checked off, each ending in `(verified: <how>)`
- the worktree is clean
- the branch changes something outside `docs/sdlc`
- `reviewed` in `review.md` names a commit that HEAD descends from, with no change outside `docs/sdlc` since

When it holds the session, its message names what is missing and the next review round's range and floor.

## Loop until it passes

1. **Implement** through subagents working here. You and the implementers may each commit your own work to the feature branch as you go, without asking the owner.
2. **Verify** each criterion, then check it off with its evidence.
3. **Review** in rounds. Before each round, take its range and floor from `round` and `round-start` in `review.md`:
   - **Round 1** reviews the whole branch, `<base>...HEAD` where `<base>` is the default branch, with no floor. Fix every finding.
   - **Round 2** reviews `<round-start>..HEAD` with `--min nice-to-have`.
   - **Round 3 and later** review `<round-start>..HEAD` with `--min critical`.

   The loop ends when a round returns nothing at or above its floor. The Stop hook enforces the same rule and names the next round's range and floor whenever it holds the session. Run the `jellison:review` skill on that range and floor. Follow the review skill’s dispatch instructions and use its merged findings. Start fixer subagents for what it returns; they commit their fixes. Then record the round in `review.md` and commit it, so the next round's range survives a resume:
   - After a round with findings at or above its floor, set `round` to the next number and `round-start` to the HEAD that round reviewed.
   - When a round returns nothing at or above its floor, set `reviewed` to the HEAD it reviewed, set `round` back to 1, clear `round-start`, and commit.

   There is no round cap: the rising floor ends the loop. Commits that touch only `docs/sdlc` leave a review current. New implementation work, as opposed to fixes, starts over: set `round: 1` and clear `round-start` before committing it, and the next round is a new round 1 over the whole branch.

A criterion marked `(owner checks)` gets its evidence from what you prepared for the owner to check, such as `(verified: ready for the owner to open X and confirm Y)`.

When the owner asks to pause, or only they can unblock the work, set `status: blocked` and a one-line `blocked-reason` in `review.md`, commit it, and stop. The Stop hook lets a blocked build end. Invoking `jellison:build` again in this worktree resumes it.

When the build gate passes (every criterion is verified and the last round came back clean), set `status: done` in `review.md`, commit it, and tell the owner the feature is ready for the `jellison:land` skill. Mention any judgment call that bends the intent.
