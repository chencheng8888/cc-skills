---
name: plan-it
description: Turn an approved .specs/<slug>/spec.md into a deep-module design (design.md) and a trackable, milestone-sliced task list (tasks.md).
disable-model-invocation: true
---

Convert an approved **Spec** into an extensible module design (`design.md`) and an ordered, checkable execution plan (`tasks.md`) under `.specs/<slug>/`.

Interact with the user and author all generated documents fully in the user's current language — including all headings, table headers, and field labels (never leave English template labels inside a non-English document).

## Workflow

### 1. Run the prerequisite gate
Run:
```bash
python3 <skill-dir>/scripts/spec_state.py gate plan [--slug <slug>]
```
- If the gate fails because multiple active specs exist, ask the user which slug to target (via native picker).
- If `spec.md` is missing or still `spec_draft`, stop and get the Spec finalized/approved first.

### 2. Inspect the real codebase baseline
Read `.specs/<slug>/spec.md` along with the actual files, callers, existing helpers, docs/ADRs, and test setup that this change will touch. Never invent file paths, helper names, or test commands.

### 3. Design deep modules & domain anchors (`design.md`)
Before slicing tasks, load [references/principles.md](references/principles.md) and **only the domain craft guide(s) matching this task**:
- UI / frontend layout, styling, or interactive components → read [references/craft/frontend-ui.md](references/craft/frontend-ui.md) and pin a concise **UI Anchor** in `design.md` (archetype, color/type discipline, component library strategy & quota, and state matrix).
- HTTP/RPC APIs, backend services, or persistence boundaries → read [references/craft/backend-api.md](references/craft/backend-api.md) and pin a concise **API & Boundary Anchor** in `design.md` (contract, error/status mapping, server-side pagination, idempotency, and timeouts).
- SDKs, shared libraries, or CLI tools → read [references/craft/library-cli.md](references/craft/library-cli.md) and pin a concise **Library / CLI Anchor** in `design.md` (minimal public surface, error/exit-code contract, zero hidden global state, and black-box verification).

Design a shape that stays easy to extend without over-engineering:
- **Contracts over code dumps**: Keep `design.md` strictly to module boundaries, public signatures, state/data flow, and invariants — **never paste full function implementations** into `design.md`.
- **Deep modules over shallow wrappers**: Hide complexity behind small, stable interfaces. Apply the **deletion test** — if deleting a proposed layer just leaves clean callers, delete the layer.
- **Model the domain & guard boundaries**: Prefer explicit state machines, typed models, or lookup tables over scattered conditionals (`P2`); validate external input at boundaries and trust internal types (`P3`); delete dead weight before adding (`P4`).
- **Real seams only**: Introduce an interface or seam only where real variation exists or where behavior must be tested cleanly at a public boundary. Prefer existing repo seams and helpers over new ones.
- **Single state ownership**: Each piece of mutable state has one clear owner and one way to mutate.
- **Compare shapes when non-trivial**: If module boundaries or data ownership have meaningful trade-offs, compare two concise shapes (Background / Why this beats alternatives / Scope / Impact & risks) and confirm via native picker, one question at a time.

Write `.specs/<slug>/design.md` using [references/design-template.md](references/design-template.md). For trivial single-file changes with no structural or UI/API choices, keep `design.md` to a brief 5-line note or explicitly mark `design.md: skipped (trivial scope)` at the top of `tasks.md`.

### 4. Slice into a trackable `tasks.md`
Write `.specs/<slug>/tasks.md` following [references/tasks-template.md](references/tasks-template.md):
- **Vertical slices first**: Group tasks into small **Milestones** where each milestone delivers a compilable, verifiable end-to-end slice rather than horizontal layer dumps. (Exception: for wide mechanical refactors, use **expand → batch-migrate → contract** so every step stays green.)
- **Bind every task explicitly**: Give each task a checkbox (`- [ ] 1.1 ...`), concrete goal, exact target files, Spec coverage (`Covers: AC-x`), and **Verification Tier** (`TDD` / `Integration` / `Visual-Smoke` / `Build-Smoke`) plus exact seam/test target so `do-it` can start immediately without re-asking.
- **Verify 100% Spec coverage**: Confirm every `AC-x` and critical failure mode from `spec.md` maps to at least one task, and flag any missing test fixture or external dependency upfront.
- **Incremental replanning (on rework)**: When re-running `/plan-it` after a mid-flight Spec or Design change, **preserve still-valid checked `- [x]` tasks** in `tasks.md` and only add, revise, or strike through affected tasks instead of wiping completed progress.

### 5. Update state and wait for approval
Run:
```bash
python3 <skill-dir>/scripts/spec_state.py transition plan_draft --slug <slug>
```
Present the paths (`design.md`, `tasks.md`), milestone overview, and any flagged dependencies.

## Completion criterion

Stop after presenting the plan and wait for explicit user approval. Do not edit application code.

Once approved, run:
```bash
python3 <skill-dir>/scripts/spec_state.py transition plan_approved --slug <slug>
```
Then tell the user the plan is locked and ready for `/do-it` (or `/do-it M1` to run a single milestone).
