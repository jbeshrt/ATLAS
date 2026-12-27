"""Command parsing, exit status, messages, and execution outside the repository."""

import shutil
import subprocess
import sys
import unittest

from cli.tests import helpers
from cli.tests.helpers import REPOSITORY


class CommandLineTests(helpers.RepositoryTestCase):
    def setUp(self):
        super().setUp()
        self.cli = self.repository / "cli" / "atlas.py"
        self.cli.parent.mkdir()
        shutil.copyfile(REPOSITORY / "cli" / "atlas.py", self.cli)

    def run_cli(self, *arguments):
        return subprocess.run(
            [sys.executable, "-B", str(self.cli), *arguments],
            cwd=self.repository.parent, capture_output=True, text=True,
        )

    def test_compile_skill_from_another_directory_reports_errors_without_traceback(self):
        self.fragment("root.md", "# Root\n\nowner/v1 — Run the test workflow.\n\nBody.\n", description=None)
        result = self.run_cli("compile", "root")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("Compiled "))
        destination = self.repository / "skills" / "root" / "SKILL.md"
        self.assertTrue(destination.is_file())
        before = destination.stat().st_mtime_ns
        repeated = self.run_cli("compile", "root")
        self.assertEqual(repeated.returncode, 0, repeated.stderr)
        self.assertTrue(repeated.stdout.startswith("Unchanged "))
        self.assertEqual(destination.stat().st_mtime_ns, before)
        failure = self.run_cli("compile", "missing")
        self.assertEqual(failure.returncode, 1)
        self.assertIn("missing.md", failure.stderr)
        self.assertNotIn("Traceback", failure.stderr)

    def test_compile_rejects_removed_metadata_overrides(self):
        self.fragment("root.md", "# Root\nBody.\n")
        for flag in ("--name", "--description"):
            with self.subTest(flag=flag):
                result = self.run_cli("compile", "root", flag, "override")
                self.assertEqual(result.returncode, 2)
                self.assertIn("unrecognized arguments", result.stderr)
        self.assertFalse((self.repository / "skills").exists())

    def test_sync_and_check_skills_from_another_directory(self):
        self.registry("one")
        self.write_fragment("one")

        failure = self.run_cli("check")
        self.assertEqual(failure.returncode, 1)
        self.assertIn("missing generated skill", failure.stderr)
        self.assertNotIn("Traceback", failure.stderr)
        success = self.run_cli("sync")
        self.assertEqual(success.returncode, 0, success.stderr)
        self.assertIn("Compiled skills/one/SKILL.md", success.stdout)
        before = self.snapshot()
        success = self.run_cli("check")
        self.assertEqual(success.returncode, 0, success.stderr)
        self.assertIn("Verified generated skills", success.stdout)
        self.assertEqual(self.snapshot(), before)

    def test_compile_manifest_and_sync_check_from_another_directory(self):
        self.registry()
        skipped = self.run_cli("compile", "manifest.md")
        self.assertEqual(skipped.returncode, 0, skipped.stderr)
        self.assertIn("Skipped manifest.md", skipped.stdout)
        self.write_manifest("+[one](one)\n")
        self.write_fragment("one")
        compiled = self.run_cli("compile", "manifest.md")
        self.assertEqual(compiled.returncode, 0, compiled.stderr)
        self.assertIn("Compiled", compiled.stdout)
        self.assertIn("Unchanged", self.run_cli("compile", "manifest.md").stdout)
        self.write_manifest("Changed instructions.\n")
        failure = self.run_cli("check")
        self.assertEqual(failure.returncode, 1)
        self.assertIn("AGENTS.md: stale", failure.stderr)
        self.assertNotIn("Traceback", failure.stderr)
        self.assertEqual(self.run_cli("sync").returncode, 0)
        self.assertEqual(self.run_cli("check").returncode, 0)


    def test_layer_manifest_commands_from_another_directory(self):
        self.registry()
        manifest = self.repository / "layers" / "1-req" / "1-scope" / "manifest.md"
        manifest.parent.mkdir(parents=True)
        manifest.write_text("# Scope\n\n+[one](one)\n", encoding="utf-8")
        self.write_fragment("one")
        relative = manifest.relative_to(self.repository).as_posix()
        for target in (relative, str(manifest)):
            result = self.run_cli("compile", target)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(manifest.with_name("AGENTS.md").exists())
        self.assertEqual(self.run_cli("check").returncode, 0)
        manifest.write_text("# Revised Scope\n", encoding="utf-8")
        self.assertIn("layers/1-req/1-scope/AGENTS.md: stale", self.run_cli("check").stderr)
        result = self.run_cli("sync")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Compiled layers/1-req/1-scope/AGENTS.md", result.stdout)
        self.assertEqual(self.run_cli("check").returncode, 0)


if __name__ == "__main__":
    unittest.main()
