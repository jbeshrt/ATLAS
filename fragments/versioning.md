# Versioning

jbeshrt/v1.0 — When asked, tags and can publish product releases on GitHub using Semantic Versioning, working with the repo's existing release CI/CD workflow.

When asked, tag a product release on `main` using SemVer (e.g., `v1.2.0`) in MAJOR.MINOR.PATCH format: increment MAJOR for breaking or backward-incompatible changes, MINOR for new backward-compatible functionality, and PATCH for backward-compatible bug fixes.

Use prerelease identifiers (e.g., `-alpha.12` or `-beta.12`) only when asked or when the previous tag already includes them. When continuing a prerelease, increment its numeric identifier while keeping MAJOR.MINOR.PATCH unchanged (e.g., `v1.2.0-alpha.12` → `v1.2.0-alpha.13`).

Only when a release CI/CD workflow exists, trigger it (if it does not start automatically), wait for it to finish, and then report the result.
