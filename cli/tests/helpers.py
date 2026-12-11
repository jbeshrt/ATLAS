"""Disposable repositories and source fixtures shared by the CLI test suites."""

from datetime import date
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


REPOSITORY = Path(__file__).resolve().parents[2]


def skill_body(content):
    return content.split("\n---\n\n", 1)[1]


class RepositoryTestCase(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.repository = Path(self.temporary.name) / "repo"
        self.fragments = self.repository / "fragments"
        self.fragments.mkdir(parents=True)
        self.skills = self.repository / "skills"
        self.manifest = self.repository / "manifest.md"
        self.output = self.repository / "AGENTS.md"
        calendar = patch("cli.atlas.date")
        self.calendar = calendar.start()
        self.addCleanup(calendar.stop)
        self.calendar.today.return_value = date(2026, 12, 11)

    def fragment(self, name, content, *, description="Compile a test workflow."):
        if description is not None:
            title, _, body = content.partition("\n")
            content = f"{title}\nfixture/v1 — {description}\n\n{body}"
        path = self.fragments / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def write_fragment(self, name, body="Body.\n"):
        return self.fragment(
            f"{name}.md", f"# {name}: Details\n\nowner/v1 — Fragment summary.\n\n{body}",
            description=None,
        )

    def registry(self, *names):
        self.skills.mkdir(exist_ok=True)
        path = self.skills / "skills.md"
        path.write_text(
            "# SKILLS\n\nIntroductory prose.\n\n" + "".join(f"- {name}\n" for name in names),
            encoding="utf-8",
        )
        return path

    def write_manifest(self, body="Follow the workflow.\n"):
        self.manifest.write_text("# Repository Agents\n\n" + body, encoding="utf-8")

    def snapshot(self):
        return {
            path.relative_to(self.repository).as_posix(): (path.read_bytes(), path.stat().st_mtime_ns)
            for path in self.repository.rglob("*") if path.is_file()
        }
