"""Deep C++20 Chapters 5 and 6: RAII/Smart Pointers and Contiguous Vector/Array Memory."""


def ch05():
    starter = r"""#include <iostream>
#include <memory>

struct Node {
    int id{7};
    std::shared_ptr<Node> child;
    std::weak_ptr<Node> parent;
};

int main() {
    std::weak_ptr<Node> watch;
    {
        auto root = std::make_shared<Node>();
        root->child = std::make_shared<Node>();
        root->child->parent = root;
        watch = root;
        if (auto p = root->child->parent.lock()) {
            std::cout << p->id << ' ';
        }
    }
    std::cout << bool(watch.lock()) << '\n';
}
// Output: 7 0
"""
    broken = r"""#include <iostream>
#include <memory>

struct Node {
    int id{7};
    std::shared_ptr<Node> child;
    std::weak_ptr<Node> parent;
};

int main() {
    std::shared_ptr<Node> watch;
    {
        auto root = std::make_shared<Node>();
        root->child = std::make_shared<Node>();
        root->child->parent = root;
        watch = root;
        if (auto p = root->child->parent.lock()) {
            std::cout << p->id << ' ';
        }
    }
    std::cout << bool(watch.lock()) << '\n';
}
"""
    body = r"""### 1. The Big Picture & Mental Model (From Zero)

Welcome to **Phase 1**, and to the greatest superpower in C++: **RAII** (*Resource Acquisition Is Initialization*).

In C, every time you allocated memory (`malloc`/`new`), opened a file, or acquired a lock, YOU had to remember to manually free it on **every exit path**. One early `return` or thrown exception leaked resources forever.

Modern C++20 eliminates manual `new` and `delete` with **RAII**. Picture this everyday analogy:

> **The Hotel Keycard Slot Analogy (RAII):**
> Walking into a hotel room and inserting your **keycard** powers on the lights and AC (**constructor** acquires the resource). Pulling your card when you leave — whether on schedule (`}`), early (`return`/`break`), or during a fire alarm (a C++ **exception** unwinding the stack!) — **automatically cuts power** (**destructor `~T()`** releases the resource deterministically!).

Combine RAII with **The Rule of Zero**: store resources inside standard RAII members (`std::string`, `std::vector`, `std::unique_ptr`, `std::shared_ptr`) so your class needs **ZERO hand-written destructors, copy ops, or move ops**!

Meet the **Three Smart Pointers** in `<memory>`:
1. **`std::unique_ptr<T>` — One Physical Car Key (Default Choice!):**
   Only **ONE** owner at a time. Cannot be copied (compile error!), transfers ownership explicitly via `std::move(p)` (leaving the source empty/`nullptr`). **Zero memory or speed overhead over a raw pointer!** Always build with `std::make_unique<T>(args...)`.
2. **`std::shared_ptr<T>` — A Shared Office With a People Counter on the Door:**
   Copies share one atomic **strong reference count**. When the **last** strong owner leaves (`strong == 0`), the object is destroyed! Build with `std::make_shared<T>(args...)` so control block + payload share **one** heap allocation.
3. **`std::weak_ptr<T>` — A Badge to Peek Through the Window:**
   Observes a `shared_ptr` target **without** incrementing its strong count (never keeps it alive!). Call **`w.lock()`** to atomically obtain a temporary `shared_ptr` if still alive, or empty if expired.

---

### 2. Under the Hood: Stack, Heap, Layout & Compiler Desugaring

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Putting on a coat over a sweater means you must take the coat off first before the sweater comes off — stack cleanup always unwinds in exact reverse order! On the heap, `make_shared` builds one room with a visitor tally board (`strong` and `weak` counters) right on the door; if two rooms each hold a permanent key to the other, neither room's visitor count ever hits zero, so replacing the back-link with a peek-only badge breaks the deadlock.
>
> - **Coat off before sweater** → **LIFO stack destruction (`~Guard()`)**: Automatic objects destroy in exact reverse construction order (`B` then `A`) across normal exits, early returns, and thrown exceptions.
> - **One room with a tally board built into the door** → **`std::make_shared` single heap allocation**: The control block (`strong` + `weak` counters) and `Node` payload live in one contiguous heap allocation.
> - **Peek-only badge breaking a two-room key deadlock** → **`std::weak_ptr` & `lock()`**: Child-to-parent `weak_ptr` increments only the `weak` count (letting `strong` hit `0` cleanly), while `lock()` temporarily bumps `strong` only if the object is still alive.

First, trace **LIFO (Last-In, First-Out) Stack Destruction**:

```text
  {                         // Enter outer block
      Guard outer{'A'};     // 1. Construct outer
      {                     // Enter inner block
          Guard inner{'B'}; // 2. Construct inner
      }                     // 3. Exit inner -> ~Guard() prints 'B' FIRST!
  }                         // 4. Exit outer -> ~Guard() prints 'A' SECOND!
  Output: BA  (Exact reverse order on normal exit, early return, AND exceptions!)
```

Now compare Heap Layout for `unique_ptr`, `make_shared`, cycle leaks, and the `weak_ptr` fix:

```text
1) make_unique<int>(8)                 2) make_shared<Node>()  [1 heap allocation!]
   Stack (8B)       Heap (4B)             Stack (16B)             Heap [Control Block + Node]
   [first: ptr] --> [ int: 8 ]            [root: ptr | ctrl] ---> [ strong:1 | weak:1 | id:7 ]
   After `auto next = std::move(first)`:  first = nullptr (0), next -> [8]

3) CYCLE LEAK (Both strong!)           4) CYCLE FIXED (Child -> Parent is weak_ptr!)
   [Parent] --shared--> [Child]           [Parent] --shared--> [Child]
      ^                    |                 ^                    |
      +-------shared-------+                 +--------weak--------+
   Outer `root` dies: strong stays 1!     Outer `root` dies: Parent strong=0 -> ~Parent()
   NEITHER dies -> LEAK FOREVER!          drops `child` -> Child strong=0 -> ~Child()! 0 leaks!
```

**Line-by-Line Hand-Trace Table** (tracing `watch`, `root`, and `child`):

| Step | Line | `root` Strong | `root` Weak | `child` Strong | Why |
| --- | --- | --- | --- | --- | --- |
| 1 | `auto root = make_shared<Node>();` | `1` | `0` | — | `root` owns Node #1 (`id = 7`). |
| 2 | `root->child = make_shared<Node>();` | `1` | `0` | `1` | Node #1 owns Node #2 (`child`). |
| 3 | `root->child->parent = root;` | `1` | **`1`** | `1` | `weak_ptr` bumps **weak** count only! |
| 4 | `watch = root;` | `1` | **`2`** | `1` | External observer leaves strong at `1`. |
| 5 | `if (auto p = ...parent.lock())` | **`2`** | `2` | `1` | `lock()` creates temp strong ref -> prints `7`. |
| 6 | End of `if` (`p` destroyed) | `1` | `2` | `1` | Temp strong ref released. |
| 7 | End of `{ ... }` (`root` destroyed) | **`0`** | `1` | **`0`** | Strong hits `0` -> Node #1 & #2 both destroyed! |
| 8 | `bool(watch.lock())` | `0` | `1` | — | Expired -> empty `shared_ptr` (`0`)! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Deterministic LIFO RAII Across Exceptions

```cpp
#include <iostream>
#include <stdexcept>

struct Guard {
    const char* name;
    explicit Guard(const char* n) : name{n} { std::cout << '+' << name << ' '; }
    ~Guard() { std::cout << '-' << name << ' '; }
};

void risky_work() {
    Guard file_lock{"lock"};
    Guard tx{"tx"};
    throw std::runtime_error("disk full");   // Unwinds BOTH guards automatically!
}

int main() {
    try {
        Guard outer{"session"};
        risky_work();
    } catch (const std::runtime_error&) {
        std::cout << "recovered\n";
    }
}
// Output: +session +lock +tx -tx -lock -session recovered
```

- **Try This Experiment:** Comment out `throw` and confirm cleanup runs in the exact same reverse order (`-tx -lock -session`) on normal exit!

#### Walkthrough 2 (Subtle Twist): `unique_ptr` Ownership Transfer vs Borrowing

```cpp
#include <iostream>
#include <memory>
#include <utility>

void inspect(const int& value) {             // Borrow: works with stack, unique_ptr, shared_ptr!
    std::cout << "seen=" << value << ' ';
}

void consume(std::unique_ptr<int> owned) {   // Sink: takes exclusive ownership!
    std::cout << "consumed=" << *owned << ' ';
} // `owned` deleted deterministically here!

int main() {
    auto first = std::make_unique<int>(8);
    inspect(*first);

    auto next = std::move(first);            // Transfer key: first -> nullptr
    std::cout << "first=" << bool(first) << ' ';

    consume(std::move(next));
    std::cout << "next=" << bool(next) << '\n';
}
// Output: seen=8 first=0 consumed=8 next=0
```

- **Try This Experiment:** Write `auto copy = next;` without `std::move` — the compiler immediately blocks duplicating an exclusive key!

#### Walkthrough 3 (Production): Proving Zero Leaks With `shared_ptr` + `weak_ptr`

```cpp
#include <iostream>
#include <memory>

struct Resource {
    int id;
    static inline int live_count{0};
    explicit Resource(int n) : id{n} { ++live_count; }
    ~Resource() { --live_count; }
};

int main() {
    std::weak_ptr<Resource> cache_entry;
    {
        auto a = std::make_shared<Resource>(42);
        auto b = a;                  // strong = 2
        cache_entry = a;             // weak = 1, strong still 2
        std::cout << "in:live=" << Resource::live_count << ",use=" << a.use_count() << ' ';
        a.reset();                   // strong = 1 (b keeps it alive)
        if (auto locked = cache_entry.lock()) {
            std::cout << "locked=" << locked->id << ' ';
        }
    } // b dies -> strong = 0 -> ~Resource() runs!

    std::cout << "out:live=" << Resource::live_count
              << ",expired=" << cache_entry.expired() << '\n';
}
// Output: in:live=1,use=2 locked=42 out:live=0,expired=1
```

- **Try This Experiment:** Keep `auto hold = cache_entry.lock();` in `main()`'s outer scope and watch `out:live` remain `1` until `hold` exits!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Handle | Ownership | Typical Size | Copyable? | Movable? | Best Use |
| --- | --- | --- | --- | --- | --- |
| Stack `T` | Direct | `sizeof(T)` | If `T` is | If `T` is | **#1 Default** (0 heap allocs). |
| `std::unique_ptr<T>` | **Exclusive** heap | 8 B (1 ptr) | **No** | Yes | Polymorphism, huge heap buffers, factories. |
| `std::shared_ptr<T>` | **Shared** heap | 16 B (2 ptrs) | Yes (atomic refcount) | Yes | True multi-owner shared lifetimes only. |
| `std::weak_ptr<T>` | **Non-owning** | 16 B (2 ptrs) | Yes | Yes | Back-edges, caches, breaking cycles. |
| `T&` / `const T&` / `T*` | **Borrowing** | 8 B | Ptr only | Ptr only | Function params when caller outlives call. |

> **Famous Trap + Official Fix — Double-Free From `.get()`, Cycle Leaks & `expired()` Races**
>
> **Trap A (Two Smart Owners From `.get()`):** Wrapping `p.get()` in a second smart pointer causes **double-free UB**!
> **Trap B (`expired()` Check-Then-Act Gap):** Between `if (!w.expired())` and `w.lock()`, another thread can drop the last strong owner, making `w.lock()` return `nullptr`!
> **Trap C (Throwing Destructors):** Throwing during stack unwinding calls `std::terminate()` immediately.
>
> ```text
> // BUG A: DOUBLE FREE UB! Both p1 and p2 delete the same address!
> auto p1 = std::make_unique<int>(5);
> std::unique_ptr<int> p2{p1.get()};
>
> // BUG B: Race gap! Always call lock() directly instead of expired()!
> if (!w.expired()) { auto sp = w.lock(); std::cout << sp->id; }
> ```
>
> **Official C++20 Fixes:** Never create a second owner from `.get()`; acquire `weak_ptr` atomically with `if (auto sp = w.lock())`; keep destructors non-throwing (remember `shared_ptr` refcount is thread-safe, NOT writes to `*sp`!).

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** A smart library catalog writes down where a book is in pencil instead of gripping the book itself — as long as at least one reader is holding it, the next reader can share the same copy, and the moment the last reader returns it, the shelf clears itself automatically!
>
> - **Simple Rule** → **Engineering Invariant**: Store only `std::weak_ptr<Asset>` inside `AssetCache::entries_` so the cache never extends an unused asset's lifetime, and promote live hits atomically with `it->second.lock()`.
> - **What Breaks First** → **Real Failure Mode**: Storing `std::shared_ptr` in the cache pins every asset in RAM forever (unbounded memory leak), while checking `expired()` before `lock()` creates a race window where the object dies between checks.

Let's design a **Weak-Pointer Asset Cache** (`AssetCache`): assets stay cached while ANY scene uses them and vanish automatically when the last scene releases them — zero manual eviction, zero leaks!

1. **Contract (Inputs, Outputs & Memory Invariant):**
   - **Invariant:** Cache stores ONLY `std::weak_ptr<Asset>` so it never prolongs an unused asset's lifetime.
   - **Method:** `std::shared_ptr<Asset> load(int id)` returns live cached asset on HIT, or allocates via `std::make_shared` on MISS.
2. **Edge-Case Interrogation:**
   - Reloading after expiration: `it->second.lock()` returns `nullptr` -> cleanly allocates a fresh `Asset` and overwrites the expired `weak_ptr`.
   - Rule of Zero: `std::unordered_map` and `std::weak_ptr` manage all memory -> zero custom destructor needed!
3. **Plain-English Plan + Hand-Trace Table:**
   - Look up `id`; if found and `lock()` succeeds, return it; otherwise `make_shared<Asset>(id)`, save weak handle, increment `loads_`, return.

| Step | Action | `Asset(10)` Strong | `loads_` | Outcome |
| --- | --- | --- | --- | --- |
| 1 | `auto a = cache.load(10);` | `1` | `1` | MISS (allocated) |
| 2 | `auto b = cache.load(10);` | `2` | `1` | **HIT** (same pointer!) |
| 3 | `a` & `b` leave scope | **`0`** | `1` | `~Asset(10)` runs! |
| 4 | `auto c = cache.load(10);` | `1` | `2` | Expired weak -> recreated! |

4. **Annotated Clean Runnable C++20 Code:**

```cpp
#include <iostream>
#include <memory>
#include <unordered_map>

struct Asset {
    int id;
    explicit Asset(int n) : id{n} {}
};

class AssetCache {
    std::unordered_map<int, std::weak_ptr<Asset>> entries_;
    int loads_{0};
public:
    std::shared_ptr<Asset> load(int id) {
        if (auto it = entries_.find(id); it != entries_.end()) {
            if (auto alive = it->second.lock()) {
                return alive;              // Cache HIT!
            }
        }
        auto fresh = std::make_shared<Asset>(id);
        entries_[id] = fresh;              // Weak handle: zero lifetime extension!
        ++loads_;
        return fresh;
    }
    int load_count() const { return loads_; }
};

int main() {
    AssetCache cache;
    {
        auto a = cache.load(10);
        auto b = cache.load(10);
        std::cout << "same=" << (a.get() == b.get())
                  << " loads=" << cache.load_count() << ' ';
    }
    auto c = cache.load(10);
    std::cout << "reload_id=" << c->id << " loads=" << cache.load_count() << '\n';
}
// Output: same=1 loads=1 reload_id=10 loads=2
```

5. **Scientific Debugging Habit:** Add a static `live_count` (`++` in ctor, `--` in dtor) and check `live_count == 0` before `main()` exits — `shared_ptr` cycles reveal themselves instantly!

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Leak-Free Tree Observer** in the split editor!

#### Starter Blueprint

```cpp
#include <iostream>
#include <memory>

struct Node {
    int id{7};
    std::shared_ptr<Node> child;
    std::weak_ptr<Node> parent;
};

int main() {
    std::weak_ptr<Node> watch;
    {
        auto root = std::make_shared<Node>();
        root->child = std::make_shared<Node>();
        root->child->parent = root;
        watch = root;
        if (auto p = root->child->parent.lock()) {
            std::cout << p->id << ' ';
        }
    }
    std::cout << bool(watch.lock()) << '\n';
}
// Output: 7 0
```

- **Level 1 · Core:** Add `~Node() { std::cout << '~' << id << ' '; }` and set `root->child->id = 9;` to watch both nodes self-destruct when `root` exits scope.
- **Level 2 · Edge-Case Armor:** Write `void print_parent(const Node& n)` that safely locks `n.parent` and prints `"orphan"` if empty/expired.
- **Level 3 · Senior Engineer Upgrade:** Upgrade `child` to `std::vector<std::shared_ptr<Node>> children;` and verify with a static `live_nodes` counter that `live_nodes == 0` at exit.

**Repair exercise**

Keep `watch` as a non-owning observer so `watch.lock()` compiles and `root` expires at the inner block exit (target stdout `7 0`).

```cpp
#include <iostream>
#include <memory>

struct Node {
    int id{7};
    std::shared_ptr<Node> child;
    std::weak_ptr<Node> parent;
};

int main() {
    std::shared_ptr<Node> watch;
    {
        auto root = std::make_shared<Node>();
        root->child = std::make_shared<Node>();
        root->child->parent = root;
        watch = root;
        if (auto p = root->child->parent.lock()) {
            std::cout << p->id << ' ';
        }
    }
    std::cout << bool(watch.lock()) << '\n';
}
```

**Target stdout**

```text
7 0
```

**Verify the repair**

```sh
g++ -std=c++20 -pthread -O1 -Wall -Wextra -Wpedantic lab.cpp -o lab
./lab
```

**Solution and reasoning**

Replace `std::shared_ptr<Node> watch` with `std::weak_ptr<Node> watch`. Only `weak_ptr` provides `.lock()` and observes `root` without extending its strong count, letting `root` die at the inner `}` so `watch.lock()` returns empty (`0`).
"""
    return {
        "id": "cpp-05-raii-smart-ptrs",
        "order": 65,
        "language": "cpp",
        "module": 5,
        "phase": 1,
        "phase_title": "Phase 1 · References, RAII & Core STL",
        "day": 1,
        "sprint_minutes": 45,
        "title": "RAII, the Rule of Zero and smart pointers",
        "summary": "Tie resource lifetimes to scope via RAII and the Rule of Zero, mastering unique_ptr, shared_ptr, weak_ptr, and cycle-free ownership graphs.",
        "body_md": body,
        "builtins": [
            {"name": "~Destructor()", "signature": "~Guard() noexcept { ... }", "summary": "Runs deterministically in reverse LIFO order on scope exit or exception unwind."},
            {"name": "Rule of Zero", "signature": "struct S { std::unique_ptr<T> p; };", "summary": "Delegate ownership to RAII members so classes need zero hand-written cleanup ops."},
            {"name": "std::make_unique<T>", "signature": "auto p = std::make_unique<T>(args...);", "summary": "Create an exclusive heap owner with zero overhead over a raw pointer."},
            {"name": "std::move", "signature": "auto b = std::move(a);", "summary": "Transfer unique ownership explicitly, leaving the moved-from source empty."},
            {"name": "std::make_shared<T>", "signature": "auto p = std::make_shared<T>(args...);", "summary": "Allocate a shared object and its control block in a single heap allocation."},
            {"name": "std::weak_ptr<T>", "signature": "std::weak_ptr<T> w = sp;", "summary": "Observe a shared object without incrementing its strong count; breaks cycles."},
            {"name": "w.lock()", "signature": "if (auto sp = w.lock()) { ... }", "summary": "Atomically promote a weak_ptr to a temporary shared_ptr, or empty if expired."},
            {"name": "p.reset() / p.get()", "signature": "p.reset(); T* raw = p.get();", "summary": "Release ownership early (`reset`) or borrow a raw pointer (`get`) without owning."},
        ],
        "starter": starter,
        "syntax_drill": {
            "prompt": "Keep watch as an observer so lock remains available and the root can die.",
            "broken_code": broken,
            "expected_stdout": "7 0\n",
        },
        "quiz": [
            {
                "id": "cpp-m05-q1",
                "kind": "predict",
                "question": "If `outer` is constructed in an outer block and `inner` inside a nested block, which guard is destroyed first?",
                "options": ["Outer", "Inner", "Both simultaneously", "Neither until exit"],
                "answer": 1,
                "explanation": "Automatic objects are destroyed deterministically in exact reverse (LIFO) order as each block exits.",
            },
            {
                "id": "cpp-m05-q2",
                "kind": "bug",
                "question": "Which edge in a parent-child graph creates a `shared_ptr` memory leak cycle?",
                "options": ["Weak child-to-parent link", "Integer node ID", "Strong `shared_ptr` child-to-parent link alongside strong parent-to-child", "An empty external `weak_ptr`"],
                "answer": 2,
                "explanation": "Mutual strong `shared_ptr` edges keep both strong counts positive even after all external owners leave.",
            },
            {
                "id": "cpp-m05-q3",
                "kind": "concept",
                "question": "What ownership model does `std::make_unique<T>()` establish?",
                "options": ["Shared ownership", "Weak observation", "Raw non-owning address", "Exclusive single ownership"],
                "answer": 3,
                "explanation": "`std::unique_ptr<T>` guarantees one exclusive owner; it cannot be copied and transfers via `std::move`.",
            },
            {
                "id": "cpp-m05-q4",
                "kind": "predict",
                "question": "What does `watch.lock()` return after the last `shared_ptr` owner is destroyed?",
                "options": ["An empty (null) `std::shared_ptr`", "A dangling reference", "A newly allocated object", "It throws `std::bad_weak_ptr`"],
                "answer": 0,
                "explanation": "`lock()` returns an empty `shared_ptr` (evaluates to `false`) once the managed object expires.",
            },
            {
                "id": "cpp-m05-q5",
                "kind": "concept",
                "question": "Which handle observes a shared object without extending its lifetime?",
                "options": ["A copied `std::shared_ptr`", "`std::weak_ptr`", "A successful `lock()` result", "A second `std::make_shared`"],
                "answer": 1,
                "explanation": "`std::weak_ptr` leaves the strong count unchanged until you temporarily acquire ownership via `lock()`.",
            },
        ],
    }


def ch06():
    starter = r"""#include <array>
#include <iostream>
#include <vector>

int main() {
    std::array<int, 3> input{2, 4, 6};
    std::vector<int> samples;
    samples.reserve(input.size());
    for (int n : input) {
        samples.push_back(n);
    }
    int sum{};
    for (int n : samples) {
        sum += n;
    }
    std::cout << samples.size() << ' ' << sum << '\n';
}
// Output: 3 12
"""
    broken = r"""#include <array>
#include <iostream>
#include <vector>

int main() {
    std::array<int, 3> input{2, 4, 6};
    std::vector<int> samples;
    samples.resize(input.size());
    for (int n : input) {
        samples.push_back(n);
    }
    int sum{};
    for (int n : samples) {
        sum += n;
    }
    std::cout << samples.size() << ' ' << sum << '\n';
}
"""
    body = r"""### 1. The Big Picture & Mental Model (From Zero)

When storing a sequence of numbers or objects in C++, **95% of the time** you want a **contiguous container**: **`std::array`** or **`std::vector`**.

Why is contiguous memory so fast? Modern CPUs haul **64-byte cache lines** (16 consecutive `int`s!) into L1 cache per RAM trip, and the hardware prefetcher fetches upcoming lines automatically! Scattered nodes stall the CPU on random RAM misses.

Picture these two everyday analogies:

1. **`std::array<int, 4>` — A Fixed Molded Egg Carton:**
   Holds exactly 4 integers **inline inside the object itself** (typically on the stack — **ZERO heap allocation**). Length `4` is part of its type: never grows, never decays to a raw pointer, always knows `.size()`.
2. **`std::vector<int>` — A Stretchy Ring Binder:**
   On the stack, a `std::vector` is just **3 numbers** (24 bytes on 64-bit systems):
   - **`data` pointer:** address of a contiguous shelf of slots on the heap.
   - **`size`:** count of **live constructed elements** (`begin()` to `end()`).
   - **`capacity`:** total slots allocated on the current shelf before it overflows.

When `size == capacity` and you call `push_back(x)`, the binder performs a **reallocation**: allocates a bigger shelf (typically **2×**, giving amortized O(1) append), moves every existing element over, appends `x`, and **frees the old shelf**!

That immediately unlocks the two concepts every C++ engineer must master:
- **`reserve(n)` vs `resize(n)`:**
  - `v.reserve(5)` pre-allocates capacity `>= 5` **WITHOUT constructing live elements (`size()` stays unchanged!)**. Indexing `v[0]` on an empty reserved vector is **Undefined Behavior**!
  - `v.resize(5)` constructs live elements (zeros for `int`) or destroys tail elements so `v.size()` literally becomes `5`.
- **Iterator & Reference Invalidation:** Reallocation frees the old shelf, turning EVERY old pointer, `int&`, and iterator into a **dangling bomb**!

---

### 2. Under the Hood: Stack, Heap, Layout & Compiler Desugaring

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A `std::array` sits all in one row right on your desk, whereas a `std::vector` keeps a tiny 3-line index card on your desk (`where the shelf is`, `how many toys are on it`, `how many empty spots fit`) pointing to a shelf in the closet. When the shelf fills up, the mover buys a bigger shelf, shifts all the toys over, and throws the old shelf away — so any sticky note pointing at the old shelf now points at empty air!
>
> - **3-line index card pointing to a closet shelf** → **`std::vector` 24-byte stack header (`{ptr, size, capacity}`)**: `size` counts live constructed elements (`begin` to `end`), while `capacity` counts total allocated slots on the contiguous heap buffer.
> - **Moving toys to a bigger shelf and trashing the old one** → **Reallocation & reference/iterator invalidation**: When `size == capacity`, `push_back` frees Heap Shelf A (`0x5000`) and moves elements to Shelf B (`0x7200`), leaving prior references like `int& first` dangling.
> - **Empty reserved spots vs real zero toys** → **`reserve(n)` vs `resize(n)`**: `reserve(3)` allocates raw capacity (`size()` stays `0`), whereas `resize(3)` constructs `3` live zero elements before your loop even pushes anything.

Compare inline `std::array` versus `std::vector` BEFORE and AFTER reallocation:

```text
1) std::array<int, 3> input{2, 4, 6};   [Inline on Stack — 0 Heap Bytes!]
   [ 2 ][ 4 ][ 6 ]   (&input[1] == &input[0] + 1)

2) std::vector<int> v{8, 9};            [BEFORE: size=2, cap=2]
   Stack (24B)            Heap Shelf A (@ 0x5000, cap=2)
   [ptr=0x5000|sz=2|c=2] ---> [ 8 ][ 9 ]     <-- Suppose `int& first = v[0];` points to 0x5000!
                                ^       ^
                              begin    end

3) v.push_back(10);                     [AFTER REALLOC: size=3, cap=4]
   Stack (24B)            Heap Shelf A (@ 0x5000): FREED!  <-- `first` DANGLES HERE!
   [ptr=0x7200|sz=3|c=4] ---> Heap Shelf B (@ 0x7200): [ 8 ][ 9 ][ 10 ][ . ]
                                                        ^               ^
                                                      begin            end ('.' = raw unconstructed!)
```

**Line-by-Line Hand-Trace Table** (tracing `samples` with `reserve(3)`):

| Step | Operation | Live `samples` | `size()` | `capacity()` | Reallocated? |
| --- | --- | --- | --- | --- | --- |
| 1 | `std::vector<int> samples;` | `[]` | `0` | `0` | No |
| 2 | `samples.reserve(3);` | `[]` (still empty!) | **`0`** | `>= 3` | Yes (1 planned alloc) |
| 3 | `samples.push_back(2);` | `[2]` | `1` | `>= 3` | **No** |
| 4 | `samples.push_back(4);` | `[2, 4]` | `2` | `>= 3` | **No** |
| 5 | `samples.push_back(6);` | `[2, 4, 6]` | `3` | `>= 3` | **No** (0 extra allocs!) |

*(In the broken drill, `resize(3)` created `[0, 0, 0]` first, so three appends produced `[0, 0, 0, 2, 4, 6]` — `size() == 6`!)*

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Contiguous Proof, `size()` vs `capacity()` & `reserve()`

```cpp
#include <array>
#include <iostream>
#include <vector>

int main() {
    std::array<int, 3> fixed{10, 20, 30};
    std::vector<int> dyn{8, 9};
    dyn.reserve(5);

    const bool contiguous = (&dyn[1] - &dyn[0] == 1);
    std::cout << "fixed_sz=" << fixed.size()
              << " dyn_sz=" << dyn.size()
              << " cap_ok=" << (dyn.capacity() >= 5)
              << " contiguous=" << contiguous << '\n';
}
// Output: fixed_sz=3 dyn_sz=2 cap_ok=1 contiguous=1
```

- **Note on `std::vector<bool>`:** Unlike ordinary `std::vector<T>`, `std::vector<bool>` packs bits and returns proxy objects instead of `bool&`; use `std::vector<unsigned char>` if you need real addressable elements.
- **Try This Experiment:** Call `dyn.push_back(10);` and verify `dyn.data()` stays at the exact same address thanks to `reserve(5)`.

#### Walkthrough 2 (Subtle Twist): `reserve` vs `resize` & Checked `.at()`

```cpp
#include <iostream>
#include <stdexcept>
#include <vector>

int main() {
    std::vector<int> v{8};
    v.resize(3);                     // [8, 0, 0]
    std::cout << "sz=" << v.size() << " back=" << v.back() << ' ';

    v.resize(5, 99);                 // [8, 0, 0, 99, 99]
    std::cout << "last=" << v.at(4) << ' ';

    try {
        std::cout << v.at(99);       // Throws std::out_of_range!
    } catch (const std::out_of_range&) {
        std::cout << "caught_oob\n";
    }
}
// Output: sz=3 back=0 last=99 caught_oob
```

- **Try This Experiment:** Call `v.resize(2);` and check that `v.size()` drops to `2` while `v.capacity()` remains `>= 5`.

#### Walkthrough 3 (Production): Measuring Reallocations & C++20 `std::erase_if`

```cpp
#include <iostream>
#include <vector>

int main() {
    std::vector<int> unreserved;
    int reallocs_unreserved{0};
    const int* prev = unreserved.data();
    for (int i = 0; i < 64; ++i) {
        unreserved.push_back(i);
        if (unreserved.data() != prev) { ++reallocs_unreserved; prev = unreserved.data(); }
    }

    std::vector<int> reserved;
    reserved.reserve(64);
    int reallocs_reserved{0};
    prev = reserved.data();
    for (int i = 0; i < 64; ++i) {
        reserved.push_back(i);
        if (reserved.data() != prev) { ++reallocs_reserved; prev = reserved.data(); }
    }

    std::erase_if(reserved, [](int x) { return x % 2 != 0; });  // C++20 O(N) removal!
    std::cout << "unres>1=" << (reallocs_unreserved > 1)
              << " res=" << reallocs_reserved
              << " evens=" << reserved.size() << '\n';
}
// Output: unres>1=1 res=0 evens=32
```

- **Try This Experiment:** Lower `reserved.reserve(64)` to `reserved.reserve(32)` and see `res` rise from `0` to `1`!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Feature | `std::array<T, N>` | `std::vector<T>` |
| --- | --- | --- |
| Storage | Inline inside object (0 heap allocs) | 24-byte stack header + contiguous heap buffer |
| Size fixed at | Compile time (`N` is in the type) | Runtime (`push_back`, `resize`, `clear`) |
| Reallocation? | Never | When `size == capacity` on append/insert |

| Vector Operation | With Reallocation | With Spare Capacity |
| --- | --- | --- |
| `push_back` | **ALL** ptrs, refs, iterators invalid | Existing refs valid; **old `end()` invalid!** |
| `insert(pos, x)` | **ALL** ptrs, refs, iterators invalid | Refs/iterators **at & after `pos`** invalid |
| `erase(pos)` | Never reallocates | Refs/iterators **at & after `pos`** invalid |
| Saved index (`std::size_t`) | **SURVIVES** (for unchanged prefix) | **SURVIVES** |

> **Famous Trap + Official Fix — Indexing After `reserve()` & Dangling Refs Across `push_back`**
>
> **Trap A (Writing Past `size()`):** `reserve(5)` leaves `size() == 0` — writing `v[0] = 42;` hits raw unconstructed memory (UB)!
> **Trap B (Holding `int&` Across `push_back`):** Reallocation frees the old buffer and leaves `first` dangling!
> **Trap C (`reserve(v.size() + 1)` in a Loop):** Defeats geometric growth, turning O(N) into O(N²)!
>
> ```text
> // BUG A: UB! size() is still 0 after reserve(5)!
> std::vector<int> v; v.reserve(5); v[0] = 42;
>
> // BUG B: Dangling reference when push_back reallocates!
> std::vector<int> nums{1, 2};
> int& first = nums[0];
> nums.push_back(3);     // Old buffer freed -> `first` dangles!
> ```
>
> **Official C++20 Fixes:** Populate reserved vectors with `push_back`/`emplace_back` (or use `resize(n)` before indexing); save a numeric `std::size_t idx` across growth instead of a reference/iterator.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Before sorting marbles from fixed 4-slot trays into a dynamic box, count the worst-case total once so the box never has to relocate mid-loop, check that at least one marble made it in before picking a "winner," and remember the winner's slot number (`#3`) instead of grabbing a fragile pointer!
>
> - **Simple Rule** → **Engineering Invariant**: Call `valid.reserve(frames.size() * 4)` once for zero reallocations, guard `valid.empty()` before reading `valid[0]`, and track the peak via a stable numeric index `std::size_t peak_idx` with a `long long` sum.
> - **What Breaks First** → **Real Failure Mode**: Using `resize()` instead of `reserve()` injects phantom zeros into `size()`, indexing `valid[0]` when all readings fail `min_valid` is UB, and storing an `int&` across `push_back` dangles if reallocation occurs.

Let's design a **Sensor Batch Filter & Index Tracker** ingesting `std::array<int, 4>` frames into a pre-reserved `std::vector<int>`, tracking peak via a safe **index** (never a raw pointer!).

1. **Contract (Inputs, Outputs & Memory Invariant):**
   - **Inputs:** Fixed frames `std::array<int, 4>` and `min_valid`.
   - **Output:** Count, `long long` sum, and peak value (or `"empty"`).
   - **Invariant:** Pre-reserve `frames.size() * 4` once (0 reallocations); track peak by `std::size_t peak_idx`.
2. **Edge-Case Interrogation:**
   - All readings rejected -> `valid.empty()` MUST be checked before indexing `valid[0]`.
   - Negative valid readings -> initialize peak from `valid[0]`, never `0`.
   - Large totals -> accumulate sum in `long long`.
3. **Plain-English Plan + Hand-Trace Table:**
   - `valid.reserve(frames.size() * 4)`. Push every reading `>= 10`. Guard `valid.empty()`. Scan `0..valid.size()-1` updating `sum` and `peak_idx`.

| Frame | Accepted (`>= 10`) | `valid` After | `size()` | Peak / Sum |
| --- | --- | --- | --- | --- |
| `{5, 12, 8, 25}` | `12, 25` | `[12, 25]` | `2` | — |
| `{19, 3, 40, 11}` | `19, 40, 11` | `[12, 25, 19, 40, 11]` | `5` | `peak_idx=3 (40)`, `sum=107` |

4. **Annotated Clean Runnable C++20 Code:**

```cpp
#include <array>
#include <cstddef>
#include <iostream>
#include <vector>

int main() {
    const std::vector<std::array<int, 4>> frames{{5, 12, 8, 25}, {19, 3, 40, 11}};
    constexpr int min_valid{10};

    std::vector<int> valid;
    valid.reserve(frames.size() * 4);   // 0 reallocations!

    for (const auto& frame : frames) {
        for (int s : frame) {
            if (s >= min_valid) valid.push_back(s);
        }
    }
    if (valid.empty()) { std::cout << "empty\n"; return 0; }

    std::size_t peak_idx{0};
    long long sum{0};
    for (std::size_t i = 0; i < valid.size(); ++i) {
        sum += valid[i];
        if (valid[i] > valid[peak_idx]) peak_idx = i;
    }
    std::cout << "count=" << valid.size() << " sum=" << sum << " peak=" << valid[peak_idx] << '\n';
}
// Output: count=5 sum=107 peak=40
```

5. **Scientific Debugging Habit:** Always verify BOTH `size()` and your aggregate sum — accidental `resize()` injects leading zeros that stay invisible to a sum-only check!

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Fixed-to-Dynamic Sample Aggregator** in the split editor!

#### Starter Blueprint

```cpp
#include <array>
#include <iostream>
#include <vector>

int main() {
    std::array<int, 3> input{2, 4, 6};
    std::vector<int> samples;
    samples.reserve(input.size());
    for (int n : input) {
        samples.push_back(n);
    }
    int sum{};
    for (int n : samples) {
        sum += n;
    }
    std::cout << samples.size() << ' ' << sum << '\n';
}
// Output: 3 12
```

- **Level 1 · Core:** Save `const int* before = samples.data();` after `reserve` and print `reallocated=` (`samples.data() != before`) after the loop.
- **Level 2 · Edge-Case Armor:** Write `int safe_get(const std::vector<int>& v, std::size_t i, int fallback)` using `v.at(i)` inside `try/catch (const std::out_of_range&)` and test index `10`.
- **Level 3 · Senior Engineer Upgrade:** Use C++20 `std::erase_if` to remove samples `< 4` and print updated `size()`, `capacity()`, and `sum`.

**Repair exercise**

Plan space for `input` without creating live elements before the loop so `samples.size()` prints `3` instead of `6`.

```cpp
#include <array>
#include <iostream>
#include <vector>

int main() {
    std::array<int, 3> input{2, 4, 6};
    std::vector<int> samples;
    samples.resize(input.size());
    for (int n : input) {
        samples.push_back(n);
    }
    int sum{};
    for (int n : samples) {
        sum += n;
    }
    std::cout << samples.size() << ' ' << sum << '\n';
}
```

**Target stdout**

```text
3 12
```

**Verify the repair**

```sh
g++ -std=c++20 -pthread -O1 -Wall -Wextra -Wpedantic lab.cpp -o lab
./lab
```

**Solution and reasoning**

Replace `samples.resize` with `samples.reserve`. `resize(3)` creates three live zeros `[0, 0, 0]` before appending `[2, 4, 6]` (size `6`), whereas `reserve(3)` allocates capacity only while keeping `size() == 0`.
"""
    return {
        "id": "cpp-06-vector-array-memory",
        "order": 66,
        "language": "cpp",
        "module": 6,
        "phase": 1,
        "phase_title": "Phase 1 · References, RAII & Core STL",
        "day": 1,
        "sprint_minutes": 45,
        "title": "Contiguous storage, vector growth and fixed arrays",
        "summary": "Understand contiguous cache-friendly storage, stack std::array vs heap std::vector, size vs capacity, reserve vs resize, and iterator invalidation.",
        "body_md": body,
        "builtins": [
            {"name": "std::array<T, N>", "signature": "std::array<int, 4> a{};", "summary": "Fixed-extent contiguous array stored inline with zero heap allocation."},
            {"name": "std::vector<T>", "signature": "std::vector<int> v{1, 2};", "summary": "Resizable contiguous sequence owning a heap buffer via {data, size, capacity}."},
            {"name": "v.size()", "signature": "std::size_t n = v.size();", "summary": "Return the exact count of live constructed elements (`begin()` to `end()`)."},
            {"name": "v.capacity()", "signature": "std::size_t c = v.capacity();", "summary": "Return total allocated slots available before the next reallocation."},
            {"name": "v.reserve(n)", "signature": "v.reserve(n);", "summary": "Ensure capacity >= n without constructing live elements or changing size()."},
            {"name": "v.resize(n)", "signature": "v.resize(n, val);", "summary": "Change live size() by constructing new elements or destroying tail elements."},
            {"name": "v.push_back(x)", "signature": "v.push_back(x);", "summary": "Append a new element in amortized O(1); reallocates when size == capacity."},
            {"name": "v.at(i) & std::erase_if", "signature": "v.at(i); std::erase_if(v, pred);", "summary": "Bounds-checked indexing throwing std::out_of_range, and C++20 O(N) removal."},
        ],
        "starter": starter,
        "syntax_drill": {
            "prompt": "Plan space for the input without adding any elements before the loop.",
            "broken_code": broken,
            "expected_stdout": "3 12\n",
        },
        "quiz": [
            {
                "id": "cpp-m06-q1",
                "kind": "predict",
                "question": "After `v.reserve(10)` on an empty `std::vector<int>`, what does `v.size()` return?",
                "options": ["10", "1", "0", "Unspecified"],
                "answer": 2,
                "explanation": "`reserve(10)` changes storage capacity only and constructs zero elements, so `size()` stays `0`.",
            },
            {
                "id": "cpp-m06-q2",
                "kind": "bug",
                "question": "Which handle remains usable for an unchanged prefix element after a `std::vector` reallocates?",
                "options": ["Old iterator", "Old `int&` reference", "Old `v.data()` pointer", "Saved numeric index (`std::size_t`)"],
                "answer": 3,
                "explanation": "Reallocation frees the old buffer and invalidates pointers, references, and iterators; a saved index can be applied to the new storage.",
            },
            {
                "id": "cpp-m06-q3",
                "kind": "concept",
                "question": "Where does `std::array<int, 4>` store its elements?",
                "options": ["Directly inline inside the array object", "Always in a separate heap allocation", "In a linked list", "In a hash table"],
                "answer": 0,
                "explanation": "The fixed extent `4` is part of the type, so elements live inline inside the object with zero heap overhead.",
            },
            {
                "id": "cpp-m06-q4",
                "kind": "concept",
                "question": "When calling `push_back()` on a non-empty vector WITH spare capacity (`size < capacity`), which iterator is invalidated?",
                "options": ["The first element (`begin()`)", "The old past-the-end iterator (`end()`)", "Every existing element", "Only the second element"],
                "answer": 1,
                "explanation": "Without reallocation, existing element iterators remain valid, but the old past-the-end `end()` iterator changes.",
            },
            {
                "id": "cpp-m06-q5",
                "kind": "predict",
                "question": "Starting with an empty `std::vector<int> v`, what is `v.size()` after `v.resize(3)` followed by three `v.push_back(n)` calls?",
                "options": ["3", "0", "6", "9"],
                "answer": 2,
                "explanation": "`resize(3)` adds three live `0` elements first, and three `push_back` calls add three more, giving size `6`.",
            },
        ],
    }
