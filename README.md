# jellison

A Claude Code plugin for taking a change from an agreed intent to a reviewed, landed commit. You settle what to build in an interview, Claude builds it in its own git worktree and reviews it until it holds, and you land it on a branch or through a pull request. Hooks hold the gates between those steps, so a build can't stop half done and a land can't start without a passing review.

## Install

```text
/plugin marketplace add jellison/skills
/plugin install jellison@jellison-plugins
```

## Requirements

- Claude Code, tested with 2.1.337. It needs at least 2.1.218, the first release where a forked skill honors `background: false`. The changelog does not date the `UserPromptExpansion` hook event, so on an older release the skills may run without their entry gates.
- macOS or Linux
- bash, git 2.31 or later, and jq
- `gh`, signed in, only for reviewing pull requests and for `/jellison:land pr`

## The flow

1. **`/jellison:intent`** interviews you in numbered rounds, each question with a recommended answer, until nothing is left open. It creates a worktree at `.worktrees/<slug>` on branch `feat/<slug>` and writes `docs/sdlc/<slug>/intent.md` there, ending in acceptance criteria. Committing the intent is your approval.
2. **`/jellison:build <slug>`** implements the intent through subagents, checks off each criterion with its evidence, and reviews the branch in rounds until a review comes back clean. Until then a hook keeps that session from ending.
3. **`/jellison:land <branch> [slug]`** or **`/jellison:land pr [base] [slug]`** rebases the feature, runs the repository's checks, squashes it to one commit without its `docs/sdlc` files, and either fast-forwards `<branch>` in your main checkout or pushes and opens a pull request.

Feature state is plain files on the feature branch: `docs/sdlc/<slug>/intent.md` and `docs/sdlc/<slug>/review.md`. The review file's header records the build's `status` (building, blocked, or done), a `blocked-reason`, the review `round` and `round-start`, and the commit a passing review covered (`reviewed`). The hooks find features from these files and your worktrees, so a worktree you made by hand works too.

## Skills

| Skill | Who starts it | What it does |
| :- | :- | :- |
| `/jellison:intent` | you | Interviews you about a change and ends in an approved `intent.md`. Outside a repository, the intent stays in the chat. |
| `/jellison:build <slug>` | you or Claude | Runs the implement and review loop until every criterion is verified and a review passes. |
| `/jellison:review [target] [--min severity]` | you or Claude | Reviews a range, a branch, a pull request number, or uncommitted work. Runs one read-only reviewer per lens file in parallel, each with file-reading tools only, and returns merged findings rated critical, nice-to-have, or nit. |
| `/jellison:land <branch> [slug]` or `pr [base] [slug]` | you | Lands a finished feature locally or through a pull request. |
| `/jellison:afk [task]` | you | Keeps working while you are away, makes the calls it can, queues anything risky or irreversible, and never lands. Its notes are in its final response. |
| `/jellison:handoff [next focus]` | you | Writes a handoff document to a uniquely named file in `/tmp` for another session or person to pick up the work. |

Review rounds go like this: round 1 reviews the whole branch (`<default-branch>...HEAD`) with no floor, and every finding gets fixed; round 2 reviews only the fix commits (`<round-start>..HEAD`) at nice-to-have and above; round 3 and later review the fix commits at critical only. The loop ends when a round returns nothing at or above its floor. The build skill states this rule, and the build stop hook enforces it and names the next round when it holds the session. New feature work in the middle of review starts again at round 1.

## Hooks

- **Session start** adds the flow above, working guidance, the repository's default branch, and the features in flight to each new session, and again after `/clear` or a compaction.
- **Build entry** refuses `/jellison:build` until the feature's `intent.md` is committed, unmodified, and has at least one acceptance criterion. It also refuses when it can't find the default branch; set `origin/HEAD` (`git remote set-head origin -a`) or create `main`. It records the build session in a per-user temporary directory, and refuses the build when it can't, since the stop hook would then not hold the session.
- **Build stop** applies only to a session that ran `/jellison:build`. It holds the session until every criterion is checked off with `(verified: ...)`, the worktree is clean, the branch changes something outside `docs/sdlc`, and a passing review covers the current code. It lets the session end when `review.md` says `status: blocked`, or while background tasks are running.
- **Land entry** refuses `/jellison:land` until a passing review covers the feature's current code and the feature's worktree has no uncommitted changes.

## After a pull request merges

`/jellison:land pr` leaves the worktree in place for review follow-ups. Once the pull request merges, find the worktree on `feat/<slug>` in `git worktree list` and clean up from the main checkout:

```bash
git worktree remove <worktree-path> && git branch -D feat/<slug>
```

## License

MIT. The `intent` and `handoff` skills are adapted from [Matt Pocock's skills](https://github.com/mattpocock/skills); see [LICENSE](LICENSE).
