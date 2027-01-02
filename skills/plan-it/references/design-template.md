# Design Template (`.specs/<slug>/design.md`)

Keep this focused on structural decisions that outlive individual lines of code (module boundaries, public signatures, state/data flow, invariants). **Never paste full implementation bodies here.** Skip for trivial changes.

**Language rule**: Translate every heading, table header, and field label into the user's conversation language (keep only code identifiers, file paths, API signatures, and standard abbreviations like `TDD`/`Seam`/`SSE` in English). Never mix English template labels into a Chinese document (e.g., use `设计方案`、`模块边界与深接口`、`职责与状态所有权`、`对外接口`、`复用现有能力`、`测试接缝与验证策略`、`核心取舍与否决方案` instead of `Design:`, `Responsibility & state ownership`, `Public interface`, `Reused existing helpers`).

```markdown
# Design: <Feature / Module Title>

## 1. Module Boundaries & Deep Interfaces
List the modules created or modified. For each module, state:
- **Responsibility & state ownership**: What complexity it hides and what state it owns.
- **Public interface**: Exact method/function signatures, invariants, and error modes callers rely on.
- **Reused existing helpers**: Repo utilities or patterns reused instead of reinvented.

## 2. Domain Craft Anchor *(include when touching UI, Backend/API, or Library/CLI; omit if N/A)*
- **UI Anchor** *(for frontend changes)*: Archetype (`Workbench` / `Showcase`), neutral surface + single accent color, layout hierarchy, component library policy & quota (existing repo UI library vs restrained 3-tier quota), and required states (loading / empty / error / narrow viewport).
- **API & Boundary Anchor** *(for backend/API changes)*: Endpoints/schemas, structured error & status mapping, server-side pagination bounds, transaction/idempotency rules, and outbound timeouts.
- **Library / CLI Anchor** *(for SDK, shared library, or CLI changes)*: Minimal public surface & dependencies, typed error / exit-code & `stdout`/`stderr` contract, zero hidden global state, and cancellation/timeout propagation.

## 3. Test Seams & Verification Strategy
Pin every test seam upfront so `do-it` does not re-ask; own each edge/failure matrix at **one** layer (no cross-layer double-testing):
| Seam / Boundary | What It Verifies | Verification Tier (`TDD` / `Integration` / `Visual-Smoke` / `Build-Smoke`) | Real Dependency vs Fake |
| :--- | :--- | :--- | :--- |
| `<module / endpoint>` | `<external behavior>` | `TDD` | Pure logic, no mocks |
| `<storage / HTTP boundary>` | `<end-to-end persistence or wire format>` | `Integration` | Local DB / `httptest` |
| `<web page / UI flow>` | `<rendered layout, states, console clean>` | `Visual-Smoke` | Real local dev server + browser |

## 4. Key Trade-offs & Rejected Alternatives
- **Chosen**: <Option A> — <Why it is deeper, simpler, or more extensible>
- **Rejected**: <Option B> — <Concrete flaw or fragility>

## 5. Risks & Migration Notes
- Backward compatibility, data migration, or concurrency hazards to watch during implementation.
```
