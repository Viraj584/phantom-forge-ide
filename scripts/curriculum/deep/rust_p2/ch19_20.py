"""Deep Rust Chapters 19-20: Macros/Metaprogramming and Unsafe/FFI/Bytecode VM."""

CH19_STARTER = r'''#[derive(Debug, PartialEq)]
struct Point(i32);

macro_rules! points {
    ($($x:expr),+ $(,)?) => {
        [$(Point($x)),+]
    };
}

fn main() {
    let data = points!(2, 5, 9,);
    assert_eq!(data[0], Point(2));
    println!("{data:?}"); // Output: [Point(2), Point(5), Point(9)]
}'''

CH19_BROKEN = r'''#[derive(Debug, PartialEq)]
struct Point(i32);

macro_rules! points {
    ($($x:expr),+) => {
        [$(Point($x)),+]
    };
}

fn main() {
    let data = points!(2, 5, 9,);
    assert_eq!(data[0], Point(2));
    println!("{data:?}");
}'''

CH19_BODY = r'''## Declarative macros and procedural derives

Read a macro as a small grammar. Match tokens, inspect the expansion and decide when a syntax tree transformation deserves a procedural macro.

### 1. The Big Picture & Mental Model (From Zero)

Normal Rust functions transform **values at runtime**. **Macros** transform **source-code LEGO bricks at compile time** — *before* type checking or borrow checking even run! Why do we need macros alongside generics? Because generics require fixed argument counts and cannot inspect struct fields (`#[derive(Debug)]`) or accept variadic calls like `vec![1, 2, 3]` and `println!("{x} {y:?}")`.

Unlike C's `#define` text pasting (where `SQUARE(1 + 2)` expands to `1 + 2 * 1 + 2 = 5`!), Rust macros work on structured **Token Trees (`tt`)** and enforce **hygiene**:

- **Token Trees (`tt`):** Rust's lexer groups balanced `(...)`, `[...]`, `{...}` into nested trees. Capturing `$e:expr` keeps operator precedence intact atomically.
- **Declarative Macros (`macro_rules!`):** Compile-time pattern matching on syntax tokens (`$i:ident`, `$t:ty`, `$e:expr`, `$($x:expr),* $(,)?`).
- **Mixed-Site Hygiene:** Imagine two chefs each labeling a bowl `tmp`. Local variables created *inside* a `macro_rules!` expansion carry an invisible **syntax-context tag** (`tmp#macro`), so they NEVER collide with or shadow the caller's `tmp#caller`! Caller-supplied `$name:ident`s keep the caller's context.
- **Procedural Macros (`#[proc_macro_derive]`, `#[proc_macro_attribute]`, `#[proc_macro]`):** Full Rust functions compiled inside a `proc-macro = true` crate that transform a `TokenStream` into generated Rust items (powering `#[derive(Debug, Clone, PartialEq)]` and `serde`).

### 2. Under the Hood: Memory Layout, Dispatch & Runtime Mechanics

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Macros are a robot LEGO builder that rearranges syntax blocks *before* the safety inspector (type & borrow checker) walks in — and every bowl the robot labels `tmp` wears an invisible robot badge so it never gets mixed up with your own bowl named `tmp`. When a recursive macro peels off commands one bite at a time, you always put the "I'm done!" stop-rule at the very top so it never loops forever.
>
> - **LEGO rearrangement before inspection** → **Compilation Pipeline (`TokenTrees → Macro Expansion → Type/Borrow Check`)**: Macros transform structured token trees prior to type checking, and the expanded Rust code is still 100% verified by the borrow checker.
> - **Invisible chef badges + measuring once** → **Mixed-Site Hygiene (`tmp#macro` vs `tmp#caller`)**: Binding `let tmp = $e; tmp + tmp` evaluates side-effecting expressions (`it.next().unwrap()`) strictly once without ever colliding with a caller's `tmp`.
> - **Stop-rule first, catch-all last** → **Recursive TT-Muncher Arm Ordering**: Matching `@acc` base and recursive arms *before* `($($tokens:tt)*)` peels one command per step cleanly without hitting the recursion limit.

Let's inspect where macro expansion fits in `rustc`, how hygiene isolates local names, and how recursive TT-munchers peel tokens.

#### Diagram 1: Compilation Pipeline, Hygiene & TT-Muncher Expansion

```text
COMPILATION PIPELINE:
  .rs Source -> [Lexer: TokenTrees] -> [MACRO EXPANSION] -> [Hygiene] -> [Type/Borrow Check] -> [LLVM]
                                       (NO types yet!)                   (Expanded code fully checked!)

MIXED-SITE HYGIENE (`twice!(it.next().unwrap())`):
  let tmp#caller = 10;
  let n = { let tmp#macro = it.next().unwrap(); tmp#macro + tmp#macro };
  -> `tmp#caller` stays 10! `it.next()` runs ONCE!

TT-MUNCHER TRACE (`calc!(add 2; add 5;)` -> `@acc` arms FIRST, catch-all LAST!):
  calc!(add 2; add 5;)          -> calc!(@acc 0; add 2; add 5;)
  calc!(@acc 0; add 2; add 5;)  -> calc!(@acc (0 + 2); add 5;)
  calc!(@acc (0 + 2); add 5;)   -> calc!(@acc ((0 + 2) + 5);)
  calc!(@acc ((0 + 2) + 5);)    -> ((0 + 2) + 5)  --> LLVM folds to constant `7`!
```

#### Line-by-Line Hand-Trace Table (Single-Eval `twice!` vs. Naive `$e + $e` Bug)

| Step | Iterator `it = [3, 4]` | Safe (`let tmp = $e; tmp + tmp`) | Buggy (`$e + $e`) |
|---|---|---|---|
| 1 | Cursor at `3` | Evaluates `it.next().unwrap()` once → `3` | Evaluates 1st `$e` → `3` |
| 2 | Compute sum | `tmp#macro + tmp#macro` = `6` (`4` untouched!) | Evaluates 2nd `$e` → `4` → `7` (steals item!) |
| 3 | Caller's `tmp` | `tmp#caller == 10` (isolated by hygiene) | Side effect ran **TWICE** silently! |

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Fragments, Variadic `map!`, & Boilerplate Unit Generation

Notice `$(,)?` for ergonomic trailing commas, fully-qualified `::std::...` paths (or `$crate::` in libraries) so caller imports cannot shadow types, and `#[derive(...)]` generating standard trait impls alongside a declarative macro.

```rust
macro_rules! map {
    ($($k:expr => $v:expr),* $(,)?) => {{
        let mut m = ::std::collections::HashMap::new();
        $( m.insert($k, $v); )*
        m
    }};
}

macro_rules! define_unit {
    ($($name:ident => $suffix:literal),+ $(,)?) => {
        $(
            #[derive(Debug, Clone, Copy, PartialEq, Eq)]
            struct $name(u32);
            impl ::std::fmt::Display for $name {
                fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
                    write!(f, "{}{}", self.0, $suffix)
                }
            }
        )+
    };
}

define_unit!(Millis => "ms", Kilobytes => "KB");

fn main() {
    let ports = map! { "http" => 80u16, "https" => 443, };
    println!("https={} lat={} mem={}", ports["https"], Millis(12), Kilobytes(64)); // Output: https=443 lat=12ms mem=64KB
}
```

**Try This Experiment:** Call `let empty: std::collections::HashMap<&str, u16> = map! {};` — `*` matches zero items, while `+` requires at least one!

#### Walkthrough 2 (Subtle Twist): Mixed-Site Hygiene & Single-Evaluation Discipline

Whenever a macro references `$e:expr` more than once, bind it into a hygienic `let tmp = $e;` inside `{{ ... }}` so side effects run strictly once without colliding with any caller variable named `tmp`!

```rust
macro_rules! twice {
    ($e:expr) => {{
        let tmp = $e; // Hygienic: cannot shadow or mutate caller's `tmp`!
        tmp + tmp
    }};
}

fn main() {
    let tmp = 10;
    let mut iter = [3, 99].into_iter();
    let doubled = twice!(iter.next().unwrap());
    let next_remaining = iter.next().unwrap();
    println!("caller_tmp={tmp} doubled={doubled} remaining={next_remaining}"); // Output: caller_tmp=10 doubled=6 remaining=99
}
```

**Try This Experiment:** Temporarily change `twice!` to `$e + $e` and watch `doubled` become `102` while `iter.next().unwrap()` panics on an empty iterator!

#### Walkthrough 3 (Production): Recursive TT-Muncher DSL (`calc!`) — Arm Ordering Matters!

**Critical macro rule:** `macro_rules!` tests arms **top-to-bottom** and takes the FIRST match! Put specific `@acc` base and recursive arms **BEFORE** any catch-all `($($tokens:tt)*)` arm — otherwise the catch-all matches `@acc ...` too and hits the recursion limit!

```rust
macro_rules! calc {
    // 1. Base case FIRST: no remaining tokens -> emit accumulator
    (@acc $acc:expr;) => { $acc };
    // 2. Specific recursive arms next: peel one verb + expr, forward $($tail:tt)*
    (@acc $acc:expr; add $n:expr; $($tail:tt)*) => {
        calc!(@acc ($acc + $n); $($tail)*)
    };
    (@acc $acc:expr; sub $n:expr; $($tail:tt)*) => {
        calc!(@acc ($acc - $n); $($tail)*)
    };
    (@acc $acc:expr; mul $n:expr; $($tail:tt)*) => {
        calc!(@acc ($acc * $n); $($tail)*)
    };
    // 3. Catch-all public entry point LAST!
    ($($tokens:tt)*) => {
        calc!(@acc 0i32; $($tokens)*)
    };
}

fn main() {
    let result = calc!(
        add 10;
        sub 3;
        mul 4;
        add 2;
    );
    println!("result={result}"); // Output: result=30
}
```

*(When you must inspect arbitrary struct fields or preserve generic `where` clauses — like `serde`'s `#[derive(Serialize)]` — step up to a **`#[proc_macro_derive(Name)]`** function in a `proc-macro = true` crate, which parses the struct's `TokenStream` and appends generated `impl` items beside it!)*

**Try This Experiment:** Move the `($($tokens:tt)*)` arm to the top of `calc!` and observe the exact `recursion limit reached` error!

### 4. Side-by-Side Comparisons & Famous Traps

| Mechanism | Input | Output | Hygiene | Best When... |
|---|---|---|---|---|
| Generic `fn<T>` | Typed values | Typed value | Lexical scope | Logic varies only by types — **always try generics first!** |
| `macro_rules!` | Token patterns | Expanded AST | Mixed-site | Variadic args, repetitive `impl`s, tiny embedded DSLs. |
| `#[proc_macro_derive]` | Struct/enum tokens | **Appended** `impl`s | Call-site | Inspecting struct fields (`Debug`, `Serialize`). |
| `#[proc_macro_attribute]` | Attr + item | **Replaces** item | Call-site | Transforming functions (`#[test]`, `#[tokio::main]`). |
| Function-like `#[proc_macro]` | Arbitrary tokens | Arbitrary tokens | Call-site | Complex compile-time DSLs (SQL checks, templates). |

> **Famous Trap + Official Fix**
>
> **The Trap:** Declaring a hardcoded local variable inside `macro_rules!` and trying to read it from the caller (blocked by hygiene!), OR omitting `$(,)?` on comma lists:
>
> ```text
> macro_rules! make_x { () => { let secret = 42; }; }
> fn main() {
>     make_x!();
>     println!("{secret}"); // COMPILE ERROR: cannot find value `secret` in this scope!
> }
> ```
>
> **Why it happens:** Mixed-site hygiene isolates macro-introduced names from the caller's lexical namespace.
>
> **Official Fix:** Capture the caller's desired identifier as `$name:ident` (`make_var!(secret, 42);`) so it inherits the caller's syntax context, and always end comma lists with `$(,)?`.

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Instead of writing boring boilerplate by hand (or comparing fragile text strings that silently ignore typos), feed one clean list of states, events, and arrows into a stamp that prints real Rust enums — so any misspelled state name gets red-flagged before the program ever runs!
>
> - **Simple Rule** → **Engineering Invariant**: Expand uniform `states`, `events`, and `transitions` lists in linear `O(n)` compile time using `$()*` with optional trailing commas `$(,)?`, emitting `Copy` enums and an exhaustive `step(self, Event) -> Option<State>` table that returns `None` on unlisted edges.
> - **What Breaks First** → **Real Failure Mode**: Omitting `$(,)?` breaks ergonomic trailing-comma invocations, quadratic TT-munching slows compile times, and string-based state tables let misspelled transition names slip into production unnoticed.

**Systems Problem:** Design a declarative **`state_machine!`** macro generating `State`, `Event`, and an exhaustive zero-overhead `step(self, Event) -> Option<State>` table with compile-time typo detection.

1. **Contract & Invariant:** Generates `Copy + Debug + PartialEq + Eq` enums and returns `None` for unlisted transitions. Any typo in a transition state/event name is caught at compile time by `rustc`.
2. **Edge-Case Interrogation:** Support optional trailing commas `$(,)?` on every list; avoid quadratic TT-munching because all lists are uniform (`$()*` expands in `O(n)` compile time!).
3. **Plan & Hand-Trace:** Match `states: [...]`, `events: [...]`, `transitions: [From + Ev => To, ...]`, and emit both enums + `match (self, event)`.

| Step | Macro Section | Generated Item | Checked By `rustc` |
|---|---|---|---|
| 1 | `states: [Idle, Running, Done]` | `enum State { Idle, Running, Done }` | Unique variant names |
| 2 | `events: [Start, Finish]` | `enum Event { Start, Finish }` | Unique variant names |
| 3 | `Idle + Start => Running` | `(State::Idle, Event::Start) => Some(State::Running)` | Typos fail immediately! |

4. **Annotated Clean Runnable Rust Code:**

```rust
macro_rules! state_machine {
    (
        states: [$($state:ident),+ $(,)?],
        events: [$($event:ident),+ $(,)?],
        transitions: [ $($from:ident + $ev:ident => $to:ident),* $(,)? ]
    ) => {
        #[derive(Debug, Clone, Copy, PartialEq, Eq)]
        enum State { $($state),+ }

        #[derive(Debug, Clone, Copy, PartialEq, Eq)]
        enum Event { $($event),+ }

        impl State {
            fn step(self, event: Event) -> Option<State> {
                match (self, event) {
                    $((State::$from, Event::$ev) => Some(State::$to),)*
                    _ => None,
                }
            }
        }
    };
}

state_machine! {
    states: [Idle, Running, Paused, Done],
    events: [Start, Pause, Resume, Finish],
    transitions: [
        Idle    + Start  => Running,
        Running + Pause  => Paused,
        Paused  + Resume => Running,
        Running + Finish => Done,
    ]
}

fn main() {
    let s1 = State::Idle.step(Event::Start).unwrap();
    let illegal = State::Idle.step(Event::Finish);
    let s2 = s1.step(Event::Pause).unwrap().step(Event::Resume).unwrap().step(Event::Finish).unwrap();
    println!("illegal={illegal:?} final={s2:?}"); // Output: illegal=None final=Done
}
```

5. **Scientific Debugging Habit:** Always test macros with 1-item edge cases first, parenthesize every emitted `$expr` (`($acc + $n)`) to prevent precedence leaks, and inspect generated tokens with `stringify!(...)` or `cargo expand`.

### 6. Build-It-Yourself Mini-Project Lab

Build a **Declarative Macro Toolkit** from the editor's Starter Blueprint:

- **Starter Blueprint:** Derives `Debug`/`PartialEq` on `Point(i32)` and expands `points!(2, 5, 9,)` into `[Point(2), Point(5), Point(9)]`.
- **Level 1 · Core:** Add an empty arm `() => { [] as [Point; 0] };` and write a `set!{ "a", "b", "a", }` macro returning a `HashSet`.
- **Level 2 · Edge-Case Armor:** Write `assert_between!($val:expr, $lo:expr, $hi:expr)` evaluating `$val` strictly ONCE and printing `stringify!($val)` on panic.
- **Level 3 · Senior Engineer Upgrade:** Build a recursive TT-muncher `pipe!(val => f1 => f2)` (base case FIRST!) turning `pipe!(3 => |x| x + 1 => |x| x * 10)` into `40`.

**Repair exercise**

Add the optional trailing comma matcher `$(,)?` to `points!` so `points!(2, 5, 9,)` compiles cleanly while still rejecting empty lists.

```rust
#[derive(Debug, PartialEq)]
struct Point(i32);

macro_rules! points {
    ($($x:expr),+) => {
        [$(Point($x)),+]
    };
}

fn main() {
    let data = points!(2, 5, 9,);
    assert_eq!(data[0], Point(2));
    println!("{data:?}");
}
```

**Expected stdout**

```text
[Point(2), Point(5), Point(9)]
```'''

CH20_STARTER = r'''fn run_vm(code: &[u8]) -> Result<u8, &'static str> {
    let mut input = code.iter().copied();
    let mut stack = Vec::<u8>::new();
    while let Some(op) = input.next() {
        match op {
            1 => stack.push(input.next().ok_or("truncated")?),
            2 => {
                let b = stack.pop().ok_or("underflow")?;
                let a = stack.pop().ok_or("underflow")?;
                stack.push(a.checked_add(b).ok_or("overflow")?);
            }
            _ => return Err("opcode"),
        }
    }
    match stack.as_slice() {
        [value] => Ok(*value),
        _ => Err("depth"),
    }
}

fn main() {
    assert_eq!(run_vm(&[2]), Err("underflow"));
    assert_eq!(run_vm(&[1]), Err("truncated"));
    assert_eq!(run_vm(&[1, 255, 1, 1, 2]), Err("overflow"));
    assert_eq!(run_vm(&[9]), Err("opcode"));
    assert_eq!(run_vm(&[]), Err("depth"));
    println!("{:?}", run_vm(&[1, 7, 1, 5, 2])); // Output: Ok(12)
}'''

CH20_BROKEN = r'''fn run_vm(code: &[u8]) -> Result<u8, &'static str> {
    let mut input = code.iter().copied();
    let mut stack = Vec::<u8>::new();
    while let Some(op) = input.next() {
        match op {
            1 => stack.push(input.next().ok_or("truncated")?),
            2 => {
                let b = stack.pop().ok_or("underflow")?;
                let a = stack.pop().ok_or("underflow")?;
                stack.push(a.checked_add(b));
            }
            _ => return Err("opcode"),
        }
    }
    match stack.as_slice() {
        [value] => Ok(*value),
        _ => Err("depth"),
    }
}

fn main() {
    assert_eq!(run_vm(&[2]), Err("underflow"));
    assert_eq!(run_vm(&[1]), Err("truncated"));
    assert_eq!(run_vm(&[1, 255, 1, 1, 2]), Err("overflow"));
    assert_eq!(run_vm(&[9]), Err("opcode"));
    assert_eq!(run_vm(&[]), Err("depth"));
    println!("{:?}", run_vm(&[1, 7, 1, 5, 2]));
}'''

CH20_BODY = r'''## Unsafe boundaries, C interfaces and a safe bytecode VM

Write down the obligations behind a raw read and a foreign call. Then build a stack machine that treats every byte as untrusted and reports invalid programs safely.

### 1. The Big Picture & Mental Model (From Zero)

Biggest Rust myth: *"An `unsafe` block turns off the borrow checker."* **False!** Inside `unsafe { ... }`, the borrow checker, type checker, and lifetimes remain 100% enforced!

Think of `unsafe` as an **airplane cockpit manual override with a signed Safety Logbook**. Because static analysis cannot prove OS syscalls, C libraries, or raw pointer arithmetic, Rust isolates **exactly FIVE operations** behind `unsafe`:
1. **Dereference a raw pointer** (`*const T` / `*mut T`). *(Creating raw pointers is safe; dereferencing requires `unsafe`!)*
2. **Call an `unsafe fn` or foreign `extern` function** (C FFI).
3. **Access or modify a `static mut`** global.
4. **Read a `union` field** (active variant isn't tracked).
5. **Implement an `unsafe trait`** (`unsafe impl Send`/`Sync`).

Every `unsafe` block requires a **`// SAFETY:` invariant proof** guaranteeing NO safe caller can ever trigger Undefined Behavior (dangling pointer, misalignment, uninitialized read, data race, or aliasing violation). That is how `std` builds `Vec`, `Mutex`, and `split_at_mut`: tiny audited `unsafe` primitives behind 100% safe doors — and in our capstone **Bytecode VM**, we apply the ultimate Principal Engineer rule: *write zero `unsafe` where safe slices and checked math already compile to optimal machine code!*

### 2. Under the Hood: Memory Layout, Dispatch & Runtime Mechanics

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Rust normally rearranges boxes inside a suitcase (`#[repr(Rust)]`) to pack them tightly into 8 bytes, whereas talking to C requires `#[repr(C)]` so every box sits at the exact slot C expects (12 bytes with padding). Meanwhile, our stack VM reads untrusted bytes like a cautious card dealer: it checks every card, rejects missing numbers or overflowing sums, and expects strictly one winning card left on the table at the end.
>
> - **Tight packing vs C's strict slot map** → **`#[repr(Rust)]` (8B) vs `#[repr(C)]` (12B)**: Default Rust reorders fields to save RAM; crossing C FFI requires `#[repr(C)]` so field byte offsets match C's ABI.
> - **Cautious dealer checking every byte** → **Checked Stack Bytecode VM (`PUSH`, `ADD`)**: Every untrusted byte stream goes through `ok_or("truncated")?`, `ok_or("underflow")?`, and `checked_add(b).ok_or("overflow")?` with zero `unsafe`.
> - **Strictly one card left at the finish** → **Slice Pattern (`match stack.as_slice() { [value] => Ok(*value), _ => Err("depth") }`)**: Guarantees neither an empty stack nor leftover unconsumed values slip through silently.

Let's inspect raw pointer bounds, `#[repr(C)]` struct padding for FFI, and our stack bytecode VM.

#### Diagram 1: `#[repr(C)]` vs. `#[repr(Rust)]` Layout & Stack Bytecode VM

```text
STRUCT LAYOUT (`struct Packet { tag: u8, id: u32, flags: u8 }`):
  #[repr(C)]    (12B — C declaration order): [ tag | 3B pad | id (4B) | flags | 3B pad ]
  #[repr(Rust)] ( 8B — reordered for RAM!):  [ id (4B)      | tag     | flags | 2B pad ]
  Passing #[repr(Rust)] to C reads garbage at wrong byte offsets!

SAFE BYTECODE VM TRACE (`[1, 7, 1, 5, 2]` — Opcode 1=PUSH imm, Opcode 2=ADD):
  pc=0 (1, 7) -> PUSH 7   --> stack = [ 7 ]
  pc=2 (1, 5) -> PUSH 5   --> stack = [ 7, 5 ]
  pc=4 (2)    -> ADD      --> pop b=5, pop a=7, 7+5=12 --> stack = [ 12 ]
  End of stream: stack matches [value] -> Ok(12)!
```

#### Line-by-Line Hand-Trace Table (Untrusted Bytecode Edge Cases)

| Step | Input Bytes | Cursor / Check | Result | Why |
|---|---|---|---|---|
| 1 | `[1, 7, 1, 5, 2]` | `PUSH 7`, `PUSH 5`, `ADD` | `Ok(12)` | Final stack has exactly 1 value. |
| 2 | `[1]` | `PUSH`, next byte is `None` | `Err("truncated")` | Missing immediate byte caught safely. |
| 3 | `[2]` | `ADD`, `stack.pop()` is `None` | `Err("underflow")` | Empty stack never panics. |
| 4 | `[1, 255, 1, 1, 2]` | `255u8.checked_add(1)` is `None` | `Err("overflow")` | Identical in debug & release builds! |
| 5 | `[1, 7, 1, 5]` | End of stream, stack len = 2 | `Err("depth")` | Slice pattern `[value]` rejects leftovers. |

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Sound Safe Wrapper (`split_at_mut_custom`)

`split_at_mut` needs `unsafe` only because the borrow checker cannot prove `[0..mid)` and `[mid..len)` are disjoint. Enforcing `assert!(mid <= len)` first makes the safe wrapper 100% sound for every possible caller!

```rust
use std::slice;

fn split_at_mut_custom<T>(values: &mut [T], mid: usize) -> (&mut [T], &mut [T]) {
    let len = values.len();
    assert!(mid <= len, "split index {mid} out of bounds for len {len}");
    let ptr = values.as_mut_ptr();
    // SAFETY: `ptr` is valid & aligned for `len` initialized `T`s; `mid <= len` makes
    // `[0..mid)` and `[mid..len)` strictly in-bounds and disjoint; lifetimes tie to `values`.
    unsafe {
        (
            slice::from_raw_parts_mut(ptr, mid),
            slice::from_raw_parts_mut(ptr.add(mid), len - mid),
        )
    }
}

fn main() {
    let mut nums = [10, 20, 30, 40];
    let (left, right) = split_at_mut_custom(&mut nums, 2);
    left[0] += 1;
    right[1] += 2;
    println!("{left:?} | {right:?}"); // Output: [11, 20] | [30, 42]
}
```

**Try This Experiment:** Why is `split_at_mut_custom(&mut nums, 0)` sound? Because `nums.as_mut_ptr()` is guaranteed non-null and aligned (whereas passing a null pointer with `len == 0` to `from_raw_parts_mut` IS Undefined Behavior!).

#### Walkthrough 2 (Subtle Twist): `#[repr(C)]` Offsets & `extern "C"` ABI Agreement

FFI needs BOTH `#[repr(C)]` (field layout) AND `extern "C"` (calling convention) — and never unwind a Rust `panic!` across an `extern "C"` boundary!

```rust
use std::mem::{align_of, offset_of, size_of};

#[repr(C)]
struct CPair { tag: u8, value: u32 }

#[repr(C)]
struct Pair { x: u32, y: u32 }

extern "C" fn c_max(p: Pair) -> u32 { p.x.max(p.y) }

fn main() {
    let fn_ptr: extern "C" fn(Pair) -> u32 = c_max;
    println!(
        "size={} align={} value_off={} max={}",
        size_of::<CPair>(),
        align_of::<CPair>(),
        offset_of!(CPair, value),
        fn_ptr(Pair { x: 4, y: 19 })
    ); // Output: size=8 align=4 value_off=4 max=19
}
```

**Try This Experiment:** Add `flag: u8` after `value: u32` in `CPair` and watch `size_of::<CPair>()` jump from `8` to `12` due to trailing alignment padding!

#### Walkthrough 3 (Production): Defensive Bytecode Decoder (Opcode vs. Immediate Data)

A byte's role depends strictly on the cursor position: `2` right after `1` is data (`Push(2)`), whereas `2` at an instruction boundary is `Add`!

```rust
#[derive(Debug, PartialEq)]
enum Instr { Push(u8), Add, Sub }

fn decode_all(code: &[u8]) -> Result<Vec<Instr>, &'static str> {
    let mut it = code.iter().copied();
    let mut program = Vec::new();
    while let Some(byte) = it.next() {
        match byte {
            1 => program.push(Instr::Push(it.next().ok_or("truncated_push")?)),
            2 => program.push(Instr::Add),
            3 => program.push(Instr::Sub),
            _ => return Err("unknown_opcode"),
        }
    }
    Ok(program)
}

fn main() {
    let decoded = decode_all(&[1, 2, 1, 5, 2]).unwrap();
    assert_eq!(decode_all(&[1]), Err("truncated_push"));
    println!("{decoded:?}"); // Output: [Push(2), Push(5), Add]
}
```

**Try This Experiment:** Decode `&[1, 99, 3]` and trace why `99` succeeds as `Push(99)` instead of triggering `"unknown_opcode"`.

### 4. Side-by-Side Comparisons & Famous Traps

| Pointer / Repr | Null OK? | Aliasing / Layout | Deref `unsafe`? | Primary Role |
|---|---|---|---|---|
| `&T` / `&mut T` | **Never** | Checked statically | No | 99% of Rust code. |
| `*const T` / `*mut T` | Yes | Programmer's burden | **Yes** | C FFI, custom allocators/slices. |
| `NonNull<T>` | **Never** | Covariant, niche-opt | **Yes** | Internals of `Vec`, `Box`. |
| `#[repr(Rust)]` | N/A | Compiler reorders fields | N/A | Default: minimum RAM footprint. |
| `#[repr(C)]` | N/A | C field order & padding | N/A | FFI structs shared with C/OS. |
| `#[repr(transparent)]` | N/A | Matches its 1 non-ZST field | N/A | Zero-cost FFI newtypes (`Fd(i32)`). |

> **Famous Trap + Official Fix**
>
> **The Trap:** Checking only `!ptr.is_null()` before calling `slice::from_raw_parts(ptr, len)` inside a safe `fn`:
>
> ```text
> pub fn bad_from_c<'a>(ptr: *const u32, len: usize) -> &'a [u32] {
>     if ptr.is_null() { return &[]; }
>     // UNSOUND! ptr could be misaligned, dangling, uninit, > isize::MAX, OR `'a` unbounded!
>     unsafe { std::slice::from_raw_parts(ptr, len) }
> }
> ```
>
> **Why it happens:** Safe callers could pass `1usize as *const u32` (non-null, misaligned!) and trigger instant UB.
>
> **Official Fix:** Any function accepting arbitrary raw pointers MUST itself be marked `unsafe fn` with a `# Safety` contract documenting alignment, bounds, initialization, and lifetime obligations.

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** When running a stranger's toy robot program, give it a fixed pile of gas tokens (`fuel`) and a ceiling on how tall its block tower (`max_stack`) can grow, check every jump target stays inside the script, and remember that on a stack the *second* number sits on top so subtraction pops `rhs` before `lhs`!
>
> - **Simple Rule** → **Engineering Invariant**: Decrement `fuel` on every instruction, enforce `stack.len() < max_stack` before pushes, bounds-check immediates and `JNZ` targets (`target < code.len()`), pop `rhs` then `lhs` for `SUB`, and use `checked_add`/`checked_sub` with zero `unsafe`.
> - **What Breaks First** → **Real Failure Mode**: Without `fuel`, hostile bytecode `[1, 1, 5, 0]` (`PUSH 1; JNZ 0`) loops forever; without `max_stack` or `target < code.len()`, untrusted bytes exhaust RAM or panic out of bounds; popping `lhs` first reverses subtraction (`rhs - lhs`).

**Systems Problem:** Build a **Fuel-Metered, Sandboxed Bytecode VM** supporting `PUSH`, `ADD`, `SUB`, `DUP`, and backward `JNZ` loops — guaranteeing bounded time, bounded stack RAM, and ZERO `unsafe` even on malicious infinite-loop bytecode!

1. **Contract & Invariant:** `execute_sandboxed(code, fuel, max_stack) -> Result<u32, VmError>` always halts within `fuel` steps, never exceeds `max_stack`, checks jump targets `< code.len()`, and catches every arithmetic/stack fault.
2. **Edge-Case Interrogation:** Hostile infinite loops `[1, 1, 5, 0]` (`PUSH 1; JNZ 0`) halt via `fuel == 0 -> OutOfFuel`; `SUB` pops `rhs` FIRST then `lhs` (`lhs - rhs`!); out-of-bounds `JNZ` target returns `BadJump`.
3. **Plan & Hand-Trace:** Trace countdown `[1, 3, 1, 1, 3, 4, 5, 2]` (push 3; loop: push 1, sub, dup, `JNZ 2`):

| Step | `pc` | Instruction | Stack After | Fuel |
|---|---|---|---|---|
| 1 | `0` | `PUSH 3` | `[3]` | `49` |
| 2 | `2..5` | `PUSH 1`, `SUB`, `DUP` | `[2, 2]` | `46` |
| 3 | `6` | `JNZ 2` (pops `2 != 0`) | `[2]` → jumps to `pc=2` | `45` |
| 4 | `...` | Repeats `2 -> 1 -> 0`; `JNZ` pops `0` | `[0]` → halts `Ok(0)`! | `37` |

4. **Annotated Clean Runnable Rust Code:**

```rust
#[derive(Debug, PartialEq)]
enum VmError {
    OutOfFuel, StackOverflow, StackUnderflow, Truncated,
    MathOverflow, BadJump, BadOpcode(u8), BadFinalDepth(usize),
}

fn execute_sandboxed(code: &[u8], mut fuel: usize, max_stack: usize) -> Result<u32, VmError> {
    let mut pc = 0usize;
    let mut stack: Vec<u32> = Vec::new();
    while pc < code.len() {
        if fuel == 0 { return Err(VmError::OutOfFuel); }
        fuel -= 1;
        let op = code[pc];
        pc += 1;
        match op {
            1 => {
                let imm = *code.get(pc).ok_or(VmError::Truncated)?;
                pc += 1;
                if stack.len() >= max_stack { return Err(VmError::StackOverflow); }
                stack.push(u32::from(imm));
            }
            2 => {
                let rhs = stack.pop().ok_or(VmError::StackUnderflow)?;
                let lhs = stack.pop().ok_or(VmError::StackUnderflow)?;
                stack.push(lhs.checked_add(rhs).ok_or(VmError::MathOverflow)?);
            }
            3 => {
                let rhs = stack.pop().ok_or(VmError::StackUnderflow)?;
                let lhs = stack.pop().ok_or(VmError::StackUnderflow)?;
                stack.push(lhs.checked_sub(rhs).ok_or(VmError::MathOverflow)?);
            }
            4 => {
                let top = *stack.last().ok_or(VmError::StackUnderflow)?;
                if stack.len() >= max_stack { return Err(VmError::StackOverflow); }
                stack.push(top);
            }
            5 => {
                let target = usize::from(*code.get(pc).ok_or(VmError::Truncated)?);
                pc += 1;
                let cond = stack.pop().ok_or(VmError::StackUnderflow)?;
                if cond != 0 {
                    if target >= code.len() { return Err(VmError::BadJump); }
                    pc = target;
                }
            }
            other => return Err(VmError::BadOpcode(other)),
        }
    }
    match stack.as_slice() {
        [result] => Ok(*result),
        slice => Err(VmError::BadFinalDepth(slice.len())),
    }
}

fn main() {
    assert_eq!(execute_sandboxed(&[1, 3, 1, 1, 3, 4, 5, 2], 50, 8), Ok(0));
    assert_eq!(execute_sandboxed(&[1, 1, 5, 0], 10, 8), Err(VmError::OutOfFuel));
    let answer = execute_sandboxed(&[1, 10, 1, 3, 3, 1, 5, 2], 20, 8);
    println!("answer={answer:?}"); // Output: answer=Ok(12)
}
```

5. **Scientific Debugging Habit:** Always validate any `unsafe` Cargo crate under **`cargo miri test`** — Miri interprets MIR while checking pointer provenance, alignment, initialization, and aliasing rules to expose UB that normal tests miss!

### 6. Build-It-Yourself Mini-Project Lab

Build a **Checked Stack Bytecode VM** from the editor's Starter Blueprint:

- **Starter Blueprint:** Executes `PUSH` (`1`) and `ADD` (`2`) over untrusted bytecode with full edge-case tests (`Ok(12)`).
- **Level 1 · Core:** Add `SUB` (`3`, verifying `[1, 10, 1, 3, 3] == Ok(7)` and `[1, 3, 1, 10, 3] == Err("overflow")`) and `MUL` (`4` with `checked_mul`).
- **Level 2 · Edge-Case Armor:** Add `DUP` (`5`), `SWAP` (`6`), and a `const MAX_STACK: usize = 16;` cap returning `Err("stack_limit")`.
- **Level 3 · Senior Engineer Upgrade:** Switch to an indexed `pc` loop with a `fuel` counter and `JNZ` (`7`) so hostile infinite loops `[1, 1, 7, 0]` cleanly return `Err("out_of_fuel")`.

**Repair exercise**

Convert `a.checked_add(b)` (`Option<u8>`) into a `Result` and propagate `"overflow"` with `.ok_or("overflow")?` before pushing onto `stack`.

```rust
fn run_vm(code: &[u8]) -> Result<u8, &'static str> {
    let mut input = code.iter().copied();
    let mut stack = Vec::<u8>::new();
    while let Some(op) = input.next() {
        match op {
            1 => stack.push(input.next().ok_or("truncated")?),
            2 => {
                let b = stack.pop().ok_or("underflow")?;
                let a = stack.pop().ok_or("underflow")?;
                stack.push(a.checked_add(b));
            }
            _ => return Err("opcode"),
        }
    }
    match stack.as_slice() {
        [value] => Ok(*value),
        _ => Err("depth"),
    }
}

fn main() {
    assert_eq!(run_vm(&[2]), Err("underflow"));
    assert_eq!(run_vm(&[1]), Err("truncated"));
    assert_eq!(run_vm(&[1, 255, 1, 1, 2]), Err("overflow"));
    assert_eq!(run_vm(&[9]), Err("opcode"));
    assert_eq!(run_vm(&[]), Err("depth"));
    println!("{:?}", run_vm(&[1, 7, 1, 5, 2]));
}
```

**Expected stdout**

```text
Ok(12)
```'''


def lessons():
    return [
        {
            "id": "rs-19-macros-metaprog",
            "order": 39,
            "language": "rust",
            "module": 19,
            "phase": 4,
            "phase_title": "Phase 4 · Expert Internals, Macros & Unsafe",
            "day": 5,
            "sprint_minutes": 45,
            "title": "M19 · Declarative macros and procedural derives",
            "summary": "Read a macro as a small grammar. Match tokens, inspect the expansion and decide when a syntax tree transformation deserves a procedural macro.",
            "body_md": CH19_BODY,
            "builtins": [
                {"name": "macro_rules!", "signature": "macro_rules! name { ($p:expr) => { ... }; }", "summary": "Declarative pattern-matching macro operating on compile-time token trees."},
                {"name": "Fragment specifiers", "signature": "$i:ident | $t:ty | $e:expr | $l:literal | $x:tt", "summary": "Tell the macro parser which Rust grammar construct to capture atomically."},
                {"name": "Repetition", "signature": "$($x:expr),*  /  $($x:expr),+ $(,)?", "summary": "Match zero-or-more (*) or one-or-more (+) comma-separated items with optional trailing comma."},
                {"name": "Hygiene", "signature": "let tmp = $e; tmp + tmp", "summary": "Mixed-site syntax contexts isolate macro-internal locals from caller variables of the same name."},
                {"name": "TT-muncher", "signature": "(@acc $a:expr; add $n:expr; $($tail:tt)*) => { ... }", "summary": "Recursive token-tree pattern peeling one DSL command at a time until base case."},
                {"name": "$crate", "signature": "$crate::helper::run()", "summary": "Resolve items inside the macro's defining crate regardless of where callers invoke it."},
                {"name": "#[derive(...)]", "signature": "#[derive(Debug, Clone, PartialEq)]", "summary": "Procedural derive macro generating trait implementations alongside a struct or enum."},
            ],
            "starter": CH19_STARTER,
            "quiz": [
                {
                    "id": "rs-m19-q1",
                    "kind": "predict",
                    "question": "What does the `points!` macro starter print to stdout?",
                    "code": CH19_STARTER.replace(" // Output: [Point(2), Point(5), Point(9)]", ""),
                    "options": ["[2, 5, 9]", "Point(16)", "[Point(2), Point(5), Point(9)]", "[Point(9)]"],
                    "answer": 2,
                    "explanation": "Each captured expression expands to Point($x), and #[derive(Debug)] prints the 3-element array as [Point(2), Point(5), Point(9)].",
                },
                {
                    "id": "rs-m19-q2",
                    "kind": "bug",
                    "question": "Why does `points!(2, 5, 9,)` fail to compile in the broken macro?",
                    "code": CH19_BROKEN,
                    "options": [
                        "Without `$(,)?`, the trailing comma expects another expression after it",
                        "Debug cannot format arrays of tuple structs",
                        "Point does not implement Copy",
                        "macro_rules! cannot emit array literals",
                    ],
                    "answer": 0,
                    "explanation": "The separator `,` inside `$($x:expr),+` requires another `$x:expr` after every comma unless an optional trailing comma `$(,)?` is added.",
                },
                {
                    "id": "rs-m19-q3",
                    "kind": "concept",
                    "question": "Why should a macro that uses `$e:expr` twice bind `let tmp = $e;` before computing `tmp + tmp`?",
                    "code": "",
                    "options": [
                        "Because Rust forbids writing `$e` twice in one macro arm",
                        "To ensure side-effecting expressions like `it.next().unwrap()` evaluate strictly ONCE without colliding with any caller variable named `tmp`",
                        "To convert `$e` into a heap allocation",
                        "Because hygiene only works on expressions containing `+`",
                    ],
                    "answer": 1,
                    "explanation": "Repeating `$e + $e` evaluates the caller's expression twice; binding `let tmp = $e;` evaluates once and mixed-site hygiene isolates `tmp`.",
                },
                {
                    "id": "rs-m19-q4",
                    "kind": "concept",
                    "question": "Which fragment specifier captures an entire balanced delimited group like `{ a + b }` or `(1, 2)` as a single unit?",
                    "code": "",
                    "options": ["ident", "literal", "lifetime", "tt"],
                    "answer": 3,
                    "explanation": "A token tree (`tt`) matches either a single token OR an entire balanced delimited group `(...)`, `[...]`, or `{...}`.",
                },
                {
                    "id": "rs-m19-q5",
                    "kind": "concept",
                    "question": "What does a custom `#[proc_macro_derive(MyTrait)]` function return to the compiler?",
                    "code": "",
                    "options": [
                        "Compiled x86 machine code bytes",
                        "A TokenStream of additional Rust items (such as `impl MyTrait for ...`) appended beside the original type",
                        "A runtime vtable pointer",
                        "A replacement that deletes the original struct definition",
                    ],
                    "answer": 1,
                    "explanation": "Derive macros keep the original struct/enum intact and append the returned TokenStream of generated items (unlike attribute macros, which replace the annotated item).",
                },
            ],
            "syntax_drill": {
                "prompt": "Add the optional trailing comma matcher $(,)? to points! so points!(2, 5, 9,) compiles cleanly while still rejecting empty lists.",
                "broken_code": CH19_BROKEN,
                "expected_stdout": "[Point(2), Point(5), Point(9)]",
            },
        },
        {
            "id": "rs-20-unsafe-ffi-vm",
            "order": 40,
            "language": "rust",
            "module": 20,
            "phase": 4,
            "phase_title": "Phase 4 · Expert Internals, Macros & Unsafe",
            "day": 5,
            "sprint_minutes": 45,
            "title": "M20 · Unsafe boundaries, C interfaces and a safe bytecode VM",
            "summary": "Write down the obligations behind a raw read and a foreign call. Then build a stack machine that treats every byte as untrusted and reports invalid programs safely.",
            "body_md": CH20_BODY,
            "builtins": [
                {"name": "unsafe block", "signature": "unsafe { *ptr.add(1) }", "summary": "Opt into Rust's 5 unchecked capabilities while borrow/type checks remain active."},
                {"name": "raw pointers", "signature": "*const T / *mut T / slice.as_ptr()", "summary": "Unchecked addresses; creating them is safe, dereferencing requires proving validity in unsafe."},
                {"name": "from_raw_parts_mut", "signature": "unsafe { slice::from_raw_parts_mut(ptr, len) }", "summary": "Construct a slice from a non-null, aligned, initialized, disjoint allocation."},
                {"name": "#[repr(C)]", "signature": "#[repr(C)] struct Pair { x: u32, y: u32 }", "summary": "Guarantee C-compatible field ordering and alignment padding across FFI boundaries."},
                {"name": "extern \"C\"", "signature": "extern \"C\" fn f(p: Pair) -> u32", "summary": "Select the target platform's C calling convention (never unwind panics across it!)."},
                {"name": "checked_add / checked_sub", "signature": "a.checked_add(b).ok_or(\"overflow\")?", "summary": "Deterministic overflow detection returning Option identical in debug and release builds."},
                {"name": "offset_of!", "signature": "std::mem::offset_of!(CPair, value)", "summary": "Inspect exact byte offset of a struct field to verify C ABI layout guarantees."},
                {"name": "slice pattern", "signature": "match stack.as_slice() { [val] => Ok(*val), _ => Err(\"depth\") }", "summary": "Assert exact final stack length cleanly without unchecked indexing."},
            ],
            "starter": CH20_STARTER,
            "quiz": [
                {
                    "id": "rs-m20-q1",
                    "kind": "predict",
                    "question": "What does the checked bytecode VM starter print to stdout?",
                    "code": CH20_STARTER.replace(" // Output: Ok(12)", ""),
                    "options": ["Ok(2)", "Ok(12)", "Err(\"underflow\")", "Ok(75)"],
                    "answer": 1,
                    "explanation": "The bytecode [1, 7, 1, 5, 2] executes PUSH 7, PUSH 5, ADD -> [12], matching [value] -> Ok(12).",
                },
                {
                    "id": "rs-m20-q2",
                    "kind": "bug",
                    "question": "Why does `stack.push(a.checked_add(b));` fail to compile in the broken VM?",
                    "code": CH20_BROKEN,
                    "options": [
                        "checked_add returns Option<u8>, while stack holds u8 (must convert with .ok_or(\"overflow\")?)",
                        "Vec<u8> cannot grow inside a while loop",
                        "u8 does not support checked_add",
                        "pop() returns a reference instead of u8",
                    ],
                    "answer": 0,
                    "explanation": "checked_add returns Option<u8> so overflow cannot go silently ignored; `.ok_or(\"overflow\")?` turns None into Err(\"overflow\") and extracts the u8.",
                },
                {
                    "id": "rs-m20-q3",
                    "kind": "concept",
                    "question": "Which of the following is FALSE about `unsafe { ... }` blocks in Rust?",
                    "code": "",
                    "options": [
                        "Dereferencing a raw pointer requires an unsafe block",
                        "Calling an unsafe fn requires an unsafe block",
                        "An unsafe block disables the borrow checker and type checker inside it",
                        "Safe wrappers around unsafe code must guarantee no safe caller can trigger Undefined Behavior",
                    ],
                    "answer": 2,
                    "explanation": "unsafe ONLY unlocks 5 specific operations (raw ptr deref, unsafe fn call, static mut, union field read, unsafe impl); borrow checking and type checking remain fully enforced!",
                },
                {
                    "id": "rs-m20-q4",
                    "kind": "concept",
                    "question": "Why is checking ONLY `if !ptr.is_null()` insufficient to make a safe wrapper around `std::slice::from_raw_parts(ptr, len)` sound?",
                    "code": "",
                    "options": [
                        "Non-null pointers can still be misaligned, dangling, uninitialized, alias a &mut, or exceed isize::MAX bytes",
                        "from_raw_parts only accepts null pointers",
                        "Slices cannot be created from raw pointers in Rust",
                        "is_null() triggers Undefined Behavior on aligned pointers",
                    ],
                    "answer": 0,
                    "explanation": "A raw pointer from a caller carries no proof of alignment, allocation bounds, initialization, or lifetime — so accepting raw pointers requires an unsafe fn contract.",
                },
                {
                    "id": "rs-m20-q5",
                    "kind": "concept",
                    "question": "When adding a backward jump opcode (`JNZ`) to a bytecode VM executing untrusted input, what guarantees the VM still terminates?",
                    "code": "",
                    "options": [
                        "Wrapping arithmetic instead of checked arithmetic",
                        "Using #[repr(C)] on the VM struct",
                        "Allocating the stack inside a Box",
                        "Enforcing a strictly decreasing instruction fuel/gas counter that returns Err(OutOfFuel) at zero",
                    ],
                    "answer": 3,
                    "explanation": "Without jumps, advancing pc strictly decreases unread bytes; once backward jumps exist, an explicit instruction fuel budget guarantees bounded termination.",
                },
            ],
            "syntax_drill": {
                "prompt": "Convert a.checked_add(b) (Option<u8>) into a Result and propagate \"overflow\" with .ok_or(\"overflow\")? before pushing onto stack.",
                "broken_code": CH20_BROKEN,
                "expected_stdout": "Ok(12)",
            },
        },
    ]
