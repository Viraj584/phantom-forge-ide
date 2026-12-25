"""Rust 10-Module Complete Curriculum — Ownership, Lifetimes, Enums, Traits, Iterators, Smart Pointers & Systems."""

def lessons():
    return [
        {
            "id": "rust-01-ownership",
            "order": 31,
            "language": "rust",
            "module": 1,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M1 · Ownership, Move Semantics & `Copy` vs `Clone`",
            "summary": "The 3 ownership rules, heap moves vs stack Copy, deterministic Drop, and zero garbage collector.",
            "body_md": """## 1. Mental Model: One Owner, Zero Leaks, Zero Double-Free
In C, two pointers to the same heap block can double-free. In Rust, the **compiler enforces single ownership at compile time**:
```
let s1 = String::from("Phantom");   // s1 owns heap buffer [ptr, len, cap]
let s2 = s1;                        // MOVE! s2 now owns buffer; s1 is INVALID at compile time!
// println!("{s1}");                // <-- COMPILE ERROR: value borrowed after move!
```
- **Stack primitives (`i32`, `bool`, `f64`, `(i32, i32)`)** implement **`Copy`**: `let y = x;` copies bits trivially and `x` remains valid.
- **Heap owners (`String`, `Vec<T>`, `Box<T>`)** **Move** by default; call `.clone()` only when you explicitly want a deep copy.

## 2. Systems Connection
Zero garbage-collector pauses + compile-time prevention of use-after-free and double-free — why Rust powers Linux kernel modules, Firefox, and Phantom Forge IDE's backend!""",
            "builtins": [
                {"name": "String vs &str", "signature": "let s = String::from(\"hi\");", "summary": "Owned growable UTF-8 heap buffer vs borrowed immutable string slice."},
                {"name": "Copy / Clone", "signature": "#[derive(Clone, Debug)]", "summary": "Implicit bitwise copy (stack) vs explicit deep duplication."},
                {"name": "std::mem::drop", "signature": "drop(handle);", "summary": "Explicitly releases ownership and runs destructor early."}
            ],
            "starter": """fn consume(name: String) {
    println!("Consumed owner: {name}");
} // name is dropped here!

fn main() {
    let a = String::from("Phantom Forge");
    let b = a.clone(); // explicit deep copy so `a` stays usable
    consume(a);
    println!("Clone still alive: {b} (len={})", b.len());
}
""",
            "quiz": [
                {
                    "id": "rs-m01-q1", "kind": "bug",
                    "question": "Why does this Rust snippet fail to compile?",
                    "code": "let s1 = String::from(\"hi\");\nlet s2 = s1;\nprintln!(\"{s1}\");",
                    "options": ["Missing `mut`", "Ownership of the heap String moved to `s2`, invalidating `s1` at compile time", "`String` cannot be printed", "Missing semicolon"],
                    "answer": 1,
                    "explanation": "`String` is not `Copy`, so `let s2 = s1` transfers ownership to `s2` to prevent double-free."
                },
                {
                    "id": "rs-m01-q2", "kind": "concept",
                    "question": "Why does `let x = 5; let y = x; println!(\"{x} {y}\");` compile while `String` does not?",
                    "options": ["`i32` implements the `Copy` trait (cheap stack bitwise copy)", "`println!` clones `i32`", "Numbers are garbage-collected", "Stack ints live forever"],
                    "answer": 0,
                    "explanation": "Small fixed-size stack types implement `Copy`, so assignment duplicates bytes instead of moving."
                },
                {
                    "id": "rs-m01-q3", "kind": "concept",
                    "question": "When is heap memory owned by a local `Vec<i32>` freed in Rust?",
                    "options": ["When the GC sweeps", "Deterministically the instant its owning variable goes out of scope (`Drop`)", "Never until process exit", "Only when you call `free()`"],
                    "answer": 1,
                    "explanation": "Rust inserts deterministic `Drop::drop` calls at scope exit — zero GC overhead."
                }
            ]
        },
        {
            "id": "rust-02-borrowing-lifetimes",
            "order": 32,
            "language": "rust",
            "module": 2,
            "day": 1,
            "sprint_minutes": 35,
            "title": "M2 · Borrowing (`&T` / `&mut T`), Slices & Lifetimes (`'a`)",
            "summary": "Aliasing XOR Mutability rule, string/array slices (`&[T]`), NLL, and lifetime annotations.",
            "body_md": """## 1. Mental Model: Aliasing XOR Mutability (The Reader-Writer Lock at Compile Time!)
At any point in time, for a given piece of data, you may have **EITHER**:
```
  (A) Any number of shared read-only borrows:   &T, &T, &T   (multiple readers!)
   OR
  (B) Exactly ONE exclusive mutable borrow:     &mut T       (single writer!)
```
**Why?** This single compile-time rule simultaneously eliminates **iterator invalidation**, **dangling pointers**, AND **data races**!
- **Prefer Slices in Function Signatures:** Accept `&str` instead of `&String`, and `&[T]` instead of `&Vec<T>` — works for both owned and sub-sliced data!
- **Lifetimes (`'a`):** Don't change how long values live — they simply tell the compiler which input borrow the returned reference came from (`fn longest<'a>(x: &'a str, y: &'a str) -> &'a str`).""",
            "builtins": [
                {"name": "&T / &mut T", "signature": "fn boost(hp: &mut i32)", "summary": "Shared immutable reference vs exclusive mutable reference."},
                {"name": "&[T] / &str", "signature": "fn sum(xs: &[i32]) -> i32", "summary": "Fat pointer (ptr + len) slice borrowing any contiguous memory."},
                {"name": "Lifetime 'a", "signature": "fn first<'a>(a: &'a str, b: &'a str) -> &'a str", "summary": "Compile-time proof that returned reference never outlives its source."}
            ],
            "starter": """fn boost(hp: &mut i32, delta: i32) {
    *hp += delta;
}

fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}

fn main() {
    let mut hp = 75;
    boost(&mut hp, 25);
    let best = longer("Phantom", "Joker");
    println!("HP={hp} | longer={best}");
}
""",
            "quiz": [
                {
                    "id": "rs-m02-q1", "kind": "concept",
                    "question": "Which combination of active borrows of the same variable does Rust's borrow checker FORBID?",
                    "options": ["Two `&T` immutable borrows", "One `&T` immutable borrow alongside one `&mut T` mutable borrow used afterward", "One `&mut T` borrow alone", "Zero borrows"],
                    "answer": 1,
                    "explanation": "Aliasing XOR Mutability forbids having an active reader (`&T`) at the same time as a writer (`&mut T`)."
                },
                {
                    "id": "rs-m02-q2", "kind": "concept",
                    "question": "Why should Rust functions accept `&[i32]` instead of `&Vec<i32>`?",
                    "options": ["`&[i32]` accepts `Vec`, arrays `[i32; N]`, and sub-slices `&v[1..3]` with one fewer pointer indirection", "`&Vec<i32>` doesn't compile", "`&[i32]` clones elements", "Slices are always mutable"],
                    "answer": 0,
                    "explanation": "Slice borrows (`&[T]`, `&str`) are more flexible and avoid double-indirection through the `Vec` struct."
                },
                {
                    "id": "rs-m02-q3", "kind": "concept",
                    "question": "Do lifetime annotations like `'a` extend how long an object lives at runtime?",
                    "options": ["Yes, they keep objects alive on the heap", "No — lifetimes are purely compile-time relationships verifying references never dangle", "Yes, like `shared_ptr`", "They delay garbage collection"],
                    "answer": 1,
                    "explanation": "Lifetimes have zero runtime existence; they let the borrow checker verify memory safety."
                }
            ]
        },
        {
            "id": "rust-03-enums-match",
            "order": 33,
            "language": "rust",
            "module": 3,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M3 · Algebraic Enums, Pattern Matching & `Option<T>`",
            "summary": "Tagged union enums with payloads, exhaustive `match`, `if let`, `let-else`, and null elimination.",
            "body_md": """## 1. Mental Model: Make Illegal States Unrepresentable
Rust has **NO `null`**! Instead, every nullable value is `Option<T>` (`Some(T)` | `None`), and every state machine is an `enum` where each variant carries its own typed payload:
```rust
enum Action {
    Attack { dmg: i32, crit: bool },
    Heal(i32),
    Guard,
}
```
- **`match` is exhaustive:** Add a new enum variant later and the compiler highlights EVERY `match` across your entire codebase that needs updating!
- **`if let Some(x) = opt { ... }`** and **`let Some(x) = opt else { return; };`** handle single-variant unpacking cleanly.""",
            "builtins": [
                {"name": "Option<T>", "signature": "opt.unwrap_or(0) / opt.map(|x| x+1)", "summary": "Explicit absence without null pointer crashes."},
                {"name": "match / if let", "signature": "match val { Some(x) if x > 0 => ..., _ => ... }", "summary": "Exhaustive destructuring with match guards."}
            ],
            "starter": """enum Action {
    Attack { dmg: i32, crit: bool },
    Heal(i32),
    Guard,
}

fn describe(a: &Action) -> String {
    match a {
        Action::Attack { dmg, crit: true } => format!("CRITICAL {} dmg!", dmg * 2),
        Action::Attack { dmg, crit: false } => format!("Deal {dmg} dmg"),
        Action::Heal(hp) => format!("Restore {hp} HP"),
        Action::Guard => "Block incoming hit".into(),
    }
}

fn main() {
    let moves = [Action::Attack { dmg: 30, crit: true }, Action::Heal(50), Action::Guard];
    for m in &moves { println!("{}", describe(m)); }
}
""",
            "quiz": [
                {
                    "id": "rs-m03-q1", "kind": "concept",
                    "question": "What happens if you add a 4th variant to an `enum` and forget to handle it in a `match` (with no `_` wildcard)?",
                    "options": ["Runtime panic", "Compile-time error listing the missing variant", "Silently returns `()`", "Undefined behavior"],
                    "answer": 1,
                    "explanation": "Rust's exhaustive `match` catches unhandled variants at compile time."
                },
                {
                    "id": "rs-m03-q2", "kind": "concept",
                    "question": "How much memory does `Option<&i32>` take on x86-64?",
                    "options": ["16 bytes", "8 bytes (null-pointer niche optimization represents `None` as 0!)", "24 bytes", "4 bytes"],
                    "answer": 1,
                    "explanation": "Because `&T` can never be null, Rust uses address `0` as `None` — zero extra tag byte!"
                },
                {
                    "id": "rs-m03-q3", "kind": "predict",
                    "question": "What does `Some(5).map(|x| x * 3).unwrap_or(0)` evaluate to?",
                    "options": ["0", "5", "15", "Some(15)"],
                    "answer": 2,
                    "explanation": "`.map` transforms `Some(5)` into `Some(15)`, and `.unwrap_or(0)` extracts `15`."
                }
            ]
        },
        {
            "id": "rust-04-traits-generics",
            "order": 34,
            "language": "rust",
            "module": 4,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M4 · Traits, Generics, Monomorphization & `dyn Trait`",
            "summary": "Defining traits, `impl Trait` vs `dyn Trait`, `#[derive]`, `From`/`Into`, and static vs dynamic dispatch.",
            "body_md": """## 1. Mental Model: Traits = Zero-Cost Interfaces
```
Static Dispatch:   fn run<T: Scorer>(x: &T)   ──► monomorphized per concrete type, inlined, ZERO vtable!
Dynamic Dispatch:  fn run(x: &dyn Scorer)     ──► fat pointer (data_ptr, vtable_ptr) for heterogeneous Vec<Box<dyn Scorer>>!
```
- **Standard Traits to Know Cold:** `Debug`, `Display`, `Clone`, `Copy`, `PartialEq`/`Eq`, `Hash`, `Default`, `From<T>` / `Into<T>`, `Iterator`.
- **Rule:** Default to generics / `impl Trait` for speed; use `Box<dyn Trait>` when you need a collection holding mixed concrete types.""",
            "builtins": [
                {"name": "impl Trait / where", "signature": "fn show(x: &impl Display)", "summary": "Static dispatch generic bound (zero runtime overhead)."},
                {"name": "Box<dyn Trait>", "signature": "Vec<Box<dyn Tool>>", "summary": "Heap-allocated trait object for runtime polymorphism."},
                {"name": "From<T> / Into<T>", "signature": "impl From<io::Error> for MyErr", "summary": "Idiomatic conversions automatically invoked by the `?` operator!"}
            ],
            "starter": """trait Tool {
    fn name(&self) -> &str;
    fn run(&self, input: &str) -> String;
}

struct Upper;
impl Tool for Upper {
    fn name(&self) -> &str { "upper" }
    fn run(&self, input: &str) -> String { input.to_uppercase() }
}

fn exec_static(t: &impl Tool, s: &str) -> String { t.run(s) }

fn main() {
    let tools: Vec<Box<dyn Tool>> = vec![Box::new(Upper)];
    println!("static={} | dyn={}", exec_static(&Upper, "rust"), tools[0].run("phantom"));
}
""",
            "quiz": [
                {
                    "id": "rs-m04-q1", "kind": "concept",
                    "question": "When do you need `Vec<Box<dyn Tool>>` instead of `Vec<T>` where `T: Tool`?",
                    "options": ["When storing multiple DIFFERENT concrete types implementing `Tool` in the same `Vec`", "Whenever you want faster code", "Whenever a struct has strings", "Never"],
                    "answer": 0,
                    "explanation": "A generic `Vec<T>` is homogeneous (one concrete type `T`). Trait objects `Box<dyn Tool>` allow heterogeneous collections."
                },
                {
                    "id": "rs-m04-q2", "kind": "concept",
                    "question": "If you implement `From<A> for B`, what trait do you get automatically for free?",
                    "options": ["Clone", "Into<B> for A", "Default", "Display"],
                    "answer": 1,
                    "explanation": "The Rust stdlib has a blanket impl giving `Into<B> for A` whenever `From<A> for B` is implemented."
                },
                {
                    "id": "rs-m04-q3", "kind": "concept",
                    "question": "What does a `&dyn Trait` reference contain in memory on x86-64?",
                    "options": ["Only an 8-byte data pointer", "16-byte fat pointer: 8-byte data pointer + 8-byte vtable pointer", "A full copy of the object", "A string name"],
                    "answer": 1,
                    "explanation": "Trait object references carry both the pointer to the instance data and the pointer to its trait vtable."
                }
            ]
        },
        {
            "id": "rust-05-result-errors",
            "order": 35,
            "language": "rust",
            "module": 5,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M5 · Error Handling with `Result<T, E>`, `?` & Custom Error Enums",
            "summary": "Recoverable `Result` vs unrecoverable `panic!`, `?` propagation with `From`, `map_err`, and combinators.",
            "body_md": """## 1. Mental Model: Errors Are Values, Not Hidden Jumps
```rust
let port: u16 = raw.trim().parse()?;
// Literally expands to:
// match raw.trim().parse() {
//     Ok(v) => v,
//     Err(e) => return Err(From::from(e)),  // auto-converts error via From!
// }
```
- **Production Rule:** Avoid `.unwrap()` in library/server code! Use `?`, `.context(...)`, `.unwrap_or_else(...)`, or `match`.
- **Combinators:** `.map(...)` transforms `Ok(v)`; `.map_err(...)` transforms `Err(e)`; `.and_then(...)` chains fallible steps.""",
            "builtins": [
                {"name": "Result<T, E>", "signature": "Ok(val) / Err(err)", "summary": "Must-use return type forcing explicit handling of every failure path."},
                {"name": "? operator", "signature": "let x = parse(s)?;", "summary": "Early-returns `Err(e.into())` on failure or unwraps `Ok(x)`."},
                {"name": "map_err / and_then", "signature": "res.map_err(|e| format!(\"fail: {e}\"))?", "summary": "Functional error wrapping and monadic chaining."}
            ],
            "starter": """fn parse_port(s: &str) -> Result<u16, String> {
    let p: u16 = s.trim().parse().map_err(|e| format!("invalid int: {e}"))?;
    if p < 1024 { return Err(format!("privileged port {p}")); }
    Ok(p)
}

fn main() {
    for raw in ["4317", "80", "abc"] {
        println!("{raw} => {:?}", parse_port(raw));
    }
}
""",
            "quiz": [
                {
                    "id": "rs-m05-q1", "kind": "concept",
                    "question": "What does the `?` operator do when applied to an `Err(e)` inside a function returning `Result<T, MyErr>`?",
                    "options": ["Panics and crashes the thread", "Converts `e` via `From::from(e)` and immediately returns `Err(...)` from the function", "Ignores the error", "Retries once"],
                    "answer": 1,
                    "explanation": "`?` cleanly propagates errors up the call stack while running `From` conversion automatically."
                },
                {
                    "id": "rs-m05-q2", "kind": "concept",
                    "question": "When IS `panic!` / `.expect(...)` appropriate in Rust?",
                    "options": ["On every network timeout", "For unrecoverable programmer bugs / broken invariants (or tests), NOT expected user/IO errors", "Whenever parsing user input", "Instead of `Option`"],
                    "answer": 1,
                    "explanation": "Use `Result` for expected failures (I/O, bad input); reserve `panic!` for violated invariants."
                },
                {
                    "id": "rs-m05-q3", "kind": "predict",
                    "question": "What does `parse_port(\"80\")` return in the starter code?",
                    "options": ["Ok(80)", "Err(\"privileged port 80\")", "Panic", "None"],
                    "answer": 1,
                    "explanation": "`80` parses to `u16`, then fails the `p < 1024` guard and returns `Err(...)`."
                }
            ]
        },
        {
            "id": "rust-06-iterators-closures",
            "order": 36,
            "language": "rust",
            "module": 6,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M6 · Zero-Cost Iterators, Closures (`Fn`/`FnMut`/`FnOnce`) & Fusion",
            "summary": "`.iter()` vs `.iter_mut()` vs `.into_iter()`, lazy adaptors, `.collect()`, and closure traits.",
            "body_md": """## 1. Mental Model: Iterators Fuse Into One Tight Loop
```rust
let sum: i64 = (1..=100).filter(|x| x % 2 == 0).map(|x| x * x).sum();
```
Under `-O2`, Rust fuses `.filter().map().sum()` into **one tight assembly loop with ZERO intermediate `Vec` allocations** (check **X-Ray**!).
### The 3 Iteration Modes
- `v.iter()` → yields `&T` (borrows immutably, `v` stays alive)
- `v.iter_mut()` → yields `&mut T` (mutates in place)
- `v.into_iter()` → yields `T` (consumes/moves `v`)

### Closure Capture Traits
- `FnOnce`: consumes captured values (can be called once)
- `FnMut`: mutates captured values
- `Fn`: only reads captured values (can be called concurrently!)""",
            "builtins": [
                {"name": "filter / map / flat_map", "signature": ".filter(|x| ...).map(|x| ...)", "summary": "Lazy zero-allocation iterator adaptors."},
                {"name": "fold / sum / collect", "signature": ".collect::<Vec<_>>()", "summary": "Consuming reducers (turbofish `::<T>` tells collect target container)."},
                {"name": "zip / enumerate / windows", "signature": "slice.windows(2)", "summary": "Pairs elements or yields overlapping sliding slices with zero copies."}
            ],
            "starter": """fn main() {
    let nums = vec![10, 25, 30, 45, 50];
    let diffs: Vec<i32> = nums.windows(2).map(|w| w[1] - w[0]).collect();
    let even_sq: i64 = (1..=20).filter(|x| x % 2 == 0).map(|x| x * x).sum();
    println!("diffs={diffs:?} | even_sq_sum={even_sq}");
}
""",
            "quiz": [
                {
                    "id": "rs-m06-q1", "kind": "concept",
                    "question": "Why does `nums.iter().map(|x| x * 2);` produce a compiler warning in Rust?",
                    "options": ["`map` is deprecated", "Iterators are lazy — without a consumer like `.collect()` or `.sum()`, it does ZERO work!", "Missing `mut`", "Closures need explicit types"],
                    "answer": 1,
                    "explanation": "Iterator adaptors only build a state machine; nothing runs until a consuming method pulls items."
                },
                {
                    "id": "rs-m06-q2", "kind": "concept",
                    "question": "What does `v.into_iter()` yield compared to `v.iter()`?",
                    "options": ["`into_iter()` yields owned `T` (consuming `v`); `iter()` yields shared references `&T`", "They are identical", "`iter()` consumes `v`", "`into_iter()` yields `&mut T`"],
                    "answer": 0,
                    "explanation": "Use `.iter()` to keep `v` intact, `.iter_mut()` to edit in place, and `.into_iter()` to transfer ownership."
                },
                {
                    "id": "rs-m06-q3", "kind": "predict",
                    "question": "What does `[1, 2, 3, 4].windows(2).count()` return?",
                    "options": ["2", "3", "4", "1"],
                    "answer": 1,
                    "explanation": "Overlapping 2-element windows are `[1,2]`, `[2,3]`, `[3,4]` → count is `3`."
                }
            ]
        },
        {
            "id": "rust-07-smart-pointers",
            "order": 37,
            "language": "rust",
            "module": 7,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M7 · Smart Pointers: `Box`, `Rc`, `Arc`, `RefCell` & `Mutex`",
            "summary": "Heap indirection for recursive types, single-thread vs thread-safe refcounting, and interior mutability.",
            "body_md": """## 1. Mental Model: The Smart Pointer Decision Matrix
```
Need heap indirection / recursive AST / dyn Trait?     ──► Box<T>
Need shared ownership (1 thread)?                      ──► Rc<T>
Need shared ownership across threads?                  ──► Arc<T>  (atomic refcount!)
Need mutation through shared borrow (1 thread)?        ──► Rc<RefCell<T>>
Need mutation across threads?                          ──► Arc<Mutex<T>>  or  Arc<RwLock<T>>
```
Notice how `phantom-ide/backend/src/main.rs` literally uses `Arc<App>` with `Mutex<Connection>` to share SQLite safely across Tokio tasks!""",
            "builtins": [
                {"name": "Box<T>", "signature": "enum Tree { Leaf(i32), Node(Box<Tree>, Box<Tree>) }", "summary": "Unique heap pointer enabling recursive data structures with known stack size."},
                {"name": "Rc<T> / Arc<T>", "signature": "Arc::clone(&shared)", "summary": "Shared ownership via reference counting (Arc is Send + Sync across threads)."},
                {"name": "RefCell<T>", "signature": "cell.borrow_mut()", "summary": "Moves Rust's borrow-checker rules from compile time to runtime (single-thread)."}
            ],
            "starter": """use std::cell::RefCell;
use std::rc::Rc;

fn main() {
    let shared_log = Rc::new(RefCell::new(Vec::<String>::new()));
    let worker_a = Rc::clone(&shared_log);
    let worker_b = Rc::clone(&shared_log);
    worker_a.borrow_mut().push("step1".into());
    worker_b.borrow_mut().push("step2".into());
    println!("strong_count={} | log={:?}", Rc::strong_count(&shared_log), shared_log.borrow());
}
""",
            "quiz": [
                {
                    "id": "rs-m07-q1", "kind": "concept",
                    "question": "Why does Rust refuse to send an `Rc<T>` across threads and require `Arc<T>` instead?",
                    "options": ["`Rc` uses a non-atomic reference count (fast for 1 thread, data race across threads); `Arc` uses atomic ops", "`Rc` is read-only", "`Arc` is faster", "They are the same type"],
                    "answer": 0,
                    "explanation": "The compiler checks the `Send`/`Sync` marker traits — `Rc` omits them so you can never create a refcount data race!"
                },
                {
                    "id": "rs-m07-q2", "kind": "bug",
                    "question": "What happens if you hold two simultaneous `.borrow_mut()` guards on the same `RefCell`?",
                    "options": ["Compile error", "Runtime `panic!` (RefCell enforces Rust's aliasing rule dynamically)", "Data race", "Silently queues the second borrow"],
                    "answer": 1,
                    "explanation": "`RefCell` checks borrowing at runtime and panics cleanly instead of allowing UB."
                },
                {
                    "id": "rs-m07-q3", "kind": "concept",
                    "question": "Why does a recursive `enum List { Cons(i32, Box<List>), Nil }` require `Box`?",
                    "options": ["Without `Box`, the enum would have infinite size on the stack; `Box` gives it a fixed 8-byte pointer size", "Enums cannot contain ints", "`Box` makes recursion faster", "Required by `Drop`"],
                    "answer": 0,
                    "explanation": "Rust needs a known compile-time size for every type; `Box<T>` breaks the infinite recursion with an 8-byte pointer."
                }
            ]
        },
        {
            "id": "rust-08-concurrency",
            "order": 38,
            "language": "rust",
            "module": 8,
            "day": 3,
            "sprint_minutes": 30,
            "title": "M8 · Fearless Concurrency: `thread::scope`, Channels (`mpsc`) & `Send`/`Sync`",
            "summary": "Scoped threads borrowing stack data safely, message passing via `mpsc`, and `Arc<Mutex<T>>`.",
            "body_md": """## 1. Mental Model: Compile-Time Race Prevention
In Rust, **data races cannot compile** in safe code!
- **`std::sync::mpsc::channel()`**: "Do not communicate by sharing memory; share memory by communicating." Sending a `Vec` over a channel **moves ownership** to the receiver so the sender can never mutate it again!
- **`std::thread::scope`**: spawns threads that can borrow local stack variables directly because `scope` guarantees every thread finishes before returning!""",
            "builtins": [
                {"name": "std::thread::scope", "signature": "thread::scope(|s| { s.spawn(|| ...); })", "summary": "Scoped threads that auto-join and safely borrow local stack references."},
                {"name": "std::sync::mpsc", "signature": "let (tx, rx) = mpsc::channel();", "summary": "Multi-producer single-consumer typed message channel."},
                {"name": "Arc<Mutex<T>>", "signature": "let guard = shared.lock().unwrap();", "summary": "Shared mutable state where the lock owns the data inside it!"}
            ],
            "starter": """use std::sync::mpsc;
use std::thread;

fn main() {
    let data = vec![10, 20, 30, 40];
    let (tx, rx) = mpsc::channel();
    thread::scope(|s| {
        for &chunk in &data {
            let tx_i = tx.clone();
            s.spawn(move || { tx_i.send(chunk * chunk).unwrap(); });
        }
        drop(tx); // close original sender so rx terminates!
    });
    let sum: i32 = rx.iter().sum();
    println!("Parallel squares sum={sum}");
}
""",
            "quiz": [
                {
                    "id": "rs-m08-q1", "kind": "concept",
                    "question": "How is Rust's `Mutex<T>` fundamentally safer than C/C++'s `std::mutex`?",
                    "options": ["Rust's `Mutex<T>` wraps the protected data `T` INSIDE it — you literally cannot access `T` without locking!", "Rust mutexes never deadlock", "Rust mutexes are lock-free", "No difference"],
                    "answer": 0,
                    "explanation": "In C++ a mutex sits next to data so you can accidentally touch data without locking. In Rust `Mutex<T>` owns `T`."
                },
                {
                    "id": "rs-m08-q2", "kind": "bug",
                    "question": "Why did the starter code call `drop(tx)` after cloning `tx` for worker threads?",
                    "options": ["To save RAM", "`rx.iter()` blocks until ALL `Sender` clones are dropped — leaving the original `tx` alive would hang forever!", "Compiler requires it", "To flush stdout"],
                    "answer": 1,
                    "explanation": "A channel only closes when every `Sender` handle is dropped."
                },
                {
                    "id": "rs-m08-q3", "kind": "concept",
                    "question": "What advantage does `std::thread::scope` have over `std::thread::spawn`?",
                    "options": ["Scoped threads can borrow local stack variables without `Arc` or `'static` because all threads join before `scope` exits", "Scoped threads run on the GPU", "Scoped threads ignore panics", "It uses zero OS threads"],
                    "answer": 0,
                    "explanation": "The guaranteed join barrier proves borrows remain valid for the threads' entire lifetime."
                }
            ]
        },
        {
            "id": "rust-09-async-macros",
            "order": 39,
            "language": "rust",
            "module": 9,
            "day": 3,
            "sprint_minutes": 30,
            "title": "M9 · Declarative Macros (`macro_rules!`) & Async `Future` State Machines",
            "summary": "Zero-overhead `Future::poll` state machines, `Pin`, `tokio::spawn`, and writing hygienic `macro_rules!`.",
            "body_md": """## 1. Mental Model: Rust `async fn` = Zero-Allocation State Machine!
Unlike JavaScript/Python (which allocate heap coroutines), Rust compiles every `async fn` into an anonymous `enum` implementing `trait Future { fn poll(...) -> Poll<Output>; }`:
- **Lazy Futures:** Calling `async_fn()` does **nothing** until `.await`ed or spawned on an executor (`tokio::spawn`)!
- **Hygienic Macros (`macro_rules!`):** Pattern-match AST tokens (`$x:expr`, `$t:ty`) to eliminate repetitive boilerplate cleanly at compile time.""",
            "builtins": [
                {"name": "macro_rules!", "signature": "macro_rules! map { ($($k:expr => $v:expr),*) => ... }", "summary": "Hygienic AST-level macro expansion at compile time."},
                {"name": "Future::poll", "signature": "Poll::Ready(v) | Poll::Pending", "summary": "Poll-based zero-cost async execution model powering Tokio & Axum."}
            ],
            "starter": """use std::collections::HashMap;

macro_rules! str_map {
    ($($k:expr => $v:expr),* $(,)?) => {{
        let mut m = HashMap::new();
        $( m.insert($k, $v); )*
        m
    }};
}

fn main() {
    let ports = str_map! { "ide" => 4317, "ollama" => 11434 };
    println!("ports={ports:?}");
}
""",
            "quiz": [
                {
                    "id": "rs-m09-q1", "kind": "concept",
                    "question": "In Rust, what happens when you call an `async fn` without `.await`ing or spawning it?",
                    "options": ["It immediately starts executing in the background", "Nothing executes — Rust Futures are lazy and only advance when polled", "It blocks the main thread", "It panics"],
                    "answer": 1,
                    "explanation": "Rust Futures are pull/poll-based; they do zero work until polled by `.await` or an executor like Tokio."
                },
                {
                    "id": "rs-m09-q2", "kind": "concept",
                    "question": "How do Rust `macro_rules!` differ from C `#define` macros?",
                    "options": ["Rust macros match parsed syntax tokens (`expr`, `ident`, `ty`) and are hygienic (won't accidentally shadow caller variables)", "Rust macros run at runtime", "C macros are type-checked", "No difference"],
                    "answer": 0,
                    "explanation": "AST-level matching + hygiene eliminates C's operator-precedence and variable-capture macro bugs."
                },
                {
                    "id": "rs-m09-q3", "kind": "concept",
                    "question": "Why should you avoid holding a `std::sync::MutexGuard` across an `.await` point in Tokio?",
                    "options": ["It can deadlock the Tokio worker thread or fail the `Send` bound for `tokio::spawn`", "Mutexes don't work in async Rust", "`.await` unlocks it automatically", "It clones the mutex"],
                    "answer": 0,
                    "explanation": "Always drop synchronous mutex guards BEFORE `.await`, or use `tokio::sync::Mutex` if a lock must span `.await`."
                }
            ]
        },
        {
            "id": "rust-10-capstone-vm",
            "order": 40,
            "language": "rust",
            "module": 10,
            "day": 3,
            "sprint_minutes": 40,
            "title": "M10 · Capstone: Safe Stack Bytecode VM & `unsafe` Boundaries",
            "summary": "Build a clean typed Stack VM combining enums, `Result`, slices, and understand Rust's 5 `unsafe` superpowers.",
            "body_md": """## 1. Mental Model: Isolate `unsafe` Behind Safe Abstractions
`unsafe { ... }` does **NOT** turn off the borrow checker! It unlocks exactly 5 operations:
1. Dereference a raw pointer (`*const T` / `*mut T`)
2. Call an `unsafe fn` (e.g., C FFI `libc`)
3. Access/modify a `mutable static`
4. Implement an `unsafe trait` (`Send`/`Sync`)
5. Access fields of a C `union`

## 2. Hardcore Capstone Task
Run this safe, zero-panic Stack Bytecode VM built with algebraic `Op` enums and `Result`, then face **BOSS EXAM · Rust Expression Stats**!""",
            "builtins": [
                {"name": "unsafe { ... }", "signature": "unsafe { libc::umask(0o077); }", "summary": "Explicit audit boundary for raw pointers and C FFI — borrow checker stays ON!"}
            ],
            "starter": """#[derive(Debug)]
enum Op { Push(i64), Add, Mul, Print }

fn run_vm(code: &[Op]) -> Result<Vec<i64>, &'static str> {
    let mut stack = Vec::new();
    let mut out = Vec::new();
    for op in code {
        match *op {
            Op::Push(v) => stack.push(v),
            Op::Add => { let (b, a) = (stack.pop().ok_or("underflow")?, stack.pop().ok_or("underflow")?); stack.push(a + b); }
            Op::Mul => { let (b, a) = (stack.pop().ok_or("underflow")?, stack.pop().ok_or("underflow")?); stack.push(a * b); }
            Op::Print => out.push(stack.pop().ok_or("underflow")?),
        }
    }
    Ok(out)
}

fn main() {
    let prog = [Op::Push(2), Op::Push(3), Op::Push(4), Op::Mul, Op::Add, Op::Print];
    println!("VM output: {:?}", run_vm(&prog).unwrap());
}
""",
            "quiz": [
                {
                    "id": "rs-m10-q1", "kind": "concept",
                    "question": "Does entering an `unsafe { ... }` block disable Rust's borrow checker?",
                    "options": ["Yes, all safety checks turn off", "No — the borrow checker and type checker stay fully active; `unsafe` only enables 5 specific low-level operations", "Yes for variables inside the block", "Only in release builds"],
                    "answer": 1,
                    "explanation": "Rust's borrow checker STILL checks references inside `unsafe`; `unsafe` strictly unlocks raw pointer deref, FFI, etc."
                },
                {
                    "id": "rs-m10-q2", "kind": "predict",
                    "question": "What does the starter VM print for `[Push(2), Push(3), Push(4), Mul, Add, Print]`?",
                    "options": ["[20]", "[14]", "[9]", "Err(\"underflow\")"],
                    "answer": 1,
                    "explanation": "`3 * 4 = 12`, then `2 + 12 = 14` → `Ok([14])`."
                },
                {
                    "id": "rs-m10-q3", "kind": "concept",
                    "question": "Why does `stack.pop().ok_or(\"underflow\")?` beat `stack.pop().unwrap()` in a VM?",
                    "options": ["It turns malformed bytecode into a recoverable `Err` instead of crashing the host process", "It is faster", "`pop()` returns a `Result`", "Unwrap doesn't work on `Vec`"],
                    "answer": 0,
                    "explanation": "`.ok_or(...)?` converts `Option::None` into a clean `Result::Err`."
                }
            ]
        },
    ]
