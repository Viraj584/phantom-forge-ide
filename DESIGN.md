# DESIGN.md — Phantom Forge IDE v6 (Marathon Study Instrument)

> Portable visual and interaction specification. Read this file before creating or modifying any UI component, page, or stylesheet.

**Design School / Reference Base:** `DS-01` Nothing Industrial Monochrome × Shibuya P5R Editorial Print × Braun Iconless Restraint × `DS-02` Washi Paper Anti-Fatigue Mode
**Contract Reference:** `./frontend/design-contract.md`
**Last Updated:** 2026-12-25

---

## Visual Direction & Atmosphere

- **Core intent:** A bespoke hardware-editorial programming instrument built for 6–10 hour study marathons — warm obsidian & archival ivory by default, dot-matrix `Doto` telemetry numerals, segmented hardware mastery progress bars, iconless architectural typography, and 1-click sunlit `WASHI // PAPER` anti-fatigue reading mode.
- **Primary mode:** 3 authored skins — `PHANTOM // NOIR` (default), `NOTHING // OLED` (`DS-01`), and `WASHI // PAPER` (`DS-02`).
- **Surface philosophy:** Flat matte tonal surfaces separated strictly by `1px` hairlines and generous whitespace. Sharp `2px` machined chamfer geometry. **ZERO boxed cards, ZERO glassmorphism blur, ZERO neon glow, ZERO `Inter` + icon-before-every-word AI SaaS chrome.**
- **Density target:** Calm high-craft marathon workbench: `70ch` editorial monograph with oversized dot-matrix chapter folio, live `2px` reading progress ribbon, clickable 20-segment language mastery bar, and crisp split CodeMirror 6 editor.

## Color Tokens & Surface Elevation

| Token | Role | PHANTOM // NOIR | NOTHING // OLED | WASHI // PAPER |
| :--- | :--- | :--- | :--- | :--- |
| `--ground` | Primary canvas (60%) | `#0d0b0c` | `#000000` | `#f5efe4` |
| `--rail` | Sidebar & drawer (30%) | `#151214` | `#111111` | `#eae2d2` |
| `--surface-2` | Code well / elevated | `#1c181b` | `#1a1a1a` | `#e0d6c3` |
| `--border` | 1px structural hairline | `#2c262a` | `#262626` | `#d1c7b5` |
| `--text` | Primary ink (≥14:1) | `#f2ece1` | `#f5f5f5` | `#22201c` |
| `--secondary` | Metadata & secondary UI | `#a69e98` | `#9e9e9e` | `#5a554d` |
| `--accent-1` | Primary `RUN` switch, active slash | `#d71921` | `#d71921` | `#c53d28` |
| `--gold` | Timers, traps, brass telemetry | `#e5b546` | `#f5f5f5` | `#b87314` |
| `--ok` | Mastered segments & verified tests | `#52c98a` | `#f5f5f5` | `#2c7a52` |

## Typography Scale & Pairing (Zero `Inter`)

- **Telemetry Display:** `Doto` (`600 / 700`, dot-matrix) — sprint clock (`30:00`), oversized chapter folio (`01`), mastery `%` (`40%`), KPI numerals only. Never for paragraphs.
- **Display & UI:** `Space Grotesk` (`400 / 500 / 600 / 700`) — chapter titles (`36px`, `-0.03em`), iconless tracked uppercase navigation (`11.5px`, `+0.07em`), clean lecture body (`15px / 1.72`).
- **Editorial Serif:** `Newsreader` (`400 / 500`) — chapter lead summaries, 13-book excerpts, and Washi Paper reading warmth.
- **Code & Technical Specs:** `JetBrains Mono` (`400 / 500`, `13.5px / 1.65`, `font-variant-numeric: tabular-nums`).

## Component Patterns

- **Iconless Architectural Chrome:** Top navigation tabs (`LEARN`, `CODE`, `PRACTICE`, `PROJECTS`) and workspace controls (`TRACK`, `RECALL`, `PIPELINE`, `SYNTAX`, `BOOKS`, `PREDICT`, `QUIZ`) use pure tracked typography without decorative prefix icons (`CR-16`). Active state uses a crisp `2px` `#d71921` bottom slash (`MD-29`).
- **20-Segment Master Progress Bar:** Pinned cleanly below the toolbar (`28px` height): shows dot-matrix `LANG // 08/20`, 20 discrete `2px`-gap hardware segments (clickable to jump to any chapter!), completion `%`, and live remaining ETA (`~6h 00m LEFT`).
- **Machined `2px` Geometry:** Every button, input, segment, and modal uses crisp `2px` chamfered corners (never generic `6px`/`12px` rounded SaaS bubbles).
- **Hardware `RUN` Switch:** Solid `--accent-1` fill with a live `5px` status LED dot (`MD-34` pulse during execution).

## Learned Taste Rules

- **[2026-12-25] [Global Chrome & Layout]:** **NO boxed information.** Never draw `1px` borders around every toolbar button, timer preset, quiz card, trap callout, or info block. Use borderless open layout, tonal stepping, and `1px` structural hairlines.
- **[2026-12-25] [Anti-AI-Slop Identity]:** Never use `Inter` + `#0a0a0d` dark-grey SaaS + a tiny Lucide icon beside every single toolbar label. Use `Space Grotesk` + `Doto` dot-matrix telemetry + `Newsreader` + `JetBrains Mono` with sharp `2px` hardware geometry, warm obsidian/ivory tones, and a daylight `WASHI // PAPER` toggle for marathon sessions.
- **[2026-12-25] [Motivation & Progress]:** Always keep a prominent segmented mastery progress bar + remaining chapters/time ETA visible so progress is tangible during multi-hour sessions.
- **[2026-12-25] [Lectures]:** Every module must be textbook-deep with numbered sub-topics, ASCII diagrams, runnable inline examples, Famous Trap + Official Fix, Official Docs table, 13-book page links, and active verification.
- **[2026-12-25] [AI Integration]:** Support Highlight-to-Ask Local AI with Socratic coaching and automatic `[Book · p. N]` citations from the user's 13 uploaded PDFs.
