"""Deep Rust Chapters 13-14: Collections/Entries and Iterators/Closures."""

CH13_STARTER = r'''use std::collections::HashMap;

fn word_counts(text: &str) -> HashMap<&str, usize> {
    let mut counts = HashMap::new();
    for word in text.split_whitespace() {
        *counts.entry(word).or_insert(0) += 1;
    }
    counts
}

fn main() {
    let doc = String::from("red blue red green red");
    let counts = word_counts(&doc);
    let reds = counts.get("red").copied().unwrap_or(0);
    let blues = counts.get("blue").copied().unwrap_or(0);
    println!("red={reds} blue={blues} unique={}", counts.len()); // Output: red=3 blue=1 unique=3
}'''

CH13_BROKEN = r'''use std::collections::HashMap;

fn word_counts(text: &str) -> HashMap<&str, usize> {
    let mut counts = HashMap::new();
    for word in text.split_whitespace() {
        *counts.entry(word).or_insert(0) += 1;
    }
    counts
}

fn main() {
    let doc = String::from("red blue red green red");
    let counts = word_counts(&doc);
    drop(doc);
    let reds = counts.get("red").copied().unwrap_or(0);
    let blues = counts.get("blue").copied().unwrap_or(0);
    println!("red={reds} blue={blues} unique={}", counts.len());
}'''

CH13_BODY = r'''## Collections, entries and borrowed keys

Build a word index over a document. Choose storage by access pattern, then count repeated words without copying their bytes.

### 1. The Big Picture & Mental Model (From Zero)

Imagine organizing a workshop — you pick storage furniture to match *how* you grab tools:

- **`Vec<T>` — Numbered locker row:** Contiguous RAM slab. Instant `O(1)` indexing and blazingly fast back pushes (CPU caches love contiguous arrays). Removing index `0` slides every remaining item left (`O(n)`).
- **`VecDeque<T>` — Rotating ring buffer:** Still contiguous, but `head` and `tail` wrap around the ends. Push/pop at **both** front and back is amortized `O(1)` — ideal for FIFO queues and sliding windows.
- **`HashMap<K, V>` — Coat-check room with hash tickets:** `O(1)` average lookup with randomized SipHash seeds (protecting against HashDoS). Iteration order is unspecified — never rely on it in deterministic output!
- **`BTreeMap<K, V>` — Alphabetized filing cabinet:** Stores sorted mini-arrays inside cache-friendly B-tree nodes (`O(log n)` lookup), giving you **sorted iteration** and fast **`.range(lo..hi)`** queries.
- **`HashSet<T>` / `BTreeSet<T>`:** Maps with zero-byte `()` values tracking unique membership.

And Rust's **`Entry` API**? Walking to the coat-check room **once** instead of twice: instead of hashing a key once to check `contains_key` and a second time to `insert`, `map.entry(key)` hashes **once** and returns a live handle (`Occupied` or `Vacant`) pointing right at that bucket.

### 2. Under the Hood: Memory Layout, Dispatch & Runtime Mechanics

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** When a row of lockers fills up and the school moves everyone into a brand-new, bigger hallway, anyone still pointing at the old hallway would be pointing at rubble — that is why Rust refuses to let you hold `&v[0]` while calling `v.push(4)`! Meanwhile, a word-count index can just clip sticky pointers straight onto the original book page instead of photocopying every word, and the `Entry` handle visits each coat-check hook strictly once.
>
> - **Moving lockers to a bigger hallway** → **`Vec<T>` Growth Reallocation (`0x1000` → `0x2000`)**: `push` may allocate a larger heap buffer and free the old one, so the borrow checker forbids live `&T` references across growth.
> - **Circular track with moving start/end flags** → **`VecDeque<T>` Ring Buffer (`head` / `tail`)**: Wraps logically around one contiguous allocation (`as_slices()` yields two slices) for amortized `O(1)` push/pop at both ends.
> - **Sticky pointers into one book + one trip to the hook** → **Borrowed `HashMap<&str, usize>` Keys & `Entry` API**: Keys borrow UTF-8 slices directly from `doc: String` (0 extra `String` allocs, matched by bytes), and `entry(word)` hashes once to yield `Occupied` or `Vacant`.

Let's inspect the exact memory transitions behind `Vec` reallocation, `VecDeque` wrap-around, and zero-copy borrowed keys.

#### Diagram 1: `Vec<T>` Growth Reallocation & `VecDeque<T>` Ring Buffer

```text
BEFORE push(4) on Vec (len=3, cap=3):
  STACK: v = { ptr: 0x1000, len: 3, cap: 3 }
  HEAP @ 0x1000: [ 1 | 2 | 3 ]  <-- r: &i32 points here

AFTER push(4) (buffer reallocates @ 0x2000; 0x1000 FREED!):
  STACK: v = { ptr: 0x2000, len: 4, cap: 6 }
  HEAP @ 0x1000: [ FREED ]      <-- `r` would DANGLE! Borrow checker forbids it!
  HEAP @ 0x2000: [ 1 | 2 | 3 | 4 | _ | _ ]

VecDeque<T> ring buffer (logical: [2, 3, 4], physical wrapped):
  HEAP: [ 4 | _ | 2 | 3 ]    as_slices() -> (&[2, 3], &[4])
          ^       ^
         tail    head
```

#### Diagram 2: Zero-Copy Borrowed Keys (`HashMap<&str, usize>`)

```text
STACK OWNER: doc: String -> HEAP @ 0x4000: "red blue red green red"
                                            ^   ^    ^   ^
HASHMAP BUCKETS:                            |   |    +--- same UTF-8 bytes as offset 0!
  +---------------------+-------+           |   |
  | (0x4000, 3) "red"   |   3   | <---------+   |  (0 extra String heap allocs!)
  | (0x4004, 4) "blue"  |   1   | <-------------+
  | (0x400D, 5) "green" |   1   |
  +---------------------+-------+
```

Notice `"red"` at offset 0 and offset 9 sit at different addresses, yet `str`'s `Hash` and `Eq` compare UTF-8 **bytes**, so both land in the same bucket while `counts` borrows `doc` — preventing `doc` from being dropped or mutated early!

#### Line-by-Line Hand-Trace Table (`Entry` Single-Lookup Upsert)

| Step | Iteration | Bucket State | Borrow State & Why |
|---|---|---|---|
| 1 | `word = "red"` → `counts.entry("red")` | Empty → `Entry::Vacant` | `Entry` holds `&mut counts` exclusively. |
| 2 | `.or_insert(0)` | Inserts `("red", 0)`, returns `slot: &mut usize` | Exclusive borrow moves to `slot`. |
| 3 | `*slot += 1;` | `("red", 1)`; borrow ends immediately | Non-Lexical Lifetimes free `&mut counts`. |
| 4 | `word = "blue"` → `entry("blue").or_insert(0)` | Vacant → inserts `("blue", 0)` → `1` | Still zero `String` allocations. |
| 5 | `word = "red"` → `entry("red")` | Found → `Entry::Occupied` | `.or_insert(0)` skips insert; returns `&mut 1` → `2`. |

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): `Vec` Stack vs. `VecDeque` FIFO Queue

`Vec::pop` is LIFO; `VecDeque::pop_front` is `O(1)` FIFO, and `make_contiguous()` rotates a wrapped ring into one slice when needed.

```rust
use std::collections::VecDeque;

fn main() {
    let mut undo_stack = vec!["open", "edit", "save"];
    let mut print_queue = VecDeque::from(["job1", "job2", "job3"]);

    let popped_stack = undo_stack.pop().unwrap();
    let next_job = print_queue.pop_front().unwrap();
    print_queue.push_back("job4");

    let contiguous: &[&str] = print_queue.make_contiguous();
    println!("stack={popped_stack} first_job={next_job} remaining={contiguous:?}"); // Output: stack=save first_job=job1 remaining=["job2", "job3", "job4"]
}
```

**Try This Experiment:** Drain `print_queue` with `while let Some(j) = print_queue.pop_front()` and compare with `while let Some(a) = undo_stack.pop()`.

#### Walkthrough 2 (Subtle Twist): `Entry` Power Moves & `Borrow<str>` Zero-Alloc Lookups

`.or_insert(expr)` evaluates `expr` **eagerly** even on a hit — use `.or_insert_with(|| ...)` for allocating defaults! Also, `HashMap<String, V>::get_mut("slice")` accepts `&str` via `Borrow<str>` with zero allocation, avoiding `word.to_owned()` on repeated hits!

```rust
use std::collections::HashMap;

fn main() {
    let mut positions: HashMap<String, Vec<usize>> = HashMap::new();
    for (idx, &word) in ["rust", "cargo", "rust", "clippy", "rust"].iter().enumerate() {
        // Check get_mut(&str) first to avoid allocating a String on repeated hits!
        if let Some(list) = positions.get_mut(word) {
            list.push(idx);
        } else {
            positions.insert(word.to_owned(), vec![idx]);
        }
    }

    let mut scores: HashMap<&str, i32> = HashMap::new();
    for (team, delta) in [("alpha", 10), ("beta", 5), ("alpha", 7)] {
        scores.entry(team).and_modify(|s| *s += delta).or_insert_with(|| delta);
    }
    println!("rust_pos={:?} alpha={}", positions["rust"], scores["alpha"]); // Output: rust_pos=[0, 2, 4] alpha=17
}
```

**Try This Experiment:** Count how many `String` allocations occur over 100,000 repeats of `"rust"` using `get_mut` first vs `entry(word.to_owned())`!

#### Walkthrough 3 (Production): `BTreeMap` Time Ranges & `HashSet` Deduplication

`BTreeMap::range(100..300)` walks only keys inside `[100, 300)` in `O(log n + k)` sorted order, while `HashSet::insert` returns `true` strictly on a value's first sighting.

```rust
use std::collections::{BTreeMap, HashSet};

fn main() {
    let events = BTreeMap::from([
        (300u64, "auth"), (100, "auth"), (200, "billing"), (250, "search"), (450, "worker"),
    ]);
    let mut seen = HashSet::new();
    let mut first_sightings = Vec::new();

    for (&ts, &service) in events.range(100..300) {
        if seen.insert(service) {
            first_sightings.push((ts, service));
        }
    }
    println!("unique={} first_sightings={first_sightings:?}", seen.len()); // Output: unique=3 first_sightings=[(100, "auth"), (200, "billing"), (250, "search")]
}
```

**Try This Experiment:** Change `100..300` to `100..=300` and verify `(300, "auth")` is visited yet `seen.insert("auth")` returns `false`.

### 4. Side-by-Side Comparisons & Famous Traps

| Collection | Layout | Push / Insert | Lookup | Ordered? | Killer Feature |
|---|---|---|---|---|---|
| `Vec<T>` | Contiguous array | `O(1)` back, `O(n)` front | `O(1)` index | Insertion | Best cache locality; default Rust collection. |
| `VecDeque<T>` | Ring buffer | `O(1)` front & back | `O(1)` index | Insertion | Fast FIFO queues & sliding windows. |
| `HashMap<K, V>` | SwissTable | `O(1)` expected | `O(1)` expected | **No** | Fastest lookup + `Entry` API. |
| `BTreeMap<K, V>` | B-tree nodes | `O(log n)` | `O(log n)` | **Yes** | Sorted reports & `.range(lo..hi)`. |
| `HashSet<T>` | `HashMap<T, ()>` | `O(1)` expected | `O(1)` expected | **No** | Fast deduplication (`insert -> bool`). |

> **Famous Trap + Official Fix**
>
> **The Trap:** Holding `&nums[0]` across `nums.push(30)`, OR dropping an owner `String` while a `HashMap<&str, usize>` still borrows its bytes:
>
> ```text
> let mut nums = vec![10, 20];
> let first = &nums[0];   // shared borrow starts
> nums.push(30);          // COMPILE ERROR: reallocation could move & free buffer!
> println!("{first}");
> ```
>
> **Why it happens:** `Vec::push` may allocate a new buffer and free the old address, leaving `first` dangling.
>
> **Official Fix:** Save an integer index (`let i = 0;`) or copy small `Copy` values before pushing; keep the source `String` alive past the last use of `HashMap<&str, V>`.

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** A coat-check room hands back coats in a random shuffled order every day, so before printing the top-K leaderboard you MUST sort by score — and break ties alphabetically — so every run prints the exact same winners without crashing if fewer than `k` players showed up.
>
> - **Simple Rule** → **Engineering Invariant**: Count zero-copy `&str` keys in a single `HashMap::entry` pass, sort deterministically by `(count desc, word asc)` via `c2.cmp(c1).then_with(|| w1.cmp(w2))`, and cap results safely with `ranked.truncate(k)`.
> - **What Breaks First** → **Real Failure Mode**: Skipping the alphabetical tie-breaker exposes `HashMap`'s randomized SipHash order (flaky CI tests!), and slicing `&ranked[..k]` panics whenever `k` exceeds the number of unique words.

**Systems Problem:** Build a **Deterministic Top-K Word Frequency Report** borrowing `&str` slices directly from `doc`, sorted by highest count first with alphabetical tie-breaking.

1. **Contract & Invariant:** Inputs `doc: &str, k: usize` → `Vec<(&str, usize)>` of length `min(k, unique)`. 100% deterministic across runs (never leaks `HashMap`'s random seed) and zero `String` allocations.
2. **Edge-Case Interrogation:** Empty `doc`, `k == 0`, or `k > unique` must never panic (`truncate(k)` is safe where `&v[..k]` panics!). Tied counts (`"err"` and `"warn"` both at 2) MUST use `.then_with(|| w1.cmp(w2))` so hash order never breaks determinism.
3. **Plan & Hand-Trace:** Count via `HashMap::entry`, collect to `Vec`, sort by `(count desc, word asc)`, `truncate(k)`.

| Step | Action | State | Why |
|---|---|---|---|
| 1 | Count `"warn err info warn err debug"` | `{"warn":2, "err":2, "info":1, "debug":1}` | Single pass, 0 string clones. |
| 2 | Sort `(count desc, word asc)` | `[("err",2), ("warn",2), ("debug",1), ("info",1)]` | Alphabetical tie-break removes hash randomness. |
| 3 | `truncate(2)` | `[("err", 2), ("warn", 2)]` | Safe even when `k > len`. |

4. **Annotated Clean Runnable Rust Code:**

```rust
use std::collections::HashMap;

fn top_k_words(doc: &str, k: usize) -> Vec<(&str, usize)> {
    let mut counts: HashMap<&str, usize> = HashMap::new();
    for word in doc.split_whitespace() {
        counts.entry(word).and_modify(|c| *c += 1).or_insert(1);
    }
    let mut ranked: Vec<(&str, usize)> = counts.into_iter().collect();
    ranked.sort_unstable_by(|(w1, c1), (w2, c2)| c2.cmp(c1).then_with(|| w1.cmp(w2)));
    ranked.truncate(k);
    ranked
}

fn main() {
    let log = "warn err info warn err debug";
    assert_eq!(top_k_words("", 5), vec![]);
    assert_eq!(top_k_words(log, 0), vec![]);
    let top2 = top_k_words(log, 2);
    println!("{top2:?}"); // Output: [("err", 2), ("warn", 2)]
}
```

5. **Scientific Debugging Habit:** If a `HashMap`-based test flakes in CI, suspect randomized hash iteration order immediately — sort outputs or switch to `BTreeMap` before comparing.

### 6. Build-It-Yourself Mini-Project Lab

Build a **Zero-Copy Document Concordance** from the editor's Starter Blueprint:

- **Starter Blueprint:** Counts words in `HashMap<&str, usize>` borrowing directly from `doc: String` (`red=3 blue=1 unique=3`).
- **Level 1 · Core:** Upgrade to `BTreeMap<&str, Vec<usize>>` using `.entry(word).or_insert_with(Vec::new).push(idx)` for sorted positions.
- **Level 2 · Edge-Case Armor:** Strip trailing punctuation (`.`, `,`, `!`) and prove `counts.get("missing")` returns `None` cleanly instead of panicking like `counts["missing"]`.
- **Level 3 · Senior Engineer Upgrade:** Add a `VecDeque<&str>` sliding window of size 3 paired with a live frequency map that decrements and removes words when they fall out of the window.

**Repair exercise**

Keep `doc` alive until after `counts` finishes reading its borrowed `&str` keys.

```rust
use std::collections::HashMap;

fn word_counts(text: &str) -> HashMap<&str, usize> {
    let mut counts = HashMap::new();
    for word in text.split_whitespace() {
        *counts.entry(word).or_insert(0) += 1;
    }
    counts
}

fn main() {
    let doc = String::from("red blue red green red");
    let counts = word_counts(&doc);
    drop(doc);
    let reds = counts.get("red").copied().unwrap_or(0);
    let blues = counts.get("blue").copied().unwrap_or(0);
    println!("red={reds} blue={blues} unique={}", counts.len());
}
```

**Expected stdout**

```text
red=3 blue=1 unique=3
```'''

CH14_STARTER = r'''fn main() {
    let rows: &[&[i32]] = &[&[1, 4, 2], &[3, 8, 5, 9]];
    let total_rise: i32 = rows
        .iter()
        .flat_map(|row| row.windows(2))
        .filter(|pair| pair[1] > pair[0])
        .map(|pair| pair[1] - pair[0])
        .fold(0, |acc, step| acc + step);
    println!("total_rise={total_rise}"); // Output: total_rise=12
}'''

CH14_BROKEN = r'''fn main() {
    let rows: &[&[i32]] = &[&[1, 4, 2], &[3, 8, 5, 9]];
    let total_rise: i32 = rows
        .iter()
        .map(|row| row.windows(2))
        .filter(|pair| pair[1] > pair[0])
        .map(|pair| pair[1] - pair[0])
        .fold(0, |acc, step| acc + step);
    println!("total_rise={total_rise}");
}'''

CH14_BODY = r'''## Iterator pipelines and closure captures

Turn nested samples into a streaming calculation. Track who owns each item, which captures can change and when the pipeline actually runs.

### 1. The Big Picture & Mental Model (From Zero)

Imagine inspecting apples on an orchard conveyor belt. Eager array pipelines wash all 10,000 apples into Crate 1, filter into Crate 2, weigh into Crate 3, and sum Crate 3 — wasting three intermediate heap allocations!

Rust's **lazy iterator pipeline** is a single hand-cranked assembly line. Each adapter (`flat_map`, `filter`, `map`) builds a tiny blueprint struct on the stack — **nothing runs** until a consumer (`fold`, `sum`, `collect`, `for`) cranks `.next()`, pulling **one item at a time** end-to-end. Because every concrete adapter type is known at compile time, LLVM fuses the entire chain into **one tight register loop** (zero-cost abstraction!).

And **closures** (`|x| x + offset`)? Simply anonymous compiler-generated structs holding captured variables, automatically implementing:
- **`Fn`**: reads captures via `&self` (callable many times, even concurrently).
- **`FnMut`**: mutates captures via `&mut self` (callable many times sequentially).
- **`FnOnce`**: consumes captures by value `self` (callable at least once; moving a captured non-`Copy` value out limits it to `FnOnce`).

### 2. Under the Hood: Memory Layout, Dispatch & Runtime Mechanics

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Chaining `flat_map`, `filter`, and `map` is like snapping Russian nesting dolls together on your desk — zero conveyor belts move and zero heap crates get bought until `fold` cranks the outer handle and pulls one item at a time straight through every layer. And each tiny closure inside is just a secret compiler-built pocket holding either a read-only peek (`Fn`), an edit pen (`FnMut`), or an owned toy (`FnOnce`).
>
> - **Nested Russian dolls pulled one item at a time** → **Zero-Allocation Stacked Iterator (`Map<Filter<FlatMap<...>>>`)**: Every adapter wraps the previous iterator inline on the stack (0 heap bytes), pulling items lazily on each `next()` call from `fold`.
> - **Secret compiler-built pocket holding captures** → **Closure Desugaring (`struct __Bump<'a> { hits: &'a mut i32 }`)**: `rustc` lowers each closure into an anonymous struct implementing the strongest traits its body permits (`Fn` ⊂ `FnMut` ⊂ `FnOnce`).
> - **Asking for the least permission needed** → **`Fn` / `FnMut` / `FnOnce` Subtype Hierarchy**: Accepting `FnOnce` or `FnMut` in APIs welcomes more callers, while closures automatically implement `Fn` whenever they only read their captures.

Let's inspect the nested stack layout of an iterator chain and the exact struct `rustc` generates for a closure.

#### Diagram 1: Zero-Allocation Nested Iterator Chain & Closure Desugaring

```text
ITERATOR PIPELINE ON THE STACK (0 bytes allocated on the heap!):
  Map {
      iter: Filter {
          iter: FlatMap {
              outer: slice::Iter(&rows),
              inner: Option<Windows<i32>>,
              f:     |r| r.windows(2),      // zero-sized closure!
          },
          pred: |p| p[1] > p[0],            // zero-sized closure!
      },
      f: |p| p[1] - p[0],                   // zero-sized closure!
  }
  PULL FLOW: fold <-- next() <-- Map <-- Filter <-- FlatMap <-- rows

CLOSURE DESUGARING:
  let mut hits = 0;                 struct __Bump<'a> { hits: &'a mut i32 }
  let mut bump = |n| hits += n; ==> impl<'a> FnMut<(i32,)> for __Bump<'a> { ... }

SUBTYPE HIERARCHY:  Fn  (subset of)  FnMut  (subset of)  FnOnce
  Accept the WEAKEST bound you need; closures implement the STRONGEST traits allowed!
```

#### Line-by-Line Hand-Trace Table (Lazy Pipeline on `&[&[1, 4, 2], &[3, 8]]`)

| Step | `fold` Pull | `FlatMap` Yields | `Filter (p[1] > p[0])` | `Map (p[1] - p[0])` | `acc` |
|---|---|---|---|---|---|
| 1 | Pull 1 | `Some(&[1, 4])` (row 0) | `4 > 1` → pass | `3` | `3` |
| 2 | Pull 2 | `Some(&[4, 2])` (row 0) | `2 > 4` → drop (loops internally!) | *(skipped)* | `3` |
| 3 | *(internal)* | row 1 → `Some(&[3, 8])` | `8 > 3` → pass | `5` | `8` |
| 4 | Pull 3 | `None` (exhausted) | `None` | `None` | Returns `8` |

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Custom Pull Iterator + Three Borrowing Modes

`iter()` lends `&T`, `iter_mut()` lends `&mut T`, and `into_iter()` transfers owned `T` out of the `Vec`.

```rust
struct Countdown(u8);

impl Iterator for Countdown {
    type Item = u8;
    fn next(&mut self) -> Option<u8> {
        if self.0 == 0 { return None; }
        let current = self.0;
        self.0 -= 1;
        Some(current)
    }
}

fn main() {
    let sum: u16 = Countdown(4).map(u16::from).sum(); // 4+3+2+1 = 10

    let mut labels = vec![String::from("cpu"), String::from("mem")];
    let total_bytes: usize = labels.iter().map(String::len).sum();
    for label in labels.iter_mut() { label.push_str("_ok"); }
    let first_owned: String = labels.into_iter().next().unwrap();
    println!("sum={sum} bytes={total_bytes} first={first_owned}"); // Output: sum=10 bytes=6 first=cpu_ok
}
```

**Try This Experiment:** Call `.fuse()` on a custom iterator that yields `Some` after `None` — `Fuse` guarantees permanent exhaustion after the very first `None`.

#### Walkthrough 2 (Subtle Twist): `move` Keyword vs. `Fn` / `FnMut` / `FnOnce`

**Key rule:** `move` controls *how captures enter* the closure (by value instead of borrow), NOT which `Fn*` trait it implements! A `move` closure owning a `String` that only reads `.len()` still implements **`Fn`**!

```rust
fn call_twice_shared(f: impl Fn() -> usize) -> usize { f() + f() }
fn call_twice_mut(mut f: impl FnMut()) { f(); f(); }
fn call_once(f: impl FnOnce() -> String) -> String { f() }

fn main() {
    let tag = String::from("metrics");
    let measure = move || tag.len();       // Owns `tag`, only reads -> still `Fn`!
    let len_sum = call_twice_shared(measure);

    let mut count = 0;
    call_twice_mut(|| count += 1);         // Mutates `&mut count` -> `FnMut`

    let payload = String::from("done");
    let consume = move || payload;         // Moves `payload` out -> `FnOnce` only!
    let out = call_once(consume);

    println!("len_sum={len_sum} count={count} out={out}"); // Output: len_sum=14 count=2 out=done
}
```

**Try This Experiment:** Change `call_twice_mut` to `impl Fn()` and read how `rustc` diagnoses why mutating `count` needs `FnMut`.

#### Walkthrough 3 (Production): Short-Circuiting Fallible Streams with `try_fold`

`try_fold` lets a streaming accumulator return `Result` and **stop immediately** on the first malformed token or overflow — zero intermediate `Vec`s!

```rust
fn sum_valid_samples(lines: &[&str]) -> Result<u32, String> {
    lines
        .iter()
        .map(|s| s.trim())
        .filter(|s| !s.is_empty() && !s.starts_with('#'))
        .try_fold(0u32, |acc, token| {
            let value = token.parse::<u32>().map_err(|_| format!("bad:{token}"))?;
            acc.checked_add(value).ok_or_else(|| String::from("overflow"))
        })
}

fn main() {
    let ok = sum_valid_samples(&["# header", " 10 ", "", "25", "5"]);
    let bad = sum_valid_samples(&["10", "oops", "999"]); // halts at "oops"!
    println!("ok={ok:?} bad={bad:?}"); // Output: ok=Ok(40) bad=Err("bad:oops")
}
```

**Try This Experiment:** Pass `&["4294967295", "1"]` to confirm `checked_add` short-circuits with `Err("overflow")`.

### 4. Side-by-Side Comparisons & Famous Traps

| Method / Trait | Receiver | Item / Access | Repeatable? | Typical Role |
|---|---|---|---|---|
| `v.iter()` | `&Vec<T>` | `&T` | Yes | Read-only sums, filters, searches. |
| `v.iter_mut()` | `&mut Vec<T>` | `&mut T` | Yes | In-place mutation. |
| `v.into_iter()` | `Vec<T>` | Owned `T` | No (consumes) | Moving items without cloning. |
| `Fn` | `&self` | Read captures | Yes (concurrent) | Pure predicates, shared callbacks. |
| `FnMut` | `&mut self` | Mutate captures | Yes (sequential) | Counters, accumulators, `Iterator::map`. |
| `FnOnce` | `self` | Move captures out | **Once only** | `thread::spawn`, `unwrap_or_else`, one-shot callbacks. |

> **Famous Trap + Official Fix**
>
> **The Trap:** Writing `.map(...)` for side effects without a consumer:
>
> ```text
> let mut logged = 0;
> [1, 2, 3].iter().map(|x| { logged += x; });
> // WARNING: unused `Map` that must be used -> `logged` stays 0!
> ```
>
> **Why it happens:** Adapters only build lazy iterator structs; nothing runs until `.next()` is driven.
>
> **Official Fix:** Use a plain `for` loop (idiomatic for side effects), `.for_each(...)`, or a value consumer like `.fold`/`.sum`/`.collect`. Never allocate a throwaway `Vec` with `.collect()` just to force side effects!

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** If you only inspect *pairs* of neighboring numbers, a lone poisoned reading sitting in a 1-item bucket slips right past unnoticed! Check every raw reading for the poison code first, then measure jumps inside each bucket using a wider ruler so huge jumps never overflow.
>
> - **Simple Rule** → **Engineering Invariant**: Scan raw samples for `i32::MIN` sentinels *before* `windows(2)`, keep pairs strictly within each batch via `flat_map(|b| b.windows(2))`, and widen operands via `i64::from` before subtracting.
> - **What Breaks First** → **Real Failure Mode**: Checking only `windows(2)` pairs misses a 1-element fault batch `&[i32::MIN]`, and subtracting `i32` values directly overflows on wide swings like `[i32::MIN + 1, i32::MAX]`.

**Systems Problem:** Build a **Zero-Allocation Streaming Spike Detector** over `&[&[i32]]` counting positive deltas `> threshold`, immediately rejecting `i32::MIN` fault sentinels, and never crossing batch boundaries.

1. **Contract & Invariant:** Returns `Result<(usize, i64), &'static str>` with 0 heap allocations, no `i32` subtraction overflow (widen to `i64` first!), and strict intra-batch pairing.
2. **Edge-Case Interrogation:** A 1-element batch `&[i32::MIN]` yields 0 pairs from `windows(2)` — checking only pairs would **miss** that fault! Check raw samples for `i32::MIN` first. Widening to `i64` avoids overflow on `[i32::MIN + 1, i32::MAX]`.
3. **Plan & Hand-Trace:** Scan raw samples with `.any(|&v| v == i32::MIN)`, then stream `flat_map(|b| b.windows(2))` → widen delta to `i64` → filter `> threshold` → `fold` into `(count, sum)`.

| Step | Batch | Pair | `i64` Delta | `> 3`? | `(count, sum)` |
|---|---|---|---|---|---|
| 1 | `&[10]` | none (`10 != MIN`) | — | — | `(0, 0)` |
| 2 | `&[2, 7, 5, 12]` | `[2, 7]` | `5` | Yes | `(1, 5)` |
| 3 | `&[2, 7, 5, 12]` | `[7, 5]` | `-2` | No | `(1, 5)` |
| 4 | `&[2, 7, 5, 12]` | `[5, 12]` | `7` | Yes | `(2, 12)` |

4. **Annotated Clean Runnable Rust Code:**

```rust
fn detect_spikes(batches: &[&[i32]], threshold: i32) -> Result<(usize, i64), &'static str> {
    if batches.iter().flat_map(|b| b.iter()).any(|&v| v == i32::MIN) {
        return Err("sentinel");
    }
    let limit = i64::from(threshold);
    let summary = batches
        .iter()
        .flat_map(|batch| batch.windows(2))
        .map(|pair| i64::from(pair[1]) - i64::from(pair[0]))
        .filter(|&delta| delta > limit)
        .fold((0usize, 0i64), |(count, total), delta| (count + 1, total + delta));
    Ok(summary)
}

fn main() {
    let ok_batches: &[&[i32]] = &[&[10], &[2, 7, 5, 12], &[]];
    let bad_batch: &[&[i32]] = &[&[i32::MIN]];
    assert_eq!(detect_spikes(bad_batch, 3), Err("sentinel"));
    let res = detect_spikes(ok_batches, 3).unwrap();
    println!("spikes={} delta_sum={}", res.0, res.1); // Output: spikes=2 delta_sum=12
}
```

5. **Scientific Debugging Habit:** When an iterator chain produces confusing reference types (`&&&i32`), temporarily insert `.inspect(|item| { let _: () = item; })` — `rustc` prints the exact type flowing through that pipeline stage.

### 6. Build-It-Yourself Mini-Project Lab

Build a **Zero-Allocation Streaming Metrics Pipeline** from the editor's Starter Blueprint:

- **Starter Blueprint:** Flattens per-row `windows(2)`, keeps rises, and folds into `total_rise=12`.
- **Level 1 · Core:** Add `&[]` and `&[99]` rows and compute `(total_rise, max_single_rise)` in ONE `.fold(...)` pass.
- **Level 2 · Edge-Case Armor:** Switch `.fold` to `.try_fold` using `checked_sub` and `checked_add` so extreme deltas return `Err("overflow")` cleanly.
- **Level 3 · Senior Engineer Upgrade:** Extract `fn summarize_rows<F: FnMut(i32, i32) -> bool>(rows: &[&[i32]], mut keep: F) -> i64` and pass a stateful `FnMut` closure that counts skipped drops while summing rises.

**Repair exercise**

Flatten the per-row `Windows` iterators with `flat_map` before filtering pairs.

```rust
fn main() {
    let rows: &[&[i32]] = &[&[1, 4, 2], &[3, 8, 5, 9]];
    let total_rise: i32 = rows
        .iter()
        .map(|row| row.windows(2))
        .filter(|pair| pair[1] > pair[0])
        .map(|pair| pair[1] - pair[0])
        .fold(0, |acc, step| acc + step);
    println!("total_rise={total_rise}");
}
```

**Expected stdout**

```text
total_rise=12
```'''


def lessons():
    return [
        {
            "id": "rs-13-collections-entries",
            "order": 33,
            "language": "rust",
            "module": 13,
            "phase": 2,
            "phase_title": "Phase 2 · Traits, Errors & Iterators",
            "day": 3,
            "sprint_minutes": 45,
            "title": "M13 · Collections, entries and borrowed keys",
            "summary": "Build a word index over a document. Choose storage by access pattern, then count repeated words without copying their bytes.",
            "body_md": CH13_BODY,
            "builtins": [
                {"name": "Vec<T>", "signature": "v.push(x) / v.pop()", "summary": "Contiguous growable array with O(1) indexing and amortized O(1) end operations."},
                {"name": "VecDeque<T>", "signature": "q.push_back(x) / q.pop_front()", "summary": "Ring-buffer double-ended queue with amortized O(1) pushes and pops at both ends."},
                {"name": "HashMap::entry", "signature": "map.entry(k).and_modify(f).or_insert_with(g)", "summary": "Single-lookup handle (Occupied/Vacant) for atomic in-place upsert without double hashing."},
                {"name": "or_insert_with", "signature": "entry.or_insert_with(Vec::new)", "summary": "Lazily construct a default value only when the map key is absent."},
                {"name": "Borrow<Q>", "signature": "map_of_strings.get(\"slice\")", "summary": "Look up owned keys (String) using a borrowed view (&str) with zero allocation."},
                {"name": "BTreeMap::range", "signature": "map.range(start..end)", "summary": "Iterate keys in sorted Ord order within a bounded range in O(log n + k) time."},
                {"name": "HashSet::insert", "signature": "set.insert(val) -> bool", "summary": "Insert a value and return true only if it was not already present."},
            ],
            "starter": CH13_STARTER,
            "quiz": [
                {
                    "id": "rs-m13-q1",
                    "kind": "predict",
                    "question": "What does the word-count starter print to stdout?",
                    "code": CH13_STARTER.replace(" // Output: red=3 blue=1 unique=3", ""),
                    "options": ["red=3 blue=1 unique=3", "red=1 blue=1 unique=5", "red=3 blue=1 unique=5", "red=2 blue=1 unique=3"],
                    "answer": 0,
                    "explanation": "Slices with identical UTF-8 bytes hash and compare equal even at different offsets, so \"red\" accumulates to 3 across 3 unique words.",
                },
                {
                    "id": "rs-m13-q2",
                    "kind": "bug",
                    "question": "Why does the borrow checker reject `drop(doc);` before `counts.get(\"red\")`?",
                    "code": CH13_BROKEN,
                    "options": [
                        "String cannot be passed to drop()",
                        "counts stores &str keys borrowing directly from doc's heap buffer",
                        "HashMap::get requires a mutable reference to doc",
                        "copied() moves ownership of doc",
                    ],
                    "answer": 1,
                    "explanation": "Freeing doc while counts still holds &str slices into doc's buffer would leave dangling pointers inside the map's keys.",
                },
                {
                    "id": "rs-m13-q3",
                    "kind": "concept",
                    "question": "Why should you prefer `.or_insert_with(Vec::new)` over `.or_insert(build_default())` when `build_default()` allocates?",
                    "code": "",
                    "options": [
                        "or_insert cannot accept non-Copy types",
                        "or_insert_with runs the closure only when the entry is Vacant, avoiding wasted work on hits",
                        "or_insert hashes the key twice",
                        "or_insert_with sorts the HashMap keys automatically",
                    ],
                    "answer": 1,
                    "explanation": "Function arguments to or_insert are evaluated eagerly before entry lookup; or_insert_with delays evaluation until a Vacant slot is confirmed.",
                },
                {
                    "id": "rs-m13-q4",
                    "kind": "concept",
                    "question": "Which standard collection supports O(1) amortized FIFO `pop_front()` without shifting all remaining elements?",
                    "code": "",
                    "options": ["Vec<T>", "HashMap<usize, T>", "BTreeSet<T>", "VecDeque<T>"],
                    "answer": 3,
                    "explanation": "VecDeque stores elements in a wrap-around ring buffer, so advancing the head index takes O(1) time instead of shifting O(n) elements.",
                },
                {
                    "id": "rs-m13-q5",
                    "kind": "concept",
                    "question": "Why does holding `let r = &v[0];` across `v.push(99);` fail to compile?",
                    "code": "",
                    "options": [
                        "Indexing always consumes the Vec",
                        "push requires T: Copy",
                        "push may reallocate and move the Vec's backing buffer, invalidating r",
                        "Vec elements are immutable after creation",
                    ],
                    "answer": 2,
                    "explanation": "Growing a Vec allocates a new buffer and frees the old one; Rust prevents use-after-free by disallowing simultaneous shared and exclusive borrows.",
                },
            ],
            "syntax_drill": {
                "prompt": "Keep doc alive until after counts finishes reading its borrowed &str keys.",
                "broken_code": CH13_BROKEN,
                "expected_stdout": "red=3 blue=1 unique=3",
            },
        },
        {
            "id": "rs-14-iterators-closures",
            "order": 34,
            "language": "rust",
            "module": 14,
            "phase": 2,
            "phase_title": "Phase 2 · Traits, Errors & Iterators",
            "day": 3,
            "sprint_minutes": 45,
            "title": "M14 · Iterator pipelines and closure captures",
            "summary": "Turn nested samples into a streaming calculation. Track who owns each item, which captures can change and when the pipeline actually runs.",
            "body_md": CH14_BODY,
            "builtins": [
                {"name": "Iterator::next", "signature": "fn next(&mut self) -> Option<Self::Item>", "summary": "Core pull protocol: yields Some(item) until exhausted (None)."},
                {"name": "iter / iter_mut / into_iter", "signature": "v.iter() -> &T | v.iter_mut() -> &mut T | v.into_iter() -> T", "summary": "Select shared borrow, exclusive borrow, or ownership transfer when iterating."},
                {"name": "flat_map", "signature": "it.flat_map(|row| row.windows(2))", "summary": "Map each item into an iterable and lazily flatten all inner items into one stream."},
                {"name": "windows", "signature": "slice.windows(n)", "summary": "Yield overlapping borrowed sub-slices of positive width n without allocating."},
                {"name": "fold / try_fold", "signature": "it.try_fold(init, |acc, x| -> Result<Acc, E>)", "summary": "Consume an iterator into an accumulator; try_fold short-circuits immediately on Err/None."},
                {"name": "Fn / FnMut / FnOnce", "signature": "impl Fn(&T) | impl FnMut(&mut T) | impl FnOnce(T)", "summary": "Closure call traits ordered by how they access captured state (&self, &mut self, self)."},
                {"name": "fuse", "signature": "it.fuse()", "summary": "Guarantee permanent exhaustion: every next() after the first None stays None."},
            ],
            "starter": CH14_STARTER,
            "quiz": [
                {
                    "id": "rs-m14-q1",
                    "kind": "predict",
                    "question": "What does the rising-delta pipeline starter print to stdout?",
                    "code": CH14_STARTER.replace(" // Output: total_rise=12", ""),
                    "options": ["total_rise=8", "total_rise=12", "total_rise=15", "total_rise=9"],
                    "answer": 1,
                    "explanation": "Row 0 rises: 4-1=3. Row 1 rises: 8-3=5 and 9-5=4. Total = 3 + 5 + 4 = 12.",
                },
                {
                    "id": "rs-m14-q2",
                    "kind": "bug",
                    "question": "Why does replacing `.flat_map` with `.map` cause `pair[1] > pair[0]` to fail compilation?",
                    "code": CH14_BROKEN,
                    "options": [
                        "windows(2) requires mutable slices",
                        "fold cannot sum i32 values",
                        "map yields a `Windows<i32>` iterator per row instead of individual `&[i32]` pairs",
                        "filter requires FnOnce instead of FnMut",
                    ],
                    "answer": 2,
                    "explanation": "map preserves one output item per row (a Windows iterator), which cannot be indexed; flat_map drains each row's windows into &[i32] pairs.",
                },
                {
                    "id": "rs-m14-q3",
                    "kind": "concept",
                    "question": "A `move` closure owns a `String` named `s`, and its body only returns `s.len()`. Which traits does it implement?",
                    "code": "",
                    "options": [
                        "Fn, FnMut, and FnOnce",
                        "FnOnce only, because move was written",
                        "FnMut and FnOnce only",
                        "None until Copy is derived",
                    ],
                    "answer": 0,
                    "explanation": "`move` controls how captures enter the closure (by value); since the body only reads `s` via `&self`, the closure still implements Fn (and thus FnMut and FnOnce).",
                },
                {
                    "id": "rs-m14-q4",
                    "kind": "concept",
                    "question": "What happens if you write `nums.iter().map(|x| println!(\"{x}\"));` as a standalone statement?",
                    "code": "",
                    "options": [
                        "Every element is printed in reverse order",
                        "Nothing is printed because iterator adapters are lazy until consumed",
                        "It panics at runtime",
                        "It allocates a Vec and prints all elements",
                    ],
                    "answer": 1,
                    "explanation": "Adapters like map only construct an iterator struct; without a consumer (for loop, for_each, fold, collect), next() is never called.",
                },
                {
                    "id": "rs-m14-q5",
                    "kind": "concept",
                    "question": "Which iterator consumer lets you accumulate values while aborting immediately on the first `Err` without collecting an intermediate `Vec`?",
                    "code": "",
                    "options": ["inspect", "windows", "fuse", "try_fold"],
                    "answer": 3,
                    "explanation": "try_fold threads an accumulator through a fallible closure and returns the first Err (or None) immediately without pulling remaining items.",
                },
            ],
            "syntax_drill": {
                "prompt": "Flatten the per-row Windows iterators with flat_map before filtering pairs.",
                "broken_code": CH14_BROKEN,
                "expected_stdout": "total_rise=12",
            },
        },
    ]
