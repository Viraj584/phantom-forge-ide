"""Deep C17 Curriculum: Chapter 13 (Preprocessor & Linkage) and Chapter 14 (Buffered stdio & POSIX I/O)."""

CH13_STARTER = r"""#include <stdio.h>
#include <limits.h>

#ifndef PROJECT_SCALE_H
#define PROJECT_SCALE_H
_Static_assert(CHAR_BIT == 8, "requires octets");
static inline unsigned twice(unsigned x) {
    return x + x;
}
#endif

int main(void) {
    unsigned n = 4;
    unsigned bytes = twice(n++);
    printf("%u %u\n", bytes, n);
    return 0;
}
"""

CH13_BROKEN = CH13_STARTER.replace("return x + x;", "return x + 1;")

CH13_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine building a car across a **4-station factory assembly line**:
1. **Station 1 — Preprocessor (`gcc -E`)**: The *stencil and copy-paste room*. It does not understand C types, variables, or loops! It blindly pastes `#include` files into your source, strips comments, toggles `#ifdef` blocks, and performs raw token find-and-replace for every `#define` macro. The resulting giant pure-C source is called one **translation unit**.
2. **Station 2 — Compiler (`gcc -S`)**: The *architect*. It checks C syntax and types, enforces `_Static_assert`, runs optimizations, and translates the translation unit into human-readable CPU assembly (`.s`).
3. **Station 3 — Assembler (`gcc -c`)**: The *machine shop*. It encodes assembly instructions into binary machine code inside an **object file** (`.o`), leaving small sticky notes (**relocations**) wherever the code calls a function defined in another file (like `printf` or `add`).
4. **Station 4 — Linker (`gcc a.o b.o -o app`)**: The *wiring crew*. It stitches all `.o` files and libraries together, connects every sticky-note reference to its real address, and fails immediately if a symbol is missing (**undefined reference**) or defined twice (**multiple definition**).

Now compare a **macro** versus a **`static inline` function** with a kitchen picture:
- A **`#define` macro** is a **rubber stamp** applied to the recipe paper before the chef starts cooking. If your stamp says `((x) * (x))` and you stamp `i++` onto the paper, the paper now literally reads `((i++) * (i++))` — the chef increments `i` *twice*!
- A **`static inline` function** is a **real sub-recipe** with typed ingredients. The caller evaluates `i++` **once**, hands the resulting value into `x`, and the compiler's optimizer can still inline the tiny body directly into the caller with zero function-call overhead!

Let's unpack every essential term before going deeper:
- **Header guard (`#ifndef NAME` / `#define NAME` / `#endif`)**: ensures that if `a.h` and `b.h` both include `common.h` inside the *same* `.c` file, the preprocessor keeps `common.h` only once so structs and typedefs aren't redeclared.
- **Declaration vs Definition**: `extern unsigned total;` is a *declaration* ("this variable exists somewhere — no storage allocated here"). `unsigned total = 0;` is a *definition* (allocates actual storage and exports the symbol to the linker).
- **Linkage**: `extern` gives **external linkage** (visible across `.o` files); file-scope `static` gives **internal linkage** (private to this one `.c` file, invisible to the linker).
- **`_Static_assert(cond, "msg")`**: checks a compile-time constant expression during Station 2 and aborts compilation with your custom message if false — zero runtime cost!

---

### 2. Under the Hood: Kernel, Bits, Cache & Memory Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Your code rides a 4-station conveyor belt: Station 1 blindly rubber-stamps macros onto paper before anyone understands C, Station 2 checks types and `_Static_assert` rules, Station 3 builds binary parts with sticky notes for missing pieces, and Station 4 wires those sticky notes together. If you stamp `i++` onto a macro paper twice (`((i++) * (i++))`), `i` gets incremented twice—whereas a `static inline` function evaluates `n++` once and still compiles just as fast!
>
> - **Four factory stations catching different mistakes** → **`4-stage GCC pipeline` (`-E`, `-S`, `-c`, linker)**: `-E` expands `#include`/`#define`, `-S` checks types and `_Static_assert`, `-c` emits `.o` with `U`/`T` symbols, and the linker resolves cross-file references.
> - **Blind rubber-stamp text pasting that needs protective wrapping** → **`macro token substitution` (`do { ... } while (0)`)**: Unparenthesized macros scramble precedence (`3 + 1 * 3 + 1`), repeated macro args double-evaluate `i++`, and statement macros need `do { ... } while (0)` to survive `if/else`.
> - **Header-safe typed helper plus build-time guardrail** → **`static inline` & `_Static_assert`**: `static inline unsigned twice(unsigned x)` gives internal linkage and single argument evaluation (`n++` runs once), while `_Static_assert(CHAR_BIT == 8, ...)` costs zero runtime bytes.

Trace how one multi-file C project moves through the 4 stages of `gcc`, and notice **which stage catches which bug**:

```text
  app.c + api.h                      api.c + api.h
       |                                  |
       |  [1] Preprocessor (gcc -E)       |  <-- Pastes #include, expands #define
       v                                  v      Errors: missing header, bad macro syntax
     app.i                              api.i
       |                                  |
       |  [2] Compiler (gcc -S)           |  <-- Type checking, _Static_assert, optimization
       v                                  v      Errors: type mismatch, undeclared name
     app.s                              api.s
       |                                  |
       |  [3] Assembler (gcc -c)          |  <-- Encodes CPU opcodes + symbol table
       v                                  v
     app.o [calls U add]                api.o [defines T add]
       \                                /
        \------> [4] Linker <----------/     <-- Resolves U -> T across .o files
                      |                          Errors: undefined ref, duplicate symbol!
                      v
                ./app (ELF executable)
```

Now zoom into Station 1 (Preprocessor) to see BEFORE → AFTER token substitution for three classic macro designs:

```text
1. Unparenthesized macro (BROKEN):
   #define BAD_SQ(x) x * x
   BAD_SQ(3 + 1)  ===expands to===>  3 + 1 * 3 + 1   ==>  7   (NOT 16!)

2. Parenthesized macro with side-effect argument (UNDEFINED BEHAVIOR!):
   #define SQ(x) ((x) * (x))
   SQ(i++)        ===expands to===>  ((i++) * (i++)) ==>  i modified TWICE unsequenced!

3. Statement macro wrapped in do { ... } while (0) (SAFE!):
   #define LOG_PAIR(a, b) do { printf("%u ", (a)); printf("%u\n", (b)); } while (0)
   if (ok) LOG_PAIR(x, y);   ===expands to===>  if (ok) do { ... } while (0);
   else puts("off");                            else puts("off");   <-- parses cleanly!
```

#### Line-by-Line Hand-Trace Table

| Step | Stage | Line | Preprocessor / Compiler / Runtime State | Why |
| --- | --- | --- | --- | --- |
| 1 | Preproc | `#ifndef PROJECT_SCALE_H` | Macro not yet defined → enters block. | Prevents duplicate declarations if included twice in one `.c` file. |
| 2 | Preproc | `#define PROJECT_SCALE_H` | Records `PROJECT_SCALE_H` in preprocessor symbol table. | Any second inclusion skips straight to `#endif`. |
| 3 | Compile | `_Static_assert(CHAR_BIT == 8, ...)` | Evaluates `8 == 8` → true; emits **0 bytes** of machine code. | Proves octet-byte assumption at build time instead of failing silently at runtime. |
| 4 | Compile | `static inline unsigned twice(unsigned x)` | Internal linkage (`static`) + inline hint (`inline`). | Safe to place in a header: each `.c` file gets its own private copy without linker clashes. |
| 5 | Runtime | `unsigned n = 4; bytes = twice(n++);` | Evaluates `n++` ONCE: passes `4` to `x`, updates `n` to `5`. | Unlike a macro, function-call sequence point eliminates double evaluation! |
| 6 | Runtime | `return x + x;` | Computes `4 + 4 = 8`; prints `8 5`. | `x` was captured by value, so `n` is incremented once and `bytes` is `8`. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough A — Foundation: Macro Hygiene, Stringification (`#`) & `_Static_assert`

Not all macros are bad! Only the preprocessor can inspect the *source spelling* of an expression via `#expr` (stringification), compute compile-time array counts with `ARRAY_LEN`, or embed `__FILE__` and `__LINE__` in diagnostic logs.

```c
#include <stdio.h>
#include <stddef.h>
#include <stdint.h>
#include <limits.h>

_Static_assert(CHAR_BIT == 8, "bytes must be 8 bits");
_Static_assert(sizeof(uint32_t) == 4, "uint32_t must be 4 bytes");

#define ARRAY_LEN(arr) (sizeof(arr) / sizeof((arr)[0]))
#define TRACE_U(expr)  do { printf("%s = %u\n", #expr, (unsigned)(expr)); } while (0)

int main(void) {
    unsigned ports[] = { 80u, 443u, 8080u };
    TRACE_U(ARRAY_LEN(ports));
    TRACE_U(ports[0] + ports[1]);
    return 0;
}
```

#### Walkthrough B — Subtle Twist: `static inline` + `do { ... } while (0)` in Braceless `if/else`

Watch how `static inline` safely evaluates `i++` once while a multi-statement `REPORT` macro wrapped in `do { ... } while (0)` survives an immediately following `else` without syntax errors!

```c
#include <stdio.h>

static inline unsigned square_u(unsigned x) {
    return x * x;
}

#define REPORT_PAIR(a, b) do { \
    unsigned _ra = (a);        \
    unsigned _rb = (b);        \
    printf("sq=%u next_i=%u\n", _ra, _rb); \
} while (0)

int main(void) {
    unsigned i = 3u;
    unsigned sq = square_u(i++); /* Evaluates i++ strictly once: sq=9, i=4 */

    if (sq > 0u)
        REPORT_PAIR(sq, i);      /* Caller supplies trailing semicolon! */
    else
        puts("zero");
    return 0;
}
```

#### Walkthrough C — Production: X-Macro Single Source of Truth

A famous production systems pattern (used across compilers, kernels, and network daemons) is the **X-Macro**: you define a table of error codes and human messages **once**, and stamp out both the `enum` AND the string lookup table from that single list so they can **never** drift out of sync!

```c
#include <stdio.h>
#include <stddef.h>

#define ERR_LIST(X) \
    X(ERR_OK,       "ok") \
    X(ERR_INVAL,    "invalid argument") \
    X(ERR_NOMEM,    "out of memory") \
    X(ERR_IO,       "i/o failure")

typedef enum {
#define AS_ENUM(code, msg) code,
    ERR_LIST(AS_ENUM)
#undef AS_ENUM
    ERR_COUNT
} ErrCode;

static const char *const ERR_NAMES[] = {
#define AS_STR(code, msg) [code] = msg,
    ERR_LIST(AS_STR)
#undef AS_STR
};

_Static_assert(sizeof ERR_NAMES / sizeof ERR_NAMES[0] == ERR_COUNT,
               "error table size mismatch");

static const char *err_str(ErrCode c) {
    if ((unsigned)c >= ERR_COUNT) return "unknown";
    return ERR_NAMES[c];
}

int main(void) {
    for (int i = 0; i < ERR_COUNT; ++i)
        printf("%d: %s\n", i, err_str((ErrCode)i));
    return 0;
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Tool | Evaluated At | Type-Checked? | Evaluates Args Once? | Best Used For |
| --- | --- | --- | --- | --- |
| **`#define CONST 16`** | Preprocessor | No | N/A | Conditional compilation (`#if`), header guards, token pasting. |
| **`enum { CONST = 16 };`** | Compiler | Yes (`int`) | N/A | Scoped integer constants visible in `gdb` debuggers. |
| **Function-like `#define`** | Preprocessor | No | **No** (danger!) | Stringification (`#x`), `__FILE__`/`__LINE__`, X-macros, generic wrappers. |
| **`static inline` function** | Compiler | **Yes** | **Yes** | Every small reusable helper in a header (math, bit helpers, clamping). |
| **`extern` in `.h` + def in `.c`** | Linker | Yes | N/A | Sharing ONE global variable or function across multiple `.c` files. |
| **File-scope `static`** | Compiler (internal) | Yes | N/A | Private helper functions/state hidden from all other `.o` files. |

> **Famous Trap + Official Fix**
>
> **Trap 1 — Defining a Non-`static` Variable Inside a Guarded Header:**
> ```text
> /* api.h (BROKEN — fails at LINK stage!) */
> #ifndef API_H
> #define API_H
> unsigned total = 0;   /* Allocates storage in EVERY .c file that includes api.h! */
> #endif
> /* When linking app.o + api.o -> "multiple definition of 'total'"! */
> ```
> Remember: header guards ONLY protect against double inclusion within **one** translation unit. Each `.c` file starts preprocessing from a completely fresh slate!
>
> **Trap 2 — Bare Braces `{ ... }` in a Statement Macro:**
> ```text
> #define BAD_LOG(x) { printf("%u\n", (x)); }
> if (ready) BAD_LOG(n);   /* expands to: if (ready) { ... }; <-- stray ';' closes if! */
> else puts("idle");       /* SYNTAX ERROR: 'else' without a previous 'if'! */
> ```
> **Official Fix:** Put `extern unsigned total;` (declaration only) in `api.h` and `unsigned total = 0;` (one definition) in `api.c`. Wrap multi-statement macros in `do { ... } while (0)` with **no** trailing semicolon, and replace value-computing macros like `SQUARE(x)` or `MAX(a, b)` with `static inline` functions.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** A smart test stamp (`REQUIRE_EQ`) copies each answer into its own uniquely named scratch cup *once* before checking and printing, so calling `n++` inside the stamp never bumps `n` twice—while the saturating counter checks remaining room before adding so it stops neatly at the ceiling.
>
> - **Simple Rule** → **Engineering Invariant**: Enforce `uint32_t` assumptions via `_Static_assert`, clamp `sat_add_u32` using headroom `cur > UINT32_MAX - add`, and wrap `REQUIRE_EQ` in `do { ... } while (0)` binding `(actual)` and `(expected)` once into prefixed temps (`_req_act`, `_req_exp`).
> - **What Breaks First** → **Real Failure Mode**: Evaluating `actual` both in the `if` condition and in `printf` executes `n++` twice (corrupting test state), while adding `cur + add` before checking wraps silently past `UINT32_MAX`.

**Systems Problem:** Design a header-ready module pattern that provides:
1. A compile-time check ensuring our packet ID type is unsigned and at least 32 bits wide.
2. A `static inline` saturating counter `sat_add_u32(uint32_t cur, uint32_t add)` that clamps at `UINT32_MAX` instead of wrapping.
3. A safe assertion macro `REQUIRE_EQ(actual, expected)` that evaluates each expression **exactly once**, prints the exact source expression text (`#actual`) on mismatch, and works cleanly inside braceless `if/else`.

**1. Contract (Inputs, Outputs & Systems Invariant)**
- `sat_add_u32(cur, add)` returns `UINT32_MAX` if `cur > UINT32_MAX - add`, else `cur + add`. Never overflows or wraps.
- `REQUIRE_EQ(a, b)` evaluates `a` once and `b` once into temporary locals (with macro-scoped prefixed names so they don't collide with caller names `a`/`b`), and increments a failure counter if unequal.

**2. Edge-Case Interrogation**
- *What if caller invokes `REQUIRE_EQ(next_id(), 1u)`?* Evaluating `a` directly twice (once for comparison, once for printing!) would call `next_id()` TWICE! Capturing into `uint32_t _req_a = (actual);` fixes it.
- *What if caller has a local variable named `val` and the macro also names its temp `val`?* Variable shadowing bug! Prefix internal macro temps clearly (`_req_act`, `_req_exp`).
- *What if `add == UINT32_MAX` and `cur == 1`?* Adding first (`cur + add`) would wrap to `0`! Always subtract from the ceiling: `if (cur > UINT32_MAX - add)`.

**3. Plain-English Plan & Hand-Trace**

| Step | Expression | Evaluated Temps | Result |
| --- | --- | --- | --- |
| 1 | `_Static_assert((uint32_t)-1 > 0 && sizeof(uint32_t) >= 4)` | Compile-time constant `1` | Passes before codegen. |
| 2 | `sat_add_u32(UINT32_MAX - 2u, 10u)` | `UINT32_MAX - 2 > UINT32_MAX - 10` (true) | Returns `UINT32_MAX` (clamped). |
| 3 | `REQUIRE_EQ(sat_add_u32(n++, 5u), 8u)` with `n=3` | `_req_act = 8`, `n` becomes `4`, `_req_exp = 8` | Matches once, `n` is `4` (not `5`!). |

**4. Annotated Clean Runnable C17 Code**

```c
#include <stdio.h>
#include <stdint.h>

#ifndef SAT_COUNTER_H
#define SAT_COUNTER_H

_Static_assert((uint32_t)-1 > 0u, "uint32_t must be unsigned");
_Static_assert(sizeof(uint32_t) >= 4u, "uint32_t must be at least 32 bits");

static inline uint32_t sat_add_u32(uint32_t cur, uint32_t add) {
    if (cur > UINT32_MAX - add) return UINT32_MAX;
    return cur + add;
}

#define REQUIRE_EQ(actual, expected, fails) do {                 \
    uint32_t _req_act = (actual);                                \
    uint32_t _req_exp = (expected);                              \
    if (_req_act != _req_exp) {                                  \
        printf("FAIL %s: got %u want %u\n",                      \
               #actual, (unsigned)_req_act, (unsigned)_req_exp); \
        ++(fails);                                               \
    }                                                            \
} while (0)

#endif

int main(void) {
    unsigned fails = 0;
    uint32_t n = 3u;

    if (n > 0u)
        REQUIRE_EQ(sat_add_u32(n++, 5u), 8u, fails);
    else
        ++fails;

    REQUIRE_EQ(n, 4u, fails); /* Proves n++ ran exactly once */
    REQUIRE_EQ(sat_add_u32(UINT32_MAX - 2u, 10u), UINT32_MAX, fails);

    printf("checks_failed=%u\n", fails);
    return fails != 0u;
}
```

**5. Scientific Debugging Habit**
When a compiler diagnostic points inside a cryptic macro, NEVER stare at the macro definition guessing — run `gcc -E file.c | tail -n 40` to read the **exact expanded C code** the compiler saw! And when the linker complains about `undefined reference` or `multiple definition`, run `nm -C *.o` to see which `.o` defines (`T`/`D`), hides (`t`/`d`), or requests (`U`) every symbol.

---

### 6. Build-It-Yourself Mini-Project Lab

Your starter simulates a guarded header (`PROJECT_SCALE_H`) containing a compile-time `_Static_assert(CHAR_BIT == 8, ...)` and a `static inline unsigned twice(unsigned x)` helper called with `n++`, printing `8 5`.

- **Level 1 (Core):** Add a `static inline unsigned clamp_u(unsigned x, unsigned lo, unsigned hi)` inside the guarded block and prove with a test that calling `clamp_u(n++, 0u, 10u)` increments `n` strictly once.
- **Level 2 (Edge-Case Armor):** Add an overflow-checked `static inline int checked_twice(unsigned x, unsigned *out)` that returns `0` if `x > UINT_MAX / 2u` instead of wrapping silently. Add a `_Static_assert` verifying `sizeof(unsigned) >= 4`.
- **Level 3 (Senior Engineer Upgrade):** Split the lab on Linux into three real files (`scale.h` with `extern` declarations + header guard, `scale.c` with definitions, `main.c` calling them) and compile step-by-step using `gcc -E`, `gcc -S`, `gcc -c`, and final link, inspecting symbols with `nm scale.o main.o`.

**Repair exercise**

The broken starter below adds `1` instead of doubling `x` inside `twice()`.

```text
return x + 1;
```

Restore the doubling expression so `twice(n++)` returns `8` while advancing `n` from `4` to `5`.

**Target stdout**

```text
8 5
```

**Hint:** Adding `x` to itself (`x + x`) doubles the single captured value without re-evaluating `n++`.
"""

CH14_STARTER = r"""#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <unistd.h>
#include <errno.h>
#include <string.h>

static int send_all(int fd, const char *p, size_t left) {
    while (left) {
        ssize_t n = write(fd, p, left);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return -1;
        if (!n) { errno = EIO; return -1; }
        p += n;
        left -= (size_t)n;
    }
    return 0;
}

int main(void) {
    const char msg[] = "ready\n";
    if (send_all(STDOUT_FILENO, msg, sizeof msg - 1)) {
        int err = errno;
        fprintf(stderr, "%s\n", strerror(err));
        return 1;
    }
    return 0;
}
"""

CH14_BROKEN = CH14_STARTER.replace("sizeof msg - 1", "sizeof msg - 2")

CH14_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine running a busy restaurant with two ways to deliver dishes from the dining room to the kitchen:
- **Buffered `stdio` (`FILE *`)** is a **waiter carrying a notepad**. Instead of sprinting to the kitchen every time a customer orders one glass of water, the waiter writes down 10 items on the notepad (a user-space buffer, typically 4 KB–8 KB) and walks into the kitchen **once** when the notepad fills up or when you explicitly flush (`fflush`).
- **Raw POSIX I/O (`int fd` with `read`/`write`)** is **walking straight through the swinging kitchen doors yourself** for every single request. Every call executes a CPU **system call** (`syscall`) crossing from user space into the Linux kernel.

Why does C have BOTH layers?
1. **Throughput on tiny operations**: Calling `write(fd, &c, 1)` one million times makes 1,000,000 kernel crossings (slow!). Calling `fputc(c, fp)` one million times copies into user RAM and makes only ~250 kernel `write()` calls!
2. **Direct OS control**: Pipes, network sockets, terminals, and non-blocking event loops require raw POSIX **file descriptors** (`fd`), because you need exact control over partial transfers, `EINTR` signal interruptions, `poll`/`epoll`, and atomic `open()` flags (`O_CREAT | O_EXCL | O_CLOEXEC`).

Let's unpack every systems term here from zero:
- **File descriptor (`fd`)**: A small non-negative integer (`0`, `1`, `2`, `3`, ...) indexing your process's open-file table inside the Linux kernel. By convention, `0 = STDIN_FILENO`, `1 = STDOUT_FILENO`, `2 = STDERR_FILENO`.
- **`FILE *` stream**: A C standard library struct living in **user space** that wraps an OS file descriptor PLUS a byte buffer, current position, EOF flag (`feof`), and error flag (`ferror`).
- **Short read / short write**: When you ask `write(fd, buf, 1000)` to send 1,000 bytes, POSIX is legally allowed to accept only `300` bytes and return `300`! That is **not an error** — it is partial progress (common on pipes, sockets, and interrupted transfers). You MUST loop until all bytes are delivered!
- **`errno` & `EINTR`**: When a POSIX syscall fails, it returns `-1` and stores a numeric reason code in the thread-local variable `errno`. If `errno == EINTR`, a signal woke the syscall before any bytes moved — simply retry!

---

### 2. Under the Hood: Kernel, Bits, Cache & Memory Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A `FILE *` stream is a waiter's 4 KB notepad sitting on your side of the kitchen door, whereas `write(fd, ...)` pushes straight through the swinging door into the Linux kernel's open-file table. Because the kernel is allowed to take only *part* of your stack of plates at a time (or get interrupted by a doorbell `EINTR`), `send_all` keeps sliding your finger forward by the exact plates accepted until `left == 0`.
>
> - **Waiter's notepad in user RAM vs kitchen ledger behind the door** → **`user-space FILE * buffer vs kernel FD table`**: `fwrite` batches small writes in user space before syscalling, whereas raw `write(fd, ...)` enters the kernel directly through the process FD table.
> - **Sliding your finger forward only past plates already taken** → **`short-write loop invariant` (`(p - start) + left == total`)**: Advancing `p += n` and subtracting `left -= (size_t)n` guarantees zero duplicated or dropped bytes across partial `write()` calls.
> - **Retrying after a doorbell without moving your finger** → **`EINTR` retry & saved `errno`**: On `n < 0 && errno == EINTR`, zero bytes moved so we retry the same `(p, left)`; on real errors we save `int err = errno` before calling `fprintf`/`strerror`.

See how `stdio` sits *on top of* the kernel's file descriptor machinery, and WHY mixing buffered `fwrite` and raw `write` on the same open file without flushing first scrambles output order:

```text
+-------------------------------------------------------------------+
| USER SPACE (your process)                                         |
|   fwrite("hi", 1, 2, fp) --> [ FILE * buffer: 'h' 'i' ... (4KB) ] |
|                                            |                      |
|                                   flush / buffer full             |
|                                            v                      |
|   write(fd, buf, n) -----------------> syscall                    |
+--------------------------------------------|----------------------+
================ CPU privilege boundary =====|=======================
+--------------------------------------------v----------------------+
| LINUX KERNEL                                                      |
|   Process FD Table        Open File Description       Underlying  |
|   +----+----------+      +---------------------+     +----------+ |
|   |  0 | -------->+----->| offset, flags, refc |---->| terminal | |
|   |  1 | -------->+----->| offset, flags, refc |---->| pipe/file| |
|   |  2 | -------->+----->| offset, flags, refc |---->| stderr   | |
|   +----+----------+      +---------------------+     +----------+ |
+-------------------------------------------------------------------+
```

Now trace what happens inside `send_all(fd, "ready\n", 6)` when the kernel accepts only 2 bytes, then hits `EINTR`, then accepts the remaining 4 bytes. Notice the **loop invariant**: `(p - start) + left == 6` at the top of EVERY iteration!

```text
Buffer:  [ 'r' | 'e' | 'a' | 'd' | 'y' | '\n' ]
Index:      0     1     2     3     4      5

Start:         p -> [0], left = 6   (delivered 0 + left 6 == 6)
write() -> 2:  p -> [2], left = 4   (delivered 2 + left 4 == 6)  <-- advance by 2!
write() -> -1  (errno == EINTR):
               p -> [2], left = 4   (delivered 2 + left 4 == 6)  <-- DO NOT advance!
write() -> 4:  p -> [6], left = 0   (delivered 6 + left 0 == 6)  <-- loop done!
```

#### Line-by-Line Hand-Trace Table

| Step | Line | Pointer / Remaining / Kernel State | Why |
| --- | --- | --- | --- |
| 1 | `while (left)` | `left = 6`, `p = &msg[0]` | Continues until every byte is acknowledged by the kernel. |
| 2 | `ssize_t n = write(fd, p, left);` | Suppose kernel writes 2 bytes (`"re"`) → `n = 2`. | `ssize_t` is signed so `-1` can signal failure while positive values hold byte counts. |
| 3 | `if (n < 0 && errno == EINTR) continue;` | Skipped (`n == 2`). | On `EINTR`, zero bytes were transferred, so we retry the exact same `(p, left)`. |
| 4 | `if (n < 0) return -1;` | Skipped (`n == 2`). | Fatal errors (`EPIPE`, `EBADF`, `ENOSPC`) abort immediately while preserving `errno`. |
| 5 | `if (!n) { errno = EIO; return -1; }` | Skipped (`n == 2`). | Guards against an infinite spin if a buggy/unusual target returns `0`. |
| 6 | `p += n; left -= (size_t)n;` | `p = &msg[2]`, `left = 4`. | Advances pointer past delivered prefix so we never resend `"re"`. |
| 7 | Next iteration: `write(fd, p, 4)` → `4` | `p = &msg[6]`, `left = 0` → returns `0`. | All 6 bytes delivered cleanly with zero duplication and zero loss! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough A — Foundation: Safe Line-Buffered `stdio` with `tmpfile()` and `fgets()`

`tmpfile()` creates an anonymous temporary file that the OS automatically deletes when closed — ideal for deterministic self-cleaning experiments. Notice how `fgets` caps the copy at `sizeof line - 1` plus `'\0'`, and how `fseek(f, 0, SEEK_SET)` resets the file cursor AND switches safely from writing to reading!

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    FILE *f = tmpfile();
    if (!f) return 1;

    const char text[] = "alpha\nbeta\n";
    if (fwrite(text, 1, sizeof text - 1, f) != sizeof text - 1) {
        fclose(f);
        return 1;
    }
    /* C requires a positioning call (or fflush) between writing and reading */
    if (fseek(f, 0, SEEK_SET) != 0) {
        fclose(f);
        return 1;
    }

    char line[16];
    int line_no = 0;
    while (fgets(line, (int)sizeof line, f) != NULL) {
        ++line_no;
        size_t len = strlen(line);
        if (len > 0 && line[len - 1] == '\n') line[len - 1] = '\0';
        printf("line %d: [%s]\n", line_no, line);
    }
    if (ferror(f)) { fclose(f); return 1; }
    if (fclose(f) != 0) return 1;
    return 0;
}
```

#### Walkthrough B — Subtle Twist: `fread` Item Counts vs Byte Counts, `feof` & `ferror`

Look closely at `fread(buf, size, nmemb, f)`: it returns the number of **complete items of `size` bytes**, NOT raw bytes! If a file has 10 bytes and you request 4-byte items (`size = 4, nmemb = 4`), `fread` returns **`2`** (8 bytes) and leaves the trailing 2 bytes uncounted! Using `size = 1` gives you exact byte counts — and whenever `n < requested`, you MUST check `ferror(f)` vs `feof(f)` to know whether reading ended normally or failed.

```c
#include <stdio.h>

int main(void) {
    FILE *f = tmpfile();
    if (!f) return 1;

    const unsigned char payload[10] = {0,1,2,3,4,5,6,7,8,9};
    if (fwrite(payload, 1, sizeof payload, f) != sizeof payload) {
        fclose(f);
        return 1;
    }

    /* Read as 4-byte items: only 2 COMPLETE items fit in 10 bytes! */
    if (fseek(f, 0, SEEK_SET) != 0) { fclose(f); return 1; }
    unsigned char chunks[16];
    size_t items = fread(chunks, 4, 4, f);
    printf("4-byte items read=%zu eof=%d err=%d\n", items, !!feof(f), !!ferror(f));

    /* Read as 1-byte items: reports exact 10 bytes */
    if (fseek(f, 0, SEEK_SET) != 0) { fclose(f); return 1; }
    size_t bytes = fread(chunks, 1, sizeof chunks, f);
    printf("1-byte items read=%zu eof=%d err=%d\n", bytes, !!feof(f), !!ferror(f));

    if (ferror(f) || fclose(f) != 0) return 1;
    return 0;
}
```

#### Walkthrough C — Production: Complete POSIX `write_all` + `read_all` Over a Pipe

Here we open an in-kernel POSIX `pipe()`, pump a message through `write_all()`, close the write end so the reader observes clean EOF (`read == 0`), and drain every byte via `read_exact()` / loop while preserving `errno` cleanly.

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <unistd.h>
#include <errno.h>
#include <string.h>

static int write_all(int fd, const unsigned char *p, size_t left) {
    while (left > 0) {
        ssize_t n = write(fd, p, left);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return -1;
        if (n == 0) { errno = EIO; return -1; }
        p += n;
        left -= (size_t)n;
    }
    return 0;
}

static ssize_t read_up_to(int fd, unsigned char *p, size_t cap) {
    size_t got = 0;
    while (got < cap) {
        ssize_t n = read(fd, p + got, cap - got);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return -1;
        if (n == 0) break; /* Clean EOF */
        got += (size_t)n;
    }
    return (ssize_t)got;
}

int main(void) {
    int fds[2];
    if (pipe(fds) != 0) return 1;

    const unsigned char msg[] = "posix-stream-ok";
    if (write_all(fds[1], msg, sizeof msg - 1) != 0) {
        int saved = errno;
        fprintf(stderr, "write failed: %s\n", strerror(saved));
        close(fds[0]); close(fds[1]);
        return 1;
    }
    close(fds[1]); /* Signal EOF to reader */

    unsigned char buf[32] = {0};
    ssize_t total = read_up_to(fds[0], buf, sizeof buf - 1);
    close(fds[0]);
    if (total < 0) return 1;

    printf("read %ld bytes: %s\n", (long)total, (const char *)buf);
    return 0;
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Dimension | `stdio` (`FILE *`) | POSIX (`int fd`) |
| --- | --- | --- |
| **Buffering** | User-space buffer (fewer syscalls, fast for small reads/writes) | Unbuffered in user space (every call enters the kernel; kernel page cache still helps files) |
| **API family** | `fopen`, `fgets`, `fread`, `fwrite`, `fseek`, `fflush`, `fclose` | `open`, `read`, `write`, `lseek`, `fsync`, `close` |
| **Partial transfers** | Library loops internally for normal files | Caller **must** loop on short positive counts and `EINTR` |
| **Error detection** | Return value + `ferror(f)` / `feof(f)` | Return `-1` + inspect saved `errno` immediately |
| **Durability (`fclose`)** | `fflush`/`fclose` moves bytes to kernel, NOT necessarily to disk! | `fsync(fd)` asks the kernel to flush dirty pages to physical storage |
| **Mixing on same file** | **Dangerous!** Unflushed `FILE *` bytes lag behind raw `write(fileno(f), ...)` | Pick one layer per open file description, or `fflush` cleanly before handoff |

> **Famous Trap + Official Fix**
>
> **Trap 1 — Retrying a Short Write From the Beginning of the Buffer:**
> ```text
> /* BROKEN — DUPLICATES PREFIX BYTES ON SHORT WRITE! */
> ssize_t n;
> while ((n = write(fd, buf, len)) < (ssize_t)len) {
>     if (n < 0 && errno != EINTR) return -1;
>     /* BUG: forgot to advance buf += n and decrease len -= n! */
> }
> ```
> **Trap 2 — Checking Stale `errno` or Clobbering `errno` Before Printing:**
> A successful `read()` or `write()` is **not** required to set `errno = 0` — it leaves whatever old error code was in `errno`! Conversely, calling `fprintf(stderr, ...)` BEFORE saving `int err = errno;` can overwrite `errno` inside `stdio`!
>
> **Official Fix:** Only inspect `errno` immediately after a syscall returns `-1`; copy `int err = errno;` into a local variable before any cleanup or logging; and on any positive `n`, advance `p += n` and subtract `left -= (size_t)n`.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** To pour a giant 10 GB river from one pipe to another using only one tiny 4-byte teacup, you fill the cup, completely empty EVERY drop into the destination (even if the destination takes two pours), and repeat until the source runs dry (`read == 0`).
>
> - **Simple Rule** → **Engineering Invariant**: Stream through a fixed O(1) stack `chunk` buffer, retrying `EINTR` on both `read` and `write`, and completing `write_all_fd(dst_fd, chunk, (size_t)n)` on every chunk so `total_written == total_read` holds at every outer iteration.
> - **What Breaks First** → **Real Failure Mode**: Assuming one `write(dst_fd, chunk, n)` sends all `n` bytes silently drops tail bytes on pipes/sockets, while omitting `EINTR` retries aborts healthy transfers whenever a signal arrives.

**Systems Problem:** Implement `copy_fd(int src_fd, int dst_fd, size_t *bytes_out)` to stream all remaining bytes from `src_fd` to `dst_fd` using a fixed stack chunk buffer (so memory usage stays O(1) even for a 10 GB file!), returning `0` on full success or `-1` with the original `errno` preserved.

**1. Contract (Inputs, Outputs & Systems Invariant)**
- Inputs: valid readable `src_fd`, valid writable `dst_fd`, optional `bytes_out` pointer.
- Invariant: at the end of each outer chunk, every byte read from `src_fd` has been completely written to `dst_fd` (`total_written == total_read`), with zero bytes duplicated or dropped.

**2. Edge-Case Interrogation**
- *Empty source (0 bytes)?* First `read` returns `0` → exit cleanly with `*bytes_out = 0` and return `0`.
- *`read` returns `-1` with `EINTR`?* Retry `read` without breaking or returning an error.
- *`read` returns 13 bytes, then `write` only accepts 5 bytes?* Inner `write_all` loop sends remaining 8 bytes before the outer loop refills the chunk buffer!
- *`dst_fd` is a closed pipe?* `write` fails with `EPIPE` (if `SIGPIPE` is ignored) → preserve `errno` and return `-1`.

**3. Plain-English Plan & Hand-Trace (4-byte chunk buffer, 10-byte input `"0123456789"`)**

| Step | Operation | Buffer / Counts | Invariant (`written == read`) |
| --- | --- | --- | --- |
| 1 | `read(src, buf, 4)` → `4` | `"0123"`, `total=0` | Now `write_all(dst, buf, 4)` sends all 4 → `total=4`. |
| 2 | `read(src, buf, 4)` → `4` | `"4567"`, `total=4` | `write_all` loops if short until all 4 sent → `total=8`. |
| 3 | `read(src, buf, 4)` → `2` | `"89"`, `total=8` | `write_all(dst, buf, 2)` sends 2 → `total=10`. |
| 4 | `read(src, buf, 4)` → `0` | EOF reached | Exit loop cleanly, `*bytes_out = 10`, return `0`. |

**4. Annotated Clean Runnable C17 Code**

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <unistd.h>
#include <errno.h>

static int write_all_fd(int fd, const unsigned char *p, size_t left) {
    while (left > 0) {
        ssize_t n = write(fd, p, left);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return -1;
        if (n == 0) { errno = EIO; return -1; }
        p += n;
        left -= (size_t)n;
    }
    return 0;
}

static int copy_fd(int src_fd, int dst_fd, size_t *bytes_out) {
    unsigned char chunk[4]; /* Tiny chunk proves multi-iteration streaming */
    size_t total = 0;

    for (;;) {
        ssize_t n = read(src_fd, chunk, sizeof chunk);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return -1;
        if (n == 0) break; /* Clean EOF */

        if (write_all_fd(dst_fd, chunk, (size_t)n) != 0) return -1;
        total += (size_t)n;
    }
    if (bytes_out) *bytes_out = total;
    return 0;
}

int main(void) {
    int in_p[2], out_p[2];
    if (pipe(in_p) != 0 || pipe(out_p) != 0) return 1;

    const unsigned char sample[] = "0123456789";
    if (write_all_fd(in_p[1], sample, 10) != 0) return 1;
    close(in_p[1]); /* EOF on source */

    size_t copied = 0;
    int rc = copy_fd(in_p[0], out_p[1], &copied);
    close(in_p[0]);
    close(out_p[1]);
    if (rc != 0) { close(out_p[0]); return 1; }

    unsigned char verify[16] = {0};
    ssize_t got = read(out_p[0], verify, sizeof verify - 1);
    close(out_p[0]);
    if (got != 10) return 1;

    printf("copied=%zu data=%s\n", copied, (const char *)verify);
    return 0;
}
```

**5. Scientific Debugging Habit**
On Linux, run `strace -e trace=read,write,openat,close ./your_prog`! `strace` prints every single syscall, exact byte count, and symbolic `errno` name (like `-1 EBADF` or `-1 EINTR`) right to your terminal — instantly showing whether a bug is in user-space buffering or in a raw kernel transfer.

---

### 6. Build-It-Yourself Mini-Project Lab

Your starter defines a production `send_all(int fd, const char *p, size_t left)` helper and writes `"ready\n"` directly to `STDOUT_FILENO`, saving `errno` immediately on failure before calling `strerror`.

- **Level 1 (Core):** Add a `read_all(int fd, char *buf, size_t want, size_t *got)` helper and test both `send_all` and `read_all` end-to-end across a POSIX `pipe()` with a 64-byte payload.
- **Level 2 (Edge-Case Armor):** Write a mock `partial_write_test` that wraps `write()` to send at most 2 bytes per call (and simulates `EINTR` on every 3rd call) to prove your `send_all` loop handles hostile short transfers without duplicating or dropping a single byte.
- **Level 3 (Senior Engineer Upgrade):** Build a tiny `BufferedWriter` struct on top of raw `write()` (holding an internal `unsigned char buf[256]`, `size_t used`, `int fd`) with `bw_write()` and `bw_flush()`, demonstrating firsthand how `stdio`'s `FILE *` batches small writes into fewer syscalls!

**Repair exercise**

The broken starter below subtracts `2` instead of `1` from `sizeof msg`, chopping off the trailing newline `'\n'` from `"ready\n"`.

```text
if (send_all(STDOUT_FILENO, msg, sizeof msg - 2)) {
```

Fix the length expression so all 6 bytes (`'r'`, `'e'`, `'a'`, `'d'`, `'y'`, `'\n'`) are sent and the trailing `'\0'` terminator is excluded.

**Target stdout**

```text
ready
```

**Hint:** `char msg[] = "ready\n";` has `sizeof msg == 7` (5 letters + `'\n'` + `'\0'`). Subtract `1` for the NUL terminator.
"""


def lessons():
    return [
        {
            "id": "c-13-preprocessor-linkage",
            "order": 53,
            "language": "c",
            "module": 13,
            "phase": 2,
            "phase_title": "Phase 2 · Bitwise, Callbacks & Build Pipeline",
            "day": 3,
            "sprint_minutes": 45,
            "title": "From macro expansion to a linked executable",
            "summary": "Inspect four build stages and decide which definitions a header can safely share.",
            "body_md": CH13_BODY,
            "builtins": [
                {"name": "preprocess", "signature": "gcc -E app.c -o app.i", "summary": "Stop after preprocessor expansion to inspect pasted headers and expanded macros."},
                {"name": "compile", "signature": "gcc -S app.c -o app.s", "summary": "Stop after compiling to CPU assembly without assembling or linking."},
                {"name": "assemble", "signature": "gcc -c app.c -o app.o", "summary": "Produce a relocatable object file without invoking the linker."},
                {"name": "header guard", "signature": "#ifndef PROJ_API_H", "summary": "Prevent duplicate declarations when a header is included twice in one translation unit."},
                {"name": "do-while(0)", "signature": "do { ... } while (0)", "summary": "Group a multi-statement macro into one safe statement that accepts a caller semicolon."},
                {"name": "static inline", "signature": "static inline unsigned f(unsigned x)", "summary": "Header-safe typed helper that evaluates arguments once with internal linkage."},
                {"name": "_Static_assert", "signature": '_Static_assert(cond, "msg")', "summary": "Verify a constant invariant at compile time with zero runtime overhead."},
                {"name": "extern", "signature": "extern unsigned total;", "summary": "Declare an object defined in another translation unit without allocating storage."},
            ],
            "starter": CH13_STARTER,
            "quiz": [
                {
                    "id": "c-m13-q1",
                    "kind": "concept",
                    "question": "Which build stage expands `#include` and `#define` macros?",
                    "options": ["Assembly", "Preprocessing", "Linking", "Loading"],
                    "answer": 1,
                    "explanation": "The preprocessor runs first (`gcc -E`), producing expanded tokens before the compiler checks types.",
                },
                {
                    "id": "c-m13-q2",
                    "kind": "bug",
                    "question": "Why is `#define SQUARE(x) ((x) * (x))` unsafe when called as `SQUARE(i++)`?",
                    "options": ["Missing cast", "Link failure", "Unsequenced double modification of i", "Lost variable scope"],
                    "answer": 2,
                    "explanation": "`SQUARE(i++)` expands to `((i++) * (i++))`, modifying `i` twice without an intervening sequence point (Undefined Behavior).",
                },
                {
                    "id": "c-m13-q3",
                    "kind": "concept",
                    "question": "Which GCC flag compiles and assembles a `.c` file into an object file (`.o`) without linking?",
                    "options": ["-E", "-S", "-Wall", "-c"],
                    "answer": 3,
                    "explanation": "`-c` stops after the assembler emits `.o`; `-E` stops after preprocessing and `-S` stops after assembly text.",
                },
                {
                    "id": "c-m13-q4",
                    "kind": "bug",
                    "question": "What does an `#ifndef` header guard FAIL to prevent?",
                    "options": ["Multiple definitions of a non-static global across separate `.c` files", "Repeated inclusion inside one `.c` file", "Duplicate guarded `typedef` inside one `.c` file", "Repeated guarded macro definitions inside one `.c` file"],
                    "answer": 0,
                    "explanation": "Each `.c` translation unit runs the preprocessor independently, so a variable definition in a header creates one symbol per `.o` file and fails at link time.",
                },
                {
                    "id": "c-m13-q5",
                    "kind": "predict",
                    "question": "In the starter, what do `bytes` and `n` equal after `n = 4; bytes = twice(n++);`?",
                    "options": ["bytes=5, n=5", "bytes=8, n=5", "bytes=10, n=5", "bytes=8, n=6"],
                    "answer": 1,
                    "explanation": "Because `twice` is a `static inline` function, `n++` evaluates once (passing 4 and advancing `n` to 5), and `x + x` returns 8.",
                },
            ],
            "syntax_drill": {
                "prompt": "Double the captured value in the helper.",
                "broken_code": CH13_BROKEN,
                "expected_stdout": "8 5\n",
            },
        },
        {
            "id": "c-14-stdio-posix-io",
            "order": 54,
            "language": "c",
            "module": 14,
            "phase": 2,
            "phase_title": "Phase 2 · Bitwise, Callbacks & Build Pipeline",
            "day": 3,
            "sprint_minutes": 45,
            "title": "Buffered streams and short POSIX transfers",
            "summary": "Read a line through a stream and deliver every byte through a descriptor.",
            "body_md": CH14_BODY,
            "builtins": [
                {"name": "fgets", "signature": "char *fgets(char *s, int cap, FILE *f)", "summary": "Read at most cap-1 bytes up to a newline and NUL-terminate safely."},
                {"name": "fread", "signature": "size_t fread(void *p, size_t size, size_t n, FILE *f)", "summary": "Read up to n complete elements of size bytes; use size=1 for exact byte counts."},
                {"name": "fwrite", "signature": "size_t fwrite(const void *p, size_t size, size_t n, FILE *f)", "summary": "Write n elements of size bytes into a buffered stream."},
                {"name": "ferror / feof", "signature": "int ferror(FILE *f); int feof(FILE *f);", "summary": "Distinguish a stream I/O failure from normal end-of-file after a short read."},
                {"name": "open", "signature": "int open(const char *path, int flags, ...)", "summary": "Obtain a kernel file descriptor; pass a mode like 0600 whenever O_CREAT is set."},
                {"name": "read", "signature": "ssize_t read(int fd, void *buf, size_t count)", "summary": "Read up to count bytes; returns >0 progress, 0 on EOF, or -1 with errno set."},
                {"name": "write", "signature": "ssize_t write(int fd, const void *buf, size_t count)", "summary": "Attempt to write count bytes; may transfer fewer than requested (loop required)."},
                {"name": "errno / strerror", "signature": "int err = errno; strerror(err);", "summary": "Save thread-local syscall error immediately after -1 before calling any other library function."},
            ],
            "starter": CH14_STARTER,
            "quiz": [
                {
                    "id": "c-m14-q1",
                    "kind": "predict",
                    "question": "If a file contains 10 bytes, what does `fread(buf, 4, 4, f)` return?",
                    "options": ["10", "3", "2", "4"],
                    "answer": 2,
                    "explanation": "`fread` counts only complete 4-byte elements; 10 bytes contain 2 complete elements (8 bytes) plus a 2-byte partial remainder.",
                },
                {
                    "id": "c-m14-q2",
                    "kind": "concept",
                    "question": "Which POSIX file descriptor number conventionally represents standard error (`stderr`)?",
                    "options": ["0", "1", "3", "2"],
                    "answer": 3,
                    "explanation": "By POSIX convention: 0 = stdin, 1 = stdout, 2 = stderr.",
                },
                {
                    "id": "c-m14-q3",
                    "kind": "bug",
                    "question": "You called `write(fd, buf, 8)` and it returned `3`. What is the correct next step?",
                    "options": ["Advance `buf += 3`, reduce remaining to `5`, and call `write` again", "Resend all 8 bytes from `buf`", "Advance `buf += 5`", "Assume all 8 bytes will finish in the background"],
                    "answer": 0,
                    "explanation": "The first 3 bytes were already accepted by the kernel; advance past them and send the remaining 5 bytes.",
                },
                {
                    "id": "c-m14-q4",
                    "kind": "concept",
                    "question": "After which `read()` return value is inspecting `errno` valid?",
                    "options": ["0", "-1", "1", "Any short positive return"],
                    "answer": 1,
                    "explanation": "Only `-1` indicates failure and updates `errno`; successful calls may leave a stale error code in `errno`.",
                },
                {
                    "id": "c-m14-q5",
                    "kind": "predict",
                    "question": "For `const char msg[] = \"ready\\n\";`, how many bytes should `send_all` transmit (excluding `\\0`)?",
                    "options": ["5", "7", "6", "8"],
                    "answer": 2,
                    "explanation": "`msg` holds 5 letters + `\\n` + `\\0` (7 bytes total), so `sizeof msg - 1` transmits all 6 payload bytes including the newline.",
                },
            ],
            "syntax_drill": {
                "prompt": "Send the whole message including its newline and excluding the string terminator.",
                "broken_code": CH14_BROKEN,
                "expected_stdout": "ready\n",
            },
        },
    ]
