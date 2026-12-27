# Requirements Scope: Product Boundaries and Requirements

jbeshrt/v1.0 — Defines `scope.md` and hands off a `~tasks.md` checklist of requirements to be specified in the next layer. `scope.md` is not a detailed requirements specification and contains only the high-level definition.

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

+[github-delta-workflow](github-delta-workflow.md)
