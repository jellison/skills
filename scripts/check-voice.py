#!/usr/bin/env python3
"""Exercise the built voice hook adapters and check which bundles ship the voice parts.

Needs no host CLI. Every adapter run gets a temporary HOME, so the real
setting under ~/.config/jellison is never read or written. Each adapter runs
under /bin/bash (bash 3.2 on macOS) and again through its own shebang.
"""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = ROOT / "plugins"

NAMES = [
    "cowboy", "nature-documentary", "noir", "pirate", "shakespeare",
    "sportscaster", "theo-von", "victorian", "yo-dawg",
]
RULES = ["Chat only.", "Tone, never substance.", "No extra length."]
THEO_VON_RULES = [
    "Tell one made-up story per reply, never about a real person.",
    "Swear only at the situation or the code, never at the user, and never use slurs.",
]
MAX_WORDS = 250
SETTING = Path(".config/jellison/voice")
UNKNOWN_ARGS = ["pirat", "Pirate", "pirate noir", "../../etc/passwd", "OFF"]


@dataclass(frozen=True)
class Host:
    """A host whose bundle ships the voice command: how its hook is fed and how it invokes the skill.

    `invocations` holds every form in which the host can send the command at
    the start of a prompt; `invoke` builds a prompt from the first.
    """

    name: str
    payload: Callable[[str], dict]
    invocations: tuple[str, ...]
    user_only: Callable[[Path], bool]

    def invoke(self, arg: str, form: int = 0) -> str:
        return self.invocations[form] + (f" {arg}" if arg else "")


def claude_user_only(bundle: Path) -> bool:
    skill = (bundle / "skills/voice/SKILL.md").read_text(encoding="utf-8")
    front = skill.split("---")[1]
    return "disable-model-invocation: true" in front.splitlines()


def codex_user_only(bundle: Path) -> bool:
    policy = (bundle / "skills/voice/agents/openai.yaml").read_text(encoding="utf-8")
    return claude_user_only(bundle) and policy == "policy:\n  allow_implicit_invocation: false\n"


CODEX_SKILL_PATH = "/home/someone/.codex/plugins/cache/jellison-plugins/jellison/skills/voice/SKILL.md"

HOSTS = [
    Host(
        name="claude",
        payload=lambda prompt: {
            "session_id": "voice-check",
            "cwd": "/",
            "hook_event_name": "UserPromptSubmit",
            "prompt": prompt,
        },
        invocations=("/jellison:voice",),
        user_only=claude_user_only,
    ),
    Host(
        name="codex",
        payload=lambda prompt: {
            "session_id": "voice-check",
            "turn_id": "voice-check-turn",
            "transcript_path": None,
            "cwd": "/",
            "model": "gpt-5",
            "permission_mode": "default",
            "hook_event_name": "UserPromptSubmit",
            "prompt": prompt,
        },
        invocations=("$jellison:voice", f"[$jellison:voice]({CODEX_SKILL_PATH})"),
        user_only=codex_user_only,
    ),
]

# Where each bundle keeps its hook configuration, voice or not.
HOOK_CONFIGS = {
    "claude": "hooks/hooks.json",
    "codex": "hooks/codex.json",
    "antigravity": "hooks.json",
}


def words(text: str) -> int:
    return len(text.split())


def voice_parts(bundle: Path, hooks_config: str) -> dict[str, bool]:
    """Which voice parts a bundle has: the skill, adapter, library, and hook entry."""
    config = (bundle / hooks_config).read_text(encoding="utf-8")
    return {
        "skill": (bundle / "skills/voice/SKILL.md").exists(),
        "adapter": (bundle / "hooks/voice.sh").exists(),
        "library": (bundle / "hooks/voice-lib.sh").exists(),
        "hook entry": "voice.sh" in config,
    }


def check_bundles() -> None:
    hosts = {h.name: h for h in HOSTS}
    for target, hooks_config in HOOK_CONFIGS.items():
        bundle = PLUGINS / target
        parts = voice_parts(bundle, hooks_config)
        expected = target in hosts
        assert all(v == expected for v in parts.values()), f"{target}: voice parts {parts}"
        if not expected:
            print(f"ok    {target} bundle has no voice parts")
            continue
        host = hosts[target]
        assert host.user_only(bundle), f"{target}: voice skill is not user-only"
        entries = json.loads((bundle / hooks_config).read_text(encoding="utf-8"))["hooks"]["UserPromptSubmit"]
        voice_hooks = [h for e in entries for h in e["hooks"] if "voice.sh" in h["command"]]
        assert len(voice_hooks) == 1 and voice_hooks[0]["timeout"] == 10, voice_hooks
        assert os.access(bundle / "hooks/voice.sh", os.X_OK)
        print(f"ok    {target} bundle has every voice part, and the skill is user-only")


class Adapter:
    """One host's built adapter, run under one interpreter with a temporary HOME."""

    def __init__(self, host: Host, interpreter: list[str], home: Path):
        self.host = host
        self.script = PLUGINS / host.name / "hooks/voice.sh"
        self.argv = interpreter + [str(self.script)]
        self.home = home
        self.setting = home / SETTING

    def raw(self, stdin: str, env_home: bool = True) -> subprocess.CompletedProcess:
        env = {"PATH": os.environ["PATH"]}
        if env_home:
            env["HOME"] = str(self.home)
        proc = subprocess.run(self.argv, input=stdin, env=env, capture_output=True, text=True, timeout=10)
        assert proc.returncode == 0, (self.argv, stdin, proc.returncode, proc.stderr)
        assert proc.stderr == "", (stdin, proc.stderr)
        return proc

    def note(self, prompt: str) -> str | None:
        """The context the hook adds for a prompt, or None when it prints nothing."""
        out = self.raw(json.dumps(self.host.payload(prompt))).stdout
        if not out:
            return None
        data = json.loads(out)
        assert data["hookSpecificOutput"]["hookEventName"] == "UserPromptSubmit", data
        note = data["hookSpecificOutput"]["additionalContext"]
        assert note and words(note) <= MAX_WORDS, (prompt, words(note))
        return note

    def command(self, arg: str) -> str:
        note = self.note(self.host.invoke(arg))
        assert note is not None and note.startswith("Voice command:"), (arg, note)
        return note

    def saved(self) -> str | None:
        return self.setting.read_text(encoding="utf-8") if self.setting.is_file() else None

    def reset(self) -> None:
        if self.setting.is_dir():
            self.setting.rmdir()
        elif self.setting.exists():
            self.setting.chmod(0o644)
            self.setting.unlink()


def mentions(note: str, text: str) -> bool:
    return re.search(rf"(?<![\w-]){re.escape(text)}(?![\w-])", note) is not None


def lists_voices(note: str) -> bool:
    return all(mentions(note, n) for n in NAMES)


def check_quiet(a: Adapter) -> None:
    """Every case where the hook adds nothing, and the odd prompts that still get the voice."""
    prompt = "Explain this function"
    a.reset()
    assert a.note(prompt) is None, "setting missing"
    for content in ("", "\n", "parrot\n", "Pirate\n", " pirate\n", "pirate noir\n"):
        a.setting.parent.mkdir(parents=True, exist_ok=True)
        a.setting.write_text(content, encoding="utf-8")
        assert a.note(prompt) is None, f"setting {content!r}"
    a.reset()
    a.setting.mkdir(parents=True)
    assert a.note(prompt) is None, "directory at the setting's path"
    a.reset()
    if os.geteuid() != 0:
        a.setting.write_text("pirate\n", encoding="utf-8")
        a.setting.chmod(0)
        assert a.note(prompt) is None, "unreadable setting"
        a.reset()
    a.setting.write_text("pirate\n", encoding="utf-8")
    event = a.host.payload(prompt)
    for stdin in ("", "not json", "{", "[]", json.dumps(event) * 2,
                  json.dumps({"hook_event_name": "Stop", "prompt": prompt})):
        assert a.raw(stdin).stdout == "", f"input {stdin!r}"
    # A prompt that is missing, not a string, or a string such as "false" is
    # still an ordinary prompt and gets the saved voice.
    for value in (None, 5, "", "false", "null"):
        stdin = json.dumps({**event, "prompt": value})
        assert "## Voice: pirate " in a.raw(stdin).stdout, f"prompt {value!r}"
    assert "## Voice: pirate " in a.raw(json.dumps({k: v for k, v in event.items() if k != "prompt"})).stdout
    assert a.raw(json.dumps(a.host.payload(prompt)), env_home=False).stdout == "", "HOME unset"
    a.reset()


def check_voices(a: Adapter) -> None:
    contexts = set()
    for name in NAMES:
        a.reset()
        result = a.command(name)
        assert a.saved() == f"{name}\n", (name, a.saved())
        assert f"the voice is now {name}" in result, result
        context = a.note("Explain this function")
        assert context is not None and context in result, name
        assert f"## Voice: {name} " in context and "Sample lines:" in context, context
        assert all(rule in context for rule in RULES), context
        contexts.add(context)
        if name == "theo-von":
            assert all(rule in context for rule in THEO_VON_RULES), context
        # A note that changes nothing keeps the voice for that reply, within
        # the cap that note() checks.
        for arg in ("", UNKNOWN_ARGS[0]):
            result = a.command(arg)
            assert "nothing changed" in result and result.endswith(f"\n\n{context}"), (name, arg, result)
            assert all(rule in result for rule in RULES), result
        # A leading invocation is the command; one later in the prompt, or one
        # run into the next word, is an ordinary prompt.
        for form in range(len(a.host.invocations)):
            for prompt in (f"Run {a.host.invoke('off', form)}", a.host.invoke("", form) + "off"):
                assert a.note(prompt) == context, prompt
        assert a.saved() == f"{name}\n"
    assert len(contexts) == len(NAMES)
    # Every form the host sends the command in sets, lists, and clears.
    for invocation in a.host.invocations:
        for prompt in (f"  {invocation} noir", f"{invocation} noir\n", f"\n{invocation} \t noir  "):
            a.reset()
            assert a.note(prompt).startswith("Voice command: the voice is now noir."), prompt
            assert a.saved() == "noir\n", prompt
        assert lists_voices(a.note(invocation)) and a.saved() == "noir\n", invocation
        assert a.note(f"{invocation} off").startswith("Voice command: the voice is now off."), invocation
        assert a.saved() is None, invocation
    a.reset()


def check_list_off_unknown(a: Adapter) -> None:
    a.reset()
    for arg in ("", "   "):
        result = a.command(arg)
        assert lists_voices(result) and "No voice is on." in result, result
        assert "## Voice:" not in result, result
    assert a.saved() is None

    a.command("pirate")
    result = a.command("")
    assert lists_voices(result) and "The current voice is pirate." in result, result

    for arg in UNKNOWN_ARGS:
        result = a.command(arg)
        assert "nothing changed" in result and lists_voices(result), (arg, result)
        assert not mentions(result, arg), (arg, result)
        assert a.saved() == "pirate\n", arg

    result = a.command("off")
    assert "the voice is now off" in result and a.saved() is None, result
    assert a.note("Explain this function") is None
    result = a.command("off")
    assert "the voice is now off" in result, result

    a.reset()
    for arg in UNKNOWN_ARGS:
        assert "## Voice:" not in a.command(arg), arg
        assert not a.setting.exists(), arg


def check_failed_writes(a: Adapter) -> None:
    """A write that fails says nothing changed and leaves the setting as it was."""
    a.reset()
    a.setting.mkdir(parents=True)
    for arg in ("pirate", "off"):
        result = a.command(arg)
        assert "nothing changed" in result and a.setting.is_dir(), (arg, result)
    a.reset()
    # A read-only directory makes the write fail while noir stays readable, so
    # the note must keep noir for that reply. Root ignores the permission.
    if os.geteuid() != 0:
        a.setting.write_text("noir\n", encoding="utf-8")
        context = a.note("Explain this function")
        assert context is not None and "## Voice: noir " in context, context
        a.setting.parent.chmod(0o555)
        try:
            for arg in ("pirate", "off"):
                result = a.command(arg)
                assert "nothing changed" in result, (arg, result)
                assert "The current voice is noir." in result, result
                assert result.endswith(f"\n\n{context}"), (arg, result)
                assert all(rule in result for rule in RULES), result
                assert a.saved() == "noir\n"
            assert sorted(p.name for p in a.setting.parent.iterdir()) == ["voice"]
        finally:
            a.setting.parent.chmod(0o755)
    a.reset()


def check_adapter(host: Host, interpreter: list[str], label: str) -> None:
    with tempfile.TemporaryDirectory() as temp:
        a = Adapter(host, interpreter, Path(temp).resolve())
        check_quiet(a)
        check_voices(a)
        check_list_off_unknown(a)
        check_failed_writes(a)
    print(f"ok    {host.name} voice hook under {label}")


def main() -> int:
    check_bundles()
    for host in HOSTS:
        check_adapter(host, ["/bin/bash"], "/bin/bash")
        check_adapter(host, [], "its shebang")
    print("Voice bundles and hooks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
