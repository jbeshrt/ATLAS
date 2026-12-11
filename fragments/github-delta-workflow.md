# GitHub Delta Workflow: PR-Less GitHub Workflow

jbeshrt/v1.0 — Uses isolated delta branches and intermediate commits, then squash merges into main after confirmation and cleans up the branches. Does not rely on Intents, Pull Requests, or GitHub Issues. Use when planning, creating, reviewing, or managing Git changes in a repository. #git #github #version-control

A delta branch represents the draft transition from one final product state to another, with intermediate commits recording the changes along the way.

1. Update local `main` from the remote, then create a delta branch using `<type>/<commit-slug>`.
2. Complete the work on the delta branch using intermediate commits only.
3. After user confirmation, squash merge the delta branch into `main` using a final commit message that follows Commit Conventions.
4. Push `main` and verify that the push succeeds, then delete the delta branch locally and, if published, remotely.

Derive the branch name from the intended outcome using `<type>/<commit-slug>` (e.g., `feat/enable-passkey-sign-in`). Use clear, concise, action-oriented language. Avoid implementation-focused names unless the change is purely technical. The final commit message may differ from the branch name as the work evolves and the final outcome becomes clearer.

+[intermediate-commits](intermediate-commits.md)
+[commit-conventions](commit-conventions.md)
+[git-principles](git-principles.md)
+[change-types](change-types.md)
+[versioning](versioning.md)
