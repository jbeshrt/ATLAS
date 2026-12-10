# Change Types

jbeshrt/v1.0 — Change types for commit messages & branch naming based on Conventional Commits.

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
