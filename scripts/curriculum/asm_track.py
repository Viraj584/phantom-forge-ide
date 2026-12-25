"""Linux x86-64 Assembly (Intel Syntax, SysV ABI) 10-Module Complete Curriculum — Registers to Minimal ELF."""

def lessons():
    return [
        {
            "id": "asm-01-syscalls",
            "order": 51,
            "language": "asm_x86_64",
            "module": 1,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M1 · CPU Registers & Direct Linux x86-64 Syscalls",
            "summary": "16 general-purpose registers, sub-registers (`rax`/`eax`/`ax`/`al`), and Linux `syscall` ABI.",
            "body_md": """## 1. Mental Model: Inside the x86-64 Register File
```
64-bit:  [                    RAX (64 bits)                    ]
32-bit:                              [        EAX (32)         ]  <-- writing EAX ZEROES upper 32 bits!
16-bit:                                           [   AX (16)  ]
 8-bit:                                                [AL (8) ]
```
### Linux x86-64 Syscall Convention
Put the syscall number in **`rax`**, arguments in **`rdi, rsi, rdx, r10, r8, r9`**, and execute **`syscall`**:
- `sys_write`: `rax = 1`, `rdi = 1` (stdout), `rsi = buf_ptr`, `rdx = len`
- `sys_exit`:  `rax = 60`, `rdi = exit_code` (`xor rdi, rdi` zeroes `rdi` in 3 bytes!)

## 2. Hardcore Sprint Task
Run this zero-libc binary and step EVERY instruction in **CPU Stepper (GDB)** to watch `RAX`, `RDI`, `RSI`, `RDX`, and `RIP` live!""",
            "builtins": [
                {"name": "syscall (rax=1)", "signature": "mov rax, 1; mov rdi, 1; lea rsi, [rip+msg]; mov rdx, len; syscall", "summary": "Linux sys_write — writes bytes directly to a file descriptor."},
                {"name": "syscall (rax=60)", "signature": "mov rax, 60; xor rdi, rdi; syscall", "summary": "Linux sys_exit — terminates process cleanly (required without libc!)."},
                {"name": "xor reg, reg", "signature": "xor rdi, rdi", "summary": "Idiomatic 0-latency way to zero a register (shorter machine code than `mov rdi, 0`)."}
            ],
            "starter": """.intel_syntax noprefix
.global _start
.section .rodata
msg: .ascii "Phantom Forge x86-64\\n"
len = . - msg
.section .text
_start:
    mov rax, 1
    mov rdi, 1
    lea rsi, [rip + msg]
    mov rdx, len
    syscall
    mov rax, 60
    xor rdi, rdi
    syscall
""",
            "quiz": [
                {
                    "id": "asm-m01-q1", "kind": "concept",
                    "question": "On Linux x86-64, which register holds the syscall number before executing `syscall`?",
                    "options": ["rdi", "rax", "rsp", "rip"],
                    "answer": 1,
                    "explanation": "`rax` holds the syscall number (`1` = write, `60` = exit), and also receives the syscall return value."
                },
                {
                    "id": "asm-m01-q2", "kind": "concept",
                    "question": "What happens to the upper 32 bits of `RAX` when you execute `mov eax, 1`?",
                    "options": ["They stay unchanged", "They are AUTOMATICALLY zero-extended to 0!", "They are sign-extended", "CPU fault"],
                    "answer": 1,
                    "explanation": "Writing ANY 32-bit register (`eax`, `edi`, etc.) automatically zeroes the upper 32 bits of the 64-bit register (unlike 16-bit `ax` or 8-bit `al`)."
                },
                {
                    "id": "asm-m01-q3", "kind": "bug",
                    "question": "What happens if `_start` omits `sys_exit` (`rax=60; syscall`) at the end of a standalone assembly program?",
                    "options": ["Clean exit 0", "CPU falls through into garbage/invalid memory and crashes with SIGSEGV!", "Restarts `_start`", "Assembler error"],
                    "answer": 1,
                    "explanation": "Without libc's `_start` wrapper, there is nowhere to `ret` to — you MUST invoke `sys_exit`!"
                }
            ]
        },
        {
            "id": "asm-02-mov-lea-memory",
            "order": 52,
            "language": "asm_x86_64",
            "module": 2,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M2 · `mov` vs `lea`, Addressing Modes & RIP-Relative Data",
            "summary": "Base + Index*Scale + Disp addressing (`[rbx + rcx*8 + 16]`), `lea` address math vs memory load, `.rodata`/`.bss`.",
            "body_md": """## 1. Mental Model: `mov` Reads Memory, `lea` Computes Addresses!
```
mov rax, [rbx + 8]    ──► GOES TO RAM at address (rbx + 8) and loads the 8-byte value!
lea rax, [rbx + 8]    ──► NEVER TOUCHES RAM! Just computes rax = rbx + 8 (like C's `&p[1]`)!
```
- **x86-64 Addressing Superpower:** `[base + index * scale + disp]` where `scale` is `1, 2, 4, or 8`! Compilers even abuse `lea rax, [rdi + rdi*4]` to multiply by 5 in 1 cycle!
- **RIP-Relative (`[rip + msg]`):** Position-Independent Code (PIE) addressing required by modern Linux binaries.
- **Sections:** `.text` (executable code), `.rodata` (read-only constants), `.data` (initialized globals), `.bss` (zero-initialized space, takes 0 bytes on disk!).""",
            "builtins": [
                {"name": "lea dst, [expr]", "signature": "lea rax, [rdi + rdi*2]", "summary": "Load Effective Address — computes pointer/scale arithmetic without accessing RAM."},
                {"name": "mov byte/qword ptr", "signature": "mov byte ptr [rip + buf], al", "summary": "Explicit operand size prefix required when neither operand implies width."}
            ],
            "starter": """.intel_syntax noprefix
.global _start
.section .bss
buf: .skip 2
.section .text
_start:
    mov rdi, 3
    lea rax, [rdi + rdi*2]    # 3 + 3*2 = 9 using LEA in 1 cycle!
    add al, '0'
    mov byte ptr [rip + buf], al
    mov byte ptr [rip + buf + 1], 10
    mov rax, 1
    mov rdi, 1
    lea rsi, [rip + buf]
    mov rdx, 2
    syscall
    mov rax, 60
    xor rdi, rdi
    syscall
""",
            "quiz": [
                {
                    "id": "asm-m02-q1", "kind": "concept",
                    "question": "What is the fundamental difference between `mov rax, [rbx + 8]` and `lea rax, [rbx + 8]`?",
                    "options": ["`mov` dereferences memory at `rbx + 8`; `lea` only computes the address `rbx + 8` without reading RAM", "`lea` is slower", "`mov` cannot add 8", "No difference"],
                    "answer": 0,
                    "explanation": "`lea` = Load Effective Address (like C `&`), whereas `mov` with `[...]` loads from memory (like C `*`)."
                },
                {
                    "id": "asm-m02-q2", "kind": "predict",
                    "question": "If `rdi = 4`, what value does `lea rax, [rdi + rdi*2 + 1]` place in `rax`?",
                    "options": ["9", "13", "12", "Segfault"],
                    "answer": 1,
                    "explanation": "`4 + 4*2 + 1 = 13`, with zero memory access!"
                },
                {
                    "id": "asm-m02-q3", "kind": "concept",
                    "question": "What are the only legal scale multipliers in x86-64 `[base + index*scale + disp]`?",
                    "options": ["1, 2, 3, 4", "1, 2, 4, 8", "Any power of 2 up to 64", "Any integer"],
                    "answer": 1,
                    "explanation": "x86-64 SIB byte encodes 2 bits for scale: `1, 2, 4, or 8` (matching char/short/int/long widths)."
                }
            ]
        },
        {
            "id": "asm-03-alu-flags",
            "order": 53,
            "language": "asm_x86_64",
            "module": 3,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M3 · ALU Arithmetic, `imul`/`idiv`, Bitwise Ops & `RFLAGS`",
            "summary": "`add`/`sub`/`imul`/`div`, how `RFLAGS` (`ZF`, `SF`, `CF`, `OF`) work, and `shl`/`shr`/`sar`.",
            "body_md": """## 1. Mental Model: Every ALU Instruction Updates `RFLAGS`
```
RFLAGS bits:
  ZF (Zero Flag)      = 1 if result == 0
  SF (Sign Flag)      = 1 if result < 0 (MSB == 1)
  CF (Carry Flag)     = unsigned overflow / borrow
  OF (Overflow Flag)  = signed overflow
```
- **`imul dst, src`**: fast signed multiply (2- or 3-operand form: `imul rax, rdi, 10`).
- **`div` / `idiv` Trap:** Unsigned `div rcx` divides the 128-bit pair **`RDX:RAX`** by `rcx` → quotient in `RAX`, remainder in `RDX`! **ALWAYS `xor rdx, rdx` (unsigned) or `cqo` (signed) before dividing**, or leftover garbage in `rdx` triggers `SIGFPE`!""",
            "builtins": [
                {"name": "imul", "signature": "imul rax, rdi, 10", "summary": "Fast signed multiplication with 2- or 3-operand forms."},
                {"name": "div / cqo + idiv", "signature": "xor rdx, rdx; div rcx", "summary": "Divides RDX:RAX by operand -> quotient in RAX, remainder in RDX."},
                {"name": "shl / shr / sar", "signature": "shr rax, 1", "summary": "Logical left/right shift vs arithmetic right shift (preserves sign bit)."}
            ],
            "starter": """.intel_syntax noprefix
.global _start
.section .bss
buf: .skip 3
.section .text
_start:
    mov rax, 42
    mov rcx, 10
    xor rdx, rdx          # MUST clear rdx before unsigned div!
    div rcx               # rax = 4 (tens), rdx = 2 (ones)
    add al, '0'
    add dl, '0'
    mov byte ptr [rip + buf], al
    mov byte ptr [rip + buf + 1], dl
    mov byte ptr [rip + buf + 2], 10
    mov rax, 1
    mov rdi, 1
    lea rsi, [rip + buf]
    mov rdx, 3
    syscall
    mov rax, 60
    xor rdi, rdi
    syscall
""",
            "quiz": [
                {
                    "id": "asm-m03-q1", "kind": "bug",
                    "question": "Why must you run `xor rdx, rdx` right before `div rcx`?",
                    "options": ["`div rcx` divides the 128-bit value `RDX:RAX` by `rcx` — nonzero garbage in `rdx` gives wrong results or SIGFPE overflow!", "`div` reads the divisor from `rdx`", "Linux syscalls corrupt `rcx`", "Assembler rejects `div` without it"],
                    "answer": 0,
                    "explanation": "Because `RDX` forms the upper 64 bits of the dividend, you must zero `rdx` for unsigned `div` (or `cqo` sign-extend for `idiv`)."
                },
                {
                    "id": "asm-m03-q2", "kind": "concept",
                    "question": "After `div rcx`, which registers hold the quotient and remainder?",
                    "options": ["Quotient in `rcx`, remainder in `rax`", "Quotient in `rax`, remainder in `rdx`", "Quotient in `rdi`, remainder in `rsi`", "Both pushed onto stack"],
                    "answer": 1,
                    "explanation": "`RAX` receives the quotient and `RDX` receives the remainder — fundamental for integer-to-ASCII conversion!"
                },
                {
                    "id": "asm-m03-q3", "kind": "concept",
                    "question": "What is the difference between `shr` and `sar`?",
                    "options": ["`shr` shifts in 0 bits (unsigned divide by 2); `sar` preserves the top sign bit (signed divide by 2)", "`sar` shifts left", "`shr` only works on 8-bit registers", "No difference"],
                    "answer": 0,
                    "explanation": "Shift Arithmetic Right (`sar`) replicates the sign bit so negative two's-complement numbers stay negative."
                }
            ]
        },
        {
            "id": "asm-04-jumps-loops",
            "order": 54,
            "language": "asm_x86_64",
            "module": 4,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M4 · Comparisons (`cmp`/`test`), Conditional Jumps & Branchless `cmov`",
            "summary": "Signed (`jl`/`jg`) vs unsigned (`jb`/`ja`) jumps, `test reg, reg`, loops, and branchless `cmov`.",
            "body_md": """## 1. Mental Model: `cmp a, b` Is Just `sub a, b` That Discards the Result!
- `cmp rax, rbx` sets `RFLAGS` from `rax - rbx` without modifying `rax`.
- `test rax, rax` computes `rax & rax` — fastest way to check `== 0` (`jz`) or `< 0` (`js`)!
- **Signed vs Unsigned Jumps (CRITICAL TRAP!):**
  - Signed (`int64_t`): **`jl` / `jle` / `jg` / `jge`** (Less / Greater)
  - Unsigned (`uint64_t` / pointers): **`jb` / `jbe` / `ja` / `jae`** (Below / Above)
- **Branchless `cmovg rax, rbx`:** Moves `rbx` into `rax` ONLY if Greater — **zero branch misprediction penalty**!""",
            "builtins": [
                {"name": "cmp / test", "signature": "test rcx, rcx; jz done", "summary": "Sets RFLAGS without overwriting operands."},
                {"name": "je / jne / jl / jb", "signature": "cmp rax, rbx; jg larger", "summary": "Conditional control-flow branches (signed vs unsigned)."},
                {"name": "cmovcc", "signature": "cmp rdi, rsi; cmovl rax, rsi", "summary": "Branchless conditional move avoiding CPU pipeline flushes."}
            ],
            "starter": """.intel_syntax noprefix
.global _start
.section .bss
out: .skip 6
.section .text
_start:
    lea rbx, [rip + out]
    mov rcx, 5
    mov al, '1'
loop_top:
    mov byte ptr [rbx], al
    inc rbx
    inc al
    dec rcx
    jnz loop_top
    mov byte ptr [rbx], 10
    mov rax, 1
    mov rdi, 1
    lea rsi, [rip + out]
    mov rdx, 6
    syscall
    mov rax, 60
    xor rdi, rdi
    syscall
""",
            "quiz": [
                {
                    "id": "asm-m04-q1", "kind": "concept",
                    "question": "When comparing two unsigned addresses or `size_t` lengths, which jump means 'less than'?",
                    "options": ["jl (Jump if Less — signed!)", "jb (Jump if Below — unsigned!)", "js", "jo"],
                    "answer": 1,
                    "explanation": "Use Below/Above (`jb`/`ja`) for unsigned numbers and Less/Greater (`jl`/`jg`) for signed two's-complement numbers."
                },
                {
                    "id": "asm-m04-q2", "kind": "concept",
                    "question": "Why do compilers emit `test rax, rax; jz label` instead of `cmp rax, 0; je label`?",
                    "options": ["Shorter machine code encoding (3 bytes vs 4 bytes) and macro-fuses cleanly in x86 decoders", "`cmp` doesn't set ZF", "`test` works on floats", "No reason"],
                    "answer": 0,
                    "explanation": "`test reg, reg` avoids encoding an immediate `0` byte while setting `ZF` and `SF` identically."
                },
                {
                    "id": "asm-m04-q3", "kind": "concept",
                    "question": "Why is `cmovg` often faster than `jg` on unpredictable random data?",
                    "options": ["It avoids CPU branch-misprediction pipeline flushes (~15-20 cycles wasted per mispredict)", "It uses SIMD", "It skips `cmp`", "It reads from L1 cache"],
                    "answer": 0,
                    "explanation": "Branchless `cmov` executes linearly without risking a costly branch misprediction."
                }
            ]
        },
        {
            "id": "asm-05-stack-sysv-abi",
            "order": 55,
            "language": "asm_x86_64",
            "module": 5,
            "day": 2,
            "sprint_minutes": 35,
            "title": "M5 · The Stack (`push`/`pop`/`call`/`ret`) & System V AMD64 ABI",
            "summary": "Stack grows DOWN (`rsp -= 8`), 16-byte stack alignment, caller- vs callee-saved registers.",
            "body_md": """## 1. Mental Model: The Stack Grows Toward LOWER Addresses!
```
High Addr  ┌──────────────────┐
           │  return address  │ ◄── pushed by `call fn` (rsp -= 8)
           │  saved rbp       │ ◄── `push rbp` (rsp -= 8)
Low Addr   │  local buffer    │ ◄── `sub rsp, 16`  (rsp MUST stay 16-byte aligned before `call`!)
           └──────────────────┘
```
### Linux System V AMD64 Calling Convention (Memorize This!)
- **First 6 Integer Args:** `rdi, rsi, rdx, rcx, r8, r9`
- **Return Value:** `rax` (and `rdx` for 128-bit)
- **Callee-Saved (YOU MUST preserve if modified):** **`rbx, rbp, r12, r13, r14, r15`**
- **Caller-Saved (scratch):** `rax, rcx, rdx, rsi, rdi, r8, r9, r10, r11`""",
            "builtins": [
                {"name": "call / ret", "signature": "call add_two / ret", "summary": "`call` pushes next RIP and jumps; `ret` pops RIP back."},
                {"name": "push / pop", "signature": "push rbx; ...; pop rbx", "summary": "Adjusts RSP by -/+8 bytes to save/restore registers on stack."}
            ],
            "starter": """.intel_syntax noprefix
.global _start
.section .text
add_two:
    mov rax, rdi
    add rax, rsi
    ret

_start:
    mov rdi, 4
    mov rsi, 5
    call add_two
    add al, '0'
    sub rsp, 16
    mov byte ptr [rsp], al
    mov byte ptr [rsp + 1], 10
    mov rax, 1
    mov rdi, 1
    mov rsi, rsp
    mov rdx, 2
    syscall
    add rsp, 16
    mov rax, 60
    xor rdi, rdi
    syscall
""",
            "quiz": [
                {
                    "id": "asm-m05-q1", "kind": "concept",
                    "question": "In the Linux System V AMD64 ABI, which registers hold the first 3 integer arguments to a function?",
                    "options": ["rax, rbx, rcx", "rdi, rsi, rdx", "r8, r9, r10", "Pushed on the stack"],
                    "answer": 1,
                    "explanation": "Integer/pointer arguments go in `rdi, rsi, rdx, rcx, r8, r9` in that exact order."
                },
                {
                    "id": "asm-m05-q2", "kind": "bug",
                    "question": "If your assembly function modifies `rbx` and `r12` without saving/restoring them, what breaks?",
                    "options": ["Nothing, all registers are scratch", "Violates SysV ABI — `rbx` and `r12..r15` are callee-saved, corrupting the caller's variables!", "Assembler rejects it", "Stack overflows"],
                    "answer": 1,
                    "explanation": "Always `push`/`pop` any callee-saved registers (`rbx, rbp, r12-r15`) you touch."
                },
                {
                    "id": "asm-m05-q3", "kind": "concept",
                    "question": "What does `push rax` do to `RSP`?",
                    "options": ["Increases RSP by 8", "Decreases RSP by 8 and writes RAX to `[RSP]`", "Decreases RSP by 4", "Does not change RSP"],
                    "answer": 1,
                    "explanation": "The x86-64 stack grows downward toward lower memory addresses."
                }
            ]
        },
        {
            "id": "asm-06-syscalls-io",
            "order": 56,
            "language": "asm_x86_64",
            "module": 6,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M6 · Linux Syscall I/O: Reading Stdin (`sys_read`) & Echo Pipelines",
            "summary": "`sys_read` (`rax=0`), syscall clobbers (`rcx` & `r11`), checking return byte count in `rax`.",
            "body_md": """## 1. Mental Model: `syscall` Clobbers `RCX` and `R11`!
**Huge Gotcha:** Executing `syscall` overwrites **`rcx`** (saved return RIP) and **`r11`** (saved RFLAGS) inside the CPU! NEVER keep a loop counter in `rcx` across a `syscall` — use a callee-saved register like `rbx` or `r12` instead!
- `sys_read`: `rax = 0`, `rdi = 0` (stdin), `rsi = buf`, `rdx = max_bytes` → returns **number of bytes read** in `rax` (`0` = EOF, `< 0` = `-errno`).""",
            "builtins": [
                {"name": "sys_read (rax=0)", "signature": "xor rax, rax; xor rdi, rdi; lea rsi, [rip+buf]; mov rdx, 64; syscall", "summary": "Reads up to rdx bytes from fd 0 into buffer; returns byte count in rax."}
            ],
            "starter": """.intel_syntax noprefix
.global _start
.section .rodata
ok: .ascii "syscalls preserve rbx/r12, clobber rcx/r11!\\n"
ok_len = . - ok
.section .text
_start:
    mov r12, 2            # safe across syscalls (unlike rcx!)
repeat:
    mov rax, 1
    mov rdi, 1
    lea rsi, [rip + ok]
    mov rdx, ok_len
    syscall
    dec r12
    jnz repeat
    mov rax, 60
    xor rdi, rdi
    syscall
""",
            "quiz": [
                {
                    "id": "asm-m06-q1", "kind": "bug",
                    "question": "Why does keeping a loop counter in `rcx` across a `syscall` cause infinite loops or crashes?",
                    "options": ["The x86-64 `syscall` instruction overwrites `rcx` and `r11`!", "`rcx` is read-only", "`dec rcx` doesn't set ZF", "Linux zeroes all registers on syscall"],
                    "answer": 0,
                    "explanation": "Hardware `syscall` stores return RIP in `rcx` and RFLAGS in `r11`. Always use `r12`-`r15` or `rbx` for live values across syscalls!"
                },
                {
                    "id": "asm-m06-q2", "kind": "concept",
                    "question": "What does a negative return value in `rax` from a Linux `syscall` mean?",
                    "options": ["End of file", "An error occurred — the error number is `-rax` (e.g., `-2` = `-ENOENT`)", "Bytes remaining", "Success"],
                    "answer": 1,
                    "explanation": "Linux syscalls signal errors by returning `-errno` in `rax` (values `-4095..-1`)."
                },
                {
                    "id": "asm-m06-q3", "kind": "concept",
                    "question": "Which register holds the 4th argument to a Linux `syscall` (note how it differs from C function calls!)?",
                    "options": ["rcx", "r10 (because `syscall` clobbers `rcx`!)", "r11", "rbx"],
                    "answer": 1,
                    "explanation": "Function calls use `rcx` for arg 4, but syscalls replace `rcx` with **`r10`**!"
                }
            ]
        },
        {
            "id": "asm-07-memory-strings",
            "order": 57,
            "language": "asm_x86_64",
            "module": 7,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M7 · Arrays, Zero-Extension (`movzx`) & In-Place Byte Loops",
            "summary": "Loading bytes safely with `movzx`, two-pointer string reversal in place, and `rep movsb`.",
            "body_md": """## 1. Mental Model: Always Zero-Extend Byte Loads with `movzx`
Loading an 8-bit char into `al` leaves the upper 56 bits of `rax` untouched (potential garbage + partial-register stalls!).
- Use **`movzx eax, byte ptr [rsi]`** to load a byte cleanly and zero all upper bits of `rax`!
- **Two-Pointer Reversal:** Point `rsi` at start, `rdi` at end, swap bytes via `al`/`bl`, `inc rsi`, `dec rdi`, repeat while `rsi < rdi` (`jb`).""",
            "builtins": [
                {"name": "movzx / movsx", "signature": "movzx eax, byte ptr [rsi]", "summary": "Zero-extends or sign-extends narrow memory loads cleanly into 32/64-bit registers."},
                {"name": "rep movsb", "signature": "cld; rep movsb", "summary": "Hardware-accelerated memory copy (ERMS) from [rsi] to [rdi] for rcx bytes."}
            ],
            "starter": """.intel_syntax noprefix
.global _start
.section .data
word_buf: .ascii "REKOJ\\n"
.section .text
_start:
    lea rsi, [rip + word_buf]
    lea rdi, [rip + word_buf + 4]
rev:
    cmp rsi, rdi
    jae done
    mov al, byte ptr [rsi]
    mov bl, byte ptr [rdi]
    mov byte ptr [rsi], bl
    mov byte ptr [rdi], al
    inc rsi
    dec rdi
    jmp rev
done:
    mov rax, 1
    mov rdi, 1
    lea rsi, [rip + word_buf]
    mov rdx, 6
    syscall
    mov rax, 60
    xor rdi, rdi
    syscall
""",
            "quiz": [
                {
                    "id": "asm-m07-q1", "kind": "concept",
                    "question": "Why is `movzx eax, byte ptr [rsi]` preferred over `mov al, byte ptr [rsi]`?",
                    "options": ["`movzx` cleanly zeroes the upper bits of `rax` and avoids partial-register dependencies", "`mov al` is illegal on x86-64", "`movzx` loads 8 bytes", "No difference"],
                    "answer": 0,
                    "explanation": "Zero-extending into 32-bit `eax` clears all upper 56 bits of `rax` in one micro-op."
                },
                {
                    "id": "asm-m07-q2", "kind": "predict",
                    "question": "What does the starter program print to stdout?",
                    "options": ["REKOJ", "JOKER", "RKOJE", "Segfault"],
                    "answer": 1,
                    "explanation": "Two-pointer swap reverses bytes `0..4` (`REKOJ` -> `JOKER`) while keeping `\\n` at byte 5!"
                },
                {
                    "id": "asm-m07-q3", "kind": "bug",
                    "question": "Why is `word_buf` placed in `.section .data` instead of `.section .rodata` in the starter code?",
                    "options": ["`.rodata` is mapped read-only by the OS — writing to it causes an instant SIGSEGV!", "`.rodata` only holds integers", "`.data` is faster", "Assembler forbids strings in `.rodata`"],
                    "answer": 0,
                    "explanation": "`.rodata` pages have read-only hardware permissions; mutable buffers must live in `.data`, `.bss`, or the stack."
                }
            ]
        },
        {
            "id": "asm-08-bithacks-hex",
            "order": 58,
            "language": "asm_x86_64",
            "module": 8,
            "day": 3,
            "sprint_minutes": 30,
            "title": "M8 · Bit Manipulation, Lookup Tables & Register-to-Hex Formatting",
            "summary": "Nibble extraction (`shr` + `and 0xF`), table indexing `[r8 + rdx]`, `bswap`, and `popcnt`.",
            "body_md": """## 1. Mental Model: Formatting Any 64-Bit Register to Hex Without Libc
Each hex digit is **4 bits (one nibble)**. Shift right (`shr`), mask low 4 bits (`and rdx, 0xF`), and index a 16-byte lookup table `"0123456789ABCDEF"`!
```
0xCAFE -> nibbles: 0xC ('C'), 0xA ('A'), 0xF ('F'), 0xE ('E')
table[nibble] -> single instruction: `mov al, byte ptr [r8 + rdx]`!
```
Zero division (`div`) needed — 10x faster than base-10 formatting!""",
            "builtins": [
                {"name": "and / or / xor / not", "signature": "and rdx, 0xF", "summary": "Single-cycle bitwise masking and nibble extraction."},
                {"name": "rol / ror", "signature": "rol rbx, 4", "summary": "Rotates bits cyclically — brings top nibble down to bottom 4 bits!"}
            ],
            "starter": """.intel_syntax noprefix
.global _start
.section .rodata
hextab: .ascii "0123456789ABCDEF"
.section .bss
out: .skip 7
.section .text
_start:
    lea r8, [rip + hextab]
    lea rdi, [rip + out]
    mov byte ptr [rdi], '0'
    mov byte ptr [rdi + 1], 'x'
    mov rbx, 0xCAFE
    mov rcx, 4
    lea rdi, [rip + out + 5]
hex_loop:
    mov rdx, rbx
    and rdx, 0xF
    mov al, byte ptr [r8 + rdx]
    mov byte ptr [rdi], al
    shr rbx, 4
    dec rdi
    dec rcx
    jnz hex_loop
    mov byte ptr [rip + out + 6], 10
    mov rax, 1
    mov rdi, 1
    lea rsi, [rip + out]
    mov rdx, 7
    syscall
    mov rax, 60
    xor rdi, rdi
    syscall
""",
            "quiz": [
                {
                    "id": "asm-m08-q1", "kind": "concept",
                    "question": "How many bits does each hexadecimal character represent?",
                    "options": ["2 bits", "4 bits (one nibble, 0..15)", "8 bits", "16 bits"],
                    "answer": 1,
                    "explanation": "4 bits hold values `0..15` (`0..F`), so a 64-bit register formats into exactly 16 hex digits."
                },
                {
                    "id": "asm-m08-q2", "kind": "predict",
                    "question": "Why does `hex_loop` write backwards from `out + 5` down to `out + 2`?",
                    "options": ["`and rdx, 0xF` extracts the LEAST significant nibble (`E`) first, which belongs on the rightmost digit!", "x86-64 only decrements pointers", "To reverse the hex string", "Big-endian requirement"],
                    "answer": 0,
                    "explanation": "Extracting from least-significant to most-significant nibble fills digits right-to-left (`E`, `F`, `A`, `C` → `0xCAFE`)."
                },
                {
                    "id": "asm-m08-q3", "kind": "concept",
                    "question": "Why is base-16 formatting much faster than base-10 formatting in assembly?",
                    "options": ["Base-16 uses 1-cycle bit shifts (`shr 4`) & masks (`and 0xF`) instead of slow 20-cycle `div 10`", "Base-10 cannot run without libc", "Hex digits are 2 bytes", "No speed difference"],
                    "answer": 0,
                    "explanation": "Power-of-two bases avoid hardware division entirely."
                }
            ]
        },
        {
            "id": "asm-09-simd-sse",
            "order": 59,
            "language": "asm_x86_64",
            "module": 9,
            "day": 3,
            "sprint_minutes": 30,
            "title": "M9 · SIMD Fundamentals: `XMM` Vector Registers & Parallel Math",
            "summary": "128-bit `xmm0..xmm15` registers, `movdqu`/`paddd` adding 4 ints in 1 instruction, and ABI float args.",
            "body_md": """## 1. Mental Model: Single Instruction, Multiple Data (SIMD)
Every x86-64 CPU has sixteen 128-bit **`xmm0`–`xmm15`** registers (always guaranteed by x86-64 SSE2!):
```
xmm0:  [  1  |  2  |  3  |  4  ]   (four 32-bit ints packed in ONE register!)
xmm1:  [ 10  | 20  | 30  | 40  ]
paddd xmm0, xmm1  ──►  [ 11 | 22 | 33 | 44 ]  in ONE SINGLE CPU CYCLE!
```
- Float/double arguments in Linux SysV ABI are passed in `xmm0..xmm7`!
- Use **`movdqu`** (unaligned) or **`movdqa`** (requires 16-byte `.balign 16` alignment — SIGSEGV if unaligned!).""",
            "builtins": [
                {"name": "movdqu / movdqa", "signature": "movdqu xmm0, [rip + vec_a]", "summary": "Loads/stores 16 bytes (128 bits) between RAM and XMM register."},
                {"name": "paddd / addps", "signature": "paddd xmm0, xmm1", "summary": "Adds 4 packed 32-bit integers (or 4 floats with `addps`) simultaneously!"}
            ],
            "starter": """.intel_syntax noprefix
.global _start
.section .rodata
.balign 16
vec_a: .long 1, 2, 3, 4
vec_b: .long 2, 3, 4, 5
.section .bss
.balign 16
res: .skip 16
out: .skip 5
.section .text
_start:
    movdqa xmm0, [rip + vec_a]
    movdqa xmm1, [rip + vec_b]
    paddd  xmm0, xmm1           # [3, 5, 7, 9] in 1 instruction!
    movdqa [rip + res], xmm0
    lea rbx, [rip + res]
    lea rdi, [rip + out]
    mov rcx, 4
fmt:
    mov eax, dword ptr [rbx]
    add al, '0'
    mov byte ptr [rdi], al
    add rbx, 4
    inc rdi
    dec rcx
    jnz fmt
    mov byte ptr [rdi], 10
    mov rax, 1
    mov rdi, 1
    lea rsi, [rip + out]
    mov rdx, 5
    syscall
    mov rax, 60
    xor rdi, rdi
    syscall
""",
            "quiz": [
                {
                    "id": "asm-m09-q1", "kind": "predict",
                    "question": "What does the SIMD starter code print to stdout?",
                    "options": ["1234", "3579", "2345", "10"],
                    "answer": 1,
                    "explanation": "`paddd` adds `[1,2,3,4] + [2,3,4,5]` lane-by-lane in 1 instruction → `[3, 5, 7, 9]` → prints `3579`."
                },
                {
                    "id": "asm-m09-q2", "kind": "bug",
                    "question": "What happens if you use `movdqa` on a memory address that is NOT 16-byte aligned?",
                    "options": ["Slightly slower", "CPU raises General Protection Fault (SIGSEGV)!", "Automatically aligns it", "Zeroes the register"],
                    "answer": 1,
                    "explanation": "`movdqa` (Aligned) traps on unaligned addresses. Use `.balign 16` or `movdqu` (Unaligned)."
                },
                {
                    "id": "asm-m09-q3", "kind": "concept",
                    "question": "How many 32-bit integers fit inside one 128-bit `XMM` register?",
                    "options": ["2", "4", "8", "16"],
                    "answer": 1,
                    "explanation": "128 bits / 32 bits = 4 lanes per `XMM` register (8 in 256-bit `YMM` AVX2, 16 in 512-bit `ZMM` AVX-512)."
                }
            ]
        },
        {
            "id": "asm-10-capstone-itoa",
            "order": 60,
            "language": "asm_x86_64",
            "module": 10,
            "day": 3,
            "sprint_minutes": 40,
            "title": "M10 · Capstone: Reusable `u64_to_dec` Stack Formatter & Standalone ELF",
            "summary": "Combine SysV ABI functions, stack buffers, `div 10` loops, and syscalls into a complete reusable integer printer!",
            "body_md": """## 1. Mental Model: Building Your Own Zero-Libc `print_u64`
Putting ALL 9 modules together:
1. Allocate a 32-byte local buffer on the stack (`sub rsp, 32`).
2. Start pointer at end of buffer, append `'\\n'`.
3. Loop: `xor rdx, rdx; div rcx` (by 10), convert remainder `dl + '0'`, write backwards.
4. Call `sys_write` with exact length `(end - ptr)` and restore stack (`add rsp, 32`)!

## 2. Hardcore Capstone Task
Run this reusable standalone `print_u64` routine (printing `2026` and `1337` with zero C library!), step through it in **CPU Stepper**, then conquer **BOSS EXAM · x86-64 Calling Card**!""",
            "builtins": [
                {"name": "Stack Local Frame", "signature": "sub rsp, 32 ... add rsp, 32", "summary": "Thread-safe, zero-heap local scratch space automatically reclaimed on return."}
            ],
            "starter": """.intel_syntax noprefix
.global _start
.section .text

# print_u64(rdi = value): prints decimal value + newline to stdout
print_u64:
    sub rsp, 32
    lea rsi, [rsp + 31]
    mov byte ptr [rsi], 10
    mov rax, rdi
    mov rcx, 10
.Ldiv:
    xor rdx, rdx
    div rcx
    add dl, '0'
    dec rsi
    mov byte ptr [rsi], dl
    test rax, rax
    jnz .Ldiv
    lea rdx, [rsp + 32]
    sub rdx, rsi
    mov rax, 1
    mov rdi, 1
    syscall
    add rsp, 32
    ret

_start:
    mov rdi, 2026
    call print_u64
    mov rdi, 1337
    call print_u64
    mov rax, 60
    xor rdi, rdi
    syscall
""",
            "quiz": [
                {
                    "id": "asm-m10-q1", "kind": "concept",
                    "question": "Why does `print_u64` use a `do-while` style loop (`test rax, rax; jnz .Ldiv` at the bottom) instead of checking `rax == 0` at the top?",
                    "options": ["So `print_u64(0)` still emits the digit `'0'` instead of printing nothing!", "x86-64 doesn't support top-checked loops", "Saves 100 bytes", "Required by `div`"],
                    "answer": 0,
                    "explanation": "Checking at the bottom guarantees at least one digit is emitted even when the input is `0`."
                },
                {
                    "id": "asm-m10-q2", "kind": "concept",
                    "question": "Why is allocating the 32-byte digit buffer on the stack (`sub rsp, 32`) better than using a global `.bss` buffer?",
                    "options": ["It is automatically thread-safe, re-entrant, and takes 0 bytes in the binary", "`.bss` cannot hold characters", "Stack memory is executable", "Syscalls require stack buffers"],
                    "answer": 0,
                    "explanation": "Each call gets its own private stack buffer that disappears cleanly on `add rsp, 32`."
                },
                {
                    "id": "asm-m10-q3", "kind": "predict",
                    "question": "In `print_u64`, how is the exact byte length `rdx` for `sys_write` computed?",
                    "options": ["Hardcoded to 32", "`(rsp + 32) - rsi` (buffer end minus current start pointer)", "Counted in `rbx`", "Returned by `div`"],
                    "answer": 1,
                    "explanation": "Because `rsi` decrements backwards from `rsp + 31`, `(rsp + 32) - rsi` equals the exact digit count + newline!"
                }
            ]
        },
    ]
