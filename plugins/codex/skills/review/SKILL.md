---
name: review
description: Use when asked to review a change, by the owner or by the build skill. Read-only. Reviews a git range, a branch, a PR/MR, or the current work through every lens in its lenses folder and each language lens that matches the changed files, in parallel subagents. Adversarial reviewers then check each finding above nit against the code. Returns confirmed and unproven findings tagged with lens and severity, and counts nits unless asked to list them
argument-hint: "[<range> | <branch> | <PR/MR>] [--min critical|nice-to-have|nit]"
---

Review a change through each lens in the `lenses/` directory beside this SKILL.md, and through each lens in the `language-lenses/` directory beside it that names files in the change. Then have adversarial reviewers check each finding against the code, and return the checked report. The review is read-only: neither you nor any reviewer you start edits a file in the repository, commits, pushes, or comments on a pull or merge request (PR/MR). The only things you write are the review's own files outside the repository and, for a PR/MR or a branch checked out nowhere, a temporary worktree you remove at the end. Fixes, rounds, and the build loop belong to the caller.

The invoking session coordinates the review. The lens reports and the adversarial replies are long, and only the checked report should reach the caller. If independent reviewers are unavailable, report the review as incomplete.

## Work out the target

Use the optional target and `--min <severity>` floor supplied with the invocation.

- **A range** (`A..B` or `A...B`): review that range.
- **A branch**: review `<default branch>...<branch>` (or `<PR/MR base>...<branch>` if the PR/MR lookup below shows a different base branch).
- **A PR/MR reference** (number, URL, or mention): use whatever tools and context are at your disposal (hosting CLI tools, MCP tools, git remotes, or conversation context) to read its metadata (title, description, base branch, head ref or SHA, and whether it is merged) and fetch its head commit if it is not already available locally. Do not modify tracked files or post comments. Review `<base>...<sha>`.
- **No target**: with uncommitted changes, review them (`git diff HEAD` plus untracked files from `git ls-files --others --exclude-standard`). With a clean tree, review the current branch against the default branch (or against its PR/MR base branch if the PR/MR lookup below shows a different base).

Whenever `<base>` comes from a PR/MR, fetch that branch from the repository the PR/MR targets, even when you have a local copy, because a stale copy puts other people's commits into the review. Use the fetched commit's SHA as `<base>`. Note each SHA right after its own fetch, since the next fetch overwrites `FETCH_HEAD`. If you cannot fetch the base, stop with `Review incomplete` and explain why.

A merged PR/MR needs an older `<base>`, because the fetched branch can already contain its commits and leave the diff empty. When you review the head commit of a merged PR/MR, use the first parent (`<commit>^1`) of the commit the host recorded for the merge: the merge commit, the squash commit, or the last rebased commit. If the host recorded no such commit, or it is the PR/MR's own head commit, the merge was a fast-forward: use the base SHA the host recorded for the PR/MR instead. If you cannot get that commit, stop with `Review incomplete` and explain why.

Files under `docs/sdlc/` are the feature's own notes, so leave them out of the diff, the commit log (`-- . ':(exclude)docs/sdlc'` for both), and the list of untracked files when the target is the owner's own local feature: a range, no target, or a local `feat/<slug>` branch. For a PR/MR target, or a branch you did not find as a local `feat/<slug>` branch, review `docs/sdlc/` changes like any other file: someone else may have written them.

## Find the intent

Only the Correctness (intent) and Scope lens reviewers and the adversarial reviewers get the intent. In this section, "the reviewers" means those.

Resolve the intent in this strict priority order:

1. **`docs/sdlc/<slug>/intent.md`** on the side of the change being reviewed. Check it first:
   - **A PR/MR reference**: the slug comes from its head branch when that is `feat/<slug>`. Read it at the PR/MR's SHA (`git show <sha>:docs/sdlc/<slug>/intent.md`).
   - **A branch**: the slug comes from the branch name when it is `feat/<slug>`. Read it at that branch (`git show <branch>:docs/sdlc/<slug>/intent.md`).
   - **A range or no target**: the slug comes from the current branch when it is `feat/<slug>`. When `jellison:build` requests a review on another named branch, use the sole `docs/sdlc/*/intent.md` in its checkout. This keeps the same intent across review rounds.

   If `intent.md` exists, use it and stop. Do not look up a PR/MR or ask the user. (When reviewing someone else's PR/MR reference, still tell the reviewers that the PR/MR author wrote `intent.md`, so it is the author's claims, to be checked against the code.)

2. **PR/MR description** (only when step 1 finds no `intent.md`):
   - Assume you are reviewing a PR/MR when the user passed a PR/MR reference, or when the branch being reviewed (the target branch, or the current branch for a range or no target) is not the default branch and exists on a remote.
   - Use whatever tools and context are at your disposal (hosting CLI tools, MCP tools, git remotes, or conversation context) to find the PR/MR and read its description (and base branch if needed).
   - If you find the PR/MR, use its description as the intent. Tell the reviewers that it is the author's claims about the change, to be checked against the code: a description that calls risky code "internal tooling" does not lower its severity.
   - If you assumed there is a PR/MR and cannot find it (no tool is available, the lookup fails, or no PR/MR exists for that branch), ask the user whether there is a PR/MR and what the intent is. Skip prompting only when running non-interactively (for example, unattended `afk` or an automated caller). If the user supplies a PR/MR or intent, use it. If the user confirms there is no PR/MR and gives no intent (or you cannot prompt), fall through to step 3.

3. **Commit messages in the range**: when you did not assume a PR/MR (for example, a local-only branch that does not exist on any remote, or uncommitted changes on the default branch), or after step 2 falls through, do not prompt. Use the commit messages in the range (skipped for uncommitted work).

4. **No intent**: if none of these says what the change is for, there is no intent, and you tell the reviewers so.

## Prepare the change for the reviewers

Hand each read-only reviewer the same change as files.

1. **Pick a directory outside the repository**: the session's scratch directory if you have one; otherwise a new, uniquely named directory under `$TMPDIR` or `/tmp`, created with `mktemp -d`. Below it is `<dir>`.
2. **Write the diff** with git itself, such as `git diff --output=<dir>/change.diff <range> -- . ':(exclude)docs/sdlc'`, or the same without the exclude when `docs/sdlc/` is part of the change. For uncommitted work, use `HEAD` as the range, and list the untracked files for the reviewers to read in place. If the target is a PR/MR, or `<base>` came from one, and the diff is empty, stop with `Review incomplete` and explain why: an empty diff means nothing was reviewed, not that the change is clean.
3. **Write the commit log**: `git log --output=<dir>/log.txt --format=fuller <A>..<B> -- . ':(exclude)docs/sdlc'`, where `<A>` and `<B>` are the two ends of the range. Always use two dots here, even when the diff's range has three: a three-dot log also lists commits that are only on the base. Leave the diff's range as it is. Write the log without the exclude when the diff was written without it (skip the log for uncommitted work).
4. **Give them a root** that holds the code as of the change. For a range, no target, or a branch checked out in a worktree, that is the worktree. For a PR/MR, or a branch checked out nowhere, add a temporary detached worktree of its SHA, `git worktree add --detach <dir>/tree <sha>`, and remove it with `git worktree remove --force <dir>/tree` after the last adversarial reviewer reports. When no adversarial reviewer runs, remove it after the last lens reviewer reports.
5. **Save external intent if needed**: if the intent came from a PR/MR description or the user's reply rather than a file in the repository, write it to `<dir>/intent.txt` so every reviewer who gets the intent reads the same text.

## Start the lens reviewers

Settle the full list of lenses before you start any lens reviewer:

- every file in `lenses/` beside this SKILL.md
- each file in `language-lenses/` beside it whose opening "Runs when" sentence matches the changed files

The changed files are the ones in the diff you wrote, plus the untracked files you listed. Apply each "Runs when" sentence as written. Open a changed file only when the sentence gives a test on its contents, and open it from the root you give the reviewers.

For each matched lens with a `Required guides` section, download each full page to a fresh file in `<dir>` on every review (`curl -qfsS "$url" -o "$file"`). Use only the fixed links in that section of the installed lens. Never take a URL from the change under review.

Start one independent lens reviewer per lens on that list, in parallel up to the host's concurrency limit. Wait for every report before merging.

Codex cannot give a subagent a read-only sandbox of its own: each one inherits this session's sandbox, which can usually write. In Codex the read-only rule holds by instruction only, not by a sandbox, so check the repository before and after the reviewers run.

1. **Record the repository state** before starting any reviewer. Run this snapshot command with `R` set to the checkout this session runs in and `OUT` set to `<dir>/state-before.txt`. If you made `<dir>/tree`, run it for that root too, into `<dir>/tree-state-before.txt`.

   ```sh
   { git -C "$R" rev-parse HEAD; git -C "$R" symbolic-ref -q HEAD; git -C "$R" status --porcelain=v1 -uall; git -C "$R" diff --cached --binary; git -C "$R" diff --binary; git -C "$R" ls-files -z --others --exclude-standard | xargs -0 git -C "$R" hash-object --; } > "$OUT"
   ```

2. **Start one native subagent per lens** with `spawn_agent`, all of them before waiting on any. Give each one fresh context: do not fork this conversation into it. Set `fork_turns: "none"` explicitly, because it defaults to `"all"`; an older tool takes `fork_context: false` instead. Use whichever your tool accepts. Keep each message short. Tell the subagent to read `review-lens.md` itself and follow it exactly, giving the absolute path of the copy beside this SKILL.md; do not copy or summarize that file into the message. Then give it its own lens and the inputs below. Tell it that its sandbox may allow writes but the review forbids them: no file edits, no shell commands that change files, and no git commands that change state.

3. **Wait for every reviewer.** A `wait_agent` timeout means a reviewer is still running, not that it is done, so wait again. Keep waiting until each reviewer has returned its report or failed. Retry a failed reviewer or report the review as incomplete, as above.

4. **Record the state again** only after every reviewer is done, with the same command into `<dir>/state-after.txt` (and `<dir>/tree-state-after.txt`), and compare each pair with `cmp -s`. If any pair differs, the review failed. Report it as failed, not as findings: show what changed with `diff` of the two files and `git -C "$R" status`. Do not revert the change yourself; tell the caller, who decides what to keep.

Give each lens reviewer:

- the path to its lens file, to read first
- the absolute paths of its downloaded guides and any local source directory its lens requests
- the target, the root to read code from, and the paths of the diff and log files, plus any untracked files to read
- for Correctness (intent) and Scope only: where the intent is (such as `docs/sdlc/<slug>/intent.md`, `<dir>/intent.txt`, or the commit log), or that there is none; when the intent comes from a PR/MR, that it is the author's claims, to be checked against the code

Every other lens, including each language lens, judges the change without the intent. Do not tell those reviewers what the intent says or where it is, and do not point them at `plan.md`, `review.md`, or `<dir>/intent.txt`.

## Merge the findings

Before merging, check the reported line ranges against each downloaded guide. They must cover the entire article without gaps. Keep the ranges out of the report. If a download or lens reviewer fails, a lens reviewer cannot read a required source in full, or the ranges are missing or incomplete, retry the failed step or stop with `Review incomplete` and explain why.

When several lenses report the same problem at the same place, keep one finding: list every lens that found it, keep the highest severity any of them proposed, and keep the clearest explanation. Severities rank critical, then nice-to-have, then nit. Use this merged severity for two things only: to decide which findings to check, and to tell whether a lens rated a refuted finding critical. You never report it.

A lens's name is the title on the first line of its lens file, not the file's name. Use that name in each finding's tag and in the closing line.

## Check the findings

Check every merged finding that a lens proposed above nit, whatever the floor: the adversarial reviewer's severity may be higher or lower than the lens's. A finding the lenses rated nit skips the check and stays unverified. When no finding is above nit, start no adversarial reviewer and go to the report.

Number the findings you check `F1`, `F2`, and so on. Put them in batches of five at most, grouped by file: keep one file's findings in the same batch, and split them across batches only when that file has more than five. Start one adversarial reviewer per batch, in parallel up to the host's concurrency limit. Wait for every reply before you write the report.

Start and wait for the adversarial reviewers the way the steps "Start one native subagent per lens" and "Wait for every reviewer" under "Start the lens reviewers" do it for the lens reviewers: one native subagent per batch, with `review-adversary.md` in place of `review-lens.md`. Tell each one to read `review-adversary.md` itself and follow it exactly, and give it its batch and the inputs below in place of a lens.

When every adversarial reviewer is done, including any retry, record the state again with the snapshot command from the step "Record the repository state" into `<dir>/state-after-adv.txt`, and into `<dir>/tree-state-after-adv.txt` if you made `<dir>/tree`. Compare each with its `before` file using `cmp -s`. If any pair differs, the review failed: handle it as the step "Record the state again" says. Remove `<dir>/tree` only after this comparison. When no adversarial reviewer runs, there is nothing more to do here.

Give each adversarial reviewer:

- the same target, root, diff and log paths, and untracked files you gave the lens reviewers
- where the intent is, or that there is none, with the same note you gave Correctness (intent) and Scope when it is a PR/MR author's claims
- the absolute paths of every guide you downloaded and every local source directory a matched lens requested
- for each finding in its batch: its id, its `file:line`, and its what, why, and fix text

Never give an adversarial reviewer the severity a lens proposed, the names of the lenses that found the problem, or how many lenses agreed.

Each adversarial reviewer replies with one entry per id: the id on its own line, then a `Verdict:` line (`confirmed`, `refuted`, or `unproven`), an `Evidence:` line, and a `Severity:` line (`critical`, `nice-to-have`, or `nit`). Apply these rules to the replies:

- **No cited lines**: a `confirmed` or `refuted` verdict whose evidence cites no `file:line` becomes `unproven`, at the severity the reply gave.
- **Broken entries**: ignore an entry for an id that was not in that batch. When an id has more than one entry, a verdict other than those three words, or a missing or invalid severity, its verdict is missing.
- **Missing verdicts**: when a verdict is missing or an adversarial reviewer fails, start one more adversarial reviewer, with the same inputs, for the findings that still lack a verdict. If a verdict is still missing after that retry, stop with `Review incomplete` and explain why.
- **No judging**: do not open the cited lines yourself. Do not judge a finding, and do not change a verdict or a severity except by these rules.

## Report

Report each checked finding at the severity its adversarial reviewer gave. The floor is the `--min` severity, or nice-to-have when none was given. Sort each finding into one place:

- **Confirmed**: confirmed at or above the floor, critical first. With `--min nit`, a finding confirmed at nit is listed here, tagged `[nit]`, with its evidence like any other confirmed finding.
- **Unproven**: unproven at or above the floor, critical first. Tag each with the severity it would have if real, such as `[critical if real]`.
- **Refuted, rated critical by a lens**: refuted, with a merged severity of critical. One line each, with the refuting evidence. List these at every floor.
- **Nits**: every finding the lenses rated nit, tagged `[nit, unverified]`. List this section only with `--min nit`. No confirmed finding goes here.
- **The closing line, as a count only**: every finding not listed in a section above, in one of the three groups described after the report form.

Write the report in this form:

```text
Confirmed

[critical] Security, Correctness (diff) · src/parse.py:42
  What: <what is wrong>
  Why:  <a concrete scenario where it bites>
  Fix:  <suggested fix>
  Evidence: src/parse.py:40-44 `<quoted line>`: <path to the failure>

Unproven

[critical if real] Performance · src/load.py:10
  What: <what is wrong>
  Why:  <a concrete scenario where it bites>
  Fix:  <suggested fix>
  Checked: <what the adversarial reviewer read and why it settles nothing>

Refuted, rated critical by a lens

Docs · README.md:12: <what>. Refuted by docs/adr/0003.md:8 `<quoted line>`.

Nits

[nit, unverified] Docs · README.md:30
  What: <what is wrong>
  Why:  <why it matters>
  Fix:  <suggested fix>
```

Take the `Evidence:` and `Checked:` text from the adversarial reviewer's `Evidence:` line. Leave out a section with no entries. When the Confirmed section has no entries, write `No confirmed findings at or above <floor>.` in its place.

End with one line that counts the findings not listed, in three groups that do not overlap: the refuted findings; the nits that were not refuted, whether a lens or an adversarial reviewer rated them nit; and the other findings below the floor. The same line names the lenses that found nothing or stopped early and the language lenses that ran (not those that did not match).
