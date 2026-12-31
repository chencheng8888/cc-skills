# Design Template (`.specs/<slug>/design.md`)

Keep this focused on structural decisions that outlive individual lines of code. Skip for trivial changes.

```markdown
# Design: <Feature / Module Title>

## 1. Module Boundaries & Deep Interfaces
List the modules created or modified. For each module, state:
- **Responsibility & state ownership**: What complexity it hides and what state it owns.
- **Public interface**: Exact method/function signatures, invariants, and error modes callers rely on.
- **Reused existing helpers**: Repo utilities or patterns reused instead of reinvented.

## 2. Test Seams & Verification Strategy
Pin every test seam upfront so `do-it` does not re-ask:
| Seam / Boundary | What It Verifies | Verification Tier (`TDD` / `Integration` / `Build-Smoke`) | Real Dependency vs Fake |
| :--- | :--- | :--- | :--- |
| `<module / endpoint>` | `<external behavior>` | `TDD` | Pure logic, no mocks |
| `<storage / HTTP boundary>` | `<end-to-end persistence or wire format>` | `Integration` | Local DB / `httptest` |

## 3. Key Trade-offs & Rejected Alternatives
- **Chosen**: <Option A> — <Why it is deeper, simpler, or more extensible>
- **Rejected**: <Option B> — <Concrete flaw or fragility>

## 4. Risks & Migration Notes
- Backward compatibility, data migration, or concurrency hazards to watch during implementation.
```
