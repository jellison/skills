---
name: land
description: Use only when the owner explicitly asks to land a branch, by command or in conversation. Rebase, verify, and squash the work to one commit, then fast-forward a local branch or open a pull or merge request.
argument-hint: <branch> | pr [base]
---

Land a branch when the owner explicitly asks. For example, “Great, let's /land main” authorizes a local land onto `main`. After a successful build or review, wait for the owner to request landing.

Use the target from the owner's request.

- **`<branch>`**, such as `main`: land locally. The work becomes one commit on `<branch>`, and everything made only to hold it is removed.
- **`pr [base]`**: land through a pull or merge request (PR/MR) onto `base`, the default branch when left out. The work is pushed as one commit to `origin` and a PR/MR is opened. The branch stays for follow-ups.
- **Nothing**: ask the owner which of the two they want, and wait.

This works whether or not the branch went through the intent and build skills, and whether the work is in a linked worktree or in the main checkout.

Names used below:

- `<feature-branch>`: the branch holding the work the owner means, usually the one checked out where this session is. When the session is on the target and the work plainly lives elsewhere, such as a worktree made during this session, land that; when it isn't plain, ask. If the work has no branch (detached HEAD), stop and tell the owner.
- `<main-checkout>`: the first path in `git worktree list`.
- `<work>`: the checkout that has `<feature-branch>` checked out. It is a **linked worktree** when it differs from `<main-checkout>`, and the **main checkout** otherwise.
- `<docs>`: the directory under `docs/sdlc/` in `<work>` that holds this branch's `intent.md`, if there is one. Most branches have none; then skip every step that mentions `<docs>`.

## Check the starting point

- Before rebasing, `<work>` must have no uncommitted changes to tracked files. On the feature branch, you may commit your own pending changes for this task. If other tracked edits remain, stop and ask the owner how to handle them.
- **Local, work in a linked worktree**: by the fast-forward, the main checkout must be on `<branch>` with no uncommitted changes to tracked files. If it isn't, stop and tell the owner what to switch or commit; don't change the main checkout's branch yourself, because the owner may be working there.
- **Local, work in the main checkout**: `<branch>` must exist locally. You will switch to it at the end.
- **PR**: there must be an `origin` remote; if there is none, stop and say so plainly. If you have no way to open a PR/MR on its host, say so before pushing and let the owner decide; they may still want the branch pushed. Run `git fetch origin`; the target is `origin/<base>`.

Below, `<onto>` is `<branch>` for a local land and `origin/<base>` for a PR. If `git log --oneline <onto>..<feature-branch>` is empty, stop: there is nothing to land.

## Land it

Do steps 1 to 5 in `<work>` wherever this session is, so step 3's review reads its code and intent there.

1. **Rebase.** Note the current HEAD, then `git rebase <onto>`. On conflicts, resolve them, `git add` the files, and `git rebase --continue`. Keep a list of the files you resolved.
2. **Run the repository's checks**: the tests, linters, and builds its README, agent instructions, or CI configuration name. Fix what fails and commit each fix as a new commit.
3. **Review forced changes.** If step 1 needed conflict resolution or step 2 needed fixes, run the `jellison:review` skill on just those changes with `--min critical`: the fix commits as a range, and the conflict resolutions by pointing the review at the rebased commits that touched the files you resolved. Fix the confirmed findings it reports, then review those fixes again at the same floor. Repeat until a complete review confirms none. A review that fails or ends with `Review incomplete` says nothing about the code, so never read it as confirming none: run it again. If it still does not complete, stop before the squash and tell the owner why and what state the branch is in. Once a complete review confirms none, tell the owner about any unproven findings the reviews reported. When the rebase was clean and the checks passed, skip this step.
4. **Gather the story.** If `<docs>/intent.md` exists, read it and save a copy to a temporary file outside the repository, such as the session's scratch directory. Otherwise read `git log <onto>..HEAD` and `git diff <onto>...HEAD` to understand what the branch does and why. The commit message and the PR/MR body come from this.
5. **Squash.** If `<docs>/review.md` has a `## Refuted` section, note its findings for the final report first, because the squash deletes the file. Write the commit message to a temporary file: a conventional commit (`<type>(<scope>): <description>`) describing what the diff does, with a short body when the why is not obvious. Then:

   ```bash
   git reset --soft "$(git merge-base <onto> HEAD)"
   git rm -r -q -f --ignore-unmatch -- <docs>   # only when <docs> exists
   git commit -F <message-file>
   ```

   If nothing is staged before the commit, stop: the branch has no change to land. `git log --oneline <onto>..HEAD` must now show exactly one commit.

6. **Finish.**
   - **Local**: fast-forward `<branch>` in the main checkout to `<feature-branch>`; only a fast-forward. If `<branch>` moved, go back to step 1.

     Then clean up. When you're done, the main checkout is on `<branch>` at the new commit, and nothing that existed only for this work remains: its worktree, `<feature-branch>`, or any other branch or folder. Look at what is actually left before you report it gone. Don't delete a branch that holds commits which didn't land, since they would be lost. If you can't finish, tell the owner exactly what remains.

     If this session is in the worktree, it can't move its workspace root out, and removing the worktree deletes that folder, so the removal comes last. Before it, tell the owner the land succeeded and the new commit on `<branch>`, so they have it even if the session can't continue. Then remove what is left and check the result in one command, so nothing has to start from the deleted folder, and run nothing from the session root afterwards. Tell the owner they can keep working in a new Antigravity session in the main checkout (`cd <main-checkout> && agy`). If git refuses, for example over untracked or modified files, or the owner declines, don't force it: quote git's message.
   - **PR**: `git push -u origin <feature-branch>`. If `origin` already has `<feature-branch>` with other history, stop and ask the owner; never force-push. Write the PR/MR body from what step 4 gathered, for a reviewer who will not open the code:
     - **Why**: the problem, as a paragraph.
     - **What changes**: behavior before and after, and the design choices worth a reviewer's opinion, as a paragraph.
     - **Risk**: breaking changes, migrations, configuration, rollout. Leave it out when there are none.
     - **Verification**: each acceptance criterion with its evidence when there is an intent; otherwise the checks you ran in step 2.

     Name behavior, not files or functions. Then open a PR/MR from `<feature-branch>` against `<base>`, titled with the commit subject, and report its URL.

     The branch stays, and so does its worktree if it has one. Review follow-ups are new commits on `<feature-branch>`; never force-push. Tell the owner what to remove once the PR/MR merges: `<feature-branch>`, its worktree, and anything else made only for this work, by name and path.

## Final report

List every finding that a lens rated critical and an adversarial reviewer refuted, with the refuting evidence, or say there were none. They come from two places: the `Refuted, rated critical by a lens` section of each review step 3 ran, and the `## Refuted` findings you noted in step 5. They do not block the land. If removing the worktree could end this session, give the owner this list before the removal.
