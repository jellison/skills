# Release notes

## v0.1.0 (2026-12-05)

- First release of the `jellison` plugin and the `jellison-plugins` marketplace.
- Skills: `intent`, `build`, `review` with eight lens files, `land` for local and pull request landings, `afk`, and `handoff`.
- A read-only `review-lens` agent that `review` starts once per lens.
- Hooks: session-start context, a build entry gate, a stop gate scoped to build sessions, and a land entry gate. All are bash, jq, and git. Tested with Claude Code 2.1.337; needs 2.1.218 or later.
- The `review-lens` agent has file-reading tools only; `review` hands it the diff, the log, and a root with the code as files. For a pull request, the author's description and intent are treated as claims to check, not as the stakes.
- Feature worktrees live at `.claude/worktrees/<slug>` on `feat/<slug>`. `intent` creates the worktree and enters it with EnterWorktree, and `build` and `land` run in that same session. The hooks read the feature from the session's working directory, so neither skill takes a slug and no state is kept outside the repository.
- `build` refuses to start outside a feature's worktree, on the default branch, or when the default branch can't be found.
- A local `land` leaves the worktree with ExitWorktree before it fast-forwards the main checkout and removes the worktree.
- Acceptance criteria may wrap over several lines; `(verified: ...)` can sit on any line of the criterion.
- Feature state lives in `docs/sdlc/<slug>/intent.md` and `review.md` on the feature branch; no CLI and no registration step.
