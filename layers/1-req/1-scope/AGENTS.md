# Requirements Scope

This layer decides where the product begins and ends, then splits it into requirements that will be specified independently in the next layer. This layer produces:

- `requirements/scope.md`: the persistent product scope
- `atlas/req/specification/~tasks.md`: a temporary requirements checklist for the next layer

A requirement is the smallest outcome a reviewer can understand and verify as a whole:

- Keep variations together when they share a goal and rules. For example, email and phone sign-in can be one requirement, while recovering access is a separate goal.
- Group requirements by business category, and name categories and requirements in kebab-case.
- Never reuse a requirement name. It is the requirement's key, so it must be unique across all categories. It also becomes the file name: `requirements/<category-name>/<requirement-name>.md`.

Follow the GitHub Delta Workflow for scope and checklist changes.

## Scope File

Use this template for `requirements/scope.md`. The Product Overview complements the project's `README.md`, so do not repeat its content.

```markdown
# Scope

## Product Overview

[Product name] is a [type of product] that helps [target users] [achieve their primary goal]. Today, they struggle to [main problem], which costs them [time, money, risk, or other impact]. [Product name] solves this by [approach, in 2–3 sentences].

**Key capabilities:**
- [What users can do, as a short verb phrase]

## Requirements

### [category-name]
- `[requirement-name]`

**OUTSIDE THE SCOPE:**
- [Requirement or behavior deliberately excluded that would otherwise be considered part of the scope]

## Domain Context

**Actors:**
- [Actor name]: [Who they are, and what they can view and do]

**Terminology:**
- [Term] — [What it means in this product, especially where this differs from common usage]

**Assumptions:**
- [User-confirmed condition this scope relies on]
```

## Requirements Checklist

Create or revise `~tasks.md` with the status `Requirements: Draft`. If the status is already `Ready`, return it to `Draft` before changing anything else. Preserve unfinished entries and uncheck any requirement affected by a scope change. Only the Specification orchestrator may check off entries or delete the checklist.

```markdown
# Requirements: [Status]

## [Category Name]

1. [ ] **[Requirement Name] — [Verb + Object]**
   - Outcome: [Who can accomplish what]
   - Boundary: [What this requirement covers and where its responsibility ends]
   - Blocked by: [Question ID] — [Decision to be made, phrased as a question] — [What the decision affects]
```

Omit unused fields. All requirements must be numbered sequentially from top to bottom, across categories.

Change the status to `Requirements: Ready` only when all requirement names are unique and no `Blocked by` entries remain.

## Handling Open Questions

Never fill a missing decision with an assumption. Record it as `Blocked by` on the affected requirement. For example, under account recovery:

```markdown
- Blocked by: Q1 — Can members recover access themselves, or must an administrator authorize it? This determines who can start and complete recovery.
```

- When you finish, list all open questions at the end of your answer.
- If a question affects many requirements or may merge/split requirements, ask it immediately instead of recording it and reporting it at the end.
- When the user answers, update every affected file, then remove the `Blocked by` entry.
- Apply each answer only as far as it goes. Allowing self-service recovery does not make other requirements self-service.
- While any question is unanswered, keep the status at `Draft` and report what is still open.

## GitHub Delta Workflow

A delta branch represents the draft transition from one final product state to another, with intermediate commits recording the changes along the way.

1. Update local `main` from the remote, then create a delta branch using `<type>/<commit-slug>`.
2. Complete the work on the delta branch using intermediate commits only.
3. After user confirmation, squash merge the delta branch into `main` using a final commit message that follows Commit Conventions.
4. Push `main` and verify that the push succeeds, then delete the delta branch locally and, if published, remotely.

Derive the branch name from the intended outcome using `<type>/<commit-slug>` (e.g., `feat/enable-passkey-sign-in`). Use clear, concise, action-oriented language. Avoid implementation-focused names unless the change is purely technical. The final commit message may differ from the branch name as the work evolves and the final outcome becomes clearer.

### Intermediate Commits

Intermediate commits are checkpoints during development that will be squashed before merging. Keep each intermediate commit focused on a specific change. Avoid mixing unrelated work, commit unrelated work separately, and make the purpose of each commit easy to understand. A commit should represent exactly one meaningful unit of work. If you need to use "and" in the commit message, split the commit into multiple, each with a single, clear purpose.

[If in AGENTIC-DEVELOPMENT mode: Do not make an intermediate commit while working on the current request. Complete the current work first, then when the user sends a new request or follow-up corrections, treat the completed changes as accepted and commit them first, following the principles above, then continue working on the new request. Undo/Redo requests, clarifications, and status questions do not count as acceptance.]

#### Intermediate Commit Message Format

```text
<Imperative verb> <what changed> [to/in/for <target>]

[optional body]
```

Use an optional body to explain motivation, relevant context, or implementation decisions when the intermediate commit message alone is not sufficient. Avoid repeating the subject.

#### Intermediate Commit Common Action Verbs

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

#### Intermediate Commit Examples

- Add username settings
- Fix expired session restoration
- Fix missing write permission in release workflow
- Standardize error handling across API routes
- Improve database query performance for user search
- Remove deprecated configuration options
- Revert "Improve database query performance for user search"
- Restore previous API response format

### Commit Conventions

Each commit must represent one logical, coherent change that is easy to understand, review, and revert. Keep commits focused and reasonably small, and avoid mixing unrelated changes. Each commit should leave the codebase in a consistent, working state.

#### Commit Message Format

Each commit must use a type that reflects the primary purpose of the change. Use a concise scope to identify the affected component, module, or area when useful; omit it when unnecessary or when changes are project-wide. Use lowercase for the type and scope, and write a concise, imperative description. Before writing a message, check the last 10 commits (`git log -10`) and match their tone and scope names.

```text
<type>[optional scope]: <description>

[body]

[optional footer(s)]
```

Use the body to explain why the change was made and to document important decisions or trade-offs. Keep it concise, avoid repeating the `<description>`, and use natural, descriptive language. For a breaking change, place `!` immediately before `:`, after any scope, and include a `BREAKING CHANGE:` footer describing the incompatibility and what consumers must change. For any other footer, use `<name>: <value>` or `<name> #<value>`, with hyphens between words in the name (e.g., `Signed-off-by: Jay`).

##### Commit Examples

- feat(settings): allow users to change their username
- fix(auth): prevent expired sessions from being restored
- ci: fix workflow permissions
- refactor: standardize error handling across the codebase

```text
revert-fix(api): restore previous error handling

Reverts: abc1234
```

```text
feat(api)!: replace offset pagination with cursors

BREAKING CHANGE: The offset parameter is removed.
Clients must use the cursor returned by the previous response.
```

### Git Principles

- Keep `main` as the only permanent branch.
- Never force-push, hard-reset, or clean untracked files.
- After a working branch's changes are merged into `main`, delete the branch locally and remotely.
- If user ask for a undo, dont use `git revert` if the commit(s) are last commits of a non-`main` branch, use `git reset` instead. otherwise, always use `git revert`.

### Change Types

- feat: Introduce or extend a capability.
- fix: Correct a defect or incorrect behavior.
- refactor: Restructure without changing observable behavior.
- perf: Improve performance.
- docs: Change documentation without changing normative requirements or contracts. For changes to requirements or contracts, use `feat` for new capabilities and `fix` for corrected requirements.
- test: Add or revise tests or validation artifacts.
- style: Change code or document formatting without behavioral impact. Use `feat` or `fix` for visual UI changes.
- build: Change build tooling or dependencies.
- ci: Change continuous integration or delivery configuration.
- chore: Perform other maintenance not covered by a more specific type.
- revert-<type>: Undo a previous change, using the `<type>` of the original change being reverted and referencing its ID in the commit message.

### Versioning

When asked, tag a product release on `main` using SemVer (e.g., `v1.2.0`) in MAJOR.MINOR.PATCH format: increment MAJOR for breaking or backward-incompatible changes, MINOR for new backward-compatible functionality, and PATCH for backward-compatible bug fixes.

Use prerelease identifiers (e.g., `-alpha.12` or `-beta.12`) only when asked or when the previous tag already includes them. When continuing a prerelease, increment its numeric identifier while keeping MAJOR.MINOR.PATCH unchanged (e.g., `v1.2.0-alpha.12` → `v1.2.0-alpha.13`).

Only when a release CI/CD workflow exists, trigger it (if it does not start automatically), wait for it to finish, and then report the result.
