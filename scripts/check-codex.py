#!/usr/bin/env python3
"""Install the plugin in a temporary Codex home and exercise it without a model."""

import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = "jellison@jellison-plugins"


def inventory(env, cwd):
    """Read the skills and resolved hook commands that Codex sees in a checkout."""
    with subprocess.Popen(
        ["codex", "app-server", "--stdio"], cwd=cwd, env=env,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    ) as server:
        def request(method, params):
            message = {"id": 1, "method": method, "params": params}
            print(json.dumps(message), file=server.stdin, flush=True)
            for line in server.stdout:
                response = json.loads(line)
                if response.get("id") == 1:
                    if "error" in response:
                        raise RuntimeError(response["error"])
                    return response["result"]
            raise RuntimeError(f"Codex exited during {method}")

        try:
            request("initialize", {
                "clientInfo": {"name": "plugin-check", "version": "1"},
                "capabilities": {"experimentalApi": True},
            })
            print('{"method":"initialized"}', file=server.stdin, flush=True)
            skills = request("skills/list", {"cwds": [str(cwd)]})["data"][0]
            hooks = request("hooks/list", {"cwds": [str(cwd)]})["data"][0]
            return skills, hooks
        finally:
            server.terminate()


def check(tmp):
    repo = tmp / "repository"
    repo.mkdir()
    home = tmp / "codex home"
    home.mkdir()
    env = dict(os.environ, CODEX_HOME=str(home), GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, CODEX_THREAD_ID="builder")

    def run(*args, extra_env=None, **kwargs):
        return subprocess.run(args, cwd=repo, env=dict(env, **(extra_env or {})), check=True,
                              text=True, stdout=subprocess.PIPE, **kwargs).stdout

    run("git", "init", "-q", "-b", "main")
    run("git", "config", "user.name", "CI")
    run("git", "config", "user.email", "ci@example.com")
    run("git", "commit", "-q", "--allow-empty", "-m", "base")
    run("codex", "plugin", "marketplace", "add", str(ROOT))
    installation = json.loads(run("codex", "plugin", "add", PLUGIN, "--json"))
    installed = Path(installation["installedPath"])
    src_manifest = json.loads((ROOT / "src" / "plugin.json").read_text())
    assert installation["version"] == src_manifest["version"]
    skills, hooks = inventory(env, repo)
    expected = {"jellison:" + p.parent.name for p in (ROOT / "plugins" / "codex").glob("skills/*/SKILL.md")}
    discovered = {
        s["name"] for s in skills["skills"]
        if s["enabled"] and Path(s["path"]).is_relative_to(installed)
    }
    assert discovered == expected, skills
    review_skill = (installed / "skills/review/SKILL.md").read_text()
    assert "spawn_agent" in review_skill and "state-after.txt" in review_skill
    assert "codex exec" not in review_skill
    assert "read `review-lens.md` itself" in review_skill
    assert (installed / "skills/review/review-adversary.md").is_file()
    for name in ("review-adversary.md", "state-after-adv.txt", "tree-state-after-adv.txt"):
        assert name in review_skill, name
    # The adversarial step points back at lens steps by their bold labels, so
    # each label it quotes must still start one of those steps.
    for label in ("Record the repository state", "Start one native subagent per lens",
                  "Wait for every reviewer", "Record the state again"):
        assert f'"{label}"' in review_skill and f"**{label}" in review_skill, label
    # An event can run several commands, so keep them all and pick each by its
    # script's name.
    commands = {}
    for h in hooks["hooks"]:
        if h["pluginId"] == PLUGIN and h["enabled"]:
            argv = shlex.split(h["command"])
            commands.setdefault(h["eventName"], {})[Path(argv[0]).name] = argv
    assert {event: set(scripts) for event, scripts in commands.items()} == {
        "sessionStart": {"session-start.sh"},
        "userPromptSubmit": {"build-gate.sh", "voice.sh"},
        "stop": {"stop-gate.sh"},
    }, hooks

    def hook(event, script, extra_env=None, **fields):
        payload = dict(cwd=str(repo), session_id="builder", **fields)
        payload["hook_event_name"] = event[0].upper() + event[1:]
        result = run(*commands[event][script], extra_env=extra_env, input=json.dumps(payload))
        return json.loads(result) if result.strip() else {}

    context = hook("sessionStart", "session-start.sh")["hookSpecificOutput"]["additionalContext"]
    assert "$jellison:build" in context and "Default branch: `main`" in context
    for prompt in ("$jellison:build", "[$jellison:build](skill://installed/SKILL.md)"):
        assert hook("userPromptSubmit", "build-gate.sh", prompt=prompt)["decision"] == "block"
    assert hook("userPromptSubmit", "build-gate.sh", prompt="Explain $jellison:build") == {}

    # The voice hook as Codex resolves it, with a temporary HOME so the real
    # setting is never read or written. Listing the voices changes nothing.
    voice_home = tmp / "voice home"
    voice_home.mkdir()
    voice_env = {"HOME": str(voice_home)}
    assert hook("userPromptSubmit", "voice.sh", prompt="Explain this function", extra_env=voice_env) == {}
    for prompt in ("$jellison:voice", "[$jellison:voice](skill://installed/SKILL.md)"):
        note = hook("userPromptSubmit", "voice.sh", prompt=prompt, extra_env=voice_env)["hookSpecificOutput"]["additionalContext"]
        assert note.startswith("Voice command: nothing changed.") and "No voice is on." in note, note
    assert not any(voice_home.iterdir())

    run("git", "switch", "-qc", "feat/example")
    feature = repo / "docs/sdlc/example"
    feature.mkdir(parents=True)
    intent = feature / "intent.md"
    intent.write_text("- [ ] Works\n")
    assert hook("userPromptSubmit", "build-gate.sh", prompt="$jellison:build")["decision"] == "block"
    run("git", "add", ".")
    run("git", "commit", "-qm", "approve intent")
    assert hook("userPromptSubmit", "build-gate.sh", prompt="$jellison:build") == {}
    preflight = installed / "hooks/build-gate.sh"
    session_field = run(preflight, "--check").strip()
    assert session_field == "codex-session: builder"
    intent.write_text("- [ ] Changed\n")
    assert hook("userPromptSubmit", "build-gate.sh", prompt="$jellison:build")["decision"] == "block"
    assert subprocess.run([preflight, "--check"], cwd=repo, capture_output=True).returncode == 1

    review = feature / "review.md"
    review.write_text("---\nstatus: building\ncodex-session: other\n---\n")
    assert hook("stop", "stop-gate.sh") == {}
    review.write_text(f"---\nstatus: building\n{session_field}\n---\n")
    assert hook("stop", "stop-gate.sh")["decision"] == "block"
    review.write_text("---\nstatus: blocked\ncodex-session: builder\n---\n")
    assert hook("stop", "stop-gate.sh") == {}

    (repo / "example").write_text("implemented\n")
    intent.write_text("- [x] Works (verified: checked the output)\n")
    run("git", "add", ".")
    run("git", "commit", "-qm", "implement")
    head = run("git", "rev-parse", "HEAD").strip()
    review.write_text(f"---\nstatus: building\ncodex-session: builder\nreviewed: {head}\n---\n")
    run("git", "commit", "-qam", "record passing review")
    assert hook("stop", "stop-gate.sh") == {}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        check(Path(temp).resolve())
    print("Codex install, skill discovery, and workflow hooks passed")
