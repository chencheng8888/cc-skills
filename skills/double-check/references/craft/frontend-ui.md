# Frontend UI Craft Guide

Load whenever a task creates or modifies user-facing web UI, layouts, styling, or interactive components.

**Precedence**: Existing project design docs, brand tokens, and established UI libraries (e.g., Semi Design, Ant Design, MUI, Element Plus, custom design systems) always override defaults below.

---

## 1. Planning Anchor (`plan-it` Mandatory)

Before writing UI code, lock a brief **UI Anchor** in `design.md` covering:
1. **Archetype (pick one, never mix)**:
   - **Workbench / Dashboard / Admin** (Linear / Vercel style): low-saturation neutral surfaces, crisp `1px` low-contrast borders, clear typographic hierarchy, dense readable scanlines, near-zero decorative effects.
   - **Product / Showcase / Landing**: generous whitespace, strong display-to-body contrast, one clear focal section per viewport, restrained accent motion.
2. **Color Discipline (60-30-10)**:
   - Use layered neutral grays for backgrounds, surfaces, and borders (avoid harsh `#000000` or flat white + heavy drop shadows).
   - Pick **one primary accent color** for primary actions and active states; reserve semantic colors strictly for success/warning/error.
3. **Typography & Spacing**:
   - Limit each view to at most **4 typographic levels** (page title, section title, body, muted caption/meta).
   - Use `tabular-nums` for KPIs, tables, timestamps, and counters.
   - Follow a 4px/8px spacing rhythm. **No card-in-card nesting** — use spacing, subtle dividers, or surface tint shifts instead of wrapping everything in bordered boxes.
4. **State Matrix**: Explicitly plan **Loading**, **Empty**, **Error + Retry**, **Long text / overflow**, and **Narrow viewport** behavior.

---

## 2. Anti-Slop Banlist (Hard Prohibitions)

Reject default "blank-slate AI" visual clichés:
- **No** unsolicited purple/indigo/blue cyber gradients, neon glow shadows, or random floating blobs.
- **No** cookie-cutter "centered gradient hero + 3 equal glassmorphic feature cards" layouts for business apps.
- **No** raw emojis (`🚀`, `✨`, `🔥`) as UI chrome or button icons — use one consistent icon set (e.g., `lucide-react` or the repo's existing icon library).
- **No** fake telemetry, fabricated metrics, or dead non-functional controls.
- **No** happy-path-only screens (missing empty/loading/error states or uneven card heights in grids).

---

## 3. Motion & Interaction Craft

Distilled from well-engineered component systems:
- **Purposeful motion only**: Animate strictly for spatial continuity, state feedback, or focus transition — never add idle bouncing, pulsing, or gratuitous scroll theatrics to static content.
- **Compositor discipline**: Prefer `transform` and `opacity` over layout-thrashing properties (`width`, `height`, `top`). Use crisp ease-out curves or subtle springs (~150–250ms enter, faster exit).
- **Accessibility & feedback**: Always honor `prefers-reduced-motion`. Every interactive control must clearly style `hover`, `active`, `focus-visible`, and `disabled` states.

---

## 4. Component Building-Block Protocol (Conditional)

### Step A — Probe the repo stack first (`package.json`, `components.json`)
- **Existing non-shadcn UI library** (Semi Design, AntD, MUI, Chakra, Vue/Element, etc.): **Do NOT mix in shadcn/ui, Cult UI, or React Bits.** Stay strictly inside the repo's design system and apply Sections 1–3 to elevate layout, hierarchy, tokens, and states.
- **Greenfield React + Tailwind or existing shadcn/ui project**: Use the 3-tier quota below. **Always verify real CLI/registry names, variants, and props against official docs/CLI before installing — never invent component names or props.**

### Step B — Three-Tier Curated Menu (React + Tailwind / shadcn)
1. **Tier 1 — Animated Base Primitives (100% base coverage)**: `shadcn/ui` + **Animate UI** (`animate-ui.com`)
   - Keeps shadcn styles/APIs intact while adding subtle Motion transitions to headless primitives (`npx @animate-ui/cli@latest animate all` or `@animate-ui/react/primitives/radix-ui`).
   - Core picks: `Dialog`, `Sheet`, `Tabs`, `Accordion`, `Popover`, `Tooltip`.
2. **Tier 2 — Crafted Interactive Blocks (1–3 per feature as needed)**: **Cult UI** (`cult-ui.com`, `npx shadcn@latest add @cult-ui/<name>`; index at `https://www.cult-ui.com/llms.txt`)
   - Inherits shadcn theme tokens automatically.
   - Curated restrained picks: `halo-button`, `halo-tabs`, `halo-segmented`, `floating-panel`, `family-drawer`, `expandable-screen`, `texture-card`, `prompt-composer`, `rolling-number`.
3. **Tier 3 — Visual Accent (Hard cap: <= 1 per page; forbidden in data tables/forms)**: **React Bits** (`reactbits.dev`, `npx shadcn@latest add @react-bits/<Name>-TS-TW`, or `-TS-CSS` for plain-CSS React)
   - Use strictly for a single focal accent (Hero headline, brand empty state, KPI reveal).
   - Curated restrained picks: `BlurText`, `FadeContent`, `AnimatedContent`, `CountUp`, `SpotlightCard`.

---

## 5. Visual-Smoke Verification (`do-it` & `double-check`)

`npm run build` passing does **not** prove the UI looks right.
- Whenever a browser tool is available (built-in browser subagent, Playwright, CDP/bsk), start the local dev server and inspect real rendered views before marking tasks `[x]`:
  1. Check **desktop and narrow/mobile widths** for clipped text, broken alignment, overflowing tables, uneven card grids, or weak contrast.
  2. Exercise key interactive flows plus **empty / loading / error** states.
  3. Confirm **zero** console errors, hydration mismatches, or 404 asset requests.
- If no browser tool or runnable frontend environment is available, explicitly record `Visual-Smoke: Unrun (<reason>)` under **Unrun / Risks** — never claim visual quality without looking.
