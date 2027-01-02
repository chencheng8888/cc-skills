# Backend & API Craft Guide

Load whenever a task designs, implements, or reviews HTTP/RPC endpoints, service layers, persistence boundaries, or background/async backend workflows.

**Precedence**: Existing repository API envelopes, error codes, and architectural conventions (e.g., team Schema docs or OpenAPI specs) always override defaults below.

---

## 1. Planning Anchor (`plan-it` Mandatory)

Before coding backend endpoints or persistence changes, lock a brief **API & Boundary Anchor** in `design.md` covering:
1. **Contract & Semantics**: Exact routes/methods or RPC signatures, request/response schemas, and explicit field nullability/defaults.
2. **Error & Status Mapping**: Unified structured error payload (`code`, `message`, optional `details`/request ID) mapped to accurate HTTP/RPC status codes (`400` validation, `401` unauthenticated, `403` forbidden, `404` missing, `409` conflict, `422` semantic rule, `429` rate limit, `5xx` internal).
3. **Pagination & Query Bounds**: Every list endpoint defines server-side pagination (`page` / `page_size` or cursor, returning `total` / `next_cursor`) with a hard max page size cap and deterministic sort order.
4. **Write Safety & Idempotency**: Transaction boundaries, unique constraints, and idempotency keys/replay semantics for retried writes or state transitions.
5. **Timeouts & Resource Limits**: Explicit context deadlines on all outbound DB/HTTP/RPC calls and bounded payload/concurrency limits.

---

## 2. Anti-Slop Banlist (Hard Prohibitions)

Reject common "blank-slate AI" backend flaws:
- **No** returning HTTP `200 OK` with an error body (unless an explicit existing repo protocol requires it).
- **No** fetching full tables and paginating/filtering in memory or on the frontend.
- **No** outbound HTTP, RPC, or DB queries without a timeout/context deadline.
- **No** N+1 database queries inside loops or unbounded in-memory maps/caches without eviction/size limits.
- **No** leaking raw SQL errors, stack traces, or internal host details in external API responses.
- **No** silent fallback values or swallowed errors on write/persistence paths.

---

## 3. Boundary, State & Concurrency Discipline

- **Validate once at the edge**: Parse, normalize, and validate external input at the transport handler into strict domain types (`P3`). Reject unknown or malformed fields early instead of letting bad values travel deep into business logic.
- **Separate authn from authz**: Verify both who the caller is and whether they own or may act on the target resource — never rely solely on client-supplied user/tenant IDs.
- **Atomic writes & clean concurrency**: Keep multi-step mutations inside a transaction (or explicit saga/outbox); prevent lost updates with optimistic locking, atomic SQL updates, or clear state-machine preconditions (`P2`).
- **Idempotent retries**: Ensure duplicate create/update/callback requests converge safely without duplicate rows or partial state (`P8`).

---

## 4. Real Integration Verification (`do-it` & `double-check`)

Unit tests over mocked repositories do **not** prove an API or query actually works (`P6`).
- Exercise real transport + persistence boundaries (`httptest.Server`, local DB, or ephemeral test containers) **only for the contract surfaces this change actually touches** — do not duplicate a full validation matrix already covered at a pure unit seam:
  1. Real JSON/Protobuf wire serialization, field tags, and required/optional validation errors.
  2. Accurate status codes and structured error bodies for invalid input, authz denial, not-found, and conflict cases.
  3. Server-side pagination boundaries (empty set, page 1, last page, oversized `page_size` clamping, stable sort).
  4. Idempotent replay and transactional rollback on failure.
- If a real database or external dependency is unavailable locally, explicitly report the gap under **Unrun / Risks** — never present mocked unit tests as end-to-end integration proof.
