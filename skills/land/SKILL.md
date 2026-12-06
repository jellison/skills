---
name: land
description: Use when the owner asks to land a finished feature, onto a local branch or through a pull request. Rebases, verifies, squashes it to one commit without its docs/sdlc files, then fast-forwards the branch or pushes and opens the PR
argument-hint: "<branch> | pr [base]"
disable-model-invocation: true
---

Land a finished feature. The arguments are `$ARGUMENTS`:

- **`<branch>`**, such as `main`: land locally. The feature becomes one commit on `<branch>` in the main checkout, and its worktree and branch are removed.
- **`pr [base]`**: land through a pull request onto `base`, the default branch when left out. The feature is pushed as one commit to `origin` and a PR is opened. The worktree stays for follow-ups.
- **Nothing**: ask the owner which of the two they want, and wait.

Land runs in the feature's worktree session, the same one that built it: the feature is the one checked out where this session is, normally `.claude/worktrees/<slug>` on `feat/<slug>`, and the land entry hook refuses anywhere else. If the session is not there, enter the worktree with the EnterWorktree tool first. The main checkout is the first path in `git worktree list`. A hook let this skill start only because a passing review covers the feature's current code.

## Check the destination first

- **Local**: the main checkout must already be on `<branch>` with no uncommitted changes to tracked files. Check it with `git -C <main-checkout> status` without leaving the worktree. If it isn't ready, stop and tell the owner what to switch or commit; don't change the main checkout's branch yourself.
- **PR**: `git remote get-url origin` must succeed. If there is no `origin` remote, stop and say so plainly. `gh` must be installed and signed in (`gh auth status`). Run `git fetch origin`; the target is `origin/<base>`.

Below, `<onto>` is `<branch>` for a local land and `origin/<base>` for a PR.

## Land it

Do steps 1 to 6 in the feature worktree, where this session already is. Don't `cd` out of it.

1. **Rebase while `docs/sdlc` is still there.** Note the current HEAD, then `git rebase <onto>`. On conflicts, resolve them, `git add` the files, and `git rebase --continue`. Keep a list of the files you resolved.
2. **Run the repository's checks**: the tests, linters, and builds its README, `CLAUDE.md`, or CI configuration name. Fix what fails and commit each fix as a new commit.
3. **Review forced changes.** If step 1 needed conflict resolution or step 2 needed fixes, run the `jellison:review` skill on just those changes with `--min critical`: the fix commits as a range, and the conflict resolutions by pointing the review at the rebased commits that touched the files you resolved. Fix what it returns and review those fixes again at the same floor until it comes back clean. When the rebase was clean and the checks passed, skip this step.
4. **Record the rebased code as reviewed.** Always do this, after step 3 if it ran. It keeps the land gate letting `/jellison:land` start if this land has to be run again before the squash: set `reviewed` in `docs/sdlc/<slug>/review.md` to the current HEAD (`git rev-parse HEAD`), and commit just that file. The squash drops `docs/sdlc`, so this commit never reaches `<onto>`.
5. **Read the intent.** Read `docs/sdlc/<slug>/intent.md` and save a copy to a temporary file outside the repository, such as the session's scratch directory. The PR body and the commit message come from it.
6. **Squash, dropping `docs/sdlc`.** Write the commit message to a temporary file: a conventional commit (`<type>(<scope>): <description>`) describing what the diff does, with a short body when the why is not obvious. Then:

   ```bash
   git reset --soft "$(git merge-base <onto> HEAD)"
   git rm -r -q -f --ignore-unmatch -- docs/sdlc/<slug>
   git commit -F <message-file>
   ```

   If nothing is staged after the `git rm`, stop: the feature has no change outside its docs. `git log --oneline <onto>..HEAD` must now show exactly one commit.

7. **Finish.**
   - **Local**: note the worktree's real path (`git rev-parse --show-toplevel`), then leave it with the ExitWorktree tool and `action: "keep"`. Don't assume where that leaves the session; run every command below against the main checkout by path. Fast-forward with `git -C <main-checkout> merge --ff-only feat/<slug>`. If it refuses because `<branch>` moved, enter the worktree again with EnterWorktree and go back to step 1. Once the fast-forward succeeds, remove the worktree and the branch: `git -C <main-checkout> worktree remove <worktree-path>` with the path you noted, and `git -C <main-checkout> branch -D feat/<slug>`. Report the new commit on `<branch>`.

     Never remove the worktree while the session is still in it. ExitWorktree only leaves a worktree this session entered with EnterWorktree. When this session did not enter the worktree with EnterWorktree (the owner started Claude there, or a previous session entered it), ExitWorktree reports that no worktree session is active. Then run the fast-forward as `git -C <main-checkout> merge --ff-only feat/<slug>`, leave the worktree and branch in place, and give the owner the cleanup command to run after this session ends, with the worktree's real path: `git -C <main-checkout> worktree remove <worktree-path> && git -C <main-checkout> branch -D feat/<slug>`.
   - **PR**: from the worktree, `git push -u origin feat/<slug>`. If `origin` already has `feat/<slug>` with other history, stop and ask the owner; never force-push. Write the PR body to a temporary file from the saved intent, for a reviewer who will not open the code:
     - **Why**: the problem, as a paragraph.
     - **What changes**: behavior before and after, and the design choices worth a reviewer's opinion, as a paragraph.
     - **Risk**: breaking changes, migrations, configuration, rollout. Leave it out when there are none.
     - **Verification**: each acceptance criterion with its evidence.

     Name behavior, not files or functions. Then `gh pr create --base <base> --head feat/<slug> --title "<commit subject>" --body-file <body-file>`, and report the PR URL.

     The worktree stays, and so does the session in it. Review follow-ups are new commits on `feat/<slug>`, pushed with a plain `git push`; never force-push. Tell the owner the cleanup command for after the PR merges, with the worktree's real path from `git rev-parse --show-toplevel`: `git -C <main-checkout> worktree remove <worktree-path> && git -C <main-checkout> branch -D feat/<slug>`.
