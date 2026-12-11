#!/usr/bin/env python3
"""Compile ATLAS Markdown fragments into self-contained skills (Python 3.10+)."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date
from graphlib import TopologicalSorter
import json
import os
from pathlib import Path
import re
import tempfile


INCLUDE = re.compile(r"^ {0,3}\+\[[^\]\n]*\]\(([^)\n]+)\)[ \t]*$")
HEADING = re.compile(r"^( {0,3})(#{1,6})(?:[ \t]+|$)")
FENCE = re.compile(r"^[ \t]*(?:(?:[-+*]|\d+[.)])[ \t]+)?(`{3,}|~{3,})(.*)$")
METADATA = re.compile(r"([^/\s]+)/([^\s]+)\s+—\s+(.+)")


class CompileError(ValueError):
    """An invalid fragment graph or skill configuration."""


@dataclass(frozen=True)
class Line:
    text: str
    number: int
    heading_level: int = 0


@dataclass(frozen=True)
class Include:
    target: Path
    number: int


@dataclass
class Fragment:
    parts: list[Line | Include]
    metadata: dict[str, str]


class _Compiler:
    def __init__(self, repository: Path):
        self.root = (repository / "fragments").resolve()
        self.fragments: dict[Path, Fragment] = {}
        self.chains: dict[Path, tuple[Path, ...]] = {}

    def _label(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix() if path.is_relative_to(self.root) else str(path)

    def _error(self, message: str, chain: tuple[Path, ...]) -> CompileError:
        route = " -> ".join(self._label(path) for path in chain)
        return CompileError(f"{message} (import chain: {route})" if route else message)

    def _resolve(self, target: str, directory: Path, chain: tuple[Path, ...]) -> Path:
        candidate = Path(target)
        if not candidate.name or candidate.name == ".." or candidate.is_absolute() or candidate.drive:
            raise self._error(f"Expected a relative fragment path, got {target!r}", chain)
        if not target.endswith(".md"):
            candidate = candidate.with_name(candidate.name + ".md")
        path = (directory / candidate).resolve()
        if not path.is_relative_to(self.root):
            raise self._error(f"Fragment {target!r} is outside fragments/", chain)
        return path

    def _read(self, path: Path, chain: tuple[Path, ...]) -> Fragment:
        try:
            lines = list(enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1))
        except (OSError, UnicodeError) as error:
            raise self._error(f"Cannot read {self._label(path)}: {error}", chain) from error

        metadata: dict[str, str] = {}
        first = next((i for i, (_, text) in enumerate(lines) if text.strip()), len(lines))
        paragraph = first
        if first < len(lines) and HEADING.match(lines[first][1]):
            number, title = lines[first]
            lines[first] = (number, title.split(":", 1)[0].rstrip())
            paragraph += 1
        while paragraph < len(lines) and not lines[paragraph][1].strip():
            paragraph += 1
        end = paragraph
        while end < len(lines) and lines[end][1].strip():
            end += 1
        match = METADATA.fullmatch(" ".join(text.strip() for _, text in lines[paragraph:end]))
        if match:
            metadata = dict(zip(("author", "version", "description"), match.groups()))
            words = metadata["description"].split()
            tags: list[str] = []
            while words and re.fullmatch(r"#[\w-]+", words[-1]) and not words[-1][1:].isdecimal():
                tags.insert(0, words.pop()[1:])
            metadata["description"] = " ".join(words)
            if tags:
                metadata["tags"] = " ".join(dict.fromkeys(tags))
            while end < len(lines) and not lines[end][1].strip():
                end += 1
            del lines[paragraph:end]

        parts: list[Line | Include] = []
        fence_marker = ""
        fence_length = 0
        for number, text in lines:
            fence = FENCE.match(text)
            if fence:
                marker, suffix = fence.groups()
                if not fence_marker:
                    fence_marker, fence_length = marker[0], len(marker)
                elif marker[0] == fence_marker and len(marker) >= fence_length and not suffix.strip():
                    fence_marker = ""
                parts.append(Line(text, number))
            elif fence_marker:
                parts.append(Line(text, number))
            elif include := INCLUDE.fullmatch(text):
                try:
                    target = self._resolve(include[1].strip(), path.parent, chain)
                except CompileError as error:
                    raise CompileError(f"{self._label(path)}:{number}: {error}") from error
                parts.append(Include(target, number))
            else:
                heading = HEADING.match(text)
                parts.append(Line(text, number, len(heading[2]) if heading else 0))
        return Fragment(parts, metadata)

    def load(self, target: str) -> Path:
        root = self._resolve(target, self.root, ())

        def visit(path: Path, chain: tuple[Path, ...]) -> None:
            if path in chain:
                raise self._error("Circular fragment import", chain + (path,))
            if path in self.fragments:
                return
            route = chain + (path,)
            self.chains[path] = route
            self.fragments[path] = self._read(path, route)
            for part in self.fragments[path].parts:
                if isinstance(part, Include):
                    visit(part.target, route)

        visit(root, ())
        return root

    def render(self, root: Path) -> str:
        parents: dict[Path, list[Path]] = {path: [] for path in self.fragments}
        for path, fragment in self.fragments.items():
            for part in fragment.parts:
                if isinstance(part, Include) and path not in parents[part.target]:
                    parents[part.target].append(path)
        order = list(TopologicalSorter(parents).static_order())

        # A node's immediate dominator is its nearest containing ancestor on
        # every import route. This also handles sharing across nested branches.
        dominators = {root: {root}}
        depths = {root: 0}
        owners: dict[Path, Path] = {}
        children: dict[Path, list[Path]] = {path: [] for path in order}
        for path in order[1:]:
            common = set.intersection(*(dominators[parent] for parent in parents[path]))
            owner = max(common, key=depths.__getitem__)
            dominators[path] = common | {path}
            owners[path] = owner
            depths[path] = depths[owner] + 1
            children[owner].append(path)

        emitted: set[Path] = set()

        def expand(path: Path) -> list[str]:
            emitted.add(path)
            output: list[str] = []
            after_include = False

            def insert(child: Path) -> None:
                while output and not output[-1].strip():
                    output.pop()
                if output:
                    output.append("")
                output.extend(expand(child))
                output.append("")

            for part in self.fragments[path].parts:
                if isinstance(part, Include):
                    if owners[part.target] == path and part.target not in emitted:
                        insert(part.target)
                    after_include = True
                    continue
                text = part.text
                if part.heading_level:
                    if part.heading_level + depths[path] > 6:
                        raise self._error(
                            f"{self._label(path)}:{part.number}: heading depth exceeds six",
                            self.chains[path],
                        )
                    indent = len(text) - len(text.lstrip(" "))
                    text = text[:indent] + "#" * depths[path] + text[indent:]
                if after_include and not text.strip() and output and not output[-1].strip():
                    continue
                output.append(text)
                if text.strip():
                    after_include = False
            # Topological order puts promoted importers before their dependencies.
            # Direct includes have already been emitted at their explicit slots.
            for child in children[path]:
                if child not in emitted:
                    insert(child)
            while output and not output[-1].strip():
                output.pop()
            start = next((i for i, text in enumerate(output) if text.strip()), len(output))
            return output[start:]

        return "\n".join(expand(root)) + "\n"


def _without_skill_version(content: str) -> tuple[str, str | None]:
    """Remove only metadata.version from compiler-generated YAML frontmatter."""
    lines = content.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return content, None
    in_metadata = False
    for index, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            break
        if line.strip() and not line.startswith((" ", "\t")):
            in_metadata = line.strip() == "metadata:"
        elif in_metadata and line.startswith("  version:"):
            version = line.partition(":")[2].strip()
            if len(version) >= 2 and version[0] == version[-1] and version[0] in ('"', "'"):
                version = version[1:-1]
            return "".join(lines[:index] + lines[index + 1:]), version
    return content, None


def _next_skill_version(previous: str | None) -> str:
    period = date.today().strftime("%Y.%m")
    match = re.fullmatch(r"([0-9]{4}\.(?:0[1-9]|1[0-2]))\.(0|[1-9][0-9]*)", previous or "")
    patch_number = int(match[2]) + 1 if match and match[1] == period else 0
    return f"{period}.{patch_number}"


def _compile_skill(
    repository: Path,
    fragment: str,
) -> tuple[Path, bool]:
    repository = repository.resolve()
    compiler = _Compiler(repository)
    root = compiler.load(fragment)
    metadata = compiler.fragments[root].metadata
    name = root.stem
    if len(name) > 64 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise CompileError("Skill name must be 1–64 lowercase letters/digits with single separating hyphens")
    description = metadata.get("description", "")
    description = " ".join(description.split())
    # Skill descriptions cannot contain angle brackets. Keep placeholder names
    # in summary code examples; leave source fragments and the Markdown body alone.
    description = re.sub(
        r"`[^`]+`",
        lambda span: re.sub(r"<([A-Za-z][\w-]*)>", r"\1", span[0]),
        description,
    )
    if not description:
        raise CompileError(f"{compiler._label(root)}: add an opening author/version — description metadata paragraph")
    if len(description) > 1024 or "<" in description or ">" in description or description.startswith("[TODO:"):
        raise CompileError("Description must be finished text of at most 1024 characters without angle brackets")

    frontmatter = ["---", f"name: {json.dumps(name)}", f"description: {json.dumps(description, ensure_ascii=False)}"]
    frontmatter.extend(["metadata:", f"  author: {json.dumps(metadata['author'], ensure_ascii=False)}"])
    version_index = len(frontmatter)
    if "tags" in metadata:
        frontmatter.append(f"  tags: {json.dumps(metadata['tags'], ensure_ascii=False)}")
    body = compiler.render(root)
    content = "\n".join(frontmatter + ["---", "", body])
    destination = repository / "skills" / name / "SKILL.md"
    if not destination.resolve().is_relative_to(repository / "skills"):
        raise CompileError("Skill output must stay inside the repository's skills/ directory")
    try:
        existing = destination.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        previous_version = None
    else:
        comparable, previous_version = _without_skill_version(existing)
        if comparable == content:
            return destination, False
    version = _next_skill_version(previous_version)
    frontmatter.insert(version_index, f"  version: {json.dumps(version)}")
    content = "\n".join(frontmatter + ["---", "", body])
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=destination.parent,
            prefix=".SKILL-", suffix=".tmp", delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(content)
        os.replace(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return destination, True


def compile_skill(repository: Path, fragment: str) -> Path:
    """Compile a skill, updating its CalVer only when the generated content changes."""
    return _compile_skill(repository, fragment)[0]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    compile_parser = commands.add_parser("compile", help="Compile a fragment into skills/<name>/SKILL.md")
    compile_parser.add_argument("fragment", help="Fragment name or relative .md path under fragments/")
    arguments = parser.parse_args()
    try:
        destination, changed = _compile_skill(
            Path(__file__).resolve().parent.parent,
            arguments.fragment,
        )
    except (CompileError, OSError, UnicodeError) as error:
        parser.exit(1, f"atlas: error: {error}\n")
    print(f"{'Compiled' if changed else 'Unchanged'} {destination}")


if __name__ == "__main__":
    main()
