#!/usr/bin/env python3
"""Exercise scripts/release.py release-note generation and git helpers."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import release


class PrepareReleaseNotesTest(unittest.TestCase):
    def test_missing_unreleased_inserts_before_previous_release(self) -> None:
        notes = (
            "# Release notes\n"
            "\n"
            "## v0.2.1 (2026-12-07)\n"
            "\n"
            "- Previous note.\n"
        )
        prepared = release.prepare_release_notes(
            notes,
            "0.3.0",
            "2026-12-08",
            commit_subjects=["feat(build): add planning phase", "fix(land): clean worktree"],
            last_tag="v0.2.1",
        )
        self.assertEqual(prepared.source, "commits")
        self.assertEqual(prepared.heading, "## v0.3.0 (2026-12-08)")
        self.assertEqual(
            prepared.entries,
            ("- feat(build): add planning phase", "- fix(land): clean worktree"),
        )
        self.assertEqual(
            prepared.text,
            "# Release notes\n"
            "\n"
            "## v0.3.0 (2026-12-08)\n"
            "\n"
            "- feat(build): add planning phase\n"
            "- fix(land): clean worktree\n"
            "\n"
            "## v0.2.1 (2026-12-07)\n"
            "\n"
            "- Previous note.\n",
        )

    def test_empty_unreleased_replaced_with_commit_bullets(self) -> None:
        notes = (
            "# Release notes\n"
            "\n"
            "## Unreleased\n"
            "\n"
            "## v0.2.1 (2026-12-07)\n"
            "\n"
            "- Previous note.\n"
        )
        prepared = release.prepare_release_notes(
            notes,
            "0.3.0",
            "2026-12-08",
            commit_subjects=["feat(build): add planning phase"],
            last_tag="v0.2.1",
        )
        self.assertEqual(prepared.source, "commits")
        self.assertEqual(prepared.entries, ("- feat(build): add planning phase",))
        self.assertEqual(
            prepared.text,
            "# Release notes\n"
            "\n"
            "## v0.3.0 (2026-12-08)\n"
            "\n"
            "- feat(build): add planning phase\n"
            "\n"
            "## v0.2.1 (2026-12-07)\n"
            "\n"
            "- Previous note.\n",
        )

    def test_empty_unreleased_preserves_crlf(self) -> None:
        notes = (
            "# Release notes\r\n"
            "\r\n"
            "## Unreleased\r\n"
            "\r\n"
            "## v0.2.1 (2026-12-07)\r\n"
            "\r\n"
            "- Previous note.\r\n"
        )
        prepared = release.prepare_release_notes(
            notes,
            "0.3.0",
            "2026-12-08",
            commit_subjects=["feat(build): add planning phase"],
            last_tag="v0.2.1",
        )
        self.assertEqual(
            prepared.text,
            "# Release notes\r\n"
            "\r\n"
            "## v0.3.0 (2026-12-08)\r\n"
            "\r\n"
            "- feat(build): add planning phase\r\n"
            "\r\n"
            "## v0.2.1 (2026-12-07)\r\n"
            "\r\n"
            "- Previous note.\r\n",
        )

    def test_populated_unreleased_promoted_without_duplicating_commits(self) -> None:
        notes = (
            "# Release notes\n"
            "\n"
            "## Unreleased\n"
            "\n"
            "- Hand-written release note.\n"
            "\n"
            "## v0.2.1 (2026-12-07)\n"
            "\n"
            "- Previous note.\n"
        )
        prepared = release.prepare_release_notes(
            notes,
            "0.3.0",
            "2026-12-08",
            commit_subjects=["feat(build): commit subject that should not appear"],
            last_tag="v0.2.1",
        )
        self.assertEqual(prepared.source, "unreleased")
        self.assertEqual(prepared.entries, ("- Hand-written release note.",))
        self.assertNotIn("commit subject that should not appear", prepared.text)
        self.assertEqual(
            prepared.text,
            "# Release notes\n"
            "\n"
            "## v0.3.0 (2026-12-08)\n"
            "\n"
            "- Hand-written release note.\n"
            "\n"
            "## v0.2.1 (2026-12-07)\n"
            "\n"
            "- Previous note.\n",
        )

    def test_missing_unreleased_with_zero_commits_raises(self) -> None:
        notes = "# Release notes\n\n## v0.2.1 (2026-12-07)\n\n- Previous note.\n"
        with self.assertRaises(release.ReleaseError) as ctx:
            release.prepare_release_notes(
                notes,
                "0.3.0",
                "2026-12-08",
                commit_subjects=[],
                last_tag="v0.2.1",
            )
        self.assertIn("v0.2.1", str(ctx.exception))

        with self.assertRaises(release.ReleaseError) as ctx_no_tag:
            release.prepare_release_notes(
                notes,
                "0.3.0",
                "2026-12-08",
                commit_subjects=["chore(release): release v0.2.1"],
                last_tag=None,
            )
        self.assertIn("git history", str(ctx_no_tag.exception))

    def test_empty_unreleased_with_zero_commits_raises(self) -> None:
        notes = "# Release notes\n\n## Unreleased\n\n## v0.2.1 (2026-12-07)\n\n- Previous note.\n"
        with self.assertRaises(release.ReleaseError) as ctx:
            release.prepare_release_notes(
                notes,
                "0.3.0",
                "2026-12-08",
                commit_subjects=[],
                last_tag="v0.2.1",
            )
        self.assertIn("empty '## Unreleased'", str(ctx.exception))
        self.assertIn("v0.2.1", str(ctx.exception))

    def test_duplicate_target_version_raises(self) -> None:
        notes = "# Release notes\n\n## v0.3.0 (2026-12-08)\n\n- Already there.\n"
        with self.assertRaises(release.ReleaseError) as ctx:
            release.prepare_release_notes(
                notes,
                "0.3.0",
                "2026-12-08",
                commit_subjects=["feat: something"],
            )
        self.assertIn("v0.3.0", str(ctx.exception))

    def test_multiple_unreleased_headings_raise(self) -> None:
        notes = "# Release notes\n\n## Unreleased\n\n- A\n\n## Unreleased\n\n- B\n"
        with self.assertRaises(release.ReleaseError) as ctx:
            release.prepare_release_notes(
                notes,
                "0.3.0",
                "2026-12-08",
                commit_subjects=["feat: something"],
            )
        self.assertIn("multiple '## Unreleased'", str(ctx.exception))

    def test_no_prior_h2_headings(self) -> None:
        for notes in ("# Release notes\n", "# Release notes", "# Release notes\n\n"):
            prepared = release.prepare_release_notes(
                notes,
                "0.1.0",
                "2026-12-08",
                commit_subjects=["feat: initial release"],
                last_tag=None,
            )
            self.assertEqual(
                prepared.text,
                "# Release notes\n"
                "\n"
                "## v0.1.0 (2026-12-08)\n"
                "\n"
                "- feat: initial release\n",
            )

    def test_filter_commit_subjects(self) -> None:
        subjects = release.filter_commit_subjects(
            [
                "",
                "   ",
                "chore(release): release v0.2.1",
                "chore(release)!: release v1.0.0",
                "feat(build): add planning phase",
                "chore(deps): bump tool",
            ]
        )
        self.assertEqual(
            subjects,
            ["feat(build): add planning phase", "chore(deps): bump tool"],
        )


class GitHistoryHelpersTest(unittest.TestCase):
    def test_tag_discovery_and_commit_collection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            git_env = {
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": os.devnull,
            }

            def git(*args: str) -> None:
                subprocess.run(
                    ["git", *args],
                    cwd=repo,
                    env={**os.environ, **git_env},
                    check=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )

            git("init", "-q", "-b", "main")
            git("config", "user.name", "CI")
            git("config", "user.email", "ci@example.com")
            git("commit", "-q", "--allow-empty", "-m", "feat: first commit")
            git("commit", "-q", "--allow-empty", "-m", "chore(release): release v0.1.0")
            git("tag", "not-a-semver-tag")

            with mock.patch.dict(os.environ, git_env):
                self.assertIsNone(release.git_latest_semver_tag(cwd=repo))
                self.assertEqual(
                    release.git_commit_subjects_since(None, cwd=repo),
                    ["feat: first commit"],
                )

            git("tag", "-a", "v0.1.0", "-m", "v0.1.0")
            git("switch", "-qc", "side")
            git("commit", "-q", "--allow-empty", "-m", "fix: side change")
            git("switch", "-q", "main")
            git("merge", "--no-ff", "-q", "-m", "Merge branch 'side'", "side")
            git("commit", "-q", "--allow-empty", "-m", "chore(release): stray release commit")
            git("commit", "-q", "--allow-empty", "-m", "feat: main change")

            with mock.patch.dict(os.environ, git_env):
                last_tag = release.git_latest_semver_tag(cwd=repo)
                self.assertEqual(last_tag, "v0.1.0")
                self.assertEqual(
                    release.git_commit_subjects_since(last_tag, cwd=repo),
                    ["feat: main change", "fix: side change"],
                )


def main() -> int:
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        return 1
    print("Release script checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
