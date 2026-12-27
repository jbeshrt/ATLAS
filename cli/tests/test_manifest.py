"""Manifest-specific plain Markdown output and direct compilation behavior."""

import unittest
from unittest.mock import patch

from cli.atlas import CompileError, check_skills, compile_manifest, sync_skills
from cli.tests import helpers


class ManifestCompilationTests(helpers.RepositoryTestCase):
    def test_manifest_without_metadata_compiles_without_skill_registry(self):
        self.write_manifest()
        self.assertEqual(compile_manifest(self.repository), self.output)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "# Repository Agents\n\nFollow the workflow.\n")
        self.assertFalse((self.skills / "manifest").exists())

    def test_metadata_is_removed_from_manifest_and_imported_fragments(self):
        self.write_manifest("owner/v9 — Manifest summary. #tag\n\n+[one](one.md)\n")
        self.write_fragment("one")
        compile_manifest(self.repository)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "# Repository Agents\n\n## one\n\nBody.\n")

    def test_manifest_imports_resolve_under_fragments_and_share_dependencies(self):
        self.write_manifest("+[one](nested/one)\n+[two](two)\n")
        self.write_fragment("nested/one", "+[shared](../shared)\n")
        self.write_fragment("two", "+[shared](shared)\n")
        self.write_fragment("shared", "```markdown\n+[literal](missing)\n```\n")
        compile_manifest(self.repository)
        content = self.output.read_text(encoding="utf-8")
        self.assertIn("## nested/one", content)
        self.assertIn("## two", content)
        self.assertEqual(content.count("## shared"), 1)
        self.assertIn("```markdown\n+[literal](missing)\n```", content)

    def test_source_metadata_changes_do_not_rewrite_agents(self):
        self.write_manifest("owner/v1 — First summary.\n\n+[one](one)\n")
        fragment = self.write_fragment("one")
        compile_manifest(self.repository)
        original = (self.output.read_bytes(), self.output.stat().st_mtime_ns)
        self.write_manifest("other/v99 — Changed summary.\n\n+[one](one)\n")
        fragment.write_text(fragment.read_text(encoding="utf-8").replace("owner/v1", "other/v99"), encoding="utf-8")
        compile_manifest(self.repository)
        self.assertEqual((self.output.read_bytes(), self.output.stat().st_mtime_ns), original)

    def test_atomic_replace_failure_preserves_agents_and_cleans_temporary(self):
        self.write_manifest()
        compile_manifest(self.repository)
        self.write_manifest("Pending update.\n")
        before = self.snapshot()
        with patch("cli.atlas.os.replace", side_effect=OSError("Cannot replace output")):
            with self.assertRaisesRegex(OSError, "Cannot replace"):
                compile_manifest(self.repository)
        self.assertEqual(self.snapshot(), before)


class LayerManifestTests(helpers.RepositoryTestCase):
    def layer(self, name="1-req/1-scope", body="Scope instructions.\n"):
        path = self.repository / "layers" / name / "manifest.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# Scope: Details\n\nowner/v1 — Summary.\n\n" + body, encoding="utf-8")
        return path

    def test_direct_compile_uses_sibling_output_and_fragment_root(self):
        manifest = self.layer(body="+[one](nested/one)\n")
        self.write_fragment("nested/one", "+[shared](../shared)\n")
        self.write_fragment("shared")
        output = manifest.with_name("AGENTS.md")
        for target in (manifest, manifest.relative_to(self.repository)):
            self.assertEqual(compile_manifest(self.repository, target), output)
        content = output.read_text(encoding="utf-8")
        self.assertTrue(content.startswith("# Scope\n"))
        self.assertIn("## nested/one", content)
        self.assertIn("### shared", content)
        self.assertNotIn("owner/v1", content)
        self.assertFalse(self.output.exists())
        before = self.snapshot()
        compile_manifest(self.repository, manifest)
        self.assertEqual(self.snapshot(), before)

    def test_sync_discovers_every_layer_without_root_manifest(self):
        self.registry()
        manifests = [self.layer("", "Parent.\n"), self.layer(), self.layer("2-design")]
        for manifest in manifests:
            label = manifest.with_name("AGENTS.md").relative_to(self.repository).as_posix()
            with self.assertRaisesRegex(CompileError, label + ": missing"):
                check_skills(self.repository)
        sync_skills(self.repository)
        check_skills(self.repository)
        before = self.snapshot()
        sync_skills(self.repository)
        check_skills(self.repository)
        self.assertEqual(self.snapshot(), before)
        manifests[1].write_text("# Revised Scope\n", encoding="utf-8")
        before = self.snapshot()
        with self.assertRaisesRegex(CompileError, "layers/1-req/1-scope/AGENTS.md: stale"):
            check_skills(self.repository)
        self.assertEqual(self.snapshot(), before)
        sync_skills(self.repository)
        check_skills(self.repository)
        self.assertEqual(manifests[1].with_name("AGENTS.md").read_text(), "# Revised Scope\n")

    def test_invalid_layer_blocks_root_and_skill_changes_and_cleanup(self):
        self.registry("one")
        self.write_fragment("one")
        self.write_manifest()
        self.layer()
        broken = self.layer("2-design", "+[missing](missing)\n")
        obsolete = self.skills / "obsolete"
        obsolete.mkdir()
        before = self.snapshot()
        with self.assertRaisesRegex(CompileError, "layers/2-design/AGENTS.md"):
            sync_skills(self.repository)
        self.assertEqual(self.snapshot(), before)
        broken.write_text("# Repaired\n", encoding="utf-8")
        sync_skills(self.repository)
        check_skills(self.repository)
        self.assertFalse(obsolete.exists())
        self.assertTrue(self.output.is_file())

    def test_compile_rejects_paths_outside_manifest_locations(self):
        for target in ("../manifest.md", "other/manifest.md", "layers/../../manifest.md", "layers/one.md"):
            with self.subTest(target=target), self.assertRaises(CompileError):
                compile_manifest(self.repository, target)

    def test_missing_layer_preserves_existing_instructions(self):
        manifest = self.layer()
        output = compile_manifest(self.repository, manifest)
        manifest.unlink()
        self.registry()
        before = self.snapshot()
        self.assertIsNone(compile_manifest(self.repository, manifest))
        sync_skills(self.repository)
        check_skills(self.repository)
        self.assertTrue(output.exists())
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
