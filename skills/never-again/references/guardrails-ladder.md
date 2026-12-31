# Guardrails Ladder & Doc Hygiene (`never-again`)

Use this routing rubric to decide whether a lesson deserves a machine guardrail, an in-place doc edit, a verbal note, or deletion.

## 1. The Admission Filter (all 3 must pass)
1. **Recurrence**: Could another engineer or future agent realistically hit this exact failure mode again? (One-off typos or temporary network blips → Drop.)
2. **Proportionality**: Is the guardrail's maintenance and false-positive cost strictly lower than the harm of the bug recurring? (Heavy custom lint for a trivial mistake → Drop.)
3. **6-Month Shelf-Life**: Will this rule or decision still hold in 6 months? (Volatile file inventories, line counts, current implementation details → Drop.)

## 2. Guardrail Hardness Ladder (pick the highest viable tier)

| Tier | Mechanism | Examples | When to Choose |
| :--- | :--- | :--- | :--- |
| **1. Impossible by Construction** | Type system, enum/newtype, DB constraint, JSON Schema | Replace raw `string` status with typed enum; add DB `UNIQUE` index | Any invalid state or input that can be made unrepresentable |
| **2. Automated Static Gate** | Linter rule, custom static check, CI step | Forbid raw SQL interpolation; check generated files match source | Patterns detectable syntactically or at repo level |
| **3. Executable Test** | Regression, contract, or architecture test | Boundary test for pagination/timezone bug; module dependency check | Runtime invariants, subtle edge cases, cross-module contracts |
| **4. Durable Prose** | In-place update to `docs/` + short pointer in `AGENTS.md` | Architectural *Why*, rejected alternatives, external service gotchas | Only when judgment is required and no automated check can enforce it |

## 3. Anti-Bloat Checklist for Repo Docs
- **Never cache code facts**: Do not summarize functions, structs, or file trees an agent can read in one tool call.
- **Single source of truth**: Search `docs/` and `AGENTS.md` before writing. Update or supersede stale paragraphs instead of creating `notes-v2.md`.
- **Keep `AGENTS.md` weight-neutral**: Whenever adding a new rule or pointer, inspect existing entries to merge duplicates or prune stale rules.
- **Repo boundary**: Keep personal OS/proxy/editor quirks out of shared repositories; mention them verbally to the user instead.
