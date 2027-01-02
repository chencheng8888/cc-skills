# Testing & Verification Rules (`do-it`)

Apply the verification tier that matches what the code actually does so every test earns its maintenance cost.

## 1. Verification Tiers

| Code Category | Tier | What to Write | What to Avoid |
| :--- | :--- | :--- | :--- |
| Business rules, parsers, state machines, validators, bug fixes | `TDD` | Genuine Red → Green → Refactor at the public seam; cover edge/failure matrix | Testing private helpers or asserting internal call order |
| Pure wiring (DI setup, `main` assembly, route tables, thin config plumbing) | `Integration` / `Build-Smoke` | Type-check + upper-layer integration test exercising the real wired path | Mock-heavy unit tests that only assert mock A returned A |
| Real I/O boundaries (SQL queries, HTTP clients/handlers, file serialization) | `Integration` | Real local DB / `httptest.Server` / temp dir verifying schema, tags, and transactions | Mocking the entire boundary and assuming SQL/JSON tags match reality |
| User-facing UI layout, styles, and interactive views | `Visual-Smoke` | Build/type-check + real rendered inspection in a browser (desktop/narrow, key states, console clean); mark `Unrun` explicitly if no browser tool exists | Shipping UI from build success alone without checking actual rendering or empty/error states |
| Pure config, schemas, or documentation | `Build-Smoke` | Build, lint, or schema validation | Forced unit tests that mirror static constants |

## 2. Table-Driven Tests vs Scenario Tests

- **Use table-driven tests** (Go `[]struct` + `t.Run`, TS `test.each`, Python `@pytest.mark.parametrize` / `subTest`) when testing one entry point — or the same 1–2 step flow differing only in input and expected outcome — across multiple cases. This avoids copy-pasted test explosion.
- **Use standalone named scenario tests** only for distinct multi-step stateful flows (e.g., create → pay → timeout cancel → verify rollback). Do not cram multi-step workflows into a table stuffed with conditional `if` flags and setup hooks.

## 3. Lean Test Structure (Control Maintenance Cost)

- **Rule of Two for setup/call helpers**: Once the same setup or invocation boilerplate (temp repo, DB/`httptest` bootstrap, fixture seeding, request builder) repeats **≥ 2 times**, extract a short file-local helper with sensible defaults and targeted overrides. Keep helpers purely mechanical (setup/invoke only) — keep assertions inside each test body so failures point straight to the failing line (`P7`).
- **Minimal assertion surface**: Assert only the observable contract relevant to the case (prefer compact struct/subset equality over line-by-line assertions on unrelated fields); skip noisy `// Arrange / Act / Assert` banner comments.
- **Don't double-test across layers**: Own each edge/failure matrix at **one** appropriate layer. If pure unit tests already cover the parameter/validation matrix, integration tests only verify real wiring + representative error mapping; if a real integration boundary already proves the rule directly, skip redundant unit tests.
- **Merge before appending**: When adding new task cases or bug-fix regressions, append a row to an existing table-driven test whenever the entry point and assertion shape match instead of appending another standalone test function.

## 4. Anti-Patterns to Reject

1. **Fake Red**: Red fails due to compile error, missing import, or nil panic in test setup rather than the missing behavior. Fix setup first so Red proves the assertion catches the missing behavior.
2. **Tautological Assertion**: Recomputing the expected value with the same logic as the implementation (`expect(f(x)).toBe(f_formula(x))`). Expected values must come from independent literals or the Spec.
3. **Mock Drift**: A mock returns shapes or errors the real dependency never produces. Ground boundary fakes in real contracts, types, or recorded responses.
4. **Process-Coupled Brittle Tests**: Asserting exact internal call counts (`calledOnceWith`) instead of observable outputs and persisted state. Refactoring internal queries must not break tests when behavior is unchanged.
5. **Happy-Path Tunnel Vision**: Writing 3 variations of valid input while skipping empty/zero/max-boundary, invalid auth, duplicate/idempotent retry, and upstream failure paths.
6. **Setup Copy-Paste & Vertical Sprawl**: Repeating 5+ lines of identical setup across tests, writing separate long functions for minor input variants, or asserting every unrelated field vertically.
7. **Cross-Layer Double-Testing**: Re-running the same full edge/validation matrix in both unit tests and integration tests instead of owning the matrix at a single layer.
