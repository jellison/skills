---
name: land
description: Use when the owner asks to land a finished feature, onto a local branch or through a pull request. Rebases, verifies, squashes it to one commit without its docs/sdlc files, then fast-forwards the branch or pushes and opens the PR
argument-hint: "<branch> | pr [base]  [slug]"
disable-model-invocation: true
---

Land a finished feature. The arguments are `$ARGUMENTS`:

- **`<branch>`**, such as `main`: land locally. The feature becomes one commit on `<branch>` in the main checkout, and its worktree and branch are removed.
- **`pr [base]`**: land through a pull request onto `base`, the default branch when left out. The feature is pushed as one commit to `origin` and a PR is opened. The worktree stays for follow-ups.
- **Nothing**: ask the owner which of the two they want, and wait.

A slug among the arguments names the feature. Otherwise it is the `feat/<slug>` branch you are on, or the only feature in flight; if that is unclear, ask. The feature's worktree is the one on `feat/<slug>`, and the main checkout is the first path in `git worktree list`. A hook let this skill start only because a passing review covers the feature's current code.

## Check the destination first

- **Local**: the main checkout must already be on `<branch>` with no uncommitted changes to tracked files. If it isn't, stop and tell the owner what to switch or commit; don't change the main checkout's branch yourself.
- **PR**: `git remote get-url origin` must succeed. If there is no `origin` remote, stop and say so plainly. `gh` must be installed and signed in (`gh auth status`). Run `git fetch origin`; the target is `origin/<base>`.

Below, `<onto>` is `<branch>` for a local land and `origin/<base>` for a PR.

## Land it

Work in the feature worktree.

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
   - **Local**: from the main checkout, `git merge --ff-only feat/<slug>`. If it refuses because `<branch>` moved, go back to step 1. Then remove the worktree and the branch: find the feature worktree's path in `git worktree list` (the one on `feat/<slug>`), then `git worktree remove <path>` and `git branch -D feat/<slug>`. Report the new commit on `<branch>`.
   - **PR**: `git push -u origin feat/<slug>`. If `origin` already has `feat/<slug>` with other history, stop and ask the owner; never force-push. Write the PR body to a temporary file from the saved intent, for a reviewer who will not open the code:
     - **Why**: the problem, as a paragraph.
     - **What changes**: behavior before and after, and the design choices worth a reviewer's opinion, as a paragraph.
     - **Risk**: breaking changes, migrations, configuration, rollout. Leave it out when there are none.
     - **Verification**: each acceptance criterion with its evidence.

     Name behavior, not files or functions. Then `gh pr create --base <base> --head feat/<slug> --title "<commit subject>" --body-file <body-file>`, and report the PR URL.

     The worktree stays. Review follow-ups are new commits on `feat/<slug>`, pushed with a plain `git push`; never force-push. After the PR merges, the owner cleans up with `git worktree remove <path> && git branch -D feat/<slug>`, where `<path>` is the worktree on `feat/<slug>` in `git worktree list`.
