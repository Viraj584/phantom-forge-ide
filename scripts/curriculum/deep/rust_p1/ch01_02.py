"""Rust Part 1 — Chapters 1 & 2 (Bindings/Scalars & Expressions/Overflow)."""


def ch01():
    starter = r"""const LIMIT: u16 = 10 * 2;
static SENSOR: u8 = 7;

fn main() {
    let reading = 19u16;
    let safe = reading < LIMIT;
    println!("{SENSOR} {safe}"); // Output: 7 true
}"""

    broken = r"""const LIMIT = 10 * 2;
static SENSOR: u8 = 7;

fn main() {
    let reading = 19u16;
    let safe = reading < LIMIT;
    println!("{SENSOR} {safe}");
}"""

    body_md = r"""## Bindings, shadowing and scalar types

Build a sensor readout from typed literals, see how Rust stores every number and character in real computer memory, and track which names are sealed shut versus allowed to change.

---

### 1. The Big Picture & Mental Model (From Zero)

Welcome to Rust! We are going to build your mental model **from zero**, with zero unexplained jargon.

First, what does a program actually do inside your computer? Picture a giant wall of tiny numbered **storage lockers** called **RAM** (Random Access Memory). Each locker is one **byte**, and each byte holds 8 tiny on/off switches called **bits** (`0` or `1`). When your program stores a sensor count or a letter, it flips switches in a few lockers and attaches a human-friendly name so you never have to remember "locker #4,091,208."

In Rust, giving a name to a value is called a **binding** (`let`). Here is Rust's very first superpower:

> **The Sealed Locker Rule:** Every `let` binding is **immutable by default** — once you put a value inside and snap the lock shut, nothing can overwrite it by accident.

Why? In real systems (medical devices, avionics, financial ledgers), most values — a dosage limit, a header offset, a sensor ID — should **never** change after creation. When mutation requires an explicit keyword, both the compiler and future teammates immediately see which values can change.

Rust gives you **four naming tools**, each with a clear everyday mental model:
- **`let` (Tamper-Proof Locker):** Sealed shut after initialization. Readers welcome; writers blocked at compile time.
- **`let mut` (Chalkboard Locker):** Opts into in-place updates (`mut` = mutable). The value may change, though the locker's **type** stays fixed forever.
- **Shadowing (A Fresh Locker Wearing the Same Nameplate):** Writing a second `let` with the same name creates a **brand-new locker** (which can even hold a completely different type, like turning `"007"` into its length `3`) and temporarily hides the old locker.
- **`const` vs `static` (Printed Blueprint vs Hallway Bulletin Board):** A **`const`** is a compile-time value pasted directly wherever you use it; a **`static`** reserves **one single permanent locker** in memory for the entire run of the program.

Before your program runs, the **compiler (`rustc`)** checks every type, lock, and rule and turns your Rust into fast CPU machine code. Think of `rustc` as an attentive co-pilot catching mistakes while the plane is still safely on the runway.

---

### 2. Under the Hood: Stack, Heap & Compiler Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Picture a cafeteria tray with taped-off boxes where each box holds 8 tiny light switches, and a rule card on the tray tells you whether all switches ON means "255 candies" or "you owe 1 candy." Shadowing is putting a brand-new box on top with the same name sticker so you temporarily look at the new box without erasing the old one underneath.
>
> - **Cafeteria tray with fixed boxes** → **`stack frame`**: Each function call reserves exact, fixed-width local slots (1B for `u8`, 4B for `i32`, 4B for `char`) that vanish automatically when the function returns.
> - **Rule card reading the same 8 switches differently** → **`two's complement` (`u8` vs `i8`)**: The exact same raw byte `0xFF` decodes to `255` as `u8` and `-1` as `i8` because the type tells the CPU how to interpret the sign bit.
> - **Fresh box wearing the same name sticker** → **`scoped shadowing`**: A new `let raw = raw.len()` allocates a brand-new stack slot of a different type (`usize`) while leaving the outer `raw` (`&str`) hidden and untouched until `}`.

When `main()` starts, the computer allocates a fast, fixed workspace called a **stack frame** (like a cafeteria tray placed on top of a stack). Every local `let` scalar gets an exact, fixed-width slot on that tray and disappears automatically when `main()` returns:

| Rust Type | RAM Size | Meaning | Range / Examples |
|---|---|---|---|
| `u8` / `i8` | 1 byte | Unsigned / signed 8-bit int | `0..=255` / `-128..=127` |
| `u16` / `i16` | 2 bytes | Unsigned / signed 16-bit int | `0..=65_535` / `-32_768..=32_767` |
| `i32` (default int) | 4 bytes | Signed 32-bit int | `-2_147_483_648..=2_147_483_647` |
| `u64` / `i64` | 8 bytes | Large counts / timestamps | Up to $1.8 \times 10^{19}$ (`u64`) |
| `usize` / `isize` | 8 bytes (64-bit) | CPU pointer-width integer | Slice indices & `.len()` |
| `f64` (default float) | 8 bytes | IEEE-754 decimal float | `1.5`, `-0.025` (`f32` = 4B) |
| `bool` | 1 byte | Strict truth value (`0` or `1`) | `true` or `false` only |
| `char` | 4 bytes | One **Unicode Scalar Value** | `'A'`, `'λ'`, `'🦀'` |

Bits alone have no meaning — the **type** tells the CPU how to decode the exact same 8 switches (`0xFF`):

```text
RAW BYTE IN RAM:  [ 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 ]  (0xFF)
  Decoded as u8 : 128 + 64 + 32 + 16 + 8 + 4 + 2 + 1 = 255
  Decoded as i8 : -128 + 64 + 32 + 16 + 8 + 4 + 2 + 1 = -1  (two's complement)
```

Now compare **in-place mutation** (`count += 2`) against **scoped shadowing** (`let raw = raw.len()`) on `main()`'s stack frame:

```text
BEFORE count += 2:                        AFTER count += 2:
  base  (i32, 4B, sealed) : [ 40 ]          base  (i32, 4B, sealed) : [ 40 ]
  count (i32, 4B, mut)    : [ 40 ]          count (i32, 4B, mut)    : [ 42 ] <-- edited

SHADOWING ACROSS INNER `{ ... }` BLOCK:
  outer raw (&str, 16B) : "007"  (still alive, temporarily hidden)
    inner raw (usize, 8B) : 3    (brand-new slot! disappears at `}`)
  After `}` -> outer raw ("007") is visible again, untouched!
```

#### Line-by-Line Hand-Trace Table

| Step | Line | Stack / Memory State | Why |
|---|---|---|---|
| 1 | `let raw = "007";` | `raw#1` (`&str`, 16B) -> static `"007"` | String literal lives in read-only binary memory. |
| 2 | `{` | Enter inner scope | Opens nested visibility boundary. |
| 3 | `let raw = raw.len();` | `raw#1` hidden; `raw#2` (`usize`, 8B) = `3` | Right side reads `raw#1` *before* creating `raw#2`. |
| 4 | `assert_eq!(raw, 3);` | Reads `raw#2` (`3 == 3`) -> passes | Inner `raw` shadows outer `raw`. |
| 5 | `}` | `raw#2` popped from scope | Inner binding ends; `raw#1` reappears. |
| 6 | `println!("{raw}");` | Prints `007` | Original `&str` was never modified. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 · Foundation: Reading a Rust Program Line by Line

Every runnable binary starts in `fn main()`. The `!` in `println!` marks a **macro**, which checks at compile time that `{count}` matches a printable local variable.

```rust
fn main() {
    let base: i32 = 40;
    let mut count = base;
    count += 2;
    println!("{count}"); // Output: 42
}
```

Read `let base: i32 = 40;` right-to-left: bind `40` as an immutable `i32`. On line 3, Rust **infers** `count`'s type (`i32`) from `base`. Because `i32` is copied bitwise, updating `count` leaves `base` at `40`.

**Try This Experiment:** Delete `mut`, compile, and read error `E0384`. Restore `mut` and print both `{base}` and `{count}` to verify `base` stayed `40`.

#### Walkthrough 2 · Typed Literals: Hex, Widths, Floats, `bool` & 4-Byte `char`

Attach type suffixes (`0xff_u8`, `1_000usize`, `1.5f64`) directly to numbers; underscores `_` are purely visual separators for humans.

```rust
fn main() {
    let mask = 0xff_u8;
    let index = 1_000usize;
    let ratio = 1.5f64;
    let ready: bool = mask > 0;
    let unit: char = 'λ';
    println!("{index} {ratio} {ready} {unit}"); // Output: 1000 1.5 true λ
}
```

Unconstrained integers default to `i32` and decimals to `f64`. Single quotes (`'λ'`) denote a 4-byte `char`, while double quotes (`"λ"`) denote a string slice (`&str`).

**Try This Experiment:** Replace `0xff_u8` with `0b1111_1111u8` and `0o377u8`, printing `mask` each time to prove all three produce `255`.

#### Walkthrough 3 · Subtle Twist: Shadowing Changes Type Without `mut`

`mut` edits a value inside one fixed type; shadowing opens a new binding so one name can evolve cleanly from text (`&str`) into its length (`usize`):

```rust
fn main() {
    let raw = "007";
    {
        let raw = raw.len();
        assert_eq!(raw, 3);
    }
    println!("{raw}"); // Output: 007
}
```

`assert_eq!` panics immediately if the two values ever disagree — turning assumptions into executable proof.

**Try This Experiment:** Remove the inner `{` and `}` braces and predict which `raw` prints now (`3` instead of `007`).

#### Walkthrough 4 · Production Pattern: `const`, `static` & Lossless Widening (`From`)

Rust **never** silently converts between integer widths (preventing silent truncation bugs!). Both `const` and `static` **require** explicit `: Type` annotations, and `u16::from(raw_adc)` widens a byte losslessly:

```rust
const LIMIT: u16 = 10 * 2;
static SENSOR: u8 = 7;

fn main() {
    let raw_adc: u8 = 19;
    let reading: u16 = u16::from(raw_adc);
    let safe = reading < LIMIT;
    println!("sensor={SENSOR} reading={reading} safe={safe}"); // Output: sensor=7 reading=19 safe=true
}
```

**Try This Experiment:** Change `raw_adc` to `20`. Decide whether equality (`20 == 20`) should trigger an alarm (`<`) or stay safe (`<=`) before editing.

---

### 4. Side-by-Side Comparisons & Famous Traps

| Construct | Example | Type Annotation | Value Mutable? | Type Changeable? | Storage |
|---|---|---|---|---|---|
| Immutable `let` | `let x = 10;` | Optional | No (`E0384`) | Via new `let` | Stack frame |
| Mutable `let mut` | `let mut x = 10;` | Optional | Yes, in place | **No** | Stack frame |
| Shadowing | `let x = x.len();` | Optional | New binding | **Yes** | New stack slot |
| `const` | `const MAX: u16 = 20;` | **Mandatory** | Never | Never | Inlined at compile time |
| `static` | `static ID: u8 = 7;` | **Mandatory** | Immutable default | Never | One fixed RAM address |

> **Famous Trap + Official Fix · `E0308`: Changing Type with `mut` or Mixing Widths (`u8 < u16`)**
>
> ```text
> // DOES NOT COMPILE:
> let mut x = 1u8;
> x = 300u16;        // ERROR E0308: expected `u8`, found `u16`
> let ok = x < 20u16; // ERROR E0308: mismatched types `u8` vs `u16`
> ```
>
> **Why `rustc` protected you:** `x` reserved only **1 byte** on the stack — stuffing `300` into 1 byte would silently chop off the high bits (becoming `44`!).
> **Official Fix:** Shadow with lossless widening: **`let x = u16::from(x);`**! Avoid `as` casts for widening because `300u16 as u8` silently truncates without warning, whereas `From::from` only compiles when mathematically lossless.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Before you pour 15 scoops of water from a small cup into a bucket, pour it into a giant pitcher first so it never spills over the rim. And use a scoreboard that allows negative numbers if a penalty can push the score below zero.
>
> - **Simple Rule** → **Engineering Invariant**: Widen `raw_adc: u8` losslessly via `i32::from(raw_adc)` *before* multiplying by `MV_PER_TICK`, and store calibrated millivolts in signed `i32` so every value in `0..=255` computes with zero overflow or underflow.
> - **What Breaks First** → **Real Failure Mode**: Multiplying `255u8 * 15` directly overflows 8-bit `u8` (max `255`), and adding `offset_mv = -50` when `raw_adc = 0` would underflow and panic in an unsigned `u32`.

Suppose we are building a **Microcontroller ADC Millivolt Calibrator**.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Inputs:* `raw_adc: u8` (`0..=255`, 15 mV per tick) and `offset_mv: i32` (may be negative, e.g. `-50`).
   - *Output:* Calibrated `i32` millivolts and `bool` safe flag (`< 3_300` mV).
   - *Invariant:* Zero overflow or underflow across ALL 256 `u8` values.
2. **Edge-Case Interrogation:**
   - *`raw_adc = 0` + `offset_mv = -50`:* Gives `-50` -> storing in `u32` would underflow and panic! Signed `i32` handles negative calibration cleanly.
   - *`raw_adc = 255` × `15`:* Equals `3_825`, which overflows `u8` (`max 255`)! We MUST widen `raw_adc` to `i32` *before* multiplying.
3. **Plain-English Plan + Hand-Trace Table:** Widen `i32::from(raw_adc)`, multiply by `MV_PER_TICK`, add `offset_mv`, compare `< MAX_SAFE_MV`.

| Case | `raw_adc` (`u8`) | `i32::from` | `× 15` | `+ (-50)` | `< 3300`? |
|---|---|---|---|---|---|
| Floor | `0` | `0` | `0` | `-50` | `true` |
| Normal | `200` | `200` | `3000` | `2950` | `true` |
| Max `u8` | `255` | `255` | `3825` | `3775` | `false` |

4. **Annotated Clean Runnable Rust Code:**

```rust
const MV_PER_TICK: i32 = 15;
const MAX_SAFE_MV: i32 = 3_300;
static DEVICE_ID: u8 = 4;

fn main() {
    let raw_adc: u8 = 200;
    let offset_mv: i32 = -50;

    // Widen BEFORE multiplying: 200u8 * 15u8 would overflow u8 (max 255)!
    let raw_mv: i32 = i32::from(raw_adc) * MV_PER_TICK;
    let calibrated_mv: i32 = raw_mv + offset_mv;
    let is_safe: bool = calibrated_mv < MAX_SAFE_MV;

    assert_eq!(calibrated_mv, 2_950);
    println!("dev={DEVICE_ID} mv={calibrated_mv} safe={is_safe}"); // Output: dev=4 mv=2950 safe=true
}
```

5. **Scientific Debugging Habit:** When `E0308` fires, read the bottom two lines (`expected X, found Y`) first and ask *which expression locked in X*. Reach for `From::from` instead of blind `as` casts.

---

### 6. Build-It-Yourself Mini-Project Lab

**Starter Blueprint:** Your editor starts with `const LIMIT: u16 = 10 * 2;`, `static SENSOR: u8 = 7;`, `let reading = 19u16;`, and `println!("{SENSOR} {safe}");` (printing `7 true`).

- **Level 1 · Core:** Make `reading` mutable (`let mut reading = 19u16;`), increment `reading += 1;`, and print `safe` both before and after crossing `LIMIT`.
- **Level 2 · Edge-Case Armor:** Start from `let raw: u8 = 250;`, widen cleanly via `u16::from(raw)`, add `const OFFSET: u16 = 10;`, and add `assert_eq!` proofs at `raw = 0` and `raw = 255`.
- **Level 3 · Senior Engineer Upgrade:** Shadow a text tag `"007"` inside an inner block to assert its byte length (`3`), attach a `char` status icon (`'✓'` / `'!'`), and print one structured telemetry line.

**Repair exercise**

Restore the missing type annotation on `LIMIT` so it matches `reading` and compiles cleanly.

```rust
const LIMIT = 10 * 2;
static SENSOR: u8 = 7;

fn main() {
    let reading = 19u16;
    let safe = reading < LIMIT;
    println!("{SENSOR} {safe}");
}
```

**Expected stdout**

```text
7 true
```
"""

    return {
        "id": "rs-01-syntax-bindings",
        "order": 21,
        "language": "rust",
        "module": 1,
        "phase": 0,
        "phase_title": "Phase 0 · Complete Syntax Bootcamp",
        "day": 1,
        "sprint_minutes": 30,
        "title": "M1 · Bindings, shadowing and scalar types",
        "summary": "Build a sensor readout from typed literals. Track which names can change and where each value comes from.",
        "body_md": body_md,
        "builtins": [
            {"name": "let", "signature": "let x = 1;", "summary": "Create an immutable local binding by default."},
            {"name": "mut", "signature": "let mut n = 0;", "summary": "Opt a binding into in-place mutation while keeping its type fixed."},
            {"name": "const", "signature": "const N: u16 = 20;", "summary": "Declare a compile-time constant with a mandatory explicit type."},
            {"name": "static", "signature": "static ID: u8 = 7;", "summary": "Reserve one fixed memory address alive for the entire program."},
            {"name": "char", "signature": "let c: char = 'λ';", "summary": "Store one 4-byte Unicode scalar value."},
            {"name": "usize", "signature": "let idx: usize = 3;", "summary": "Pointer-sized unsigned integer used for indexing and lengths."},
            {"name": "From::from", "signature": "u16::from(byte)", "summary": "Perform a guaranteed lossless widening conversion between numeric types."},
            {"name": "assert_eq!", "signature": "assert_eq!(a, b);", "summary": "Panic immediately at runtime if two values are not equal."},
        ],
        "starter": starter,
        "quiz": [
            {
                "id": "rs-m01-q1",
                "kind": "concept",
                "question": "Which binding declaration permits `x += 1;` on a later line?",
                "code": "",
                "options": [
                    "let x = 0;",
                    "const x: i32 = 0;",
                    "let mut x = 0;",
                    "let x = false;",
                ],
                "answer": 2,
                "explanation": "Compound assignment `+=` mutates the binding in place, which Rust only allows when the binding is declared with `let mut`.",
            },
            {
                "id": "rs-m01-q2",
                "kind": "concept",
                "question": "What exact type does the suffixed literal `12u128` have?",
                "code": "",
                "options": ["i128", "usize", "i32", "u128"],
                "answer": 3,
                "explanation": "The literal suffix `u128` explicitly fixes both the bit width (128 bits) and unsigned representation.",
            },
            {
                "id": "rs-m01-q3",
                "kind": "concept",
                "question": "Which item guarantees one single fixed memory address alive for the entire program?",
                "code": "",
                "options": [
                    "static B: u8 = 3;",
                    "const B: u8 = 3;",
                    "type B = u8;",
                    "let B = 3i64;",
                ],
                "answer": 0,
                "explanation": "A `static` defines a single storage location in program memory, whereas `const` is inlined at each use site.",
            },
            {
                "id": "rs-m01-q4",
                "kind": "concept",
                "question": "How many bytes does a single Rust `char` occupy in memory?",
                "code": "",
                "options": ["1", "4", "2", "It depends on UTF-8 encoding"],
                "answer": 1,
                "explanation": "Every Rust `char` is a fixed-width 4-byte Unicode scalar value, even though UTF-8 strings encode characters in 1 to 4 bytes.",
            },
            {
                "id": "rs-m01-q5",
                "kind": "concept",
                "question": "What allows the name `raw` to start as `&str` (`\"007\"`) and later refer to its `usize` length (`3`)?",
                "code": "",
                "options": [
                    "Adding `mut` to the first `let`",
                    "Removing the type suffix",
                    "A second `let` binding (shadowing)",
                    "Declaring `raw` as `static`",
                ],
                "answer": 2,
                "explanation": "Shadowing with a fresh `let` creates a brand-new binding that can have a completely different type; `mut` only changes the value inside the existing type.",
            },
        ],
        "syntax_drill": {
            "prompt": "Restore the missing type annotation on LIMIT so it matches reading.",
            "broken_code": broken,
            "expected_stdout": "7 true",
        },
    }


def ch02():
    starter = r"""fn main() {
    let n = 250u8;
    let ring = n.wrapping_add(10);
    let size = n.checked_add(10);
    let meter = n.saturating_add(10);
    println!("{ring} {size:?} {meter}"); // Output: 4 None 255
}"""

    broken = r"""fn main() {
    let n = 250u8;
    let ring = n.wrapping_add(10);
    let size = n.check_add(10);
    let meter = n.saturating_add(10);
    println!("{ring} {size:?} {meter}");
}"""

    body_md = r"""## Expressions, blocks and overflow policies

Compute packet sizes from expression blocks, see how one semicolon turns a value into the empty unit `()`, inspect bitwise flags, and choose explicit policies when an integer runs out of bits.

---

### 1. The Big Picture & Mental Model (From Zero)

Here is the secret that makes Rust syntax click almost immediately:

> **Rust is an expression-oriented language.** Almost everything produces a value — even a `{ ... }` block!

Picture a **Vending Machine vs a Light Switch**:
- An **expression** is a **vending machine**: it runs and hands a value back (`8 + 2` hands back `10`; `{ let a = 8; let b = 2; a + b }` hands back `10`).
- A **statement** is a **light switch**: it performs an action (introducing a binding or mutating a slot) without handing back a value.
- A **semicolon (`;`)** acts like a **trash chute**: putting `;` after `a + b;` throws `10` down the chute and replaces it with Rust's "empty receipt" value: **`()`** (pronounced **unit**). Unit is NOT `0`, `false`, or `null` — it is a real type with one value meaning *"finished, no data returned."*

Now let's tackle **Integer Overflow Policies**. A `u8` has only 8 bits (`0..=255`). If you start at `250` and add `10`, the true math answer `260` **does not fit**! Real engineering needs three completely different behaviors depending on the job:
1. **Car Odometer (`wrapping_add`):** Rolls smoothly past `255` back around to `4` (`260 - 256`). Ideal for circular packet sequence numbers and hashes.
2. **Audio Volume Dial (`saturating_add`):** Stops cleanly at max (`255`) instead of wrapping around to silent `0`! Ideal for meters, health bars, and pixel brightness.
3. **Bank Vault Teller (`checked_add`):** Refuses to guess — returns `Option<u8>` (`None` on overflow, `Some(sum)` when safe). Essential for buffer sizes, packet lengths, and financial math!

---

### 2. Under the Hood: Stack, Heap & Compiler Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Imagine an 8-digit toy counter whose 9th digit falls off the left edge when you add `250 + 10`, so you have to tell the toy ahead of time whether to roll over like an odometer, stop at the top like a volume knob, or raise a red flag. Meanwhile, an empty receipt box takes zero shelf space because there is nothing inside it to store.
>
> - **Empty receipt taking zero shelf space** → **`Unit ()` (Zero-Sized Type)**: Because `()` has only one possible value, `size_of::<()>()` is `0` bytes — and adding a trailing `;` discards a block's tail value into `()`.
> - **9th digit spilling off the left edge** → **`wrapping_add` / `saturating_add` / `checked_add`**: The 9th carry bit of `250u8 + 10u8` (`260`) is handled deterministically in both debug and release builds as wrap (`4`), clamp (`255`), or `Option<u8>` (`None`).
> - **Row of 8 miniature on/off toggle switches** → **`Bitwise Flag Packing` (`flags & (1 << k)`)**: Shifting `1 << k` isolates a single bit inside one `u8` byte to test a hardware flag without wasting 8 separate booleans.

#### A. Unit `()` Costs Zero Bytes in RAM
Because `()` has only one possible value, the CPU stores **0 bytes** for it (`size_of::<()>()` == `0` — a **Zero-Sized Type**).

#### B. The 9th Carry Bit of `250u8 + 10u8`
Watch the carry bit walk off the left edge of an 8-bit register:

```text
  250 in binary (8 bits):     1 1 1 1 1 0 1 0
+  10 in binary (8 bits):   + 0 0 0 0 1 0 1 0
                            -----------------
  True 9-bit sum (260):     1|0 0 0 0 0 1 0 0
                            ^ ^^^^^^^^^^^^^^^
                     9th bit!  Low 8 bits = 4!

POLICY RESPONSES TO THAT 9TH BIT:
  250u8 + 10u8 (debug)    --> PANIC! (catches bugs early)
  250u8 + 10u8 (release)  --> wraps to 4 (defined two's complement, never C/C++ UB)
  n.wrapping_add(10)      --> ALWAYS 4 (identical in debug & release)
  n.saturating_add(10)    --> ALWAYS 255 (clamped to u8::MAX)
  n.checked_add(10)       --> ALWAYS None (explicit Option<u8>)
```

#### C. Bitwise Flag Packing (`flags & (1 << 1)`)
Hardware registers pack 8 yes/no flags into one `u8` byte; `1 << k` puts a single `1` at bit position `k`:

```text
Bit position:   7 6 5 4 3 2 1 0
flags = 0b1010: 0 0 0 0 1 0 1 0  (decimal 10)
mask  = 1 << 1: 0 0 0 0 0 0 1 0  (test bit #1)
                ---------------
flags & mask  : 0 0 0 0 0 0 1 0  (non-zero => bit #1 is ON!)
```

#### Line-by-Line Hand-Trace Table (Semicolon Turning a Block Into `()`)

| Step | Line | Stack State | Expression Value | Why |
|---|---|---|---|---|
| 1 | `let mut n = 4;` | `n` (`i32`, 4B) = `4` | `()` | Allocates mutable integer slot. |
| 2 | `let result = {` | Starts block scope | pending | Will yield tail expression or `()`. |
| 3 | `    n += 1;` | `n` becomes `5` | `()` | Assignment updates `n` and yields `()`. |
| 4 | `};` | `result` (`()`, 0B) = `()` | `()` | No tail expression -> block evaluates to unit `()`. |
| 5 | `println!("{result:?} {n}");` | Prints `() 5` | `()` | `{:?}` displays `()`; mutation to `n` persisted. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 · Foundation: Value-Producing Blocks & Scoped Temporaries

Temporary helper bindings (`payload`, `header`) stay neatly boxed inside `{ ... }` and vanish at `}`, while the final **tail expression** (no semicolon!) hands `10` out to `total`:

```rust
fn main() {
    let total = {
        let payload = 8;
        let header = 2;
        payload + header
    };
    println!("{total}"); // Output: 10
}
```

The semicolon on `};` closes the outer `let total = ...;` statement, NOT `payload + header`.

**Try This Experiment:** Try printing `payload` after `};` to see the scope boundary, then move that print *inside* the block above `payload + header`.

#### Walkthrough 2 · Subtle Twist: Unit `()` & Assignment Expressions

In Rust, `n += 1` evaluates to `()`, **not** `5`, which prevents accidental chained-assignment bugs (`if (x = 0)`):

```rust
fn main() {
    let mut n = 4;
    let result = {
        n += 1;
    };
    println!("{result:?} {n}"); // Output: () 5
}
```

Unit `()` implements developer Debug (`{:?}`) rather than end-user Display (`{}`).

**Try This Experiment:** Add a bare `n` (no semicolon) on a new line right after `n += 1;`. Watch `result` change from `()` to `5`!

#### Walkthrough 3 · Bitwise Masks, Short-Circuit Guards & Integer Truncation

Always parenthesize bitwise masks before `!= 0` (both because `!=` binds tighter than `&` and for crystal-clear readability):

```rust
fn main() {
    let flags = 0b1010u8;
    let enabled = (flags & (1 << 1)) != 0;
    let parts = 2;
    let fits = parts > 0 && 7 / parts <= 3;
    println!("{enabled} {fits} {}", -7 % parts); // Output: true true -1
}
```

Notice two subtle facts: `&&` **short-circuits** (if `parts == 0`, `7 / parts` never runs, preventing divide-by-zero!), and Rust integer division truncates **toward zero** (`-7 / 2 == -3`, `-7 % 2 == -1`).

**Try This Experiment:** Change `1 << 1` to `1 << 2` and trace the bits by hand; also print `-7 / parts` to verify truncation toward zero.

#### Walkthrough 4 · Production Pattern: Explicit Overflow Policies

Make overflow intent self-documenting and identical across debug and release builds:

```rust
fn main() {
    let n = 250u8;
    let ring = n.wrapping_add(10);
    let size = n.checked_add(10);
    let meter = n.saturating_add(10);
    println!("{ring} {size:?} {meter}"); // Output: 4 None 255
}
```

**Try This Experiment:** Change `10` to `5` (`255`) and then `6` (`256`). Watch `size` flip from `Some(255)` to `None` while `ring` wraps to `0`.

---

### 4. Side-by-Side Comparisons & Famous Traps

| Policy / Operator | `250u8` op `10` | `5u8` sub `10` | Return Type | Best Use Case |
|---|---|---|---|---|
| Plain `+` / `-` | Panic (debug) / wrap (release) | Panic / wrap | `u8` | Proven-in-range math |
| `checked_add` / `sub` | `None` | `None` | `Option<u8>` | Buffer sizes, packet lengths, money |
| `saturating_add` / `sub` | `255` | `0` | `u8` | Meters, health bars, pixel intensity |
| `wrapping_add` / `sub` | `4` | `251` | `u8` | Ring counters, checksums, hashes |
| `overflowing_add` | `(4, true)` | `(251, true)` | `(u8, bool)` | Multi-word carry arithmetic |
| `&&` vs `&` | Short-circuit `bool` | Bitwise AND on bits | `bool` / int | Divide guards vs hardware bitmasks |

> **Famous Trap + Official Fix · `E0308`: The Stray Semicolon Yielding `()`**
>
> ```text
> // DOES NOT COMPILE:
> let total: i32 = {
>     let a = 8;
>     let b = 2;
>     a + b;     // <-- Stray `;` discards 10 and turns the block into `()`!
> };
> // ERROR E0308: expected `i32`, found `()`
> ```
>
> **Why `rustc` protected you:** `;` explicitly tells Rust *"discard this expression's value."*
> **Official Fix:** Remove the trailing semicolon on the final tail expression (`a + b`), or inside a function use explicit `return a + b;` for early exits.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Before mailing a box whose label cannot hold a weight above 255, weigh the empty box plus the toy on a scale that says "too heavy!" instead of rolling the dial back to 4. Also refuse any box that claims its lid weighs zero.
>
> - **Simple Rule** → **Engineering Invariant**: Reject `header_len == 0` up front, compute total packet length with `header_len.checked_add(payload_len)` returning `Option<u8>`, and clamp retry decrements with `saturating_sub(1)`.
> - **What Breaks First** → **Real Failure Mode**: Wrapping `20 + 240` (`260`) silently into `4` bytes tricks a receiver into reading or overwriting the wrong buffer slice, and subtracting from `0` retries would underflow.

Suppose you are writing a **Radio Packet Frame Validator** for a 255-byte hardware buffer.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Inputs:* `flags: u8` (bit 0 = encrypted, bit 1 = compressed, bit 2 = priority), `header_len: u8`, `payload_len: u8`.
   - *Output:* `Option<u8>` total frame length (`None` if `header_len == 0` OR `header_len + payload_len > 255`), plus decoded flags.
   - *Invariant:* Zero overflow panics and zero silent wraparound (wrapping `260` to `4` would overwrite memory!).
2. **Edge-Case Interrogation:**
   - *`header_len = 20, payload_len = 240`:* `260 > 255` -> `checked_add` cleanly returns `None`!
   - *`header_len = 0`:* Malformed frame -> explicitly rejected (`None`).
   - *`payload_len = 0`:* Valid empty heartbeat packet -> `Some(header_len)`.
   - *Retry counter at `0`:* `0u8.saturating_sub(1)` stays safely at `0` without underflow!
3. **Plain-English Plan + Hand-Trace Table:** Decode bits with `(flags & (1 << k)) != 0`, guard `header_len == 0`, compute `header_len.checked_add(payload_len)`.

| Case | `header_len` | `payload_len` | `checked_add` | Result |
|---|---|---|---|---|
| Valid | `12` | `64` | `Some(76)` | `Some(76)` |
| Overflow | `20` | `240` | `None` | `None` (rejected!) |
| Zero header | `0` | `10` | skipped | `None` (malformed!) |

4. **Annotated Clean Runnable Rust Code:**

```rust
fn main() {
    let flags: u8 = 0b0000_0101; // bit 0 (encrypted) + bit 2 (priority)
    let header_len: u8 = 12;
    let payload_len: u8 = 64;

    let encrypted = (flags & (1 << 0)) != 0;
    let compressed = (flags & (1 << 1)) != 0;
    let priority = (flags & (1 << 2)) != 0;

    let frame_size: Option<u8> = if header_len == 0 {
        None
    } else {
        header_len.checked_add(payload_len)
    };

    let too_big: Option<u8> = 20u8.checked_add(240);
    let retries_left: u8 = 0u8.saturating_sub(1);

    assert_eq!(frame_size, Some(76));
    assert_eq!(too_big, None);
    assert_eq!(retries_left, 0);
    println!("size={frame_size:?} enc={encrypted} cmp={compressed} prio={priority}");
    // Output: size=Some(76) enc=true cmp=false prio=true
}
```

5. **Scientific Debugging Habit:** Whenever math panics with `attempt to add/subtract with overflow`, immediately test two boundary assertions: `0` and `T::MAX`. Never rely on debug vs release wrap differences — pick `checked_*`, `saturating_*`, or `wrapping_*` explicitly.

---

### 6. Build-It-Yourself Mini-Project Lab

**Starter Blueprint:** Your editor starts with `let n = 250u8;` computing `wrapping_add(10)`, `checked_add(10)`, and `saturating_add(10)` (printing `4 None 255`).

- **Level 1 · Core:** Test underflow near zero with `let low = 3u8;`: compute `wrapping_sub(5)`, `checked_sub(5)`, and `saturating_sub(5)` and verify your predictions!
- **Level 2 · Edge-Case Armor:** Compute `header + payload + checksum` inside a `{ ... }` block using chained `checked_add` so `250 + 4 + 2` cleanly returns `None` instead of panicking.
- **Level 3 · Senior Engineer Upgrade:** Add a `flags: u8` byte (`URGENT = 1 << 0`, `TRUNCATED = 1 << 2`). Set `TRUNCATED` via bitwise OR (`flags | (1 << 2)`) whenever `size.is_none()`, and display it in 8-bit binary with `{flags:08b}`.

**Repair exercise**

Repair the misspelled checked-addition method name so `size` reports overflow as an `Option<u8>`.

```rust
fn main() {
    let n = 250u8;
    let ring = n.wrapping_add(10);
    let size = n.check_add(10);
    let meter = n.saturating_add(10);
    println!("{ring} {size:?} {meter}");
}
```

**Expected stdout**

```text
4 None 255
```
"""

    return {
        "id": "rs-02-syntax-expressions",
        "order": 22,
        "language": "rust",
        "module": 2,
        "phase": 0,
        "phase_title": "Phase 0 · Complete Syntax Bootcamp",
        "day": 1,
        "sprint_minutes": 30,
        "title": "M2 · Expressions, blocks and overflow policies",
        "summary": "Compute a packet size and decide how the program should behave when a counter runs out of bits.",
        "body_md": body_md,
        "builtins": [
            {"name": "block", "signature": "{ let x = 2; x }", "summary": "Evaluate statements in a scope and yield the tail expression."},
            {"name": "unit", "signature": "()", "summary": "Zero-sized empty result produced by statements and void functions."},
            {"name": "remainder", "signature": "-7 % 2", "summary": "Compute division remainder keeping the dividend's sign."},
            {"name": "checked_add", "signature": "n.checked_add(10)", "summary": "Return Some(sum) or None on overflow without panicking."},
            {"name": "wrapping_add", "signature": "n.wrapping_add(10)", "summary": "Wrap modulo 2^N identically in debug and release builds."},
            {"name": "saturating_add", "signature": "n.saturating_add(10)", "summary": "Clamp arithmetic at the type's minimum or maximum bound."},
            {"name": "overflowing_add", "signature": "n.overflowing_add(10)", "summary": "Return a tuple (wrapped_value, did_overflow) for carry logic."},
        ],
        "starter": starter,
        "quiz": [
            {
                "id": "rs-m02-q1",
                "kind": "concept",
                "question": "What value does the block expression `{ let a = 3; a * 4 }` evaluate to?",
                "code": "",
                "options": ["()", "12", "3", "4"],
                "answer": 1,
                "explanation": "Because `a * 4` has no trailing semicolon, it is the tail expression of the block and produces `12`.",
            },
            {
                "id": "rs-m02-q2",
                "kind": "concept",
                "question": "What value does an assignment expression like `n += 1` evaluate to in Rust?",
                "code": "",
                "options": ["()", "The old value of n", "The new value of n", "true"],
                "answer": 0,
                "explanation": "Assignment mutates storage in place and always evaluates to the unit value `()`, preventing accidental chained-assignment bugs.",
            },
            {
                "id": "rs-m02-q3",
                "kind": "concept",
                "question": "What is the result of `-9 / 2` with `i32` operands?",
                "code": "",
                "options": ["-5", "-4.5", "4", "-4"],
                "answer": 3,
                "explanation": "Rust integer division always truncates toward zero, so `-4.5` truncates to `-4`.",
            },
            {
                "id": "rs-m02-q4",
                "kind": "concept",
                "question": "What does `255u8.checked_add(1)` return?",
                "code": "",
                "options": ["Some(0)", "255", "None", "A runtime panic"],
                "answer": 2,
                "explanation": "`256` does not fit in `u8`, so `checked_add` signals overflow safely by returning `None` instead of panicking or wrapping.",
            },
            {
                "id": "rs-m02-q5",
                "kind": "concept",
                "question": "Which operator short-circuits and skips evaluating its right-hand side when the left-hand side is `true`?",
                "code": "",
                "options": ["&&", "||", "&", "^"],
                "answer": 1,
                "explanation": "Logical OR (`||`) already knows the whole condition is `true` as soon as the left side is `true`, so it skips evaluating the right side.",
            },
        ],
        "syntax_drill": {
            "prompt": "Repair the method name so size reports overflow as an Option.",
            "broken_code": broken,
            "expected_stdout": "4 None 255",
        },
    }
