# Release notes

## v0.8.0 (2026-12-30)

- feat(review): add a Clean Code lens and use it while building

## v0.7.0 (2026-12-26)

- fix(review): keep the intent from lenses that judge without it
- feat(review): check lens findings with an adversarial reviewer

## v0.6.0 (2026-12-22)

- feat(build): accept direct requests and review findings
- docs(site): explain agentic engineering and compare spec toolkits
- feat(intent): draft first and ask only when the owner needs to decide
- fix(review): require full Go guides on every review

## v0.5.1 (2026-12-15)

- fix(land): state the outcome instead of the commands

## v0.5.0 (2026-12-14)

- feat(review): resolve PR/MR intent without hardcoded gh and run in-session on Claude

## v0.4.1 (2026-12-14)

- fix(intent): infer stakes from the repository and interview
- ci(pages): publish the guide from docs/site
- docs(guide): explain the Claude Code skills and workflow

## v0.4.0 (2026-12-12)

- feat(land): remove the worktree automatically in Codex and Antigravity
- fix(review): let the review fork wait for its reviewers in Claude Code
- feat(review): add language lenses, starting with a Go Expert
- feat(voice): add opt-in chat voices for Claude Code and Codex

## v0.3.0 (2026-12-08)

- feat(release): generate release notes from commits since last tag
- feat(build): add upfront design, paper review, and slicing phase

## v0.2.1 (2026-12-07)

- Agents can make local commits for their own work on a feature branch without asking, whether or not you use the SDLC skills.

## v0.2.0 (2026-12-07)

- Antigravity CLI can now install the same six skills and lifecycle hooks from `plugins/antigravity`. Claude Code, Codex CLI, and Antigravity share feature worktrees, `intent.md`, `review.md`, and review lenses.
- Reorganized the repository into a single source under `src/` that generates clean, per-harness plugin bundles in `plugins/{claude,codex,antigravity}/` via `scripts/build.py`. CI verifies with `scripts/build.py --check` that committed bundles stay in sync with `src/`.
- Codex CLI can install the same six skills from the marketplace. Both hosts share feature worktrees, review lenses, and build gates.
- In Codex, `review` starts one native subagent per lens with fresh context and the same reviewer brief as Claude Code's `review-lens` agent. Codex can't give a subagent a read-only sandbox, so the read-only rule holds by instruction only. `review` records the repository state before and after the reviewers run, and reports the review as failed if anything changed. The `codex exec --sandbox read-only` workers are gone: Codex's auto-review could deny them, and on macOS they could fail silently inside the parent sandbox.

- `land` no longer has an entry gate. It lands whatever branch the session is on, from a linked worktree or the main checkout, with or without `docs/sdlc` files from `intent` and `build`.
- A local `land` from a linked worktree now cleans up even when the session didn't enter the worktree with EnterWorktree, such as one made with `git worktree add`. It fast-forwards first, returns the session to the main checkout the host's usual way, then removes the worktree and branch with git. In Claude Code that is ExitWorktree with `keep`, or a `cd` when ExitWorktree has nothing to exit. When the session can't leave, it hands the owner a cleanup command.
- The agent can now start `intent` itself, but only when you ask for it or say yes to its offer. A conversation that turns into a feature can move into the SDLC without you retyping the command.
- You can ask the agent to land in conversation, for example “land this on main.” `afk` and `handoff` still start only when you type them.
- `intent` now creates the feature's worktree the way the host normally does, instead of always at `.claude/worktrees/<slug>`. The branch is still `feat/<slug>` from the local default branch. In Claude Code, EnterWorktree picks the folder.
- Session start now gives the full orchestrator mode in every session: delegate hands-on work, steer running agents instead of restarting them, start independent agents together, and answer from memory only when no tools are needed. Subagents are told to ignore it.

## v0.1.0 (2026-12-05)

- First release of the `jellison` plugin and the `jellison-plugins` marketplace.
- Skills: `intent`, `build`, `review` with eight lens files, `land` for local and pull request landings, `afk`, and `handoff`.
- A read-only `review-lens` agent that `review` starts once per lens.
- Hooks: session-start context, a build entry gate, a stop gate scoped to build sessions, and a land entry gate. All are bash, jq, and git. Tested with Claude Code 2.1.337; needs 2.1.218 or later, for `background: false` on forked skills and for the worktree tools the flow uses (ExitWorktree, EnterWorktree with `path`, and prompt-free entry under `.claude/worktrees/`). Hooks seeing the worktree as `cwd` after EnterWorktree is tested on 2.1.337 only.
- The `review-lens` agent has file-reading tools only; `review` hands it the diff, the log, and a root with the code as files. For a pull request, the author's description and intent are treated as claims to check, not as the stakes.
- Feature worktrees live at `.claude/worktrees/<slug>` on `feat/<slug>`. `intent` creates the worktree and enters it with EnterWorktree, and `build` and `land` run in that same session. The hooks read the feature from the session's working directory, so neither skill takes a slug and no state is kept outside the repository.
- `build` refuses to start outside a feature's worktree, on the default branch, or when the default branch can't be found.
- A local `land` leaves the worktree with ExitWorktree, then fast-forwards, removes the worktree, and deletes the branch with `git -C <main-checkout>`, by the worktree's real path.
- The build stop gate holds a session only while the feature's `review.md` says `status: building`, so the same session can land the feature or write the next intent.
- Acceptance criteria may wrap over several lines; `(verified: ...)` can sit on any line of the criterion.
- Feature state lives in `docs/sdlc/<slug>/intent.md` and `review.md` on the feature branch; no CLI and no registration step.
