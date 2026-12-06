# jellison

A Claude Code plugin for taking a change from an agreed intent to a reviewed, landed commit. You settle what to build in an interview, Claude builds it in its own git worktree and reviews it until it holds, and you land it on a branch or through a pull request. Hooks hold the gates between those steps, so a build can't stop half done and a land can't start without a passing review.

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

## The flow

1. **`/jellison:intent`** interviews you in numbered rounds, each question with a recommended answer, until nothing is left open. It creates a worktree at `.claude/worktrees/<slug>` on branch `feat/<slug>`, enters it with Claude Code's EnterWorktree tool, and writes `docs/sdlc/<slug>/intent.md` there, ending in acceptance criteria. Committing the intent is your approval.
2. **`/jellison:build`**, in that same session, implements the intent through subagents, checks off each criterion with its evidence, and reviews the branch in rounds until a review comes back clean. While the build is in progress, a hook keeps that session from ending.
3. **`/jellison:land <branch>`** or **`/jellison:land pr [base]`**, still in that session, rebases the feature, runs the repository's checks, squashes it to one commit without its `docs/sdlc` files, and either fast-forwards `<branch>` in your main checkout or pushes and opens a pull request.

The session that works on a feature is in the feature's worktree. Intent puts it there; to pick a feature up later, start Claude in its worktree or ask Claude to enter it. The hooks read the feature from the session's working directory, which Claude Code passes to every hook and which follows the session into a worktree. There is no slug to pass and no hidden state. Entering a worktree under `.claude/worktrees/` doesn't ask for permission.

Feature state is plain files on the feature branch: `docs/sdlc/<slug>/intent.md` and `docs/sdlc/<slug>/review.md`. The review file's header records the build's `status` (building, blocked, or done), a `blocked-reason`, the review `round` and `round-start`, and the commit a passing review covered (`reviewed`). A worktree you made by hand works too: the hooks take the slug from its `feat/<slug>` branch, or from the single `docs/sdlc/<slug>/intent.md` in it.

## Skills

| Skill | Who starts it | What it does |
| :- | :- | :- |
| `/jellison:intent` | you | Interviews you about a change and ends in an approved `intent.md`. Outside a repository, the intent stays in the chat. |
| `/jellison:build` | you or Claude | Runs the implement and review loop in the feature's worktree session until every criterion is verified and a review passes. |
| `/jellison:review [target] [--min severity]` | you or Claude | Reviews a range, a branch, a pull request number, or uncommitted work. Runs one read-only reviewer per lens file in parallel, each with file-reading tools only, and returns merged findings rated critical, nice-to-have, or nit. |
| `/jellison:land <branch>` or `pr [base]` | you | Lands a finished feature locally or through a pull request, from its worktree session. |
| `/jellison:afk [task]` | you | Keeps working while you are away, makes the calls it can, queues anything risky or irreversible, and never lands. Its notes are in its final response. |
| `/jellison:handoff [next focus]` | you | Writes a handoff document to a uniquely named file in `/tmp` for another session or person to pick up the work. |

Review rounds go like this: round 1 reviews the whole branch (`<default-branch>...HEAD`) with no floor, and every finding gets fixed; round 2 reviews only the fix commits (`<round-start>..HEAD`) at nice-to-have and above; round 3 and later review the fix commits at critical only. The loop ends when a round returns nothing at or above its floor. The build skill states this rule, and the build stop hook enforces it and names the next round when it holds the session. New feature work in the middle of review starts again at round 1.

## Hooks

- **Session start** adds the flow above, working guidance, the repository's default branch, and the features in flight to each new session, and again after `/clear` or a compaction.
- **Build entry** refuses `/jellison:build` unless the session is in a feature's worktree and that feature's `intent.md` is committed, unmodified, and has at least one acceptance criterion. Anywhere else it tells Claude to enter the feature's worktree first. It also refuses when it can't find the default branch; set `origin/HEAD` (`git remote set-head origin -a`) or create `main`.
- **Build stop** applies only to a session that ran `/jellison:build`, and only while a build is in progress: the session is in a feature's worktree and that feature's `review.md` says `status: building`. The build skill sets that status as its first step and sets `done` when the gate passes. While the build is in progress, the hook holds the session until every criterion is checked off with `(verified: ...)`, the worktree is clean, the branch changes something outside `docs/sdlc`, and a passing review covers the current code. Any other status (none yet, `blocked`, `done`) lets the session end, so the same session can land the feature or write the next intent. It also lets the session end while background tasks are running. If the session has left the worktree while some feature is still building, it ends with a notice to re-enter the worktree with EnterWorktree.
- **Land entry** refuses `/jellison:land` unless the session is in a feature's worktree, a passing review covers the feature's current code, and the worktree has no uncommitted changes.

## After a pull request merges

`/jellison:land pr` leaves the worktree in place for review follow-ups. Once the pull request merges, clean up from the main checkout, where `<path>` is the feature's worktree as `git worktree list` shows it:

```bash
git worktree remove <path> && git branch -D feat/<slug>
```

## License

MIT. The `intent` and `handoff` skills are adapted from [Matt Pocock's skills](https://github.com/mattpocock/skills); see [LICENSE](LICENSE).
