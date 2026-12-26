"""Rust Part 1 — Chapters 7 & 8 (Strings/UTF-8/Paths & Structs/Methods)."""


def ch07():
    starter = r"""use std::ffi::OsStr;
use std::path::Path;

fn main() {
    let path = Path::new("notes/report.txt");
    let ext = path.extension();
    assert_eq!(ext, Some(OsStr::new("txt")));
    let label = ext.and_then(OsStr::to_str).unwrap_or("unknown");
    println!("{label}"); // Output: txt
}"""

    broken = r"""use std::ffi::OsStr;
use std::path::Path;

fn main() {
    let path = Path::new("notes/report.txt");
    let ext = path.extension();
    assert_eq!(ext, Some(OsStr::new("txt")));
    let label = ext.map(OsStr::to_str).unwrap_or("unknown");
    println!("{label}");
}"""

    body_md = r"""## String, &str, UTF-8 and native paths

Understand why Rust separates `String` and `&str`, visualize exact multi-byte UTF-8 bytes in RAM so international text and emoji never corrupt your app, avoid useless allocations with `Cow`, and respect native OS filenames with `Path` and `OsStr`.

---

### 1. The Big Picture & Mental Model (From Zero)

Two questions hit every Rust learner immediately: *"Why are there TWO string types (`String` and `&str`), and why can't I write `s[0]`?"*

First, **Binder vs Glass Window**:
- **`String` (Owned Binder):** A growable 3-ring binder on the heap that you own, can append to (`push_str`), and free automatically on drop.
- **`&str` (Borrowed Viewing Window):** A zero-allocation read-only window looking at valid UTF-8 owned elsewhere — either baked into your program binary (`"log"`), inside a `String`, or a substring (`&name[..3]`).

Second, **why is `s[0]` forbidden?** Rust stores all strings as **UTF-8**, where different scripts take different numbers of bytes! Picture **UTF-8 as a Multilingual Shipping Crate**:
- Plain ASCII (`A`, `!`) = **1 byte**
- Accented Latin / Greek (`é`, `λ`) = **2 bytes**
- Hindi / CJK (`नम`, `東`) = **3 bytes**
- Emojis (`🦀`, `🚀`) = **4 bytes**

In `"Aé!"`, byte 0 is `'A'`, bytes 1–2 are `'é'`, and byte 3 is `'!'`. Asking for `s[1]` would either return **half a sliced-up letter `é`** (corrupted UTF-8!) or silently scan from byte 0 in slow $O(n)$ time! So Rust asks you to be honest: ask for **`.bytes()`** (raw `u8`), **`.chars()`** (Unicode scalar values), or **`.char_indices()`** (`(byte_offset, char)` pairs).

Finally:
- **`Cow<'a, str>` ("Clone on Write"):** Returns a free borrowed window (`Cow::Borrowed`) when input needs no edits, and allocates a `String` (`Cow::Owned`) **only** on the edit path!
- **`Path` / `OsStr`:** Operating systems permit non-UTF-8 bytes in filenames; `Path`/`OsStr` preserve native filenames faithfully instead of mangling them.

---

### 2. Under the Hood: Stack, Heap & Compiler Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Imagine letters riding in train cars where plain English letters take 1 car, accented letters like `é` take 2 joined cars, and emojis take 4 joined cars — slicing between the two halves of `é` rips a letter in half! Meanwhile, filenames from the operating system arrive in sealed envelopes that might not follow UTF-8 rules, so you unpack them carefully with a fallback instead of assuming.
>
> - **Binder handle vs viewing window** → **`String` (`24B`) vs `&str` (`16B`) & Deref Coercion**: Passing `&String` to a `&str` parameter coerces for free into a `{ ptr, len }` slice over the same heap buffer with zero copies.
> - **Joined train cars that cannot be cut mid-car** → **`UTF-8 Continuation Byte` & `.get(1..2)`**: In `"Aé!"` (4 bytes, 3 scalars), byte `2` (`0xA9`) is inside `'é'`, so `&s[1..2]` panics while `s.get(1..2)` safely returns `None`.
> - **Unpacking two nested envelopes cleanly** → **`Path` / `OsStr` + `.and_then(OsStr::to_str)`**: `path.extension()` returns `Option<&OsStr>` and `OsStr::to_str` returns `Option<&str>`, so `.and_then` flattens both fallible layers into one `Option<&str>`.

#### A. `String` (24B Stack -> Heap) vs `&str` (16B Fat Ptr)

```text
BINARY (.rodata):  0x400100: [ l | o | g ]

STACK (64-bit):
  name (String, 24B): { ptr: 0x7f20, len: 6, cap: 6 } --+
  stem (&str,   16B): { ptr: 0x7f20, len: 3 } ----------+
                                                        v
HEAP (owned by `name`):   0x7f20: [ l | o | g | . | r | s ]
                                  |<- stem ->|
                                  |<------- name -------->|
```

**Deref Coercion:** Passing `&name` (`&String`) to a parameter `text: &str` coerces automatically for free — so prefer `&str` in read-only function parameters!

#### B. Exact UTF-8 Bytes of `"Aé!"`

```text
Text:        "Aé!"
Byte index:     0        1        2        3     (s.len() == 4 bytes!)
Hex bytes:    0x41     0xC3     0xA9     0x21
Binary:     01000001 11000011 10101001 00100001
            1B ASCII 2B lead  cont.    1B ASCII
Scalars:    | 'A' |  |     'é'      |  | '!' |   (s.chars().count() == 3!)
Safe cuts:  ^        ^                 ^       ^
            0        1   (NOT 2!!)     3       4
```

Byte `2` (`10xxxxxx`) is a continuation byte inside `'é'`! So `&s[1..3]` is `"é"`, `&s[1..2]` **panics**, and `s.get(1..2)` safely returns **`None`**! (Also note: one visual grapheme like `"e\u{0301}"` can combine multiple `char` scalars.)

#### Line-by-Line Hand-Trace Table (`Path` + `OsStr` + `and_then`)

| Step | Line | Type / Value State | Why |
|---|---|---|---|
| 1 | `let path = Path::new("notes/report.txt");` | `&Path` (zero-copy view) | Wraps string as OS-native filesystem path. |
| 2 | `let ext = path.extension();` | `Option<&OsStr>` = `Some("txt")` | Extracts component after final `.`. |
| 3 | `assert_eq!(ext, Some(OsStr::new("txt")));` | Native comparison passes | No UTF-8 conversion needed just to compare! |
| 4 | `ext.and_then(OsStr::to_str)` | Flattens to `Option<&str>` = `Some("txt")` | `to_str` returns `Option` because OS bytes may not be UTF-8. |
| 5 | `.unwrap_or("unknown")` | `&str` = `"txt"` | Fallback if extension missing OR invalid UTF-8. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 · Foundation: Borrowing `&str` From `String` & Subslices

```rust
fn width(text: &str) -> usize {
    text.len()
}

fn main() {
    let mut name = String::from("log");
    name.push_str(".rs");
    let stem = &name[..3];
    println!("{} {}", width(&name), width(stem)); // Output: 6 3
}
```

Use `stem.to_owned()` when you need an independent `String` that outlives `name`.

**Try This Experiment:** Copy `let saved = stem.to_owned();`, call `name.clear();`, and print `saved` alongside `name.len()`.

#### Walkthrough 2 · Subtle Twist: Bytes vs Scalars & Safe `.get()`

```rust
fn main() {
    let s = "Aé!";
    let bytes = s.bytes().count();
    let scalars = s.chars().count();
    assert_eq!(s.get(1..2), None);
    let middle = &s[1..3];
    println!("{bytes} {scalars} {middle}"); // Output: 4 3 é
}
```

`s.len()` is $O(1)$ (reads stored byte count), while `s.chars().count()` decodes every UTF-8 byte in $O(n)$.

**Try This Experiment:** Replace `"Aé!"` with `"Ae\u{0301}!"` (`e` + combining accent) and loop `for (i, c) in s.char_indices()` to see byte offsets and scalars!

#### Walkthrough 3 · Zero-Allocation Fast Path with `Cow<'_, str>`

Allocate a new `String` **only** when spaces actually need replacing:

```rust
use std::borrow::Cow;

fn slug(s: &str) -> Cow<'_, str> {
    if s.contains(' ') {
        Cow::Owned(s.replace(' ', "-"))
    } else {
        Cow::Borrowed(s)
    }
}

fn main() {
    println!("{} {}", slug("red"), slug("red fox")); // Output: red red-fox
}
```

`to_mut()` obtains `&mut String` (cloning only on first mutation); `into_owned()` moves an existing `String` or copies a borrowed slice.

**Try This Experiment:** Check `assert!(matches!(slug("red"), Cow::Borrowed(_)));`, then call `to_mut().push_str("-ok")` on a `mut` `Cow` to force ownership.

#### Walkthrough 4 · Production Pattern: Native Paths (`Path`, `OsStr`) & `.and_then()`

```rust
use std::ffi::OsStr;
use std::path::Path;

fn main() {
    let path = Path::new("notes/report.txt");
    let ext = path.extension();
    assert_eq!(ext, Some(OsStr::new("txt")));
    let label = ext.and_then(OsStr::to_str).unwrap_or("unknown");
    println!("{label}"); // Output: txt
}
```

`.and_then(OsStr::to_str)` flattens `Option<&OsStr>` + `Option<&str>` into one clean `Option<&str>` (whereas `.map` would produce a nested `Option<Option<&str>>`!).

**Try This Experiment:** Test `Path::new("README")` (hits `"unknown"`) and `Path::new("notes").join("draft.md")` (OS-safe separator join).

---

### 4. Side-by-Side Comparisons & Famous Traps

| Borrowed View | Owned Partner | Encoding Guarantee | Primary Use Case |
|---|---|---|---|
| `&str` | `String` | **Strict valid UTF-8** | App text, JSON, logs, UI labels |
| `&[u8]` | `Vec<u8>` | Arbitrary raw bytes | Binary protocols, crypto, raw I/O |
| `&OsStr` | `OsString` | OS-native bytes | Env vars, CLI args, filenames |
| `&Path` | `PathBuf` | OS-native + path API | Cross-platform paths (`.join`, `.extension`) |
| `Cow<'a, str>` | `Borrowed` \| `Owned` | Strict valid UTF-8 | Zero-alloc fast paths on clean strings |

> **Famous Trap + Official Fix · `E0277` (`s[0]`) & Mid-Character Slice Panic (`&s[..1]`)**
>
> ```text
> // DOES NOT COMPILE (E0277):
> let s = "élan"; let ch = s[0];   // `str` cannot be indexed by `{integer}`
>
> // PANICS AT RUNTIME:
> let broken = &s[..1];            // byte index 1 is not a char boundary (inside 'é': 0..2)
> ```
>
> **Why Rust protected you:** Slicing at byte 1 cuts `'é'` (`0xC3 0xA9`) in half, violating `&str`'s valid-UTF-8 guarantee!
> **Official Fix:** Use **`s.chars().next()`** for the first scalar, **`s.char_indices().nth(k)`** for safe scalar boundaries, or **`s.get(start..end)`** to test a byte range safely without panicking.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** When shortening a multilingual headline to 3 letters, if it already fits just hand back the original paper without rewriting it. If it is too long, count whole characters — never raw bytes — so you never slice an emoji or accented letter in half.
>
> - **Simple Rule** → **Engineering Invariant**: Locate the exact UTF-8 cut offset with `title.char_indices().nth(max_chars)` and return `Cow::Borrowed(title)` (zero heap allocations) whenever the input already fits within `max_chars` scalars.
> - **What Breaks First** → **Real Failure Mode**: Slicing at raw byte offset `&title[..max_chars]` cuts through multi-byte characters like `'é'` or `'🦀'` and panics at runtime, while always returning `String` wastes allocations on already-short titles.

Suppose we are writing a **Unicode-Safe Tag Previewer**: truncate any UTF-8 `&str` to at most `max_chars` Unicode scalars — returning `Cow::Borrowed` (zero heap alloc!) when it already fits, or `Cow::Owned` with `"..."` when longer.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Inputs:* `title: &str`, `max_chars: usize`.
   - *Output:* `Cow<'_, str>` that NEVER panics on 1-, 2-, 3-, or 4-byte UTF-8 scalars (`"Aé🦀λ!"`) and allocates zero bytes when unchanged.
2. **Edge-Case Interrogation:**
   - *Empty `""` or `"Aé🦀"` with `max_chars = 3`:* `char_indices().nth(3)` returns `None` -> `Cow::Borrowed(title)` (0 allocations!).
   - *`"Aé🦀λ!"` (10 bytes, 5 scalars) with `max_chars = 3`:* `char_indices().nth(3)` yields `Some((7, 'λ'))` — byte offset `7` is guaranteed to sit cleanly right after `'🦀'`!
3. **Plain-English Plan + Hand-Trace Table:** Match `title.char_indices().nth(max_chars)`: `None` -> `Cow::Borrowed(title)`; `Some((cut, _))` -> pre-allocate `String::with_capacity(cut + 3)`, push `&title[..cut]` + `"..."`.

| `title` | Bytes | Scalars | `char_indices().nth(3)` | Result | Heap Alloc? |
|---|---|---|---|---|---|
| `"Aé🦀"` | 7 | 3 | `None` | `Borrowed("Aé🦀")` | **No** |
| `"Aé🦀λ!"` | 10 | 5 | `Some((7, 'λ'))` | `Owned("Aé🦀...")` | Yes |

4. **Annotated Clean Runnable Rust Code:**

```rust
use std::borrow::Cow;
use std::ffi::OsStr;
use std::path::Path;

fn preview(title: &str, max_chars: usize) -> Cow<'_, str> {
    match title.char_indices().nth(max_chars) {
        None => Cow::Borrowed(title),
        Some((cut_byte, _)) => {
            let mut out = String::with_capacity(cut_byte + 3);
            out.push_str(&title[..cut_byte]);
            out.push_str("...");
            Cow::Owned(out)
        }
    }
}

fn extension_label(path: &Path) -> &str {
    path.extension().and_then(OsStr::to_str).unwrap_or("none")
}

fn main() {
    let short = preview("Aé🦀", 3);
    let long = preview("Aé🦀λ!", 3);
    assert!(matches!(short, Cow::Borrowed(_)));
    assert!(matches!(long, Cow::Owned(_)));

    let ext1 = extension_label(Path::new("src/main.rs"));
    let ext2 = extension_label(Path::new("LICENSE"));
    println!("{short} | {long} | {ext1} | {ext2}"); // Output: Aé🦀 | Aé🦀... | rs | none
}
```

5. **Scientific Debugging Habit:** Always torture-test string code with a mixed 1/2/3/4-byte input like `"Aéनम🦀"` AND `""`! Testing only English ASCII hides every UTF-8 boundary bug.

---

### 6. Build-It-Yourself Mini-Project Lab

**Starter Blueprint:** Your editor starts with `Path::new("notes/report.txt")`, extracting `.extension()` and converting cleanly via `.and_then(OsStr::to_str).unwrap_or("unknown")` (printing `txt`).

- **Level 1 · Core:** Also extract `path.file_stem()` (`"report"`) and `path.parent()` (`"notes"`), printing all three safely plus testing `Path::new("README")`.
- **Level 2 · Edge-Case Armor:** Build `PathBuf::from("notes").join("café_🦀.md")`, extract its stem via `.to_str()`, and print BOTH `.len()` (bytes) and `.chars().count()` (scalars).
- **Level 3 · Senior Engineer Upgrade:** Write `fn sanitize_stem(stem: &str) -> Cow<'_, str>` replacing `' '` and `'/'` with `'_'`, proving with `matches!` that clean names stay `Cow::Borrowed` and dirty names become `Cow::Owned`.

**Repair exercise**

Replace `.map(OsStr::to_str)` with `.and_then(OsStr::to_str)` so you flatten the two `Option` layers cleanly.

```rust
use std::ffi::OsStr;
use std::path::Path;

fn main() {
    let path = Path::new("notes/report.txt");
    let ext = path.extension();
    assert_eq!(ext, Some(OsStr::new("txt")));
    let label = ext.map(OsStr::to_str).unwrap_or("unknown");
    println!("{label}");
}
```

**Expected stdout**

```text
txt
```
"""

    return {
        "id": "rs-07-strings-utf8",
        "order": 27,
        "language": "rust",
        "module": 7,
        "phase": 1,
        "phase_title": "Phase 1 · Ownership, Memory & Core Types",
        "day": 1,
        "sprint_minutes": 40,
        "title": "M7 · String, &str, UTF-8 and native paths",
        "summary": "Process text without assuming one byte per character. Borrow unchanged labels and preserve native file names at the operating-system boundary.",
        "body_md": body_md,
        "builtins": [
            {"name": "String", "signature": "String::new()", "summary": "Create an empty owned heap-backed UTF-8 string."},
            {"name": "push_str", "signature": "s.push_str(slice)", "summary": "Append a borrowed &str slice onto a mutable String."},
            {"name": "bytes", "signature": "s.bytes()", "summary": "Iterate over the raw UTF-8 encoded u8 bytes."},
            {"name": "chars", "signature": "s.chars()", "summary": "Decode and iterate over Unicode scalar values (char)."},
            {"name": "char_indices", "signature": "s.char_indices()", "summary": "Pair each valid starting byte offset with its decoded char."},
            {"name": "Cow", "signature": "Cow::Borrowed(s)", "summary": "Clone-on-write smart pointer avoiding allocation unless mutated."},
            {"name": "Path", "signature": 'Path::new("a/b.txt")', "summary": "Borrowed OS-native filesystem path with component helpers."},
            {"name": "OsStr::to_str", "signature": "os.to_str()", "summary": "Attempt lossless UTF-8 conversion, returning Option<&str>."},
        ],
        "starter": starter,
        "quiz": [
            {
                "id": "rs-m07-q1",
                "kind": "concept",
                "question": "How many bytes does the UTF-8 string `\"é\"` (U+00E9) occupy in memory?",
                "code": "",
                "options": ["2", "1", "3", "4"],
                "answer": 0,
                "explanation": "In UTF-8, U+00E9 (`é`) encodes into two bytes (`0xC3 0xA9`), even though it is one Unicode scalar.",
            },
            {
                "id": "rs-m07-q2",
                "kind": "concept",
                "question": "What items does `s.chars()` yield when iterating over a Rust `&str`?",
                "code": "",
                "options": [
                    "Visual grapheme clusters",
                    "Unicode scalar values (`char`)",
                    "Byte offsets (`usize`)",
                    "Raw `u8` bytes",
                ],
                "answer": 1,
                "explanation": "`s.chars()` decodes UTF-8 into Rust `char` values, each representing one Unicode scalar value.",
            },
            {
                "id": "rs-m07-q3",
                "kind": "concept",
                "question": "Which method safely tests a byte slice range on a `&str` and returns `None` instead of panicking on a non-character boundary?",
                "code": "",
                "options": ["push", "capacity", "get", "clear"],
                "answer": 2,
                "explanation": "`s.get(start..end)` verifies both bounds and UTF-8 character boundaries, returning `Option<&str>`.",
            },
            {
                "id": "rs-m07-q4",
                "kind": "concept",
                "question": "Which `Cow<'a, str>` variant reuses the caller's `&str` with zero heap allocation?",
                "code": "",
                "options": ["Owned", "Some", "Ok", "Borrowed"],
                "answer": 3,
                "explanation": "`Cow::Borrowed(s)` wraps the existing `&'a str` reference directly without allocating a new `String`.",
            },
            {
                "id": "rs-m07-q5",
                "kind": "concept",
                "question": "Why does `OsStr::to_str(&self)` return `Option<&str>` instead of `&str`?",
                "code": "",
                "options": [
                    "Native operating-system names are not guaranteed to be valid UTF-8",
                    "The file must exist on disk first",
                    "It reads the file's contents from disk",
                    "It might run out of heap memory while allocating",
                ],
                "answer": 0,
                "explanation": "Operating systems allow non-UTF-8 byte sequences in filenames, so converting an `OsStr` to UTF-8 `&str` can fail and returns `None`.",
            },
        ],
        "syntax_drill": {
            "prompt": "Use the optional conversion combinator that avoids nesting two Option layers.",
            "broken_code": broken,
            "expected_stdout": "txt",
        },
    }


def ch08():
    starter = r"""#[derive(Debug, PartialEq)]
struct Cart(u32);

impl Cart {
    fn count(&self) -> u32 {
        self.0
    }
    fn add(&mut self, n: u32) {
        self.0 += n;
    }
    fn finish(self) -> u32 {
        self.0
    }
}

fn main() {
    let mut cart = Cart(2);
    let before = cart.count();
    cart.add(3);
    assert_eq!(cart, Cart(5));
    let after = cart.finish();
    println!("{before} {after}"); // Output: 2 5
}"""

    broken = r"""#[derive(Debug, PartialEq)]
struct Cart(u32);

impl Cart {
    fn count(&self) -> u32 {
        self.0
    }
    fn add(&self, n: u32) {
        self.0 += n;
    }
    fn finish(self) -> u32 {
        self.0
    }
}

fn main() {
    let mut cart = Cart(2);
    let before = cart.count();
    cart.add(3);
    assert_eq!(cart, Cart(5));
    let after = cart.finish();
    println!("{before} {after}");
}"""

    body_md = r"""## Struct shapes, methods and constructors

Group domain data into custom types, eliminate unit/ID mix-ups with zero-cost Newtypes, enforce valid construction through `impl` constructors, and express clear ownership contracts with `&self`, `&mut self`, and `self`.

---

### 1. The Big Picture & Mental Model (From Zero)

Passing raw `u32` numbers around for product IDs, shelf bins, and quantities invites silent mix-up bugs (just like NASA's $125M Mars Climate Orbiter unit mismatch!). Rust's **Structs** let the type checker prevent those bugs at **zero runtime cost**.

Rust gives you **three struct shapes**:
1. **Named Struct (`struct Item { name: String, count: u32 }`) = A Labeled Form:** Every field has a clear name (`item.name`, `item.count`). It is an **AND** type — always holding `name` AND `count`.
2. **Tuple Struct / Newtype (`struct Sku(u32); struct Bin(u32);`) = Color-Coded Sealed Bottles:** Both wrap a `u32` (`.0`), yet `Sku(42)` and `Bin(42)` are completely distinct types — swapping them fails to compile at **zero extra bytes** in RAM!
3. **Unit Struct (`struct Packed;`) = A Wax Seal Stamp:** Zero fields and **0 bytes** in RAM, used as a compile-time state marker or tag.

Inside an **`impl` block**, every method receiver states its exact ownership contract:
- **`&self` (Inspecting the Box):** Shared read-only borrow.
- **`&mut self` (Packing Items In):** Exclusive mutable borrow.
- **`self` (Shipping the Box Out!):** Consumes ownership by value — making **double-checkout impossible** at compile time!
- **No `self` (`fn new(...) -> Option<Self>`):** Associated constructor called via `Count::new(3)` to reject invalid values at creation time.

---

### 2. Under the Hood: Stack, Heap & Compiler Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A struct packs its fields side-by-side right on your desk tray (leaving tiny alignment spacers so the CPU can grab them fast), while wrapping a number in a labeled Newtype bottle adds zero extra weight and a stamp-only marker takes zero space at all. When you call a method with a dot, Rust automatically picks whether to peek (`&self`), edit (`&mut self`), or hand away the whole box (`self`).
>
> - **Inline desk tray + zero-weight bottles & stamps** → **`Contiguous Layout`, `Newtypes` & `Zero-Sized Types (ZST)`**: `Sku(42)` takes the exact same 4 bytes as `u32` and unit struct `Packed` takes 0 bytes, yet `rustc` treats them as distinct types.
> - **Dot-syntax shorthand picking borrow vs move** → **`Method-Call Auto-Borrow Desugaring`**: `cart.count()`, `cart.add(3)`, and `cart.finish()` desugar directly into `Cart::count(&cart)`, `Cart::add(&mut cart, 3)`, and consuming `Cart::finish(cart)`.
> - **One-way shipping ticket** → **`Consuming self Receiver`**: Taking `self` by value moves ownership into `finish()`, statically forbidding any accidental reuse of `cart` afterward (`E0382`).

#### A. Contiguous Layout, Zero-Cost Newtypes & Zero-Sized Types (ZST)
Struct fields live inline directly on the stack (no mandatory heap pointer wrapper!). Under `#[repr(Rust)]`, the compiler aligns fields (adding padding or reordering fields to minimize size):

```text
Item { name: String, count: u32 } on 64-bit stack (32 bytes):
  +-----------------------------------------+------------------+----------+
  | name: { ptr: 0x7f30, len: 3, cap: 3 }   | count: 4 (4B)    | pad (4B) |
  +-----------------------------------------+------------------+----------+
              |
              v
  HEAP 0x7f30: [ t | e | a ]

Newtypes & ZST in RAM:
  Sku(42) : [ 42 (4B) ]   <-- identical RAM footprint to bare u32!
  Bin(3)  : [  3 (4B) ]   <-- distinct type to rustc!
  Packed  : [] (0 bytes!) <-- Zero-Sized Type (ZST)!
```

#### B. Method-Call Auto-Borrow Desugaring

```text
What you write:        What Rust compiles it into:
  cart.count()    ==>  Cart::count(&cart)       // auto shared borrow
  cart.add(3)     ==>  Cart::add(&mut cart, 3)  // auto exclusive borrow
  cart.finish()   ==>  Cart::finish(cart)       // consumes by move!
```

#### Line-by-Line Hand-Trace Table (`Cart` Lifecycle)

| Step | Line | Stack / Ownership State | Receiver | Why |
|---|---|---|---|---|
| 1 | `let mut cart = Cart(2);` | `cart` owns `Cart(2)` (4B, mut) | Owner | Mutability applies to the whole binding. |
| 2 | `let before = cart.count();` | Auto-borrows `&cart` -> `2` | `&self` | Read-only borrow starts & ends cleanly. |
| 3 | `cart.add(3);` | Auto-borrows `&mut cart` -> `Cart(5)` | `&mut self` | Mutates `self.0` in place. |
| 4 | `assert_eq!(cart, Cart(5));` | Derived `PartialEq` checks `5 == 5` | `&self` | `#[derive(PartialEq)]` generates `==`. |
| 5 | `let after = cart.finish();` | **Moves** `cart` -> returns `5` | `self` | `cart` is consumed (cannot be used again!). |
| 6 | `println!("{before} {after}");` | Prints `2 5` | — | `before` & `after` are `u32` (`Copy`). |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 · Foundation: Named Structs, Shorthand & Whole-Binding Mutability

When a local matches a field name, **field init shorthand** (`Item { name, count: 4 }`) moves `name` straight into `item`:

```rust
struct Item {
    name: String,
    count: u32,
}

fn main() {
    let name = String::from("tea");
    let mut item = Item { name, count: 4 };
    item.count += 2;
    println!("{} {}", item.name, item.count); // Output: tea 6
}
```

**Try This Experiment:** Build `let second = Item { count: 1, ..item };` (struct update syntax). Notice `item.count` stays readable (`Copy`), while `item.name` was moved into `second` (`E0382`)!

#### Walkthrough 2 · Subtle Twist: Zero-Cost Newtypes & Unit Marker Structs

```rust
struct Sku(u32);
struct Bin(u32);
struct Packed;

fn ship(code: Sku, _state: Packed) -> u32 {
    code.0
}

fn main() {
    let location = Bin(3);
    println!("{} {}", ship(Sku(42), Packed), location.0); // Output: 42 3
}
```

**Try This Experiment:** Pass `location` as the first argument to `ship` and admire `rustc` rejecting `expected Sku, found Bin`!

#### Walkthrough 3 · Validated Constructors (`impl`, `Self` & Module Privacy)

```rust
struct Count(u32);

impl Count {
    fn new(n: u32) -> Option<Self> {
        if n == 0 { None } else { Some(Self(n)) }
    }
}

fn main() {
    assert!(Count::new(0).is_none());
    if let Some(count) = Count::new(3) {
        println!("{}", count.0); // Output: 3
    }
}
```

To enforce `Count > 0` across your entire app, put `pub struct Count(u32);` in a module with the inner `u32` kept **private** and `pub fn new` exposed — then NO external caller can forge `Count(0)`!

**Try This Experiment:** Reject quantities `> 99` and add `assert!` tests for `0`, `1`, `99`, and `100`.

#### Walkthrough 4 · Production Pattern: Receivers (`&self`, `&mut self`, `self`) & `#[derive]`

```rust
#[derive(Debug, PartialEq)]
struct Cart(u32);

impl Cart {
    fn count(&self) -> u32 {
        self.0
    }
    fn add(&mut self, n: u32) {
        self.0 += n;
    }
    fn finish(self) -> u32 {
        self.0
    }
}

fn main() {
    let mut cart = Cart(2);
    let before = cart.count();
    cart.add(3);
    assert_eq!(cart, Cart(5));
    let after = cart.finish();
    println!("{before} {after}"); // Output: 2 5
}
```

`#[derive(Debug, PartialEq)]` auto-generates debug printing and equality comparison when all fields support them, without granting `Copy` — so `cart.finish()` permanently retires `cart`!

**Try This Experiment:** Rewrite `cart.add(3);` as `Cart::add(&mut cart, 3);` and verify reading `cart` after `finish()` triggers `E0382`.

---

### 4. Side-by-Side Comparisons & Famous Traps

| `impl` Signature | Call Syntax | Ownership Effect |
|---|---|---|
| `fn new(n: u32) -> Option<Self>` | `Count::new(3)` | Associated constructor (no receiver) |
| `fn count(&self) -> u32` | `cart.count()` | Shared borrow (works on immutable bindings) |
| `fn add(&mut self, n: u32)` | `cart.add(3)` | Exclusive borrow (requires `let mut cart`) |
| `fn finish(self) -> u32` | `cart.finish()` | Moves & consumes `cart` (prevents reuse!) |

> **Famous Trap + Official Fix · `E0599` (Dot on Constructor) & `E0594`/`E0596` (Mutating Behind `&self`)**
>
> ```text
> // DOES NOT COMPILE #1:
> let c = Count.new(3);                      // ERROR: expected value, found struct `Count`
>
> // DOES NOT COMPILE #2:
> fn add(&self, n: u32) { self.0 += n; }     // ERROR E0594: cannot assign behind `&` reference
> ```
>
> **Why `rustc` protected you:** Associated constructors take no receiver, and `&self` promises callers zero mutation!
> **Official Fix:** Call constructors with path syntax **`Count::new(3)`**, use **`&mut self`** for mutating methods, and declare mutable instances `let mut cart`.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Put a warehouse order behind a locked counter where only valid item counts between 1 and 1,000 can be minted, reject any top-up that overflows the shelf without messing up what was already there, and shred the draft ticket the moment you ship it.
>
> - **Simple Rule** → **Engineering Invariant**: Seal `Sku`, `Qty`, and `OrderLine` fields privately inside `mod warehouse`, validate `1..=1_000` once in `Qty::new`, guard `add(&mut self, ...)` with `checked_add`, and consume `OrderLine` in `finalize(self)`.
> - **What Breaks First** → **Real Failure Mode**: Passing bare `u32`s or leaving struct fields public lets callers swap `Sku` and `Qty`, forge `Qty(0)` or `Qty(5_000)`, or keep mutating an order after `finalize()`.

Let's design a **Type-Safe Warehouse OrderLine** inside `mod warehouse` that makes three production bugs unrepresentable: swapping `Sku` & `Qty`, holding quantity `0` or `> 1_000`, and editing an order after `finalize()`.

1. **Contract (Inputs, Outputs & Invariant):**
   - Private fields on `Sku(u32)`, `Qty(u32)`, and `OrderLine { sku, qty }`.
   - `Qty::new(n)` enforces `1..=1_000`.
   - `OrderLine::add(&mut self, extra: Qty) -> bool` uses `checked_add` and rejects `> 1_000` without altering existing state.
   - `OrderLine::finalize(self) -> (u32, u32)` consumes `OrderLine` permanently!
2. **Edge-Case Interrogation:**
   - *`Qty::new(0)`*: Rejected (`None`) before construction.
   - *`200 + 900 > 1_000`*: Returns `false`; `qty` stays safely at `200`.
   - *Mutating after `finalize()`*: Compile error `E0382`!
3. **Plain-English Plan + Hand-Trace Table:** Encapsulate types in `mod warehouse`, validate via `Qty::new`, guard overflow in `add`, consume in `finalize`.

| Step | Call | State | Return |
|---|---|---|---|
| 1 | `Qty::new(0)` | — | `None` |
| 2 | `OrderLine::new(Sku(42), Qty(200))` | `sku=42, qty=200` | Valid |
| 3 | `line.add(Qty(900))` | Unchanged (`200`) | `false` |
| 4 | `line.add(Qty(50))` | Updated (`250`) | `true` |
| 5 | `line.finalize()` | Consumed! | `(42, 250)` |

4. **Annotated Clean Runnable Rust Code:**

```rust
mod warehouse {
    #[derive(Debug, Clone, Copy, PartialEq, Eq)]
    pub struct Sku(u32);
    impl Sku { pub fn new(id: u32) -> Self { Self(id) } }

    #[derive(Debug, Clone, Copy, PartialEq, Eq)]
    pub struct Qty(u32);
    impl Qty {
        pub const MAX: u32 = 1_000;
        pub fn new(n: u32) -> Option<Self> {
            if (1..=Self::MAX).contains(&n) { Some(Self(n)) } else { None }
        }
    }

    #[derive(Debug, PartialEq, Eq)]
    pub struct OrderLine { sku: Sku, qty: Qty }

    impl OrderLine {
        pub fn new(sku: Sku, qty: Qty) -> Self { Self { sku, qty } }
        pub fn quantity(&self) -> u32 { self.qty.0 }
        pub fn add(&mut self, extra: Qty) -> bool {
            match self.qty.0.checked_add(extra.0) {
                Some(sum) if sum <= Qty::MAX => { self.qty = Qty(sum); true }
                _ => false,
            }
        }
        pub fn finalize(self) -> (u32, u32) { (self.sku.0, self.qty.0) }
    }
}

use crate::warehouse::{OrderLine, Qty, Sku};

fn main() {
    assert!(Qty::new(0).is_none());
    let mut line = OrderLine::new(Sku::new(42), Qty::new(200).unwrap());
    assert!(!line.add(Qty::new(900).unwrap()));
    assert!(line.add(Qty::new(50).unwrap()));
    assert_eq!(line.quantity(), 250);
    let receipt = line.finalize();
    println!("{receipt:?}"); // Output: (42, 250)
}
```

5. **Scientific Debugging Habit:** Whenever you write repeated `if qty == 0` checks across 5 functions, stop and push that check once into a private-field constructor (`Qty::new`) so the compiler guarantees the invariant everywhere!

---

### 6. Build-It-Yourself Mini-Project Lab

**Starter Blueprint:** Your editor starts with `#[derive(Debug, PartialEq)] struct Cart(u32);` implementing `count(&self)`, `add(&mut self, n)`, and consuming `finish(self)` (printing `2 5`).

- **Level 1 · Core:** Add `fn remove(&mut self, n: u32)` using `saturating_sub` so removing past zero safely stops at `0`, verified with `assert_eq!`.
- **Level 2 · Edge-Case Armor:** Add a validated constructor `fn with_initial(n: u32) -> Option<Self>` rejecting `n > 50`, and upgrade `add` to use `checked_add` returning `bool`.
- **Level 3 · Senior Engineer Upgrade:** Convert `Cart` into a named struct `{ id: CartId, items: u32 }` inside `mod shop` with private fields, where `finish(self)` returns a `Receipt` struct and statically prevents modifying the cart afterwards!

**Repair exercise**

Give `add` permission to edit `self.0` without consuming the cart by switching its receiver to `&mut self`.

```rust
#[derive(Debug, PartialEq)]
struct Cart(u32);

impl Cart {
    fn count(&self) -> u32 {
        self.0
    }
    fn add(&self, n: u32) {
        self.0 += n;
    }
    fn finish(self) -> u32 {
        self.0
    }
}

fn main() {
    let mut cart = Cart(2);
    let before = cart.count();
    cart.add(3);
    assert_eq!(cart, Cart(5));
    let after = cart.finish();
    println!("{before} {after}");
}
```

**Expected stdout**

```text
2 5
```
"""

    return {
        "id": "rs-08-structs-methods",
        "order": 28,
        "language": "rust",
        "module": 8,
        "phase": 1,
        "phase_title": "Phase 1 · Ownership, Memory & Core Types",
        "day": 2,
        "sprint_minutes": 40,
        "title": "M8 · Struct shapes, methods and constructors",
        "summary": "Model a small inventory. Use distinct types for identifiers, enforce a construction rule and choose how each method accesses its receiver.",
        "body_md": body_md,
        "builtins": [
            {"name": "struct", "signature": "struct Point { x: i32 }", "summary": "Define a custom named-field product type."},
            {"name": "tuple struct", "signature": "struct Sku(u32);", "summary": "Define a zero-cost positional wrapper (Newtype pattern)."},
            {"name": "unit struct", "signature": "struct Packed;", "summary": "Define a zero-sized marker type (0 bytes in RAM)."},
            {"name": "impl", "signature": "impl Cart { ... }", "summary": "Attach associated functions and methods to a type."},
            {"name": "Self", "signature": "Self(3)", "summary": "Alias referring to the type currently being implemented."},
            {"name": "&self", "signature": "fn count(&self) -> u32", "summary": "Shared read-only method receiver."},
            {"name": "&mut self", "signature": "fn add(&mut self, n: u32)", "summary": "Exclusive mutable method receiver."},
            {"name": "#[derive(...)]", "signature": "#[derive(Debug, PartialEq)]", "summary": "Auto-generate standard trait implementations at compile time."},
        ],
        "starter": starter,
        "quiz": [
            {
                "id": "rs-m08-q1",
                "kind": "concept",
                "question": "What language feature is used in `Item { name, count: 1 }` when a local `name` already exists?",
                "code": "",
                "options": [
                    "A tuple index",
                    "Field init shorthand (`name` expands to `name: name`)",
                    "Class inheritance",
                    "A unit struct",
                ],
                "answer": 1,
                "explanation": "Field init shorthand avoids repeating `name: name` whenever a local variable matches the struct field's name.",
            },
            {
                "id": "rs-m08-q2",
                "kind": "concept",
                "question": "How do you read the first positional field of a tuple struct value `v`?",
                "code": "",
                "options": ["v.0", "v[0]", "v.first", "v::0"],
                "answer": 0,
                "explanation": "Tuple struct fields are accessed by zero-based dot indices (`v.0`, `v.1`, ...).",
            },
            {
                "id": "rs-m08-q3",
                "kind": "concept",
                "question": "Which method receiver consumes a non-`Copy` struct by moving ownership into the method?",
                "code": "",
                "options": ["&self", "&mut self", "No receiver", "self"],
                "answer": 3,
                "explanation": "Taking `self` by value moves ownership into the method, preventing further use of the original variable afterward.",
            },
            {
                "id": "rs-m08-q4",
                "kind": "concept",
                "question": "Which syntax calls an associated constructor `new` that takes no `self` receiver?",
                "code": "",
                "options": [
                    "Count.new(1)",
                    "new.Count(1)",
                    "Count::new(1)",
                    "Count->new(1)",
                ],
                "answer": 2,
                "explanation": "Associated functions without a `self` receiver are called through the type path using `::`.",
            },
            {
                "id": "rs-m08-q5",
                "kind": "concept",
                "question": "Which derive macro enables comparing two structs for equality with `==` and `assert_eq!`?",
                "code": "",
                "options": ["Debug", "PartialEq", "Default", "Clone"],
                "answer": 1,
                "explanation": "`#[derive(PartialEq)]` generates field-by-field `==` and `!=` comparisons.",
            },
        ],
        "syntax_drill": {
            "prompt": "Give add permission to edit the cart without consuming it.",
            "broken_code": broken,
            "expected_stdout": "2 5",
        },
    }
