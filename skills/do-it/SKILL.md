---
name: do-it
description: Implement an approved .specs/<slug>/tasks.md plan with tiered verification, anti-cheat guardrails, stop-loss circuit breaker, and full local checks.
disable-model-invocation: true
---

Execute the approved **Spec**, **Design**, and **Tasks** under `.specs/<slug>/` cleanly, checking off progress as each task verifies green.

Interact with the user in the user's current language.

## Workflow

### 1. Run the prerequisite gate
Run:
```bash
python3 <skill-dir>/scripts/spec_state.py gate do [--slug <slug>]
```
If the gate passes, read `.specs/<slug>/spec.md`, `design.md` (if present), and `tasks.md`, then run:
```bash
python3 <skill-dir>/scripts/spec_state.py transition in_progress --slug <slug>
```
Use the seams and verification tiers already pinned in `design.md` and `tasks.md` — do not re-ask the user where to test unless real code contradicts the plan.

### 2. Execute tasks in planned order
- **Default scope**: Work through all remaining `- [ ]` tasks in order (or only the subset/milestone the user explicitly specified, e.g. `/do-it M1`).
- **Stay scoped & lean**: Reuse existing repo helpers and conventions; do not add speculative abstractions, refactor unrelated code, or auto-run `git commit`.
- **Update progress live**: Immediately mark each completed task `- [x]` in `.specs/<slug>/tasks.md` once its verification passes.

### 3. Verify by code tier (no dogmatic testing)
Consult [references/testing-rules.md](references/testing-rules.md) for detailed patterns and anti-patterns. Core rules:
- **Core logic / state / validation / bug fixes (`TDD`)**: Run a genuine **Red → Green → Refactor** loop. Red must fail on an assertion for missing behavior (never a syntax/import error).
- **Pure wiring / glue / route registration (`Integration` / `Build-Smoke`)**: Never write mock-heavy tautological unit tests; cover with type checks and upper-level integration tests.
- **Cross-module & real I/O boundaries (DB, HTTP, filesystem)**: Pair with real integration tests (e.g., local DB, `httptest.Server`) rather than mocks that create a green illusion.
- **Table-driven tests**: Use table-driven tests when multiple input/output/error cases share one entry point and assertion shape; keep multi-step workflows as separate named scenario tests.
- **Cover edge & failure cases**: Never stop at the happy path; test empty/zero/boundary/error/idempotency cases from `spec.md`. Assert external behavior, not internal call counts.

### 4. Enforce hard engineering guardrails
- **No test cheating**: Never force green by weakening assertions, deleting failing edge cases, or changing expected values to match buggy output.
- **No defensive error swallowing**: Never silence failures with empty `catch`, ignored errors, or fake fallback values; propagate or return explicit errors per `spec.md`.
- **Stop-Loss Circuit Breaker**: If the same error or failing test resists **2–3 fix attempts**, OR you discover that the real codebase contradicts `design.md`/`tasks.md`, **stop immediately**. Report the exact root cause or conflict to the user instead of piling on fragile patches or silently inventing a workaround.

### 5. Full verification & cleanup
After finishing the target tasks:
1. Run **related packages + full test suite + type-check + linter/build** (never report green from a single isolated unit test).
2. Inspect `git diff` and strip all debug leftovers (`console.log`, `fmt.Println`, temporary files, commented-out probes).
3. If all tasks in `tasks.md` are checked off, run:
   ```bash
   python3 <skill-dir>/scripts/spec_state.py transition reviewing --slug <slug>
   ```

## Completion criterion

Report plainly with zero hand-waving:
- **AC Verification**: Each `AC-x` from `spec.md` and how it was verified.
- **Commands Run**: Exact commands executed and their real pass/fail outcomes.
- **Unrun / Risks**: Explicitly name any check that could not be run (e.g., missing credentials or environment) and any known trade-off.
- Point the user to `/double-check` for independent review.
