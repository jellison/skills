# Software engineering skills for Claude Code, Codex, and Antigravity

The `jellison` plugin takes a change from a request to a reviewed commit. Start with `build` if you know what to change, or use `intent` first to work out the requirements. You can also run `land` on an existing branch. The other skills work independently.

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
| `build [request]` | You or the agent | Plans, implements, verifies, and reviews a request or a committed intent. With no argument, it starts or resumes the build in this checkout. |
| `land <branch>` or `land pr [base]` | You, or the agent when you ask it to land | Lands the current branch locally or opens a pull or merge request. |
| `review [target] [--min severity]` | You or the agent | Reviews a range, branch, pull or merge request, or uncommitted work. Independent read-only reviewers cover each lens, and a language lens, such as the Go Expert, joins when the change has files in its language. In Codex, read-only is by instruction, and the review fails if the repository changed while reviewers ran. Adversarial reviewers then check each finding above nit against the code, and you get the confirmed and unproven ones, with nits as a count. |
| `afk [task]` | You | Keeps working while you are away and reports decisions when it finishes. Leaves landing to you. |
| `handoff [next focus]` | You | Writes a handoff to a unique file in `/tmp` for another session. |
| `voice [<voice> \| off]` | You | Sets, lists, or turns off a persona for chat replies, in Claude Code and Codex only. |

A lens finding is a claim until someone checks it. After the lenses report, `review` sends every finding a lens rated above nit to an adversarial reviewer. That reviewer reads the code itself and is not told the severity the lens gave. For each finding it returns its own severity and one of three verdicts, with the lines it read:

- **Confirmed**: it found the problem itself and traced the cited lines to the failure.
- **Refuted**: it cited the lines that make the finding wrong.
- **Unproven**: it could do neither.

The report lists confirmed findings first, with their evidence, at the adversarial reviewer's severity. A finding is reported as critical only when an adversarial reviewer confirmed it. Unproven findings get their own section, each tagged with the severity it would have if real. Refuted findings are dropped, except that each one a lens rated critical gets one line with the refuting evidence, so a wrong refutation stays visible. On Claude Code, the adversarial reviewer is the `review-adversary` agent, which can read files and nothing else.

Every reviewer rates on one scale and uses its own judgment about how much a finding matters:

- **critical**: fix before landing.
- **nice-to-have**: worth fixing, safe to defer.
- **nit**: wording, taste, or polish.

The scale is defined in [src/common/severity-scale.md](src/common/severity-scale.md).

The default floor is nice-to-have, so nits appear only as a count in the closing line. Pass `--min nit` to list them in full. A nit that no adversarial reviewer checked is marked unverified.

Only the Correctness (intent) and Scope lenses and the adversarial reviewers get the change's intent. Every other lens judges the change on its own merits, without being steered by the decisions written there. `review` resolves the intent in order:

1. `docs/sdlc/<slug>/intent.md` when reviewing a `feat/<slug>` branch, range, or worktree. During a build on another branch, it uses the sole `docs/sdlc/*/intent.md` in that checkout. If it exists, `review` uses it and stops.
2. The PR or MR description, whenever you pass a PR/MR reference or review a non-default branch that exists on a remote. It uses whatever hosting CLI, MCP tool, or context is available; if it cannot find the PR or MR, it asks you whether there is one and what the intent is (except during non-interactive runs). The reviewers who get a PR or MR description treat it as the author's claims and check them against the code.
3. Commit messages in the range (skipped for uncommitted work). If none explains the change, there is no intent, and the Correctness (intent) and Scope lenses stop early.

Every Go review uses `curl` to download the three [Go guides](src/common/language-lenses/go.md) from `go.dev` into the review's temporary directory. The Go Expert reads all three articles in full, including the examples, even when no tests changed. It also reads relevant standard-library files from the local Go installation or `go.dev`. The repository's Go rules take precedence. If the reviewer cannot read a required source in full, the review is incomplete and cannot pass the build.

Reviewers on every review can fetch web pages while they read the code under review, including pull requests from people you do not know. Text planted in such a pull request could try to steer a reviewer into fetching an address that carries your code out. Claude Code may ask separately for permission to run `curl` for the guides and to use `WebFetch(domain:go.dev)` for standard-library files. In Codex and Antigravity, your sandbox and permission settings decide whether a reviewer can reach the network and whether you are asked first.

## The SDLC workflow

**Start with a request.** Give `build` a change or paste review findings. For example, in Codex you can run this on your pull request branch.

```text
$jellison:build Fix the review finding about CSV exports. Keep names containing commas in one field.
```

In Codex, you can also type `$build` at the start of your prompt once you trust the plugin’s `UserPromptSubmit` hook. In Claude Code and Antigravity, use `/jellison:build` with the same request.

The agent stays on your branch. If you're on the default branch, it creates a new `feat/<slug>` branch in the same clean checkout first. It records your request and a short checklist in `docs/sdlc/<slug>/intent.md` and goes straight to planning. You can add work to an existing build this way, too.

**Or start with `intent`.** The agent drafts the requirements and asks you only about decisions it cannot settle itself. It creates a worktree for the feature on branch `feat/<slug>` and commits `docs/sdlc/<slug>/intent.md` there once you approve. Run `build` without arguments in that worktree. Claude Code enters it for you. In Codex CLI, use `/cd <absolute-worktree>` or start `codex -C <absolute-worktree>`. In Antigravity, start a fresh session there (`cd <absolute-worktree> && agy`).

**Build and review.** The agent explores the codebase, writes `plan.md` beside the intent, and gets an independent review of the plan before coding. Direct requests always get this step. With an approved intent, trivial, localized changes can skip it. The agent implements the change in slices and checks off each criterion with evidence. The first review covers the whole branch against the default branch, including work that predates your request, and lists nits in full. The agent fixes every confirmed finding and every nit in that round. Later rounds review the fixes until a round returns nothing to fix, and from the third round on only confirmed critical findings are fixed. Three kinds of finding do not hold the loop open: unproven ones, confirmed ones below critical from the third round on, and refuted ones a lens rated critical. The agent records them in `review.md` and lists them for you when the build finishes. To resume a paused build, run `build` without arguments in the same checkout.

Fixes made during review can break a criterion that was already checked off. Before the build finishes, the agent re-runs the check for each criterion that a later commit could affect and updates its evidence.

**Land the branch.** When you ask, the agent rebases the feature, runs the repository’s checks, and squashes the work to one commit, dropping the feature’s `docs/sdlc` files. A local land fast-forwards the target branch. A PR land pushes the feature and opens a pull or merge request.

All three harnesses share the same feature worktrees and the same `intent.md`, `plan.md`, and `review.md` files. To pick up a feature in a different harness later, start that harness in the feature's worktree.

A local land removes the feature branch and any linked worktree made for the change. It keeps the main checkout. Claude Code leaves a linked worktree first. Codex and Antigravity sessions can't leave it, so `land` reports the new commit and then removes the linked worktree as its last command. Afterwards, use `/cd <main-checkout>` to keep working in Codex, or start a new Antigravity session in the main checkout. If git refuses the removal, for example because the worktree has untracked files, `land` stops there and tells you exactly what remains. A PR land keeps the worktree and branch for follow-ups. After the PR merges, remove a linked worktree from the main checkout using the path and branch from `git worktree list`.

```bash
git worktree remove <path> && git branch -D <branch>
```

### Hooks

Session start provides the workflow, subagent guidance, default branch, and features in flight. A direct request lets `build` create the checklist. When an intent already exists, the entry check requires a committed file with no pending edits and at least one acceptance criterion. During an active build, the stop gate checks the evidence, worktree, and passing review before the session can finish. A blocked build records why it needs the owner and can be resumed later. The voice hook runs on every prompt in Claude Code and Codex. It adds nothing while no voice is on, adds the chosen persona while one is, and applies the `voice` command when you type it.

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

To add a lens for another language, add a file to `src/common/language-lenses/`, then run `make build` and `make check` as for any change under `src/`. The file opens with a title, which is the lens's name in review findings, and then a sentence starting "Runs when" that says which changed files start the lens. The build fails without that sentence. The severity levels are defined once, in `src/common/severity-scale.md`, and the build fails when a lens defines a level itself.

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
