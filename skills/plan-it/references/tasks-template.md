# Tasks Template (`.specs/<slug>/tasks.md`)

Keep every task concrete, checkable, and mapped to Spec acceptance criteria so `do-it` can check off `- [x]` as it progresses.

```markdown
# Tasks: <Feature / Module Title>

> Spec: `spec.md` | Design: `design.md` (or `skipped (trivial scope)`)
> Baseline verify command(s): `<exact test / typecheck / lint / build commands verified in repo>`

## Milestone 1: <Minimal End-to-End Vertical Slice>
- [ ] **1.1 <Task title>**
  - **Goal**: <Observable behavior or contract delivered>
  - **Files**: `<path/to/file1>`, `<path/to/file2>`
  - **Covers**: `AC-1`, `AC-2`
  - **Verify (`TDD` | `Integration` | `Build-Smoke`)**: <Exact seam, table-driven cases or integration path, and command>

- [ ] **1.2 <Task title>**
  - **Goal**: ...
  - **Files**: ...
  - **Covers**: `AC-3`
  - **Verify (`Integration`)**: ...

## Milestone 2: <Core Branches & Edge Cases>
- [ ] **2.1 <Task title>**
  - **Goal**: ...
  - **Files**: ...
  - **Covers**: `AC-4`, Edge cases (empty/timeout/idempotency)
  - **Verify (`TDD`)**: ...

## Coverage Check
- **Spec coverage**: Confirm all `AC-1..N` in `spec.md` are mapped above.
- **External dependencies / fixtures**: <None, or list clearly>
```
