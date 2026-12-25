"""Rust lectures, runnable examples and checkpoint questions."""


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
            "summary": "Follow a text buffer from creation through transfer, duplication and cleanup.",
            "body_md": r"""## Ownership, Move Semantics & `Copy` vs `Clone`

Follow a text buffer from creation through transfer, duplication and cleanup.

### 1. Transfer responsibility

**Imagine an editor handing a completed line to its output queue. Who frees the bytes?**

A String owns a UTF-8 buffer. Model its handle as a pointer, byte length and capacity.
The diagram shows logical fields. Neither field order nor a particular stack address is guaranteed.

**Step-by-step trace**

```text
  1. a = String::from("ink")
  2. a [ptr A, len 3, cap >= 3] --> A [i n k]
  3. b = a
  4. a [moved]    b [ptr A, len 3, cap >= 3] --> A
```

```rust
fn main() {
    let a = String::from("ink");
    let b = a;
    println!("{b}"); // Output: ink
}
```

**Why is there still only one allocation?**

The assignment transfers responsibility for A. It requires no second character buffer.

**Try it.** Try printing a after b. The compiler rejects that read even if the old bits still occupy a register.

### 2. Copy a value

**Does every assignment disable the old binding?**

Copy is a trait. When the type implements it, reading by value can duplicate the value implicitly.
Storage location cannot answer this question. An integer inside a heap allocation is still Copy.

**Step-by-step trace**

```text
  1. box --> [7_i32]
  2. read *box --> n = 7
  3. n --> m = 7
  4. m += 1 --> 8    n stays 7
```

```rust
fn main() {
    let boxed = Box::new(7);
    let n = *boxed;
    let mut m = n;
    m += 1;
    println!("{n} {m}"); // Output: 7 8
}
```

**What exactly changed when m was incremented?**

Only the independent integer in m changed. Dereferencing the box read its Copy payload.

**Try it.** Replace the integer with a String and move it out of the box. A second read of that payload fails.

### 3. Clone only at a fork

**How can the editor keep an original draft and edit a second version?**

Clone lets the type define duplication. For nonempty Strings the duplicate has independent storage.
Cloning a reference-counted handle later in this course will share its payload instead.

**Step-by-step trace**

```text
  1. original --> A [i n k]
  2. clone() --> B [i n k]
  3. push('!') --> B' [i n k !]
  4. original --> A [i n k] unchanged
```

```rust
fn main() {
    let original = String::from("ink");
    let mut draft = original.clone();
    draft.push('!');
    println!("{original} {draft}"); // Output: ink ink!
}
```

**Why label the destination B'?**

Growing the string may relocate its buffer. The original remains independent either way.

**Try it.** Change ink to é. Its UTF-8 representation occupies two bytes even though it is one scalar value.

> **Famous Trap + Official Fix**
>
> Using a String after passing it by value triggers E0382. Adding mut only changes permission to modify a binding.
>
> For inspection accept &str and pass &name. For a handoff move name and stop reading it. Clone only for independent edits.

**Compare the choices**

| Operation | Source afterward | Effect on payload |
| --- | --- | --- |
| Move String | Unavailable | Transfers buffer |
| Copy i32 | Usable | Duplicates integer |
| Clone String | Usable | Copies bytes |
| Borrow &str | Usable under borrow rules | Shares a view |

### 4. Real-World Systems — Document snapshots

An editor can move a finished document into a save job. A preview that must remain independently editable needs its own version.

**Trace the starter before running it**

```text
  1. a --> buffer A [13 bytes]
  2. b = a.clone() --> buffer B [13 bytes]
  3. consume(a) --> name owns A
  4. return --> A released
  5. main ends --> B released
```

**Which buffer survives the first function return?**

The parameter owns A until consume returns. Formatting borrows b, so the final length query can still read B.

```rust
fn consume(name: String) {
    println!("Consumed owner: {name}");
} // name is dropped here!

fn main() {
    let a = String::from("Phantom Forge");
    let b = a.clone(); // explicit deep copy so `a` stays usable
    consume(a);
    println!("Clone still alive: {b} (len={})", b.len());
}
// Output: Consumed owner: Phantom Forge
// Clone still alive: Phantom Forge (len=13)
```

**Run the experiment**

Move the call to consume below the second print and predict the order of the two messages.

**Official Rust standard library reference**

| Type or method | Example | Purpose |
| --- | --- | --- |
| [`String`](https://doc.rust-lang.org/std/string/struct.String.html) | `String::from("ink")` | Own editable UTF-8 text. |
| [`String::len`](https://doc.rust-lang.org/std/string/struct.String.html#method.len) | `s.len()` | Count initialized bytes. |
| [`String::capacity`](https://doc.rust-lang.org/std/string/struct.String.html#method.capacity) | `s.capacity()` | Inspect space before growth. |
| [`Clone`](https://doc.rust-lang.org/std/clone/trait.Clone.html) | `s.clone()` | Duplicate according to the type. |
| [`Copy`](https://doc.rust-lang.org/std/marker/trait.Copy.html) | `let y = x;` | Permit implicit duplication. |
| [`drop`](https://doc.rust-lang.org/std/mem/fn.drop.html) | `drop(s)` | Consume the owner early. |""",
            "builtins": [
                {
                    "name": "String",
                    "signature": "String::from(\"ink\")",
                    "summary": "Own editable UTF-8 text."
                },
                {
                    "name": "String::len",
                    "signature": "s.len()",
                    "summary": "Count initialized bytes."
                },
                {
                    "name": "String::capacity",
                    "signature": "s.capacity()",
                    "summary": "Inspect space before growth."
                },
                {
                    "name": "Clone",
                    "signature": "s.clone()",
                    "summary": "Duplicate according to the type."
                },
                {
                    "name": "Copy",
                    "signature": "let y = x;",
                    "summary": "Permit implicit duplication."
                },
                {
                    "name": "drop",
                    "signature": "drop(s)",
                    "summary": "Consume the owner early."
                }
            ],
            "starter": r"""fn consume(name: String) {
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
                    "id": "rs-m01-q1",
                    "kind": "bug",
                    "question": "Why does this Rust snippet fail to compile?",
                    "code": "let s1 = String::from(\"hi\");\nlet s2 = s1;\nprintln!(\"{s1}\");",
                    "options": [
                        "Missing `mut`",
                        "Ownership of the heap String moved to `s2`, invalidating `s1` at compile time",
                        "`String` cannot be printed",
                        "Missing semicolon"
                    ],
                    "answer": 1,
                    "explanation": "`String` is not `Copy`, so `let s2 = s1` transfers ownership to `s2` to prevent double-free."
                },
                {
                    "id": "rs-m01-q2",
                    "kind": "concept",
                    "question": "Why does `let x = 5; let y = x; println!(\"{x} {y}\");` compile while `String` does not?",
                    "options": [
                        "i32 implements Copy",
                        "`println!` clones `i32`",
                        "Numbers are garbage-collected",
                        "Stack ints live forever"
                    ],
                    "answer": 0,
                    "explanation": "Copy permits implicit duplication regardless of where the integer lives."
                },
                {
                    "id": "rs-m01-q3",
                    "kind": "concept",
                    "question": "When is heap memory owned by a local `Vec<i32>` freed in Rust?",
                    "options": [
                        "When the GC sweeps",
                        "Deterministically the instant its owning variable goes out of scope (`Drop`)",
                        "Never until process exit",
                        "Only when you call `free()`"
                    ],
                    "answer": 1,
                    "explanation": "Rust inserts deterministic `Drop::drop` calls at scope exit — zero GC overhead."
                },
                {
                    "id": "rs-m01-q4",
                    "kind": "predict",
                    "question": "After cloning \"ab\" and appending ! only to the clone, what lengths print for original then clone?",
                    "options": [
                        "2 2",
                        "3 3",
                        "2 3",
                        "3 2"
                    ],
                    "answer": 2,
                    "explanation": "Each String tracks its own byte length."
                },
                {
                    "id": "rs-m01-q5",
                    "kind": "bug",
                    "question": "A logger consumes a String needed later. Which signature lets it inspect the text without taking ownership?",
                    "options": [
                        "fn log(s: String)",
                        "fn log(s: &str)",
                        "fn log(mut s: String)",
                        "fn log(s: Box<String>)"
                    ],
                    "answer": 1,
                    "explanation": "Pass &s to borrow the existing bytes for the call."
                }
            ],
        },
        {
            "id": "rust-02-borrowing-lifetimes",
            "order": 32,
            "language": "rust",
            "module": 2,
            "day": 1,
            "sprint_minutes": 35,
            "title": "M2 · Borrowing (`&T` / `&mut T`), Slices & Lifetimes (`'a`)",
            "summary": "Trace a borrow through its last use and connect a returned slice to its source.",
            "body_md": r"""## Borrowing (`&T` / `&mut T`), Slices & Lifetimes (`'a`)

Trace a borrow through its last use and connect a returned slice to its source.

### 1. Schedule access

**Can one function read a score and then update it without a lock?**

A shared borrow allows overlapping readers. An exclusive borrow controls access to the borrowed place while active.
For ordinary references the compiler can often end a loan at its last use, before the closing brace.

**Step-by-step trace**

```text
  1. hp [75] <-- r = &hp
  2. read *r --> snapshot [75]
  3. last use of r --> shared loan ends
  4. w = &mut hp --> [75] --> [100]
```

```rust
fn main() {
    let mut hp = 75;
    let r = &hp;
    let snapshot = *r;
    let w = &mut hp;
    *w += 25;
    println!("{snapshot} {hp}"); // Output: 75 100
}
```

**Why did the snapshot stay at 75?**

Dereferencing r copied an integer. Keeping r itself for a later print would extend the shared loan.

**Try it.** Print r after the write. Identify the two overlapping uses in the compiler diagnostic.

### 2. Decode a slice

**How does a function see just the middle of a packet?**

A slice reference carries a start pointer and an element count. It owns no allocation.
Ranges exclude the upper endpoint. An empty range at the end is valid.

**Step-by-step trace**

```text
  1. index     0   1   2   3
  2. packet   [4] [7] [8] [9]
  3.               ^
  4. view [ptr ----+ , len 2] --> [7,8]
```

```rust
fn main() {
    let packet = [4, 7, 8, 9];
    let view = &packet[1..3];
    println!("{view:?}"); // Output: [7, 8]
    println!("{:?}", view.get(2)); // Output: None
}
```

**Why does index 2 fail inside the view?**

Slice indices restart at zero. The packet's index 2 is the view's index 1.

**Try it.** Try packet.get(4..4). The result is Some containing an empty slice, distinguishable from an invalid range.

### 3. Prove where a result comes from

**Can a short-lived delimiter limit how long a prefix is usable?**

Give the source and result the same lifetime parameter. The delimiter has its own inferred lifetime.
A lifetime describes valid uses. It cannot keep a local String alive after its destructor runs.

**Step-by-step trace**

```text
  1. source --> A [a : b]
  2. delimiter --> B [:]
  3. split_once --> (&A[0..1], &A[2..3])
  4. drop B --> result still points into A
```

```rust
fn main() {
    fn prefix<'a>(s: &'a str, sep: &str) -> &'a str {
        s.split_once(sep).map_or(s, |(left, _)| left)
    }
    let source = String::from("a:b");
    let part = {
        let sep = String::from(":");
        prefix(&source, &sep)
    };
    println!("{part}"); // Output: a
}
```

**What would happen if source lived inside the inner block?**

The returned view would outlive its allocation. Returning an owned String can cross that boundary.

**Try it.** Remove the colon from the input. The fallback returns the full source with the same lifetime.

> **Famous Trap + Official Fix**
>
> Taking &s[0..1] for the text é panics because byte 1 splits a UTF-8 scalar.
>
> Use s.get(0..1) to handle invalid boundaries or s.chars().next() to read the first scalar.

**Compare the choices**

| Parameter | Access | Suitable caller |
| --- | --- | --- |
| &[T] | Read elements | Array or vector |
| &mut [T] | Overwrite elements | Exclusive region |
| `&mut Vec<T>` | Resize buffer | Vector owner |
| &str | Read valid UTF-8 | String or literal |

### 4. Real-World Systems — Packet parsing

A packet parser can lend a header to a validator and reuse the allocation after the last view is consumed. Retaining a view across refill would risk reading unrelated bytes.

**Trace the starter before running it**

```text
  1. hp 75 --> exclusive loan to boost
  2. boost returns --> hp 100
  3. a [Phantom] len 7 --> longer
  4. b [Joker] len 5 --> longer
  5. result --> a [Phantom]
```

**Why does longer tie both arguments to the output?**

Either branch may supply the result. The caller must keep both sources valid for the chosen common borrow period.

```rust
fn boost(hp: &mut i32, delta: i32) {
    *hp += delta;
}

fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() {
        a
    } else {
        b
    }
}

fn main() {
    let mut hp = 75;
    boost(&mut hp, 25);
    let best = longer("Phantom", "Joker");
    println!("HP={hp} | longer={best}");
}
// Output: HP=100 | longer=Phantom
```

**Run the experiment**

Try two equal-length names. The >= comparison selects the first on ties.

**Official Rust standard library reference**

| Type or method | Example | Purpose |
| --- | --- | --- |
| [`slice::get`](https://doc.rust-lang.org/std/primitive.slice.html#method.get) | `xs.get(2)` | Check bounds without panicking. |
| [`split_at_mut`](https://doc.rust-lang.org/std/primitive.slice.html#method.split_at_mut) | `xs.split_at_mut(1)` | Lend disjoint writable halves. |
| [`str::get`](https://doc.rust-lang.org/std/primitive.str.html#method.get) | `s.get(..2)` | Validate byte boundaries. |
| [`split_once`](https://doc.rust-lang.org/std/primitive.str.html#method.split_once) | `s.split_once(':')` | Borrow both sides of a delimiter. |
| [`chars`](https://doc.rust-lang.org/std/primitive.str.html#method.chars) | `s.chars()` | Iterate Unicode scalar values. |""",
            "builtins": [
                {
                    "name": "slice::get",
                    "signature": "xs.get(2)",
                    "summary": "Check bounds without panicking."
                },
                {
                    "name": "split_at_mut",
                    "signature": "xs.split_at_mut(1)",
                    "summary": "Lend disjoint writable halves."
                },
                {
                    "name": "str::get",
                    "signature": "s.get(..2)",
                    "summary": "Validate byte boundaries."
                },
                {
                    "name": "split_once",
                    "signature": "s.split_once(':')",
                    "summary": "Borrow both sides of a delimiter."
                },
                {
                    "name": "chars",
                    "signature": "s.chars()",
                    "summary": "Iterate Unicode scalar values."
                }
            ],
            "starter": r"""fn boost(hp: &mut i32, delta: i32) {
    *hp += delta;
}

fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() {
        a
    } else {
        b
    }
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
                    "id": "rs-m02-q1",
                    "kind": "concept",
                    "question": "Which combination of active borrows of the same variable does Rust's borrow checker FORBID?",
                    "options": [
                        "Two `&T` immutable borrows",
                        "One `&T` immutable borrow alongside one `&mut T` mutable borrow used afterward",
                        "One `&mut T` borrow alone",
                        "Zero borrows"
                    ],
                    "answer": 1,
                    "explanation": "Aliasing XOR Mutability forbids having an active reader (`&T`) at the same time as a writer (`&mut T`)."
                },
                {
                    "id": "rs-m02-q2",
                    "kind": "concept",
                    "question": "Why should Rust functions accept `&[i32]` instead of `&Vec<i32>`?",
                    "options": [
                        "`&[i32]` accepts `Vec`, arrays `[i32; N]`, and sub-slices `&v[1..3]` with one fewer pointer indirection",
                        "`&Vec<i32>` doesn't compile",
                        "`&[i32]` clones elements",
                        "Slices are always mutable"
                    ],
                    "answer": 0,
                    "explanation": "Slice borrows (`&[T]`, `&str`) are more flexible and avoid double-indirection through the `Vec` struct."
                },
                {
                    "id": "rs-m02-q3",
                    "kind": "concept",
                    "question": "Do lifetime annotations like `'a` extend how long an object lives at runtime?",
                    "options": [
                        "Yes, they keep objects alive on the heap",
                        "No — lifetimes are purely compile-time relationships verifying references never dangle",
                        "Yes, like `shared_ptr`",
                        "They delay garbage collection"
                    ],
                    "answer": 1,
                    "explanation": "Lifetimes have zero runtime existence; they let the borrow checker verify memory safety."
                },
                {
                    "id": "rs-m02-q4",
                    "kind": "predict",
                    "question": "What is \"é\".get(0..1)?",
                    "options": [
                        "Some(\"é\")",
                        "Some(\"\")",
                        "Panic",
                        "None"
                    ],
                    "answer": 3,
                    "explanation": "The end falls inside the two-byte encoding."
                },
                {
                    "id": "rs-m02-q5",
                    "kind": "bug",
                    "question": "A function returns a slice into a String it creates locally. Which repair preserves the generated text?",
                    "options": [
                        "Return the String by value",
                        "Add a lifetime name",
                        "Mark the binding mut",
                        "Return &local[..]"
                    ],
                    "answer": 0,
                    "explanation": "Moving the owner out keeps its allocation alive."
                }
            ],
        },
        {
            "id": "rust-03-enums-match",
            "order": 33,
            "language": "rust",
            "module": 3,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M3 · Algebraic Enums, Pattern Matching & `Option<T>`",
            "summary": "Represent mutually exclusive events and make missing data visible in control flow.",
            "body_md": r"""## Algebraic Enums, Pattern Matching & `Option<T>`

Represent mutually exclusive events and make missing data visible in control flow.

### 1. Choose one valid state

**How would you prevent a stop command carrying a stale filename?**

An enum selects one variant at a time. Each variant defines its own payload.
Draw a logical tag and payload. The compiler may encode the tag in unused bit patterns.

**Step-by-step trace**

```text
  1. Cmd --> Open(String) OR Stop
  2. Open --> handle --> [l o g]
  3. Stop --> no payload
  4. match --> only active fields available
```

```rust
fn main() {
    enum Cmd { Open(String), Stop }
    for cmd in [Cmd::Open("log".into()), Cmd::Stop] {
        match cmd {
            Cmd::Open(path) => println!("{path}"), // Output: log
            Cmd::Stop => println!("done"), // Output: done
        }
    }
}
```

**Who owns path inside the arm?**

Matching the owned command moves the String into path. Its destructor runs at arm exit.

**Try it.** Add Pause to the enum. The compiler points to the decision that needs updating.

### 2. Read without consuming

**How can a status panel inspect a pending job twice?**

Match a reference. Match ergonomics bind the inner value through a reference too.
A guard tests an additional condition after a pattern fits. A false guard resumes the search.

**Step-by-step trace**

```text
  1. job --> Some --> String [log]
  2. &job --> Some(name) --> &String
  3. len == 3 --> true
  4. print --> job still owns log
```

```rust
fn main() {
    let job = Some(String::from("log"));
    match &job {
        Some(name) if name.len() == 3 => println!("short"), // Output: short
        Some(_) => println!("other"),
        None => println!("idle"),
    }
    println!("{job:?}"); // Output: Some("log")
}
```

**Can you remove the unguarded Some arm?**

The guard could fail. Exhaustiveness checking needs coverage for all remaining Some values.

**Try it.** Change the filename to logs. Watch which arm runs and whether the final print still works.

### 3. Compose optional operations

**How do you distinguish a missing measurement from a real zero?**

`Option<T>` encodes presence. map transforms only a present payload.
and_then accepts a transformation that may itself fail, avoiding nested Option wrappers.

**Step-by-step trace**

```text
  1. Some("0") --> parse --> Some(0) --> map --> Some(1)
  2. Some("x") --> parse --> None
  3. None --> skip parse --> None
  4. fallback --> 99 for either missing result
```

```rust
fn main() {
    for raw in [Some("0"), Some("x"), None] {
        let n = raw.and_then(|s| s.parse::<u8>().ok());
        println!("{}", n.map(|x| u16::from(x) + 1).unwrap_or(99)); // Output: 1, 99, 99 on separate lines
    }
}
```

**Which information disappeared during parsing?**

Converting Result to Option discarded the parse error. Use Result when invalid and absent need distinct diagnostics.

**Try it.** Replace and_then with map and inspect the type before adding one. Parsing now sits inside another Option.

> **Famous Trap + Official Fix**
>
> Calling unwrap on a missing event panics. A wildcard arm can also silently swallow a new command.
>
> Name the cases explicitly when every new variant deserves review. Use if let for a deliberately partial observation.

**Compare the choices**

| Form | Coverage | Use |
| --- | --- | --- |
| match | All cases | Dispatch |
| if let | One pattern | Optional logging |
| map | Some only | Transform |
| and_then | Some only | Fallible lookup |

### 4. Real-World Systems — Event dispatch

An input loop can decode events into typed commands before updating game state. A guard command has no damage field to validate or accidentally reuse.

**Trace the starter before running it**

```text
  1. moves[0] --> &Attack {30,true}
  2. critical arm --> 30 * 2 --> 60
  3. moves[1] --> &Heal(50) --> restore
  4. moves[2] --> &Guard --> block
  5. loop ends --> array still owned by main
```

**Why use two Attack patterns?**

The boolean literals partition the possible attacks. Each branch formats its result without a second conditional.

```rust
enum Action {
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
    let moves = [
        Action::Attack {
            dmg: 30,
            crit: true,
        },
        Action::Heal(50),
        Action::Guard,
    ];
    for m in &moves {
        println!("{}", describe(m));
    }
}
// Output: CRITICAL 60 dmg!
// Restore 50 HP
// Block incoming hit
```

**Run the experiment**

Change crit to false and verify that the damage stays at 30.

**Official Rust standard library reference**

| Type or method | Example | Purpose |
| --- | --- | --- |
| [`Option`](https://doc.rust-lang.org/std/option/enum.Option.html) | `Some(3)` | Represent presence or absence. |
| [`as_ref`](https://doc.rust-lang.org/std/option/enum.Option.html#method.as_ref) | `job.as_ref()` | Borrow a payload. |
| [`map`](https://doc.rust-lang.org/std/option/enum.Option.html#method.map) | `n.map(f)` | Transform a present value. |
| [`and_then`](https://doc.rust-lang.org/std/option/enum.Option.html#method.and_then) | `n.and_then(f)` | Chain optional operations. |
| [`unwrap_or`](https://doc.rust-lang.org/std/option/enum.Option.html#method.unwrap_or) | `n.unwrap_or(0)` | Supply an eager fallback. |""",
            "builtins": [
                {
                    "name": "Option",
                    "signature": "Some(3)",
                    "summary": "Represent presence or absence."
                },
                {
                    "name": "as_ref",
                    "signature": "job.as_ref()",
                    "summary": "Borrow a payload."
                },
                {
                    "name": "map",
                    "signature": "n.map(f)",
                    "summary": "Transform a present value."
                },
                {
                    "name": "and_then",
                    "signature": "n.and_then(f)",
                    "summary": "Chain optional operations."
                },
                {
                    "name": "unwrap_or",
                    "signature": "n.unwrap_or(0)",
                    "summary": "Supply an eager fallback."
                }
            ],
            "starter": r"""enum Action {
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
    let moves = [
        Action::Attack {
            dmg: 30,
            crit: true,
        },
        Action::Heal(50),
        Action::Guard,
    ];
    for m in &moves {
        println!("{}", describe(m));
    }
}
""",
            "quiz": [
                {
                    "id": "rs-m03-q1",
                    "kind": "concept",
                    "question": "What happens if you add a 4th variant to an `enum` and forget to handle it in a `match` (with no `_` wildcard)?",
                    "options": [
                        "Runtime panic",
                        "Compile-time error listing the missing variant",
                        "Silently returns `()`",
                        "Undefined behavior"
                    ],
                    "answer": 1,
                    "explanation": "Rust's exhaustive `match` catches unhandled variants at compile time."
                },
                {
                    "id": "rs-m03-q2",
                    "kind": "concept",
                    "question": "How much memory does `Option<&i32>` take on x86-64?",
                    "options": [
                        "16 bytes",
                        "8 bytes (null-pointer niche optimization represents `None` as 0!)",
                        "24 bytes",
                        "4 bytes"
                    ],
                    "answer": 1,
                    "explanation": "Because `&T` can never be null, Rust uses address `0` as `None` — zero extra tag byte!"
                },
                {
                    "id": "rs-m03-q3",
                    "kind": "predict",
                    "question": "What does `Some(5).map(|x| x * 3).unwrap_or(0)` evaluate to?",
                    "options": [
                        "0",
                        "5",
                        "15",
                        "Some(15)"
                    ],
                    "answer": 2,
                    "explanation": "`.map` transforms `Some(5)` into `Some(15)`, and `.unwrap_or(0)` extracts `15`."
                },
                {
                    "id": "rs-m03-q4",
                    "kind": "bug",
                    "question": "Why is a match with only None and Some(x) if x > 0 incomplete for Option<i32>?",
                    "options": [
                        "Guards require mut",
                        "Zero and negatives lack an arm",
                        "None must come last",
                        "Integers cannot match"
                    ],
                    "answer": 1,
                    "explanation": "The guard can reject a present integer."
                },
                {
                    "id": "rs-m03-q5",
                    "kind": "predict",
                    "question": "What does Some(\"x\").map(|s| s.parse::<u8>().ok()) yield?",
                    "options": [
                        "None",
                        "Some(0)",
                        "Some(None)",
                        "Err"
                    ],
                    "answer": 2,
                    "explanation": "map wraps the closure result even when that result is None."
                }
            ],
        },
        {
            "id": "rust-04-traits-generics",
            "order": 34,
            "language": "rust",
            "module": 4,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M4 · Traits, Generics, Monomorphization & `dyn Trait`",
            "summary": "Follow a method call from a trait contract to static and dynamic dispatch.",
            "body_md": r"""## Traits, Generics, Monomorphization & `dyn Trait`

Follow a method call from a trait contract to static and dynamic dispatch.

### 1. Specify behavior

**How can a formatter accept unrelated types?**

A trait names the operations a caller may rely on. Each implementation chooses its own representation.
A default method can reuse required methods through self. Implementors can override it.

**Step-by-step trace**

```text
  1. Label --> requires text(&self)
  2. Tag("io") --> impl Label
  3. width() --> self.text() --> "io"
  4. len() --> 2 bytes
```

```rust
fn main() {
    trait Label {
        fn text(&self) -> &str;
        fn width(&self) -> usize { self.text().len() }
    }
    struct Tag(String);
    impl Label for Tag {
        fn text(&self) -> &str { &self.0 }
    }
    println!("{}", Tag("io".into()).width()); // Output: 2
}
```

**Where is the returned text stored?**

The reference borrows the String inside Tag. Receiver lifetime elision connects the result to self.

**Try it.** Try a tag containing é. Byte length and screen width answer different questions.

### 2. Specialize a generic call

**What can a generic function assume about T?**

Only its bounds and implicit requirements are available during type checking.
Monomorphization specializes uses for concrete types. Optimization can inline or merge the resulting code.

**Step-by-step trace**

```text
  1. show<T: Display> --> type check once
  2. show(7_u8) --> T = u8 --> integer formatter
  3. show("ok") --> T = &str --> string formatter
  4. both --> String
```

```rust
fn main() {
    fn show<T: std::fmt::Display>(x: T) -> String {
        format!("[{x}]")
    }
    println!("{}", show(7_u8)); // Output: [7]
    println!("{}", show("ok")); // Output: [ok]
}
```

**Why can't the body call x.len()?**

Display promises formatting only. The integer call demonstrates why a length assumption would fail.

**Try it.** Pass a `Vec<u8>`. Switch the bound and format specifier to Debug and {:?} to support it.

### 3. Erase a concrete type

**How can one array hold references to both an integer and text?**

A trait object hides the concrete type behind a common interface. Its reference carries data and dispatch metadata.
The vtable supplies implementation-specific method entries. Treat this as a model, never a stable foreign ABI.

**Step-by-step trace**

```text
  1. items[0] --> [data --> 7, table --> u8 Display]
  2. items[1] --> [data --> text, table --> String Display]
  3. loop --> load relevant table entry
  4. call --> format matching value
```

```rust
fn main() {
    use std::fmt::Display;
    let n = 7_u8;
    let text = String::from("ok");
    let items: [&dyn Display; 2] = [&n, &text];
    println!("{} {}", items[0], items[1]); // Output: 7 ok
}
```

**Did erasure allocate a box?**

Both objects borrow existing values. `Box<dyn Trait>` is useful when the collection should own its elements.

**Try it.** Try replacing &dyn Display with &u8. The second item exposes the concrete type mismatch.

> **Famous Trap + Official Fix**
>
> A generic method such as `fn run<T>(&self, x: T)` prevents ordinary dynamic dispatch through that trait.
>
> Move the generic operation to an extension trait or add where Self: Sized to exclude that method from the object interface.

**Compare the choices**

| Interface | Concrete type | Ownership |
| --- | --- | --- |
| &T with T: Tool | Known per specialization | Borrowed |
| &dyn Tool | Erased | Borrowed |
| `Box<dyn Tool>` | Erased | Owned |

### 4. Real-World Systems — Tool registries

An IDE can store different text transforms in a registry. A tight loop over one known transform can keep its concrete type and expose more opportunities for inlining.

**Trace the starter before running it**

```text
  1. Upper --> exec_static --> run("rust")
  2. registry --> Box<dyn Tool>
  3. data --> Upper (zero-sized)
  4. vtable --> Upper::run
  5. run("phantom") --> owned String
```

**Why can both calls use the same implementation?**

The receiver type selects the implementation statically in one call and through object metadata in the other.

```rust
trait Tool {
    fn name(&self) -> &str;
    fn run(&self, input: &str) -> String;
}

struct Upper;
impl Tool for Upper {
    fn name(&self) -> &str {
        "upper"
    }
    fn run(&self, input: &str) -> String {
        input.to_uppercase()
    }
}

fn exec_static(t: &impl Tool, s: &str) -> String {
    t.run(s)
}

fn main() {
    let tools: Vec<Box<dyn Tool>> = vec![Box::new(Upper)];
    println!(
        "static={} | dyn={}",
        exec_static(&Upper, "rust"),
        tools[0].run("phantom")
    );
}
// Output: static=RUST | dyn=PHANTOM
```

**Run the experiment**

Implement a Lower tool and append it to the vector. Invoke index 1 with mixed-case text.

**Official Rust standard library reference**

| Type or method | Example | Purpose |
| --- | --- | --- |
| [`Display`](https://doc.rust-lang.org/std/fmt/trait.Display.html) | `format!("{x}")` | Format for readers. |
| [`Debug`](https://doc.rust-lang.org/std/fmt/trait.Debug.html) | `format!("{x:?}")` | Inspect diagnostic output. |
| [`From`](https://doc.rust-lang.org/std/convert/trait.From.html) | `String::from("a")` | Define an infallible conversion. |
| [`Into`](https://doc.rust-lang.org/std/convert/trait.Into.html) | `x.into()` | Convert using an inferred destination. |
| [`Box`](https://doc.rust-lang.org/std/boxed/struct.Box.html) | `Box::new(x)` | Own a value behind a pointer. |""",
            "builtins": [
                {
                    "name": "Display",
                    "signature": "format!(\"{x}\")",
                    "summary": "Format for readers."
                },
                {
                    "name": "Debug",
                    "signature": "format!(\"{x:?}\")",
                    "summary": "Inspect diagnostic output."
                },
                {
                    "name": "From",
                    "signature": "String::from(\"a\")",
                    "summary": "Define an infallible conversion."
                },
                {
                    "name": "Into",
                    "signature": "x.into()",
                    "summary": "Convert using an inferred destination."
                },
                {
                    "name": "Box",
                    "signature": "Box::new(x)",
                    "summary": "Own a value behind a pointer."
                }
            ],
            "starter": r"""trait Tool {
    fn name(&self) -> &str;
    fn run(&self, input: &str) -> String;
}

struct Upper;
impl Tool for Upper {
    fn name(&self) -> &str {
        "upper"
    }
    fn run(&self, input: &str) -> String {
        input.to_uppercase()
    }
}

fn exec_static(t: &impl Tool, s: &str) -> String {
    t.run(s)
}

fn main() {
    let tools: Vec<Box<dyn Tool>> = vec![Box::new(Upper)];
    println!(
        "static={} | dyn={}",
        exec_static(&Upper, "rust"),
        tools[0].run("phantom")
    );
}
""",
            "quiz": [
                {
                    "id": "rs-m04-q1",
                    "kind": "concept",
                    "question": "When do you need `Vec<Box<dyn Tool>>` instead of `Vec<T>` where `T: Tool`?",
                    "options": [
                        "When storing multiple DIFFERENT concrete types implementing `Tool` in the same `Vec`",
                        "Whenever you want faster code",
                        "Whenever a struct has strings",
                        "Never"
                    ],
                    "answer": 0,
                    "explanation": "A generic `Vec<T>` is homogeneous (one concrete type `T`). Trait objects `Box<dyn Tool>` allow heterogeneous collections."
                },
                {
                    "id": "rs-m04-q2",
                    "kind": "concept",
                    "question": "If you implement `From<A> for B`, what trait do you get automatically for free?",
                    "options": [
                        "Clone",
                        "Into<B> for A",
                        "Default",
                        "Display"
                    ],
                    "answer": 1,
                    "explanation": "The Rust stdlib has a blanket impl giving `Into<B> for A` whenever `From<A> for B` is implemented."
                },
                {
                    "id": "rs-m04-q3",
                    "kind": "concept",
                    "question": "What does a `&dyn Trait` reference contain in memory on x86-64?",
                    "options": [
                        "Only an 8-byte data pointer",
                        "16-byte fat pointer: 8-byte data pointer + 8-byte vtable pointer",
                        "A full copy of the object",
                        "A string name"
                    ],
                    "answer": 1,
                    "explanation": "Trait object references carry both the pointer to the instance data and the pointer to its trait vtable."
                },
                {
                    "id": "rs-m04-q4",
                    "kind": "predict",
                    "question": "What does show(42) return in section 2?",
                    "options": [
                        "42",
                        "[42]",
                        "Some(42)",
                        "Compilation error"
                    ],
                    "answer": 1,
                    "explanation": "Display inserts the decimal digits between literal brackets."
                },
                {
                    "id": "rs-m04-q5",
                    "kind": "bug",
                    "question": "Why does a Vec<Upper> reject a Lower that implements Tool?",
                    "options": [
                        "Missing Clone",
                        "Missing mut on Lower",
                        "The element type is fixed to Upper",
                        "Tools require threads"
                    ],
                    "answer": 2,
                    "explanation": "Use an enum or Box<dyn Tool> to represent both in one vector."
                }
            ],
        },
        {
            "id": "rust-05-result-errors",
            "order": 35,
            "language": "rust",
            "module": 5,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M5 · Error Handling with `Result<T, E>`, `?` & Custom Error Enums",
            "summary": "Design a configuration parser that distinguishes malformed input from policy failures.",
            "body_md": r"""## Error Handling with `Result<T, E>`, `?` & Custom Error Enums

Design a configuration parser that distinguishes malformed input from policy failures.

### 1. Separate syntax from policy

**Is 80 a malformed integer?**

Parsing into u16 accepts values from 0 through 65535. The application imposes a separate minimum.
Keep these checks ordered so an invalid number never reaches the policy branch.

**Step-by-step trace**

```text
  1. " 80 " --> trim --> "80"
  2. parse::<u16>() --> Ok(80)
  3. 80 < 1024 --> reject by policy
  4. "70000" --> parse --> Err before policy
```

```rust
fn main() {
    for raw in [" 80 ", "70000"] {
        let parsed = raw.trim().parse::<u16>();
        println!("{}", parsed.is_ok()); // Output: true then false
    }
}
```

**Why avoid parsing directly into a signed integer?**

A negative number is outside this representation. Choosing u16 puts that constraint into the conversion.

**Try it.** Try 65535 and 65536 to isolate the boundary independently of the application minimum.

### 2. Trace an early return

**What happens to a successful value at the question mark?**

For Result, success yields the inner value. Failure returns from the enclosing function with a converted error.
The return type determines the conversion target. Local owners still leave scope normally.

**Step-by-step trace**

```text
  1. "7" --> Ok(7) --> ? --> 7
  2. 7 --> widen --> 8 --> Ok(8)
  3. "?" --> Err(ParseIntError) --> ?
  4. return Err --> skip addition
```

```rust
fn main() {
    fn next(s: &str) -> Result<u16, std::num::ParseIntError> {
        let n = s.parse::<u8>()?;
        Ok(u16::from(n) + 1)
    }
    println!("{:?}", next("7")); // Output: Ok(8)
    println!("{}", next("?").is_err()); // Output: true
}
```

**Why widen before adding?**

The largest u8 is 255. The successor 256 fits in u16 and would overflow u8.

**Try it.** Replace ? with an explicit match that returns Err(e) on failure and binds n on success.

### 3. Preserve error categories

**How can a caller choose a recovery action without parsing English messages?**

Define an enum with one variant per decision. Use map_err to attach context at a boundary.
Keeping the original error inside a variant enables richer diagnostics later.

**Step-by-step trace**

```text
  1. raw --> parse --> Err(e) --> Fault::Syntax(e)
  2.              --> Ok(80) --> Fault::Low(80)
  3.              --> Ok(4317) --> success
  4. caller --> match category
```

```rust
fn main() {
    #[derive(Debug)]
    enum Fault { Syntax(std::num::ParseIntError), Low(u16) }
    fn check(s: &str) -> Result<u16, Fault> {
        let n = s.parse::<u16>().map_err(Fault::Syntax)?;
        if n < 1024 { return Err(Fault::Low(n)); }
        Ok(n)
    }
    println!("{:?}", check("80")); // Output: Err(Low(80))
}
```

**Which branch constructs Fault::Syntax?**

Only the failed parse invokes the constructor. A valid low number travels through the success path first.

**Try it.** Match Low(n) and suggest a value above the minimum. Print Syntax(e) using its Display implementation.

> **Famous Trap + Official Fix**
>
> Calling unwrap on a configuration field lets one typo terminate the entire load.
>
> Return Result and attach the field name with map_err. Use expect in tests when failure breaks a stated assumption.

**Compare the choices**

| Operation | Success | Failure |
| --- | --- | --- |
| map | Transform value | Preserve error |
| map_err | Preserve value | Transform error |
| and_then | Run fallible step | Short circuit |
| ok | Some | Discard reason |

### 4. Real-World Systems — Service configuration

A service can validate all endpoints before opening sockets. Collecting diagnostics per field lets an operator repair several mistakes in one edit.

**Trace the starter before running it**

```text
  1. 4317 --> parsed --> accepted
  2. 80 --> parsed --> below minimum
  3. abc --> syntax failure --> formatted error
  4. loop --> reports all three
  5. caller --> decides whether to start
```

**Why does the loop continue after 80?**

The early return exits parse_port only. main receives a Result and formats each outcome independently.

```rust
fn parse_port(s: &str) -> Result<u16, String> {
    let p: u16 = s.trim().parse().map_err(|e| format!("invalid int: {e}"))?;
    if p < 1024 {
        return Err(format!("privileged port {p}"));
    }
    Ok(p)
}

fn main() {
    for raw in ["4317", "80", "abc"] {
        println!("{raw} => {:?}", parse_port(raw));
    }
}
// Output: 4317 => Ok(4317)
// 80 => Err("privileged port 80")
// abc => Err("invalid int: invalid digit found in string")
```

**Run the experiment**

Add 1023 and 1024. Only the latter passes this application rule.

**Official Rust standard library reference**

| Type or method | Example | Purpose |
| --- | --- | --- |
| [`Result`](https://doc.rust-lang.org/std/result/enum.Result.html) | `Ok::<u16,String>(1)` | Carry success or failure. |
| [`parse`](https://doc.rust-lang.org/std/primitive.str.html#method.parse) | `s.parse::<u16>()` | Convert text into a chosen type. |
| [`ParseIntError`](https://doc.rust-lang.org/std/num/struct.ParseIntError.html) | `e.kind()` | Classify integer parse failures. |
| [`map_err`](https://doc.rust-lang.org/std/result/enum.Result.html#method.map_err) | `r.map_err(f)` | Translate errors only. |
| [`and_then`](https://doc.rust-lang.org/std/result/enum.Result.html#method.and_then) | `r.and_then(f)` | Chain fallible steps. |""",
            "builtins": [
                {
                    "name": "Result",
                    "signature": "Ok::<u16,String>(1)",
                    "summary": "Carry success or failure."
                },
                {
                    "name": "parse",
                    "signature": "s.parse::<u16>()",
                    "summary": "Convert text into a chosen type."
                },
                {
                    "name": "ParseIntError",
                    "signature": "e.kind()",
                    "summary": "Classify integer parse failures."
                },
                {
                    "name": "map_err",
                    "signature": "r.map_err(f)",
                    "summary": "Translate errors only."
                },
                {
                    "name": "and_then",
                    "signature": "r.and_then(f)",
                    "summary": "Chain fallible steps."
                }
            ],
            "starter": r"""fn parse_port(s: &str) -> Result<u16, String> {
    let p: u16 = s.trim().parse().map_err(|e| format!("invalid int: {e}"))?;
    if p < 1024 {
        return Err(format!("privileged port {p}"));
    }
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
                    "id": "rs-m05-q1",
                    "kind": "concept",
                    "question": "What does the `?` operator do when applied to an `Err(e)` inside a function returning `Result<T, MyErr>`?",
                    "options": [
                        "Panics and crashes the thread",
                        "Converts `e` via `From::from(e)` and immediately returns `Err(...)` from the function",
                        "Ignores the error",
                        "Retries once"
                    ],
                    "answer": 1,
                    "explanation": "`?` cleanly propagates errors up the call stack while running `From` conversion automatically."
                },
                {
                    "id": "rs-m05-q2",
                    "kind": "concept",
                    "question": "When IS `panic!` / `.expect(...)` appropriate in Rust?",
                    "options": [
                        "On every network timeout",
                        "For unrecoverable programmer bugs / broken invariants (or tests), NOT expected user/IO errors",
                        "Whenever parsing user input",
                        "Instead of `Option`"
                    ],
                    "answer": 1,
                    "explanation": "Use `Result` for expected failures (I/O, bad input); reserve `panic!` for violated invariants."
                },
                {
                    "id": "rs-m05-q3",
                    "kind": "predict",
                    "question": "What does `parse_port(\"80\")` return in the starter code?",
                    "options": [
                        "Ok(80)",
                        "Err(\"privileged port 80\")",
                        "Panic",
                        "None"
                    ],
                    "answer": 1,
                    "explanation": "`80` parses to `u16`, then fails the `p < 1024` guard and returns `Err(...)`."
                },
                {
                    "id": "rs-m05-q4",
                    "kind": "bug",
                    "question": "Why does parse::<u16>()? fail inside a function returning ()?",
                    "options": [
                        "Parsing needs mut",
                        "u16 lacks FromStr",
                        "The caller must be async",
                        "The function cannot propagate a Result error"
                    ],
                    "answer": 3,
                    "explanation": "Return a compatible Result or handle the failure locally."
                },
                {
                    "id": "rs-m05-q5",
                    "kind": "predict",
                    "question": "What is next(\"255\") in section 2?",
                    "options": [
                        "Ok(256)",
                        "Ok(0)",
                        "Err",
                        "Panic"
                    ],
                    "answer": 0,
                    "explanation": "The conversion widens 255 before adding one."
                }
            ],
        },
        {
            "id": "rust-06-iterators-closures",
            "order": 36,
            "language": "rust",
            "module": 6,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M6 · Zero-Cost Iterators, Closures (`Fn`/`FnMut`/`FnOnce`) & Fusion",
            "summary": "Pull values through an iterator and track ownership and closure state at every step.",
            "body_md": r"""## Zero-Cost Iterators, Closures (`Fn`/`FnMut`/`FnOnce`) & Fusion

Pull values through an iterator and track ownership and closure state at every step.

### 1. Choose the item type

**Do you need to keep the collection?**

iter lends shared references. iter_mut lends exclusive access to successive elements.
Consuming a vector transfers its elements to an owning iterator. Dropping it releases any remaining items.

**Step-by-step trace**

```text
  1. v --> [2,4]
  2. iter_mut --> &mut 2 --> 3
  3.          --> &mut 4 --> 5
  4. into_iter --> 3 then 5
```

```rust
fn main() {
    let mut v = vec![2, 4];
    for n in v.iter_mut() { *n += 1; }
    println!("{v:?}"); // Output: [3, 5]
    let total: i32 = v.into_iter().sum();
    println!("{total}"); // Output: 8
}
```

**Why is v printable halfway through?**

The mutable iteration has ended. The subsequent sum consumes the vector through into_iter.

**Try it.** Switch to v.iter().copied().sum() and print v again after summing.

### 2. Pull one output

**How many inputs must a filter inspect to produce two results?**

Adaptors build a pipeline. The consumer requests work from the last adaptor, which pulls from its upstream neighbor.
A filter may request multiple values for one output. A map runs once per value that reaches it.

**Step-by-step trace**

```text
  1. next --> 1 rejected --> 2 accepted --> 20
  2. next --> 3 rejected --> 4 accepted --> 40
  3. take(2) --> stop
  4. 5 and 6 --> never requested
```

```rust
fn main() {
    let mut seen = 0;
    let out: Vec<_> = (1..=6)
        .inspect(|_| seen += 1)
        .filter(|n| n % 2 == 0)
        .map(|n| n * 10)
        .take(2)
        .collect();
    println!("{out:?} {seen}"); // Output: [20, 40] 4
}
```

**Why does seen exceed the output length?**

inspect counts upstream pulls including rejected items. No intermediate vector is needed between stages.

**Try it.** Move inspect below filter. Only accepted values increment the counter, giving two.

### 3. Inspect the closure environment

**Does move force a closure to be callable only once?**

Capture mode determines how values enter the closure. The body determines how callers can invoke it.
Reading supports Fn, modifying captured state may require FnMut, and moving a captured owner out can require FnOnce.

**Step-by-step trace**

```text
  1. name --> move --> closure {name}
  2. call 1 --> borrow name --> len 3
  3. call 2 --> borrow name --> len 3
  4. drop closure --> free name
```

```rust
fn main() {
    let name = String::from("log");
    let size = move || name.len();
    println!("{} {}", size(), size()); // Output: 3 3
    let consume = move || drop(size);
    consume();
}
```

**Why can size run twice?**

The body borrows the captured owner on each call. consume instead transfers size to drop.

**Try it.** Call consume again and read the diagnostic. The closure has already given away its environment.

> **Famous Trap + Official Fix**
>
> Creating a map for its side effects and discarding it leaves the closure uncalled.
>
> Use a for loop or for_each for effects. Use collect when the transformed values must survive.

**Compare the choices**

| Consumer | Demand | Storage |
| --- | --- | --- |
| next | One output | Iterator state |
| take(2).count() | At most two outputs | Counter |
| sum | Until exhaustion | Accumulator |
| collect into Vec | Until exhaustion | Output buffer |

### 4. Real-World Systems — Telemetry processing

A telemetry reader can compute adjacent sample deltas in a single pass over a slice. Pipeline fusion avoids temporary collections between steps, though generated machine code depends on optimization.

**Trace the starter before running it**

```text
  1. [10,25] --> 15
  2.    [25,30] --> 5
  3.       [30,45] --> 15
  4.          [45,50] --> 5
  5. 2² + 4² + ... + 20² --> 1540
```

**Why are there four differences for five readings?**

Each window shares its last element with the next window. The final reading cannot start another pair.

```rust
fn main() {
    let nums = vec![10, 25, 30, 45, 50];
    let diffs: Vec<i32> = nums.windows(2).map(|w| w[1] - w[0]).collect();
    let even_sq: i64 = (1..=20).filter(|x| x % 2 == 0).map(|x| x * x).sum();
    println!("diffs={diffs:?} | even_sq_sum={even_sq}");
}
// Output: diffs=[15, 5, 15, 5] | even_sq_sum=1540
```

**Run the experiment**

Replace windows(2) with chunks_exact(2). Predict which pairs disappear and which sample remains unused.

**Official Rust standard library reference**

| Type or method | Example | Purpose |
| --- | --- | --- |
| [`next`](https://doc.rust-lang.org/std/iter/trait.Iterator.html#method.next) | `it.next()` | Request one optional item. |
| [`filter`](https://doc.rust-lang.org/std/iter/trait.Iterator.html#method.filter) | `it.filter(p)` | Keep matching elements. |
| [`map`](https://doc.rust-lang.org/std/iter/trait.Iterator.html#method.map) | `it.map(f)` | Transform each yielded element. |
| [`windows`](https://doc.rust-lang.org/std/primitive.slice.html#method.windows) | `xs.windows(2)` | Borrow overlapping regions. |
| [`FnMut`](https://doc.rust-lang.org/std/ops/trait.FnMut.html) | `f(x)` | Permit mutable closure state. |
| [`collect`](https://doc.rust-lang.org/std/iter/trait.Iterator.html#method.collect) | `it.collect::<Vec<_>>()` | Materialize results. |""",
            "builtins": [
                {
                    "name": "next",
                    "signature": "it.next()",
                    "summary": "Request one optional item."
                },
                {
                    "name": "filter",
                    "signature": "it.filter(p)",
                    "summary": "Keep matching elements."
                },
                {
                    "name": "map",
                    "signature": "it.map(f)",
                    "summary": "Transform each yielded element."
                },
                {
                    "name": "windows",
                    "signature": "xs.windows(2)",
                    "summary": "Borrow overlapping regions."
                },
                {
                    "name": "FnMut",
                    "signature": "f(x)",
                    "summary": "Permit mutable closure state."
                },
                {
                    "name": "collect",
                    "signature": "it.collect::<Vec<_>>()",
                    "summary": "Materialize results."
                }
            ],
            "starter": r"""fn main() {
    let nums = vec![10, 25, 30, 45, 50];
    let diffs: Vec<i32> = nums.windows(2).map(|w| w[1] - w[0]).collect();
    let even_sq: i64 = (1..=20).filter(|x| x % 2 == 0).map(|x| x * x).sum();
    println!("diffs={diffs:?} | even_sq_sum={even_sq}");
}
""",
            "quiz": [
                {
                    "id": "rs-m06-q1",
                    "kind": "concept",
                    "question": "Why does `nums.iter().map(|x| x * 2);` produce a compiler warning in Rust?",
                    "options": [
                        "`map` is deprecated",
                        "Iterators are lazy — without a consumer like `.collect()` or `.sum()`, it does ZERO work!",
                        "Missing `mut`",
                        "Closures need explicit types"
                    ],
                    "answer": 1,
                    "explanation": "Iterator adaptors only build a state machine; nothing runs until a consuming method pulls items."
                },
                {
                    "id": "rs-m06-q2",
                    "kind": "concept",
                    "question": "For an owned Vec<T> named v, how do v.into_iter() and v.iter() differ?",
                    "options": [
                        "`into_iter()` yields owned `T` (consuming `v`); `iter()` yields shared references `&T`",
                        "They are identical",
                        "`iter()` consumes `v`",
                        "`into_iter()` yields `&mut T`"
                    ],
                    "answer": 0,
                    "explanation": "Use `.iter()` to keep `v` intact, `.iter_mut()` to edit in place, and `.into_iter()` to transfer ownership."
                },
                {
                    "id": "rs-m06-q3",
                    "kind": "predict",
                    "question": "What does `[1, 2, 3, 4].windows(2).count()` return?",
                    "options": [
                        "2",
                        "3",
                        "4",
                        "1"
                    ],
                    "answer": 1,
                    "explanation": "Overlapping 2-element windows are `[1,2]`, `[2,3]`, `[3,4]` → count is `3`."
                },
                {
                    "id": "rs-m06-q4",
                    "kind": "bug",
                    "question": "Why can a closure that calls drop(captured_string) fail on its second call?",
                    "options": [
                        "drop needs a reference",
                        "It moved out its capture",
                        "Closures always run once",
                        "Strings cannot be captured"
                    ],
                    "answer": 1,
                    "explanation": "Giving away the owner makes this closure FnOnce only."
                },
                {
                    "id": "rs-m06-q5",
                    "kind": "predict",
                    "question": "How many upstream items does the section 2 pipeline inspect with take(1)?",
                    "options": [
                        "0",
                        "1",
                        "2",
                        "6"
                    ],
                    "answer": 2,
                    "explanation": "The filter rejects 1 before accepting 2."
                }
            ],
        },
        {
            "id": "rust-07-smart-pointers",
            "order": 37,
            "language": "rust",
            "module": 7,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M7 · Smart Pointers: `Box`, `Rc`, `Arc`, `RefCell` & `Mutex`",
            "summary": "Separate allocation, shared ownership and permission to mutate a shared value.",
            "body_md": r"""## Smart Pointers: `Box`, `Rc`, `Arc`, `RefCell` & `Mutex`

Separate allocation, shared ownership and permission to mutate a shared value.

### 1. Bound recursive storage

**How large would a node be if it contained another full node?**

Embedding the next node directly repeats the size calculation forever. Indirection gives the link a known size.
A Box owns its target. Moving the box transfers the link while the allocated node stays in place.

**Step-by-step trace**

```text
  1. head --> Node {1, Some(link)}
  2. link --> Box<Node> --> heap allocation
  3. heap --> Node {2, None}
  4. None --> stop traversal
```

```rust
fn main() {
    struct Node { value: i32, next: Option<Box<Node>> }
    let tail = Node { value: 2, next: None };
    let head = Node { value: 1, next: Some(Box::new(tail)) };
    println!("{}", head.value); // Output: 1
    println!("{}", head.next.as_ref().unwrap().value); // Output: 2
}
```

**Why does the size calculation terminate?**

The link has a fixed representation for a sized Node. None terminates the runtime chain.

**Try it.** Set next to None and replace unwrap with map. Print the optional value using Debug.

### 2. Count owners

**Can an observer remember an object without keeping it alive?**

Rc stores a shared payload with a non-atomic strong count. Cloning the handle increments that count.
Weak observers can attempt to upgrade. The payload is dropped when the last strong owner leaves.

**Step-by-step trace**

```text
  1. a --> [strong 1, text]
  2. b --> [strong 2, text] <-- weak observer
  3. drop(a) --> strong 1
  4. drop(b) --> strong 0 --> payload gone
```

```rust
fn main() {
    use std::rc::Rc;
    let a = Rc::new(String::from("log"));
    let observer = Rc::downgrade(&a);
    let b = Rc::clone(&a);
    drop(a);
    println!("{}", Rc::strong_count(&b)); // Output: 1
    drop(b);
    println!("{}", observer.upgrade().is_some()); // Output: false
}
```

**What remains after b disappears?**

The weak handle keeps bookkeeping storage available until it too is released. It cannot resurrect the payload.

**Try it.** Keep a alive until the last print. The upgrade now succeeds and creates another strong handle.

### 3. Check access at runtime

**What if several owners need to edit the same list?**

RefCell offers interior mutability on one thread. Each borrow returns a guard whose lifetime controls access.
try_borrow_mut reports conflicts as errors. borrow_mut panics on the same conflict.

**Step-by-step trace**

```text
  1. cell [4] --> readers 0
  2. borrow --> readers 1
  3. try_borrow_mut --> denied
  4. drop(reader) --> idle --> writer allowed
```

```rust
fn main() {
    use std::cell::RefCell;
    let cell = RefCell::new(4);
    let reader = cell.borrow();
    println!("{}", cell.try_borrow_mut().is_err()); // Output: true
    drop(reader);
    *cell.borrow_mut() += 1;
    println!("{}", cell.borrow()); // Output: 5
}
```

**Why explicitly drop reader?**

A named guard has a destructor. Even after the last read its runtime loan can persist to scope exit.

**Try it.** Wrap the read in a smaller block and remove drop. The closing brace releases the guard.

> **Famous Trap + Official Fix**
>
> Strong parent and child links can create an Rc cycle. Neither count reaches zero when external handles disappear.
>
> Use Weak for a non-owning back edge and handle None after upgrade. For cross-thread edits consider `Arc<Mutex<T>>`.

**Compare the choices**

| Wrapper | Ownership | Access control |
| --- | --- | --- |
| `Box<T>` | Single | Static borrowing |
| `Rc<T>` | Shared locally | Shared reads |
| `RefCell<T>` | Owns T | Runtime loans |
| `Arc<Mutex<T>>` | Shared across threads for Send T | Lock guard |

### 4. Real-World Systems — Shared editor state

An editor can share a local change log between panels. Each callback should release its write guard before invoking another callback that may read the log.

**Trace the starter before running it**

```text
  1. root --> Rc allocation --> RefCell --> Vec
  2. clone A --> strong 2
  3. clone B --> strong 3
  4. A writes step1 --> guard dropped
  5. B writes step2 --> guard dropped
```

**How many vectors exist after both clones?**

All three handles reach one cell containing one vector. The two strings are separate elements inside it.

```rust
use std::cell::RefCell;
use std::rc::Rc;

fn main() {
    let shared_log = Rc::new(RefCell::new(Vec::<String>::new()));
    let worker_a = Rc::clone(&shared_log);
    let worker_b = Rc::clone(&shared_log);
    worker_a.borrow_mut().push("step1".into());
    worker_b.borrow_mut().push("step2".into());
    println!(
        "strong_count={} | log={:?}",
        Rc::strong_count(&shared_log),
        shared_log.borrow()
    );
}
// Output: strong_count=3 | log=["step1", "step2"]
```

**Run the experiment**

Drop worker_a before printing. The count falls to two and both entries remain.

**Official Rust standard library reference**

| Type or method | Example | Purpose |
| --- | --- | --- |
| [`Box`](https://doc.rust-lang.org/std/boxed/struct.Box.html) | `Box::new(node)` | Own a recursive link. |
| [`Rc`](https://doc.rust-lang.org/std/rc/struct.Rc.html) | `Rc::clone(&a)` | Share local ownership. |
| [`Weak`](https://doc.rust-lang.org/std/rc/struct.Weak.html) | `weak.upgrade()` | Attempt to regain ownership. |
| [`RefCell`](https://doc.rust-lang.org/std/cell/struct.RefCell.html) | `cell.try_borrow_mut()` | Request exclusive access. |
| [`Arc`](https://doc.rust-lang.org/std/sync/struct.Arc.html) | `Arc::clone(&a)` | Share with atomic counting. |
| [`Mutex`](https://doc.rust-lang.org/std/sync/struct.Mutex.html) | `lock.lock()` | Acquire protected access. |""",
            "builtins": [
                {
                    "name": "Box",
                    "signature": "Box::new(node)",
                    "summary": "Own a recursive link."
                },
                {
                    "name": "Rc",
                    "signature": "Rc::clone(&a)",
                    "summary": "Share local ownership."
                },
                {
                    "name": "Weak",
                    "signature": "weak.upgrade()",
                    "summary": "Attempt to regain ownership."
                },
                {
                    "name": "RefCell",
                    "signature": "cell.try_borrow_mut()",
                    "summary": "Request exclusive access."
                },
                {
                    "name": "Arc",
                    "signature": "Arc::clone(&a)",
                    "summary": "Share with atomic counting."
                },
                {
                    "name": "Mutex",
                    "signature": "lock.lock()",
                    "summary": "Acquire protected access."
                }
            ],
            "starter": r"""use std::cell::RefCell;
use std::rc::Rc;

fn main() {
    let shared_log = Rc::new(RefCell::new(Vec::<String>::new()));
    let worker_a = Rc::clone(&shared_log);
    let worker_b = Rc::clone(&shared_log);
    worker_a.borrow_mut().push("step1".into());
    worker_b.borrow_mut().push("step2".into());
    println!(
        "strong_count={} | log={:?}",
        Rc::strong_count(&shared_log),
        shared_log.borrow()
    );
}
""",
            "quiz": [
                {
                    "id": "rs-m07-q1",
                    "kind": "concept",
                    "question": "Why use `Arc<T>` instead of `Rc<T>` for shared ownership across threads when T is Send and Sync?",
                    "options": [
                        "`Rc` uses a non-atomic reference count (fast for 1 thread, data race across threads); `Arc` uses atomic ops",
                        "`Rc` is read-only",
                        "`Arc` is faster",
                        "They are the same type"
                    ],
                    "answer": 0,
                    "explanation": "The compiler checks the `Send`/`Sync` marker traits — `Rc` omits them so you can never create a refcount data race!"
                },
                {
                    "id": "rs-m07-q2",
                    "kind": "bug",
                    "question": "What happens if you hold two simultaneous `.borrow_mut()` guards on the same `RefCell`?",
                    "options": [
                        "Compile error",
                        "Runtime `panic!` (RefCell enforces Rust's aliasing rule dynamically)",
                        "Data race",
                        "Silently queues the second borrow"
                    ],
                    "answer": 1,
                    "explanation": "`RefCell` checks borrowing at runtime and panics cleanly instead of allowing UB."
                },
                {
                    "id": "rs-m07-q3",
                    "kind": "concept",
                    "question": "Why does a recursive `enum List { Cons(i32, Box<List>), Nil }` require `Box`?",
                    "options": [
                        "A boxed link has a fixed size for a sized target",
                        "Enums cannot contain ints",
                        "`Box` makes recursion faster",
                        "Required by `Drop`"
                    ],
                    "answer": 0,
                    "explanation": "Indirection breaks the recursive size equation. Pointer width depends on the target."
                },
                {
                    "id": "rs-m07-q4",
                    "kind": "predict",
                    "question": "One Rc has two clones and one Weak. Drop one clone. What is the strong count?",
                    "options": [
                        "0",
                        "1",
                        "2",
                        "3"
                    ],
                    "answer": 2,
                    "explanation": "The original and remaining clone each contribute one."
                },
                {
                    "id": "rs-m07-q5",
                    "kind": "concept",
                    "question": "Which link lets a child observe its parent without keeping it alive?",
                    "options": [
                        "Weak",
                        "Box",
                        "Rc clone",
                        "Owned parent value"
                    ],
                    "answer": 0,
                    "explanation": "Weak does not contribute to the strong count."
                }
            ],
        },
        {
            "id": "rust-08-concurrency",
            "order": 38,
            "language": "rust",
            "module": 8,
            "day": 3,
            "sprint_minutes": 30,
            "title": "M8 · Fearless Concurrency: `thread::scope`, Channels (`mpsc`) & `Send`/`Sync`",
            "summary": "Prove a worker's inputs remain valid and its output stream eventually closes.",
            "body_md": r"""## Fearless Concurrency: `thread::scope`, Channels (`mpsc`) & `Send`/`Sync`

Prove a worker's inputs remain valid and its output stream eventually closes.

### 1. Borrow across a join

**Can a thread read a local array without taking ownership?**

A scoped worker finishes before its scope returns. Data outside that scope can therefore supply borrowed inputs.
Send permits transfer across threads. Sync means a shared reference can be sent safely.

**Step-by-step trace**

```text
  1. parent --> data [3,4]
  2. scope opens --> worker borrows data
  3. worker --> sum 7 --> join
  4. scope closes --> parent still owns data
```

```rust
fn main() {
    let data = [3, 4];
    let n = std::thread::scope(|s| {
        let job = s.spawn(|| data.iter().sum::<i32>());
        job.join().unwrap()
    });
    println!("{n} {data:?}"); // Output: 7 [3, 4]
}
```

**What does join return if the worker panics?**

The handle yields an error containing the panic payload. This example unwraps because the calculation is fixed.

**Try it.** Change sum to product and predict the joined value. The parent still owns both numbers.

### 2. Serialize an update

**How do two workers increment one counter without losing an update?**

Mutex protects the value behind a lock. A successful lock returns a guard that unlocks on drop.
Keep the read and the write under one guard. Separate critical sections could both read the same old value.

**Step-by-step trace**

```text
  1. worker A --> lock --> 0 + 1 --> release
  2. worker B --> wait --> lock
  3. worker B --> 1 + 1 --> release
  4. join both --> read 2
```

```rust
fn main() {
    use std::sync::Mutex;
    let count = Mutex::new(0);
    std::thread::scope(|s| {
        for _ in 0..2 {
            s.spawn(|| { *count.lock().unwrap() += 1; });
        }
    });
    println!("{}", *count.lock().unwrap()); // Output: 2
}
```

**Must A acquire the lock first?**

Either order produces two. A panic while holding the guard can poison the lock, so production callers need a recovery policy.

**Try it.** Spawn four workers and predict the value. Count completed critical sections independently of scheduling.

### 3. Recognize stream termination

**How can the collector tell silence from completion?**

An empty queue can still receive messages while a sender exists. recv waits in that case.
After the last sender drops, queued values remain readable. A drained disconnected receiver signals completion.

**Step-by-step trace**

```text
  1. tx and copy --> queue []
  2. send 9 --> queue [9]
  3. drop both --> closed [9]
  4. recv --> 9 --> next recv returns Err
```

```rust
fn main() {
    use std::sync::mpsc;
    let (tx, rx) = mpsc::channel();
    let copy = tx.clone();
    copy.send(9).unwrap();
    drop(tx);
    drop(copy);
    println!("{}", rx.recv().unwrap()); // Output: 9
    println!("{}", rx.recv().is_err()); // Output: true
}
```

**Which operation could wait if copy remained alive?**

The second recv would wait for another message or disconnection. A retained idle sender can stall the collector.

**Try it.** Use try_recv before dropping copy and after reading 9. Compare Empty with Disconnected.

> **Famous Trap + Official Fix**
>
> Joining producers before draining a bounded channel can deadlock when a send waits for free capacity.
>
> Drain concurrently or provide enough capacity for a proven upper bound. Drop unused senders before waiting for end of stream.

**Compare the choices**

| Primitive | Waits for | Useful when |
| --- | --- | --- |
| join | Worker exit | One result |
| Mutex | Exclusive access | Shared state |
| channel | Message on receive | Independent producers |
| sync_channel | Capacity on send | Backpressure |

### 4. Real-World Systems — Build workers

A build coordinator can collect one report per compiler worker. Attach task IDs when presentation order matters because worker completion order varies.

**Trace the starter before running it**

```text
  1. 10 --> 100  --> queue
  2. 20 --> 400  --> queue
  3. 30 --> 900  --> queue
  4. 40 --> 1600 --> queue
  5. drain --> sum 3000
```

**Why can this starter wait for joins before receiving?**

The channel has no fixed capacity and only four messages. All sends can complete while the receiver remains idle.

```rust
use std::sync::mpsc;
use std::thread;

fn main() {
    let data = vec![10, 20, 30, 40];
    let (tx, rx) = mpsc::channel();
    thread::scope(|s| {
        for &chunk in &data {
            let tx_i = tx.clone();
            s.spawn(move || {
                tx_i.send(chunk * chunk).unwrap();
            });
        }
        drop(tx); // close original sender so rx terminates!
    });
    let sum: i32 = rx.iter().sum();
    println!("Parallel squares sum={sum}");
}
// Output: Parallel squares sum=3000
```

**Run the experiment**

Change the reduction to collect into a vector and sort it before comparing runs.

**Official Rust standard library reference**

| Type or method | Example | Purpose |
| --- | --- | --- |
| [`scope`](https://doc.rust-lang.org/std/thread/fn.scope.html) | `thread::scope(f)` | Bound worker lifetimes. |
| [`Send`](https://doc.rust-lang.org/std/marker/trait.Send.html) | `T: Send` | Permit transfer across threads. |
| [`Sync`](https://doc.rust-lang.org/std/marker/trait.Sync.html) | `T: Sync` | Permit sharing through references. |
| [`Mutex`](https://doc.rust-lang.org/std/sync/struct.Mutex.html) | `m.lock()` | Protect shared updates. |
| [`channel`](https://doc.rust-lang.org/std/sync/mpsc/fn.channel.html) | `mpsc::channel()` | Create an unbounded queue. |
| [`recv`](https://doc.rust-lang.org/std/sync/mpsc/struct.Receiver.html#method.recv) | `rx.recv()` | Wait for data or closure. |""",
            "builtins": [
                {
                    "name": "scope",
                    "signature": "thread::scope(f)",
                    "summary": "Bound worker lifetimes."
                },
                {
                    "name": "Send",
                    "signature": "T:Send",
                    "summary": "Permit transfer across threads."
                },
                {
                    "name": "Sync",
                    "signature": "T:Sync",
                    "summary": "Permit sharing through references."
                },
                {
                    "name": "Mutex",
                    "signature": "m.lock()",
                    "summary": "Protect shared updates."
                },
                {
                    "name": "channel",
                    "signature": "mpsc::channel()",
                    "summary": "Create an unbounded queue."
                },
                {
                    "name": "recv",
                    "signature": "rx.recv()",
                    "summary": "Wait for data or closure."
                }
            ],
            "starter": r"""use std::sync::mpsc;
use std::thread;

fn main() {
    let data = vec![10, 20, 30, 40];
    let (tx, rx) = mpsc::channel();
    thread::scope(|s| {
        for &chunk in &data {
            let tx_i = tx.clone();
            s.spawn(move || {
                tx_i.send(chunk * chunk).unwrap();
            });
        }
        drop(tx); // close original sender so rx terminates!
    });
    let sum: i32 = rx.iter().sum();
    println!("Parallel squares sum={sum}");
}
""",
            "quiz": [
                {
                    "id": "rs-m08-q1",
                    "kind": "concept",
                    "question": "How does `Mutex<T>` connect a lock with the value it protects?",
                    "options": [
                        "Mutex<T> stores T and provides guarded shared access",
                        "Rust mutexes never deadlock",
                        "Rust mutexes are lock-free",
                        "No difference"
                    ],
                    "answer": 0,
                    "explanation": "Shared access to the protected value goes through a guard. A unique owner can also use get_mut."
                },
                {
                    "id": "rs-m08-q2",
                    "kind": "bug",
                    "question": "Why did the starter code call `drop(tx)` after cloning `tx` for worker threads?",
                    "options": [
                        "To save RAM",
                        "`rx.iter()` blocks until ALL `Sender` clones are dropped — leaving the original `tx` alive would hang forever!",
                        "Compiler requires it",
                        "To flush stdout"
                    ],
                    "answer": 1,
                    "explanation": "A channel only closes when every `Sender` handle is dropped."
                },
                {
                    "id": "rs-m08-q3",
                    "kind": "concept",
                    "question": "What advantage does `std::thread::scope` have over `std::thread::spawn`?",
                    "options": [
                        "Scoped threads can borrow local stack variables without `Arc` or `'static` because all threads join before `scope` exits",
                        "Scoped threads run on the GPU",
                        "Scoped threads ignore panics",
                        "It uses zero OS threads"
                    ],
                    "answer": 0,
                    "explanation": "The guaranteed join barrier proves borrows remain valid for the threads' entire lifetime."
                },
                {
                    "id": "rs-m08-q4",
                    "kind": "predict",
                    "question": "Two workers send 3 and 7 once each. After closure what does sum return?",
                    "options": [
                        "3",
                        "7",
                        "10",
                        "Order dependent"
                    ],
                    "answer": 2,
                    "explanation": "Both messages are drained and integer addition here is order independent."
                },
                {
                    "id": "rs-m08-q5",
                    "kind": "bug",
                    "question": "A zero-capacity sync_channel sender is joined before anyone receives. Why can it hang?",
                    "options": [
                        "Send waits for a receiver",
                        "The message is copied",
                        "Join drops the queue",
                        "Zero capacity discards data"
                    ],
                    "answer": 0,
                    "explanation": "A rendezvous needs a matching receive while the sender is running."
                }
            ],
        },
        {
            "id": "rust-09-async-macros",
            "order": 39,
            "language": "rust",
            "module": 9,
            "day": 3,
            "sprint_minutes": 30,
            "title": "M9 · Declarative Macros (`macro_rules!`) & Async `Future` State Machines",
            "summary": "Distinguish syntax expansion from execution and step through a suspended computation.",
            "body_md": r"""## Declarative Macros (`macro_rules!`) & Async `Future` State Machines

Distinguish syntax expansion from execution and step through a suspended computation.

### 1. Expand a syntax pattern

**Can a helper accept a variable number of expressions?**

macro_rules! matches token patterns and emits syntax. The expanded program still undergoes ordinary type checking.
The plus repetition requires at least one input. The optional comma accepts a trailing separator.

**Step-by-step trace**

```text
  1. call --> total!(2, 3 * 4,)
  2. match --> expr 2 and expr 3 * 4
  3. expand --> 0 + (2) + (3 * 4)
  4. evaluate --> 14
```

```rust
fn main() {
    macro_rules! total {
        ($($x:expr),+ $(,)?) => {
            0 $(+ ($x))+
        };
    }
    println!("{}", total!(2, 3 * 4,)); // Output: 14
}
```

**How often is each expression evaluated?**

Each capture appears once per repetition in the expansion. Duplicating a capture could repeat side effects.

**Try it.** Call total!() with no arguments. The matcher rejects it before arithmetic is type checked.

### 2. Construct a future

**When does the body of an async function begin?**

Calling an async function evaluates arguments and places them into a future. Execution of its body requires polling.
Dropping an unpolled future releases its owned inputs. No background thread is created by the call.

**Step-by-step trace**

```text
  1. String [job] --> call work
  2. future [initial, owns job]
  3. no poll --> body untouched
  4. drop --> release job
```

```rust
fn main() {
    async fn work(label: String) {
        println!("running {label}");
    }
    let task = work(String::from("job"));
    println!("created"); // Output: created
    drop(task);
    println!("dropped"); // Output: dropped
}
```

**Why is running absent?**

There was no poll. An executor normally drives a top-level future and nested await expressions poll child futures.

**Try it.** Move a print into the argument expression before constructing the String. It runs immediately at the call site.

### 3. Read the poll contract

**What must a scheduler learn from one poll?**

Ready carries the output. Pending yields control and the operation must arrange a wake when progress becomes possible.
Pin supports address-sensitive state across polls. A Context gives access to the task's waker.

**Step-by-step trace**

```text
  1. poll --> child Pending --> save state
  2. event --> wake --> schedule again
  3. poll --> child Ready(7)
  4. resume --> return Ready(8)
```

```rust
fn main() {
    use std::future::{ready, Future};
    use std::task::{Context, Waker};
    let mut task = Box::pin(async { ready(7).await + 1 });
    let mut cx = Context::from_waker(Waker::noop());
    println!("{:?}", task.as_mut().poll(&mut cx)); // Output: Ready(8)
}
```

**Why does the code skip the suspended state in the diagram?**

ready immediately returns its value. The diagram shows the longer path for a child that has to wait.

**Try it.** Replace ready(7) with `std::future::pending::<i32>()`. A single poll reports Pending. A noop waker cannot drive real scheduling.

> **Famous Trap + Official Fix**
>
> Holding a synchronous MutexGuard across await can block a worker needed to resume the lock holder. The future may also fail a Send bound.
>
> Copy or clone the needed data inside a small lock scope. Release the guard before awaiting the next operation.

**Compare the choices**

| Stage | Input | Result |
| --- | --- | --- |
| Macro expansion | Tokens | Rust syntax |
| Async call | Arguments | Future |
| Poll | Pinned future and context | Pending or Ready |
| Wake | Task handle | Request another poll |

### 4. Real-World Systems — Service routing

A service can expand a route table at compile time and populate the map at runtime. A request handler can copy a port before suspending for network I/O.

**Trace the starter before running it**

```text
  1. str_map! --> capture two key/value pairs
  2. expand --> create map and insert twice
  3. run --> ide maps to 4317
  4. run --> ollama maps to 11434
  5. lookup --> print in explicit order
```

**Why print individual entries?**

HashMap traversal order is unspecified. Looking up named keys gives the demonstration predictable output.

```rust
use std::collections::HashMap;

macro_rules! str_map {
    ($($k:expr => $v:expr),* $(,)?) => {{
        let mut m = HashMap::new();
        $( m.insert($k, $v); )*
        m
    }};
}

fn main() {
    let ports = str_map! { "ide" => 4317, "ollama" => 11434 };
    println!("ide={} ollama={}", ports["ide"], ports["ollama"]);
}
// Output: ide=4317 ollama=11434
```

**Run the experiment**

Insert a second ide entry with value 5000. The later insertion replaces the earlier value.

**Official Rust standard library reference**

| Type or method | Example | Purpose |
| --- | --- | --- |
| [`HashMap`](https://doc.rust-lang.org/std/collections/struct.HashMap.html) | `HashMap::new()` | Allocate a map handle. |
| [`insert`](https://doc.rust-lang.org/std/collections/struct.HashMap.html#method.insert) | `m.insert(k,v)` | Replace a key's old value. |
| [`Future`](https://doc.rust-lang.org/std/future/trait.Future.html) | `f.poll(cx)` | Attempt progress. |
| [`Pin`](https://doc.rust-lang.org/std/pin/struct.Pin.html) | `Box::pin(f)` | Pin a heap-owned future. |
| [`Poll`](https://doc.rust-lang.org/std/task/enum.Poll.html) | `Poll::Ready(8)` | Report completion or suspension. |
| [`Waker`](https://doc.rust-lang.org/std/task/struct.Waker.html) | `w.wake()` | Request another poll. |""",
            "builtins": [
                {
                    "name": "HashMap",
                    "signature": "HashMap::new()",
                    "summary": "Allocate a map handle."
                },
                {
                    "name": "insert",
                    "signature": "m.insert(k,v)",
                    "summary": "Replace a key's old value."
                },
                {
                    "name": "Future",
                    "signature": "f.poll(cx)",
                    "summary": "Attempt progress."
                },
                {
                    "name": "Pin",
                    "signature": "Box::pin(f)",
                    "summary": "Pin a heap-owned future."
                },
                {
                    "name": "Poll",
                    "signature": "Poll::Ready(8)",
                    "summary": "Report completion or suspension."
                },
                {
                    "name": "Waker",
                    "signature": "w.wake()",
                    "summary": "Request another poll."
                }
            ],
            "starter": r"""use std::collections::HashMap;

macro_rules! str_map {
    ($($k:expr => $v:expr),* $(,)?) => {{
        let mut m = HashMap::new();
        $( m.insert($k, $v); )*
        m
    }};
}

fn main() {
    let ports = str_map! { "ide" => 4317, "ollama" => 11434 };
    println!("ide={} ollama={}", ports["ide"], ports["ollama"]);
}
""",
            "quiz": [
                {
                    "id": "rs-m09-q1",
                    "kind": "concept",
                    "question": "In Rust, what happens when you call an `async fn` without `.await`ing or spawning it?",
                    "options": [
                        "It immediately starts executing in the background",
                        "Nothing executes — Rust Futures are lazy and only advance when polled",
                        "It blocks the main thread",
                        "It panics"
                    ],
                    "answer": 1,
                    "explanation": "Rust Futures are pull/poll-based; they do zero work until polled by `.await` or an executor like Tokio."
                },
                {
                    "id": "rs-m09-q2",
                    "kind": "concept",
                    "question": "How do Rust `macro_rules!` differ from C `#define` macros?",
                    "options": [
                        "They match token patterns and syntax fragments with mixed-site hygiene",
                        "Rust macros run at runtime",
                        "C macros are type-checked",
                        "No difference"
                    ],
                    "answer": 0,
                    "explanation": "Fragments such as expr are parsed as expressions. Macro-local bindings can be kept distinct from caller locals."
                },
                {
                    "id": "rs-m09-q3",
                    "kind": "concept",
                    "question": "Why should you avoid holding a `std::sync::MutexGuard` across an `.await` point in Tokio?",
                    "options": [
                        "It can deadlock the Tokio worker thread or fail the `Send` bound for `tokio::spawn`",
                        "Mutexes don't work in async Rust",
                        "`.await` unlocks it automatically",
                        "It clones the mutex"
                    ],
                    "answer": 0,
                    "explanation": "Always drop synchronous mutex guards BEFORE `.await`, or use `tokio::sync::Mutex` if a lock must span `.await`."
                },
                {
                    "id": "rs-m09-q4",
                    "kind": "predict",
                    "question": "What does total!(1, 2, 3) evaluate to?",
                    "options": [
                        "123",
                        "6",
                        "3",
                        "Compile error"
                    ],
                    "answer": 1,
                    "explanation": "The expansion adds the three expressions to zero."
                },
                {
                    "id": "rs-m09-q5",
                    "kind": "bug",
                    "question": "A macro expands an input expression twice. How can you ensure one evaluation?",
                    "options": [
                        "Add a comma",
                        "Use expr instead of ident",
                        "Put parentheses around both copies",
                        "Bind the result once and reuse the local"
                    ],
                    "answer": 3,
                    "explanation": "A local stores the value before repeated reads."
                }
            ],
        },
        {
            "id": "rust-10-capstone-vm",
            "order": 40,
            "language": "rust",
            "module": 10,
            "day": 3,
            "sprint_minutes": 40,
            "title": "M10 · Capstone: Safe Stack Bytecode VM & `unsafe` Boundaries",
            "summary": "Build a stack interpreter with explicit instruction effects and recoverable execution errors.",
            "body_md": r"""## Capstone: Safe Stack Bytecode VM & `unsafe` Boundaries

Build a stack interpreter with explicit instruction effects and recoverable execution errors.

### 1. Decode before executing

**How can a byte stream become a typed instruction?**

Define an opcode grammar. In this small example byte 1 requires a second byte as an unsigned literal.
Decode from a borrowed slice. Return the remainder so the caller can advance without copying the program.

**Step-by-step trace**

```text
  1. bytes [1,7,9] --> read opcode 1
  2. operand [7] --> widen to i64
  3. remainder --> [9]
  4. bytes [1] --> missing operand
```

```rust
fn main() {
    fn literal(bytes: &[u8]) -> Option<(i64, &[u8])> {
        match bytes {
            [1, n, rest @ ..] => Some((i64::from(*n), rest)),
            _ => None,
        }
    }
    println!("{:?}", literal(&[1, 7, 9])); // Output: Some((7, [9]))
    println!("{:?}", literal(&[1])); // Output: None
}
```

**What keeps the remainder valid?**

The output borrow is tied to the input slice. The caller retains ownership of the byte buffer.

**Try it.** Try opcode 9. A production decoder could distinguish an unknown instruction from a truncated operand with Result.

### 2. Trace the operand stack

**Which operand should be removed first?**

A vector grows at its tail. A binary instruction takes the right operand from the top, then the left.
Addition hides reversed operands. Subtraction exposes a decoder or evaluator that uses the wrong order.

**Step-by-step trace**

```text
  1. push 9 --> [9]
  2. push 2 --> [9,2] <-- top
  3. pop right --> 2   stack [9]
  4. pop left --> 9   stack []
  5. subtract --> [7]
```

```rust
fn main() {
    let mut stack = vec![9_i64, 2];
    let right = stack.pop().unwrap();
    let left = stack.pop().unwrap();
    stack.push(left - right);
    println!("{stack:?}"); // Output: [7]
}
```

**Why are these two unwrap calls justified locally?**

The literal establishes a depth of two and no other operations intervene. Arbitrary guest code lacks that proof.

**Try it.** Reverse the push order. The final result becomes negative even though the stack depth stays unchanged.

### 3. Commit only a valid result

**Can a failed instruction leave a reusable stack untouched?**

Check depth and arithmetic using a shared view first. Mutate only after both checks succeed.
Checked arithmetic keeps overflow behavior explicit across debug and optimized builds.

**Step-by-step trace**

```text
  1. [MAX,1] --> peek both --> checked_add --> None
  2. error --> stack remains [MAX,1]
  3. [4,5] --> peek both --> Some(9)
  4. truncate --> [] --> push 9
```

```rust
fn main() {
    fn add(s: &mut Vec<i64>) -> Result<(), &'static str> {
        let [.., a, b] = s.as_slice() else { return Err("underflow"); };
        let value = a.checked_add(*b).ok_or("overflow")?;
        s.truncate(s.len() - 2);
        s.push(value);
        Ok(())
    }
    let mut s = vec![4, 5];
    println!("{:?}", add(&mut s)); // Output: Ok(())
    println!("{s:?}"); // Output: [9]
}
```

**When can the mutable operation begin?**

After the last use of a and b their shared loans end. The computed integer is independent of the vector.

**Try it.** Start with one value. Verify the error and check that the original item remains available.

> **Famous Trap + Official Fix**
>
> Unchecked indexing in an unsafe block requires a proof of bounds on every path. A malformed instruction can invalidate that proof.
>
> Use slice patterns or get for decoding and pop().ok_or(...)? for execution. Keep checks at the boundary where the input is known.

**Compare the choices**

| Instruction | Required depth | Net stack change |
| --- | --- | --- |
| Push | 0 | +1 |
| Add | 2 | -1 |
| Mul | 2 | -1 |
| Print | 1 | -1 and append output |

### 4. Real-World Systems — Rule evaluation

A rules engine can evaluate typed instructions against a private stack. For external programs also cap instruction count, stack depth and output size to bound resource use.

**Trace the starter before running it**

```text
  1. Push 2 --> [2]
  2. Push 3 --> [2,3]
  3. Push 4 --> [2,3,4]
  4. Mul --> [2,12]
  5. Add --> [14]
  6. Print --> [] and output [14]
```

**Does a failed second pop need rollback in this starter?**

The stack is local and discarded on failure. A debugger that resumes execution would need the previous section's check-before-commit approach.

```rust
#[derive(Debug)]
enum Op {
    Push(i64),
    Add,
    Mul,
    Print,
}

fn run_vm(code: &[Op]) -> Result<Vec<i64>, &'static str> {
    let mut stack = Vec::new();
    let mut out = Vec::new();
    for op in code {
        match *op {
            Op::Push(v) => stack.push(v),
            Op::Add => {
                let (b, a) = (
                    stack.pop().ok_or("underflow")?,
                    stack.pop().ok_or("underflow")?,
                );
                stack.push(a.checked_add(b).ok_or("overflow")?);
            }
            Op::Mul => {
                let (b, a) = (
                    stack.pop().ok_or("underflow")?,
                    stack.pop().ok_or("underflow")?,
                );
                stack.push(a.checked_mul(b).ok_or("overflow")?);
            }
            Op::Print => out.push(stack.pop().ok_or("underflow")?),
        }
    }
    Ok(out)
}

fn main() {
    let prog = [
        Op::Push(2),
        Op::Push(3),
        Op::Push(4),
        Op::Mul,
        Op::Add,
        Op::Print,
    ];
    println!("VM output: {:?}", run_vm(&prog).unwrap());
}
// Output: VM output: [14]
```

**Run the experiment**

Replace the program with a single Add and print the Result directly to observe underflow without unwrapping.

**Official Rust standard library reference**

| Type or method | Example | Purpose |
| --- | --- | --- |
| [`push`](https://doc.rust-lang.org/std/vec/struct.Vec.html#method.push) | `stack.push(n)` | Append an operand. |
| [`pop`](https://doc.rust-lang.org/std/vec/struct.Vec.html#method.pop) | `stack.pop()` | Remove the top if present. |
| [`ok_or`](https://doc.rust-lang.org/std/option/enum.Option.html#method.ok_or) | `item.ok_or(e)` | Name a missing operand. |
| [`checked_add`](https://doc.rust-lang.org/std/primitive.i64.html#method.checked_add) | `a.checked_add(b)` | Detect addition overflow. |
| [`checked_mul`](https://doc.rust-lang.org/std/primitive.i64.html#method.checked_mul) | `a.checked_mul(b)` | Detect multiplication overflow. |""",
            "builtins": [
                {
                    "name": "push",
                    "signature": "stack.push(n)",
                    "summary": "Append an operand."
                },
                {
                    "name": "pop",
                    "signature": "stack.pop()",
                    "summary": "Remove the top if present."
                },
                {
                    "name": "ok_or",
                    "signature": "item.ok_or(e)",
                    "summary": "Name a missing operand."
                },
                {
                    "name": "checked_add",
                    "signature": "a.checked_add(b)",
                    "summary": "Detect addition overflow."
                },
                {
                    "name": "checked_mul",
                    "signature": "a.checked_mul(b)",
                    "summary": "Detect multiplication overflow."
                }
            ],
            "starter": r"""#[derive(Debug)]
enum Op {
    Push(i64),
    Add,
    Mul,
    Print,
}

fn run_vm(code: &[Op]) -> Result<Vec<i64>, &'static str> {
    let mut stack = Vec::new();
    let mut out = Vec::new();
    for op in code {
        match *op {
            Op::Push(v) => stack.push(v),
            Op::Add => {
                let (b, a) = (
                    stack.pop().ok_or("underflow")?,
                    stack.pop().ok_or("underflow")?,
                );
                stack.push(a.checked_add(b).ok_or("overflow")?);
            }
            Op::Mul => {
                let (b, a) = (
                    stack.pop().ok_or("underflow")?,
                    stack.pop().ok_or("underflow")?,
                );
                stack.push(a.checked_mul(b).ok_or("overflow")?);
            }
            Op::Print => out.push(stack.pop().ok_or("underflow")?),
        }
    }
    Ok(out)
}

fn main() {
    let prog = [
        Op::Push(2),
        Op::Push(3),
        Op::Push(4),
        Op::Mul,
        Op::Add,
        Op::Print,
    ];
    println!("VM output: {:?}", run_vm(&prog).unwrap());
}
""",
            "quiz": [
                {
                    "id": "rs-m10-q1",
                    "kind": "concept",
                    "question": "Does entering an `unsafe { ... }` block disable Rust's borrow checker?",
                    "options": [
                        "Yes, all safety checks turn off",
                        "No — the borrow checker and type checker stay fully active; `unsafe` only enables 5 specific low-level operations",
                        "Yes for variables inside the block",
                        "Only in release builds"
                    ],
                    "answer": 1,
                    "explanation": "Rust's borrow checker STILL checks references inside `unsafe`; `unsafe` strictly unlocks raw pointer deref, FFI, etc."
                },
                {
                    "id": "rs-m10-q2",
                    "kind": "predict",
                    "question": "What does the starter VM print for `[Push(2), Push(3), Push(4), Mul, Add, Print]`?",
                    "options": [
                        "[20]",
                        "[14]",
                        "[9]",
                        "Err(\"underflow\")"
                    ],
                    "answer": 1,
                    "explanation": "`3 * 4 = 12`, then `2 + 12 = 14` → `Ok([14])`."
                },
                {
                    "id": "rs-m10-q3",
                    "kind": "concept",
                    "question": "Why does `stack.pop().ok_or(\"underflow\")?` beat `stack.pop().unwrap()` in a VM?",
                    "options": [
                        "It turns malformed bytecode into a recoverable `Err` instead of crashing the host process",
                        "It is faster",
                        "`pop()` returns a `Result`",
                        "Unwrap doesn't work on `Vec`"
                    ],
                    "answer": 0,
                    "explanation": "`.ok_or(...)?` converts `Option::None` into a clean `Result::Err`."
                },
                {
                    "id": "rs-m10-q4",
                    "kind": "bug",
                    "question": "A VM computes 2 - 9 after Push(9), Push(2), Sub. What went wrong?",
                    "options": [
                        "Stack capacity too low",
                        "First pop treated as left operand",
                        "Too many pushes",
                        "Missing Print"
                    ],
                    "answer": 1,
                    "explanation": "The last pushed operand belongs on the right."
                },
                {
                    "id": "rs-m10-q5",
                    "kind": "predict",
                    "question": "What does the checked VM return for Push(i64::MAX), Push(1), Add?",
                    "options": [
                        "Ok([])",
                        "Ok([0])",
                        "Err(\"overflow\")",
                        "Err(\"underflow\")"
                    ],
                    "answer": 2,
                    "explanation": "Both operands exist but their sum exceeds i64."
                }
            ],
        },
    ]
