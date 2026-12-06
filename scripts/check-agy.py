#!/usr/bin/env python3
"""Validate plugins/antigravity and exercise all Antigravity hooks without a model."""

import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_DIR = ROOT / "plugins" / "antigravity"
CONV_ID = "11111111-2222-3333-4444-555555555555"


def check_manifest_and_validator(require_agy: bool) -> None:
    src_manifest = json.loads((ROOT / "src" / "plugin.json").read_text(encoding="utf-8"))
    agy_manifest = json.loads((PLUGIN_DIR / ".antigravity-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert agy_manifest["version"] == src_manifest["version"]
    assert agy_manifest["name"] == src_manifest["name"]

    hooks_cfg = json.loads((PLUGIN_DIR / "hooks.json").read_text(encoding="utf-8"))
    spec = hooks_cfg["jellison-sdlc"]
    assert set(spec) == {"SessionStart", "PreInvocation", "Stop"}, spec
    for event, handlers in spec.items():
        assert isinstance(handlers, list) and handlers, f"{event} must be a non-empty list"
        for h in handlers:
            cmd = shlex.split(h["command"])
            script = (PLUGIN_DIR / cmd[0]).resolve()
            assert script.is_file() and os.access(script, os.X_OK), f"missing executable {script}"

    agy = shutil.which("agy")
    if agy is None:
        if require_agy:
            raise RuntimeError("agy CLI not found on PATH (--require-agy)")
        print("skip  agy plugin validate --strict (agy not on PATH)")
        return

    proc = subprocess.run(
        [agy, "plugin", "validate", str(PLUGIN_DIR), "--strict", "--json"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"agy plugin validate failed:\n{proc.stdout}\n{proc.stderr}")
    report = json.loads(proc.stdout)
    expected_skills = len(list((PLUGIN_DIR / "skills").glob("*/SKILL.md")))
    assert report["components"]["skills"] == expected_skills, report
    assert report["components"]["hooks"] == 1, report
    print(f"ok    agy plugin validate plugins/antigravity --strict ({expected_skills} skills, 1 hook group)")


def check_hooks(tmp: Path) -> None:
    repo = tmp / "repository"
    repo.mkdir()
    env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

    def run(*args, cwd=repo, check=True, **kwargs):
        return subprocess.run(
            args, cwd=cwd, env=env, check=check, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kwargs,
        )

    hooks_cfg = json.loads((PLUGIN_DIR / "hooks.json").read_text(encoding="utf-8"))["jellison-sdlc"]

    def invoke(event: str, **fields) -> dict:
        cmd = shlex.split(hooks_cfg[event][0]["command"])
        payload = {
            "conversationId": CONV_ID,
            "workspacePaths": [str(repo)],
            "hookEventName": event,
            "cwd": str(repo),
            **fields,
        }
        # Antigravity runs plugin hooks with cwd = plugin root.
        proc = run(*cmd, cwd=PLUGIN_DIR, input=json.dumps(payload))
        return json.loads(proc.stdout) if proc.stdout.strip() else {}

    run("git", "init", "-q", "-b", "main")
    run("git", "config", "user.name", "CI")
    run("git", "config", "user.email", "ci@example.com")
    run("git", "commit", "-q", "--allow-empty", "-m", "base")

    # 1. SessionStart injects systemMessage with guidance, conversation ID, and default branch.
    start = invoke("SessionStart")
    msg = start["injectSteps"][0]["systemMessage"]["systemMessage"]
    assert "/jellison:build" in msg, msg
    assert CONV_ID in msg, msg
    assert "Default branch: `main`" in msg, msg

    # 2. PreInvocation blocks /jellison:build and /build on main, ignores non-build prompts.
    for prompt in ("/jellison:build", "/build", "  /jellison:build now"):
        res = invoke("PreInvocation", lastUserInput=prompt, invocationNum=1, initialNumSteps=0)
        assert res["terminationBehavior"] == "terminate", res
        assert "Build refused:" in res["injectSteps"][0]["errorMessage"]["userMessage"], res
    assert invoke("PreInvocation", lastUserInput="Explain /jellison:build", invocationNum=1) == {}

    # 3. Feature branch with uncommitted intent is refused; committed intent passes.
    run("git", "switch", "-qc", "feat/example")
    feature = repo / "docs" / "sdlc" / "example"
    feature.mkdir(parents=True)
    intent = feature / "intent.md"
    intent.write_text("- [ ] Works\n", encoding="utf-8")

    res = invoke("PreInvocation", lastUserInput="/jellison:build", invocationNum=1)
    assert res["terminationBehavior"] == "terminate", res

    preflight = PLUGIN_DIR / "hooks" / "build-gate.sh"
    assert run(str(preflight), "--check", check=False).returncode == 1

    run("git", "add", ".")
    run("git", "commit", "-qm", "approve intent")
    assert invoke("PreInvocation", lastUserInput="/jellison:build", invocationNum=1) == {}
    assert run(str(preflight), "--check", check=False).returncode == 0

    # 4. Uncommitted edits to intent.md block a fresh build, but do NOT re-block
    #    mid-turn once this conversation has status: building & matching agy-session.
    intent.write_text("- [x] Works (verified: tested)\n", encoding="utf-8")
    res = invoke("PreInvocation", lastUserInput="/jellison:build", invocationNum=1)
    assert res["terminationBehavior"] == "terminate", res
    assert run(str(preflight), "--check", check=False).returncode == 1

    review = feature / "review.md"
    review.write_text(f"---\nstatus: building\nagy-session: {CONV_ID}\n---\n", encoding="utf-8")
    assert invoke("PreInvocation", lastUserInput="/jellison:build", invocationNum=2) == {}

    # Reset intent for Stop gate tests.
    run("git", "checkout", "--", str(intent))

    # 5. Stop gate respects agy-session, fullyIdle, terminationReason, and blocked status.
    review.write_text("---\nstatus: building\nagy-session: other-session\n---\n", encoding="utf-8")
    assert invoke("Stop", fullyIdle=True, terminationReason="NO_TOOL_CALL") == {}

    review.write_text(f"---\nstatus: building\nagy-session: {CONV_ID}\n---\n", encoding="utf-8")
    assert invoke("Stop", fullyIdle=False, terminationReason="NO_TOOL_CALL") == {}
    assert invoke("Stop", fullyIdle=True, terminationReason="USER_CANCELED") == {}
    assert invoke("Stop", fullyIdle=True, terminationReason="ERROR") == {}

    hold = invoke("Stop", fullyIdle=True, terminationReason="NO_TOOL_CALL")
    assert hold["decision"] == "continue", hold
    assert "not done" in hold["reason"], hold

    review.write_text(f"---\nstatus: blocked\nblocked-reason: waiting\nagy-session: {CONV_ID}\n---\n", encoding="utf-8")
    assert invoke("Stop", fullyIdle=True, terminationReason="NO_TOOL_CALL") == {}

    # 6. Once criteria are verified, change exists, tree is clean, and review covers HEAD, Stop passes.
    (repo / "example").write_text("implemented\n", encoding="utf-8")
    intent.write_text("- [x] Works (verified: checked the output)\n", encoding="utf-8")
    run("git", "add", ".")
    run("git", "commit", "-qm", "implement")
    head = run("git", "rev-parse", "HEAD").stdout.strip()
    review.write_text(f"---\nstatus: building\nagy-session: {CONV_ID}\nreviewed: {head}\n---\n", encoding="utf-8")
    run("git", "commit", "-qam", "record passing review")
    assert invoke("Stop", fullyIdle=True, terminationReason="NO_TOOL_CALL") == {}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-agy", action="store_true", help="fail if agy CLI is not installed")
    args = parser.parse_args()

    check_manifest_and_validator(args.require_agy)
    with tempfile.TemporaryDirectory() as temp:
        check_hooks(Path(temp).resolve())
    print("Antigravity manifest, validator, and workflow hooks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
