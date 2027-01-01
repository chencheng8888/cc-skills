# Engineering Principles (`cc-skills`)

High-leverage engineering and product principles that complement the 5-step workflow. Load on demand at design, implementation, and review checkpoints — apply only the rules relevant to the current task.

## 1. Experience First (`P1`)
When implementation convenience conflicts with user experience, choose experience.
- Ship fewer polished capabilities over more rough ones.
- "User" includes the end user (UI), the caller (API/SDK), and the next engineer reading the code.
- Sweat the details that users actually feel: clear error messages, complete empty/loading/error states, sensible defaults, and predictable flows.

## 2. Model the Domain (`P2`)
When logic branches repeatedly on state combinations or repeats shape assumptions across files, encode the domain in data structures rather than scattered conditionals.
- Prefer explicit state machines, discriminated unions / enums, lookup tables, or registries over tangled `if/else` chains and boolean flag soup.
- Make valid transitions obvious in one place.

## 3. Boundary & Type Discipline (`P3`)
Validate and parse untrusted data strictly at system boundaries (HTTP, CLI, files, external APIs, env vars) into well-typed domain structures.
- Inside the boundary, trust validated types instead of scattering redundant null checks.
- Make illegal states unrepresentable where the type system allows; never mask invalid states with fake default values.

## 4. Subtract Before Adding (`P4`)
Before layering new code onto a messy area, remove dead weight first.
- When replacing an internal API or legacy path, migrate all callers and delete the old path in the same change — do not leave half-migrated compatibility shims behind "just in case".

## 5. Attack the Premise (`P5`)
When two attempts built on the same assumption fail the same test or gate, stop patching symptoms.
- Write down the hidden premise explicitly, test or falsify it directly, and fix the first place the system went wrong.

## 6. Prove It Works (`P6`)
Verify against the real running artifact rather than proxies ("it compiles", "mocks pass").
- UI changes: inspect real rendered views and interactive states in a browser when available.
- API / I/O changes: hit real local endpoints, DB, or filesystem boundaries.
- CLI / script changes: execute the real command with representative and failure inputs.

## 7. Minimize Reader Load (`P7`)
Optimize for the next human reading the main flow top-to-bottom.
- Collapse single-caller pass-through wrappers, shrink mutable state scope, and keep side effects explicit instead of hiding behavior behind clever indirection.

## 8. Make Operations Idempotent (`P8`)
For commands, migrations, lifecycle steps, background jobs, and retried write endpoints, design execution so repeated runs converge to the same end state without corrupting data or duplicating side effects.

---

## Stage Trigger Matrix

| Stage | Primary Principles to Enforce |
| :--- | :--- |
| **`plan-it`** | `P1` Experience First, `P2` Model the Domain, `P3` Boundary & Type, `P4` Subtract Before Adding, `P7` Minimize Reader Load, `P8` Idempotency |
| **`do-it`** | `P3` Boundary & Type, `P4` Subtract Before Adding, `P5` Attack the Premise, `P6` Prove It Works, `P8` Idempotency |
| **`double-check`** | `P1` Experience First, `P2` Model the Domain, `P3` Boundary & Type, `P6` Prove It Works, `P7` Minimize Reader Load |
