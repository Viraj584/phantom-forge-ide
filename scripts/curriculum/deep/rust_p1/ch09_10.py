"""Rust Part 1 — Chapters 9 & 10 (Enums/Patterns/Niches & Lifetimes Core)."""


def ch09():
    starter = r"""use std::mem::size_of;
use std::num::NonZeroU8;

fn main() {
    let ptr = size_of::<&u8>();
    let optional = size_of::<Option<&u8>>();
    let compact = size_of::<Option<NonZeroU8>>();
    println!("{} {compact}", ptr == optional); // Output: true 1
}"""

    broken = r"""use std::mem::size_of;
use std::num::NonZeroU8;

fn main() {
    let ptr = size_of::<&u8>();
    let optional = size_of::<Option<&u8>>();
    let compact = size_of::<Option>();
    println!("{} {compact}", ptr == optional);
}"""

    body_md = r"""## Payload enums, exhaustive patterns and niches

Model mutually exclusive states with algebraic enums, extract payloads safely using `@` bindings, guards, and match ergonomics, and see how Rust's niche optimization makes `Option<&T>` and `Option<NonZeroU8>` zero-overhead in RAM!

---

### 1. The Big Picture & Mental Model (From Zero)

Structs are **AND** types (always holding every field at once); **enums** are **OR** types — holding **exactly ONE variant at a time**! Together they are called **Algebraic Data Types**.

Picture a **Sealed Action Envelope** for a text editor: each keystroke produces EITHER **`Quit`** (no extra data), OR **`Insert(char)`** (one character), OR **`Move { row, col }`** (two coordinates). You can never accidentally read `row` from a `Quit` command because the variant simply doesn't have one!

Pair enums with **`match`** — a **Pilot's Pre-Flight Checklist**:
- Every single variant MUST be handled.
- If a teammate adds `Command::Delete(u32)` next month, `rustc` immediately flags every `match` in the codebase that forgot to handle it!

And Rust has **NO `null`** — instead, absence is just the standard enum `Option<T> { Some(T), None }`. Better yet, thanks to **Niche Optimization**, a valid reference `&u8` can never be null (`0x0`), so Rust reuses that impossible bit pattern to represent `None` — making `Option<&u8>` cost **zero extra bytes** over a raw pointer!

---

### 2. Under the Hood: Stack, Heap & Compiler Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A multi-purpose storage box only needs to be as big as the *single largest* toy you plan to put inside, plus a tiny sticker saying which toy is in there right now. Even smarter, if a toy is forbidden to ever be "zero," Rust uses zero itself to mean "box is empty" so you don't even need the sticker — and peeking at a box with `&` lets you read the label inside without pulling the toy out.
>
> - **Box sized to its single biggest toy + sticker** → **`Tagged Union` (`Discriminant` + Payload)**: `enum Command` stores one active tag plus payload space equal to its largest variant (`Move`), not the sum of all variants.
> - **Reusing an impossible zero to mean "empty"** → **`Niche Optimization` (`Option<NonZeroU8>`, `Option<&u8>`)**: Because `NonZeroU8` can never be `0x00` and `&u8` can never be null (`0x0`), Rust stores `None` in that spare bit pattern for zero extra bytes (`1B` and `8B`).
> - **Peeking inside without pulling the toy out** → **`Match Ergonomics` (`if let Some(...) = &event`)**: Matching a shared reference automatically binds inner fields as `&String` and `&u8`, keeping `event` unmoved and intact.

#### A. Tagged Union Layout (`enum Command`)
An enum stores a conceptual **discriminant** (active variant tag) plus payload storage sized for its **largest variant** (NOT the sum of all variants):

```text
enum Command { Quit, Insert(char), Move { row: u32, col: u32 } }

CONCEPTUAL RAM LAYOUT (12 bytes total):
  tag 0 (Quit)   : [ 0 ] [ unused: 8 bytes         ]
  tag 1 (Insert) : [ 1 ] [ 'x' (4B) ] [ unused: 4B ]
  tag 2 (Move)   : [ 2 ] [ row (4B) ] [ col (4B)   ]
```

*(Under default `#[repr(Rust)]`, tag placement is unspecified — never hardcode offsets without `#[repr(C, u8)]`.)*

#### B. Niche Optimization in RAM (`Option<u8>` vs `Option<NonZeroU8>` vs `Option<&u8>`)

```text
Option<u8> (NO niche — all 256 byte values valid!):
  [ tag (0/1) | u8 value ]             ==> 2 bytes

Option<NonZeroU8> (NICHE! 0x00 is forbidden for NonZeroU8!):
  [ 0x00 -> None | 0x01..0xFF -> Some ] ==> 1 byte!

Option<&u8> (NICHE! 0x0 null ptr is forbidden for valid references!):
  [ 0x0 -> None | non-null addr -> Some ] ==> 8 bytes (SAME as &u8!)
```

#### C. Match Ergonomics (Borrowing Instead of Moving!)

```text
event: Option<(String, u8)>
  if let Some((label, prio)) = event   --> MOVES String out! (`event` broken!)
  if let Some((label, prio)) = &event  --> Auto-binds label: &String, prio: &u8!
                                           (`event` remains 100% intact!)
```

#### Line-by-Line Hand-Trace Table (`describe(Some(8))` & `describe(Some(7))`)

| Step | Input | Arm Tested | Result | Output |
|---|---|---|---|---|
| 1 | `Some(8)` | `Some(n @ 1..=9) if n % 2 == 0` | `n = 8`, guard `true`! | `"small even"` |
| 2 | `Some(7)` | `Some(n @ 1..=9) if n % 2 == 0` | `n = 7`, guard `false` -> falls through | — |
| 3 | `Some(7)` | `Some(0 \| 10)` | No match -> falls through | — |
| 4 | `Some(7)` | `Some(_)` | Matches remaining `Some`! | `"other"` |
| 5 | `None` | `None` | Matches directly | `"missing"` |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 · Foundation: Payload Enums & Exhaustive `match`

Watch how `Command` combines all three variant shapes — unit (`Quit`), tuple (`Insert(char)`), and named-field (`Move { row, col }`) — inside one uniform array, while `match` extracts only the fields valid for each active variant:

```rust
enum Command {
    Quit,
    Insert(char),
    Move { row: u32, col: u32 },
}

fn main() {
    let commands = [
        Command::Quit,
        Command::Insert('x'),
        Command::Move { row: 2, col: 5 },
    ];
    let mut cost = 0;
    for cmd in commands {
        cost += match cmd {
            Command::Quit => 0,
            Command::Insert(c) => c.len_utf8() as u32,
            Command::Move { row, col } => row + col,
        };
    }
    println!("{cost}"); // Output: 8
}
```

Trace the total: `Quit` adds `0`, `Insert('x')` adds `1` (`'x'.len_utf8() == 1`), and `Move { row: 2, col: 5 }` adds `7` -> total `8`!

**Try This Experiment:** Add `Delete(u32)` to `Command` and compile *before* updating `match` to see `E0004` highlight the missing variant immediately!

#### Walkthrough 2 · Subtle Twist: `@` Bindings, OR Patterns & Match Guards

Sometimes you want to test whether a value sits in a range (`1..=9`) **and** still keep a variable name `n` bound to that exact value so a guard (`if n % 2 == 0`) can inspect it! The **`@` binding** (`n @ 1..=9`) does both at once:

```rust
fn describe(input: Option<u8>) -> &'static str {
    match input {
        Some(n @ 1..=9) if n % 2 == 0 => "small even",
        Some(0 | 10) => "boundary",
        Some(_) => "other",
        None => "missing",
    }
}

fn main() {
    println!("{} {}", describe(Some(8)), describe(Some(7))); // Output: small even other
}
```

Because `rustc` cannot prove arbitrary `if` guards cover every number, an unguarded fallback like `Some(_)` is required for exhaustiveness.

**Try This Experiment:** Test `Some(0)`, `Some(10)`, and `None`, then delete `Some(_)` to see `E0004` explain why guards alone don't prove exhaustiveness.

#### Walkthrough 3 · Match Ergonomics Through `&event`

Suppose `event` wraps an owned `(String, u8)` inside an `Option`, and you want to inspect the label without destroying `event`. Matching **`&event`** triggers **match ergonomics**: Rust automatically binds `label` as `&String` and `priority` as `&u8`, leaving `event` 100% unmoved so `event.is_some()` still compiles afterward:

```rust
fn main() {
    let event = Some((String::from("save"), 2u8));
    if let Some((label, priority)) = &event {
        let name: &String = label;
        assert_eq!(name, "save");
        assert_eq!(*priority, 2);
    }
    let pending = event.is_some();
    println!("{pending}"); // Output: true
}
```

Notice we dereference `*priority` (`&u8` -> `u8`) to compare with `2`, while `assert_eq!(name, "save")` works directly because `String` implements `PartialEq<&str>`.

**Try This Experiment:** Drop `&` from `= &event` (and adjust `name` / `priority`) to watch moving the `String` out prevent reusing `event`!

#### Walkthrough 4 · Production Pattern: Proving Niche Sizes with `size_of`

Run this on your own CPU to prove that `Option<&u8>` costs **zero extra bytes** over `&u8`, and `Option<NonZeroU8>` shrinks an optional byte from 2 bytes down to **1 single byte** — a huge win for cache efficiency in large arrays and indexes:

```rust
use std::mem::size_of;
use std::num::NonZeroU8;

fn main() {
    let ptr = size_of::<&u8>();
    let optional = size_of::<Option<&u8>>();
    let compact = size_of::<Option<NonZeroU8>>();
    println!("{} {compact}", ptr == optional); // Output: true 1
}
```

**Try This Experiment:** Print `size_of::<Option<u8>>()` (`2`), `size_of::<Option<bool>>()` (`1`), and `size_of::<Option<&str>>()` (`16` — same as `&str`!).

---

### 4. Side-by-Side Comparisons & Famous Traps

| Feature | `struct` (AND Type) | `enum` (OR Type) |
|---|---|---|
| Active data | **All** fields present | **Exactly one** variant active |
| RAM footprint | Sum of fields (+ pad) | Tag + **largest** variant (minus niches!) |
| Access | Dot syntax (`x.field`) | Exhaustive pattern match (`match` / `if let`) |
| Evolution | Updates constructors | Flags **every** `match` site missing new variant |

> **Famous Trap + Official Fix · `E0004` (Guard Exhaustiveness) & Early `_` Shadowing**
>
> ```text
> // DOES NOT COMPILE (E0004): guards don't prove exhaustiveness!
> match n { x if x < 10 => "low", x if x >= 10 => "high" }
>
> // LOGIC BUG: `_` placed first swallows `200` forever!
> match code { _ => "unknown", 200 => "ok" }
> ```
>
> **Why `rustc` protected you:** Arbitrary guard conditions are undecidable at compile time, and `match` evaluates strictly top-to-bottom.
> **Official Fix:** Put specific patterns first, use unguarded ranges (`0..=9 => "low", _ => "high"`), and list enum variants explicitly whenever new variants should trigger compiler checks.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Make a rule that "line 0" cannot even be written on a command slip, inspect commands through glass so you never take away their text, and check special cases like blank messages *before* the general rule.
>
> - **Simple Rule** → **Engineering Invariant**: Encode jump targets with `NonZeroU8`, inspect commands via borrowed `&EditorCmd` so `Write(String)` is never moved, and order specific guarded arms (`Write(s) if s.is_empty()`) above broader `Write(_)` arms.
> - **What Breaks First** → **Real Failure Mode**: Matching `EditorCmd` by value moves its `String` out and breaks later reads, and placing a catch-all arm above a guarded arm silently swallows empty-write and line-1 special cases.

Suppose we are building a **Compact Editor Command Dispatcher** (`Clear`, `Write(String)`, `Jump { line: NonZeroU8, col: u8 }`) where line `0` is impossible by construction and inspecting a command must NEVER move its `String`.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Input:* `&EditorCmd` (borrowed!).
   - *Output:* Static classification tag (`"clear"`, `"noop-write"`, `"short-write"`, `"long-write"`, `"jump-top"`, `"jump-body"`).
   - *Invariant:* `Jump { line: 0, .. }` cannot exist (`NonZeroU8`); caller retains full ownership of `EditorCmd` after `classify_cmd(&cmd)`.
2. **Edge-Case Interrogation:**
   - *Empty `Write("")`:* Caught by guarded arm `Write(s) if s.is_empty()` placed *above* general `Write`.
   - *`Jump` to line 1:* Caught by `line.get() == 1`, using `..` to ignore `col`.
3. **Plain-English Plan + Hand-Trace Table:** Match `&EditorCmd` top-to-bottom from most specific guarded arms down to general variants.

| Command | Matched Arm | Borrowed Field | Returned Tag |
|---|---|---|---|
| `Write("hello rust")` | `Write(s) if s.len() <= 16` | `s: &String` | `"short-write"` |
| `Jump { line: 1, col: 4 }` | `Jump { line, .. } if line.get() == 1` | `line: &NonZeroU8` | `"jump-top"` |

4. **Annotated Clean Runnable Rust Code:**

```rust
use std::num::NonZeroU8;

enum EditorCmd {
    Clear,
    Write(String),
    Jump { line: NonZeroU8, col: u8 },
}

fn classify_cmd(cmd: &EditorCmd) -> &'static str {
    match cmd {
        EditorCmd::Clear => "clear",
        EditorCmd::Write(s) if s.is_empty() => "noop-write",
        EditorCmd::Write(s) if s.len() <= 16 => "short-write",
        EditorCmd::Write(_) => "long-write",
        EditorCmd::Jump { line, .. } if line.get() == 1 => "jump-top",
        EditorCmd::Jump { .. } => "jump-body",
    }
}

fn main() {
    let write_cmd = EditorCmd::Write(String::from("hello rust"));
    let jump_cmd = EditorCmd::Jump {
        line: NonZeroU8::new(1).unwrap(),
        col: 4,
    };

    let t1 = classify_cmd(&write_cmd);
    let t2 = classify_cmd(&jump_cmd);
    if let EditorCmd::Write(text) = &write_cmd {
        assert_eq!(text, "hello rust");
    }
    println!("{t1} {t2}"); // Output: short-write jump-top
}
```

5. **Scientific Debugging Habit:** Whenever you see structs full of conflicting booleans (`is_loading: bool, is_error: bool`), ask: *"Should this be a payload `enum`?"* Replacing boolean soup with an enum makes impossible states unrepresentable.

---

### 6. Build-It-Yourself Mini-Project Lab

**Starter Blueprint:** Your editor starts with `size_of` proving `Option<&u8>` matches `&u8` and `Option<NonZeroU8>` is `1` byte (printing `true 1`).

- **Level 1 · Core:** Print `size_of` for `Option<u8>`, `Option<bool>`, `Option<Option<bool>>`, and `Option<&str>`, explaining why `Option<Option<bool>>` is still only **1 byte**!
- **Level 2 · Edge-Case Armor:** Define `enum Packet { Ping, Data(String), Resize { w: NonZeroU8, h: NonZeroU8 } }` and `fn summarize(p: &Packet) -> &'static str` with a guard for empty `Data`, proving `p` remains usable afterwards.
- **Level 3 · Senior Engineer Upgrade:** Write `fn tier(score: Option<u8>) -> &'static str` combining `n @ 90..=100`, `0 | 100`, and an even-number guard, verified by 6 `assert_eq!` boundary tests (`None`, `0`, `50`, `90`, `91`, `100`).

**Repair exercise**

Restore the missing `NonZeroU8` type argument inside `Option<NonZeroU8>` so the one-byte niche check compiles and prints `true 1`.

```rust
use std::mem::size_of;
use std::num::NonZeroU8;

fn main() {
    let ptr = size_of::<&u8>();
    let optional = size_of::<Option<&u8>>();
    let compact = size_of::<Option>();
    println!("{} {compact}", ptr == optional);
}
```

**Expected stdout**

```text
true 1
```
"""

    return {
        "id": "rs-09-enums-patterns",
        "order": 29,
        "language": "rust",
        "module": 9,
        "phase": 1,
        "phase_title": "Phase 1 · Ownership, Memory & Core Types",
        "day": 2,
        "sprint_minutes": 40,
        "title": "M9 · Payload enums, exhaustive patterns and niches",
        "summary": "Represent an editor command as one of several shapes. Extract its data safely and examine how an optional reference fits in one pointer.",
        "body_md": body_md,
        "builtins": [
            {"name": "enum", "signature": "enum State { Idle, Busy(u8) }", "summary": "Declare an algebraic sum type where exactly one variant is active."},
            {"name": "Some", "signature": "Some(value)", "summary": "Option variant wrapping a present value."},
            {"name": "None", "signature": "None::<u8>", "summary": "Option variant explicitly representing absence (replaces null)."},
            {"name": "match guard", "signature": "Some(n) if n > 0 => ...", "summary": "Attach an extra boolean condition to refine a match arm."},
            {"name": "@ binding", "signature": "Some(n @ 1..=9) => ...", "summary": "Test a subpattern while simultaneously binding the matched value."},
            {"name": "wildcard (_)", "signature": "_ => default", "summary": "Match and ignore any remaining value or payload."},
            {"name": "size_of", "signature": "std::mem::size_of::<T>()", "summary": "Return a type's compile-time size in bytes."},
            {"name": "NonZeroU8", "signature": "NonZeroU8::new(1)", "summary": "Unsigned byte guaranteed nonzero, giving Option<NonZeroU8> a 1-byte niche."},
        ],
        "starter": starter,
        "quiz": [
            {
                "id": "rs-m09-q1",
                "kind": "concept",
                "question": "How many variants of a Rust `enum` value can be active at the same moment in time?",
                "code": "",
                "options": ["All variants", "Zero", "One", "Two"],
                "answer": 2,
                "explanation": "An enum is a sum (OR) type: every value has a single active discriminant representing exactly one variant.",
            },
            {
                "id": "rs-m09-q2",
                "kind": "concept",
                "question": "In a match arm `Some(n @ 2..=4)`, what does `n @` do?",
                "code": "",
                "options": [
                    "Allocates a heap range object",
                    "Skips four iterations",
                    "Converts `n` into a mutable reference",
                    "Tests that the value is in `2..=4` while binding that matched number to `n`",
                ],
                "answer": 3,
                "explanation": "The `@` operator lets you match against a subpattern (like a range) AND keep the matched value bound to a variable name.",
            },
            {
                "id": "rs-m09-q3",
                "kind": "concept",
                "question": "What happens when a `match` arm's structural pattern matches, but its `if` guard evaluates to `false`?",
                "code": "",
                "options": [
                    "Rust continues checking the remaining `match` arms below it",
                    "The function immediately returns `None`",
                    "The program panics at runtime",
                    "The same guard is re-evaluated in a loop",
                ],
                "answer": 0,
                "explanation": "A failed guard simply rejects that arm, and evaluation seamlessly falls through to test subsequent arms.",
            },
            {
                "id": "rs-m09-q4",
                "kind": "concept",
                "question": "How can you inspect an owned `String` stored inside `let event = Some(String::from(\"save\"));` without moving it out of `event`?",
                "code": "",
                "options": [
                    "Move `event` into a helper function by value",
                    "Match on a shared reference `&event` (match ergonomics)",
                    "Call `drop(event)` before matching",
                    "Derive `Copy` on `String`",
                ],
                "answer": 1,
                "explanation": "Matching on `&event` automatically binds inner fields by reference (`&String`), leaving `event` unmoved and intact.",
            },
            {
                "id": "rs-m09-q5",
                "kind": "concept",
                "question": "Which spare bit pattern (niche) allows `Option<&u8>` to occupy the exact same 8 bytes as `&u8`?",
                "code": "",
                "options": [
                    "A pointer to the number zero",
                    "A pointer to `255`",
                    "The null pointer bit pattern (`0x0`), which a valid Rust reference can never hold",
                    "Any odd memory address",
                ],
                "answer": 2,
                "explanation": "Because valid Rust references are guaranteed non-null, Rust reuses the null bit pattern to represent `None` with zero extra bytes.",
            },
        ],
        "syntax_drill": {
            "prompt": "Restore the nonzero byte type inside Option so the one-byte size requirement holds.",
            "broken_code": broken,
            "expected_stdout": "true 1",
        },
    }


def ch10():
    starter = r"""fn default_name() -> &'static str {
    "guest"
}

fn greeting() -> String {
    let local = format!("{}!", default_name());
    local
}

fn main() {
    let message = greeting();
    println!("{message}"); // Output: guest!
}"""

    broken = r"""fn default_name() -> &'static str {
    "guest"
}

fn greeting() -> &'static str {
    let local = format!("{}!", default_name());
    &local
}

fn main() {
    let message = greeting();
    println!("{message}");
}"""

    body_md = r"""## Lifetime relationships and borrow-checker repairs

Demystify Rust's `'a` lifetime annotations once and for all! See why lifetimes are zero-cost compile-time expiration contracts connecting borrowed outputs to input owners, master the 3 Elision Rules, store references safely in structs, and know when to return an owned `String` instead.

---

### 1. The Big Picture & Mental Model (From Zero)

Start by throwing out the #1 myth about Rust lifetimes:
> **A lifetime parameter `'a` NEVER makes any value live longer at runtime!**

Picture the **Hotel Keycard Analogy**:
- Room A (`left = String::from("green")`) is booked **Monday–Friday**.
- Room B (`right = String::from("red")`) is booked **Tuesday–Wednesday**.
- You ask a concierge function `longer(left, right) -> &str` for a **keycard** (a borrowed `&str`) to whichever room has the longer name.
- Because the signature promises the keycard might open **either** room, when MUST your returned keycard expire so you never walk into a demolished room (a **dangling pointer**)? By **Wednesday** — the **overlap (intersection)** of Room A and Room B!

That is **all** `'a` means! Writing `fn longer<'a>(left: &'a str, right: &'a str) -> &'a str` tells `rustc`: *"The returned `&str` comes from `left` or `right`, so only allow callers to use it within a region `'a` where BOTH inputs are valid!"* Why doesn't `rustc` peek inside the function body instead? Because function signatures are standalone contracts — changing one line inside a function should never secretly break callers!

And whenever a function constructs **brand-new** heap text (`let local = format!(...)`), you cannot hand out a keycard (`&local`) to a local room demolished at `}` (`E0515`) — instead, hand out the **ownership deed** by returning an owned **`String`**!

---

### 2. Under the Hood: Stack, Heap & Compiler Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Lifetime labels are pencil notes on a blueprint that the compiler erases before the building is even built — they add zero weight at runtime and simply make sure a borrowed keycard expires when the *shortest* valid room closes. If a tiny sticky-note holder (`Field`) only points to a big notebook (`source`), telling Rust that the returned slice belongs to the notebook lets you keep reading even after throwing away the sticky-note holder.
>
> - **Blueprint notes erased before runtime** → **`Lifetime Erasure` & `Intersection Region ('a)`**: `'a` adds 0 bytes to a 16B `&str` and constrains `longer(&left, &right)` to the overlap where both owners remain alive (`E0597` outside).
> - **Automatic shortcut rules for obvious loans** → **`3 Lifetime Elision Rules`**: Rust infers unambiguous single-input (`Rule 2`) and `&self` (`Rule 3`) output lifetimes, asking for explicit `'a` (`E0106`) only when multiple inputs could be the source.
> - **Returning the notebook's borrow, not the holder's** → **`Field<'a>::key(&self) -> &'a str`**: Annotating `-> &'a str` overrides Rule 3 so the returned slice stays tied to `source` rather than the short-lived `&field` wrapper.

#### A. Lifetimes Are Completely Erased Before Machine Code (0 Bytes Runtime Cost!)
A `&'a str` is the exact same 16-byte `{ptr, len}` fat pointer as any `&str`. Watch `rustc` compute the intersection region `'a`:

```text
  let left = String::from("green");         // 'left  [=========================
  {                                         //                                 |
      let right = String::from("red");      // 'right       [===========       |
      let chosen = longer(&left, &right);   // 'a = overlap('left, 'right)     |
      println!("{chosen}");                 // valid HERE (inside 'a!)         |
  }                                         // 'right ENDS! ===========]       |
  // Printing `chosen` HERE -> ERROR E0597 (`right` already dropped!)          |
                                            // 'left  ENDS! ===================]
```

#### B. The 3 Lifetime Elision Rules (Checked in Exact Order)
1. **Rule 1 (Inputs):** Each elided input reference gets its own distinct lifetime (`fn f(x: &str, y: &str)` -> `fn f<'a, 'b>(x: &'a str, y: &'b str)`).
2. **Rule 2 (1 Input -> Output):** If there is **one** input lifetime, it is assigned to all elided output references (`fn trim(s: &str) -> &str`).
3. **Rule 3 (`&self` / `&mut self`):** In a method with multiple input lifetimes, `&self`'s lifetime is assigned to all elided output references.
4. **Otherwise:** Ambiguous output -> `rustc` reports **`E0106`** and asks you to connect the true source!

#### C. Structs Holding References (`Field<'a>`) & The Rule 3 Trap

```text
source (String, outer main) ----> HEAP: [ a | b | : | 9 ]
                                          ^   ^
  inner {                                 |   |
      field: Field<'a> { key: &'a str } --+---+  (points into `source`, NOT `field`!)
      let name = field.key();
  } <-- `field` drops! `source` STILL ALIVE!
```

- `fn key(&self) -> &str`: Rule 3 ties output to short-lived **`&self`** (`field`) -> **`E0597`** when `name` escapes the inner block!
- `fn key(&self) -> &'a str`: Explicitly returns a copy of the stored `&'a str` tied to **`source`**, so `name` cleanly outlives `field`!

#### Line-by-Line Hand-Trace Table (`Field<'a>` Surviving Wrapper Drop)

| Step | Line | Owners & Live Regions | Why |
|---|---|---|---|
| 1 | `let source = String::from("ab:9");` | `source` owns `"ab:9"` (`'source`) | Outer owner alive through end of `main`. |
| 2 | `let field = Field { key: &source[..2] };` | `field` stores `&'source str` (`"ab"`) | `'a` binds to `'source`. |
| 3 | `field.key()` | Returns `&'source str` (copied 16B ptr) | Explicit `-> &'a str` detaches from `&field`! |
| 4 | `};` | `field` drops; `name` survives! | `source` still owns `"ab:9"`, so zero dangling! |
| 5 | `println!("{name}");` | Prints `ab` -> borrows end -> `source` drops | Zero-copy, 100% memory-safe! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 · Foundation: Relating Two Input Lifetimes (`longer<'a>`)

```rust
fn longer<'a>(left: &'a str, right: &'a str) -> &'a str {
    if left.len() >= right.len() {
        left
    } else {
        right
    }
}

fn main() {
    let left = String::from("green");
    {
        let right = String::from("red");
        let chosen = longer(&left, &right);
        println!("{chosen}"); // Output: green
    }
}
```

**Try This Experiment:** Declare `let chosen;` outside `{ ... }`, assign it inside, and print `chosen` after `}`. Watch `E0597` fire even though `"green"` won at runtime!

#### Walkthrough 2 · Elision & Minimal Lifetime Constraints

Link ONLY the actual source (`x`) to `'a`, leaving `_y` independent so temporary `&String::from("moon")` drops cleanly without `E0716`:

```rust
fn trim(s: &str) -> &str {
    s.trim()
}

fn first<'a>(x: &'a str, _y: &str) -> &'a str {
    x
}

fn main() {
    let text = String::from("  sun ");
    let result = first(trim(&text), &String::from("moon"));
    println!("{result}"); // Output: sun
}
```

**Try This Experiment:** Change `_y: &str` to `_y: &'a str` and inspect **`E0716: temporary value dropped while borrowed`**!

#### Walkthrough 3 · Subtle Twist: Struct Holding a Reference (`Field<'a>`)

Because shared references (`&'a str`) are `Copy`, `field.key()` copies out the 16-byte pointer carrying `'a` (source's lifetime):

```rust
struct Field<'a> {
    key: &'a str,
}

impl<'a> Field<'a> {
    fn key(&self) -> &'a str {
        self.key
    }
}

fn main() {
    let source = String::from("ab:9");
    let name = {
        let field = Field { key: &source[..2] };
        field.key()
    };
    println!("{name}"); // Output: ab
}
```

**Try This Experiment:** Remove `'a` from `-> &'a str` (leaving `-> &str`) to see Rule 3 trigger `E0597`. Restore `'a`, then try `drop(source);` before `println!("{name}")` to see `E0505` block the dangling read!

#### Walkthrough 4 · Production Pattern: `&'static str`, `T: 'static`, and Returning Owned `String`

Know both meanings of `'static`:
- **`&'static str`** (reference): points to data valid for the whole program (e.g., string literal `"guest"` in binary `.rodata`).
- **`T: 'static`** (type bound): `T` contains **no non-`'static` borrowed references** — so an owned **`String`** satisfies `T: 'static` even though you drop it right inside `main()`!

```rust
fn default_name() -> &'static str {
    "guest"
}

fn greeting() -> String {
    let local = format!("{}!", default_name());
    local
}

fn main() {
    let message = greeting();
    println!("{message}"); // Output: guest!
}
```

**Try This Experiment:** Compare a borrowing helper `fn clean(s: &str) -> &str { s.trim() }` (views caller data) against `greeting() -> String` (creates fresh data).

---

### 4. Side-by-Side Comparisons & Famous Traps

| Error | Meaning | Root Cause | Clean Idiomatic Fix |
|---|---|---|---|
| **`E0106`** | Missing lifetime specifier | Multiple input `&`s, ambiguous output `&` | Link ONLY true source input(s) via `<'a>` |
| **`E0515`** | Return ref to local | Returning `&local` dropped at `}` | Return owned **`String`** / `Vec<T>` instead! |
| **`E0597`** | Value doesn't live long enough | Borrow outlives owner | Keep owner outer, shorten borrow, or return `-> &'a str` |
| **`E0716`** | Temporary dropped while borrowed | Borrowing `&String::from(...)` too long | Bind `let` variable OR decouple unrelated lifetime |
| **`E0505`** | Move while borrowed | `drop(src)` while slice still live | Finish reading slice (NLL) before dropping `src` |

> **Famous Trap + Official Fix · The "`'static` Band-Aid" & `E0515` Returning `&local`**
>
> ```text
> // DOES NOT COMPILE (E0515):
> fn greeting() -> &'static str {
>     let local = format!("{}!", "guest");
>     &local    // ERROR E0515: cannot return reference to local variable `local`
> }             // <-- `local` is FREED here!
> ```
>
> **Why `rustc` protected you:** Returning `&local` would hand `main()` a dangling pointer to freed heap memory, and slapping `&'static` on caller-borrowed signatures rejects normal runtime `String`s!
> **Official Fix:** Ask *"Who owns the bytes?"* Slicing caller bytes -> return **`&'a str`**. Building fresh bytes (`format!`) -> return owned **`String`**!

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** When you use a disposable plastic knife (`sep`) to cut a cake (`line`), the slices belong to the cake — NOT the knife — so you can throw the knife away right away and still eat the slices! Also reject any slice that has no `=` or is completely blank.
>
> - **Simple Rule** → **Engineering Invariant**: Tie `Entry<'a>` and its `.key(&self) -> &'a str` / `.value(&self) -> &'a str` strictly to `line: &'a str` while keeping `sep: &str` on an independent lifetime, returning `None` on missing delimiter or empty trimmed fields.
> - **What Breaks First** → **Real Failure Mode**: Giving `sep` the same `'a` triggers `E0716` when passing a temporary `&String::from("=")`, and omitting `'a` on `Entry::key` triggers `E0597` the instant `entry` drops before its extracted `(k, v)` slices are printed.

Let's design a **Zero-Copy Config Parser** (`parse_entry<'a>(line: &'a str, sep: &str) -> Option<Entry<'a>>`) that splits `"  timeout = 30  "` into trimmed borrowed slices with **zero heap allocations** and accepts a temporary `sep` without `E0716`.

1. **Contract (Inputs, Outputs & Invariant):**
   - `line: &'a str`, `sep: &str` (independent lifetime!).
   - `Entry<'a>::key(&self) -> &'a str` and `value(&self) -> &'a str` tie outputs to `line`, NOT `&self`.
   - Reject missing delimiter or empty trimmed key/value (`None`).
2. **Edge-Case Interrogation:**
   - *Temporary `sep` (`&String::from("=")`):* Compiles cleanly because `sep` is NOT `'a`!
   - *Multiple `=` (`"url = a=b"`):* `split_once(sep)` splits at the first `=` -> `("url", "a=b")`.
   - *Blank key (`"  = 30"`):* Trimmed key `""` rejected (`None`).
3. **Plain-English Plan + Hand-Trace Table:** Call `line.split_once(sep)?`, trim both halves, reject empty, wrap in `Entry { key, value }`.

| `line` | `sep` | Trimmed `(key, value)` | Result |
|---|---|---|---|
| `"  timeout = 30  "` | `"="` | `("timeout", "30")` | `Some(Entry)` |
| `"  = 30"` | `"="` | `("", "30")` -> empty | `None` |

4. **Annotated Clean Runnable Rust Code:**

```rust
struct Entry<'a> {
    key: &'a str,
    value: &'a str,
}

impl<'a> Entry<'a> {
    fn key(&self) -> &'a str {
        self.key
    }
    fn value(&self) -> &'a str {
        self.value
    }
}

fn parse_entry<'a>(line: &'a str, sep: &str) -> Option<Entry<'a>> {
    let (raw_k, raw_v) = line.split_once(sep)?;
    let key = raw_k.trim();
    let value = raw_v.trim();
    if key.is_empty() || value.is_empty() {
        return None;
    }
    Some(Entry { key, value })
}

fn main() {
    let raw_line = String::from("  timeout = 30  ");
    let (k, v) = {
        let entry = parse_entry(&raw_line, &String::from("=")).unwrap();
        (entry.key(), entry.value())
    }; // `entry` drops here, yet `k` and `v` stay valid slices of `raw_line`!

    assert!(parse_entry("  = 30", "=").is_none());
    println!("{k}->{v}"); // Output: timeout->30
}
```

5. **Scientific Debugging Habit:** Never play "lifetime whack-a-mole" with random `'a` or `'static`! Point at the returned reference and ask one calm question: *"Which owner variable holds these bytes, and is it still alive where the reference is used?"*

---

### 6. Build-It-Yourself Mini-Project Lab

**Starter Blueprint:** Your editor starts with `default_name() -> &'static str` and `greeting() -> String` returning freshly formatted owned text (printing `guest!`).

- **Level 1 · Core:** Write `fn clean_name(raw: &str) -> &str` that trims `raw` and returns `default_name()` when empty (notice `&'static str` satisfies any `&'a str`!).
- **Level 2 · Edge-Case Armor:** Write `fn first_word<'a>(text: &'a str, _tag: &str) -> &'a str` and prove passing a temporary `&String::from("tag")` compiles with zero `E0716` error.
- **Level 3 · Senior Engineer Upgrade:** Build `struct Span<'a> { label: &'a str, body: &'a str }` with `fn parse<'a>(line: &'a str) -> Option<Span<'a>>` (split on `':'`) and `fn body(&self) -> &'a str`. Let `Span` drop inside an inner block while proving `body` prints cleanly outside!

**Repair exercise**

Repair `E0515` by returning the freshly allocated owned `String` from `greeting()` while keeping `default_name()` borrowed as `&'static str`.

```rust
fn default_name() -> &'static str {
    "guest"
}

fn greeting() -> &'static str {
    let local = format!("{}!", default_name());
    &local
}

fn main() {
    let message = greeting();
    println!("{message}");
}
```

**Expected stdout**

```text
guest!
```
"""

    return {
        "id": "rs-10-lifetimes-core",
        "order": 30,
        "language": "rust",
        "module": 10,
        "phase": 1,
        "phase_title": "Phase 1 · Ownership, Memory & Core Types",
        "day": 2,
        "sprint_minutes": 40,
        "title": "M10 · Lifetime relationships and borrow-checker repairs",
        "summary": "Design functions and structs that return borrowed text. Diagnose an ambiguous signature, a dangling reference and an unnecessarily long loan.",
        "body_md": body_md,
        "builtins": [
            {"name": "lifetime (&'a T)", "signature": "&'a str", "summary": "Reference annotated with compile-time validity region 'a."},
            {"name": "fn lifetime param", "signature": "fn f<'a>(a: &'a str, b: &'a str) -> &'a str", "summary": "Relate output reference validity to its input reference source(s)."},
            {"name": "elision", "signature": "fn trim(s: &str) -> &str", "summary": "Compiler rules that infer unambiguous input-to-output lifetimes."},
            {"name": "struct lifetime", "signature": "struct Field<'a> { key: &'a str }", "summary": "Constrain a struct holding a reference so it cannot outlive its source."},
            {"name": "&'static str", "signature": 'const MSG: &\'static str = "guest";', "summary": "Reference to immutable data valid for the entire program duration."},
            {"name": "T: 'static", "signature": "fn spawn<T: 'static>(v: T)", "summary": "Bound meaning T holds no non-'static borrows (owned String qualifies!)."},
            {"name": "to_owned", "signature": "slice.to_owned()", "summary": "Copy borrowed &str bytes into a fresh owned String when needed."},
        ],
        "starter": starter,
        "quiz": [
            {
                "id": "rs-m10-q1",
                "kind": "concept",
                "question": "What does an explicit lifetime parameter like `'a` in `fn longer<'a>(...)` actually express?",
                "code": "",
                "options": [
                    "A heap allocation",
                    "A compile-time validity relationship between input and output references",
                    "An automatic deep clone",
                    "A runtime garbage-collection timer",
                ],
                "answer": 1,
                "explanation": "Lifetime parameters never extend runtime storage or allocate memory; they describe compile-time borrow relationships.",
            },
            {
                "id": "rs-m10-q2",
                "kind": "concept",
                "question": "By Rust's lifetime elision rules, which lifetime does the elided output get in `fn trim(s: &str) -> &str`?",
                "code": "",
                "options": [
                    "The single input parameter's lifetime (`s`)",
                    "Always `'static`",
                    "The function's local stack frame",
                    "An unrelated temporary variable",
                ],
                "answer": 0,
                "explanation": "Elision Rule 2 states that when there is exactly one input lifetime, it is automatically assigned to all elided output references.",
            },
            {
                "id": "rs-m10-q3",
                "kind": "concept",
                "question": "In a method `fn get(&self, other: &str) -> &str`, which input lifetime is assigned to the elided output by default?",
                "code": "",
                "options": [
                    "`other`'s lifetime",
                    "Whichever input lives longer at runtime",
                    "Neither (compile error)",
                    "The receiver's lifetime (`&self`)",
                ],
                "answer": 3,
                "explanation": "Elision Rule 3 assigns `&self`'s (or `&mut self`'s) lifetime to elided output references when multiple input lifetimes exist.",
            },
            {
                "id": "rs-m10-q4",
                "kind": "concept",
                "question": "Can an ordinary owned `String` created and dropped inside `main()` satisfy the trait bound `T: 'static`?",
                "code": "",
                "options": [
                    "Only if it is leaked with `Box::leak`",
                    "Only if the string is empty",
                    "Yes — `T: 'static` means `T` contains no non-`'static` borrowed references, and `String` owns its bytes",
                    "No — `T: 'static` values must be global `static` items",
                ],
                "answer": 2,
                "explanation": "A `T: 'static` type bound allows any owned type without short-lived borrows; it does NOT force the value to stay alive forever.",
            },
            {
                "id": "rs-m10-q5",
                "kind": "concept",
                "question": "A helper function creates fresh text with `format!(\"hi {}!\", name)` and needs to give it to its caller. What should it return?",
                "code": "",
                "options": [
                    "Return `&local`",
                    "Return an owned `String` (moving ownership out to the caller)",
                    "Add `'a` to `&local` so it lives longer",
                    "Cast `&local` to `&'static str`",
                ],
                "answer": 1,
                "explanation": "Because `local` is dropped when the function exits, returning `&local` triggers `E0515`. Moving ownership out via `String` is the clean fix.",
            },
        ],
        "syntax_drill": {
            "prompt": "Repair E0515 by transferring the freshly allocated greeting to the caller. Keep the literal helper borrowed.",
            "broken_code": broken,
            "expected_stdout": "guest!",
        },
    }
