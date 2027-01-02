# Review Template (`.specs/<slug>/review.md`)

**Language rule**: Translate every heading, table header, and field label into the user's conversation language (keep only code identifiers, file paths, and standard abbreviations like `AC-1`/`Lean` in English). Never mix English template labels into a Chinese document (e.g., use `审查报告`、`改动摘要`、`轴 A：需求契约审查`、`轴 B：工程与精简审查`、`状态`、`严重度`、`现状说明`、`问题与影响`、`最小修复建议`、`结论`、`核销汇总`).

**Machine-parsed status marker**: Keep the status bullet format `- **Status**: OPEN|FIXED|SKIPPED|WONTFIX` (English) or `- **状态**：待修复|已修复|已跳过|不修复` (Chinese) so `scripts/spec_state.py` accurately tracks unresolved findings before archiving.

```markdown
# Review: <Feature / Branch Title>

**What this change does**: <2–3 plain sentences summarizing the change and assumed load/context.>

## Axis A: Spec Compliance
*(Omit findings if none, or state "Standalone mode — no Spec attached.")*

### 1. <Short finding title> (`path/to/file:L10-L25`)
- **Status**: OPEN
- **Severity**: Must fix | Should fix | Nice to have
- **Spec ref**: `<AC-x or contract line>`
- **What this is**: <1–2 plain sentences explaining what the code currently does.>
- **Problem & impact**: <Concrete input/scenario where it diverges from Spec and what breaks.>
- **Recommended fix**: <Minimal root-cause change.>

## Axis B: Engineering & Lean Quality

### 2. <Short finding title — include standard engineering/craft term when applicable> (`path/to/file:L40-L52`)
- **Status**: OPEN
- **Severity**: Must fix | Should fix | Nice to have
- **Category**: Bug | Safety | Concurrency | Missing Test | Performance | Craft | Lean | Standard
- **What this is**: <1–2 plain sentences explaining what the code currently does.>
- **Problem & impact**: <Concrete triggering case or verified dead/redundant code, plus a 1-sentence plain-language explanation of the real-world consequence (if naming a domain term, gloss what it means in plain language).>
- **Recommended fix**: <Smallest root-cause fix; prefer deleting or reusing existing helpers.>

## Verdict
- **Summary**: `Spec: X findings (worst: #...)` | `Engineering & Lean: Y findings (worst: #...)`
- **Verdict**: `Ship.` or `Fix #1 and #2 first.`
- **Lean**: `-<N> lines possible.` *(include when Lean findings exist)*
- **Not checked**: <Any check or boundary that could not be verified.>

## Resolution Summary *(filled after Pass 2)*
| # | Finding | Status | Fix Location | Test Coverage |
| :--- | :--- | :--- | :--- | :--- |
| 1 | ... | FIXED | `file.ext:L10-L20` | Red→Green unit/integration test `<name>` |
```
