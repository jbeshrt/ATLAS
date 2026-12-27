# ATLAS CLI

ATLAS CLI compiles reusable Markdown fragments into self-contained agent skills and root/layer agent instructions. It resolves fragment imports, manages generated skill versions, and keeps the skills in `skills/` aligned with the registry in `skills/skills.md`. Requires Python 3.10+; no packages to install.

```sh
python cli/atlas.py sync
python cli/atlas.py check
```

`sync` compiles every listed fragment and the optional root manifest and every manifest under `layers/`, and removes entire generated skill directories absent from the registry. It preserves `skills/skills.md` and the source fragments. All sources are validated and outputs prepared before any writes or cleanup. Each changed file is replaced atomically; the complete batch is not a filesystem transaction. Links and Windows junctions in `skills/` are rejected, and unexpected files directly under `skills/` must be removed or relocated manually.

`check` never writes repository files. It fails for invalid registry entries or sources, stale output, missing skills, invalid CalVer metadata, and unlisted skill directories. It reports mismatches together and exits with status 1. Valid existing skill versions and line-ending differences do not make unchanged output stale.

`compile <fragment>` is available for individual builds, but a generated skill must be listed in the registry to pass verification.

```sh
python cli/atlas.py compile github-delta-workflow
```

The command generates `skills/github-delta-workflow/SKILL.md`. Fragment paths are relative to the repository, so an absolute path to `atlas.py` also works from another directory.

## Agent instructions

When `manifest.md` exists in the repository root or anywhere under `layers/`, `sync` compiles it into an `AGENTS.md` in the same directory. Each manifest is compiled independently. To compile only one manifest:

```sh
python cli/atlas.py compile manifest.md
python cli/atlas.py compile layers/1-req/1-scope/manifest.md
```

Manifest imports use the same `+[label](target)` syntax as fragments. Targets in every manifest resolve under `fragments/`; for example, `+[workflow](github-delta-workflow.md)` includes `fragments/github-delta-workflow.md`. Imports within those fragments still resolve relative to the importing fragment. Shared fragments, heading nesting, and fenced examples follow the same rules as skill compilation.

`AGENTS.md` contains plain Markdown without frontmatter, author, tags, or generated version metadata. Opening metadata paragraphs are optional and removed from the manifest and imported fragments. Unchanged output retains its bytes and timestamp, including when only source metadata or line endings differ.

For each discovered manifest, `check` also fails if its sibling `AGENTS.md` is missing or stale, so the existing CI check verifies skills and all generated instructions. Update the manifest or fragments and run `sync` instead of editing the generated instructions. Invalid sources prevent synchronization from writing outputs or removing skill folders. Directories without a manifest are skipped and any existing `AGENTS.md` there is left untouched. Direct compilation accepts repository-relative or absolute paths to root/layer manifests, even when invoked from another directory. Links and Windows junctions in manifest paths or generated outputs are rejected.

## Skill metadata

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

Run the suite from the repository root:

```sh
python -B -m unittest discover -s cli/tests -p "test_*.py" -v
```

Tests are grouped by responsibility:

| File | Coverage |
| --- | --- |
| `test_fragments.py` | Shared import, heading, code-example, and error behavior, run for both skills and manifests |
| `test_skills.py` | Skill metadata, validation, versioning, and output persistence |
| `test_manifest.py` | Optional manifest metadata, import location, and plain `AGENTS.md` output |
| `test_sync_and_check.py` | Registry parsing, generation, cleanup, freshness checks, and failures across both outputs |
| `test_cli.py` | Command parsing, exit codes, messages, and execution from another directory |

`helpers.py` provides disposable repositories and source fixtures. The shared fragment cases run once through skill compilation and once through manifest compilation.
