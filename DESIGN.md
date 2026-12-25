# DESIGN.md — Phantom Forge IDE v3

> Portable visual and interaction specification. Read this file before creating or modifying any UI component, page, or stylesheet.

**Design School / Reference Base:** Option 06 Precision Workbench (`DS-02` Scandinavian Restraint) + Option 05 Refined P5R Phantom Skin + Option 10 Highlight-to-Ask AI
**Contract Reference:** `./frontend/design-contract.md`
**Last Updated:** 2026-12-25

---

## Visual Direction & Atmosphere

- **Core intent:** A razor-sharp, Zed/Linear-grade engineering workbench wrapped in a restrained Persona 5 Royal dark editorial skin — silky smooth, completely unboxed, and built for 2–3 day intensive language mastery.
- **Primary mode:** Dark-first with dual skins (`Refined P5R` default, `Obsidian Pro` toggle).
- **Surface philosophy:** Open, flat tonal surfaces separated ONLY by generous whitespace and subtle `1px` hairlines (`#22222b`). **ZERO boxed cards around lecture blocks, ZERO heavy borders around toolbar buttons.**
- **Density target:** Balanced high-craft workbench: spacious `72ch` lecture reading surface alongside a crisp CodeMirror 6 editor and compact `42px` single-row chrome.
- **Hard bans:** No boxed button borders in toolbars, no nested cards-inside-cards, no purple/cyan gradients, no decorative neon glow, no pure `#000`/`#fff` reading pair, no wrapped dangling Run buttons.

## Color Tokens & Surface Elevation

| Token | Role | Refined P5R | Obsidian Pro | Contrast / usage notes |
| :--- | :--- | :--- | :--- | :--- |
| `--ground` | Primary canvas (60% area) | `#0a0a0d` | `#0d1016` | Lecture reading & code editor background |
| `--surface-1` | Sidebar rail & drawer (30% area) | `#111116` | `#131820` | Subtle tonal separation from `--ground` |
| `--surface-2` | Hover tint / code block surface | `#17171e` | `#1a212c` | Soft translucent hover fill (`rgba(255,255,255,0.05)`) |
| `--surface-3` | Popovers, floating highlight pill, `Ctrl+K` | `#1e1e28` | `#222b38` | Elevated overlay with subtle dual shadow |
| `--border-subtle` | Structural pane & table hairlines | `#22222b` | `#232d3b` | `1px solid`, never boxed around every element |
| `--border-strong` | Active input border / focus separator | `#353545` | `#344358` | ≥3:1 interactive boundary |
| `--ink-primary` | Headings, lecture body, primary labels | `#f2f0ec` | `#e9eff7` | >16:1 on `--ground` |
| `--ink-secondary` | Metadata, table headers, secondary controls | `#a4a2b0` | `#95a5bc` | >7:1 on `--ground` |
| `--accent-primary` | Primary CTA (`Run`), active 2px indicator | `#e60012` | `#60a5fa` | Label `--on-accent`: `#ffffff` / `#0b111a` |
| `--accent-secondary` | Sprint timers, trap left-bar, highlights | `#f7c948` | `#f59e0b` | High-legibility tabular timers & callouts |
| `--status-success` | Passed quiz / verified pad | `#34d399` | `#34d399` | Always paired with check icon + label |
| `--status-danger` | Error / overdue / wrong answer | `#ff4d5e` | `#f87171` | Always paired with icon + explanation |

## Typography Scale & Pairing

- **Display brand:** `Barlow Condensed` (800 italic, `20px` compact header mark only)
- **UI & Lecture Prose:** `Inter`, system-ui sans (`400 / 500 / 600`, lecture body `15px / 1.72`, max measure `72ch`)
- **Code, Diagrams & Timers:** `JetBrains Mono` (`400 / 500`, `13.5px / 1.65`, `font-variant-numeric: tabular-nums`)

## Component Patterns (Unboxed Precision)

- **Top Header (`44px`) & Single-Row Toolbar (`40px`):** Borderless ghost buttons (`background: transparent; border: none; border-radius: 6px; padding: 6px 10px`). Hover reveals soft `--surface-2` pill. Active tab gets a crisp `2px` bottom indicator in `--accent-primary`. Groups separated by thin `1px × 16px` vertical hairlines (`--border-subtle`). **Never wraps onto two rows.** Primary `Run` button sits cleanly at far right with `--accent-primary` fill.
- **Deep Lecture Reader (Unboxed Monograph):** Flows directly on `--ground` like a printed developer textbook (matching `conversation_export.md` screenshot):
  - Numbered `H2` / `H3` sections with clean bottom hairline rules
  - Syntax-highlighted code blocks on subtle `--surface-2` with zero border clutter + floating top-right `Copy` & `Load in Editor` ghost actions
  - Full-width clean GFM comparison tables with crisp horizontal hairlines (`1px solid --border-subtle`) and no outer card chrome
  - *Famous Trap + Official Fix* blockquotes with a thin `3px` gold/crimson left accent bar on open canvas (NO enclosed box!)
  - **Highlight-to-Ask AI:** Selecting any text in the lecture pops a sleek floating `Ask Local AI` action pill above the selection (`AI-19`)
- **Checkpoint Quizzes:** Unboxed clean list separated by hairlines, ghost option rows with crisp left letter badge (`A`, `B`, `C`, `D`) — zero nested boxes.
- **Resizable Split Panes:** Smooth `4px` hit-area drag handles (`1px` visible hairline brightening on hover) between Syllabus ↔ Lecture Reader ↔ Code Editor ↔ Console.

## Learned Taste Rules

- **[2026-12-25] [Global Chrome & Layout]:** **NO boxed information.** Never draw `1px` borders around every toolbar button, timer preset, quiz card, trap callout, or info block. Use borderless ghost controls, soft hover tints, vertical hairlines, and open editorial whitespace. *Why:* Boxed buttons wrapped awkwardly and felt clunky/amateurish in user's screenshot.
- **[2026-12-25] [Lectures]:** Every module must be **textbook-deep** like `conversation_export.md` (numbered sub-topics, step-by-step ASCII arrow/memory diagrams, multi-example syntax-highlighted code with `# output` comments, Famous Trap + Official Fix, and side-by-side GFM comparison tables). *Why:* Short summary lessons felt shallow; detailed examples + visual diagrams help the user visualize and master languages in 2–3 days.
- **[2026-12-25] [AI Integration]:** Support highlighting any lecture text to ask the local AI directly about that exact passage. *Why:* Seamless Q&A without copy-pasting while studying.
