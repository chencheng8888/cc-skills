# Library, SDK & CLI Craft Guide

Load whenever a task designs, implements, or reviews a reusable SDK, shared package/library, or command-line tool.

**Precedence**: Existing repository public API contracts, semantic versioning policies, and CLI flag/output conventions always override defaults below.

---

## 1. Planning Anchor (`plan-it` Mandatory)

Before coding an SDK, library, or CLI change, lock a brief **Library / CLI Anchor** in `design.md` covering:
1. **Minimal Public Surface**: Exact exported types, functions, options, or subcommands — keep internal helpers private and avoid leaking transitive dependency types across the public boundary.
2. **Error & Exit-Code Contract**: Typed/sentinel errors callers can match programmatically (libraries); deterministic non-zero exit codes, machine-readable `stdout`, and human diagnostics on `stderr` (CLIs).
3. **State, Lifecycle & Cancellation**: Explicit dependency injection (zero hidden mutable globals), explicit resource cleanup (`Close`/context manager), and `context`/signal cancellation propagation on all blocking or I/O work.
4. **Compatibility & Dependencies**: Backward-compatibility impact on existing callers and justification for any new third-party dependency (prefer standard library when practical).

---

## 2. Anti-Slop Banlist (Hard Prohibitions)

Reject common library and CLI flaws:
- **No** `os.Exit`, `sys.exit`, `panic`, or printing directly to `stdout`/`stderr` inside reusable library packages — return structured errors to the caller.
- **No** hidden package-level mutable singletons, implicit `init()` network/file side effects, or hardcoded global paths/env reads inside core logic.
- **No** thin pass-through wrapper structs/interfaces with a single implementation and no real seam (`P7`).
- **No** mixing human progress banners into machine-parseable `stdout` (e.g., `--json` output must stay valid JSON on `stdout`, diagnostics on `stderr`).
- **No** silently ignoring invalid flags, unknown config keys, or partial write failures (`P3`).

---

## 3. Boundary & Ergonomics Discipline

- **Accept narrow inputs, return clear contracts**: Depend on the smallest interface needed by the consumer rather than giant concrete clients.
- **Sensible zero values & explicit options**: Keep the happy path callable in a few lines while making timeouts, retries, and custom hooks explicitly configurable.
- **Idempotent CLI commands**: Re-running setup, sync, or migration commands should converge safely without corrupting local files or duplicating entries (`P8`).

---

## 4. Real Black-Box Verification (`do-it` & `double-check`)

Internal white-box unit tests alone do **not** prove the public contract works (`P6`). Verify only the contract surfaces this change actually touches without duplicating an exhaustive parameter matrix already covered at a pure logic seam:
- **Libraries / SDKs**: Test from an external consumer package (or strictly through public exports) covering happy path, typed error matching, cancellation/timeout, and resource cleanup.
- **CLIs / scripts**: Invoke the real command as a subprocess with representative valid, invalid, and edge-case arguments; assert exact exit code, `stdout` schema, `stderr` diagnostics, and resulting filesystem state in a temp directory.
