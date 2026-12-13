---
name: land
description: Use only when the owner explicitly asks to land the current branch, by command or in conversation. Rebase, verify, and squash the work to one commit, then fast-forward a local branch or open a pull request.
argument-hint: <branch> | pr [base]
---

Land the branch checked out where this session is when the owner explicitly asks. For example, “Great, let's /land main” authorizes a local land onto `main`. After a successful build or review, wait for the owner to request landing.

Use the target from the owner's request.

- **`<branch>`**, such as `main`: land locally. The work becomes one commit on `<branch>`, and the feature branch (and its worktree, if it has one) is removed.
- **`pr [base]`**: land through a pull request onto `base`, the default branch when left out. The work is pushed as one commit to `origin` and a PR is opened. The branch stays for follow-ups.
- **Nothing**: ask the owner which of the two they want, and wait.

This works whether or not the branch went through the intent and build skills, and whether the session is in a linked worktree or in the main checkout.

Names used below:

- `<feature-branch>`: the current branch (`git branch --show-current`). If it is empty (detached HEAD), or it is the branch you're landing onto, stop and tell the owner.
- `<main-checkout>`: the first path in `git worktree list`.
- `<here>`: this session's checkout (`git rev-parse --show-toplevel`). It is a **linked worktree** when it differs from `<main-checkout>`, and the **main checkout** otherwise.
- `<docs>`: the directory under `docs/sdlc/` that holds this branch's `intent.md`, if there is one. Most branches have none; then skip every step that mentions `<docs>`.

## Check the starting point

- Before rebasing, `<here>` must have no uncommitted changes to tracked files. On the feature branch, you may commit your own pending changes for this task. If other tracked edits remain, stop and ask the owner how to handle them.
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
   - **Local, from a linked worktree**: note the worktree's path (`<here>`) as `<worktree-path>`. Fast-forward with `git -C <main-checkout> merge --ff-only <feature-branch>`; this works from inside the worktree. If it refuses because `<branch>` moved, go back to step 1. Once the fast-forward succeeds, clean up the worktree and branch:

     **Clean up the worktree.** An Antigravity session can't move its own workspace root out of the worktree, and removing the worktree deletes that folder, so the removal is the last command of the land. First get the new commit with `git -C <main-checkout> log -1 --oneline <branch>`, and tell the owner the land succeeded and which commit it produced, so they have it even if the session can't continue.

     Then remove the worktree and the branch in one command, so nothing has to start from the deleted folder between the two: `git -C <main-checkout> worktree remove <worktree-path> && git -C <main-checkout> branch -D <feature-branch>`. Once it succeeds, run nothing else from the session root. Tell the owner the worktree and branch are gone and that they can keep working in a new Antigravity session in the main checkout (`cd <main-checkout> && agy`).

     If git refuses, for example because the worktree has untracked or modified files, or the owner declines the command, don't force it. Leave the worktree and branch in place, quote git's message, and give the owner the same command to run themselves.
   - **Local, from the main checkout**: `git switch <branch>`, then `git merge --ff-only <feature-branch>`. If it refuses because `<branch>` moved, `git switch <feature-branch>` and go back to step 1. Once it succeeds, `git branch -D <feature-branch>` and report the new commit on `<branch>`.
   - **PR**: `git push -u origin <feature-branch>`. If `origin` already has `<feature-branch>` with other history, stop and ask the owner; never force-push. Write the PR body to a temporary file, from the saved intent when there is one and from the commits and diff otherwise, for a reviewer who will not open the code:
     - **Why**: the problem, as a paragraph.
     - **What changes**: behavior before and after, and the design choices worth a reviewer's opinion, as a paragraph.
     - **Risk**: breaking changes, migrations, configuration, rollout. Leave it out when there are none.
     - **Verification**: each acceptance criterion with its evidence when there is an intent; otherwise the checks you ran in step 2.

     Name behavior, not files or functions. Then `gh pr create --base <base> --head <feature-branch> --title "<commit subject>" --body-file <body-file>`, and report the PR URL.

     The branch stays, and so does its worktree if it has one. Review follow-ups are new commits on `<feature-branch>`, pushed with a plain `git push`; never force-push. Tell the owner how to clean up after the PR merges: `git -C <main-checkout> worktree remove <worktree-path> && git -C <main-checkout> branch -D <feature-branch>` from a linked worktree, or `git switch <base> && git branch -D <feature-branch>` from the main checkout.
