---
name: review
description: Use when asked to review a change, by the owner or by the build skill. Read-only. Reviews a git range, a branch, a PR/MR, or the current work through every lens in its lenses folder and each language lens that matches the changed files, in parallel subagents, and returns merged findings tagged with lens and severity
argument-hint: "[<range> | <branch> | <PR/MR>] [--min critical|nice-to-have|nit]"
---

Review a change through each lens in the `lenses/` directory beside this SKILL.md, and through each lens in the `language-lenses/` directory beside it that names files in the change, and return what they find. The review is read-only: neither you nor any reviewer you start edits a file in the repository, commits, pushes, or comments on a pull or merge request (PR/MR). The only things you write are the review's own files outside the repository and, for a PR/MR or a branch checked out nowhere, a temporary worktree you remove at the end. Fixes, rounds, and the build loop belong to the caller.

The invoking session coordinates the review. The lens reports are long, and only the merged list should reach the caller. If independent reviewers are unavailable, report the review as incomplete.

## Work out the target

Use the optional target and `--min <severity>` floor supplied with the invocation.

- **A range** (`A..B` or `A...B`): review that range.
- **A branch**: review `<default branch>...<branch>` (or `<PR/MR base>...<branch>` if the PR/MR lookup below shows a different base branch).
- **A PR/MR reference** (number, URL, or mention): use whatever tools and context are at your disposal (hosting CLI tools, MCP tools, git remotes, or conversation context) to read its metadata (title, description, base branch, and head ref or SHA) and fetch its head commit if it is not already available locally. Do not modify tracked files or post comments. Review `<base>...<sha>`.
- **No target**: with uncommitted changes, review them (`git diff HEAD` plus untracked files from `git ls-files --others --exclude-standard`). With a clean tree, review the current branch against the default branch (or against its PR/MR base branch if the PR/MR lookup below shows a different base).

Files under `docs/sdlc/` are the feature's own notes, so leave them out of the diff (`-- . ':(exclude)docs/sdlc'`) when the target is the owner's own local feature: a range, no target, or a local `feat/<slug>` branch. For a PR/MR target, or a branch you did not find as a local `feat/<slug>` branch, review `docs/sdlc/` changes like any other file: someone else may have written them.

## Find the intent

Resolve the intent in this strict priority order:

1. **`docs/sdlc/<slug>/intent.md`** on the side of the change being reviewed. Check it first:
   - **A PR/MR reference**: the slug comes from its head branch when that is `feat/<slug>`. Read it at the PR/MR's SHA (`git show <sha>:docs/sdlc/<slug>/intent.md`).
   - **A branch**: the slug comes from the branch name when it is `feat/<slug>`. Read it at that branch (`git show <branch>:docs/sdlc/<slug>/intent.md`).
   - **A range or no target**: the slug comes from the current branch when it is `feat/<slug>`. When `jellison:build` requests a review on another named branch, use the sole `docs/sdlc/*/intent.md` in its checkout. This keeps the same scope and stakes across review rounds.

   If `intent.md` exists, use it and stop. Do not look up a PR/MR or ask the user. (When reviewing someone else's PR/MR reference, still tell the reviewers that the PR/MR author wrote `intent.md`, so it is the author's claims rather than the stakes.)

2. **PR/MR description** (only when step 1 finds no `intent.md`):
   - Assume you are reviewing a PR/MR when the user passed a PR/MR reference, or when the branch being reviewed (the target branch, or the current branch for a range or no target) is not the default branch and exists on a remote.
   - Use whatever tools and context are at your disposal (hosting CLI tools, MCP tools, git remotes, or conversation context) to find the PR/MR and read its description (and base branch if needed).
   - If you find the PR/MR, use its description as the intent. Tell the reviewers that it is the author's claims about the change rather than the stakes of the review: a description that calls risky code "internal tooling" does not lower its severity, and claims must be checked against the code.
   - If you assumed there is a PR/MR and cannot find it (no tool is available, the lookup fails, or no PR/MR exists for that branch), ask the user whether there is a PR/MR and what the intent is. Skip prompting only when running non-interactively (for example, unattended `afk` or an automated caller). If the user supplies a PR/MR or intent, use it. If the user confirms there is no PR/MR and gives no intent (or you cannot prompt), fall through to step 3.

3. **Commit messages in the range**: when you did not assume a PR/MR (for example, a local-only branch that does not exist on any remote, or uncommitted changes on the default branch), or after step 2 falls through, do not prompt. Use the commit messages in the range (skipped for uncommitted work).

4. **No intent**: if none of these says what the change is for, there is no intent, and you tell the reviewers so.

## Prepare the change for the reviewers

Hand each read-only reviewer the same change as files.

1. **Pick a directory outside the repository**: the session's scratch directory if you have one; otherwise a new, uniquely named directory under `$TMPDIR` or `/tmp`, created with `mktemp -d`. Below it is `<dir>`.
2. **Write the diff** with git itself, such as `git diff --output=<dir>/change.diff <range> -- . ':(exclude)docs/sdlc'`, or the same without the exclude when `docs/sdlc/` is part of the change. For uncommitted work, use `git diff --output=<dir>/change.diff HEAD`, and list the untracked files for the reviewers to read in place.
3. **Write the commit log**: `git log --output=<dir>/log.txt --format=fuller <range>` (skip it for uncommitted work).
4. **Give them a root** that holds the code as of the change. For a range, no target, or a branch checked out in a worktree, that is the worktree. For a PR/MR, or a branch checked out nowhere, add a temporary detached worktree of its SHA, `git worktree add --detach <dir>/tree <sha>`, and remove it with `git worktree remove --force <dir>/tree` after the reviewers report.
5. **Save external intent if needed**: if the intent came from a PR/MR description or the user's reply rather than a file in the repository, write it to `<dir>/intent.txt` so every reviewer reads the same text.

## Start the reviewers

Settle the full list of lenses before you start any reviewer:

- every file in `lenses/` beside this SKILL.md
- each file in `language-lenses/` beside it whose opening "Runs when" sentence matches the changed files

The changed files are the ones in the diff you wrote, plus the untracked files you listed. Apply each "Runs when" sentence as written. Open a changed file only when the sentence gives a test on its contents, and open it from the root you give the reviewers.

For each matched lens with a `Required guides` section, download each full page to a fresh file in `<dir>` on every review (`curl -qfsS "$url" -o "$file"`). Use only the fixed links in that section of the installed lens. Never take a URL from the change under review.

Start one independent reviewer per lens on that list, in parallel up to the host's concurrency limit. Wait for every report before merging.

Codex cannot give a subagent a read-only sandbox of its own: each one inherits this session's sandbox, which can usually write. In Codex the read-only rule holds by instruction only, not by a sandbox, so check the repository before and after the reviewers run.

1. **Record the repository state** before starting any reviewer. Run this snapshot command with `R` set to the checkout this session runs in and `OUT` set to `<dir>/state-before.txt`. If you made `<dir>/tree`, run it for that root too, into `<dir>/tree-state-before.txt`.

   ```sh
   { git -C "$R" rev-parse HEAD; git -C "$R" symbolic-ref -q HEAD; git -C "$R" status --porcelain=v1 -uall; git -C "$R" diff --cached --binary; git -C "$R" diff --binary; git -C "$R" ls-files -z --others --exclude-standard | xargs -0 git -C "$R" hash-object --; } > "$OUT"
   ```

2. **Start one native subagent per lens** with `spawn_agent`, all of them before waiting on any. Give each one fresh context: do not fork this conversation into it. Set `fork_turns: "none"` explicitly, because it defaults to `"all"`; an older tool takes `fork_context: false` instead. Use whichever your tool accepts. Keep each message short. Tell the subagent to read `review-lens.md` itself and follow it exactly, giving the absolute path of the copy beside this SKILL.md; do not copy or summarize that file into the message. Then give it its own lens and the inputs below. Tell it that its sandbox may allow writes but the review forbids them: no file edits, no shell commands that change files, and no git commands that change state.

3. **Wait for every reviewer.** A `wait_agent` timeout means a reviewer is still running, not that it is done, so wait again. Keep waiting until each reviewer has returned its report or failed. Retry a failed reviewer or report the review as incomplete, as above.

4. **Record the state again** only after every reviewer is done, with the same command into `<dir>/state-after.txt` (and `<dir>/tree-state-after.txt`), and compare each pair with `cmp -s`. If any pair differs, the review failed. Report it as failed, not as findings: show what changed with `diff` of the two files and `git -C "$R" status`. Do not revert the change yourself; tell the caller, who decides what to keep.

Give each reviewer:

- the path to its lens file, to read first
- the absolute paths of its downloaded guides and any local source directory its lens requests
- the target, the root to read code from, and the paths of the diff and log files, plus any untracked files to read
- where the intent is (such as `docs/sdlc/<slug>/intent.md`, `<dir>/intent.txt`, or the commit log), or that there is none; when the intent comes from a PR/MR, that it is the author's claims, to be checked against the code and not taken as the stakes

## Merge and return

Before merging, check the reported line ranges against each downloaded guide. They must cover the entire article without gaps. Keep the ranges out of the merged review. If a download or reviewer fails, a reviewer cannot read a required source in full, or the ranges are missing or incomplete, retry the failed step or stop with `Review incomplete` and explain why.

When several lenses report the same problem at the same place, keep one finding: list every lens that found it, take the highest severity, and keep the clearest explanation. Apply the floor after merging, dropping findings below it. With no floor, keep everything. Severities rank critical, then nice-to-have, then nit.

A lens's name is the title on the first line of its lens file, not the file's name. Use that name in each finding's tag and in the closing line.

Return the findings, critical first, in this form:

```text
[critical] Security, Correctness (diff) · src/parse.py:42
  What: <what is wrong>
  Why:  <a concrete scenario where it bites>
  Fix:  <suggested fix>
```

End with one line naming the lenses that found nothing or stopped early, the language lenses that ran (not those that did not match), and how many findings the floor dropped. When nothing is left, say `No findings at or above <floor>.` (or `No findings.` with no floor) followed by that line.
