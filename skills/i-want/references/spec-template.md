# Spec Template (`.specs/<slug>/spec.md`)

Use this structure when writing `spec.md`. Adapt headings to the user's language and omit empty subsections only if genuinely not applicable (explain why in one line if omitted).

```markdown
# <Feature / Module Title>

## 1. Background & Goal
- **Problem**: What user or system problem this solves.
- **Goal**: Concrete outcome when this module ships.

## 2. Scope & Non-goals
- **In Scope**:
  - ...
- **Out of Scope (Non-goals / Deferred)**:
  - ... (reference `.specs/roadmap.md` items if split from a larger system)

## 3. Core Flows
Walk through the primary user or system flows step by step (numbered steps or short state transitions).

## 4. Contracts (Interfaces, Data & State)
Define the public surface that callers, storage, or UI depend on:
- API endpoints / CLI commands / function signatures (inputs, outputs, error codes)
- Data schemas or storage changes
- Key state transitions and invariants

(Keep out volatile internal file paths; include exact schema/type snippets only where they pin a contract.)

## 5. Edge Cases & Failure Modes
| Scenario | Expected Behavior |
| :--- | :--- |
| Empty / zero / boundary input | ... |
| Invalid input / unauthorized | ... |
| Dependency timeout / error | ... |
| Concurrency / idempotency | ... |

## 6. Acceptance Criteria
Number every criterion so `tasks.md` and `double-check` can trace coverage directly:
- **AC-1**: <Observable, testable outcome>
- **AC-2**: <Observable, testable outcome>
- **AC-3**: <Observable, testable outcome>

## 7. Assumptions & Defaults
List every low-impact decision made on the user's behalf so they can override any item in one glance:
- **Default 1**: <Choice made> — <1-line reason>
```
