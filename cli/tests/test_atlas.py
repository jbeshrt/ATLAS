"""Behavioral tests for fragment compilation; all output stays in temp directories."""

import json
from datetime import date
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from cli.atlas import CompileError, compile_skill


REPOSITORY = Path(__file__).resolve().parents[2]


class CompilerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.repository = Path(self.temporary.name)
        (self.repository / "fragments").mkdir()
        calendar = patch("cli.atlas.date")
        self.calendar = calendar.start()
        self.addCleanup(calendar.stop)
        self.calendar.today.return_value = date(2026, 12, 11)

    def fragment(self, name, content, *, description="Compile a test workflow."):
        if description is not None:
            title, _, body = content.partition("\n")
            content = f"{title}\nfixture/v1 — {description}\n\n{body}"
        path = self.repository / "fragments" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def compile(self, root="root"):
        return compile_skill(self.repository, root).read_text(encoding="utf-8")

    @staticmethod
    def body(result):
        return result.split("\n---\n\n", 1)[1]

    @staticmethod
    def version(result):
        line = next(line for line in result.splitlines() if line.startswith("  version: "))
        return json.loads(line.removeprefix("  version: "))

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

    def test_metadata_and_title_cleanup_apply_to_root_and_imports(self):
        self.fragment("root.md", '# Root: Extra\n\nauthor/v1.2 — Use "quoted" workflows\nacross two lines.\n\nRoot body.\n+[child](child)\n', description=None)
        self.fragment("child.md", "# Child: Extra\n\nother/v9 — Remove this summary.\n\n## Section: Keep this\nChild body.\n", description=None)
        result = self.compile()
        description = next(line.removeprefix("description: ") for line in result.splitlines() if line.startswith("description: "))
        self.assertEqual(json.loads(description), 'Use "quoted" workflows across two lines.')
        self.assertIn('  author: "author"\n  version: "2026.12.0"\n', result)
        self.assertEqual(self.body(result), "# Root\n\nRoot body.\n\n## Child\n\n### Section: Keep this\nChild body.\n")
        self.assertNotIn("Remove this summary", result)

    def test_source_metadata_preserves_author_and_yaml_escaping(self):
        self.fragment("source.md", '# Source\n\nowner/v2 — Use paths like C:\\repo: "safely".\n\nBody.\n', description=None)
        result = self.compile("source")
        self.assertTrue(result.startswith('---\nname: "source"\n'))
        self.assertIn('  author: "owner"', result)
        self.assertEqual(self.version(result), "2026.12.0")
        description = next(line.removeprefix("description: ") for line in result.splitlines() if line.startswith("description: "))
        self.assertEqual(json.loads(description), 'Use paths like C:\\repo: "safely".')
        self.assertTrue((self.repository / "skills" / "source" / "SKILL.md").is_file())

    def test_missing_or_empty_root_metadata_is_rejected(self):
        for content in ("# Root\nBody.\n", "# Root\n\nowner/v1 — #git\n\nBody.\n"):
            with self.subTest(content=content):
                self.fragment("root.md", content, description=None)
                with self.assertRaisesRegex(CompileError, "metadata paragraph"):
                    self.compile()
                self.assertFalse((self.repository / "skills").exists())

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
        destination = compile_skill(self.repository, "root")
        original = destination.read_bytes()
        for broken, message in (
            ("# A\n+[missing](missing)\n", "root.md -> a.md -> missing.md"),
            ("# A\n+[cycle](root)\n", "root.md -> a.md -> root.md"),
            ("# A\n+[outside](../outside)\n", "outside fragments/"),
            ("# A\n###### Too deep\n", "a.md:2: heading depth exceeds six"),
        ):
            with self.subTest(message=message):
                a.write_text(broken, encoding="utf-8")
                with self.assertRaises(CompileError) as caught:
                    self.compile()
                self.assertIn(message, str(caught.exception))
                self.assertEqual(destination.read_bytes(), original)
        self.assertEqual(list(destination.parent.iterdir()), [destination])

    def test_invalid_names_and_descriptions_do_not_create_output(self):
        for name in ("Uppercase", "a--b", "-start", "end-", "a" * 65, "name_with_underscore"):
            self.fragment(f"{name}.md", "# Root\n")
            with self.subTest(name=name), self.assertRaisesRegex(CompileError, "Skill name"):
                self.compile(f"{name}.md")
        for description in ("x" * 1025, "Use <placeholder>", "[TODO: unfinished]"):
            self.fragment("root.md", "# Root\n", description=description)
            with self.subTest(description=description[:30]), self.assertRaisesRegex(CompileError, "Description"):
                self.compile()
        self.assertFalse((self.repository / "skills").exists())

    def test_invalid_root_paths_fail_with_a_readable_error(self):
        for target in ("", ".", "..", "../outside", str(self.repository / "outside.md")):
            with self.subTest(target=target), self.assertRaises(CompileError):
                self.compile(target)
        self.assertFalse((self.repository / "skills").exists())

    def test_atomic_replace_failure_preserves_existing_output_and_cleans_temporary(self):
        self.fragment("root.md", "# Root\nBody.\n")
        destination = compile_skill(self.repository, "root")
        original = destination.read_bytes()
        self.fragment("root.md", "# Root\nChanged body.\n")
        with patch("cli.atlas.os.replace", side_effect=OSError("Cannot replace output")):
            with self.assertRaisesRegex(OSError, "Cannot replace"):
                self.compile()
        self.assertEqual(destination.read_bytes(), original)
        self.assertEqual(list(destination.parent.iterdir()), [destination])
        self.assertEqual(self.version(self.compile()), "2026.12.1")

    def test_actual_workflow_is_deterministic_and_sources_are_unchanged(self):
        shutil.copytree(REPOSITORY / "fragments", self.repository / "fragments", dirs_exist_ok=True)
        before = {path: path.read_bytes() for path in (self.repository / "fragments").glob("*.md")}
        destination = compile_skill(self.repository, "github-delta-workflow")
        first = destination.read_bytes()
        compile_skill(self.repository, "github-delta-workflow")
        self.assertEqual(first, destination.read_bytes())
        self.assertNotIn(b"\r", first)
        body = self.body(first.decode("utf-8"))
        titles = [line for line in body.splitlines() if line.startswith("## ")]
        self.assertEqual(titles, ["## Intermediate Commits", "## Commit Conventions", "## Git Principles", "## Change Types", "## Versioning"])
        self.assertNotIn("+[", body)
        for fragment in sorted(before):
            with self.subTest(fragment=fragment.name):
                output = compile_skill(self.repository, fragment.name)
                description_line = next(
                    line.removeprefix("description: ")
                    for line in output.read_text(encoding="utf-8").splitlines()
                    if line.startswith("description: ")
                )
                description = json.loads(description_line)
                self.assertNotIn("<", description)
                self.assertNotIn(">", description)
        self.assertEqual(before, {path: path.read_bytes() for path in before})

    def test_cli_works_from_another_directory_and_reports_errors_without_traceback(self):
        cli = self.repository / "cli" / "atlas.py"
        cli.parent.mkdir()
        shutil.copyfile(REPOSITORY / "cli" / "atlas.py", cli)
        self.fragment("root.md", "# Root\n\nowner/v1 — Run the test workflow.\n\nBody.\n", description=None)
        result = subprocess.run([sys.executable, str(cli), "compile", "root"], cwd=cli.parent, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("Compiled "))
        destination = self.repository / "skills" / "root" / "SKILL.md"
        self.assertTrue(destination.is_file())
        before = destination.stat().st_mtime_ns
        repeated = subprocess.run([sys.executable, str(cli), "compile", "root"], cwd=cli.parent, capture_output=True, text=True)
        self.assertEqual(repeated.returncode, 0, repeated.stderr)
        self.assertTrue(repeated.stdout.startswith("Unchanged "))
        self.assertEqual(destination.stat().st_mtime_ns, before)
        failure = subprocess.run([sys.executable, str(cli), "compile", "missing"], cwd=cli.parent, capture_output=True, text=True)
        self.assertEqual(failure.returncode, 1)
        self.assertIn("missing.md", failure.stderr)
        self.assertNotIn("Traceback", failure.stderr)

    def test_trailing_root_tags_are_deduplicated_and_removed_from_description(self):
        self.fragment("root.md", "# Root\nBody.\n", description="Use the workflow. #git #github #git #version-control")
        result = self.compile()
        self.assertIn('description: "Use the workflow."\n', result)
        self.assertIn('  tags: "git github version-control"\n', result)
        self.assertNotIn("#git", self.body(result))

    def test_wrapped_unicode_tags_are_supported_and_child_tags_stay_local(self):
        self.fragment("root.md", "# Root\n\nauthor/v2 — Use the workflow. #git\n#نسخه #version-control\n\n+[child](child)\n", description=None)
        self.fragment("child.md", "# Child\nBody.\n", description="Child summary. #child-only")
        result = self.compile()
        self.assertIn('  tags: "git نسخه version-control"\n', result)
        self.assertNotIn("child-only", result)

    def test_inline_hashtags_and_numeric_issue_references_are_not_tags(self):
        for description in ("Use #git in prose.", "Use issue #123", "Use issue #123 #git"):
            with self.subTest(description=description):
                self.fragment("root.md", "# Root\n", description=description)
                result = self.compile()
                if description.endswith(" #git"):
                    self.assertIn('description: "Use issue #123"\n', result)
                    self.assertIn('  tags: "git"\n', result)
                else:
                    self.assertIn(f'description: {json.dumps(description)}\n', result)
                    self.assertNotIn("  tags:", result)

    def test_summary_code_placeholders_are_compatible_without_changing_body_or_source(self):
        source = self.fragment(
            "root.md", "# Root\nFormat: `<type>[scope]: <description>`.\n",
            description="Write `<type>[scope]: <description>` messages. #git",
        )
        original = source.read_bytes()
        result = self.compile()
        self.assertIn('description: "Write `type[scope]: description` messages."\n', result)
        self.assertIn("Format: `<type>[scope]: <description>`.", self.body(result))
        self.assertEqual(source.read_bytes(), original)

    def test_cli_rejects_removed_metadata_overrides(self):
        cli = self.repository / "cli" / "atlas.py"
        cli.parent.mkdir()
        shutil.copyfile(REPOSITORY / "cli" / "atlas.py", cli)
        self.fragment("root.md", "# Root\nBody.\n")
        for flag in ("--name", "--description"):
            with self.subTest(flag=flag):
                result = subprocess.run(
                    [sys.executable, str(cli), "compile", "root", flag, "override"],
                    cwd=cli.parent, capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn("unrecognized arguments", result.stderr)
        self.assertFalse((self.repository / "skills").exists())

    def test_unchanged_build_preserves_bytes_and_timestamp_across_months(self):
        self.fragment("root.md", "# Root\nBody.\n")
        destination = compile_skill(self.repository, "root")
        original = destination.read_bytes()
        os.utime(destination, ns=(1_000_000_000, 1_000_000_000))
        modified = destination.stat().st_mtime_ns
        self.calendar.today.return_value = date(2027, 1, 1)
        with patch("cli.atlas.os.replace") as replace:
            self.assertEqual(compile_skill(self.repository, "root"), destination)
            replace.assert_not_called()
        self.assertEqual(destination.read_bytes(), original)
        self.assertEqual(destination.stat().st_mtime_ns, modified)

    def test_root_body_and_metadata_changes_increment_patch(self):
        for expected, body, description in (
            ("2026.12.0", "Original body.", "Original description."),
            ("2026.12.1", "Changed body.", "Original description."),
            ("2026.12.2", "Changed body.", "Changed description."),
            ("2026.12.3", "Changed body.", "Changed description. #git"),
        ):
            with self.subTest(version=expected):
                self.fragment("root.md", f"# Root\n{body}\n", description=description)
                self.assertEqual(self.version(self.compile()), expected)
                self.assertEqual(self.version(self.compile()), expected)

    def test_transitive_fragment_changes_update_only_dependent_skills(self):
        self.fragment("root.md", "# Root\n+[one](one)\n")
        self.fragment("one.md", "# One\n+[leaf](leaf)\n")
        self.fragment("leaf.md", "# Leaf\nOriginal body.\n")
        self.fragment("unrelated.md", "# Unrelated\nIndependent body.\n")
        self.assertEqual(self.version(self.compile()), "2026.12.0")
        self.assertEqual(self.version(self.compile("unrelated")), "2026.12.0")
        self.fragment("leaf.md", "# Leaf\nChanged body.\n")
        changed = self.compile()
        self.assertIn("Changed body.", self.body(changed))
        self.assertEqual(self.version(changed), "2026.12.1")
        self.assertEqual(self.version(self.compile("unrelated")), "2026.12.0")

    def test_changed_build_resets_patch_in_new_month_and_year(self):
        self.fragment("root.md", "# Root\nOriginal body.\n")
        self.assertEqual(self.version(self.compile()), "2026.12.0")
        self.fragment("root.md", "# Root\nFirst change.\n")
        self.assertEqual(self.version(self.compile()), "2026.12.1")
        self.calendar.today.return_value = date(2027, 1, 1)
        self.fragment("root.md", "# Root\nSecond change.\n")
        self.assertEqual(self.version(self.compile()), "2027.01.0")
        self.calendar.today.return_value = date(2027, 1, 2)
        self.fragment("root.md", "# Root\nThird change.\n")
        self.assertEqual(self.version(self.compile()), "2027.01.1")
        self.calendar.today.return_value = date(2027, 2, 1)
        self.fragment("root.md", "# Root\nFourth change.\n")
        self.assertEqual(self.version(self.compile()), "2027.02.0")

    def test_existing_version_is_ignored_for_comparison_but_used_for_increment(self):
        self.fragment("root.md", "# Root\nOriginal body.\n")
        destination = compile_skill(self.repository, "root")
        content = destination.read_text(encoding="utf-8").replace('  version: "2026.12.0"', '  version: "2026.12.9"')
        destination.write_text(content, encoding="utf-8")
        with patch("cli.atlas.os.replace") as replace:
            self.assertEqual(self.version(self.compile()), "2026.12.9")
            replace.assert_not_called()
        self.fragment("root.md", "# Root\nChanged body.\n")
        self.assertEqual(self.version(self.compile()), "2026.12.10")

    def test_source_versions_alone_do_not_change_skill(self):
        root = self.fragment("root.md", "# Root\n+[child](child)\n")
        child = self.fragment("child.md", "# Child\nBody.\n")
        original = self.compile()
        for path in (root, child):
            path.write_text(path.read_text(encoding="utf-8").replace("fixture/v1 —", "fixture/v99 —"), encoding="utf-8")
        with patch("cli.atlas.os.replace") as replace:
            self.assertEqual(self.compile(), original)
            replace.assert_not_called()

    def test_body_version_fields_are_compared(self):
        self.fragment("root.md", '# Root\n```yaml\nmetadata:\n  version: "body one"\n```\n')
        self.assertEqual(self.version(self.compile()), "2026.12.0")
        self.fragment("root.md", '# Root\n```yaml\nmetadata:\n  version: "body two"\n```\n')
        changed = self.compile()
        self.assertIn('  version: "body two"', self.body(changed))
        self.assertEqual(self.version(changed), "2026.12.1")

    def test_line_ending_differences_do_not_trigger_writes(self):
        self.fragment("root.md", "# Root\nBody.\n")
        destination = compile_skill(self.repository, "root")
        crlf = destination.read_bytes().replace(b"\n", b"\r\n")
        destination.write_bytes(crlf)
        with patch("cli.atlas.os.replace") as replace:
            compile_skill(self.repository, "root")
            replace.assert_not_called()
        self.assertEqual(destination.read_bytes(), crlf)


if __name__ == "__main__":
    unittest.main()
