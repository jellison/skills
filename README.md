# jellison

A set of software-engineering skills for Claude Code. Three of them, intent, build, and land, form a workflow that takes a change from an agreed intent to a reviewed, landed commit. The others, review, afk, and handoff, work on their own in any session.

## Install

```text
/plugin marketplace add jellison/skills
/plugin install jellison@jellison-plugins
```

## Requirements

- Claude Code, tested with 2.1.337. It needs at least 2.1.218, the first release where a forked skill honors `background: false`. The worktree flow needs features that are all older than that: ExitWorktree (2.1.72), EnterWorktree's `path` for an existing worktree (2.1.105), switching worktrees mid-session (2.1.157), and entering worktrees under `.claude/worktrees/` without a prompt (2.1.206). The changelog dates neither the `UserPromptExpansion` hook event nor hooks receiving the worktree as `cwd` after EnterWorktree, so those are tested on 2.1.337 only; on an older release the skills may run without their entry gates, or the gates may not see the feature.
- macOS or Linux
- bash, git 2.31 or later, and jq
- `gh`, signed in, only for reviewing pull requests and for `/jellison:land pr`

## Skills

| Skill | Who starts it | What it does |
| :- | :- | :- |
| `/jellison:intent` | you | Interviews you about your intent and ends in an approved `intent.md`. Part of the SDLC workflow. |
| `/jellison:build` | you or Claude | Implements an approved intent and reviews it in rounds until every acceptance criterion holds. Part of the SDLC workflow. |
| `/jellison:land <branch>` or `pr [base]` | you | Lands a finished feature on a local branch or through a pull request. Part of the SDLC workflow. |
| `/jellison:review [target] [--min severity]` | you or Claude | Reviews a range, a branch, a pull request number, or uncommitted work. Runs one read-only reviewer per lens in parallel and returns merged findings rated critical, nice-to-have, or nit. |
| `/jellison:afk [task]` | you | Keeps working while you are away, makes informed decisions instead of waiting for you, and reports them when it finishes. Never lands. |
| `/jellison:handoff [next focus]` | you | Writes a handoff document to a uniquely named file in `/tmp` for another session to pick up the work. |

## The SDLC workflow

1. **`/jellison:intent`** interviews you in numbered rounds, each question with a recommended answer, until nothing is left open. It creates a git worktree for the feature at `.claude/worktrees/<slug>`, moves the session into it, and writes `docs/sdlc/<slug>/intent.md` there, ending in acceptance criteria. Committing the intent is your approval.
2. **`/jellison:build`**, in that same session, implements the intent through subagents, checks off each criterion with its evidence, and reviews the work in rounds. Round 1 reviews the whole branch and every finding gets fixed. Later rounds review only the fixes, at a rising severity floor, until a round comes back clean.
3. **`/jellison:land <branch>`** or **`/jellison:land pr [base]`**, still in that session, rebases the feature, runs the repository's checks, squashes it to one commit without its `docs/sdlc` files, and either fast-forwards `<branch>` in your main checkout or pushes and opens a pull request.

The session that works on a feature is in the feature's worktree. To pick a feature up later, start Claude in its worktree or ask Claude to enter it. Feature state is plain files on the feature branch, `intent.md` and `review.md` under `docs/sdlc/<slug>/`, so there is no hidden state and no slug to pass.

A local land removes the worktree and branch for you. A pull request land leaves them in place for review follow-ups. Once the pull request merges, clean up from the main checkout, where `<path>` is the feature's worktree as `git worktree list` shows it:

```bash
git worktree remove <path> && git branch -D feat/<slug>
```

### Hooks

Hooks hold the gates between the steps:

- **Session start** gives each session the workflow, the default branch, and the features in flight.
- **Build entry** refuses to start a build without a committed intent that has acceptance criteria.
- **Build stop** keeps a build session from ending until the work is verified and a review passes.
- **Land entry** refuses to land until a passing review covers the current code.

## License

MIT. The `intent` and `handoff` skills are adapted from [Matt Pocock's skills](https://github.com/mattpocock/skills); see [LICENSE](LICENSE).
