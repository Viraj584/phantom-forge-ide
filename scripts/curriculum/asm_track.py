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
            "body_md": """### 1. The Register File Is the Only Storage the ALU Can Touch
A modern x86-64 core does arithmetic on **registers**, not on variables. RAM is a warehouse a few dozen cycles away. The sixteen general-purpose registers (`rax` through `r15`) are 64-bit bins that sit next to the execution units. Names you already half-know (`eax`, `ax`, `al`) are **windows** onto the same bin, not separate variables.

```text
RAX  63................................................0
     [                    RAX  (64 bits)                     ]
                              [        EAX (32)              ]  bits 31..0
                                           [   AX (16)       ]  bits 15..0
                                                [AH][AL]        AH=15..8  AL=7..0

Step 1   mov rax, -1
         RAX = FFFF FFFF FFFF FFFF

Step 2   mov eax, 1          ; a 32-bit write ZERO-EXTENDS
         RAX = 0000 0000 0000 0001
         bits 63..32 are forced to 0. This is architectural, since AMD64.

Step 3   mov ax, 0x00FF      ; a 16-bit write does NOT clear the top
         RAX = 0000 0000 0000 00FF
         bits 63..16 stay whatever they were (here already 0).

Step 4   mov al, 'A'         ; 8-bit write merges into the low byte only
         RAX = 0000 0000 0000 0041
```

`rip` is the instruction pointer (which byte of `.text` runs next). `rsp` is the stack pointer. `rflags` is a flag suitcase, taught in Module 3. You cannot `mov` into `rip` directly; `jmp`, `call`, `ret`, and `syscall` are how control moves.

```asm
.intel_syntax noprefix
mov  rax, 0x1122334455667788   # full 64-bit immediate
mov  eax, 1                    # rax becomes 0x0000000000000001
mov  al,  0x42                 # only bits 7..0 change; upper bits stay
xor  eax, eax                  # whole rax is 0 (32-bit xor zeroes rax)
```

Intel syntax, which this track uses, writes **destination first**: `mov rax, 1` means "rax gets 1". GAS needs `.intel_syntax noprefix` or it expects AT&T (`movq $1, %rax`). `noprefix` means you write `rax`, not `%rax`.

### 2. One Instruction Asks the Kernel: `syscall`
User code cannot touch the disk, the terminal, or even exit. It asks the kernel. On Linux x86-64 the instruction is `syscall` (not the old `int 0x80`). The CPU swaps to ring 0, jumps to the address in `IA32_LSTAR`, and the kernel reads your request from registers.

```text
Before syscall          Register        Role
                        rax             syscall number
                        rdi             arg 1
                        rsi             arg 2
                        rdx             arg 3
                        r10             arg 4   (NOT rcx — see the trap)
                        r8              arg 5
                        r9              arg 6

syscall executes
        │
        ▼
Kernel path             rcx  ← saved user RIP   (clobbered)
                        r11  ← saved RFLAGS     (clobbered)
                        rax  ← return value or -errno
Every other GPR is preserved by the Linux kernel.
```

Two calls are enough to build a real program with no libc:

| rax | name | rdi | rsi | rdx | what comes back in rax |
| --- | --- | --- | --- | --- | --- |
| 0 | `read` | fd | buf | count | bytes read, 0 at EOF, or `-errno` |
| 1 | `write` | fd | buf | count | bytes written, or `-errno` |
| 2 | `open` | path | flags | mode | new fd, or `-errno` |
| 3 | `close` | fd | | | 0, or `-errno` |
| 60 | `exit` | code | | | does not return |
| 231 | `exit_group` | code | | | ends every thread; glibc uses this |

File descriptor `1` is stdout and `2` is stderr, wired up by the kernel before `_start`. A write of `n` bytes needs the pointer in `rsi` and the length in `rdx`. The assembler does not know the length for you unless you compute it:

```asm
.intel_syntax noprefix
.section .rodata
msg:
    .ascii "Phantom Forge x86-64\\n"
len = . - msg                  # current location minus msg address

.section .text
    mov rax, 1                 # sys_write
    mov rdi, 1                 # stdout
    lea rsi, [rip + msg]       # pointer to the bytes (Module 2)
    mov rdx, len               # exact byte count, newline included
    syscall                    # rax = bytes written, or -errno
    # stdout: Phantom Forge x86-64
```

`xor rdi, rdi` is the idiomatic zero: it is two bytes of machine code, breaks the dependency chain, and sets `rdi` to the exit status 0. `mov rdi, 0` is correct and longer. `mov eax, 60` is enough for the exit number because the 32-bit write clears the top half, so `rax` is 60.

### 3. What the Silicon Promises, and the Trap That Breaks Loops
Sixteen GPRs, and the ABI gives each a job. Learn the jobs now; every later module uses them.

| Register | Width aliases | Linux syscall job | SysV C-call job |
| --- | --- | --- | --- |
| `rax` | `eax ax ah al` | number in, result out | return value |
| `rdi` | `edi di dil` | arg 1 | arg 1 |
| `rsi` | `esi si sil` | arg 2 | arg 2 |
| `rdx` | `edx dx dl` | arg 3 | arg 3 |
| `rcx` / `r10` | `ecx` / `r10d` | **r10 is arg 4** | **rcx is arg 4** |
| `r8` `r9` | `r8d` `r9d` | args 5 and 6 | args 5 and 6 |
| `rsp` | `esp` | unchanged by the kernel | stack pointer |
| `rbx` `rbp` `r12`–`r15` | matching 32-bit names | preserved | callee-saved |

> **Famous Trap + Official Fix**
> `syscall` **overwrites `rcx` and `r11`**. The CPU uses `rcx` to remember the user instruction pointer and `r11` to remember `rflags`. A loop written as `mov rcx, 3` / `syscall` / `dec rcx` / `jnz` dies on the second pass because `rcx` is no longer 3. **Official fix:** keep live values in `rbx` or `r12`–`r15` across a syscall, or reload them after it. The fourth syscall argument is `r10`, not `rcx`, for the same hardware reason.

Partial registers are the second foot-gun. Writing `al` does not clear `rax`. Writing `eax` does. When you want a clean 64-bit value from a byte, zero-extend (`movzx`), taught in Module 7. When you want a small constant, write the 32-bit form (`mov eax, 1`) and let the architecture zero the top.

There is no hidden runtime. If `_start` runs off the last instruction, the CPU fetches whatever bytes follow `.text` and usually dies with `SIGSEGV`. A standalone ELF must end with `sys_exit` (`rax = 60`) or `exit_group` (`rax = 231`). `ret` is meaningless here: nobody `call`ed you.

```asm
.intel_syntax noprefix
# WRONG: rcx does not survive
mov rcx, 2
mov rax, 1
syscall                        # rcx is now garbage (saved RIP)
dec rcx                        # not a countdown anymore

# RIGHT: r12 is preserved by the kernel
mov r12, 2
mov rax, 1
syscall
dec r12                        # r12 is still the counter
```

### 4. Compiler / OS Systems Connection
`gcc -nostdlib` still cannot invent an exit. The C statement `return 0;` inside `main` works only because glibc's `crt1.o` provided the real entry. That entry is `_start`. It copies `argc`/`argv` off the stack, calls `__libc_start_main`, which calls your `main`, then invokes `exit_group` with `main`'s return value. `printf("hi\\n")` is a buffered userspace library: it fills a buffer and eventually performs the same `rax=1` `syscall` you wrote by hand.

The kernel's `execve` builds a fresh address space, maps the ELF segments, puts the argument strings above the stack, sets `rsp` to a 16-byte-aligned stack, and jumps to the ELF entry with every register unspecified except `rsp`. That is why `_start` must not assume `rax` is zero. Process exit is not "falling off the page": the kernel reclaims the address space only when a task calls `exit` / `exit_group` or is killed by a signal. Exit status is the low 8 bits of `rdi`, which a shell reads as `$?`.

When a compiler emits a `write` of a constant string it typically:

1. Parks the bytes in `.rodata` (read-only pages, shareable across processes).
2. Uses a RIP-relative `lea` so the binary is position-independent (PIE), which modern Linux requires for ASLR.
3. Issues `syscall` with `rdx` holding a **byte** length, not a character count and not including a hidden C string terminator. `.ascii` does not add a NUL. `.asciz` does. `sys_write` never looks for a NUL; it trusts `rdx`.

The starter below is a complete program: one loadable code page, one read-only string, two syscalls, exit status 0, and a line on stdout. Step it in a debugger and watch `rip` walk from the `mov rax, 1` through both `syscall`s until the process disappears.
""",
            "builtins": [
                {"name": "syscall", "signature": "syscall", "summary": "Enter the Linux kernel. Number in rax; args in rdi, rsi, rdx, r10, r8, r9. Return in rax. Clobbers rcx and r11."},
                {"name": "sys_write (rax=1)", "signature": "mov eax, 1; mov edi, 1; lea rsi, [rip+msg]; mov rdx, len; syscall", "summary": "Write rdx bytes from rsi to file descriptor rdi. Returns the count or -errno."},
                {"name": "sys_exit (rax=60)", "signature": "mov eax, 60; xor edi, edi; syscall", "summary": "Terminate this thread with status edi. Required to end a nostdlib _start."},
                {"name": "sys_exit_group (rax=231)", "signature": "mov eax, 231; xor edi, edi; syscall", "summary": "Terminate every thread in the process. This is what glibc calls after main returns."},
                {"name": "xor reg, reg", "signature": "xor edi, edi", "summary": "Zero a GPR in two bytes. A 32-bit xor also clears the upper half of the 64-bit register."},
                {"name": "mov r32, imm32", "signature": "mov eax, 1", "summary": "Write the low 32 bits and zero-extend into the full 64-bit register."},
                {"name": "lea rip-relative", "signature": "lea rsi, [rip + msg]", "summary": "Load the address of a label without depending on the binary's load address."}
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
                    "question": "On Linux x86-64, which register holds the syscall number before `syscall`?",
                    "options": ["rdi", "rax", "rsp", "rip"],
                    "answer": 1,
                    "explanation": "rax carries the syscall number in and the return value out. rdi/rsi/rdx/r10/r8/r9 carry arguments."
                },
                {
                    "id": "asm-m01-q2", "kind": "predict",
                    "question": "rax holds 0xFFFFFFFFFFFFFFFF. What is rax after `mov eax, 1`?",
                    "options": ["0xFFFFFFFF00000001", "0x0000000000000001", "0x0000000100000001", "A fault, because the top half was nonzero"],
                    "answer": 1,
                    "explanation": "Any write to a 32-bit register zero-extends. The top 32 bits of rax become 0, so rax is exactly 1."
                },
                {
                    "id": "asm-m01-q3", "kind": "bug",
                    "question": "A loop keeps its counter in rcx, then executes syscall, then dec rcx. What goes wrong?",
                    "options": ["dec cannot set the zero flag", "syscall overwrites rcx with the saved user RIP, so the counter is destroyed", "The kernel zeroes every register", "rcx is illegal as a loop counter"],
                    "answer": 1,
                    "explanation": "The syscall instruction itself stores the return RIP in rcx and RFLAGS in r11. Keep live values in rbx or r12-r15."
                },
                {
                    "id": "asm-m01-q4", "kind": "concept",
                    "question": "Which register holds the 4th argument of a Linux syscall?",
                    "options": ["rcx, same as a C function", "r10, because syscall uses rcx internally", "r11", "the stack slot at [rsp]"],
                    "answer": 1,
                    "explanation": "Function calls pass arg 4 in rcx. The syscall ABI moves arg 4 to r10 so the CPU can occupy rcx."
                },
                {
                    "id": "asm-m01-q5", "kind": "bug",
                    "question": "What happens if _start returns with ret instead of sys_exit?",
                    "options": ["The process exits 0, like main", "The assembler inserts exit for you", "ret pops a garbage return address and execution falls into unmapped memory", "The kernel restarts _start"],
                    "answer": 2,
                    "explanation": "Nobody called _start. There is no return address. A nostdlib program must invoke exit or exit_group."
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
            "body_md": """### 1. Brackets Mean a Memory Trip; `lea` Means Arithmetic
`mov` copies bits. If the source is written with brackets, those bits come from RAM. `lea` (load effective address) uses the **same address encoding** but never visits RAM: it writes the computed address into the destination.

```text
rbx = 0x1000

mov rax, [rbx + 8]
    address bus: 0x1008
    rax ← the 8 bytes sitting at 0x1008

lea rax, [rbx + 8]
    address bus: idle
    rax ← 0x1008          ; the number 0x1008, not the bytes stored there

Same syntax, opposite meaning.
C analogy:  mov rax, [rbx]  is  rax = *rbx
            lea rax, [rbx]  is  rax = rbx
```

The general memory operand is the **SIB** form: **base + index × scale + displacement**. Scale is the only part that is not a full integer. The scale field in the SIB byte is two bits, so the hardware offers exactly four multipliers.

```text
SIB byte (one byte of the instruction)
  bits 7..6   scale     00 → ×1    01 → ×2    10 → ×4    11 → ×8
  bits 5..3   index     which GPR is the index (rsp encoding means "no index")
  bits 2..0   base      which GPR is the base

Address = base + index * scale + disp
disp is 0, 8, or 32 bits, sign-extended to 64.

Examples
  [rbx]                  base only
  [rbx + 16]             base + disp
  [rbx + rcx*8]          base + index*8          ; the n-th qword of an array
  [rbp + rdx*4 + 4]      base + index*4 + disp   ; the n-th dword, plus a header
  [rip + msg]            RIP-relative            ; no index, different encoding
```

Compilers abuse `lea` as a fast adder. `lea rax, [rdi + rdi*4]` is `rax = rdi * 5` in one instruction, and `lea` does **not** modify `rflags`. That matters when you need a pointer and also need the flags from a `cmp` you just did.

```asm
.intel_syntax noprefix
mov rdi, 4
lea rax, [rdi + rdi*2 + 1]     # rax = 4 + 8 + 1 = 13, RAM untouched
lea rcx, [rdi + rdi*4]         # rcx = 4 * 5 = 20
mov rdx, [rdi + rdi*2 + 1]     # FAULT or nonsense: 13 is not a mapped address
```

### 2. Four Sections, Four Permissions
The assembler does not emit a flat blob. It emits **sections**, and the linker plus the kernel turn them into pages with hardware permissions.

| Section | Disk bytes | Page permission | Put this here |
| --- | --- | --- | --- |
| `.text` | real | read + execute | instructions |
| `.rodata` | real | read only | strings, jump tables, `hextab` |
| `.data` | real | read + write | globals with a nonzero initial value |
| `.bss` | none (just a size) | read + write | zeroed buffers (`.skip N`) |

```text
ELF load
  .text   RX   0x401000  [mov][lea][syscall]...
  .rodata R    0x402000  "Phantom Forge\\n"  "0123456789ABCDEF"
  .data   RW   0x403000  dword 42
  .bss    RW   0x404000  (no file bytes; kernel hands you zeros)

A store to .rodata:
  mov byte ptr [rip + msg], 'X'
        │
        ▼
  MMU sees a page without W
        │
        ▼
  SIGSEGV    (the famous trap below)
```

`.skip 2` in `.bss` reserves two zero bytes and adds nothing to the file. That is why large buffers belong there. A mutable table that starts nonzero belongs in `.data`. A table you only read belongs in `.rodata` so a stray store crashes immediately instead of corrupting a constant.

Size prefixes matter the moment neither operand reveals a width. `mov [rip + buf], 10` is rejected or ambiguous: 10 could be a byte, a word, or a dword. Write `mov byte ptr [rip + buf], 10`. `mov rax, [rip + buf]` is unambiguous (64-bit destination) and reads eight bytes.

```asm
.intel_syntax noprefix
.section .bss
buf: .skip 2                       # two zero bytes, no disk payload

.section .text
mov rdi, 3
lea rax, [rdi + rdi*2]             # rax = 9
add al, '0'                        # al = '9'
mov byte ptr [rip + buf], al
mov byte ptr [rip + buf + 1], 10   # newline, width stated explicitly
```

RIP-relative addressing (`[rip + buf]`) encodes "this many bytes from the next instruction". The loader may place the PIE binary anywhere; the displacement still lands on `buf`. Absolute `mov rsi, offset buf` breaks under ASLR unless you are writing a non-PIE static binary on purpose.

### 3. Walk a Tiny Array by Hand
Picture four qwords at `rbx = 0x5000`: values 10, 20, 30, 40.

```text
address     0x5000   0x5008   0x5010   0x5018
contents    10       20       30       40
index       0        1        2        3

rcx = 2
lea rax, [rbx + rcx*8]       rax = 0x5010     address of element 2
mov rax, [rbx + rcx*8]       rax = 30         value of element 2
mov dword ptr [rbx + rcx*4], eax
    scale 4 is for 4-byte elements; mixing *8 math with a dword store
    writes the wrong slot. Scale must match the element size.
```

```asm
.intel_syntax noprefix
# sum qwords [rbx], [rbx+8], [rbx+16] into rax — flags left to the caller
xor eax, eax
add rax, [rbx]                     # 8-byte load, scale implicit
add rax, [rbx + 8]
add rax, [rbx + rcx*8]             # rcx holds the element index
# lea rdx, [rbx + rcx*8]           # same address, no load, flags unchanged
```

`add al, '0'` only works for a digit 0–9 already sitting in `al`. It is a character conversion, not a memory operation. The address of the output buffer still has to come from `lea` (or from `rsp` math in later modules).

> **Famous Trap + Official Fix**
> Writing through a pointer into `.rodata` looks like a normal `mov byte ptr [rip + msg], al` and assembles cleanly. At run time the page is mapped read-only, so the store raises **SIGSEGV**. **Official fix:** mutable bytes live in `.data`, `.bss`, or a stack slot (`sub rsp` / `[rsp]`). `.rodata` is for bytes you are willing to share and never patch. The starter keeps its output in `.bss` and only *reads* immediates.

A second trap sits beside it: `lea rax, [rip + buf]` is a 64-bit address, while `mov eax, [rip + buf]` loads the **contents** and zeroes the top half of `rax`. Swapping them prints a pointer as if it were four ASCII bytes, or jumps to a character.

### 4. Compiler / OS Systems Connection
Every C expression `a[i]` with `a` a pointer to an 8-byte type becomes `[base + i*8]`. The compiler's job is to keep `base` in a register and to pick `lea` when the program asked for `&a[i]`. `gcc -S -masm=intel` on `return p[i];` shows `mov rax, QWORD PTR [rdi+rsi*8]`. The same function returning `&p[i]` shows `lea rax, [rdi+rsi*8]`.

Position-independent executables are the OS connection. The dynamic linker maps the file at a random slide. RIP-relative operands need no relocation fixup for internal data: the distance from the instruction to `msg` is a link-time constant. That is why this track writes `lea rsi, [rip + msg]` instead of a raw absolute address. Global Offset Table accesses (`printf@GOTPCREL`) are the same encoding aimed at a pointer cell the dynamic linker fills in.

The loader's permission bits come from ELF program headers (`PF_R`, `PF_W`, `PF_X`). A section with the write flag clear becomes a page the MMU rejects stores to. Security features sit on top of that: NX means `.data` is not executable, and RELRO relocates then mprotects the GOT read-only. Hand-written assembly joins that world the moment you pick a section. The starter multiplies by 3 with `lea`, turns the digit into an ASCII byte, stores it in `.bss`, and writes two bytes to stdout — address math, a sized store, and a syscall, with no libc.
""",
            "builtins": [
                {"name": "mov", "signature": "mov rax, [rbx + rcx*8 + 16]", "summary": "Copy an immediate, register, or memory operand. Brackets dereference RAM."},
                {"name": "lea", "signature": "lea rax, [rdi + rdi*4]", "summary": "Compute base+index*scale+disp into a register. Does not read RAM and does not change rflags."},
                {"name": "byte/word/dword/qword ptr", "signature": "mov byte ptr [rip + buf], al", "summary": "Force the memory operand width when neither side implies it."},
                {"name": ".section .rodata", "signature": ".section .rodata", "summary": "Read-only bytes. Stores fault. Shared constants and lookup tables."},
                {"name": ".section .data", "signature": ".section .data", "summary": "Initialized mutable globals, present on disk, mapped read-write."},
                {"name": ".section .bss / .skip", "signature": "buf: .skip 64", "summary": "Zero-filled mutable storage. Reserves size without emitting file bytes."},
                {"name": "RIP-relative operand", "signature": "lea rsi, [rip + buf]", "summary": "PIC-friendly address of a label, encoded as a displacement from the next instruction."}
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
                    "question": "What is the difference between `mov rax, [rbx + 8]` and `lea rax, [rbx + 8]`?",
                    "options": ["mov loads the qword at rbx+8; lea writes the address rbx+8 and does not touch RAM", "lea is only a slower mov", "mov cannot encode a displacement", "They are the same instruction"],
                    "answer": 0,
                    "explanation": "Brackets on mov dereference. lea consumes the same addressing form and stores the effective address."
                },
                {
                    "id": "asm-m02-q2", "kind": "predict",
                    "question": "rdi is 4. What does `lea rax, [rdi + rdi*2 + 1]` put in rax?",
                    "options": ["9", "13", "12", "A segfault, because brackets always load"],
                    "answer": 1,
                    "explanation": "4 + 4*2 + 1 = 13. lea never dereferences, so a small integer result is fine."
                },
                {
                    "id": "asm-m02-q3", "kind": "concept",
                    "question": "Which scale factors can the SIB byte encode?",
                    "options": ["Any integer", "1, 2, 4, and 8 only", "1, 2, 3, and 4", "Any power of two up to 64"],
                    "answer": 1,
                    "explanation": "The scale field is two bits: ×1, ×2, ×4, ×8, matching 1-, 2-, 4-, and 8-byte elements."
                },
                {
                    "id": "asm-m02-q4", "kind": "bug",
                    "question": "A program does `mov byte ptr [rip + msg], 'Z'` with msg in `.section .rodata`. What happens when that instruction runs?",
                    "options": ["The character changes and write prints it", "The assembler rejects .rodata stores", "The store raises SIGSEGV because the page is not writable", "The kernel copies the page and the store succeeds silently"],
                    "answer": 2,
                    "explanation": ".rodata is mapped read-only. Mutable buffers belong in .data, .bss, or the stack."
                },
                {
                    "id": "asm-m02-q5", "kind": "predict",
                    "question": "Why does the Module 2 starter print a single digit and a newline?",
                    "options": ["lea computes 9, add al, '0' makes the ASCII digit, and the next byte is 10", "syscall prints rax as a decimal number", "The .bss buffer was preloaded with '9'", "add al, '0' writes nine bytes"],
                    "answer": 0,
                    "explanation": "rdi is 3, lea yields 9, adding the character code of '0' produces '9', and byte 1 is a newline."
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
            "body_md": """### 1. Arithmetic Writes a Result and a Flag Suitcase
`add`, `sub`, `inc`, `dec`, `and`, `or`, `xor`, shifts, and compares all update **RFLAGS**. Later modules branch on those bits. If you do not know which bit means what, every `jl` looks like a coin flip.

```text
RFLAGS (the bits this track actually tests)
 bit 0   CF   Carry        unsigned overflow, or a borrow from sub
 bit 2   PF   Parity       even number of 1-bits in the low byte
 bit 6   ZF   Zero         result was 0
 bit 7   SF   Sign         copy of the result's top bit (negative if signed)
 bit 11  OF   Overflow     signed result does not fit the operand width

Worked add, 8-bit, so the bits fit on one line
  al = 200 (unsigned) = -56 (signed)     11001000
  add al, 100                            01100100
  result 300 does not fit in 8 bits      00101100   → 44 stored
  CF = 1   the unsigned sum needed a 9th bit
  OF = 1   two same-sign inputs produced the opposite sign
  ZF = 0   result is not zero
  SF = 0   top bit of the stored result is 0

Same bits, two interpretations. CF is the unsigned story. OF is the signed story.
```

`inc` and `dec` update ZF, SF, and OF but **leave CF alone**. That is why a loop written `dec rcx / jnz` is fine, and why `adc` (add with carry) after a thoughtless `dec` still sees the old carry.

```asm
.intel_syntax noprefix
mov eax, 200
add al, 100                # al = 44, CF=1, OF=1
mov eax, 1
sub eax, 1                 # eax = 0, ZF=1, SF=0
mov eax, 5
sub eax, 7                 # eax = -2 (0xFFFFFFFE), SF=1, CF=1 (borrow)
```

`and`, `or`, and `xor` clear OF and CF and set ZF/SF from the result. `xor eax, eax` is a zeroing idiom **and** it sets ZF. `not` flips bits and does not change flags. `neg rax` is `0 - rax` and does set flags; CF is cleared only when the operand was already 0.

### 2. Multiply Is Easy; Divide Reads a 128-bit Input
The two- and three-operand forms of `imul` are what compilers emit for ordinary signed math. They write one register and the flags, and they do not touch `rdx`.

```asm
.intel_syntax noprefix
mov rdi, 6
imul rax, rdi, 7           # rax = 42, rdx unchanged
imul rax, rdi              # rax = rax * rdi
lea rax, [rdi + rdi*4]     # rax = rdi * 5, flags unchanged — prefer lea for ×3, ×5, ×9
```

`mul` and the one-operand `imul` are the widening forms: they multiply `rax` by the operand and write the 128-bit product to **rdx:rax**. Use those when you truly need the high half.

Division always reads a double-width dividend.

```text
Unsigned div rcx          Signed idiv rcx
  dividend  RDX:RAX         dividend  RDX:RAX
  divisor   rcx             divisor   rcx
  rax ← quotient            rax ← quotient
  rdx ← remainder           rdx ← remainder

  Prepare RDX with:         Prepare RDX with:
  xor edx, edx              cqo
  (high half is 0)          (copy the sign bit of rax into every bit of rdx)

If the quotient does not fit in rax, or the divisor is 0,
the CPU raises #DE. Linux delivers that as SIGFPE.
```

```asm
.intel_syntax noprefix
mov rax, 42
mov rcx, 10
xor edx, edx               # high half of the unsigned dividend
div rcx                    # rax = 4, rdx = 2
add al, '0'                # '4'
add dl, '0'                # '2'

mov rax, -42
mov rcx, 10
cqo                        # rdx = all 1s, because rax is negative
idiv rcx                   # toward zero: rax = -4, rdx = -2
```

`xor edx, edx` before an **unsigned** `div` is not optional politeness. `rdx` is whatever the previous instruction left there. A leftover `1` turns the dividend into `2^64 + rax`, the quotient often does not fit, and the process dies with SIGFPE. `cqo` is the signed partner: it is "convert quadword to octword", sign-extending `rax` into `rdx`. Using `xor edx, edx` before `idiv` of a negative `rax` treats the number as a huge unsigned value and the quotient is wrong.

### 3. Shifts Are Divides by Powers of Two, With a Sign Choice
`shl` brings zeros in from the right. `shr` brings zeros in from the left (logical, unsigned). `sar` copies the old sign bit back in (arithmetic, signed). `sal` is an alias of `shl`.

```text
rax = 0b1111...1000   (-8 as a signed qword, low bits shown as 1000)

shr rax, 1    → 0b0111...1100    logical: zero enters at bit 63
sar rax, 1    → 0b1111...1100    arithmetic: sign bit replicates, value stays -4

A negative number shifted with shr becomes a huge unsigned value.
A negative number shifted with sar stays negative and divides by 2
toward -infinity (not toward zero — idiv is the toward-zero one).
```

```asm
.intel_syntax noprefix
mov eax, -8
shr eax, 1                 # large positive, CF = the bit that fell off
mov eax, -8
sar eax, 1                 # eax = -4
shl rax, 3                 # rax *= 8, for a byte index → qword index
```

The bit that shifts out lands in CF. `shl`/`shr`/`sar` by 1 are the forms that also define OF in the way textbooks describe; larger counts leave OF undefined. Prefer an immediate count or `cl`. A variable count in another register is not encodable.

> **Famous Trap + Official Fix**
> Forgetting `xor edx, edx` before `div`, or using `xor` when you needed `cqo` before `idiv`. The divisor is **not** `rdx`. `rdx` is the **high half of the dividend**. Garbage there means a wrong quotient or **SIGFPE**. **Official fix:** `xor edx, edx` immediately before every unsigned `div`, and `cqo` immediately before every signed `idiv`. Do it even when you "know" `rdx` is zero — the next edit will insert a `mul` and `rdx` will not be zero anymore. The starter does this before dividing 42 by 10.

`test` and `cmp` are ALU ops that set flags and throw the result away. They belong to Module 4, but you already have the model: `cmp a, b` is `sub` with no writeback, so CF is the unsigned borrow and OF/SF describe the signed difference.

### 4. Compiler / OS Systems Connection
C's `/` and `%` on unsigned operands become `xor edx, edx` / `div`. On signed operands they become `cqo` / `idiv`. The remainder keeps the sign of the dividend, matching C99 toward-zero division, which is why `(-42) % 10` is `-2` and not `8`. A compiler is free to replace `/ 8` on an unsigned value with `shr rax, 3`, and `/ 8` on a signed value with `sar` plus a fixup when it must round toward zero. Reading the assembly is how you see which one you got.

Integer overflow in C signed arithmetic is undefined; the hardware still produces two's-complement wrap and sets OF. Unsigned wrap is defined in C and is exactly CF. Sanitizers insert branches on OF because the silicon already computed the bit the language asked to pretend does not exist.

`#DE` is a hardware exception, vector 0. The kernel's trap handler turns it into `SIGFPE` for the faulting thread. That is the same signal you get from integer division by zero in a C program, because that C program executed `idiv` with `rcx = 0`. There is no software check unless the compiler added one.

The starter divides 42 by 10 with a cleared `rdx`, converts quotient and remainder to ASCII, and writes `42` plus a newline. That is the kernel of every integer printer in Module 10: quotient walks left, remainder is the next digit.
""",
            "builtins": [
                {"name": "add / sub", "signature": "add rax, rbx", "summary": "Two's-complement add or subtract. Sets ZF, SF, CF, and OF."},
                {"name": "inc / dec", "signature": "dec rcx", "summary": "Add or subtract 1. Updates ZF and SF but does not change CF."},
                {"name": "imul", "signature": "imul rax, rdi, 10", "summary": "Signed multiply. Two- and three-operand forms write one register and leave rdx alone."},
                {"name": "div", "signature": "xor edx, edx; div rcx", "summary": "Unsigned divide of rdx:rax by the operand. Quotient in rax, remainder in rdx."},
                {"name": "cqo / idiv", "signature": "cqo; idiv rcx", "summary": "cqo sign-extends rax into rdx. idiv then performs signed division of that pair."},
                {"name": "shl / shr / sar", "signature": "sar rax, 1", "summary": "Shift left, logical shift right (zero fill), or arithmetic shift right (sign fill)."},
                {"name": "and / or / xor / not", "signature": "xor eax, eax", "summary": "Bitwise logic. and/or/xor set flags and clear CF/OF. not does not touch flags."}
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
                    "question": "Why must `xor rdx, rdx` run immediately before unsigned `div rcx`?",
                    "options": ["div reads the divisor from rdx", "div divides the 128-bit pair rdx:rax, so a dirty rdx corrupts the quotient or raises SIGFPE", "The assembler rejects div unless rdx was zeroed", "div uses rdx as the loop counter"],
                    "answer": 1,
                    "explanation": "rdx is the high 64 bits of the dividend. Zero it for unsigned div. Use cqo instead for signed idiv."
                },
                {
                    "id": "asm-m03-q2", "kind": "predict",
                    "question": "After `mov rax, 42` / `xor edx, edx` / `mov rcx, 10` / `div rcx`, what is in rax and rdx?",
                    "options": ["rax = 42, rdx = 10", "rax = 4, rdx = 2", "rax = 2, rdx = 4", "rax = 420, rdx = 0"],
                    "answer": 1,
                    "explanation": "The quotient lands in rax and the remainder in rdx. 42 = 4*10 + 2."
                },
                {
                    "id": "asm-m03-q3", "kind": "concept",
                    "question": "Which flag reports unsigned overflow, and which reports signed overflow?",
                    "options": ["ZF unsigned, SF signed", "CF unsigned, OF signed", "OF unsigned, CF signed", "PF unsigned, ZF signed"],
                    "answer": 1,
                    "explanation": "CF is the extra bit unsigned arithmetic needed. OF is set when the signed interpretation wraps."
                },
                {
                    "id": "asm-m03-q4", "kind": "concept",
                    "question": "What does `sar rax, 1` do that `shr rax, 1` does not?",
                    "options": ["Shifts left", "Fills the vacated top bit with the old sign bit", "Divides by 10", "Clears rdx"],
                    "answer": 1,
                    "explanation": "sar is an arithmetic right shift. shr is logical and fills with zero, which breaks negative values."
                },
                {
                    "id": "asm-m03-q5", "kind": "bug",
                    "question": "rax is negative and you execute `xor edx, edx` then `idiv rcx`. What did you get wrong?",
                    "options": ["idiv does not use rdx", "The high half must be a copy of the sign (`cqo`), not zero, or the dividend is no longer the signed value in rax", "idiv cannot divide by rcx", "xor clears rax as well"],
                    "answer": 1,
                    "explanation": "cqo replicates bit 63 of rax across rdx. Zeroing rdx forces a non-negative 128-bit dividend."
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
            "body_md": """### 1. `cmp` and `test` Only Exist to Set Flags
`cmp a, b` computes `a - b`, sets RFLAGS exactly like `sub`, and **discards the difference**. `test a, b` computes `a & b`, sets flags exactly like `and`, and discards that too. The operands are unchanged. Control flow is then a matter of reading one or two flag bits.

```text
cmp rax, rbx     ; flags from rax - rbx, rax stays put
        │
        ├─ ZF = 1  →  equal            je / jz
        ├─ CF = 1  →  unsigned below   jb / jc
        ├─ SF ≠ OF →  signed less      jl
        └─ ZF = 0 and SF = OF → signed greater   jg

test rax, rax    ; flags from rax & rax
        ZF = 1 if rax was 0
        SF = 1 if bit 63 was 1
        cheaper encoding than cmp rax, 0
```

`test rcx, rcx` / `jz done` is the zero check you will see in every compiler listing. It is one byte shorter than `cmp rcx, 0` and it macro-fuses with the jump on Intel and AMD decoders: the pair is one micro-op, not two.

```asm
.intel_syntax noprefix
cmp rax, rbx
je  same                       # ZF
ja  rax_above_unsigned         # CF=0 and ZF=0
jg  rax_greater_signed         # ZF=0 and SF=OF

test rdi, rdi
jz  pointer_was_null           # ZF from rdi & rdi
js  top_bit_set                # SF
```

`jcc` names come in pairs (`je`/`jz` are the same opcode). Learn the semantic names: **Above/Below** for unsigned, **Greater/Less** for signed.

### 2. The Same Bits, Two Comparisons
Take the byte values `0xFF` and `0x01`.

```text
al = 0xFF     rbx low byte = 0x01
cmp al, bl              ; 0xFF - 0x01, al unchanged

As unsigned:  255 ? 1     255 is above 1      CF=0  → ja would jump, jb would not
As signed:    -1 ? 1      -1 is less than 1   SF≠OF → jl would jump, jg would not

Same cmp. Opposite English answers.
Pointers, sizes, and bit masks are unsigned → jb / jbe / ja / jae
Differences that may be negative are signed → jl / jle / jg / jge
```

| English | Signed (jl family) | Unsigned (jb family) | Flags |
| --- | --- | --- | --- |
| equal | `je` | `je` | ZF=1 |
| not equal | `jne` | `jne` | ZF=0 |
| less / below | `jl` | `jb` | signed SF≠OF / unsigned CF=1 |
| less or equal | `jle` | `jbe` | signed, or ZF / unsigned CF or ZF |
| greater / above | `jg` | `ja` | inverse of the less-or-equal test |
| greater or equal | `jge` | `jae` | signed SF=OF / unsigned CF=0 |

```asm
.intel_syntax noprefix
# countdown: five ASCII digits '1'..'5' then a newline
lea rbx, [rip + out]
mov ecx, 5
mov al, '1'
.Ltop:
    mov [rbx], al
    inc rbx
    inc al
    dec ecx                    # ZF=1 when ecx hits 0; CF unchanged
    jnz .Ltop
```

A counted loop is `dec` plus `jnz` when the counter is a GPR you own. Do not use `rcx` if a `syscall` sits inside the body (Module 1). `loop` exists (`dec rcx` / `jnz` in one instruction) and is slower on current CPUs; compilers do not emit it. Prefer `dec` / `jnz`.

Forward jumps that skip a block, and backward jumps that repeat a block, are the entire control-flow vocabulary. `jmp` is unconditional and does not read flags.

### 3. Branchless `cmov` When the Branch Is a Coin Flip
A conditional jump that the CPU predicts wrong costs a pipeline flush, on the order of a dozen to twenty cycles. If the condition is data-dependent and roughly 50/50, a **conditional move** is often faster: the CPU always executes the instruction, and the write happens only when the flags say so.

```asm
.intel_syntax noprefix
# signed max(rdi, rsi) → rax, no jump
mov rax, rdi
cmp rax, rsi
cmovl rax, rsi                 # rax = rsi only when rax was signed-less

# unsigned clamp of rdx to 100
cmp rdx, 100
cmova rdx, [rip + cap]         # cap is a qword 100 in .rodata
```

`cmovcc` reads flags the same way `jcc` does, so the signed/unsigned split is identical: `cmovl` is signed, `cmovb` is unsigned. The source may be memory, which is always read even when the move is suppressed. Do not `cmov` from a pointer you have not checked: the load still happens.

> **Famous Trap + Official Fix**
> Using `jl` to compare pointers or `size_t` lengths. A high bit set means "large address" to the machine and "negative" to `jl`, so a range check near the top of the user address space branches the wrong way and the loop walks off the mapping. **Official fix:** `jb` / `ja` / `jbe` / `jae` for addresses, lengths, and any `unsigned` C type. Reserve `jl` / `jg` for values whose high bit is a sign. The starter's `jnz` is neither: it only watches ZF after `dec`.

`setcc` is the flag-to-byte cousin: `setl al` writes 1 or 0 into `al` and leaves the rest of `rax` alone, so pair it with `movzx eax, al` when you need a clean 0/1 integer.

### 4. Compiler / OS Systems Connection
`if (a < b)` in C is lowered only after the compiler knows the types. `unsigned a, b` produces `cmp` / `jb`. `int a, b` produces `cmp` / `jl`. `gcc -Wall` cannot save you if you compare `size_t` with a signed `-1`: the signed operand is converted, and the assembly shows `cmp` against `0xFFFFFFFFFFFFFFFF`, which is the bug hunters file under "loop runs forever".

Optimizers turn some branches into `cmov` or into `setcc` plus a subtract (`rax = rax - (rcx & mask)`). They leave a real `jcc` when the branch is predictable (a loop back-edge, an error check that almost never fires) because a predicted jump is cheaper than a forced data dependency through `cmov`. Profile-guided optimization exists largely to make that choice with real probabilities.

The OS connection is indirect jumps: `jmp [rax]` and `call [rax]` are how virtual calls and signal returns work, and they are what control-flow integrity (endbr64, Intel CET) tries to police. A direct `jmp .Ltop` needs no such check; the displacement is inside the instruction. The starter is the direct kind: a five-trip loop writing `'1'` through `'5'`, then `sys_write` of six bytes (`12345\\n`) and `sys_exit`. Single-step it and watch ZF stay 0 until `ecx` drops from 1 to 0.
""",
            "builtins": [
                {"name": "cmp", "signature": "cmp rax, rbx", "summary": "Set flags from destination minus source. Does not write the result."},
                {"name": "test", "signature": "test rax, rax", "summary": "Set flags from a bitwise AND without writing. The usual zero and sign check."},
                {"name": "jmp", "signature": "jmp .Ltop", "summary": "Unconditional relative jump. Does not read flags."},
                {"name": "je / jne / jz / jnz", "signature": "dec ecx; jnz .Ltop", "summary": "Jump if equal or not, based only on ZF."},
                {"name": "jl / jg / jle / jge", "signature": "cmp rax, rbx; jg .Lgreater", "summary": "Signed comparisons. They consult SF and OF, plus ZF for the inclusive forms."},
                {"name": "jb / ja / jbe / jae", "signature": "cmp rdi, rsi; jb .Lbelow", "summary": "Unsigned comparisons. They consult CF, plus ZF for the inclusive forms."},
                {"name": "cmovcc", "signature": "cmovl rax, rsi", "summary": "Conditional move using the same flags as jcc. No pipeline flush when the condition is unpredictable."}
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
                    "question": "Which jump means unsigned less-than for pointers and size_t?",
                    "options": ["jl", "jb", "js", "jo"],
                    "answer": 1,
                    "explanation": "jb reads CF, the unsigned borrow. jl reads the signed combination of SF and OF."
                },
                {
                    "id": "asm-m04-q2", "kind": "predict",
                    "question": "al = 0xFF, bl = 1, then `cmp al, bl`. Which jumps are taken?",
                    "options": ["both jl and jb", "jl only (signed -1 < 1) and not jb (unsigned 255 is not below 1)", "jb only", "neither"],
                    "answer": 1,
                    "explanation": "0xFF is -1 signed and 255 unsigned. Signed less-than is true; unsigned below is false."
                },
                {
                    "id": "asm-m04-q3", "kind": "bug",
                    "question": "A bounds check on two char pointers uses `cmp rsi, rdi` / `jl keep_going`. What fails when both pointers are above 0x8000000000000000?",
                    "options": ["cmp cannot compare addresses", "jl treats a high MSB as negative, so the order of two large addresses comes out backwards", "jl always falls through", "Pointers must be compared with js"],
                    "answer": 1,
                    "explanation": "Addresses are unsigned. ja/jb are the comparisons that match pointer order across the whole 64-bit space."
                },
                {
                    "id": "asm-m04-q4", "kind": "concept",
                    "question": "Why do compilers emit `test rax, rax` instead of `cmp rax, 0` before a jump-if-zero?",
                    "options": ["cmp does not set ZF", "test is a shorter encoding and macro-fuses with the conditional jump", "test also clears rax", "cmp is illegal with an immediate 0"],
                    "answer": 1,
                    "explanation": "test reg, reg avoids an immediate byte and sets ZF and SF from the register itself."
                },
                {
                    "id": "asm-m04-q5", "kind": "predict",
                    "question": "What does the Module 4 starter write to stdout?",
                    "options": ["12345 followed by a newline", "54321 followed by a newline", "55555 followed by a newline", "nothing, because jnz is unsigned-only"],
                    "answer": 0,
                    "explanation": "al starts at '1' and increments once per trip. Five trips store '1','2','3','4','5', then a newline."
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
            "body_md": """### 1. The Stack Grows Down, One Push at a Time
`rsp` points at the **last stored** qword, not at the next free slot. `push rax` subtracts 8, then writes `rax` to `[rsp]`. `pop rax` reads `[rsp]`, then adds 8. Lower addresses are "deeper" in the call chain. Nothing in hardware stops you from `push`ing until you hit the guard page; that page exists so the overflow becomes a clean `SIGSEGV` instead of a silent smash of other mappings.

```text
High addresses
0x7fffffffe480   [ argc ] [ argv pointers ... ]     built by the kernel for _start
                 ...
                 [ return address ]                 call does:  rsp -= 8; [rsp] = next rip
                 [ saved rbp ]                      push rbp
                 [ saved rbx ]                      push rbx          callee-saved
                 [ local 32 bytes ]                 sub rsp, 32
Low addresses    rsp → next push lands here

call add_two
    1. rsp = rsp - 8
    2. [rsp] = address of the instruction after call
    3. rip  = add_two

ret
    1. rip = [rsp]
    2. rsp = rsp + 8
```

A frame pointer is optional. If you keep one, the prologue is `push rbp` / `mov rbp, rsp` / `sub rsp, N`, and locals are `[rbp - k]` while the return address is `[rbp + 8]`. Compilers often omit `rbp` (`-fomit-frame-pointer`, the default at `-O1` and up) and address locals from `rsp`. You then owe the reader a comment, because every `push` in the body changes the displacement of every local.

```asm
.intel_syntax noprefix
add_two:                           # rdi + rsi → rax
    mov rax, rdi
    add rax, rsi
    ret

_start:
    mov rdi, 4
    mov rsi, 5
    call add_two                   # rax = 9, return address popped by ret
```

The **red zone** is a System V specialty: 128 bytes immediately below `rsp` that a **leaf** function (one that makes no calls) may use without moving `rsp`. Signal handlers on Linux do not clobber it. The moment you `call` anything, the red zone is fair game for the callee and you must allocate with `sub rsp` instead.

### 2. Who May Trash Which Register
The System V AMD64 ABI is the contract between your function and every C function on Linux. Break it and the caller’s locals change "by themselves".

| Class | Registers | Your duty |
| --- | --- | --- |
| Integer args, in order | `rdi` `rsi` `rdx` `rcx` `r8` `r9` | Incoming values. The caller owns the originals. |
| Return value | `rax`, plus `rdx` if the result is 128 bits | Write the result here. |
| Caller-saved (scratch) | `rax` `rcx` `rdx` `rsi` `rdi` `r8`–`r11` | You may overwrite them. A caller who still needs them must save them itself. |
| Callee-saved | `rbx` `rbp` `r12` `r13` `r14` `r15` | If you change one, restore it before `ret`. |
| Stack pointer | `rsp` | Return with `rsp` exactly where it was on entry, then `ret`. |
| Flags | `rflags` | The caller does not trust flags across a `call`. |

```text
At the call instruction, rsp must be 16-byte aligned
(so on entry to the callee, rsp ≡ 8 (mod 16), because call pushed 8 bytes).

_start entry:   rsp ≡ 0 (mod 16)     kernel guarantee
after call:     rsp ≡ 8 (mod 16)
sub rsp, 8:     rsp ≡ 0 (mod 16)     legal moment to call someone else
```

Arguments beyond the sixth integer go on the stack, right to left, at `[rsp + 8]`, `[rsp + 16]`, … as seen by the callee (slot 0 is the return address). Floating arguments use `xmm0`–`xmm7` (Module 9). A function that returns a large struct gets a hidden first pointer argument where it should store the result.

```asm
.intel_syntax noprefix
# callee that needs rbx and 16 bytes of locals, and then calls nothing
work:
    push rbx                       # rsp was ≡ 8, now ≡ 0
    sub rsp, 16                    # still ≡ 0; fine if we called out
    mov rbx, rdi
    mov byte ptr [rsp], bl
    add rsp, 16
    pop rbx                        # caller sees the original rbx
    ret
```

### 3. A Frame You Can Draw, and the Misalignment Crash
Walk `add_two` from the starter. No locals, no saved registers, a legal leaf.

```text
_start:
    rsp = 0x7fffffffe400          aligned
    rdi ← 4, rsi ← 5
    call add_two
        rsp = 0x7fffffffe3f8      return address stored here
add_two:
    rax ← rdi + rsi = 9
    ret
        rsp = 0x7fffffffe400      back
_start stores '9' and '\\n' at [rsp] after sub rsp, 16
    so the two bytes live in the allocation, not in the red zone
    (the red zone would also have worked; an explicit sub is clearer)
```

> **Famous Trap + Official Fix**
> Calling a C function, or any function that uses aligned XMM moves, when `rsp` is not 16-byte aligned at the `call` site. The callee's very first `movaps [rsp + …], xmm0` then raises **SIGSEGV** inside glibc, and the bug looks like a broken `printf`. **Official fix:** on entry `rsp % 16 == 8`. Before you `call`, subtract an extra 8 (or a multiple of 16 that lands on 0 mod 16) so the `call` push produces an aligned frame. Restore `rsp` before your own `ret`. Also push/pop every callee-saved register you touch (`rbx`, `rbp`, `r12`–`r15`). The starter calls `add_two` before it moves `rsp`, while the kernel's alignment still holds.

`leave` is exactly `mov rsp, rbp` / `pop rbp`. It is the matching epilogue for a frame-pointer prologue. Do not `leave` if you never pushed `rbp`.

Stack stores are ordinary `mov`. `push` is just the subtract-and-store form the ISA gave a short encoding. Saving two registers with `sub rsp, 16` plus two `mov`s is what compilers prefer, because it keeps `rsp` alignment obvious and pairs well with XMM spills.

### 4. Compiler / OS Systems Connection
`main` is not the first code in the process. The kernel enters `_start`. glibc's `_start` aligns the stack (it already is), loads `rdi = argc`, `rsi = argv`, and `call`s `__libc_start_main`. That function calls your global constructors, then `main(argc, argv)`, then `exit`. When you write `_start` yourself you skip all of that: no stdio buffers, no atexit, and `ret` is illegal. You honor the same register contract the moment you `call` a function you also want to compile with `gcc`.

Debuggers unwind stacks by parsing `.eh_frame` (DWARF CFI), not by chasing `rbp`. If you hand-write a prologue and you want `gdb` to backtrace through it, you either use a frame pointer or you emit CFI directives (`.cfi_startproc`, `.cfi_def_cfa`, `.cfi_offset`). Omitted CFI does not change the running program; it changes whether a crash is diagnosable.

The kernel builds the initial stack as a specific byte layout: `argc`, then `argv` pointers, a null, then `envp` pointers, a null, then auxiliary-vector pairs (`AT_ENTRY`, `AT_RANDOM`, `AT_PAGESZ`, …). That is how a nostdlib program finds its arguments without a library. This module's starter ignores them and calls one leaf that adds two integers, converts 9 to ASCII, and writes it with `sys_write` from a 16-byte stack allocation. `add rsp, 16` before `sys_exit` is hygiene: `exit` never returns, but the habit belongs to every function that does.
""",
            "builtins": [
                {"name": "push", "signature": "push rbx", "summary": "rsp -= 8, then store the operand at [rsp]. The stack grows toward lower addresses."},
                {"name": "pop", "signature": "pop rbx", "summary": "Load [rsp] into the operand, then rsp += 8."},
                {"name": "call", "signature": "call add_two", "summary": "Push the next RIP and jump. At the call site rsp must be 16-byte aligned."},
                {"name": "ret", "signature": "ret", "summary": "Pop RIP from [rsp] and continue there. rsp must match its value on entry."},
                {"name": "sub rsp / add rsp", "signature": "sub rsp, 32", "summary": "Allocate or free a stack frame. Multiples of 16 preserve alignment across a later call."},
                {"name": "leave", "signature": "leave", "summary": "mov rsp, rbp; pop rbp. Epilogue for a frame-pointer prologue only."},
                {"name": "callee-saved set", "signature": "push rbx; push r12", "summary": "rbx, rbp, and r12-r15 must be restored before ret if the function modifies them."}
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
                    "question": "In the System V AMD64 ABI, where are the first three integer arguments?",
                    "options": ["rax, rbx, rcx", "rdi, rsi, rdx", "r8, r9, r10", "only on the stack"],
                    "answer": 1,
                    "explanation": "The order is rdi, rsi, rdx, rcx, r8, r9. rax is the return register, not an argument."
                },
                {
                    "id": "asm-m05-q2", "kind": "bug",
                    "question": "A function writes rbx and r12 and then ret, with no push or pop. What is wrong?",
                    "options": ["Those registers are scratch, so nothing is wrong", "rbx and r12 are callee-saved; the caller's values are destroyed", "ret ignores rbx", "The assembler rejects the function"],
                    "answer": 1,
                    "explanation": "You must preserve rbx, rbp, and r12-r15. rax, rcx, rdx, rsi, rdi, and r8-r11 are caller-saved."
                },
                {
                    "id": "asm-m05-q3", "kind": "predict",
                    "question": "What does `push rax` do to rsp, and what is stored?",
                    "options": ["rsp += 8, and rax is stored at the new rsp", "rsp -= 8, and rax is stored at [rsp]", "rsp -= 4", "rsp is unchanged; rax is written to [rbp]"],
                    "answer": 1,
                    "explanation": "The stack grows downward. push subtracts 8, then writes the full register to that address."
                },
                {
                    "id": "asm-m05-q4", "kind": "bug",
                    "question": "Why does `printf` sometimes SIGSEGV on the first `movaps` when called from hand-written assembly?",
                    "options": ["printf cannot be called from assembly", "rsp was not 16-byte aligned at the call instruction, and the callee spilled an XMM register with an aligned move", "movaps only works in .rodata", "The red zone is always unmapped"],
                    "answer": 1,
                    "explanation": "System V requires 16-byte alignment at the call site. glibc prologues use aligned XMM stores that fault otherwise."
                },
                {
                    "id": "asm-m05-q5", "kind": "predict",
                    "question": "The Module 5 starter calls add_two(4, 5) and writes one byte plus a newline. What is the byte?",
                    "options": ["'4'", "'5'", "'9'", "'45'"],
                    "answer": 2,
                    "explanation": "The leaf returns 4+5 in rax. add al, '0' turns 9 into the ASCII digit '9'."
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
            "body_md": """### 1. `read` and `write` Are the Whole Unix I/O Model
A file descriptor is a small integer naming an open file description inside the kernel: 0 is stdin, 1 is stdout, 2 is stderr, and everything else comes from `open`. `sys_read` copies bytes from that description into your buffer. `sys_write` copies the other way. Neither call knows about lines, encodings, or C strings. They know a pointer, a length, and a count that comes back in `rax`.

```text
sys_read                          sys_write
  rax = 0                           rax = 1
  rdi = fd                          rdi = fd
  rsi = buffer                      rsi = buffer
  rdx = capacity                    rdx = length you want to send
  ──────── syscall ────────
  rax = bytes actually moved        rax = bytes actually moved
        0 means EOF                       a short count is legal
        -errno on failure                 -errno on failure

rcx and r11 are destroyed on both paths.
rbx, rbp, r12-r15, and the other argument registers survive.
```

Short counts are normal, not errors. A write of 100 bytes to a pipe may return 40 because the pipe buffer filled. A read of 4096 may return 12 because that is all the terminal had before newline. Correct I/O is a loop that advances the pointer by `rax` and reduces the remaining length until the residual is 0 or a real error appears.

```asm
.intel_syntax noprefix
# one read into buf, capacity 64. A real loop would repeat.
xor eax, eax                   # sys_read
xor edi, edi                   # fd 0 = stdin
lea rsi, [rip + buf]
mov edx, 64
syscall                        # rax = n, 0, or -errno
test rax, rax
jle .Ldone                     # EOF or error: do not write rax bytes
```

The starter for this module does not block on stdin, so it still runs under a grader that leaves stdin empty. It writes a fixed line twice, using `r12` as the counter, which is the register discipline the rest of the lecture is about. The read sequence above is what you drop in when a pipe is actually connected.

### 2. Return Values Are a Range, Not a Boolean
Linux in-kernel syscalls return a `long`. User space sees that long in `rax`.

```text
rax after syscall
  0 ................ positive     success, and the number IS the count
  -1 .. -4095                    failure, rax = -errno
                                 errno 2 (ENOENT) comes back as rax = -2

How glibc splits it:
  cmp rax, -4095
  ja  error_path                 # unsigned above: rax in -4095..-1
  # else rax is a real result, including 0
```

| Situation | rax | What you do |
| --- | --- | --- |
| Read some bytes | `> 0` | Write them or parse them. Advance the buffer by `rax`. |
| EOF | `0` | Stop. Do not treat 0 as an error. |
| `EINTR` | `-4` | A signal arrived. Retry the same call if you have no handler policy. |
| `EAGAIN` | `-11` | Nonblocking fd had nothing. Retry later. |
| Bad fd | `-9` (`-EBADF`) | Stop. Retrying will not open it. |

```asm
.intel_syntax noprefix
syscall
cmp rax, -4095
ja .Lfail                      # unsigned compare: negatives look huge
# rax is a byte count here — safe to mov rdx, rax and sys_write
```

`ja` is the right test because error returns are small negative numbers, which as unsigned values sit at the top of the 64-bit range, above 4095. A signed `jl` against zero also catches errors, but it treats the huge positive success range incorrectly if you ever compare the wrong way. The `-4095` threshold is the one the kernel documents (`-MAX_ERRNO`).

### 3. The Clobber List Is Why Counters Live in `r12`
Module 1 named the trap. This module is where it eats a program, because a copy loop naturally wants a counter, a pointer, and a syscall in the same body.

```text
WRONG                              RIGHT
mov rcx, 2                         mov r12, 2
.Lrep:                             .Lrep:
    mov eax, 1                         mov eax, 1
    syscall                            syscall
    dec rcx                            dec r12
    jnz .Lrep                          jnz .Lrep
rcx after syscall = saved RIP      r12 is on the kernel's preserve list
dec of that value is not "2, 1, 0" the countdown matches the source
```

> **Famous Trap + Official Fix**
> Keeping a loop counter or a pointer in `rcx` or `r11` across `syscall`. Both come back as unrelated bit patterns (saved user RIP and saved RFLAGS), so `dec rcx / jnz` either spins or exits early, and a pointer in `rcx` becomes a wild address. **Official fix:** put values that must survive in `rbx` or `r12`–`r15`, and remember those are callee-saved if you are inside a function that must return to C. Reload `eax` with the syscall number every iteration too: `rax` comes back as the byte count, not as 0 or 1. The starter counts with `r12` and resets `rax` to 1 on each write.

`rsi` as the buffer pointer is actually safe across the syscall: the kernel restores it. The danger is only `rcx`, `r11`, and the return register `rax`. Still, do not assume undocumented preservation on other operating systems. Linux's x86-64 entry code is the contract this track uses.

A second I/O trap: using the C calling convention for arg 4. `openat` and friends pass the fourth argument in `r10`. Code that sets `rcx` because "that's what the ABI says" is correct for `call` and wrong for `syscall`.

### 4. Compiler / OS Systems Connection
`read(2)` in C is a libc wrapper around this exact sequence, plus a few details you do not get for free in assembly. The wrapper restarts on `EINTR` if you linked with that behavior, it stores `-rax` into the thread-local `errno`, and it returns `-1`. Your assembly sees the raw `-errno` and has no `errno` variable unless you create one. `fwrite` and `printf` sit another layer up: they fill a userspace `FILE` buffer and call `write` only when it fills, when they see a newline on a terminal, or when you `fflush`. That is why a C program can crash after `printf("hi")` with no line on the screen, and why a raw `sys_write` never has that bug.

The kernel path for `read` checks the fd, the user pointer (`access_ok` / `copy_to_user`), and the credential. A bad pointer does not crash the kernel; it comes back as `-EFAULT` (`rax = -14`). The same check is why you cannot pass a kernel address from user code and expect it to work.

Pipes and ttys explain short reads. A terminal in canonical mode delivers one line at a time. A pipe delivers whatever is queued, up to the capacity you asked for. `rdx` is a maximum, not a promise. The echo program you will eventually write is: `read` into a `.bss` buffer, `test rax`, `jle` to exit, `mov rdx, rax`, `mov eax, 1`, `mov edi, 1`, `syscall`, and loop. The published starter is the clobber-safe half of that program: two identical writes, exit status 0, stdout non-empty, no dependence on stdin.
""",
            "builtins": [
                {"name": "sys_read (rax=0)", "signature": "xor eax, eax; xor edi, edi; lea rsi, [rip+buf]; mov edx, 64; syscall", "summary": "Read up to rdx bytes from fd rdi into rsi. Returns the count, 0 on EOF, or -errno."},
                {"name": "sys_write (rax=1)", "signature": "mov eax, 1; mov edi, 1; mov rdx, rax_count; syscall", "summary": "Write rdx bytes. May return a short count. Retry the tail."},
                {"name": "sys_open (rax=2)", "signature": "mov eax, 2; lea rdi, [rip+path]; mov esi, flags; xor edx, edx; syscall", "summary": "Open a path. Returns a new fd or -errno. flags is the second argument."},
                {"name": "sys_close (rax=3)", "signature": "mov eax, 3; mov edi, ebx; syscall", "summary": "Release a file descriptor. Returns 0 or -errno."},
                {"name": "-errno range", "signature": "cmp rax, -4095; ja fail", "summary": "Kernel failures arrive as rax in -1..-4095. Zero is EOF or success, not an error."},
                {"name": "preserved across syscall", "signature": "mov r12, rcx", "summary": "Linux preserves every GPR except rax, rcx, and r11. Live state belongs in rbx or r12-r15."}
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
                    "question": "A write loop counts with rcx and calls syscall in the body. Why does it misbehave?",
                    "options": ["dec does not set ZF", "syscall replaces rcx with the saved user RIP, so the counter is gone", "write ignores rdx", "r12 is the only legal counter and the assembler knows it"],
                    "answer": 1,
                    "explanation": "rcx and r11 are clobbered by the syscall instruction. Counters that span the instruction belong in rbx or r12-r15."
                },
                {
                    "id": "asm-m06-q2", "kind": "concept",
                    "question": "sys_read returns. rax is 0. What does that mean?",
                    "options": ["The fd is invalid", "End of file: zero bytes are available", "errno 0, success, and the buffer is full", "The kernel wants you to retry"],
                    "answer": 1,
                    "explanation": "A zero return from read is EOF. Errors are negative errno values. A positive return is a byte count."
                },
                {
                    "id": "asm-m06-q3", "kind": "predict",
                    "question": "A syscall fails with ENOENT (errno 2). What do you observe in rax before any libc wrapper?",
                    "options": ["2", "-1, with errno elsewhere", "-2", "0"],
                    "answer": 2,
                    "explanation": "The raw Linux ABI returns -errno in rax. libc is what turns that into -1 plus a thread-local errno."
                },
                {
                    "id": "asm-m06-q4", "kind": "concept",
                    "question": "Which comparison matches the kernel's in-band error range?",
                    "options": ["cmp rax, -4095; ja error", "test rax, rax; jz error", "cmp rax, 4095; jl error", "js error, and every negative is EOF"],
                    "answer": 0,
                    "explanation": "Values in -4095..-1 are errors. ja after comparing with -4095 catches that unsigned range. 0 is a successful empty result."
                },
                {
                    "id": "asm-m06-q5", "kind": "predict",
                    "question": "How many lines does the Module 6 starter write, and why is that count reliable?",
                    "options": ["One line, because syscall clears r12", "Two lines, because r12 survives both writes and dec/jnz runs twice", "An infinite loop, because r12 is callee-saved", "Zero lines, because the string is in .rodata"],
                    "answer": 1,
                    "explanation": "r12 starts at 2 and is not on the syscall clobber list. Each iteration writes the line, then decrements r12."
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
            "body_md": """### 1. A Byte Load Does Not Clear the Register
`mov al, [rsi]` writes bits 7..0 and leaves bits 63..8 exactly as they were. That is a feature when you are splicing a character into a word you already built, and a bug when the next consumer is `add rax, rbx` or a `syscall` length. The fix is an explicit extend.

```text
rsi → byte 0x41 ('A')
rax before = 0x00000000DEADBEEF

mov al, [rsi]
rax = 0x00000000DEADBE41      bits 63..8 unchanged
                              a later mov rdx, rax "loads" garbage plus 'A'

movzx eax, byte ptr [rsi]
rax = 0x0000000000000041      32-bit destination zero-extends to 64
                              this is the load you want for a character code

movsx rax, byte ptr [rsi]
byte 0xFF → rax = 0xFFFFFFFFFFFFFFFF
use movsx for signed int8_t, movzx for characters and unsigned bytes
```

`movzx eax, byte ptr [rsi]` is also the form that avoids a partial-register stall: the destination is a full 32-bit register, so the CPU does not wait to merge a previous `rax`. The same story exists at 16 bits: `movzx eax, word ptr [rsi]`.

```asm
.intel_syntax noprefix
movzx eax, byte ptr [rsi]      # eax = 0..255, rax top half = 0
cmp eax, 'a'
jb .Lnot_lower
cmp eax, 'z'
ja .Lnot_lower
sub eax, 32                    # ASCII lower → upper
mov [rdi], al                  # store only the byte you changed
```

ASCII is a coincidence of history that makes this module easy to see: the codes for `'A'`..`'Z'` and `'a'`..`'z'` are contiguous, and the distance between cases is 32, a single bit. Unicode is not contiguous. Do not teach yourself that `sub al, 32` is a general case-fold.

### 2. Two Pointers Reverse a Span in Place
Reversal needs the ends, not the length, once you have computed the last index. `rsi` walks forward, `rdi` walks backward, and they stop when they meet. The middle byte of an odd-length span never needs to move.

```text
Start                          After swapping the ends
rsi                         rdi                 rsi   rdi
 ↓                           ↓                    ↓   ↓
 R   E   K   O   J   \\n       J   E   K   O   R   \\n
 0   1   2   3   4   5        0   1   2   3   4   5

Next swap (E ↔ O), then rsi and rdi cross at K.
Stop when rsi >= rdi. The newline at index 5 was never inside the span
because rdi started at index 4.
```

The compare is `cmp rsi, rdi` / `jae done`. These are **addresses**, so the condition is unsigned (`jae`, not `jge`). On a normal user mapping both pointers are high and positive, so the signed form happens to work — until it does not. Module 4's rule applies.

```asm
.intel_syntax noprefix
lea rsi, [rip + word_buf]          # first byte
lea rdi, [rip + word_buf + 4]      # last byte of the five-letter word
.Lrev:
    cmp rsi, rdi
    jae .Ldone                     # unsigned: stop when the pointers meet or cross
    mov al, [rsi]
    mov bl, [rdi]
    mov [rsi], bl
    mov [rdi], al
    inc rsi
    dec rdi
    jmp .Lrev
```

The temporary bytes live in `al` and `bl`. That is legal. It is also the one place a partial write is exactly what you want, because the store width is a byte. If the next use of `rax` needed the character as an integer, you would `movzx` instead of `mov al`.

`rep movsb` is the hardware copy. Set `rsi` to the source, `rdi` to the destination, `rcx` to the count, clear the direction flag with `cld`, then `rep movsb`. Each trip copies one byte and bumps both pointers (or decrements them if DF is 1 — almost never what you want). Enhanced REP MOVSB on modern Intel treats a large `rcx` as a real memcpy. For overlapping regions, copies that slide upward still need an explicit backward walk; `memmove` exists because `rep movsb` is a `memcpy`, not a `memmove`.

### 3. Where the Bytes Live Decides Whether the Store Faults
The reverse loop **stores**. The buffer cannot sit in `.rodata`.

```text
.section .rodata
word: .ascii "REKOJ\\n"
mov [rip + word], al
        │
        ▼
page permission R, not W  →  SIGSEGV

.section .data
word_buf: .ascii "REKOJ\\n"
mov [rip + word_buf], al
        │
        ▼
page permission RW  →  the byte changes, file on disk is NOT changed
(the mapping is a private copy; you patched RAM, not the ELF)
```

> **Famous Trap + Official Fix**
> Assembling a store to a string you declared next to other constants in `.rodata`. It links. It faults on the first swap, and a debugger shows the faulting `mov` aimed at a plausible address, which sends people hunting for off-by-one arithmetic. **Official fix:** anything the loop writes belongs in `.data` (nonzero initial bytes) or `.bss` (zeros via `.skip`). Read-only lookup tables stay in `.rodata`. The starter puts `REKOJ\\n` in `.data` and reverses five bytes into `JOKER\\n`.

A second trap is the ending pointer. `lea rdi, [rip + word_buf + 5]` points at the newline, and the first swap exchanges `'R'` with `'\\n'`. The span is half-open in your head even when the code uses a closed last index: last = base + length - 1, and length here is 5, not 6.

`stosb` writes `al` to `[rdi]` and advances `rdi`. With `rep` it fills `rcx` bytes. That is `memset` for a one-byte pattern. `scasb` compares `al` with `[rdi]` and is the kernel of `strlen` if you are willing to depend on it; an explicit `movzx` / `test` loop is easier to single-step and just as clear at these sizes.

### 4. Compiler / OS Systems Connection
`strlen` is a byte loop with a scary amount of SWAR (compare eight bytes against zero in parallel) in glibc, but the contract is the one you can already see: load unsigned bytes, stop at 0, do not write. `memcpy` of a small constant size is often unrolled into `mov rax, [rsi]` / `mov [rdi], rax` pairs. `memcpy` of a large size becomes `rep movsb` when the compiler is told the CPU has ERMS (`-mstringop-strategy=rep_byte` or a modern `-mtune`). Reading that listing is easier once you have written the one-byte version yourself.

The OS promise under the loop is the page. A userspace store succeeds if the page is mapped writable in this process. It is invisible to other processes unless the page is `MAP_SHARED`. `.data` in an ELF is a private mapping: your reverse loop does not edit the binary on disk, and a second copy of the program still sees `REKOJ`. That surprise bites people who expected a self-modifying patch to persist. Self-modifying **code** is a further special case: after you store to `.text` you need an instruction-cache sync the kernel's `mprotect` dance usually handles, and modern W^X policy refuses a page that is both writable and executable. Keep code in `.text` and data in `.data`.

The starter is the picture from section 2, wired to `sys_write` of 6 bytes. After the loop the buffer holds `JOKER` and the original newline. Exit status is 0.
""",
            "builtins": [
                {"name": "movzx", "signature": "movzx eax, byte ptr [rsi]", "summary": "Load a byte or word and zero-extend into a 32-bit register, clearing the rest of the 64-bit GPR."},
                {"name": "movsx", "signature": "movsx rax, byte ptr [rsi]", "summary": "Load and sign-extend. The right choice for signed int8 or int16 values."},
                {"name": "inc / dec on pointers", "signature": "inc rsi", "summary": "Advance or retreat a byte pointer by one. Use lea or add for larger strides."},
                {"name": "cld", "signature": "cld", "summary": "Clear the direction flag so string ops walk toward higher addresses."},
                {"name": "rep movsb", "signature": "cld; rep movsb", "summary": "Copy rcx bytes from [rsi] to [rdi], like memcpy. Do not use it for overlapping memmove."},
                {"name": "rep stosb", "signature": "mov al, 0; rep stosb", "summary": "Fill rcx bytes at [rdi] with al, like memset."},
                {"name": ".data", "signature": ".section .data", "summary": "Writable initialized bytes. Required for in-place edits of a seeded buffer."}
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
                    "question": "Why prefer `movzx eax, byte ptr [rsi]` over `mov al, [rsi]` when the byte is a character code you will add to a total?",
                    "options": ["mov al is illegal in 64-bit mode", "movzx clears the upper bits, so rax is exactly the byte value 0..255", "movzx loads eight bytes", "There is no difference"],
                    "answer": 1,
                    "explanation": "An 8-bit mov merges. movzx into eax zero-extends and produces a clean 64-bit value."
                },
                {
                    "id": "asm-m07-q2", "kind": "predict",
                    "question": "The starter reverses bytes 0..4 of `REKOJ\\n` and writes six bytes. What appears on stdout?",
                    "options": ["REKOJ\\n", "JOKER\\n", "\\nREKOJ", "JOKER without a newline"],
                    "answer": 1,
                    "explanation": "The newline stays at index 5. The five letters reverse around the middle K."
                },
                {
                    "id": "asm-m07-q3", "kind": "bug",
                    "question": "The same loop is reassembled with word_buf in `.rodata`. What happens on the first store?",
                    "options": ["The reverse still works", "SIGSEGV, because .rodata pages are not writable", "The assembler deletes the store", "Only the newline faults"],
                    "answer": 1,
                    "explanation": "In-place algorithms need .data or .bss. .rodata is for tables you only read."
                },
                {
                    "id": "asm-m07-q4", "kind": "concept",
                    "question": "Which instruction pair implements an overlapping-unsafe forward memcpy?",
                    "options": ["cld; rep movsb with rsi=src, rdi=dst, rcx=n", "rep stosb with rcx=n", "movzx plus syscall", "lea rsi, [rdi]"],
                    "answer": 0,
                    "explanation": "rep movsb copies rcx bytes from rsi to rdi while DF is clear. Overlap that slides into the source needs a backward copy."
                },
                {
                    "id": "asm-m07-q5", "kind": "predict",
                    "question": "rax is 0xFF00 and you execute `mov al, [rsi]` where the byte is 0x41. What is rax?",
                    "options": ["0x41", "0xFF41", "0xFF00", "0x0041 with the top bits cleared"],
                    "answer": 1,
                    "explanation": "mov al replaces bits 7..0 only. Bits 15..8 still hold 0xFF, so rax is 0xFF41."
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
            "body_md": """### 1. A Hex Digit Is Four Bits
Base 16 matches the machine because 16 is `2^4`. Every hexadecimal character is one **nibble**. A qword is sixteen nibbles. You never need `div` to print hex: shift by four, mask with `0xF`, and index a 16-byte table.

```text
rbx = 0x0000CAFE
nibble index from the low end (and rbx, 0xF pulls these off one at a time)

bit 15 .............. bit 0
  C    A    F    E
 1100 1010 1111 1110

trip 1:  rdx = 0xE  → table[0xE] = 'E'   write the RIGHTMOST digit
         shr rbx, 4
trip 2:  rdx = 0xF  → 'F'
trip 3:  rdx = 0xA  → 'A'
trip 4:  rdx = 0xC  → 'C'                 write the LEFTMOST digit

The first remainder is the least significant digit, so the store
pointer walks backward. Same trick as decimal in Module 10,
without the divide.
```

```asm
.intel_syntax noprefix
mov rdx, rbx
and rdx, 0xF                   # keep one nibble
mov al, [r8 + rdx]             # r8 = address of "0123456789ABCDEF"
mov [rdi], al                  # rdi walks from the right
shr rbx, 4
```

`and rdx, 0xF` does not disturb `rbx`, so the source value survives until you explicitly shift it. Mask first, then shift the original. If you shift first you have thrown the low nibble away.

The table is sixteen ASCII bytes, not integers. Indexing it is a **byte** load: `mov al, [r8 + rdx]` or, cleaner, `movzx eax, byte ptr [r8 + rdx]`. Because each element is one byte, the scale is 1 and a plain base-plus-index encoding is enough. A table of qwords would be `[r8 + rdx*8]`.

### 2. Other Bit Tools You Will See in Real Listings
`bswap r64` reverses the **bytes** of a register, not the nibbles. It is the one-instruction endian conversion: a little-endian load of a big-endian protocol field becomes the numeric value with `bswap`.

```text
eax = 0x11223344
bswap eax
eax = 0x44332211

memory, little-endian host, bytes:  44 33 22 11
after a dword load into eax:        0x11223344
bswap eax:                          0x44332211     numeric value if the file was big-endian
```

`rol` and `ror` rotate through the width of the operand. `ror rbx, 4` is another way to bring the top nibble of a chosen width down, and unlike `shr` the bits that leave one end reappear at the other. A hex dump of a full register often `shr`s because the zeros that enter from the left are what you want once a nibble has been consumed.

`popcnt rax, rbx` writes the number of 1-bits in `rbx` to `rax`. It is a single instruction on CPUs with ABM (every x86-64-v2 core). It does not replace a mask when you need the position of a bit, only the count. `tzcnt` / `bsf` find the lowest set bit's index. `lzcnt` / `bsr` find the highest.

| Instruction | Operand idea | Flags | Typical job |
| --- | --- | --- | --- |
| `and r, 0xF` | keep low nibble | sets ZF/SF, clears CF/OF | hex digit index |
| `shr r, 4` | drop one nibble | CF = last bit shifted out | walk to the next digit |
| `bswap r` | reverse bytes | no flags | network endian swap |
| `rol` / `ror` | rotate inside the width | CF = last bit rotated | nibble rotate, hashes |
| `popcnt dst, src` | Hamming weight | sets ZF if the count is 0 | bitset cardinality |
| `not r` | flip every bit | no flags | build a mask complement |

```asm
.intel_syntax noprefix
mov eax, 0x11223344
bswap eax                      # eax = 0x44332211
mov rdi, 0xA5A5
popcnt rax, rdi                # rax = 8  (0xA5 is 10100101, twice → 8)
```

### 3. Build `0xCAFE` Left to Right on Paper, Right to Left in Stores
The starter writes a 4-digit group with a `0x` prefix.

```text
out:  [0] [1] [2] [3] [4] [5] [6]
      '0' 'x'  ?   ?   ?   ?  '\\n'
                  ↑           ↑
                  C will land at [2]
                  rdi starts at out+5, which receives 'E' first

after four (mask, store, shr, dec rdi) trips:
      '0' 'x' 'C' 'A' 'F' 'E' '\\n'
```

```asm
.intel_syntax noprefix
lea r8, [rip + hextab]
lea rdi, [rip + out + 5]       # rightmost digit cell
mov rbx, 0xCAFE
mov ecx, 4
.Lhex:
    mov rdx, rbx
    and rdx, 0xF
    mov al, [r8 + rdx]
    mov [rdi], al
    shr rbx, 4
    dec rdi
    dec ecx
    jnz .Lhex
```

Leading-zero suppression is a different loop: shift until the value is zero, but always emit at least one digit. The starter does not suppress; a fixed width is what memory dumps want, so `0x00FE` stays four digits. Padding with ASCII `'0'` is just the table's entry for nibble 0.

> **Famous Trap + Official Fix**
> Indexing the hex table with a dirty `rdx`. `and rdx, 0xF` only fixes `rdx` if you applied it to a **copy** of the nibble and the high bits were actually clear. If you `and rbx, 0xF` on the value itself, you destroy the remaining digits and every subsequent shift prints zero. A related trap: `mov rax, [r8 + rdx]` loads **eight** table bytes and then you store `al` — that happens to work for the low byte, but it reads past the table when `rdx` is 15 (bytes 15..22). **Official fix:** mask a copy, keep the source intact for `shr`, and load a byte (`movzx eax, byte ptr [r8 + rdx]`). Put the table in `.rodata`; you only read it.

`xor` is the bit tool behind "clear a bit" and "toggle a bit": `and rax, ~mask` clears, `or` sets, `xor` toggles. In GAS Intel syntax an immediate complement is `and rax, 0xFFFFFFFFFFFFFFF0` to clear the low nibble, not the C token `~0xF`, unless you write it as an expression the assembler evaluates.

### 4. Compiler / OS Systems Connection
`printf("%x", n)` in glibc eventually does this nibble walk into a buffer, then one `write`. The interesting difference is width and case: `%x` versus `%X` is two 16-byte tables, and `%lx` versus `%x` is whether the shift loop runs 16 times or 8. A compiler that knows a constant will not call `printf` at all; `printf("%s", "0xCAFE\\n")` folds to a `write` of those bytes. Your starter is what remains when the value is not a constant.

Protocol parsers spend their lives on endianness. ELF itself is little-endian on this machine, so a `mov eax, [rsi]` of a header field is already the numeric value and `bswap` would **break** it. A TCP port in a packet is big-endian; `movzx eax, word ptr [rsi]` followed by `bswap eax` is wrong (it swaps four bytes, two of which you did not load). The matching instruction for a 16-bit field is `ror ax, 8` or a byte swap by hand. Knowing the width is part of the instruction choice.

`popcnt` shows up in allocators and in compiler-generated Hamming-weight intrinsics (`__builtin_popcountll`). If you emit it by hand, assemble with a CPU that has the feature or gate it with a `cpuid` check. The starter stays on `and`/`shr` so it runs on the baseline x86-64 profile. It prints `0xCAFE` and a newline, seven bytes, exit status 0.
""",
            "builtins": [
                {"name": "and", "signature": "and rdx, 0xF", "summary": "Keep the bits that are 1 in the mask. The hex-digit extractor."},
                {"name": "shr by immediate", "signature": "shr rbx, 4", "summary": "Drop the low nibble and bring the next one into bits 3..0."},
                {"name": "byte table index", "signature": "movzx eax, byte ptr [r8 + rdx]", "summary": "Load one ASCII hex digit from a 16-byte table. Scale is 1."},
                {"name": "bswap", "signature": "bswap rax", "summary": "Reverse the bytes in a 32- or 64-bit register. Endian conversion at that width."},
                {"name": "rol / ror", "signature": "ror ax, 8", "summary": "Rotate bits inside the operand width. ror ax, 8 swaps the two bytes of a word."},
                {"name": "popcnt", "signature": "popcnt rax, rdi", "summary": "Write the number of set bits to the destination. Requires ABM; do not assume it on a baseline CPU check."},
                {"name": "or / xor", "signature": "or rax, 1", "summary": "Set bits with or. Toggle bits with xor. Both update flags; not does not."}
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
                    "question": "How many bits does one hexadecimal character represent?",
                    "options": ["2", "4", "8", "16"],
                    "answer": 1,
                    "explanation": "A nibble is 4 bits, values 0..15, which is exactly one hex digit. A qword is 16 digits."
                },
                {
                    "id": "asm-m08-q2", "kind": "predict",
                    "question": "Why does the hex loop store the first extracted digit at the rightmost cell?",
                    "options": ["and rdx, 0xF yields the least significant nibble, which belongs on the right", "x86-64 stores strings backward", "shr by 4 rotates the high nibble down first", "The table is stored in reverse"],
                    "answer": 0,
                    "explanation": "Masking with 0xF keeps bits 3..0. Those are the least significant digit, so the pointer starts at the right and walks left."
                },
                {
                    "id": "asm-m08-q3", "kind": "bug",
                    "question": "The loop does `and rbx, 0xF` instead of masking a copy in rdx. What do later digits become?",
                    "options": ["They are unchanged", "They become 0, because the and destroyed every bit above the low nibble before the shift", "The assembler rejects and with an immediate", "They are byte-swapped"],
                    "answer": 1,
                    "explanation": "The source register must survive the mask. Mask a copy, then shr the original by 4."
                },
                {
                    "id": "asm-m08-q4", "kind": "concept",
                    "question": "What does `bswap eax` change?",
                    "options": ["Nibble order inside each byte", "The four bytes of eax, reversing endianness at dword width", "It swaps eax with ebx", "It reverses the ASCII table"],
                    "answer": 1,
                    "explanation": "bswap reverses bytes, not nibbles. bswap eax turns 0x11223344 into 0x44332211."
                },
                {
                    "id": "asm-m08-q5", "kind": "predict",
                    "question": "What does the Module 8 starter print?",
                    "options": ["0xEFAC\\n", "0xCAFE\\n", "CAFE\\n", "0xCAFE without a newline"],
                    "answer": 1,
                    "explanation": "Four trips peel E, F, A, C from the low end and store them from out+5 backward, between a '0x' prefix and a newline."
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
            "body_md": """### 1. One Register, Four Independent Lanes
Every x86-64 CPU has SSE2. That gives you sixteen **XMM** registers, `xmm0` through `xmm15`, each 128 bits wide. The ALU can add the four 32-bit lanes in one instruction. The lanes do not carry into each other: an overflow in lane 0 stays in lane 0.

```text
        bit 127          96 95          64 63          32 31           0
xmm0    [     lane 3      |     lane 2    |     lane 1    |     lane 0   ]
             4                  3               2               1          vec_a
xmm1         5                  4               3               2          vec_b

paddd xmm0, xmm1
xmm0         9                  7               5               3

Lane 0 is the LOW dword, at the little-endian address.
A memory image  01 00 00 00 | 02 00 00 00 | 03 00 00 00 | 04 00 00 00
loads as lane0=1, lane1=2, lane2=3, lane3=4.
Printing lanes from low to high yields the characters '3','5','7','9'
after the add in the starter (1+2, 2+3, 3+4, 4+5).
```

AVX widens the same idea to 256-bit `ymm` and AVX-512 to 512-bit `zmm`. You do not need them to learn the model, and mixing a `ymm` write with later SSE code has an ABI transition penalty unless `vzeroupper` is inserted. This module stays on SSE2 `xmm` so the binary runs everywhere a Linux x86-64 user-space runs.

```asm
.intel_syntax noprefix
.balign 16
vec_a: .long 1, 2, 3, 4            # four little-endian dwords
movdqa xmm0, [rip + vec_a]         # aligned 16-byte load
movdqa xmm1, [rip + vec_b]
paddd  xmm0, xmm1                  # four adds, no carry between lanes
```

`paddd` is packed **integer** add of dwords. `addps` is packed **single-precision float** add. They are different opcodes. Adding floats with `paddd` interprets the IEEE bits as integers and produces garbage with no exception. `paddq` is two 64-bit integer lanes. `paddb` is sixteen byte lanes. The suffix is the whole meaning.

### 2. Aligned Versus Unaligned, and How to Extract a Lane
`movdqa` (move aligned double-quadword) requires the memory address to be a multiple of 16. `movdqu` does not. The register-to-register form has no address to check. On current Intel cores the unaligned form is fast when the address happens to be aligned, but the fault behavior of `movdqa` is still architectural: a misaligned `movdqa` raises a general-protection fault, which Linux reports as **SIGSEGV**.

```text
address 0x401000   16-byte aligned     movdqa  legal
address 0x401008   8-byte aligned      movdqa  #GP → SIGSEGV
                                       movdqu  legal, may be slower if it
                                               crosses a cache-line split

.balign 16 before the label inserts padding so the label's address
mod 16 is 0, and it raises the section's alignment in the ELF header.
Forgetting .balign and using movdqa is the trap.
```

| Instruction | Data | Alignment | Lanes |
| --- | --- | --- | --- |
| `movdqa` | 16 bytes | required 16 | as later interpreted |
| `movdqu` | 16 bytes | none | as later interpreted |
| `movd` | low 32 bits | none for GPR form | one dword between xmm and GPR/`[mem]` |
| `movq` | low 64 bits | none for GPR form | one qword |
| `paddd` | integer | register only | four int32 adds |
| `addps` | float | register only | four float32 adds |
| `pshufd` | permute | register only | rearrange the four dwords |

```asm
.intel_syntax noprefix
movdqa [rip + res], xmm0           # store all four lanes
mov eax, dword ptr [rip + res]     # lane 0 as a normal GPR
add al, '0'                        # printable only if the lane is 0..9
# or: movd eax, xmm0               # low lane, no memory round-trip
```

`pinsrd` / `pextrd` insert and extract a chosen lane by immediate index. They are the precise tools; a store plus a GPR load is the one you can single-step in a memory window, which is why the starter uses it.

### 3. The ABI Already Uses These Registers
System V passes the first eight floating arguments in `xmm0`–`xmm7`, and `xmm0` returns a float or double. It also counts an integer argument and an XMM argument on **separate** tracks: `void f(int a, double b)` is `rdi = a`, `xmm0 = b`, not "b goes in rsi".

```text
int sum4(int *p)            double add(double x, double y)
  movdqu xmm0, [rdi]          addsd xmm0, xmm1
  ; horizontal sum...         ret          ; result already in xmm0
  ret with eax                ; varargs: the number of used XMM regs
                              ; is in al, so printf can save them
```

Vararg functions (`printf`) expect `al` to hold the count of XMM registers that carry arguments, 0 through 8. A hand-written `call printf` that leaves `al` dirty can spill the wrong number of XMMs in the va_arg prologue. Set `xor eax, eax` when you pass no floating arguments. Integer-only calls still obey the 16-byte `rsp` rule from Module 5, because that prologue spills XMMs with `movaps`.

> **Famous Trap + Official Fix**
> `movdqa` from a label that is not 16-byte aligned. The instruction assembles, the address looks readable in a debugger, and the CPU faults anyway. **Official fix:** `.balign 16` immediately before each vector constant and each vector buffer, and confirm the section alignment stuck (`readelf -S` shows `al` at least 16). If the pointer is computed and might be off by 8, use `movdqu`. Do not "fix" a `movdqa` fault by catching SIGSEGV. The starter aligns `vec_a`, `vec_b`, and `res`, then uses `movdqa`.

`pxor xmm0, xmm0` is the XMM equivalent of `xor eax, eax`: a cleared register, and it breaks dependencies. `xorps` does the same for the execution port that handles floats. Prefer `pxor` before integer SIMD and `xorps` before scalar float code so you do not pay a bypass delay.

### 4. Compiler / OS Systems Connection
`-O3` auto-vectorizes a loop of independent `int` adds into `paddd` when it can prove the trip count and the absence of aliasing. `#pragma omp simd` and `restrict` exist to supply that proof. The compiler emits `movdqu` for `int *` because a C pointer to `int` is only 4-byte aligned unless you raised the alignment (`alignas(16)` or `__builtin_assume_aligned`). It emits `movdqa` only when the alignment is a fact. If you write `movdqa` by hand you have taken on the proof yourself.

The OS side is the fault and the save area. A general-protection fault on an unaligned SIMD load is delivered as `SIGSEGV` with a non-zero address in `siginfo`, the same signal as a bad pointer, which is why the crashes look identical in a shell. Context switches save the XMM state (XSAVE) because the registers are part of the user thread. That save is why a function you call is allowed to trash `xmm0`–`xmm15` under System V: they are **caller-saved**. If your assembly needs an XMM value after a `call`, spill it yourself.

Signal handlers and `gdb` show vector registers as `xmm0.v4_int32`. Printing them that way matches the lane diagram: element 0 is the low dword. The starter loads `[1,2,3,4]` and `[2,3,4,5]`, adds them in one `paddd`, and prints `3579` plus a newline. Four adds, one arithmetic instruction, exit status 0.
""",
            "builtins": [
                {"name": "movdqa", "signature": "movdqa xmm0, [rip + vec_a]", "summary": "Move 16 aligned bytes between memory and an XMM register. Faults if the address is not a multiple of 16."},
                {"name": "movdqu", "signature": "movdqu xmm0, [rdi]", "summary": "Move 16 bytes with no alignment requirement. The right default for an arbitrary pointer."},
                {"name": "paddd", "signature": "paddd xmm0, xmm1", "summary": "Add four packed int32 lanes, independently, with no carry between lanes."},
                {"name": "addps / addsd", "signature": "addsd xmm0, xmm1", "summary": "addps adds four float32 lanes. addsd adds the low float64 and leaves the high half of xmm alone."},
                {"name": "movd", "signature": "movd eax, xmm0", "summary": "Move the low 32 bits between a GPR and an XMM register."},
                {"name": "pxor", "signature": "pxor xmm0, xmm0", "summary": "Bitwise xor of the whole XMM. pxor with itself zeros the register."},
                {"name": ".balign 16", "signature": ".balign 16", "summary": "Pad so the next label is 16-byte aligned and the section alignment is at least 16."}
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
                    "question": "The starter adds lanes [1,2,3,4] and [2,3,4,5] with paddd and prints each low byte as a digit. What is stdout?",
                    "options": ["1234\\n", "2345\\n", "3579\\n", "10\\n"],
                    "answer": 2,
                    "explanation": "1+2, 2+3, 3+4, 4+5 are 3, 5, 7, 9. Lane 0 is stored first."
                },
                {
                    "id": "asm-m09-q2", "kind": "bug",
                    "question": "movdqa loads from an address that is 8-byte aligned but not 16-byte aligned. What happens?",
                    "options": ["The load is split and succeeds", "The CPU raises a general-protection fault, delivered as SIGSEGV", "The lane order reverses", "xmm0 is zeroed"],
                    "answer": 1,
                    "explanation": "movdqa requires 16-byte alignment. Use movdqu or align the label with .balign 16."
                },
                {
                    "id": "asm-m09-q3", "kind": "concept",
                    "question": "How many int32 lanes fit in one XMM register?",
                    "options": ["2", "4", "8", "16"],
                    "answer": 1,
                    "explanation": "128 / 32 = 4. YMM holds 8 and ZMM holds 16."
                },
                {
                    "id": "asm-m09-q4", "kind": "concept",
                    "question": "Where does System V pass the first double argument?",
                    "options": ["rdi", "rax", "xmm0", "on the stack, always"],
                    "answer": 2,
                    "explanation": "Floating arguments use xmm0-xmm7, on a separate track from the integer registers."
                },
                {
                    "id": "asm-m09-q5", "kind": "predict",
                    "question": "Lane 0 of xmm0 is 0xFFFFFFFF and lane 0 of xmm1 is 1. After paddd, what is lane 0?",
                    "options": ["0, because the lanes are saturating", "0, because two's-complement wrap stays inside the lane", "a carry into lane 1 and lane 0 cleared", "a fault"],
                    "answer": 1,
                    "explanation": "paddd wraps inside the 32-bit lane. 0xFFFFFFFF + 1 = 0 in that lane, and lane 1 is unchanged by the carry."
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
            "summary": "Combine SysV ABI functions, stack buffers, `div 10` loops, and syscalls into a complete reusable integer printer.",
            "body_md": """### 1. Decimal Digits Come Out Backward, So Write Them Backward
Hex let you `shr` by 4. Decimal has no bit boundary. The operation that peels one decimal digit is unsigned division by 10: the remainder is the next character, the quotient is the number you have not printed yet. Remainders arrive least-significant digit first. A buffer filled from the **end** turns that order into a normal left-to-right string.

```text
print 2026, buffer of 32 bytes, rsi starts at the last byte

rsp → [ 32 bytes of scratch ........................ ]
                                              rsi → '\\n'     store the newline first
                                              rsi ← rsi - 1
div: 2026 = 202 * 10 + 6     store '6'
     202  = 20  * 10 + 2     store '2'
     20   = 2   * 10 + 0     store '0'
     2    = 0   * 10 + 2     store '2'
     quotient is 0, stop

memory, low address on the left:
     ... '2' '0' '2' '6' '\\n'
         ↑ rsi now
length = (rsp + 32) - rsi = 5
sys_write(fd=1, buf=rsi, len=5)
```

The loop is a do-while. The test sits at the **bottom** so the value 0 still emits a digit. A while-loop that bails when `rax` is 0 would print an empty line for zero, which is a bad printer.

```asm
.intel_syntax noprefix
print_u64:                         # rdi = value
    sub rsp, 32
    lea rsi, [rsp + 31]
    mov byte ptr [rsi], 10         # newline occupies the last cell
    mov rax, rdi
    mov ecx, 10
.Ldiv:
    xor edx, edx                   # high half of the dividend — every trip
    div rcx                        # rax = quotient, rdx = remainder 0..9
    add dl, '0'
    dec rsi
    mov [rsi], dl
    test rax, rax
    jnz .Ldiv
```

`xor edx, edx` is inside the loop because `div` writes the remainder back to `rdx`. The next iteration's dividend high half must be 0 again. One clear before the loop is not enough.

### 2. The Frame, the Length, and the Write
Thirty-two bytes hold a sign you are not using, twenty digits of a full `uint64` (the maximum is 20), and a newline, with room to spare. The allocation is on the stack so two calls do not share a buffer and a future thread would not either.

```text
on entry to print_u64
    rsp ≡ 8 (mod 16)          call pushed the return address
sub rsp, 32
    rsp ≡ 8 (mod 16)          still true; we syscall, we do not call
    [rsp + 0  .. rsp + 31]    our buffer
    [rsp + 32]                return address

lea rdx, [rsp + 32]
sub rdx, rsi                  # bytes from the first digit through the newline
mov eax, 1
mov edi, 1
syscall                       # rsi already points at the first digit
add rsp, 32                   # ret will pop the return address
ret
```

| Step | Register | Meaning |
| --- | --- | --- |
| entry | `rdi` | unsigned value to print; SysV arg 1 |
| loop | `rax` | quotient, shrinking |
| loop | `rcx` | constant 10, the divisor |
| loop | `rdx` | must be 0 before `div`; remainder after |
| after | `rsi` | pointer to the first digit |
| after | `rdx` | byte length, including newline |
| write | `rax` | 1, then the syscall result |
| epilogue | `rsp` | restored by `add rsp, 32` before `ret` |

```asm
.intel_syntax noprefix
    lea rdx, [rsp + 32]
    sub rdx, rsi                   # count = end - start
    mov eax, 1                     # sys_write
    mov edi, 1                     # stdout
    syscall
    add rsp, 32
    ret
```

`_start` calls this twice. `rdi` is the only parameter. `rax` is whatever `sys_write` returned; `_start` ignores it and loads the next argument. A careful caller that wants to detect a short write would compare `rax` with `rdx` after the call — except `rdx` was not preserved by the wrapper as written, and `syscall` itself preserves `rdx`. If you need the length after the write, copy it to `rbx` first.

### 3. Every Module Shows Up Once
Read the function as a checklist.

```text
Module 1   eax = 1 and eax = 60, argument registers, exit from _start
Module 2   [rsi] byte stores, pointer arithmetic with lea and dec
Module 3   xor edx, edx / div rcx, remainder in rdx, add dl, '0'
Module 4   test rax, rax / jnz at the bottom of a do-while
Module 5   sub rsp, 32 frame, ret to _start, rdi argument, rax not trusted
Module 6   syscall clobber: the counter is NOT rcx across the write
           (rcx holds 10, and the write happens after the loop, so it survives
           only because we are done with it)
Module 7   one-byte stores, ASCII offset from '0'
Module 8   same backward-buffer idea, base 10 instead of base 16
Module 9   not used; integer I/O does not need XMM
```

> **Famous Trap + Official Fix**
> Two of them stack here. First, `div` with a dirty `rdx`: the remainder from the previous digit is sitting in `rdx`, and if you skip the `xor` the next dividend is enormous and you get **SIGFPE** or a nonsense digit. **Official fix:** `xor edx, edx` at the top of every iteration. Second, writing the digits into a `.rodata` constant or a single global `.bss` cell from a function that must be re-entrant: a signal or a second call overwrites the first conversion mid-`write`. **Official fix:** the 32-byte buffer is a stack allocation, private to this call, freed by `add rsp, 32` before `ret`. The starter prints `2026` and `1337` on separate lines through that frame.

`print_u64` as written is a leaf with respect to `call`, but it is not a leaf with respect to the red zone: it uses an explicit `sub rsp`, which is the right habit the moment anything you do might nest. It does not save `rbx`, and it does not modify `rbx`, so the callee-saved contract holds. It **does** modify `rsi`, `rdi`, `rdx`, `rcx`, and `rax`, all caller-saved. A C caller must assume they die, which is exactly the ABI.

Zero is the interesting edge. `rdi = 0` stores `'\\n'`, divides `0 / 10`, gets quotient 0 and remainder 0, stores `'0'`, then `test rax, rax` falls through. The output is `0\\n`. Skipping the body when `rax` is 0 would have stored only the newline.

### 4. Compiler / OS Systems Connection
`printf("%d", n)` is this algorithm plus width, sign, and a lock on `stdout`. glibc converts into a stack (or heap, for huge precision) buffer and then calls `write`. `cout << n` does the same behind a virtual call and a locale facet. Knowing the loop lets you read those listings: look for `mov $10, %ecx` in AT&T, or `mov ecx, 10` in Intel, followed by `div`. If you instead see `shr` and a multiply by a magic constant, the compiler turned **division by a constant 10** into a reciprocal multiply. That is a legal optimization of the same arithmetic, and it is what `-O3` will do to a C version of this function. Your hand-written `div` is the teaching form; it is not the fastest form.

The process image around the starter is as small as a Linux program gets. `ld` with no libc links `_start` as the entry. The program headers map `.text` executable and the stack readable-writable. There is no `.dynamic`, no interpreter, no GOT. `exit` is `syscall 60`, so the kernel sets the task's exit code and reclaims the address space; pending stdio flushes do not exist because stdio was never linked. A shell sees status 0 and two lines, `2026` and `1337`.

If you later add a third call, keep passing the value in `rdi`, keep restoring `rsp`, and do not leave the digit pointer in `rcx` across the `syscall` inside the helper. That single discipline — dividend in `rax`, divisor in `rcx`, live values that span `syscall` in a preserved register, buffer under `rsp` — is the whole ten-module course in one function.
""",
            "builtins": [
                {"name": "div by 10", "signature": "xor edx, edx; mov ecx, 10; div rcx", "summary": "Split an unsigned value into quotient rax and remainder digit rdx."},
                {"name": "stack buffer", "signature": "sub rsp, 32", "summary": "Private 32-byte scratch for digits. Reclaimed with add rsp, 32 before ret."},
                {"name": "backward store", "signature": "dec rsi; mov [rsi], dl", "summary": "Place a least-significant digit first by walking the pointer down."},
                {"name": "length = end - start", "signature": "lea rdx, [rsp+32]; sub rdx, rsi", "summary": "Byte count for sys_write, including the newline stored at the end."},
                {"name": "do-while on quotient", "signature": "test rax, rax; jnz .Ldiv", "summary": "Emit at least one digit so that 0 prints as '0'."},
                {"name": "sys_write / sys_exit", "signature": "mov eax, 1; syscall", "summary": "Commit the buffer to stdout, then leave _start with syscall 60."},
                {"name": "SysV arg/return", "signature": "mov rdi, 2026; call print_u64", "summary": "Pass the integer in rdi. The helper may trash caller-saved registers."}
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
                    "question": "Why is the zero test at the bottom of the digit loop?",
                    "options": ["div cannot be the first instruction", "So the value 0 still stores the digit '0' instead of printing only a newline", "jnz is illegal at the top of a loop", "The stack has no room for a forward branch"],
                    "answer": 1,
                    "explanation": "A top-tested loop would skip the body when rax is already 0. The bottom test guarantees one digit."
                },
                {
                    "id": "asm-m10-q2", "kind": "bug",
                    "question": "The xor edx, edx is moved above the loop so it runs once. What breaks?",
                    "options": ["Nothing; rdx stays zero", "div writes the remainder into rdx, so the next dividend's high half is that digit and the next div is wrong or faults", "rcx is clobbered by xor", "The newline is overwritten"],
                    "answer": 1,
                    "explanation": "Every div needs a fresh zero in rdx. The remainder from the previous digit is not a valid high half."
                },
                {
                    "id": "asm-m10-q3", "kind": "predict",
                    "question": "How does print_u64 compute the sys_write length?",
                    "options": ["It is always 32", "(rsp + 32) - rsi, the distance from the first digit to the end of the frame", "The remainder in rdx after the last div", "strlen on the buffer"],
                    "answer": 1,
                    "explanation": "rsi walks backward from the newline. The end of the allocation minus rsi is the number of bytes stored."
                },
                {
                    "id": "asm-m10-q4", "kind": "concept",
                    "question": "Why is the digit buffer on the stack instead of in .bss?",
                    "options": ["sys_write can only read the stack", "Each call gets a private buffer that disappears on add rsp, so the helper is re-entrant and adds no file bytes", ".bss cannot hold ASCII", "Stack pages are executable, which div requires"],
                    "answer": 1,
                    "explanation": "A global buffer aliases across calls and threads. The stack slot is private to the frame."
                },
                {
                    "id": "asm-m10-q5", "kind": "predict",
                    "question": "What does the Module 10 starter write to stdout?",
                    "options": ["20261337\\n", "2026\\n1337\\n", "1337\\n2026\\n", "2026\\n"],
                    "answer": 1,
                    "explanation": "Two calls each append a newline: 2026, then 1337."
                }
            ]
        },
    ]
