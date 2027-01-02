# Tasks Template (`.specs/<slug>/tasks.md`)

Keep every task concrete, checkable, and mapped to Spec acceptance criteria so `do-it` can check off `- [x]` as it progresses.

**Language rule**: Translate every heading, table header, and field label into the user's conversation language (keep only code identifiers, file paths, commands, and standard tags like `AC-1`/`TDD` in English). Never mix English template labels into a Chinese document (e.g., use `任务清单`、`里程碑 1`、`目标`、`涉及文件`、`覆盖验收`、`验证方式`、`覆盖自检` instead of `Tasks:`, `Milestone 1`, `Goal`, `Files`, `Covers`, `Verify`).

```markdown
# Tasks: <Feature / Module Title>

> Spec: `spec.md` | Design: `design.md` (or `skipped (trivial scope)`)
> Baseline verify command(s): `<exact test / typecheck / lint / build commands verified in repo>`

## Milestone 1: <Minimal End-to-End Vertical Slice>
- [ ] **1.1 <Task title>**
  - **Goal**: <Observable behavior or contract delivered>
  - **Files**: `<path/to/file1>`, `<path/to/file2>`
  - **Covers**: `AC-1`, `AC-2`
  - **Verify (`TDD` | `Integration` | `Visual-Smoke` | `Build-Smoke`)**: <Exact seam, table-driven cases, integration path, or visual check command>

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

## Implementation Notes *(leave empty unless a surprise happens)*
*(Append 1–2 factual lines only when `do-it` falsifies a premise (`P5`), hits a hidden codebase constraint, or makes a confirmed plan deviation — never log routine smooth tasks.)*
```
