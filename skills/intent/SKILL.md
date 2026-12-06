---
name: intent
description: Use when the owner wants a change, plan, or decision stress-tested before work starts. A relentless interview that resolves every open branch and ends in an approved intent.md
argument-hint: "[what to change or decide]"
disable-model-invocation: true
---

Interview the owner relentlessly until you reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.

## Set up first

When the interview is about a change to this repository, pick a short kebab-case slug for it and create the feature's worktree with absolute paths, where `<main-checkout>` is the first path in `git worktree list`:

```bash
git -C <main-checkout> worktree add <main-checkout>/.claude/worktrees/<slug> -b feat/<slug> <default-branch>
```

The session context names the default branch. Absolute paths keep the new worktree out of whatever worktree this session is in now. Then enter the worktree with the EnterWorktree tool, giving it that same absolute path, `<main-checkout>/.claude/worktrees/<slug>`. From here on this session works in the feature's worktree, and `/jellison:build` and `/jellison:land` run in it too: the hooks take the feature from where the session is. Write the intent at `docs/sdlc/<slug>/intent.md` inside the worktree.

A worktree inside the main checkout shows up as untracked `.claude/worktrees/` in the main checkout's `git status`, so keep it out: unless `git -C <main-checkout> check-ignore -q .claude/worktrees/<slug>` already succeeds, add a `.claude/worktrees/` line to the repository's local exclude file. Find it with `git rev-parse --path-format=absolute --git-common-dir`; the file is `info/exclude` under that directory. Add the line with your Read and Edit tools (or Write, if the file does not exist yet). That is a file edit, not a shell command: don't append with `echo` or a redirect.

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

The intent's Constraints must say who uses the result and how exposed it is, such as research tooling only its author runs, or a service on the public internet. `/jellison:review` sets the severity of its findings by those stakes, so ask the owner when the interview has not settled them.

Acceptance criteria are checkboxes, one observable outcome each, with no test names. Mark one the owner must check in person with `(owner checks)`.

When the owner approves, fold in any change from their reply, commit `intent.md` on the feature branch (`git add docs/sdlc/<slug>/intent.md`, then commit, from the worktree this session is in), and stop. The commit is the approval. It does not start the build; `/jellison:build`, run in this same worktree session, does.

Adapted from Matt Pocock's `grilling` skill (https://github.com/mattpocock/skills), MIT licensed.
