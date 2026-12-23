#!/usr/bin/env python3
"""Generate per-harness plugin bundles from src/ into plugins/{claude,codex,antigravity}/.

Usage:
  python3 scripts/build.py          # regenerate plugins/ and marketplace manifests
  python3 scripts/build.py --check  # fail if committed outputs differ from src/
"""

import argparse
import difflib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
COMMON = SRC / "common"
TARGETS = SRC / "targets"
TARGET_NAMES = ("claude", "codex", "antigravity")

SLOT_RE = re.compile(r"\{\{([a-z0-9_]+)\}\}")

# Subagent briefs the review skill starts. Each becomes a Claude agent file and a
# brief beside the review skill for the other hosts.
AGENTS = (
    {
        "name": "review-lens",
        "brief": "review-lens-body.md",
        "description": "Read-only reviewer that judges one change through one lens file. "
        "Started by the jellison review skill, one per lens, in parallel",
        "tools": "Read, Grep, Glob, WebFetch",
    },
    {
        "name": "review-adversary",
        "brief": "review-adversary-body.md",
        "description": "Read-only reviewer that checks a batch of review findings against the code "
        "and returns a verdict with cited lines for each. "
        "Started by the jellison review skill after the lenses report",
        "tools": "Read, Grep, Glob",
    },
)


def yaml_scalar(value: str) -> str:
    """Quote a YAML scalar string when it starts with or contains YAML syntax."""
    needs_quotes = (
        not value
        or value[0] in "[{*&!|>'\"%@`-#?:"
        or ": " in value
        or value.endswith(":")
    )
    if needs_quotes:
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return value


def render_frontmatter(name: str, meta: dict, target: str) -> str:
    lines = ["---", f"name: {name}", f"description: {yaml_scalar(meta['description'])}"]
    if "argument_hint" in meta:
        lines.append(f"argument-hint: {yaml_scalar(meta['argument_hint'])}")
    if meta.get("disable_model_invocation"):
        lines.append("disable-model-invocation: true")
    if target == "claude" and name == "build":
        lines.extend([
            "hooks:",
            "  Stop:",
            "    - hooks:",
            "        - type: command",
            "          command: '\"${CLAUDE_PLUGIN_ROOT}\"/hooks/stop-gate.sh'",
            "          timeout: 60",
        ])
    lines.append("---")
    return "\n".join(lines) + "\n\n"


def render_body(skill: str, template: str, snippets: dict) -> str:
    skill_slots = snippets.get(skill, {})

    def replace(match: re.Match) -> str:
        key = match.group(1)
        if key not in skill_slots:
            raise KeyError(f"Missing snippet '{key}' for skill '{skill}'")
        return skill_slots[key]

    rendered = SLOT_RE.sub(replace, template)
    leftover = SLOT_RE.findall(rendered)
    if leftover:
        raise ValueError(f"Unresolved template slots in {skill}: {leftover}")
    return rendered


def write_text(path: Path, content: str, executable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    mode = 0o755 if executable else 0o644
    path.chmod(mode)


def write_json(path: Path, data: dict) -> None:
    write_text(path, json.dumps(data, indent=2) + "\n")


def copy_file(src: Path, dst: Path, executable: bool = False) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    dst.chmod(0o755 if executable else 0o644)


def build_all(stage: Path) -> None:
    plugin_meta = json.loads((SRC / "plugin.json").read_text(encoding="utf-8"))
    skills_meta = json.loads((COMMON / "skills.json").read_text(encoding="utf-8"))
    # The briefs inline the one severity scale, so no lens or brief defines the levels itself.
    severity_scale = (COMMON / "severity-scale.md").read_text(encoding="utf-8").rstrip("\n")
    briefs = {
        agent["name"]: render_body(
            agent["name"],
            (COMMON / agent["brief"]).read_text(encoding="utf-8"),
            {agent["name"]: {"severity_scale": severity_scale}},
        )
        for agent in AGENTS
    }
    lenses = sorted((COMMON / "lenses").glob("*.md"))
    if not lenses:
        raise RuntimeError("No review lenses found in src/common/lenses")
    # The review skill starts a language lens by its opening "Runs when" sentence.
    language_lenses = sorted((COMMON / "language-lenses").glob("*.md"))
    for lens in language_lenses:
        lines = [line for line in lens.read_text(encoding="utf-8").splitlines() if line.strip()]
        if len(lines) < 2 or not lines[0].startswith("# ") or not lines[1].startswith("Runs when"):
            raise RuntimeError(
                f"Language lens {lens.relative_to(ROOT)} must open with a '# ' title "
                "followed by a sentence that starts with 'Runs when'"
            )
    # Severity levels have one definition, so no lens may define its own.
    level_bullet = re.compile(r"^- \*\*(critical|nice-to-have|nit)\*\*", re.MULTILINE)
    for lens in lenses + language_lenses:
        if level_bullet.search(lens.read_text(encoding="utf-8")):
            raise RuntimeError(
                f"Lens {lens.relative_to(ROOT)} defines a severity level. Remove the "
                "level bullets: the levels are defined in src/common/severity-scale.md"
            )

    # Root marketplace manifests
    write_json(
        stage / ".claude-plugin" / "marketplace.json",
        {
            "name": "jellison-plugins",
            "description": "jellison's engineering plugins",
            "owner": {"name": plugin_meta["author"]["name"]},
            "plugins": [
                {
                    "name": plugin_meta["name"],
                    "source": "./plugins/claude",
                    "description": plugin_meta["description"],
                }
            ],
        },
    )
    write_json(
        stage / ".agents" / "plugins" / "marketplace.json",
        {
            "name": "jellison-plugins",
            "interface": {"displayName": "jellison plugins"},
            "plugins": [
                {
                    "name": plugin_meta["name"],
                    "source": {"source": "local", "path": "./plugins/codex"},
                    "policy": {
                        "installation": "AVAILABLE",
                        "authentication": "ON_INSTALL",
                    },
                    "category": "Development",
                }
            ],
        },
    )

    for skill, meta in skills_meta.items():
        unknown = set(meta.get("targets", ())) - set(TARGET_NAMES)
        if unknown:
            raise ValueError(f"Skill '{skill}' names unknown targets: {sorted(unknown)}")

    for target in TARGET_NAMES:
        tdir = TARGETS / target
        out = stage / "plugins" / target
        snippets = json.loads((tdir / "snippets.json").read_text(encoding="utf-8"))

        # Plugin manifest & hooks config
        if target == "claude":
            write_json(out / ".claude-plugin" / "plugin.json", plugin_meta)
            copy_file(tdir / "hooks.json", out / "hooks" / "hooks.json")
            for agent in AGENTS:
                agent_md = (
                    "---\n"
                    f"name: {agent['name']}\n"
                    f"description: {agent['description']}\n"
                    f"tools: {agent['tools']}\n"
                    "---\n\n"
                    + briefs[agent["name"]]
                )
                write_text(out / "agents" / f"{agent['name']}.md", agent_md)
        elif target == "codex":
            codex_manifest = dict(plugin_meta, skills="./skills/", hooks="./hooks/codex.json")
            write_json(out / ".codex-plugin" / "plugin.json", codex_manifest)
            copy_file(tdir / "hooks.json", out / "hooks" / "codex.json")
        elif target == "antigravity":
            write_json(out / ".antigravity-plugin" / "plugin.json", plugin_meta)
            copy_file(tdir / "hooks.json", out / "hooks.json")

        # Shared lib.sh + target hook scripts
        copy_file(COMMON / "lib.sh", out / "hooks" / "lib.sh", executable=False)
        for hook_script in sorted((tdir / "hooks").glob("*.sh")):
            copy_file(hook_script, out / "hooks" / hook_script.name, executable=True)
        # The voice library ships only beside the adapter that sources it.
        if (tdir / "hooks" / "voice.sh").exists():
            copy_file(COMMON / "voice-lib.sh", out / "hooks" / "voice-lib.sh", executable=False)

        # Skills
        for skill, meta in skills_meta.items():
            if target not in meta.get("targets", TARGET_NAMES):
                continue
            body_tpl = (COMMON / "skills" / skill / "body.md").read_text(encoding="utf-8")
            content = render_frontmatter(skill, meta, target) + render_body(skill, body_tpl, snippets)
            write_text(out / "skills" / skill / "SKILL.md", content)

            if target == "codex" and "codex_allow_implicit" in meta:
                val = "true" if meta["codex_allow_implicit"] else "false"
                write_text(
                    out / "skills" / skill / "agents" / "openai.yaml",
                    f"policy:\n  allow_implicit_invocation: {val}\n",
                )

            if skill == "review":
                for lens in lenses:
                    copy_file(lens, out / "skills" / "review" / "lenses" / lens.name)
                for lens in language_lenses:
                    copy_file(lens, out / "skills" / "review" / "language-lenses" / lens.name)
                if target in ("codex", "antigravity"):
                    for name, brief in briefs.items():
                        write_text(out / "skills" / "review" / f"{name}.md", brief)


def managed_files(base: Path) -> dict[str, tuple[bytes, bool]]:
    """Return relative-path -> (bytes, is_executable) for all generated outputs."""
    result: dict[str, tuple[bytes, bool]] = {}
    roots = [
        base / "plugins",
        base / ".claude-plugin" / "marketplace.json",
        base / ".agents" / "plugins" / "marketplace.json",
    ]
    for item in roots:
        if not item.exists():
            continue
        if item.is_file():
            rel = item.relative_to(base).as_posix()
            result[rel] = (item.read_bytes(), bool(item.stat().st_mode & stat.S_IXUSR))
        else:
            for path in sorted(item.rglob("*")):
                if path.is_file():
                    rel = path.relative_to(base).as_posix()
                    result[rel] = (path.read_bytes(), bool(path.stat().st_mode & stat.S_IXUSR))
    return result


def check_sync(stage: Path) -> int:
    expected = managed_files(stage)
    actual = managed_files(ROOT)
    diffs = 0
    for rel in sorted(set(expected) | set(actual)):
        if rel not in actual:
            print(f"MISSING  {rel}", file=sys.stderr)
            diffs += 1
        elif rel not in expected:
            print(f"EXTRA    {rel}", file=sys.stderr)
            diffs += 1
        else:
            exp_bytes, exp_exec = expected[rel]
            act_bytes, act_exec = actual[rel]
            if exp_exec != act_exec:
                print(f"MODE     {rel} (expected exec={exp_exec}, actual exec={act_exec})", file=sys.stderr)
                diffs += 1
            if exp_bytes != act_bytes:
                print(f"DIFF     {rel}", file=sys.stderr)
                for line in difflib.unified_diff(
                    act_bytes.decode("utf-8", "replace").splitlines(),
                    exp_bytes.decode("utf-8", "replace").splitlines(),
                    fromfile=f"committed/{rel}",
                    tofile=f"generated/{rel}",
                    lineterm="",
                ):
                    print("  " + line, file=sys.stderr)
                diffs += 1
    if diffs:
        print(f"\nbuild.py --check failed: {diffs} file(s) out of sync. Run: python3 scripts/build.py", file=sys.stderr)
        return 1
    print("ok    generated plugins/ and marketplace manifests are in sync with src/")
    return 0


def sync_to_repo(stage: Path) -> None:
    if (ROOT / "plugins").exists():
        shutil.rmtree(ROOT / "plugins")
    shutil.copytree(stage / "plugins", ROOT / "plugins")
    for rel in (
        Path(".claude-plugin/marketplace.json"),
        Path(".agents/plugins/marketplace.json"),
    ):
        dst = ROOT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(stage / rel, dst)
    print("Generated plugins/{claude,codex,antigravity}/ and marketplace manifests.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify generated outputs match src/ without modifying files")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as td:
        stage = Path(td)
        build_all(stage)
        if args.check:
            return check_sync(stage)
        sync_to_repo(stage)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
