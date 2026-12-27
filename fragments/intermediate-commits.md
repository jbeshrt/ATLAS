# Intermediate Commits: Pre-Squash Development Checkpoints Commits

jbeshrt/v1.0 — Intermediate commits are meaningful checkpoints during development. They do not need to be independently final, as they will be squashed before merging. Using type-less imperative messages makes small intermediate commits easy to define and understand without premature classification.

Intermediate commits are checkpoints during development that will be squashed before merging. Keep each intermediate commit focused on a specific change. Avoid mixing unrelated work, commit unrelated work separately, and make the purpose of each commit easy to understand. A commit should represent exactly one meaningful unit of work. If you need to use "and" in the commit message, split the commit into multiple, each with a single, clear purpose.

[If in AGENTIC-DEVELOPMENT mode: Do not make an intermediate commit while working on the current request. Complete the current work first, then when the user sends a new request or follow-up corrections, treat the completed changes as accepted and commit them first, following the principles above, then continue working on the new request. Undo/Redo requests, clarifications, and status questions do not count as acceptance.]

## Intermediate Commit Message Format

```text
<Imperative verb> <what changed> [to/in/for <target>]

[optional body]
```

Use an optional body to explain motivation, relevant context, or implementation decisions when the intermediate commit message alone is not sufficient. Avoid repeating the subject.

## Intermediate Commit Common Action Verbs

- Add: introduce something new
- Fix: correct incorrect behavior
- Update: modify existing functionality or content
- Remove: delete unnecessary or obsolete elements
- Refactor: restructure existing implementation without changing behavior
- Improve: enhance existing behavior or quality
- Move: relocate code or resources
- Rename: change names or identifiers
- Replace: substitute an existing implementation
- Revert: undo the changes of a specific earlier commit
- Restore: bring back previous functionality
- Standardize: make inconsistent code follow one convention

Use `Revert` (e.g. `Revert "<original commit subject>"`) to undo one specific earlier commit. Use `Restore` when bringing back functionality without directly undoing a single commit.

## Intermediate Commit Examples

- Add username settings
- Fix expired session restoration
- Fix missing write permission in release workflow
- Standardize error handling across API routes
- Improve database query performance for user search
- Remove deprecated configuration options
- Revert "Improve database query performance for user search"
- Restore previous API response format