# Spec Template (`.specs/<slug>/spec.md`)

Use this structure when writing `spec.md`. Omit empty subsections only if genuinely not applicable (explain why in one line if omitted). In **Fast Track** mode for clear small tasks or bug fixes, keep the document extra crisp — always retain Goal, Scope, key Edge/Repro cases, numbered `AC-x`, and Assumptions & Defaults.

**Language rule**: Translate every heading, table header, and field label into the user's conversation language (keep only code identifiers, file paths, API signatures, and standard abbreviations like `AC-1`/`HTTP`/`SSE` in English). Never mix English template labels into a Chinese document (e.g., use `背景与目标`、`问题`、`目标`、`范围与非目标`、`默认假设` instead of `Background & Goal`, `Problem`, `In Scope`).

**Terminology precision**: Replace vague wishes ("looks clean", "aligned nicely", "handles retries well") with the confirmed **constraint-bearing domain term + brief plain-language meaning** in `Core Flows`, `Acceptance Criteria`, and `Assumptions & Defaults` (avoid decorative buzzwords that do not change implementation or verification).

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
| Empty / zero / boundary input (or UI empty/loading/error/overflow states) | ... |
| Invalid input / unauthorized | ... |
| Dependency timeout / error | ... |
| Concurrency / idempotency | ... |

## 6. Acceptance Criteria
Number every criterion so `tasks.md` and `double-check` can trace coverage directly (prefer concrete constraint terms over subjective adjectives):
- **AC-1**: <Observable, testable outcome>
- **AC-2**: <Observable, testable outcome>
- **AC-3**: <Observable, testable outcome>

## 7. Assumptions & Defaults
List every low-impact decision made on the user's behalf (including UI visual direction, craft terms with brief plain glosses, or existing design system choices when applicable) so they can override any item in one glance:
- **Default 1**: <Choice made (term + plain gloss if relevant)> — <1-line reason>
```
