"""Manifest-specific plain Markdown output and direct compilation behavior."""

import unittest
from unittest.mock import patch

from cli.atlas import compile_manifest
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


if __name__ == "__main__":
    unittest.main()
