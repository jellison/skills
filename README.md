# Software engineering skills for Claude Code, Codex, and Antigravity

The `jellison` plugin takes a change from an agreed intent to a reviewed commit. Use `intent`, `build`, and `land` together, or run `land` on an existing branch. The other skills work independently.

Open [`docs/site/index.html`](docs/site/index.html) locally in a browser for a visual guide to the Claude Code skills and how they work. Use the style menu in the header to switch designs.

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

Open Codex and use `/hooks` to review and trust the plugin’s SessionStart, UserPromptSubmit, and Stop hooks. Codex skips untrusted hooks, and it marks a new or changed hook for review, so check `/hooks` again after you update the plugin. Until the voice hook is trusted, `$jellison:voice` changes nothing. Start a fresh session to get the startup guidance. [Codex hook documentation](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks)

For **Antigravity**, install the Antigravity bundle from this repository or a local clone.

```bash
agy plugin install https://github.com/jellison/skills/tree/main/plugins/antigravity
```

Start a fresh `agy` session after installing so `SessionStart` loads the workflow guidance.

## Requirements

- Claude Code 2.1.218 or later, Codex CLI (tested with 0.174.0), or Antigravity CLI (tested with 1.5.25).
- macOS or Linux with bash, git 2.31 or later, and jq.
- To land through a pull or merge request, a hosting CLI or MCP tool the agent can use to open one on your remote's host, such as a signed-in `gh` for GitHub.

## Skills

Use `/jellison:<skill>` in Claude Code and Antigravity, and `$jellison:<skill>` in Codex. Every skill except `voice` runs on all three. For example, `$jellison:review main...HEAD --min critical` reviews the branch for critical findings.

| Skill | Who starts it | What it does |
| :- | :- | :- |
| `intent [change]` | You, or the agent once you agree | Drafts the intent with its acceptance criteria, asks you only at real forks, and gets your approval. |
| `build` | You or the agent | Plans the design in `plan.md`, paper-reviews it, implements in slices, verifies each criterion, and reviews the result in rounds. |
| `land <branch>` or `land pr [base]` | You, or the agent when you ask it to land | Lands the current branch locally or opens a pull or merge request. |
| `review [target] [--min severity]` | You or the agent | Reviews a range, branch, pull or merge request, or uncommitted work. Independent read-only reviewers cover each lens, and a language lens, such as the Go Expert, joins when the change has files in its language. In Codex, read-only is by instruction, and the review fails if the repository changed while reviewers ran. You get one merged list rated critical, nice-to-have, or nit. |
| `afk [task]` | You | Keeps working while you are away and reports decisions when it finishes. Leaves landing to you. |
| `handoff [next focus]` | You | Writes a handoff to a unique file in `/tmp` for another session. |
| `voice [<voice> \| off]` | You | Sets, lists, or turns off a persona for chat replies, in Claude Code and Codex only. |

To judge severity, `review` resolves the change's intent in order:

1. `docs/sdlc/<slug>/intent.md` when reviewing a `feat/<slug>` branch, range, or worktree. If it exists, `review` uses it and stops.
2. The PR or MR description, whenever you pass a PR/MR reference or review a non-default branch that exists on a remote. It uses whatever hosting CLI, MCP tool, or context is available; if it cannot find the PR or MR, it asks you whether there is one and what the intent is (except during non-interactive runs). Reviewers treat a PR or MR description as the author's claims and check them against the code rather than taking them as the stakes.
3. Commit messages in the range (skipped for uncommitted work). If none explains the change, reviewers run with no intent.

Every Go review uses `curl` to download the three [Go guides](src/common/language-lenses/go.md) from `go.dev` into the review's temporary directory. The Go Expert reads all three articles in full, including the examples, even when no tests changed. It also reads relevant standard-library files from the local Go installation or `go.dev`. The repository's Go rules take precedence. If the reviewer cannot read a required source in full, the review is incomplete and cannot pass the build.

Reviewers on every review can fetch web pages while they read the code under review, including pull requests from people you do not know. Text planted in such a pull request could try to steer a reviewer into fetching an address that carries your code out. Claude Code may ask separately for permission to run `curl` for the guides and to use `WebFetch(domain:go.dev)` for standard-library files. In Codex and Antigravity, your sandbox and permission settings decide whether a reviewer can reach the network and whether you are asked first.

## The SDLC workflow

1. **Agree on the intent.** The agent drafts the intent and asks you only about decisions it cannot settle itself. It creates a worktree for the feature on branch `feat/<slug>` and writes `docs/sdlc/<slug>/intent.md` there. When you approve, it commits the intent.
2. **Build in the feature worktree.** Claude Code enters the worktree while it writes the intent. In Codex CLI, use the `/cd <absolute-worktree>` command from the intent session or start a fresh session with `codex -C <absolute-worktree>`. In Antigravity, start a fresh session in the worktree (`cd <absolute-worktree> && agy`). Invoke the build skill there. For non-trivial changes, the agent explores the codebase, writes `docs/sdlc/<slug>/plan.md`, and runs a fresh read-only paper review before coding. Trivial, localized changes skip formal planning. The agent then delegates implementation in slices, checks off each criterion with evidence, and reviews the branch. It fixes every finding in the first round. Later rounds review the fixes at a rising severity floor until a round comes back clean.
3. **Land the branch.** The agent rebases the feature, runs the repository’s checks, and squashes the work to one commit, dropping the feature’s `docs/sdlc` files. A local land fast-forwards the target branch. A PR land pushes the feature and opens a pull or merge request.

All three harnesses share the same feature worktrees and the same `intent.md`, `plan.md`, and `review.md` files. To pick up a feature in a different harness later, start that harness in the feature's worktree.

A local land removes the worktree, the feature branch, and anything else made only for the work. Claude Code leaves the worktree first. Codex and Antigravity sessions can't leave it, so `land` reports the new commit and then removes them as its last command. Afterwards, use `/cd <main-checkout>` to keep working in Codex, or start a new Antigravity session in the main checkout. If git refuses the removal, for example because the worktree has untracked files, `land` stops there and tells you exactly what remains. A PR land keeps the worktree and branch for follow-ups. After the PR merges, run this from the main checkout using the path and branch from `git worktree list`.

```bash
git worktree remove <path> && git branch -D <branch>
```

### Hooks

Session start provides the workflow, subagent guidance, default branch, and features in flight. Build entry checks that the intent is committed, has no pending edits, and includes acceptance criteria. During an active build, the stop gate checks the evidence, worktree, and passing review before the session can finish. A blocked build records why it needs the owner and can be resumed later. The voice hook runs on every prompt in Claude Code and Codex. It adds nothing while no voice is on, adds the chosen persona while one is, and applies the `voice` command when you type it.

## Chat voices

The `voice` command gives chat replies a persona, for fun. No voice is on until you choose one, and only you can run the command. In Codex, type `$jellison:voice` in place of `/jellison:voice`.

- `/jellison:voice` lists the voices and shows the current one.
- `/jellison:voice <name>` turns on a voice.
- `/jellison:voice off` turns the voice off.

The voices are `cowboy`, `nature-documentary`, `noir`, `pirate`, `shakespeare`, `sportscaster`, `theo-von`, `victorian`, and `yo-dawg`. Type the name exactly as listed. Any other argument changes nothing, and the reply lists the voices.

A voice changes the tone of chat replies and nothing else. Code, shell commands, file contents, commit messages, pull request text, documents saved to disk, and prompts to subagents stay in the normal style. Every fact, error, and test result still appears.

`theo-von` tells one made-up story per reply and may swear at the situation or the code, never at you.

One setting, `~/.config/jellison/voice`, holds your choice. Claude Code and Codex share it, as do every project and session. A change takes effect in each open session on its next prompt.

Antigravity does not have `voice`, because it has no hook that fires once per prompt.

## Contributing

Shared workflow logic, lenses, and skill templates live in `src/common/`. Per-harness manifests, hook adapters, and host-specific snippets live in `src/targets/{claude,codex,antigravity}/`. After editing anything under `src/`, regenerate the committed bundles and run the full check suite:

```bash
make build
make check
```

`make check` verifies that generated bundles match `src/` and runs the Claude Code, Codex, Antigravity, voice, and release script checks. Run `make version` to print the current version, or `make help` to list all targets.

To add a lens for another language, add a file to `src/common/language-lenses/`, then run `make build` and `make check` as for any change under `src/`. The file opens with a title, which is the lens's name in review findings, and then a sentence starting "Runs when" that says which changed files start the lens. The build fails without that sentence.

### Releasing

Cut a release from a clean `main` branch:

```bash
make release-patch                  # 0.1.0 -> 0.1.1
make release-minor                  # 0.1.0 -> 0.2.0
make release-major                  # 0.1.0 -> 1.0.0
make release VERSION=0.2.0          # explicit version (optional leading v)
```

The release script generates entries in `RELEASE-NOTES.md` from non-merge commits since the last `vX.Y.Z` tag, skipping `chore(release):` commits. If `RELEASE-NOTES.md` already has a non-empty `## Unreleased` section, the script promotes those custom notes instead.

Pass `DRY_RUN=1` to any release target to preview the version bump, release notes, commit, and tag without modifying files. A real release updates `src/plugin.json` and `RELEASE-NOTES.md`, runs `make build` and `make check`, commits the result as `chore(release): release vX.Y.Z`, and creates an annotated `vX.Y.Z` tag locally. It stops before pushing and prints the `git push` command.

## License

MIT. The intent and handoff skills are adapted from [Matt Pocock’s skills](https://github.com/mattpocock/skills). See [LICENSE](LICENSE).
