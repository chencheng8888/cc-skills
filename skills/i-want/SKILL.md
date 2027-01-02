---
name: i-want
description: Clarify a fuzzy requirement through focused single-question interviews and write a local engineering spec under .specs/<slug>/spec.md.
disable-model-invocation: true
---

Turn a rough idea into a scoped, verifiable engineering **Spec** saved locally under `.specs/<slug>/spec.md` before any design or code is written.

Interact with the user and author all generated documents fully in the user's current language — including all headings, table headers, and field labels (never leave English template labels inside a non-English document).

## Workflow

### 1. Gather codebase facts silently first
- Run `python3 <skill-dir>/scripts/spec_state.py status` to see active `.specs/` tasks and whether `.specs/roadmap.md` exists.
- Read relevant repository files, existing interfaces, schemas, and docs before asking anything. Never ask the user for facts that exist in the codebase.

### 2. Apply the Scope Gate (prevent system-sized specs)
- If the request spans multiple independent business domains or describes an entire system that cannot be verified in one focused delivery cycle, stop before diving into details.
- Propose a modular breakdown into phases/capabilities, write or update `.specs/roadmap.md` once the user agrees, and have the user pick **one** module to spec now. Put all remaining modules into **Non-goals (Deferred)**.

### 3. Explore boundaries with focused, single-question turns
- **Fast Track (whitelist only)**: If the user already provides a clear specification (e.g., full Issue, concrete bug repro, or a localized ≤ 2–3 file change) with **no cross-module architectural ambiguity or irreversible external contract choices** (or explicitly asks to draft the spec immediately), skip multi-round interviews — ask **0 rounds** (at most 1 round if one true ambiguity remains) and jump straight to drafting a concise `spec.md` with clear `AC-x` and **Assumptions & Defaults**. Never use Fast Track for fuzzy requirements or irreversible contracts.

Maintain an internal boundary checklist across: **Goals & Non-goals**, **Core flow & Experience (Experience First)**, **Public contracts / schemas / state transitions**, **Edge cases & failure modes** (including **empty / loading / error** states for UI), and **External dependencies**.

Follow these interview rules so the user stays focused and never gets interrogation fatigue:
- **One question per turn**: Ask only the single highest-leverage open question.
- **Native choice UI first**: Use the host's interactive picker tool (e.g., `ask_question`, `AskUserQuestion`) with a recommended option and brief rationale; fall back to a short numbered list only in text-only clients.
- **Decision Filter**: Only ask about decisions that are hard to reverse, shape external contracts or core user flows, or carry genuine ambiguity. Aim to converge in **3–7 rounds**, and honor early stop signals ("good enough, draft it").
- **Terminology Elevation (with anti-jargon-bloat)**: When the user describes a fuzzy visual feel, UX pain, or engineering instinct in plain language (e.g., "icon looks slightly off", "cards feel crowded", "don't duplicate on double-click", "stays fast with large lists"), translate it inside your options or trade-offs into the exact **constraint-bearing domain term + a brief plain-language gloss** (e.g., *Optical Alignment* — shifting an icon slightly by visual weight rather than pure math centering; *Idempotency* — safely deduplicating repeated requests). **Never** pile on buzzwords, vague style labels, or speculative architecture patterns (e.g., CQRS, microservices, glassmorphism) that do not concretely sharpen implementation or acceptance criteria.
- **Own low-impact defaults**: For routine implementation details, standard conventions, or unstated UI visual direction (e.g., matching the repo's existing UI library or choosing a clean workbench/product archetype), pick a sensible default silently and record it in the Spec's **Assumptions & Defaults** section (naming any concrete craft term with a 1-line plain gloss) so the user can skim or override it in one glance.
- **Four-element trade-offs**: Whenever comparing options, briefly cover **Background**, **Why this beats alternatives**, **Scope**, and **Impact & risks**.

### 4. Auto-save the Spec locally
As soon as core boundaries converge, do not wait for the user to remind you to write it down:
1. Choose a short kebab-case `<slug>` and run:
   ```bash
   python3 <skill-dir>/scripts/spec_state.py init <slug> --title "<Title>" --ensure-ignore
   ```
   (Uses `.git/info/exclude` in Git repos so team `.gitignore` stays clean; falls back to `.gitignore` outside Git.)
   - **Revising an existing Spec**: Reuse its existing `<slug>`, update `.specs/<slug>/spec.md` with a brief note of what changed, and reset workflow state via `python3 <skill-dir>/scripts/spec_state.py transition spec_draft --slug <slug>` so downstream planning re-aligns before more code is written.
2. Write `.specs/<slug>/spec.md` following [references/spec-template.md](references/spec-template.md). Write like a crisp engineering PRD + light technical spec — avoid verbose `As a... I want...` user story boilerplate, and pin confirmed requirements using exact constraint-bearing terms (with brief plain-language context where helpful) so downstream `/plan-it` and `/do-it` inherit verifiable anchors instead of vague adjectives.
3. Present the file path, a concise summary of key decisions and **Assumptions & Defaults**, and ask the user to approve or request edits.

## Completion criterion

Stop after saving `.specs/<slug>/spec.md` and wait for explicit user approval. Do not draft a plan or edit application code.

Once the user approves the Spec, run:
```bash
python3 <skill-dir>/scripts/spec_state.py transition spec_approved --slug <slug>
```
Then tell the user the Spec is locked and ready for `/plan-it`.
