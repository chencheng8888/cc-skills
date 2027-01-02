---
name: double-check
description: Run an independent two-axis review (Spec compliance + Engineering & Lean quality), save findings to review.md, and fix only user-confirmed items with tracked verification.
disable-model-invocation: true
---

Audit the current changes along two independent axes with fresh eyes, report actionable findings first without touching code, and apply root-cause fixes only after the user confirms which items to fix.

Interact with the user and write `review.md` fully in the user's current language — including all headings, table headers, and field labels (never leave English template labels inside a non-English document).

## Pass 1: Independent Two-Axis Review (Read-Only)

### 1. Resolve scope and Spec context
Run:
```bash
python3 <skill-dir>/scripts/spec_state.py gate review [--slug <slug>]
```
- `mode: "spec_linked"`: Load `.specs/<slug>/spec.md`, `design.md` (if present), and `tasks.md`.
- `mode: "standalone"`: No active `.specs/` task exists — run the **Engineering & Lean** axis only and state clearly that no Spec was attached.
- **Diff target**: When `mode: "spec_linked"` and `git.base_commit_valid` is `true`, scope the diff from `git.base_commit` to the current working tree (`git diff <base_commit>` plus untracked files) so earlier unrelated commits on long-lived branches are excluded. Otherwise (standalone mode, or after a rebase invalidates `base_commit`), default to uncommitted changes plus the current branch diff against its base branch (or the explicit commit/branch/PR the user named). Verify the diff is non-empty before spawning reviewers.

### 2. Run both axes in parallel with fresh context
Whenever the host supports subagents, spawn **two independent fresh-context subagents in parallel** so implementation bias does not leak into review (if subagents are unavailable, run the two passes sequentially with explicit separation):

- **Axis A — Spec Compliance** (skip in `standalone` mode):
  - Check every `AC-x`, contract, and failure mode in `spec.md` (plus seams in `design.md`).
  - Report: (a) missing or partial requirements, (b) semantic mismatches or edge-case gaps, (c) out-of-scope edits (scope creep), and (d) weak/cheated tests that fail to verify the Spec. Quote the Spec line for each finding.
- **Axis B — Engineering & Lean Quality**:
  - Read the diff **and connected code** — grep callers and callees of every changed symbol and trace the real data flow.
  - Load [references/principles.md](references/principles.md) and **only the domain craft guide(s) matching the diff** ([references/craft/frontend-ui.md](references/craft/frontend-ui.md) for UI changes, [references/craft/backend-api.md](references/craft/backend-api.md) for backend/API changes, [references/craft/library-cli.md](references/craft/library-cli.md) for SDK/library/CLI changes).
  - Inspect in strict on-call priority order:
    1. **Bug** (wrong output, crash, off-by-one, broken caller, partial fix)
    2. **Safety & Data Loss** (security flaws, authz gaps, swallowed errors, unsafe write ordering)
    3. **Concurrency & Scale** (races, unbounded growth, N+1, shared-state hazards)
    4. **Missing Test on Risky Logic** (untested branch, parser, money/security/write path, bug fix, or missing real artifact proof `P6`)
    5. **Performance** (meaningful slowdowns)
    6. **UX / Domain Craft & Principles** (concrete violations of matched `craft/*.md` or `principles.md`: AI-slop clichés, missing empty/loading/error states, mixed UI libraries, unverified component APIs, broken visual alignment, non-idempotent retries, or API contract/pagination violations)
    7. **Lean & Repo Standards** (dead code, speculative abstractions/YAGNI, reinvented repo helpers, high reader load `P7`, functions mixing unrelated jobs, **test bloat** — repeated setup ≥ 2 times without a local helper, cross-layer double-testing of the same matrix, vertical sprawl that belongs in a table, or append-only fragmented regression tests — or violations of documented repo standards)

### 3. Apply the noise filter & write `review.md`
Before reporting any finding, verify:
- It has a **concrete triggering input, broken caller, or verified unused/redundant code** (re-read the real lines to be certain). Drop vague "consider..." remarks and style nitpicks already enforced by linters.
- **Name the standard term + plain-language impact**: Whenever a finding reflects a named engineering or craft defect (e.g., *Optical Alignment*, *Layout Shift / CLS*, *N+1 query*, *Idempotency*, *Optimistic Locking*), state the exact standard term in the finding title or description and pair it with one plain-language sentence explaining what breaks or looks wrong to a user. Never use jargon without plain impact, and never invent buzzwords for ordinary bugs.
- Keep **Spec Axis** and **Engineering & Lean Axis** under separate headings (never merge or rerank across axes) while numbering findings **continuously (`1, 2, 3...`) across the whole report** so the user can pick by number.

If `spec_linked`, write the report to `.specs/<slug>/review.md` using [references/review-template.md](references/review-template.md) with an open status marker (`- **Status**: OPEN` or localized `- **状态**：待修复`) on each finding. If the task is currently in `in_progress`, also run `python3 <skill-dir>/scripts/spec_state.py transition reviewing --slug <slug>` (metadata only — never edit application code in Pass 1).

Present the report concisely and **STOP** — never modify code in Pass 1. Let the user confirm which numbered items to fix (using the host's interactive multi-select picker when helpful, or letting them reply e.g. "fix 1 and 3").

## Pass 2: Fix & Tracked Verification (Only After Confirmation)

1. For each approved finding:
   - Reproduce bugs/gaps with a genuine red test first (**prefer adding a row to an existing table-driven test and reusing local helpers** over appending a brand-new standalone function), apply the smallest root-cause fix, and verify green.
   - Re-run the full verification suite (tests, type-check, lint/build).
2. Update `.specs/<slug>/review.md` (if `spec_linked`): mark each finding resolved (`- **Status**: FIXED` / `SKIPPED` / `WONTFIX`, or localized `- **状态**：已修复` / `已跳过` / `不修复`) with file link and test evidence.
3. Update workflow state (if `spec_linked`):
   - Only when no `OPEN` or unparsed findings remain **and** `tasks.md` has zero unchecked `- [ ]` tasks, run:
     ```bash
     python3 <skill-dir>/scripts/spec_state.py transition ready_to_archive --slug <slug>
     ```
   - If unchecked milestones remain in `tasks.md` (incremental milestone review), transition back to `in_progress` instead:
     ```bash
     python3 <skill-dir>/scripts/spec_state.py transition in_progress --slug <slug>
     ```

## Completion criterion

- **Pass 1**: Every finding is verified against read code with a concrete case; zero code edits made; report saved to `review.md` (when `spec_linked`).
- **Pass 2**: Present a concise **item-by-item verification table** mapping every finding number to its fix status (with clickable file links) and test coverage, followed by a brief plain-language takeaway, exact verification commands run, and a pointer to `/never-again`.
