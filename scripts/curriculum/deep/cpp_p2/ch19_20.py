"""Deep C++20 Chapters 19-20: Custom Allocators/PMR & Generic Thread-Safe LRU Capstone."""

from . import make_lesson

# ─────────────────────────────────────────────────────────────────────────────
# CHAPTER 19 · Allocator lifetimes and bounded storage
# ─────────────────────────────────────────────────────────────────────────────

_CH19_STARTER = r"""#include <cstddef>
#include <iostream>
#include <memory_resource>
#include <vector>

int batch(std::pmr::memory_resource* resource) {
    std::pmr::vector<int> values(resource);
    values.reserve(4);
    for (int i = 1; i <= 4; ++i) {
        values.push_back(i);
    }
    int sum = 0;
    for (int n : values) sum += n;
    return sum;
}

int main() {
    alignas(int) std::byte buffer[256];
    std::pmr::monotonic_buffer_resource arena(
        buffer, sizeof(buffer), std::pmr::null_memory_resource());
    int result = batch(&arena);
    arena.release();
    std::cout << result << '\n';
}
"""

_CH19_BROKEN = r"""#include <cstddef>
#include <iostream>
#include <memory_resource>
#include <vector>

int batch(std::pmr::memory_resource* resource) {
    std::pmr::vector<int> values(&resource);
    values.reserve(4);
    for (int i = 1; i <= 4; ++i) {
        values.push_back(i);
    }
    int sum = 0;
    for (int n : values) sum += n;
    return sum;
}

int main() {
    alignas(int) std::byte buffer[256];
    std::pmr::monotonic_buffer_resource arena(
        buffer, sizeof(buffer), std::pmr::null_memory_resource());
    int result = batch(&arena);
    arena.release();
    std::cout << result << '\n';
}
"""

_CH19_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Every time a default `std::vector` grows or a `std::string` exceeds its Small String Optimization buffer, it asks the global OS allocator (`operator new` / `malloc`) for heap memory. Global `new` is wonderful for general apps, yet in low-latency servers, game engines, and embedded systems it has three real costs: **lock contention** across threads, **heap fragmentation** over hours of uptime, and **unpredictable tail latency**.

To tame allocation, C++ separates two concepts that beginners normally think are one:
1. **Allocation:** Obtaining raw, properly **aligned** bytes of storage (`std::byte buffer[256]`). No object lives there yet!
2. **Construction / Destruction:** Starting an object's lifetime inside existing storage (**placement `::new (ptr) T(...)`** or **`std::construct_at`**) and ending its lifetime without freeing the storage (**`std::destroy_at(p)`**).

#### The Everyday Analogy: Buying Land vs. Building a House — and the Tear-Off Scratchpad
- Regular `new Item(8)` buys land AND builds a house every time. Placement `::new (slot) Item(8)` / `std::destroy_at(p)` separates storage from object lifetime.
- **`std::pmr::monotonic_buffer_resource` (Tear-Off Scratchpad):** Backs containers with a stack `std::byte buffer[256]`. Allocation just bumps a cursor (`cursor += bytes` — 1 CPU instruction!); individual deallocations are no-ops; when the request ends, one O(1) `arena.release()` resets the whole scratchpad!
- **Why `std::pmr`?** Classic allocator templates made `vector<int, AllocA>` and `vector<int, AllocB>` incompatible types. `std::pmr::vector<int>` injects a runtime `memory_resource*`, so one function works with arenas, pools, spies, or the global heap!

---

### 2. Under the Hood: Object Layout, CPU Cache & Compiler Internals

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Instead of calling the city every time you need a Lego baseplate, you lay down one 256-byte mat right on your stack desk (`buffer`) and slide a marker (`cursor`) forward 16 bytes when a vector asks for room — and when the vector is completely gone, sliding the marker back to `0` (`arena.release()`) resets the whole mat in one step! Plugging `null_memory_resource()` behind the mat puts up a brick wall so spilling over 256 bytes fails loudly instead of sneaking onto the heap.
>
> - **Building and tearing down a house without buying or selling the land** → **Two-phase lifetime (`::new (slot) Item(8)` & `std::destroy_at(p)`)**: Constructs and destroys inside `alignas(Item) std::byte slot[sizeof(Item)]` without ever calling `delete p`.
> - **Sliding one marker forward on a stack mat, then snapping it to `0`** → **`std::pmr::monotonic_buffer_resource` bump-pointer & `arena.release()`**: Allocates in O(1) (`cursor` `0` → `16`) and resets the entire arena once every container using it has been destroyed.
> - **Brick wall stopping secret heap spills** → **`std::pmr::null_memory_resource()` upstream**: Enforces a strict zero-heap budget by throwing `std::bad_alloc` the instant the 256-byte buffer overflows.

Trace both the **two-phase object lifetime** inside raw storage AND the **bump-pointer arena** in memory:

```text
1) TWO-PHASE LIFETIME IN RAW ALIGNED STORAGE (ZERO HEAP!)
  alignas(Item) std::byte slot[sizeof(Item)];
  [ raw bytes ] -- ::new (slot) Item(8) --> [ live Item{8} ]
  [ raw bytes ] <--- std::destroy_at(p) --- [ live Item{8} ]   (NEVER `delete p`!)

2) std::pmr::monotonic_buffer_resource BUMP-POINTER ARENA
  Stack: alignas(int) std::byte buffer[256];  upstream = null_memory_resource()
  BEFORE:         [ cursor=0                                    end=256 ]
  reserve(4) 16B: [ 1 | 2 | 3 | 4 | cursor=16                   end=256 ]
  ~vec + release: [ cursor=0 (O(1) reset — same stack bytes!)   end=256 ]
```

Passing **`std::pmr::null_memory_resource()`** as the upstream makes your stack buffer a **strict zero-heap budget**: exceeding 256 bytes immediately throws `std::bad_alloc` instead of silently spilling onto the global heap!

#### Line-by-Line Hand-Trace Table (Bounded Stack `batch(&arena)`)

| Step | Line | Cursor | Active Objects | Why |
|---|---|---|---|---|
| 1 | `alignas(int) std::byte buffer[256];` | — | `buffer` | Declared **first** so it outlives `arena` and all containers. |
| 2 | `monotonic_buffer_resource arena(buffer, 256, null_memory_resource());` | `0` | `buffer`, `arena` | Zero-heap budget; throws `bad_alloc` on overflow. |
| 3 | `pmr::vector<int> values(resource); values.reserve(4);` | `16` | `values` (cap 4) | One 16B bump; avoids stranding growth buffers. |
| 4 | 4 × `push_back` → sum → `batch` returns `10` | `16` | `values` destroyed! | `values` dies *before* `arena.release()`. |
| 5 | `arena.release();` | `0` | `buffer`, `arena` | Instant O(1) reset ready for next batch. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Placement `::new` + `std::destroy_at` on Aligned Stack Bytes
Observe `alignas(Item)` on `std::byte slot[sizeof(Item)]`: size alone is NOT enough because an unaligned address triggers Undefined Behavior on strict-alignment hardware. And we end the object's lifetime via `std::destroy_at(p)` — never `delete p`!

```cpp
#include <cstddef>
#include <iostream>
#include <memory>
#include <new>

struct Item {
    int value;
    explicit Item(int v) : value(v) {}
    ~Item() { std::cout << "destroyed Item(" << value << ")\n"; }
};

int main() {
    alignas(Item) std::byte slot[sizeof(Item)];
    Item* p = ::new (static_cast<void*>(slot)) Item(8);  // Construct in existing storage
    int out = p->value;
    std::destroy_at(p);                                  // End lifetime; storage remains ours!
    std::cout << "read=" << out << '\n';
}
```

#### Walkthrough 2 (Subtle Twist): Enforcing a Zero-Heap Budget with `null_memory_resource()`
Watch what happens when a `std::pmr::vector<int>` backed by a 32-byte buffer + `null_memory_resource()` fits 4 ints cleanly (16 bytes), and then immediately throws `std::bad_alloc` the instant you ask for 100 ints!

```cpp
#include <cstddef>
#include <iostream>
#include <memory_resource>
#include <new>
#include <vector>

int main() {
    alignas(int) std::byte tiny[32];
    std::pmr::monotonic_buffer_resource arena(
        tiny, sizeof(tiny), std::pmr::null_memory_resource());

    try {
        std::pmr::vector<int> v(&arena);
        v.reserve(4);              // 16 bytes -> fits inside 32-byte stack buffer!
        v.push_back(99);
        std::cout << "fit=" << v[0] << ' ';
        v.reserve(100);            // 400 bytes -> hits null_memory_resource -> throws!
    } catch (const std::bad_alloc&) {
        std::cout << "budget_exceeded\n";
    }
    arena.release();
}
```

#### Walkthrough 3 (Production): Custom Instrumented `memory_resource` + Allocator Propagation
Subclass `std::pmr::memory_resource` to count exact bytes allocated — and notice how `std::pmr::vector<std::pmr::string>` automatically propagates the resource down into every long string element!

```cpp
#include <cstddef>
#include <iostream>
#include <memory_resource>
#include <string>
#include <vector>

struct CountingResource final : std::pmr::memory_resource {
    std::pmr::memory_resource* up_;
    std::size_t allocs = 0, bytes = 0;
    explicit CountingResource(std::pmr::memory_resource* u) : up_(u) {}
    void* do_allocate(std::size_t b, std::size_t a) override { ++allocs; bytes += b; return up_->allocate(b, a); }
    void do_deallocate(void* p, std::size_t b, std::size_t a) override { up_->deallocate(p, b, a); }
    bool do_is_equal(const std::pmr::memory_resource& o) const noexcept override { return this == &o; }
};

int main() {
    alignas(std::max_align_t) std::byte buf[512];
    std::pmr::monotonic_buffer_resource arena(buf, sizeof(buf), std::pmr::null_memory_resource());
    CountingResource counter(&arena);
    {
        std::pmr::vector<std::pmr::string> tags(&counter);
        tags.reserve(2);
        tags.emplace_back("this-string-exceeds-sso-and-uses-the-stack-arena!");
        tags.emplace_back("another-long-string-living-right-in-stack-memory!");
        std::cout << "items=" << tags.size() << ' ';
    }
    std::cout << "allocs=" << counter.allocs << " bytes=" << counter.bytes << '\n';
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| `std::pmr` Resource | Individual Free Reuse? | Thread-Safe? | Speed | Best Use Case |
|---|---|---|---|---|
| `monotonic_buffer_resource` | No (batch `release()` only) | No | **Fastest** (bump ptr) | Per-request / per-frame scratchpads |
| `unsynchronized_pool_resource` | **Yes** (size-class pools) | No | Very fast | Single-threaded long-lived churn |
| `synchronized_pool_resource` | **Yes** (size-class pools) | **Yes** | Fast (per-pool locks) | Multi-threaded dynamic pools |
| `null_memory_resource()` | N/A (always throws) | Yes | Instant | Strict zero-heap upstream guard |
| `new_delete_resource()` | Yes (global heap) | Yes | Baseline | Default upstream fallback |

> **Famous Trap + Official Fix — Releasing an Arena While a Container Still Lives (Even After `.clear()`!)**
>
> **Trap:** Calling `v.clear()` destroys `v`'s elements, **NOT its capacity buffer!** So if you call `arena.release()` while `v` is still alive, `v` holds a dangling pointer to recycled arena memory — and when `v` later allocates or dies, BOOM: Undefined Behavior!
> ```text
> // BUG: `v` still points into `arena` after v.clear()!
> std::pmr::monotonic_buffer_resource arena(buf, sizeof(buf));
> std::pmr::vector<int> v(&arena);
> v.push_back(1);
> v.clear();
> arena.release();     // INVALIDATES v's internal capacity pointer!
> v.push_back(2);      // USE-AFTER-FREE!
> ```
> **Official Fix:** Destroy EVERY container using an arena **before** calling `arena.release()` (for example, place the container inside a helper function or `{ ... }` block), and always declare `buffer` → `arena` → `container` in strict lifetime order so reverse destruction cleans up safely!

> **Famous Trap + Official Fix — Putting `std::string` Instead of `std::pmr::string` Inside `std::pmr::vector`**
>
> **Trap:** A `std::pmr::vector<std::string>` allocates the outer array from your arena, while every long `std::string` inside it **silently allocates on the global heap** because plain `std::string` is not PMR-allocator-aware!
>
> **Official Fix:** Use `std::pmr::vector<std::pmr::string>` (or `std::pmr::unordered_map<std::pmr::string, ...>`) so scoped allocator propagation automatically passes your `memory_resource*` all the way down.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Put a tripwire spy (`HeapSpy`) on the global heap door, use allocator-aware `pmr::string`s inside a pre-reserved `pmr::vector` so even long words stay on your 1 KB stack scratchpad, and make sure the vector is completely destroyed when `process_request` returns before wiping the scratchpad clean!
>
> - **Simple Rule** → **Engineering Invariant**: Reserve `std::pmr::vector<std::pmr::string>` up front so scoped allocator propagation keeps all tokens inside `buf[1024]` (`spy.heap_allocs == 0`), and guarantee `kept` dies at function exit strictly before `arena.release()`.
> - **What Breaks First** → **Real Failure Mode**: Calling `arena.release()` while a container is still alive (even after `.clear()`) leaves a dangling capacity pointer (use-after-free), and storing plain `std::string` inside `std::pmr::vector` silently leaks long strings to the global heap.

**Systems Design Problem:** Build a **Zero-Heap Request Tokenizer** that splits a line into tokens, filters out tokens shorter than `min_len`, and returns the total character count — **proving** with a counting upstream spy that **0 global heap allocations** occurred!

1. **Contract:** Split `line` into tokens ≥ `min_len`, sum their lengths using `scratch`, with **0 global heap allocations** escaping upstream; all `pmr` containers die before `arena.release()`.
2. **Edge-Case Interrogation:** Unreserved `pmr::vector` strands abandoned growth blocks inside monotonic arenas → `.reserve(8)` up front! Long tokens (> SSO) → use `std::pmr::string` so scoped allocator propagation keeps them in the stack buffer!
3. **Plan & Hand-Trace:** Wrap `new_delete_resource()` in `HeapSpy`, back `monotonic_buffer_resource` with a 1 KB stack buffer, and reset between requests via `arena.release()`.

| Step | Request | Arena Bytes | `heap_allocs` | Sum | Why |
|---|---|---|---|---|---|
| 1 | `"alpha to phantom-forge"` (min 3) | ~160B (stack) | **`0`** | `18` | `"to"` skipped; long tokens stay in arena. |
| 2 | `arena.release()` | `0` | **`0`** | — | Vector destroyed on function return first! |
| 3 | `"cpp20 pmr arena"` (min 4) | ~120B (reused) | **`0`** | `10` | Zero heap hits across consecutive requests. |

4. **Annotated Clean Runnable C++20 Code**

```cpp
#include <cstddef>
#include <iostream>
#include <memory_resource>
#include <string>
#include <string_view>
#include <vector>

struct HeapSpy final : std::pmr::memory_resource {
    std::size_t heap_allocs = 0;
    void* do_allocate(std::size_t b, std::size_t a) override {
        ++heap_allocs; return std::pmr::new_delete_resource()->allocate(b, a);
    }
    void do_deallocate(void* p, std::size_t b, std::size_t a) override {
        std::pmr::new_delete_resource()->deallocate(p, b, a);
    }
    bool do_is_equal(const std::pmr::memory_resource& o) const noexcept override { return this == &o; }
};

std::size_t process_request(std::string_view line, std::size_t min_len,
                            std::pmr::memory_resource* scratch) {
    std::pmr::vector<std::pmr::string> kept(scratch);
    kept.reserve(8);
    for (std::size_t i = 0; i < line.size();) {
        while (i < line.size() && line[i] == ' ') ++i;
        std::size_t s = i;
        while (i < line.size() && line[i] != ' ') ++i;
        if (i - s >= min_len) kept.emplace_back(line.substr(s, i - s));
    }
    std::size_t total = 0;
    for (const auto& t : kept) total += t.size();
    return total;   // `kept` destroyed cleanly BEFORE caller calls arena.release()!
}

int main() {
    HeapSpy spy;
    alignas(std::max_align_t) std::byte buf[1024];
    std::pmr::monotonic_buffer_resource arena(buf, sizeof(buf), &spy);
    auto r1 = process_request("alpha to phantom-forge", 3, &arena);
    arena.release();
    auto r2 = process_request("cpp20 pmr arena", 4, &arena);
    arena.release();
    std::cout << "r1=" << r1 << " r2=" << r2 << " heap_allocs=" << spy.heap_allocs << '\n';
}
```

5. **Scientific Debugging Habit**
   Never *assume* a hot path avoids the heap — wire a `HeapSpy` (or `null_memory_resource()`) as your arena's upstream in automated tests and assert `heap_allocs == 0`! If any future commit adds a rogue allocation, your test suite flags it immediately.

---

### 6. Build-It-Yourself Mini-Project Lab

#### Starter Blueprint (Matches the Split Editor)
Run this starter and see how `batch` completes cleanly inside a 256-byte stack buffer with `null_memory_resource()` preventing any heap fallback.

```cpp
#include <cstddef>
#include <iostream>
#include <memory_resource>
#include <vector>

int batch(std::pmr::memory_resource* resource) {
    std::pmr::vector<int> values(resource);
    values.reserve(4);
    for (int i = 1; i <= 4; ++i) {
        values.push_back(i);
    }
    int sum = 0;
    for (int n : values) sum += n;
    return sum;
}

int main() {
    alignas(int) std::byte buffer[256];
    std::pmr::monotonic_buffer_resource arena(
        buffer, sizeof(buffer), std::pmr::null_memory_resource());
    int result = batch(&arena);
    arena.release();
    std::cout << result << '\n';
}
```

- **Level 1 · Core:** Call `batch(&arena)` three times in a loop with `arena.release()` between iterations, confirming it returns `10` each time without ever exhausting the 256-byte buffer.
- **Level 2 · Edge-Case Armor:** Shrink `buffer` to 16 bytes, wrap `batch(&arena)` in `try / catch (const std::bad_alloc&)`, and verify that trying to reserve 8 `int`s fails deterministically instead of silently spilling to the heap.
- **Level 3 · Senior Engineer Upgrade:** Build a tiny fixed-capacity `ObjectPool<T, N>` using `alignas(T) std::byte storage_[N][sizeof(T)]`, a free-index stack, `std::construct_at`, and `std::destroy_at` — ensuring if `T`'s constructor throws, the popped slot index is restored!

**Repair exercise**

The broken code passes `&resource` (a `memory_resource**` — pointer to pointer!) instead of `resource` (`memory_resource*`) to `std::pmr::vector`. Remove the extra `&` so it compiles and prints `10`.

```cpp
// Broken version: `&resource` adds an unwanted extra level of pointer indirection!
std::pmr::vector<int> values(&resource);
```
"""

# ─────────────────────────────────────────────────────────────────────────────
# CHAPTER 20 · Build a generic thread-safe LRU cache
# ─────────────────────────────────────────────────────────────────────────────

_CH20_STARTER = r"""#include <cstddef>
#include <iostream>
#include <list>
#include <mutex>
#include <optional>
#include <unordered_map>
#include <utility>

template <class K, class V>
class Lru {
    using List = std::list<std::pair<K, V>>;
    List items;
    std::unordered_map<K, typename List::iterator> index;
    std::mutex mutex;
    std::size_t limit;
public:
    explicit Lru(std::size_t n) : limit(n) {}

    std::optional<V> get(const K& key) {
        std::scoped_lock lock(mutex);
        auto hit = index.find(key);
        if (hit == index.end()) return std::nullopt;
        items.splice(items.begin(), items, hit->second);
        return items.front().second;
    }

    void put(K key, V value) {
        std::scoped_lock lock(mutex);
        if (!limit) return;
        auto hit = index.find(key);
        if (hit != index.end()) {
            hit->second->second = std::move(value);
            items.splice(items.begin(), items, hit->second);
            return;
        }
        items.emplace_front(std::move(key), std::move(value));
        try {
            index.emplace(items.front().first, items.begin());
        } catch (...) {
            items.pop_front();
            throw;
        }
        if (items.size() > limit) {
            index.erase(items.back().first);
            items.pop_back();
        }
    }
};

int main() {
    Lru<int, int> cache(2);
    cache.put(1, 10);
    cache.put(2, 20);
    auto first = cache.get(1);
    cache.put(3, 30);
    std::cout << first.value_or(-1) << ' '
              << cache.get(2).has_value() << ' '
              << cache.get(3).value_or(-1) << '\n';
}
"""

_CH20_BROKEN = r"""#include <cstddef>
#include <iostream>
#include <list>
#include <mutex>
#include <optional>
#include <unordered_map>
#include <utility>

template <class K, class V>
class Lru {
    using List = std::list<std::pair<K, V>>;
    List items;
    std::unordered_map<K, typename List::iterator> index;
    std::mutex mutex;
    std::size_t limit;
public:
    explicit Lru(std::size_t n) : limit(n) {}

    std::optional<V> get(const K& key) {
        std::scoped_lock lock(mutex);
        auto hit = index.find(key);
        if (hit == index.end()) return std::nullopt;
        items.splice(items.begin(), items, hit->second);
        return items.front().second;
    }

    void put(K key, V value) {
        std::scoped_lock lock(mutex);
        if (!limit) return;
        auto hit = index.find(key);
        if (hit != index.end()) {
            hit->second->second = std::move(value);
            items.splice(items.begin(), items, hit->second);
            return;
        }
        items.emplace_front(std::move(key), std::move(value));
        try {
            index.emplace(items.front().first, items.begin());
        } catch (...) {
            items.pop_front();
            throw;
        }
        if (items.size() >= limit) {
            index.erase(items.back().first);
            items.pop_back();
        }
    }
};

int main() {
    Lru<int, int> cache(2);
    cache.put(1, 10);
    cache.put(2, 20);
    auto first = cache.get(1);
    cache.put(3, 30);
    std::cout << first.value_or(-1) << ' '
              << cache.get(2).has_value() << ' '
              << cache.get(3).value_or(-1) << '\n';
}
"""

_CH20_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Welcome to your C++20 Capstone! Everything from Chapters 11–19 now locks into one production system: a generic, exception-safe, thread-safe **$O(1)$ LRU (Least Recently Used) Cache** — the exact structure inside databases, web servers, OS page caches, and LLM KV-cache managers.

No single STL container solves LRU in $O(1)$: `std::unordered_map` finds keys in expected $O(1)$ but cannot track recency, while `std::list` tracks recency and moves any node to the front in $O(1)$ via `splice()` but searches in $O(N)$.

#### The Everyday Analogy: The VIP Coat Check (Hash Directory + Recency Rail)
Pair BOTH into one coupled invariant:
1. **Recency Rail (`std::list<std::pair<K, V>> items`):** Hottest (MRU) item at `front()`; dustiest (LRU) victim at `back()`.
2. **Ticket Directory (`std::unordered_map<K, List::iterator> index`):** Maps each key straight to its node iterator on the rail!

Why store **`List::iterator`** inside the map (never map iterators inside the list)? Because **`unordered_map` rehashing invalidates map iterators**, whereas **`std::list` iterators NEVER invalidate** on `emplace_front`, `pop_back`, or same-list `splice` (which rewires 4 pointers in $O(1)$ with zero allocations!). Combined with templates (Ch 13), `std::move` (Ch 12), `std::optional<V>` by-value snapshots (Ch 14), and `std::mutex`/`std::scoped_lock` (Ch 15), every piece has a clear reason to exist.

---

### 2. Under the Hood: Object Layout, CPU Cache & Compiler Internals

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Think of a coat check with two tools working in lockstep: a conveyor rail (`items`) keeping the most recently touched coat at the front and the dustiest coat at the back, and a ticket directory (`index`) pointing straight at each coat's hanger! Moving a touched coat to the front (`splice`) just unhooks and rehooks its hanger in place so its ticket stays valid, and when the rail overflows you MUST cross the old coat off the ticket book BEFORE throwing its hanger away!
>
> - **Ticket book pointing straight at stable hangers** → **`std::unordered_map<K, List::iterator> index` + `std::list` `items`**: Storing `List::iterator` in the map stays valid across `emplace_front`, `pop_back`, and `splice` (whereas map iterators would break on rehash).
> - **Moving a coat to the front without making a new hanger** → **`items.splice(items.begin(), items, iter_A)`**: Rewires pointers in O(1) with zero allocations, promoting key `1` to MRU and making key `2` the LRU victim without updating `index`.
> - **Crossing off the ticket BEFORE trashing the coat** → **Eviction order (`index.erase(items.back().first)` then `items.pop_back()`)**: Prevents reading a freed tail key (use-after-free) when `items.size() > limit`.

Trace our two-slot `Lru<int, int> cache(2)` BEFORE and AFTER a hit (`get(1)`) and an eviction (`put(3, 30)`):

```text
STATE 1: put(1,10), put(2,20)  (cap = 2)
  index                 items: FRONT (MRU)           BACK (LRU)
  2 -> iter_B --------► [ (2, 20) ] <==> [ (1, 10) ]
  1 -> iter_A --------------------------►

STATE 2: get(1)  --> items.splice(items.begin(), items, iter_A)  [O(1), 0 allocs!]
  index (UNCHANGED!)    items: [ (1, 10) ] <==> [ (2, 20) ]  <-- 2 is now LRU!

STATE 3: put(3,30)  --> size=3 > 2 --> 1) index.erase(2) FIRST!  2) items.pop_back()!
  index                 items: [ (3, 30) ] <==> [ (1, 10) ]  (key 2 evicted cleanly!)
```

#### Line-by-Line Hand-Trace Table (2-Slot Cache Execution)

| Step | Operation | `items` (Front → Back) | `index` | Result / Invariant |
|---|---|---|---|---|
| 1 | `put(1,10)`, `put(2,20)` | `[(2,20), (1,10)]` | `{1, 2}` | `size = 2 <= 2`, `1` is LRU. |
| 2 | `get(1)` | `[(1,10), (2,20)]` | `{1, 2}` | Returns `optional{10}`; `1` → MRU, `2` → LRU! |
| 3 | `put(3,30)` | `[(3,30), (1,10)]` | `{1, 3}` | `index.erase(2)` BEFORE `pop_back()`. |
| 4 | `get(2)` | `[(3,30), (1,10)]` | `{1, 3}` | Miss → `std::nullopt`; state untouched. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Proving `std::list::splice` Iterator Stability & Non-Inserting `find`
Before assembling the full cache, prove its two mechanical primitives:
1. `keys.splice(keys.begin(), keys, it)` moves node `*it` to the front in $O(1)$ while keeping `it` pointing to the exact same element!
2. `index.find(key)` checks membership **without** inserting a default entry (unlike `index[key]`, which silently mutates the map!).

```cpp
#include <iostream>
#include <list>
#include <unordered_map>

int main() {
    std::list<int> keys{2, 1};
    auto it = std::next(keys.begin());        // Points to node holding 1
    keys.splice(keys.begin(), keys, it);      // O(1) relink; `it` stays valid!

    std::unordered_map<int, int> index;
    bool missed = (index.find(7) == index.end());

    std::cout << "front=" << keys.front() << " *it=" << *it
              << " missed=" << missed << " map_size=" << index.size() << '\n';
}
```

#### Walkthrough 2 (Subtle Twist): Exception-Safe Rollback on `put()`
If `items.emplace_front(...)` succeeds and `index.emplace(...)` throws, catching `...` and popping the front node restores the coupled 1-to-1 invariant (strong exception guarantee) — and we only evict the tail *after* `index.emplace` succeeds!

```cpp
#include <iostream>
#include <list>
#include <stdexcept>
#include <unordered_map>
#include <utility>

struct FlakyKey {
    int id;
    inline static bool fail = false;
    explicit FlakyKey(int x) : id(x) {}
    FlakyKey(const FlakyKey& o) : id(o.id) { if (fail) throw std::runtime_error("alloc fail"); }
    FlakyKey(FlakyKey&&) noexcept = default;
    bool operator==(const FlakyKey&) const = default;
};
struct FlakyHash { std::size_t operator()(const FlakyKey& k) const noexcept { return k.id; } };

int main() {
    std::list<std::pair<FlakyKey, int>> items;
    std::unordered_map<FlakyKey, decltype(items)::iterator, FlakyHash> idx;
    FlakyKey::fail = true;
    try {
        items.emplace_front(FlakyKey{1}, 100);
        try { idx.emplace(items.front().first, items.begin()); }
        catch (...) { items.pop_front(); throw; }
    } catch (const std::runtime_error& e) {
        std::cout << e.what() << " | balanced=" << (items.size() == idx.size()) << '\n';
    }
}
```

#### Walkthrough 3 (Production): Thread-Safe Concurrent Stress Test with `std::jthread`
Watch two `std::jthread` workers hit one mutex-protected cache concurrently (remember: declare the cache BEFORE the `jthread`s so every worker joins before `~LruCache()` destroys the mutex!):

```cpp
#include <cstddef>
#include <iostream>
#include <list>
#include <mutex>
#include <optional>
#include <thread>
#include <unordered_map>
#include <utility>

template <class K, class V>
struct ConcurrentLru {
    using List = std::list<std::pair<K, V>>;
    List items;
    std::unordered_map<K, typename List::iterator> idx;
    mutable std::mutex m;
    std::size_t cap, hits = 0, misses = 0;
    explicit ConcurrentLru(std::size_t c) : cap(c) { idx.reserve(c); }
    std::optional<V> get(const K& k) {
        std::scoped_lock lk(m);
        auto it = idx.find(k);
        if (it == idx.end()) { ++misses; return std::nullopt; }
        ++hits; items.splice(items.begin(), items, it->second);
        return items.front().second;
    }
    void put(K k, V v) {
        std::scoped_lock lk(m);
        if (!cap) return;
        if (auto it = idx.find(k); it != idx.end()) {
            it->second->second = std::move(v); items.splice(items.begin(), items, it->second); return;
        }
        items.emplace_front(std::move(k), std::move(v));
        try { idx.emplace(items.front().first, items.begin()); }
        catch (...) { items.pop_front(); throw; }
        if (items.size() > cap) { idx.erase(items.back().first); items.pop_back(); }
    }
};

int main() {
    ConcurrentLru<int, int> c(4);
    {
        std::jthread t1([&] { for (int i = 0; i < 40; ++i) { c.put(i % 6, i); (void)c.get(i % 6); } });
        std::jthread t2([&] { for (int i = 0; i < 40; ++i) { c.put((i + 3) % 6, i); (void)c.get((i + 2) % 6); } });
    }
    std::cout << "size<=4? " << (c.items.size() <= 4) << " ops=" << (c.hits + c.misses) << '\n';
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Design Question | Naive Choice | Principal Engineer Choice | Why |
|---|---|---|---|
| Lock for `get()` | `shared_lock` (`shared_mutex`) | Exclusive `scoped_lock` (`mutex`) | `get()` mutates the list via `splice()` — shared lock = data race! |
| `get()` return | `const V*` / `const V&` | `std::optional<V>` by value | Returned reference dangles if another thread evicts after unlock! |
| Eviction order | `pop_back()` then `erase()` | `index.erase(back)` then `pop_back()` | Popping first causes use-after-free on the tail key! |
| Miss lookup | `index[key]` | `index.find(key)` | `operator[]` silently inserts a default entry on miss! |
| Hash cost | "Always O(1)" | Expected $O(1)$, worst $O(n)$ | Collisions can degrade one bucket to linear time. |

> **Famous Trap + Official Fix — Popping the Tail Before Erasing from the Index (or Using `>=`)**
>
> **Trap:** Reversing eviction destroys the tail key before `index.erase` reads it (use-after-free!), and writing `if (items.size() >= limit)` evicts a full cache one item too early!
> ```text
> // CATASTROPHIC BUG: use-after-free on dead_key!
> const K& dead_key = items.back().first;
> items.pop_back();          // Destroys node + dead_key!
> index.erase(dead_key);     // READS FREED MEMORY!
> ```
> **Official Fix:** Guard `if (!limit) return;`, update existing keys early without evicting, evict strictly on `items.size() > limit`, and ALWAYS call `index.erase(items.back().first);` **before** `items.pop_back();`!

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Only one clerk enters the coat room at a time (`scoped_lock`) — even for `get()`, because sliding a coat to the front rearranges the rail! Every coat on the rail must match one ticket in the book (`I1–I3`), capacity `0` stores nothing, updating an existing coat never evicts a neighbor, and if writing the ticket fails, the clerk immediately pulls the new coat back off the rail.
>
> - **Simple Rule** → **Engineering Invariant**: Under an exclusive `std::scoped_lock`, preserve `items_.size() == index_.size() <= limit_` and exact iterator bijection (`index_.at(it->first) == it`), roll back `items_.pop_front()` on `index_.emplace` exceptions, and return `std::optional<V>` by value.
> - **What Breaks First** → **Real Failure Mode**: Using a `shared_lock` in `get()` causes a data race during `splice()`, returning `const V&` dangles if another thread evicts after unlock, and checking `>= limit` instead of `> limit` evicts a live entry one slot too early.

**Systems Problem:** Prove all **four coupled invariants** of `Lru<K, V>` across adversarial edge cases: `capacity == 0`, `capacity == 1`, overwriting an existing key when full, misses, and worker lifetime.

1. **Contract (4 Invariants at Every Public Boundary):**
   - **I1:** `items_.size() == index_.size()`; **I2:** `items_.size() <= limit_`; **I3:** every node `it` in `items_` satisfies `index_.at(it->first) == it`; **I4:** front = MRU, back = LRU, misses mutate nothing.
2. **Edge-Case Interrogation:** `limit == 0` → `put()` is a no-op; `limit == 1` → overwrite updates in place without evicting; updating existing key at full capacity → `splice` + early return (zero eviction!); shutdown → join all `std::jthread`s BEFORE destroying the cache!
3. **Plan & Hand-Trace:** Add an `invariants_ok()` checker verifying **I1–I3** after adversarial updates.

| Step | Scenario (`limit`) | Operation | Expected List | Invariant Proof |
|---|---|---|---|---|
| 1 | `0` | `put("a", 1)`, `get("a")` | `[]`, `nullopt` | `0 == 0 <= 0` |
| 2 | `2` | `put("a",10)`, `put("b",20)`, `put("a",11)` | `[("a",11), ("b",20)]` | Full update keeps `"b"`! |
| 3 | `2` | `put("c",30)` | `[("c",30), ("a",11)]` | Evicts `"b"`; `size == 2`. |

4. **Annotated Clean Runnable C++20 Code (Invariant Audit Harness)**

```cpp
#include <cassert>
#include <cstddef>
#include <iostream>
#include <list>
#include <mutex>
#include <optional>
#include <string>
#include <unordered_map>
#include <utility>

template <class K, class V>
class AuditedLru {
    using List = std::list<std::pair<K, V>>;
    List items_;
    std::unordered_map<K, typename List::iterator> index_;
    mutable std::mutex m_;
    std::size_t limit_;
public:
    explicit AuditedLru(std::size_t n) : limit_(n) {}
    std::optional<V> get(const K& k) {
        std::scoped_lock lock(m_);
        auto it = index_.find(k);
        if (it == index_.end()) return std::nullopt;
        items_.splice(items_.begin(), items_, it->second);
        return items_.front().second;
    }
    void put(K k, V v) {
        std::scoped_lock lock(m_);
        if (!limit_) return;
        if (auto it = index_.find(k); it != index_.end()) {
            it->second->second = std::move(v);
            items_.splice(items_.begin(), items_, it->second);
            return;
        }
        items_.emplace_front(std::move(k), std::move(v));
        try { index_.emplace(items_.front().first, items_.begin()); }
        catch (...) { items_.pop_front(); throw; }
        if (items_.size() > limit_) { index_.erase(items_.back().first); items_.pop_back(); }
    }
    bool invariants_ok() const {
        std::scoped_lock lock(m_);
        if (items_.size() != index_.size() || items_.size() > limit_) return false;
        for (auto it = items_.begin(); it != items_.end(); ++it)
            if (auto m = index_.find(it->first); m == index_.end() || m->second != it) return false;
        return true;
    }
};

int main() {
    AuditedLru<std::string, int> zero(0);
    zero.put("a", 1);
    assert(zero.invariants_ok() && !zero.get("a").has_value());

    AuditedLru<std::string, int> c(2);
    c.put("a", 10); c.put("b", 20); c.put("a", 11); c.put("c", 30);
    assert(c.invariants_ok());
    std::cout << "a=" << c.get("a").value_or(-1) << " b=" << c.get("b").has_value()
              << " c=" << c.get("c").value_or(-1) << " ok=" << c.invariants_ok() << '\n';
}
```

5. **Scientific Debugging Habit:** Write an `invariants_ok()` auditor on Day 1 for every multi-container structure and run your stress harness under **both** `-fsanitize=address` and `-fsanitize=thread`.

---

### 6. Build-It-Yourself Mini-Project Lab

#### Starter Blueprint (Matches the Split Editor)

```cpp
#include <cstddef>
#include <iostream>
#include <list>
#include <mutex>
#include <optional>
#include <unordered_map>
#include <utility>

template <class K, class V>
class Lru {
    using List = std::list<std::pair<K, V>>;
    List items;
    std::unordered_map<K, typename List::iterator> index;
    std::mutex mutex;
    std::size_t limit;
public:
    explicit Lru(std::size_t n) : limit(n) {}
    std::optional<V> get(const K& key) {
        std::scoped_lock lock(mutex);
        auto hit = index.find(key);
        if (hit == index.end()) return std::nullopt;
        items.splice(items.begin(), items, hit->second);
        return items.front().second;
    }
    void put(K key, V value) {
        std::scoped_lock lock(mutex);
        if (!limit) return;
        if (auto hit = index.find(key); hit != index.end()) {
            hit->second->second = std::move(value);
            items.splice(items.begin(), items, hit->second);
            return;
        }
        items.emplace_front(std::move(key), std::move(value));
        try { index.emplace(items.front().first, items.begin()); }
        catch (...) { items.pop_front(); throw; }
        if (items.size() > limit) { index.erase(items.back().first); items.pop_back(); }
    }
};

int main() {
    Lru<int, int> cache(2);
    cache.put(1, 10); cache.put(2, 20);
    auto first = cache.get(1);
    cache.put(3, 30);
    std::cout << first.value_or(-1) << ' ' << cache.get(2).has_value()
              << ' ' << cache.get(3).value_or(-1) << '\n';
}
```

- **Level 1 · Core:** Add `bool erase(const K& key)`, `std::size_t size() const`, and `void clear()` to `Lru<K, V>` (make `mutex` `mutable` so `size()` can lock inside a `const` method!).
- **Level 2 · Edge-Case Armor:** Add a C++20 `requires` constraint on `Lru<K, V>` requiring `std::copy_constructible<K> && std::equality_comparable<K>` and write unit tests covering `limit == 0`, `limit == 1`, and updating an existing key at full capacity.
- **Level 3 · Senior Engineer Upgrade:** Eliminate the single global lock bottleneck by building a **Sharded LRU (`ShardedLru<K, V, 8>`)** that hashes keys into 8 independent `alignas(64)` `Lru` shards — combining Ch 16 cache-line padding with Ch 20 concurrency!

**Repair exercise**

The broken `put` evicts whenever `items.size() >= limit`, discarding key `1` prematurely as soon as the 2-slot cache reaches size 2! Change `>=` to `>` so both slots stay occupied until capacity is exceeded, printing `10 0 30`.

```cpp
// Broken version: evicts at size == limit instead of size > limit!
if (items.size() >= limit) {
    index.erase(items.back().first);
    items.pop_back();
}
```
"""


def lessons() -> list[dict]:
    return [
        make_lesson(
            num=19,
            slug="custom-allocators-pmr",
            phase=4,
            phase_title="Phase 4 · Metaprogramming, Internals & Capstone",
            day=5,
            title="Allocator lifetimes and bounded storage",
            summary="Separate raw aligned storage from object construction, build zero-heap stack arenas with std::pmr::monotonic_buffer_resource, and prevent container/arena lifetime bugs.",
            body_md=_CH19_BODY,
            builtins=[
                {"name": "placement new", "signature": "::new (slot) Item(8)", "summary": "Constructs an object inside caller-supplied aligned storage without heap allocation."},
                {"name": "std::destroy_at", "signature": "std::destroy_at(ptr)", "summary": "Ends an object's lifetime in place without calling delete on its underlying storage."},
                {"name": "std::pmr::memory_resource", "signature": "std::pmr::memory_resource* r", "summary": "Abstract runtime allocator interface enabling interchangeable arenas, pools, and spies."},
                {"name": "std::pmr::monotonic_buffer_resource", "signature": "monotonic_buffer_resource arena(buf, sz, up)", "summary": "Ultra-fast bump-pointer arena freed in O(1) as a batch via release()."},
                {"name": "std::pmr::null_memory_resource", "signature": "std::pmr::null_memory_resource()", "summary": "Upstream resource that throws std::bad_alloc on every call to enforce strict budgets."},
                {"name": "std::pmr::unsynchronized_pool_resource", "signature": "unsynchronized_pool_resource pool(&up)", "summary": "Single-threaded size-classed pool that recycles individual deallocated blocks."},
                {"name": "std::pmr::vector / string", "signature": "std::pmr::vector<std::pmr::string> v(&r)", "summary": "Allocator-aware containers propagating their memory_resource* down to nested elements."},
            ],
            starter=_CH19_STARTER,
            syntax_drill={
                "prompt": "Pass the memory_resource* pointer directly to std::pmr::vector instead of taking its address.",
                "broken_code": _CH19_BROKEN,
                "expected_stdout": "10\n",
            },
            quiz=[
                {
                    "id": "cpp-m19-q1",
                    "kind": "predict",
                    "question": "What does `batch(&arena)` return when summing integers 1 through 4 inside the stack-backed `std::pmr::vector<int>`?",
                    "options": ["4", "10", "256", "0"],
                    "answer": 1,
                    "explanation": "1 + 2 + 3 + 4 = 10, computed and returned before the vector is destroyed and `arena.release()` resets the buffer.",
                },
                {
                    "id": "cpp-m19-q2",
                    "kind": "bug",
                    "question": "Which operation on a `std::pmr::vector` STILL leaves its capacity pointer attached to the arena (making `arena.release()` unsafe)?",
                    "options": ["Destroying the vector at scope exit", "Returning from the function owning the vector", "Calling `v.clear()`", "Destroying the enclosing struct owning `v`"],
                    "answer": 2,
                    "explanation": "`v.clear()` destroys elements but retains allocated capacity; you must destroy the vector itself before calling `arena.release()`.",
                },
                {
                    "id": "cpp-m19-q3",
                    "kind": "concept",
                    "question": "Which standard PMR resource refuses every allocation request by throwing `std::bad_alloc`?",
                    "options": ["`std::pmr::new_delete_resource()`", "`std::pmr::null_memory_resource()`", "`std::pmr::unsynchronized_pool_resource`", "`std::pmr::get_default_resource()`"],
                    "answer": 1,
                    "explanation": "`std::pmr::null_memory_resource()` never allocates; passing it as an arena's upstream guarantees zero silent heap fallback.",
                },
                {
                    "id": "cpp-m19-q4",
                    "kind": "bug",
                    "question": "Why must a `std::byte` array used with placement `::new` carry `alignas(T)`?",
                    "options": ["To double its byte capacity", "To satisfy `T`'s alignment requirement and avoid UB", "To enable `delete` on stack bytes", "To suppress compiler exceptions"],
                    "answer": 1,
                    "explanation": "Matching `sizeof(T)` alone is insufficient — constructing `T` at a misaligned address is Undefined Behavior.",
                },
                {
                    "id": "cpp-m19-q5",
                    "kind": "concept",
                    "question": "When does storage inside a `std::pmr::monotonic_buffer_resource` become reusable again?",
                    "options": ["After every `pop_back()`", "After every `erase()`", "In a batch when `arena.release()` (or arena destruction) runs", "Whenever an element is overwritten"],
                    "answer": 2,
                    "explanation": "A monotonic bump-pointer arena ignores individual deallocations and resets its cursor all at once in O(1) on `release()`.",
                },
            ],
        ),
        make_lesson(
            num=20,
            slug="capstone-lru",
            phase=4,
            phase_title="Phase 4 · Metaprogramming, Internals & Capstone",
            day=5,
            title="Build a generic thread-safe LRU cache",
            summary="Combine std::list, std::unordered_map, std::optional, std::mutex, and strong exception rollback into a proven O(1) generic thread-safe LRU cache.",
            body_md=_CH20_BODY,
            builtins=[
                {"name": "std::list", "signature": "std::list<std::pair<K, V>> items", "summary": "Doubly linked recency rail providing O(1) splice and non-invalidating node iterators."},
                {"name": "std::list::splice", "signature": "items.splice(items.begin(), items, it)", "summary": "Promotes a node to the front in O(1) by rewiring pointers with zero allocations."},
                {"name": "std::unordered_map::find", "signature": "index.find(key)", "summary": "Expected-O(1) hash lookup that never accidentally inserts a missing key."},
                {"name": "std::optional<V>", "signature": "std::optional<V> get(const K&)", "summary": "Returns an independent by-value snapshot on hit or std::nullopt on miss."},
                {"name": "std::scoped_lock", "signature": "std::scoped_lock lock(mutex);", "summary": "Serializes lookup, promotion, and eviction as one atomic critical section."},
                {"name": "index.erase + pop_back", "signature": "index.erase(items.back().first); items.pop_back();", "summary": "Removes the oldest entry from the index BEFORE destroying its list node."},
                {"name": "try / catch rollback", "signature": "catch (...) { items.pop_front(); throw; }", "summary": "Restores the list/index 1-to-1 invariant if hash table insertion throws."},
            ],
            starter=_CH20_STARTER,
            syntax_drill={
                "prompt": "Only evict the LRU tail when items.size() strictly exceeds limit so a full 2-slot cache keeps both items.",
                "broken_code": _CH20_BROKEN,
                "expected_stdout": "10 0 30\n",
            },
            quiz=[
                {
                    "id": "cpp-m20-q1",
                    "kind": "predict",
                    "question": "In a capacity-2 LRU cache after `put(1,10)`, `put(2,20)`, `get(1)`, `put(3,30)`, which key is evicted?",
                    "options": ["Key `1`", "Key `2`", "Key `3`", "None"],
                    "answer": 1,
                    "explanation": "Calling `get(1)` promotes key `1` to the MRU front, leaving key `2` at the LRU tail to be evicted when key `3` arrives.",
                },
                {
                    "id": "cpp-m20-q2",
                    "kind": "bug",
                    "question": "Why MUST `get()` acquire an exclusive `std::mutex` lock instead of a read-only shared lock?",
                    "options": ["Because `get()` always allocates a new node", "Because a cache hit mutates the recency list via `splice()`", "Because `get()` clears the hash map", "Because `std::optional` is not thread-safe"],
                    "answer": 1,
                    "explanation": "Even though `get()` feels like a 'read' logically, promoting the hit node to the front rewrites shared `std::list` pointers — requiring exclusive synchronization.",
                },
                {
                    "id": "cpp-m20-q3",
                    "kind": "concept",
                    "question": "What remains valid after `items.splice(items.begin(), items, it)` moves a node within the same `std::list`?",
                    "options": ["The iterator `it` pointing to that moved node", "The node's original numeric index", "Its original left/right neighbors", "Every iterator in an unrelated `std::vector`"],
                    "answer": 0,
                    "explanation": "Same-list `splice` only relinks pointers; the node stays at the exact same address, so `it` stored in `unordered_map` remains 100% valid!",
                },
                {
                    "id": "cpp-m20-q4",
                    "kind": "bug",
                    "question": "In `put()`, if `items.emplace_front(...)` succeeds and `index.emplace(...)` throws an exception, what must the `catch (...)` block do before rethrowing?",
                    "options": ["Clear the entire cache", "Pop the old tail with `items.pop_back()`", "Roll back the newly inserted front node with `items.pop_front()`", "Swallow the exception silently"],
                    "answer": 2,
                    "explanation": "Rolling back with `items.pop_front()` restores the coupled 1-to-1 invariant (`items.size() == index.size()`) before propagating the exception.",
                },
                {
                    "id": "cpp-m20-q5",
                    "kind": "concept",
                    "question": "What is the worst-case lookup time complexity of `std::unordered_map::find` when all `n` keys hash to the same bucket?",
                    "options": ["`O(1)`", "`O(log n)`", "`O(n)`", "`O(n^2)`"],
                    "answer": 2,
                    "explanation": "Hash tables provide expected `O(1)` lookup with good hash distribution, but degenerate to `O(n)` if all `n` keys collide into one bucket.",
                },
            ],
        ),
    ]
