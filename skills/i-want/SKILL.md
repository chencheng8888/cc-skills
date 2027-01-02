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
Maintain an internal boundary checklist across: **Goals & Non-goals**, **Core flow & Experience (Experience First)**, **Public contracts / schemas / state transitions**, **Edge cases & failure modes** (including **empty / loading / error** states for UI), and **External dependencies**.

Follow these interview rules so the user stays focused and never gets interrogation fatigue:
- **One question per turn**: Ask only the single highest-leverage open question.
- **Native choice UI first**: Use the host's interactive picker tool (e.g., `ask_question`, `AskUserQuestion`) with a recommended option and brief rationale; fall back to a short numbered list only in text-only clients.
- **Decision Filter**: Only ask about decisions that are hard to reverse, shape external contracts or core user flows, or carry genuine ambiguity. Aim to converge in **3–7 rounds**, and honor early stop signals ("good enough, draft it").
- **Own low-impact defaults**: For routine implementation details, standard conventions, or unstated UI visual direction (e.g., matching the repo's existing UI library or choosing a clean workbench/product archetype), pick a sensible default silently and record it in the Spec's **Assumptions & Defaults** section so the user can skim or override it in one glance.
- **Four-element trade-offs**: Whenever comparing options, briefly cover **Background**, **Why this beats alternatives**, **Scope**, and **Impact & risks**.

### 4. Auto-save the Spec locally
As soon as core boundaries converge, do not wait for the user to remind you to write it down:
1. Choose a short kebab-case `<slug>` and run:
   ```bash
   python3 <skill-dir>/scripts/spec_state.py init <slug> --title "<Title>" --ensure-ignore
   ```
   (Uses `.git/info/exclude` in Git repos so team `.gitignore` stays clean; falls back to `.gitignore` outside Git. If continuing an existing draft, reuse its slug.)
2. Write `.specs/<slug>/spec.md` following [references/spec-template.md](references/spec-template.md). Write like a crisp engineering PRD + light technical spec — avoid verbose `As a... I want...` user story boilerplate.
3. Present the file path, a concise summary of key decisions and **Assumptions & Defaults**, and ask the user to approve or request edits.

## Completion criterion

Stop after saving `.specs/<slug>/spec.md` and wait for explicit user approval. Do not draft a plan or edit application code.

Once the user approves the Spec, run:
```bash
python3 <skill-dir>/scripts/spec_state.py transition spec_approved --slug <slug>
```
Then tell the user the Spec is locked and ready for `/plan-it`.
