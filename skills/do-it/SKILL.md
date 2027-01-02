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
Load [references/principles.md](references/principles.md) and **only the domain craft guide(s) relevant to the active tasks** ([references/craft/frontend-ui.md](references/craft/frontend-ui.md) for UI changes, [references/craft/backend-api.md](references/craft/backend-api.md) for backend/API changes, [references/craft/library-cli.md](references/craft/library-cli.md) for SDK/library/CLI changes). Follow the seams, domain anchors, and verification tiers already pinned in `design.md` and `tasks.md` — do not re-ask the user where to test unless real code contradicts the plan.

### 2. Execute tasks in planned order
- **Default scope**: Work through all remaining `- [ ]` tasks in order (or only the subset/milestone the user explicitly specified, e.g. `/do-it M1`).
- **Stay scoped & lean**: Reuse existing repo helpers and conventions; subtract dead code/legacy callers in the same wave when replacing an internal API (`P4`); do not add speculative abstractions, refactor unrelated code, or auto-run `git commit`.
- **Update progress live**: Immediately mark each completed task `- [x]` in `.specs/<slug>/tasks.md` once its verification passes.

### 3. Verify by code tier (prove it works against real artifacts)
Consult [references/testing-rules.md](references/testing-rules.md) for detailed patterns and anti-patterns. Core rules:
- **Core logic / state / validation / bug fixes (`TDD`)**: Run a genuine **Red → Green → Refactor** loop. Red must fail on an assertion for missing behavior (never a syntax/import error).
- **Pure wiring / glue / route registration (`Integration` / `Build-Smoke`)**: Never write mock-heavy tautological unit tests; cover with type checks and upper-level integration tests.
- **Cross-module & real I/O boundaries (DB, HTTP, filesystem)**: Pair with real integration tests (e.g., local DB, `httptest.Server`) rather than mocks that create a green illusion (`P6`).
- **User-facing UI (`Visual-Smoke`)**: When a browser tool is available, run the app and inspect real rendered views (desktop + narrow viewport, key interactive & empty/loading/error states, zero console errors) per [references/craft/frontend-ui.md](references/craft/frontend-ui.md). If unavailable, log `Visual-Smoke: Unrun` explicitly in the final report.
- **Keep tests lean & non-redundant**: Use table-driven tests when cases share one entry point/shape (keep distinct multi-step workflows separate); extract a short file-local setup/call helper once boilerplate repeats ≥ 2 times (keep assertions in the test body); own each edge matrix at **one** layer (no cross-layer double-testing); prefer adding a row to an existing table over appending a new standalone test.
- **Cover edge & failure cases**: Never stop at the happy path; test the real branching edge/error/idempotency cases from `spec.md` with minimal assertion noise, asserting external behavior rather than internal call counts.

### 4. Enforce hard engineering guardrails
- **No test cheating**: Never force green by weakening assertions, deleting failing edge cases, or changing expected values to match buggy output.
- **No defensive error swallowing**: Never silence failures with empty `catch`, ignored errors, or fake fallback values; propagate or return explicit errors per `spec.md`.
- **Attack the Premise & Stop-Loss Circuit Breaker (`P5`)**: If the same error or failing test resists **2 attempts built on the same assumption**, stop patching symptoms — explicitly write down and test the underlying premise to locate the root cause. If **2–3 attempts** still fail OR you discover that the real codebase contradicts `design.md`/`tasks.md`, **stop immediately** and report the verified root cause or conflict to the user.
- **Record surprises for cross-session handoff**: Only when you falsify a premise (`P5`), hit a hidden repo constraint, or make an approved deviation from `tasks.md`, append 1–2 factual lines under `Implementation Notes` at the bottom of `.specs/<slug>/tasks.md` so future sessions and `/never-again` retain the lesson. Never log routine smooth tasks.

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
