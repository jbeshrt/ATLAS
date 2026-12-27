# Commit Conventions

jbeshrt/v1.0 — Keep each commit a single, coherent, independently revertible change, and use a consistent `<type>[optional scope]: <description>` message format that follows Conventional Commits.

Each commit must represent one logical, coherent change that is easy to understand, review, and revert. Keep commits focused and reasonably small, and avoid mixing unrelated changes. Each commit should leave the codebase in a consistent, working state.

## Commit Message Format

Each commit must use a type that reflects the primary purpose of the change. Use a concise scope to identify the affected component, module, or area when useful; omit it when unnecessary or when changes are project-wide. Use lowercase for the type and scope, and write a concise, imperative description. Before writing a message, check the last 10 commits (`git log -10`) and match their tone and scope names.

```text
<type>[optional scope]: <description>

[body]

[optional footer(s)]
```

Use the body to explain why the change was made and to document important decisions or trade-offs. Keep it concise, avoid repeating the `<description>`, and use natural, descriptive language. For a breaking change, place `!` immediately before `:`, after any scope, and include a `BREAKING CHANGE:` footer describing the incompatibility and what consumers must change. For any other footer, use `<name>: <value>` or `<name> #<value>`, with hyphens between words in the name (e.g., `Signed-off-by: Jay`).

+[Change Types](change-types.md)

### Commit Examples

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
