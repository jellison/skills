#!/usr/bin/env python3
"""Exercise direct requests and intent-based builds against all three bundles."""

import json
import os
from pathlib import Path
import subprocess
import tempfile

PLUGINS = Path(__file__).resolve().parents[1] / "plugins"
REQUEST = "\nApply these findings:\n- Reject stale tokens.\n- Add a regression test."
CODEX = ("$jellison:build", "$build", "[$jellison:build](skill://installed/SKILL.md)")
AGY = ("/jellison:build", "/build")


def check(repo: Path) -> None:
    """Follow a build from a clean checkout through setup, resume, and review."""
    env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               CODEX_THREAD_ID="builder")

    def run(*args, cwd=repo, check=True, **kwargs):
        proc = subprocess.run(args, cwd=cwd, env=env, text=True, capture_output=True, **kwargs)
        if check:
            assert proc.returncode == 0, proc
        return proc

    def commit(message):
        run("git", "add", ".")
        run("git", "commit", "-qm", message)

    def hook(host, script="build-gate.sh", **fields):
        bundle = PLUGINS / host
        if host == "antigravity":
            fields.update(conversationId="builder", workspacePaths=[str(repo)])
        else:
            fields.update(session_id="builder")
        payload = json.dumps(dict(cwd=str(repo), **fields))
        proc = run(bundle / "hooks" / script, input=payload,
                   cwd=bundle if host == "antigravity" else repo)
        return json.loads(proc.stdout) if proc.stdout.strip() else {}

    def entry(args, *, blocked, aliases=False):
        for command in CODEX if aliases else CODEX[:1]:
            out = hook("codex", hook_event_name="UserPromptSubmit", prompt="  " + command + args)
            assert out.get("decision") == ("block" if blocked else None), (command, args, out)
            if not blocked and command == "$build":
                context = out["hookSpecificOutput"]
                assert context["hookEventName"] == "UserPromptSubmit", out
                note = context["additionalContext"]
                assert str(PLUGINS / "codex/skills/build/SKILL.md") in note, note
                assert "jellison:build" in note and (not args.strip() or args.strip() not in note), note
            elif not blocked:
                assert out == {}, out
        for command in AGY if aliases else AGY[:1]:
            out = hook("antigravity", hookEventName="PreInvocation", invocationNum=1,
                       lastUserInput="  " + command + args)
            assert out.get("terminationBehavior") == ("terminate" if blocked else None), (command, args, out)
        command_args = args.lstrip() if args.strip() else args
        out = hook("claude", hook_event_name="UserPromptExpansion",
                   command_name="jellison:build", command_args=command_args)
        assert out.get("decision") == ("block" if blocked else None), (args, out)
        out = hook("claude", hook_event_name="PreToolUse", tool_name="Skill",
                   tool_input={"skill": "jellison:build", "args": command_args})
        decision = out.get("hookSpecificOutput", {}).get("permissionDecision")
        assert decision == ("deny" if blocked else None), (args, out)

        for host in ("codex", "antigravity"):
            flags = ["--direct"] if args.strip() else []
            proc = run(PLUGINS / host / "hooks/build-gate.sh", "--check", *flags, check=False)
            assert proc.returncode == int(blocked), (host, args, proc)
            if not blocked and host == "codex":
                assert proc.stdout.strip() == "codex-session: builder", proc

    def stop(host):
        if host == "antigravity":
            return hook(host, "stop-gate.sh", hookEventName="Stop", fullyIdle=True)
        return hook(host, "stop-gate.sh", hook_event_name="Stop")

    run("git", "init", "-q", "-b", "main")
    run("git", "config", "user.name", "CI")
    run("git", "config", "user.email", "ci@example.com")
    run("git", "commit", "-q", "--allow-empty", "-m", "base")

    # A direct request permits setup on clean main. The gate itself makes no edits.
    entry("", blocked=True, aliases=True)
    entry(" \t\n  ", blocked=True, aliases=True)
    entry(" Fix stale tokens", blocked=False, aliases=True)
    entry(REQUEST, blocked=False, aliases=True)
    assert run("git", "branch", "--show-current").stdout.strip() == "main"
    assert not run("git", "status", "--porcelain").stdout
    code = repo / "auth"
    code.write_text("local work\n")
    entry(REQUEST, blocked=True, aliases=True)
    assert hook("codex", hook_event_name="UserPromptSubmit",
                prompt="[$build](skill://other/skills/build/SKILL.md)" + REQUEST) == {}
    code.unlink()
    run("git", "switch", "--detach", "-q")
    entry(REQUEST, blocked=True)

    run("git", "switch", "-qc", "feat/tokens")
    entry(REQUEST, blocked=False)
    entry("", blocked=True)
    feature = repo / "docs/sdlc/tokens"
    feature.mkdir(parents=True)
    intent = feature / "intent.md"
    intent.write_text("- [ ] Reject stale tokens\n")
    entry(REQUEST, blocked=True)
    # A new checklist can exist only in the index.
    run("git", "add", str(intent))
    intent.unlink()
    entry(REQUEST, blocked=True)
    run("git", "restore", str(intent))
    commit("record request")
    entry("", blocked=False, aliases=True)
    entry(REQUEST, blocked=False)
    intent.unlink()
    entry(REQUEST, blocked=True)
    intent.write_text("- [ ] Modified criterion\n")
    entry(REQUEST, blocked=True)
    # Restoring the committed text in the worktree leaves the staged edit.
    run("git", "add", str(intent))
    run("git", "restore", "--source=HEAD", str(intent))
    entry(REQUEST, blocked=True)
    entry("", blocked=True)
    intent.write_text("No criteria yet\n")
    commit("remove criteria")
    entry(REQUEST, blocked=True)

    # A PR branch can start without an intent and resume with a single note.
    run("git", "switch", "-qc", "fix/auth", "main")
    code.write_text("initial implementation\n")
    commit("add token handling")
    entry(REQUEST, blocked=False)
    entry("", blocked=True)
    feature.mkdir(parents=True)
    intent.write_text("- [ ] Reject stale tokens\n")
    commit("record request")
    entry("", blocked=False)
    review = feature / "review.md"
    for host, session, hold in (("codex", "codex-session: builder\n", "block"),
                                ("antigravity", "agy-session: builder\n", "continue"),
                                ("claude", "", "block")):
        review.write_text(f"---\nstatus: building\n{session}---\n")
        intent.write_text("- [x] Reject stale tokens\n")
        if host == "antigravity":
            assert hook(host, hookEventName="PreInvocation", invocationNum=2,
                        lastUserInput="/build" + REQUEST) == {}
        commit("check criterion without evidence")
        head = run("git", "rev-parse", "HEAD").stdout.strip()
        review.write_text(f"---\nstatus: building\n{session}reviewed: {head}\n---\n")
        commit("record passing review")
        assert stop(host).get("decision") == hold, host
        intent.write_text("- [x] Reject stale tokens (verified: regression test)\n")
        commit("record evidence")
        assert stop(host) == {}, host
        code.write_text(f"new implementation for {host}\n")
        commit("change reviewed code")
        assert stop(host).get("decision") == hold, host

    other = repo / "docs/sdlc/other/intent.md"
    other.parent.mkdir()
    other.write_text("- [ ] Another change\n")
    commit("add second intent")
    entry(REQUEST, blocked=True)
    entry("", blocked=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp).resolve())
    print("Direct and intent-based build gates passed")
