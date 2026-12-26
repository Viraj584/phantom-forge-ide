"""Rust Part 1 — Chapters 5 & 6 (Ownership/Moves & Borrowing/Slices)."""


def ch05():
    starter = r"""struct Ticket(&'static str);

impl Drop for Ticket {
    fn drop(&mut self) {
        print!("{} ", self.0);
    }
}

fn main() {
    let first = Ticket("A");
    {
        let _second = Ticket("B");
    }
    drop(first);
    println!("done"); // Output: B A done
}"""

    broken = r"""struct Ticket(&'static str);

impl Drop for Ticket {
    fn drop(&mut self) {
        print!("{} ", self.0);
    }
}

fn main() {
    let first = Ticket("A");
    {
        let _second = Ticket("B");
    }
    first.drop();
    println!("done");
}"""

    body_md = r"""## Ownership, moves, Copy, Clone and Drop

Welcome to the beating heart of Rust! Follow a heap text buffer from creation, through moves and clones, to deterministic cleanup — with zero garbage collector and zero memory leaks.

---

### 1. The Big Picture & Mental Model (From Zero)

When your program requests growable memory from the OS (for user text, files, or network packets), **who frees that memory, and when?**
- **Manual `malloc`/`free` (C/C++):** Forget to free -> **memory leak**. Free twice -> **double-free** exploit. Read after free -> **use-after-free** (the #1 systems security bug for decades).
- **Garbage Collection (Python/Java/Go):** Safe, but adds RAM overhead and runtime collector pauses.

Rust invented a **third way**: **Ownership**, enforced at compile time with zero runtime cost! Picture the **Single House Deed Analogy**:
- **Single Owner:** Every heap value (`String`) has **exactly ONE owner** holding the deed at any instant.
- **Move (`let b = a;`):** Handing the deed to `b` means **`a` no longer owns the house!** Zero heap bytes are copied — only the deed changes hands.
- **`Copy` (`let m = n;` for `u32`):** Tiny fixed-size values live solely on the stack with no heap house; assignment simply photocopies the sticky note so BOTH `n` and `m` stay valid.
- **`Clone` (`a.clone()`):** Explicitly builds a brand-new duplicate house on the heap so edits to `b` never touch `a`.
- **`Drop` (The Automatic Janitor):** The instant an owner leaves its `{ ... }` scope, Rust automatically runs `Drop::drop` to free the heap bytes. One owner means **never freed twice, never forgotten**!

---

### 2. Under the Hood: Stack, Heap & Compiler Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A `String` is a claim ticket in your pocket pointing to a toy bin in a big warehouse: handing the ticket to a friend moves ownership with zero heavy lifting, while cloning actually builds a second toy bin full of duplicate toys. You are never allowed to photocopy a ticket that triggers a warehouse cleanup crew, because two tickets would tell the crew to smash the same bin twice.
>
> - **Pocket claim ticket pointing to a warehouse bin** → **`String` Stack Handle (`{ ptr, len, cap }`) + Heap Buffer**: The 24-byte stack handle tracks the heap address, active byte count, and reserved capacity while the actual UTF-8 bytes live on the heap.
> - **Handing over the one ticket vs building a second bin** → **`Move` (`let b = a;`) vs `Clone` (`a.clone()`)**: Moving copies 0 heap bytes and statically invalidates `a` (`E0382`), whereas `clone()` allocates a brand-new independent heap buffer.
> - **No photocopying cleanup tickets** → **`Copy` vs `Drop` Mutual Exclusion**: Any type that frees resources in `Drop` cannot be `Copy`, guaranteeing one sole owner frees the heap buffer exactly once at `}`.

A **`String`** splits across two regions of RAM:
- **Stack (fast, fixed-size LIFO):** Holds the 24-byte `String` handle on 64-bit CPUs — logically `{ ptr, len, cap }` (field order is unspecified under `#[repr(Rust)]`).
- **Heap (dynamic warehouse):** Holds the actual growable UTF-8 byte buffer.

Watch **BEFORE → AFTER** for a **Move** (`let b = a;`) versus a **Clone** (`let b = a.clone();`):

```text
BEFORE MOVE: let a = String::from("ink");
  STACK                                   HEAP
  a: { ptr: 0x7f10, len: 3, cap: 3 } ---> 0x7f10: [i][n][k]

AFTER MOVE: let b = a;   (0 heap bytes copied! `a` is statically invalidated!)
  a: [MOVED — compile error E0382 if read!]
  b: { ptr: 0x7f10, len: 3, cap: 3 } ---> 0x7f10: [i][n][k]
  (At `}`, ONLY `b` frees 0x7f10 -> ZERO risk of double-free!)

AFTER CLONE: let b = a.clone();   (Explicit deep copy -> two independent buffers!)
  a: { ptr: 0x7f10, len: 3, cap: 3 } ---> 0x7f10: [i][n][k]
  b: { ptr: 0x8a40, len: 3, cap: 3 } ---> 0x8a40: [i][n][k]
```

**Why `Copy` and `Drop` Are Mutually Exclusive:** If `String` were `Copy`, both `a` and `b` would point to `0x7f10`, and `Drop` would free `0x7f10` twice! Therefore, any type implementing `Drop` (or containing a non-`Copy` field) can **never** implement `Copy`.

#### Line-by-Line Hand-Trace Table (Move Into Function & Return Out)

| Step | Line | Stack / Heap / Ownership State | Why |
|---|---|---|---|
| 1 | `let a = String::from("ink");` | `a` owns heap `H1="ink"` (`len=3, cap>=3`) | Allocates UTF-8 buffer on heap. |
| 2 | `let b = decorate(a);` | Ownership moves `a` -> `mut word` | `a` is statically invalidated; 0 heap copy. |
| 3 | `word.push('!');` | `H1` grows to `"ink!"` (reallocs if needed) | Exclusive ownership makes mutation safe. |
| 4 | `word` (tail return) | Ownership moves `word` -> `b` | `decorate` does NOT drop `word` since it moved out! |
| 5 | `println!("{b}");` | Prints `ink!` | `b` is the sole live owner. |
| 6 | `}` (end of `main`) | `Drop::drop(&mut b)` frees heap | Deterministic zero-leak cleanup! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 · Foundation: Stack Handle, `len`, and `capacity`

A `String` tracks **two** separate byte counts: `len()` is how many UTF-8 bytes are currently stored, while `capacity()` is how many bytes the heap warehouse slot can hold *before* Rust has to request a bigger slot and copy the bytes over.

```rust
fn main() {
    let n = 3usize;
    let text = String::from("ink");
    assert!(text.capacity() >= n);
    println!("{} {}", text.len(), text); // Output: 3 ink
}
```

When `main()` hits `}`, `n` simply disappears with the stack frame (zero heap work), while `text` automatically runs `Drop::drop` to hand its heap bytes back to the OS allocator.

**Try This Experiment:** Create `let mut buf = String::with_capacity(20);`, push `"ink"`, and compare `len()` vs `capacity()` before and after pushing. Notice `capacity` stays `20` — zero reallocation!

#### Walkthrough 2 · Moving Ownership Across a Function Boundary

Passing `a` by value (`word: String`) transfers the house deed into `decorate`. Notice `mut word: String` lets `decorate` mutate the buffer even though `a` was immutable in `main()` — because `decorate` is now the brand-new owner! Returning `word` moves the deed straight back out to `b` without copying the heap text:

```rust
fn decorate(mut word: String) -> String {
    word.push('!');
    word
}

fn main() {
    let a = String::from("ink");
    let b = decorate(a);
    println!("{b}"); // Output: ink!
}
```

Because `word` moves out as the return value, `decorate` does **not** free the heap buffer on exit — responsibility travels smoothly to `b`.

**Try This Experiment:** Add `println!("{a}");` after `decorate(a)` and inspect `E0382`. Then shadow `let a = decorate(a);` to see why rebinding cleanly reuses the name.

#### Walkthrough 3 · Subtle Twist: `Copy` vs `Move` vs `Clone`

A super common beginner myth is *"stack values copy, heap values move."* That is **false**! Assignment behavior depends strictly on whether the type implements the **`Copy` trait**: `u32` (even if read out of a heap box!) copies implicitly, whereas `String` (even though its 24-byte handle sits on the stack!) moves unless you explicitly call `.clone()`. Forcing `.clone()` keeps expensive $O(n)$ heap copies visible in every code review:

```rust
fn main() {
    let n = 2u32;
    let m = n; // Copy: both n and m stay valid
    let a = String::from("red");
    let mut b = a.clone(); // Clone: explicit independent heap copy
    b.push('!');
    println!("{n} {m} {a} {b}"); // Output: 2 2 red red!
}
```

**Try This Experiment:** Replace `a.clone()` with `a` (and remove `a` from `println!`) to avoid the extra allocation when the original text is no longer needed.

#### Walkthrough 4 · Production Pattern: Deterministic `Drop` & LIFO Order

Locals always drop in **reverse declaration order** (LIFO) at `}`. To release a resource *early*, pass it by value to the free function **`drop(value)`**:

```rust
struct Ticket(&'static str);

impl Drop for Ticket {
    fn drop(&mut self) {
        print!("{} ", self.0);
    }
}

fn main() {
    let first = Ticket("A");
    {
        let _second = Ticket("B");
    }
    drop(first);
    println!("done"); // Output: B A done
}
```

Subtle detail: `_second` binds a real local that lives until `}`, whereas a bare `let _ = Ticket("B");` drops **immediately** on that line!

**Try This Experiment:** Delete `drop(first);` and predict where `A` prints (`B done\nA `) before running!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Mechanism | Syntax | Original Valid? | Runtime Cost | Applies To |
|---|---|---|---|---|
| **Copy** | `let b = a;` | **Yes** | Bitwise stack copy | Scalars, `&T`, arrays/tuples of `Copy` |
| **Move** | `let b = a;` | **No** (`E0382`) | Handle move; 0 heap copy | `String`, `Vec<T>`, `File`, non-`Copy` structs |
| **Clone** | `let b = a.clone();` | **Yes** | Type-defined (deep heap copy) | Types implementing `Clone` |
| **Drop** | Scope `}` or `drop(a)` | **No** (freed) | Deterministic cleanup | Owned types (forbids `Copy`) |

> **Famous Trap + Official Fix · `E0382` (Use After Move) & `E0040` (Calling `.drop()` Directly)**
>
> ```text
> // DOES NOT COMPILE #1 (E0382):
> let s = String::from("hi"); let t = s;
> println!("{s}");   // ERROR E0382: borrow of moved value: `s`
>
> // DOES NOT COMPILE #2 (E0040):
> first.drop();      // ERROR E0040: explicit use of destructor method
> ```
>
> **Why `rustc` protected you:** Calling `first.drop()` only borrows `&mut self` — `first` would STILL run `drop` a second time at `}` (double-free!).
> **Official Fix:** For #1, borrow (`&s`, Ch 6), return ownership, or deliberately `.clone()`. For #2, always call **`drop(first)`** (`std::mem::drop`), which consumes `first` by move!

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Pass one single envelope straight from worker 1 to worker 2 without photocopying it, and hold onto a labeled safety badge until worker 1 finishes — then drop the badge in the return bin right before worker 2 starts.
>
> - **Simple Rule** → **Engineering Invariant**: Move the owned `String` through `tag_stage` and `seal_stage` with zero `.clone()` allocations, bind `AuditGuard` to a named variable `guard`, and release it deterministically via `drop(guard)` strictly between stage 1 and stage 2.
> - **What Breaks First** → **Real Failure Mode**: Writing `let _ = AuditGuard("S1");` drops the guard immediately *before* stage 1 runs, and calling `guard.drop()` directly fails (`E0040`) because it would double-drop at `}`.

Suppose we are building a **Zero-Copy Log Envelope Pipeline** with an `AuditGuard` that must close *after* stage 1 (`tag_stage`) but *before* stage 2 (`seal_stage`) prints.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Input:* Owned `msg: String` (`"ready"`).
   - *Output:* `[close:S1] INFO:ready [sealed]` with **zero `.clone()` calls**.
   - *Invariant:* `AuditGuard` stays alive across stage 1, drops deterministically before stage 2, and never double-drops.
2. **Edge-Case Interrogation:**
   - *Bare `_` trap:* `let _ = AuditGuard("S1");` would close *before* stage 1! Bind it as `guard` so we control exact release via `drop(guard)`.
   - *Empty `msg = ""`:* `insert_str(0, ...)` and `push_str(...)` work cleanly without panicking.
3. **Plain-English Plan + Hand-Trace Table:** Move `raw` into `tag_stage`, explicitly `drop(guard)`, move `tagged` into `seal_stage`, print final string.

| Step | Action | Live Owners | Side Effect |
|---|---|---|---|
| 1 | `raw = String::from("ready")` | `raw` | Heap `"ready"` |
| 2 | `guard = AuditGuard("S1")` | `raw`, `guard` | Guard armed |
| 3 | `tagged = tag_stage(raw)` | `guard`, `tagged` (`raw` moved) | `"INFO:ready"` |
| 4 | `drop(guard)` | `tagged` | Prints `[close:S1] ` |
| 5 | `final_msg = seal_stage(tagged)` | `final_msg` (`tagged` moved) | `"INFO:ready [sealed]"` |

4. **Annotated Clean Runnable Rust Code:**

```rust
struct AuditGuard(&'static str);

impl Drop for AuditGuard {
    fn drop(&mut self) {
        print!("[close:{}] ", self.0);
    }
}

fn tag_stage(mut msg: String) -> String {
    msg.insert_str(0, "INFO:");
    msg
}

fn seal_stage(mut msg: String) -> String {
    msg.push_str(" [sealed]");
    msg
}

fn main() {
    let raw = String::from("ready");
    let guard = AuditGuard("S1");

    let tagged = tag_stage(raw);
    drop(guard); // Deterministic early release BEFORE stage 2!

    let final_msg = seal_stage(tagged);
    println!("{final_msg}"); // Output: [close:S1] INFO:ready [sealed]
}
```

5. **Scientific Debugging Habit:** When `E0382` appears, NEVER blindly sprinkle `.clone()`. Ask in order: (1) *Can I borrow (`&T`)?* (2) *Can ownership move back?* (3) *Do I truly need two independent copies?*

---

### 6. Build-It-Yourself Mini-Project Lab

**Starter Blueprint:** Your editor starts with `Ticket(&'static str)` implementing `Drop`, demonstrating scoped `_second`, explicit `drop(first)`, and LIFO ordering (`B A done`).

- **Level 1 · Core:** Add `let third = Ticket("C");` right after `first` (without calling `drop(third)`) and predict the exact LIFO output order!
- **Level 2 · Edge-Case Armor:** Insert `let _ = Ticket("X");` inside the inner block *above* `let _second = Ticket("B");` and observe why `"X"` drops immediately before `"B"`.
- **Level 3 · Senior Engineer Upgrade:** Change `Ticket` to own a `String` (`struct Ticket(String);`), write `fn stamp(mut t: Ticket) -> Ticket` appending `"-ok"`, and verify `Drop` runs only **once** at the very end!

**Repair exercise**

Replace the forbidden direct destructor call `first.drop();` with the consuming standard library function `drop(first);`.

```rust
struct Ticket(&'static str);

impl Drop for Ticket {
    fn drop(&mut self) {
        print!("{} ", self.0);
    }
}

fn main() {
    let first = Ticket("A");
    {
        let _second = Ticket("B");
    }
    first.drop();
    println!("done");
}
```

**Expected stdout**

```text
B A done
```
"""

    return {
        "id": "rs-05-ownership-moves",
        "order": 25,
        "language": "rust",
        "module": 5,
        "phase": 1,
        "phase_title": "Phase 1 · Ownership, Memory & Core Types",
        "day": 1,
        "sprint_minutes": 40,
        "title": "M5 · Ownership, moves, Copy, Clone and Drop",
        "summary": "Follow a message across function calls and scope exits. Predict which binding can still read the buffer and when cleanup runs.",
        "body_md": body_md,
        "builtins": [
            {"name": "String", "signature": 'String::from("ink")', "summary": "Own a heap-allocated, growable UTF-8 text buffer."},
            {"name": "len", "signature": "s.len()", "summary": "Return the number of initialized UTF-8 bytes currently stored."},
            {"name": "capacity", "signature": "s.capacity()", "summary": "Inspect allocated heap byte capacity before reallocation is needed."},
            {"name": "Copy", "signature": "let y = x;", "summary": "Marker trait permitting cheap implicit bitwise duplication."},
            {"name": "Clone", "signature": "s.clone()", "summary": "Explicit duplication trait (deep heap copy for String)."},
            {"name": "drop", "signature": "drop(s);", "summary": "Consume a value by move to run its destructor immediately."},
            {"name": "Drop", "signature": "fn drop(&mut self)", "summary": "Custom destructor hook executed automatically when an owner ends."},
        ],
        "starter": starter,
        "quiz": [
            {
                "id": "rs-m05-q1",
                "kind": "concept",
                "question": "Which conceptual field of a `String` counts the number of initialized UTF-8 text bytes currently stored?",
                "code": "",
                "options": ["Capacity", "Pointer", "Length", "Alignment"],
                "answer": 2,
                "explanation": "Length (`len`) tracks initialized bytes in use; capacity (`cap`) may be larger to allow future growth without reallocating.",
            },
            {
                "id": "rs-m05-q2",
                "kind": "concept",
                "question": "When you pass an owned `String` by value into `fn decorate(word: String)`, who owns the buffer inside `decorate`?",
                "code": "",
                "options": [
                    "Both the caller and `word` simultaneously",
                    "The caller's original binding",
                    "The OS allocator alone",
                    "The receiving parameter `word`",
                ],
                "answer": 3,
                "explanation": "Passing a non-`Copy` value by value transfers sole ownership to the receiving function parameter.",
            },
            {
                "id": "rs-m05-q3",
                "kind": "concept",
                "question": "Which trait permits implicit duplication on assignment (`let y = x;`) while keeping `x` valid?",
                "code": "",
                "options": ["Copy", "Drop", "Debug", "mut"],
                "answer": 0,
                "explanation": "`Copy` is the marker trait that tells Rust assignment duplicates the value bitwise rather than moving it.",
            },
            {
                "id": "rs-m05-q4",
                "kind": "concept",
                "question": "After `let mut b = a.clone(); b.push('!');` on a `String`, what happens to `a`?",
                "code": "",
                "options": [
                    "Both `a` and `b` gain `'!'`",
                    "`a` stays completely unchanged in its own heap buffer",
                    "`a` becomes moved and unusable",
                    "Both buffers are freed immediately",
                ],
                "answer": 1,
                "explanation": "`String::clone` allocates an independent heap buffer with copied bytes, so mutating `b` never affects `a`.",
            },
            {
                "id": "rs-m05-q5",
                "kind": "concept",
                "question": "Two named locals `first` then `second` are declared in the same block. Which one drops first at `}`?",
                "code": "",
                "options": [
                    "`first` drops before `second`",
                    "Both drop simultaneously in parallel",
                    "`second` drops before `first` (reverse declaration order)",
                    "Neither drops until `drop()` is called manually",
                ],
                "answer": 2,
                "explanation": "Rust always drops local variables in reverse order of declaration (LIFO — Last In, First Out).",
            },
        ],
        "syntax_drill": {
            "prompt": "Replace the forbidden direct destructor call with the consuming standard function.",
            "broken_code": broken,
            "expected_stdout": "B A done",
        },
    }


def ch06():
    starter = r"""fn main() {
    let mut values = [1, 2, 3, 4];
    let (left, right) = values.split_at_mut(2);
    left[0] += right[0];
    right[1] *= 2;
    let window = &values[1..3];
    println!("{values:?} {window:?}"); // Output: [4, 2, 3, 8] [2, 3]
}"""

    broken = r"""fn main() {
    let mut values = [1, 2, 3, 4];
    let (left, right) = values.split_at(2);
    left[0] += right[0];
    right[1] *= 2;
    let window = &values[1..3];
    println!("{values:?} {window:?}");
}"""

    body_md = r"""## Borrowing, non-lexical lifetimes and slices

Lend data safely without giving up ownership, see how Aliasing XOR Mutability kills dangling pointers at compile time, trace Non-Lexical Lifetimes (NLL), and slice contiguous arrays with zero copies.

---

### 1. The Big Picture & Mental Model (From Zero)

Moving ownership every time a helper just wants to read or tweak your data would be exhausting. Rust's solution is **Borrowing** — handing out a temporary **reference** while you keep ownership!

Picture a **Shared Document Desk**:
- **Shared Reference (`&T`) = View-Only Link:** Hand out **as many `&T` readers as you want** at the same time — nobody is editing, so nothing can break.
- **Exclusive Reference (`&mut T`) = Single Edit Lock:** Check out **one unique writer**. While that edit lock is active, nobody else — not even a reader! — can access that memory.

This is Rust's famous **Aliasing XOR Mutability** invariant:
> **At any instant, data may have EITHER many shared readers (`&T`) OR one exclusive writer (`&mut T`) — NEVER both!**

Why is this rule worth its weight in gold? If a `&str` reader (`view`) points into a `String`'s heap buffer while `text.push('!')` reallocates and frees the old buffer, `view` instantly becomes a **dangling pointer**! Enforcing Aliasing XOR Mutability at compile time makes BOTH dangling pointers AND multi-threaded data races impossible!

And a **slice (`&[T]` or `&str`)** is a **transparent picture frame** held over a contiguous stretch of elements: it owns nothing and copies nothing — it just holds *"start address + element count."*

---

### 2. Under the Hood: Stack, Heap & Compiler Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** If you are reading a book on shelf A while someone moves the whole bookcase to a new room and tears down shelf A, your finger ends up pointing at thin air! Rust tracks the exact moment you finish reading so edits can start right away, and lets you tear a paper strip cleanly down the middle so two people can color the left and right halves at the same time.
>
> - **Finger pointing at a demolished shelf** → **`Dangling Pointer` (`&str` + `String::push`)**: Growing a `String` may reallocate and free its old heap buffer, so Rust forbids holding a live `&str` view across a mutable `push`.
> - **Clock stopping the instant you finish reading** → **`Non-Lexical Lifetimes (NLL)`**: A borrow ends at its *last use* (`view.len()`) instead of waiting for the closing `}`, letting `text.push('!')` run safely right afterward.
> - **Address card + item count, split down the middle** → **`Fat Slice Pointer` (`16B`) & `split_at_mut`**: Slices carry `{ ptr, len }` without copying data, and `split_at_mut(mid)` hands out two provably non-overlapping `&mut [T]` halves for simultaneous edits.

#### A. Why `&str` + `String::push` Would Dangle in RAM

```text
BEFORE push('!'):
  text: { ptr: 0x7f10, len: 2, cap: 2 } --+--> HEAP 0x7f10: [g][o]
  view: { ptr: 0x7f10, len: 2 } ----------+

IF push('!') RAN WHILE `view` WAS STILL USED:
  text: { ptr: 0x9b20, len: 3, cap: 4 } -----> HEAP 0x9b20: [g][o][!]
  view: { ptr: 0x7f10, len: 2 } -------------> HEAP 0x7f10: [FREED! DANGLING!]
```

#### B. Non-Lexical Lifetimes (NLL): Borrows End at *Last Use*, Not `}`

```text
  let view = text.as_str();   // shared borrow #1 STARTS
  let old = view.len();       // shared borrow #1 ENDS RIGHT HERE (last use!)
  text.push('!');             // exclusive borrow STARTS & ENDS (no overlap!)
  let next = text.as_str();   // fresh shared borrow #2 STARTS

  view  [======]
  push          [==]
  next              [======]
```

#### C. Thin Pointer (8B) vs Fat Slice Pointer (16B on 64-bit)

```text
  &values[0]    (8B thin ptr):  [ ptr: 0x7000 ]
  &values[1..3] (16B fat ptr):  [ ptr: 0x7004 | len: 2 ]
                                       |
  values RAM:  0x7000:[1] | 0x7004:[2] | 0x7008:[3] | 0x700c:[4]
                            |<---- window (2 items) ---->|
```

#### Line-by-Line Hand-Trace Table (`split_at_mut`)

| Step | Line | Memory / Borrow State | Why |
|---|---|---|---|
| 1 | `let mut values = [1, 2, 3, 4];` | `values = [1, 2, 3, 4]` on stack | Mutable 4-element array. |
| 2 | `let (left, right) = values.split_at_mut(2);` | `left=&mut [1,2]`, `right=&mut [3,4]` | Two **provably disjoint** exclusive slices! |
| 3 | `left[0] += right[0];` | `left[0]` becomes `1 + 3 = 4` | Simultaneous access legal because halves cannot overlap. |
| 4 | `right[1] *= 2;` | `right[1]` becomes `4 * 2 = 8` | Last use of `left` & `right` (NLL releases exclusive borrows!). |
| 5 | `let window = &values[1..3];` | Shared fat ptr to `[2, 3]` | Shared borrow allowed after mutations end. |
| 6 | `println!("{values:?} {window:?}");` | Prints `[4, 2, 3, 8] [2, 3]` | Multiple shared reads coexist cleanly! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 · Foundation: Shared Borrows (`&T`) & Array-to-Slice Coercion

Notice `total` asks for a **slice** `data: &[i32]`, not a fixed-size `&[i32; 3]`. Rust automatically **coerces** `&[i32; 3]` (and `&Vec<i32>`) into `&[i32]`, so one single function sums arrays of length 3, 100, or 10,000 with zero heap copying!

```rust
fn total(data: &[i32]) -> i32 {
    data.iter().sum()
}

fn main() {
    let values = [10, 20, 30];
    let a = &values;
    let b = &values;
    println!("{} {}", total(a), total(b)); // Output: 60 60
}
```

Both `a` and `b` borrow `values` simultaneously — 100% legal because both are shared read-only references (`&T`), while `main()` keeps sole ownership of `values`.

**Try This Experiment:** Pass `&values[1..]` to the second `total(...)` call to sum only `[20, 30]` (`50`).

#### Walkthrough 2 · Exclusive Borrow (`&mut T`) & Dereference (`*`)

To let `add` edit `score` inside `main()`, two things must be explicit: `score` must be declared `let mut score`, and the call site must write **`&mut score`** so any reader sees *"heads up — `add` mutates `score`!"* Inside `add`, the star `*slot` **dereferences** the pointer to reach the actual `i32` in `main()`'s stack frame:

```rust
fn add(slot: &mut i32, by: i32) {
    *slot += by;
}

fn main() {
    let mut score = 4;
    add(&mut score, 3);
    println!("{score}"); // Output: 7
}
```

Why didn't the parameter say `mut slot: &mut i32`? Because we are mutating the *integer `slot` points to* (`*slot += by`), not reassigning `slot` to point at another variable!

**Try This Experiment:** Call `add(&mut score, -2);` a second time. Sequential `&mut` loans are fine because the first ends as soon as `add` returns!

#### Walkthrough 3 · Subtle Twist: Non-Lexical Lifetimes (NLL)

Older Rust kept `view`'s shared borrow locked until `}` at the bottom of `main()`. Modern Rust uses **NLL**: because `old` copies a `usize` (`Copy`, zero link back to `text`'s heap buffer!) and `view` is never touched again, NLL releases `view`'s shared borrow *before* `text.push('!')` runs:

```rust
fn main() {
    let mut text = String::from("go");
    let view = text.as_str();
    let old = view.len();
    text.push('!');
    let next = text.as_str();
    println!("{old} {next}"); // Output: 2 go!
}
```

**Try This Experiment:** Add `{view}` into the final `println!` and read `E0502`'s three arrows pinpointing the exact overlap!

#### Walkthrough 4 · Production Pattern: Disjoint Halves (`split_at_mut`) & Safe `.get()`

```rust
fn main() {
    let mut values = [1, 2, 3, 4];
    let (left, right) = values.split_at_mut(2);
    left[0] += right[0];
    right[1] *= 2;
    let window = &values[1..3];
    println!("{values:?} {window:?}"); // Output: [4, 2, 3, 8] [2, 3]
}
```

Out-of-bounds `[3..6]` panics; use `values.get(3..6)` whenever bounds might be invalid to get `Option<&[i32]>` (`None`).

**Try This Experiment:** Change `split_at_mut(2)` to `split_at_mut(1)` and predict the new array; also print `values.get(3..6)`.

---

### 4. Side-by-Side Comparisons & Famous Traps

| Form | Ownership | Aliasing? | Mutates? | Size (64-bit) | Best Parameter Choice |
|---|---|---|---|---|---|
| `T` | Moves in | Unique | If `mut` | `size_of::<T>()` | Consuming / storing data |
| `&T` | Borrows | Unlimited | No | 8B (thin ptr) | Default read-only inspection |
| `&mut T` | Borrows | **None** | **Yes** (`*r`) | 8B (thin ptr) | In-place mutation |
| `&[T]` | Borrows slice | Unlimited | No | 16B (`ptr+len`) | Prefer over `&Vec<T>` / `&[T; N]` |
| `&mut [T]` | Borrows slice | **None** | **Yes** | 16B (`ptr+len`) | In-place sorting/editing |

> **Famous Trap + Official Fix · `E0502` & `E0499`: Overlapping & Double Mutable Borrows**
>
> ```text
> // DOES NOT COMPILE #1 (E0502):
> let view = text.as_str();
> text.push('!');           // ERROR: mutable borrow while `view` is still used below!
> println!("{view}");
>
> // DOES NOT COMPILE #2 (E0499):
> let a = &mut values[0];
> let b = &mut values[2];   // ERROR: cannot borrow `values` as mutable twice at once!
> *a += *b;
> ```
>
> **Why `rustc` protected you:** `push` can relocate the heap buffer under `view`; array indexing cannot prove statically that `values[i]` and `values[j]` don't alias when `i == j`!
> **Official Fix:** Finish reading `view` (or copy needed data) before mutating; for simultaneous element edits, split at a checked index with **`values.split_at_mut(mid)`** (or `values.swap(0, 2)`).

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Before splitting a row of toy blocks into left and right teams so the right team's average can boost the left team, make sure there are at least 2 blocks so neither team is empty. Then draw a clean dividing line so reading the right side never collides with editing the left side.
>
> - **Simple Rule** → **Engineering Invariant**: Guard `samples.len() < 2` to return `None`, split the slice in-place via `samples.split_at_mut(mid)` for zero-allocation disjoint access, and apply updates with `saturating_add`.
> - **What Breaks First** → **Real Failure Mode**: Skipping the `< 2` guard leaves an empty half that divides by zero (`right.len() == 0`), and mutating and reading the same slice without `split_at_mut` hits borrow-checker conflicts (`E0499`/`E0502`).

Suppose we need an **In-Place Signal Balancer** (`balance_left_half(samples: &mut [i32]) -> Option<i32>`) that adds the average of the right half onto every sample in the left half and returns the new left peak.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Input:* `&mut [i32]` of any length (zero heap allocations!).
   - *Output:* `Option<i32>` (`None` if `samples.len() < 2`, else `Some(max_left)`).
   - *Invariant:* Zero panics on empty or 1-element slices; zero borrow conflicts between reading right and writing left.
2. **Edge-Case Interrogation:**
   - *`[]` or `[9]`:* `samples.len() < 2` -> guard returns `None` immediately (prevents empty half & divide-by-zero!).
   - *Odd length (5):* `mid = 2` -> `left` has 2 items, `right` has 3 items (both non-empty!).
   - *Overflow:* `saturating_add` protects against extreme `i32` samples.
3. **Plain-English Plan + Hand-Trace Table:** Guard `< 2`, `split_at_mut(samples.len() / 2)`, compute `right_avg`, loop `left.iter_mut()` adding `right_avg` while tracking `max_left`.

| Input | `mid` | `left` before | `right` | `right_avg` | `left` after | Return |
|---|---|---|---|---|---|---|
| `[]` | guard | — | — | — | — | `None` |
| `[10, 20, 30, 50]` | `2` | `[10, 20]` | `[30, 50]` | `40` | `[50, 60]` | `Some(60)` |

4. **Annotated Clean Runnable Rust Code:**

```rust
fn balance_left_half(samples: &mut [i32]) -> Option<i32> {
    if samples.len() < 2 {
        return None;
    }

    let mid = samples.len() / 2;
    let (left, right) = samples.split_at_mut(mid);

    let right_sum: i32 = right.iter().sum();
    let right_avg: i32 = right_sum / (right.len() as i32);

    let mut max_left = i32::MIN;
    for slot in left.iter_mut() {
        *slot = slot.saturating_add(right_avg);
        if *slot > max_left {
            max_left = *slot;
        }
    }
    Some(max_left)
}

fn main() {
    let mut empty: [i32; 0] = [];
    assert_eq!(balance_left_half(&mut empty), None);

    let mut signal = [10, 20, 30, 50];
    let peak = balance_left_half(&mut signal);
    assert_eq!(peak, Some(60));
    println!("{signal:?} peak={peak:?}"); // Output: [50, 60, 30, 50] peak=Some(60)
}
```

5. **Scientific Debugging Habit:** Whenever `E0502` or `E0499` strikes, sketch a 3-line NLL timeline (`[start ... last_use]`) — usually moving one read 2 lines earlier separates the borrows cleanly without cloning!

---

### 6. Build-It-Yourself Mini-Project Lab

**Starter Blueprint:** Your editor starts with `values = [1, 2, 3, 4]`, splitting via `split_at_mut(2)`, mutating both halves, and taking `&values[1..3]` (printing `[4, 2, 3, 8] [2, 3]`).

- **Level 1 · Core:** Write `fn swap_half_starts(data: &mut [i32])` using `split_at_mut(data.len() / 2)` to swap `left[0]` and `right[0]` safely when `data.len() >= 2`.
- **Level 2 · Edge-Case Armor:** Write `fn safe_window(data: &[i32], start: usize, end: usize) -> Option<&[i32]>` via `data.get(start..end)`, verifying inverted (`3..1`) and out-of-bounds (`2..99`) ranges return `None` without panicking.
- **Level 3 · Senior Engineer Upgrade:** Prove NLL by taking `let snap = &values[..2];`, extracting `let sum: i32 = snap.iter().sum();`, mutating `values` with `split_at_mut`, and printing both `sum` and the updated slice!

**Repair exercise**

Restore exclusive mutable access to both halves by selecting the mutable splitting method `split_at_mut`.

```rust
fn main() {
    let mut values = [1, 2, 3, 4];
    let (left, right) = values.split_at(2);
    left[0] += right[0];
    right[1] *= 2;
    let window = &values[1..3];
    println!("{values:?} {window:?}");
}
```

**Expected stdout**

```text
[4, 2, 3, 8] [2, 3]
```
"""

    return {
        "id": "rs-06-borrowing-slices",
        "order": 26,
        "language": "rust",
        "module": 6,
        "phase": 1,
        "phase_title": "Phase 1 · Ownership, Memory & Core Types",
        "day": 1,
        "sprint_minutes": 40,
        "title": "M6 · Borrowing, non-lexical lifetimes and slices",
        "summary": "Write helpers that inspect or edit caller-owned data. Use the last access to a reference to predict when another borrow can begin.",
        "body_md": body_md,
        "builtins": [
            {"name": "shared (&T)", "signature": "let r = &x;", "summary": "Create a shared read-only reference; many can coexist simultaneously."},
            {"name": "exclusive (&mut T)", "signature": "let r = &mut x;", "summary": "Create a unique mutable reference; no other borrows may overlap."},
            {"name": "deref (*)", "signature": "*slot += 1;", "summary": "Follow a reference to read or write its underlying target value."},
            {"name": "slice (&[T])", "signature": "&values[1..3]", "summary": "16-byte fat pointer viewing a contiguous subrange without copying."},
            {"name": "as_str", "signature": "text.as_str()", "summary": "Borrow a String's UTF-8 bytes as a &str slice."},
            {"name": "split_at_mut", "signature": "values.split_at_mut(2)", "summary": "Divide one mutable slice into two provably disjoint mutable halves."},
            {"name": "get", "signature": "values.get(1..3)", "summary": "Bounds-checked indexing that returns Option instead of panicking."},
        ],
        "starter": starter,
        "quiz": [
            {
                "id": "rs-m06-q1",
                "kind": "concept",
                "question": "When you pass `&v` (a shared reference to a `Vec<i32>`) into a function, what is transferred?",
                "code": "",
                "options": [
                    "Vector ownership",
                    "A cloned heap buffer",
                    "Exclusive mutable access",
                    "Shared read-only access (the caller keeps ownership)",
                ],
                "answer": 3,
                "explanation": "`&v` lends read-only access without moving or cloning the vector; the caller remains the sole owner.",
            },
            {
                "id": "rs-m06-q2",
                "kind": "concept",
                "question": "How do you increment the `i32` pointed to by `p: &mut i32`?",
                "code": "",
                "options": ["*p += 1;", "p += 1;", "&p = 1;", "p.push(1);"],
                "answer": 0,
                "explanation": "The dereference operator `*` reaches through the reference `p` to mutate the `i32` value it points to.",
            },
            {
                "id": "rs-m06-q3",
                "kind": "concept",
                "question": "Why can `text.push('!')` legally run after `let view = text.as_str(); let n = view.len();` in the same block?",
                "code": "",
                "options": [
                    "All Rust references allow mutation",
                    "Non-Lexical Lifetimes (NLL) end `view`'s shared borrow at its last use",
                    "`text` is automatically cloned behind the scenes",
                    "Blocks disable the borrow checker",
                ],
                "answer": 1,
                "explanation": "With NLL, a borrow ends as soon as it is last used (`view.len()`), so the later mutable borrow for `push` does not overlap.",
            },
            {
                "id": "rs-m06-q4",
                "kind": "concept",
                "question": "What does the `len` field inside the fat pointer `&[u32]` count?",
                "code": "",
                "options": ["Bits", "Bytes", "Elements (`u32` items)", "Heap capacity"],
                "answer": 2,
                "explanation": "For a typed slice `&[T]`, `len` counts elements of type `T` (unlike `&str`, whose `len` counts UTF-8 bytes).",
            },
            {
                "id": "rs-m06-q5",
                "kind": "concept",
                "question": "Which slice method safely splits one mutable slice into two simultaneous, non-overlapping mutable halves?",
                "code": "",
                "options": ["split_at", "get", "iter", "split_at_mut"],
                "answer": 3,
                "explanation": "`split_at_mut(mid)` checks `mid <= len` and returns two provably disjoint `&mut [T]` halves so both can be mutated safely.",
            },
        ],
        "syntax_drill": {
            "prompt": "Restore exclusive access to both halves by selecting the mutable splitting method.",
            "broken_code": broken,
            "expected_stdout": "[4, 2, 3, 8] [2, 3]",
        },
    }
