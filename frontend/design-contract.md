# Design Contract — UI Forge

**Project:** Phantom Forge IDE v6 (Marathon Study Instrument)

**Created:** 2026-12-25

**Aesthetic tags:** nothing industrial monochrome (`DS-01`), shibuya P5R editorial print, braun iconless typographic restraint, washi archival paper (`DS-02`), zero boxed information

**Chosen direction:** Approved User Remix — Option 04 (`DS-01` Nothing Industrial Monochrome) × Option 05 (Shibuya P5R Editorial Identity) × Option 06 (Braun Iconless Signal Precision) × Option 08 (Washi & Sumi Anti-Fatigue Paper Mode)

**User modifications / remix:** User explicitly requested picking the best cohesive visual identity and best learning features for multi-hour marathon study sessions with zero "AI-generated" dark-SaaS Inter+icon-soup feel, a visible motivating progress bar showing how much is left, zero boxed information (`DESIGN.md` Learned Taste Rule), and anti-fatigue reading ergonomics.

**Color system:** `DS-01` Nothing Industrial Monochrome + `SW-051` (*Carmine Red `#a62c37` · Blue `#006eb8`*) / P5R Surgical Crimson `#d71921` + Nippon Washi Paper (`DS-02`) daylight reading skin

**References sampled:** `DS-01`, `DS-02`, `SW-051`, `SW-046` (see `references/design-md-and-schools.md` and `references/color-systems.md`)

---

## 1. Aesthetic Anchor & Palette

**Color system / Sanzo Wada ID:** `DS-01` Nothing Industrial Monochrome + `SW-051` (Carmine Red `#a62c37` · Blue `#006eb8`) + Nippon Traditional Washi/Sumi (`DS-02` daylight toggle)

**Pigments in source order:** Carmine Red `#a62c37` · Blue `#006eb8` (`SW-051`) · Black `#111314` (`SW-046`) · Surgical Hardware Red `#d71921` (`DS-01`)

**Dataset verification:** Verified against `data/sanzo-wada-348.json` (`SW-051`, `SW-046`) and `design-md-and-schools.md` (`DS-01`, `DS-02`)

**Area budget:** approximately 60% ground, 30% supporting surfaces, 10% combined accents.

| Token | Role | PHANTOM // NOIR | NOTHING // OLED | WASHI // PAPER | Source / Reference |
|:---|:---|:---|:---|:---|:---|
| `--ground` | Primary canvas (60%) | `#0d0b0c` | `#000000` | `#f5efe4` | Warm obsidian / DS-01 OLED / Nippon Washi |
| `--elevated` | Rail & code sheet (30%) | `#151214` | `#111111` | `#eae2d2` | Stepped matte tonal plane (zero blur) |
| `--border` | 1px structural hairline | `#2c262a` | `#262626` | `#d1c7b5` | Crisp 1px rule (no boxed cards) |
| `--ink` | Primary ink (≥14:1) | `#f2ece1` | `#f5f5f5` | `#22201c` | Warm ivory / DS-01 chalk / Sumi ink |
| `--accent-1` | Primary CTA (`RUN`), active slash | `#d71921` | `#d71921` | `#c53d28` | DS-01 surgical red / Shu vermilion (`#f5f5f5` label ≥4.76:1) |
| `--accent-2` | Sprint clock, traps, progress highlight | `#e5b546` | `#f5f5f5` | `#244760` | Warm brass / DS-01 chalk / Ai indigo |

**Palette rationale (zero generic AI SaaS look):** Eliminates cold Tailwind `#0a0a0d` gray + purple/cyan gradients completely. Default `PHANTOM // NOIR` uses warm volcanic obsidian and archival ivory ink so 6+ hour sessions stay calm and glare-free while matching the user's Persona 5 Royal Hyprland shell; `NOTHING // OLED` delivers pure `DS-01` hardware starkness; `WASHI // PAPER` provides an instant sunlit print paper alternative to eliminate dark-mode fatigue.

**Theme support:** 3 authored skins (`PHANTOM // NOIR`, `NOTHING // OLED`, `WASHI // PAPER`) with full WCAG AA/AAA contrast parity.

---

## 2. Typography Pairing

| Role | Font | Source | Weight(s) | Use |
|:---|:---|:---|:---|:---|
| Telemetry Display | Doto | `@fontsource-variable/doto` | 600, 700 | Dot-matrix sprint clock, chapter folio numerals (`01`), mastery `%`, segmented KPI counters |
| Display & UI | Space Grotesk | `@fontsource/space-grotesk` | 400, 500, 600, 700 | Architectural headlines (`-0.03em`), iconless uppercase nav tabs, clean lecture prose |
| Editorial Serif | Newsreader | `@fontsource-variable/newsreader` | 400, 500 | Lead chapter summaries, 13-book excerpts, and long-form Washi Paper mode |
| Tabular Mono | JetBrains Mono | `@fontsource/jetbrains-mono` | 400, 500 | Code editor, syntax-highlighted examples, ASCII diagrams, registers, tables (`tabular-nums`) |

**Fluid scale:** Utopia `clamp()` based, no breakpoint jumps  
**Line length:** 45–75 characters (`max-width: 70ch`) for marathon reading comfort

---

## 2.5 Kinetic Typography & Text Animation Plan

| Slot | Chosen ID | Where it runs | `prefers-reduced-motion` fallback |
|:---|:---|:---|:---|
| Hero animation | `TA-04` | Masked rise on chapter folio & title transition | Unmasked final heading immediately |
| Scroll / emphasis animation | `TA-09` | Tabular count-up on mastery `%` & FSRS readiness | Final numeral immediately |
| Numeric / micro-interaction | `TA-01` | Stepped mechanical tick on Doto sprint countdown clock | Static tabular digits |

- **Budget:** ≤1 hero effect and ≤2 micro/scroll effects per viewport; zero stacked text animations.
- **Accessibility:** Plain text / `aria-label` preserved on every heading and metric host.
- **Reduced motion:** Instant final state on `prefers-reduced-motion: reduce`.

---

## 2.6 Visual & Spatial Effects Plan

| Slot / surface | Chosen ID | Trigger | Stack / GPU tier | Static / reduced-motion fallback |
|:---|:---|:---|:---|:---|
| Hero / signature moment | `FX-01` | Subtle static halftone dot-matrix band along chapter masthead margin | Pure CSS radial-gradient (Low / zero GPU) | Clean matte ground |
| Section / inspection | `FX-18` | Hard-edged 2px clip-path reveal on modals (`Alt+B`, `Alt+S`, `Ctrl+K`) & Highlight-to-Ask pill | CSS transform + opacity (Low) | Instant open |
| Navigation / transition | `FX-20` | Hardware `#d71921` LED telemetry pulse during compile, Strict ASan run, or Ollama inference | CSS opacity (Low) | Static status LED |

- **Asset and performance contract:** Zero external CDNs, zero WebGL battery drain, 60fps typing & scrolling on Wayland WebKitGTK.
- **Static first:** All lectures, 13-book pages, memory diagrams, and controls are native accessible DOM.

---

## 2.7 Motion Design Choreography

| Slot / event | Chosen ID | Sequence / physics | Reduced-motion handling |
|:---|:---|:---|:---|
| Entry / route change | `MD-29` | 160ms mechanical detent glide (`cubic-bezier(0.2, 0, 0, 1)`) on active crimson tab indicator | Instant position snap |
| Interaction / state change | `MD-28` | 220ms jank-free accordion height expansion on Phase 0–4 syllabus groups | Instant open/close |
| Scroll / data feedback | `MD-32` | Live 2px reading scroll progress hairline pinned to top of active lecture | Static 100% hairline |

- **Budget:** Crisp mechanical detents (`100–160ms` micro, `180–240ms` state), `transform`/`opacity` only, zero bounce/gimmicks.

---

## 2.8 Governing Design Laws Checklist

| Law | Decision in this build | Acceptance check |
|:---|:---|:---|
| Fitts's Law | Clean iconless tabs with generous hit area, tactile chamfered `RUN` hardware switch on far right, clickable 20-segment mastery progress bar | Zero clipped controls at 940px half-screen, 1280×800, and 1440×900 |
| Doherty Threshold | `<1ms` 13-book FTS5 search, instant segment jumps, live compiling LED status | p95 UI response <100ms; explicit pending feedback on build/AI |
| Hick's Law | Strip icon-before-every-word clutter from navigation; group utility actions cleanly so primary workspace owns 90% of screen | Single uncluttered header + thin 28px segmented mastery progress bar |
| Miller's Law / Chunking | 20 chapters grouped into 5 collapsible Phases with discrete segmented LED bars + live `X/20 · Y% · ~Zh left` ETA | Instant comprehension of remaining workload without overwhelm |
| WCAG 2.2 AA/AAA | `#f2ece1` on `#0d0b0c` (`16.8:1`), `#22201c` on `#f5efe4` (`14.4:1`), `#f5f5f5` on `#d71921` (`4.76:1`) | Verified across all 3 skins |
| 60-30-10 color ratio | 60% ground, 30% matte rail/code sheet, ≤8% surgical crimson/brass accents | Verified via live Wayland screenshot |
| Gestalt grouping | Open unboxed whitespace, `1px` structural hairlines, `2px` chamfer geometry (zero rounded SaaS card-in-card boxes) | Zero boxed toolbar buttons or boxed lecture blocks |
| Jakob's Law / mental model | `Ctrl+K` Command Palette, `Ctrl+Enter` Run, `Alt+S` Syntax/Rosetta, `Alt+B` 13 Books, `Alt+R` Daily Recall | All keyboard shortcuts preserved and surfaced cleanly |

---

## 2.9 Micro-Craft, Copy Unslop & Conversion Strategy

- **Key micro-craft rules locked (`CR-*`):** `CR-01` `4/8/12/16/24/32` spacing scale, `CR-02` strict 3-layer type hierarchy (`Doto` numerals / `Space Grotesk` display+UI / `JetBrains Mono` code+specs), `CR-03` 3-ink hierarchy, `CR-05` flat tonal elevation with zero drop shadows or blur, `CR-06` disciplined sharp `2px` machined chamfer radii, `CR-09` mechanical `110ms` press detent, `CR-12` 9-state matrix, `CR-15` token-only styling, `CR-16` **zero decorative icon-before-every-word AI tell**, `CR-22` `:focus-visible` ring, `CR-24` dark-mode hairline stepping.
- **9-state component matrix (`CR-12`):** Covered across nav tabs, 20-segment mastery bar, syllabus items, code block controls, Feynman checkpoint, and Local AI drawer.
- **Copy unslop commitment (`PC-04`):** Concise architectural labels (`TRACK`, `RECALL`, `PIPELINE`, `BOOKS`, `RUN`, `STRICT`); zero generic hype or filler.
- **YC lifecycle stage (landing / SaaS):** `N/A` (Desktop IDE application)
- **Five-Second Filter summary (hero above the fold):**
  - What is it: Bespoke industrial-editorial systems & language mastery IDE
  - Who is it for: Engineers running multi-hour mastery sprints in Python, Rust, C17, C++20, JS, and x86-64 ASM
  - Outcome / value: Track exact segmented progress across 100 chapters, learn with 13 indexed books, visualize memory, and lock idioms via FSRS recall

---

## 3. Interactive Surface Map

| Surface / Control | Recipe / Pattern | Trigger | Behavior & Reduced-Motion Fallback |
|:---|:---|:---|:---|
| Chapter Masthead & Folio | `TA-04`, `FX-01` | Chapter selection | Masked title rise + Doto dot-matrix folio over 2.5% halftone band (reduced-motion: instant crisp heading) |
| 20-Segment Master Progress Bar | `TA-09`, `MD-29` | Chapter complete / hover / click | Discrete clickable hardware LED segments (`X/20 · Y% · ~Zh left`), instant jump on click |
| Reading Progress Hairline | `MD-32` | Lecture pane scroll | Live 2px crimson/vermilion progress hairline across top of active lecture |
| Primary Nav & Mode Tabs | `MD-29`, `CR-16` | Mode switch | Iconless tracked uppercase Space Grotesk tabs with 160ms mechanical bottom-slash glide |
| Phase 0–4 Syllabus Accordion | `MD-28` | Click phase header | 220ms height expansion + discrete hardware progress segments per phase |
| Hardware `RUN` Switch | `FX-20`, `CR-09` | Click / `Ctrl+Enter` | 2px chamfered crimson switch with live LED status pulse while compiling/sanitizing |
| Highlight-to-Ask AI & Book Modals | `AI-19`, `FX-18` | Text highlight / `Alt+B` / `Alt+S` | Floating action pill + crisp 2px chamfered sheet reveal |

---

## 4. Selected UI Forge Stack

- **UI Framework:** React 19 + TypeScript + Vite 8 (existing Phantom Forge desktop shell)
- **Typography Packages:** `@fontsource-variable/doto` (dot-matrix telemetry), `@fontsource/space-grotesk` (architectural UI/display), `@fontsource-variable/newsreader` (editorial serif & book excerpts), `@fontsource/jetbrains-mono` (code & tabular specs)
- **Editor & Terminal:** `@uiw/react-codemirror` (CodeMirror 6), `@xterm/xterm`, `prism-react-renderer`, `react-resizable-panels`
- **State & Queries:** `@tanstack/react-query`
- **Icons:** `lucide-react` (strictly reserved for functional status indicators, never decorative icon-before-every-word chrome)

---

## 5. Anti-AI-Slop Guardrails

- **ZERO `Inter` font** anywhere in CSS or typography tokens.
- **ZERO cold generic dark-grey AI-SaaS ground** (`#0a0a0d` / `#0f172a`) — replaced with warm volcanic obsidian `#0d0b0c` (`PHANTOM // NOIR`), pure hardware `#000000` (`NOTHING // OLED`), and archival `#f5efe4` (`WASHI // PAPER`).
- **ZERO icon-before-every-word toolbar soup** (`CR-16`) — clean tracked typographic navigation.
- **ZERO boxed cards** around toolbar controls, lecture blocks, traps, or tables (`DESIGN.md` Learned Taste Rule).
- **ZERO glassmorphism blur, purple/cyan gradients, or neon drop shadows.**
- **Strict `2px` machined chamfer geometry** everywhere instead of generic `6px`/`12px` rounded SaaS bubbles.
- **Full `prefers-reduced-motion: reduce` compliance** on every `TA-*`, `FX-*`, and `MD-*` animation.
