"""Registry membership and synchronization/verification of both generated outputs."""

from datetime import date
import os
import subprocess
import unittest
from unittest.mock import patch

from cli.atlas import CompileError, check_skills, compile_manifest, sync_skills
from cli.tests import helpers


class SyncAndCheckTests(helpers.RepositoryTestCase):
    def setUp(self):
        super().setUp()
        self.skills.mkdir()

    def test_sync_adds_and_removes_skills_but_keeps_registry_and_fragments(self):
        self.registry("one")
        one = self.write_fragment("one")
        self.write_fragment("two")
        self.assertIn("Compiled skills/one/SKILL.md", sync_skills(self.repository))
        self.registry("two")
        registry = (self.skills / "skills.md").read_bytes()
        messages = sync_skills(self.repository)
        self.assertIn("Removed skills/one", messages)
        self.assertFalse((self.skills / "one").exists())
        self.assertTrue((self.skills / "two" / "SKILL.md").is_file())
        self.assertTrue(one.is_file())
        self.assertEqual((self.skills / "skills.md").read_bytes(), registry)
        check_skills(self.repository)

    def test_empty_registry_removes_all_skill_folders(self):
        self.registry("one")
        self.write_fragment("one")
        sync_skills(self.repository)
        self.registry()
        sync_skills(self.repository)
        self.assertEqual(list(self.skills.iterdir()), [self.skills / "skills.md"])
        check_skills(self.repository)

    def test_sync_and_check_preserve_unchanged_files_across_months(self):
        self.registry("one")
        self.write_fragment("one")
        sync_skills(self.repository)
        path = self.skills / "one" / "SKILL.md"
        os.utime(path, ns=(1_000_000_000, 1_000_000_000))
        before = self.snapshot()
        self.calendar.today.return_value = date(2027, 1, 1)
        self.assertEqual(sync_skills(self.repository), ["Unchanged skills/one/SKILL.md"])
        with patch("cli.atlas._write_output") as write, patch("cli.atlas.shutil.rmtree") as remove:
            check_skills(self.repository)
            write.assert_not_called()
            remove.assert_not_called()
        self.assertEqual(self.snapshot(), before)

    def test_transitive_edits_update_only_dependent_versions(self):
        self.registry("one", "two")
        self.write_fragment("one", "+[shared](shared)")
        self.write_fragment("two")
        self.write_fragment("shared", "Original.")
        sync_skills(self.repository)
        independent = (self.skills / "two" / "SKILL.md").read_bytes()
        self.write_fragment("shared", "Changed.")
        with self.assertRaisesRegex(CompileError, "skills/one/SKILL.md: stale"):
            check_skills(self.repository)
        sync_skills(self.repository)
        changed = (self.skills / "one" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn('  version: "2026.12.1"', changed)
        self.assertIn("Changed.", changed)
        self.assertEqual((self.skills / "two" / "SKILL.md").read_bytes(), independent)

    def test_check_reports_all_mismatches_and_never_writes(self):
        self.registry("one", "two")
        self.write_fragment("one")
        self.write_fragment("two")
        sync_skills(self.repository)
        self.write_fragment("one", "Changed.")
        (self.skills / "two" / "SKILL.md").unlink()
        extra = self.skills / "unlisted"
        extra.mkdir()
        (extra / "asset.txt").write_text("Remove entire folder on sync.")
        before = self.snapshot()
        with patch("cli.atlas._write_output") as write, patch("cli.atlas.shutil.rmtree") as remove:
            with self.assertRaises(CompileError) as caught:
                check_skills(self.repository)
            write.assert_not_called()
            remove.assert_not_called()
        for expected in ("skills/one/SKILL.md: stale", "skills/two/SKILL.md: missing", "skills/unlisted: unlisted", "atlas.py sync"):
            self.assertIn(expected, str(caught.exception))
        self.assertEqual(self.snapshot(), before)
        sync_skills(self.repository)
        check_skills(self.repository)
        self.assertFalse(extra.exists())

    def test_invalid_source_prevents_all_writes_and_cleanup(self):
        self.registry("one", "two")
        self.write_fragment("one")
        self.write_fragment("two")
        sync_skills(self.repository)
        self.write_fragment("one", "Changed.")
        self.write_fragment("two", "+[missing](missing)")
        (self.skills / "obsolete").mkdir()
        before = self.snapshot()
        with self.assertRaisesRegex(CompileError, "missing.md"):
            sync_skills(self.repository)
        self.assertEqual(self.snapshot(), before)
        self.assertTrue((self.skills / "obsolete").is_dir())

    def test_missing_sources_are_reported_together(self):
        self.registry("missing-one", "missing-two")
        for operation in (check_skills, sync_skills):
            with self.subTest(operation=operation.__name__), self.assertRaises(CompileError) as caught:
                operation(self.repository)
            self.assertIn("missing-one.md", str(caught.exception))
            self.assertIn("missing-two.md", str(caught.exception))

    def test_registry_rejects_invalid_entries_and_duplicates(self):
        path = self.registry()
        for entry in ("Uppercase", "one.md", "../outside", "nested/one", "a--b", "x" * 65, "", "one\n- one"):
            with self.subTest(entry=entry):
                path.write_text(f"# SKILLS\n\n- {entry}\n", encoding="utf-8")
                with self.assertRaisesRegex(CompileError, "skills.md:"):
                    sync_skills(self.repository)
        for malformed in ("* one", "+ one", "1. one", "-one", "- one\nunexpected text"):
            with self.subTest(malformed=malformed):
                path.write_text(f"# SKILLS\n\n{malformed}\n", encoding="utf-8")
                with self.assertRaisesRegex(CompileError, "skills.md:"):
                    sync_skills(self.repository)

    def test_missing_or_invalid_registry_is_not_treated_as_an_empty_list(self):
        obsolete = self.skills / "obsolete"
        obsolete.mkdir()
        with self.assertRaises(FileNotFoundError):
            sync_skills(self.repository)
        for text in ("", "# WRONG\n\n- one\n"):
            (self.skills / "skills.md").write_text(text, encoding="utf-8")
            with self.assertRaisesRegex(CompileError, "must start with # SKILLS"):
                sync_skills(self.repository)
        self.assertTrue(obsolete.is_dir())

    def test_invalid_or_missing_calver_is_rejected_and_repaired(self):
        self.registry("one")
        self.write_fragment("one")
        sync_skills(self.repository)
        path = self.skills / "one" / "SKILL.md"
        original = path.read_text(encoding="utf-8")
        for replacement in ('  version: "invalid"\n', '  version: "2026.13.0"\n', ""):
            with self.subTest(replacement=replacement):
                path.write_text(original.replace('  version: "2026.12.0"\n', replacement), encoding="utf-8")
                with self.assertRaisesRegex(CompileError, "invalid version"):
                    check_skills(self.repository)
                sync_skills(self.repository)
                check_skills(self.repository)
                self.assertEqual(path.read_text(encoding="utf-8"), original)

    def test_valid_existing_version_and_crlf_do_not_become_stale(self):
        self.registry("one")
        self.write_fragment("one")
        sync_skills(self.repository)
        path = self.skills / "one" / "SKILL.md"
        content = path.read_bytes().replace(b"2026.12.0", b"2025.01.12").replace(b"\n", b"\r\n")
        path.write_bytes(content)
        before = self.snapshot()
        check_skills(self.repository)
        sync_skills(self.repository)
        self.assertEqual(self.snapshot(), before)

    def test_unexpected_root_file_is_reported_without_deleting_it(self):
        self.registry()
        path = self.skills / "SKILL.md"
        path.write_text("Misplaced skill.")
        for operation in (check_skills, sync_skills):
            with self.subTest(operation=operation.__name__), self.assertRaisesRegex(CompileError, "unexpected file"):
                operation(self.repository)
        self.assertEqual(path.read_text(), "Misplaced skill.")

    def test_symlinked_unlisted_directory_cannot_delete_external_content(self):
        self.registry()
        external = self.repository.parent / "external"
        external.mkdir()
        sentinel = external / "sentinel"
        sentinel.write_text("Keep.")
        self.symlink(self.skills / "obsolete", external)
        for operation in (check_skills, sync_skills):
            with self.subTest(operation=operation.__name__), self.assertRaisesRegex(CompileError, "links and junctions"):
                operation(self.repository)
        self.assertEqual(sentinel.read_text(), "Keep.")

    def test_nested_link_is_rejected_before_removing_obsolete_folder(self):
        self.registry()
        obsolete = self.skills / "obsolete"
        obsolete.mkdir()
        self.symlink(obsolete / "linked", self.repository / "fragments")
        with self.assertRaisesRegex(CompileError, "links and junctions"):
            sync_skills(self.repository)
        self.assertTrue(obsolete.is_dir())

    def test_symlinked_skills_root_is_rejected(self):
        self.skills.rmdir()
        self.symlink(self.skills, self.repository / "fragments")
        with self.assertRaisesRegex(CompileError, "links and junctions"):
            sync_skills(self.repository)

    def symlink(self, link, target, *, directory=True):
        try:
            link.symlink_to(target, target_is_directory=directory)
        except OSError as error:
            if os.name != "nt" or not directory:
                self.skipTest(f"Symlinks unavailable: {error}")
            # Directory junctions exercise Windows reparse-point protection
            # without requiring the symlink creation privilege.
            result = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                 "New-Item -ItemType Junction -Path $env:ATLAS_TEST_LINK -Target $env:ATLAS_TEST_TARGET -ErrorAction Stop | Out-Null"],
                env={**os.environ, "ATLAS_TEST_LINK": str(link), "ATLAS_TEST_TARGET": str(target)},
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_absent_manifest_skips_generation_and_preserves_existing_agents(self):
        self.registry()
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
        self.registry()
        self.write_manifest("+[one](one)\n")
        self.write_fragment("one")
        before = self.snapshot()
        with self.assertRaisesRegex(CompileError, "AGENTS.md: missing generated instructions"):
            check_skills(self.repository)
        self.assertEqual(self.snapshot(), before)
        self.assertIn("Compiled AGENTS.md", sync_skills(self.repository))
        self.write_fragment("one", "Changed instructions.\n")
        before = self.snapshot()
        with self.assertRaisesRegex(CompileError, "AGENTS.md: stale generated instructions"):
            check_skills(self.repository)
        self.assertEqual(self.snapshot(), before)
        sync_skills(self.repository)
        check_skills(self.repository)
        self.assertIn("Changed instructions.", self.output.read_text(encoding="utf-8"))

    def test_manifest_body_edits_are_detected(self):
        self.registry()
        self.write_manifest()
        sync_skills(self.repository)
        self.write_manifest("New instructions.\n")
        with self.assertRaisesRegex(CompileError, "AGENTS.md: stale"):
            check_skills(self.repository)
        sync_skills(self.repository)
        self.assertIn("New instructions.", self.output.read_text(encoding="utf-8"))

    def test_unchanged_output_preserves_timestamp_and_crlf(self):
        self.registry()
        self.write_manifest()
        compile_manifest(self.repository)
        self.output.write_bytes(self.output.read_bytes().replace(b"\n", b"\r\n"))
        os.utime(self.output, ns=(1_000_000_000, 1_000_000_000))
        before = self.snapshot()
        self.assertEqual(compile_manifest(self.repository), self.output)
        self.assertIn("Unchanged AGENTS.md", sync_skills(self.repository))
        check_skills(self.repository)
        self.assertEqual(self.snapshot(), before)

    def test_invalid_manifest_preserves_all_outputs_and_prevents_cleanup(self):
        self.registry()
        self.write_manifest()
        self.write_fragment("one")
        (self.skills / "skills.md").write_text("# SKILLS\n\n- one\n", encoding="utf-8")
        sync_skills(self.repository)
        self.write_fragment("one", "A pending skill update.\n")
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
                self.write_fragment("deep", "###### Too deep\n")
                self.write_fragment("cycle", "+[cycle](cycle)\n")
                self.write_manifest(body)
                before = self.snapshot()
                with self.assertRaisesRegex(CompileError, message):
                    sync_skills(self.repository)
                self.assertEqual(self.snapshot(), before)
                self.assertTrue(obsolete.is_dir())

    def test_invalid_skill_prevents_agents_update(self):
        self.registry()
        self.write_manifest()
        sync_skills(self.repository)
        original = self.output.read_bytes()
        self.write_manifest("Pending update.\n")
        (self.skills / "skills.md").write_text("# SKILLS\n\n- missing\n", encoding="utf-8")
        with self.assertRaisesRegex(CompileError, "missing.md"):
            sync_skills(self.repository)
        self.assertEqual(self.output.read_bytes(), original)


    def test_layer_junction_is_rejected_by_sync_and_direct_compile(self):
        self.registry()
        external = self.repository.parent / "external-layer"
        external.mkdir()
        manifest = external / "manifest.md"
        manifest.write_text("# External instructions\n", encoding="utf-8")
        layers = self.repository / "layers"
        layers.mkdir()
        self.symlink(layers / "linked", external)
        for operation in (sync_skills, check_skills):
            with self.subTest(operation=operation.__name__), self.assertRaisesRegex(CompileError, "links and junctions"):
                operation(self.repository)
        with self.assertRaisesRegex(CompileError, "links and junctions"):
            compile_manifest(self.repository, "layers/linked/manifest.md")
        self.assertFalse((external / "AGENTS.md").exists())

    def test_layer_output_junction_blocks_sync(self):
        self.registry()
        layer = self.repository / "layers" / "scope"
        layer.mkdir(parents=True)
        (layer / "manifest.md").write_text("# Scope\n", encoding="utf-8")
        self.symlink(layer / "AGENTS.md", self.fragments)
        with self.assertRaisesRegex(CompileError, "links and junctions"):
            sync_skills(self.repository)


if __name__ == "__main__":
    unittest.main()
