"""Shared fragment expansion rules, exercised through both output types."""

import unittest

from cli.atlas import CompileError, compile_manifest, compile_skill
from cli.tests import helpers


class FragmentCases:
    def test_recursive_imports_resolve_relative_paths_and_optional_extension(self):
        self.fragment("root.md", "# Root\n+[one](nested/one)\n")
        self.fragment("nested/one.md", "# One\n## Details\n+[two](../two.md)\n")
        self.fragment("two.md", "# Two\nBody.\n")
        self.assertEqual(self.body(self.compile()), "# Root\n\n## One\n### Details\n\n### Two\nBody.\n")

    def test_shared_fragment_is_promoted_after_its_importers(self):
        self.fragment("root.md", "# Root\n+[a](a)\n+[b](b)\nClosing text.\n")
        self.fragment("a.md", "# A\n+[n](n)\n")
        self.fragment("b.md", "# B\n+[n](n.md)\n")
        self.fragment("n.md", "# N\n+[leaf](leaf)\n")
        self.fragment("leaf.md", "# Leaf\n")
        self.assertEqual(
            self.body(self.compile()),
            "# Root\n\n## A\n\n## B\n\nClosing text.\n\n## N\n\n### Leaf\n",
        )

    def test_shared_fragment_stays_below_nearest_common_container(self):
        self.fragment("root.md", "# Root\n+[section](section)\n")
        self.fragment("section.md", "# Section\n+[a](a)\n+[b](b)\n")
        self.fragment("a.md", "# A\n+[n](n)\n")
        self.fragment("b.md", "# B\n+[n](n)\n")
        self.fragment("n.md", "# N\n")
        self.assertEqual(self.body(self.compile()), "# Root\n\n## Section\n\n### A\n\n### B\n\n### N\n")

    def test_promoted_importers_precede_their_shared_dependencies(self):
        self.fragment("root.md", "# Root\n+[a](a)\n+[b](b)\n")
        self.fragment("a.md", "# A\n+[n](n)\n+[x](x)\n")
        self.fragment("b.md", "# B\n+[x](x)\n")
        self.fragment("x.md", "# X\n+[n](n)\n")
        self.fragment("n.md", "# N\n")
        self.assertEqual(self.body(self.compile()), "# Root\n\n## A\n\n## B\n\n## X\n\n## N\n")

    def test_explicit_parent_slot_wins_and_repeated_imports_are_omitted(self):
        self.fragment("root.md", "# Root\n+[n](n)\nBefore A.\n+[a](a)\n+[again](./n.md)\nAfter A.\n")
        self.fragment("a.md", "# A\n+[n](n)\n")
        self.fragment("n.md", "# N\n")
        self.assertEqual(self.body(self.compile()), "# Root\n\n## N\n\nBefore A.\n\n## A\n\nAfter A.\n")

    def test_blank_lines_separate_adjacent_imports_without_accumulating(self):
        self.fragment("root.md", "# Root\nText.\n+[a](a)\n+[b](b)\n+[duplicate](a.md)\n\nTail.\n")
        self.fragment("a.md", "# A\nBody A.\n")
        self.fragment("b.md", "# B\nBody B.\n")
        body = self.body(self.compile())
        self.assertEqual(body, "# Root\nText.\n\n## A\nBody A.\n\n## B\nBody B.\n\nTail.\n")

    def test_fenced_and_indented_examples_and_ordinary_links_are_preserved(self):
        examples = (
            '[ordinary](missing.md)\n'
            '~~~markdown\n# Keep: verbatim\n+[example](missing)\n\n\n~~~\n'
            '````markdown\n```\n+[example](missing)\n# Still code\n````\n'
            '- ```markdown\n  +[example](missing)\n  ```\n'
            '    +[indented](missing)\n    # Indented heading\n'
            'Inline +[example](missing) stays.\n'
        )
        self.fragment("root.md", "# Root\n+[child](child)\n")
        self.fragment("child.md", "# Child\n" + examples)
        self.assertEqual(self.body(self.compile()), "# Root\n\n## Child\n" + examples)

    def test_failures_preserve_existing_output_and_report_source_chains(self):
        self.fragment("root.md", "# Root\n+[a](a)\n")
        a = self.fragment("a.md", "# A\nOriginal body.\n")
        self.fragment("b.md", "# B\n+[a](a)\n")
        self.compile()
        destination = self.destination
        original = destination.read_bytes()
        original_entries = set(destination.parent.iterdir())
        for broken, message in (
            ("# A\n+[missing](missing)\n", f"{self.root_label} -> a.md -> missing.md"),
            ("# A\n+[cycle](b)\n", f"{self.root_label} -> a.md -> b.md -> a.md"),
            ("# A\n+[outside](../outside)\n", "outside fragments/"),
            ("# A\n###### Too deep\n", "a.md:2: heading depth exceeds six"),
        ):
            with self.subTest(message=message):
                a.write_text(broken, encoding="utf-8")
                with self.assertRaises(CompileError) as caught:
                    self.compile()
                self.assertIn(message, str(caught.exception))
                self.assertEqual(destination.read_bytes(), original)
        self.assertEqual(set(destination.parent.iterdir()), original_entries)


class SkillFragmentTests(FragmentCases, helpers.RepositoryTestCase):
    root_label = "root.md"
    body = staticmethod(helpers.skill_body)

    def compile(self, root="root"):
        self.destination = compile_skill(self.repository, root)
        return self.destination.read_text(encoding="utf-8")


class ManifestFragmentTests(FragmentCases, helpers.RepositoryTestCase):
    root_label = "manifest.md"

    @staticmethod
    def body(content):
        return content

    def compile(self, root="root"):
        self.manifest.write_bytes((self.fragments / f"{root}.md").read_bytes())
        self.destination = compile_manifest(self.repository)
        return self.destination.read_text(encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
