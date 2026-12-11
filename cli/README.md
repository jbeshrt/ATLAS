# ATLAS CLI

Requires Python 3.10+; no packages to install.

```sh
python cli/atlas.py compile github-delta-workflow
```

The first command generates `skills/github-delta-workflow/SKILL.md`. Run it again after editing fragments to regenerate the skill. Fragment paths are relative to the repository, so an absolute path to `atlas.py` also works from another directory.

The skill name comes from the fragment filename. Its description and author come from the root's opening `author/version — description` paragraph (wrapped lines are joined). There are no name or description override options; the root must provide its metadata paragraph. The source fragment's version is independent of the generated skill's version. Names use lowercase letters, digits, and single separating hyphens, up to 64 characters.

In summary code examples, angle-bracketed placeholders such as `<type>` become plain names in the generated description to meet skill metadata constraints. Source fragments and the skill body keep their original text.

Trailing hashtags in the root summary become a space-separated `metadata.tags` string without `#`, preserving order and removing duplicates. For example, `owner/v1 — Run the workflow. #git #github #version-control` produces description `Run the workflow.` and tags `git github version-control`. Tags in imported fragments do not change the root's metadata. Hashtags inside prose, code examples, and numeric issue references remain unchanged.

## Skill versioning

Generated skills use Hybrid CalVer in `metadata.version`: `YYYY.MM.PATCH`, based on the local calendar month. A new skill starts at `YYYY.MM.0`. When compiled content changes, PATCH increments within the same month; the first changed compilation in another month starts at `YYYY.MM.0`.

The compiler compares the complete generated skill with the existing file, ignoring only its frontmatter `metadata.version` and line-ending differences. Changes to the root or any imported fragment update the version when they affect compiled output. Source-version changes alone do not trigger an update.

If the content is unchanged, the CLI reports `Unchanged` and leaves the file, version, and modification time intact, even in a later month.

## Fragment imports

Use a standalone `+[label](target)` line. Targets resolve relative to the importing fragment inside `fragments/`. Ordinary links and fenced code examples are preserved.

- Each fragment appears once. Normal imports nest headings one level deeper.
- Shared fragments move under their nearest common containing ancestor. If `M` imports `A` and `B`, and both import `N`, then `A`, `B`, and `N` have `##` titles.
- Explicit includes at that ancestor keep their position; other shared fragments follow its original content, with shared importers before their dependencies.
- Every fragment's opening title loses its first colon and following text. Its opening metadata paragraph is removed from the body.
- Inserted blocks have blank-line separation, including consecutive imports.

Missing files, circular imports, paths outside `fragments/`, invalid metadata, and headings deeper than six levels fail without replacing an existing skill. Output is UTF-8 with consistent LF line endings; source fragments stay unchanged.

## Tests

```sh
python -B -m unittest discover -s cli -p "test_*.py" -v
```
