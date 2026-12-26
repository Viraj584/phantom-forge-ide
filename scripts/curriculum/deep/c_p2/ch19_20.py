"""Deep C17 Curriculum: Chapter 19 (Custom Allocators) and Chapter 20 (Zero-Copy Command Dispatcher Capstone)."""

CH19_STARTER = r"""#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stddef.h>

typedef struct {
    unsigned char *base;
    size_t cap, off;
} Arena;

static void *take(Arena *a, size_t n, size_t align) {
    if (!n || !align || align > _Alignof(max_align_t)) return NULL;
    size_t mask = align - 1;
    if ((align & mask) || a->off > SIZE_MAX - mask) return NULL;
    size_t start = (a->off + mask) & ~mask;
    if (start > a->cap || n > a->cap - start) return NULL;
    a->off = start + n;
    return a->base + start;
}

int main(void) {
    Arena a = {malloc(32), 32, 0};
    if (!a.base) return 1;
    void *x = take(&a, 3, 1);
    void *y = take(&a, 2, 8);
    if (!x || !y) { free(a.base); return 1; }
    printf("%td %zu\n", (unsigned char *)y - a.base, a.off);
    free(a.base);
    return 0;
}
"""

CH19_BROKEN = CH19_STARTER.replace("(a->off + mask) & ~mask", "a->off & ~mask")

CH19_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Why do operating system kernels, compilers (Clang/GCC), game engines, and web servers (nginx) build **custom memory allocators** on top of `malloc()` or `mmap()` instead of calling `malloc()` and `free()` for every tiny object?

Imagine three everyday ways to manage workspace in a busy bakery:
1. **General-Purpose `malloc` / `free` — A Storage Warehouse With Individual Lockers**: Great when every item has a different size and unpredictable checkout time, but every allocation must search free-lists, split/coalesce blocks, manage per-object headers, and acquire locks — causing **fragmentation** and unpredictable tail latency!
2. **Bump Arena (Region Allocator) — Slicing Cake Off One Giant Baking Tray**: When an HTTP request or compiler pass creates 2,000 tiny AST nodes that ALL die at the exact same moment (when the request finishes), you reserve ONE contiguous slab (`base`, `cap`, `off = 0`). Each allocation just bumps `off` forward by the aligned size (**~3 CPU instructions, O(1), zero per-object header!**). Freeing all 2,000 objects at once? Just set **`off = 0`** — O(1) instant bulk reset!
3. **Intrusive Free List & Slab Allocator — A Stack of Identical Dinner Trays**: When objects all have the **same size** (e.g., 64-byte network packets or kernel inodes) and are freed in arbitrary order, store the `next` pointer **right inside the unused bytes of each free slot** (`union Slot { Slot *next; Payload data; }`)! Zero extra metadata memory, O(1) pop to allocate, O(1) push to recycle, zero external fragmentation! Grouping fixed-size slots into size classes (32 B, 64 B, 128 B) is literally how the **Linux kernel SLUB allocator** works!

Let's unpack **alignment** right now so the bit math clicks forever:
- CPUs load `uint64_t` or `double` fastest (and on some architectures *only legally*) at addresses divisible by `_Alignof(T)` (usually 8 bytes, up to `_Alignof(max_align_t)` for fundamental types).
- Because every valid C alignment `A` is a **power of two** (`1, 2, 4, 8, 16`), an offset is aligned to `A` iff its lowest `log2(A)` bits are **all zero**!
- That gives the most famous one-liner in systems programming:
  `start = (off + (A - 1)) & ~(A - 1)` — add `A - 1` to push any unaligned offset into the next multiple bucket, then clear the low bits with `& ~(A - 1)`!

---

### 2. Under the Hood: Kernel, Bits, Cache & Memory Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Slicing from a 32-byte baking tray starts at offset `0`; after slicing 3 bytes (`off = 3`), an 8-byte-aligned object cannot sit at `3`, so you skip 5 tiny padding crumbs forward to `8` (`(3 + 7) & ~7 = 8`) and bump the knife to `10`. For fixed-size trays freed in any order, an intrusive free list writes the "next free tray" pointer *right inside* each empty tray so zero extra metadata space is needed!
>
> - **Nudging the knife forward to the next multiple of `align`** → **`power-of-two upward alignment` (`(off + mask) & ~mask`)**: After checking `(align & mask) == 0` and `off <= SIZE_MAX - mask`, adds `align - 1` and clears the low bits so offset `3` rounds UP to `8` (never down!).
> - **Advancing one cursor across a single `malloc` slab** → **`bump arena cursor` (`base`, `cap`, `off`)**: Validates `start <= cap && n <= cap - start` before updating `a->off = start + n`, leaving the arena untouched on failure and freeing only `a->base`.
> - **Storing the free-chain link inside dead slots themselves** → **`intrusive free list` (`union Slot`)**: Overlays `Slot *next` and live payload `value` at the same address for O(1) pop/push recycling with zero external fragmentation.

Watch the exact bytes inside a 32-byte `Arena` backed by `malloc(32)` (guaranteed aligned to `_Alignof(max_align_t)`) across `take(&a, 3, 1)` followed by `take(&a, 2, 8)`:

```text
Base (malloc returns address aligned to max_align_t, e.g. 16):
Offset:   0   1   2   3   4   5   6   7   8   9  10  11 ... 31
        +---+---+---+---+---+---+---+---+---+---+---+---+-----+
Init:   | . | . | . | . | . | . | . | . | . | . | . | . | ... |  off = 0

take(3, align=1):  mask = 0; start = (0 + 0) & ~0 = 0; off = 0 + 3 = 3
        +---+---+---+---+---+---+---+---+---+---+---+---+-----+
After x:| X | X | X | . | . | . | . | . | . | . | . | . | ... |  off = 3
        ^x

take(2, align=8):  mask = 7 (0b111);
                   3 + 7 = 10 (0b1010); 10 & ~0b111 = 8 (0b1000)!
        +---+---+---+---+---+---+---+---+---+---+---+---+-----+
After y:| X | X | X |pad|pad|pad|pad|pad| Y | Y | . | . | ... |  off = 10
        ^x          \_______5B pad_____/^y
```

Now watch an **intrusive free list** (`union Slot`) recycle two slots with ZERO separate linked-list nodes:

```text
BEFORE pop (both slots free; memory holds next pointers):
  head ---> [ Slot 0: .next = &slots[1] ] ---> [ Slot 1: .next = NULL ]

POP Slot 0 (head advances to &slots[1]; Slot 0's bytes now hold live payload!):
            [ Slot 0: .value = 42       ]      head ---> [ Slot 1: .next = NULL ]

PUSH Slot 0 back (Slot 0 dead; its bytes become .next = head again!):
  head ---> [ Slot 0: .next = &slots[1] ] ---> [ Slot 1: .next = NULL ]
```

#### Line-by-Line Hand-Trace Table (`take(&a, 2, 8)` when `a.off == 3`, `a.cap == 32`)

| Step | Line | Values / Binary Bits | Why |
| --- | --- | --- | --- |
| 1 | `if (!n \|\| !align \|\| align > _Alignof(max_align_t))` | `n=2, align=8 <= 16` → passes. | Rejects 0-byte requests and over-aligned requests unsupported by `malloc` backing! |
| 2 | `size_t mask = align - 1;` | `mask = 7` (`0b0111`). | Low 3 bits represent misalignment modulo 8. |
| 3 | `if ((align & mask) \|\| a->off > SIZE_MAX - mask)` | `8 & 7 == 0` (power of 2!), `3 <= SIZE_MAX - 7` → passes. | Proves `align` is a power of two AND `off + mask` cannot wrap `size_t`! |
| 4 | `size_t start = (a->off + mask) & ~mask;` | `(3 + 7) & ~7` = `10 & ~7` = **`8`**. | Rounds UP to first multiple of 8 at or after `3`. |
| 5 | `if (start > a->cap \|\| n > a->cap - start)` | `8 <= 32` AND `2 <= 24` → passes. | Checking `start <= cap` FIRST guarantees `cap - start` never underflows! |
| 6 | `a->off = start + n; return a->base + start;` | `a->off = 10`, returns `a->base + 8`. | Cursor updates ONLY after every check passes (failed call leaves arena untouched!). |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough A — Foundation: Power-of-Two Alignment Prover

Run through boundary offsets (`0`, `1`, `7`, `8`, `9`) at alignment `8` and verify that non-powers-of-two (`0`, `3`, `6`) and near-`SIZE_MAX` offsets are cleanly rejected.

```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

static bool align_up(size_t off, size_t align, size_t *out) {
    if (!out || align == 0u || (align & (align - 1u)) != 0u) return false;
    size_t mask = align - 1u;
    if (off > SIZE_MAX - mask) return false;
    *out = (off + mask) & ~mask;
    return true;
}

int main(void) {
    size_t offsets[] = { 0, 1, 3, 8, 9, 16 };
    for (size_t i = 0; i < sizeof offsets / sizeof offsets[0]; ++i) {
        size_t aligned = 0;
        if (!align_up(offsets[i], 8u, &aligned)) return 1;
        printf("off=%2zu -> align8=%2zu\n", offsets[i], aligned);
    }

    size_t bad = 0;
    printf("align=6 rejected?   %d\n", !align_up(4u, 6u, &bad));
    printf("SIZE_MAX rejected?  %d\n", !align_up(SIZE_MAX, 8u, &bad));
    return 0;
}
```

#### Walkthrough B — Subtle Twist: Intrusive `union Slot` Pool With Double-Free Guard

An intrusive free list is blindingly fast, **but** returning the same slot twice creates an infinite cycle in the free list and hands the same memory to two callers! Adding a tiny 1-bit-per-slot **occupancy bitmap** (`uint32_t in_use`) catches double-free and invalid-pointer bugs in O(1)!

```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

enum { POOL_N = 4 };

typedef union Slot Slot;
union Slot {
    Slot *next;
    int value;
};

typedef struct {
    Slot slots[POOL_N];
    Slot *free_head;
    uint32_t in_use; /* Bit i == 1 iff slots[i] is currently allocated */
} IntPool;

static void pool_init(IntPool *p) {
    p->in_use = 0u;
    for (size_t i = 0; i + 1 < POOL_N; ++i) p->slots[i].next = &p->slots[i + 1];
    p->slots[POOL_N - 1].next = NULL;
    p->free_head = &p->slots[0];
}

static int *pool_alloc(IntPool *p) {
    if (!p->free_head) return NULL;
    Slot *s = p->free_head;
    p->free_head = s->next;
    size_t idx = (size_t)(s - p->slots);
    p->in_use |= (1u << idx);
    s->value = 0;
    return &s->value;
}

static bool pool_free(IntPool *p, int *ptr) {
    if (!ptr) return false;
    Slot *s = (Slot *)ptr;
    if (s < p->slots || s >= p->slots + POOL_N) return false; /* Foreign pointer */
    size_t idx = (size_t)(s - p->slots);
    if ((p->in_use & (1u << idx)) == 0u) return false;        /* Double free! */
    p->in_use &= ~(1u << idx);
    s->next = p->free_head;
    p->free_head = s;
    return true;
}

int main(void) {
    IntPool pool;
    pool_init(&pool);

    int *a = pool_alloc(&pool);
    int *b = pool_alloc(&pool);
    if (!a || !b) return 1;
    *a = 42; *b = 99;
    printf("live: a=%d b=%d\n", *a, *b);

    if (!pool_free(&pool, a)) return 1;
    if (pool_free(&pool, a)) return 1; /* Double free MUST be rejected! */

    int *c = pool_alloc(&pool);        /* Recycles Slot 0 immediately */
    printf("recycled_same_slot=%d\n", c == a);
    return (c == a) ? 0 : 1;
}
```

#### Walkthrough C — Production: Scoped Scratch Arena With Checkpoints & Waste Telemetry

Real compilers and game engines use **checkpointed arenas** (`arena_mark` / `arena_rewind`): save `size_t mark = a.off;` before a temporary pass, allocate dozens of aligned objects inside it, and rewind to `mark` in 1 instruction when the pass ends — while tracking `peak` and `pad_bytes` to tune capacity!

```c
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stddef.h>

typedef struct {
    unsigned char *base;
    size_t cap;
    size_t off;
    size_t peak;
    size_t pad_bytes;
} ScratchArena;

static int arena_init(ScratchArena *a, size_t cap) {
    a->base = malloc(cap);
    if (!a->base) return 0;
    a->cap = cap;
    a->off = a->peak = a->pad_bytes = 0;
    return 1;
}

static void *arena_alloc(ScratchArena *a, size_t n, size_t align) {
    if (!a->base || !n || !align || align > _Alignof(max_align_t)) return NULL;
    size_t mask = align - 1u;
    if ((align & mask) || a->off > SIZE_MAX - mask) return NULL;
    size_t start = (a->off + mask) & ~mask;
    if (start > a->cap || n > a->cap - start) return NULL;
    a->pad_bytes += (start - a->off);
    a->off = start + n;
    if (a->off > a->peak) a->peak = a->off;
    return a->base + start;
}

static void arena_rewind(ScratchArena *a, size_t mark) {
    if (mark <= a->off) a->off = mark;
}

int main(void) {
    ScratchArena a;
    if (!arena_init(&a, 64)) return 1;

    char *hdr = arena_alloc(&a, 3, _Alignof(char));
    size_t mark = a.off; /* Checkpoint right after persistent header */

    double *tmp = arena_alloc(&a, sizeof(double), _Alignof(double));
    if (!hdr || !tmp) { free(a.base); return 1; }
    *tmp = 3.5;

    arena_rewind(&a, mark); /* Reclaim tmp instantly; hdr survives! */
    printf("off=%zu peak=%zu pad=%zu\n", a.off, a.peak, a.pad_bytes);
    free(a.base);           /* Always free ONLY a.base! */
    return 0;
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Allocator | Alloc Speed | Individual `free()`? | Fragmentation | Ideal Lifetime Pattern |
| --- | --- | --- | --- | --- |
| **System `malloc` / `free`** | Moderate (search/locks) | Yes (any size) | External + header overhead | General long-lived objects of arbitrary sizes & lifetimes. |
| **Bump Arena** | **Fastest** (~3 ops) | No (bulk reset or stack rewind) | Only small alignment padding | Per-request buffers, compiler ASTs, frame scratch memory. |
| **Intrusive Free List / Pool** | **O(1)** (1 pointer pop) | Yes (fixed size only) | **Zero** external fragmentation | Fixed-size structs freed in arbitrary order (nodes, packets). |
| **Size-Class Slab Allocator** | **O(1)** per class | Yes (grouped by class) | Low internal rounding | OS kernels (Linux SLUB), high-throughput servers, object caches. |

> **Famous Trap + Official Fix**
>
> **Trap 1 — Rounding Down Instead of Up:**
> ```text
> /* BROKEN — OVERLAPS THE PREVIOUS LIVE OBJECT! */
> size_t start = a->off & ~mask;
> /* If off == 3 and align == 8: 3 & ~7 == 0! Hands out bytes [0..2),
>    smashing the first allocation that already lives at [0..3)! */
> ```
> **Trap 2 — Underflowing `cap - start` or Freeing an Interior Pointer:**
> Checking `n > a->cap - start` *without* first verifying `start <= a->cap` wraps `a->cap - start` to a giant number near `SIZE_MAX` when `start` rounded past `cap`! And passing an interior pointer returned by `take(&a, ...)` into `free()` corrupts the system heap immediately!
>
> **Official Fix:** Always round **up** with `(a->off + mask) & ~mask` after checking `a->off <= SIZE_MAX - mask`; always guard `start > a->cap || n > a->cap - start`; ensure backing storage is allocated from `malloc`/`aligned_alloc` (not a plain misaligned `char[]` buffer!); and pass **only** `a.base` to `free()` after every borrower has finished!

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** A two-tray dispenser hands out small 16-byte slots or medium 64-byte slots using an 8-bit checklist (`used_mask`), and when someone returns a pointer, it checks that the pointer actually sits cleanly on a slot boundary AND was checked out—rejecting crooked interior pointers and double-returns immediately!
>
> - **Simple Rule** → **Engineering Invariant**: Route `1..16` to `SMALL_SZ` and `17..64` to `MED_SZ` (rejecting `0` and `> 64`), and in `free_from` require `base <= p < base + span`, `diff % slot_sz == 0`, and `(*mask & bit) != 0` before clearing the occupancy bit.
> - **What Breaks First** → **Real Failure Mode**: Omitting the modulo check lets an interior pointer (`p2 + 1`) corrupt an arbitrary slot bit, while omitting the active-bit check allows silent double-frees to desync allocator state.

**Systems Problem:** Design a **two-class micro-slab allocator** supporting 16-byte small blocks (4 slots) and 64-byte medium blocks (4 slots) backed by a single `malloc` region, using bitmasks (`uint8_t used_mask`) to allocate in O(1), reject requests `> 64` bytes, reject double-frees, and report live occupancy cleanly!

**1. Contract (Inputs, Outputs & Systems Invariant)**
- `slab_alloc(sz)`: if `1 <= sz <= 16` → allocate from small slab; if `17 <= sz <= 64` → allocate from medium slab; if `sz == 0 || sz > 64` → return `NULL`.
- `slab_free(ptr)`: identify which slab owns `ptr` by address range AND verify `(ptr - slab_base) % slot_size == 0` AND bit is currently `1`! Reject misaligned or already-free pointers cleanly.

**2. Edge-Case Interrogation**
- *What if caller passes an interior pointer `ptr + 1` to `slab_free`?* Modulo check `diff % slot_size != 0` catches and rejects it!
- *What if small slab is full — should a 12-byte request spill into the medium slab or fail?* Decide explicitly in the contract! Here we stay strict per class so medium slots aren't starved, returning `NULL` cleanly.
- *Alignment of every slot?* Both `16` and `64` are multiples of `_Alignof(max_align_t)` (16 on x86-64), so every slot is automatically maximally aligned!

**3. Plain-English Plan & Hand-Trace**

| Step | Call | Small Mask (`4` bits) | Medium Mask (`4` bits) | Result |
| --- | --- | --- | --- | --- |
| 1 | `slab_alloc(10)` | `0000 -> 0001` | `0000` | Slot 0 of small slab (`base + 0`). |
| 2 | `slab_alloc(40)` | `0001` | `0000 -> 0001` | Slot 0 of medium slab (`base + 64`). |
| 3 | `slab_free(small0)` | `0001 -> 0000` | `0001` | Valid free → returns `1`. |
| 4 | `slab_free(small0)` | `0000` (already 0!) | `0001` | Double-free rejected → returns `0`! |

**4. Annotated Clean Runnable C17 Code**

```c
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>

enum {
    SLAB_SLOTS = 4,
    SMALL_SZ   = 16,
    MED_SZ     = 64,
    SMALL_AREA = SLAB_SLOTS * SMALL_SZ, /* 64 bytes */
    TOTAL_AREA = SMALL_AREA + SLAB_SLOTS * MED_SZ /* 320 bytes */
};

typedef struct {
    unsigned char *mem;
    uint8_t small_used;
    uint8_t med_used;
} MicroSlab;

static bool mslab_init(MicroSlab *s) {
    s->mem = malloc(TOTAL_AREA);
    if (!s->mem) return false;
    s->small_used = 0;
    s->med_used = 0;
    return true;
}

static void *alloc_from(unsigned char *base, size_t slot_sz, uint8_t *mask) {
    for (unsigned i = 0; i < SLAB_SLOTS; ++i) {
        uint8_t bit = (uint8_t)(1u << i);
        if ((*mask & bit) == 0u) {
            *mask |= bit;
            return base + (size_t)i * slot_sz;
        }
    }
    return NULL;
}

static void *mslab_alloc(MicroSlab *s, size_t n) {
    if (!s->mem || n == 0u || n > MED_SZ) return NULL;
    if (n <= SMALL_SZ) return alloc_from(s->mem, SMALL_SZ, &s->small_used);
    return alloc_from(s->mem + SMALL_AREA, MED_SZ, &s->med_used);
}

static bool free_from(unsigned char *base, size_t slot_sz, uint8_t *mask, unsigned char *p) {
    size_t span = SLAB_SLOTS * slot_sz;
    if (p < base || p >= base + span) return false;
    size_t diff = (size_t)(p - base);
    if (diff % slot_sz != 0u) return false; /* Reject interior pointer */
    unsigned idx = (unsigned)(diff / slot_sz);
    uint8_t bit = (uint8_t)(1u << idx);
    if ((*mask & bit) == 0u) return false;  /* Reject double free */
    *mask &= (uint8_t)~bit;
    return true;
}

static bool mslab_free(MicroSlab *s, void *ptr) {
    if (!s->mem || !ptr) return false;
    unsigned char *p = ptr;
    return free_from(s->mem, SMALL_SZ, &s->small_used, p)
        || free_from(s->mem + SMALL_AREA, MED_SZ, &s->med_used, p);
}

int main(void) {
    MicroSlab s;
    if (!mslab_init(&s)) return 1;

    void *p1 = mslab_alloc(&s, 10);
    void *p2 = mslab_alloc(&s, 40);
    if (!p1 || !p2 || mslab_alloc(&s, 100) != NULL) { free(s.mem); return 1; }

    bool ok1 = mslab_free(&s, p1);
    bool dup = mslab_free(&s, p1); /* Must reject */
    bool bad = mslab_free(&s, (unsigned char *)p2 + 1); /* Must reject */
    bool ok2 = mslab_free(&s, p2);

    printf("ok1=%d dup=%d bad=%d ok2=%d masks=%u/%u\n",
           ok1, dup, bad, ok2, (unsigned)s.small_used, (unsigned)s.med_used);
    free(s.mem);
    return (ok1 && !dup && !bad && ok2 && s.small_used == 0 && s.med_used == 0) ? 0 : 1;
}
```

**5. Scientific Debugging Habit**
Custom allocators hide bugs from ASan unless you poison freed/reset regions! During debug builds, `memset(a->base, 0xCC, a->cap)` on reset (and poison freed pool slots with `0xDD`) so any use-after-reset or stale pointer explodes loudly and deterministically in tests instead of silently reading yesterday's data!

---

### 6. Build-It-Yourself Mini-Project Lab

Your starter implements a bump `Arena` backed by `malloc(32)`, allocates 3 bytes at alignment 1 and 2 bytes at alignment 8 via `take(&a, n, align)`, prints the second object's offset (`8`) and final cursor (`10`), and frees `a.base`.

- **Level 1 (Core):** Add `arena_reset(Arena *a)` and `arena_remaining(const Arena *a)` helpers. Allocate a `struct` with `double` + `int` using `_Alignof(struct Item)`, verify `(uintptr_t)ptr % _Alignof(struct Item) == 0`, reset, and reuse cleanly.
- **Level 2 (Edge-Case Armor):** Write unit checks verifying that requesting `25` bytes at alignment `8` after `take(&a, 3, 1)` returns `NULL` AND leaves `a.off == 3` unchanged, and that `align == 0`, `align == 3`, and `n == 0` all fail cleanly.
- **Level 3 (Senior Engineer Upgrade):** Build a **chained dynamic arena** (a linked list of `ArenaChunk` blocks where a full chunk automatically allocates a new backing block instead of returning `NULL`, and `arena_destroy()` walks and frees all chunks cleanly).

**Repair exercise**

The broken starter below rounds `a->off` **down** instead of **up**, placing the second allocation at offset `0` right on top of the first allocation!

```text
size_t start = a->off & ~mask;
```

Add `mask` before clearing the low bits so offset `3` rounds **up** to `8` for alignment `8`.

**Target stdout**

```text
8 10
```

**Hint:** `(a->off + mask) & ~mask` pushes `3` to `3 + 7 = 10`, and clearing the low 3 bits lands cleanly on `8`.
"""

CH20_STARTER = r"""#include <stdio.h>
#include <stddef.h>
#include <string.h>

typedef struct { const unsigned char *p; size_t n; } Slice;
typedef struct { Slice slots[2]; size_t used; } Arena;
typedef int (*Handler)(Slice);
typedef struct { char name[4]; Handler run; } Command;

static int length(Slice s) {
    return printf("%zu\n", s.n) < 0;
}

static int echo(Slice s) {
    return fwrite(s.p, 1, s.n, stdout) != s.n || putchar('\n') == EOF;
}

static const Command ops[] = {{"len", length}, {"say", echo}};

static int dispatch(Slice in) {
    Arena a = {0};
    while (in.n) {
        if (*in.p == ' ') {
            ++in.p;
            --in.n;
            continue;
        }
        if (a.used == 2) return 1;
        size_t k = 0;
        while (k < in.n && in.p[k] != ' ') ++k;
        a.slots[a.used++] = (Slice){in.p, k};
        in.p += k;
        in.n -= k;
    }
    if (a.used != 2) return 1;
    Slice cmd = a.slots[0];
    for (size_t i = 0; i < sizeof ops / sizeof ops[0]; ++i)
        if (cmd.n == 3 && memcmp(cmd.p, ops[i].name, 3) == 0)
            return ops[i].run(a.slots[1]);
    return 1;
}

int main(void) {
    const unsigned char line[] = " len  cat ";
    if (dispatch((Slice){line, sizeof line - 1})) return 1;
    return 0;
}
"""

CH20_BROKEN = CH20_STARTER.replace('printf("%zu\\n", s.n)', 'printf("%zu\\n", s.n + 1)')

CH20_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Welcome to your **C17 Systems Engineering Capstone**! Everything you mastered across Modules 11–19 — exact byte views, function-pointer dispatch tables, compile-time checks, bounds proofs, binary-safe I/O, zero-UB invariants, and arena allocation — comes together here in one crisp, production-grade design: a **zero-copy command dispatcher** (the exact architectural core of Redis, HTTP/1.1 parsers, and embedded CLI engines!).

Picture the difference between **copying** and **borrowing** in a library:
- A **naive C parser** reads an incoming command `" len  cat "`, calls `malloc()` for `"len"`, calls `strcpy()`, calls `malloc()` for `"cat"`, mutates the input buffer with `strtok()` (inserting `'\0'` bytes!), and then has to remember to `free()` every piece on every error path. That is slow, fragile, non-reentrant, and breaks on binary payloads containing `0x00`!
- A **zero-copy C17 parser** clips **two tiny sticky bookmarks** directly onto the caller's read-only buffer! Each bookmark is a **`Slice`**: just `{ const unsigned char *p; size_t n; }` (16 bytes!).
  - It **never mutates** the input buffer (even read-only `mmap` pages work!).
  - It makes **zero `malloc()` calls** (tokens live in a fixed typed `Arena`).
  - It is **100% binary-safe** (an argument containing `{'a', 0, 'b'}` works seamlessly because every comparison and write uses explicit byte counts `n`, never NUL-terminated `strlen`/`strcmp`!).
  - It validates the **entire grammar** BEFORE calling any handler function pointer, so malformed commands never cause half-executed side effects!

Let's review the **ownership contract** that makes zero-copy safe:
- The **caller** owns the input byte buffer and guarantees it stays alive and unchanged until `dispatch()` returns synchronously.
- The **token `Arena`** owns ONLY the small `Slice` descriptors (never the underlying bytes) and vanishes automatically when `dispatch()` returns.

---

### 2. Under the Hood: Kernel, Bits, Cache & Memory Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Instead of photocopying words out of `" len  cat "` onto the heap, the dispatcher clips two tiny `{start, length}` paperclips (`Slice`) directly onto the caller's read-only page inside a 2-slot stack tray. Before comparing a paperclip to `"len"` with `memcmp`, it checks `cmd.n == 3` first so a 1-letter command never peeks past the end of the page!
>
> - **Two `{pointer, count}` paperclips on read-only bytes** → **`zero-copy Slice` (`{p, n}`) + stack `Arena`**: Avoids `malloc`/`strtok` mutation and supports embedded `0x00` bytes by tracking explicit counts rather than NUL terminators.
> - **Verifying exact badge length before reading 3 bytes** → **`length-before-memcmp` guard (`cmd.n == 3 && memcmp(...)`)**: Mathematically proves both operands have at least `3` readable bytes, eliminating OOB reads on short tokens.
> - **Shrinking remaining bytes on every single loop turn** → **`strict-decrease termination proof` (`in.n`)**: Every branch either skips `' '` (`--in.n`), rejects a 3rd token, or consumes `k >= 1` bytes (`in.n -= k`), guaranteeing O(N) termination.

Watch how ZERO bytes are copied when `dispatch()` parses `" len  cat "` (`10` bytes):

```text
Caller's Read-Only Input Buffer (lives on stack, heap, or mmap page):
  Index:   0    1    2    3    4    5    6    7    8    9
  Byte:  [' ']['l']['e']['n'][' '][' ']['c']['a']['t'][' ']
                ^                        ^
                | (p = line+1, n = 3)    | (p = line+6, n = 3)
                |                        |
  Local Typed Arena (32 bytes on stack — ZERO heap allocations!):
  +-----------------------------------+-----------------------------------+
  | a.slots[0]: { line + 1, n = 3 }   | a.slots[1]: { line + 6, n = 3 }   |
  +-----------------------------------+-----------------------------------+
                |                                        |
                v Exact-length memcmp                    | Passed directly to handler!
  Static Command Table (.rodata):                        v
  +------------------------+                     length(a.slots[1]):
  | "len" -> length() -----+---------------------> printf("%zu\n", 3) -> "3\n"
  | "say" -> echo()        |
  +------------------------+
```

Look closely at why **`cmd.n == entry.name_len` MUST come BEFORE `memcmp`**! Suppose the user sends `" x  cat "`, where `cmd = { line+1, n = 1 }`:
- If you blindly called `memcmp(cmd.p, "len", 3)` without checking `cmd.n == 3` first, `memcmp` reads bytes `1, 2, 3` (`"x  "`), or if `"x"` was at the very end of the buffer, reads **2 bytes past the end of the buffer** (ASan heap-buffer-overflow UB!).
- Checking `cmd.n == entry.name_len && memcmp(cmd.p, entry.name, cmd.n) == 0` mathematically proves BOTH operands have at least `cmd.n` readable bytes!

#### Line-by-Line Hand-Trace Table (`dispatch(" len  cat ")`, `in.n = 10`)

| Step | Cursor `in.p - line` | Remaining `in.n` | Action | Arena `used` & Slots |
| --- | --- | --- | --- | --- |
| 1 | `0` (`' '`) | `10` | Leading space → `++in.p; --in.n;` | `used = 0` |
| 2 | `1` (`'l'`) | `9` | Scans `k = 0..3` until `' '` at `in.p[3]` | `slots[0] = {line+1, 3}`, `used = 1` |
| 3 | `4` (`' '`) | `6` | Skips space #1, then space #2 | `in.p = line+6`, `in.n = 4` |
| 4 | `6` (`'c'`) | `4` | Scans `k = 0..3` until `' '` at `in.p[3]` | `slots[1] = {line+6, 3}`, `used = 2` |
| 5 | `9` (`' '`) | `1` | Trailing space → `++in.p; --in.n;` | `in.n = 0` → loop terminates! |
| 6 | Done | `0` | `a.used == 2` verified; `"len"` matches `ops[0]` | Calls `length({line+6, 3})` → prints `3`! |

**Termination Proof:** Look at the `while (in.n)` loop. On EVERY branch, either `*in.p == ' '` (so `in.n` decreases by `1`), or `a.used == 2` (immediate return), or `*in.p != ' '` (so `k >= 1`, and `in.n` decreases by `k >= 1`). Because `in.n` is finite and strictly decreases on every iteration, the scanner is **mathematically guaranteed to terminate** in O(N) time!

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough A — Foundation: Counted `Slice` Equality & Binary-Safe Printing

Compare how a `Slice` safely holds embedded `0x00` bytes and compares against string literals without ever calling `strlen` or `strcmp`!

```c
#include <stdio.h>
#include <stddef.h>
#include <string.h>
#include <stdbool.h>

typedef struct {
    const unsigned char *p;
    size_t n;
} Slice;

#define SLICE_LIT(lit) ((Slice){ (const unsigned char *)(lit), sizeof(lit) - 1u })

static bool slice_eq(Slice a, Slice b) {
    if (a.n != b.n) return false;
    if (a.n == 0u) return true; /* Avoid passing NULL/zero to memcmp */
    return memcmp(a.p, b.p, a.n) == 0;
}

int main(void) {
    const unsigned char bin_arg[] = { 'a', 0x00, 'b' }; /* Embedded NUL! */
    Slice s_bin = { bin_arg, sizeof bin_arg };
    Slice s_cmd = SLICE_LIT("len");

    printf("bin_len=%zu match_len=%d match_say=%d\n",
           s_bin.n,
           slice_eq(s_cmd, SLICE_LIT("len")),
           slice_eq(s_cmd, SLICE_LIT("say")));
    return 0;
}
```

#### Walkthrough B — Subtle Twist: Strict Grammar Tokenizer Rejecting Extra Tokens

Notice the trap if you tokenize with `while (in.n && a.used < 2)`! On hostile input `"say a b"`, stopping early would silently ignore `"b"` and execute `"say a"`! Instead, keep scanning after `a.used == 2`: trailing spaces are allowed, while any 3rd non-space byte **immediately fails** with an error before any handler runs!

```c
#include <stdio.h>
#include <stddef.h>

typedef struct { const unsigned char *p; size_t n; } Slice;

static int tokenize_exact2(Slice in, Slice out[2]) {
    size_t used = 0;
    while (in.n > 0u) {
        if (*in.p == ' ') {
            ++in.p;
            --in.n;
            continue;
        }
        if (used == 2u) return 0; /* Reject 3rd token — NEVER silently truncate! */
        size_t k = 0;
        while (k < in.n && in.p[k] != ' ') ++k;
        out[used++] = (Slice){ in.p, k };
        in.p += k;
        in.n -= k;
    }
    return used == 2u;
}

int main(void) {
    const char *cases[] = { "", "   ", "len", "say a b", "  say   hi  " };
    for (size_t i = 0; i < sizeof cases / sizeof cases[0]; ++i) {
        Slice toks[2] = {0};
        Slice in = { (const unsigned char *)cases[i], 0 };
        while (cases[i][in.n] != '\0') ++in.n;
        int ok = tokenize_exact2(in, toks);
        printf("case %zu: ok=%d", i, ok);
        if (ok) printf(" cmd=%.*s arg=%.*s",
                       (int)toks[0].n, (const char *)toks[0].p,
                       (int)toks[1].n, (const char *)toks[1].p);
        putchar('\n');
    }
    return 0;
}
```

#### Walkthrough C — Production: Variable-Length Command Table With Explicit Status Codes

Real dispatchers support commands of varying lengths (`"len"`, `"say"`, `"hex"`, `"sum"`), return rich error codes rather than a single opaque `1`, and dispatch cleanly across a full suite of valid and hostile inputs without a single heap allocation!

```c
#include <stdio.h>
#include <stddef.h>
#include <string.h>

typedef struct { const unsigned char *p; size_t n; } Slice;
typedef int (*CmdFn)(Slice arg);

typedef enum {
    DISP_OK = 0,
    DISP_ERR_ARITY,
    DISP_ERR_UNKNOWN_CMD,
    DISP_ERR_HANDLER
} DispStatus;

typedef struct {
    const char *name;
    size_t name_len;
    CmdFn run;
} CmdSpec;

static int cmd_len(Slice s) {
    return printf("len=%zu\n", s.n) < 0 ? -1 : 0;
}

static int cmd_hex(Slice s) {
    printf("hex=");
    for (size_t i = 0; i < s.n; ++i) printf("%02x", (unsigned)s.p[i]);
    return putchar('\n') == EOF ? -1 : 0;
}

static int cmd_sum(Slice s) {
    unsigned total = 0;
    for (size_t i = 0; i < s.n; ++i) total += s.p[i];
    return printf("sum=%u\n", total) < 0 ? -1 : 0;
}

#define CMD_ENTRY(lit, fn) { (lit), sizeof(lit) - 1u, (fn) }

static const CmdSpec TABLE[] = {
    CMD_ENTRY("len", cmd_len),
    CMD_ENTRY("hex", cmd_hex),
    CMD_ENTRY("sum", cmd_sum),
};

static DispStatus run_command(Slice in) {
    Slice slots[2] = {0};
    size_t used = 0;
    while (in.n > 0u) {
        if (*in.p == ' ') { ++in.p; --in.n; continue; }
        if (used == 2u) return DISP_ERR_ARITY;
        size_t k = 0;
        while (k < in.n && in.p[k] != ' ') ++k;
        slots[used++] = (Slice){ in.p, k };
        in.p += k;
        in.n -= k;
    }
    if (used != 2u) return DISP_ERR_ARITY;

    Slice cmd = slots[0];
    for (size_t i = 0; i < sizeof TABLE / sizeof TABLE[0]; ++i) {
        if (cmd.n == TABLE[i].name_len &&
            memcmp(cmd.p, TABLE[i].name, cmd.n) == 0) {
            return TABLE[i].run(slots[1]) == 0 ? DISP_OK : DISP_ERR_HANDLER;
        }
    }
    return DISP_ERR_UNKNOWN_CMD;
}

int main(void) {
    const unsigned char r1[] = " hex  AB ";
    const unsigned char r2[] = " sum  AB ";
    const unsigned char r3[] = " nope AB ";
    if (run_command((Slice){r1, sizeof r1 - 1}) != DISP_OK) return 1;
    if (run_command((Slice){r2, sizeof r2 - 1}) != DISP_OK) return 1;
    if (run_command((Slice){r3, sizeof r3 - 1}) != DISP_ERR_UNKNOWN_CMD) return 1;
    return 0;
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Design Axis | Naive C (`strtok` + `malloc` + `strcmp`) | Zero-Copy C17 (`Slice` + `Arena` + `memcmp`) |
| --- | --- | --- |
| **Input mutability** | Mutates input buffer with `'\0'` (crashes on `const`/`mmap`!) | Strictly read-only (`const unsigned char *`) |
| **Heap allocations** | Multiple `malloc`/`free` per request (leak/fragmentation risk) | **Zero** `malloc` calls — O(1) fixed typed arena |
| **Binary safety (`\0`)** | Breaks silently at first embedded `0x00` byte | 100% binary-safe via explicit count `n` and `fwrite` |
| **Thread safety** | `strtok()` uses hidden global static state (data race!) | Pure local stack state — completely reentrant! |
| **Deferred lifetime** | Owned copy survives caller buffer teardown | Borrowed view! **Must copy into owned storage if queued asynchronously!** |

> **Famous Trap + Official Fix**
>
> **Trap 1 — Passing a Borrowed `Slice` to `%s` or `strcmp`:**
> ```text
> /* BROKEN — SLICE IS NOT NUL-TERMINATED! */
> printf("%s\n", (const char *)arg.p);   /* Reads past arg into next token or past buffer! */
> if (strcmp((const char *)cmd.p, "len") == 0) ... /* Same out-of-bounds read! */
> ```
> **Trap 2 — Storing a Borrowed `Slice` for Async Execution After Buffer Reuse:**
> Copying `Slice copy = arg;` only copies the 16-byte `{p, n}` descriptor — `copy.p` still points into the caller's original buffer! If the network loop overwrites that buffer on the next request, `copy.p` becomes a **dangling view**!
>
> **Official Fix:** Always check `cmd.n == expected_len` BEFORE `memcmp`, always emit bytes with `fwrite(s.p, 1, s.n, stdout)` (or `%.*s` only for verified text without embedded NULs), and either execute handlers synchronously before resetting the input buffer OR explicitly copy `s.n` bytes into owned storage when deferring work!

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Every incoming message passes three locked checkpoints in order—(1) check the shipping crate's length and checksum seal, (2) clip exactly two space-separated paperclips without touching embedded zero bytes, and (3) run the matching command right away while the crate is still on the table!
>
> - **Simple Rule** → **Engineering Invariant**: Enforce strict parse-before-execute across all three layers (`unwrap_frame` verifies `wire_len >= 3`, `n == wire_len - 3`, and checksum → `TokenArena` enforces strictly `used == 2` → synchronous `CMDS[]` dispatch via exact length + `memcmp`).
> - **What Breaks First** → **Real Failure Mode**: Running a handler before checking trailing tokens silently executes partial commands like `"say a b"`, while using `strcmp`/`%s` or deferring a borrowed `Slice` past caller buffer lifetime causes NUL-truncation bugs or dangling-pointer UB.

**Systems Problem:** Combine **Chapter 18 (binary framing)** + **Chapter 19 (arena)** + **Chapter 20 (zero-copy command dispatch)** into ONE unified pipeline: read a length-prefixed, checksummed wire frame `[2B BE len][payload][1B sum]`, validate its integrity, borrow its payload directly as a `Slice`, and dispatch the command inside — rejecting corrupted frames, extra tokens, or unknown commands before producing any output!

**1. Contract (Inputs, Outputs & Systems Invariant)**
- Layer 1 (Transport): verifies `frame_size >= 3`, `payload_len == frame_size - 3`, and `(sum & 0xFF) == frame[2 + payload_len]`. Produces a verified `Slice payload = { frame + 2, payload_len }`.
- Layer 2 (Grammar): tokenizes `payload` into strictly 2 non-empty space-delimited `Slice`s inside a local `TokenArena` without copying a single byte.
- Layer 3 (Dispatch): matches `slots[0]` by exact length + `memcmp` against a static `const` command table and calls `handler(slots[1])` synchronously.

**2. Edge-Case Interrogation**
- *Corrupted checksum on valid command `"len cat"`?* Layer 1 rejects before Layer 2 ever runs!
- *Valid frame containing `"say "` (missing arg)?* Layer 2 rejects (`used == 1 != 2`) before Layer 3 runs!
- *Valid frame containing `"len a\0b"` (embedded NUL)?* Layer 2 scans space `0x20` only, so `0x00` stays intact inside `slots[1]` (`n == 3`), and `len` prints `3`!

**3. Plain-English Plan & Hand-Trace (Wire Frame carrying `"len a\0b"`)**

| Step | Layer | State | Outcome |
| --- | --- | --- | --- |
| 1 | Framing | `size=10`, `n=7 == 10-3`, checksum matches | Yields `Slice { frame+2, 7 }`. |
| 2 | Scanner | `slots[0] = "len" (3)`, `slots[1] = {'a',0,'b'} (3)` | `used == 2`, zero copies! |
| 3 | Dispatch | `slots[0]` matches `"len"` → calls `h_len(slots[1])` | Prints `3` (exact binary count!). |

**4. Annotated Clean Runnable C17 Code**

```c
#include <stdio.h>
#include <stddef.h>
#include <string.h>

typedef struct { const unsigned char *p; size_t n; } Slice;
typedef struct { Slice slots[2]; size_t used; } TokenArena;
typedef int (*CmdHandler)(Slice);
typedef struct { const char *name; size_t len; CmdHandler fn; } CmdEntry;

static int h_len(Slice arg) {
    return printf("frame_arg_len=%zu\n", arg.n) < 0 ? -1 : 0;
}

static int h_echo(Slice arg) {
    return (fwrite(arg.p, 1, arg.n, stdout) != arg.n || putchar('\n') == EOF) ? -1 : 0;
}

static const CmdEntry CMDS[] = {
    { "len", 3, h_len  },
    { "say", 3, h_echo }
};

static int unwrap_frame(const unsigned char *wire, size_t wire_len, Slice *payload) {
    if (!wire || !payload || wire_len < 3u) return 0;
    size_t n = ((size_t)wire[0] << 8) | wire[1];
    if (n != wire_len - 3u) return 0;
    unsigned sum = 0;
    for (size_t i = 0; i < n; ++i) sum += wire[2 + i];
    if ((sum & 0xFFu) != wire[2 + n]) return 0;
    *payload = (Slice){ wire + 2, n };
    return 1;
}

static int dispatch_slice(Slice in) {
    TokenArena a = {0};
    while (in.n > 0u) {
        if (*in.p == ' ') { ++in.p; --in.n; continue; }
        if (a.used == 2u) return -1;
        size_t k = 0;
        while (k < in.n && in.p[k] != ' ') ++k;
        a.slots[a.used++] = (Slice){ in.p, k };
        in.p += k;
        in.n -= k;
    }
    if (a.used != 2u) return -1;
    Slice cmd = a.slots[0];
    for (size_t i = 0; i < sizeof CMDS / sizeof CMDS[0]; ++i) {
        if (cmd.n == CMDS[i].len && memcmp(cmd.p, CMDS[i].name, cmd.n) == 0)
            return CMDS[i].fn(a.slots[1]);
    }
    return -1;
}

int main(void) {
    /* Payload: "len a\0b" (7 bytes): 'l'(108)+'e'(101)+'n'(110)+' '(32)+'a'(97)+0+'b'(98) = 546 -> 546&255 = 34 */
    const unsigned char frame[] = { 0, 7, 'l', 'e', 'n', ' ', 'a', 0, 'b', 34 };
    Slice payload = {0};
    if (!unwrap_frame(frame, sizeof frame, &payload)) return 1;
    if (dispatch_slice(payload) != 0) return 1;
    return 0;
}
```

**5. Scientific Debugging Habit**
Treat your capstone like production infrastructure: build a small **table-driven fuzz/regression harness** testing empty input, all spaces, 1 token, 3 tokens, unknown command, embedded `0x00` bytes, and corrupt checksums — and run the entire harness under `gcc -std=c17 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -Wall -Wextra -Werror`! When all hostile cases return clean errors with zero sanitizer findings, you have built genuine systems software.

---

### 6. Build-It-Yourself Mini-Project Lab

Your starter implements the complete zero-copy command dispatcher (`Slice`, 2-slot `Arena`, `length` and `echo` handlers, `ops[]` dispatch table) and executes `" len  cat "`, printing `3`.

- **Level 1 (Core):** Add two new handlers to `ops[]`: `"rev"` (prints `arg` bytes in reverse using `putchar` without mutating `arg.p`) and `"hex"` (prints each byte as two lowercase hex digits), and generalize `Command` to store `size_t name_len` so commands like `"upper"` (5 chars) work too!
- **Level 2 (Edge-Case Armor):** Write a test runner in `main` that verifies ALL hostile inputs (`""`, `"   "`, `"len"`, `"say a b"`, `"xyz cat"`, and a binary payload `{'l','e','n',' ','a',0,'b'}`) produce the exact expected pass/fail return codes!
- **Level 3 (Senior Engineer Upgrade):** Upgrade `dispatch()` to read length-prefixed frames from a POSIX `pipe()` (or `mmap()`'d `tmpfile()`), parse multi-argument commands (up to 8 `Slice` slots in `Arena`), and dispatch commands sorted alphabetically by name using `bsearch`!

**Repair exercise**

The broken starter below adds `1` to `s.n` inside `length()`, reporting `4` instead of the exact 3-byte count of `"cat"`.

```text
return printf("%zu\n", s.n + 1) < 0;
```

Fix `length()` so it prints the exact borrowed byte count `s.n` unchanged.

**Target stdout**

```text
3
```

**Hint:** A `Slice` stores the exact payload byte count (`3` for `"cat"`) with no trailing NUL terminator or space separator included.
"""


def lessons():
    return [
        {
            "id": "c-19-custom-allocators",
            "order": 59,
            "language": "c",
            "module": 19,
            "phase": 4,
            "phase_title": "Phase 4 · UB, Sanitizers & Systems Architecture",
            "day": 5,
            "sprint_minutes": 45,
            "title": "Aligned arenas, free lists and slabs",
            "summary": "Choose an allocation strategy from object lifetimes and prove the bounds of each reservation.",
            "body_md": CH19_BODY,
            "builtins": [
                {"name": "_Alignof", "signature": "_Alignof(T)", "summary": "Query the required byte alignment of type T at compile time."},
                {"name": "max_align_t", "signature": "_Alignof(max_align_t)", "summary": "Largest fundamental alignment guaranteed for pointers returned by malloc."},
                {"name": "align_up", "signature": "(off + (a - 1)) & ~(a - 1)", "summary": "Round an offset upward to the next multiple of power-of-two alignment a."},
                {"name": "power-of-two check", "signature": "a != 0 && (a & (a - 1)) == 0", "summary": "Verify an alignment is strictly a positive power of two before bit-masking."},
                {"name": "bounds guard", "signature": "start <= cap && n <= cap - start", "summary": "Verify capacity without risking unsigned subtraction underflow."},
                {"name": "intrusive union", "signature": "union Slot { Slot *next; T val; }", "summary": "Embed free-list links directly inside unused pool slots with zero extra overhead."},
                {"name": "free(base)", "signature": "free(arena.base)", "summary": "Release only the original backing allocation after all arena borrowers finish."},
            ],
            "starter": CH19_STARTER,
            "quiz": [
                {
                    "id": "c-m19-q1",
                    "kind": "predict",
                    "question": "Where does offset `9` round UP to for alignment `8`?",
                    "options": ["8", "9", "17", "16"],
                    "answer": 3,
                    "explanation": "The smallest multiple of 8 that is >= 9 is 16: `(9 + 7) & ~7 = 16 & ~7 = 16`.",
                },
                {
                    "id": "c-m19-q2",
                    "kind": "bug",
                    "question": "Which check MUST precede evaluating `cap - start` in an unsigned `size_t` arena?",
                    "options": ["Verify `start <= cap`", "Reset the arena cursor", "Free the backing pointer", "Increment `start`"],
                    "answer": 0,
                    "explanation": "If `start > cap`, unsigned subtraction `cap - start` wraps around to a huge number near `SIZE_MAX`, defeating the bounds check!",
                },
                {
                    "id": "c-m19-q3",
                    "kind": "concept",
                    "question": "What precondition makes calling `arena_reset()` (`off = 0`) safe?",
                    "options": ["Half the bytes are free", "All borrowers referencing arena objects are finished", "The base pointer is aligned", "The current offset is even"],
                    "answer": 1,
                    "explanation": "Resetting reuses the entire backing memory immediately, invalidating any surviving pointers into prior allocations.",
                },
                {
                    "id": "c-m19-q4",
                    "kind": "bug",
                    "question": "What bug can returning the same slot twice into an unguarded intrusive free list create?",
                    "options": ["A bigger slab", "Better alignment", "A free-list cycle handing one slot to two live clients", "A new heap allocation"],
                    "answer": 2,
                    "explanation": "Pushing an already-free head back onto itself links `slot->next = slot`, creating a cycle that hands out the same memory repeatedly.",
                },
                {
                    "id": "c-m19-q5",
                    "kind": "predict",
                    "question": "In the starter arena, after `take(&a, 3, 1)`, at which offset does `take(&a, 2, 8)` begin?",
                    "options": ["0", "3", "7", "8"],
                    "answer": 3,
                    "explanation": "`(3 + 7) & ~7 = 8`, leaving 5 alignment padding bytes `[3..7]` so the 8-byte-aligned object starts cleanly at offset `8`.",
                },
            ],
            "syntax_drill": {
                "prompt": "Round up to the next aligned offset.",
                "broken_code": CH19_BROKEN,
                "expected_stdout": "8 10\n",
            },
        },
        {
            "id": "c-20-systems-capstone",
            "order": 60,
            "language": "c",
            "module": 20,
            "phase": 4,
            "phase_title": "Phase 4 · UB, Sanitizers & Systems Architecture",
            "day": 5,
            "sprint_minutes": 45,
            "title": "Capstone: a zero-copy C17 command dispatcher",
            "summary": "Borrow command bytes from a stable input, allocate token descriptors in an arena and dispatch by exact name.",
            "body_md": CH20_BODY,
            "builtins": [
                {"name": "Slice", "signature": "struct { const unsigned char *p; size_t n; }", "summary": "Non-owning, binary-safe view borrowing a pointer and exact byte length."},
                {"name": "Token Arena", "signature": "struct { Slice slots[2]; size_t used; }", "summary": "Fixed typed local descriptor arena requiring zero heap allocations."},
                {"name": "memcmp", "signature": "cmd.n == len && memcmp(cmd.p, name, len) == 0", "summary": "Compare exact counted bytes only after proving equal lengths."},
                {"name": "Handler table", "signature": "static const Command ops[]", "summary": "Static read-only table mapping command names to uniform function pointers."},
                {"name": "fwrite", "signature": "fwrite(s.p, 1, s.n, stdout)", "summary": "Write exact binary payload counts without requiring NUL termination."},
                {"name": "compound literal", "signature": "(Slice){ in.p, k }", "summary": "Construct a temporary Slice value cleanly in C17 without boilerplate."},
                {"name": "literal length", "signature": "sizeof \"len\" - 1u", "summary": "Compute the exact byte length of a string literal at compile time."},
            ],
            "starter": CH20_STARTER,
            "quiz": [
                {
                    "id": "c-m20-q1",
                    "kind": "concept",
                    "question": "In the zero-copy command dispatcher, who owns the underlying bytes referenced by each `Slice`?",
                    "options": ["The input owner (caller)", "The handler function", "The token descriptor arena", "`memcmp`"],
                    "answer": 0,
                    "explanation": "The arena stores only borrowed `{p, n}` views pointing directly into the caller's live input buffer.",
                },
                {
                    "id": "c-m20-q2",
                    "kind": "bug",
                    "question": "Why must we check `cmd.n == 3` BEFORE calling `memcmp(cmd.p, ops[i].name, 3)`?",
                    "options": ["`memcmp` appends a NUL byte", "A shorter slice may end before byte 3, causing an out-of-bounds read", "Spaces are ignored by `memcmp`", "Pointers sort by length"],
                    "answer": 1,
                    "explanation": "`memcmp(..., 3)` reads 3 bytes unconditionally; checking `cmd.n == 3` first proves 3 readable bytes exist and prevents prefix false-matches.",
                },
                {
                    "id": "c-m20-q3",
                    "kind": "predict",
                    "question": "What does `dispatch` print for input `\"len a  \"` (with two trailing spaces)?",
                    "options": ["3", "0", "1", "2"],
                    "answer": 2,
                    "explanation": "Trailing spaces are skipped as delimiters; the captured argument slice is `\"a\"` with length `1`.",
                },
                {
                    "id": "c-m20-q4",
                    "kind": "bug",
                    "question": "What happens when `dispatch` receives `\"say a b\"` (three tokens)?",
                    "options": ["Prints `a`", "Prints `b`", "Overwrites the first slot", "Rejected before dispatch (returns error 1)"],
                    "answer": 3,
                    "explanation": "When the scanner encounters the 3rd token (`b`), `a.used == 2` triggers an immediate error return without invoking any handler.",
                },
                {
                    "id": "c-m20-q5",
                    "kind": "predict",
                    "question": "What does the repaired starter print for `\" len  cat \"`?",
                    "options": ["3", "4", "7", "2"],
                    "answer": 0,
                    "explanation": "`a.slots[1]` borrows the exact 3 bytes of `\"cat\"`, and `length()` prints `s.n` = `3`.",
                },
            ],
            "syntax_drill": {
                "prompt": "Pass the argument length unchanged to printf.",
                "broken_code": CH20_BROKEN,
                "expected_stdout": "3\n",
            },
        },
    ]
