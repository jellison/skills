---
name: intent
description: Use only when the owner asks to start the SDLC process for a change, plan, or decision, or says yes when you offer it. Do not start it on your own for an ordinary request. A relentless interview that resolves every open branch and ends in an approved intent.md
argument-hint: "[what to change or decide]"
---

Interview the owner relentlessly until you reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.

## Set up first

When the interview is about a change to this repository, pick a short kebab-case slug for it and create the feature's worktree the way your host normally makes one. Whatever the host does, these must hold:

- The worktree is new, on a new branch named exactly `feat/<slug>` that starts from the local default branch. The session context names the default branch.
- The session works from inside that worktree. Write the intent at `docs/sdlc/<slug>/intent.md` there.
- The main checkout's `git status` stays clean. `<main-checkout>` is the first path in `git worktree list`. If the worktree is inside the main checkout and `git -C <main-checkout> check-ignore -q <worktree>` fails, add the worktree's folder to the repository's local exclude file. Find it with `git rev-parse --path-format=absolute --git-common-dir`; the file is `info/exclude` under that directory. Use your file editor to add the line, creating the file if needed.

Create the worktree on `feat/<slug>` from `<default-branch>` with `git worktree add -b feat/<slug> <worktree-path> <default-branch>`. Run the interview from the current session and direct file edits and `git -C <worktree-path>` commands to the new worktree by absolute path.

When the interview is not about a change to a repository, skip this. The intent then lives in the chat only.

## Rounds

Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Ask the whole frontier in one round: number each question and give your recommended answer. Then wait for the owner's answers before the next round.

Format a round like so:

```text
❓ **Q1** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>

---

❓ **Q2** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>
```

Each round the owner answers reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. Recompute the frontier and ask the next round. A question whose answer depends on another question still open in this round belongs to a _later_ round, not this one.

Finding _facts_ is your job, never the owner's. When a frontier question needs a fact from the repository, its documentation, or the environment, hand it to a background subagent; don't ask the owner for anything you could look up yourself. Don't block on it: only the questions downstream of a running exploration wait for its report. The _decisions_ are the owner's: put each to them and wait.

## Ending

The interview is done when the frontier is empty: every branch visited, nothing silently assumed. Write `intent.md` and post it, or a faithful summary, as your confirmation question. Outside a repository, post the whole intent in the chat instead of writing a file.

```markdown
# <Title>

## Problem
## Outcome
## Constraints
## Non-goals
## Acceptance criteria
- [ ] <what done looks like, in terms the owner would recognize>
```

The intent's Constraints must say who uses the result and how exposed it is, such as research tooling only its author runs, or a service on the public internet. The `jellison:review` skill sets the severity of its findings by those stakes. Treat the stakes as a fact to find, not a decision to put to the owner: the repository usually shows them (its README, how it is published or deployed, whether it listens on a network or handles other people's data), and so does what the owner has already said. Write what you found into Constraints. The owner sees it when they approve the intent, so it is not a silent assumption and needs no question of its own. Ask only when the evidence is missing or points both ways, or when this change alters the exposure, such as putting a local tool behind a network port. Don't settle a real doubt by guessing low: an understated stake hides findings in review.

Acceptance criteria are checkboxes, one observable outcome each, with no test names. Mark one the owner must check in person with `(owner checks)`.

When the owner approves, fold in any changes and commit just the intent on the feature branch, using the feature worktree as the git working directory. End the interview there. Give the owner the exact command to start an Antigravity session in the new worktree (`cd <absolute-worktree> && agy`) and invoke `/jellison:build` there.

Adapted from Matt Pocock's `grilling` skill (https://github.com/mattpocock/skills), MIT licensed.
