"""Deep Rust Chapters 17-18: Async/Futures/Pin/Waker and Variance/HRTB/Typestate."""

CH17_STARTER = r'''use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll, Waker};

struct YieldOnce {
    yielded: bool,
    value: u8,
}

impl Future for YieldOnce {
    type Output = u8;

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output> {
        if self.yielded {
            return Poll::Ready(self.value);
        }
        self.yielded = true;
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}

fn main() {
    let mut fut = YieldOnce { yielded: false, value: 7 };
    let mut cx = Context::from_waker(Waker::noop());
    let first = Pin::new(&mut fut).poll(&mut cx);
    let second = Pin::new(&mut fut).poll(&mut cx);
    println!("{first:?} {second:?}"); // Output: Pending Ready(7)
}'''

CH17_BROKEN = r'''use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll, Waker};

struct YieldOnce {
    yielded: bool,
    value: u8,
}

impl Future for YieldOnce {
    type Output = u8;

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output> {
        if self.yielded {
            return self.value;
        }
        self.yielded = true;
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}

fn main() {
    let mut fut = YieldOnce { yielded: false, value: 7 };
    let mut cx = Context::from_waker(Waker::noop());
    let first = Pin::new(&mut fut).poll(&mut cx);
    let second = Pin::new(&mut fut).poll(&mut cx);
    println!("{first:?} {second:?}");
}'''

CH17_BODY = r'''## Futures, pinning and wakeups

Follow a task across suspension. Build a future that yields once, requests another poll and returns a result without a runtime dependency.

### 1. The Big Picture & Mental Model (From Zero)

Imagine a chess grandmaster playing 50 simultaneous games instead of hiring 50 separate coaches (50 OS threads, each eating megabytes of stack RAM). ONE grandmaster walks down the aisle:
- She stops at Board #12 (`poll`), makes every ready move, pauses (`Poll::Pending`) when waiting for the opponent, and immediately serves Board #13.
- Every board has a desk bell (`Waker`). When Board #12's opponent moves, they ring it (`waker.wake()`), re-queuing Board #12 with zero busy-spinning!

Unlike JS Promises or Go goroutines (eagerly scheduled on creation), a Rust **`Future`** is **100% lazy (poll-driven)** and compiles into a compact **state-machine `enum`**:
- **`Future::poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Output>`:** Calling an `async fn` merely constructs the initial state machine — zero lines run until polled!
- **`.await`:** Polls the child future; on `Pending`, saves all live locals inside the `enum` and yields control to the executor.
- **`Waker`:** Sacred contract — *whenever `poll` returns `Poll::Pending`, you MUST arrange for `cx.waker().wake()` to fire when progress is possible, or the task sleeps forever!*
- **`Pin<P>`:** If an `async fn` holds a local borrow (`let view = text.as_str();`) across `.await`, the generated state machine stores **both `text` and a pointer into `text` inside the same struct (self-referential)!** Moving that struct would dangle `view`. `Pin` nails `!Unpin` values to one address in safe Rust until drop.

### 2. Under the Hood: Memory Layout, Dispatch & Runtime Mechanics

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** When an `async fn` pauses at `.await`, Rust freezes its local toys inside a single enum suitcase — and if one toy inside the suitcase is a compass pointing at *another* toy in that same suitcase, picking up the suitcase and moving it to another shelf breaks the compass! `Pin` bolts that suitcase to the floor, while a `Waker` bell tells the executor exactly when to walk back and poll again.
>
> - **Frozen suitcase with an internal compass** → **Self-Referential `async` State-Machine `enum`**: Holding `view = text.as_str()` across `.await` puts both `text` and `view: *const str` inside one enum variant (`!Unpin`).
> - **Bolting the suitcase to one shelf address** → **`Pin<&mut Self>` vs `Unpin`**: `Pin` blocks safe extraction of `&mut Self` for `!Unpin` futures (via `pin!(f)` or `Box::pin(f)`), preventing moves that would dangle internal pointers.
> - **Desk bell that wakes the executor** → **Executor ↔ Future ↔ `Waker` Loop**: Returning `Poll::Pending` registers `cx.waker()` so an external event calls `wake()` to re-queue the future until `Poll::Ready(val)`.

Let's inspect the generated state machine, why `Pin` stops self-referential corruption, and the executor wakeup loop.

#### Diagram 1: `async fn` State-Machine `enum`, `Pin` Protection & Waker Loop

```text
GENERATED STATE MACHINE (for `let view = text.as_str(); yield_once().await; view.len()`):
  enum MeasureFuture @ 0x8000 {
      Start,
      SuspendedAt1 {
          text: String,       // @ 0x8008
          view: *const str,   // @ 0x8020 ---> points to 0x8008 (SELF-REFERENCE!)
          child: YieldOnce,   // stored INLINE (0 extra heap alloc!)
      },
      Done,
  }
  WITHOUT Pin: moving struct to 0x9000 leaves `view` pointing at 0x8008 (DANGLING!).
  WITH Pin:    safe Rust forbids extracting `&mut Self` for `!Unpin` types -> CANNOT move!

EXECUTOR <-> FUTURE <-> WAKER LOOP:
  [ Ready Queue ] --1. poll(Pin<&mut task>, cx)--> [ Future State Machine ]
         ^        <--2. Poll::Pending (saves waker)-----------+
         +--------3. I/O or timer fires -> waker.wake()-------+
         +--------4. Executor re-polls -> Poll::Ready(val)!
```

*(Plain structs without self-references auto-implement **`Unpin`** and move freely behind `Pin`; `async` blocks opt out via `PhantomPinned` (`!Unpin`), pinned with `pin!(f)` or `Box::pin(f)`.)*

#### Line-by-Line Hand-Trace Table (2-Poll Lifecycle of `YieldOnce`)

| Step | Action | `self.yielded` | `Waker` Action | Result |
|---|---|---|---|---|
| 1 | Construct `YieldOnce { yielded: false, value: 7 }` | `false` | *(inert — lazy!)* | Struct sits unstarted on stack. |
| 2 | Poll #1: `Pin::new(&mut fut).poll(&mut cx)` | `false -> true` | `cx.waker().wake_by_ref()` | `Poll::Pending` (yields turn). |
| 3 | Executor pops task again due to wake | `true` | Ready queue dispatches | Ready for Poll #2. |
| 4 | Poll #2: `Pin::new(&mut fut).poll(&mut cx)` | `true` | *(none)* | `Poll::Ready(7)` (never poll again!). |

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Lazy `async fn` & Stack Pinning (`pin!`)

Calling `compute(6)` runs ZERO lines until `.poll(&mut cx)` advances the state machine.

```rust
use std::future::Future;
use std::pin::pin;
use std::task::{Context, Waker};

async fn compute(n: u32) -> u32 {
    let stepped = std::future::ready(n + 1).await;
    stepped * 2
}

fn main() {
    let mut task = pin!(compute(6));
    let mut cx = Context::from_waker(Waker::noop());
    let outcome = task.as_mut().poll(&mut cx);
    println!("{outcome:?}"); // Output: Ready(14)
}
```

**Try This Experiment:** Add `println!("started")` at the top of `compute` and `println!("built")` before `.poll()` — prove `"built"` prints first!

#### Walkthrough 2 (Subtle Twist): Heap Pinning (`Box::pin`) & Scoping `MutexGuard` Before `.await`

Moving a `Pin<Box<F>>` moves only the stack pointer — the boxed `!Unpin` future stays nailed at one heap address! Also always drop `std::sync::MutexGuard` inside `{ ... }` **before** `.await` so the future remains `Send` and never blocks an executor thread.

```rust
use std::future::Future;
use std::sync::Mutex;
use std::task::{Context, Waker};

async fn read_and_advance(lock: &Mutex<u32>) -> u32 {
    let snapshot = {
        let mut guard = lock.lock().unwrap();
        *guard += 1;
        *guard
    }; // MutexGuard DROPS before .await!
    let text = format!("v{snapshot}");
    let view = text.as_str(); // Borrow across .await -> !Unpin
    std::future::ready(()).await;
    snapshot + view.len() as u32
}

fn main() {
    let lock = Mutex::new(10);
    let mut moved_handle = Box::pin(read_and_advance(&lock));
    let mut cx = Context::from_waker(Waker::noop());
    println!("{:?}", moved_handle.as_mut().poll(&mut cx)); // Output: Ready(14)
}
```

**Try This Experiment:** Check `fn assert_send<T: Send>(_: &T) {}` on `read_and_advance(&lock)`, then move `guard` across `.await` and watch `assert_send` fail!

#### Walkthrough 3 (Production): Zero-Dependency `block_on` Executor & Real `Wake` Timer

A complete `block_on` executor in pure `std` Rust using `Wake` + `thread::park`/`unpark` (0% idle CPU) driving an async timer:

```rust
use std::future::Future;
use std::pin::{pin, Pin};
use std::sync::{Arc, Mutex};
use std::task::{Context, Poll, Wake, Waker};
use std::thread::{self, Thread};
use std::time::Duration;

struct ThreadParker(Thread);
impl Wake for ThreadParker {
    fn wake(self: Arc<Self>) { self.0.unpark(); }
    fn wake_by_ref(self: &Arc<Self>) { self.0.unpark(); }
}

fn block_on<F: Future>(fut: F) -> F::Output {
    let mut fut = pin!(fut);
    let waker = Waker::from(Arc::new(ThreadParker(thread::current())));
    let mut cx = Context::from_waker(&waker);
    loop {
        match fut.as_mut().poll(&mut cx) {
            Poll::Ready(output) => return output,
            Poll::Pending => thread::park(), // Sleeps until waker.wake() fires!
        }
    }
}

struct MiniTimer {
    state: Arc<Mutex<(bool, Option<Waker>)>>,
    started: bool,
}

impl MiniTimer {
    fn new() -> Self {
        Self { state: Arc::new(Mutex::new((false, None))), started: false }
    }
}

impl Future for MiniTimer {
    type Output = &'static str;
    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output> {
        let this = self.get_mut(); // Safe because MiniTimer is Unpin; enables split field borrows
        let mut st = this.state.lock().unwrap();
        if st.0 { return Poll::Ready("alarm_fired"); }
        st.1 = Some(cx.waker().clone()); // Always save the latest Waker!
        drop(st); // Release lock before spawning worker thread
        if !this.started {
            this.started = true;
            let shared = Arc::clone(&this.state);
            thread::spawn(move || {
                thread::sleep(Duration::from_millis(5));
                let mut g = shared.lock().unwrap();
                g.0 = true;
                if let Some(w) = g.1.take() { w.wake(); }
            });
        }
        Poll::Pending
    }
}

fn main() {
    let result = block_on(async { format!("done:{}", MiniTimer::new().await) });
    println!("{result}"); // Output: done:alarm_fired
}
```

**Try This Experiment:** Think what happens to `thread::park()` if you delete `w.wake();` — it parks forever, proving why every `Pending` MUST arrange a wake!

### 4. Side-by-Side Comparisons & Famous Traps

| Concept | OS `std::thread` | Rust `async` Task (`Future`) |
|---|---|---|
| Scheduling | Preemptive (OS kernel) | Cooperative (yields only at `.await`) |
| Footprint | ~2 MB stack per thread | Exact state-machine `enum` (bytes) |
| Ideal Workload | CPU-heavy work / blocking I/O | 10k+ concurrent I/O sockets/timers |
| Blocking Call (`thread::sleep`) | Pauses 1 thread | **Freezes the executor worker thread!** |
| Multi-Thread Spawning | Closure `Send + 'static` | Future `Send + 'static` |

> **Famous Trap + Official Fix**
>
> **The Trap:** Calling blocking OS calls (`std::thread::sleep`) inside `async`, OR holding a `std::sync::MutexGuard` across `.await`:
>
> ```text
> async fn bad(shared: &std::sync::Mutex<u32>) {
>     let mut g = shared.lock().unwrap();
>     some_async_io().await; // BUG: `!Send` guard saved across suspension + deadlock risk!
>     *g += 1;
> }
> ```
>
> **Why it happens:** Executors multiplex thousands of tasks onto a few OS threads; blocking stalls every other task on that thread, and a live `MutexGuard` breaks `Send` and can self-deadlock.
>
> **Official Fix:** Scope `std::sync::MutexGuard` in `{ ... }` strictly before `.await`, use async timers/I/O, and offload blocking work to a dedicated thread pool (`spawn_blocking`).

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Before asking a player to take their turn — knowing their turn might ring the bell and write their own name back onto the clipboard — put the clipboard's padlock key BACK on the hook first, or you will lock yourself out of your own clipboard!
>
> - **Simple Rule** → **Engineering Invariant**: Pop `next_id` inside a standalone `let` binding so the `MutexGuard` on `self.ready` drops *before* calling `task.as_mut().poll(&mut cx)`, and re-insert `Some(task)` only when `is_pending()`.
> - **What Breaks First** → **Real Failure Mode**: Writing `while let Some(id) = self.ready.lock().unwrap().pop_front()` keeps the `MutexGuard` locked across the entire loop body, causing an instant single-thread self-deadlock when `poll()` invokes `cx.waker().wake_by_ref()`.

**Systems Problem:** Build a **Cooperative Multi-Task Single-Threaded Runtime (`MiniRuntime`)** in pure `std` Rust proving Task A and Task B interleave `["A1", "B1", "A2", "B2"]` on ONE thread!

1. **Contract & Invariant:** `rt.spawn(fut)` queues `Pin<Box<dyn Future<Output = ()>>>`; `rt.run()` polls tasks when woken and never re-polls completed tasks.
2. **Edge-Case Interrogation:** **Subtle `while let` Temporary-Lifetime Deadlock!** Writing `while let Some(id) = self.ready.lock().unwrap().pop_front() { ... }` keeps the `MutexGuard` alive for the **entire loop body** — so when `task.poll()` calls `cx.waker().wake_by_ref()`, `TaskWaker` tries to lock `self.ready` on the SAME thread and **deadlocks immediately!** Fix: pop into `let next = { self.ready.lock().unwrap().pop_front() };` inside `loop` so the lock drops **before** polling!
3. **Plan & Hand-Trace:** Pop `id`, release lock, take `Option<task>`, poll with `TaskWaker`, re-store only if `Pending`.

| Step | Popped | Action | `ready` Queue After | Trace Log |
|---|---|---|---|---|
| 1 | Task 0 | Logs `"A1"`, yields + wakes `0` | `[1, 0]` | `["A1"]` |
| 2 | Task 1 | Logs `"B1"`, yields + wakes `1` | `[0, 1]` | `["A1", "B1"]` |
| 3 | Task 0 | Logs `"A2"`, returns `Ready` | `[1]` | `["A1", "B1", "A2"]` |
| 4 | Task 1 | Logs `"B2"`, returns `Ready` | `[]` (done) | `["A1", "B1", "A2", "B2"]` |

4. **Annotated Clean Runnable Rust Code:**

```rust
use std::cell::RefCell;
use std::collections::VecDeque;
use std::future::Future;
use std::pin::Pin;
use std::rc::Rc;
use std::sync::{Arc, Mutex};
use std::task::{Context, Poll, Wake, Waker};

struct YieldNow(bool);
impl Future for YieldNow {
    type Output = ();
    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        if self.0 { Poll::Ready(()) }
        else { self.0 = true; cx.waker().wake_by_ref(); Poll::Pending }
    }
}

struct TaskWaker { id: usize, ready: Arc<Mutex<VecDeque<usize>>> }
impl Wake for TaskWaker {
    fn wake(self: Arc<Self>) { self.ready.lock().unwrap().push_back(self.id); }
    fn wake_by_ref(self: &Arc<Self>) { self.ready.lock().unwrap().push_back(self.id); }
}

struct MiniRuntime {
    tasks: Vec<Option<Pin<Box<dyn Future<Output = ()>>>>>,
    ready: Arc<Mutex<VecDeque<usize>>>,
}

impl MiniRuntime {
    fn new() -> Self { Self { tasks: Vec::new(), ready: Arc::new(Mutex::new(VecDeque::new())) } }
    fn spawn<F: Future<Output = ()> + 'static>(&mut self, fut: F) {
        let id = self.tasks.len();
        self.tasks.push(Some(Box::pin(fut)));
        self.ready.lock().unwrap().push_back(id);
    }
    fn run(&mut self) {
        loop {
            // Explicit let drops the MutexGuard BEFORE polling so wake_by_ref() cannot deadlock!
            let next_id = self.ready.lock().unwrap().pop_front();
            let Some(id) = next_id else { break; };
            if let Some(mut task) = self.tasks[id].take() {
                let waker = Waker::from(Arc::new(TaskWaker { id, ready: Arc::clone(&self.ready) }));
                let mut cx = Context::from_waker(&waker);
                if task.as_mut().poll(&mut cx).is_pending() {
                    self.tasks[id] = Some(task);
                }
            }
        }
    }
}

fn main() {
    let log = Rc::new(RefCell::new(Vec::new()));
    let mut rt = MiniRuntime::new();
    let (l1, l2) = (Rc::clone(&log), Rc::clone(&log));
    rt.spawn(async move { l1.borrow_mut().push("A1"); YieldNow(false).await; l1.borrow_mut().push("A2"); });
    rt.spawn(async move { l2.borrow_mut().push("B1"); YieldNow(false).await; l2.borrow_mut().push("B2"); });
    rt.run();
    println!("{:?}", log.borrow()); // Output: ["A1", "B1", "A2", "B2"]
}
```

5. **Scientific Debugging Habit:** When an async task hangs, verify: (1) `waker.wake()` actually ran, (2) `poll()` refreshed the stored `Waker` on every `Pending`, and (3) no `while let` held a `MutexGuard` into its body.

### 6. Build-It-Yourself Mini-Project Lab

Build a **Cooperative Yield Future & Combinator** from the editor's Starter Blueprint:

- **Starter Blueprint:** Implements `YieldOnce`, polls it twice, and prints `Pending Ready(7)`.
- **Level 1 · Core:** Generalize to `CountdownFuture { remaining: u8, value: u8 }` yielding `remaining` times before `Poll::Ready(value)`.
- **Level 2 · Edge-Case Armor:** Replace `Waker::noop()` with `CountingWaker(Arc<AtomicUsize>)` implementing `Wake` and assert `wake_count == remaining`.
- **Level 3 · Senior Engineer Upgrade:** Build `Join2<A, B>` polling two `Unpin` futures to `Poll::Ready((a, b))` without re-polling a finished child.

**Repair exercise**

Wrap the completed return value in `Poll::Ready(self.value)` to satisfy `Future::poll`'s return type.

```rust
use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll, Waker};

struct YieldOnce {
    yielded: bool,
    value: u8,
}

impl Future for YieldOnce {
    type Output = u8;

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output> {
        if self.yielded {
            return self.value;
        }
        self.yielded = true;
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}

fn main() {
    let mut fut = YieldOnce { yielded: false, value: 7 };
    let mut cx = Context::from_waker(Waker::noop());
    let first = Pin::new(&mut fut).poll(&mut cx);
    let second = Pin::new(&mut fut).poll(&mut cx);
    println!("{first:?} {second:?}");
}
```

**Expected stdout**

```text
Pending Ready(7)
```'''

CH18_STARTER = r'''use std::marker::PhantomData;

struct Draft;
struct Checked;

struct Form<State> {
    body: String,
    _state: PhantomData<fn() -> State>,
}

impl Form<Draft> {
    fn new(body: impl Into<String>) -> Self {
        Self { body: body.into(), _state: PhantomData }
    }

    fn check(self) -> Option<Form<Checked>> {
        if self.body.trim().is_empty() {
            return None;
        }
        Some(Form { body: self.body, _state: PhantomData })
    }
}

impl Form<Checked> {
    fn submit(self) -> String {
        self.body
    }
}

fn main() {
    let draft = Form::new("ink");
    let ready = draft.check().expect("nonempty fixture");
    println!("{}", ready.submit()); // Output: ink
}'''

CH18_BROKEN = r'''use std::marker::PhantomData;

struct Draft;
struct Checked;

struct Form<State> {
    body: String,
    _state: PhantomData<fn() -> State>,
}

impl Form<Draft> {
    fn new(body: impl Into<String>) -> Self {
        Self { body: body.into(), _state: PhantomData }
    }

    fn check(self) -> Option<Form<Checked>> {
        if self.body.trim().is_empty() {
            return None;
        }
        Some(Form { body: self.body, _state: PhantomData })
    }
}

impl Form<Checked> {
    fn submit(self) -> String {
        self.body
    }
}

fn main() {
    let draft = Form::new("ink");
    let ready = draft;
    println!("{}", ready.submit());
}'''

CH18_BODY = r'''## Variance, higher-ranked bounds and typestate

Encode relationships that disappear at runtime. Use lifetimes to constrain borrowed views and marker types to limit which operations a caller can perform.

### 1. The Big Picture & Mental Model (From Zero)

Systems bugs love hiding in invalid state transitions: sending an unauthenticated request, swapping an `OrderId` for a `UserId`, or writing a short-lived pointer into a global cache. Rust lets you **prove entire classes of bugs impossible at compile time with ZERO bytes of runtime cost** via three interlocking tools:

1. **Subtyping & Variance:** Think of `'static` as a **VIP Season Pass** and `'short` as a **1-Day Wristband**:
   - **Covariant (`&'a T`):** Handing a Season Pass (`&'static str`) where a 1-Day Wristband (`&'short str`) is needed is always safe — shared references shorten smoothly.
   - **Invariant (`&'a mut T` in `T`):** Imagine a permanent museum shelf (`&mut &'static str`). If you could temporarily pretend it held 1-day sticky notes (`&mut &'short str`), someone could **write** a local string onto the permanent shelf and leave a dangling pointer! Because `&mut T` allows writes, `T` must match *exactly*.
   - **Contravariant (`fn(T)`):** A callback accepting *any* short borrow `fn(&'short str)` is strictly more capable than `fn(&'static str)` — so subtyping reverses on function inputs!
2. **Higher-Ranked Trait Bounds — HRTB (`for<'a> Fn(&'a str) -> &'a str`):**
   - `fn work<'a, F: Fn(&'a str)>` lets the **caller** pick one fixed `'a` that outlives `work` — rejecting borrows of local strings created *inside* `work`.
   - `fn work<F: for<'a> Fn(&'a str)>` says: *"For **every** short lifetime `'a` invented inside `work`, `f` accepts `&'a str`!"*
3. **Newtypes, `PhantomData`, & Typestate:** Tagging `Form<State>` with zero-sized `PhantomData<fn() -> State>` and consuming `self` on `.check(self) -> Option<Form<Checked>>` makes calling `.submit()` on an unchecked form a **compile error** at **0 extra bytes** in RAM!

### 2. Under the Hood: Memory Layout, Dispatch & Runtime Mechanics

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** You can lend a permanent museum sign as a 1-day sticky note if nobody writes on it, but you can NEVER let someone edit a permanent shelf as if it held 1-day notes — otherwise they could stick a melting ice cube onto the permanent shelf! Meanwhile, `PhantomData` is an invisible zero-weight sticker that makes `Form<Draft>` and `Form<Checked>` totally different types at compile time while costing zero extra bytes in RAM.
>
> - **Blocking melting notes on a permanent shelf** → **Invariance of `&mut T` in `T`**: Because `*slot = &temp` writes through `&mut`, allowing `&mut &'static str` to shrink to `&mut &'short str` would leave `permanent` dangling after `temp` drops.
> - **Invisible zero-weight state sticker** → **`PhantomData<fn() -> State>` & Zero-Cost Typestate**: Takes 0 bytes (`size_of::<Form<Draft>>() == size_of::<String>() == 24B`) and forces consuming transitions (`check(self) -> Option<Form<Checked>>`) at compile time.
> - **Helper that handles every fresh local note** → **HRTB (`for<'a> Fn(&'a str) -> &'a str`)**: Universally quantifies `'a` so `measure` can bind `'a1` for `a` and a brand-new `'a2` for `b` inside its own body.

Let's prove why `&mut T` MUST be invariant and inspect the zero-byte layout of typestate machines.

#### Diagram 1: Invariance Proof & Zero-Cost Typestate Layout

```text
WHY `&mut T` IS INVARIANT IN `T` (Counterexample if covariant):
  let mut permanent: &'static str = "forever";
  {
      let temp = String::from("gone_soon");
      // IF &mut &'static str coerced to &mut &'short str:
      //   *slot = &temp;   <-- stores short-lived pointer in `permanent`!
  } // <-- `temp` FREED! `permanent` would now DANGLE!
  RUST FIX: `&mut T` is INVARIANT in `T` -> rejected at compile time!

ZERO-COST TYPESTATE LAYOUT (64-bit CPU):
  size_of::<String>() == 24B   |   size_of::<PhantomData<fn() -> S>>() == 0B (ZST!)
  size_of::<Form<Draft>>() == size_of::<Form<Checked>>() == 24B  (0B runtime tag!)

  Form::new("ink") -> [Form<Draft>] --.check(self)--> Some([Form<Checked>]) --.submit(self)--> String
                      (Draft MOVED & consumed!)        (Checked MOVED & consumed!)
```

#### Line-by-Line Hand-Trace Table (HRTB `measure(str::trim)` Across Two Local Borrows)

| Step | Line Inside `measure<F: for<'a> Fn(&'a str) -> &'a str>` | Active Lifetime | Memory / Ownership State |
|---|---|---|---|
| 1 | `let a = String::from("  hi  ");` | `'a1` starts | Heap `"  hi  "` owned by `a`. |
| 2 | `let len1 = f(&a).len();` | `for<'a>` binds `'a = 'a1` | Returns `&'a1 str` (`"hi"`), extracts `2`; `'a1` ends! |
| 3 | `let b = String::from(" rust ");` | Fresh `'a2` starts (`'a2 != 'a1`) | Heap `" rust "` owned by `b`. |
| 4 | `len1 + f(&b).len()` | `for<'a>` binds `'a = 'a2` | Returns `&'a2 str` (`"rust"`), extracts `4` → `6`! |

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Covariance of `&'a T` & Separating Independent Lifetimes

Covariance lets `&'static str` shorten to match a local `&String`, while giving `Parser<'src, 'cfg>` two lifetimes lets returned tokens outlive a temporary delimiter!

```rust
fn shorter<'a>(x: &'a str, y: &'a str) -> &'a str {
    if x.len() <= y.len() { x } else { y }
}

struct Parser<'src, 'cfg> {
    source: &'src str,
    delimiter: &'cfg str,
}

impl<'src, 'cfg> Parser<'src, 'cfg> {
    fn first_token(&self) -> &'src str {
        self.source.split(self.delimiter).next().unwrap_or("")
    }
}

fn main() {
    let local = String::from("longer_local");
    let fixed: &'static str = "ok";
    let picked = shorter(fixed, &local);

    let source = String::from("alpha|beta|gamma");
    let token: &str;
    {
        let delim = String::from("|");
        let parser = Parser { source: &source, delimiter: &delim };
        token = parser.first_token();
    } // `delim` dropped here, yet `token` lives on because its lifetime is `'src`!
    println!("picked={picked} token={token}"); // Output: picked=ok token=alpha
}
```

**Try This Experiment:** Collapse `Parser<'src, 'cfg>` into one lifetime `Parser<'a>` and verify `token` can no longer escape the inner block!

#### Walkthrough 2 (Subtle Twist): Higher-Ranked Trait Bounds (`for<'a>`)

When a helper borrows strings it creates *inside its own body* and passes them to a callback, `for<'a>` universally quantifies the borrow lifetime across every call!

```rust
fn measure_trimmed<F>(transform: F) -> usize
where
    F: for<'a> Fn(&'a str) -> &'a str,
{
    let first_buf = String::from("  hi  ");
    let len1 = transform(&first_buf).len();
    let second_buf = String::from(" rust ");
    let len2 = transform(&second_buf).len();
    len1 + len2
}

fn main() {
    let total = measure_trimmed(str::trim);
    let custom = measure_trimmed(|s| s.trim_start());
    println!("trimmed={total} trim_start={custom}"); // Output: trimmed=6 trim_start=9
}
```

**Try This Experiment:** Replace `for<'a>` with an outer `<'a>` on `measure_trimmed<'a, F: Fn(&'a str) -> &'a str>` and read the `does not live long enough` error!

#### Walkthrough 3 (Production): Nominal Newtype IDs & Manual `Copy`/`Clone` with `PhantomData<fn() -> Tag>`

A classic *Rust for Rustaceans* gem: `#[derive(Copy, Clone)]` on `struct Id<Tag>(u64, PhantomData<fn() -> Tag>)` adds a hidden `where Tag: Copy` bound — so `Id<User>` wouldn't be `Copy` unless `User` derived `Copy`! Implementing `Clone` and `Copy` manually frees `Id<Tag>` from unnecessary bounds on `Tag`, while `PhantomData<fn() -> Tag>` keeps it covariant, `Send + Sync`, and **0 extra bytes**!

```rust
use std::marker::PhantomData;
use std::mem::size_of;

struct User;  // Intentionally NOT Copy!
struct Order;

#[derive(Debug, PartialEq, Eq)]
struct Id<Tag>(u64, PhantomData<fn() -> Tag>);

// Manual Clone/Copy avoids #[derive]'s overly strict `Tag: Copy` bound!
impl<Tag> Clone for Id<Tag> {
    fn clone(&self) -> Self { *self }
}
impl<Tag> Copy for Id<Tag> {}

impl<Tag> Id<Tag> {
    fn new(raw: u64) -> Self { Self(raw, PhantomData) }
    fn raw(self) -> u64 { self.0 }
}

fn fetch_user(id: Id<User>) -> u64 { id.raw() }

fn main() {
    let uid = Id::<User>::new(42);
    let oid = Id::<Order>::new(42);
    assert_eq!(uid.raw(), oid.raw()); // `uid` is Copy -> still usable below!
    assert_eq!(size_of::<Id<User>>(), size_of::<u64>());
    println!("user={} bytes={}", fetch_user(uid), size_of::<Id<User>>()); // Output: user=42 bytes=8
}
```

**Try This Experiment:** Pass `oid` to `fetch_user(oid)` and verify that `rustc` rejects mixing `Id<Order>` and `Id<User>` at compile time.

### 4. Side-by-Side Comparisons & Famous Traps

| Construct | Variance in `'a` | Variance in `T` | Cost | Key Purpose |
|---|---|---|---|---|
| `&'a T` | Covariant | Covariant | 8B ptr | Shared read borrow (shrinks safely). |
| `&'a mut T` | Covariant | **Invariant** | 8B ptr | Exclusive borrow (blocks dangling writes!). |
| `Cell<T>` / `UnsafeCell<T>` | N/A | **Invariant** | Interior | Shared-ref writes forbid shrinking `T`. |
| `fn(T) -> U` | N/A | **Contravariant** in `T`, Covariant in `U` | 8B fn ptr | Callbacks & `PhantomData` shaping. |
| `PhantomData<T>` | N/A | Covariant (owns `T` for dropck/auto-traits) | **0 bytes** | Modeling logical ownership of `T`. |
| `PhantomData<fn() -> T>` | N/A | Covariant (no ownership, always `Send+Sync`) | **0 bytes** | Pure nominal IDs & typestate markers. |

> **Famous Trap + Official Fix**
>
> **The Trap:** Writing `<'a, F: Fn(&'a str)>` for a callback invoked on local variables — OR leaving typestate struct fields `pub` so callers forge `Form<Checked>` without validating!
>
> ```text
> fn check_local<'a, F: Fn(&'a str) -> bool>(pred: F) -> bool {
>     let tmp = String::from("hello");
>     pred(&tmp) // COMPILE ERROR: `tmp` does not live long enough for caller's `'a`!
> }
> ```
>
> **Why it happens:** An outer `'a` outlives the entire function body, so local values cannot live for `'a`.
>
> **Official Fix:** Use `F: for<'a> Fn(&'a str) -> bool`, and seal typestate structs inside a module with private fields!

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Lock the "Approved Query" stamp inside a gated room where the only way out is passing the inspector's checklist (no blanks, no sneaky semicolons, and approved by a policy rule that can inspect our freshly trimmed local copy), and tear up the ticket once executed.
>
> - **Simple Rule** → **Engineering Invariant**: Seal `Query<State>`'s fields privately inside `mod db`, force `Query<Raw>::validate(self, policy)` with an HRTB bound `for<'a> Fn(&'a str) -> bool` before producing `Query<Sanitized>`, and consume `Query<Sanitized>` in `execute(self)` at 0 bytes overhead.
> - **What Breaks First** → **Real Failure Mode**: Public struct fields let callers forge `Query<Sanitized>` bypassing injection checks (`; DROP TABLE`), and an outer `<'a>` instead of `for<'a>` rejects passing the locally borrowed `trimmed` slice to `policy`.

**Systems Problem:** Design a **Module-Sealed Parameterized Query Sanitizer** (`Query<Raw>` → `Query<Sanitized>` → `.execute(self)`) enforced via private fields, `PhantomData<fn() -> State>`, and an HRTB policy hook `for<'a> Fn(&'a str) -> bool`.

1. **Contract & Invariant:** No external code can construct `Query<Sanitized>` without passing `.validate(policy)`, `.execute(self)` runs at most once, and `size_of::<Query<Raw>>() == size_of::<String>()` (0 overhead!).
2. **Edge-Case Interrogation:** Reject empty/whitespace queries and `;` multi-statement injection inside `validate`; seal fields privately inside `mod db` so callers cannot forge `Query<Sanitized>`.
3. **Plan & Hand-Trace:** `Query::new` creates `Raw` → `.validate(self, policy)` consumes `Raw` and returns `Result<Query<Sanitized>, &str>` → `.execute(self)` consumes `Sanitized`.

| Step | Expression | Static Type | Size | Result |
|---|---|---|---|---|
| 1 | `Query::new("SELECT 1")` | `Query<Raw>` | `24B` | `.execute()` does not exist! |
| 2 | `.validate(policy)` | `Result<Query<Sanitized>, &str>` | `24B` | Consumes `Raw` without forging. |
| 3 | `.unwrap().execute()` | `String` | Consumes `Sanitized` | `"EXEC: SELECT 1"` |

4. **Annotated Clean Runnable Rust Code:**

```rust
mod db {
    use std::marker::PhantomData;

    pub struct Raw;
    pub struct Sanitized;

    pub struct Query<State> {
        sql: String,
        _state: PhantomData<fn() -> State>,
    }

    impl Query<Raw> {
        pub fn new(sql: impl Into<String>) -> Self {
            Self { sql: sql.into(), _state: PhantomData }
        }
        pub fn validate<F>(self, policy: F) -> Result<Query<Sanitized>, &'static str>
        where
            F: for<'a> Fn(&'a str) -> bool,
        {
            let trimmed = self.sql.trim();
            if trimmed.is_empty() || trimmed.contains(';') || !policy(trimmed) {
                return Err("rejected_query");
            }
            Ok(Query { sql: trimmed.to_owned(), _state: PhantomData })
        }
    }

    impl Query<Sanitized> {
        pub fn execute(self) -> String { format!("EXEC: {}", self.sql) }
    }
}

fn main() {
    let policy = |s: &str| s.starts_with("SELECT ");
    let bad = db::Query::new("SELECT 1; DROP TABLE users").validate(policy).is_err();
    let ok = db::Query::new("  SELECT id FROM items  ").validate(policy).unwrap().execute();
    assert_eq!(std::mem::size_of::<db::Query<db::Raw>>(), std::mem::size_of::<String>());
    println!("blocked={bad} out={ok}"); // Output: blocked=true out=EXEC: SELECT id FROM items
}
```

5. **Scientific Debugging Habit:** Always test typestate APIs with three checks: `size_of` (0 overhead), a `fn assert_send_sync<T: Send + Sync>() {}` guard (catches `PhantomData<T>` auto-trait surprises), and verifying invalid transitions genuinely fail compilation.

### 6. Build-It-Yourself Mini-Project Lab

Build a **Sealed Multi-Stage Typestate Form Pipeline** from the editor's Starter Blueprint:

- **Starter Blueprint:** Transitions `Form<Draft>` → `Form<Checked>` → `.submit()` (`ink`).
- **Level 1 · Core:** Move `Draft`, `Checked`, and `Form<State>` into `mod forms` with private fields, and handle `"   "` cleanly via `match` without panicking.
- **Level 2 · Edge-Case Armor:** Add a 3rd state `Signed` and a nominal `SignerId(u64)` newtype so `Form<Checked>` requires `.sign(self, SignerId)` before `.submit(self)`.
- **Level 3 · Senior Engineer Upgrade:** Add `fn check_with<F: for<'a> Fn(&'a str) -> bool>(self, rule: F) -> Option<Form<Checked>>` and test with both a closure and a function pointer.

**Repair exercise**

Validate `draft` with `.check().expect("nonempty fixture")` to transition from `Form<Draft>` to `Form<Checked>` before calling `.submit()`.

```rust
use std::marker::PhantomData;

struct Draft;
struct Checked;

struct Form<State> {
    body: String,
    _state: PhantomData<fn() -> State>,
}

impl Form<Draft> {
    fn new(body: impl Into<String>) -> Self {
        Self { body: body.into(), _state: PhantomData }
    }

    fn check(self) -> Option<Form<Checked>> {
        if self.body.trim().is_empty() {
            return None;
        }
        Some(Form { body: self.body, _state: PhantomData })
    }
}

impl Form<Checked> {
    fn submit(self) -> String {
        self.body
    }
}

fn main() {
    let draft = Form::new("ink");
    let ready = draft;
    println!("{}", ready.submit());
}
```

**Expected stdout**

```text
ink
```'''


def lessons():
    return [
        {
            "id": "rs-17-async-futures",
            "order": 37,
            "language": "rust",
            "module": 17,
            "phase": 3,
            "phase_title": "Phase 3 · Smart Pointers, Concurrency & Async",
            "day": 4,
            "sprint_minutes": 45,
            "title": "M17 · Futures, pinning and wakeups",
            "summary": "Follow a task across suspension. Build a future that yields once, requests another poll and returns a result without a runtime dependency.",
            "body_md": CH17_BODY,
            "builtins": [
                {"name": "Future", "signature": "trait Future { type Output; fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output>; }", "summary": "Lazy poll-driven state machine representing an asynchronous computation."},
                {"name": "Poll", "signature": "Poll::Pending | Poll::Ready(value)", "summary": "Result of a single poll attempt: either yield control or complete with output."},
                {"name": "Pin<P>", "signature": "pin!(fut) / Box::pin(fut)", "summary": "Guarantees a !Unpin value stays at a fixed memory address so self-references across .await stay valid."},
                {"name": "Unpin", "signature": "auto trait Unpin", "summary": "Marks types that remain safe to move even after pinning; async blocks with borrows across .await are !Unpin."},
                {"name": "Waker", "signature": "cx.waker().wake_by_ref() / cx.waker().clone()", "summary": "Handle registered on Pending so an I/O source or timer notifies the executor to re-poll."},
                {"name": "std::task::Wake", "signature": "impl Wake for MyWaker { fn wake(self: Arc<Self>) { ... } }", "summary": "Safe trait for turning an Arc-wrapped notifier into a Waker via Waker::from."},
                {"name": "Waker::noop", "signature": "Context::from_waker(Waker::noop())", "summary": "No-op waker useful for manually polling always-ready futures in unit tests."},
            ],
            "starter": CH17_STARTER,
            "quiz": [
                {
                    "id": "rs-m17-q1",
                    "kind": "predict",
                    "question": "What does the YieldOnce future starter print to stdout?",
                    "code": CH17_STARTER.replace(" // Output: Pending Ready(7)", ""),
                    "options": ["Ready(7) Pending", "Pending Ready(7)", "Pending Pending", "Ready(7) Ready(7)"],
                    "answer": 1,
                    "explanation": "On the first poll, yielded is false so it flips to true, wakes, and returns Poll::Pending; on the second poll, yielded is true so it returns Poll::Ready(7).",
                },
                {
                    "id": "rs-m17-q2",
                    "kind": "bug",
                    "question": "Why does `return self.value;` fail to compile inside `Future::poll`?",
                    "code": CH17_BROKEN,
                    "options": [
                        "Future::poll requires returning Poll<Self::Output>, so completion must be wrapped in Poll::Ready(self.value)",
                        "self.value cannot be copied out of Pin<&mut Self>",
                        "Waker owns self.value",
                        "u8 cannot implement Future::Output",
                    ],
                    "answer": 0,
                    "explanation": "The poll return type is Poll<u8>; bare u8 does not match until wrapped in Poll::Ready(...).",
                },
                {
                    "id": "rs-m17-q3",
                    "kind": "concept",
                    "question": "Why does `Future::poll` require `Pin<&mut Self>` instead of a plain `&mut Self`?",
                    "code": "",
                    "options": [
                        "Pin automatically spawns an OS thread for the future",
                        "Pin converts Poll::Pending into Poll::Ready",
                        "An async state machine can store self-references across .await that would dangle if moved in memory",
                        "Rust forbids &mut Self in trait methods",
                    ],
                    "answer": 2,
                    "explanation": "Local borrows held across .await point into the state machine's own fields; Pin prevents moving !Unpin values once polling begins.",
                },
                {
                    "id": "rs-m17-q4",
                    "kind": "concept",
                    "question": "What happens if a custom `Future::poll` returns `Poll::Pending` on a real executor without ever arranging for `cx.waker()` to be woken?",
                    "code": "",
                    "options": [
                        "The executor spins at 100% CPU until it finishes",
                        "The compiler rejects it at compile time",
                        "The future automatically completes with Default::default()",
                        "The executor parks the task and may NEVER poll it again (silent hang)",
                    ],
                    "answer": 3,
                    "explanation": "Real executors rely on the Waker contract: returning Pending promises that a wakeup will be triggered when progress is possible.",
                },
                {
                    "id": "rs-m17-q5",
                    "kind": "concept",
                    "question": "Why should you drop a `std::sync::MutexGuard` inside a `{ ... }` block before an `.await` point?",
                    "code": "",
                    "options": [
                        "MutexGuard is !Send (so holding it across .await prevents multi-threaded spawning) and can deadlock the executor thread",
                        "MutexGuard cannot be created inside an async fn at all",
                        ".await automatically unlocks every Mutex in scope",
                        "MutexGuard allocates a new heap buffer on every poll",
                    ],
                    "answer": 0,
                    "explanation": "Variables live across .await are saved as fields in the generated Future; keeping a !Send OS MutexGuard across suspension breaks Send and risks deadlock.",
                },
            ],
            "syntax_drill": {
                "prompt": "Wrap the completed return value in Poll::Ready(self.value) to satisfy Future::poll's return type.",
                "broken_code": CH17_BROKEN,
                "expected_stdout": "Pending Ready(7)",
            },
        },
        {
            "id": "rs-18-advanced-lifetimes-types",
            "order": 38,
            "language": "rust",
            "module": 18,
            "phase": 4,
            "phase_title": "Phase 4 · Expert Internals, Macros & Unsafe",
            "day": 4,
            "sprint_minutes": 45,
            "title": "M18 · Variance, higher-ranked bounds and typestate",
            "summary": "Encode relationships that disappear at runtime. Use lifetimes to constrain borrowed views and marker types to limit which operations a caller can perform.",
            "body_md": CH18_BODY,
            "builtins": [
                {"name": "Covariance", "signature": "&'static T  -->  &'short T", "summary": "A longer-lived shared reference can safely be shortened where a shorter borrow is expected."},
                {"name": "Invariance", "signature": "&'a mut T  (invariant in T)", "summary": "Mutable borrows require an exact T so a shorter reference cannot be written into a longer-lived slot."},
                {"name": "Contravariance", "signature": "fn(&'short T)  -->  fn(&'static T)", "summary": "Function parameter types reverse subtyping: a callback accepting any short borrow also handles 'static."},
                {"name": "HRTB", "signature": "where F: for<'a> Fn(&'a str) -> &'a str", "summary": "Higher-ranked trait bound requiring a callable to work for EVERY lifetime chosen by the callee."},
                {"name": "Newtype", "signature": "struct Id<Tag>(u64, PhantomData<fn() -> Tag>);", "summary": "Zero-cost nominal wrapper preventing accidental interchange of identical raw representations."},
                {"name": "PhantomData", "signature": "PhantomData<fn() -> S> / PhantomData<T>", "summary": "Zero-sized marker telling the compiler how an unused type or lifetime parameter participates in variance and ownership."},
                {"name": "Typestate", "signature": "impl Form<Draft> -> Form<Checked> -> submit(self)", "summary": "Encode state-machine transitions via consuming methods so illegal state operations fail at compile time."},
            ],
            "starter": CH18_STARTER,
            "quiz": [
                {
                    "id": "rs-m18-q1",
                    "kind": "predict",
                    "question": "What does the typestate form starter print to stdout?",
                    "code": CH18_STARTER.replace(" // Output: ink", ""),
                    "options": ["Draft", "Checked", "ink", "Some(ink)"],
                    "answer": 2,
                    "explanation": "Form::new(\"ink\") passes check(), transitions to Form<Checked>, and submit() returns the moved String \"ink\".",
                },
                {
                    "id": "rs-m18-q2",
                    "kind": "bug",
                    "question": "Why does `ready.submit()` fail to compile in the broken code?",
                    "code": CH18_BROKEN,
                    "options": [
                        "PhantomData prevents calling methods on Form",
                        "ready still has type Form<Draft>, and submit() is only implemented for Form<Checked>",
                        "submit() requires &mut self instead of self",
                        "String is empty",
                    ],
                    "answer": 1,
                    "explanation": "Skipping `.check()` leaves `ready` as `Form<Draft>`. Because `submit` exists strictly on `impl Form<Checked>`, the compiler rejects calling it.",
                },
                {
                    "id": "rs-m18-q3",
                    "kind": "concept",
                    "question": "Why MUST `&'a mut T` be invariant in `T` (refusing to coerce `&mut &'static str` into `&mut &'short str`)?",
                    "code": "",
                    "options": [
                        "Mutable references cannot borrow string slices",
                        "Otherwise someone could write a short-lived local `&'short str` into a `&'static str` slot, causing use-after-free",
                        "Because `&mut T` always moves T onto the heap",
                        "Because invariance makes references smaller in RAM",
                    ],
                    "answer": 1,
                    "explanation": "Writing through a shrunk mutable reference would let a dangling local pointer escape into a longer-lived variable.",
                },
                {
                    "id": "rs-m18-q4",
                    "kind": "concept",
                    "question": "Who chooses the concrete lifetime `'a` each time a callback bounded by `for<'a> Fn(&'a str) -> &'a str` is invoked?",
                    "code": "",
                    "options": [
                        "The outer caller before the generic function even starts",
                        "The OS memory allocator",
                        "Only `'static` is allowed",
                        "The function body invoking the callback, independently for each local borrow",
                    ],
                    "answer": 3,
                    "explanation": "A higher-ranked bound universally quantifies `'a`, letting the callee supply fresh, arbitrarily short local lifetimes on every call.",
                },
                {
                    "id": "rs-m18-q5",
                    "kind": "concept",
                    "question": "Why do library authors often prefer `PhantomData<fn() -> Tag>` over `PhantomData<Tag>` for pure nominal tags like `Id<Tag>`?",
                    "code": "",
                    "options": [
                        "PhantomData<fn() -> Tag> stays covariant without pretending to own Tag or inheriting Tag's !Send/!Sync restrictions",
                        "PhantomData<Tag> consumes 8 bytes at runtime",
                        "PhantomData<Tag> cannot be used in generic structs",
                        "PhantomData<fn() -> Tag> automatically implements Copy for any struct",
                    ],
                    "answer": 0,
                    "explanation": "PhantomData<T> models ownership (affecting drop-check and Send/Sync auto traits), whereas PhantomData<fn() -> T> models pure covariant tagging with zero ownership.",
                },
            ],
            "syntax_drill": {
                "prompt": "Validate draft with .check().expect(\"nonempty fixture\") to transition from Form<Draft> to Form<Checked> before calling .submit().",
                "broken_code": CH18_BROKEN,
                "expected_stdout": "ink",
            },
        },
    ]
