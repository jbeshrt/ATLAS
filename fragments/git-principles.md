# Git Principles

jbeshrt/v1.0 — Git safety and branch lifecycle rules; customize based on your workflow.

- Keep `main` as the only permanent branch.
- Never force-push, hard-reset, or clean untracked files.
- After a working branch's changes are merged into `main`, delete the branch locally and remotely.
- If user ask for a undo, dont use `git revert` if the commit(s) are last commits of a non-`main` branch, use `git reset` instead. otherwise, always use `git revert`.
