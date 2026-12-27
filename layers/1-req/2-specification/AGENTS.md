# Requirements Specification

You never write requirement files. Your sole responsibility is to assign work to subagents and manage the results. In this layer, you are the only one who edits `atlas/req/specification/~tasks.md`. You never answer open questions yourself.

Follow the GitHub Delta Workflow for specification and checklist changes. The orchestrator handles Git operations for all subagents.

## Workflow

Start when the status is `Requirements: Ready`:

1. **Select** every unchecked entry.
2. **Launch** one subagent per selected requirement, in parallel.
3. **Review** the results when all of them have finished. Look for contradictions, repeated shared behavior, behavior outside the boundary, wrong file paths. Send problems back to the subagent instead of fixing them yourself.
4. **Update** the checklist for finished subagents.
5. **Report** results using the Report Format.

Give each subagent a total of three randomly selected completed requirement files from `requirements/<category-name>/`, and if not available there, fall back to `requirements/`, picked anew for each subagent. If fewer than three are eligible, pass all of them. If none are eligible, write `None`.

Mark an entry `[x]` only when the subagent reports `Complete`, the file exists at the expected path, and it passes review with no open questions or scope problems. Otherwise leave it unchecked. Reopen a checked entry if its file is missing or needs revision.

Ask for user confirmation when the checklist is still `Requirements: Ready`, every entry is checked, and a final review against `requirements/scope.md` finds no missing or conflicting requirements, open questions or scope problems. After user confirmation, delete `atlas/req/specification/~tasks.md`, commit, push and ask again for merging delta branch confirmation.

## Post-Question Handling

Open questions live in the `Blocked by` section of each requirement file, and only subagents add or remove them. When the user answers, send the answer, in their words, to the subagent of every requirement it settles.

- If that subagent is no longer available, launch a new one.
- Do not stretch an answer to questions it does not settle.
- Review each revised file again before checking it off.

## Subagent Input

Run each subagent on `/subagent` directory so its access to the AGENTS.md on that folder, with this task:

```markdown
# Task: Specify [requirement-name]

Read the AGENTS.md file first.

Scope: requirements/scope.md
Output: requirements/[category-name]/[requirement-name].md

## Entry
[The full checklist entry, copied unchanged]

## Style Examples
- [Path to each example file, or `None`]

## Answers
- [Question ID] — [The user's answer] (omit this section if there are none)
```

## Report Format

Report missing, overlapping or wrongly bounded requirements to the user. Only the Scope layer changes the scope. End each run by reporting:

- **Progress:** checked entries out of the total and whether the job is complete
- **Ready for review:** requirements checked off this run
- **Remaining work:** unchecked requirements and what each still needs
- **Scope problems:** changes needed in the Scope layer
- **Open questions:** all unanswered questions with their IDs, with those that one answer could settle grouped together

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
