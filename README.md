# Software engineering skills for Claude Code and Codex

The `jellison` plugin takes a change from an agreed intent to a reviewed commit. Use `intent`, `build`, and `land` together, or run `land` on an existing branch. The other three skills work independently.

## Install

In **Claude Code**, run the marketplace commands in the session.

```text
/plugin marketplace add jellison/skills
/plugin install jellison@jellison-plugins
```

For **Codex CLI**, run the marketplace commands in your shell.

```bash
codex plugin marketplace add jellison/skills
codex plugin add jellison@jellison-plugins
```

Open Codex and use `/hooks` to review and trust the plugin’s SessionStart, UserPromptSubmit, and Stop hooks. Codex skips untrusted hooks. Start a fresh session to get the startup guidance. [Codex hook documentation](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks)

## Requirements

- Claude Code 2.1.218 or later, or local Codex CLI (tested with 0.174.0).
- macOS or Linux with bash, git 2.31 or later, and jq.
- A signed-in `gh` for reviewing pull requests and landing through a pull request.

## Skills

Use `/jellison:<skill>` in Claude Code and `$jellison:<skill>` in Codex. For example, `$jellison:review main...HEAD --min critical` reviews the branch for critical findings.

| Skill | Who starts it | What it does |
| :- | :- | :- |
| `intent [change]` | You, or the agent once you agree | Interviews you and records the acceptance criteria in an approved intent. |
| `build` | You or the agent | Implements the approved intent, verifies each criterion, and reviews the result in rounds. |
| `land <branch>` or `land pr [base]` | You, or the agent when you ask it to land | Lands the current branch locally or opens a pull request. |
| `review [target] [--min severity]` | You or the agent | Reviews a range, branch, pull request number, or uncommitted work. Independent read-only reviewers cover each lens. You get one merged list rated critical, nice-to-have, or nit. |
| `afk [task]` | You | Keeps working while you are away and reports decisions when it finishes. Leaves landing to you. |
| `handoff [next focus]` | You | Writes a handoff to a unique file in `/tmp` for another session. |

## The SDLC workflow

1. **Agree on the intent.** The agent interviews you in numbered rounds, each question with a recommended answer. It creates a worktree for the feature on branch `feat/<slug>` and writes `docs/sdlc/<slug>/intent.md` there. When you approve, it commits the intent.
2. **Build in the feature worktree.** Claude Code enters it during the interview. In Codex CLI, use the `/cd <absolute-worktree>` command from the interview or start a fresh session with `codex -C <absolute-worktree>`. Invoke the build skill there. The agent delegates implementation, checks off each criterion with evidence, and reviews the branch. It fixes every finding in the first round. Later rounds review the fixes at a rising severity floor until a round comes back clean.
3. **Land the branch.** The agent rebases the feature, runs the repository’s checks, and squashes the work to one commit, dropping the feature’s `docs/sdlc` files. A local land fast-forwards the target branch. A PR land pushes the feature and opens a pull request.

Both agents use the same feature worktrees and the same `intent.md` and `review.md` files. To pick up a feature later, start either agent in its worktree.

A local land removes the worktree and feature branch once the session is outside it. In Codex, use `/cd` to return to the main checkout for cleanup. A PR land keeps both for follow-ups. After the PR merges, run this from the main checkout using the path and branch from `git worktree list`.

```bash
git worktree remove <path> && git branch -D <branch>
```

### Hooks

Session start provides the workflow, subagent guidance, default branch, and features in flight. Build entry checks that the intent is committed, has no pending edits, and includes acceptance criteria. During an active build, the stop gate checks the evidence, worktree, and passing review before the session can finish. A blocked build records why it needs the owner and can be resumed later.

## License

MIT. The intent and handoff skills are adapted from [Matt Pocock’s skills](https://github.com/mattpocock/skills). See [LICENSE](LICENSE).
