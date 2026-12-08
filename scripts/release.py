#!/usr/bin/env python3
"""Cut a local release: bump version, update release notes, build, check, commit, and tag.

Usage:
  python3 scripts/release.py --current
  python3 scripts/release.py patch [--dry-run]
  python3 scripts/release.py minor [--dry-run]
  python3 scripts/release.py major [--dry-run]
  python3 scripts/release.py --version 0.2.0 [--dry-run]
"""

import argparse
from dataclasses import dataclass
from datetime import date
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_JSON = ROOT / "src" / "plugin.json"
RELEASE_NOTES = ROOT / "RELEASE-NOTES.md"

BUMPS = ("patch", "minor", "major")
SEMVER_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
RELEASE_COMMIT_RE = re.compile(r"^chore\(release\)!?:", re.IGNORECASE)


class ReleaseError(Exception):
    """Expected release preflight or execution failure."""


@dataclass(frozen=True)
class PreparedReleaseNotes:
    """Updated RELEASE-NOTES.md text and section metadata for a release."""

    text: str
    heading: str
    source: str
    entries: tuple[str, ...]


def run_capture(cmd: list[str], *, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def run_stream(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, cwd=ROOT)
    if proc.returncode != 0:
        joined = " ".join(cmd)
        raise ReleaseError(
            f"'{joined}' failed with exit code {proc.returncode}. "
            "Stopped without creating a commit or tag."
        )


def parse_semver(raw: str) -> tuple[int, int, int]:
    match = SEMVER_RE.fullmatch(raw)
    if not match:
        raise ReleaseError(f"invalid semver version {raw!r}: expected X.Y.Z")
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def normalize_explicit_version(raw: str) -> str:
    candidate = raw[1:] if raw.startswith("v") else raw
    if not SEMVER_RE.fullmatch(candidate):
        raise ReleaseError(
            f"invalid version {raw!r}: expected X.Y.Z (with optional leading 'v')"
        )
    return candidate


def resolve_target_version(current: str, target_arg: str | None, explicit_version: str | None) -> str:
    major, minor, patch = parse_semver(current)
    if explicit_version is not None:
        return normalize_explicit_version(explicit_version)
    assert target_arg is not None
    if target_arg == "patch":
        return f"{major}.{minor}.{patch + 1}"
    if target_arg == "minor":
        return f"{major}.{minor + 1}.0"
    if target_arg == "major":
        return f"{major + 1}.0.0"
    return normalize_explicit_version(target_arg)


def git_status_lines() -> list[str]:
    proc = run_capture(["git", "status", "--porcelain"])
    if proc.returncode != 0:
        raise ReleaseError(f"git status failed: {proc.stderr.strip()}")
    return [line for line in proc.stdout.splitlines() if line.strip()]


def git_current_branch() -> str:
    proc = run_capture(["git", "branch", "--show-current"])
    if proc.returncode != 0:
        raise ReleaseError(f"git branch --show-current failed: {proc.stderr.strip()}")
    return proc.stdout.strip()


def git_tag_exists(tag: str) -> bool:
    proc = run_capture(["git", "rev-parse", "-q", "--verify", f"refs/tags/{tag}"])
    return proc.returncode == 0


def git_latest_semver_tag(*, cwd: Path = ROOT) -> str | None:
    proc = run_capture(
        ["git", "describe", "--tags", "--abbrev=0", "--match", "v[0-9]*.[0-9]*.[0-9]*"],
        cwd=cwd,
    )
    if proc.returncode != 0:
        return None
    tag = proc.stdout.strip()
    return tag or None


def filter_commit_subjects(subjects: list[str] | tuple[str, ...]) -> list[str]:
    filtered: list[str] = []
    for raw in subjects:
        subject = raw.strip()
        if not subject:
            continue
        if RELEASE_COMMIT_RE.match(subject):
            continue
        filtered.append(subject)
    return filtered


def git_commit_subjects_since(last_tag: str | None, *, cwd: Path = ROOT) -> list[str]:
    commit_range = f"{last_tag}..HEAD" if last_tag else "HEAD"
    proc = run_capture(
        ["git", "log", "--no-merges", "--format=%s", commit_range],
        cwd=cwd,
    )
    if proc.returncode != 0:
        raise ReleaseError(f"git log failed: {proc.stderr.strip()}")
    return filter_commit_subjects(proc.stdout.splitlines())


def _trim_blank_edges(lines: list[str]) -> list[str]:
    start = 0
    end = len(lines)
    while start < end and not lines[start].strip():
        start += 1
    while end > start and not lines[end - 1].strip():
        end -= 1
    return lines[start:end]


def _format_generated_section(
    before: list[str],
    after: list[str],
    heading: str,
    bullets: list[str],
    eol: str,
) -> str:
    trimmed_before = list(before)
    while trimmed_before and not trimmed_before[-1].strip():
        trimmed_before.pop()
    if trimmed_before and not trimmed_before[-1].endswith(("\n", "\r\n")):
        trimmed_before[-1] += eol

    trimmed_after = list(after)
    while trimmed_after and not trimmed_after[0].strip():
        trimmed_after.pop(0)

    section = [f"{heading}{eol}", eol] + [f"{bullet}{eol}" for bullet in bullets]

    parts: list[str] = []
    if trimmed_before:
        parts.extend(trimmed_before)
        parts.append(eol)
    parts.extend(section)
    if trimmed_after:
        parts.append(eol)
        parts.extend(trimmed_after)

    result = "".join(parts)
    if not result.endswith(("\n", "\r\n")):
        result += eol
    return result


def prepare_release_notes(
    text: str,
    target_version: str,
    release_date: str,
    commit_subjects: list[str] | tuple[str, ...] | None = None,
    last_tag: str | None = None,
) -> PreparedReleaseNotes:
    """Validate RELEASE-NOTES.md and return updated text with the new release section."""
    lines = text.splitlines(keepends=True)
    duplicate_re = re.compile(rf"^## v{re.escape(target_version)}(?:\s|$)")
    for line in lines:
        if duplicate_re.match(line.rstrip("\r\n")):
            raise ReleaseError(
                f"RELEASE-NOTES.md already contains a section for v{target_version}"
            )

    unreleased_indices = [
        idx for idx, line in enumerate(lines)
        if re.fullmatch(r"## Unreleased[ \t]*", line.rstrip("\r\n"))
    ]
    if len(unreleased_indices) > 1:
        raise ReleaseError("RELEASE-NOTES.md contains multiple '## Unreleased' headings")

    new_heading = f"## v{target_version} ({release_date})"
    eol = "\r\n" if "\r\n" in text else "\n"

    if unreleased_indices:
        start = unreleased_indices[0]
        end = len(lines)
        for idx in range(start + 1, len(lines)):
            stripped = lines[idx].rstrip("\r\n")
            if stripped.startswith("## ") or stripped.startswith("# "):
                end = idx
                break

        section_lines = lines[start + 1 : end]
        if any(line.strip() for line in section_lines):
            original = lines[start]
            if original.endswith("\r\n"):
                heading_eol = "\r\n"
            elif original.endswith("\n"):
                heading_eol = "\n"
            else:
                heading_eol = ""

            updated_lines = list(lines)
            updated_lines[start] = new_heading + heading_eol
            entries = tuple(_trim_blank_edges([line.rstrip("\r\n") for line in section_lines]))
            return PreparedReleaseNotes(
                text="".join(updated_lines),
                heading=new_heading,
                source="unreleased",
                entries=entries,
            )

        subjects = filter_commit_subjects(commit_subjects or [])
        if not subjects:
            since = f"since {last_tag}" if last_tag else "in git history"
            raise ReleaseError(
                "RELEASE-NOTES.md has an empty '## Unreleased' section and "
                f"no non-release commits were found {since}"
            )
        bullets = [f"- {subject}" for subject in subjects]
        updated_text = _format_generated_section(
            lines[:start], lines[end:], new_heading, bullets, eol
        )
        return PreparedReleaseNotes(
            text=updated_text,
            heading=new_heading,
            source="commits",
            entries=tuple(bullets),
        )

    subjects = filter_commit_subjects(commit_subjects or [])
    if not subjects:
        since = f"since {last_tag}" if last_tag else "in git history"
        raise ReleaseError(
            "RELEASE-NOTES.md has no '## Unreleased' section and "
            f"no non-release commits were found {since}"
        )

    bullets = [f"- {subject}" for subject in subjects]
    first_h2 = next(
        (idx for idx, line in enumerate(lines) if line.rstrip("\r\n").startswith("## ")),
        None,
    )
    if first_h2 is not None:
        before = lines[:first_h2]
        after = lines[first_h2:]
    else:
        before = lines
        after = []

    updated_text = _format_generated_section(before, after, new_heading, bullets, eol)
    return PreparedReleaseNotes(
        text=updated_text,
        heading=new_heading,
        source="commits",
        entries=tuple(bullets),
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Cut a local release for the jellison plugin repository."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "target",
        nargs="?",
        help="bump kind (patch, minor, major) or explicit semver version (X.Y.Z)",
    )
    group.add_argument(
        "--version",
        dest="explicit_version",
        metavar="X.Y.Z",
        help="explicit semver version to release (optional leading 'v')",
    )
    group.add_argument(
        "--current",
        action="store_true",
        help="print the current version from src/plugin.json and exit",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="preview release actions without modifying files, committing, or tagging",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        plugin_data = json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))
        current_version = plugin_data["version"]
        if args.current:
            print(current_version)
            return 0
        target_version = resolve_target_version(
            current_version, args.target, args.explicit_version
        )
        if target_version == current_version:
            raise ReleaseError(
                f"target version {target_version} matches current version in src/plugin.json"
            )

        tag = f"v{target_version}"
        if git_tag_exists(tag):
            raise ReleaseError(f"git tag '{tag}' already exists")

        release_date = date.today().isoformat()
        last_tag = git_latest_semver_tag()
        commit_subjects = git_commit_subjects_since(last_tag)
        notes_text = RELEASE_NOTES.read_text(encoding="utf-8")
        prepared = prepare_release_notes(
            notes_text,
            target_version,
            release_date,
            commit_subjects=commit_subjects,
            last_tag=last_tag,
        )

        # Working-tree and branch checks fail fast on a real release, and warn on --dry-run.
        warnings: list[str] = []
        dirty = git_status_lines()
        if dirty:
            msg = f"working tree is not clean ({len(dirty)} uncommitted path(s))"
            if args.dry_run:
                warnings.append(msg)
            else:
                details = "\n".join(f"  {line}" for line in dirty)
                raise ReleaseError(
                    f"{msg}; commit or stash changes before releasing:\n{details}"
                )

        branch = git_current_branch()
        if branch != "main":
            label = f"'{branch}'" if branch else "detached HEAD"
            msg = f"current branch is {label} (expected 'main')"
            if args.dry_run:
                warnings.append(msg)
            else:
                raise ReleaseError(f"{msg}; switch to 'main' before releasing")

        commit_message = f"chore(release): release {tag}"

        if args.dry_run:
            print("Dry run: no files will be modified and no commit or tag will be created.")
            if warnings:
                print("\nPreflight warnings (real release would abort):")
                for warning in warnings:
                    print(f"  - {warning}")
            else:
                print("\nPreflight: clean working tree on branch 'main'.")
            if prepared.source == "unreleased":
                notes_desc = f'promoted from "## Unreleased" -> "{prepared.heading}"'
            elif last_tag:
                notes_desc = f'generated from commits since {last_tag} -> "{prepared.heading}"'
            else:
                notes_desc = f'generated from commits in git history -> "{prepared.heading}"'
            print(f"\nVersion:       {current_version} -> {target_version}")
            print(f"Plugin JSON:   src/plugin.json (\"version\": \"{target_version}\")")
            print(f"Release notes: RELEASE-NOTES.md ({notes_desc})")
            print(f"Commit:        {commit_message}")
            print(f"Tag:           {tag} (annotated)")
            print("\nRelease notes preview:")
            print(f"  {prepared.heading}")
            print()
            for entry in prepared.entries:
                print(f"  {entry}" if entry else "")
            print("\nCommands that would run:")
            print("  make build")
            print("  make check")
            print("  git add -A")
            print(f"  git commit -m \"{commit_message}\"")
            print(f"  git tag -a {tag} -m \"{tag}\"")
            print("\nPush command after release:")
            print("  git push origin main --follow-tags")
            return 0

        # Mutate source files, then regenerate and verify before committing.
        plugin_data["version"] = target_version
        PLUGIN_JSON.write_text(json.dumps(plugin_data, indent=2) + "\n", encoding="utf-8")
        RELEASE_NOTES.write_text(prepared.text, encoding="utf-8")

        run_stream(["make", "build"])
        run_stream(["make", "check"])

        run_stream(["git", "add", "-A"])
        run_stream(["git", "commit", "-m", commit_message])
        run_stream(["git", "tag", "-a", tag, "-m", tag])

        sha_proc = run_capture(["git", "rev-parse", "--short", "HEAD"])
        short_sha = sha_proc.stdout.strip() if sha_proc.returncode == 0 else "HEAD"

        print(f"\nRelease {tag} created locally (not pushed).")
        print(f"  Version: {current_version} -> {target_version}")
        print(f"  Commit:  {short_sha} {commit_message}")
        print(f"  Tag:     {tag}")
        print("\nPush when ready:")
        print("  git push origin main --follow-tags")
        return 0
    except ReleaseError as exc:
        print(f"release: error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
