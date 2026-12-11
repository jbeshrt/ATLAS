"""Root manifest compilation and integration with sync/check."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from cli.atlas import CompileError, check_skills, compile_manifest, sync_skills


REPOSITORY = Path(__file__).resolve().parents[2]


class ManifestTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repository = Path(temporary.name)
        self.fragments = self.repository / "fragments"
        self.fragments.mkdir()
        self.skills = self.repository / "skills"
        self.skills.mkdir()
        (self.skills / "skills.md").write_text("# SKILLS\n", encoding="utf-8")
        self.manifest = self.repository / "manifest.md"
        self.output = self.repository / "AGENTS.md"

    def write_manifest(self, body="Follow the workflow.\n"):
        self.manifest.write_text("# Repository Agents\n\n" + body, encoding="utf-8")

    def fragment(self, name, body="Body.\n"):
        path = self.fragments / f"{name}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {name}: Details\n\nowner/v1 — Fragment summary.\n\n{body}", encoding="utf-8")
        return path

    def snapshot(self):
        return {path.relative_to(self.repository): (path.read_bytes(), path.stat().st_mtime_ns)
                for path in self.repository.rglob("*") if path.is_file()}

    def test_manifest_without_metadata_compiles_without_skill_registry(self):
        (self.skills / "skills.md").unlink()
        self.write_manifest()
        self.assertEqual(compile_manifest(self.repository), self.output)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "# Repository Agents\n\nFollow the workflow.\n")
        self.assertFalse((self.skills / "manifest").exists())

    def test_metadata_is_removed_from_manifest_and_imported_fragments(self):
        self.write_manifest("owner/v9 — Manifest summary. #tag\n\n+[one](one.md)\n")
        self.fragment("one")
        compile_manifest(self.repository)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "# Repository Agents\n\n## one\n\nBody.\n")

    def test_manifest_imports_resolve_under_fragments_and_share_dependencies(self):
        self.write_manifest("+[one](nested/one)\n+[two](two)\n")
        self.fragment("nested/one", "+[shared](../shared)\n")
        self.fragment("two", "+[shared](shared)\n")
        self.fragment("shared", "```markdown\n+[literal](missing)\n```\n")
        compile_manifest(self.repository)
        content = self.output.read_text(encoding="utf-8")
        self.assertIn("## nested/one", content)
        self.assertIn("## two", content)
        self.assertEqual(content.count("## shared"), 1)
        self.assertIn("```markdown\n+[literal](missing)\n```", content)

    def test_absent_manifest_skips_generation_and_preserves_existing_agents(self):
        self.assertIsNone(compile_manifest(self.repository))
        sync_skills(self.repository)
        check_skills(self.repository)
        self.assertFalse(self.output.exists())
        self.output.write_text("Handwritten instructions.\n", encoding="utf-8")
        before = self.snapshot()
        self.assertIsNone(compile_manifest(self.repository))
        sync_skills(self.repository)
        check_skills(self.repository)
        self.assertEqual(self.snapshot(), before)

    def test_check_reports_missing_or_stale_agents_without_writing(self):
        self.write_manifest("+[one](one)\n")
        self.fragment("one")
        before = self.snapshot()
        with self.assertRaisesRegex(CompileError, "AGENTS.md: missing generated instructions"):
            check_skills(self.repository)
        self.assertEqual(self.snapshot(), before)
        self.assertIn("Compiled AGENTS.md", sync_skills(self.repository))
        self.fragment("one", "Changed instructions.\n")
        before = self.snapshot()
        with self.assertRaisesRegex(CompileError, "AGENTS.md: stale generated instructions"):
            check_skills(self.repository)
        self.assertEqual(self.snapshot(), before)
        sync_skills(self.repository)
        check_skills(self.repository)
        self.assertIn("Changed instructions.", self.output.read_text(encoding="utf-8"))

    def test_manifest_body_edits_are_detected(self):
        self.write_manifest()
        sync_skills(self.repository)
        self.write_manifest("New instructions.\n")
        with self.assertRaisesRegex(CompileError, "AGENTS.md: stale"):
            check_skills(self.repository)
        sync_skills(self.repository)
        self.assertIn("New instructions.", self.output.read_text(encoding="utf-8"))

    def test_unchanged_output_preserves_timestamp_and_crlf(self):
        self.write_manifest()
        compile_manifest(self.repository)
        self.output.write_bytes(self.output.read_bytes().replace(b"\n", b"\r\n"))
        os.utime(self.output, ns=(1_000_000_000, 1_000_000_000))
        before = self.snapshot()
        self.assertEqual(compile_manifest(self.repository), self.output)
        self.assertIn("Unchanged AGENTS.md", sync_skills(self.repository))
        check_skills(self.repository)
        self.assertEqual(self.snapshot(), before)

    def test_source_metadata_changes_do_not_rewrite_agents(self):
        self.write_manifest("owner/v1 — First summary.\n\n+[one](one)\n")
        fragment = self.fragment("one")
        compile_manifest(self.repository)
        original = (self.output.read_bytes(), self.output.stat().st_mtime_ns)
        self.write_manifest("other/v99 — Changed summary.\n\n+[one](one)\n")
        fragment.write_text(fragment.read_text(encoding="utf-8").replace("owner/v1", "other/v99"), encoding="utf-8")
        compile_manifest(self.repository)
        self.assertEqual((self.output.read_bytes(), self.output.stat().st_mtime_ns), original)

    def test_invalid_manifest_preserves_all_outputs_and_prevents_cleanup(self):
        self.write_manifest()
        self.fragment("one")
        (self.skills / "skills.md").write_text("# SKILLS\n\n- one\n", encoding="utf-8")
        sync_skills(self.repository)
        self.fragment("one", "A pending skill update.\n")
        obsolete = self.skills / "obsolete"
        obsolete.mkdir()
        for body, message in (
            ("+[missing](missing)\n", "manifest.md -> missing.md"),
            ("+[outside](../README.md)\n", "outside fragments/"),
            ("+[absolute](" + self.output.as_posix() + ")\n", "relative fragment path"),
            ("+[deep](deep)\n", "heading depth exceeds six"),
            ("+[cycle](cycle)\n", "Circular fragment import"),
        ):
            with self.subTest(message=message):
                self.fragment("deep", "###### Too deep\n")
                self.fragment("cycle", "+[cycle](cycle)\n")
                self.write_manifest(body)
                before = self.snapshot()
                with self.assertRaisesRegex(CompileError, message):
                    sync_skills(self.repository)
                self.assertEqual(self.snapshot(), before)
                self.assertTrue(obsolete.is_dir())

    def test_invalid_skill_prevents_agents_update(self):
        self.write_manifest()
        sync_skills(self.repository)
        original = self.output.read_bytes()
        self.write_manifest("Pending update.\n")
        (self.skills / "skills.md").write_text("# SKILLS\n\n- missing\n", encoding="utf-8")
        with self.assertRaisesRegex(CompileError, "missing.md"):
            sync_skills(self.repository)
        self.assertEqual(self.output.read_bytes(), original)

    def test_atomic_replace_failure_preserves_agents_and_cleans_temporary(self):
        self.write_manifest()
        compile_manifest(self.repository)
        self.write_manifest("Pending update.\n")
        before = self.snapshot()
        with patch("cli.atlas.os.replace", side_effect=OSError("Cannot replace output")):
            with self.assertRaisesRegex(OSError, "Cannot replace"):
                compile_manifest(self.repository)
        self.assertEqual(self.snapshot(), before)

    def test_cli_compile_manifest_and_sync_check_work_from_another_directory(self):
        cli = self.repository / "cli" / "atlas.py"
        cli.parent.mkdir()
        shutil.copyfile(REPOSITORY / "cli" / "atlas.py", cli)

        def run(*arguments):
            return subprocess.run([sys.executable, "-B", str(cli), *arguments],
                                  cwd=self.repository.parent, capture_output=True, text=True)

        skipped = run("compile", "manifest.md")
        self.assertEqual(skipped.returncode, 0, skipped.stderr)
        self.assertIn("Skipped manifest.md", skipped.stdout)
        self.write_manifest("+[one](one)\n")
        self.fragment("one")
        compiled = run("compile", "manifest.md")
        self.assertEqual(compiled.returncode, 0, compiled.stderr)
        self.assertIn("Compiled", compiled.stdout)
        self.assertIn("Unchanged", run("compile", "manifest.md").stdout)
        self.write_manifest("Changed instructions.\n")
        failure = run("check")
        self.assertEqual(failure.returncode, 1)
        self.assertIn("AGENTS.md: stale", failure.stderr)
        self.assertNotIn("Traceback", failure.stderr)
        self.assertEqual(run("sync").returncode, 0)
        self.assertEqual(run("check").returncode, 0)


if __name__ == "__main__":
    unittest.main()
