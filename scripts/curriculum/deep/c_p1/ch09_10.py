"""Deep C17 Chapters 9 & 10: Heap Ownership & realloc, typedef/enum/Storage Classes/Linkage."""


def lessons():
    ch09_starter = r'''#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int *p = malloc(sizeof *p);
    if (!p) {
        return 1;
    }
    p[0] = 7;

    size_t count = 2;
    if (count > SIZE_MAX / sizeof *p) {
        free(p);
        return 1;
    }
    int *tmp = realloc(p, count * sizeof *p);
    if (!tmp) {
        free(p);
        return 1;
    }
    p = tmp;
    *(p + 1) = 11;

    printf("%d %d\n", p[0], p[1]);
    free(p);
    p = NULL;
    return 0;
}
'''

    ch09_broken = r'''#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int *p = malloc(sizeof *p);
    if (!p) {
        return 1;
    }
    p[0] = 7;

    size_t count = 2;
    if (count > SIZE_MAX / sizeof *p) {
        free(p);
        return 1;
    }
    int *tmp = realloc(p, count * sizeof *p);
    if (!tmp) {
        free(p);
        return 1;
    }
    p = tmp;
    *p + 1 = 11;

    printf("%d %d\n", p[0], p[1]);
    free(p);
    p = NULL;
    return 0;
}
'''

    ch09_body = r'''### 1. The Big Picture & Mental Model (From Zero)

Every object in C has a **lifetime** — the window of time during which its RAM mailboxes belong to you. Up until now, most of your variables lived on the **Stack**. That works wonderfully when you know the exact size ahead of time and only need the data inside one function. What if you need an array whose size isn't known until runtime, or a data structure created inside a helper function that must **survive after that function returns**? That is what the **Heap** (`malloc`, `calloc`, `realloc`, `free`) is for!

Let's build three crystal-clear everyday mental models so heap memory stops feeling mysterious forever.

#### Mental Model A: Stack (Desk Whiteboard) vs Heap (Rented Warehouse Unit)
- **The Stack (Automatic storage duration):** Think of your office desk whiteboard. Writing `int x = 5;` takes **1 nanosecond** — the CPU simply moves one register (`RSP`, the stack pointer). The catch? The instant your function finishes (`return`), the janitor wipes the entire whiteboard clean! You can **never** return the address of a stack local (`return &x;`).
- **The Heap (Allocated storage duration):** Think of renting a locked storage unit from a warehouse manager (`malloc`). It takes slightly longer to sign the paperwork, and you get a **keycard** (the returned pointer address). The superpower? Your storage unit stays alive and untouched even after your function returns — across 10,000 function calls — until someone explicitly turns the keycard back in with **`free(p)`**!
- **The Responsibility:** If you lose the keycard without calling `free`, that warehouse unit stays rented forever (**memory leak**). If you try to open the unit *after* returning the keycard, someone else's stuff may already be inside (**use-after-free** — one of the most dangerous security bugs in computing). If you hand the same keycard back twice, the warehouse manager's ledger explodes (**double-free** — instant crash / heap corruption!).

#### Mental Model B: Ownership vs Borrowing (The One Rule That Prevents Chaos)
Great C engineers never guess who calls `free()`. Before writing a single `malloc`, they decide **ownership**:
- **Exactly ONE owner** holds the obligation to call `free()` on each heap block.
- Ownership can be **transferred** cleanly (e.g., `make_pair()` allocates on the heap and returns the pointer, explicitly handing ownership to `main`).
- Everyone else who receives a copy of that pointer is merely a **borrower** — they may read/write through it ONLY while the owner keeps the block alive, and they must NEVER call `free()` on it!

#### Mental Model C: Why `realloc` Needs a Temporary Variable (`tmp`)
Imagine asking the warehouse manager to double your storage unit from 4 bytes to 8 bytes:
- **If it succeeds:** The manager may either expand your unit in place OR move all your boxes into a brand-new, larger unit at a completely different address, automatically closing the old unit! (That means ANY old alias or interior pointer pointing inside the old block is now **dead**!)
- **If it fails (out of RAM):** `realloc` returns **`NULL`**, AND leaves your **original unit untouched and still alive**!
  - If you foolishly wrote `p = realloc(p, new_size);`, assigning `NULL` straight over `p` just **threw away the only keycard to your still-alive original unit** — guaranteed memory leak!
  - Writing `int *tmp = realloc(p, new_size);` keeps `p` safe until you confirm `tmp != NULL`, and ONLY THEN commits `p = tmp;`!

---

### 2. Under the Hood: Bytes, Addresses & Hardware Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Your program's memory is an apartment tower where the temporary **Stack** grows down from the penthouse while the rented **Heap** grows up from the lobby. When you ask the manager (`realloc`) to expand your unit, you hold the new keycard in a spare hand (`tmp`) first—if the manager says "no room" (`NULL`), your old keycard (`p`) is still safe in your other hand, and if you move to a bigger unit, the brand-new extra rooms start out empty and uninitialized!
>
> - **Penthouse whiteboard growing down vs lobby storage growing up** → **`Stack vs Heap virtual memory segments`**: Stack frames vanish on function return, while heap blocks live across calls with an allocator header until explicit `free()`.
> - **Holding the new keycard in a spare hand before letting go of the old one** → **`temporary realloc pointer` (`int *tmp = realloc(...)`)**: Assigning `realloc`'s result to `tmp` ensures `p` is not overwritten with `NULL` on allocation failure, preventing an instant leak.
> - **Moving your boxes to a bigger room with bare new shelves** → **`relocation & indeterminate new bytes`**: A successful `realloc` invalidates the old address (and any interior aliases), copies preserved bytes, and leaves newly added slots (`p[1]`) uninitialized until explicitly written.

Look at your running process's virtual memory layout and trace what happens inside the heap allocator during `malloc`, `realloc` (both failure and relocation success!), and `free`:

```text
DIAGRAM 1: Process Virtual Memory Map (High Address -> Low Address)

  HIGH 0x7ffd...  +----------------------------------------------+
                  | STACK (grows DOWNWARD)                       |
                  |   main() frame: [ pair = 0x55a01040 ]        |
                  |   make_pair() frame (popped on return!)      |
                  +----------------------------------------------+
                  |                ... free gap ...              |
                  +----------------------------------------------+
                  | HEAP (grows UPWARD via malloc/calloc/realloc)|
                  |   0x55a01030: [ allocator header: size=16 ]  |
                  |   0x55a01040: [ 5 ][ 8 ]  <-- returned ptr!  |
                  +----------------------------------------------+
                  | .bss / .data (globals & statics)             |
                  | .rodata      (string literals like "cat")    |
  LOW  0x400000   | .text        (compiled CPU instructions)     |
                  +----------------------------------------------+

DIAGRAM 2: Safe realloc Lifecycle (`int *tmp = realloc(p, 2 * sizeof *p)`)

  BEFORE:
    p   [ 0x55a01040 ] ---> HEAP 0x55a01040: [ 7 ]

  CASE A — ALLOCATION FAILS (tmp == NULL):
    p   [ 0x55a01040 ] ---> HEAP 0x55a01040: [ 7 ]  <-- STILL ALIVE! Can free(p) cleanly!
    tmp [ NULL       ]

  CASE B — ALLOCATION SUCCEEDS (relocated to larger slot 0x55a02080):
    OLD 0x55a01040: [ FREED BY REALLOC! Any old alias is now DANGLING! ]
    tmp [ 0x55a02080 ] ---> HEAP 0x55a02080: [ 7 ][ ?? ]  (old bytes copied, new slot UNINITIALIZED!)

  COMMIT & INITIALIZE:
    p = tmp;  *(p + 1) = 11;
    p   [ 0x55a02080 ] ---> HEAP 0x55a02080: [ 7 ][ 11 ]

  RELEASE:
    free(p);  p = NULL;     <-- Warehouse unit returned; keycard erased!
```

#### Line-by-Line Hand-Trace Table (Safe Buffer Doubler Starter)

| Step | Line | `p` | `tmp` | Heap Contents | Why |
| --- | --- | --- | --- | --- | --- |
| 1 | `int *p = malloc(sizeof *p);` | `0x55a01040` | — | `[ ? ]` (4 bytes) | `sizeof *p` tracks `p`'s type automatically; bytes are uninitialized! |
| 2 | `if (!p) return 1; p[0] = 7;` | `0x55a01040` | — | `[ 7 ]` | Null-checked before first write; slot 0 initialized to `7`. |
| 3 | `if (count > SIZE_MAX / sizeof *p)` | `0x55a01040` | — | `[ 7 ]` | Proves `2 * 4` cannot wrap `size_t` BEFORE multiplying! |
| 4 | `int *tmp = realloc(p, count * sizeof *p);` | `0x55a01040` | `0x55a02080` | new: `[ 7, ? ]` | Copies preserved `7` into 8-byte block; slot 1 is uninitialized. |
| 5 | `if (!tmp) { free(p); return 1; }` | `0x55a01040` | `0x55a02080` | new: `[ 7, ? ]` | Had `tmp` been `NULL`, `p` would still be intact to `free(p)`! |
| 6 | `p = tmp; *(p + 1) = 11;` | `0x55a02080` | `0x55a02080` | `[ 7, 11 ]` | Commits new pointer and initializes newly grown slot 1 (`p[1]`). |
| 7 | `printf("%d %d\n", p[0], p[1]);` | `0x55a02080` | — | `[ 7, 11 ]` | Prints `7 11`. |
| 8 | `free(p); p = NULL;` | `NULL` | — | released | Returns heap block once and clears local pointer to prevent accidental reuse. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Ownership Transfer Across Functions (`make_pair`)
Notice how `make_pair` allocates 2 `int`s on the heap, initializes **every** byte before returning, and transfers ownership to `main`. Also note two C17 best practices:
1. Write **`malloc(2 * sizeof *p)`** instead of `malloc(2 * sizeof(int))` — if `p` ever changes from `int *` to `long *`, the allocation size updates automatically!
2. In C (unlike C++), `void *` converts implicitly to `int *` — you do **NOT** cast `malloc`'s return value (in fact, casting can hide a forgotten `#include <stdlib.h>`!).

```c
#include <stdio.h>
#include <stdlib.h>

/* Caller takes ownership of returned pointer and MUST call free() */
static int *make_pair(int first, int second) {
    int *p = malloc(2 * sizeof *p);
    if (!p) {
        return NULL;
    }
    p[0] = first;
    p[1] = second;
    return p;
}

int main(void) {
    int *pair = make_pair(5, 8);
    if (!pair) {
        return 1;
    }
    printf("sum=%d (%d + %d)\n", pair[0] + pair[1], pair[0], pair[1]);
    free(pair);
    pair = NULL;
    return 0;
}
// Output: sum=13 (5 + 8)
```

**Try This Experiment:** Why does `free(NULL)` succeed as a harmless no-op? Because the C standard explicitly guarantees `free(NULL)` does nothing — which makes `free(p); p = NULL;` and `goto cleanup;` blocks effortlessly safe!

#### Walkthrough 2 (Subtle Twist): Overflow-Safe `calloc` Zero-Initialization
`calloc(count, elem_size)` takes the count and element size as two separate arguments, checks multiplication overflow internally in modern standard libraries (though checking `count > SIZE_MAX / sizeof *p` yourself is still great defensive armor!), and **zeros every bit** of the returned storage.

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    size_t count = 4;
    int *scores = NULL;

    if (count == 0 || count > SIZE_MAX / sizeof *scores) {
        return 1;
    }
    scores = calloc(count, sizeof *scores);   /* All 4 ints start at 0! */
    if (!scores) {
        return 1;
    }
    scores[2] = 9;
    printf("%d %d %d %d\n", scores[0], scores[1], scores[2], scores[3]);

    free(scores);
    scores = NULL;
    return 0;
}
// Output: 0 0 9 0
```

**Try This Experiment:** Remember that `malloc` leaves heap memory **indeterminate** (reading before writing is Undefined Behavior!), whereas `calloc` zero-fills all bits. (Portable note: all-bits-zero guarantees `0` for integers; explicitly initialize pointer/floating fields if writing ultra-portable code.)

#### Walkthrough 3 (Production): Surviving `realloc` Relocation by Saving *Indices*, Not Interior Pointers
Suppose you hold a pointer `int *focus = &buf[1];` pointing *inside* a heap array, and then you grow `buf` with `realloc`. Even if `realloc` happens to extend `buf` in place, **C17 declares that the old allocation's lifetime has ended** — using `focus` afterward is **Undefined Behavior**!
**The Production Rule:** Never keep interior pointers across `realloc` — save the **integer index** (`size_t focus_idx = 1;`) and recompute `&buf[focus_idx]` *after* committing `tmp`!

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    size_t cap = 2;
    int *buf = malloc(cap * sizeof *buf);
    if (!buf) return 1;
    buf[0] = 10;
    buf[1] = 20;

    size_t focus_idx = 1;               /* Save INDEX, NOT `&buf[1]`! */
    size_t new_cap = 4;
    if (new_cap > SIZE_MAX / sizeof *buf) {
        free(buf);
        return 1;
    }
    int *tmp = realloc(buf, new_cap * sizeof *buf);
    if (!tmp) {
        free(buf);
        return 1;
    }
    buf = tmp;
    buf[2] = 30;
    buf[3] = 40;

    int *focus = &buf[focus_idx];       /* Recompute fresh valid pointer after realloc */
    printf("focus=%d last=%d\n", *focus, buf[3]);

    free(buf);
    buf = NULL;
    return 0;
}
// Output: focus=20 last=40
```

**Try This Experiment:** Notice how `buf[2]` and `buf[3]` are explicitly written before reading. `realloc` preserves `buf[0..1]` (`10, 20`) and leaves newly appended bytes uninitialized!

---

### 4. Side-by-Side Comparisons & Famous Traps

#### Stack vs Heap Memory

| Dimension | Stack (Automatic Duration) | Heap (Allocated Duration) |
| --- | --- | --- |
| Allocation speed | Instant (single CPU stack-pointer shift) | Slower (allocator searches free lists / OS) |
| Lifetime | Ends automatically at closing `}` of block | Lives across functions until explicit `free()` |
| Size limit | Small (typically 1–8 MB total!) | Large (gigabytes, limited by system RAM) |
| Size known at | Compile time (fixed arrays) | Runtime (`malloc(n * sizeof *p)`) |
| Failure mode | Stack overflow → instant crash (unrecoverable) | Returns `NULL` → recoverable error! |

#### The Heap Allocator Family (`<stdlib.h>`)

| Function | Initializes Bytes? | On Failure | Special Contract Rule |
| --- | --- | --- | --- |
| `malloc(bytes)` | **NO** (indeterminate!) | Returns `NULL` | Avoid `malloc(0)` — keep `NULL` + `len = 0` explicitly |
| `calloc(n, size)` | **YES** (all-bits-zero) | Returns `NULL` | Great for zeroed arrays/tables |
| `realloc(p, bytes)` | Preserves old; **new bytes indeterminate** | Returns `NULL`; **old `p` stays alive!** | Always store into `tmp`; never pass `bytes == 0` (implementation-defined in C17 — call `free(p)` instead!) |
| `free(p)` | N/A | N/A (`void`) | `free(NULL)` is a no-op; **only** pass exact base pointer from `malloc`/`calloc`/`realloc` (never stack or interior pointer!) |

> **Famous Trap + Official Fix #1: The Classic `p = realloc(p, bytes)` Leak**
>
> ```text
> p = realloc(p, huge_bytes);   /* BUG! If realloc fails and returns NULL, `p` is overwritten */
>                               /* with NULL — leaking the original allocation forever! */
> ```
> **Official Fix:** Always capture into a temporary pointer:
> ```text
> int *tmp = realloc(p, new_bytes);
> if (!tmp) { free(p); return 1; }
> p = tmp;
> ```

> **Famous Trap + Official Fix #2: Double-Free, Interior `free`, and Use-After-Free**
>
> ```text
> int *a = malloc(4 * sizeof *a);
> int *alias = a;
> free(a);
> a = NULL;
> free(alias);       /* UNDEFINED BEHAVIOR: DOUBLE-FREE! Setting a = NULL did NOT clear alias! */
> ```
> Also fatal: calling `free(a + 1)` (interior pointer!) or `free(&local_var)` (stack pointer!).
> **Official Fix:** Enforce **single ownership**: only the designated owner variable calls `free`, immediately sets itself to `NULL`, and all borrowers finish before `free` runs.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** A growing toy box tracks how many toys are inside (`len`) and how many fit (`cap`): when it fills up, check that doubling the box won't overflow your tape measure, rent the bigger box into a backup hand (`tmp`), and if the warehouse is full, keep your old box 100% intact.
>
> - **Simple Rule** → **Engineering Invariant**: Maintain `len <= cap` (`cap == 0` implies `data == NULL && len == 0`), guard `v->cap > SIZE_MAX / 2` and `new_cap > SIZE_MAX / sizeof *v->data` before `realloc` into `tmp`, and reset `data = NULL; len = cap = 0;` in `vec_free` for idempotency.
> - **What Breaks First** → **Real Failure Mode**: Overwriting `v->data = realloc(...)` leaks the old buffer on OOM, omitting multiplication overflow guards allocates a tiny wrapped buffer followed by heap-buffer-overflow, and skipping `v->data = NULL` turns a second `vec_free` into a double-free crash.

**Problem:** Build a clean, leak-free **dynamic integer vector** (`struct IntVec`) with `vec_init`, `vec_push`, and `vec_free` — the exact blueprint behind Python's `list`, Rust's `Vec<i32>`, and C++'s `std::vector<int>`!

#### Step 1: Define the Contract
- **State:** `struct IntVec { int *data; size_t len; size_t cap; };`
- **Invariant:**
  1. `len <= cap` ALWAYS holds.
  2. When `cap == 0`, `data == NULL` and `len == 0`.
  3. When `cap > 0`, `data` owns a valid heap allocation of `cap * sizeof(int)` bytes, and `data[0..len-1]` are all initialized.
  4. On `vec_push` failure (OOM or overflow), the vector remains **100% intact and valid** (strong exception-safety guarantee!).

#### Step 2: Edge-Case Interrogation
1. First push when `cap == 0`: `realloc(NULL, bytes)` behaves identically to `malloc(bytes)`! Choose initial capacity `4`.
2. Capacity doubling overflow: before computing `cap * 2`, check `if (v->cap > SIZE_MAX / 2)`! Then check `new_cap > SIZE_MAX / sizeof *v->data`!
3. `vec_free` called twice on the same vector: if `vec_free` resets `v->data = NULL; v->len = 0; v->cap = 0;`, a second `vec_free` becomes a 100% safe no-op!

#### Step 3: Plain-English Plan & Hand-Trace Table
1. `vec_init(v)`: zero all three fields (`NULL`, `0`, `0`).
2. `vec_push(v, x)`:
   - If `v->len == v->cap`, compute `new_cap = (v->cap == 0) ? 4 : v->cap * 2` with overflow guards, `realloc` into `tmp`, return `0` without corrupting `v` if `tmp == NULL`, else commit `v->data = tmp; v->cap = new_cap;`.
   - Store `v->data[v->len++] = x;` and return `1`.
3. `vec_free(v)`: `free(v->data);` and reset all fields to zero.

| Operation | `len` before | `cap` before | Action | `len` after | `cap` after |
| --- | --- | --- | --- | --- | --- |
| `vec_init` | — | — | `data=NULL, len=0, cap=0` | `0` | `0` |
| `push(10)` | `0` | `0` | `realloc(NULL, 4*4)` → `cap=4`, write `[0]=10` | `1` | `4` |
| `push(20..40)` | `1..3` | `4` | Direct O(1) writes into slots `1, 2, 3` | `4` | `4` |
| `push(50)` | `4` | `4` | `new_cap=8`, `tmp = realloc(data, 8*4)`, write `[4]=50` | `5` | `8` |
| `vec_free` | `5` | `8` | `free(data); data=NULL; len=0; cap=0;` | `0` | `0` |

#### Step 4: Annotated Clean Runnable C17 Code

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct IntVec {
    int *data;
    size_t len;
    size_t cap;
};

static void vec_init(struct IntVec *v) {
    v->data = NULL;
    v->len = 0;
    v->cap = 0;
}

static int vec_push(struct IntVec *v, int value) {
    if (!v) return 0;
    if (v->len == v->cap) {
        size_t new_cap = 0;
        if (v->cap == 0) {
            new_cap = 4;
        } else {
            if (v->cap > SIZE_MAX / 2) return 0;      /* Prevent cap * 2 wrap */
            new_cap = v->cap * 2;
        }
        if (new_cap > SIZE_MAX / sizeof *v->data) {
            return 0;                                 /* Prevent byte-size wrap */
        }
        int *tmp = realloc(v->data, new_cap * sizeof *v->data);
        if (!tmp) {
            return 0;                                 /* Original v->data stays intact! */
        }
        v->data = tmp;
        v->cap = new_cap;
    }
    v->data[v->len++] = value;
    return 1;
}

static void vec_free(struct IntVec *v) {
    if (!v) return;
    free(v->data);
    v->data = NULL;                                   /* Idempotent: safe if called twice */
    v->len = 0;
    v->cap = 0;
}

int main(void) {
    struct IntVec v;
    vec_init(&v);
    for (int i = 1; i <= 5; ++i) {
        if (!vec_push(&v, i * 10)) {
            vec_free(&v);
            return 1;
        }
    }
    printf("len=%zu cap=%zu first=%d last=%d\n",
           v.len, v.cap, v.data[0], v.data[v.len - 1]);
    vec_free(&v);
    vec_free(&v);                                     /* Proven safe idempotent cleanup */
    return 0;
}
// Output: len=5 cap=8 first=10 last=50
```

#### Step 5: Scientific Debugging Habit
NEVER ship heap code without running it under `-fsanitize=address,undefined`! ASan immediately catches **memory leaks**, **heap-buffer-overflow**, **use-after-free**, and **double-free** with full call stacks pointing to both the allocation line and the bug line.

---

### 6. Build-It-Yourself Mini-Project Lab

**Project: Overflow-Safe Heap Buffer Doubler**
Allocate a 1-integer buffer on the heap, double it safely using `SIZE_MAX / sizeof *p` and a temporary `realloc` pointer, initialize the newly added slot, and release ownership cleanly.

**Starter Blueprint** (already loaded in the editor):
```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int *p = malloc(sizeof *p);
    if (!p) {
        return 1;
    }
    p[0] = 7;

    size_t count = 2;
    if (count > SIZE_MAX / sizeof *p) {
        free(p);
        return 1;
    }
    int *tmp = realloc(p, count * sizeof *p);
    if (!tmp) {
        free(p);
        return 1;
    }
    p = tmp;
    *(p + 1) = 11;

    printf("%d %d\n", p[0], p[1]);
    free(p);
    p = NULL;
    return 0;
}
// Output: 7 11
```

- **Level 1 · Core:** Run the starter (`7 11`). Change `p[0] = 21;` and verify `realloc` preserves `21` across growth (`21 11`).
- **Level 2 · Edge-Case Armor:** Grow the buffer a *second* time from `2` to `4` ints, initialize `p[2] = 13` and `p[3] = 17`, and ensure that if the second `realloc` fails, `free(p)` still releases the 2-element block before returning `1`.
- **Level 3 · Senior Engineer Upgrade:** Extend `struct IntVec` from Section 5 with a `vec_pop(struct IntVec *v, int *out)` function that removes and returns the last element via out-pointer (returning `0` cleanly when `v->len == 0`), and verify zero leaks with `-fsanitize=address,undefined`!

**Repair exercise**

Fix the pointer expression so you initialize the newly added second element (`p[1]`) to `11` without producing an invalid lvalue or altering `p[0]`.

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int *p = malloc(sizeof *p);
    if (!p) {
        return 1;
    }
    p[0] = 7;

    size_t count = 2;
    if (count > SIZE_MAX / sizeof *p) {
        free(p);
        return 1;
    }
    int *tmp = realloc(p, count * sizeof *p);
    if (!tmp) {
        free(p);
        return 1;
    }
    p = tmp;
    *p + 1 = 11;

    printf("%d %d\n", p[0], p[1]);
    free(p);
    p = NULL;
    return 0;
}
```

**Target stdout**

```text
7 11
```

**Verify the repair**

```sh
gcc -std=c17 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined lab.c -o lab
./lab
```

**Hint & Reasoning:** Unary `*` binds tighter than binary `+`, so `*p + 1` reads `p[0]` (`7`), adds `1` to get a temporary value `8`, and tries to assign `11` to `8` (a compile error: `lvalue required`). Parenthesizing `*(p + 1) = 11` (or writing `p[1] = 11`) advances to the second slot first and stores `11` cleanly.
'''

    ch09 = {
        "id": "c-09-heap-ownership",
        "order": 49,
        "language": "c",
        "module": 9,
        "phase": 1,
        "phase_title": "Phase 1 · Pointers, Memory & Data Layout",
        "day": 2,
        "sprint_minutes": 45,
        "title": "Stack and heap lifetimes, realloc and ownership",
        "summary": "Distinguish stack vs heap lifetimes, guard size arithmetic against overflow, grow buffers safely with temporary realloc pointers, and enforce single ownership.",
        "body_md": ch09_body,
        "builtins": [
            {"name": "malloc", "signature": "int *p = malloc(n * sizeof *p);", "summary": "Allocates uninitialized heap storage; returns NULL on failure; use sizeof *p idiom."},
            {"name": "calloc", "signature": "int *p = calloc(n, sizeof *p);", "summary": "Allocates heap storage for n elements with all bits zero-initialized."},
            {"name": "realloc", "signature": "int *tmp = realloc(p, new_bytes);", "summary": "Resizes a heap allocation; always assign to a temporary so failure never leaks p."},
            {"name": "free", "signature": "free(p); p = NULL;", "summary": "Releases a live heap allocation exactly once; free(NULL) is a guaranteed no-op."},
            {"name": "SIZE_MAX guard", "signature": "count > SIZE_MAX / sizeof *p", "summary": "Checks representability before multiplying count * sizeof *p to prevent wraparound."},
            {"name": "ownership", "signature": "/* caller owns result */", "summary": "Design discipline guaranteeing exactly one path frees every heap allocation."},
        ],
        "starter": ch09_starter,
        "syntax_drill": {
            "prompt": "Initialize the newly added second element to 11 without changing the preserved first element.",
            "broken_code": ch09_broken,
            "expected_stdout": "7 11\n",
        },
        "quiz": [
            {
                "id": "c-m09-q1",
                "kind": "concept",
                "question": "When a factory function make_pair() returns a pointer allocated with malloc, who is responsible for calling free()?",
                "options": ["The compiler automatically", "The caller that receives the pointer", "make_pair() before returning", "The operating system mid-function"],
                "answer": 1,
                "explanation": "make_pair() transfers heap ownership to its caller, which must call free() once it finishes using the memory.",
            },
            {
                "id": "c-m09-q2",
                "kind": "concept",
                "question": "Which standard library call explicitly accepts a NULL pointer safely as a no-op?",
                "options": ["strlen(NULL)", "puts(NULL)", "free(NULL)", "memcpy(NULL, NULL, 4)"],
                "answer": 2,
                "explanation": "The C standard explicitly specifies that free(NULL) performs no action and is completely safe.",
            },
            {
                "id": "c-m09-q3",
                "kind": "concept",
                "question": "If realloc(p, new_bytes) fails for a positive size and returns NULL, what happens to the original block p?",
                "options": ["It is automatically freed", "It remains intact and live, so the caller still owns it", "Its contents are zeroed out", "Both old and new blocks exist"],
                "answer": 1,
                "explanation": "On failure, realloc leaves the original allocation untouched — which is why you must save the return value in a temporary variable.",
            },
            {
                "id": "c-m09-q4",
                "kind": "concept",
                "question": "Which check safely prevents count * elem_size from wrapping around size_t (for elem_size > 0)?",
                "options": ["count > 0", "elem_size > 1", "count <= SIZE_MAX / elem_size", "count * elem_size >= 0"],
                "answer": 2,
                "explanation": "Dividing SIZE_MAX by elem_size checks representability BEFORE multiplication can wrap around.",
            },
            {
                "id": "c-m09-q5",
                "kind": "concept",
                "question": "After growing p from 1 int to 2 ints via realloc, why does *p + 1 = 11 fail to compile while *(p + 1) = 11 succeeds?",
                "options": ["*p + 1 computes an rvalue (p[0] + 1), whereas *(p + 1) designates the writable second slot p[1]", "realloc cannot grow ints", "p + 1 is out of bounds", "+ binds tighter than *"],
                "answer": 0,
                "explanation": "Unary * has higher precedence than +, so *p + 1 evaluates a temporary number rather than a modifiable memory slot.",
            },
        ],
    }

    # ════════════════════════════════════════════════════════════════════════
    # CHAPTER 10: typedef, enum, storage classes and linkage
    # ════════════════════════════════════════════════════════════════════════
    ch10_starter = r'''#include <stdio.h>

extern int visits;
int visits = 0;
static int step = 1;

static int advance(void) {
    visits += step;
    return visits;
}

int main(void) {
    int first = advance();
    int second = advance();
    printf("%d %d %d\n", first, second, visits);
    return 0;
}
'''

    ch10_broken = r'''#include <stdio.h>

extern int visits;
int visits = 0;
static int step = 1;

static int advance(void) {
    visits = step;
    return visits;
}

int main(void) {
    int first = advance();
    int second = advance();
    printf("%d %d %d\n", first, second, visits);
    return 0;
}
'''

    ch10_body = r'''### 1. The Big Picture & Mental Model (From Zero)

Congratulations on reaching Chapter 10 — the capstone of Phase 1! Until now, every program lived inside one single `.c` file. Real C programs — the Linux kernel, SQLite, Redis, Git — span **dozens or thousands of `.c` and `.h` files**. To organize multi-file systems without name collisions or mystery state bugs, C gives you four clean tools: **`typedef`**, **`enum`**, **storage classes** (`auto`, `static`, `extern`, `_Thread_local`), and **header/linkage discipline**.

Whenever you read any C declaration, always separate **three completely different questions**:
1. **Scope:** *"In which lines of source code is this name visible?"* (block scope vs file scope)
2. **Storage Duration:** *"How long do its RAM mailboxes stay alive?"* (automatic on the stack vs static for the entire program vs thread-local)
3. **Linkage:** *"If two `.c` files mention the same name, are they talking about the SAME variable/function in memory, or two totally separate private ones?"* (none vs internal vs external)

Let's anchor every piece in four everyday mental models.

#### Mental Model A: `typedef` Is a Clean Nickname Sticker (Especially for Structs & Function Pointers!)
`typedef` does **NOT** allocate any RAM or invent a brand-new incompatible type — it simply gives an existing type a readable nickname!
- Instead of typing `struct Packet` or `enum State` everywhere, `typedef enum State { IDLE, BUSY = 4, DONE } State;` lets you write `State current = DONE;`.
- **Even better — Function Pointer Aliases!** In C, functions live in RAM too (in `.text`), so you can store the **address of a function** in a pointer and pass it as a callback! Raw function-pointer syntax like `int (*op)(int, int)` looks scary; wrapping it in `typedef int (*StepOp)(int);` turns it into a clean, readable type name `StepOp`!

#### Mental Model B: `enum` Is a Labeled Selector Dial
Instead of sprinkling mystery magic numbers (`0`, `4`, `5`) across your code, an **`enum`** gives integer constants self-documenting names. In C17, enumerators have type `int`; the first defaults to `0`, and any omitted value automatically increments the preceding one by `1` (`IDLE = 0`, `BUSY = 4`, `DONE = 5`).

#### Mental Model C: Multi-Department Company (`.h` Directory vs `.c` Private Workshop)
Imagine a company with multiple workshops (`counter.c`, `main.c`):
- **Header file (`counter.h`)** is the **public reception directory** handed out via `#include "counter.h"`. It contains ONLY **declarations** (promises), **never** storage definitions:
  - `#ifndef COUNTER_H` / `#define COUNTER_H` / `#endif` **include guards** so if two headers both include `counter.h`, the preprocessor skips the duplicate copy!
  - `typedef` aliases, `enum` constants, function prototypes (`int advance(void);`), and `extern int visits;` (*"A shared variable named `visits` exists in ONE `.c` file somewhere — trust the linker!"*).
- **Source file (`counter.c`)** is the **private workshop** (one **translation unit** = `.c` file + all `#include`d headers):
  - `int visits = 0;` creates the ONE public object (**external linkage** — visible across `.c` files).
  - `static int step = 1;` and `static void helper(void)` lock `step` and `helper` **inside `counter.c` only** (**internal linkage**) — other `.c` files can't touch them and can even reuse the name `step` without colliding!

#### Mental Model D: `static` Inside a Function vs `static` at File Scope
Yes, C notoriously reuses the keyword **`static`** for two related jobs — keep them crystal clear:
- **Inside a function (`static int total;`):** Scope is still *local* to that function (no linkage), **BUT** its storage moves off the disposable stack into permanent `.bss`/`.data` memory! It is zero-initialized once before `main()` starts and **remembers its value across calls**! (Contrast with `auto int local = 0;`, which is wiped and recreated on every call!)
- **At file scope (`static int step = 1;`):** Storage was *already* static — here `static` restricts **linkage** to *internal* (private to this one `.c` file).

---

### 2. Under the Hood: Bytes, Addresses & Hardware Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Inside a function, an ordinary `auto` variable is a sticky note tossed out after every call, whereas a `static` local is a permanent chalkboard bolted to the wall (`.bss`) that starts at `0` once and remembers its score forever. Across multiple `.c` workshops, the linker wires every public `extern` wire (`[U]`) to the one shared outlet (`[D]`), while file-scope `static` tools (`[d]`) stay locked inside their own room.
>
> - **Disposable sticky note vs wall-bolted chalkboard** → **`auto` stack frame vs `.bss` `static` local**: `auto int local = 0` resets on every call frame, whereas `static int total` lives at one fixed `.bss` address zero-initialized once before `main()`.
> - **Wiring a request plug to the one public outlet across `.o` files** → **`external linkage` (`[D]` / `[U]` linker symbols)**: `extern int visits;` in `main.o` (`[U]`) resolves to the single definition `int visits = 0;` in `counter.o` (`[D]`).
> - **Tools locked inside one private workshop** → **`internal linkage` (file-scope `static`)**: `static int step = 1;` (`[d]`) is hidden from the linker's global symbol table so other `.c` files cannot access or collide with it.

Look at how the compiler and linker map `auto` locals, `static` locals, `static` file-scope privates, and `extern` globals into exact memory segments and object-file symbol tables:

```text
DIAGRAM 1: Memory Segments for auto vs static Local Variables

  static void sample(void) {
      auto int local = 0;      // STACK: fresh copy created on EVERY call!
      static int total;        // .BSS:  ONE permanent slot, zero-initialized at startup!
      ++local; ++total;
  }

  CALL #1:
    STACK frame (temporary): [ local: 0 -> 1 ]  (destroyed on return!)
    .BSS  0x404020 (fixed):  [ total: 0 -> 1 ]  (SURVIVES return!)

  CALL #2:
    STACK frame (brand new): [ local: 0 -> 1 ]  (restarted at 0!)
    .BSS  0x404020 (fixed):  [ total: 1 -> 2 ]  (remembers 1 -> becomes 2!)

  Output: 1/1 1/2

DIAGRAM 2: Multi-File Header & Linker Symbol Resolution

  +------------------------------------------------------+
  | counter.h  (wrapped in #ifndef COUNTER_H ... #endif) |
  |   extern int visits;       // Declaration ONLY       |
  |   int advance(void);       // Prototype ONLY         |
  +------------------------------------------------------+
             |                               |
             | #include                      | #include
             v                               v
  +------------------------+      +------------------------+
  | counter.c -> counter.o |      | main.c -> main.o       |
  |  [D] visits = 0 (ext)  |      |  [U] visits (needs!)   |
  |  [d] step   = 1 (int!) |      |  [U] advance (needs!)  |
  |  [T] advance()  (ext)  |      |  [T] main()            |
  +------------------------+      +------------------------+
             \                               /
              \--------- LINKER ------------/
                            |
                            v
  Executable: main.o's [U] visits  --> bound to counter.o's [D] visits (ONE address!)
              counter.o's [d] step --> stays private; invisible to main.o!
```

#### Line-by-Line Hand-Trace Table (Public Counter + Private Step Starter)

| Step | Line | Segment / Storage | `visits` | `step` | `first` / `second` | Why |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Program startup (before `main`) | `.data` (static duration) | `0` | `1` | — | File-scope objects initialize once before `main()` begins. |
| 2 | `extern int visits; int visits = 0;` | External linkage | `0` | `1` | — | `extern` declares; `int visits = 0;` supplies the ONE definition. |
| 3 | `int first = advance();` | Stack + `.data` | `0 -> 1` | `1` | `first = 1` | `advance()` adds private `step` (`1`) to `visits` and returns `1`. |
| 4 | `int second = advance();` | Stack + `.data` | `1 -> 2` | `1` | `second = 2` | `visits` persisted across calls; `1 + 1 = 2`. |
| 5 | `printf("%d %d %d\n", first, second, visits);` | stdout: `1 2 2` | `2` | `1` | `1`, `2` | Calls ran in separate statements so evaluation order is 100% deterministic! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): `typedef`, `enum`, and Function-Pointer Type Aliases
Look how clean `typedef` makes both an `enum State` and a **function pointer** `StepFn`! Notice also that in C, `struct`/`enum` tag names live in their own separate namespace from ordinary identifiers, which is why `typedef enum State { ... } State;` works cleanly.

```c
#include <stdio.h>

typedef enum State {
    IDLE,           /* defaults to 0 */
    BUSY = 4,       /* explicit value 4 */
    DONE            /* automatically follows BUSY -> 5 */
} State;

typedef int (*StepFn)(int);     /* Clean alias: pointer to `int fn(int)` */

static int add_one(int x) { return x + 1; }
static int double_val(int x) { return x * 2; }

static int apply_twice(StepFn fn, int x) {
    return fn(fn(x));
}

int main(void) {
    State current = DONE;
    int a = apply_twice(add_one, 10);
    int b = apply_twice(double_val, 3);
    printf("states=%d,%d,%d applied=%d,%d\n",
           IDLE, BUSY, (int)current, a, b);
    return 0;
}
// Output: states=0,4,5 applied=12,12
```

**Try This Experiment:** Pass `add_one` into `apply_twice` with `&add_one` instead of `add_one`. In C, a function name automatically converts to a pointer to that function, so both `add_one` and `&add_one` work identically!

#### Walkthrough 2 (Subtle Twist): `auto` Local vs `static` Local Across Calls
Watch closely: `auto` in C17 is **NOT** C++ type inference — you MUST still write the type (`auto int local = 0;`), and it simply states the default automatic stack duration. Meanwhile, `static int total;` omits an initializer and is **guaranteed zero-initialized** at startup (unlike an uninitialized stack local, whose value is indeterminate UB!).

```c
#include <stdio.h>

static void sample(void) {
    auto int local = 0;         /* Automatic: reset to 0 on every call */
    static int total;           /* Static: zero-initialized ONCE before main() */
    ++local;
    ++total;
    printf("%d/%d", local, total);
}

int main(void) {
    sample();
    putchar(' ');
    sample();
    putchar(' ');
    sample();
    putchar('\n');
    return 0;
}
// Output: 1/1 1/2 1/3
```

**Try This Experiment:** Notice how `static int total;` only has **one** shared instance in `.bss`. If two threads called `sample()` concurrently without synchronization, `++total` would be a data race — which is why C17 also provides `_Thread_local` (giving every thread its own independent static-duration copy!).

#### Walkthrough 3 (Production): Header-Guard & Encapsulated Module Design (Single-File Simulation)
Here is the exact blueprint for splitting a C library into `counter.h` (public interface) and `counter.c` (encapsulated implementation) while keeping internal state hidden with `static`:

```c
#include <stdio.h>

/* ====== Simulated counter.h (Public Header Contract) ====== */
#ifndef COUNTER_H
#define COUNTER_H

typedef enum CounterMode { MODE_LINEAR = 1, MODE_BOOST = 5 } CounterMode;
typedef int (*TransformFn)(int current, int step);

extern int g_public_ticks;      /* Declaration ONLY: refers to one definition below */
void counter_set_mode(CounterMode m);
int  counter_step(TransformFn hook);

#endif /* COUNTER_H */

/* ====== Simulated counter.c (Private Implementation) ====== */
int g_public_ticks = 0;         /* The ONE external definition */
static int s_stride = MODE_LINEAR;  /* Internal linkage: hidden from other .c files */

static int default_add(int current, int step) {
    return current + step;
}

void counter_set_mode(CounterMode m) {
    s_stride = (int)m;
}

int counter_step(TransformFn hook) {
    TransformFn fn = hook ? hook : default_add;
    g_public_ticks = fn(g_public_ticks, s_stride);
    return g_public_ticks;
}

/* ====== Simulated main.c (Caller) ====== */
static int capped_add(int current, int step) {
    int next = current + step;
    return next > 10 ? 10 : next;
}

int main(void) {
    int a = counter_step(NULL);             /* 0 + 1 = 1 */
    counter_set_mode(MODE_BOOST);
    int b = counter_step(capped_add);       /* 1 + 5 = 6 */
    int c = counter_step(capped_add);       /* min(6 + 5, 10) = 10 */
    printf("ticks=%d,%d,%d global=%d\n", a, b, c, g_public_ticks);
    return 0;
}
// Output: ticks=1,6,10 global=10
```

**Try This Experiment:** Why did `main()` capture `a`, `b`, and `c` in three separate statements instead of writing `printf("%d,%d,%d", counter_step(NULL), counter_step(NULL), counter_step(NULL));`? Because C does **not** guarantee left-to-right evaluation order for function arguments — separate statements guarantee `a`, then `b`, then `c`!

---

### 4. Side-by-Side Comparisons & Famous Traps

#### The 3-Axis Declaration Matrix (Scope × Storage Duration × Linkage)

| Declaration & Location | Scope (Visibility) | Storage Duration (Lifetime) | Linkage (Cross-File Identity) | Default Init |
| --- | --- | --- | --- | --- |
| `int x = 0;` inside a function (`auto`) | Block | Automatic (stack frame) | None | **Indeterminate (garbage!)** |
| `static int x;` inside a function | Block | Static (entire program) | None | Zero (`0` / `NULL`) |
| `static int x;` at file scope | File (this `.c` only) | Static (entire program) | **Internal** (private to `.c`) | Zero (`0` / `NULL`) |
| `int x = 0;` at file scope | File (and via `extern`) | Static (entire program) | **External** (shared across `.c`) | Zero (`0` / `NULL`) |
| `extern int x;` (no initializer) | Block or File | Static (defined elsewhere) | External (refers to definition) | N/A (declaration only) |
| `_Thread_local int x;` at file scope | File | Thread (per-thread copy) | External (or Internal w/ `static`) | Zero per thread |

#### `typedef` vs `#define` for Type Aliases

| Feature | `typedef int *IntPtr;` | `#define INT_PTR int *` |
| --- | --- | --- |
| Handled by | Compiler (true type alias) | Preprocessor (blind text search-and-replace!) |
| `IntPtr a, b;` vs `INT_PTR a, b;` | **BOTH** `a` and `b` are `int *`! | Expands to `int * a, b;` → **`b` is a plain `int`!** |
| Works for function pointers? | **YES!** (`typedef int (*Fn)(int);`) | Clumsy / breaks immediately |
| Scope | Follows normal C block/file scope | Global until `#undef` |

> **Famous Trap + Official Fix #1: Putting Definitions or `static` Counters Inside a Shared `.h` Header**
>
> ```text
> /* Inside shared.h — BOTH of these are bugs! */
> int shared_count = 0;        /* BUG 1: Included by 2 .c files -> LINKER ERROR (multiple definition)! */
> static int secret_count = 0; /* BUG 2: Compiles silently, BUT each .c file gets its OWN separate copy! */
> ```
> **Why:** Every `.c` file that `#include`s `shared.h` pastes the header text directly into itself before compiling. A file-scope `static` counter in a header silently clones an independent counter into every `.c` file — `a.c` increments its copy while `b.c` reads `0` forever!
>
> **Official Fix:** Put ONLY **`extern int shared_count;`** inside `shared.h` (wrapped in `#ifndef` include guards), and put the ONE definition **`int shared_count = 0;`** inside `shared.c`! (Better yet, hide state as `static` inside `shared.c` and expose clean getter/setter functions in `shared.h`!)

> **Famous Trap + Official Fix #2: Calling Stateful Functions Inside One `printf` Argument List**
>
> ```text
> printf("%d %d\n", advance(), advance());   /* UNSPECIFIED ORDER! May print "1 2" OR "2 1"! */
> ```
> **Official Fix:** Call stateful functions in **separate statements** (`int first = advance(); int second = advance();`) before printing.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** A vault door keeps its lock status hidden inside a private box (`static DoorState s_state`) so nobody can pry it open directly—you have to press the official panel (`door_dispatch`), which refuses impossible jumps like opening a locked door or locking an open door and only rings the bell if a listener is plugged in.
>
> - **Simple Rule** → **Engineering Invariant**: Encapsulate `static DoorState s_state` with internal linkage, allow only legal `(prev, ev) -> next` transitions inside `door_dispatch`, and guard `if (listener != NULL)` before invoking the `DoorListener` callback.
> - **What Breaks First** → **Real Failure Mode**: Exposing mutable global state lets callers corrupt the FSM into invalid states (skipping unlock/close checks), while invoking a `NULL` function-pointer callback triggers an immediate jump-to-zero `SIGSEGV`.

**Problem:** Design an encapsulated **finite-state machine (FSM) door controller** using `typedef enum` for states, a `typedef` callback function pointer for state-change notifications, file-scope `static` private state (zero global leakage), and clean public transition functions that reject illegal transitions deterministically.

#### Step 1: Define the Contract
- **States:** `typedef enum DoorState { DOOR_LOCKED = 0, DOOR_CLOSED = 1, DOOR_OPEN = 2 } DoorState;`
- **Events:** `typedef enum DoorEvent { EV_UNLOCK, EV_OPEN, EV_CLOSE, EV_LOCK } DoorEvent;`
- **Hook:** `typedef void (*DoorListener)(DoorState from, DoorState to);`
- **Invariant:** You can NEVER jump directly from `DOOR_LOCKED` to `DOOR_OPEN` (must unlock first!) and NEVER lock an open door (must close first!). All state changes pass through `door_dispatch()` so the private `s_state` variable can never enter an illegal state.

#### Step 2: Edge-Case Interrogation
1. `listener == NULL` → legal ("no observer attached"); check `if (listener != NULL)` before calling!
2. Illegal transition (`DOOR_LOCKED` + `EV_OPEN`) → return `0`, keep `s_state` unchanged, do NOT fire the listener!
3. Unknown enum integer (e.g. `(DoorEvent)99`) → `default:` returns `0` cleanly.

#### Step 3: Plain-English Plan & Hand-Trace Table
1. Keep `static DoorState s_state = DOOR_LOCKED;` private to the module.
2. Inside `door_dispatch(ev, listener)`, compute `next` via nested `switch` on `(s_state, ev)` — returning `0` on any forbidden move.
3. Update `s_state = next;`, invoke `listener(prev, next)` if non-NULL, and return `1`.

| Step | Current State | Event | Allowed? | New State | Listener Called? |
| --- | --- | --- | --- | --- | --- |
| 1 | `DOOR_LOCKED` | `EV_OPEN` | **No** (locked!) | `DOOR_LOCKED` | No |
| 2 | `DOOR_LOCKED` | `EV_UNLOCK` | Yes | `DOOR_CLOSED` | Yes (`0 -> 1`) |
| 3 | `DOOR_CLOSED` | `EV_OPEN` | Yes | `DOOR_OPEN` | Yes (`1 -> 2`) |
| 4 | `DOOR_OPEN` | `EV_LOCK` | **No** (open!) | `DOOR_OPEN` | No |
| 5 | `DOOR_OPEN` | `EV_CLOSE` | Yes | `DOOR_CLOSED` | Yes (`2 -> 1`) |

#### Step 4: Annotated Clean Runnable C17 Code

```c
#include <stdio.h>

typedef enum DoorState {
    DOOR_LOCKED = 0,
    DOOR_CLOSED = 1,
    DOOR_OPEN   = 2
} DoorState;

typedef enum DoorEvent {
    EV_UNLOCK,
    EV_OPEN,
    EV_CLOSE,
    EV_LOCK
} DoorEvent;

typedef void (*DoorListener)(DoorState from, DoorState to);

static DoorState s_state = DOOR_LOCKED;     /* Encapsulated module state */

static const char *state_name(DoorState s) {
    switch (s) {
    case DOOR_LOCKED: return "LOCKED";
    case DOOR_CLOSED: return "CLOSED";
    case DOOR_OPEN:   return "OPEN";
    default:          return "UNKNOWN";
    }
}

static int door_dispatch(DoorEvent ev, DoorListener listener) {
    DoorState prev = s_state;
    DoorState next = prev;

    if (prev == DOOR_LOCKED && ev == EV_UNLOCK)      next = DOOR_CLOSED;
    else if (prev == DOOR_CLOSED && ev == EV_OPEN)   next = DOOR_OPEN;
    else if (prev == DOOR_CLOSED && ev == EV_LOCK)   next = DOOR_LOCKED;
    else if (prev == DOOR_OPEN && ev == EV_CLOSE)    next = DOOR_CLOSED;
    else return 0;                                   /* Reject illegal transition */

    s_state = next;
    if (listener != NULL) {
        listener(prev, next);                        /* Safe callback invocation */
    }
    return 1;
}

static void audit_log(DoorState from, DoorState to) {
    printf("transition: %s -> %s\n", state_name(from), state_name(to));
}

int main(void) {
    int ok1 = door_dispatch(EV_OPEN, audit_log);     /* Blocked while locked */
    int ok2 = door_dispatch(EV_UNLOCK, audit_log);   /* LOCKED -> CLOSED */
    int ok3 = door_dispatch(EV_OPEN, audit_log);     /* CLOSED -> OPEN */
    int ok4 = door_dispatch(EV_LOCK, audit_log);     /* Blocked while open */
    int ok5 = door_dispatch(EV_CLOSE, audit_log);    /* OPEN -> CLOSED */
    printf("results=%d,%d,%d,%d,%d final=%s\n",
           ok1, ok2, ok3, ok4, ok5, state_name(s_state));
    return 0;
}
// Output:
// transition: LOCKED -> CLOSED
// transition: CLOSED -> OPEN
// transition: OPEN -> CLOSED
// results=0,1,1,0,1 final=CLOSED
```

#### Step 5: Scientific Debugging Habit
When splitting a project across multiple `.c` files, compile with `-Wall -Wextra -Wmissing-prototypes -Wstrict-prototypes`. If you ever get a linker error `"undefined reference to visits"`, check that your `extern int visits;` header declaration has a matching non-`static` definition `int visits = 0;` in a `.c` file passed to `gcc`!

---

### 6. Build-It-Yourself Mini-Project Lab

**Project: Public Counter with Private Step Engine**
Model a public counter (`extern int visits; int visits = 0;`) paired with a file-private step (`static int step = 1;`) and an internal helper `static int advance(void)` so every call accumulates into the same persistent object.

**Starter Blueprint** (already loaded in the editor):
```c
#include <stdio.h>

extern int visits;
int visits = 0;
static int step = 1;

static int advance(void) {
    visits += step;
    return visits;
}

int main(void) {
    int first = advance();
    int second = advance();
    printf("%d %d %d\n", first, second, visits);
    return 0;
}
// Output: 1 2 2
```

- **Level 1 · Core:** Run the starter (`1 2 2`). Change `static int step = 2;` and predict the output (`2 4 4`). Next, move `static int step = 1;` *inside* `advance()` and verify that `main` can no longer see `step` while the output remains `1 2 2`.
- **Level 2 · Edge-Case Armor:** Add a `typedef enum StepSize { STEP_NORMAL = 1, STEP_FAST = 3 } StepSize;` and a `static void set_step(StepSize s)` setter that validates `s > 0` before updating `step`.
- **Level 3 · Senior Engineer Upgrade:** Add a `typedef int (*StepPolicy)(int cur, int s);` function-pointer alias and update `advance(StepPolicy policy)` so callers can plug in either additive growth (`cur + s`) or doubling growth (`cur == 0 ? s : cur * 2`)!

**Repair exercise**

Accumulate each step into the existing persistent `visits` counter (`visits += step`) instead of resetting `visits` to `step` on every call.

```c
#include <stdio.h>

extern int visits;
int visits = 0;
static int step = 1;

static int advance(void) {
    visits = step;
    return visits;
}

int main(void) {
    int first = advance();
    int second = advance();
    printf("%d %d %d\n", first, second, visits);
    return 0;
}
```

**Target stdout**

```text
1 2 2
```

**Verify the repair**

```sh
gcc -std=c17 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined lab.c -o lab
./lab
```

**Hint & Reasoning:** `visits = step` overwrites `visits` with `1` on every call, printing `1 1 1`. Changing `visits = step` to `visits += step` reads the persistent value stored in `visits` and adds `step`, producing `1 2 2`.
'''

    ch10 = {
        "id": "c-10-enums-typedefs-storage",
        "order": 50,
        "language": "c",
        "module": 10,
        "phase": 1,
        "phase_title": "Phase 1 · Pointers, Memory & Data Layout",
        "day": 2,
        "sprint_minutes": 45,
        "title": "typedef, enum, storage classes and linkage",
        "summary": "Name states with enum, simplify structs and function pointers with typedef, and master scope, storage duration, linkage, and header/source separation.",
        "body_md": ch10_body,
        "builtins": [
            {"name": "typedef", "signature": "typedef int (*StepFn)(int);", "summary": "Creates a compiler-checked alias for an existing type, struct, enum, or function pointer."},
            {"name": "enum", "signature": "enum State { IDLE, BUSY = 4, DONE };", "summary": "Defines named int constants; omitted values increment the preceding constant by 1."},
            {"name": "auto", "signature": "auto int local = 0;", "summary": "Explicit automatic (stack) storage duration inside a block; still requires a type in C17."},
            {"name": "static (local)", "signature": "static int total;", "summary": "Block-scoped variable with static duration; zero-initialized once and persists across calls."},
            {"name": "static (file)", "signature": "static int step = 1;", "summary": "File-scope variable or function restricted to internal linkage (private to one .c file)."},
            {"name": "extern", "signature": "extern int visits;", "summary": "Declares an external-linkage object defined once in a source file; ideal for .h headers."},
            {"name": "_Thread_local", "signature": "_Thread_local int tid;", "summary": "Gives every thread its own independent static-duration copy of a variable."},
        ],
        "starter": ch10_starter,
        "syntax_drill": {
            "prompt": "Accumulate each step into the existing persistent counter instead of resetting it.",
            "broken_code": ch10_broken,
            "expected_stdout": "1 2 2\n",
        },
        "quiz": [
            {
                "id": "c-m10-q1",
                "kind": "concept",
                "question": "Does a typedef declaration allocate any memory or create a runtime object?",
                "options": ["Once per function call", "Once at program startup", "No — it only introduces an alias for an existing type", "Only when used with struct"],
                "answer": 2,
                "explanation": "typedef creates a compile-time type alias and reserves zero bytes of storage.",
            },
            {
                "id": "c-m10-q2",
                "kind": "concept",
                "question": "In enum State { IDLE, BUSY = 4, DONE };, what integer value does DONE receive?",
                "options": ["0", "4", "5", "2"],
                "answer": 2,
                "explanation": "An enumerator without an explicit value automatically gets the previous enumerator's value plus 1 (4 + 1 = 5).",
            },
            {
                "id": "c-m10-q3",
                "kind": "concept",
                "question": "Which local variable declaration inside a function retains its value across multiple calls?",
                "options": ["auto int total;", "int total = 0;", "static int total;", "extern int total = 0;"],
                "answer": 2,
                "explanation": "A block-scope static variable has static storage duration: zero-initialized once before main() and preserved across calls.",
            },
            {
                "id": "c-m10-q4",
                "kind": "concept",
                "question": "What linkage does a file-scope static function (static int advance(void)) have?",
                "options": ["Internal linkage (visible only within that single translation unit)", "External linkage (callable from all .c files)", "No linkage", "Dynamic linkage"],
                "answer": 0,
                "explanation": "At file scope, static gives a function or variable internal linkage, hiding it from other translation units.",
            },
            {
                "id": "c-m10-q5",
                "kind": "concept",
                "question": "In the starter, why does visits += step print 1 2 2 across two calls whereas visits = step prints 1 1 1?",
                "options": ["visits is recreated every call", "visits has static storage duration, so += reads its preserved previous total and adds step", "step doubles automatically", "extern resets visits to 0"],
                "answer": 1,
                "explanation": "The file-scope visits object persists across calls; compound assignment += accumulates into its previous value.",
            },
        ],
    }

    return [ch09, ch10]
