"""Deep Rust Chapters 15-16: Smart Pointers/Interior Mutability and Concurrency/Channels."""

CH15_STARTER = r'''use std::sync::{Arc, OnceLock};

fn main() {
    let config = Arc::new(OnceLock::new());
    let worker = Arc::clone(&config);

    let first = worker.get_or_init(|| 21u32);
    let second = config.get_or_init(|| 99u32);

    println!("first={first} second={second} sum={}", first + second); // Output: first=21 second=21 sum=42
}'''

CH15_BROKEN = r'''use std::sync::{Arc, OnceLock};

fn main() {
    let config = Arc::new(OnceLock::new());
    let worker = config;

    let first = worker.get_or_init(|| 21u32);
    let second = config.get_or_init(|| 99u32);

    println!("first={first} second={second} sum={}", first + second);
}'''

CH15_BODY = r'''## Smart pointers and interior mutability

Choose a wrapper by answering three questions. Who owns the value, who can mutate it and which threads can reach it?

### 1. The Big Picture & Mental Model (From Zero)

Rust's base rule — *one owner, plus either many `&T` readers OR one `&mut T` writer* — covers 90% of code. When you build **recursive trees**, **shared graphs**, or **multi-thread caches**, Rust avoids stop-the-world garbage collection by offering small, composable smart pointers:

- **`Box<T>` — Single-key warehouse locker:** Unique heap ownership, fixed 8-byte pointer size (breaks infinite recursive type sizes!).
- **`Rc<T>` — Shared apartment with door tally (single-threaded):** `Rc::clone(&p)` copies an 8-byte pointer and increments `strong` (`+1`) — never deep-copying the data. Dropping the last strong owner destroys `T`.
- **`Weak<T>` — Forwarding address card (non-owning):** Lets children point back to parents without bumping `strong`. Calling `.upgrade()` returns `Option<Rc<T>>` (`None` once `strong == 0`), breaking memory-leaking reference cycles!
- **`Arc<T>` — Thread-safe shared apartment:** Same as `Rc`, using hardware **atomic** reference counts so handles can cross threads.
- **`Cell<T>` & `RefCell<T>` — Interior mutability (mutating behind `&self`, built on `UnsafeCell<T>`):**
  - `Cell<T>` swaps or copies whole values without handing out references — zero runtime borrow counter, cannot panic!
  - `RefCell<T>` enforces "many readers OR one writer" at **runtime** via `Ref`/`RefMut` guards (panics on conflict, or returns `Err` via `try_borrow_mut()`).
- **`OnceLock<T>` — Museum display case:** Empty once, safely initialized by the first caller (`get_or_init`), then read lock-free `&T` forever across threads.

### 2. Under the Hood: Memory Layout, Dispatch & Runtime Mechanics

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Picture a shared apartment box on the heap with two clicker counters bolted onto the door: "renters (`strong`)" and "pen pals (`weak`)." The instant the last renter moves out (`strong == 0`), the furniture (`value`) is thrown away immediately — only the empty mailbox stays until the last pen pal leaves so `.upgrade()` safely sees "vacant (`None`)." Inside `RefCell`, a tiny bathroom occupancy dial (`0`, `+N`, `-1`) enforces one writer OR many readers while the program runs.
>
> - **Door with renters & pen-pal clickers** → **`RcBox` Control Block (`strong`, `weak`, `value`)**: Dropping the last `Rc` drops `value` immediately even while `Weak` handles exist; `weak.upgrade()` checks `strong > 0` and returns `None` cleanly.
> - **Runtime occupancy dial on the door** → **`RefCell<T>` (`borrow: Cell<isize>` + `UnsafeCell<T>`)**: Tracks `0` (idle), `+N` (`Ref<T>` readers), or `-1` (`RefMut<T>` writer) at runtime, returning `Err` from `try_borrow_mut()` on conflict.
> - **Short-lived keycard that flips the dial back** → **RAII `Ref` / `RefMut` Guards**: Dropping `r` resets `borrow` from `+1` to `0`, immediately permitting `*p.borrow_mut() += 5` without panicking.

Let's inspect the exact heap control blocks behind `Rc`/`Weak` and `RefCell`.

#### Diagram 1: `Rc<String>` Control Block & `RefCell` Borrow Flag

```text
BEFORE DROP (a, b strong; w weak):
  STACK:                   HEAP (RcBox @ 0x6000):
    a, b (strong) -------->+---------------------------------------------+
    w    (weak)   ........>| strong: 2 | weak: 2* | value: String("ink") |
                           +---------------------------------------------+
                           (*std keeps +1 implicit weak while strong > 0)

AFTER drop(a); drop(b); (strong hits 0 while `w` still lives):
  STACK:                   HEAP (RcBox @ 0x6000):
    w (weak)      ........>| strong: 0 | weak: 1  | [DROPPED / UNINIT]   |
                           +---------------------------------------------+
  -> String("ink") freed immediately! w.upgrade() sees strong == 0 -> None!

RefCell<T> IN MEMORY:
  +---------------------+-------------------------------+
  | borrow: Cell<isize> | value: UnsafeCell<T>          |
  +---------------------+-------------------------------+
    0 = idle  |  +N = N Ref<T> readers  |  -1 = 1 RefMut<T> writer
```

#### Line-by-Line Hand-Trace Table (`Rc` + `Weak` + `RefCell`)

| Step | Action | `strong` | `weak` (user) | `RefCell.borrow` | Why |
|---|---|---|---|---|---|
| 1 | `let p = Rc::new(RefCell::new(10));` | `1` | `0` | `0` | Control block allocated; unborrowed. |
| 2 | `let w = Rc::downgrade(&p);` | `1` | `1` | `0` | Observer attached; `strong` unchanged. |
| 3 | `let r = p.borrow();` | `1` | `1` | `+1` | Shared `Ref` guard increments flag. |
| 4 | `p.try_borrow_mut()` | `1` | `1` | `+1` | Sees `borrow != 0` → returns `Err` safely. |
| 5 | `drop(r); *p.borrow_mut() += 5;` | `1` | `1` | `0 -> -1 -> 0` | Temporary `RefMut` mutates to `15`, then drops. |
| 6 | `drop(p); w.upgrade()` | `0` | `1` | *(dropped)* | Payload freed; `upgrade()` returns `None`. |

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Recursive Types with `Box<T>` & `Deref` Coercion

An enum holding itself directly has infinite size; `Box<List>` fixes the field size to one pointer, and `Deref` coercion automatically converts `&Box<List>` to `&List`.

```rust
enum List {
    End,
    Link(i32, Box<List>),
}

fn sum_iterative(mut cursor: &List) -> i32 {
    let mut total = 0;
    while let List::Link(value, next) = cursor {
        total += value;
        cursor = next; // Deref coercion: &Box<List> -> &List
    }
    total
}

fn main() {
    let xs = List::Link(7, Box::new(List::Link(5, Box::new(List::Link(3, Box::new(List::End))))));
    println!("sum={}", sum_iterative(&xs)); // Output: sum=15
}
```

**Try This Experiment:** Why can dropping a 1,000,000-node `List` overflow the call stack? Because default `Drop` recurses through each `Box` — production linked lists write an iterative `Drop` loop (or use `Vec`!).

#### Walkthrough 2 (Subtle Twist): `Cell` vs. `RefCell` Runtime Borrowing

Use `Cell` for `Copy` flags/counters (zero overhead, panic-free) and `RefCell::try_borrow_mut` when mutating non-`Copy` collections behind `&self`.

```rust
use std::cell::{Cell, RefCell};

fn main() {
    let hits = Cell::new(0u32);
    let log = RefCell::new(vec!["boot"]);

    hits.set(hits.get() + 1);
    hits.replace(hits.get() + 1);

    let view = log.borrow();                       // borrow flag: 0 -> +1
    let conflict = log.try_borrow_mut().is_err();  // true!
    let first = view[0];
    drop(view);                                    // borrow flag: +1 -> 0

    log.borrow_mut().push("ready");
    println!("hits={} conflict={} first={} len={}", hits.get(), conflict, first, log.borrow().len()); // Output: hits=2 conflict=true first=boot len=2
}
```

**Try This Experiment:** Comment out `drop(view);` and observe the runtime `BorrowMutError` panic.

#### Walkthrough 3 (Production): Leak-Free `Rc<RefCell<Node>>` Tree with `Weak` Parent Links

Ownership flows strictly downward (`Rc`); upward back-links use `Weak` so strong counts drop to `0` cleanly!

```rust
use std::cell::{Cell, RefCell};
use std::rc::{Rc, Weak};

struct Node {
    name: &'static str,
    parent: RefCell<Weak<Node>>,
    children: RefCell<Vec<Rc<Node>>>,
    drop_counter: Rc<Cell<usize>>,
}

impl Drop for Node {
    fn drop(&mut self) { self.drop_counter.set(self.drop_counter.get() + 1); }
}

fn main() {
    let dropped = Rc::new(Cell::new(0usize));
    {
        let root = Rc::new(Node {
            name: "root",
            parent: RefCell::new(Weak::new()),
            children: RefCell::new(Vec::new()),
            drop_counter: Rc::clone(&dropped),
        });
        let leaf = Rc::new(Node {
            name: "leaf",
            parent: RefCell::new(Rc::downgrade(&root)), // Weak -> NO cycle!
            children: RefCell::new(Vec::new()),
            drop_counter: Rc::clone(&dropped),
        });
        root.children.borrow_mut().push(Rc::clone(&leaf));
        let p = leaf.parent.borrow().upgrade().map(|n| n.name).unwrap_or("none");
        println!("leaf_parent={p} root_strong={}", Rc::strong_count(&root)); // Output: leaf_parent=root root_strong=1
    }
    println!("dropped_nodes={}", dropped.get()); // Output: dropped_nodes=2
}
```

**Try This Experiment:** Notice `root_strong=1` — when the inner block closes, BOTH nodes run `Drop` (`dropped_nodes=2`).

### 4. Side-by-Side Comparisons & Famous Traps

| Wrapper | Ownership | Thread-Safe? | Mutability | Cost | Best Role |
|---|---|---|---|---|---|
| `Box<T>` | Unique | If `T: Send/Sync` | Static `&`/`&mut` | 1 heap alloc | Recursive types, `Box<dyn Trait>`. |
| `Rc<T>` | Shared | **No** (`!Send/!Sync`) | `&T` only | Plain `usize` | Single-threaded DAGs/trees. |
| `Weak<T>` | Non-owning | **No** (`sync::Weak` for `Arc`) | `.upgrade()` | Check `strong > 0` | Parent back-links, breaking cycles. |
| `Arc<T>` | Shared | **Yes** (`T: Send+Sync`) | `&T` only | Atomic count | Cross-thread shared ownership. |
| `Cell<T>` | Interior | **No** (`!Sync`) | Copy/swap via `&self` | **Zero** | Small `Copy` counters/flags. |
| `RefCell<T>` | Interior | **No** (`!Sync`) | Runtime `Ref`/`RefMut` | `isize` check | Mutating inside `Rc<RefCell<T>>`. |
| `OnceLock<T>` | Interior | **Yes** | Write once, read `&T` | Atomic flag | Shared lazy initialization. |

> **Famous Trap + Official Fix**
>
> **The Trap:** Sharing `Arc<RefCell<T>>` across threads (won't compile!) OR storing strong `Rc` pointers in both directions between parent and child (compiles and leaks RAM forever!).
>
> ```text
> // Trap 1: Arc synchronizes ONLY its reference counts — RefCell is !Sync!
> // Trap 2: A (strong=2) <===> B (strong=2) -> local handles drop -> BOTH stay strong=1!
> ```
>
> **Official Fix:** Use `Arc<Mutex<T>>` / `Arc<RwLock<T>>` / `Arc<OnceLock<T>>` across threads, and make all upward/back links `Weak`.

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** If a parent holds a strong leash on its child AND the child holds a strong leash on its parent, neither can ever leave the park — give the child a non-owning address card (`Weak`) instead! And put each tiny number in its own separate drawer (`Cell`) so checking the parent address never locks out clearing the cached score.
>
> - **Simple Rule** → **Engineering Invariant**: Store downward ownership as `Rc<Item>` and upward parent links as `Weak<Item>`, isolate scalar `weight` and `cached_total` in `Cell`, and release `parent.borrow()` immediately after `.upgrade()` at every step up the tree.
> - **What Breaks First** → **Real Failure Mode**: Combining all fields into one `RefCell<Inner>` causes a runtime `BorrowMutError` double-borrow panic during ancestor traversal, and bidirectional `Rc` links create a permanent memory-leaking reference cycle.

**Systems Problem:** Build a **Memoized Tree with Automatic Ancestor Cache Invalidation** (`Rc` + `Weak` + fine-grained `Cell` fields) that never leaks and never hits a re-entrant `RefCell` panic.

1. **Contract & Invariant:** `total_weight()` caches subtree sums; `set_weight()` updates a node and clears `cached_total` all the way to the root. Zero cycles, zero overlapping `RefCell` borrows.
2. **Edge-Case Interrogation:** Putting `weight`, `cached_total`, `parent`, and `children` into ONE `RefCell<Inner>` causes a double-borrow panic while walking parents! Splitting independent scalar fields into `Cell` and cloning upgraded `Rc`s drops `parent.borrow()` immediately on each step.
3. **Plan & Hand-Trace:** Check `cached_total.get()` first; on miss, sum children and store. On update, loop upward via `anc.parent.borrow().upgrade()` clearing `cached_total.set(None)`.

| Step | Action | `root.cache` | `child.cache` | Result |
|---|---|---|---|---|
| 1 | `root.total_weight()` (10 + 5) | `None -> Some(15)` | `None -> Some(5)` | `15` |
| 2 | `child.set_weight(20)` | `Some(15) -> None` | `Some(5) -> None` | Cache invalidated upward |
| 3 | `root.total_weight()` | `None -> Some(30)` | `None -> Some(20)` | `30` |

4. **Annotated Clean Runnable Rust Code:**

```rust
use std::cell::{Cell, RefCell};
use std::rc::{Rc, Weak};

struct Item {
    weight: Cell<u32>,
    cached_total: Cell<Option<u32>>,
    parent: RefCell<Weak<Item>>,
    children: RefCell<Vec<Rc<Item>>>,
}

impl Item {
    fn new(weight: u32) -> Rc<Self> {
        Rc::new(Self {
            weight: Cell::new(weight),
            cached_total: Cell::new(None),
            parent: RefCell::new(Weak::new()),
            children: RefCell::new(Vec::new()),
        })
    }
    fn add_child(parent: &Rc<Self>, child: &Rc<Self>) {
        *child.parent.borrow_mut() = Rc::downgrade(parent);
        parent.children.borrow_mut().push(Rc::clone(child));
        parent.invalidate_upward();
    }
    fn invalidate_upward(&self) {
        self.cached_total.set(None);
        let mut cursor = self.parent.borrow().upgrade();
        while let Some(anc) = cursor {
            anc.cached_total.set(None);
            cursor = anc.parent.borrow().upgrade();
        }
    }
    fn set_weight(&self, new_weight: u32) {
        self.weight.set(new_weight);
        self.invalidate_upward();
    }
    fn total_weight(&self) -> u32 {
        if let Some(hit) = self.cached_total.get() { return hit; }
        let sub: u32 = self.children.borrow().iter().map(|c| c.total_weight()).sum();
        let total = self.weight.get() + sub;
        self.cached_total.set(Some(total));
        total
    }
}

fn main() {
    let root = Item::new(10);
    let child = Item::new(5);
    Item::add_child(&root, &child);
    let before = root.total_weight();
    child.set_weight(20);
    let after = root.total_weight();
    println!("before={before} after={after}"); // Output: before=15 after=30
}
```

5. **Scientific Debugging Habit:** Keep every `RefCell::borrow_mut()` guard scoped to a single line or `{ ... }` block, and NEVER invoke external callbacks while holding a `RefCell` guard.

### 6. Build-It-Yourself Mini-Project Lab

Build a **Shared Config & Leak-Free Tree Inspector** from the editor's Starter Blueprint:

- **Starter Blueprint:** Shares `Arc<OnceLock<u32>>` across two handles, printing `first=21 second=21 sum=42`.
- **Level 1 · Core:** Move `worker` into `std::thread::spawn`, initialize `OnceLock` inside the child thread, join it, and read `config.get()` on `main`.
- **Level 2 · Edge-Case Armor:** Add `fn safe_append(log: &RefCell<Vec<String>>, msg: &str) -> Result<(), &'static str>` using `try_borrow_mut()` so overlapping borrows return `Err("busy")` without panicking.
- **Level 3 · Senior Engineer Upgrade:** Build a 3-node `Rc`/`Weak` tree with a `Drop` counter and write `fn depth(node: &Rc<Node>) -> usize` walking upward via `.upgrade()`, asserting `dropped == 3`.

**Repair exercise**

Clone the `Arc` handle (`Arc::clone(&config)`) so both `worker` and `config` own a strong handle to the shared `OnceLock`.

```rust
use std::sync::{Arc, OnceLock};

fn main() {
    let config = Arc::new(OnceLock::new());
    let worker = config;

    let first = worker.get_or_init(|| 21u32);
    let second = config.get_or_init(|| 99u32);

    println!("first={first} second={second} sum={}", first + second);
}
```

**Expected stdout**

```text
first=21 second=21 sum=42
```'''

CH16_STARTER = r'''use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

fn main() {
    let hits = AtomicUsize::new(0);
    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                hits.fetch_add(1, Ordering::Relaxed);
            });
        }
    });
    println!("hits={}", hits.load(Ordering::Relaxed)); // Output: hits=4
}'''

CH16_BROKEN = r'''use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

fn main() {
    let hits = AtomicUsize::new(0);
    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                hits.fetch_add(1, Ordering::Relaxed);
            });
        }
    });
    println!("hits={}", hits.load(Ordering::Release));
}'''

CH16_BODY = r'''## Scoped workers, channels and shared state

Split work among threads, collect results deterministically and choose the synchronization needed for each shared invariant.

### 1. The Big Picture & Mental Model (From Zero)

Imagine four chefs working simultaneously in one kitchen. Chaos erupts if two chefs edit the same mixing bowl without coordination — in C/C++, that simultaneous unsynchronized read+write is a **data race** (Undefined Behavior).

Rust stops data races **at compile time** using two marker traits:
- **`Send` — "Safe to hand across threads by value":** `String`, `Vec<T>`, `Arc<T>`, `Mutex<T>` are `Send`. `Rc<T>` is **`!Send`** because non-atomic refcount drops would tear across cores.
- **`Sync` — "Safe to share `&T` across threads concurrently"** (`T: Sync` iff `&T: Send`): immutable data, `Mutex<T>`, and `AtomicUsize` are `Sync`; `RefCell<T>` and `Cell<T>` are **`!Sync`**.

Pick the simplest coordination tool that fits your job:
1. **Disjoint Scoped Borrowing (`thread::scope`):** Partition data with `split_at_mut`; workers borrow stack slices with **zero locks** and join automatically before the scope returns.
2. **Message Passing (`mpsc`):** A kitchen ticket rail — producers (`tx.clone()`) move owned values to one consumer (`rx`).
3. **Locks (`Arc<Mutex<T>>` / `Arc<RwLock<T>>`):** Rust's `Mutex<T>` **owns `T` inside itself**, making unlocked access a compile error! Protects multi-field invariants.
4. **Atomics (`AtomicUsize`, `AtomicBool`) + Memory Ordering:** Lock-free single-word CPU instructions paired with `Release`/`Acquire` fences to publish surrounding writes across CPU cores.

### 2. Under the Hood: Memory Layout, Dispatch & Runtime Mechanics

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A scoped workroom locks the exit door until every helper finishes, so it is 100% safe to lend them papers from your own desk. On a ticket rail (`mpsc`), the cashier waits until *every* sender throws away their megaphone — forgetting to drop the original `tx` leaves the cashier waiting forever — and `Release`/`Acquire` is a "mail packed, flag up!" handshake guaranteeing the reader sees every note written before the flag went up.
>
> - **Exit barrier waiting for every helper** → **`thread::scope` Implicit Join Fence**: Blocks main until all spawned workers finish, proving borrowed `&mut` stack slices outlive every thread without `'static`.
> - **Ticket rail closing only when zero megaphones remain** → **`mpsc` Sender Count & Mandatory `drop(tx)`**: `rx` terminates only when `sender_count == 0`, so leaving an unused `tx` alive on main deadlocks `for msg in rx`.
> - **"Pack box, raise flag" → "See flag, open box"** → **`Release` / `Acquire` Happens-Before Edge**: `READY.store(true, Release)` flushes prior `PAYLOAD` writes so `READY.load(Acquire)` guarantees seeing `42` (whereas `load(Ordering::Release)` is illegal).

Let's visualize scoped joining, `mpsc` shutdown, and `Release`/`Acquire` happens-before edges.

#### Diagram 1: `thread::scope` Fence, `mpsc` Shutdown & `Release`/`Acquire` Publication

```text
THREAD::SCOPE BARRIER:
  main stack: data = [ 1, 2 | 3, 4 ]
  thread::scope(|s| {
    worker 1 -> &mut [1, 2]   |   worker 2 -> &mut [3, 4]
  }); <=== IMPLICIT JOIN: main blocks until BOTH finish -> stack slices stay valid!

MPSC SENDER COUNT:
  tx (main) + tx1 + tx2 ---> [ FIFO Queue ] ---> rx
  rx ends ONLY when sender_count == 0! Forgetting `drop(tx)` keeps count == 1 -> DEADLOCK!

RELEASE / ACQUIRE HAPPENS-BEFORE (Mara Bos, Rust Atomics and Locks):
  THREAD A (Producer)                      THREAD B (Consumer)
    1. PAYLOAD.store(42, Relaxed)
    2. READY.store(true, Release) ===>     3. while !READY.load(Acquire) {}
       (flushes prior writes)              4. PAYLOAD.load(Relaxed) // GUARANTEED 42!
```

*Ordering rule:* `Release` publishes on **stores**; `Acquire` observes on **loads**; `AcqRel` is for read-modify-writes; `Relaxed` is for standalone counters. Calling `.load(Ordering::Release)` is illegal (`rustc` rejects it via `invalid_atomic_ordering`, and dynamic calls panic)!

#### Line-by-Line Hand-Trace Table (Atomic Transfer Under `Arc<Mutex<[u32; 2]>>`)

| Step | Thread | Operation | Lock State | `[acct_a, acct_b]` | Why |
|---|---|---|---|---|---|
| 1 | Main | `Arc::new(Mutex::new([100, 0]))` | Unlocked | `[100, 0]` | Sum invariant = `100`. |
| 2 | Worker | `let mut g = w.lock().unwrap();` | **Locked** | `[100, 0]` | Exclusive `MutexGuard` held. |
| 3 | Worker | `g[0] -= 30; g[1] += 30;` | **Locked** | `[70, 0] -> [70, 30]` | Half-done `[70, 0]` is invisible outside lock! |
| 4 | Worker | `g` drops at scope end | **Unlocked** | `[70, 30]` | RAII unlocks automatically even on panic. |
| 5 | Main | `*funds.lock().unwrap()` | Locked → Unlocked | `[70, 30]` | Main sees only valid invariant state. |

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Lock-Free Parallelism with `split_at_mut` + `thread::scope`

Partition disjoint mutable slices so workers run in parallel with **zero locks** and no `'static` requirement.

```rust
use std::thread;

fn main() {
    let mut data = [1, 2, 3, 4, 5, 6];
    let (left, right) = data.split_at_mut(3);

    thread::scope(|s| {
        s.spawn(|| for x in left.iter_mut() { *x *= 10; });
        s.spawn(|| for x in right.iter_mut() { *x *= 100; });
    });

    println!("{data:?}"); // Output: [10, 20, 30, 400, 500, 600]
}
```

**Try This Experiment:** Swap `thread::scope` for `thread::spawn` and read why `&mut [i32]` fails `'static`.

#### Walkthrough 2 (Subtle Twist): Multi-Producer `mpsc`, Mandatory `drop(tx)`, & Determinism

Threads finish in arbitrary OS scheduling order, so sort collected outputs — and **always drop the original `tx`** before draining `rx`!

```rust
use std::sync::mpsc;
use std::thread;

fn main() {
    let (tx, rx) = mpsc::channel();
    for job_id in [7u32, 2, 5] {
        let sender = tx.clone();
        thread::spawn(move || sender.send(job_id * 10).expect("rx alive"));
    }
    drop(tx); // CRITICAL: without this, rx.into_iter() hangs forever!

    let mut results: Vec<u32> = rx.into_iter().collect();
    results.sort();
    println!("{results:?}"); // Output: [20, 50, 70]
}
```

**Try This Experiment:** Switch to `mpsc::sync_channel(1)` and think about why joining producers *before* draining `rx` would deadlock.

#### Walkthrough 3 (Production): `Arc<Mutex<T>>` Invariant + `Release`/`Acquire` Handshake

Watch both shared-state tools side-by-side: a `Mutex` protecting a two-account transfer (dropping the guard before `println!`), plus an atomic `Release`/`Acquire` publication handshake!

```rust
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};
use std::thread;

fn main() {
    // 1. Compound invariant under Mutex:
    let ledger = Arc::new(Mutex::new([100u32, 0u32]));
    let w = Arc::clone(&ledger);
    thread::spawn(move || {
        let mut acct = w.lock().unwrap();
        acct[0] -= 35;
        acct[1] += 35;
    })
    .join()
    .unwrap();
    let snap = *ledger.lock().unwrap();

    // 2. Lock-free Release -> Acquire publication:
    let payload = AtomicUsize::new(0);
    let ready = AtomicBool::new(false);
    let mut seen = 0;
    thread::scope(|s| {
        s.spawn(|| {
            payload.store(42, Ordering::Relaxed);
            ready.store(true, Ordering::Release); // Publish!
        });
        s.spawn(|| {
            while !ready.load(Ordering::Acquire) { thread::yield_now(); } // Observe!
            seen = payload.load(Ordering::Relaxed);
        });
    });

    println!("snap={snap:?} observed={seen}"); // Output: snap=[65, 35] observed=42
}
```

**Try This Experiment:** Explain why `let n = a.load(SeqCst); a.store(n + 1, SeqCst);` STILL loses increments across threads — use a single atomic `fetch_add` instead!

### 4. Side-by-Side Comparisons & Famous Traps

| Primitive | Best For | Contention / Blocking | Primary Hazard |
|---|---|---|---|
| `thread::scope` + slices | Disjoint data-parallelism | **Zero locking** | Requires non-overlapping slices. |
| `mpsc::channel` | Ownership transfer pipelines | Unbounded queue RAM | Forgetting `drop(tx)` → permanent hang! |
| `mpsc::sync_channel(n)` | Backpressured queues | Producer blocks at capacity `n` | Joining producers before draining `rx` deadlocks! |
| `Arc<Mutex<T>>` | Multi-field invariants | Exclusive lock | ABBA lock-order deadlock or holding across I/O. |
| `Arc<RwLock<T>>` | Read-heavy tables | Many readers OR 1 writer | Platform writer starvation; heavier than `Mutex`. |
| `Atomic*` | Single-word counters/flags | Hardware lock-free | Illegal ordering (`Release` on load) or missing `Acquire`. |

> **Famous Trap + Official Fix**
>
> **The Trap:** Forgetting `drop(tx)` before `for v in rx` (permanent deadlock!) OR calling `hits.load(Ordering::Release)` (rejected by `rustc` via `invalid_atomic_ordering`!):
>
> ```text
> let (tx, rx) = mpsc::channel();
> let t1 = tx.clone();
> thread::spawn(move || { t1.send(1).unwrap(); });
> // BUG: original `tx` is still alive -> rx waits forever after reading 1!
> for v in rx { println!("{v}"); }
> ```
>
> **Official Fix:** Call `drop(tx);` right after cloning for producers. For atomic loads, use only `Relaxed`, `Acquire`, or `SeqCst`.

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** If a tiny 2-slot pass-through window gets full while 4 cooks try to hand plates through it, the waiter MUST empty plates *while* the cooks are still cooking — if the waiter waits for all cooks to leave the kitchen first, everyone freezes forever! Also stamp each plate with its original order number so the table gets served in exact order.
>
> - **Simple Rule** → **Engineering Invariant**: Inside `thread::scope`, clone `tx` for each worker, immediately `drop(tx)`, drain `rx` concurrently in the same scope before the join barrier, and store each `(idx, sum)` at `ordered[idx]`.
> - **What Breaks First** → **Real Failure Mode**: Waiting for `thread::scope` to finish before draining a bounded `sync_channel(2)` forms a Wait-For Cycle deadlock as soon as > 2 workers block on `send()`, and pushing in arrival order scrambles deterministic output.

**Systems Problem:** Build a **Bounded Parallel Checksum Pipeline** fanning 4 chunks across scoped workers over `sync_channel(2)`, tracking completions via `AtomicUsize`, and returning deterministic input-ordered results.

1. **Contract & Invariant:** `parallel_checksums(&[&str]) -> (Vec<usize>, usize)` preserves input order regardless of thread scheduling, bounds queue memory to 2 items, and never deadlocks.
2. **Edge-Case Interrogation:** **Wait-For Cycle Trap!** If main waits for `thread::scope` to exit *before* draining `rx`, and `chunks.len() > 2`, workers block inside `send()` while main blocks waiting to join them — deadlock! **Fix:** Drop `tx` and drain `rx` **inside** `thread::scope` concurrently with the workers!
3. **Plan & Hand-Trace:** Inside `thread::scope`, spawn workers sending `(idx, sum)`, call `drop(tx)`, and loop `for (idx, sum) in rx { ordered[idx] = sum; }` right away.

| Step | Main Thread | 4 Workers | `sync_channel(2)` | Deadlock? |
|---|---|---|---|---|
| 1 | Spawns 4 workers, `drop(tx)` | Hash chunks & call `send` | `0..=2` items | No — `tx` dropped. |
| 2 | Drains `for (idx, sum) in rx` | Complete & drop `sender` | Empties smoothly | **No!** Concurrent drain. |
| 3 | `rx` closes, scope exits | Joined | Disconnected | Returns ordered `Vec`. |

4. **Annotated Clean Runnable Rust Code:**

```rust
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::mpsc;
use std::thread;

fn parallel_checksums(chunks: &[&str]) -> (Vec<usize>, usize) {
    let done = AtomicUsize::new(0);
    let mut ordered = vec![0usize; chunks.len()];

    thread::scope(|s| {
        let (tx, rx) = mpsc::sync_channel::<(usize, usize)>(2);
        for (idx, &chunk) in chunks.iter().enumerate() {
            let sender = tx.clone();
            let done_ref = &done;
            s.spawn(move || {
                let sum: usize = chunk.bytes().map(usize::from).sum();
                done_ref.fetch_add(1, Ordering::Relaxed);
                sender.send((idx, sum)).expect("main drains inside scope");
            });
        }
        drop(tx);
        for (idx, sum) in rx {
            ordered[idx] = sum;
        }
    });

    (ordered, done.load(Ordering::Relaxed))
}

fn main() {
    let (sums, count) = parallel_checksums(&["A", "BC", "DEF", ""]);
    println!("count={count} sums={sums:?}"); // Output: count=4 sums=[65, 133, 207, 0]
}
```

5. **Scientific Debugging Habit:** Before running concurrent code, sketch the **Wait-For Graph** (*"Who blocks on whom?"*). Any cycle (main waits on worker join + worker waits on bounded channel space) proves a deadlock before you even compile!

### 6. Build-It-Yourself Mini-Project Lab

Build a **Scoped Parallel Counter & Coordinated Worker Pool** from the editor's Starter Blueprint:

- **Starter Blueprint:** Increments `AtomicUsize` across 4 scoped workers and prints `hits=4`.
- **Level 1 · Core:** Have each worker increment `hits` 1,000 times (`hits=4000`) and return `(worker_id, local_total)` over `mpsc::channel` (don't forget `drop(tx)`!) sorted by `worker_id`.
- **Level 2 · Edge-Case Armor:** Add an `Arc<Mutex<Vec<usize>>>` audit log, keeping the lock strictly around `.push(id)` and recovering gracefully from poisoned locks via `.unwrap_or_else(|e| e.into_inner())`.
- **Level 3 · Senior Engineer Upgrade:** Replace busy-spinning (`thread::yield_now()`) in a `Release`/`Acquire` handshake with `thread::park()` and `handle.unpark()` for 0% idle CPU.

**Repair exercise**

Replace the illegal `Ordering::Release` on `hits.load(...)` with `Ordering::Relaxed` (safe after `thread::scope` joins all workers).

```rust
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

fn main() {
    let hits = AtomicUsize::new(0);
    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                hits.fetch_add(1, Ordering::Relaxed);
            });
        }
    });
    println!("hits={}", hits.load(Ordering::Release));
}
```

**Expected stdout**

```text
hits=4
```'''


def lessons():
    return [
        {
            "id": "rs-15-smart-pointers",
            "order": 35,
            "language": "rust",
            "module": 15,
            "phase": 3,
            "phase_title": "Phase 3 · Smart Pointers, Concurrency & Async",
            "day": 3,
            "sprint_minutes": 45,
            "title": "M15 · Smart pointers and interior mutability",
            "summary": "Choose a wrapper by answering three questions. Who owns the value, who can mutate it and which threads can reach it?",
            "body_md": CH15_BODY,
            "builtins": [
                {"name": "Box<T>", "signature": "Box::new(value)", "summary": "Unique heap ownership with fixed pointer size; breaks infinite recursive type definitions."},
                {"name": "Rc<T>", "signature": "Rc::clone(&ptr)", "summary": "Single-threaded shared ownership via non-atomic reference counting (clones pointer, not payload)."},
                {"name": "Weak<T>", "signature": "Rc::downgrade(&ptr) / weak.upgrade()", "summary": "Non-owning observer that breaks reference cycles and safely returns Option<Rc<T>>."},
                {"name": "Arc<T>", "signature": "Arc::clone(&ptr)", "summary": "Thread-safe shared ownership using atomic reference counts."},
                {"name": "Cell<T>", "signature": "cell.get() / cell.set(v) / cell.replace(v)", "summary": "Zero-overhead single-threaded interior mutability by copying or swapping whole values."},
                {"name": "RefCell<T>", "signature": "cell.borrow() / cell.try_borrow_mut()", "summary": "Single-threaded interior mutability enforcing Rust's borrow rules at runtime via guards."},
                {"name": "OnceLock<T>", "signature": "lock.get_or_init(|| compute())", "summary": "Thread-safe write-once cell providing lock-free shared reads after initialization."},
            ],
            "starter": CH15_STARTER,
            "quiz": [
                {
                    "id": "rs-m15-q1",
                    "kind": "predict",
                    "question": "What does the shared OnceLock starter print to stdout?",
                    "code": CH15_STARTER.replace(" // Output: first=21 second=21 sum=42", ""),
                    "options": [
                        "first=21 second=99 sum=120",
                        "first=99 second=99 sum=198",
                        "first=21 second=21 sum=42",
                        "first=21 second=0 sum=21",
                    ],
                    "answer": 2,
                    "explanation": "Both Arc handles point to the same OnceLock. The first get_or_init initializes it to 21; the second skips its closure and reuses 21.",
                },
                {
                    "id": "rs-m15-q2",
                    "kind": "bug",
                    "question": "Why does `config.get_or_init(|| 99u32)` fail to compile in the broken code?",
                    "code": CH15_BROKEN,
                    "options": [
                        "OnceLock can only be initialized once per program",
                        "Arc::new cannot wrap OnceLock",
                        "get_or_init consumes the Arc",
                        "`let worker = config;` moved ownership of the Arc handle instead of cloning it",
                    ],
                    "answer": 3,
                    "explanation": "Arc is not Copy. Assigning `worker = config` moves `config`; use `Arc::clone(&config)` to create a second shared handle.",
                },
                {
                    "id": "rs-m15-q3",
                    "kind": "concept",
                    "question": "Why does Rust reject sharing `Arc<RefCell<Vec<i32>>>` across threads?",
                    "code": "",
                    "options": [
                        "RefCell's runtime borrow counter is non-atomic (!Sync), so concurrent borrows would data-race",
                        "Arc cannot hold heap-allocated collections like Vec",
                        "RefCell can only store Copy types",
                        "Arc forbids interior mutability of any kind",
                    ],
                    "answer": 0,
                    "explanation": "Arc only synchronizes its own reference counts; it requires T: Send + Sync to share across threads. Use Arc<Mutex<T>> for thread-safe mutation.",
                },
                {
                    "id": "rs-m15-q4",
                    "kind": "concept",
                    "question": "How do you prevent a memory leak when child nodes in an `Rc` tree need to look up their parent node?",
                    "code": "",
                    "options": [
                        "Wrap the parent link in a Box",
                        "Store the parent link as a `Weak<Node>` so it does not increment the parent's strong count",
                        "Call std::mem::forget on the root",
                        "Replace RefCell with Cell",
                    ],
                    "answer": 1,
                    "explanation": "Strong Rc pointers in both directions create a cycle whose strong count never reaches zero; Weak back-links observe without owning.",
                },
                {
                    "id": "rs-m15-q5",
                    "kind": "concept",
                    "question": "What happens when all strong `Rc<T>` handles drop while one `Weak<T>` handle still exists?",
                    "code": "",
                    "options": [
                        "T stays alive until the Weak handle also drops",
                        "The program panics immediately",
                        "T is dropped immediately, and calling weak.upgrade() safely returns None",
                        "weak.upgrade() returns a dangling reference",
                    ],
                    "answer": 2,
                    "explanation": "Dropping the last strong handle destroys T right away; only the tiny control block shell remains until the last Weak drops.",
                },
            ],
            "syntax_drill": {
                "prompt": "Clone the Arc handle (Arc::clone(&config)) so both worker and config own a strong handle to the shared OnceLock.",
                "broken_code": CH15_BROKEN,
                "expected_stdout": "first=21 second=21 sum=42",
            },
        },
        {
            "id": "rs-16-concurrency-channels",
            "order": 36,
            "language": "rust",
            "module": 16,
            "phase": 3,
            "phase_title": "Phase 3 · Smart Pointers, Concurrency & Async",
            "day": 4,
            "sprint_minutes": 45,
            "title": "M16 · Scoped workers, channels and shared state",
            "summary": "Split work among threads, collect results deterministically and choose the synchronization needed for each shared invariant.",
            "body_md": CH16_BODY,
            "builtins": [
                {"name": "Send", "signature": "unsafe auto trait Send", "summary": "Marks types whose ownership can safely transfer across thread boundaries."},
                {"name": "Sync", "signature": "T: Sync  <=>  &T: Send", "summary": "Marks types that can safely be accessed concurrently through shared references (&T)."},
                {"name": "thread::scope", "signature": "thread::scope(|s| { s.spawn(|| ...); })", "summary": "Spawn threads that can borrow local stack data because all workers join before scope exit."},
                {"name": "mpsc::channel", "signature": "let (tx, rx) = mpsc::channel();", "summary": "Unbounded multi-producer, single-consumer FIFO channel transferring ownership cleanly."},
                {"name": "mpsc::sync_channel", "signature": "mpsc::sync_channel(bound)", "summary": "Bounded channel providing backpressure by blocking senders when the queue is full."},
                {"name": "Mutex<T>", "signature": "let guard = mutex.lock()?;", "summary": "Owns T inside an OS/futex lock; RAII MutexGuard guarantees automatic unlock on drop."},
                {"name": "RwLock<T>", "signature": "rw.read() / rw.write()", "summary": "Allows multiple concurrent readers OR one exclusive writer."},
                {"name": "Atomic + Ordering", "signature": "a.fetch_add(1, Ordering::Relaxed) / Release + Acquire", "summary": "Lock-free atomic operations with memory-visibility guarantees across CPU cores."},
            ],
            "starter": CH16_STARTER,
            "quiz": [
                {
                    "id": "rs-m16-q1",
                    "kind": "predict",
                    "question": "What does the scoped atomic counter starter print to stdout?",
                    "code": CH16_STARTER.replace(" // Output: hits=4", ""),
                    "options": ["hits=0", "hits=4", "hits=1", "Either hits=3 or hits=4"],
                    "answer": 1,
                    "explanation": "Four scoped workers each perform an atomic fetch_add(1), and thread::scope joins all four before the final load, deterministically printing hits=4.",
                },
                {
                    "id": "rs-m16-q2",
                    "kind": "bug",
                    "question": "Why does `hits.load(Ordering::Release)` fail in the broken code?",
                    "code": CH16_BROKEN,
                    "options": [
                        "Ordering::Release is only valid for publishing stores, never standalone loads",
                        "AtomicUsize cannot be loaded after thread::scope",
                        "Relaxed increments cannot be read later",
                        "load requires &mut hits",
                    ],
                    "answer": 0,
                    "explanation": "A load cannot have Release semantics (only Relaxed, Acquire, or SeqCst are valid for load). After scope join, Relaxed suffices.",
                },
                {
                    "id": "rs-m16-q3",
                    "kind": "concept",
                    "question": "Why does `for msg in rx` hang forever if the main thread clones `tx` for workers but forgets `drop(tx);`?",
                    "code": "",
                    "options": [
                        "mpsc channels require at least two receivers",
                        "Workers cannot send while main is alive",
                        "The channel only closes when ALL Sender handles (including the original tx) are dropped",
                        "rx buffers messages until main exits",
                    ],
                    "answer": 2,
                    "explanation": "As long as any Sender handle remains live, rx assumes another message could still arrive and blocks waiting for it.",
                },
                {
                    "id": "rs-m16-q4",
                    "kind": "concept",
                    "question": "What happens-before guarantee does pairing `READY.store(true, Release)` in Thread A with observing `READY.load(Acquire) == true` in Thread B provide?",
                    "code": "",
                    "options": [
                        "Thread A is forced to sleep until Thread B exits",
                        "All memory writes Thread A performed before the Release store are guaranteed visible to Thread B after the Acquire load",
                        "All Mutexes in the program are automatically unlocked",
                        "Relaxed operations are converted into Mutex locks",
                    ],
                    "answer": 1,
                    "explanation": "A Release-Acquire synchronization pair establishes a happens-before edge so prior non-atomic or Relaxed writes in Thread A become visible to Thread B.",
                },
                {
                    "id": "rs-m16-q5",
                    "kind": "concept",
                    "question": "Why can `thread::scope` safely spawn closures that borrow local non-`'static` stack slices like `&mut data`?",
                    "code": "",
                    "options": [
                        "thread::scope secretly clones the slice onto the heap",
                        "thread::scope disables the borrow checker inside the closure",
                        "thread::scope forces every spawned thread to run sequentially on one core",
                        "thread::scope guarantees all spawned threads join before the scope returns and stack locals drop",
                    ],
                    "answer": 3,
                    "explanation": "Because the scope blocks until every child thread completes, the compiler knows borrowed stack frames stay alive for the entire duration of the workers.",
                },
            ],
            "syntax_drill": {
                "prompt": "Replace the illegal Ordering::Release on hits.load(...) with Ordering::Relaxed (safe after thread::scope joins all workers).",
                "broken_code": CH16_BROKEN,
                "expected_stdout": "hits=4",
            },
        },
    ]
