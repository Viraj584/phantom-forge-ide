# Phantom Forge IDE

A custom, lightweight **Learning & Systems IDE** built with a native **Rust (Axum + Tokio + SQLite + Bubblewrap)** backend, **React + TypeScript + CodeMirror 6** frontend, and a **native GTK4 + WebKitGTK 6.0 Wayland** borderless app window.

Built using **One-Brain v3.0** multi-agent orchestration (**Codex `gpt-6.3-astra`**, **UI-Forge**, **OpenCode**).

---

## Core Capabilities

- **Interpret · Compile · Assemble** (all executed inside a `bwrap` Linux namespace sandbox with strict timeouts & resource limits):
  - **Interpreted:** Python 3, JavaScript (Node.js)
  - **Compiled:** C (C17 via `gcc`), C++ (C++20 via `g++`), Rust (2021 via `rustc`) with selectable `-O0` / `-O2` / `-O3`
  - **Assembled:** x86-64 GNU Assembly (`as --64` + `ld`)
- **4 Dedicated Workspace Modes:**
  1. **Learn Mode:** 24 progressive interactive lessons across all 6 languages + built-in **Pipeline Lab** (`PhantomLang`: Lexer → AST → Stack Bytecode → VM Trace → Intel x86-64 ASM).
  2. **Code Mode:** Multi-file sandboxed workspace explorer, CodeMirror 6 editor with inline diagnostics, interactive WebSocket PTY terminal, **Live Compiler Explorer ("X-Ray")** with bidirectional source ↔ Intel x86-64 assembly highlighting, and **Interactive GDB CPU Register & Stack Stepper** (`RAX–R15`, `RIP`, `RSP`, `RBP`, `EFLAGS`, stack memory).
  3. **Practice Mode:** 24 timed close-deadline drills (3 / 5 / 7 / 15 min sprints) with automated test grading and 1/3/7/14/30-day **spaced repetition**.
  4. **Projects & Boss Exams Mode:** 24 real-world project blueprints with 1-click workspace scaffolding, automated milestone verification, 1-click **Git Portfolio Export**, **6 timed Boss Fight exams**, and **Persona 5 Royal Desktop HUD Deadline Sync**.
- **Local AI Sensei:** Queries local Ollama (`qwen3-coder:latest`) for 3-tier Socratic hints, compiler error explanations, and code reviews — with deterministic offline fallback when Ollama is stopped.
- **Dual Visual Skins:** **P5R Phantom** (matte ink, crimson, gold) and **Obsidian** dark studio.

---

## Quick Start (Arch / CachyOS Linux)

```bash
# 1. Build the Rust release backend
cd backend && cargo build --release && cargo test && cd ..

# 2. Build the frontend production bundle
cd frontend && npm install && npm run build && cd ..

# 3. Launch the native GTK4/WebKitGTK 6.0 Wayland app
./scripts/phantom-ide
```

### Verification Suite
```bash
# Start backend on port 4399 and run all 53 E2E integration tests
PHANTOM_BASE_URL=http://127.0.0.1:4399 python3 tests/e2e_verify.py
```

### Optional Local AI Sensei (Ollama)
```bash
sudo systemctl start ollama
ollama pull qwen3-coder:latest
```
