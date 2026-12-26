"""Deep C17 Chapters 3 & 4: Control Flow & Cleanup, Functions & Formatted I/O."""


def lessons():
    ch03_starter = r'''#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int sum = 0;
    int *items = malloc(4 * sizeof *items);
    if (!items) return 1;

    int status = 1;
    for (int i = 0; i < 4; ++i) {
        items[i] = i;
        if (items[i] < 0) goto cleanup;
        sum += items[i];
    }
    status = 0;

cleanup:
    free(items);
    if (status) return status;
    printf("%d\n", sum);
    return 0;
}
'''

    ch03_broken = r'''#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int sum = 0;
    int *items = malloc(4 * sizeof *items);
    if (!items) return 1;

    int status = 1;
    for (int i = 0; i < 3; ++i) {
        items[i] = i;
        if (items[i] < 0) goto cleanup;
        sum += items[i];
    }
    status = 0;

cleanup:
    free(items);
    if (status) return status;
    printf("%d\n", sum);
    return 0;
}
'''

    ch03_body = r'''### 1. The Big Picture & Mental Model (From Zero)

By default, your CPU executes a program like reading a recipe from top to bottom, one instruction after the next. Inside the CPU sits a tiny counter called the **Instruction Pointer** (or **Program Counter**) that holds the memory address of the *next* machine instruction to run. **Control flow** statements (`if`, `switch`, `for`, `while`, `do-while`, `break`, `continue`, `return`, `goto`) simply tell the CPU when to **jump** that Instruction Pointer to a different line instead of stepping straight ahead.

Let's lock in three everyday mental models before we inspect the syntax.

#### Mental Model A: Railway Switches (`if`/`else` and `switch`)
- **`if (condition) { ... } else { ... }`** is a two-way railway track switch. In C, **zero (`0`) is false**, and **any nonzero value** (`1`, `-5`, `42`, a non-null pointer) is **true**. Always wrap branches in `{ ... }` braces — an `else` automatically attaches to the nearest unmatched `if`, and missing braces have caused famous real-world security bugs (like Apple's notorious `"goto fail;"` TLS vulnerability!).
- **`switch (expr)`** is a grand train station hub with labeled departure platforms (`case 'r':`, `case 'w':`, `default:`). C evaluates the integer expression **once**, jumps straight to the matching `case` label, and then **keeps rolling forward through the next platforms until it hits a `break;` or `return;`**! Think of `case` labels as **entry doors**, not walls: without `break;`, execution *falls through* into the next case.

#### Mental Model B: Guardrails Before vs After the Tunnel (The 3 Loops)
Every loop repeats a block of work while a test stays nonzero, differing only in **when** it checks the test and **where** `continue` jumps:
- **`for (init; test; step)`** — Best when you know the bounds or walk an index (`0` up to `n - 1`). Runs `init` once, checks `test` *before* every trip through the body, and runs `step` right *after* the body (and right after `continue;`).
- **`while (test)`** — A security gate *before* entering a tunnel. If `test` is false on arrival, the body runs **zero times**. Careful: `continue;` jumps back to `test` — if you forgot to advance your counter before `continue;`, you just created an infinite loop!
- **`do { ... } while (test);`** — A checkpoint *after* exiting a tunnel (don't forget the trailing semicolon `;`!). Because the test runs at the bottom, the body **always executes at least once** — ideal for sending an initial network request and retrying while it returns "busy".

#### Mental Model C: The Single Fire-Escape Stairwell (`goto cleanup;`)
You may have heard teachers say *"Never use `goto`!"* That warning is about spaghetti jumps leaping wildly up and down a file. In real systems C — including the **Linux kernel**, **Git**, **SQLite**, and **OpenSSL** — a **forward-only `goto cleanup;`** is the gold-standard idiom for releasing resources (heap memory, open files, mutex locks) cleanly!

Why? Because C does not have C++ destructors or Python `with` blocks. Imagine a function that allocates `buf_a`, then `buf_b`, then checks 4 error conditions. If you call `free()` before every early `return`, you will duplicate cleanup 5 times and inevitably forget one path, causing a memory leak. Instead, route every failure *and* success through **one single `cleanup:` label at the bottom of the function**, releasing each resource once in reverse order!

---

### 2. Under the Hood: Bytes, Addresses & Hardware Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A `switch` block is a slide with labeled entry doors—once you step through door `'R'`, gravity keeps sliding you right through door `'w'` too unless you hit a rubber bumper (`break;`). Meanwhile, `goto cleanup;` is one single fire-escape stairwell at the bottom of the building so that whether you finish normally or abort halfway, you always return your rented heap key at the exact same desk.
>
> - **Sliding past the next door unless a bumper stops you** → **`switch` fallthrough & `break;`**: Stacked labels (`'r': case 'R':`) intentionally share code, whereas omitting `break;` before `'w':` causes accidental execution into the next case.
> - **Stamping the clipboard "FAILED" before work even starts** → **`fail-safe status flag` (`status = 1`)**: Initializing `status = 1` and flipping to `status = 0` only after all loop slots validate guarantees every early error jump exits with failure.
> - **One fire-escape exit door returning the heap key** → **`single-exit goto cleanup;`**: Every early abort and the normal path converge at `cleanup: free(items);`, preventing leaked allocations and duplicate `free()` calls.

Let's visualize two hardware control-flow realities: how `switch` routes a character byte (`'R' = 0x52`) with shared labels, and how a single-exit `goto cleanup;` graph guarantees `free(items)` runs **exactly once** whether the loop succeeds or aborts midway.

```text
DIAGRAM 1: switch Dispatch (cmd = 'R' = ASCII 0x52)

  RAM: cmd [ 0x52 ('R') ]
              |
              v
         switch (cmd)
          |   |   |   |
  'r' ----+   |   |   +---> default ---> puts("reject") --+
              v   |                                       |
  'R' --------+---+---> puts("read") --> break -----------+---> resume after '}'
                  |                                       |
  'w' ------------+---> puts("write") -> break -----------+

  Notice: 'r' and 'R' stack together deliberately (shared handler).
  Without 'break;' after puts("read"), the CPU would keep falling
  straight into puts("write")!

DIAGRAM 2: Single-Exit Resource Flow (goto cleanup;)

  [1] items = malloc(4 * sizeof *items)
        |-- NULL (failed) -------------> return 1   (nothing allocated, safe!)
        v
      items -> 0x55a01040: [ ? ][ ? ][ ? ][ ? ]    status = 1 (assume failure!)
        |
  [2] for (i = 0; i < 4; ++i)
        |-- items[i] < 0 (bad data) ---> goto cleanup;  (status stays 1!)
        |-- all 4 items valid ---------> status = 0;    (mark success!)
                                              |
  [3] cleanup:  <-----------------------------+
        free(items);                    <-- ALWAYS runs ONCE, zero leaks!
        if (status) return status;      <-- error exit without printing garbage
        printf("%d\n", sum);            <-- runs ONLY on verified success
```

#### Line-by-Line Hand-Trace Table (Starter Loop + Cleanup)

| Step | Line | Variables (`i`, `items[i]`, `sum`, `status`) | Why |
| --- | --- | --- | --- |
| 1 | `int *items = malloc(4 * sizeof *items);` | `items = 0x55a01040`, `sum = 0`, `status = 1` | Reserves 16 heap bytes (4 `int`s); `status` starts at `1` (fail-safe default). |
| 2 | `if (!items) return 1;` | `items != NULL` (skip return) | Always check `malloc` before touching memory. |
| 3 | Loop `i = 0`: `items[0] = 0; sum += 0;` | `i = 0`, `items = [0, ?, ?, ?]`, `sum = 0` | `0 < 4` is true; `items[0] < 0` is false; sum stays `0`. |
| 4 | Loop `i = 1`: `items[1] = 1; sum += 1;` | `i = 1`, `items = [0, 1, ?, ?]`, `sum = 1` | `1 < 4` is true; valid non-negative record added. |
| 5 | Loop `i = 2`: `items[2] = 2; sum += 2;` | `i = 2`, `items = [0, 1, 2, ?]`, `sum = 3` | `2 < 4` is true; valid record added. |
| 6 | Loop `i = 3`: `items[3] = 3; sum += 3;` | `i = 3`, `items = [0, 1, 2, 3]`, `sum = 6` | `3 < 4` is true; last valid index for 4 slots (`0..3`). |
| 7 | `++i` → `i = 4`; test `4 < 4` fails | loop exits; `status = 0;` | All 4 slots validated; flip `status` to `0` (success). |
| 8 | `cleanup: free(items);` | heap block `0x55a01040` released | Unified cleanup runs cleanly on the success path too. |
| 9 | `if (status) return status;` → `printf` | stdout: `6`, exit `0` | `status == 0`, so the verified total `6` prints. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): `switch` Command Router with Grouped Case Labels
Notice how `'r'` and `'R'` intentionally share one handler, while `'w'` and `default` stay isolated with `break;`. Every `case` label must be an integer constant expression (remember: `'R'` in C is an integer constant equal to `82`).

```c
#include <stdio.h>

static void handle_command(char cmd) {
    switch (cmd) {
    case 'r':
    case 'R':
        puts("action=read");
        break;
    case 'w':
    case 'W':
        puts("action=write");
        break;
    default:
        puts("action=reject");
        break;
    }
}

int main(void) {
    handle_command('R');
    handle_command('w');
    handle_command('x');
    return 0;
}
// Output:
// action=read
// action=write
// action=reject
```

**Try This Experiment:** Temporarily delete the `break;` after `puts("action=read");` and trace what `handle_command('R')` prints. See how fallthrough executes `action=write` too?

#### Walkthrough 2 (Subtle Twist): `for` vs `while` vs `do-while` and `continue` Target
Watch carefully what `continue` does in the `for` loop below: when `i` is odd (`i % 2 != 0`), `continue` skips `sum += i;` and jumps directly to `++i`, **not** skipping the increment! Meanwhile, the `do-while` runs **once** even though `attempts < 0` is already false.

```c
#include <stdio.h>

int main(void) {
    int even_sum = 0;
    for (int i = 0; i < 6; ++i) {
        if (i % 2 != 0) {
            continue;           /* Jumps straight to ++i, then retests i < 6 */
        }
        even_sum += i;          /* Adds 0 + 2 + 4 = 6 */
    }

    int countdown = 3;
    int ticks = 0;
    while (countdown > 0) {
        --countdown;            /* Advance BEFORE any continue in a while loop! */
        ++ticks;
    }

    int attempts = 0;
    do {
        ++attempts;             /* Runs once BEFORE testing the condition */
    } while (attempts < 0);

    printf("even_sum=%d ticks=%d attempts=%d\n", even_sum, ticks, attempts);
    return 0;
}
// Output: even_sum=6 ticks=3 attempts=1
```

**Try This Experiment:** Inside a `switch` nested inside a `for` loop, does `break` exit the `switch` or the `for` loop? (Answer: `break` exits only the *innermost* `switch` or loop, whereas `continue` inside that `switch` still jumps to the enclosing `for` loop's step!)

#### Walkthrough 3 (Production): Multi-Resource Single-Exit `goto cleanup;`
Real systems functions often acquire **two or more** heap buffers. Notice the golden rules that make `goto cleanup;` rock-solid in C17:
1. Initialize every owned pointer to `NULL` at the top so `free(NULL)` is a guaranteed safe no-op even if an earlier step failed.
2. Jump **forward only** — never backward, and never across a variable's initialization!
3. Put an executable statement (like `free(b);`) right after `cleanup:` — in C17, a bare declaration after a label is a syntax error.

```c
#include <stdio.h>
#include <stdlib.h>

static int process_pair(int x, int y, int *out_total) {
    int status = 0;             /* 0 = failure until proven successful */
    int *buf_a = NULL;
    int *buf_b = NULL;

    if (out_total == NULL) goto cleanup;

    buf_a = malloc(2 * sizeof *buf_a);
    if (!buf_a) goto cleanup;

    buf_b = malloc(2 * sizeof *buf_b);
    if (!buf_b) goto cleanup;

    if (x < 0 || y < 0) goto cleanup;   /* Reject negative inputs cleanly */

    buf_a[0] = x;
    buf_a[1] = x * 2;
    buf_b[0] = y;
    buf_b[1] = y * 3;
    *out_total = buf_a[0] + buf_a[1] + buf_b[0] + buf_b[1];
    status = 1;                 /* Mark success ONLY after all steps pass */

cleanup:
    free(buf_b);                /* Safe even if buf_b is NULL */
    free(buf_a);                /* Released in reverse acquisition order */
    return status;
}

int main(void) {
    int total = -1;
    int ok1 = process_pair(4, 5, &total);
    printf("run1: ok=%d total=%d\n", ok1, total);

    int ok2 = process_pair(-2, 5, &total);
    printf("run2: ok=%d total=%d\n", ok2, total);
    return 0;
}
// Output:
// run1: ok=1 total=32
// run2: ok=0 total=32
```

**Try This Experiment:** Trace `process_pair(-2, 5, &total)` line by line. Both `buf_a` and `buf_b` were already allocated before `if (x < 0 || y < 0)` ran — verify how `goto cleanup;` frees both without leaking a single byte!

---

### 4. Side-by-Side Comparisons & Famous Traps

#### Choosing the Right Loop in C17

| Loop | Condition Checked | Minimum Runs | `continue` Jumps To | Best Used For |
| --- | --- | --- | --- | --- |
| `for (init; test; step)` | Before each body | `0` | `step` → then `test` | Counting `0..n-1`, walking fixed arrays/buffers |
| `while (test)` | Before each body | `0` | `test` directly | Reading streams, waiting for a sentinel or state change |
| `do { ... } while (test);` | After each body | `1` | `test` directly | "Try at least once, retry while busy/incomplete" |

#### Control-Transfer Statements Compared

| Statement | Where Execution Jumps | Scope / Limit |
| --- | --- | --- |
| `break;` | First statement after nearest enclosing loop or `switch` | Breaks **one** level only (not nested loops) |
| `continue;` | Next iteration (`step` in `for`, `test` in `while`/`do-while`) | Targets enclosing **loop** (ignores `switch`) |
| `return expr;` | Back to caller immediately | Skips cleanup below unless already freed! |
| `goto label;` | To `label:` inside the **same function** | Forward-only for single-exit cleanup or breaking nested loops |

> **Famous Trap + Official Fix #1: Assignment Inside `if` (`=`) & Dangling `else`**
>
> ```text
> int ready = 0;
> if (ready = 1) {       /* BUG! Single '=' ASSIGNS 1 to ready, then tests 1 (always true)! */
>     launch();
> }
> ```
> And look at the **dangling `else`**:
> ```text
> if (logged_in)
>     if (is_admin)
>         grant();
> else                   /* BUG! Indentation LIES — this else belongs to `if (is_admin)`! */
>     ask_login();
> ```
> **Official Fix:** Always write `==` for equality, always compile with `-Wall` (GCC warns about `=` inside `if`), and **always use `{ ... }` braces** on every `if`, `else`, and loop body so indentation and compiler structure can never disagree.

> **Famous Trap + Official Fix #2: Accidental `switch` Fallthrough & `while` Infinite `continue`**
>
> ```text
> int i = 0;
> while (i < 5) {
>     if (i == 2) continue;   /* BUG! Skips ++i forever -> infinite loop at i == 2! */
>     ++i;
> }
> ```
> **Official Fix:** Prefer a `for` loop whenever a counter advances each iteration (because `continue` still runs `++i`), and end every independent `switch` case with `break;` or `return;`.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Imagine sorting apples into a borrowed basket: skip any plastic decoy (`-999`), stop immediately if you spot a rotten apple outside `[-40, 125]`, and ALWAYS give the borrowed basket back before walking out the door.
>
> - **Simple Rule** → **Engineering Invariant**: Guard `out_sum == NULL`, `n == 0` (avoiding `malloc(0)`), and `n > SIZE_MAX / sizeof(int)` upfront; keep `status = 0` until every non-sentinel reading passes `[-40, 125]`; and route every return after `malloc` through `cleanup: free(filtered);`.
> - **What Breaks First** → **Real Failure Mode**: Returning early inside the validation loop without freeing `filtered` leaks heap memory on every bad batch, and skipping the sentinel/bounds guards corrupts the sum or overflows `n * sizeof(int)`.

**Problem:** Write `audit_readings(const int *readings, size_t n, int *out_sum)` that scans an array of `n` sensor temperatures, skipping placeholder `"no reading"` sentinel values equal to `-999`, aborting immediately if any reading is out of the valid hardware range `[-40, 125]`, and allocating a temporary scratch buffer of filtered readings that MUST be freed on every exit path.

#### Step 1: Define the Contract
- **Inputs:** `const int *readings`, count `size_t n`, output `int *out_sum`.
- **Outputs:** Returns `1` if all non-sentinel values are in `[-40, 125]` (storing their sum in `*out_sum`), else returns `0` without modifying `*out_sum`.
- **Ownership Invariant:** Scratch buffer allocated internally is **100% owned** by `audit_readings` and MUST be freed before returning on every branch (error, empty input, or success).

#### Step 2: Edge-Case Interrogation
1. `out_sum == NULL` → reject immediately.
2. `n == 0` → valid empty batch (`*out_sum = 0`, return `1`) without calling `malloc(0)`!
3. `readings == NULL` when `n > 0` → reject immediately before dereferencing.
4. `n > SIZE_MAX / sizeof(int)` → reject before multiplying `n * sizeof(int)`.
5. First element is `-999` (skipped via `continue`), later element is `200` (fault → `goto cleanup;`).

#### Step 3: Plain-English Plan & Hand-Trace Table
1. Guard `NULL` pointers and `n == 0`.
2. Allocate scratch array `filtered`; initialize `status = 0`.
3. Loop `i` from `0` to `n - 1`:
   - If `readings[i] == -999`, `continue` (skip sentinel).
   - If `readings[i] < -40 || readings[i] > 125`, `goto cleanup` (fault!).
   - Store into `filtered[kept++]` and accumulate `sum`.
4. Set `*out_sum = sum; status = 1;`.
5. `cleanup: free(filtered); return status;`.

| `i` | `readings[i]` | Action | `kept` | `sum` | `status` |
| --- | --- | --- | --- | --- | --- |
| 0 | `20` | Valid (`-40..125`), keep & add | `1` | `20` | `0` |
| 1 | `-999` | Sentinel → `continue` (runs `++i`!) | `1` | `20` | `0` |
| 2 | `25` | Valid, keep & add | `2` | `45` | `0` |
| 3 | `-5` | Valid, keep & add | `3` | `40` | `0` |
| end | — | All checked → `*out_sum = 40`, `status = 1`, `free` | `3` | `40` | `1` |

#### Step 4: Annotated Clean Runnable C17 Code

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static int audit_readings(const int *readings, size_t n, int *out_sum) {
    if (out_sum == NULL) return 0;
    if (n == 0) {
        *out_sum = 0;                   /* Empty batch is valid; skip malloc(0) */
        return 1;
    }
    if (readings == NULL || n > SIZE_MAX / sizeof(int)) return 0;

    int status = 0;                     /* Fail-safe: only set to 1 at the very end */
    int *filtered = malloc(n * sizeof *filtered);
    if (!filtered) goto cleanup;

    size_t kept = 0;
    int sum = 0;
    for (size_t i = 0; i < n; ++i) {
        int val = readings[i];
        if (val == -999) {
            continue;                   /* Ignore offline-sensor sentinel */
        }
        if (val < -40 || val > 125) {
            goto cleanup;               /* Out-of-spec hardware fault -> abort cleanly */
        }
        filtered[kept++] = val;
        sum += val;
    }

    *out_sum = sum;
    status = 1;

cleanup:
    free(filtered);                     /* Guaranteed single release on every exit */
    return status;
}

int main(void) {
    int good[] = {20, -999, 25, -5};
    int bad[]  = {20, 200, 10};
    int sum = 0;

    int ok1 = audit_readings(good, 4, &sum);
    printf("good: ok=%d sum=%d\n", ok1, sum);

    int ok2 = audit_readings(bad, 3, &sum);
    printf("bad:  ok=%d sum=%d\n", ok2, sum);
    return 0;
}
// Output:
// good: ok=1 sum=40
// bad:  ok=0 sum=40
```

#### Step 5: Scientific Debugging Habit
Run your `goto cleanup;` code under AddressSanitizer (`-fsanitize=address,undefined`). On Linux, ASan includes LeakSanitizer automatically: if **even one** early `return` forgets to free a buffer, the program finishes by printing a red leak trace pointing straight to the exact `malloc` line!

---

### 6. Build-It-Yourself Mini-Project Lab

**Project: Single-Exit Record Validator**
Build a bounded batch processor that allocates 4 integer slots, validates each slot, sums them up, and routes both rejection and success through a single `cleanup:` release point.

**Starter Blueprint** (already loaded in the editor):
```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int sum = 0;
    int *items = malloc(4 * sizeof *items);
    if (!items) return 1;

    int status = 1;
    for (int i = 0; i < 4; ++i) {
        items[i] = i;
        if (items[i] < 0) goto cleanup;
        sum += items[i];
    }
    status = 0;

cleanup:
    free(items);
    if (status) return status;
    printf("%d\n", sum);
    return 0;
}
// Output: 6
```

- **Level 1 · Core:** Run the starter (`0 + 1 + 2 + 3 = 6`). Then experiment: assign `items[i] = i + 1` (predict: `10`), and try forcing `items[2] = -1` to watch `goto cleanup;` abort without printing a bogus total while still calling `free(items)`.
- **Level 2 · Edge-Case Armor:** Add a `switch` inside the loop based on `i % 2`: skip odd indices with `continue;` or double even indices, making sure every `case` ends with `break;`.
- **Level 3 · Senior Engineer Upgrade:** Allocate a *second* heap array `int *backup = malloc(4 * sizeof *backup);` initialized to `NULL` beforehand, copy each validated item into `backup[i]`, and release both in reverse order inside `cleanup:`. Verify zero leaks under `-fsanitize=address,undefined`!

**Repair exercise**

Fix the loop upper bound so all four allocated slots (`0`, `1`, `2`, `3`) are processed without stepping outside the allocation.

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int sum = 0;
    int *items = malloc(4 * sizeof *items);
    if (!items) return 1;

    int status = 1;
    for (int i = 0; i < 3; ++i) {
        items[i] = i;
        if (items[i] < 0) goto cleanup;
        sum += items[i];
    }
    status = 0;

cleanup:
    free(items);
    if (status) return status;
    printf("%d\n", sum);
    return 0;
}
```

**Target stdout**

```text
6
```

**Verify the repair**

```sh
gcc -std=c17 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined lab.c -o lab
./lab
```

**Hint & Reasoning:** Four zero-based slots live at indices `0`, `1`, `2`, and `3`. The loop condition `i < 3` stops after index `2` (summing `0 + 1 + 2 = 3`). Changing `i < 3` to `i < 4` processes all four slots and produces `6`.
'''

    ch03 = {
        "id": "c-03-syntax-control",
        "order": 43,
        "language": "c",
        "module": 3,
        "phase": 0,
        "phase_title": "Phase 0 · Complete Syntax Bootcamp",
        "day": 1,
        "sprint_minutes": 45,
        "title": "Control flow from if to structured cleanup",
        "summary": "Route commands cleanly with switch, master all three C loop forms, and use C's single-exit goto cleanup pattern to release resources safely on every path.",
        "body_md": ch03_body,
        "builtins": [
            {"name": "if / else", "signature": "if (cond) { ... } else { ... }", "summary": "Executes the first block if cond is nonzero, otherwise the else block."},
            {"name": "switch / case", "signature": "switch (expr) { case K: ... break; default: ... }", "summary": "Multi-way integer jump table; labels fall through unless terminated by break or return."},
            {"name": "for", "signature": "for (init; test; step) { ... }", "summary": "Pre-test loop with integrated initialization and step; continue jumps to step."},
            {"name": "while", "signature": "while (test) { ... }", "summary": "Pre-test loop that may execute zero times; continue jumps directly to test."},
            {"name": "do-while", "signature": "do { ... } while (test);", "summary": "Post-test loop that always executes its body at least once; requires a trailing semicolon."},
            {"name": "break / continue", "signature": "break; / continue;", "summary": "break exits the nearest loop or switch; continue starts the next iteration of the nearest loop."},
            {"name": "goto cleanup", "signature": "goto cleanup; ... cleanup: free(p);", "summary": "Forward function-local jump providing a single deterministic cleanup path for C resources."},
        ],
        "starter": ch03_starter,
        "syntax_drill": {
            "prompt": "Process all four slots (indices 0 through 3) without stepping outside the allocation.",
            "broken_code": ch03_broken,
            "expected_stdout": "6\n",
        },
        "quiz": [
            {
                "id": "c-m03-q1",
                "kind": "concept",
                "question": "Which C loop is guaranteed to execute its body at least once whenever reached?",
                "options": ["while", "do-while", "for with a condition", "switch"],
                "answer": 1,
                "explanation": "A do-while loop evaluates its continuation test AFTER running the body, so it always enters once.",
            },
            {
                "id": "c-m03-q2",
                "kind": "concept",
                "question": "What stops execution from falling through from one independent switch case into the next?",
                "options": ["Indentation", "Another case label", "break (or return)", "A blank line"],
                "answer": 2,
                "explanation": "Case labels only mark entry points; without break or return, execution flows straight into the next case.",
            },
            {
                "id": "c-m03-q3",
                "kind": "concept",
                "question": "In a for (int i = 0; i < 5; ++i) loop, where does executing continue; jump immediately?",
                "options": ["To the step expression (++i)", "Back to initialization (int i = 0)", "Outside the loop completely", "To the return statement"],
                "answer": 0,
                "explanation": "In a for loop, continue transfers control to the step expression (++i), which then proceeds to the loop test.",
            },
            {
                "id": "c-m03-q4",
                "kind": "concept",
                "question": "What is the scope of a goto label (such as cleanup:) in C17?",
                "options": ["The entire program across all files", "Only the caller function", "The same enclosing function only", "Only inside a single while loop"],
                "answer": 2,
                "explanation": "Labels have function scope: goto can only jump to a label defined within the same function.",
            },
            {
                "id": "c-m03-q5",
                "kind": "concept",
                "question": "For a 4-element zero-indexed array or allocation, what is the valid index of the very last slot?",
                "options": ["4", "2", "3", "5"],
                "answer": 2,
                "explanation": "Zero-based indexing gives slots 0, 1, 2, and 3, so the strict upper bound i < 4 visits all four slots safely.",
            },
        ],
    }

    # ════════════════════════════════════════════════════════════════════════
    # CHAPTER 4: Function prototypes, out-pointers and formatted I/O
    # ════════════════════════════════════════════════════════════════════════
    ch04_starter = r'''#include <stdio.h>

int main(void) {
    char tag[6];
    const char *prefix = "ID";
    int n = snprintf(tag, sizeof tag, "%s-%d", prefix, 42);
    if (n < 0 || (size_t)n >= sizeof tag) {
        return 1;
    }
    puts(tag);
    return 0;
}
'''

    ch04_broken = r'''#include <stdio.h>

int main(void) {
    char tag[6];
    const char *prefix = "ID";
    int n = snprintf(tag, sizeof tag - 1, "%s-%d", prefix, 42);
    if (n < 0 || (size_t)n >= sizeof tag) {
        return 1;
    }
    puts(tag);
    return 0;
}
'''

    ch04_body = r'''### 1. The Big Picture & Mental Model (From Zero)

As soon as a program grows past 20 lines, you break it into small, focused **functions** — reusable workers that take inputs, do one crisp job, and hand back a result. You also need safe ways to format text out (`printf`, `snprintf`) and parse text in (`sscanf`). In C, understanding **how data actually travels across a function boundary** prevents 80% of beginner confusion.

Let's build three crystal-clear everyday analogies.

#### Mental Model A: Pass-by-Value Is a Photocopy Machine
In C, **every single function argument is passed by value** — meaning C takes a **photocopy** of the caller's value and hands the photocopy to the function.
- Suppose `main` has `int input = 8;` and calls `half(input, &result)`.
- Inside `half`, the parameter `value` is a brand-new local mailbox holding a **copy** of `8`.
- If `half` divides `value /= 2`, `value` becomes `4`, while `main`'s original `input` stays completely untouched at `8`!

#### Mental Model B: Out-Pointers Are Writing Your Home Address on a Slip
Wait — if every argument is copied, how can a function ever give back *two* pieces of information (for example, **both** a success/failure status code **and** the computed answer `4`)?
Simple! You copy your **mailbox address** (`&result`) onto a slip of paper and hand that slip to `half(input, &result)`.
- Yes, the address itself is copied by value!
- Now `half` holds a copy of the address of `main`'s `result` mailbox (`int *out`).
- Inside `half`, `*out = value;` walks straight back to `main`'s mailbox and deposits `4` inside it — while `return 1;` returns the green-light status stamp!

This **"status-return + out-pointer"** pattern is the backbone of almost every C systems API (POSIX, OpenSSL, SQLite, Linux drivers).

#### Mental Model C: Prototypes Are Contracts & `snprintf` Is a Fixed-Size Shipping Label
- **Function Prototype (`int half(int value, int *out);`)**: Notice it ends with a semicolon `;` and has no `{ ... }` body. Putting the prototype *above* `main` tells the compiler ahead of time: *"Trust me, `half` exists; make sure every caller passes one `int` and one `int *`, and expect an `int` back."*
  - Subtle C17 rule: `int f(void);` means **zero parameters**. Writing `int f();` with empty parentheses in C17 means *"parameter list unspecified"* — the compiler won't catch you accidentally passing `f(1, 2, 3)`! Always write `(void)` for zero-parameter functions in C17.
- **`snprintf(dst, cap, fmt, ...)`**: Think of `dst` as a 6-character shipping label (`char tag[6]`). You MUST hand `snprintf` the **entire box size** (`sizeof tag`, which is `6`), because `snprintf` automatically reserves the final 1 byte for the invisible NUL stop-sign (`'\0'`), leaving room for 5 visible characters (`I D - 4 2 \0`). Even better, `snprintf` returns how many visible characters *would* have been written — so checking `n < 0 || (size_t)n >= sizeof tag` catches truncation with 100% certainty!

---

### 2. Under the Hood: Bytes, Addresses & Hardware Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Calling a function gives it a temporary scratchpad stacked on top of `main`'s desk—when `half()` ends, its scratchpad is tossed in the bin, so the only way to leave an answer behind is to write into the mailbox address `main` wrote on a slip (`&result`). Likewise, `snprintf` writes your shipping tag into a 6-square strip while automatically saving square #6 for the invisible `'\0'` stop-sign.
>
> - **A temporary desk stacked on top of `main`'s desk** → **`Call Stack frame`**: `half()` receives local copies `value` and `out` in its own frame, which is popped immediately upon `return`.
> - **Following the slip of paper back to `main`'s mailbox** → **`out-pointer` (`*out = value`)**: Writing through `int *out` mutates `main`'s `result` slot across frames while leaving `main`'s `input` untouched.
> - **The 6-square label that reserves square #6 for a stop-sign** → **`snprintf` capacity & NUL terminator (`'\0'`)**: Passing full `sizeof tag` (`6`) fits 5 visible bytes (`"ID-42"`) plus `0x00`, and checking `n < 0 || (size_t)n >= sizeof tag` detects truncation reliably.

Every time you call a function, the CPU carves out a temporary workspace on the **Call Stack** called a **Stack Frame** to hold that function's local variables. When the function returns, its stack frame is popped and discarded. Watch how `half(input, &result)` reaches cleanly across stack frames using the copied address:

```text
BEFORE CALLING half(input, &result):
  main()'s Stack Frame (still alive!)
  +---------------------------------------------------+
  | 0x7ffd1040: input  = [ 8 ]                        |
  | 0x7ffd1044: result = [ 0 ]                        |
  +---------------------------------------------------+

DURING half(int value, int *out):
  main()'s Stack Frame
  +---------------------------------------------------+
  | 0x7ffd1040: input  = [ 8 ]  <-- untouched copy!   |
  | 0x7ffd1044: result = [ 0 -> 4 ]  <-----------+    |
  +----------------------------------------------|----+
                                                 | *out = 4 writes here!
  half()'s Stack Frame (temporary)               |
  +----------------------------------------------|----+
  | 0x7ffd1010: value  = [ 8 -> 4 ]              |    |
  | 0x7ffd1018: out    = [ 0x7ffd1044 ] ---------+    |
  +---------------------------------------------------+
  half returns 1  -->  half()'s frame is popped!
  main() sees: input == 8, result == 4, status == 1.

AND LOOK INSIDE char tag[6] AFTER snprintf(tag, sizeof tag, "%s-%d", "ID", 42):

  Byte offset:    0     1     2     3     4     5
                +-----+-----+-----+-----+-----+------+
  tag[6] RAM:   | 'I' | 'D' | '-' | '4' | '2' | '\0' |
  Hex bytes:    | 0x49| 0x44| 0x2D| 0x34| 0x32| 0x00 |
                +-----+-----+-----+-----+-----+------+
  Return n = 5  |<-------- 5 visible chars ------->|
  sizeof tag = 6|<----------- 6 bytes total ------------>|

  Rule: Fits cleanly ONLY IF  n >= 0 && (size_t)n < sizeof tag  (5 < 6 -> OK!).
  If we formatted "ID-420", n = 6:  6 >= 6 -> TRUNCATED to "ID-42\0"!
```

#### Line-by-Line Hand-Trace Table (`half` + `snprintf`)

| Step | Line | Stack Frame / Bytes | Why |
| --- | --- | --- | --- |
| 1 | `int input = 8, result = 0;` | `main`: `input=8`, `result=0` | Allocates two `int` slots in `main`'s stack frame. |
| 2 | `half(input, &result)` | `half`: `value=8`, `out=&result` | Copies `8` and copies the address of `result` into `half`'s frame. |
| 3 | `if (!out \|\| value % 2) return 0;` | `out != NULL`, `8 % 2 == 0` | Validates pointer and preconditions *before* touching `*out`. |
| 4 | `value /= 2; *out = value;` | `value=4`, `main.result=4` | Writes `4` through `out` into `main`'s stack slot; `main.input` stays `8`. |
| 5 | `snprintf(tag, sizeof tag, "%s-%d", "ID", 42);` | `tag="ID-42\0"`, `n=5` | Formats 5 chars + 1 NUL into 6-byte capacity. |
| 6 | `if (n < 0 \|\| (size_t)n >= sizeof tag)` | `n=5`: `5 < 0` false, `5 >= 6` false | Negative check happens **first** before casting `n` to unsigned `size_t`! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Prototype + Status Return + Out-Pointer
Notice how `half` keeps `main`'s `input` intact while publishing the halved result via `*out` ONLY when `value` is even and `out` is non-NULL.

```c
#include <stdio.h>

int half(int value, int *out);      /* Prototype: compiler checks every call against this */

int main(void) {
    int input = 8;
    int result = 0;
    if (!half(input, &result)) {
        return 1;
    }
    printf("input=%d result=%d\n", input, result);

    int odd_result = 99;
    int odd_ok = half(7, &odd_result);
    printf("odd_ok=%d odd_result=%d\n", odd_ok, odd_result);
    return 0;
}

int half(int value, int *out) {
    if (out == NULL || value % 2 != 0) {
        return 0;                   /* Leave *out untouched on failure */
    }
    value /= 2;                     /* Modifies ONLY local copy `value` */
    *out = value;                   /* Writes into caller's variable */
    return 1;
}
// Output:
// input=8 result=4
// odd_ok=0 odd_result=99
```

**Try This Experiment:** Call `half(10, NULL)` and print its return value. Why does checking `out == NULL` first save your program from an instant segmentation fault?

#### Walkthrough 2 (Subtle Twist): Safe Bounded `sscanf` & Format Specifier Matching
Watch two critical rules of the `scanf`/`sscanf` family:
1. Always supply a **maximum field width** one less than the array size (`%7s` for `char name[8]`) so input can NEVER overflow the buffer!
2. Match pointer types **exactly**: in `printf`, `float` promotes to `double` so `%f` prints both. In `scanf`/`sscanf`, there is **NO** promotion of pointers — `%f` requires `float *`, while `%lf` requires `double *`! Always check the return count (`== 3`).

```c
#include <stdio.h>

int main(void) {
    const char *record = "Ada 12 98.5";
    char name[8];
    int score = 0;
    double ratio = 0.0;

    int matched = sscanf(record, "%7s %d %lf", name, &score, &ratio);
    if (matched != 3) {
        return 1;
    }
    printf("name=%s score=%d ratio=%.1f\n", name, score, ratio);
    return 0;
}
// Output: name=Ada score=12 ratio=98.5
```

**Try This Experiment:** Change `record` to `"AlexanderHamilton 12 98.5"` and trace what `%7s` puts in `name` (`"Alexand"`) and why `matched` drops to `1` (`%d` fails when it hits `'e'`!).

#### Walkthrough 3 (Production): `snprintf` Truncation Detection & Format-String Safety
Never pass untrusted text as the *format string* of `printf` (e.g., `printf(user_input)`): if `user_input` contains `%s%s%n`, `printf` reads random garbage off the stack and can crash or be exploited! Always pass `"%s"` as the format string and untrusted text as an argument.

```c
#include <stdio.h>

static int build_tag(char *dst, size_t cap, const char *prefix, int id) {
    if (dst == NULL || prefix == NULL || cap == 0) {
        return 0;
    }
    int needed = snprintf(dst, cap, "%s-%d", prefix, id);
    if (needed < 0 || (size_t)needed >= cap) {
        return 0;                   /* Encoding error or truncated output */
    }
    return 1;
}

int main(void) {
    char small[6];
    const int ids[] = {42, 420};       /* 42 fits in 6 bytes; 420 needs 7 (truncated!) */
    int results[2] = {0, 0};
    for (size_t i = 0; i < 2; ++i) {
        results[i] = build_tag(small, sizeof small, "ID", ids[i]);
        if (i == 0 && results[i]) {
            printf("ok1=%d(%s) ", results[i], small);
        }
    }

    const char *untrusted = "100%s-safe";
    char safe_buf[24];
    int ok3 = build_tag(safe_buf, sizeof safe_buf, untrusted, 7);

    printf("ok2=%d ok3=%d(%s)\n", results[1], ok3, safe_buf);
    return 0;
}
// Output: ok1=1(ID-42) ok2=0 ok3=1(100%s-safe-7)
```

**Try This Experiment:** Notice how `untrusted = "100%s-safe"` printed literally as `100%s-safe-7` instead of crashing! Because it was passed as a `%s` data argument, `snprintf` never interpreted the `%s` inside it as a directive.

---

### 4. Side-by-Side Comparisons & Famous Traps

#### Parameter Passing Patterns in C17

| Signature | What Caller Passes | Can Function Modify Caller's Data? | Best Used For |
| --- | --- | --- | --- |
| `int f(int x)` | `f(val)` | No (gets an independent copy) | Small read-only inputs (`int`, `double`, small structs) |
| `int f(const int *p)` | `f(&val)` | No (`const` forbids `*p = ...`) | Read-only access to large structs or arrays without copying |
| `int f(int *out)` | `f(&result)` | **Yes** (`*out = ...`) | Returning computed results alongside a status return code |
| `int f(void)` | `f()` | N/A | Explicitly promises **zero** parameters in C17 |

#### Formatted I/O Functions & Specifiers

| Function | Reads / Writes | Key Safety Rule | Return Value |
| --- | --- | --- | --- |
| `printf(fmt, ...)` | Writes to `stdout` | Match every `%` specifier; cast pointers to `(void *)` for `%p` | Chars printed, or `< 0` on error |
| `snprintf(dst, cap, fmt, ...)` | Writes to `char` buffer | Pass full `sizeof dst`; reject if `n < 0 \|\| (size_t)n >= cap` | Chars needed (excl. `'\0'`), or `< 0` |
| `sscanf(src, fmt, ...)` | Parses from a string | Supply `&var` for scalars; use width `%7s` for `char[8]` | Number of successfully assigned fields, or `EOF` |
| `puts(s)` | Writes string + `'\n'` | Never interprets `%` — fast & format-safe! | Non-negative on success, `EOF` on error |

> **Famous Trap + Official Fix #1: Forgetting `&` in `scanf` / `sscanf`**
>
> ```text
> int score = 0;
> sscanf("42", "%d", score);     /* CRASH / UB! Passes value 0 (NULL address!) instead of &score! */
> ```
> **Why:** `%d` tells `sscanf` *"Here is the memory address of an `int` where you should write the parsed number."* Passing `score` hands `sscanf` the integer `0`, so it tries to write `42` into memory address `0x00000000` — instant crash! (Note: a `char name[8]` array *already* decays to a pointer to its first byte, so `name` needs no `&`, whereas scalar `int score` MUST be `&score`.)
>
> **Official Fix:** Always pass `&score` for scalar targets (`int`, `double`, `char`), compile with `-Wall` (GCC's `-Wformat` catches type mismatches immediately), and prefer `fgets` + `strtol` (Chapter 7) for untrusted user numbers because out-of-range `scanf` integer conversions can invoke Undefined Behavior!

> **Famous Trap + Official Fix #2: Passing `sizeof buf - 1` to `snprintf`**
>
> ```text
> char tag[6];
> snprintf(tag, sizeof tag - 1, "%s-%d", "ID", 42);  /* BUG! Tells snprintf only 5 bytes exist! */
> ```
> **Why:** Because `snprintf` *already* reserves 1 byte of the capacity you pass for `'\0'`, passing `sizeof tag - 1` (`5`) leaves only **4** visible characters, silently chopping `"ID-42"` down to `"ID-4"`!
>
> **Official Fix:** Always pass the full capacity `sizeof tag`, and check `if (n < 0 || (size_t)n >= sizeof tag)` immediately.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Before printing a player's badge, read at most 15 letters for their name, peek to make sure no extra junk words trail behind the score, confirm the score is an even non-negative number, and refuse to print if the badge is too narrow for the text plus its stop-sign.
>
> - **Simple Rule** → **Engineering Invariant**: Bound `sscanf` with `%15s %d %c` requiring an exact match count of `2`, validate `score >= 0 && score % 2 == 0` via `half_nonneg`, and verify `n >= 0 && (size_t)n < out_cap` after `snprintf`.
> - **What Breaks First** → **Real Failure Mode**: An unbounded `%s` overflows stack buffer `name[16]`, omitting the `%c` sentinel silently accepts `"Ada 12 extra"`, and skipping the `snprintf` return check silently serves a truncated badge.

**Problem:** Write a helper `format_half_badge(const char *raw_line, char *out_buf, size_t out_cap)` that parses an input line of the form `"<name> <even_score>"` (e.g. `"Ada 12"`), validates that `score` is non-negative and even, computes `score / 2` via `half()`, and formats `"<name>:<half>"` into `out_buf` — returning `1` on full success and `0` on any parse error, odd/negative score, or buffer truncation.

#### Step 1: Define the Contract
- **Inputs:** `const char *raw_line`, destination `char *out_buf`, capacity `size_t out_cap`.
- **Outputs:** Returns `1` and writes NUL-terminated `"<name>:<half>"` into `out_buf`; returns `0` on any error.
- **Invariant:** No buffer overrun is possible on either `name[16]` (bounded `%15s`) or `out_buf` (bounded `snprintf` + truncation check).

#### Step 2: Edge-Case Interrogation
1. `raw_line == NULL || out_buf == NULL || out_cap == 0` → reject immediately.
2. Malformed line `"Ada"` (missing score) → `sscanf` returns `1 != 2` → reject!
3. Trailing garbage? Check with a `%c` sentinel (`sscanf(raw_line, "%15s %d %c", name, &score, &extra) == 2`) so `"Ada 12 junk"` is rejected!
4. Negative or odd score (`"Ada -4"` or `"Ada 7"`) → reject!
5. Tiny `out_cap` (e.g., `out_cap == 4` for `"Ada:6"`) → `snprintf` returns `5 >= 4` → reject!

#### Step 3: Plain-English Plan & Hand-Trace Table
1. Guard pointers and `out_cap > 0`.
2. Parse with `sscanf(raw_line, "%15s %d %c", name, &score, &extra) == 2`.
3. Reject `score < 0` or `!half_checked(score, &halved)`.
4. Format with `snprintf(out_buf, out_cap, "%s:%d", name, halved)` and reject if `n < 0 || (size_t)n >= out_cap`.

| Input `raw_line` | `out_cap` | `sscanf` count | `score` valid? | `snprintf` `n` | Result |
| --- | --- | --- | --- | --- | --- |
| `"Ada 12"` | `16` | `2` | `12 >= 0`, even → `6` | `5 < 16` | `1` (`"Ada:6"`) |
| `"Ada 7"` | `16` | `2` | odd → fail | skipped | `0` |
| `"Ada 12 extra"` | `16` | `3 != 2` | skipped | skipped | `0` |
| `"Ada 12"` | `5` | `2` | `6` | `5 >= 5` (no NUL room!) | `0` |

#### Step 4: Annotated Clean Runnable C17 Code

```c
#include <stdio.h>

static int half_nonneg(int value, int *out) {
    if (out == NULL || value < 0 || value % 2 != 0) {
        return 0;
    }
    *out = value / 2;
    return 1;
}

static int format_half_badge(const char *raw_line, char *out_buf, size_t out_cap) {
    if (raw_line == NULL || out_buf == NULL || out_cap == 0) {
        return 0;
    }
    char name[16];
    int score = 0;
    char extra = '\0';

    /* Expect exactly 2 fields; a 3rd match means unexpected trailing tokens */
    if (sscanf(raw_line, "%15s %d %c", name, &score, &extra) != 2) {
        return 0;
    }
    int halved = 0;
    if (!half_nonneg(score, &halved)) {
        return 0;
    }
    int n = snprintf(out_buf, out_cap, "%s:%d", name, halved);
    if (n < 0 || (size_t)n >= out_cap) {
        return 0;
    }
    return 1;
}

int main(void) {
    char badge[16];
    const char *cases[] = {"Ada 12", "Ada 7", "Ada 12 extra"};
    for (size_t i = 0; i < 3; ++i) {
        badge[0] = '\0';
        int ok = format_half_badge(cases[i], badge, sizeof badge);
        printf("case%zu: ok=%d badge=%s\n", i + 1, ok, ok ? badge : "<rejected>");
    }
    int tight_ok = format_half_badge("Ada 12", badge, 5);
    printf("tight: ok=%d\n", tight_ok);
    return 0;
}
// Output:
// case1: ok=1 badge=Ada:6
// case2: ok=0 badge=<rejected>
// case3: ok=0 badge=<rejected>
// tight: ok=0
```

#### Step 5: Scientific Debugging Habit
Treat every `-Wformat` compiler warning as a **P0 crash bug**. GCC inspects `printf`/`snprintf`/`sscanf` format strings at compile time and immediately catches `%d` vs `%zu`, `%f` vs `%lf`, or missing `&` before your binary even exists!

---

### 6. Build-It-Yourself Mini-Project Lab

**Project: Bounded Identifier Formatter**
A six-byte fixed hardware display field (`char tag[6]`) must hold a complete `"ID-42"` identifier. Your program must format it safely and reject truncation before displaying anything.

**Starter Blueprint** (already loaded in the editor):
```c
#include <stdio.h>

int main(void) {
    char tag[6];
    const char *prefix = "ID";
    int n = snprintf(tag, sizeof tag, "%s-%d", prefix, 42);
    if (n < 0 || (size_t)n >= sizeof tag) {
        return 1;
    }
    puts(tag);
    return 0;
}
// Output: ID-42
```

- **Level 1 · Core:** Run the starter. Then test `420` instead of `42`: verify why `n` becomes `6` (`>= sizeof tag`) and exits with status `1` instead of printing truncated garbage.
- **Level 2 · Edge-Case Armor:** Extract the formatting into a helper function `int make_tag(char *dst, size_t cap, const char *prefix, int id)` with its prototype placed *above* `main`, guarding against `NULL` pointers and `cap == 0`.
- **Level 3 · Senior Engineer Upgrade:** Parse `"ID 84"` with `sscanf(line, "%7s %d", pref, &raw_id)`, halve `raw_id` using an out-pointer function `half(raw_id, &halved)`, and feed `pref` and `halved` into `make_tag` to produce `"ID-42"` end-to-end!

**Repair exercise**

Pass the entire available capacity (`sizeof tag`) to `snprintf` so all five visible characters plus the NUL terminator fit cleanly instead of truncating `"ID-42"` to `"ID-4"`.

```c
#include <stdio.h>

int main(void) {
    char tag[6];
    const char *prefix = "ID";
    int n = snprintf(tag, sizeof tag - 1, "%s-%d", prefix, 42);
    if (n < 0 || (size_t)n >= sizeof tag) {
        return 1;
    }
    puts(tag);
    return 0;
}
```

**Target stdout**

```text
ID-42
```

**Verify the repair**

```sh
gcc -std=c17 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined lab.c -o lab
./lab
```

**Hint & Reasoning:** `snprintf` already reserves 1 byte of its capacity argument for the terminating `'\0'`. Passing `sizeof tag - 1` (`5`) allows only 4 visible characters (`"ID-4"`). Changing `sizeof tag - 1,` to `sizeof tag,` lets all 5 visible bytes plus `'\0'` fit cleanly in 6 bytes.
'''

    ch04 = {
        "id": "c-04-syntax-functions-io",
        "order": 44,
        "language": "c",
        "module": 4,
        "phase": 0,
        "phase_title": "Phase 0 · Complete Syntax Bootcamp",
        "day": 1,
        "sprint_minutes": 45,
        "title": "Function prototypes, out-pointers and formatted I/O",
        "summary": "Separate status codes from results with out-pointers, write strict C17 prototypes, and format or parse text safely with snprintf and sscanf.",
        "body_md": ch04_body,
        "builtins": [
            {"name": "prototype (void)", "signature": "int f(void);", "summary": "Declares a function taking strictly zero arguments in C17 (unlike empty ())."},
            {"name": "const T *p", "signature": "int read(const int *p);", "summary": "Input pointer allowing read access while preventing writes through p."},
            {"name": "T *out", "signature": "int half(int v, int *out);", "summary": "Output pointer letting a function write a computed result into caller-owned storage."},
            {"name": "printf", "signature": 'printf("%d %zu %p\\n", x, n, (void *)p);', "summary": "Formatted output to stdout; cast object pointers to (void *) for %p."},
            {"name": "snprintf", "signature": "int n = snprintf(dst, sizeof dst, fmt, ...);", "summary": "Bounded string formatter; check n < 0 || (size_t)n >= sizeof dst to detect truncation."},
            {"name": "sscanf", "signature": 'sscanf(line, "%7s %d", word, &score)', "summary": "Parses formatted fields from a string; always supply width limits and check the match count."},
            {"name": "puts", "signature": "puts(tag);", "summary": "Prints a NUL-terminated string plus newline with zero format-string risk."},
        ],
        "starter": ch04_starter,
        "syntax_drill": {
            "prompt": "Pass the entire available buffer capacity to snprintf so ID-42 fits without truncation.",
            "broken_code": ch04_broken,
            "expected_stdout": "ID-42\n",
        },
        "quiz": [
            {
                "id": "c-m04-q1",
                "kind": "concept",
                "question": "If a function modifies a plain int parameter passed by value (e.g. value /= 2), does the caller's int variable change?",
                "options": ["Always", "No — C passes a separate local copy", "Only when the value is zero", "Only if a prototype is present"],
                "answer": 1,
                "explanation": "C passes every argument by value, so a parameter lives in its own local stack slot separate from the caller's variable.",
            },
            {
                "id": "c-m04-q2",
                "kind": "concept",
                "question": "Which scanf/sscanf conversion specifier requires a double * argument?",
                "options": ["%f", "%d", "%lf", "%zu"],
                "answer": 2,
                "explanation": "In scanf/sscanf, %f expects float * while %lf expects double * (unlike printf where float promotes to double).",
            },
            {
                "id": "c-m04-q3",
                "kind": "concept",
                "question": "What does sscanf(line, \"%d %d\", &a, &b) return when both integers parse successfully?",
                "options": ["The total number of bytes read", "1", "2", "0"],
                "answer": 2,
                "explanation": "scanf/sscanf returns the exact count of input items successfully matched and assigned.",
            },
            {
                "id": "c-m04-q4",
                "kind": "concept",
                "question": "Which C17 function declaration explicitly promises ZERO arguments?",
                "options": ["int f(void);", "int f();", "int f(int);", "void f();"],
                "answer": 0,
                "explanation": "In C17, empty parentheses int f() leave parameter types unspecified; int f(void) explicitly declares zero parameters.",
            },
            {
                "id": "c-m04-q5",
                "kind": "concept",
                "question": "What minimum char array capacity is required to store a 5-character string like \"ID-42\" via snprintf?",
                "options": ["4 bytes", "5 bytes", "6 bytes", "8 bytes"],
                "answer": 2,
                "explanation": "You need 5 bytes for the visible characters plus 1 byte for the mandatory terminating '\\0' byte (6 bytes total).",
            },
        ],
    }

    return [ch03, ch04]
