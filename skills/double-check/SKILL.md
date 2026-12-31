---
name: double-check
description: Run an independent two-axis review (Spec compliance + Engineering & Lean quality), save findings to review.md, and fix only user-confirmed items with tracked verification.
disable-model-invocation: true
---

Audit the current changes along two independent axes with fresh eyes, report actionable findings first without touching code, and apply root-cause fixes only after the user confirms which items to fix.

Interact with the user and write `review.md` in the user's current language.

## Pass 1: Independent Two-Axis Review (Read-Only)

### 1. Resolve scope and Spec context
Run:
```bash
python3 <skill-dir>/scripts/spec_state.py gate review [--slug <slug>]
```
- `mode: "spec_linked"`: Load `.specs/<slug>/spec.md`, `design.md` (if present), and `tasks.md`.
- `mode: "standalone"`: No active `.specs/` task exists — run the **Engineering & Lean** axis only and state clearly that no Spec was attached.
- **Diff target**: Default to uncommitted changes plus the current branch diff against its base branch (or the explicit commit/branch/PR the user named). Verify the diff is non-empty before spawning reviewers.

### 2. Run both axes in parallel with fresh context
Whenever the host supports subagents, spawn **two independent fresh-context subagents in parallel** so implementation bias does not leak into review (if subagents are unavailable, run the two passes sequentially with explicit separation):

- **Axis A — Spec Compliance** (skip in `standalone` mode):
  - Check every `AC-x`, contract, and failure mode in `spec.md` (plus seams in `design.md`).
  - Report: (a) missing or partial requirements, (b) semantic mismatches or edge-case gaps, (c) out-of-scope edits (scope creep), and (d) weak/cheated tests that fail to verify the Spec. Quote the Spec line for each finding.
- **Axis B — Engineering & Lean Quality**:
  - Read the diff **and connected code** — grep callers and callees of every changed symbol and trace the real data flow.
  - Inspect in strict on-call priority order:
    1. **Bug** (wrong output, crash, off-by-one, broken caller, partial fix)
    2. **Safety & Data Loss** (security flaws, swallowed errors, unsafe write ordering)
    3. **Concurrency & Scale** (races, unbounded growth, N+1, shared-state hazards)
    4. **Missing Test on Risky Logic** (untested branch, parser, money/security/write path, or bug fix)
    5. **Performance** (meaningful slowdowns)
    6. **Lean & Repo Standards** (dead code, speculative abstractions/YAGNI, reinvented repo helpers, functions mixing unrelated jobs, or violations of documented repo standards)

### 3. Apply the noise filter & write `review.md`
Before reporting any finding, verify:
- It has a **concrete triggering input, broken caller, or verified unused/redundant code** (re-read the real lines to be certain). Drop vague "consider..." remarks and style nitpicks already enforced by linters.
- Keep **Spec Axis** and **Engineering & Lean Axis** under separate headings (never merge or rerank across axes) while numbering findings **continuously (`1, 2, 3...`) across the whole report** so the user can pick by number.

If `spec_linked`, write the report to `.specs/<slug>/review.md` using [references/review-template.md](references/review-template.md) with `- **Status**: OPEN` on each finding.

Present the report concisely and **STOP** — never modify code in Pass 1. Let the user confirm which numbered items to fix (using the host's interactive multi-select picker when helpful, or letting them reply e.g. "fix 1 and 3").

## Pass 2: Fix & Tracked Verification (Only After Confirmation)

1. For each approved finding:
   - Reproduce bugs/gaps with a genuine red test first, apply the smallest root-cause fix, and verify green.
   - Re-run the full verification suite (tests, type-check, lint/build).
2. Update `.specs/<slug>/review.md` (if `spec_linked`): mark each finding `- **Status**: FIXED` (with file link + test evidence) or `- **Status**: SKIPPED` / `WONTFIX` per user decision.
3. If no `OPEN` findings remain, run:
   ```bash
   python3 <skill-dir>/scripts/spec_state.py transition ready_to_archive --slug <slug>
   ```

## Completion criterion

- **Pass 1**: Every finding is verified against read code with a concrete case; zero code edits made; report saved to `review.md` (when `spec_linked`).
- **Pass 2**: Present a concise **item-by-item verification table** mapping every finding number to its fix status (with clickable file links) and test coverage, followed by a brief plain-language takeaway, exact verification commands run, and a pointer to `/never-again`.
