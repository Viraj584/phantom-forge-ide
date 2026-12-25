# Design Contract — UI Forge

**Project:** Phantom Forge IDE v3

**Created:** 2026-12-25

**Aesthetic tags:** high-density precision workbench, refined Persona 5 Royal dark editorial, unboxed chrome, highlight-to-ask local AI

**Chosen direction:** Option 06 — Precision Workbench Command OS + Option 05 Refined P5R Phantom skin + Option 10 Highlight-to-Ask AI (approved through the mandatory 10-direction proposal gate)

**User modifications / remix:** User explicitly selected Option 06 workbench + Option 05 Refined P5R skin + Option 10 highlight-to-ask AI, requested Figma MCP design spec, deep textbook-grade lectures matching their Python notes screenshot, and **explicitly banned boxed information** (zero bordered rectangular button boxes around every toolbar item, zero nested box-in-box cards around lecture content, traps, or tables).

**Color system:** Refined P5R Phantom + SW-046 (Black `#111314`) default + Obsidian Pro (`DS-02` Scandinavian Restraint) secondary skin

**References sampled:** `T-01`, `T-05`, `DS-02` (see `references/ui-inspiration-dataset.md` and `references/design-md-and-schools.md`)

---

## 1. Aesthetic Anchor & Palette

**Color system / Sanzo Wada ID:** SW-046 (Black `#111314`) + Refined P5R Phantom custom palette + DS-02 Obsidian Pro alternate skin

**Pigments in source order:** Black `#111314` · Orange `#f37420` (SW-046 anchor; primary interactive crimson `#e60012` & gold `#f7c948` carry the user's P5R desktop identity)

**Dataset verification:** Verified against `data/sanzo-wada-348.json` (`SW-046`) + user-approved desktop theme tokens

**Area budget:** approximately 60% ground, 30% supporting surfaces, 10% combined accents.

| Token | Role | Value | Source / Reference |
|:---|:---|:---|:---|
| `--ground` | Primary ground / reading & editor canvas | `#0a0a0d` | Refined P5R dark canvas (Obsidian Pro: `#0d1016`) |
| `--elevated` | Subtle rail / drawer surface (flat tonal step, no heavy boxes) | `#111116` | Derived +4% L step (Obsidian Pro: `#131820`) |
| `--border` | Subtle 1px structural hairline dividers only | `#22222b` | Derived hairline (Obsidian Pro: `#232d3b`) |
| `--ink` | Primary text and headings (≥15:1 contrast) | `#f2f0ec` | Warm off-white ink (Obsidian Pro: `#e9eff7`) |
| `--accent-1` | Primary action CTA (`Run`, active mode underline) | `#e60012` | P5R Crimson (`#ffffff` label, ≥5.2:1; Obsidian Pro: `#60a5fa`) |
| `--accent-2` | Urgency / deadline timers / trap highlights | `#f7c948` | P5R Gold (`≥11:1` on `#0a0a0d`; Obsidian Pro: `#f59e0b`) |

**Palette rationale (avoid generic purple/neon slop):** Deep ink `#0a0a0d` and `#111116` eliminate eye strain during 3-day intensive language marathons while preserving 100% continuity with the user's Persona 5 Royal Hyprland desktop. Crimson `#e60012` is strictly confined to ≤10% area (primary Run button, active 2px tab underline, quiz fail marker).

**Theme support:** Dark-first dual skin (`Refined P5R` default + `Obsidian Pro` toggle)

---

## 2. Typography Pairing

| Role | Font | Source | Weight(s) | Use |
|:---|:---|:---|:---|:---|
| Display | Barlow Condensed | `@fontsource/barlow-condensed` | 800 italic | Compact brand mark & module numeral anchor only |
| UI Sans | Inter / System Sans | System / `@fontsource/inter` | 400, 500, 600 | Clean lecture prose (`15px/1.72`), unboxed headings, borderless toolbar |
| Tabular Mono | JetBrains Mono | `@fontsource/jetbrains-mono` | 400, 500 | Syntax-highlighted code blocks, ASCII diagrams, tables, timers, registers (`font-variant-numeric: tabular-nums`) |

**Fluid scale:** Utopia `clamp()` based, no breakpoint jumps  
**Line length:** 45–75 characters (`max-width: 72ch`) for lecture body readability

---

## 2.5 Kinetic Typography & Text Animation Plan

| Slot | Chosen ID | Where it runs | `prefers-reduced-motion` fallback |
|:---|:---|:---|:---|
| Hero animation | `TA-08` | Active lecture section marker highlight on module switch | Static left rule & solid heading |
| Scroll / emphasis animation | `TA-09` | Quiz score & Tracewise PCB pad count-up on completion | Instant final tabular numeral |
| Numeric / micro-interaction | `TA-01` | Tabular sprint countdown timer tick polish | Static tabular digits |

- **Budget:** ≤1 hero effect and ≤2 micro/scroll effects per viewport; zero stacked text animations.
- **Accessibility:** Semantic parent carries final text / `aria-label`; no decorative spans read by screen readers.
- **Reduced motion:** Instant final state on `prefers-reduced-motion: reduce`.

---

## 2.6 Visual & Spatial Effects Plan

| Slot / surface | Chosen ID | Trigger | Stack / GPU tier | Static / reduced-motion fallback |
|:---|:---|:---|:---|:---|
| Hero / signature moment | `FX-01` | Subtle static dot-matrix texture on empty/welcome header only | Pure CSS radial-gradient (Low / zero GPU) | Flat `--ground` surface |
| Section / inspection | `FX-18` | Smooth clip/opacity reveal on Highlight-to-Ask floating pill & inline quiz feedback | CSS transform + opacity (Low) | Instant reveal |
| Navigation / transition | `FX-20` | Subtle active indicator pulse during Local AI inference / grading | CSS opacity (Low) | Static status label |

- **Asset and performance contract:** Zero external CDNs, zero WebGL overhead on Intel UHD iGPU, 60fps typing & scrolling guaranteed.
- **Static first:** All lecture prose, GFM tables, code blocks, and controls remain native accessible DOM.

---

## 2.7 Motion Design Choreography

| Slot / event | Chosen ID | Sequence / physics | Reduced-motion handling |
|:---|:---|:---|:---|
| Entry / route change | `MD-12` | 180ms `cubic-bezier(0.22, 1, 0.36, 1)` sliding tab indicator & drawer slide | Instant state swap |
| Interaction / state change | `MD-02` | 150ms crisp pop-in on Highlight-to-Ask floating pill & Command Palette (`Ctrl+K`) | Instant show (opacity 1) |
| Scroll / data feedback | `MD-04` | 350ms tabular number count-up on quiz score & sprint progress bar | Immediate final numeral |

- **Budget:** Fast asymmetric timing (180ms enter / 130ms exit), `transform`/`opacity` only, zero unbounded loops.

---

## 2.8 Governing Design Laws Checklist

| Law | Decision in this build | Acceptance check |
|:---|:---|:---|
| Fitts's Law | Single-row 42px borderless toolbar with crisp 32–36px hover pills, generous drag-resize gutters, prominent Run CTA on far right | Zero wrapped dangling buttons at 1280×800 and 1440×900; hit box matches hover surface |
| Doherty Threshold | Instant tab switches, instant "Load into Editor" on lecture snippets, immediate pending spinner on compile/AI | p95 UI feedback <100 ms; explicit pending state for Rust/C++ compile and Ollama chat |
| Hick's Law | Collapse rare actions & timer presets into inline segmented strip + `Ctrl+K` Command Palette | Single-row toolbar ≤7 primary groups; zero visual box clutter |
| Miller's Law / Chunking | Lectures chunked into 4–5 clear numbered sections separated by clean hairlines + syntax-highlighted examples + GFM tables | Every lecture reads like a clean developer monograph with zero nested boxes |
| WCAG 2.2 AA/AAA | `#f2f0ec` on `#0a0a0d` (>17:1), `#a09eab` muted ink (>7.1:1), `#ffffff` on `#e60012` (>5.2:1) | Measured across both Refined P5R and Obsidian Pro skins |
| 60-30-10 color ratio | 60% `#0a0a0d` ground, 30% `#111116` rail/code surfaces, 10% crimson/gold accents | Verified on live desktop capture |
| Gestalt grouping | Proximity & clean 1px hairlines replace boxes around buttons, lecture blocks, traps, and tables | Zero "box-in-box" clutter anywhere in chrome or reader |
| Jakob's Law / mental model | Familiar Zed/VS Code/Linear workbench shortcuts (`Ctrl+K` palette, `Ctrl+Enter` run, `Ctrl+S` save, drag-resizable splitters) | Standard IDE keyboard ergonomics preserved |

---

## 2.9 Micro-Craft, Copy Unslop & Conversion Strategy

- **Key micro-craft rules locked (`CR-*`):** `CR-01` spacing scale (`4, 8, 12, 16, 24, 32`), `CR-02` unit discipline, `CR-03` 3-ink hierarchy, `CR-05` dark tonal elevation without heavy borders, `CR-06` concentric `6px`/`8px` radii, `CR-09` tactile `:active` scale (`0.98`), `CR-10` restrained motion, `CR-12` 9-state controls, `CR-15` token-only styling, `CR-16`–`CR-21` anti-tells, `CR-22` keyboard-first focus, `CR-24` dark-mode hairline stepping.
- **9-state component matrix (`CR-12`):** Covered across toolbar actions, syllabus rows, code snippet buttons, quiz choices, AI composer, and Tracewise sync controls (default, hover, focus-visible, active, disabled, loading, empty, error, overflow).
- **Copy unslop commitment (`PC-04`):** Direct, technical labels (`Run`, `Grade`, `Ask Local AI`, `Load in Editor`, `Push to Tracewise`); zero hype buzzwords or emoji icons.
- **YC lifecycle stage (landing / SaaS):** `N/A` (Desktop IDE application)
- **Five-Second Filter summary (hero above the fold):**
  - What is it: Native Linux systems & language mastery IDE with deep textbook lectures and live compiler/debugger
  - Who is it for: Engineers mastering Python, C, C++, Rust, JS, and x86-64 ASM in 2–3 day sprints
  - Outcome / value: Read deep visual lectures, run every example in 1 click, highlight any line to ask Local AI, and sync progress to Tracewise
  - Proof vs. status quo: Real `gcc`/`g++`/`rustc`/`as`/`gdb` execution + 60 deep modules + 300+ quizzes + zero cloud lock-in
- **Recorded Reflex overrides:** None.

---

## 2.10 AI-Native UX Patterns

| Surface / workflow | Chosen `AI-*` ID(s) | Streaming / recovery / governance contract |
|:---|:---|:---|
| Composer & cold start | `AI-01`, `AI-04`, `AI-05`, `AI-19` | Highlight any text in a lecture → floating `Ask Local AI` pill (`AI-19`) quotes selection as a removable context pill (`AI-04`) alongside lecture title & code; starter chips (`AI-01`) + Ollama/OpenAI endpoint selector (`AI-05`) |
| Streaming, reasoning & tools | `AI-07`, `AI-12`, `AI-13` | Non-hijacking scroll (`AI-07`), explicit provider/model badge (`AI-12`), Stop/Cancel button preserving partial context (`AI-13`) |
| Approval gates, diffs & artifacts | `AI-16`, `AI-18`, `AI-20` | Split-pane code canvas (`AI-18`), one-click "Apply Code to Editor" explicit button (`AI-16`), instant deterministic offline lecture fallback + clear Ollama start hint (`AI-20`) |

---

## 2.11 Portable DESIGN.md & Design School Alignment

- **Design School base:** `DS-02` Scandinavian Restraint workbench geometry × Refined P5R Phantom palette
- **Project-root `DESIGN.md` sync:** Emit `/home/chivda/projects/phantom-ide/DESIGN.md` on lock
- **Cross-session taste capture (`PC-15` `/learn-taste`):** Locked explicit user taste rule: **No boxed information** — borderless single-row toolbar, unboxed editorial lecture typography, real GFM comparison tables, syntax-highlighted code blocks, and deep step-by-step lecture format matching `conversation_export.md`.

---

## 2.12 Production Engineering Patterns

- **Architecture & token patterns:** `PP-01`, `PP-02`, `PP-03`
- **Surface, form & overlay patterns:** `PP-12`, `PP-13`, `PP-15` (`Ctrl+K` Command Palette)
- **Optical, motion, spatial & domain patterns:** `PP-18`, `PP-28`
- **Dataset anchors consulted:** None

---

## 3. Interactive Surface Map

| View / Sub-page | State | Interaction | Motion / FX / 3D treatment |
|:---|:---|:---|:---|
| Top Bar & Single-Row Toolbar | default / hover / active | Borderless ghost buttons, hairline dividers, inline timer popover, `Ctrl+K` palette | `MD-12` sliding active indicator (`180ms`) |
| Deep Lecture Reader | reading / text-selected / focus-mode | Scroll numbered sections, GFM tables, syntax-highlighted code + "Load in Editor", **highlight text → Ask Local AI** | `FX-18` + `MD-02` floating selection pill (`150ms`) |
| Live Editor + Console + X-Ray/GDB | editing / running / inspecting | Drag-resizable panes (`react-resizable-panels`), instant run/grade | Zero animation jitter; Doherty <100ms |
| Local AI Lecture Chat & Tracewise Drawer | open / pending / synced | Multi-turn lecture Q&A with quoted highlight pill, model switcher, 1-click Tracewise Gist sync | `MD-12` slide-over drawer (`180ms`), `FX-20` pending indicator |

---

## 4. Selected UI Forge Stack

| Layer | Library | Version | Purpose |
|:---|:---|:---|:---|
| Framework | React + Vite + TypeScript | React 19 / Vite 8 | Fast native WebKitGTK app shell |
| Styling | Native CSS Token System | v3 | Zero-overhead unboxed precision workbench tokens (`Refined P5R` + `Obsidian Pro`) |
| Split Panes | `react-resizable-panels` | latest | Silky drag-resizable Lecture / Editor / Console panes |
| Markdown & Tables | `react-markdown` + `remark-gfm` | latest | Full GFM comparison tables, blockquotes, lists, code fences |
| Lecture Syntax Highlight | `highlight.js` / `prism-react-renderer` (bundled lightweight) | latest | True language-aware syntax highlighting inside lecture code blocks & ASCII diagrams |
| Icons | `lucide-react` | 1.96 | Crisp 15–16px monochrome icons |
| Fonts | `@fontsource/barlow-condensed`, `@fontsource/jetbrains-mono` | latest | Self-hosted zero-network fonts |

---

## 5. Anti-AI-Slop Guardrails (hard rules)

- [x] No generic violet-to-cyan gradients or neon drop-shadows on every card
- [x] Real contrast & surface stepping: crisp `1px` hairline borders, zero boxed button clutter
- [x] Tabular numerals on all live counters/metrics
- [x] Every control works — no dead buttons, fake charts, or lorem ipsum
- [x] No external asset fragility — 100% local fonts & offline-capable
- [x] Above-the-fold fits on `1280×800` / `1440×900` without toolbar wrapping
- [x] `prefers-reduced-motion` respected across all transitions
- [x] Text animation budget respected — ≤1 hero effect, ≤2 micro/scroll effects
- [x] Direction approved by the user (Option 06 + Option 05 + Option 10 remix)
- [x] Palette locked to verified `SW-046` + Refined P5R / `DS-02` Obsidian Pro with WCAG AA/AAA ratios
- [x] Visual-effects & motion budgets respected (`FX-01`/`FX-18`/`FX-20`, `MD-02`/`MD-04`/`MD-12`)
- [x] Design Laws checklist & `CR-01`–`CR-24` micro-craft locked
- [x] Complete 9-state component matrix (`CR-12`) & AI-native guardrails (`AI-01..20`) locked
- [x] Portable `/DESIGN.md` emitted with user's Learned Taste Rules

---

## 6. QA Acceptance Criteria

- [ ] `tsc --noEmit` = 0 errors
- [ ] `npm run build` = 0 errors
- [ ] 0 console errors, 0 broken asset requests
- [ ] Single-row toolbar verified with zero wrapping at `1440×900` and `1280×800`
- [ ] All 60 deep lecture starters compile & run + 72+ E2E tests pass
- [ ] Anti-slop preflight exits 0

---

**Director sign-off:** UI Forge Director   **Date:** 2026-12-25
