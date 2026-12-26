"""Deep C17 Chapters 5 & 6: Pointers & Double Indirection, Arrays & Pointer Arithmetic."""


def lessons():
    ch05_starter = r'''#include <stdio.h>

static void select_int(int **slot, int *target) {
    *slot = target;
}

int main(void) {
    int a = 4, b = 9;
    int *cursor = &a;
    select_int(&cursor, &b);
    *cursor = 12;
    printf("%d %d\n", a, b);
    return 0;
}
'''

    ch05_broken = r'''#include <stdio.h>

static void select_int(int **slot, int *target) {
    **slot = *target;
}

int main(void) {
    int a = 4, b = 9;
    int *cursor = &a;
    select_int(&cursor, &b);
    *cursor = 12;
    printf("%d %d\n", a, b);
    return 0;
}
'''

    ch05_body = r'''### 1. The Big Picture & Mental Model (From Zero)

Pause right here and smile — you have arrived at the chapter that turns programmers into **systems engineers**: **Pointers**. People make pointers sound terrifying only because they skip the physical picture. Once you draw RAM as numbered mailboxes, pointers become completely obvious — almost boringly concrete!

Let's lock in three rock-solid mental models.

#### Mental Model A: A Pointer Is Just a Mailbox Address Written on an Index Card
Remember our street of numbered 1-byte mailboxes from Chapter 1?
- When you declare `int x = 7;`, the computer reserves 4 mailboxes (say, `0x7ffd1000..0x7ffd1003`) and puts the integer `7` inside them.
- When you declare `int *p = &x;`, the computer reserves a **separate** set of mailboxes (8 bytes on a 64-bit CPU, say `0x7ffd1008..0x7ffd100F`) for the variable `p` itself! What sits inside `p`'s mailboxes? **The street address `0x7ffd1000`** — like writing `"Go to mailbox 0x7ffd1000"` on an index card!

Now the two pointer symbols become effortless to read out loud:
- **`&x` ("address-of `x`"):** *"Look at `x`'s mailbox and tell me its street number (`0x7ffd1000`)."*
- **`*p` ("dereference `p`"):** *"Read the street number written on index card `p`, walk over to THAT mailbox, and open its door."*
  - Reading `*p` fetches the `7` sitting inside `x`.
  - Writing `*p = 9;` walks to `x`'s mailbox and replaces `7` with `9` — while `p` still holds `0x7ffd1000`!
  - Writing `p = NULL;` erases the index card `p` itself (`0x0000000000000000`) — leaving `x` untouched at `9`!

#### Mental Model B: Why Pointers Carry a *Type* (`int *` vs `char *`)
If every address on a 64-bit machine is just an 8-byte number, why can't C just have one generic `pointer` type? Because when you open mailbox `0x7ffd1000` with `*p`, the CPU needs to know **how many neighboring bytes to read** and **how to interpret them**:
- Dereferencing an `int *` reads **4 bytes** and decodes a signed 32-bit integer.
- Dereferencing an `unsigned char *` reads **1 single byte** (`0..255`). In fact, C17 explicitly grants you permission to inspect the raw bytes of *any* initialized object through an `unsigned char *`!
- A `void *` is an untyped address — you can hold it or pass it (e.g., to `printf("%p", (void *)p)`), but you **cannot** dereference `*vp` until you convert it to a concrete object pointer type.

#### Mental Model C: Double Indirection (`int **`) Is an Index Card Pointing to Another Index Card
Suppose `main` has `int *cursor = &a;` and wants a helper function `select_int` to **redirect `cursor` so it points to `b` instead of `a`**.
Remember Chapter 4: C passes everything by value! If you pass `cursor` (`int *`), the helper only gets a **photocopy** of the index card — erasing the photocopy never changes `main`'s index card!
So what do you pass? The **address of `cursor` itself**: `&cursor`, whose type is **`int **`** (*"a pointer to an `int *`"*).
- `slot` holds `&cursor` (the address of `main`'s index card).
- `*slot` opens `main`'s index card (`cursor`) — so `*slot = target;` writes `&b` directly onto `main`'s index card!
- `**slot` hops *twice* (index card → index card → `int a`) and touches the integer `a` instead of redirecting `cursor`!

---

### 2. Under the Hood: Bytes, Addresses & Hardware Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A pointer `p` is an index card with `x`'s mailbox number written on it: opening the mailbox (`*p = 9`) changes what sits inside `x`, whereas erasing the card (`p = NULL`) only blanks the card and leaves `x` alone. To let a helper rewrite *your* index card (`cursor`), you hand it a second index card (`slot`) pointing to your first index card—one hop (`*slot`) changes your card, while two hops (`**slot`) would open the wrong mailbox!
>
> - **Walking to the address on card `p` and swapping the number inside** → **`dereference` (`*p = 9`)**: Follows the 8-byte address stored in `p` (`0x00007ffd1000`) to overwrite `x`'s 4 bytes while `p` keeps holding `&x`.
> - **Wiping the address written on card `p` to all zeros** → **`pointer reassignment` (`p = NULL`)**: Zeroes the 8 bytes of `p` itself without touching the integer `9` stored in `x`.
> - **Using card #2 to rewrite which mailbox card #1 points to** → **`double indirection` (`int **slot`, `*slot = target`)**: One dereference (`*slot`) reaches `main`'s `cursor` and reseats it to `&b`, leaving `a` untouched.

Let's draw the exact 64-bit RAM bytes for both single indirection (`int *p`) and double indirection (`int **slot`) so you can *see* every byte move!

```text
DIAGRAM 1: Single Indirection (64-bit little-endian: sizeof(int)=4, sizeof(int *)=8)

  BEFORE: int x = 7; int *p = &x;
    0x7ffd1000..1003 (x: 4 bytes)        0x7ffd1008..100F (p: 8 bytes)
    +----+----+----+----+                +--------------------------------+
    | 07 | 00 | 00 | 00 |  <============ | 00 10 fd 7f 00 00 00 00        |
    +----+----+----+----+                +--------------------------------+
       value: 7                            value: 0x00007ffd1000 (&x)

  STEP 1: *p = 9;   (Follow p to 0x7ffd1000 and overwrite x!)
    0x7ffd1000..1003 (x: 4 bytes)        0x7ffd1008..100F (p: 8 bytes)
    +----+----+----+----+                +--------------------------------+
    | 09 | 00 | 00 | 00 |  <============ | 00 10 fd 7f 00 00 00 00        |
    +----+----+----+----+                +--------------------------------+
       value: 9  (CHANGED!)                value: STILL 0x00007ffd1000!

  STEP 2: p = NULL; (Erase index card p; x stays 9!)
    0x7ffd1000..1003 (x: 4 bytes)        0x7ffd1008..100F (p: 8 bytes)
    +----+----+----+----+                +--------------------------------+
    | 09 | 00 | 00 | 00 |                | 00 00 00 00 00 00 00 00        |
    +----+----+----+----+                +--------------------------------+
       value: STILL 9!                     value: NULL (points nowhere)

DIAGRAM 2: Double Indirection (select_int(&cursor, &b))

  BEFORE: select_int(&cursor, &b)
    slot   [ &cursor ] ---> cursor [ &a ] ---> a [ 4 ]
    target [ &b      ] ----------------------> b [ 9 ]

  EXECUTE: *slot = target;   (1 hop from slot reaches `cursor` itself!)
    slot   [ &cursor ] ---> cursor [ &b ] ---> b [ 9 ]      (a [ 4 ] untouched!)

  AFTER RETURN: *cursor = 12;
    cursor [ &b ] ---------------------------> b [ 12 ]     (a is 4, b is 12!)
```

#### Line-by-Line Hand-Trace Table (Double Indirection Starter)

| Step | Line | `a` | `b` | `cursor` | `slot` / `target` | Why |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `int a = 4, b = 9;` | `4` | `9` | — | — | Two 4-byte `int` objects live in `main`'s stack frame. |
| 2 | `int *cursor = &a;` | `4` | `9` | `&a` | — | `cursor` is an 8-byte pointer holding `a`'s address. |
| 3 | `select_int(&cursor, &b);` | `4` | `9` | `&a` | `slot=&cursor`, `target=&b` | Passes address of `cursor` (`int **`) and address of `b` (`int *`). |
| 4 | `*slot = target;` | `4` | `9` | `&b` | `slot=&cursor`, `target=&b` | One dereference `*slot` designates `main`'s `cursor` and redirects it to `&b`. |
| 5 | `*cursor = 12;` | `4` | `12` | `&b` | (frame popped) | Follows `cursor` to `b` and writes `12`; `a` stays `4`! |
| 6 | `printf("%d %d\n", a, b);` | `4` | `12` | `&b` | — | Prints `4 12`. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): `&`, `*`, `sizeof p` vs `sizeof *p`, and Raw Byte Inspection
Look at the second half of this program: by casting `&val` to `const unsigned char *`, you can literally peek inside the 4 raw bytes of `0x11223344` sitting in your CPU's RAM and verify endianness live!

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    int x = 7;
    int *p = &x;
    *p = 9;
    int points_to_x = (p == &x);
    p = NULL;

    printf("x=%d was_x=%d is_null=%d sizeof_int=%zu sizeof_ptr=%zu\n",
           x, points_to_x, p == NULL, sizeof *p, sizeof p);

    uint32_t sample = 0x11223344U;
    const unsigned char *bytes = (const unsigned char *)&sample;
    printf("raw bytes (low addr -> high addr): %02X %02X %02X %02X\n",
           bytes[0], bytes[1], bytes[2], bytes[3]);
    return 0;
}
// Output (on 64-bit little-endian):
// x=9 was_x=1 is_null=1 sizeof_int=4 sizeof_ptr=8
// raw bytes (low addr -> high addr): 44 33 22 11
```

**Try This Experiment:** Notice `sizeof *p` works even when `p == NULL`! Why didn't `sizeof *p` crash? Because `sizeof` inspects only the **compile-time type** of `*p` (`int`) and never dereferences `p` at runtime!

#### Walkthrough 2 (Subtle Twist): Reading `const` Pointers from the Inside Out
This trips up almost every student until they learn the **Right-to-Left (Clockwise) Rule**: start at the variable name and read **backward** toward the left:
- `const int *view;` → `view` is a **pointer** (`*`) to an **`int` that is `const`**. You CAN move `view = &b;`, you CANNOT write `*view = 5;`.
- `int *const fixed = &a;` → `fixed` is a **`const` pointer** (`*const`) to a mutable **`int`**. You CAN write `*fixed = 8;`, you CANNOT move `fixed = &b;`.
- `const int *const pin = &a;` → Neither the address nor the target can be changed through `pin`.

```c
#include <stdio.h>

int main(void) {
    int a = 2, b = 3;
    const int *view = &a;        /* Pointer can move; target read-only via view */
    int *const fixed = &a;       /* Pointer locked to &a; target writable via fixed */
    const int *const pin = &b;   /* Both pointer and target locked via pin */

    *fixed = 8;                  /* Mutates `a` through fixed -> view also sees 8! */
    printf("view_a=%d ", *view);

    view = &b;                   /* Legal: view itself is not const */
    printf("view_b=%d pin_b=%d\n", *view, *pin);
    return 0;
}
// Output: view_a=8 view_b=3 pin_b=3
```

**Try This Experiment:** Look at why `*view` printed `8` after `*fixed = 8;`. `const int *view` means *"I promise not to modify `a` through `view`"* — it does **not** magically freeze `a` if another writable pointer (`fixed`) modifies `a`!

#### Walkthrough 3 (Production): Safe Double Indirection (`int **`) for Re-seating Caller Pointers
Suppose you want a function that either points a caller's pointer to a chosen target or resets it safely to `NULL` after checking `slot != NULL`.

```c
#include <stdio.h>

static int redirect_cursor(int **slot, int *target) {
    if (slot == NULL) {
        return 0;               /* Caller failed to provide a valid pointer slot */
    }
    *slot = target;             /* Reseats caller's pointer (target may even be NULL) */
    return 1;
}

int main(void) {
    int left = 10, right = 25;
    int *active = &left;

    if (redirect_cursor(&active, &right) && active != NULL) {
        *active += 5;           /* Modifies `right` from 25 -> 30 */
    }
    printf("left=%d right=%d\n", left, right);

    redirect_cursor(&active, NULL);
    printf("cleared=%d\n", active == NULL);
    return 0;
}
// Output:
// left=10 right=30
// cleared=1
```

**Try This Experiment:** What would happen if `redirect_cursor` took `int *slot` instead of `int **slot` and executed `slot = target;`? Trace the stack frames: `slot` would change locally, then disappear on return, leaving `main`'s `active` still pointing at `left`!

---

### 4. Side-by-Side Comparisons & Famous Traps

#### Pointer Expressions at a Glance (`int x = 7; int *p = &x;`)

| Expression | Type | Meaning | Changes `x`? | Changes `p`? |
| --- | --- | --- | --- | --- |
| `p` | `int *` | Address stored inside `p` (`&x`) | No | No |
| `*p` | `int` | The `int` object at address `p` (`x`) | Yes if assigned (`*p = 9`) | No |
| `&p` | `int **` | Address of the pointer variable `p` itself | No | No |
| `sizeof p` | `size_t` | Size of the pointer variable (`8` on 64-bit) | No | No |
| `sizeof *p` | `size_t` | Size of the pointed-to type (`sizeof(int) == 4`) | No | No |

#### The Four `const` Combinations

| Declaration | Read Right-to-Left | `p = &other;` | `*p = 10;` |
| --- | --- | --- | --- |
| `int *p` | Mutable pointer to mutable `int` | Allowed | Allowed |
| `const int *p` | Mutable pointer to read-only `int` | Allowed | **Compile error** |
| `int *const p` | Fixed pointer to mutable `int` | **Compile error** | Allowed |
| `const int *const p` | Fixed pointer to read-only `int` | **Compile error** | **Compile error** |

> **Famous Trap + Official Fix #1: `int *p, q;` Declaration Illusion**
>
> ```text
> int *p, q;     /* TRAP! In C, '*' attaches to the declarator name, NOT to 'int'! */
>                /* p has type `int *`, while q is a plain `int`! */
> ```
> **Official Fix:** Declare one pointer per line (`int *p = NULL;` then `int *q = NULL;`) and place `*` next to the variable name so the syntax matches C's actual grammar.

> **Famous Trap + Official Fix #2: Returning the Address of a Local Stack Variable (Dangling Pointer)**
>
> ```text
> int *bad_factory(void) {
>     int local = 42;
>     return &local;   /* UNDEFINED BEHAVIOR! `local`'s stack frame dies on return! */
> }
> ```
> **Why:** Checking `p != NULL` only proves `p` is not zero — it does **NOT** prove the memory at `p` is still alive! Once `bad_factory` returns, the next function call overwrites that stack address with unrelated data, creating a silent time bomb (**dangling pointer**).
>
> **Official Fix:** Either write into a caller-provided out-pointer (`void make_val(int *out)`), return the value directly (`int make_val(void)`), or allocate on the heap with `malloc` (Chapter 9).

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** When hunting for the tallest kid in a line, first erase your winner card to blank (`NULL`) in case the line is empty, then start by pointing at kid #0 so even a line full of negative temperatures works without guessing a fake starting minimum.
>
> - **Simple Rule** → **Engineering Invariant**: Reject `out_max == NULL`, immediately clear `*out_max = NULL`, guard `arr == NULL || n == 0` before touching `arr[0]`, and publish a borrowed `const int *` whose lifetime stays bounded by the caller's array.
> - **What Breaks First** → **Real Failure Mode**: Reading `arr[0]` on an empty or `NULL` slice dereferences invalid memory, and initializing the running max to `0` instead of `&arr[0]` breaks on all-negative inputs like `{-50, -10, -30}`.

**Problem:** Write `find_max_ptr(const int *arr, size_t n, const int **out_max)` that locates the **largest** integer in `arr[0..n-1]` and reseats the caller's pointer `*out_max` to point directly at that winning element (using `const int **` so callers cannot accidentally mutate read-only data through the returned pointer).

#### Step 1: Define the Contract
- **Inputs:** `const int *arr`, count `size_t n`, output slot `const int **out_max`.
- **Outputs:** Returns `1` and sets `*out_max` to point to the first occurrence of the maximum element; returns `0` and sets `*out_max = NULL` (if `out_max != NULL`) when `arr == NULL` or `n == 0`.
- **Lifetime Invariant:** `*out_max` borrows an address inside the caller's `arr` — valid for as long as `arr` stays alive.

#### Step 2: Edge-Case Interrogation
1. `out_max == NULL` → cannot even set `*out_max = NULL`; return `0` immediately.
2. `arr == NULL` or `n == 0` → set `*out_max = NULL`, return `0` (never dereference `arr[0]`!).
3. `n == 1` → `best` starts at `&arr[0]`, loop doesn't run, `*out_max = &arr[0]`, return `1`.
4. All negative numbers (e.g. `{-50, -10, -30}`) → initializing `best = &arr[0]` instead of a fake `0` handles all-negative arrays effortlessly!

#### Step 3: Plain-English Plan & Hand-Trace Table
1. If `out_max == NULL`, return `0`.
2. Initialize `*out_max = NULL` (clean fail-safe state).
3. If `arr == NULL || n == 0`, return `0`.
4. Set `const int *best = &arr[0];`.
5. For `i = 1` to `n - 1`: if `arr[i] > *best`, set `best = &arr[i];`.
6. Commit `*out_max = best;` and return `1`.

| Step | `i` | `arr[i]` | `*best` | `arr[i] > *best`? | `best` points to |
| --- | --- | --- | --- | --- | --- |
| init | — | — | `-50` | — | `&arr[0]` (`-50`) |
| 1 | `1` | `-10` | `-50` | Yes | `&arr[1]` (`-10`) |
| 2 | `2` | `-30` | `-10` | No | `&arr[1]` (`-10`) |
| 3 | `3` | `-10` | `-10` | No (keeps first) | `&arr[1]` (`-10`) |

#### Step 4: Annotated Clean Runnable C17 Code

```c
#include <stddef.h>
#include <stdio.h>

static int find_max_ptr(const int *arr, size_t n, const int **out_max) {
    if (out_max == NULL) {
        return 0;                       /* No valid slot to write the result */
    }
    *out_max = NULL;                    /* Always leave caller slot clean on failure */
    if (arr == NULL || n == 0) {
        return 0;                       /* Never dereference empty or NULL input */
    }

    const int *best = &arr[0];          /* Handles all-negative arrays cleanly */
    for (size_t i = 1; i < n; ++i) {
        if (arr[i] > *best) {
            best = &arr[i];             /* Reseat local pointer to newer maximum */
        }
    }
    *out_max = best;                    /* Publish borrowed address to caller */
    return 1;
}

int main(void) {
    const int temps[] = {-50, -10, -30, -10};
    const int *peak = NULL;

    if (find_max_ptr(temps, 4, &peak)) {
        printf("peak_val=%d peak_index=%td\n", *peak, peak - temps);
    }
    int empty_ok = find_max_ptr(temps, 0, &peak);
    printf("empty_ok=%d peak_is_null=%d\n", empty_ok, peak == NULL);
    return 0;
}
// Output:
// peak_val=-10 peak_index=1
// empty_ok=0 peak_is_null=1
```

#### Step 5: Scientific Debugging Habit
If your program prints `"Segmentation fault (core dumped)"`, compile with `-g -fsanitize=address,undefined` and re-run. ASan will tell you **the exact line that dereferenced NULL or a dead stack address**, eliminating guesswork in seconds!

---

### 6. Build-It-Yourself Mini-Project Lab

**Project: Double-Indirection Cursor Switchboard**
Build a pointer switchboard where a helper function redirects a caller's active cursor from `a` to `b` via `int **`, then updates the selected target.

**Starter Blueprint** (already loaded in the editor):
```c
#include <stdio.h>

static void select_int(int **slot, int *target) {
    *slot = target;
}

int main(void) {
    int a = 4, b = 9;
    int *cursor = &a;
    select_int(&cursor, &b);
    *cursor = 12;
    printf("%d %d\n", a, b);
    return 0;
}
// Output: 4 12
```

- **Level 1 · Core:** Run the starter (`4 12`). Now comment out `select_int(&cursor, &b);` and predict the output (`12 9`). Then call `select_int(&cursor, &a);` a second time right before `*cursor = 12;` and confirm only the last target receives the write.
- **Level 2 · Edge-Case Armor:** Add a `NULL` guard inside `select_int` (`if (!slot) return;`) and write a `swap_ints(int *x, int *y)` helper that swaps two integers in place (checking `x && y`).
- **Level 3 · Senior Engineer Upgrade:** Write `void swap_ptrs(int **p1, int **p2)` that swaps **which variables** two pointers `cursor_a` and `cursor_b` point to, *without* modifying the integer values inside `a` and `b`! Print both `*cursor_a`, `*cursor_b` and `a`, `b` before and after.

**Repair exercise**

Fix the assignment inside `select_int` so `main`'s `cursor` is redirected to point at `b` instead of overwriting `a`'s integer value.

```c
#include <stdio.h>

static void select_int(int **slot, int *target) {
    **slot = *target;
}

int main(void) {
    int a = 4, b = 9;
    int *cursor = &a;
    select_int(&cursor, &b);
    *cursor = 12;
    printf("%d %d\n", a, b);
    return 0;
}
```

**Target stdout**

```text
4 12
```

**Verify the repair**

```sh
gcc -std=c17 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined lab.c -o lab
./lab
```

**Hint & Reasoning:** `**slot = *target` follows *two* arrows (from `slot` to `cursor` to `a`), copying `9` into `a` while leaving `cursor` stuck pointing at `a` (so `*cursor = 12` overwrites `a` to `12` and prints `12 9`). Replacing `**slot = *target` with `*slot = target` updates `cursor` itself to `&b`.
'''

    ch05 = {
        "id": "c-05-pointers-memory",
        "order": 45,
        "language": "c",
        "module": 5,
        "phase": 1,
        "phase_title": "Phase 1 · Pointers, Memory & Data Layout",
        "day": 1,
        "sprint_minutes": 45,
        "title": "Memory as bytes, typed pointers and double indirection",
        "summary": "Picture pointers as real address-bearing objects in RAM, master const qualification levels, and use double indirection (int **) to reseat caller pointers.",
        "body_md": ch05_body,
        "builtins": [
            {"name": "& (address-of)", "signature": "int *p = &x;", "summary": "Obtains the memory address of object x as a typed pointer."},
            {"name": "* (indirection)", "signature": "*p = 9;", "summary": "Dereferences a valid live pointer to read or write its pointed-to object."},
            {"name": "const T *p", "signature": "const int *view = &a;", "summary": "Mutable pointer to read-only target; view can move but cannot write *view."},
            {"name": "T *const p", "signature": "int *const fixed = &a;", "summary": "Fixed pointer initialized once; target remains writable through *fixed."},
            {"name": "T **slot", "signature": "void select(int **slot, int *t);", "summary": "Pointer to a pointer, allowing a callee to reseat a caller's pointer variable."},
            {"name": "unsigned char *", "signature": "(const unsigned char *)&obj", "summary": "C17-sanctioned byte view for inspecting any initialized object's raw representation."},
            {"name": "NULL", "signature": "int *p = NULL;", "summary": "Null pointer constant from <stddef.h>/<stdio.h> representing no target; never dereference."},
        ],
        "starter": ch05_starter,
        "syntax_drill": {
            "prompt": "Fix the assignment inside select_int so the caller's cursor points to b instead of overwriting a.",
            "broken_code": ch05_broken,
            "expected_stdout": "4 12\n",
        },
        "quiz": [
            {
                "id": "c-m05-q1",
                "kind": "concept",
                "question": "If p has type int *, what is the type of the expression &p?",
                "options": ["int", "int *", "int **", "void *"],
                "answer": 2,
                "explanation": "Taking the address of an int * adds one level of indirection, yielding int **.",
            },
            {
                "id": "c-m05-q2",
                "kind": "concept",
                "question": "Which declaration allows writing *p = 2 (on a non-const target) while preventing p from being redirected to another variable?",
                "options": ["const int *p", "int *const p", "const int *const p", "const *int p"],
                "answer": 1,
                "explanation": "Reading right-to-left, int *const p is a constant pointer to a mutable int.",
            },
            {
                "id": "c-m05-q3",
                "kind": "concept",
                "question": "Does checking if (p != NULL) guarantee that dereferencing *p is safe?",
                "options": ["Always", "Only for int pointers", "No — p could still be dangling, uninitialized, or out of bounds", "Yes, if compiled with -O1"],
                "answer": 2,
                "explanation": "A non-null test rules out only NULL; an object's lifetime may have ended (dangling pointer) or the address may be invalid.",
            },
            {
                "id": "c-m05-q4",
                "kind": "concept",
                "question": "For int *p = NULL;, what does sizeof *p measure?",
                "options": ["The size of an int (e.g. 4 bytes)", "The size of a pointer (e.g. 8 bytes)", "It crashes by dereferencing NULL", "Zero"],
                "answer": 0,
                "explanation": "sizeof inspects only the static type of *p (which is int) at compile time without dereferencing p.",
            },
            {
                "id": "c-m05-q5",
                "kind": "concept",
                "question": "Inside select_int(int **slot, int *target), why does *slot = target redirect main's cursor while **slot = *target does not?",
                "options": ["*slot designates main's cursor pointer itself, whereas **slot designates the int cursor currently points to", "Both do the exact same thing", "**slot frees the old pointer", "target is a double pointer"],
                "answer": 0,
                "explanation": "One dereference (*slot) accesses main's pointer variable cursor; two dereferences (**slot) reach through cursor into the int a.",
            },
        ],
    }

    # ════════════════════════════════════════════════════════════════════════
    # CHAPTER 6: Contiguous arrays, pointer arithmetic and restrict
    # ════════════════════════════════════════════════════════════════════════
    ch06_starter = r'''#include <stddef.h>
#include <stdio.h>

static void copy_plus_one(int *restrict dst,
                          const int *restrict src, size_t n) {
    for (size_t i = 0; i < n; ++i) {
        dst[i] = *(src + i) + 1;
    }
}

int main(void) {
    int src[] = {2, 4, 6};
    int dst[3];
    copy_plus_one(dst, src, sizeof src / sizeof src[0]);
    printf("%d %d %d\n", dst[0], dst[1], dst[2]);
    return 0;
}
'''

    ch06_broken = r'''#include <stddef.h>
#include <stdio.h>

static void copy_plus_one(int *restrict dst,
                          const int *restrict src, size_t n) {
    for (size_t i = 0; i < n; ++i) {
        dst[i] = *src + 1;
    }
}

int main(void) {
    int src[] = {2, 4, 6};
    int dst[3];
    copy_plus_one(dst, src, sizeof src / sizeof src[0]);
    printf("%d %d %d\n", dst[0], dst[1], dst[2]);
    return 0;
}
'''

    ch06_body = r'''### 1. The Big Picture & Mental Model (From Zero)

Now that you can picture a single variable and a pointer to it, imagine storing **1,000 sensor readings** back to back in RAM. You wouldn't create 1,000 separate variables (`r0`, `r1`, ...). You declare a **C array**: `int a[4] = {2, 4, 6, 8};`.

Let's master the four mental models that unlock arrays, pointer arithmetic, 2D matrices, and `restrict`.

#### Mental Model A: An Array Is a Row of Connected Townhomes (Zero Gaps!)
Picture 4 identical townhomes built wall-to-wall on one block with **zero alleyway between them**.
- Every townhome has the exact same width (`sizeof(int) == 4` bytes).
- So the whole block occupies `4 * 4 = 16` contiguous bytes — no metadata header, no hidden length field!
- Want to jump straight to townhome #2? Multiply `2 * 4` bytes and add to the starting street address. That's why array indexing `a[i]` takes **O(1) constant time** — a single CPU instruction!

#### Mental Model B: Pointer Arithmetic Counts *Houses*, Not *Feet*!
This is one of the most elegant ideas in C:
If `p` is an `int *` pointing to townhome #0 (address `0x1000`), what address is **`p + 1`**?
It is **NOT** `0x1001`! Because `p` knows it points to 4-byte `int`s, **`p + 1` automatically adds `1 * sizeof(int) = 4` bytes**, landing cleanly at `0x1004` (townhome #1)!
- `p + i` lands at address `(byte_addr of p) + i * sizeof(*p)`.
- In fact, the C standard literally **defines** square brackets `p[i]` as shorthand for **`*(p + i)`**!
- Subtracting two pointers into the *same* array (`end - start`) returns how many **elements** apart they are, with signed type **`ptrdiff_t`** (from `<stddef.h>`, printed with `%td`).

#### Mental Model C: Array Decay — Handing Out Only House #0's Address
Here is the #1 fact about C arrays that surprises newcomers: **an array is NOT a pointer — yet in almost every expression, an array's name automatically converts ("decays") into a pointer to its first element (`&a[0]`)!**
When you pass `a` to a function `sum(a, 4)`:
- Only the address of townhome #0 arrives — the **length `4` is forgotten during decay**! That's why every C array function MUST take `(const int *a, size_t n)` together.
- There are only **three** places where an array does **NOT** decay:
  1. `sizeof a` (in the declaring scope) → measures all `16` bytes of the whole block!
  2. `&a` → returns a pointer to the **entire 4-int array**, type `int (*)[4]` (adding `+1` to `&a` leaps all **16 bytes** past the whole block!).
  3. Initializing a `char` array with a string literal (`char s[] = "hi";`).

#### Mental Model D: `restrict` — The "No Overlapping Painters" Contract
Suppose you write `copy_plus_one(int *dst, const int *src, size_t n)`. Without `restrict`, the compiler worries: *"Wait — what if the caller passed overlapping slices of the same array so writing `dst[0]` changes `src[1]`?"* That paranoia forces the compiler to re-read `src` slowly from memory every iteration.
Adding **`restrict`** (`int *restrict dst, const int *restrict src`) is your solemn promise to the compiler: *"Every byte modified through `dst` during this call will NOT also be accessed through `src`."* That lets the compiler unleash full CPU vectorization (SIMD) safely — as long as YOU keep your promise and pass disjoint ranges!

---

### 2. Under the Hood: Bytes, Addresses & Hardware Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** An array is a row of wall-to-wall townhomes where stepping `+1` automatically strides one full house width (`4` bytes), while taking `&a + 1` leaps past the *entire block* (`16` bytes) to the sidewalk right after the last door—you may stand on that sidewalk to stop your walk, but you may never knock on it! A 2D grid lays row 0 and row 1 flat in one straight line, so stepping `rows + 1` leaps a full 3-house row (`12` bytes) at once.
>
> - **The sidewalk edge right after the last townhome** → **`one-past-the-end sentinel` (`a + n`)**: Forming `a + 4` and comparing `p < end` is legal C17, but dereferencing `*(a + 4)` or forming `a + 5` / `a - 1` is Undefined Behavior.
> - **Stepping by one house vs leaping the whole block** → **`scaled pointer arithmetic` (`a + 1` vs `&a + 1`)**: Decayed `a` (`int *`) steps `+4` bytes, whereas `&a` (`int (*)[4]`) steps `+16` bytes past all four elements.
> - **Flattening rows end-to-end along one street** → **`row-major 2D layout` (`int (*rows)[3]`)**: `grid[2][3]` stores row 0 then row 1 contiguously so `rows + 1` advances by `3 * sizeof(int)` (`12` bytes).

Look closely at the exact byte addresses of a 1D array `int a[4]` (including its legal **one-past-the-end sentinel** `a + 4`) and a 2D array `int grid[2][3]` laid out flat in **row-major order** (row 0 completely first, then row 1 immediately after):

```text
DIAGRAM 1: 1D Contiguous Array + One-Past-the-End Sentinel (4-byte int)

  int a[4] = {2, 4, 6, 8};

  Address:   0x7ffd1000   0x7ffd1004   0x7ffd1008   0x7ffd100C   0x7ffd1010
             +------------+------------+------------+------------+
  RAM:       |     2      |     4      |     6      |     8      | (NOT ours!)
             +------------+------------+------------+------------+
             ^            ^            ^            ^            ^
             a (a+0)      a+1          a+2          a+3          a+4 (end)
             |                                                   |
             |<----------- end - a == 4 elements --------------->|
                                                                 ^
             LEGAL to form `a + 4` and compare `p < end`.
             ILLEGAL (UB!) to dereference `*(a + 4)` or form `a + 5` or `a - 1`!

  Compare `a + 1` vs `&a + 1`:
    a  has type `int *`      -->  a + 1   = 0x7ffd1004  (+4 bytes, next element)
    &a has type `int (*)[4]` -->  &a + 1  = 0x7ffd1010  (+16 bytes, past WHOLE array!)

DIAGRAM 2: 2D Array in RAM — Flat Row-Major Layout (`int grid[2][3]`)

  int grid[2][3] = { {1, 2, 3}, {4, 5, 6} };

  Offset:    +0    +4    +8    +12   +16   +20
            +-----+-----+-----+-----+-----+-----+
  RAM:      |  1  |  2  |  3  |  4  |  5  |  6  |
            +-----+-----+-----+-----+-----+-----+
            |<---- row 0 ---->|<---- row 1 ---->|
            ^                 ^
            rows (rows+0)     rows+1  (jumps +12 bytes = 3 ints!)
                              ^           ^
                              rows[1][0]  *(*(rows + 1) + 2) == 6
```

#### Line-by-Line Hand-Trace Table (`copy_plus_one` Starter)

| Step | Line | `i` | `src + i` | `*(src + i)` | `dst` contents | Why |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `sizeof src / sizeof src[0]` | — | — | — | `[?, ?, ?]` | Evaluated in `main` BEFORE decay: `12 / 4 = 3`. |
| 2 | Enter `copy_plus_one(dst, src, 3)` | — | `&src[0]` | — | `[?, ?, ?]` | `dst` and `src` are disjoint buffers (satisfies `restrict`). |
| 3 | `i = 0`: `dst[0] = *(src + 0) + 1;` | `0` | `&src[0]` | `2` | `[3, ?, ?]` | Reads `2`, writes `2 + 1 = 3` into `dst[0]`. |
| 4 | `i = 1`: `dst[1] = *(src + 1) + 1;` | `1` | `&src[1]` | `4` | `[3, 5, ?]` | `src + 1` advances by `sizeof(int)` (4 bytes) to `4`. |
| 5 | `i = 2`: `dst[2] = *(src + 2) + 1;` | `2` | `&src[2]` | `6` | `[3, 5, 7]` | `src + 2` advances by `8` bytes to `6`, writes `7`. |
| 6 | `i = 3 < 3` fails → return | `3` | — | — | `[3, 5, 7]` | Loop stops safely; `main` prints `3 5 7`. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Array Count Before Decay, Sentinel Loop & `ptrdiff_t`
Watch how `for (const int *p = a; p < end; ++p)` walks across an array without even needing an index `i`, stopping cleanly at the one-past-the-end sentinel `end = a + n` without ever dereferencing `end`!

```c
#include <stddef.h>
#include <stdio.h>

int main(void) {
    int a[] = {2, 4, 6, 8};
    size_t n = sizeof a / sizeof a[0];     /* MUST compute before decay! */
    const int *end = a + n;                /* Legal one-past sentinel; never dereference */

    int sum = 0;
    for (const int *p = a; p < end; ++p) {
        sum += *p;
    }

    ptrdiff_t count = end - a;             /* Element distance (4), NOT byte distance (16)! */
    printf("third=%d count=%td sum=%d\n", *(a + 2), count, sum);
    return 0;
}
// Output: third=6 count=4 sum=20
```

**Try This Experiment:** Print `(const char *)end - (const char *)a` using `%td`. Why does casting to `const char *` give `16` (bytes) while `end - a` gives `4` (ints)?

#### Walkthrough 2 (Subtle Twist): Preserving 2D Row Width Across Function Calls
A 2D array `int grid[2][3]` does **NOT** decay to `int **`! It decays to **`int (*)[3]`** (*"pointer to an array of 3 ints"*), because the compiler needs to know the row width (`3`) so `rows + 1` jumps `3 * sizeof(int) = 12` bytes to reach row 1!

```c
#include <stddef.h>
#include <stdio.h>

/* Parameter `int rows[][3]` is identical to `int (*rows)[3]` */
static int sum_grid(size_t num_rows, const int rows[][3]) {
    int total = 0;
    for (size_t r = 0; r < num_rows; ++r) {
        for (size_t c = 0; c < 3; ++c) {
            total += rows[r][c];
        }
    }
    return total;
}

int main(void) {
    const int grid[2][3] = {
        {1, 2, 3},
        {4, 5, 6}
    };
    const int (*rows)[3] = grid;    /* Pointer to a read-only 3-int row */
    printf("r1c0=%d r1c2=%d sum=%d\n",
           rows[1][0], *(*(rows + 1) + 2), sum_grid(2, grid));
    return 0;
}
// Output: r1c0=4 r1c2=6 sum=21
```

**Try This Experiment:** Notice the parentheses in `int (*rows)[3]`. Without parentheses, `int *rows[3]` means an **array of 3 `int *` pointers** — a totally different type!

#### Walkthrough 3 (Production): Disjoint Array Pipeline with `restrict`
Using `restrict` on disjoint input/output arrays communicates an explicit non-aliasing contract to both human reviewers and the optimizing compiler.

```c
#include <stddef.h>
#include <stdio.h>

static void scale_and_bias(int *restrict dst,
                           const int *restrict src,
                           size_t n, int scale, int bias) {
    for (size_t i = 0; i < n; ++i) {
        dst[i] = src[i] * scale + bias;
    }
}

int main(void) {
    const int raw[] = {10, 20, 30, 40};
    int calibrated[4];
    size_t n = sizeof raw / sizeof raw[0];

    scale_and_bias(calibrated, raw, n, 2, 5);
    printf("%d %d %d %d\n",
           calibrated[0], calibrated[1], calibrated[2], calibrated[3]);
    return 0;
}
// Output: 25 45 65 85
```

**Try This Experiment:** Suppose you wanted to transform an array **in place** (`scale_and_bias(buf, buf, n, ...)`). Would passing the same `buf` for both `dst` and `src` violate `restrict`? **YES!** Never call a `restrict` function with overlapping modified spans — write a separate in-place function `scale_in_place(int *buf, size_t n, ...)` instead.

---

### 4. Side-by-Side Comparisons & Famous Traps

#### Array Expressions Compared (`int a[4] = {2, 4, 6, 8};`)

| Expression | Type | Value / Meaning | Adding `+ 1` Advances By |
| --- | --- | --- | --- |
| `a` (in most expressions) | `int *` (after decay) | Address of `a[0]` | `sizeof(int)` (`4` bytes) |
| `&a[0]` | `int *` | Address of `a[0]` | `sizeof(int)` (`4` bytes) |
| `&a` | `int (*)[4]` | Address of the **whole** array | `4 * sizeof(int)` (`16` bytes!) |
| `sizeof a` | `size_t` | Total array size (`16` bytes) in declaring scope | N/A |
| `a + 4` | `int *` | One-past-the-end sentinel (valid address, **no read/write**) | `a + 5` is **Undefined Behavior!** |

#### Two Look-Alike Declarations That Mean Totally Different Things

| Declaration | Meaning | Size of Variable (64-bit) |
| --- | --- | --- |
| `int (*rows)[3]` | **One pointer** to a row of 3 `int`s | `8` bytes (one pointer) |
| `int *rows[3]` | **An array of 3 pointers**, each pointing to an `int` | `24` bytes (three pointers) |

> **Famous Trap + Official Fix #1: Computing `sizeof arr / sizeof arr[0]` Inside a Function**
>
> ```text
> void print_all(int arr[10]) {           /* C silently rewrites `int arr[10]` to `int *arr`! */
>     size_t n = sizeof arr / sizeof arr[0];  /* BUG! On 64-bit: 8 / 4 == 2, NOT 10! */
> }
> ```
> **Why:** Even though you wrote `[10]` in the parameter list, C adjusts array parameters to plain pointers (`int *arr`). Inside `print_all`, `sizeof arr` returns the size of a **pointer** (`8` bytes), silently truncating your loop to only 2 iterations!
>
> **Official Fix:** Always compute `sizeof a / sizeof a[0]` in the scope where the array was declared, and pass `(const int *arr, size_t n)` explicitly.

> **Famous Trap + Official Fix #2: Double-Scaling Pointer Arithmetic**
>
> ```text
> int *p = a;
> int val = *(p + 2 * sizeof(int));   /* BUG! Advances 2 * 4 = 8 INTs = 32 bytes (out of bounds!) */
> ```
> **Why:** C already multiplies your integer offset by `sizeof(*p)`. Multiplying by `sizeof(int)` yourself scales it **twice** and sends your read flying straight off the end of the array!
>
> **Official Fix:** Add the element index directly (`*(p + 2)` or `p[2]`). Only use raw byte offsets on `unsigned char *` / `char *` pointers.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** To reverse a row of blocks from both ends inward, two hands start at the first and last block and swap until they meet—but if there are fewer than 2 blocks, you don't even lift your hands, because reaching for block `0 - 1` would step off the table before the game starts!
>
> - **Simple Rule** → **Engineering Invariant**: Return early whenever `arr == NULL || n < 2` so `hi = arr + (n - 1)` is only computed when `n >= 2`, keeping both `lo` and `hi` strictly inside `[arr, arr + n]` at every step.
> - **What Breaks First** → **Real Failure Mode**: Computing `arr + n - 1` when `n == 0` forms the illegal out-of-bounds pointer `arr - 1` (Undefined Behavior in C17 even if the `while (lo < hi)` loop body never executes).

**Problem:** Write an in-place array reverser `reverse_ints(int *arr, size_t n)` using the classic **two-pointer inward walk** (`lo` and `hi`), making sure it never forms an out-of-bounds pointer (like `arr - 1`) even when `n == 0` or `n == 1`!

#### Step 1: Define the Contract
- **Inputs:** Mutable buffer `int *arr`, length `size_t n`.
- **Outputs:** Reverses `arr[0..n-1]` in place; does nothing safely when `arr == NULL` or `n < 2`.
- **Pointer-Safety Invariant:** Every pointer ever constructed stays strictly inside `[arr, arr + n]` (never `arr - 1`!).

#### Step 2: Edge-Case Interrogation
1. `n == 0`: If you naively wrote `int *hi = arr + n - 1;`, when `n == 0` that evaluates `arr - 1` — **Undefined Behavior** even if you never dereference it!
   - **Cure:** Check `if (arr == NULL || n < 2) return;` FIRST!
2. `n == 1`: Already reversed; early return avoids all work.
3. Even `n` (`{10, 20, 30, 40}`): `lo` and `hi` cross cleanly (`lo` passes `hi` after 2 swaps).
4. Odd `n` (`{10, 20, 30}`): `lo` and `hi` meet at the middle element (`20`) and stop (`lo < hi` becomes false).

#### Step 3: Plain-English Plan & Hand-Trace Table
1. Guard `if (arr == NULL || n < 2) return;`.
2. Set `int *lo = arr;` and `int *hi = arr + (n - 1);` (safe because `n >= 2`).
3. While `lo < hi`: swap `*lo` and `*hi`, then `++lo; --hi;`.

| Iteration | `lo - arr` | `hi - arr` | `lo < hi`? | Swap | Array state |
| --- | --- | --- | --- | --- | --- |
| Start | `0` | `3` | Yes | `10 <-> 40` | `[40, 20, 30, 10]` |
| Next | `1` | `2` | Yes | `20 <-> 30` | `[40, 30, 20, 10]` |
| End | `2` | `1` | No (`2 < 1` false) | stop | `[40, 30, 20, 10]` |

#### Step 4: Annotated Clean Runnable C17 Code

```c
#include <stddef.h>
#include <stdio.h>

static void reverse_ints(int *arr, size_t n) {
    if (arr == NULL || n < 2) {
        return;                         /* Prevents forming invalid pointer `arr - 1` */
    }
    int *lo = arr;
    int *hi = arr + (n - 1);            /* Safe: n >= 2 guarantees hi >= arr + 1 */
    while (lo < hi) {
        int tmp = *lo;
        *lo = *hi;
        *hi = tmp;
        ++lo;
        --hi;
    }
}

int main(void) {
    int data[] = {10, 20, 30, 40};
    size_t n = sizeof data / sizeof data[0];
    reverse_ints(data, n);
    printf("even: %d %d %d %d\n", data[0], data[1], data[2], data[3]);

    int solo[] = {99};
    reverse_ints(solo, 1);
    reverse_ints(NULL, 0);
    printf("solo: %d\n", solo[0]);
    return 0;
}
// Output:
// even: 40 30 20 10
// solo: 99
```

#### Step 5: Scientific Debugging Habit
Compile with `-fsanitize=address,undefined` whenever working with pointer arithmetic: ASan inserts invisible **redzones** around every stack and heap array, catching even a 1-element out-of-bounds read/write (`a[4]` or `a[-1]`) instantly!

---

### 6. Build-It-Yourself Mini-Project Lab

**Project: Disjoint Sensor Array Transformer**
Transform a contiguous source array into a disjoint destination array using `restrict` and pointer arithmetic, respecting array decay boundaries.

**Starter Blueprint** (already loaded in the editor):
```c
#include <stddef.h>
#include <stdio.h>

static void copy_plus_one(int *restrict dst,
                          const int *restrict src, size_t n) {
    for (size_t i = 0; i < n; ++i) {
        dst[i] = *(src + i) + 1;
    }
}

int main(void) {
    int src[] = {2, 4, 6};
    int dst[3];
    copy_plus_one(dst, src, sizeof src / sizeof src[0]);
    printf("%d %d %d\n", dst[0], dst[1], dst[2]);
    return 0;
}
// Output: 3 5 7
```

- **Level 1 · Core:** Run the starter (`3 5 7`). Replace `*(src + i)` with `src[i]` to verify they produce identical results. Then add a 4th element `8` to `src` — remember to grow `dst` to `dst[4]` too so you never write past `dst`!
- **Level 2 · Edge-Case Armor:** Rewrite the loop inside `copy_plus_one` using a sentinel pointer `const int *end = src + n;` and `while (src < end) { *dst++ = *src++ + 1; }` (after guarding `if (!dst || !src) return;`).
- **Level 3 · Senior Engineer Upgrade:** Add a 2D `int matrix[2][3]` and write a function `void transpose_2x3(int dst[3][2], const int src[2][3])` that preserves exact row widths and prints the transposed 3×2 matrix.

**Repair exercise**

Read the matching source element on each iteration (`*(src + i)`) instead of reading element zero every time.

```c
#include <stddef.h>
#include <stdio.h>

static void copy_plus_one(int *restrict dst,
                          const int *restrict src, size_t n) {
    for (size_t i = 0; i < n; ++i) {
        dst[i] = *src + 1;
    }
}

int main(void) {
    int src[] = {2, 4, 6};
    int dst[3];
    copy_plus_one(dst, src, sizeof src / sizeof src[0]);
    printf("%d %d %d\n", dst[0], dst[1], dst[2]);
    return 0;
}
```

**Target stdout**

```text
3 5 7
```

**Verify the repair**

```sh
gcc -std=c17 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined lab.c -o lab
./lab
```

**Hint & Reasoning:** `*src` always dereferences `src[0]` (`2`), so `*src + 1` writes `3` into every destination slot (`3 3 3`). Advancing the pointer before dereferencing — `*(src + i)` (or `src[i]`) — reads elements `2`, `4`, and `6` in turn.
'''

    ch06 = {
        "id": "c-06-arrays-arithmetic",
        "order": 46,
        "language": "c",
        "module": 6,
        "phase": 1,
        "phase_title": "Phase 1 · Pointers, Memory & Data Layout",
        "day": 1,
        "sprint_minutes": 45,
        "title": "Contiguous arrays, pointer arithmetic and restrict",
        "summary": "Compute array counts before decay, scale pointer arithmetic cleanly by element size, preserve 2D row widths, and reason about non-overlapping spans with restrict.",
        "body_md": ch06_body,
        "builtins": [
            {"name": "array count", "signature": "sizeof a / sizeof a[0]", "summary": "Computes element count in the declaring scope BEFORE the array decays to a pointer."},
            {"name": "subscript p[i]", "signature": "p[i] == *(p + i)", "summary": "Advances p by i * sizeof(*p) bytes and dereferences element i."},
            {"name": "one-past sentinel", "signature": "int *end = a + n;", "summary": "Legal loop boundary pointer one element past the array; compare only, never dereference."},
            {"name": "ptrdiff_t", "signature": "ptrdiff_t d = end - start;", "summary": "Signed element distance between two pointers into the same array (<stddef.h>, print with %td)."},
            {"name": "row pointer", "signature": "int (*rows)[3]", "summary": "Pointer to an array of 3 ints; adding 1 strides forward by a full 3-int row."},
            {"name": "restrict", "signature": "int *restrict dst", "summary": "Contract promising modified objects reached through dst are not aliased via another pointer."},
        ],
        "starter": ch06_starter,
        "syntax_drill": {
            "prompt": "Read the matching source element on each iteration instead of always reading element zero.",
            "broken_code": ch06_broken,
            "expected_stdout": "3 5 7\n",
        },
        "quiz": [
            {
                "id": "c-m06-q1",
                "kind": "concept",
                "question": "If p has type int *, how far forward in memory does p + 2 advance?",
                "options": ["Two bits", "Two pointer objects", "Two ints (2 * sizeof(int) bytes)", "Two bytes always"],
                "answer": 2,
                "explanation": "Pointer arithmetic scales automatically by the size of the pointed-to element type.",
            },
            {
                "id": "c-m06-q2",
                "kind": "concept",
                "question": "For int a[4], which pointer position is legal to form as a loop sentinel but illegal to dereference?",
                "options": ["a + 3", "a + 4", "a + 5", "a - 1"],
                "answer": 1,
                "explanation": "C allows forming the one-past-the-end address (a + 4) for comparisons, but dereferencing it or forming a + 5 / a - 1 is UB.",
            },
            {
                "id": "c-m06-q3",
                "kind": "concept",
                "question": "When int grid[2][3] decays to a pointer in an expression, what type does it become?",
                "options": ["int **", "int *", "int (*)[3] (preserving row width 3)", "int *rows[3]"],
                "answer": 2,
                "explanation": "A 2D array is an array of rows, so decaying yields a pointer to its first row: int (*)[3].",
            },
            {
                "id": "c-m06-q4",
                "kind": "concept",
                "question": "Which call respects the restrict contract of copy_plus_one(int *restrict dst, const int *restrict src, size_t n) for n = 3?",
                "options": ["Passing two completely disjoint arrays of 3 ints", "Passing the exact same array for dst and src", "Passing ranges that overlap by 1 element", "Passing dst = src + 1"],
                "answer": 0,
                "explanation": "Every element written through dst must not also be accessed through src during the call.",
            },
            {
                "id": "c-m06-q5",
                "kind": "concept",
                "question": "Which expression reads element i of src?",
                "options": ["*src", "*src + i", "*(src + i)", "&src + i"],
                "answer": 2,
                "explanation": "You must add i to the pointer BEFORE dereferencing: *(src + i) is equivalent to src[i].",
            },
        ],
    }

    return [ch05, ch06]
