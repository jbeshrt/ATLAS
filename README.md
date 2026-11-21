# ATLAS
**Agentic Transparent Layered Architecture for Software**

ATLAS is a layered software-development methodology designed for vibe coding. Each layer produces a stable, testable contract for the next layer while allowing agile human validation before implementation becomes expensive. The system favors explicit artifacts, isolated agent contexts, and parallel execution for independent work. Human checkpoints between layers keep errors from turning into costly downstream rework.

## Layers

### 1. REQ — Requirements

REQ defines what the software must do and leaves implementation details open. It gives technical and nontechnical stakeholders a readable specification that is precise enough to guide architecture. Requirements are written as step-by-step user stories with acceptance criteria, including alternative and edge-case flows. Each requirement is stored under requirements/ with a stable identifier to maintain traceability throughout development.

### 2. DATA — Data Schema

DATA defines the system's database schema and stateful domain models based on REQ. It specifies fields, types, relationships, constraints, and states, along with supported operations, their ownership, state transitions, and effects on related models ensuring consistent behavior across the system. Database schemas, along with all defined operations, are stored under data/, while domain models and their behavior are documented alongside them.

### 3. ARCH — Architecture

ARCH is the backend architecture implemented based on REQ, including domain models, interfaces, API contracts, and schemas. It uses mocks and test doubles to make the architecture compilable, runnable, and testable before production implementation. Integration tests validate that components interact correctly, making the architecture an executable specification. ARCH is real code, so it's stored directly in the source tree but tagged to separate it from other codebases.

### 4. CORE — Implementation

CORE implements the production backend based on REQ and DATA, replacing architectural mocks and placeholders with real implementations without changing ARCH components. Existing ARCH integration tests must continue to pass, ensuring consistency between architecture and implementation. Comprehensive unit tests verify individual components and their behavior against REQ specifications, with code coverage metrics used to assess test completeness.

### 5. APP — User Interface

APP implements the user interface based on REQ on top of CORE without modifying it. ATLAS has a backend-first approach: APP depends on the stable contracts exposed by CORE rather than redefining backend behavior around frontend implementation details. UI tests and Behavior-Driven Development scenarios verify component behavior and user interactions against the REQ specifications.

## Principles

1. **Layers** — The system is organized into distinct layers with a clear separation of concerns. This improves LLM performance, lets each layer be validated independently, and allows changes to one layer without affecting the rest of the system.
2. **Clean Main Context** — Keep the main agent's context clean and move specialized work and its detailed context into sub-agents as much as possible. This prevents unrelated work from accumulating in the main context and degrading later decisions.
3. **Re-Gen** — LLMs are good at generating, not reducing. Rather than patching a flawed result, regenerate the entire response from scratch using a refined prompt. This avoids compounding small fixes into a fragile patchwork and keeps the final output coherent end to end.

## Techniques

### 1. Skilled Subagents

Instead of SKILLS, use Skilled Subagents to prevent context from accumulating as a result of loading different specialized skills. Give each subagent an isolated context containing only the info and skill it needs, then return a concise result to the main agent. Spawn a new subagent whenever a different skill or an independent specialty is required, so that unrelated details do not leak between tasks or accumulate in the main context.

### 2. Sense Development

Have a separate context-rich agent review the results. The reviewer does not patch the output. Instead, it identifies the general mistake pattern and the prompt conditions that caused it, then distills that insight into a compact and reusable lesson in `sense.md`. Following the Re-Gen principle, regenerate the complete result with the developed sense included. Repeat review, sense development, and regeneration until the generator can produce an acceptable result.

## Extra Layers

### 0. PROTO — Prototype

Before using ATLAS, just build. Vibe code freely and let your app evolve to discover real architectural bottlenecks, technical challenges, and LLM limitations, and prevent your knowledge gaps from misleading the AI or keeping you from recognizing flawed solutions. PROTO also turns the abstract into something changeable, revealing possibilities you hadn't imagined. This can even be used to generate REQ automatically, turning vibes into a solid foundation for structured development.

### X. EVAL — Evaluation

EVAL is validating the deployed application in experimental and production environments. Through regression, stress, performance, and security testing, it analyzes real-world user behavior, including errors, navigation friction, confusing workflows, and underused features. These findings reveal technical weaknesses, usability issues, and unmet requirements, providing evidence for targeted improvements and further iterations of ATLAS.

## Structure: Composable Prompts

Each agent lives in its own folder under `agents/`. Its `manifest.md` is the single source of truth for assembling its prompt, and its `assets/` folder holds any supporting files it needs. A manifest uses `+extension` commands to include reusable slices of behavior and context. Each extension lives in `extensions/` as its own `.md` prompt fragment, so shared instructions are written once and injected wherever needed instead of being duplicated across agent prompts. When the manifest is resolved into the generated `AGENTS.md` instructions, the accumulated `sense.md` lessons are injected along with the selected extensions. Thus, we have one assembled .md file per agent.

```text
agents/
  <agent>/       # ATLAS layers are agents, but using numbered prefixes for visibility.
    assets/
    AGENTS.md
    manifest.md
    sense.md

fragments/
  <extension>.md
```
