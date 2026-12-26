"""Deep C17 Curriculum: Chapter 17 (UB & Sanitizers) and Chapter 18 (Binary Protocols & mmap)."""

CH17_STARTER = r"""#include <stdio.h>
#include <stddef.h>

static int get(const int *a, size_t n, size_t i, int *out) {
    if (!a || !out || i >= n) return 0;
    *out = a[i];
    return 1;
}

int main(void) {
    int a[] = {10, 20};
    int out;
    if (!get(a, 2, 1, &out)) return 1;
    printf("%d ", out);
    puts(get(a, 2, 2, &out) ? "hit" : "miss");
    return 0;
}
"""

CH17_BROKEN = CH17_STARTER.replace("i >= n", "i >= n || i + 1 == n")

CH17_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Think of the C17 standard as a **strict traffic contract between you and the optimizing compiler**. Every rule you promise to obey (no signed integer overflow, no out-of-bounds pointer dereference, no use-after-free, no incompatible type-punning) lets the compiler generate blistering-fast machine code without inserting runtime bounds checks on every line.

What happens if your code breaks one of those rules? That is **Undefined Behavior (UB)** — and beginners almost always misunderstand what UB means! UB does **not** mean "prints a weird number" or "crashes cleanly right on that line." UB means **the contract is void**: the compiler is legally permitted to assume UB *never* happens on any valid run, and therefore **delete your safety checks** or silently miscompile surrounding code!

Look at the classic example:
- You write `if (x + 1 < x) return ERROR;` hoping to catch signed integer overflow on `int x`.
- The `-O2` optimizer reasons: *"In valid C, signed `x + 1` can NEVER overflow, so `x + 1 < x` is mathematically ALWAYS FALSE!"*
- Result: the optimizer **erases your entire `if` check**! Your bug survives testing until an attacker feeds `INT_MAX` in production!

That is why world-class C engineers treat **Sanitizers** like **X-ray glasses**:
- **AddressSanitizer (`-fsanitize=address`, ASan)** wraps every stack array and heap `malloc` block in poisoned **redzones** and traps out-of-bounds reads/writes, use-after-free, and double-free the *exact microsecond* they happen, printing a colorized backtrace!
- **UndefinedBehaviorSanitizer (`-fsanitize=undefined`, UBSan)** instruments signed overflow, invalid shifts (`1u << 32`), null dereferences, division by zero, and misaligned pointer accesses!
- Together with `-Wall -Wextra -Werror -g -fno-omit-frame-pointer`, they turn silent, haunted C bugs into crisp, line-numbered diagnostics!

---

### 2. Under the Hood: Kernel, Bits, Cache & Memory Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** You may stand on the curb right after the last house (`a + 3`) to know your walk is done, but opening a door there—or stepping even one tile further to `a + 4` or `a - 1`—breaks the rules! AddressSanitizer paints invisible laser tripwires (`0xFA` redzones) around every buffer and paints freed buffers (`0xFD`) so even a 1-byte misstep trips the alarm instantly.
>
> - **Standing on the curb to stop a loop without opening a door** → **`one-past-the-end provenance rule` (`a + n`)**: Forming and comparing `a + 3` is legal C17, whereas dereferencing `a[3]` or even forming `a - 1` / `a + 4` is Undefined Behavior.
> - **Laser tripwires painted around live and freed memory** → **`ASan poisoned redzones` (`0xFA` / `0xFD`)**: `-fsanitize=address` checks shadow bytes on every load/store to trap `heap-buffer-overflow` (`0xFA`) and `heap-use-after-free` (`0xFD`) on the exact offending line.
> - **Checking the address and fence before stepping inside** → **`precondition guard before dereference` (`!a || !out || i >= n`)**: Proves non-NULL pointers and `0 <= i < n` strictly before forming or reading `a[i]`.

First, visualize **C pointer provenance and the one-past-the-end rule** for `int a[3]`:

```text
Memory addresses:   a-1        a+0         a+1         a+2         a+3          a+4
                 +-------+ +---------+ +---------+ +---------+ +----------+ +--------+
                 | OTHER | |  a[0]   | |  a[1]   | |  a[2]   | | ONE-PAST | | OTHER  |
                 +-------+ +---------+ +---------+ +---------+ +----------+ +--------+
Form pointer?      NO (UB)     YES         YES         YES         YES        NO (UB)
Compare ptrs?      NO (UB)     YES         YES         YES         YES        NO (UB)
Dereference *p?    NO (UB)     YES         YES         YES        NO (UB!)    NO (UB)
```

Notice that subtle rule! Forming `&a[3]` (`a + 3`) is **100% legal** so loops like `for (int *p = a; p < a + 3; ++p)` work cleanly — but **reading** `a[3]` is UB, and even *forming* `a + 4` or `a - 1` (without dereferencing!) is already UB!

Second, visualize what **AddressSanitizer (`-fsanitize=address`)** places around a 16-byte heap buffer in memory:

```text
Heap Layout Under ASan:
  +-------------------+-------------------------------+-------------------+
  |  LEFT REDZONE     |    USER ALLOCATION (16 B)     |   RIGHT REDZONE   |
  | (poisoned: 0xFA)  |   [0] [1] ... [14] [15]       |  (poisoned: 0xFA) |
  +-------------------+-------------------------------+-------------------+
                                                        ^
  Shadow byte check on EVERY load/store:                |
    buf[16] touches 0xFA --> INSTANT ABORT: "ERROR: AddressSanitizer: heap-buffer-overflow"
    free(buf) poisons [0..15] as 0xFD --> next read: "ERROR: AddressSanitizer: heap-use-after-free"
```

#### Line-by-Line Hand-Trace Table (Precondition Proof Before Dereference)

| Step | Line | Inputs / State | Why |
| --- | --- | --- | --- |
| 1 | `get(a, 2, 1, &out)` | `a != NULL`, `out != NULL`, `n = 2`, `i = 1` | Enters guard with valid array of 2 ints. |
| 2 | `if (!a \|\| !out \|\| i >= n) return 0;` | `1 >= 2` is false → passes guard. | Proves `a` and `out` are non-NULL and `0 <= i < n` BEFORE forming `a + i`! |
| 3 | `*out = a[i]; return 1;` | Reads `a[1] = 20`, stores in `out`, returns `1`. | Separate boolean status distinguishes "missing" from a legitimate element `0`! |
| 4 | `get(a, 2, 2, &out)` | `i = 2`, `n = 2` → `2 >= 2` is TRUE! | Rejects one-past index `2` BEFORE touching `a[2]` (zero UB, `out` untouched). |
| 5 | `get(NULL, 0, 0, &out)` | `!a` is TRUE → returns `0`. | Short-circuit `||` prevents any pointer arithmetic on `NULL`. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough A — Foundation: Proving Signed & Unsigned Arithmetic Before Executing

Never test for overflow *after* performing signed addition! Check the mathematical headroom **before** adding or multiplying. Notice how unsigned multiplication (`count * elem_size`) wraps silently modulo `2^64` instead of invoking UB — yet a wrapped allocation size (`malloc(count * size)`) is one of the deadliest real-world security vulnerabilities (tiny heap buffer, giant copy!).

```c
#include <stdio.h>
#include <stdint.h>
#include <limits.h>
#include <stdbool.h>

static bool checked_add_int(int a, int b, int *out) {
    if (!out) return false;
    if ((b > 0 && a > INT_MAX - b) || (b < 0 && a < INT_MIN - b))
        return false;
    *out = a + b;
    return true;
}

static bool checked_mul_size(size_t count, size_t width, size_t *out) {
    if (!out) return false;
    if (width != 0u && count > SIZE_MAX / width)
        return false;
    *out = count * width;
    return true;
}

int main(void) {
    int sum = 0;
    printf("INT_MAX + 1 ok? %d\n", checked_add_int(INT_MAX, 1, &sum));
    printf("INT_MIN - 1 ok? %d\n", checked_add_int(INT_MIN, -1, &sum));
    if (checked_add_int(40, 2, &sum)) printf("40 + 2 = %d\n", sum);

    size_t bytes = 0;
    printf("huge mul ok?    %d\n", checked_mul_size(SIZE_MAX / 2u + 1u, 4u, &bytes));
    if (checked_mul_size(16u, sizeof(int), &bytes))
        printf("16 * int = %zu bytes\n", bytes);
    return 0;
}
```

#### Walkthrough B — Subtle Twist: Strict Aliasing & Legal Bit Inspection via `memcpy`

Suppose you want to inspect the exact 32-bit IEEE-754 bit pattern of `float f = 1.0f`. Casting `*(uint32_t *)&f` breaks C's **strict aliasing rule** (a `uint32_t *` is not allowed to read a `float` object — the compiler may assume they never overlap and reorder writes!). What IS 100% legal and compiles down to **one single CPU `mov` instruction** under `-O1`/`-O2`? `memcpy()`!

```c
#include <stdio.h>
#include <stdint.h>
#include <string.h>

_Static_assert(sizeof(float) == sizeof(uint32_t), "IEEE-754 32-bit float expected");

static uint32_t float_to_bits(float f) {
    uint32_t bits = 0;
    memcpy(&bits, &f, sizeof bits); /* 100% strict-aliasing compliant! */
    return bits;
}

static float bits_to_float(uint32_t bits) {
    float f = 0.0f;
    memcpy(&f, &bits, sizeof f);
    return f;
}

int main(void) {
    float orig = 1.0f;
    uint32_t raw = float_to_bits(orig);
    float restored = bits_to_float(raw);

    /* Inspecting raw bytes through unsigned char * is also explicitly legal */
    const unsigned char *p = (const unsigned char *)&orig;
    printf("bits=0x%08x restored=%.1f bytes=%02x%02x%02x%02x\n",
           (unsigned)raw, (double)restored,
           (unsigned)p[0], (unsigned)p[1], (unsigned)p[2], (unsigned)p[3]);
    return 0;
}
```

#### Walkthrough C — Production: Overflow-Safe Sub-Slice Validator

A huge source of buffer overflows in parsers and kernels is checking `if (off + len > cap)` — if an untrusted `off = SIZE_MAX - 2` and `len = 8`, `off + len` wraps around to `5`, passing the check and crashing out of bounds! Always check `off > cap` FIRST, then compare `len > cap - off`!

```c
#include <stdio.h>
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>

static bool slice_range(const unsigned char *base, size_t cap,
                        size_t off, size_t len,
                        const unsigned char **out_ptr) {
    if (!base || !out_ptr) return false;
    if (off > cap || len > cap - off) return false; /* Zero wrap-around! */
    *out_ptr = base + off;
    return true;
}

int main(void) {
    const unsigned char data[] = "PhantomForge";
    size_t cap = sizeof data - 1;
    const unsigned char *sub = NULL;

    /* Hostile wrap-around attack: off + len would overflow size_t! */
    if (slice_range(data, cap, SIZE_MAX - 2u, 8u, &sub)) return 1;

    /* Valid zero-length slice at exact end (one-past pointer formed, never read) */
    if (!slice_range(data, cap, cap, 0u, &sub)) return 1;

    /* Valid interior slice "Forge" */
    if (!slice_range(data, cap, 7u, 5u, &sub)) return 1;
    printf("slice: %.*s\n", 5, (const char *)sub);
    return 0;
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Diagnostic Tool / Flag | What It Catches | What It CANNOT Prove | Typical Build Command |
| --- | --- | --- | --- |
| **`-Wall -Wextra -Werror`** | Unused vars, sign mismatches, bad formats, missing returns | Runtime bounds / heap lifetimes | `gcc -std=c17 -O1 -Wall -Wextra -Werror` |
| **ASan (`-fsanitize=address`)** | Heap/stack/global OOB, use-after-free, double-free, leaks | Strict aliasing, untested branches | `gcc -std=c17 -O1 -g -fno-omit-frame-pointer -fsanitize=address` |
| **UBSan (`-fsanitize=undefined`)** | Signed overflow, bad shifts, null deref, misaligned load, div-by-0 | Heap use-after-free, strict aliasing | `... -fsanitize=address,undefined -fno-sanitize-recover=all` |
| **TSan (`-fsanitize=thread`)** | Multithreaded data races & lock-order inversions | Cannot combine with ASan in same binary | `gcc -std=c17 -O1 -g -fsanitize=thread -pthread` |
| **Explicit precondition proofs** | Every input including hostile `INT_MIN` / `SIZE_MAX` | Requires disciplined engineering | Code-level guards BEFORE every risky op |

> **Famous Trap + Official Fix**
>
> **Trap 1 — Checking `NULL` *After* Dereferencing:**
> ```text
> /* BROKEN — COMPILER CAN LEGALLY DELETE THE NULL CHECK! */
> int read_first(const int *p) {
>     int v = *p;           /* Dereferenced p -> optimizer proves p CANNOT be NULL! */
>     if (!p) return -1;    /* Dead code! Removed by -O2! */
>     return v;
> }
> ```
> **Trap 2 — Strict Aliasing Type-Pun Cast:**
> ```text
> /* BROKEN — VIOLATES EFFECTIVE TYPE / STRICT ALIASING RULES! */
> float f = 1.0f;
> uint32_t bits = *(uint32_t *)&f;   /* UB even though sizeof(float) == sizeof(uint32_t)! */
> ```
> **Official Fix:** Always validate `p != NULL` and `i < n` *before* dereferencing or forming pointers beyond one-past-end; use `memcpy` for cross-type bit reinterpretation and `const unsigned char *` for raw byte inspection; and run every test suite under `-fsanitize=address,undefined -fno-sanitize-recover=all`.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Before buying `count` crates at 4 dollars each, make sure `count` isn't zero and divide your wallet limit by 4 first so the total price can't wrap around to a tiny fake number that leaves you with a 4-byte crate for a million items!
>
> - **Simple Rule** → **Engineering Invariant**: Reject `count == 0` and `count > SIZE_MAX / sizeof(int)` strictly *before* `malloc(count * sizeof(int))`, check `p != NULL` before initializing, and guard `!tbl || !out || idx >= count` on every lookup.
> - **What Breaks First** → **Real Failure Mode**: Multiplying an attacker-supplied `count` near `SIZE_MAX / 4 + 1` wraps modulo `2^64` into a tiny allocation, causing the initialization loop to smash the heap immediately (`heap-buffer-overflow`).

**Systems Problem:** Write a hardened array allocator `alloc_int_table(size_t count, int fill_val)` that allocates `count` integers safely, fills them, and supports bounds-checked reads — defeating BOTH integer-overflow under-allocation (`count * sizeof(int)` wrapping) AND `malloc(0)` ambiguity AND null-pointer dereference!

**1. Contract (Inputs, Outputs & Systems Invariant)**
- `count == 0` → returns `NULL` cleanly (avoids implementation-defined `malloc(0)` behavior).
- `count > SIZE_MAX / sizeof(int)` → returns `NULL` cleanly without overflowing.
- On success, returns a heap pointer to `count` initialized `int` elements owned by caller (must be freed with `free()`).

**2. Edge-Case Interrogation**
- *What if an attacker requests `count = (SIZE_MAX / sizeof(int)) + 1`?* Without checking `count > SIZE_MAX / sizeof(int)`, `count * 4` wraps to `0` or a tiny number, `malloc` succeeds with 4 bytes, and the fill loop smashes the heap!
- *What if `malloc` fails under memory pressure?* Return `NULL` immediately before touching `p[0]`.
- *What if caller reads index `count`?* Accessor rejects `idx >= count` cleanly.

**3. Plain-English Plan & Hand-Trace**

| Step | Call | Guard Evaluation | Result |
| --- | --- | --- | --- |
| 1 | `alloc_int_table(0, 5)` | `count == 0` → rejects early | `NULL` (no `malloc(0)` ambiguity). |
| 2 | `alloc_int_table(SIZE_MAX, 5)` | `SIZE_MAX > SIZE_MAX / sizeof(int)` → rejects | `NULL` (overflow defeated!). |
| 3 | `alloc_int_table(4, 9)` | `bytes = 4 * 4 = 16`, `malloc(16)` succeeds | `[9, 9, 9, 9]`. |
| 4 | `table_get(tbl, 4, 4, &v)` | `4 >= 4` → rejected | Returns `0` (`v` unchanged). |

**4. Annotated Clean Runnable C17 Code**

```c
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

static int *alloc_int_table(size_t count, int fill_val) {
    if (count == 0u || count > SIZE_MAX / sizeof(int))
        return NULL;
    int *p = malloc(count * sizeof(int));
    if (!p) return NULL;
    for (size_t i = 0; i < count; ++i) p[i] = fill_val;
    return p;
}

static int table_get(const int *tbl, size_t count, size_t idx, int *out) {
    if (!tbl || !out || idx >= count) return 0;
    *out = tbl[idx];
    return 1;
}

int main(void) {
    if (alloc_int_table(0u, 1) != NULL) return 1;
    if (alloc_int_table(SIZE_MAX, 1) != NULL) return 1;

    int *tbl = alloc_int_table(4u, 9);
    if (!tbl) return 1;

    int v = -1;
    int ok_in = table_get(tbl, 4u, 3u, &v);
    int ok_oob = table_get(tbl, 4u, 4u, &v);
    free(tbl);

    printf("in=%d val=%d oob=%d\n", ok_in, v, ok_oob);
    return (ok_in == 1 && v == 9 && ok_oob == 0) ? 0 : 1;
}
```

**5. Scientific Debugging Habit**
When ASan or UBSan fires, read the report top-down in 3 steps: (1) **Operation & width** (e.g., `READ of size 4 at 0x...`), (2) **First frame in YOUR source file** (ignore glibc frames above it), and (3) **Allocation lifetime** (`0 bytes to the right of 8-byte region allocated at line ...`). Fix the **earliest** broken precondition, re-run with `-fsanitize=address,undefined -fno-sanitize-recover=all`, and lock the failing input into a permanent regression test!

---

### 6. Build-It-Yourself Mini-Project Lab

Your starter implements `get(const int *a, size_t n, size_t i, int *out)` with strict NULL and bounds validation, reads `a[1]` (`20`), rejects the one-past index `2`, and prints `20 miss`.

- **Level 1 (Core):** Add `set(int *a, size_t n, size_t i, int val)` and `sum_range(const int *a, size_t n, size_t off, size_t len, int *out)` using both overflow-safe slice validation AND `checked_add_int`!
- **Level 2 (Edge-Case Armor):** Compile your program with `gcc -std=c17 -O1 -g -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all -Wall -Wextra -Werror lab.c -o checked && ./checked` and test `n == 0`, `a == NULL`, `off = SIZE_MAX`, and `INT_MAX + 1`.
- **Level 3 (Senior Engineer Upgrade):** Build a `SafeSpan` struct (`{ const int *data; size_t len; }`) with `span_sub(SafeSpan s, size_t off, size_t len, SafeSpan *out)` and `span_at(SafeSpan s, size_t i, int *out)` so callers never touch raw pointer arithmetic at all!

**Repair exercise**

The broken starter below adds a bogus `i + 1 == n` condition that falsely rejects the **last valid element** (`i = 1` in a 2-element array)!

```text
if (!a || !out || i >= n || i + 1 == n) return 0;
```

Remove the overly restrictive condition so indices `0` and `1` succeed while index `2` (one-past) is still rejected cleanly.

**Target stdout**

```text
20 miss
```

**Hint:** For `n == 2`, valid indices are `0` and `1`; rejecting strictly `i >= n` accepts both and rejects `2` (and also handles `n == 0` safely!).
"""

CH18_STARTER = r"""#include <stdio.h>
#include <stddef.h>

static int show(const unsigned char *p, size_t size) {
    if (size < 3) return 0;
    size_t n = ((size_t)p[0] << 8) | p[1];
    if (n != size - 3) return 0;
    unsigned sum = 0;
    for (size_t i = 0; i < n; ++i) sum += p[2 + i];
    if ((sum & 255u) != p[2 + n]) return 0;
    if (fwrite(p + 2, 1, n, stdout) != n) return 0;
    return putchar('\n') != EOF;
}

int main(void) {
    const unsigned char frame[] = {0, 2, 65, 66, 131};
    if (!show(frame, sizeof frame)) return 1;
    return 0;
}
"""

CH18_BROKEN = CH18_STARTER.replace("n != size - 3", "n != size - 3 || n < 3")

CH18_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Every high-performance server, database, and network daemon (Redis, SQLite, PostgreSQL, nginx, Linux io_uring) combines **three classic systems building blocks**. Let's picture all three with everyday objects before touching a single line of C:

1. **Length-Prefixed Binary Wire Frames — Sealed Shipping Crates**:
   TCP sockets and files are raw streams of bytes — they have no built-in "message boundaries"! If you send `"AB"` then `"CD"`, the receiver might read `"ABC"` then `"D"`. A **binary frame** solves this like a shipping crate with a **big-endian length stamp on the lid** (`[len_hi, len_lo]`), followed by `len` payload bytes, followed by a **checksum seal** at the back to detect accidental corruption!
2. **Circular Ring Buffers — A Sushi Conveyor Belt**:
   When bytes arrive asynchronously from a socket or serial port, shifting an array left with `memmove` on every read is O(N) slow! A **ring buffer** turns a fixed array into a circle with two cursors: **`head`** (where new bytes are written) and **`tail`** (where unread bytes are consumed). We reserve **one empty slot** so `head == tail` unambiguously means **EMPTY** and `next(head) == tail` means **FULL**! Even better: when capacity is a **power of two** (4, 8, 64, 4096), wrapping around the end is one blazing-fast bitwise AND: `(idx + 1) & (CAP - 1)`!
3. **Memory-Mapped Files (`mmap`) — Cutting a Window Straight Into the Kernel Warehouse**:
   Normally, reading a file copies bytes **twice**: Disk → Linux Kernel Page Cache → your user-space `read()` buffer. With **`mmap(NULL, size, PROT_READ, MAP_PRIVATE, fd, 0)`**, Linux maps those exact kernel page-cache pages straight into your process's virtual address space! Your parser walks the file with a plain `const unsigned char *` pointer — zero `read()` copies, and the OS transparently faults pages in on demand!

---

### 2. Under the Hood: Kernel, Bits, Cache & Memory Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A binary frame is a 5-byte sealed crate: 2 bytes stamp the length (`00 02`), 2 bytes hold `"AB"`, and the final byte holds their sum (`131`). A circular conveyor belt (`& 3`) wraps unread items across the end of the array into two physical pieces, while `mmap()` cuts a glass window straight into the kernel's warehouse so your pointer reads file bytes with zero copies!
>
> - **Checking the crate lid and seal before unpacking** → **`length-prefixed frame + checksum` (`size >= 3`, `n == size - 3`)**: Decodes big-endian `((size_t)p[0] << 8) | p[1]` alignment-safely, verifies exact bounds before reading payload/checksum, and emits counted bytes with `fwrite`.
> - **Wrapping the belt from slot 3 back to slot 0** → **`power-of-two ring wrap & split spans`**: `(head + 1) & (CAP - 1)` wraps in O(1), splitting unread bytes into two contiguous ranges (`ring[3..4)` and `ring[0..1)`) across the array boundary.
> - **Looking directly into the kernel page cache through virtual memory** → **`zero-copy mmap()`**: Eliminates the kernel-to-user `read()` copy; requires checking `base == MAP_FAILED` (never `NULL`) and calling `munmap` only after all borrowed pointers expire.

First, inspect the exact byte-by-byte anatomy of our 5-byte binary wire frame `{0x00, 0x02, 0x41, 0x42, 0x83}`:

```text
Byte Offset:    [ 0 ]   [ 1 ]   [ 2 ]   [ 3 ]   [ 4 ]
Hex Value:       0x00    0x02    0x41    0x42    0x83
Decimal:           0       2      65      66     131
Meaning:        \___________/   \___________/   \___/
                Big-Endian Len   Payload ("AB") Checksum = (65 + 66) & 0xFF = 131
                (0<<8)|2 = 2
```

Second, watch a **4-slot power-of-two ring buffer** wrap physically across the end of the array when `head` starts at `3` (`mask = 4 - 1 = 3`):

```text
Initial (EMPTY: head == tail == 3):
  Slot:    [ 0 ]  [ 1 ]  [ 2 ]  [ 3 ]
  Data:      .      .      .      .
                                ^head, tail

Push 'A' (65) -> ring[3] = 'A', head = (3 + 1) & 3 = 0  (WRAPPED!)
Push 'B' (66) -> ring[0] = 'B', head = (0 + 1) & 3 = 1
  Slot:    [ 0 ]  [ 1 ]  [ 2 ]  [ 3 ]
  Data:     'B'     .      .     'A'
                  ^head         ^tail
  Notice! The 2 unread bytes ('A', 'B') are SPLIT into two physical spans:
    Span 1: ring[3..4) ("A")   AND   Span 2: ring[0..1) ("B")!
```

Third, see how `mmap()` eliminates the extra user-space buffer copy:

```text
  Traditional read():  Disk ---> [ Kernel Page Cache ] --copy--> [ Your malloc buf ]
  Zero-copy mmap():    Disk ---> [ Kernel Page Cache ] <======== [ Virtual ptr base ]
                                 (page fault loads on demand; close(fd) is OK after mmap;
                                  call munmap(base, size) ONLY after all pointers expire!)
```

#### Line-by-Line Hand-Trace Table (Hardened Frame Validator `show()`)

| Step | Line | State (`frame = {0,2,65,66,131}`, `size = 5`) | Why |
| --- | --- | --- | --- |
| 1 | `if (size < 3) return 0;` | `5 < 3` false → passes. | Guarantees 2 length bytes + 1 checksum byte exist BEFORE subtracting `size - 3`! |
| 2 | `size_t n = ((size_t)p[0] << 8) \| p[1];` | `(0 << 8) \| 2 = 2`. | Host-endian-independent, alignment-safe big-endian decode! |
| 3 | `if (n != size - 3) return 0;` | `2 != 5 - 3` (2 != 2) false → passes. | Proves payload `[2 .. 2+n)` AND checksum `p[2+n]` are strictly inside `[0 .. size)`! |
| 4 | `for (i = 0; i < n; ++i) sum += p[2 + i];` | `sum = 65 + 66 = 131`. | Safe: `2 + i < 4 < 5`. |
| 5 | `if ((sum & 255u) != p[2 + n]) return 0;` | `(131 & 255) == 131` → passes. | Detects single-byte corruption before emitting any output! |
| 6 | `fwrite(p + 2, 1, n, stdout)` | Writes exact `n = 2` bytes (`"AB"`). | Binary-safe: handles embedded `0x00` bytes cleanly (unlike `printf("%s")`). |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough A — Foundation: Unaligned Big-Endian Decode via `memcpy` + `ntohs`

Never cast an unaligned byte pointer (`wire + 1`) to `const uint16_t *` (misaligned access UB!). Copying 2 bytes into a properly aligned `uint16_t` with `memcpy` and calling `ntohs` is 100% portable and optimizes to a single load + byte-swap instruction.

```c
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <arpa/inet.h>

int main(void) {
    /* Length starts at ODD offset 1 (unaligned for uint16_t!) */
    const unsigned char wire[] = { 0x99, 0x01, 0x02 };
    uint16_t net_len = 0;
    memcpy(&net_len, wire + 1, sizeof net_len);

    uint16_t host_len = ntohs(net_len); /* 0x0102 = 258 */
    printf("decoded big-endian len = %u\n", (unsigned)host_len);
    return host_len == 258u ? 0 : 1;
}
```

#### Walkthrough B — Subtle Twist: Power-of-Two Ring Buffer with Split-Span Awareness

Watch how a ring buffer wraps seamlessly across index `3 -> 0` using `& 3u`, reserves 1 slot so an 4-slot ring holds at most 3 bytes, and computes the **contiguous readable span** before the physical wrap boundary!

```c
#include <stdio.h>
#include <stddef.h>
#include <stdbool.h>

enum { RING_CAP = 4, RING_MASK = RING_CAP - 1 };
_Static_assert((RING_CAP & RING_MASK) == 0, "RING_CAP must be a power of two");

typedef struct {
    unsigned char buf[RING_CAP];
    size_t head;
    size_t tail;
} Ring;

static bool ring_push(Ring *r, unsigned char c) {
    size_t next = (r->head + 1u) & RING_MASK;
    if (next == r->tail) return false; /* Full: 1 slot reserved */
    r->buf[r->head] = c;
    r->head = next;
    return true;
}

static bool ring_pop(Ring *r, unsigned char *out) {
    if (r->tail == r->head) return false; /* Empty */
    *out = r->buf[r->tail];
    r->tail = (r->tail + 1u) & RING_MASK;
    return true;
}

int main(void) {
    Ring r = { .buf = {0}, .head = 3, .tail = 3 }; /* Start right before wrap */
    if (!ring_push(&r, 'A') || !ring_push(&r, 'B') || !ring_push(&r, 'C')) return 1;
    if (ring_push(&r, 'D')) return 1; /* Must fail: 4-slot ring holds max 3 bytes! */

    /* Notice contiguous span from tail before physical end is only 1 byte ('A')! */
    size_t contig = (r.head >= r.tail) ? (r.head - r.tail) : (RING_CAP - r.tail);
    printf("contig_span=%zu data=", contig);

    unsigned char c = 0;
    while (ring_pop(&r, &c)) putchar(c);
    putchar('\n');
    return 0;
}
```

#### Walkthrough C — Production: Real POSIX `mmap()` + `fstat()` Binary Frame Reader

Here we write a valid binary frame into a self-cleaning `tmpfile()`, flush it to the OS fd, query its exact size with `fstat()`, map it directly into memory with `mmap()`, validate `MAP_FAILED`, decode straight out of the mapped page, and clean up with `munmap()` + `fclose()`!

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdint.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/mman.h>

static int decode_frame(const unsigned char *p, size_t size) {
    if (size < 3u) return 0;
    size_t n = ((size_t)p[0] << 8) | p[1];
    if (n != size - 3u) return 0;
    unsigned sum = 0;
    for (size_t i = 0; i < n; ++i) sum += p[2 + i];
    if ((sum & 0xFFu) != p[2 + n]) return 0;
    printf("mmap payload (%zu): ", n);
    if (fwrite(p + 2, 1, n, stdout) != n) return 0;
    return putchar('\n') != EOF;
}

int main(void) {
    FILE *f = tmpfile();
    if (!f) return 1;

    /* Frame: len=4 ("MMAP"), checksum=(77+77+65+80)&255 = 43 */
    const unsigned char rec[] = { 0x00, 0x04, 'M', 'M', 'A', 'P', 43 };
    if (fwrite(rec, 1, sizeof rec, f) != sizeof rec || fflush(f) != 0) {
        fclose(f);
        return 1;
    }

    int fd = fileno(f);
    struct stat st;
    if (fd < 0 || fstat(fd, &st) != 0 || st.st_size <= 0) {
        fclose(f);
        return 1;
    }

    size_t map_len = (size_t)st.st_size;
    void *base = mmap(NULL, map_len, PROT_READ, MAP_PRIVATE, fd, 0);
    if (base == MAP_FAILED) { /* NEVER compare mmap() against NULL! */
        fclose(f);
        return 1;
    }

    int ok = decode_frame((const unsigned char *)base, map_len);
    munmap(base, map_len); /* Unmap only AFTER parser finishes borrowing base */
    fclose(f);
    return ok ? 0 : 1;
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Technique | Copy Overhead | Handles Arbitrary Alignment? | Key Invariant / Risk |
| --- | --- | --- | --- |
| **Explicit byte decode (`p[0]<<8 \| p[1]`)** | Zero copies | **Yes** (works on any byte offset) | Must validate `size >= overhead` BEFORE reading! |
| **`memcpy` + `ntohs`/`ntohl`** | Optimized away by compiler | **Yes** | Cleanest idiom for 16/32-bit network headers. |
| **Packed struct cast (`__attribute__((packed))`)** | Zero | Compiler-specific extension | **Still wrong endianness** + can violate C strict aliasing! |
| **Power-of-two Ring Buffer** | O(1) push/pop, zero shifts | N/A | Reserve 1 slot (`cap - 1` max items); check split spans on wrap! |
| **`mmap(PROT_READ, MAP_PRIVATE)`** | Zero user-space read copy | Page-aligned base & nonzero offsets | Compare against `MAP_FAILED`; concurrent file truncation triggers `SIGBUS`! |

> **Famous Trap + Official Fix**
>
> **Trap 1 — Comparing `mmap()` Against `NULL` Instead of `MAP_FAILED`:**
> ```text
> /* BROKEN — MAP_FAILED is (void *)-1, NOT NULL! */
> unsigned char *p = mmap(NULL, len, PROT_READ, MAP_PRIVATE, fd, 0);
> if (!p) return 1;   /* MISSES FAILURE -> dereferences address 0xFFFFFFFFFFFFFFFF (SIGSEGV)! */
> ```
> **Trap 2 — Passing a Logical Ring Length Across a Physical Wrap Boundary:**
> If a 4-byte message starts at `ring[3]` in a 4-slot ring, passing `(ring + 3, 2)` straight into `fwrite()` or `memcmp()` reads **past the end of the array** (`ring[4]` = UB)!
>
> **Official Fix:** Always check `if (base == MAP_FAILED)` after `mmap()`, verify `st_size > 0` before mapping (mapping 0 bytes fails with `EINVAL` on Linux!), validate `size >= 3` before `size - 3`, and for ring buffers either process the two physical spans separately or copy wrapped frames into a small contiguous scratch buffer.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Walking a row of back-to-back shipping crates means measuring how many bytes are *left* (`rem = len - pos`) before opening each crate—confirming at least 3 wrapper bytes remain and that the crate's declared size fits inside `rem - 3`, even for a valid empty 0-byte crate!
>
> - **Simple Rule** → **Engineering Invariant**: Maintain `0 <= pos <= len` with `rem = len - pos`; accept a frame only when `rem >= 3`, `n <= rem - 3` (zero `pos + 3 + n` overflow), and `(sum & 0xFFu) == f[2 + n]`, advancing `pos += 3 + n` until `pos == len`.
> - **What Breaks First** → **Real Failure Mode**: Testing `pos + 3 + n > len` can overflow `size_t` on untrusted lengths, while rejecting `n == 0` breaks valid 3-byte empty-payload frames (`{0, 0, 0}`).

**Systems Problem:** Extend single-frame decoding into a **multi-frame stream parser** `parse_stream(const unsigned char *buf, size_t len)` that scans a contiguous buffer containing 0 or more back-to-back `[2B big-endian len][payload][1B sum]` frames, counts valid frames (including an empty 0-byte payload frame!), and rejects trailing truncated bytes OR checksum corruption!

**1. Contract (Inputs, Outputs & Systems Invariant)**
- Cursor `pos` advances from `0` toward `len`.
- Invariant: at every iteration `0 <= pos <= len`, remaining bytes `rem = len - pos`.
- Frame succeeds iff `rem >= 3`, `n <= rem - 3`, and `(sum(payload) & 0xFF) == p[2 + n]`. Advance `pos += 3 + n`.
- Stream succeeds iff loop finishes cleanly at `pos == len` (no leftover garbage).

**2. Edge-Case Interrogation**
- *Zero-length payload frame `{0x00, 0x00, 0x00}`?* `n = 0`, `sum = 0`, checksum `0 == 0` → valid 3-byte frame! (A broken check like `n < 1` would wrongly reject it!)
- *Truncated frame `{0x00, 0x05, 'A'}`?* `rem = 3`, `n = 5 > rem - 3 (0)` → rejected cleanly!
- *Untrusted `n = 65535`?* `n <= rem - 3` checks safely without ever computing `pos + 3 + n` overflow!

**3. Plain-English Plan & Hand-Trace (2 frames: `""` (3B) + `"Hi"` (5B) = 8 bytes)**

| Step | `pos` | `rem` | Decoded `n` | Checksum | Next `pos` |
| --- | --- | --- | --- | --- | --- |
| 1 | `0` | `8` (`>= 3`) | `0` (`<= 5`) | `0 == 0` (OK) | `0 + 3 = 3` (frame #1: empty) |
| 2 | `3` | `5` (`>= 3`) | `2` (`<= 2`) | `(72+105)&255 = 177 == 177` (OK) | `3 + 5 = 8` (frame #2: `"Hi"`) |
| 3 | `8` | `0` | Loop ends | Exact boundary reached | Returns `count = 2`! |

**4. Annotated Clean Runnable C17 Code**

```c
#include <stdio.h>
#include <stddef.h>

static int parse_stream(const unsigned char *buf, size_t len, size_t *frames_out) {
    if (!buf || !frames_out) return 0;
    size_t pos = 0, count = 0;

    while (pos < len) {
        size_t rem = len - pos;
        if (rem < 3u) return 0; /* Truncated header/footer */

        const unsigned char *f = buf + pos;
        size_t n = ((size_t)f[0] << 8) | f[1];
        if (n > rem - 3u) return 0; /* Declared length exceeds remaining buffer! */

        unsigned sum = 0;
        for (size_t i = 0; i < n; ++i) sum += f[2 + i];
        if ((sum & 0xFFu) != f[2 + n]) return 0; /* Checksum mismatch */

        printf("frame %zu (len=%zu): [", count, n);
        if (n > 0 && fwrite(f + 2, 1, n, stdout) != n) return 0;
        puts("]");

        pos += 3u + n;
        ++count;
    }
    *frames_out = count;
    return 1;
}

int main(void) {
    /* Frame 0: empty (len=0, sum=0). Frame 1: "Hi" (72+105=177). */
    const unsigned char good[] = { 0, 0, 0,  0, 2, 'H', 'i', 177 };
    const unsigned char bad_trunc[] = { 0, 5, 'A', 'B' };

    size_t frames = 0;
    if (!parse_stream(good, sizeof good, &frames)) return 1;
    if (parse_stream(bad_trunc, sizeof bad_trunc, &frames)) return 1;

    printf("parsed %zu valid frames\n", frames);
    return frames == 2u ? 0 : 1;
}
```

**5. Scientific Debugging Habit**
Whenever a binary parser misbehaves, print a 1-line hex dump of the failing window (`offset`, `size`, raw hex bytes) alongside the exact decoded `n` and expected vs actual checksum. Never eyeball ASCII characters in binary frames — a single `0x00` or endian flip is invisible in `%s` output but jumps off the screen in `%02x` hex!

---

### 6. Build-It-Yourself Mini-Project Lab

Your starter validates and prints a single length-prefixed, checksummed wire frame `{0, 2, 65, 66, 131}` (`"AB"`), checking overhead, exact length, and modulo-256 sum before calling `fwrite`.

- **Level 1 (Core):** Write a companion `encode_frame(const unsigned char *payload, size_t n, unsigned char *out, size_t cap, size_t *written)` that encodes any payload up to `65535` bytes into big-endian `[len][payload][sum]` and round-trips it through `show()`.
- **Level 2 (Edge-Case Armor):** Upgrade the weak additive checksum (which fails to catch swapped bytes `"AB"` vs `"BA"`!) to a position-sensitive **Fletcher-16** or **CRC-8** checksum so transposing two bytes is immediately detected!
- **Level 3 (Senior Engineer Upgrade):** Connect a `tmpfile()` + `mmap()` file containing 3 encoded frames to your `parse_stream()` function, verifying zero-copy parsing directly out of the mapped virtual page and clean `munmap()`.

**Repair exercise**

The broken starter below adds `|| n < 3`, falsely rejecting every valid payload shorter than 3 bytes (including our 2-byte `"AB"` payload!).

```text
if (n != size - 3 || n < 3) return 0;
```

Remove the bogus `|| n < 3` check so any payload consistent with `size - 3` (including `0`, `1`, or `2` bytes) is accepted cleanly.

**Target stdout**

```text
AB
```

**Hint:** The minimum *total frame* size is `3` (checked on the line above with `if (size < 3)`), whereas the *payload* length `n` can legally be `0`, `1`, `2`, etc.
"""


def lessons():
    return [
        {
            "id": "c-17-ub-sanitizers",
            "order": 57,
            "language": "c",
            "module": 17,
            "phase": 4,
            "phase_title": "Phase 4 · UB, Sanitizers & Systems Architecture",
            "day": 4,
            "sprint_minutes": 45,
            "title": "Undefined behavior and sanitizer diagnostics",
            "summary": "Prove arithmetic and pointer preconditions, then isolate a failure with an instrumented build.",
            "body_md": CH17_BODY,
            "builtins": [
                {"name": "INT_MAX / INT_MIN", "signature": "<limits.h> INT_MAX, INT_MIN", "summary": "Check signed headroom BEFORE adding/subtracting to avoid signed overflow UB."},
                {"name": "SIZE_MAX", "signature": "count > SIZE_MAX / width", "summary": "Prevent unsigned size multiplication wrap-around before calling malloc."},
                {"name": "memcpy type-pun", "signature": "memcpy(&dst, &src, sizeof dst)", "summary": "Reinterpret object representations without violating C strict aliasing rules."},
                {"name": "unsigned char *", "signature": "const unsigned char *p = (const unsigned char *)&obj", "summary": "Legally inspect raw representation bytes of any C object."},
                {"name": "strict warnings", "signature": "-Wall -Wextra -Werror", "summary": "Turn compiler warnings into hard build failures during development."},
                {"name": "ASan", "signature": "-fsanitize=address -fno-omit-frame-pointer", "summary": "Instrument stack/heap/global memory with redzones to trap OOB and use-after-free."},
                {"name": "UBSan", "signature": "-fsanitize=undefined -fno-sanitize-recover=all", "summary": "Abort immediately on signed overflow, invalid shifts, null deref, and misalignment."},
            ],
            "starter": CH17_STARTER,
            "quiz": [
                {
                    "id": "c-m17-q1",
                    "kind": "concept",
                    "question": "Which pointer relative to an array `int a[3]` may be legally formed and compared, but NEVER dereferenced?",
                    "options": ["Two past the array (`a + 4`)", "One past the array (`a + 3`)", "First element (`a + 0`)", "Last element (`a + 2`)"],
                    "answer": 1,
                    "explanation": "ISO C explicitly permits forming a one-past-the-end sentinel pointer (`a + 3`) for comparisons, while forbidding dereferencing it.",
                },
                {
                    "id": "c-m17-q2",
                    "kind": "bug",
                    "question": "Why does `if (x + 1 < x)` fail as a signed `int` overflow guard under `-O2`?",
                    "options": ["Signed ints always wrap cleanly", "The comparison evaluates before addition", "`x + 1` already invokes UB at `INT_MAX`, letting the optimizer delete the check", "`1` is unsigned"],
                    "answer": 2,
                    "explanation": "Because signed overflow is UB, the optimizer assumes `x + 1` never overflows and treats `x + 1 < x` as dead code. Check `x == INT_MAX` BEFORE adding!",
                },
                {
                    "id": "c-m17-q3",
                    "kind": "concept",
                    "question": "Which tool specifically traps heap use-after-free and buffer overflows at runtime?",
                    "options": ["Preprocessor (`-E`)", "Linker", "Header guard", "AddressSanitizer (ASan)"],
                    "answer": 3,
                    "explanation": "AddressSanitizer surrounds allocations with poisoned redzones and poisons freed blocks to catch OOB and use-after-free immediately.",
                },
                {
                    "id": "c-m17-q4",
                    "kind": "bug",
                    "question": "Which access to a `float` object violates C's strict aliasing rules?",
                    "options": ["Reading through a cast `int *` pointer", "Copying bytes into a `uint32_t` via `memcpy`", "Reading raw bytes via `const unsigned char *`", "Reading through a `float *`"],
                    "answer": 0,
                    "explanation": "Dereferencing an incompatible typed pointer like `int *` to read a `float` violates strict aliasing even when both are 4 bytes.",
                },
                {
                    "id": "c-m17-q5",
                    "kind": "predict",
                    "question": "In the repaired starter `get(a, 2, i, &out)`, which indices succeed for a 2-element array?",
                    "options": ["0 only", "0 and 1", "1 and 2", "0, 1, and 2"],
                    "answer": 1,
                    "explanation": "Rejecting `i >= n` accepts indices `0` and `1` and cleanly rejects `2` (one-past-the-end).",
                },
            ],
            "syntax_drill": {
                "prompt": "Accept the last valid element without permitting the one-past index.",
                "broken_code": CH17_BROKEN,
                "expected_stdout": "20 miss\n",
            },
        },
        {
            "id": "c-18-binary-protocols-mmap",
            "order": 58,
            "language": "c",
            "module": 18,
            "phase": 4,
            "phase_title": "Phase 4 · UB, Sanitizers & Systems Architecture",
            "day": 4,
            "sprint_minutes": 45,
            "title": "Binary frames, ring buffers and mapped files",
            "summary": "Decode a length-prefixed record directly from bytes and keep every borrowed range valid.",
            "body_md": CH18_BODY,
            "builtins": [
                {"name": "memcpy decode", "signature": "memcpy(&val, p, sizeof val)", "summary": "Copy bytes from an arbitrary unaligned wire offset into an aligned integer."},
                {"name": "ntohs / ntohl", "signature": "uint16_t ntohs(uint16_t netshort)", "summary": "Convert a big-endian network integer into host byte order."},
                {"name": "ring mask", "signature": "(head + 1u) & (CAP - 1u)", "summary": "Wrap an index in O(1) inside a power-of-two circular buffer."},
                {"name": "fstat", "signature": "int fstat(int fd, struct stat *st)", "summary": "Query file size and metadata from an open descriptor before mapping."},
                {"name": "mmap", "signature": "void *mmap(NULL, len, PROT_READ, MAP_PRIVATE, fd, 0)", "summary": "Map kernel page-cache file bytes into process memory; returns MAP_FAILED on error."},
                {"name": "munmap", "signature": "int munmap(void *base, size_t len)", "summary": "Release a memory mapping after all borrowed pointers into it are done."},
                {"name": "fwrite", "signature": "size_t fwrite(const void *p, 1, n, stdout)", "summary": "Emit exact counted binary bytes without stopping early at embedded NULs."},
            ],
            "starter": CH18_STARTER,
            "quiz": [
                {
                    "id": "c-m18-q1",
                    "kind": "predict",
                    "question": "What unsigned 16-bit length do the big-endian wire bytes `0x01 0x02` encode?",
                    "options": ["513", "12", "258", "3"],
                    "answer": 2,
                    "explanation": "Big-endian places the high byte first: `(0x01 << 8) | 0x02 = 256 + 2 = 258`.",
                },
                {
                    "id": "c-m18-q2",
                    "kind": "bug",
                    "question": "Why can casting a wire buffer to a compiler-packed struct still decode the wrong length?",
                    "options": ["Packing automatically converts endianness", "Checksums change", "The file becomes writable", "Packing removes padding but does NOT convert host byte order (and risks aliasing UB)"],
                    "answer": 3,
                    "explanation": "Packed structs only eliminate padding; they do not handle big-endian wire order on little-endian CPUs and can violate strict aliasing.",
                },
                {
                    "id": "c-m18-q3",
                    "kind": "concept",
                    "question": "What return value indicates that `mmap()` failed?",
                    "options": ["`MAP_FAILED`", "`EOF`", "`NULL` by POSIX contract", "`0`"],
                    "answer": 0,
                    "explanation": "POSIX defines `MAP_FAILED` (`(void *)-1`) as the failure return of `mmap()`, NOT `NULL`.",
                },
                {
                    "id": "c-m18-q4",
                    "kind": "predict",
                    "question": "How many bytes can an 8-slot circular ring buffer hold when reserving one slot to distinguish full from empty?",
                    "options": ["8", "7", "9", "4"],
                    "answer": 1,
                    "explanation": "Reserving 1 slot so `head == tail` means empty and `next(head) == tail` means full leaves `8 - 1 = 7` usable slots.",
                },
                {
                    "id": "c-m18-q5",
                    "kind": "predict",
                    "question": "How many payload bytes belong in a valid 5-byte frame `[2B len][payload][1B checksum]`?",
                    "options": ["3", "4", "2", "5"],
                    "answer": 2,
                    "explanation": "After checking `size >= 3`, subtracting the 2-byte length header and 1-byte checksum leaves `5 - 3 = 2` payload bytes.",
                },
            ],
            "syntax_drill": {
                "prompt": "Accept all lengths consistent with the frame size, including two.",
                "broken_code": CH18_BROKEN,
                "expected_stdout": "AB\n",
            },
        },
    ]
