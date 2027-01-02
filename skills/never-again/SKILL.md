---
name: never-again
description: Distill high-value lessons into automated guardrails and concise repo docs, avoid AGENTS.md bloat, and safely archive .specs/<slug>/ into .specs/archive/.
disable-model-invocation: true
---

Turn hard-won structural lessons from the completed task into durable **automated guardrails** and **lean single-source-of-truth docs**, then safely archive `.specs/<slug>/`.

Interact with the user in the user's current language.

## Workflow

### 1. Gather raw material from `.specs/` and the session
Run:
```bash
python3 <skill-dir>/scripts/spec_state.py status [--slug <slug>]
```
Read `.specs/<slug>/` artifacts (`spec.md`, `design.md`, `tasks.md` including any `Implementation Notes`, and `review.md`) alongside bugs hit and architectural decisions settled during the task.

### 2. Filter ruthlessly (prevent bloat and fake lessons)
Apply [references/guardrails-ladder.md](references/guardrails-ladder.md) to every candidate item:
- **Recurrence × Impact × 6-Month Shelf-Life**: Keep only structural lessons that will still matter in 6 months and would prevent a real repeat mistake. Drop one-off typos, transient hiccups, and volatile code inventories (file lists or struct fields that drift on the next refactor).
- **Zero-addition is valid and encouraged**: If the task ran smoothly with no structural pitfall or doc drift, say so plainly and move straight to archiving — never invent filler lessons just to show work.
- **Project vs Personal boundary**: Only repo-shared guardrails and decisions belong in the repository. Keep personal machine quirks, proxy/OS issues, or personal skill tweaks as verbal notes only — never write them into team repos.

### 3. Shift left first, then edit existing docs in place
Route each surviving item to the **hardest practical enforcement tier** (never write prose for what a machine can check):
1. **Type / Compile-time / Schema constraint**
2. **Linter / Static check / CI gate**
3. **Contract, architecture, or regression test**
4. **Repository docs (`docs/` / `AGENTS.md`)** — only for architectural *Why*, non-obvious invariants, or stable external contracts that cannot be machine-enforced.

When proposing doc updates:
- Search existing `AGENTS.md` and `docs/` first. **Edit the existing authoritative document in place** rather than creating duplicate notes that split truth.
- Protect `AGENTS.md` from becoming a dumping ground: keep only high-frequency hard rules and short pointers to `docs/`. Before adding any line, check whether an outdated line can be **merged, replaced, or deleted** (never append-only).

### 4. Confirm before writing, then verify
Present a concise review list grouped into:
- **Proposed Guardrails** (Tier 1–3, target file, why it prevents recurrence)
- **Proposed Doc Updates** (in-place edit / merge / delete, target file)
- **Dropped / Verbal-Only Notes** (brief reason why not written to repo)

Wait for explicit user approval before modifying any repo file. After applying approved edits, run relevant tests/checks to verify green.

### 5. Safely archive `.specs/<slug>/`
If an active `.specs/<slug>/` task exists, run:
```bash
python3 <skill-dir>/scripts/spec_state.py gate archive [--slug <slug>]
```
- If the gate reports unchecked tasks in `tasks.md` or `OPEN` findings in `review.md`, **stop and ask the user** whether to finish them or intentionally abandon and force-archive.
- Archive by moving into `.specs/archive/<YYYYMMDD>-<slug>/` (never `rm -rf`):
  ```bash
  python3 <skill-dir>/scripts/spec_state.py archive [--slug <slug>] [--force]
  ```
- If `.specs/roadmap.md` exists, mark the archived module as completed there so multi-module progress stays accurate.

## Completion criterion

Every surviving structural lesson is encoded at its hardest practical tier (or cleanly confirmed as zero-addition), existing docs remain a single lean source of truth, verification checks are green, and the completed `.specs/<slug>/` directory is safely archived.
