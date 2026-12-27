# Requirements Specification: Orchestrator

jbeshrt/v1.0 — Assigns each requirement in `~tasks.md` to a subagent and manages the results.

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

+[github-delta-workflow](github-delta-workflow.md)
