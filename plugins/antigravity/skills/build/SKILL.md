---
name: build
description: Use when the owner invokes build with a change or review findings, asks to build a committed intent, or resumes a build. Plans, implements, verifies, and reviews the change
argument-hint: "[what to change or which review findings to fix]"
---

Build in this checkout. The hooks use the session directory to identify the feature, so stay here and have subagents work here too. Commit only paths changed for this build. Leave unrelated work untouched, including staged changes.

- **With a request**, use the change or review findings the owner gave to `jellison:build`. Skip the intent interview and approval step.
- **Without a request**, build or resume the committed intent here. After the entry check, skip direct setup and go to **Start the loop**. If there is no intent, stop and tell the owner they can supply a request or enter the feature's worktree.

Check every invocation before editing anything. Resolve `../../hooks/build-gate.sh` relative to this SKILL.md and run it from the session root. Without a request, use `--check`. For a direct request, use `--check --direct` before setup, then `--check` once the note is committed. If either check fails, relay its reason and stop.

Antigravity checks for pending edits on each model call. Write the note with a quoted heredoc, stage it, and commit only that path in a single shell call.

## Set up a direct request

Keep the current branch for an existing change, including a pull request. On the default branch, start from a clean checkout and run `git switch -c feat/<slug>` before writing anything. Choose a fresh, short kebab-case slug. Stop if the switch fails or HEAD is detached.

On `feat/<slug>`, use `docs/sdlc/<slug>/intent.md`. On other branches, use the only `docs/sdlc/*/intent.md` here, or pick an unused slug if there is none. Stop if the choice is ambiguous, an existing intent has pending edits, or the feature has a plan or review but no intent.

Record the request briefly in `intent.md` under `## Build request`. Include the owner's constraints, who uses the result, how exposed it is, and one unchecked `- [ ]` item per observable outcome. For review findings, check them against the code and describe the behavior each fix should produce. If the branch already has work, capture its original purpose from the changes and any available PR description so reviewers understand the whole branch.

Keep existing scope and add only missing criteria. If a finding shows a checked criterion fails, reopen it and replace its stale evidence after the fix. Preserve all other evidence. Treat added or reopened work as new. Resume without duplicating the request only when the work is unchanged.

Commit just the note if it changed. Before starting the loop, confirm that the note is committed, has no pending edits, and contains at least one criterion.

## Start the loop

Create or update `review.md` beside `intent.md` with `status: building` and an empty `blocked-reason`. Include `agy-session: <conversationId>` in the front matter (using this session's conversation ID from `<user_information>` or the startup context), and remove any previous `codex-session` field. The plugin uses `agy-session` to run its Stop gate only for the session doing the build. Invoke implementation and fixer subagents with `Workspace: "inherit"`. For new work, reset `round` to 1, clear `round-start` and `reviewed`, and remove any `## Unproven` section. On resume, preserve the round and review history. Commit the update. A new file starts like this:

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

## Plan before coding

Every direct request that adds or reopens work gets a plan and a paper review, even for a small fix. Keep the plan proportional to the change. For an approved intent alone, trivial, localized changes with no new modules, interfaces, or structural choices may skip planning.

On resume, reuse the committed plan if it covers the current request. If `## Build request` has no plan covering it yet, plan and review it now. Otherwise, skip planning when implementation is complete or review rounds are underway, unless remaining work needs a plan.

To plan, explore the relevant codebase through read-only subagents, then write or update `docs/sdlc/<slug>/plan.md` as a short design covering:

- **Codebase context:** relevant repo patterns, conventions, existing helpers, and architecture rules in `CLAUDE.md`, `AGENTS.md`, ADRs, and docs
- **Design and boundaries:** chosen structure, single responsibilities, key interfaces and contracts, and state ownership
- **File map:** which files will be created or modified and what each owns
- **Slices:** ordered, small, independently testable implementation slices

Before writing production code, dispatch fresh read-only reviewer subagent(s) with no prior conversation history to paper-review `plan.md`. Use `research` subagents (`TypeName: "research"`, `Workspace: "inherit"`). Give each reviewer `intent.md`, `plan.md`, and repository access to critique:

- **Design soundness:** cohesion, module boundaries, separation of concerns, dependency direction, state placement, clean interfaces, repo fit, and testability without hacks
- **Simplicity:** unnecessary layers or abstractions, duplicating existing repo utilities, scope creep beyond `intent.md`, or a simpler design that reaches the same outcome

Revise `plan.md` once for substantive findings, commit it, and move straight into implementation without pausing for owner approval (owner design constraints belong in `intent.md`).

## Loop until it passes

1. **Implement** through subagents working here, moving through the plan's slices in order (or straight from `intent.md` when formal planning was skipped). Run slices in parallel only when their edits and slice-level checks touch disjoint files and concerns without sharing mutable build, codegen, or test outputs. Give each implementer `intent.md`, `plan.md` when present, and its slice, and require it to:
   - uphold the plan's boundaries and sound design principles (cohesive units, clear responsibilities, repo conventions, no duplication or hacks)
   - implement and test its slice before reporting back
   - stop and report back rather than kludging if the codebase contradicts the plan

   When an implementer reports a mismatch, update and commit `plan.md` before continuing. You and sequential implementers may commit your own work to the feature branch as you go, without asking the owner. Parallel implementers run only isolated checks, leaving shared builds, codegen, and git commits to you after the batch finishes.
2. **Verify** each criterion, then check it off with its evidence.
3. **Review** in rounds. Before each round, take its range and floor from `round` and `round-start` in `review.md`:
   - **Round 1** reviews the whole branch, `<base>...HEAD` where `<base>` is the default branch, with `--min nit`.
   - **Round 2** reviews `<round-start>..HEAD` with `--min nice-to-have`.
   - **Round 3 and later** review `<round-start>..HEAD` with `--min critical`.

   Each round has a fix list: the confirmed findings at or above the round's floor, plus, in round 1, every finding in the report's Nits section. Unproven and refuted findings are never on the fix list, at any severity. A round passes when its fix list is empty. The loop ends when a round passes. The Stop hook enforces the same rule and names the next round's range and floor whenever it holds the session. Run the `jellison:review` skill on that range and floor. Follow the review skill’s dispatch instructions and use its report. If a review fails or is incomplete, leave `round` and `reviewed` unchanged. Retry the same round once the problem is resolved. If the host runs the review in the background, the findings arrive after the skill call returns: wait for them before you start fixers, and change no code meanwhile. Start fixer subagents for the fix list; they commit their fixes. Then record the round in `review.md` and commit it, so the next round's range survives a resume:
   - Append the round's unproven findings at or above its floor to a `## Unproven` section below the front matter, as the report printed them. Add the section the first time there is a finding to record. Do not check for duplicates.
   - After a round whose fix list is not empty, set `round` to the next number and `round-start` to the HEAD that round reviewed.
   - When a round passes, set `reviewed` to the HEAD it reviewed, set `round` back to 1, clear `round-start`, and commit.

   There is no round cap: the rising floor ends the loop. Commits that touch only `docs/sdlc` leave a review current. New implementation work, as opposed to fixes, starts over: before committing it, set `round: 1`, clear `round-start`, and remove the `## Unproven` section. The next round is a new round 1 over the whole branch.

A criterion marked `(owner checks)` gets its evidence from what you prepared for the owner to check, such as `(verified: ready for the owner to open X and confirm Y)`.

When the owner asks to pause, unrelated edits prevent a clean finish, or only the owner can unblock the work, set `status: blocked` and a one-line `blocked-reason` in `review.md`, commit it, and stop. The Stop hook lets a blocked build end. Invoking `jellison:build` again in this worktree resumes it.

When the build gate passes, set `status: done` in `review.md` and commit it. For an existing pull or merge request, report the local fixes and verification. Otherwise tell the owner the feature is ready for the `jellison:land` skill. In both cases, list the findings in the `## Unproven` section of `review.md`, or say there were none. Mention any judgment call that bends the intent.
