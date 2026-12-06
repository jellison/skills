---
name: land
description: Use when the owner asks to land a branch, onto a local branch or through a pull request. Works on any branch, whether or not it came through intent and build. Rebases, verifies, squashes it to one commit (dropping any docs/sdlc files), then fast-forwards the branch or pushes and opens the PR
argument-hint: "<branch> | pr [base]"
disable-model-invocation: true
---

Land the branch checked out where this session is. Use the target the owner supplied with the invocation:

- **`<branch>`**, such as `main`: land locally. The work becomes one commit on `<branch>`, and the feature branch (and its worktree, if it has one) is removed.
- **`pr [base]`**: land through a pull request onto `base`, the default branch when left out. The work is pushed as one commit to `origin` and a PR is opened. The branch stays for follow-ups.
- **Nothing**: ask the owner which of the two they want, and wait.

This works whether or not the branch went through the intent and build skills, and whether the session is in a linked worktree or in the main checkout. Nothing gates it: the owner starting it is the go-ahead.

Names used below:

- `<feature-branch>`: the current branch (`git branch --show-current`). If it is empty (detached HEAD), or it is the branch you're landing onto, stop and tell the owner.
- `<main-checkout>`: the first path in `git worktree list`.
- `<here>`: this session's checkout (`git rev-parse --show-toplevel`). It is a **linked worktree** when it differs from `<main-checkout>`, and the **main checkout** otherwise.
- `<docs>`: the directory under `docs/sdlc/` that holds this branch's `intent.md`, if there is one. Most branches have none; then skip every step that mentions `<docs>`.

## Check the starting point

- `<here>` must have no uncommitted changes to tracked files. If it has some, stop and ask the owner whether to commit them first.
- **Local, from a linked worktree**: the main checkout must already be on `<branch>` with no uncommitted changes to tracked files. Check it with `git -C <main-checkout> status` without leaving the worktree. If it isn't ready, stop and tell the owner what to switch or commit; don't change the main checkout's branch yourself.
- **Local, from the main checkout**: `<branch>` must exist locally. You will switch to it at the end.
- **PR**: `git remote get-url origin` must succeed. If there is no `origin` remote, stop and say so plainly. `gh` must be installed and signed in (`gh auth status`). Run `git fetch origin`; the target is `origin/<base>`.

Below, `<onto>` is `<branch>` for a local land and `origin/<base>` for a PR. If `git log --oneline <onto>..HEAD` is empty, stop: there is nothing to land.

## Land it

Do steps 1 to 5 where this session already is. Don't `cd` out of it.

1. **Rebase.** Note the current HEAD, then `git rebase <onto>`. On conflicts, resolve them, `git add` the files, and `git rebase --continue`. Keep a list of the files you resolved.
2. **Run the repository's checks**: the tests, linters, and builds its README, agent instructions, or CI configuration name. Fix what fails and commit each fix as a new commit.
3. **Review forced changes.** If step 1 needed conflict resolution or step 2 needed fixes, run the `jellison:review` skill on just those changes with `--min critical`: the fix commits as a range, and the conflict resolutions by pointing the review at the rebased commits that touched the files you resolved. Fix what it returns and review those fixes again at the same floor until it comes back clean. When the rebase was clean and the checks passed, skip this step.
4. **Gather the story.** If `<docs>/intent.md` exists, read it and save a copy to a temporary file outside the repository, such as the session's scratch directory. Otherwise read `git log <onto>..HEAD` and `git diff <onto>...HEAD` to understand what the branch does and why. The commit message and the PR body come from this.
5. **Squash.** Write the commit message to a temporary file: a conventional commit (`<type>(<scope>): <description>`) describing what the diff does, with a short body when the why is not obvious. Then:

   ```bash
   git reset --soft "$(git merge-base <onto> HEAD)"
   git rm -r -q -f --ignore-unmatch -- <docs>   # only when <docs> exists
   git commit -F <message-file>
   ```

   If nothing is staged before the commit, stop: the branch has no change to land. `git log --oneline <onto>..HEAD` must now show exactly one commit.

6. **Finish.**
   - **Local, from a linked worktree**: note the worktree's path (`<here>`) as `<worktree-path>`. Fast-forward with `git -C <main-checkout> merge --ff-only <feature-branch>`; this works from inside the worktree. If it refuses because `<branch>` moved, go back to step 1. Once the fast-forward succeeds, get the session out of the worktree, then remove it.

     **Leave the worktree.** In Codex CLI, a shell command changes directories for that command only. After the fast-forward, report the landed commit and give the owner the exact `/cd <main-checkout>` command. Ask them to say “finish cleanup” there. On that turn, verify the session root is the main checkout and the saved worktree still has the same feature branch at the landed commit before removing it. If the owner ends the session instead, give them the cleanup command below.

     In Claude Code, try these in order, and after each one check where the session is with a separate `pwd` call. Stop at the first that puts it outside `<worktree-path>`:

     1. The ExitWorktree tool with `action: "keep"`. This works when this session entered the worktree with EnterWorktree.
     2. `cd <main-checkout>` in its own Bash call. This works when the session got into the worktree with `cd`, for example after making it with `git worktree add`: the session's starting directory is still the main checkout, so the shell can go back there.
     3. The EnterWorktree tool with `path: "<worktree-path>"`, then ExitWorktree with `action: "keep"`. This adopts a worktree the session didn't enter through the tool, then leaves it for the session's starting directory.

     Then remove the worktree and the branch: `git -C <main-checkout> worktree remove <worktree-path>` and `git -C <main-checkout> branch -D <feature-branch>`. Report the new commit on `<branch>`.

     Never remove the worktree while the session is still in it. If Claude Code cannot leave the worktree or the Codex session is still rooted there, leave the worktree and branch in place. Tell the owner the land itself is done, and give them the cleanup command to run after this session ends: `git -C <main-checkout> worktree remove <worktree-path> && git -C <main-checkout> branch -D <feature-branch>`.
   - **Local, from the main checkout**: `git switch <branch>`, then `git merge --ff-only <feature-branch>`. If it refuses because `<branch>` moved, `git switch <feature-branch>` and go back to step 1. Once it succeeds, `git branch -D <feature-branch>` and report the new commit on `<branch>`.
   - **PR**: `git push -u origin <feature-branch>`. If `origin` already has `<feature-branch>` with other history, stop and ask the owner; never force-push. Write the PR body to a temporary file, from the saved intent when there is one and from the commits and diff otherwise, for a reviewer who will not open the code:
     - **Why**: the problem, as a paragraph.
     - **What changes**: behavior before and after, and the design choices worth a reviewer's opinion, as a paragraph.
     - **Risk**: breaking changes, migrations, configuration, rollout. Leave it out when there are none.
     - **Verification**: each acceptance criterion with its evidence when there is an intent; otherwise the checks you ran in step 2.

     Name behavior, not files or functions. Then `gh pr create --base <base> --head <feature-branch> --title "<commit subject>" --body-file <body-file>`, and report the PR URL.

     The branch stays, and so does its worktree if it has one. Review follow-ups are new commits on `<feature-branch>`, pushed with a plain `git push`; never force-push. Tell the owner how to clean up after the PR merges: `git -C <main-checkout> worktree remove <worktree-path> && git -C <main-checkout> branch -D <feature-branch>` from a linked worktree, or `git switch <base> && git branch -D <feature-branch>` from the main checkout.
