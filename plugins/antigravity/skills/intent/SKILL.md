---
name: intent
description: Use only when the owner asks to start the SDLC process for a change, plan, or decision, or says yes when you offer it. Do not start it on your own for an ordinary request. Drafts the intent, asks the owner only what the draft cannot settle, and ends in an approved intent.md
argument-hint: "[what to change or decide]"
---

Understand what the owner wants well enough to write an intent they would approve.

## Set up first

When the intent is for a change to this repository, pick a short kebab-case slug for it and create the feature's worktree the way your host normally makes one. Whatever the host does, these must hold:

- The worktree is new, on a new branch named exactly `feat/<slug>` that starts from the local default branch. The session context names the default branch.
- The session works from inside that worktree. Write the intent at `docs/sdlc/<slug>/intent.md` there.
- The main checkout's `git status` stays clean. `<main-checkout>` is the first path in `git worktree list`. If the worktree is inside the main checkout and `git -C <main-checkout> check-ignore -q <worktree>` fails, add the worktree's folder to the repository's local exclude file. Find it with `git rev-parse --path-format=absolute --git-common-dir`; the file is `info/exclude` under that directory. Use your file editor to add the line, creating the file if needed.

Create the worktree on `feat/<slug>` from `<default-branch>` with `git worktree add -b feat/<slug> <worktree-path> <default-branch>`. Keep working from the current session and direct file edits and `git -C <worktree-path>` commands to the new worktree by absolute path.

When it is not for a change to a repository, skip this. The intent then lives in the chat only.

## Draft, then ask

Draft the intent from what the owner said and what the repository shows. Don't spend the owner's time on what you can settle yourself: a fact the repository, its documentation, or the environment shows, a choice with a sensible default, or a decision that could only go one way. The owner reads the intent before approving it, so a call you wrote down is one they can correct.

Ask the owner at a real fork: a decision where you could argue for more than one answer and the owner's judgment settles it. Give both sides and say which you recommend. Asking nothing is a good result.

The intent says what the change is and why. How to build it belongs to the build, unless it is a choice the owner would care about.

## Approval

Write `intent.md` and post it, or a faithful summary, for the owner's approval. Point out the calls you made that the owner would want to look at. Outside a repository, post the whole intent in the chat instead of writing a file.

```markdown
# <Title>

## Problem
## Outcome
## Constraints
## Non-goals
## Acceptance criteria
- [ ] <what done looks like, in terms the owner would recognize>
```

The intent's Constraints must say who uses the result and how exposed it is, such as research tooling only its author runs, or a service on the public internet. The `jellison:review` skill sets the severity of its findings by those stakes. The repository usually shows them (its README, how it is published or deployed, whether it listens on a network or handles other people's data), and so does what the owner has already said. Ask when the evidence is missing or points both ways, or when this change alters the exposure, such as putting a local tool behind a network port. Don't settle a real doubt by guessing low: an understated stake hides findings in review.

Acceptance criteria are checkboxes, one observable outcome each, with no test names. Mark one the owner must check in person with `(owner checks)`.

When the owner approves, fold in any changes and commit just the intent on the feature branch, using the feature worktree as the git working directory. Stop there. Give the owner the exact command to start an Antigravity session in the new worktree (`cd <absolute-worktree> && agy`) and invoke `/jellison:build` there.

Adapted from Matt Pocock's `grilling` skill (https://github.com/mattpocock/skills), MIT licensed.
