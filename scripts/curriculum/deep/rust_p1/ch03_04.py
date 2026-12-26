"""Rust Part 1 — Chapters 3 & 4 (Control Flow & Functions/Closures/Formatting/Modules)."""


def ch03():
    starter = r"""fn classify(input: Option<u8>, bonus: Option<u8>) -> &'static str {
    let Some(mut n) = input else { return "missing" };
    if let Some(extra) = bonus {
        n = n.saturating_add(extra);
    }
    match n {
        0..=5 => "low",
        _ => "high",
    }
}

fn main() {
    println!("{}", classify(Some(4), Some(2))); // Output: high
}"""

    broken = r"""fn classify(input: Option<u8>, bonus: Option<u8>) -> &'static str {
    let Some(mut n) = input else { "missing" };
    if let Some(extra) = bonus {
        n = n.saturating_add(extra);
    }
    match n {
        0..=5 => "low",
        _ => "high",
    }
}

fn main() {
    println!("{}", classify(Some(4), Some(2)));
}"""

    body_md = r"""## Control flow, ranges and pattern exits

Guide execution through branches, loops, ranges, and optional values using Rust's expression-based control flow — where the compiler verifies every path returns a compatible type and no case is missed.

---

### 1. The Big Picture & Mental Model (From Zero)

Real programs make **decisions** and **repeat work**. That is what **control flow** means. Because Rust is expression-oriented, its control flow acts as a built-in safety inspector:

- **`if / else` (Railroad Switch with Cargo Check):** `if` is an expression that **returns a value**. Every branch feeding into `let label = if ...` must deliver the **same type** (all `&str`, never `"zero"` in one branch and `1` in another). And conditions must be a strict `bool` — never an integer!
- **Three Purpose-Built Loops:**
  - **`loop`** repeats unconditionally and can **yield a value** via `break value;` (like a search worker who cannot leave until handing you the answer).
  - **`while`** repeats while a boolean condition holds before each lap.
  - **`for`** walks ranges (`0..3` -> `0, 1, 2`; `1..=3` -> `1, 2, 3`) or collections cleanly without manual index math.
- **Loop Labels (`'outer:`) (Labeled Emergency Exit):** Inside nested row/column loops, a bare `break` only exits the inner loop. Labeling `'outer: for` lets `break 'outer;` exit *both* loops in one jump!
- **`Option<T>`, `match`, `if let`, `let-else` (Sealed Envelope & Security Gate):**
  - Instead of crashing with `null`, Rust represents possibly-missing data as **`Option<T>`** — either `Some(value)` or `None`.
  - **`match`** is an exhaustive checklist (forgetting any case is a compile error!).
  - **`if let`** cleanly handles just one interesting pattern (`Some(extra)`).
  - **`let ... else`** is an **airport security gate**: unpack `Some(n)` right now, or immediately exit (`return` / `break` / `continue`) so the happy path stays flat and un-nested!

---

### 2. Under the Hood: Stack, Heap & Compiler Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Imagine walking down numbered stepping stones where a fence says either "stop *before* stone 3" or "step *onto* stone 3," and a bright fire-exit sign lets you jump straight out of an entire building instead of just one room. At the front door, a guard either hands you your ticket or sends you home immediately — so everyone who makes it inside definitely has a ticket in hand.
>
> - **"Stop before 3" vs "step onto 3"** → **`Range` (`0..3`) vs `RangeInclusive` (`1..=3`)**: Half-open ranges stop at `len` to match zero-based indexing without `- 1` errors, while `..=` explicitly includes the upper bound.
> - **Building-wide fire-exit sign** → **`Labeled Loop Exit` (`'outer:` + `break 'outer`)**: A loop label lets an inner loop terminate both nested loops in one jump the instant a target cell is hit.
> - **Front-door ticket guard** → **`Definite Initialization` in `let-else`**: Because the `else` block must diverge (`return`/`break`/`continue`), `rustc` proves the unpacked variable `n` is 100% initialized on every line below.

#### A. Half-Open (`0..3`) vs Inclusive (`1..=3`) Ranges
Arrays index from `0`, so `0..len` visits every valid index with zero `- 1` errors. Add `=` only when you explicitly include the final endpoint:

```text
0..3  (Range)          --> [ 0 ] -> [ 1 ] -> [ 2 ]   (excludes 3; 3 items)
1..=3 (RangeInclusive) --> [ 1 ] -> [ 2 ] -> [ 3 ]   (includes 3; 3 items)
```

#### B. Nested Grid Search with `'outer:`
Watch execution stop the instant `(row, col) == (1, 2)`:

```text
          col 1     col 2     col 3
row 0 :   visit 1   visit 2   visit 3
row 1 :   visit 4   visit 5 [HIT! break 'outer] ---> EXITS BOTH LOOPS!
row 2 :   (skipped completely!)
Total visits = 5
```

#### C. Definite Initialization in `let-else`
Rust forbids uninitialized variables on ANY path:

```text
               input: Option<u8>
              /                 \
     Some(4) /                   \ None
            v                     v
   bind `mut n = 4`        else { return "missing" }
            |                     X  (diverges — NEVER reaches next line!)
            v
   Next line: `n` is 100% guaranteed initialized!
```

#### Line-by-Line Hand-Trace Table (`classify(Some(4), Some(2))`)

| Step | Line | Stack State | Branch / Decision | Why |
|---|---|---|---|---|
| 1 | `classify(Some(4), Some(2))` | `input=Some(4), bonus=Some(2)` | Enter function | Parameters placed on stack frame. |
| 2 | `let Some(mut n) = input else ...` | `n` (`u8`, mut) = `4` | Matches `Some(4)` | `else` skipped; `n` unwrapped cleanly. |
| 3 | `if let Some(extra) = bonus` | `extra` (`u8`) = `2` | Matches `Some(2)` | Applies optional bonus. |
| 4 | `n = n.saturating_add(extra);` | `n` becomes `6` | Safe add (`4 + 2`) | Clamps at `255` instead of overflowing. |
| 5 | `match n { 0..=5 => ..., _ => ... }` | `6` misses `0..=5` -> hits `_` | Returns `"high"` | Arms tested strictly top-to-bottom. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 · Foundation: `if / else if / else` as an Expression

Rust needs no ternary `?:` operator because `if` itself produces a value — keeping `label` immutable and initialized on every branch:

```rust
fn main() {
    let n = 0;
    let label = if n < 0 {
        "negative"
    } else if n == 0 {
        "zero"
    } else {
        "positive"
    };
    println!("{label}"); // Output: zero
}
```

**Try This Experiment:** Replace `"positive"` with `1`. Read `rustc`'s `expected &str, found integer` error pointing to the first branch that fixed the type.

#### Walkthrough 2 · Subtle Twist: `while` vs Value-Returning `loop`

A `while` or `for` loop might run **zero** times, so it cannot guarantee a value via `break val;`. Only `loop` has no stopping condition of its own, so `break n;` is the sole exit and safely yields `8`:

```rust
fn main() {
    let mut n = 3;
    while n > 1 {
        n -= 1;
    }
    let answer = loop {
        n *= 2;
        if n >= 6 {
            break n;
        }
    };
    println!("{answer}"); // Output: 8
}
```

**Try This Experiment:** Raise `6` to `9`, count the doublings (`1 -> 2 -> 4 -> 8 -> 16`), and verify `answer`.

#### Walkthrough 3 · Ranges & Labeled Nested Exit (`'outer:`)

Declare a label with a leading apostrophe and trailing colon (`'outer:`), then target it with `break 'outer;` or `continue 'outer;`:

```rust
fn main() {
    let mut visits = 0;
    'outer: for row in 0..3 {
        for col in 1..=3 {
            visits += 1;
            if (row, col) == (1, 2) {
                break 'outer;
            }
        }
    }
    println!("{visits}"); // Output: 5
}
```

**Try This Experiment:** Replace `break 'outer;` with `continue 'outer;`. Draw row 2 to explain why `visits` jumps to `8`.

#### Walkthrough 4 · Production Pattern: `let-else`, `if let` & Exhaustive `match`

Unpack required values upfront with `let-else`, apply optional tweaks with `if let`, and classify exhaustively with `match`:

```rust
fn classify(input: Option<u8>, bonus: Option<u8>) -> &'static str {
    let Some(mut n) = input else { return "missing" };
    if let Some(extra) = bonus {
        n = n.saturating_add(extra);
    }
    match n {
        0..=5 => "low",
        _ => "high",
    }
}

fn main() {
    println!("{}", classify(Some(4), Some(2))); // Output: high
}
```

**Try This Experiment:** Test `classify(None, Some(10))` vs `classify(Some(4), None)`. Notice only a missing `input` exits early!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Tool | Yields Value? | `break val`? | Exhaustive? | Best Used When... |
|---|---|---|---|---|
| `if / else` | Yes | No | Needs `else` | Boolean branching |
| `match` | Yes | No | **Yes** | Ranges, enums, `Option`, multi-way rules |
| `if let` | Optional | No | No | Handling a single interesting pattern |
| `let ... else` | Binds vars | Diverges | Guarantees vars | Flat early-exit guard clauses |
| `loop` | **Yes** | **Yes** | N/A | Retries / searching until answer found |
| `while` / `for` | Always `()` | Plain `break` | N/A | Conditional or range/iterator traversal |

> **Famous Trap + Official Fix · `E0308`: Integer Truthiness & Non-Diverging `let-else`**
>
> ```text
> // DOES NOT COMPILE #1:
> if count { ... }                      // ERROR E0308: expected `bool`, found integer
>
> // DOES NOT COMPILE #2:
> let Some(n) = input else { "missing" }; // ERROR E0308: `else` clause does not diverge
> ```
>
> **Why `rustc` protected you:** Integer truthiness hides whether `-1` means valid or error, and a non-diverging `let-else` would leave `n` uninitialized!
> **Official Fix:** Write explicit comparisons (`if count > 0` or `if count != 0`), and always end `let-else` fallbacks with `return`, `break`, `continue`, or `panic!`.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** When searching a warehouse grid aisle by aisle for the very first hot box, skip broken thermometers instead of crashing, and sound the alarm and walk straight out the moment you find the first overheating shelf.
>
> - **Simple Rule** → **Engineering Invariant**: Skip `None` sensors safely via `let Some(temp) = grid[row][col] else { continue }`, classify `80..=99` vs `100..=255` exhaustively, and exit both loops on the first row-major hit via `break 'scan`.
> - **What Breaks First** → **Real Failure Mode**: A plain `break` exits only the inner column loop so later rows overwrite the first hotspot, and unwrapping `None` panics whenever any sensor goes offline.

Suppose you are building a **3×3 Warehouse Thermal Grid Scanner** that finds the **first overheating cell** (`>= 80` °C) while skipping offline sensors (`None`).

1. **Contract (Inputs, Outputs & Invariant):**
   - *Input:* `[[Option<u8>; 3]; 3]` grid.
   - *Output:* `Option<(usize, usize, &'static str)>` (`80..=99` = `"warn"`, `100..=255` = `"critical"`).
   - *Invariant:* Offline sensors (`None`) never crash; stop immediately on the *first* hit in row-major order.
2. **Edge-Case Interrogation:**
   - *All sensors `None`:* Skips all 9 cells via `let-else { continue }` and returns `None`.
   - *Boundary `79` vs `80` vs `100`:* `79` safe, `80` warn, `100` critical.
   - *Multiple hotspots:* `break 'scan` stops before later rows can overwrite the first hit.
3. **Plain-English Plan + Hand-Trace Table:** Loop `'scan: for row in 0..3`, inner `for col in 0..3`, skip `None` with `let Some(temp) = ... else { continue };`, classify & `break 'scan` on `>= 80`.

| `(row, col)` | Cell | Action | `alert` |
|---|---|---|---|
| `(0, 0)` | `Some(42)` | `< 80`, skip | `None` |
| `(0, 1)` | `None` | `continue` | `None` |
| `(0, 2)` | `Some(79)` | `< 80`, safe | `None` |
| `(1, 0)` | `Some(104)` | `>= 80` -> `"critical"`, `break 'scan`! | `Some((1, 0, "critical"))` |

4. **Annotated Clean Runnable Rust Code:**

```rust
fn find_first_alert(grid: [[Option<u8>; 3]; 3]) -> Option<(usize, usize, &'static str)> {
    let mut alert = None;

    'scan: for row in 0..3 {
        for col in 0..3 {
            let Some(temp) = grid[row][col] else { continue };
            if temp >= 80 {
                let tier = match temp {
                    80..=99 => "warn",
                    _ => "critical",
                };
                alert = Some((row, col, tier));
                break 'scan;
            }
        }
    }

    alert
}

fn main() {
    let grid = [
        [Some(42), None, Some(79)],
        [Some(104), Some(85), Some(60)],
        [Some(20), Some(30), Some(90)],
    ];
    let hit = find_first_alert(grid);
    assert_eq!(hit, Some((1, 0, "critical")));
    println!("{hit:?}"); // Output: Some((1, 0, "critical"))
}
```

5. **Scientific Debugging Habit:** When a loop is off by 1, check `..` vs `..=` first. When a `match` returns the wrong label, check arm order from top to bottom!

---

### 6. Build-It-Yourself Mini-Project Lab

**Starter Blueprint:** Your editor starts with `classify(input: Option<u8>, bonus: Option<u8>) -> &'static str` using `let-else`, `if let`, and `match` (printing `high`).

- **Level 1 · Core:** Expand `match n` into four tiers: `0 => "zero"`, `1..=5 => "low"`, `6..=20 => "medium"`, `_ => "high"`, testing all four tiers plus `None` with `assert_eq!`.
- **Level 2 · Edge-Case Armor:** Verify `classify(Some(250), Some(20))` saturates cleanly to `"high"` without panicking, and `classify(Some(5), None)` returns `"low"`.
- **Level 3 · Senior Engineer Upgrade:** Add `fn first_high(readings: &[Option<u8>]) -> Option<usize>` scanning a slice, skipping `None` with `let-else { continue }`, and returning the index of the first `"high"` reading (testing an all-`None` slice too).

**Repair exercise**

Make the missing-input `else` branch diverge by returning `"missing"` so `n` is definitely bound on every continuing path.

```rust
fn classify(input: Option<u8>, bonus: Option<u8>) -> &'static str {
    let Some(mut n) = input else { "missing" };
    if let Some(extra) = bonus {
        n = n.saturating_add(extra);
    }
    match n {
        0..=5 => "low",
        _ => "high",
    }
}

fn main() {
    println!("{}", classify(Some(4), Some(2)));
}
```

**Expected stdout**

```text
high
```
"""

    return {
        "id": "rs-03-syntax-control",
        "order": 23,
        "language": "rust",
        "module": 3,
        "phase": 0,
        "phase_title": "Phase 0 · Complete Syntax Bootcamp",
        "day": 1,
        "sprint_minutes": 30,
        "title": "M3 · Control flow, ranges and pattern exits",
        "summary": "Search a grid and extract optional readings using branches that produce values or leave the current calculation.",
        "body_md": body_md,
        "builtins": [
            {"name": "if", "signature": "let x = if ok { 1 } else { 0 };", "summary": "Select between branches with a strict bool condition and compatible types."},
            {"name": "loop", "signature": "let v = loop { break 2; };", "summary": "Repeat unconditionally and optionally yield a value via break."},
            {"name": "while", "signature": "while n > 0 { n -= 1; }", "summary": "Repeat while a boolean condition holds before each iteration."},
            {"name": "for", "signature": "for i in 0..3 { ... }", "summary": "Iterate cleanly over ranges or collections without manual index bugs."},
            {"name": "match", "signature": "match n { 0..=5 => ..., _ => ... }", "summary": "Exhaustively branch on values, ranges, and patterns in top-down order."},
            {"name": "if let", "signature": "if let Some(x) = opt { ... }", "summary": "Run a block only when a value matches one specific pattern."},
            {"name": "let-else", "signature": "let Some(x) = opt else { return; };", "summary": "Bind a pattern or diverge immediately to avoid deep nesting."},
        ],
        "starter": starter,
        "quiz": [
            {
                "id": "rs-m03-q1",
                "kind": "concept",
                "question": "How many integers are produced by the inclusive range `2..=5`?",
                "code": "",
                "options": ["4", "3", "5", "2"],
                "answer": 0,
                "explanation": "An inclusive range `..=` includes both endpoints, yielding `2`, `3`, `4`, and `5` — four numbers total.",
            },
            {
                "id": "rs-m03-q2",
                "kind": "concept",
                "question": "Which Rust loop construct accepts `break 7;` to produce a value from the loop expression?",
                "code": "",
                "options": ["while", "loop", "for", "while let"],
                "answer": 1,
                "explanation": "Only `loop` can yield a value through `break expr;`, because `while` and `for` may exit without executing a single iteration.",
            },
            {
                "id": "rs-m03-q3",
                "kind": "concept",
                "question": "Inside nested loops, what does `continue 'outer;` do?",
                "code": "",
                "options": [
                    "Exits the entire `main` function",
                    "Exits both loops immediately",
                    "Jumps to the next iteration of the loop labeled `'outer`",
                    "Repeats only the inner loop body",
                ],
                "answer": 2,
                "explanation": "A labeled `continue` abandons the rest of the current outer iteration and advances directly to the next iteration of `'outer`.",
            },
            {
                "id": "rs-m03-q4",
                "kind": "concept",
                "question": "What MUST the `else` block of a `let Some(x) = opt else { ... };` statement do?",
                "code": "",
                "options": [
                    "Return `true`",
                    "Bind a default value for `x`",
                    "Print a diagnostic message",
                    "Diverge (exit the current path via `return`, `break`, `continue`, or `panic!`)",
                ],
                "answer": 3,
                "explanation": "Because `x` must be definitely initialized on every line after `let-else`, the `else` branch must never fall through.",
            },
            {
                "id": "rs-m03-q5",
                "kind": "concept",
                "question": "When two arms in a `match` expression could both match the same value, which arm executes?",
                "code": "",
                "options": [
                    "The first matching arm (top-to-bottom order)",
                    "The last matching arm",
                    "Both arms execute sequentially",
                    "The arm with the smallest range",
                ],
                "answer": 0,
                "explanation": "Rust evaluates `match` arms strictly in source order and runs only the first arm whose pattern (and optional guard) matches.",
            },
        ],
        "syntax_drill": {
            "prompt": "Make the missing-input branch exit with return so n is definitely bound.",
            "broken_code": broken,
            "expected_stdout": "high",
        },
    }


def ch04():
    starter = r"""mod report {
    fn scale(x: u32) -> u64 {
        u64::from(x) * 2
    }

    pub fn line(x: u32) -> String {
        format!("score={:03}", scale(x))
    }
}

use crate::report::line;

fn main() {
    println!("{}", line(6)); // Output: score=012
}"""

    broken = r"""mod report {
    fn scale(x: u32) -> u64 {
        u64::from(x) * 2
    }

    fn line(x: u32) -> String {
        format!("score={:03}", scale(x))
    }
}

use crate::report::line;

fn main() {
    println!("{}", line(6));
}"""

    body_md = r"""## Functions, closures, formatting and modules

Separate validation, calculation, and presentation behind typed functions, environment-capturing closures, compile-time checked format strings, and private-by-default modules.

---

### 1. The Big Picture & Mental Model (From Zero)

To keep growing programs clean and testable, Rust gives you **four modular building blocks**:

- **Functions (`fn`) = Kitchen Prep Stations with Order Tickets:** Every parameter and return type is written explicitly (`fn half(n: i32) -> i32`). Rust never guesses function signatures because a signature is a permanent contract between caller and callee.
- **The Never Type (`!`) = A One-Way Ejector Seat:** A function returning `-> !` (like one that always calls `panic!`) never returns normally. Because it can never hand back a mismatched value, `!` fits cleanly inside any branch!
- **Closures (`|x| x + offset`) = A Helper Carrying a Pocket Sticky Note:** Unlike a `fn`, a closure can **capture** local variables from its enclosing scope (`&T` to read, `&mut T` to mutate, or `move` to take ownership).
- **Formatting (`println!` & `format!`) = A Checked Label Printer:** `println!` writes to stdout; `format!` builds and returns an owned `String`. Everything after `:` inside `{...}` controls alignment (`<`, `>`, `^`), zero-padding (`04`), decimal precision (`.2`), or Debug inspection (`:?`, `:#?`).
- **Modules (`mod`, `pub`, `use`) = Locked Workshops with a Front Window:** Everything inside `mod report` is **private by default**. Marking an item **`pub`** opens a deliberate front service window, and **`use`** creates a local shortcut path (`line(6)` instead of `crate::report::line(6)`).

---

### 2. Under the Hood: Stack, Heap & Compiler Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Calling a helper function stacks a fresh notepad on top of yours and tears it off when the helper hands back an answer. A closure is just a tiny backpack holding sticky notes pointing to variables from your desk — and a module is a locked workshop where only the front counter window is open to visitors.
>
> - **Stacked temporary notepad** → **`Call Stack Frame`**: Calling `half(8)` pushes a frame for parameter `n = 8`, runs its body, and pops the frame cleanly upon returning `4`.
> - **Tiny backpack of borrowed sticky notes** → **`Compiler-Generated Closure Struct` (`Fn` / `FnMut` / `FnOnce`)**: Rust compiles each closure into a zero-magic stack struct holding `&i32` (`Fn`, read-only) or `&mut i32` (`FnMut`, mutable), releasing borrows at last use via NLL.
> - **Locked workshop with one front window** → **`Module Privacy Tree` (`mod` / `pub` / `use`)**: Items inside `mod report` are private by default (`E0603` if called directly), exposing only explicitly `pub` entry points.

#### A. Call Stack Frames (`main()` calling `half(8)`)
Each call pushes a frame holding its parameters and locals, then pops cleanly on return:

```text
1. main() calls half(8):
   +------------------------------+
   | half() frame: n = 8 (i32)    |  <-- active frame on top
   +------------------------------+
   | main() frame (waiting)       |
   +------------------------------+

2. half(8) returns 4 -> frame popped -> main() prints 4!
```

#### B. Closures Are Compiler-Generated Structs (Zero Magic!)
Behind the scenes, Rust compiles each closure into a tiny stack struct holding *only* the captured variables:

```text
let offset = 3;
let adjust = |x: i32| x + offset;  // hidden struct { offset: &i32 }      -> Fn (read-only)

let mut calls = 0;
let mut tick = || calls += 1;      // hidden struct { calls: &mut i32 }   -> FnMut (mutable)
```

That explains why `tick` needs `let mut tick` (calling it mutates through its captured `&mut i32`), and why Rust has three callable traits: **`Fn`** (reads), **`FnMut`** (mutates), and **`FnOnce`** (consumes captures).

#### C. Module Privacy Tree (`crate::report`)

```text
crate (root)
 ├── mod report
 │    ├── fn scale(x: u32) -> u64       [PRIVATE — internal helper only]
 │    └── pub fn line(x: u32) -> String  [PUBLIC  — exposed API window]
 └── fn main() -> `use crate::report::line;` (allowed!) | `report::scale(6)` (E0603!)
```

#### Line-by-Line Hand-Trace Table (Shared vs Mutable Closure Captures)

| Step | Line | Stack / Capture State | Why |
|---|---|---|---|
| 1 | `let offset = 3;` | `offset = 3` (`i32`) | Immutable stack local. |
| 2 | `let adjust = \|x: i32\| x + offset;` | `adjust` captures `&offset` | Shared read-only borrow (`Fn`). |
| 3 | `let mut calls = 0;` | `calls = 0` (`i32`, mut) | Mutable counter on stack. |
| 4 | `let mut tick = \|\| calls += 1;` | `tick` captures `&mut calls` | Exclusive mutable borrow (`FnMut`). |
| 5 | `tick(); tick();` | `calls`: `0 -> 1 -> 2` | Mutates `calls` through `tick`. |
| 6 | `println!("{} {calls}", adjust(5));` | `tick` unused after step 5 -> prints `8 2` | `tick`'s borrow ends (NLL), unlocking `calls`! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 · Foundation: Typed Functions, Tail Returns & Never (`!`)

Read `fn half(n: i32) -> i32` out loud: *"Give me one signed 32-bit integer `n`, and I promise to hand back one signed 32-bit integer."* Notice there is no `return` keyword on `n / 2` — because there is no trailing semicolon, `n / 2` is the function's tail expression and becomes its return value automatically.

```rust
fn fail() -> ! {
    panic!("negative sample")
}

fn half(n: i32) -> i32 {
    if n < 0 {
        fail()
    }
    n / 2
}

fn main() {
    println!("{}", half(8)); // Output: 4
}
```

Why does `if n < 0 { fail() }` compile cleanly even without an `else` branch? Because `fail()` returns `!` (the **never type**), proving to `rustc` that execution aborts via `panic!` and never falls out of the `if` with a bogus type. Reserve `panic!` for unrecoverable bugs; for expected bad user input, prefer `Option` or `Result`.

**Try This Experiment:** Test `half(7)` (truncates to `3`) and swap `n / 2` for an explicit `return n / 2;`.

#### Walkthrough 2 · Subtle Twist: Capturing Locals vs `move` Closures

Compare a closure (`|x: i32| x + offset`) with a nested `fn`: a nested `fn` cannot see `offset` at all, whereas a closure automatically inspects its body and picks the **least restrictive** capture mode (`&T` first, then `&mut T`, then move by value):

```rust
fn main() {
    let offset = 3;
    let adjust = |x: i32| x + offset;
    let mut calls = 0;
    let mut tick = || calls += 1;
    tick();
    tick();
    println!("{} {calls}", adjust(5)); // Output: 8 2
}
```

Watch the subtle twist with **`move`**: writing `move || calls += 1` forces the closure to take **ownership** of `calls` inside its hidden struct. Because `i32` implements `Copy`, `move` copies `0` into the closure's private field, so calling `tick()` twice updates only the closure's internal copy while outer `calls` stays `0`!

**Try This Experiment:** Add `move` before `|| calls += 1` and run it — watch outer `{calls}` stay `0`!

#### Walkthrough 3 · Format Specifiers (`format!`, `:?`, `:#?`, Width & Zero-Pad)

```rust
fn main() {
    let data = [2, 7];
    let compact = format!("{data:?}");
    let pretty = format!("{data:#?}");
    assert!(pretty.contains('\n'));
    let tag = format!("{:>5}", "ok");
    println!("|{tag}| {compact} {:04}", 7); // Output: |   ok| [2, 7] 0007
}
```

- `{:?}` / `{:#?}`: compact vs pretty multi-line Debug output.
- `{:>5}` / `{:<5}` / `{:^5}`: right, left, or center align to minimum width 5.
- `{:04}`: zero-pad to 4 digits; `{:.2}`: 2 decimal places on floats.

**Try This Experiment:** Switch `{:>5}` to `{:<5}` keeping the `|...|` bars so trailing spaces stand out, and print literal braces using `{{` and `}}`.

#### Walkthrough 4 · Production Pattern: Encapsulated Module API (`mod`, `pub`, `use`)

```rust
mod report {
    fn scale(x: u32) -> u64 {
        u64::from(x) * 2
    }

    pub fn line(x: u32) -> String {
        format!("score={:03}", scale(x))
    }
}

use crate::report::line;

fn main() {
    println!("{}", line(6)); // Output: score=012
}
```

Keeping `scale` private lets you refactor internal math later without breaking any caller! Use `pub(crate)` when an item should be shared across files inside your crate but hidden from external library users.

**Try This Experiment:** Alias the import (`use crate::report::line as render;`) and try calling `crate::report::scale(6)` to observe privacy error `E0603`.

---

### 4. Side-by-Side Comparisons & Famous Traps

| Feature | Named Function (`fn`) | Closure (`\|x\| ...`) |
|---|---|---|
| Type annotations | **Mandatory** on all params & returns | Optional (inferred from first use) |
| Captures enclosing locals? | **No** (completely isolated) | **Yes** (`&T`, `&mut T`, or `move`) |
| Best suited for | Public APIs, reusable building blocks | Short inline callbacks & iterator steps |

| Specifier | Trait Needed | Example Input | Output | Typical Use |
|---|---|---|---|---|
| `{}` | `Display` | `42`, `"ok"` | `42`, `ok` | User-facing text, reports |
| `{:?}` | `Debug` | `[2, 7]` | `[2, 7]` | Arrays, structs, `Option`, logs |
| `{:#?}` | `Debug` (alt) | `[2, 7]` | Multi-line indented | Inspecting nested structs |
| `{:>5}` / `{:04}` / `{:.2}` | `Display` | `"ok"` / `7` / `1.5` | `   ok` / `0007` / `1.50` | Tables, IDs, currencies |

> **Famous Trap + Official Fix · `E0277` (Printing Arrays with `{}`) & `E0603` (Private Helper)**
>
> ```text
> // DOES NOT COMPILE #1 (E0277):
> let data = [2, 7];
> println!("{data}");       // `[i32; 2]` doesn't implement `Display`
>
> // DOES NOT COMPILE #2 (E0603):
> crate::report::scale(6);  // function `scale` is private
> ```
>
> **Why `rustc` protected you:** Arrays have no single universal user-facing layout, and private-by-default modules prevent internal helpers from leaking into your public API.
> **Official Fix:** Use `{:?}` / `{:#?}` for developer inspection (or format elements explicitly for users), and add `pub` only on intentional API entry points.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Hide the messy label-cleaning rule inside the shipping room so callers can never skip it, switch to a bigger counter before doubling big numbers, and pad short names without ever chopping long names off.
>
> - **Simple Rule** → **Engineering Invariant**: Keep `clean_tag` private inside `mod telemetry` so empty tags always normalize to `"UNKNOWN"`, widen `raw: u32` with `u64::from(raw)` inside the `calibrate` closure before `* 2 + bias`, and format with minimum width `{:>7}`.
> - **What Breaks First** → **Real Failure Mode**: Doubling `u32::MAX` in 32 bits overflows, blank tags corrupt aligned log columns, and making internal helpers `pub` leaks implementation details into callers.

Suppose we need a **Telemetry Score Formatter** module that handles empty tags safely, widens `u32` losslessly so `u32::MAX` never overflows, applies a calibration bias closure, and outputs fixed-width log entries.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Module API:* `telemetry::render(tag: &str, value: u64) -> String` producing `"[  CAM-1] score=0042"`.
   - *Invariant:* Empty tag `""` becomes `"UNKNOWN"`; `u32::MAX` never overflows; width `{:>7}` is a minimum (never truncates long tags!).
2. **Edge-Case Interrogation:**
   - *Empty tag `""`:* Caught by private `clean_tag` helper.
   - *`raw = u32::MAX`:* `u64::from(raw) * 2 + bias` fits comfortably in `u64`.
   - *`value = 0`:* `{:04}` renders `0000` cleanly.
3. **Plain-English Plan + Hand-Trace Table:** Keep `clean_tag` private inside `mod telemetry`, expose `pub fn render`, capture `bias` in a `calibrate` closure in `main()`.

| `tag` | `raw` | `calibrate(raw)` (`×2 + 10`) | `render` output |
|---|---|---|---|
| `"CAM-1"` | `16` | `42` | `"[  CAM-1] score=0042"` |
| `""` | `0` | `10` | `"[UNKNOWN] score=0010"` |

4. **Annotated Clean Runnable Rust Code:**

```rust
mod telemetry {
    fn clean_tag(tag: &str) -> &str {
        if tag.is_empty() { "UNKNOWN" } else { tag }
    }

    pub fn render(tag: &str, value: u64) -> String {
        let label = clean_tag(tag);
        format!("[{label:>7}] score={value:04}")
    }
}

use crate::telemetry::render;

fn main() {
    let bias: u64 = 10;
    let calibrate = |raw: u32| u64::from(raw) * 2 + bias;

    let a = render("CAM-1", calibrate(16));
    let b = render("", calibrate(0));

    assert_eq!(a, "[  CAM-1] score=0042");
    assert_eq!(b, "[UNKNOWN] score=0010");
    println!("{a} | {b}"); // Output: [  CAM-1] score=0042 | [UNKNOWN] score=0010
}
```

5. **Scientific Debugging Habit:** Invisible whitespace bugs vanish the instant you print formatted strings with `{s:?}` — quotes expose every hidden space, tab, or newline!

---

### 6. Build-It-Yourself Mini-Project Lab

**Starter Blueprint:** Your editor starts with `mod report` (private `scale`, public `line`) imported via `use crate::report::line;` (printing `score=012`).

- **Level 1 · Core:** Add `pub fn ratio_line(hits: u32, total: u32) -> String` formatting a percentage with `{:.2}%` using `f64::from(...)`, guarding `total == 0` so it never outputs `NaN`.
- **Level 2 · Edge-Case Armor:** Add a mutable closure `let mut next_id = || { ... };` in `main()` generating sequential IDs `1, 2, 3`, and verify `line(u32::MAX)` works with zero overflow.
- **Level 3 · Senior Engineer Upgrade:** Add a nested submodule `mod style` inside `mod report` with `pub(super) fn pad(s: &str) -> String` (visible to `report`, invisible to `main()`) and assert its formatted result!

**Repair exercise**

Expose `line` publicly to its parent module while keeping `scale` private inside `mod report`.

```rust
mod report {
    fn scale(x: u32) -> u64 {
        u64::from(x) * 2
    }

    fn line(x: u32) -> String {
        format!("score={:03}", scale(x))
    }
}

use crate::report::line;

fn main() {
    println!("{}", line(6));
}
```

**Expected stdout**

```text
score=012
```
"""

    return {
        "id": "rs-04-syntax-functions-fmt",
        "order": 24,
        "language": "rust",
        "module": 4,
        "phase": 0,
        "phase_title": "Phase 0 · Complete Syntax Bootcamp",
        "day": 1,
        "sprint_minutes": 30,
        "title": "M4 · Functions, closures, formatting and modules",
        "summary": "Turn a measurement into a printable report. Separate validation, calculation and presentation behind function signatures.",
        "body_md": body_md,
        "builtins": [
            {"name": "fn", "signature": "fn id(x: i32) -> i32 { x }", "summary": "Declare a typed function with explicit parameter and return contracts."},
            {"name": "never (!)", "signature": "fn stop() -> ! { panic!() }", "summary": "Return type for functions that never return normally."},
            {"name": "closure", "signature": "|x: i32| x + offset", "summary": "Anonymous callable value that can capture enclosing locals."},
            {"name": "format!", "signature": 'format!("{x:?}")', "summary": "Construct and return an owned formatted String."},
            {"name": "println!", "signature": 'println!("{x:>6}")', "summary": "Write formatted text plus a newline to standard output."},
            {"name": "mod", "signature": "mod report { ... }", "summary": "Group items inside a namespace where items are private by default."},
            {"name": "pub", "signature": "pub fn line(x: u32) -> String", "summary": "Expose an item outside its defining module."},
            {"name": "use", "signature": "use crate::report::line;", "summary": "Bind a shorter local name to a module path."},
        ],
        "starter": starter,
        "quiz": [
            {
                "id": "rs-m04-q1",
                "kind": "concept",
                "question": "Which Rust type describes a function that never returns normally (e.g., always panics or loops forever)?",
                "code": "",
                "options": ["()", "bool", "!", "None"],
                "answer": 2,
                "explanation": "The never type `!` has zero values and signifies that a diverging function never returns control to its caller.",
            },
            {
                "id": "rs-m04-q2",
                "kind": "concept",
                "question": "Which syntax can capture an enclosing local variable `k` from `main()`?",
                "code": "",
                "options": [
                    "fn f(x: i32) -> i32 { x + k }",
                    "mod k;",
                    "use k;",
                    "|x| x + k",
                ],
                "answer": 3,
                "explanation": "Closures capture variables from their surrounding scope automatically, whereas nested `fn` items cannot access enclosing locals.",
            },
            {
                "id": "rs-m04-q3",
                "kind": "concept",
                "question": "Which macro builds and returns an owned `String` without printing to the terminal?",
                "code": "",
                "options": ["format!", "println!", "eprintln!", "assert!"],
                "answer": 0,
                "explanation": "`format!` allocates and returns a `String`, making it ideal for building reports, logging, and unit-testing output.",
            },
            {
                "id": "rs-m04-q4",
                "kind": "concept",
                "question": "Which format placeholder requests pretty-printed, multi-line `Debug` output?",
                "code": "",
                "options": ["{:?}", "{:#?}", "{:>8}", "{}"],
                "answer": 1,
                "explanation": "Adding the `#` alternate flag to `{:?}` activates pretty-printed Debug formatting with newlines and indentation.",
            },
            {
                "id": "rs-m04-q5",
                "kind": "concept",
                "question": "What does a private `use crate::report::line;` statement inside `main`'s module do?",
                "code": "",
                "options": [
                    "Makes every item inside `report` public",
                    "Copies the compiled function bytes into `main`",
                    "Introduces a convenient local shortcut name for `line` in this scope",
                    "Executes `line` immediately at compile time",
                ],
                "answer": 2,
                "explanation": "`use` only brings a path into local scope for name resolution; it never bypasses module privacy rules.",
            },
        ],
        "syntax_drill": {
            "prompt": "Expose line to its parent while leaving scale private.",
            "broken_code": broken,
            "expected_stdout": "score=012",
        },
    }
