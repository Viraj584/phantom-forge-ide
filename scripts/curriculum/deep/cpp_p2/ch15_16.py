"""Deep C++20 Chapters 15-16: Concurrency/jthread/Atomics & CPU Cache/SoA/SIMD."""

from . import make_lesson

# ─────────────────────────────────────────────────────────────────────────────
# CHAPTER 15 · Cooperative cancellation and shared state
# ─────────────────────────────────────────────────────────────────────────────

_CH15_STARTER = r"""#include <condition_variable>
#include <iostream>
#include <mutex>
#include <thread>

struct Slot {
    std::mutex mutex;
    std::condition_variable changed;
    bool full = false;
    int value = 0;
};

int main() {
    Slot s;
    std::jthread writer([&] {
        {
            std::scoped_lock lock(s.mutex);
            s.value = 21;
            s.full = true;
        }
        s.changed.notify_one();
    });

    std::unique_lock lock(s.mutex);
    s.changed.wait(lock, [&] { return s.full; });
    std::cout << s.value << '\n';
}
"""

_CH15_BROKEN = r"""#include <condition_variable>
#include <iostream>
#include <mutex>
#include <thread>

struct Slot {
    std::mutex mutex;
    std::condition_variable changed;
    bool full = false;
    int value = 0;
};

int main() {
    Slot s;
    std::jthread writer([&] {
        {
            std::scoped_lock lock(s.mutex);
            s.value = 21;
            s.full = true;
        }
        s.changed.notify_one();
    });

    std::scoped_lock lock(s.mutex);
    s.changed.wait(lock, [&] { return s.full; });
    std::cout << s.value << '\n';
}
"""

_CH15_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Concurrency looks simple until two CPU cores touch the same memory at the same time — and suddenly a program that worked 999 times crashes or prints garbage on run #1,000.

First, memorize the single most important definition in C++ concurrency:
> A **data race** happens when two threads access the same memory location concurrently, at least one access is a **write**, and neither access is synchronized (atomic or mutex-protected). In C++, a data race is **Undefined Behavior** — not just "maybe reading an old integer," because both the compiler AND CPU out-of-order hardware are legally allowed to cache, hoist, or reorder non-atomic reads and writes!

#### The Everyday Analogy: Kitchen Key, Doorbell & Shift-Over Sign
- **`std::mutex` + `std::scoped_lock` (Spring-Loaded Kitchen Key):** Protects multi-field invariants; `scoped_lock` always unlocks on scope exit (even on exceptions) and locks multiple mutexes `scoped_lock(a, b)` deadlock-free!
- **`std::condition_variable` + `std::unique_lock` (Waiter's Doorbell):** Avoids 100% CPU spinning. Uses `unique_lock` because `cv.wait(lock, pred)` temporarily **unlocks** while sleeping and **re-locks** on wakeup!
- **`std::jthread` + `std::stop_token` (Courteous Coworker — C++20):** Unlike `std::thread` (which aborts if unjoined!), `~jthread()` calls `request_stop()` and `join()` automatically, injecting `stop_token` if the worker accepts it first.
- **`std::atomic` (`release` / `acquire`):** Establishes a hardware **happens-before** fence so writes before a `release` store are guaranteed visible after an observing `acquire` load.

---

### 2. Under the Hood: Object Layout, CPU Cache & Compiler Internals

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Each CPU core scribbles notes in its own private outbox (`store buffer`), so without a fence another core can see your "ready!" flag before your actual answer (`42`) arrives — `release`/`acquire` builds a guaranteed handoff bridge so everything written before the flag becomes visible after it! And for a sleeping thread, checking a real condition (`s.full`) before and after napping means you never miss an early doorbell and never act on a false alarm.
>
> - **Flushing the outbox before raising the flag** → **`memory_order_release` / `memory_order_acquire` happens-before**: Producer's `release` store synchronizes-with consumer's `acquire` load, guaranteeing `payload = 42` is visible.
> - **Handing back the key while napping, grabbing it back on wakeup** → **`condition_variable::wait` with `std::unique_lock`**: Atomically unlocks `s.mutex` while sleeping and re-locks before returning (which `scoped_lock` cannot do).
> - **Checking the chalkboard before sleeping AND after waking** → **Predicate `wait(lock, [&]{ return s.full; })`**: Survives both lost wakeups (Schedule B, producer ran first) and OS spurious wakeups cleanly.

Modern CPUs buffer writes in private per-core **store buffers** and reorder instructions. Without synchronization, Core 1 can literally observe `ready == true` *before* it observes `payload = 42`! Here is how `release` / `acquire` creates a guaranteed **happens-before** bridge:

```text
THREAD TIMELINE: ACQUIRE / RELEASE PUBLICATION BRIDGE
==========================================================================
  Producer Thread (Core 0)                 Consumer Thread (Core 1)
  ------------------------                 ------------------------
  1. payload = 42;  (plain write)
  2. ready.store(true, release);  ---+
     [barrier: no earlier write      |
      may move AFTER this store]     |  synchronizes-with!
                                     +---> 3. while (!ready.load(acquire)) {}
                                              [barrier: no later read may
                                               move BEFORE this load]
                                           4. read payload  ==> GUARANTEED 42!
```

Now trace both possible thread schedules for a **condition variable handoff** (`Slot` from the starter):

```text
SCHEDULE A: Consumer arrives FIRST
  Consumer: lock(m) -> check s.full (false) -> UNLOCK m & SLEEP
  Producer: lock(m) -> s.value=21; s.full=true -> unlock(m) -> notify_one()
  Consumer: WAKE -> RE-LOCK m -> re-check s.full (true!) -> read 21 -> unlock

SCHEDULE B: Producer arrives FIRST (even before Consumer calls wait!)
  Producer: lock(m) -> s.value=21; s.full=true -> unlock(m) -> notify_one() (nobody asleep yet!)
  Consumer: lock(m) -> check s.full (ALREADY true!) -> NEVER SLEEPS -> read 21 -> unlock
```

Notice why **the predicate lambda `[&] { return s.full; }`** makes BOTH schedules 100% immune to **lost wakeups** (Schedule B) AND **spurious wakeups** (when the OS wakes a sleeping thread even though nobody called `notify_one()`)!

#### Line-by-Line Hand-Trace Table (`Slot` Handoff)

| Step | Thread | Statement | Mutex | `s.full` / `s.value` | Why |
|---|---|---|---|---|---|
| 1 | main | `Slot s;` then `std::jthread writer(...)` | none | `false` / `0` | `s` declared **before** `writer` so `writer` joins before `~Slot()`. |
| 2 | writer | `scoped_lock`: `s.value = 21; s.full = true;` | writer | `true` / `21` | Mutates shared state under lock, then unlocks before notifying. |
| 3 | writer | `s.changed.notify_one();` | none | `true` / `21` | Wakes consumer without lock-handoff stall. |
| 4 | main | `s.changed.wait(lock, [&]{ return s.full; });` | main | `true` / `21` | Safe against both lost wakeups and spurious wakeups. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): `std::jthread` + Cooperative `std::stop_token`
Notice two golden rules here:
1. Declare shared state (`int done = 0;`) **before** `std::jthread worker`. C++ destroys local variables in **reverse declaration order**, so `worker`'s destructor requests stop and joins *before* `done` disappears from the stack!
2. Cancellation is **cooperative**: the worker checks `stop.stop_requested()` cleanly and exits on its own.

```cpp
#include <atomic>
#include <iostream>
#include <stop_token>
#include <thread>

void worker_loop(std::stop_token stop, std::atomic<int>& ticks) {
    while (!stop.stop_requested()) {
        ticks.fetch_add(1, std::memory_order_relaxed);
        std::this_thread::yield();
    }
}

int main() {
    std::atomic<int> ticks{0};  // Declared BEFORE jthread -> outlives worker!
    {
        std::jthread worker(worker_loop, std::ref(ticks));
        while (ticks.load(std::memory_order_relaxed) < 5) {
            std::this_thread::yield();
        }
        // Leaving block: ~jthread() automatically calls request_stop() + join()!
    }
    std::cout << "Stopped cleanly after >= 5 ticks: "
              << (ticks.load() >= 5 ? "yes" : "no") << '\n';
}
```

#### Walkthrough 2 (Subtle Twist): Deadlock-Free Multi-Mutex Locking with `std::scoped_lock`
If Thread 1 locks `m1` then `m2`, while Thread 2 locks `m2` then `m1`, both freeze forever (**deadlock**). Passing both mutexes together to `std::scoped_lock lock(a.m, b.m)` acquires them using C++'s deadlock-avoidance algorithm — and always guard self-transfer (`if (&a == &b) return;`) because locking the *same* `std::mutex` twice on one thread is UB!

```cpp
#include <iostream>
#include <mutex>
#include <thread>

struct Account {
    std::mutex m;
    int balance;
    explicit Account(int b) : balance(b) {}
};

void transfer(Account& from, Account& to, int amount) {
    if (&from == &to) return;                   // Never lock the same mutex twice!
    std::scoped_lock lock(from.m, to.m);        // Deadlock-free simultaneous lock
    from.balance -= amount;
    to.balance += amount;
}

int main() {
    Account a{100}, b{100};
    {
        std::jthread t1([&] { for (int i = 0; i < 100; ++i) transfer(a, b, 1); });
        std::jthread t2([&] { for (int i = 0; i < 100; ++i) transfer(b, a, 1); });
    }
    std::cout << "a=" << a.balance << " b=" << b.balance
              << " total=" << (a.balance + b.balance) << '\n';
}
```

#### Walkthrough 3 (Production): C++20 `std::atomic_flag::wait` + Release/Acquire Publication
`std::atomic_flag` is the ONLY atomic type **guaranteed lock-free** by the C++ standard on every architecture! C++20 added `.wait()` and `.notify_one()` directly onto atomics — giving you a sleep-friendly, mutex-free one-shot publication channel:

```cpp
#include <atomic>
#include <iostream>
#include <thread>

int main() {
    int payload = 0;
    std::atomic_flag ready{};   // Guaranteed lock-free; initially clear (false)

    std::jthread producer([&] {
        payload = 42;                                   // 1. Plain write BEFORE release
        ready.test_and_set(std::memory_order_release);  // 2. Publish with release fence
        ready.notify_one();                             // 3. Wake sleeping consumer
    });

    ready.wait(false, std::memory_order_acquire);       // Sleeps while false; acquire fence!
    std::cout << "Received payload=" << payload << '\n';
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Primitive | Lock-Free? | Protects Multi-Field Invariants? | Supports Blocking Wait? | Typical Use Case |
|---|---|---|---|---|
| `std::mutex` + `scoped_lock` | No | **Yes** (whole critical section) | No | Guarding structs, containers, multi-mutex ops |
| `condition_variable` + `unique_lock` | No | **Yes** (paired with mutex) | **Yes** (`wait(lock, pred)`) | Producer/consumer queues, state handoffs |
| `std::atomic<T>` (`relaxed`) | Usually | No (single variable only) | Yes (C++20 `wait`) | Independent telemetry counters (no payload sync) |
| `std::atomic<T>` (`acquire`/`release`) | Usually | Publishes preceding writes | Yes (C++20 `wait`) | Lock-free flags, SPSC rings, publication |
| `std::atomic_flag` | **Guaranteed** | Publishes with `release`/`acquire` | Yes (C++20 `wait`) | Guaranteed lock-free signals & latches |

> **Famous Trap + Official Fix — Unconditional `cv.wait(lock)` Without a Predicate**
>
> **Trap:** Calling `cv.wait(lock)` without a predicate suffers BOTH **lost wakeups** (producer notifies before consumer sleeps → infinite hang!) AND **spurious wakeups** (OS wakes thread with no notify → reads stale data!):
> ```text
> // BUG: hangs on lost wakeup AND reads garbage on spurious wakeup!
> std::unique_lock lock(s.mutex);
> s.changed.wait(lock);       // NO PREDICATE!
> ```
> **Official Fix:** Always protect a state flag under the same mutex and pass a predicate: `s.changed.wait(lock, [&] { return s.full; });`.

> **Famous Trap + Official Fix — Declaring `std::jthread` Before the Data It Borrows**
>
> **Trap:** Declaring `std::jthread worker` *above* shared data destroys the data first during reverse destruction while `worker` is still running (use-after-free!). Also remember: a `stop_token` alone never wakes a plain `condition_variable` — set a `closed` flag under the mutex and call `notify_all()`.
>
> **Official Fix:** Always declare `std::jthread` **last** so `~jthread()` joins before any borrowed state dies.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Think of a tiny 2-tray cafeteria pass-through with two doorbells ("space freed" and "food ready"): cooks wait when both trays are full, servers wait when both are empty, and at closing time the manager flips the "CLOSED" sign under the lock and rings BOTH doorbells for everybody so nobody sleeps there overnight — while servers still finish the trays already on the counter!
>
> - **Simple Rule** → **Engineering Invariant**: Protect `q_` and `closed_` with one `std::mutex`, wait with predicates (`closed_ || q_.size() < cap_` and `closed_ || !q_.empty()`), unlock before notifying, drain remaining items after `close()`, and call `notify_all()` on both `not_empty_` and `not_full_`.
> - **What Breaks First** → **Real Failure Mode**: Notifying only one CV or using `notify_one()` during `close()` leaves blocked producers or consumers permanently deadlocked, while declaring `std::jthread` before `BoundedQueue` destroys the queue while workers still run.

**Systems Design Problem:** Build a **Thread-Safe Bounded Work Queue (`BoundedQueue<T>`)** supporting multiple producers, multiple consumers, backpressure when full, and clean shutdown via `close()` with zero lost jobs and zero deadlocks.

1. **Contract:** `bool push(T)` blocks if full (returns `false` if closed); `std::optional<T> pop()` blocks if empty until data arrives or closed & drained; `close()` wakes every blocked thread.
2. **Edge-Case Interrogation:** Remaining items on `close()` → consumers drain all queued items before returning `std::nullopt`; blocked producers on `close()` → `close()` calls `notify_all()` on BOTH CVs!
3. **Plan & Hand-Trace:** One `std::mutex`, `std::queue<T>`, `bool closed_`, and two CVs (`not_empty_`, `not_full_`), always unlocking before notifying.

| Step | Thread | Action | `q_` | `closed_` | Outcome |
|---|---|---|---|---|---|
| 1 | producer | `push(10)`, `push(20)` (cap=2) | `[10, 20]` | `false` | Both succeed immediately. |
| 2 | producer | `push(30)` | `[10, 20]` | `false` | Sleeps on `not_full_` (backpressure). |
| 3 | consumer | `pop()` | `[20]` | `false` | Gets `10`, wakes producer to push `30`. |
| 4 | producer | `close()` | `[20, 30]` | `true` | Consumer drains `20`, `30`, then gets `nullopt`. |

4. **Annotated Clean Runnable C++20 Code**

```cpp
#include <condition_variable>
#include <cstddef>
#include <iostream>
#include <mutex>
#include <optional>
#include <queue>
#include <thread>
#include <utility>

template <class T>
class BoundedQueue {
    std::mutex m_;
    std::condition_variable not_empty_, not_full_;
    std::queue<T> q_;
    std::size_t cap_;
    bool closed_ = false;
public:
    explicit BoundedQueue(std::size_t cap) : cap_(cap) {}

    bool push(T item) {
        {
            std::unique_lock lock(m_);
            not_full_.wait(lock, [&] { return closed_ || q_.size() < cap_; });
            if (closed_) return false;
            q_.push(std::move(item));
        }
        not_empty_.notify_one();
        return true;
    }

    std::optional<T> pop() {
        std::optional<T> out;
        {
            std::unique_lock lock(m_);
            not_empty_.wait(lock, [&] { return closed_ || !q_.empty(); });
            if (q_.empty()) return std::nullopt;
            out.emplace(std::move(q_.front()));
            q_.pop();
        }
        not_full_.notify_one();
        return out;
    }

    void close() {
        { std::scoped_lock lock(m_); closed_ = true; }
        not_empty_.notify_all();
        not_full_.notify_all();
    }
};

int main() {
    BoundedQueue<int> queue(2);
    int sum = 0;
    {
        std::jthread consumer([&] { while (auto v = queue.pop()) sum += *v; });
        std::jthread producer([&] {
            for (int i = 1; i <= 5; ++i) queue.push(i * 10);
            queue.close();
        });
    }
    std::cout << "drained sum=" << sum << '\n';
}
```

5. **Scientific Debugging Habit**
   Never "fix" a race condition by inserting `std::this_thread::sleep_for(...)` — that only hides the bug until production load changes! Instead, compile and run concurrent tests with **ThreadSanitizer (`g++ -std=c++20 -O1 -g -fsanitize=thread -pthread`)**, which detects unsynchronized reads/writes mathematically at runtime.

---

### 6. Build-It-Yourself Mini-Project Lab

#### Starter Blueprint (Matches the Split Editor)
Run this starter and trace how the mutex + predicate `cv.wait` guarantee `21` regardless of whether the writer or reader runs first.

```cpp
#include <condition_variable>
#include <iostream>
#include <mutex>
#include <thread>

struct Slot {
    std::mutex mutex;
    std::condition_variable changed;
    bool full = false;
    int value = 0;
};

int main() {
    Slot s;
    std::jthread writer([&] {
        {
            std::scoped_lock lock(s.mutex);
            s.value = 21;
            s.full = true;
        }
        s.changed.notify_one();
    });

    std::unique_lock lock(s.mutex);
    s.changed.wait(lock, [&] { return s.full; });
    std::cout << s.value << '\n';
}
```

- **Level 1 · Core:** Extend `Slot` into a reusable 2-message handoff where the producer sends `21` then `42`, waiting until `s.full == false` before overwriting `s.value`.
- **Level 2 · Edge-Case Armor:** Add a `bool cancelled = false;` flag to `Slot` so if the producer aborts early without writing a value, the consumer wakes up cleanly instead of hanging forever.
- **Level 3 · Senior Engineer Upgrade:** Replace `Slot`'s mutex + CV with a lock-free C++20 `std::atomic<int>` using `memory_order_release` / `memory_order_acquire` and `.wait()` / `.notify_one()`, and prove both versions pass `-fsanitize=thread`.

**Repair exercise**

`std::condition_variable::wait` requires a lock type it can unlock while sleeping and re-lock on wakeup (`std::unique_lock`). Fix the broken reader lock declaration so the program compiles and prints `21`.

```cpp
// Broken version: std::scoped_lock cannot be unlocked by condition_variable::wait!
std::scoped_lock lock(s.mutex);
s.changed.wait(lock, [&] { return s.full; });
```
"""

# ─────────────────────────────────────────────────────────────────────────────
# CHAPTER 16 · Data layout, cache lines and vectorization
# ─────────────────────────────────────────────────────────────────────────────

_CH16_STARTER = r"""#include <algorithm>
#include <array>
#include <cstddef>
#include <iostream>

struct Particles {
    std::array<int, 4> x;
    std::array<int, 4> velocity;
};

void step(Particles& p) {
    for (std::size_t i = 0; i < p.x.size(); ++i) {
        p.x[i] = std::max(0, p.x[i] + p.velocity[i]);
    }
}

int main() {
    Particles p{{2, 1, 4, 0}, {1, -3, 3, -1}};
    step(p);
    for (std::size_t i = 0; i < p.x.size(); ++i) {
        std::cout << p.x[i] << (i + 1 == p.x.size() ? '\n' : ' ');
    }
}
"""

_CH16_BROKEN = r"""#include <algorithm>
#include <array>
#include <cstddef>
#include <iostream>

struct Particles {
    std::array<int, 4> x;
    std::array<int, 4> velocity;
};

void step(Particles& p) {
    for (std::size_t i = 0; i < p.x.size(); ++i) {
        p.x[i] = std::min(0, p.x[i] + p.velocity[i]);
    }
}

int main() {
    Particles p{{2, 1, 4, 0}, {1, -3, 3, -1}};
    step(p);
    for (std::size_t i = 0; i < p.x.size(); ++i) {
        std::cout << p.x[i] << (i + 1 == p.x.size() ? '\n' : ' ');
    }
}
"""

_CH16_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Two C++ functions can have the exact same Big-O complexity ($O(N)$), perform the exact same arithmetic, and yet one runs **8× to 20× faster** than the other on real hardware. Why? Because modern CPUs are insanely fast at math (~0.3 ns per addition) and painfully slow at fetching uncached RAM (~80–100 ns — **over 250 clock cycles of sitting idle!**).

#### The Everyday Analogy: The Warehouse Forklift Carrying 64-Byte Shelves
RAM is a warehouse across the street; L1 cache is your desk. When you read **one** 4-byte `float x`, the forklift fetches an entire **64-byte shelf** — a **cache line** — onto your desk at once!
- **AoS (Array of Structures):** `struct Particle { float x, y, z, vx, vy, vz, mass; int id; };` (32 bytes). Scanning only `x` uses just **8 of 64 bytes (12.5%)** — 87.5% wasted bandwidth!
- **SoA (Structure of Arrays):** Separate contiguous columns `x[]`, `vx[]`, `y[]`. Every 64-byte line packs **16 `x` floats (100% useful!)** and feeds directly into **SIMD (Single Instruction, Multiple Data)** vector registers (processing 4–16 lanes in 1 clock tick!).
- **False Sharing:** Two threads updating different adjacent atomics (`c[0]` and `c[1]`) have no data race, yet bounce ownership of the *same* 64-byte cache line back and forth! Padding each counter with `alignas(64)` stops the cache-line war.

---

### 2. Under the Hood: Object Layout, CPU Cache & Compiler Internals

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Your CPU's forklift always hauls 64-byte shelves: if each shelf mixes `x` with 7 other fields you aren't using (`AoS`), 87.5% of every trip is dead weight, whereas packing all `x` values side by side (`SoA`) fills 100% of every shelf AND lets one wide SIMD instruction add and clamp 4 numbers at once! Meanwhile, putting two threads' counters on the same 64-byte shelf triggers a tug-of-war (`false sharing`), so `alignas(64)` gives each core its own shelf.
>
> - **100% full shelves vs 12.5% full shelves** → **64-byte cache line utilization (SoA vs AoS)**: Packing `x` contiguously fits 16 4-byte values per cache line instead of 2, maximizing memory bandwidth.
> - **Adding and clamping 4 lanes in one beat without an `if`** → **SIMD auto-vectorization (`PMAXSD` / branchless `std::max`)**: Independent unit-stride loops with no loop-carried dependency compile to single vector instructions with zero branch mispredictions.
> - **Giving each worker core its own 64-byte shelf** → **Eliminating false sharing via `alignas(64)`**: Separates `c[0]` and `c[1]` onto distinct cache lines so cores stop invalidating each other's L1 cache.

Compare the exact bytes pulled into one **64-byte cache line** during a scan over `x`:

```text
BEFORE (AoS — 32 bytes per struct: ONLY 2 x-values per 64B cache line!)
==========================================================================
  Cache Line 0 (64 bytes):
  | x0 | y0 | z0 | vx0 | vy0 | vz0 | m0 | id0 || x1 | y1 | z1 | vx1 | vy1 | vz1 | m1 | id1 |
    ^^ (4B useful)   <--- 28B wasted --->        ^^ (4B useful)   <--- 28B wasted --->
  Useful bandwidth for x-only scan = 8 / 64 bytes = 12.5%

AFTER (SoA — contiguous x column: 16 x-values per 64B cache line!)
==========================================================================
  Cache Line 0 (64 bytes):
  | x0 | x1 | x2 | x3 | x4 | x5 | x6 | x7 | x8 | x9 | x10 | x11 | x12 | x13 | x14 | x15 |
  Useful bandwidth for x-only scan = 64 / 64 bytes = 100%!

  SIMD Vector Add (e.g., 4 x 32-bit int lanes in ONE instruction):
    lane 0     lane 1     lane 2     lane 3
  [ x[0]=2  |  x[1]=1  |  x[2]=4  |  x[3]=0  ]
+ [ v[0]=1  |  v[1]=-3 |  v[2]=3  |  v[3]=-1 ]
= [    3    |    -2    |    7     |    -1    ]
  max(0, .)  (single vector PMAXSD instruction — ZERO branches!)
= [    3    |     0    |    7     |     0    ]
```

And visualize **False Sharing** vs. **`alignas(64)`** separation:

```text
FALSE SHARING (BAD):                     SEPARATED WITH alignas(64) (GOOD):
  Line 0: [ c[0] | c[1] | ... 56B ]        Line 0: [ c[0] | ... 60B pad ]  <-- Core 0 owns!
            ^      ^                       Line 1: [ c[1] | ... 60B pad ]  <-- Core 1 owns!
         Core 0  Core 1 (cache-line war!)  ZERO coherence invalidations between cores!
```

#### Line-by-Line Hand-Trace Table (Branchless Clamped `step(Particles& p)`)

| Step | Index `i` | `p.x[i]` + `p.velocity[i]` | `std::max(0, sum)` | Written `p.x[i]` | Vectorization Note |
|---|---|---|---|---|---|
| 1 | `i = 0` | `2 + 1 = 3` | `max(0, 3) = 3` | `3` | Independent of all other indices! |
| 2 | `i = 1` | `1 + (-3) = -2` | `max(0, -2) = 0` | `0` | Compiles to branchless `cmov` / SIMD `pmaxsd`! |
| 3 | `i = 2` | `4 + 3 = 7` | `max(0, 7) = 7` | `7` | Contiguous unit-stride load (`+4` bytes per step). |
| 4 | `i = 3` | `0 + (-1) = -1` | `max(0, -1) = 0` | `0` | No loop-carried dependency → auto-vectorizable! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): AoS vs. SoA Memory Footprint & Stride Proof
Look at the byte stride between `aos[0].x` and `aos[1].x` versus `soa.x[0]` and `soa.x[1]`: AoS jumps **32 bytes** on every iteration, whereas SoA steps **4 bytes** (unit stride)!

```cpp
#include <array>
#include <cstddef>
#include <cstdint>
#include <iostream>

struct ParticleAoS {
    int x, y, z, vx, vy, vz, mass, id;   // 32 bytes per record
};

struct ParticlesSoA {
    std::array<int, 4> x, vx;            // Hot columns packed tightly
    std::array<int, 4> y, z, vy, vz, mass, id;
};

int main() {
    std::array<ParticleAoS, 4> aos{};
    ParticlesSoA soa{};
    soa.x = {2, 1, 4, 0};
    soa.vx = {1, -3, 3, -1};

    auto aos_stride = reinterpret_cast<std::uintptr_t>(&aos[1].x) -
                      reinterpret_cast<std::uintptr_t>(&aos[0].x);
    auto soa_stride = reinterpret_cast<std::uintptr_t>(&soa.x[1]) -
                      reinterpret_cast<std::uintptr_t>(&soa.x[0]);

    int sum = 0;
    for (std::size_t i = 0; i < 4; ++i) sum += soa.x[i] + soa.vx[i];
    std::cout << "AoS stride=" << aos_stride << "B | SoA stride=" << soa_stride
              << "B | sum=" << sum << '\n';
}
```

#### Walkthrough 2 (Subtle Twist): Eliminating False Sharing with `alignas(64)`
Notice a critical detail: writing `alignas(64) std::atomic<int> arr[2];` only aligns `arr[0]` — `arr[1]` STILL sits 4 bytes away on the same cache line! You MUST put `alignas(64)` on the **element struct** so every element occupies its own 64-byte slot (and for maximum throughput, accumulate into a thread-local `int` first and do ONE atomic update at the end!).

```cpp
#include <atomic>
#include <cstdint>
#include <iostream>
#include <thread>

struct alignas(64) PaddedCounter {
    std::atomic<int> value{0};
};

int main() {
    PaddedCounter counters[2];
    auto gap = reinterpret_cast<std::uintptr_t>(&counters[1]) -
               reinterpret_cast<std::uintptr_t>(&counters[0]);

    {
        std::jthread t0([&] {
            int local = 0;
            for (int i = 0; i < 1000; ++i) local += 1;
            counters[0].value.fetch_add(local, std::memory_order_relaxed);
        });
        std::jthread t1([&] {
            int local = 0;
            for (int i = 0; i < 1000; ++i) local += 2;
            counters[1].value.fetch_add(local, std::memory_order_relaxed);
        });
    }

    std::cout << "gap=" << gap << "B c0=" << counters[0].value.load()
              << " c1=" << counters[1].value.load() << '\n';
}
```

#### Walkthrough 3 (Production): Branchless Clamping, `[[likely]]` & Honest Checksummed Benchmarking
When writing high-throughput loops, avoid unpredictable branches inside inner loops (prefer `std::max`/`std::min`), hint rare error paths with `[[likely]]` / `[[unlikely]]`, and **ALWAYS consume a checksum** when benchmarking so the compiler cannot legally delete your loop!

```cpp
#include <algorithm>
#include <chrono>
#include <cstddef>
#include <iostream>
#include <vector>

int fast_positive(int x) {
    if (x > 0) [[likely]] return x;
    return 0;
}

int main() {
    constexpr std::size_t N = 4096;
    std::vector<int> x(N, 10), v(N, -3);
    for (std::size_t i = 0; i < N; i += 2) v[i] = 5;

    auto t0 = std::chrono::steady_clock::now();
    for (std::size_t i = 0; i < N; ++i) {
        x[i] = std::max(0, x[i] + v[i]);   // Independent lanes -> auto-vectorizes at -O3!
    }
    auto t1 = std::chrono::steady_clock::now();

    long long checksum = 0;
    for (int val : x) checksum += fast_positive(val);  // Prevents dead-code elimination!
    auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(t1 - t0).count();
    std::cout << "checksum=" << checksum << " elapsed_ns>=" << (ns >= 0 ? 0 : -1) << '\n';
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Metric / Choice | AoS (`vector<Particle>`) | SoA (`struct { vector<float> x, vx; }`) | Hybrid AoSoA (Blocks of 8/16) |
|---|---|---|---|
| Hot single-field scan | Poor (strided; wastes cache bytes) | **Best** (100% cache line utilization) | **Best** (SIMD-aligned tiles) |
| Whole-record random lookup | **Best** (1 cache line per object) | Worse (touches multiple arrays) | Very good (1 tile per record) |
| Inserting/deleting one item | Trivial (`push_back`) | Must keep all columns in sync | Moderate (index math) |
| Auto-vectorization (SIMD) | Hard (gather/scatter needed) | **Trivial** (unit-stride vector loads) | **Trivial** |

> **Famous Trap + Official Fix — Benchmarking Dead Code Measures 0 Nanoseconds**
>
> **Trap:** If you time a loop at `-O3` and never print or sink its computed result, the optimizer sees that the loop has zero observable effect and **deletes the entire loop**, reporting an impossible "10 billion ops/sec"!
> ```text
> // BUG: optimizer deletes this entire loop at -O3!
> auto start = steady_clock::now();
> for (int i = 0; i < 1'000'000; ++i) sum += a[i];
> auto end = steady_clock::now();
> // `sum` is never printed -> loop vanished!
> ```
> **Official Fix:** Always compute and print (or pass to a `volatile` sink / `benchmark::DoNotOptimize`) a deterministic **checksum** after stopping the timer, run multiple trials, and report the median.

> **Famous Trap + Official Fix — Loop-Carried Dependencies Kill SIMD Vectorization**
>
> **Trap:** Writing `a[i] = a[i - 1] + b[i];` forces iteration `i` to wait for iteration `i - 1`'s output — completely preventing the CPU from running 8 lanes in parallel! Similarly, passing two `int*` pointers that *might* point to overlapping memory (pointer aliasing) forces GCC to emit runtime overlap checks or abandon vectorization.
>
> **Official Fix:** Keep hot-loop iterations independent (store into non-overlapping arrays or separate `std::array` fields), and inspect GCC's exact vectorization decisions with `g++ -std=c++20 -O3 -fopt-info-vec-all`.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Keep every particle's `x`, `y`, `vx`, and `vy` lists the exact same length by adding through one front door, run straight branchless clamping sweeps across each flat column with zero allocations during `step()`, and always print a checksum so the compiler can't erase your benchmark!
>
> - **Simple Rule** → **Engineering Invariant**: Keep SoA columns (`x_, y_, vx_, vy_`) locked in equal length via `add()`, pre-reserve once, update via pure unit-stride branchless `std::clamp` loops with zero loop-carried dependencies, and verify with a consumed `checksum()`.
> - **What Breaks First** → **Real Failure Mode**: Out-of-sync column lengths cause out-of-bounds UB, loop-carried dependencies or aliasing block SIMD auto-vectorization, and omitting a printed checksum lets `-O3` delete timed loops via dead-code elimination.

**Systems Design Problem:** Build a **Cache-Friendly 2D Particle Integrator** updating `N` particles (`x += vx`, `y += vy`, clamping coordinates into `[0, 1000]`) designed for SoA layout, zero false sharing, and clean SIMD auto-vectorization.

1. **Contract:** Update `x += vx`, `y += vy`, clamped to `[lo, hi]`, with equal-length SoA columns, zero allocations during `step()`, and identical checksum at `-O0` and `-O3`.
2. **Edge-Case Interrogation:** Non-multiple-of-8 `N` → compiler emits scalar epilogue loop automatically; bounds → `std::clamp` handles both ends branchlessly; column sync → single `add()` mutator keeps vectors locked in length.
3. **Plan & Hand-Trace:** Two pure unit-stride loops over `x_`/`vx_` and `y_`/`vy_` using `std::clamp`.

| Step | Particle `i` | `(x, y)` before | `(vx, vy)` | Clamped `(x, y)` after | Why |
|---|---|---|---|---|---|
| 1 | `0` | `(995, 10)` | `(20, -15)` | `(1000, 0)` | Upper clamp on `x`, lower clamp on `y`. |
| 2 | `1` | `(50, 50)` | `(5, 5)` | `(55, 55)` | Unclamped interior move. |
| 3 | `2` | `(0, 1000)` | `(-10, 50)` | `(0, 1000)` | Remains safely pinned at boundaries. |

4. **Annotated Clean Runnable C++20 Code**

```cpp
#include <algorithm>
#include <cstddef>
#include <iostream>
#include <vector>

class ParticleSystem {
    std::vector<int> x_, y_, vx_, vy_;
public:
    void reserve(std::size_t n) {
        x_.reserve(n); y_.reserve(n); vx_.reserve(n); vy_.reserve(n);
    }
    void add(int x, int y, int vx, int vy) {
        x_.push_back(x); y_.push_back(y);
        vx_.push_back(vx); vy_.push_back(vy);
    }
    void step(int lo, int hi) {
        const std::size_t n = x_.size();
        // Pure unit-stride, branchless, independent loops -> ideal for SIMD!
        for (std::size_t i = 0; i < n; ++i) {
            x_[i] = std::clamp(x_[i] + vx_[i], lo, hi);
        }
        for (std::size_t i = 0; i < n; ++i) {
            y_[i] = std::clamp(y_[i] + vy_[i], lo, hi);
        }
    }
    long long checksum() const {
        long long total = 0;
        for (std::size_t i = 0; i < x_.size(); ++i) total += x_[i] + y_[i];
        return total;
    }
};

int main() {
    ParticleSystem ps;
    ps.reserve(3);
    ps.add(995, 10, 20, -15);
    ps.add(50, 50, 5, 5);
    ps.add(0, 1000, -10, 50);
    ps.step(0, 1000);
    std::cout << "checksum=" << ps.checksum() << '\n';
}
```

5. **Scientific Debugging Habit**
   Never guess whether a loop vectorized — **ask the compiler directly**: run `g++ -std=c++20 -O3 -fopt-info-vec-all lab.cpp` and look for `optimized: loop vectorized using 16 byte vectors` (or `32 byte` with `-march=native`). If it says `not vectorized`, GCC tells you the exact line and reason (aliasing, dependency, or branch)!

---

### 6. Build-It-Yourself Mini-Project Lab

#### Starter Blueprint (Matches the Split Editor)
Run this starter and see how `Particles` stores `x` and `velocity` as contiguous SoA columns updated with branchless `std::max`.

```cpp
#include <algorithm>
#include <array>
#include <cstddef>
#include <iostream>

struct Particles {
    std::array<int, 4> x;
    std::array<int, 4> velocity;
};

void step(Particles& p) {
    for (std::size_t i = 0; i < p.x.size(); ++i) {
        p.x[i] = std::max(0, p.x[i] + p.velocity[i]);
    }
}

int main() {
    Particles p{{2, 1, 4, 0}, {1, -3, 3, -1}};
    step(p);
    for (std::size_t i = 0; i < p.x.size(); ++i) {
        std::cout << p.x[i] << (i + 1 == p.x.size() ? '\n' : ' ');
    }
}
```

- **Level 1 · Core:** Add an upper wall `max_x = 6` using `std::clamp(p.x[i] + p.velocity[i], 0, 6)` and run `step(p)` twice, verifying the exact output by hand first.
- **Level 2 · Edge-Case Armor:** Add a `struct alignas(64) ThreadBucket { std::atomic<long long> count{0}; };` array of 2 buckets updated by 2 `std::jthread`s and verify with `static_assert(sizeof(ThreadBucket) >= 64)` that no two buckets share a cache line.
- **Level 3 · Senior Engineer Upgrade:** Allocate 1,000,000 particles in both AoS (with 6 unused cold `int` fields) and SoA, run 20 `step()` passes at `-O3`, print both checksums (confirming they match!), and compare elapsed milliseconds.

**Repair exercise**

The broken `step` function uses `std::min(0, ...)` instead of `std::max(0, ...)`, clamping every positive coordinate down to `0`! Fix the clamp so negative positions become `0` while positive positions survive, printing `3 0 7 0`.

```cpp
// Broken version: std::min throws away every positive coordinate!
void step(Particles& p) {
    for (std::size_t i = 0; i < p.x.size(); ++i) {
        p.x[i] = std::min(0, p.x[i] + p.velocity[i]);
    }
}
```
"""


def lessons() -> list[dict]:
    return [
        make_lesson(
            num=15,
            slug="concurrency-jthread",
            phase=3,
            phase_title="Phase 3 · Algebraic Types, Concurrency & Perf",
            day=3,
            title="Cooperative cancellation and shared state",
            summary="Eliminate data races and deadlocks with std::jthread, stop_token, scoped_lock, predicate condition variables, and acquire/release atomic publication.",
            body_md=_CH15_BODY,
            builtins=[
                {"name": "std::jthread", "signature": "std::jthread t(worker);", "summary": "RAII thread that automatically requests stop and joins on destruction."},
                {"name": "std::stop_token", "signature": "stop.stop_requested()", "summary": "Cooperative cancellation handle injected automatically into jthread callables."},
                {"name": "std::scoped_lock", "signature": "std::scoped_lock lock(m1, m2);", "summary": "Deadlock-free RAII lock guard for one or multiple distinct mutexes."},
                {"name": "std::unique_lock", "signature": "std::unique_lock lock(m);", "summary": "Flexible RAII lock required by condition_variable::wait because it can temporarily unlock."},
                {"name": "cv.wait", "signature": "cv.wait(lock, [&]{ return ready; })", "summary": "Atomically unlocks and sleeps, re-checking the predicate to survive lost and spurious wakeups."},
                {"name": "std::atomic", "signature": "std::atomic<int> count{0};", "summary": "Race-free atomic object supporting memory_order_relaxed, acquire, release, and seq_cst."},
                {"name": "std::atomic_flag", "signature": "flag.test_and_set(std::memory_order_release)", "summary": "Only atomic type guaranteed lock-free on every platform; supports C++20 wait/notify."},
            ],
            starter=_CH15_STARTER,
            syntax_drill={
                "prompt": "Use the lock type that std::condition_variable::wait can unlock and re-acquire around sleeping.",
                "broken_code": _CH15_BROKEN,
                "expected_stdout": "21\n",
            },
            quiz=[
                {
                    "id": "cpp-m15-q1",
                    "kind": "predict",
                    "question": "If `s.full` is ALREADY `true` when the consumer calls `s.changed.wait(lock, [&]{ return s.full; })`, how many times does the consumer sleep?",
                    "options": ["Zero — the predicate passes immediately", "Once until the next notify", "Twice", "Forever (lost wakeup)"],
                    "answer": 0,
                    "explanation": "Predicate `wait` evaluates the lambda *before* sleeping; when `s.full` is already `true`, it returns immediately without unlocking.",
                },
                {
                    "id": "cpp-m15-q2",
                    "kind": "bug",
                    "question": "Why can destroying a `std::jthread` still hang forever even though `~jthread()` calls `request_stop()`?",
                    "options": ["Because `stop_token` is copied by value", "Because cancellation is cooperative — if the worker ignores the token and never exits, `join()` waits forever", "Because `jthread` never calls `join()`", "Because `mutex` disables stop tokens"],
                    "answer": 1,
                    "explanation": "`request_stop()` only sets a cooperative flag; the worker must check `stop_requested()` (or wake from blocking waits) and return so `join()` can finish.",
                },
                {
                    "id": "cpp-m15-q3",
                    "kind": "concept",
                    "question": "Which concurrency primitive is GUARANTEED to be lock-free on every standard C++20 implementation?",
                    "options": ["`std::atomic<double>`", "`std::mutex`", "`std::atomic_flag`", "`std::condition_variable`"],
                    "answer": 2,
                    "explanation": "The C++ standard guarantees lock-free operations only for `std::atomic_flag`; other `std::atomic<T>` types are platform-dependent.",
                },
                {
                    "id": "cpp-m15-q4",
                    "kind": "concept",
                    "question": "Which memory-ordering pair guarantees that plain writes made BEFORE a flag store are visible AFTER another thread reads that flag?",
                    "options": ["Two `memory_order_relaxed` operations", "`memory_order_release` store paired with an observing `memory_order_acquire` load", "Two plain non-atomic accesses", "Calling `std::this_thread::yield()`"],
                    "answer": 1,
                    "explanation": "A `release` store synchronizes-with an `acquire` load that observes the stored value, establishing a happens-before edge for all preceding writes.",
                },
                {
                    "id": "cpp-m15-q5",
                    "kind": "bug",
                    "question": "What is the idiomatic deadlock-free way to lock two distinct mutexes `a` and `b` at the same time?",
                    "options": ["Lock `a` then `b` in one thread and `b` then `a` in another", "Construct a named `std::scoped_lock lock(a, b);`", "Lock `a` twice", "Sleep 1 ms between locking `a` and `b`"],
                    "answer": 1,
                    "explanation": "`std::scoped_lock`'s multi-mutex constructor uses a deadlock-avoidance algorithm regardless of argument order across threads.",
                },
            ],
        ),
        make_lesson(
            num=16,
            slug="perf-soa-simd",
            phase=3,
            phase_title="Phase 3 · Algebraic Types, Concurrency & Perf",
            day=4,
            title="Data layout, cache lines and vectorization",
            summary="Maximize 64-byte cache-line utilization with Structure of Arrays (SoA), eliminate multi-core false sharing with alignas(64), and write branchless SIMD-friendly loops.",
            body_md=_CH16_BODY,
            builtins=[
                {"name": "alignas", "signature": "struct alignas(64) Counter { ... };", "summary": "Aligns each struct instance to a 64-byte boundary to isolate cache lines."},
                {"name": "std::array", "signature": "std::array<int, N>", "summary": "Contiguous fixed-size stack array with zero heap overhead and unit-stride layout."},
                {"name": "std::clamp", "signature": "std::clamp(val, lo, hi)", "summary": "Branchless-friendly range clamping that compiles cleanly to conditional moves or SIMD min/max."},
                {"name": "std::max", "signature": "std::max(0, sum)", "summary": "Selects the larger value without an unpredictable branch in hot numeric loops."},
                {"name": "[[likely]]", "signature": "if (x > 0) [[likely]]", "summary": "Optimization hint indicating the hot path for basic-block layout (guarantees nothing by itself)."},
                {"name": "std::chrono::steady_clock", "signature": "steady_clock::now()", "summary": "Monotonic clock safe for measuring elapsed benchmark intervals."},
                {"name": "-fopt-info-vec-all", "signature": "g++ -std=c++20 -O3 -fopt-info-vec-all", "summary": "GCC flag printing which loops were auto-vectorized into SIMD instructions and why."},
            ],
            starter=_CH16_STARTER,
            syntax_drill={
                "prompt": "Clamp negative particle coordinates to 0 while keeping positive coordinates unchanged.",
                "broken_code": _CH16_BROKEN,
                "expected_stdout": "3 0 7 0\n",
            },
            quiz=[
                {
                    "id": "cpp-m16-q1",
                    "kind": "predict",
                    "question": "How many contiguous, aligned 4-byte `float` values fit inside a single 64-byte CPU cache line?",
                    "options": ["8", "16", "32", "64"],
                    "answer": 1,
                    "explanation": "64 bytes ÷ 4 bytes per `float` = 16 consecutive floats fetched in one single cache-line transfer.",
                },
                {
                    "id": "cpp-m16-q2",
                    "kind": "bug",
                    "question": "Why can two threads updating *different* adjacent `std::atomic<int>` elements (`c[0]` and `c[1]`) dramatically slow each other down?",
                    "options": ["Object slicing", "False sharing on the same 64-byte cache line", "Integer promotion", "Virtual dispatch overhead"],
                    "answer": 1,
                    "explanation": "Cache coherence operates at cache-line granularity; even without a C++ data race, both cores bounce ownership of the shared 64-byte line back and forth.",
                },
                {
                    "id": "cpp-m16-q3",
                    "kind": "concept",
                    "question": "What exact speedup does adding `[[likely]]` to an `if` statement guarantee?",
                    "options": ["A guaranteed 2× speedup", "Zero branches emitted", "Automatic SIMD vectorization", "Nothing — it is strictly an optimizer hint"],
                    "answer": 3,
                    "explanation": "`[[likely]]` advises the compiler on branch probability for code layout; it guarantees neither speed nor specific instructions.",
                },
                {
                    "id": "cpp-m16-q4",
                    "kind": "concept",
                    "question": "Which data layout packs all `x` coordinates contiguously for 100% cache-line utilization and unit-stride SIMD loads?",
                    "options": ["Structure of Arrays (SoA)", "Array of Structures (AoS) with extra cold fields", "Doubly linked list (`std::list`)", "Tree of heap pointers"],
                    "answer": 0,
                    "explanation": "SoA places each field in its own contiguous array, eliminating cold-field baggage during hot column scans.",
                },
                {
                    "id": "cpp-m16-q5",
                    "kind": "bug",
                    "question": "Which loop pattern directly prevents independent SIMD parallel lanes from executing simultaneously?",
                    "options": ["Contiguous unit-stride inputs", "Reading the previous iteration's newly computed result (`a[i] = a[i-1] + b[i]`)", "Fixed compile-time loop bounds", "Writing to a distinct non-aliasing output array"],
                    "answer": 1,
                    "explanation": "A loop-carried data dependency forces sequential evaluation because lane `i` cannot compute until lane `i - 1` finishes.",
                },
            ],
        ),
    ]
