"""C++20/23 10-Module Complete Curriculum — Mental Models, Zero-Cost Abstractions, STL Batches & Checkpoint Quizzes."""

def lessons():
    return [
        {
            "id": "cpp-01-raii",
            "order": 21,
            "language": "cpp",
            "module": 1,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M1 · Value Semantics, References & RAII Smart Pointers",
            "summary": "`T&` vs `const T&`, deterministic destructors (RAII), `unique_ptr` & zero-overhead cleanup.",
            "body_md": r"""## Module 1 · Value Semantics, References & RAII Smart Pointers

### 1. Mental Model: Scope Is Lifetime — RAII

In C you must remember to call `free()`, `fclose()`, and `unlock()` on **every** return path. In modern C++, **scope IS lifetime**: destructors run deterministically the instant control leaves a `{ ... }` block — on normal exit, early `return`, or exception unwind.

```cpp
#include <iostream>
#include <memory>

struct ScopeGuard {
    const char* name;
    ~ScopeGuard() { std::cout << "cleanup: " << name << "\n"; }
};

int main() {
    ScopeGuard a{"db-txn"};
    ScopeGuard b{"file-lock"};
    auto score = std::make_unique<int>(9001);
    std::cout << "score=" << *score << "\n";
    return 0;
}
// Output:
// score=9001
// cleanup: file-lock
// cleanup: db-txn
```

Step by step, what the stack frame looks like:

```text
Step 1: enter main()          Step 2: construct a,b,score      Step 3: return -> unwind
+----------------------+      +----------------------+        +----------------------+
| a       { db-txn }   |      | a       { db-txn }   |        | a       { db-txn }   |
| b       { file-lock }|      | b       { file-lock }|        | b       { file-lock }|
| score   unique_ptr --+--+   | score   unique_ptr --+--+     | score   unique_ptr --+--+
+----------------------+  |   +----------------------+  |     +----------------------+  |
                          v                             v                               v
                    heap: [9001]                  heap: [9001]                  delete called!
```

Destruction order is the exact **reverse of construction**: `score` first (frees `[9001]`), then `b`, then `a`.

- **Rule of Zero:** Prefer `std::unique_ptr`, `std::vector`, `std::string`, and `std::lock_guard` so you never write raw `new`, `delete`, or manual cleanup in a destructor.
- **No garbage collector:** cleanup happens at a known instruction, not "eventually when GC pauses".
- **Exception safety:** if `std::stoi` throws on line 3 of a function, every already-constructed local object still runs its destructor while the stack unwinds.

The trap-free pattern is always: acquire the resource in a constructor, release it in a destructor, and never expose a raw owning pointer.

### 2. Parameter Passing: Value, Reference, and `const` Reference

C++ gives you four ways to pass a value; choosing the right one controls both copies and mutability.

```cpp
#include <iostream>
#include <string>

void byValue(std::string s)      { s += "!"; }                 // copies whole string
void byRef(std::string& s)       { s += "?"; }                 // mutates caller's string
void byConstRef(const std::string& s) { std::cout << s << "\n"; } // read-only, zero copy

int main() {
    std::string tag = "PHANTOM";
    byValue(tag);
    std::cout << "after byValue: " << tag << "\n";
    byRef(tag);
    std::cout << "after byRef:   " << tag << "\n";
    byConstRef(tag);
    return 0;
}
// Output:
// after byValue: PHANTOM
// after byRef:   PHANTOM?
// PHANTOM?
```

Visualized for each call:

```text
byValue(tag):                     byRef(tag):                      byConstRef(tag):
caller stack        callee        caller stack        callee        caller stack
[ tag: PHANTOM ]    [ s: PHANTOM! ] [ tag: PHANTOM ] --> [ s: &tag ]  [ tag: PHANTOM? ] --> [ s: &tag ]
  unchanged           copy born    becomes PHANTOM?     alias        read only, zero copy
```

| Parameter form | Copies argument? | Can mutate caller? | Can bind to literal `"abc"`? | Use when |
|---|---|---|---|---|
| `T x` | Yes | No (local copy) | Yes | Small cheap types (`int`, `double`, `char`) |
| `T& x` | No | Yes | No (needs lvalue) | Output parameters, swap-like mutation |
| `const T& x` | No | No | Yes (temp lifetime extended) | Large read-only inputs pre-C++17 |
| `std::string_view x` | No | No | Yes | Read-only string slices, zero allocation |

**References are non-null aliases.** A reference must be initialized and can never be rebound to another object. Prefer `const T&` for expensive-to-copy parameters and `T` for tiny trivially copyable values.

### 3. Smart Pointers: `unique_ptr`, `shared_ptr`, `weak_ptr`

Raw `new` and `delete` are error-prone on early returns and exceptions. The standard library offers three ownership models.

```cpp
#include <iostream>
#include <memory>

struct Session {
    int id;
    explicit Session(int i) : id(i) { std::cout << "open " << id << "\n"; }
    ~Session() { std::cout << "close " << id << "\n"; }
};

int main() {
    auto p = std::make_unique<Session>(7);        // sole owner
    std::cout << "unique id=" << p->id << "\n";

    auto shared = std::make_shared<Session>(42);  // shared owner, refcount = 1
    std::weak_ptr<Session> observer = shared;     // non-owning observer, refcount stays 1
    std::cout << "use_count=" << shared.use_count() << "\n";
    if (auto locked = observer.lock()) {          // promote safely to shared_ptr
        std::cout << "observer sees " << locked->id << "\n";
    }
    // p and shared both destroyed here, in reverse order
    return 0;
}
// Output:
// open 7
// unique id=7
// open 42
// use_count=1
// observer sees 42
// close 42
// close 7
```

Memory picture on the heap:

```text
unique_ptr<Session> p:
  stack p [ ptr ] ------------------------> heap Session{id=7}

shared_ptr<Session> shared:
  stack shared [ ptr ] --+                 heap control block: [ strong=1 | weak=1 ]
                         +--> Session{42}  stack weak_ptr observer [ ptr ] --+
                                              ^                             |
                                              +-- points to control block --+
```

- **`std::unique_ptr<T>`:** move-only (`auto q = std::move(p);`), same size as a raw pointer, zero runtime overhead.
- **`std::shared_ptr<T>`:** atomic reference-counted co-ownership; `std::make_shared` places the object and control block in **one** allocation.
- **`std::weak_ptr<T>`:** observes a shared object without keeping it alive. Call `.lock()` before dereferencing; it returns an empty `shared_ptr` if the object already died.

```cpp
#include <iostream>
#include <memory>

int main() {
    std::unique_ptr<int> a = std::make_unique<int>(10);
    std::unique_ptr<int> b = std::move(a);   // ownership transfer
    std::cout << "a empty? " << (a == nullptr) << " b=" << *b << "\n";

    auto s = std::make_shared<int>(5);
    std::weak_ptr<int> w = s;
    s.reset();                               // last strong ref gone
    std::cout << "expired? " << w.expired() << " locked? " << (w.lock() != nullptr) << "\n";
    return 0;
}
// Output:
// a empty? 1 b=10
// expired? 1 locked? 0
```

### 4. High-Perf Systems Connection: Zero-Overhead RAII at `-O2`

At `-O2`, `std::unique_ptr<int>` compiles to the **same machine code** as a raw pointer: the smart pointer is a zero-cost abstraction because its destructor inlines to a plain `delete` on every exit path.

```text
Source (C++)                     -O2 conceptual machine code
auto p = std::make_unique<int>(7);   call operator new(4)
                                      mov DWORD PTR [rax], 7
use(*p)                              add eax, 1
} // ~unique_ptr runs               call operator delete(rax)
                                      ret
```

But costs appear where you put them: `shared_ptr` copies perform atomic increments (`lock xadd`) which can hurt in hot loops, so prefer `unique_ptr` and pass `T&`/`const T&` or raw non-owning `T*` to cheap helpers.

> **Famous Trap + Official Fix** — Writing `T* p = new T(); work(p); delete p;` leaks if `work` throws, and `std::shared_ptr<T>(new T())` performs **two** allocations that can leak the object if the control-block allocation throws.
>
> **Official Fix:** Never write raw `new`/`delete`. Use `std::make_unique<T>(args...)` for single ownership and `std::make_shared<T>(args...)` for shared ownership (one fused allocation, exception-safe). If a type needs a polymorphic base, give the base a `virtual ~Base() = default;`.

| Operation | `unique_ptr` | `shared_ptr` | `weak_ptr` |
|---|---|---|---|
| Copy | Not allowed | Atomic refcount bump | Refcount bump (weak) |
| Move | Pointer copy, O(1) | Constant | Constant |
| Memory overhead | 0 extra bytes | Control block + atomic ints | Points to control block |
| Best for | Exclusive resource ownership | Shared lifetime graphs | Caches, observers, cycle breaking |

Common smart-pointer factory functions you should recognize immediately: `std::make_unique`, `std::make_shared`, `ptr.get()`, `ptr.release()`, `ptr.reset()`, and `std::weak_ptr::lock()`. In review, ask one question about every resource: *"Which object owns this, and when does its destructor run?"* If the answer is "the caller must remember to free it", replace it with RAII.
""",
            "builtins": [
                {"name": "std::make_unique<T>", "signature": "auto p = std::make_unique<T>(args...);", "summary": "Creates a sole-ownership heap object in one exception-safe step; zero overhead vs a raw pointer."},
                {"name": "std::make_shared<T>", "signature": "auto s = std::make_shared<T>(args...);", "summary": "Allocates object and control block together for refcounted shared ownership."},
                {"name": "std::unique_ptr<T>", "signature": "std::unique_ptr<T> p; p.reset(); T* raw = p.get();", "summary": "Move-only RAII owner; calls delete (or custom deleter) on destruction."},
                {"name": "std::shared_ptr<T>", "signature": "auto s2 = s1; long n = s1.use_count();", "summary": "Reference-counted shared ownership with thread-safe control block."},
                {"name": "std::weak_ptr<T>", "signature": "std::weak_ptr<T> w = s; auto sp = w.lock();", "summary": "Non-owning observer that detects expired objects via expired()/lock()."},
                {"name": "std::exchange", "signature": "owned_ = std::exchange(other.owned_, nullptr);", "summary": "Moves a value while resetting the source in one expression; ideal for RAII moves."},
                {"name": "const T&", "signature": "void inspect(const std::string& s);", "summary": "Read-only reference parameter avoiding deep copies while accepting temporaries."}
            ],
            "starter": r"""#include <iostream>
#include <memory>
#include <string>

struct ScopeGuard {
    const char* name;
    ~ScopeGuard() { std::cout << "Cleaned up: " << name << "\n"; }
};

int main() {
    ScopeGuard g{"PalaceSession"};
    auto score = std::make_unique<int>(9001);
    auto shared = std::make_shared<std::string>("Phantom Forge");
    std::weak_ptr<std::string> watch = shared;
    std::cout << "Score: " << *score << "\n";
    std::cout << "Owner: " << *watch.lock() << " (count=" << shared.use_count() << ")\n";
    return 0;
}
""",
            "quiz": [
                {
                    "id": "cpp-m01-q1", "kind": "concept",
                    "question": "Can you copy a `std::unique_ptr<int>` with `auto b = a;`?",
                    "options": ["Yes, it deep-copies the int", "No — `unique_ptr` is move-only (`std::move(a)`) to enforce single ownership", "Yes, it increments a refcount", "Only in C++20"],
                    "answer": 1,
                    "explanation": "`unique_ptr` deletes its copy constructor so two pointers can never double-free the same object; ownership must be transferred with `std::move`."
                },
                {
                    "id": "cpp-m01-q2", "kind": "concept",
                    "question": "Why prefer `std::make_shared<T>(...)` over `std::shared_ptr<T>(new T(...))`?",
                    "options": ["Single combined heap allocation for object + control block (better cache locality & exception safety)", "make_shared uses stack memory", "shared_ptr(new T) doesn't compile", "make_shared avoids atomic refcounts"],
                    "answer": 0,
                    "explanation": "`make_shared` fuses the control block and object into 1 heap allocation instead of 2, and avoids a leak window if allocation fails."
                },
                {
                    "id": "cpp-m01-q3", "kind": "predict",
                    "question": "When does `~ScopeGuard()` run in the starter code?",
                    "options": ["Never", "Deterministically when `main()` exits its scope (after printing Score)", "Whenever the garbage collector runs", "Before printing Score"],
                    "answer": 1,
                    "explanation": "C++ runs destructors deterministically in reverse order of construction on scope exit."
                },
                {
                    "id": "cpp-m01-q4", "kind": "bug",
                    "question": "Why is this function unsafe when `load()` throws?",
                    "code": "void use() { Resource* r = new Resource(); load(); delete r; }",
                    "options": ["It compiles but leaks the allocation if `load()` throws, because `delete r` is skipped during unwinding", "It double-deletes `r`", "It is a compile error because `load` may throw", "`new` returns nullptr on every call"],
                    "answer": 0,
                    "explanation": "Raw owning pointers do not clean up automatically. Replace with `auto r = std::make_unique<Resource>();` so the destructor runs on every unwind path."
                },
                {
                    "id": "cpp-m01-q5", "kind": "predict",
                    "question": "What does this print?",
                    "code": "auto s = std::make_shared<int>(5);\nstd::weak_ptr<int> w = s;\ns.reset();\nstd::cout << w.expired() << ' ' << (w.lock() == nullptr);",
                    "options": ["0 0", "1 1", "1 0", "0 1"],
                    "answer": 1,
                    "explanation": "`reset()` drops the last strong reference, so the weak pointer is expired and `lock()` returns an empty `shared_ptr`."
                }
            ]
        },
        {
            "id": "cpp-02-stl-containers",
            "order": 22,
            "language": "cpp",
            "module": 2,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M2 · STL Containers, Cache Locality & `std::span` / `string_view`",
            "summary": "`vector`, `array`, `unordered_map`, `string_view`, `span`, and iterator invalidation traps.",
            "body_md": r"""## Module 2 · STL Containers, Cache Locality & `std::span` / `string_view`

### 1. Contiguous Memory: Why `std::vector` Is the Default Container

A `std::vector<T>` is a bounds-tracked wrapper around three machine words: `begin`, `end`, `capacity_end`. Its elements sit side by side in one allocation, which lets the CPU prefetcher stream through them at memory bandwidth.

```cpp
#include <iostream>
#include <vector>

int main() {
    std::vector<int> v;
    v.reserve(5);                       // allocate room for 5, size stays 0
    for (int i = 1; i <= 5; ++i) v.push_back(i * 10);
    std::cout << "size=" << v.size() << " cap=" << v.capacity() << "\n";
    std::cout << "front=" << v.front() << " back=" << v.back() << "\n";
    v.pop_back();
    std::cout << "after pop size=" << v.size() << " back=" << v.back() << "\n";
    return 0;
}
// Output:
// size=5 cap=5
// front=10 back=50
// after pop size=4 back=40
```

Memory layout and growth:

```text
std::vector<int> v (size=5, capacity=5):
stack object             heap buffer (5 ints = 20 bytes, fits in 1 cache line)
+--------+-------+       +-----+-----+-----+-----+-----+
| begin  |  ---->+-----+ | 10  | 20  | 30  | 40  | 50  |
| end    |  ----+------+ +-----+-----+-----+-----+-----+
| capEnd |  ---+
+--------+

v.push_back(60) when size == capacity:
  1. allocate new buffer of capacity 10
  2. move/copy existing 5 elements into it
  3. destroy old buffer, free old memory
  4. existing pointers/iterators into v are now DANGLING
```

`v.reserve(1000)` only allocates capacity; `v.resize(1000)` actually constructs 1,000 default elements. Prefer `resize` when you immediately overwrite every slot with `v[i] = ...`, and `reserve` + `emplace_back` for streaming inserts.

`std::array<T, N>` is a fixed-size stack array with `.size()` and STL iterators — zero heap allocation. Prefer it over a C array whenever `N` is known at compile time.

### 2. Associative Containers: `unordered_map`, `map`, and `try_emplace`

`std::unordered_map` is a hash table (average O(1) lookup); `std::map` is a red-black tree (O(log n) lookup, always sorted). For most caches and counters, `unordered_map` wins on throughput; for ordered range queries, `map` or a sorted `vector` wins.

```cpp
#include <iostream>
#include <string>
#include <unordered_map>

int main() {
    std::unordered_map<std::string, int> score;
    score.try_emplace("joker", 99);
    score.try_emplace("panther", 95);
    auto [it, inserted] = score.try_emplace("joker", 0); // key exists: no overwrite
    std::cout << "inserted=" << inserted << " joker=" << it->second << "\n";

    auto found = score.find("skull");
    if (found == score.end()) std::cout << "skull missing\n";
    score.erase("panther");
    std::cout << "bucket_count>0: " << (score.bucket_count() > 0) << " size=" << score.size() << "\n";
    return 0;
}
// Output:
// inserted=0 joker=99
// skull missing
// bucket_count>0: 1 size=1
```

Step-by-step insertion of `"joker"` -> `99`:

```text
1. hash("joker") = 0x9a12...
2. bucket index = hash % bucket_count  -> bucket 3
3. buckets:  [0]->empty  [1]->empty  [2]->empty  [3]->node("joker",99)  [4]->empty
                                                        |
                                                        +-- next -> nullptr
4. map_["panther"] = 95  <-- DANGER if you only wanted to read:
    operator[] default-constructs missing keys and inserts them!
```

- Use `find()` or `contains()` (C++20) to test without inserting.
- Use `try_emplace(key, args...)` to construct the mapped value only if absent.
- Use `insert_or_assign(key, value)` when overwriting is intended.
- `unordered_map` iteration order is unspecified; never rely on it for deterministic output.

| Container | Lookup | Insert at end | Memory layout | Stable references on insert? |
|---|---|---|---|---|
| `std::vector<T>` | O(1) index | Amortized O(1) | Contiguous | No (reallocation) |
| `std::deque<T>` | O(1) index | O(1) | Chunked blocks | Yes (push at ends) |
| `std::list<T>` | O(n) | O(1) | Node per element | Yes |
| `std::unordered_map<K,V>` | Avg O(1) | Avg O(1) | Buckets + nodes | Yes (rehash invalidates iterators) |
| `std::map<K,V>` | O(log n) | O(log n) | RB-tree nodes | Yes |
| `std::array<T,N>` | O(1) index | N/A | Contiguous stack | N/A |

### 3. Non-Owning Views: `std::string_view` and `std::span`

Passing `const std::string&` when a caller has a `const char*`, a substring, or a string literal forces a temporary heap allocation. `std::string_view` is just a `(const char* data, size_t size)` pair — copying it is copying two words.

```cpp
#include <iostream>
#include <string_view>

std::string_view prefix(std::string_view sv) {
    auto dot = sv.find('.');
    return sv.substr(0, dot);          // points into the SAME backing buffer
}

int main() {
    const char* raw = "phantom.forge";
    std::string_view sv = raw;
    auto head = prefix(sv);
    std::cout << head << " len=" << head.size() << "\n";
    std::cout << "starts_with=" << sv.starts_with("phantom") << "\n";
    return 0;
}
// Output:
// phantom len=7
// starts_with=1
```

Picture of a `string_view` slice:

```text
backing buffer (owned elsewhere, e.g. std::string or literal):
 addr: 0x100 0x101 0x102 ... 0x106 0x107 ... 0x10d
 data:  'p'   'h'   'a'       'm'   '.'       'e'

std::string_view sv   { data = 0x100, size = 13 }
std::string_view head { data = 0x100, size = 7  }  <-- substr(0,7), zero allocation
```

`std::span<T>` is the same idea for any contiguous range: it works with `std::vector`, `std::array`, and raw C arrays in one signature.

```cpp
#include <array>
#include <iostream>
#include <span>
#include <vector>

int sum(std::span<const int> xs) {
    int total = 0;
    for (int x : xs) total += x;
    return total;
}

int main() {
    std::vector<int> v{1, 2, 3};
    std::array<int, 3> a{4, 5, 6};
    int c[3] = {7, 8, 9};
    std::cout << sum(v) << ' ' << sum(a) << ' ' << sum(c) << "\n";
    std::span<int> view{v};
    view[0] = 100;                     // spans can mutate the underlying buffer
    std::cout << "v[0]=" << v[0] << " sub-span sum=" << sum(std::span{v}.subspan(1)) << "\n";
    return 0;
}
// Output:
// 6 15 24
// v[0]=100 sub-span sum=5
```

### 4. High-Perf Systems Connection: Cache Lines & Iterator Invalidation

A CPU cache line is typically 64 bytes. Iterating a `std::vector<int>` touches 16 ints per cache line; iterating a `std::list<int>` chases one random pointer per node (often 3–10x slower due to cache misses). For system data structures, contiguous storage usually beats asymptotic elegance.

```text
AoS-free flat scan:  [10][20][30][40][50][60][70][80]  -> prefetcher happy, SIMD friendly
linked list scan:    [10]-->far-->[20]-->far-->[30]   -> L1 misses every node
```

> **Famous Trap + Official Fix** — Returning a `std::string_view` (or `std::span`) that points to a **local** `std::string` or local array is dangling the moment the function returns: `std::string_view bad() { std::string s = "hi"; return s; }`.
>
> **Official Fix:** Return an owning `std::string` when the callee creates the data, or return a view only into a caller-owned buffer / string literal that outlives the view. In APIs, document clearly: *`string_view`/`span` are non-owning and must not outlive their backing storage.*

| View type | Element type | Owns memory? | Created from |
|---|---|---|---|
| `std::string_view` | chars | No | literals, `std::string`, `char*` |
| `std::span<T>` | any contiguous `T` | No | `vector`, `array`, C array, pointer+len |
| `std::string` | chars | Yes | heap/SSO |
| `std::vector<T>` | any `T` | Yes | heap |

> **Famous Trap + Official Fix** — `v.push_back(x)` or `v.insert(...)` can reallocate the vector and invalidate every pointer, reference, and iterator into it. Holding `int& first = v[0];` across a `push_back` loop is a dangling reference.
>
> **Official Fix:** Call `v.reserve(N)` before inserting a known count; otherwise re-obtain pointers/indices after mutation (prefer storing **indices**, not iterators), or use `std::deque`/`std::list` if reference stability is genuinely required.

Modern C++20 conveniences worth memorizing: `std::string_view::starts_with`, `ends_with`, `std::unordered_map::contains`, `std::erase_if` for bulk deletion from containers, and `std::ssize(container)` returning a signed size. Always compile with `-Wall -Wextra`; iterator invalidation bugs often hide behind seemingly harmless container operations.
""",
            "builtins": [
                {"name": "std::vector<T>", "signature": "v.reserve(1024); v.emplace_back(args...);", "summary": "Contiguous dynamic array and default container for most C++ workloads."},
                {"name": "std::array<T, N>", "signature": "std::array<int, 4> a{1,2,3,4};", "summary": "Fixed-size contiguous array on the stack with full STL iterator support."},
                {"name": "std::string_view", "signature": "void parse(std::string_view sv);", "summary": "Zero-copy non-owning string slice (pointer + length) with C++20 starts_with/ends_with."},
                {"name": "std::span<T>", "signature": "int sum(std::span<const int> xs);", "summary": "C++20 bounds-aware non-owning view over any contiguous buffer."},
                {"name": "std::unordered_map<K,V>", "signature": "auto [it, ok] = m.try_emplace(k, v);", "summary": "Average O(1) hash map; try_emplace inserts only when the key is absent."},
                {"name": "std::map<K,V>", "signature": "auto it = ordered.lower_bound(key);", "summary": "Ordered red-black tree with O(log n) lookup and range queries."},
                {"name": "std::deque<T>", "signature": "dq.push_front(x); dq.push_back(y);", "summary": "Chunked double-ended queue with O(1) insertion at both ends and stable references."},
                {"name": "std::erase_if", "signature": "std::erase_if(v, [](int x){ return x < 0; });", "summary": "C++20 bulk erase by predicate without the erase-remove idiom."}
            ],
            "starter": r"""#include <iostream>
#include <span>
#include <string_view>
#include <unordered_map>
#include <vector>

int sum_view(std::span<const int> xs) {
    int total = 0;
    for (int x : xs) total += x;
    return total;
}

int main() {
    std::vector<int> v;
    v.reserve(5);
    for (int i = 1; i <= 5; ++i) v.push_back(i * 10);
    std::string_view tag = "PHANTOM-FORGE";
    std::unordered_map<std::string_view, int> scores;
    auto [it, ok] = scores.try_emplace("joker", 99);
    std::cout << tag.substr(0, 7) << " sum=" << sum_view(v)
              << " starts=" << tag.starts_with("PHANTOM")
              << " map=" << it->second << " inserted=" << ok << "\n";
    return 0;
}
""",
            "quiz": [
                {
                    "id": "cpp-m02-q1", "kind": "bug",
                    "question": "Why is returning a `std::string_view` to a local `std::string` a severe bug?",
                    "code": "std::string_view bad() { std::string s = \"hi\"; return s; }",
                    "options": ["Compile error", "Dangling view: `s` is destroyed on return, leaving the string_view pointing to freed memory", "string_view copies too slowly", "Missing `const`"],
                    "answer": 1,
                    "explanation": "`string_view` does NOT own memory. Never let a `string_view` outlive the backing string!"
                },
                {
                    "id": "cpp-m02-q2", "kind": "concept",
                    "question": "What does `v.reserve(1000)` change vs `v.resize(1000)`?",
                    "options": ["Nothing, they are aliases", "`reserve` allocates capacity without constructing elements (`size() == 0`); `resize` constructs 1000 elements", "`resize` never allocates", "`reserve` fills with zeros"],
                    "answer": 1,
                    "explanation": "Use `reserve()` before a `push_back` loop to eliminate reallocations while keeping `size() == 0`."
                },
                {
                    "id": "cpp-m02-q3", "kind": "concept",
                    "question": "Why is iterating a `std::vector` usually faster than `std::list` even when doing insertions?",
                    "options": ["CPU L1/L2 cache locality and hardware prefetching on contiguous memory", "`std::list` is single-threaded", "`std::vector` uses O(1) hash lookup", "Compilers forbid optimizing `std::list`"],
                    "answer": 0,
                    "explanation": "Contiguous bytes avoid pointer-chasing cache misses, often beating linked lists by 10x–50x."
                },
                {
                    "id": "cpp-m02-q4", "kind": "predict",
                    "question": "What is printed by this snippet?",
                    "code": "std::vector<int> v{1,2,3};\nv.reserve(10);\nstd::cout << v.size() << ' ' << v.capacity();",
                    "options": ["10 10", "3 10", "3 3", "0 10"],
                    "answer": 1,
                    "explanation": "`reserve` never changes `size()`. Capacity becomes at least 10 while the 3 existing elements remain."
                },
                {
                    "id": "cpp-m02-q5", "kind": "bug",
                    "question": "What is wrong with this loop?",
                    "code": "std::vector<int> v{1,2,3};\nint& first = v[0];\nfor (int i = 0; i < 100; ++i) v.push_back(i);\nstd::cout << first;",
                    "options": ["Nothing, references stay valid", "`push_back` may reallocate and invalidate `first`, so reading it later is undefined behavior", "`v[0]` returns a copy", "`push_back` cannot be used in a loop"],
                    "answer": 1,
                    "explanation": "Store an index or reserve first; raw references/iterators into a vector are invalidated by reallocation."
                }
            ]
        },
        {
            "id": "cpp-03-algos-ranges",
            "order": 23,
            "language": "cpp",
            "module": 3,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M3 · Lambdas, STL Algorithms & C++20 Ranges Pipelines",
            "summary": "Lambda captures (`[=]`, `[&]`), `std::ranges::sort`, lazy `views::filter | views::transform`.",
            "body_md": r"""## Module 3 · Lambdas, STL Algorithms & C++20 Ranges Pipelines

### 1. Lambdas Are Anonymous Structs with `operator()`

Every lambda expression creates a unique, unnamed closure type at compile time. Captured variables become data members of that struct; the body becomes `operator()`.

```cpp
#include <iostream>

int main() {
    int scale = 3;
    int calls = 0;
    auto mul = [scale](int x) { return x * scale; };          // captures scale by value
    auto bump = [&calls](int x) { ++calls; return x + 1; };   // captures calls by reference
    auto counter = [n = 0]() mutable { return ++n; };         // init-capture, mutable state

    std::cout << mul(4) << " " << bump(10) << " calls=" << calls << "\n";
    std::cout << counter() << " " << counter() << " " << counter() << "\n";
    return 0;
}
// Output:
// 12 11 calls=1
// 1 2 3
```

The closure object on the stack looks like this:

```text
lambda type generated by the compiler:
struct __Lambda_1 {
    int scale;                       // copied at lambda creation time
    int operator()(int x) const { return x * scale; }
};

stack:                      heap/stack:
mul    [ scale = 3 ]        (no pointer, value copied)
bump   [ &calls -> ]--------> calls = 0  (reference capture = alias)
counter[ n = 0 ]            mutable lets operator() modify n
```

Capture rules to memorize:

| Capture | Meaning | Lifetime risk |
|---|---|---|
| `[]` | Capture nothing | None |
| `[x]` | Copy `x` into closure at creation | Safe after scope ends |
| `[&x]` | Store reference to `x` | Dangling if lambda outlives `x` |
| `[=]` | Copy every odr-used local by value | Safe, but can accidentally copy big objects |
| `[&]` | Reference every odr-used local | Dangling if stored/returned |
| `[n = expr]` | Init-capture (C++14) — creates a new member | Safe, explicit |

Capturing `[&]` in a callback stored in a long-lived object (event handler, thread, `std::function`) is one of the most common production crashes in C++.

### 2. STL Algorithms: Declarative Loops That Optimize Better

Hand-written `for` loops mix *what* you want with *how* to iterate. Algorithms name the intent and give the optimizer clean, vectorizable loop shapes.

```cpp
#include <algorithm>
#include <iostream>
#include <numeric>
#include <vector>

int main() {
    std::vector<int> v{5, 1, 8, 3, 9, 2};
    std::ranges::sort(v);                              // ascending, no .begin()/.end()
    auto it = std::ranges::lower_bound(v, 5);          // first element >= 5
    std::cout << "lower_bound index=" << (it - v.begin()) << "\n";

    auto evens = std::ranges::count_if(v, [](int x) { return x % 2 == 0; });
    int sum = std::accumulate(v.begin(), v.end(), 0);
    std::cout << "evens=" << evens << " sum=" << sum << "\n";

    std::ranges::transform(v, v.begin(), [](int x) { return x * 2; });
    for (int x : v) std::cout << x << ' ';
    std::cout << "\n";
    return 0;
}
// Output:
// lower_bound index=3
// evens=3 sum=28
// 2 4 6 10 16 18
```

Step-by-step for `lower_bound(v, 5)` on sorted `[1,2,3,5,8,9]`:

```text
lo=0 hi=6 mid=3 -> v[3]=5 >= 5 -> hi=3
lo=0 hi=3 mid=1 -> v[1]=2 <  5 -> lo=2
lo=2 hi=3 mid=2 -> v[2]=3 <  5 -> lo=3
lo=3 == hi -> answer index 3 (first element not less than 5)  -> O(log n)
```

Frequently used algorithm families:

| Goal | Algorithm | Complexity |
|---|---|---|
| Sort / stable sort | `std::ranges::sort(v)` / `stable_sort` | O(n log n) |
| Find first match | `std::ranges::find_if(v, pred)` | O(n) |
| Count / check | `count_if`, `all_of`, `any_of`, `none_of` | O(n) |
| Binary search | `lower_bound`, `upper_bound`, `binary_search` | O(log n) |
| Partition | `std::ranges::partition(v, pred)` | O(n) |
| Fold / sum | `std::accumulate` (or `std::reduce` for parallel) | O(n) |
| Min / max | `std::ranges::min_element`, `max_element` | O(n) |

### 3. C++20 Ranges Pipelines: Lazy Views & Zero Intermediate Allocations

`std::views` are lazy adaptors. `v | views::filter(p) | views::transform(f)` does **not** create a new vector — it builds a lightweight view object that pulls one element at a time as you iterate.

```cpp
#include <iostream>
#include <ranges>
#include <vector>

int main() {
    std::vector<int> v{42, 7, 19, 3, 25, 12, 31};
    auto pipeline = v
        | std::views::filter([](int x) { return x >= 10; })
        | std::views::transform([](int x) { return x * 2; })
        | std::views::take(3);

    for (int x : pipeline) std::cout << x << ' ';
    std::cout << "\n";

    auto reversed = v | std::views::reverse | std::views::drop(1) | std::views::take(2);
    for (int x : reversed) std::cout << x << ' ';
    std::cout << "\n";
    return 0;
}
// Output:
// 84 38 50
// 12 25
```

Trace of the first pipeline, element by element:

```text
input v:      42   7   19   3   25   12   31
filter >=10:  42      19       25   12   31
transform *2: 84      38       50   24   62
take(3):      84      38       50   STOP  <-- element 12 and 31 never even computed!

Memory allocations: 0 intermediate vectors.
Iteration order: strictly left-to-right, one element at a time.
```

Ranges are reusable as long as the underlying container is not mutated in a way that invalidates the view. `std::ranges::to` (C++23) materializes a view into a container; in C++20 you can write `std::vector<int> out(pipeline.begin(), pipeline.end())`.

| Style | Allocates intermediates? | Readability | Composition |
|---|---|---|---|
| Manual `for` loop | No | Verbose | Poor |
| Classic algorithm chain | No, but multiple passes | Medium | Poor |
| C++20 `views::filter \| transform` | No, lazy single pass | High | Excellent |
| Eager loop building output vector | Yes | Medium | Medium |

### 4. High-Perf Systems Connection: Lazy Pipelines, Inlining & Sorting Cost

Lambdas passed to algorithms/templates are fully inlined at `-O2`: `sort(v)` with a lambda comparator emits direct compares, no function-pointer indirection. A `views` pipeline fuses into a single loop, keeping values in registers instead of writing intermediate arrays to RAM.

Sorting 1,000,000 ints is ~20M comparisons; `std::ranges::sort` uses introsort (quicksort + heapsort fallback + insertion sort for small ranges), making it cache-friendly and worst-case O(n log n). `std::stable_sort` allocates auxiliary memory to preserve equal-element order.

> **Famous Trap + Official Fix** — Storing a lambda that captures local variables by reference (`[&]`) and calling it after the function returns dereferences destroyed stack memory: `auto make() { int k = 7; return [&]() { return k; }; }`.
>
> **Official Fix:** Capture by value `[k]` (or init-capture `[k = k]`) when the lambda escapes the scope. If the lambda must mutate shared state after return, capture a `std::shared_ptr<T>` by value or pass a reference wrapper explicitly. Use `static_assert`/review to ensure no `[&]` lambda is stored in `std::function`, threads, or member callbacks without a documented lifetime guarantee.

> **Famous Trap + Official Fix** — Calling a `views` pipeline and then mutating (e.g., `push_back` on) the underlying vector before the view is consumed can iterate freed/reallocated memory.
>
> **Official Fix:** Keep the view's lifetime strictly inside the scope where the underlying container is stable, or materialize it into an owning `std::vector` with `std::vector<int> out(view.begin(), view.end());` before mutating the source.

Quick C++20 range/algorithm reference: `std::ranges::sort`, `std::ranges::find`, `std::ranges::count`, `std::ranges::transform`, `std::ranges::copy`, `std::views::iota`, `std::views::filter`, `std::views::transform`, `std::views::take`, `std::views::drop`, `std::views::reverse`, `std::views::join`. Combine them for readable, allocation-free data processing — and remember `views` are cheap to copy but still non-owning.
""",
            "builtins": [
                {"name": "std::ranges::sort", "signature": "std::ranges::sort(v, std::greater<>{});", "summary": "C++20 range sort without noisy `.begin(), .end()` boilerplate."},
                {"name": "std::views::filter", "signature": "v | std::views::filter(pred)", "summary": "Lazy view yielding only elements that satisfy the predicate."},
                {"name": "std::views::transform", "signature": "v | std::views::transform(fn)", "summary": "Lazy view mapping each element through a callable."},
                {"name": "std::views::take / drop", "signature": "v | std::views::take(5) | std::views::drop(2)", "summary": "Truncate or skip elements lazily with no copies."},
                {"name": "std::ranges::lower_bound", "signature": "auto it = std::ranges::lower_bound(v, key);", "summary": "O(log n) binary search returning first element >= key."},
                {"name": "std::ranges::find_if", "signature": "auto it = std::ranges::find_if(v, pred);", "summary": "Find the first element matching a predicate across any range."},
                {"name": "std::accumulate", "signature": "int sum = std::accumulate(v.begin(), v.end(), 0);", "summary": "Left fold over a range with an initial value (numeric header)."},
                {"name": "std::ranges::count_if", "signature": "auto n = std::ranges::count_if(v, pred);", "summary": "Count elements satisfying a predicate in one pass."}
            ],
            "starter": r"""#include <algorithm>
#include <iostream>
#include <ranges>
#include <vector>

int main() {
    std::vector<int> v{42, 7, 19, 3, 25, 12};
    std::ranges::sort(v, std::greater<>{});
    auto pipeline = v
        | std::views::filter([](int x) { return x >= 10; })
        | std::views::transform([](int x) { return x * 2; })
        | std::views::take(3);
    for (int x : pipeline) std::cout << x << ' ';
    std::cout << "| lower_bound=";
    std::vector<int> sorted{3, 7, 12, 19, 25, 42};
    auto it = std::ranges::lower_bound(sorted, 12);
    std::cout << *it << "\n";
    return 0;
}
""",
            "quiz": [
                {
                    "id": "cpp-m03-q1", "kind": "concept",
                    "question": "How many temporary `std::vector` allocations occur in `v | views::filter(...) | views::transform(...)`?",
                    "options": ["Two", "One", "Zero — C++20 views evaluate lazily element-by-element on iteration", "One per element"],
                    "answer": 2,
                    "explanation": "Range views are lazy adaptors that compute values on the fly as you iterate."
                },
                {
                    "id": "cpp-m03-q2", "kind": "bug",
                    "question": "What happens if a stored callback lambda captures a local stack int with `[&]` and runs after the function exits?",
                    "options": ["C++ moves the int to the heap", "Undefined Behavior (dangling reference to destroyed stack variable)", "It captures 0", "Compile error"],
                    "answer": 1,
                    "explanation": "Unlike JS/Python closures, C++ `[&]` captures a raw reference without extending lifetime. Capture by value `[x]` when escaping scope!"
                },
                {
                    "id": "cpp-m03-q3", "kind": "concept",
                    "question": "What does `[=]` capture in a C++ lambda?",
                    "options": ["Every variable in the program", "Referenced enclosing local variables by value (copy)", "All variables by reference", "Nothing"],
                    "answer": 1,
                    "explanation": "`[=]` copies only the local variables actually used inside the lambda body."
                },
                {
                    "id": "cpp-m03-q4", "kind": "predict",
                    "question": "What does this print?",
                    "code": "int n = 0;\nauto next = [n = 0]() mutable { return ++n; };\nstd::cout << next() << next() << next();",
                    "options": ["123", "000", "111", "Compile error"],
                    "answer": 0,
                    "explanation": "Init-capture creates closure-local state `n=0`; `mutable` allows `operator()` to mutate it across calls, yielding 1, 2, 3."
                },
                {
                    "id": "cpp-m03-q5", "kind": "bug",
                    "question": "Which comparator makes `std::ranges::sort(v, comp)` sort descending?",
                    "options": ["`[](int a, int b) { return a < b; }`", "`std::greater<>{}`", "`std::less<>{}`", "`[](int a, int b) { return a <= b; }`"],
                    "answer": 1,
                    "explanation": "Sort treats the comparator as a 'comes before' relation; greater-than places larger values first. `<=` violates strict weak ordering (UB)."
                }
            ]
        },
        {
            "id": "cpp-04-templates-concepts",
            "order": 24,
            "language": "cpp",
            "module": 4,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M4 · Zero-Cost Templates, C++20 Concepts & `constexpr`",
            "summary": "Monomorphization, `std::integral` concepts, `if constexpr`, and compile-time computation.",
            "body_md": r"""## Module 4 · Zero-Cost Templates, C++20 Concepts & `constexpr`

### 1. Templates & Monomorphization: One Source, Native Code Per Type

A function template is a **recipe** the compiler instantiates separately for each concrete type. `clamp_val<int>` and `clamp_val<double>` become two ordinary functions with direct native instructions — no type erase, no vtable, no runtime branch.

```cpp
#include <iostream>
#include <string>

template <typename T>
T clamp_val(T x, T lo, T hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

int main() {
    std::cout << clamp_val<int>(150, 0, 100) << "\n";
    std::cout << clamp_val<double>(-2.5, 0.0, 1.0) << "\n";
    std::cout << clamp_val<std::string>("zebra", "ant", "mule") << "\n";
    return 0;
}
// Output:
// 100
// 0
// mule
```

What the compiler emits after instantiation:

```text
template source:
  template <typename T> T clamp_val(T x, T lo, T hi) { ... }

instantiated symbols in object file:
  int    clamp_val<int>   (int x,    int lo,    int hi)    -> cmp/cmov native instructions
  double clamp_val<double>(double x, double lo, double hi) -> SSE ucomisd/minsd
  std::string clamp_val<std::string>(...)                  -> calls std::string operator<

Call-site dispatch = DIRECT CALL (statically resolved, inlineable).
No vptr, no type tag, no indirect branch.
```

Templates also power generic data structures (`std::vector<T>`, `std::optional<T>`) and are why C++ containers hold values inline and compile to specialized tight loops.

```cpp
#include <iostream>

template <typename T, int N>
struct FixedBuffer {
    T data[N]{};
    constexpr int size() const { return N; }
    T& operator[](int i) { return data[i]; }
};

int main() {
    FixedBuffer<int, 4> buf;
    for (int i = 0; i < buf.size(); ++i) buf[i] = i * i;
    std::cout << "size=" << buf.size() << " last=" << buf[3] << "\n";
    return 0;
}
// Output:
// size=4 last=9
```

- **Class/struct templates** take type and non-type parameters (`int N`, `std::size_t`).
- **Template argument deduction** lets `clamp_val(150, 0, 100)` deduce `T = int`.
- **Code bloat caution:** each distinct instantiation contributes code size; templates are zero-cost at runtime, not necessarily small at compile time.

### 2. C++20 Concepts: Readable Constraints & Crisp Diagnostics

Before C++20, a template with a bad type produced pages of errors inside standard headers. Concepts declare *named requirements* and check them at the call site.

```cpp
#include <concepts>
#include <iostream>
#include <string>

template <std::integral T>
constexpr T twice(T x) { return x + x; }

template <typename T>
concept Printable = requires(const T& x, std::ostream& os) {
    { os << x } -> std::same_as<std::ostream&>;
};

template <Printable T>
void show(const T& x) { std::cout << "value=" << x << "\n"; }

int main() {
    std::cout << twice(21) << "\n";
    show("phantom");
    show(3.14);
    // twice("nope");  // error: std::string does not satisfy std::integral
    return 0;
}
// Output:
// 42
// value=phantom
// value=3.14
```

How a `requires` expression is checked at compile time:

```text
Concept check for Printable on T = int:
  Step 1: substitute T=int into requires(const int& x, ostream& os)
  Step 2: probe expression "os << x" -> valid? YES, returns ostream&
  Step 3: check return type satisfies std::same_as<std::ostream&> -> YES
  Step 4: concept evaluates to true -> template instantiated

For T = struct NoStream {}:
  Step 2 fails -> constraint false -> compiler prints:
  "NoStream does not satisfy Printable"  (ONE clear line!)
```

Abbreviated function templates make constraints even shorter: `void show(const Printable auto& x)` is shorthand for a constrained template. Use `std::integral`, `std::floating_point`, `std::totally_ordered`, `std::copyable`, `std::movable` from `<concepts>`, and write custom concepts for domain requirements.

| Concept | Header | Satisfied by |
|---|---|---|
| `std::integral<T>` | `<concepts>` | `int`, `long`, `char`, `bool`, `std::size_t` |
| `std::floating_point<T>` | `<concepts>` | `float`, `double`, `long double` |
| `std::same_as<T, U>` | `<concepts>` | Exact same type after cv/ref removal |
| `std::totally_ordered<T>` | `<concepts>` | Types with `<`, `<=`, `>`, `>=`, `==`, `!=` |
| `std::copyable<T>` | `<concepts>` | Regular value types with copy ctor/assign |
| Custom `requires { ... }` | your header | Any expression/type requirement you name |

### 3. `constexpr`, `consteval`, and `if constexpr`: Compile-Time Computation

`constexpr` marks a function or variable *usable* in constant expressions. If all inputs are compile-time constants, the compiler computes the result and embeds it directly in the binary.

```cpp
#include <array>
#include <iostream>

constexpr std::array<int, 8> make_squares() {
    std::array<int, 8> a{};
    for (int i = 0; i < 8; ++i) a[i] = i * i;
    return a;
}

constexpr auto squares = make_squares();   // computed during compilation

consteval int compile_only(int x) {        // MUST be evaluated at compile time
    return x * 10;
}

int main() {
    std::cout << "squares[7]=" << squares[7] << "\n";
    std::cout << "compile_only=" << compile_only(7) << "\n";
    int runtime_n = 9;
    std::cout << "runtime call=" << squares[runtime_n - 2] << "\n";
    return 0;
}
// Output:
// squares[7]=49
// compile_only=70
// runtime call=49
```

`if constexpr` discards one branch at compile time, enabling type-dependent code in generic templates:

```cpp
#include <iostream>
#include <type_traits>

template <typename T>
void describe(T) {
    if constexpr (std::is_integral_v<T>) {
        std::cout << "integral\n";
    } else if constexpr (std::is_floating_point_v<T>) {
        std::cout << "floating\n";
    } else {
        std::cout << "other\n";
    }
}

int main() {
    describe(42);      // int
    describe(3.5);     // double
    describe("text");  // const char*
    return 0;
}
// Output:
// integral
// floating
// other
```

| Keyword | Guaranteed compile-time? | Can take runtime args? | Typical use |
|---|---|---|---|
| `constexpr` variable | Yes | N/A | Precomputed lookup tables |
| `constexpr` function | Only when called in constant context | Yes | Dual compile/runtime helper |
| `consteval` function | Yes, always | No | Enforced compile-time validation |
| `if constexpr` | Branch selection at compile time | Condition must be constant | Template type dispatch |
| `static_assert` | Yes | No | Compile-time invariant checks |

### 4. High-Perf Systems Connection: Compile-Time Tables & Zero-Cost Abstraction

Templates + `constexpr` let you express algorithms generically while still letting the optimizer fold everything. In X-Ray at `-O2`, a `constexpr` CRC lookup table or `make_squares()` loop disappears into `.rodata` bytes loaded with a single indexed `mov`; the initialization loop costs **zero** runtime cycles.

```text
source: constexpr auto squares = make_squares();
binary .rodata:  squares: .long 0, 1, 4, 9, 16, 25, 36, 49
runtime main:    mov eax, DWORD PTR [squares + 28]   ; one instruction!
```

Generic code also produces tight loops because the type is known at compile time: `std::ranges::sort` on `std::vector<int>` compiles direct comparisons (no indirect comparator call) and can auto-vectorize `transform`/`accumulate` passes.

> **Famous Trap + Official Fix** — Assuming `constexpr int f(int)` always runs at compile time. When called with a runtime argument (`f(user_input)`), it is an ordinary runtime function call; using its result where a constant is required (array size, `static_assert`, template arg) fails to compile.
>
> **Official Fix:** Use `consteval` when compile-time evaluation is mandatory, and prove invariants with `static_assert(f(10) == 55);`. When an API must accept runtime values, keep `constexpr` (dual-use) and document that constant evaluation is an optimization, not a runtime guarantee.

> **Famous Trap + Official Fix** — Writing `if (sizeof(T) == 4) { ... }` inside a template instead of `if constexpr`: both branches still compile for every `T`, so type-specific operations fail or waste code.
>
> **Official Fix:** Use `if constexpr` so the untaken branch is discarded before type checking; pair with `std::is_integral_v`/concepts for clean dispatch.

> **Famous Trap + Official Fix** — Passing heavy types by value through template wrappers (`template <class T> void f(T x)`) causes hidden copies when callers pass `std::string` or `std::vector`.
>
> **Official Fix:** Take forwarding references `template <class T> void f(T&& x)` with `std::forward<T>(x)` when perfect forwarding is intended, or `const T&` for read-only use. Add concepts (`std::copyable`, `std::ranges::contiguous_range`) to make constraints explicit.

Summary checklist for this module: `std::integral`, `std::floating_point`, `std::same_as`, `requires`, `constexpr`, `consteval`, `if constexpr`, `static_assert`, `std::array`, and `std::is_integral_v`. Prefer concepts over SFINAE (`std::enable_if`) in all new C++20 code.
""",
            "builtins": [
                {"name": "std::integral / floating_point", "signature": "template <std::integral T>", "summary": "Standard C++20 concepts in <concepts> constraining template parameters cleanly."},
                {"name": "requires expression", "signature": "requires(T a) { a + a; }", "summary": "Compile-time boolean probe for valid operations and return-type constraints."},
                {"name": "constexpr / consteval", "signature": "constexpr auto table = build(); consteval int f(int);", "summary": "Compile-time evaluation; consteval enforces evaluation at compile time."},
                {"name": "if constexpr", "signature": "if constexpr (std::is_integral_v<T>) { ... }", "summary": "Compile-time branch selection that discards the untaken branch."},
                {"name": "static_assert", "signature": "static_assert(sizeof(void*) == 8, \"64-bit only\");", "summary": "Fails compilation with a readable message when a constant condition is false."},
                {"name": "std::is_integral_v", "signature": "std::is_integral_v<T>", "summary": "Type trait from <type_traits> used for compile-time type categorization."},
                {"name": "std::array<T, N>", "signature": "constexpr std::array<int, 4> a{1,2,3,4};", "summary": "Fixed-size stack array usable in constexpr tables."},
                {"name": "std::same_as", "signature": "template <typename A, typename B> concept Same = std::same_as<A, B>;", "summary": "Concept checking two types are identical after cv/ref normalization."}
            ],
            "starter": r"""#include <array>
#include <concepts>
#include <iostream>

template <std::integral T>
constexpr T clamp_val(T x, T lo, T hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

constexpr std::array<int, 5> make_table() {
    std::array<int, 5> t{};
    for (int i = 0; i < 5; ++i) t[i] = clamp_val(i * 30, 0, 100);
    return t;
}

int main() {
    constexpr auto table = make_table();
    static_assert(clamp_val(150, 0, 100) == 100);
    std::cout << "compile-time=" << table[4]
              << " runtime=" << clamp_val(-5, 0, 100)
              << " max_members=" << sizeof(table) / sizeof(table[0]) << "\n";
    return 0;
}
""",
            "quiz": [
                {
                    "id": "cpp-m04-q1", "kind": "concept",
                    "question": "Why are C++ templates called 'zero-cost abstractions' compared to virtual interfaces?",
                    "options": ["They don't need a compiler", "The compiler monomorphizes per type at compile time, enabling full inlining with no vtable dispatch", "They use less disk space", "They run on the GPU"],
                    "answer": 1,
                    "explanation": "Compile-time instantiation eliminates indirect virtual calls and lets the optimizer inline across boundaries."
                },
                {
                    "id": "cpp-m04-q2", "kind": "concept",
                    "question": "What does `if constexpr (cond)` do that a normal `if (cond)` does not?",
                    "options": ["Runs in parallel", "Discards the untaken branch at compile time so invalid operations for other types don't fail compilation", "Caches the condition", "Throws on false"],
                    "answer": 1,
                    "explanation": "In generic templates, `if constexpr` prevents compiling type-incompatible branches."
                },
                {
                    "id": "cpp-m04-q3", "kind": "concept",
                    "question": "What problem do C++20 Concepts solve?",
                    "options": ["Garbage collection", "Clear, readable compile-time constraints on template type parameters", "Network I/O", "Dynamic linking"],
                    "answer": 1,
                    "explanation": "Concepts check type requirements at the call site instead of failing deep inside template internals."
                },
                {
                    "id": "cpp-m04-q4", "kind": "predict",
                    "question": "What does this print?",
                    "code": "constexpr int fact(int n) { return n <= 1 ? 1 : n * fact(n - 1); }\nint main() { int x = 5; std::cout << fact(x) << ' ' << fact(4); }",
                    "options": ["120 24", "Compile error because x is not constexpr", "24 24", "Undefined behavior"],
                    "answer": 0,
                    "explanation": "A `constexpr` function can be called at runtime with runtime arguments; `fact(4)` is additionally foldable at compile time."
                },
                {
                    "id": "cpp-m04-q5", "kind": "bug",
                    "question": "Why does `template <typename T> void log(T x)` cause unnecessary copies for `std::string` callers?",
                    "options": ["Because `T` is always deduced as `std::string*`", "Because `T` deduces to `std::string` and `x` is taken by value, copying the argument", "Because templates cannot handle strings", "Because `log` is implicitly virtual"],
                    "answer": 1,
                    "explanation": "Use `const T&` for read-only logging or `T&&` forwarding reference with `std::forward` when ownership may be moved."
                }
            ]
        },
        {
            "id": "cpp-05-move-semantics",
            "order": 25,
            "language": "cpp",
            "module": 5,
            "day": 2,
            "sprint_minutes": 35,
            "title": "M5 · Move Semantics, Rvalues & Eliminating Hidden Copies",
            "summary": "Lvalues vs rvalues (`T&&`), `std::move` (just a cast!), NRVO, and Rule of Zero/Five.",
            "body_md": r"""## Module 5 · Move Semantics, Rvalues & Eliminating Hidden Copies

### 1. Value Categories & Why Copying a String Hurts

Every expression in C++ is either an **lvalue** (has a name/identity, can be assigned to) or an **rvalue** (a temporary or result of `std::move`). Copying an owning buffer allocates new memory and `memcpy`s every byte; moving just steals the pointer and sets the source to empty.

```cpp
#include <iostream>
#include <string>
#include <utility>

int main() {
    std::string card = "TAKE YOUR HEART — PHANTOM FORGE 2026"; // longer than SSO (15)
    const char* before = card.data();

    std::string copied = card;           // deep copy: new buffer + memcpy
    std::cout << "copy same buffer? " << (copied.data() == before) << "\n";

    std::string moved = std::move(card); // steal pointer, O(1)
    std::cout << "move same buffer? " << (moved.data() == before) << "\n";
    std::cout << "moved=" << moved << " | old size=" << card.size() << "\n";
    return 0;
}
// Output:
// copy same buffer? 0
// move same buffer? 1
// moved=TAKE YOUR HEART — PHANTOM FORGE 2026 | old size=0
```

Step-by-step heap picture:

```text
After copy:
  card   [SSO/ptr=0xA000 | size=36 | cap=36] --+
  copied [SSO/ptr=0xB000 | size=36 | cap=36] --+--> both point to DIFFERENT buffers
  heap 0xA000: "TAKE YOUR HEART — PHANTOM FORGE 2026"
  heap 0xB000: "TAKE YOUR HEART — PHANTOM FORGE 2026"   (O(n) allocated + copied)

After move (std::move(card)):
  card   [ptr=nullptr | size=0 | cap=0]      (valid but unspecified state)
  moved  [ptr=0xA000 | size=36 | cap=36] --> heap 0xA000 (SAME buffer, 0 bytes copied)
```

**Critical truth:** `std::move(x)` does **not** move anything. It is a compile-time cast `static_cast<T&&>(x)` that tells overload resolution "bind to a move constructor/assignment — stealing is allowed."

| Expression | Value category | Can bind to `T&`? | Can bind to `T&&`? |
|---|---|---|---|
| Named variable `x` | lvalue | Yes | No (use `std::move(x)`) |
| `x + 1` / temporary | rvalue (prvalue) | No | Yes |
| `std::move(x)` | rvalue (xvalue) | No | Yes |
| `std::string{"hi"}` | rvalue | No | Yes |
| `const int&` parameter | lvalue | Yes | No |

### 2. Writing Move Constructors & Move Assignment with `std::exchange`

A move constructor steals resources from a temporary source, leaving the source in a valid-but-empty state. Move assignment must also handle self-assignment and release any resource it currently owns.

```cpp
#include <algorithm>
#include <cstddef>
#include <iostream>
#include <utility>

class Buffer {
    double* data_ = nullptr;
    std::size_t size_ = 0;
public:
    explicit Buffer(std::size_t n) : data_(new double[n]{}), size_(n) {
        std::cout << "alloc " << size_ << "\n";
    }
    Buffer(const Buffer& other) : data_(new double[other.size_]), size_(other.size_) {
        std::copy(other.data_, other.data_ + size_, data_);
        std::cout << "copy " << size_ << "\n";
    }
    Buffer(Buffer&& other) noexcept
        : data_(std::exchange(other.data_, nullptr)),
          size_(std::exchange(other.size_, 0)) {
        std::cout << "move " << size_ << "\n";
    }
    Buffer& operator=(Buffer&& other) noexcept {
        if (this != &other) {
            delete[] data_;
            data_ = std::exchange(other.data_, nullptr);
            size_ = std::exchange(other.size_, 0);
        }
        return *this;
    }
    ~Buffer() { delete[] data_; }
    std::size_t size() const { return size_; }
};

int main() {
    Buffer a(4);
    Buffer b(std::move(a));       // move constructor
    Buffer c(2);
    c = std::move(b);             // move assignment, frees c's old storage
    std::cout << "a=" << a.size() << " b=" << b.size() << " c=" << c.size() << "\n";
    return 0;
}
// Output:
// alloc 4
// move 4
// alloc 2
// move 4
// a=0 b=0 c=4
```

Why **`noexcept` matters**: `std::vector` reallocates by moving elements if the move constructor is `noexcept`, otherwise it copies them to preserve the strong exception guarantee. A missing `noexcept` can silently turn every vector growth into O(n) deep copies.

```text
std::vector<Buffer> reallocation with noexcept move:  relocates pointers only (fast)
std::vector<Buffer> reallocation without noexcept:    copies every Buffer (slow, safe)
```

### 3. Copy Elision, NRVO, and Return Values

Returning a local by **name** lets the compiler construct it directly in the caller's storage — **Named Return Value Optimization (NRVO)** — zero copies, zero moves.

```cpp
#include <iostream>
#include <string>

struct Tracked {
    std::string name;
    explicit Tracked(std::string n) : name(std::move(n)) { std::cout << "ctor " << name << "\n"; }
    Tracked(const Tracked& o) : name(o.name) { std::cout << "copy " << name << "\n"; }
    Tracked(Tracked&& o) noexcept : name(std::move(o.name)) { std::cout << "move " << name << "\n"; }
};

Tracked good() { Tracked t("good"); return t; }            // NRVO eligible
Tracked bad()  { Tracked t("bad");  return std::move(t); } // NRVO disabled -> move

int main() {
    std::cout << "--- good ---\n";
    Tracked a = good();
    std::cout << "--- bad ---\n";
    Tracked b = bad();
    std::cout << "done " << a.name << " " << b.name << "\n";
    return 0;
}
// Output:
// --- good ---
// ctor good
// --- bad ---
// ctor bad
// move bad
// done good bad
```

Compare the generated object lifetime:

```text
NRVO (return t):
  caller reserved slot for result
  good():  constructs "t" DIRECTLY in caller's slot       -> 0 copy, 0 move

return std::move(t):
  caller reserved slot for result
  good():  constructs local t on stack
           move-constructs result from t (calls move ctor) -> 1 move, NRVO defeated
```

C++17 also guarantees copy elision for prvalues: `return Tracked("x");` constructs straight into the destination.

| Special member | Generated by default? | Signature |
|---|---|---|
| Destructor | Yes (empty) | `~T()` |
| Copy constructor | Yes (memberwise) | `T(const T&)` |
| Copy assignment | Yes (memberwise) | `T& operator=(const T&)` |
| Move constructor | Yes **unless** custom dtor/copy exists | `T(T&&) noexcept` |
| Move assignment | Yes **unless** custom dtor/copy exists | `T& operator=(T&&) noexcept` |

### 4. High-Perf Systems Connection: Rule of Zero & Move-Aware Containers

The **Rule of Zero** says: if your class only holds RAII members (`std::vector`, `std::string`, `std::unique_ptr`), write **no** destructor/copy/move at all — the compiler-generated special members are correct and optimal. Only write the Rule of Five when you manually own a raw resource.

When you must write them, follow **Rule of Five**: declare destructor, copy ctor, copy assign, move ctor, move assign together; mark moves `noexcept`; use `std::exchange` to null out stolen handles.

```cpp
#include <iostream>
#include <string>
#include <utility>
#include <vector>

int main() {
    std::vector<std::string> names;
    names.reserve(3);
    std::string tmp = "phantom";
    names.push_back(std::move(tmp));         // no copy of the heap buffer
    names.emplace_back(20, 'x');             // constructed in place
    std::cout << "size=" << names.size() << " first=" << names[0]
              << " tmp_empty=" << tmp.empty() << "\n";
    return 0;
}
// Output:
// size=2 first=phantom tmp_empty=1
```

`emplace_back(args...)` constructs the element directly inside vector storage, avoiding even the move constructor. `reserve` prevents reallocation, and moving elements into `push_back` transfers existing heap buffers instead of duplicating them.

> **Famous Trap + Official Fix** — Writing `return std::move(local);` in a function returning by value. This casts the named local to an rvalue, which **prevents NRVO** and forces an extra move (and can pessimize code when the type is not movable cheaply).
>
> **Official Fix:** Simply write `return local;`. The standard permits NRVO and, even if NRVO is not applied, implicitly treats `local` as an rvalue in return statements (implicit move). Reserve explicit `std::move` for moving *into* parameters/members or between existing objects, not for return values.

> **Famous Trap + Official Fix** — Using a moved-from object as if it still held its value: `std::string s = std::move(other); std::cout << other;` — moved-from objects are **valid but unspecified**, so depending on their content is a logic bug.
>
> **Official Fix:** After `std::move(x)`, either reassign `x` before further reads or never read it again. If you write your own move operations, leave the source in a documented empty state (e.g., `nullptr`/`0`).

> **Famous Trap + Official Fix** — Calling `std::move` on a `const` object silently **copies** instead: `const std::string s = "data"; auto t = std::move(s);` binds to `T(const T&)` because a `const T&&` cannot bind to `T&&`.
>
> **Official Fix:** Only move from non-const objects you own; `std::move` on a `const` variable is a no-op cast to `const T&&` that selects the copy constructor.

Move-related standard library tools to recognize: `std::move`, `std::forward<T>`, `std::exchange`, `std::swap`, `std::declval`, `std::is_nothrow_move_constructible_v`, `std::vector::emplace_back`, `std::make_move_iterator`, and `std::move_if_noexcept` (what `std::vector` uses internally). Mastering value categories lets you read modern C++ API signatures such as `void set_name(std::string name)` (take by value, then `std::move` into the member) with confidence.
""",
            "builtins": [
                {"name": "std::move", "signature": "auto b = std::move(a);", "summary": "Zero-cost cast to an rvalue reference enabling move constructor/assignment."},
                {"name": "std::forward<T>", "signature": "std::forward<T>(arg)", "summary": "Preserves lvalue/rvalue category inside forwarding templates."},
                {"name": "std::exchange", "signature": "std::exchange(ptr, nullptr)", "summary": "Replaces a value and returns its old value — ideal for writing noexcept move constructors."},
                {"name": "std::make_move_iterator", "signature": "std::move(v.begin(), v.end(), std::make_move_iterator(out));", "summary": "Wraps iterators so algorithms move elements instead of copying them."},
                {"name": "std::move_if_noexcept", "signature": "auto&& r = std::move_if_noexcept(x);", "summary": "Moves only if the move constructor is noexcept, otherwise copies."},
                {"name": "std::is_nothrow_move_constructible_v", "signature": "static_assert(std::is_nothrow_move_constructible_v<T>);", "summary": "Type trait checking whether a type's move constructor is noexcept."},
                {"name": "std::declval<T>", "signature": "decltype(std::declval<T>() + std::declval<T>())", "summary": "Produces an unevaluated expression of type T for compile-time trait checks."}
            ],
            "starter": r"""#include <iostream>
#include <string>
#include <utility>
#include <vector>

struct Tracked {
    std::string name;
    explicit Tracked(std::string n) : name(std::move(n)) {}
    Tracked(const Tracked& o) : name(o.name) { std::cout << "copy\n"; }
    Tracked(Tracked&& o) noexcept : name(std::move(o.name)) { std::cout << "move\n"; }
};

Tracked make_card() {
    Tracked t("PHANTOM-FORGE-CARD-2026");
    return t; // NRVO: no copy, no move
}

int main() {
    std::string card = "TAKE YOUR HEART — PHANTOM FORGE";
    const char* before = card.data();
    std::string moved = std::move(card);
    std::cout << "Moved: " << moved << "\n"
              << "Same heap buffer? " << (before == moved.data() ? "YES (O(1) steal!)" : "NO")
              << " | old size=" << card.size() << "\n";
    std::cout << "make_card: ";
    Tracked c = make_card();
    std::cout << c.name << "\n";
    return 0;
}
""",
            "quiz": [
                {
                    "id": "cpp-m05-q1", "kind": "concept",
                    "question": "What does `std::move(x)` actually execute at runtime?",
                    "options": ["Calls `memcpy`", "Nothing — it is a zero-cost compile-time cast to an rvalue reference `T&&`", "Frees `x` immediately", "Zeroes all bytes of `x`"],
                    "answer": 1,
                    "explanation": "`std::move` only casts to `T&&`; the actual stealing happens when a move constructor/assignment consumes that rvalue."
                },
                {
                    "id": "cpp-m05-q2", "kind": "bug",
                    "question": "Why should you write `return result;` instead of `return std::move(result);` for a local variable?",
                    "options": ["`return std::move(result)` prevents NRVO (copy elision)", "It won't compile", "It leaks memory", "It copies twice"],
                    "answer": 0,
                    "explanation": "Returning a local by name enables zero-copy NRVO (and falls back to implicit move automatically)."
                },
                {
                    "id": "cpp-m05-q3", "kind": "concept",
                    "question": "What is the state of a `std::string` after being moved-from?",
                    "options": ["Destroying it crashes", "Valid but unspecified — safe to destroy or reassign, don't assume its contents", "Always equal to the moved copy", "Converted to `nullptr`"],
                    "answer": 1,
                    "explanation": "Standard library moved-from objects remain in a valid, destructible, reassignable state."
                },
                {
                    "id": "cpp-m05-q4", "kind": "predict",
                    "question": "What does this print?",
                    "code": "const std::string s = \"phantom\";\nauto t = std::move(s);\nstd::cout << (t.size() == s.size()) << ' ' << s;",
                    "options": ["1 phantom", "0 ", "Compile error", "Undefined behavior"],
                    "answer": 0,
                    "explanation": "`std::move(s)` produces `const std::string&&`, which cannot bind to `T&&`; the copy constructor runs, so `s` still holds \"phantom\"."
                },
                {
                    "id": "cpp-m05-q5", "kind": "concept",
                    "question": "Why must move constructors usually be marked `noexcept`?",
                    "options": ["Otherwise they are illegal C++", "So containers like `std::vector` use moves instead of copies during reallocation, preserving the strong exception guarantee", "To make `std::move` compile", "To disable copy elision"],
                    "answer": 1,
                    "explanation": "`std::vector` falls back to copying on growth if a move could throw, because copying preserves the original elements if an exception occurs."
                }
            ]
        },
        {
            "id": "cpp-06-oop-vtables",
            "order": 26,
            "language": "cpp",
            "module": 6,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M6 · Inheritance, Virtual Tables, `override` & Static Polymorphism",
            "summary": "Vtable pointer (`vptr`), mandatory `virtual ~Base()`, object slicing trap, and `std::variant` vs OOP.",
            "body_md": r"""## Module 6 · Inheritance, Virtual Tables, `override` & Static Polymorphism

### 1. Vtables in Memory: How Virtual Dispatch Actually Works

When a class declares its first `virtual` function, the compiler adds a hidden **vptr** (8 bytes on x86-64) to every instance and emits one static **vtable** per class containing function pointers.

```cpp
#include <iostream>
#include <memory>

struct Pass {
    virtual ~Pass() = default;
    virtual const char* name() const = 0;
    virtual int cost() const { return 1; }
};

struct Lexer final : Pass {
    const char* name() const override { return "Lexer"; }
    int cost() const override { return 3; }
};

struct CodeGen final : Pass {
    const char* name() const override { return "CodeGen"; }
    int cost() const override { return 7; }
};

int main() {
    std::unique_ptr<Pass> p = std::make_unique<CodeGen>();
    std::cout << p->name() << " cost=" << p->cost() << " sizeof(Pass*)=" << sizeof(Pass*) << "\n";
    return 0;
}
// Output:
// CodeGen cost=7 sizeof(Pass*)=8
```

Step-by-step virtual dispatch for `p->name()`:

```text
Object on heap:
  p --> [ vptr = &CodeGen_vtable | (no data members) ]

CodeGen_vtable (static, one copy in .rodata for the whole program):
  slot 0: &CodeGen::~CodeGen() (complete object destructor)
  slot 1: &CodeGen::name()     (returns "CodeGen")
  slot 2: &CodeGen::cost()     (returns 7)

Call p->name():
  Step 1: load vptr from object               mov rax, [p]
  Step 2: load slot 1 from vtable             mov rax, [rax + 8]
  Step 3: indirect call through function ptr  call rax
  Step 4: function returns "CodeGen"
```

Because the vptr is per-object and the table is per-class, each polymorphic object pays 8 bytes; each virtual call pays a pointer load + indirect branch. The compiler often devirtualizes when the dynamic type is known (`final`, direct object, LTO).

| Cost | Non-virtual method | Virtual method |
|---|---|---|
| Object size | No extra bytes | +1 vptr (8 bytes on 64-bit) |
| Call instruction | Direct `call` (inlinable) | Load vptr, load slot, indirect `call` |
| Inlining | Yes | Usually blocked |
| Binary size | One function | Vtable entries per class |

### 2. Safe Polymorphism: Virtual Destructors, `override`, and Slicing

Three rules prevent virtually every classic C++ OOP bug:

1. **Any polymorphic base must have `virtual ~Base() = default;`** otherwise deleting through `Base*` skips derived destructors (undefined behavior + leaks).
2. **Mark overrides `override`** so a signature typo (missing `const`, wrong ref qualifier) fails to compile instead of silently creating a new non-overriding function.
3. **Never store polymorphic objects by value** — pass/store via `Base&`/`Base*`/`std::unique_ptr<Base>`, or you get **object slicing**.

```cpp
#include <iostream>
#include <memory>
#include <vector>

struct Shape {
    virtual ~Shape() = default;
    virtual double area() const = 0;
};
struct Rect : Shape {
    double w, h;
    Rect(double w_, double h_) : w(w_), h(h_) {}
    double area() const override { return w * h; }
};
struct Circle : Shape {
    double r;
    explicit Circle(double r_) : r(r_) {}
    double area() const override { return 3.14159 * r * r; }
};

double total_area(const std::vector<std::unique_ptr<Shape>>& shapes) {
    double sum = 0;
    for (const auto& s : shapes) sum += s->area();
    return sum;
}

int main() {
    std::vector<std::unique_ptr<Shape>> shapes;
    shapes.push_back(std::make_unique<Rect>(2, 3));
    shapes.push_back(std::make_unique<Circle>(1));
    std::cout << "total=" << total_area(shapes) << "\n";
    return 0;
}
// Output:
// total=9.14159
```

What slicing does when it compiles (Base not abstract):

```text
struct Base { int a; virtual void f() const { puts("Base"); } };
struct Derived : Base { int b; void f() const override { puts("Derived"); } };

std::vector<Base> v;
v.push_back(Derived{});

v[0] layout:  [ vptr -> Base::vtable | a ]     <-- Derived's `b` chopped off!
call v[0].f() -> prints "Base"                 <-- static type Base, no Derived::f
```

### 3. Static Polymorphism: CRTP, Concepts & `std::variant`

When dispatch known at compile time is possible, prefer static polymorphism: templates/concepts and `std::variant` avoid per-object vptr overhead and permit inlining.

```cpp
#include <iostream>
#include <variant>

template <typename Derived>
struct RenderPass {
    void run() const { static_cast<const Derived*>(this)->execute(); }
};
struct ShadowPass : RenderPass<ShadowPass> {
    void execute() const { std::cout << "shadow pass\n"; }
};
struct BloomPass : RenderPass<BloomPass> {
    void execute() const { std::cout << "bloom pass\n"; }
};

using Value = std::variant<int, double>;
struct Printer {
    void operator()(int x) const { std::cout << "int:" << x << "\n"; }
    void operator()(double x) const { std::cout << "double:" << x << "\n"; }
};

int main() {
    ShadowPass s;
    s.run();                          // static dispatch, inlined (CRTP)
    Value v = 3.5;
    std::visit(Printer{}, v);         // closed-set dispatch via std::variant
    return 0;
}
// Output:
// shadow pass
// double:3.5
```

CRTP ("Curiously Recurring Template Pattern") passes the derived class as a template argument to the base, so `static_cast<Derived*>(this)` resolves at compile time with no vtable.

| Approach | Dispatch time | Object overhead | Extensible at runtime? | Best for |
|---|---|---|---|---|
| Virtual functions | Runtime (vtable) | vptr per object | Yes (open hierarchy) | Plugins, user-defined derived types |
| CRTP | Compile time | Zero | No (closed at compile time) | Hot-loop mixins, fluent builders |
| `std::variant` + `visit` | Compile time dispatch, runtime tag | max alternative + tag | No (closed type list) | AST nodes, protocol messages, parsers |
| Concepts/templates | Compile time | Zero | Yes (duck typing) | Algorithms, zero-cost interfaces |

### 4. High-Perf Systems Connection: Devirtualization & Hot-Loop Dispatch

A virtual call in an inner loop prevents inlining and costs an indirect branch (potentially mispredicted). Compilers can devirtualize when the concrete type is visible or the class/method is marked `final`; otherwise, batch work per type to keep branches predictable.

```text
Hot loop with virtual call:
  for each entity: call entity->update()    -> indirect branch per entity (predictor pressure)

Type-batched / variant-visit loop:
  for each EntityVariant: visit(...)        -> branch on small tag, body inlined
  or sort entities by type and run tight typed loops
```

Marking `struct CodeGen final : Pass` lets the compiler know `CodeGen` cannot be subclassed and inline `CodeGen::name()` through a `CodeGen*`. Passing `Base&` to a small always-inlined helper also lets the optimizer inline the whole function and hoist the vptr load out of loops.

> **Famous Trap + Official Fix** — Deleting a derived object through a base pointer whose destructor is **not virtual**: `Base* p = new Derived(); delete p;` is undefined behavior; `~Derived` never runs, leaking every derived resource (buffers, locks, smart pointers).
>
> **Official Fix:** Add `virtual ~Base() = default;` to every polymorphic base class. In modern code, own polymorphic objects with `std::unique_ptr<Base>` created via `std::make_unique<Derived>()` so the correct deleter and destructor are always invoked.

> **Famous Trap + Official Fix** — Assigning a `Derived` to a `Base` **by value** (`Base b = Derived{};` or storing into `std::vector<Base>`) silently slices off derived members and virtual overrides.
>
> **Official Fix:** Store polymorphic objects behind references or smart pointers (`std::vector<std::unique_ptr<Base>>`), or replace the hierarchy with `std::variant<DerivedA, DerivedB>` when the closed set of types is known.

> **Famous Trap + Official Fix** — Calling a virtual function from a base constructor/destructor dispatches to the base version, not the derived override (the derived subobject isn't constructed/destroyed yet).
>
> **Official Fix:** Do not call virtual methods from constructors/destructors; use a two-phase `init()` or pass configuration explicitly, and document the rule in base classes.

Useful related tools: `dynamic_cast<T*>` for checked downcasts (requires polymorphic base, returns `nullptr` on mismatch for pointers), `typeid` for RTTI, `std::variant`/`std::visit` for closed sum types, and concepts for compile-time interfaces. Prefer the weakest mechanism that fits: free functions and templates first, `variant` for closed sets, virtual inheritance only for true runtime plugin boundaries.
""",
            "builtins": [
                {"name": "virtual / override / final", "signature": "void tick() override final;", "summary": "Explicit polymorphic dispatch; `final` enables compiler devirtualization."},
                {"name": "virtual ~Base() = default", "signature": "virtual ~Node() = default;", "summary": "Guarantees derived destructors run through base pointers."},
                {"name": "std::unique_ptr<Base>", "signature": "std::vector<std::unique_ptr<Base>> v;", "summary": "RAII polymorphic ownership without slicing or manual deletes."},
                {"name": "dynamic_cast<T*>", "signature": "if (auto* d = dynamic_cast<Derived*>(base_ptr)) { ... }", "summary": "Checked runtime downcast; returns nullptr on failure for pointer targets."},
                {"name": "std::variant + std::visit", "signature": "std::visit(visitor, variant_value);", "summary": "Closed-set static polymorphism with inline-friendly dispatch."},
                {"name": "std::make_unique<Derived>", "signature": "auto p = std::make_unique<Derived>(args...);", "summary": "Exception-safe construction of derived objects owned through a base smart pointer."},
                {"name": "typeid / std::type_info", "signature": "const std::type_info& ti = typeid(*ptr);", "summary": "RTTI type identification available for polymorphic types."}
            ],
            "starter": r"""#include <iostream>
#include <memory>
#include <vector>

struct Pass {
    virtual ~Pass() = default;
    virtual const char* name() const = 0;
    virtual int cost() const { return 1; }
};
struct Lexer final : Pass {
    const char* name() const override { return "Lexer"; }
    int cost() const override { return 2; }
};
struct CodeGen final : Pass {
    const char* name() const override { return "CodeGen"; }
    int cost() const override { return 5; }
};

int main() {
    std::vector<std::unique_ptr<Pass>> passes;
    passes.push_back(std::make_unique<Lexer>());
    passes.push_back(std::make_unique<CodeGen>());
    int total = 0;
    for (const auto& p : passes) {
        total += p->cost();
        std::cout << "Running pass: " << p->name() << " (cost=" << p->cost() << ")\n";
    }
    std::cout << "total cost=" << total << "\n";
    return 0;
}
""",
            "quiz": [
                {
                    "id": "cpp-m06-q1", "kind": "bug",
                    "question": "What happens when you `delete` a `Derived` object through a `Base*` whose destructor is NOT `virtual`?",
                    "options": ["Everything cleans up normally", "Undefined Behavior (Derived destructor never runs, leaking derived resources)", "Compile error", "Throws std::bad_cast"],
                    "answer": 1,
                    "explanation": "Polymorphic base classes MUST declare a `virtual` destructor."
                },
                {
                    "id": "cpp-m06-q2", "kind": "concept",
                    "question": "What is 'object slicing' in C++?",
                    "options": ["Using std::span", "Assigning/passing a Derived object by value to a Base parameter, silently chopping off Derived members", "Splitting a string", "Aligning a struct"],
                    "answer": 1,
                    "explanation": "Passing or storing polymorphic types by value copies only the `Base` subobject."
                },
                {
                    "id": "cpp-m06-q3", "kind": "concept",
                    "question": "What extra memory overhead does adding the first `virtual` function add to a class instance on x86-64?",
                    "options": ["0 bytes", "8 bytes for the hidden `vptr` pointer", "64 bytes per virtual method", "4 bytes per field"],
                    "answer": 1,
                    "explanation": "Each polymorphic object stores one `vptr` (8 bytes on 64-bit) pointing to the shared class vtable."
                },
                {
                    "id": "cpp-m06-q4", "kind": "predict",
                    "question": "What does this code print?",
                    "code": "struct A { virtual const char* who() const { return \"A\"; } };\nstruct B : A { const char* who() const override { return \"B\"; } };\nvoid show(A a) { std::cout << a.who(); }\nint main() { B b; show(b); }",
                    "options": ["B", "A", "Compile error", "Undefined behavior"],
                    "answer": 1,
                    "explanation": "`show` takes `A` by value, slicing the `B` subobject; dynamic type inside `show` is `A`."
                },
                {
                    "id": "cpp-m06-q5", "kind": "bug",
                    "question": "Why is `void run() const override;` not called when the base declares `void run();` (non-const)?",
                    "options": ["Because `override` is optional", "Different const qualification means a different signature; with `override` the compiler rejects it as not overriding", "Because `final` is missing", "Because the method is private"],
                    "answer": 1,
                    "explanation": "Top-level cv qualification is part of the member function's signature; `override` turns this silent bug into a compile-time error."
                }
            ]
        },
        {
            "id": "cpp-07-optional-variant",
            "order": 27,
            "language": "cpp",
            "module": 7,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M7 · Algebraic Types: `std::optional`, `std::variant` & Structured Bindings",
            "summary": "Null-safe `optional<T>`, type-safe sum types (`variant` + `visit`), and `auto [a, b]` bindings.",
            "body_md": r"""## Module 7 · Algebraic Types: `std::optional`, `std::variant` & Structured Bindings

### 1. `std::optional<T>`: Inline Nullable Values Without Heap Allocation

`std::optional<T>` stores either an engaged `T` or nothing (`std::nullopt`) **inline** in its own storage, plus a boolean-ish engaged flag. It replaces magic sentinels like `-1`, `nullptr`, or `""` for "may have no result".

```cpp
#include <iostream>
#include <optional>
#include <string>

std::optional<int> parse_port(int p) {
    if (p < 1 || p > 65535) return std::nullopt;
    return p;
}

std::optional<std::string> find_user(int id) {
    if (id == 7) return std::string("joker");
    return {};
}

int main() {
    auto port = parse_port(4317);
    auto bad  = parse_port(70000);
    std::cout << "port=" << port.value_or(8080)
              << " bad_has=" << bad.has_value()
              << " fallback=" << bad.value_or(8080) << "\n";
    if (auto user = find_user(7)) std::cout << "user=" << *user << " len=" << user->size() << "\n";
    return 0;
}
// Output:
// port=4317 bad_has=0 fallback=8080
// user=joker len=5
```

Memory layout on the stack (conceptual):

```text
std::optional<int> port (sizeof ~8 bytes):
  +--------+-------------+
  | flag=1 |  storage=4317 |   <- int stored INLINE, no heap
  +--------+-------------+
std::optional<std::string> user (inline string object ~32 bytes):
  +--------+---------------------------+
  | flag=1 | storage: "joker" (SSO)    |   <- string object itself inline
  +--------+---------------------------+

bad = std::nullopt:
  +--------+-------------+
  | flag=0 |  (uninitialized storage - never read!) |
  +--------+-------------+
```

| Member | Behavior |
|---|---|
| `has_value()` / `operator bool` | True iff engaged |
| `value()` | Returns `T&` or throws `std::bad_optional_access` |
| `value_or(fallback)` | Returns contained value or the fallback |
| `*opt` / `opt->member` | Direct access — **UB if empty** |
| `reset()` | Destroys contained value, becomes empty |
| `emplace(args...)` | Constructs a new value in place |

```cpp
#include <iostream>
#include <optional>
#include <string>

int main() {
    std::optional<std::string> name;
    name.emplace(3, 'x');              // constructs "xxx" in place
    std::cout << "has=" << name.has_value() << " value=" << *name << "\n";
    name.reset();
    std::cout << "after reset has=" << name.has_value() << " fallback=" << name.value_or("anon") << "\n";
    return 0;
}
// Output:
// has=1 value=xxx
// after reset has=0 fallback=anon
```

### 2. `std::variant<A, B, C>`: Type-Safe Tagged Unions

A raw C `union` does not know which member is active and does not run constructors/destructors. `std::variant` adds a runtime **index tag** and guarantees correct lifetime management plus checked access.

```cpp
#include <iostream>
#include <string>
#include <variant>

using Value = std::variant<int, double, std::string>;

int main() {
    Value v = std::string("Phantom");
    std::cout << "index=" << v.index() << " holds_string=" << std::holds_alternative<std::string>(v) << "\n";

    v = 42;
    std::cout << "index=" << v.index() << " int=" << std::get<int>(v) << "\n";

    v = 3.14;
    std::cout << "double=" << std::get<double>(v) << "\n";
    return 0;
}
// Output:
// index=2 holds_string=1
// index=0 int=42
// double=3.14
```

How the variant object looks in memory:

```text
std::variant<int, double, std::string> v:
  size = max(sizeof(int), sizeof(double), sizeof(std::string)) + tag + padding
  +------+-----------------------------+
  | tag  | storage (largest alternative) |
  +------+-----------------------------+
  tag=2 -> active member is std::string, storage holds std::string object
  assign v = 42:
    1. destroy active std::string (runs its destructor!)
    2. tag = 0
    3. construct int 42 in storage slot
```

`std::get<Index>` / `std::get<Type>` throws `std::bad_variant_access` on mismatch; `std::get_if` returns a pointer or `nullptr` without throwing.

```cpp
#include <iostream>
#include <string>
#include <variant>

using Value = std::variant<int, double, std::string>;

int main() {
    Value v = 7;
    if (auto* pi = std::get_if<int>(&v)) {
        std::cout << "got int " << *pi << "\n";
    }
    if (auto* ps = std::get_if<std::string>(&v)) {
        std::cout << "unreachable\n";
    } else {
        std::cout << "no string in v\n";
    }
    return 0;
}
// Output:
// got int 7
// no string in v
```

### 3. `std::visit`, Exhaustive Matching & Structured Bindings

`std::visit(visitor, variant)` dispatches on the active alternative. With a generic lambda using `if constexpr`, or a visitor struct with one `operator()` per type, the compiler generates a jump table/dispatch over alternatives.

```cpp
#include <iostream>
#include <string>
#include <variant>

using Value = std::variant<int, double, std::string>;

int main() {
    Value vals[] = {Value{10}, Value{2.5}, Value{std::string("forge")}};
    for (const Value& v : vals) {
        std::visit([](const auto& x) {
            using T = std::decay_t<decltype(x)>;
            if constexpr (std::is_same_v<T, int>) std::cout << "int:" << x << "\n";
            else if constexpr (std::is_same_v<T, double>) std::cout << "double:" << x << "\n";
            else std::cout << "string:" << x << "\n";
        }, v);
    }
    return 0;
}
// Output:
// int:10
// double:2.5
// string:forge
```

Structured bindings unpack pairs, tuples, and structs in one declaration:

```cpp
#include <iostream>
#include <map>
#include <string>
#include <tuple>

std::tuple<int, int, const char*> stats() { return {3, 7, "ok"}; }

int main() {
    auto [it, inserted] = std::map<std::string, int>{{"a", 1}}.emplace("b", 2);
    std::cout << "inserted=" << inserted << " key=" << it->first << " val=" << it->second << "\n";

    auto [wins, losses, tag] = stats();
    std::cout << tag << " " << wins << "-" << losses << "\n";

    auto [x, y] = std::pair{10, 20};
    x += y;
    std::cout << "x=" << x << "\n";
    return 0;
}
// Output:
// inserted=1 key=b val=2
// ok 3-7
// x=30
```

| Type | Heap allocation? | Runtime type info? | Extensible at runtime? | Best for |
|---|---|---|---|---|
| `std::optional<T>` | No (inline) | No | N/A | "Value or nothing" |
| `std::variant<A,B>` | No (inline, max size) | Tag index | No (closed set) | Sum types, AST, protocol packets |
| `union` | No | None (manual) | No | C interop / trivial storage overlays |
| Class hierarchy | Yes if heap-owned | vtable/vptr | Yes (open) | Plugins, open inheritance |

### 4. High-Perf Systems Connection: Flat Sum Types in Contiguous Arrays

A `std::variant<...>` array is a flat contiguous array of fixed-size elements: `std::vector<Value>` keeps AST nodes or token payloads in one cache-friendly block with a one-byte/word tag, no per-node `new`, and no vptr. `std::visit` compiles to a `switch` over `index()` so the common case is a predictable direct jump.

```text
std::vector<Value> tokens:
  [tag=int|42] [tag=str|ptr,size] [tag=double|3.14] [tag=int|7] ...  contiguous in L1/L2

vs std::vector<std::unique_ptr<Node>>:
  [ptr]-->heap Node           [ptr]-->heap Node           [ptr]-->heap Node
  every dereference = cache miss + vptr load + indirect call
```

`optional<T>` avoids sentinel hacks like `int find() { return -1; }` which break for valid `-1` results (e.g., array values can be negative). It also prevents forgetting to check the result because `.value()` throws or `value_or()` forces an explicit default.

> **Famous Trap + Official Fix** — Dereferencing an empty `std::optional` (`*opt`, `opt.value()`, `opt->member`) is undefined behavior (or throws for `.value()`), e.g. `auto port = parse_port(-1); std::cout << *port;`.
>
> **Official Fix:** Check with `if (auto v = parse_port(p)) { use(*v); }`, use `.value_or(default)` for fallbacks, or `.value()` when an exception is the desired error channel. Never assume a previously-engaged optional is still engaged after `reset()`.

> **Famous Trap + Official Fix** — Trying to declare `std::optional<T&>` to represent an optional reference fails to compile: `optional` cannot hold reference types (no pointer to rebind, no null state for assignment semantics).
>
> **Official Fix:** Use `T*` for an optional non-owning reference, `std::reference_wrapper<T>` inside `std::optional<std::reference_wrapper<T>>` if needed, or `std::optional<std::reference_wrapper<const T>>` for read-only cases.

> **Famous Trap + Official Fix** — Calling `std::get<int>(v)` when `v` currently holds a `std::string` throws `std::bad_variant_access` (or crashes if uncaught), and assuming the wrong alternative in a parser can take down a server.
>
> **Official Fix:** Use `std::get_if<T>(&v)` for checked access, or route all handling through `std::visit` with a visitor covering every alternative so the compiler checks exhaustiveness.

Related standard library symbols: `std::optional`, `std::nullopt`, `std::nullopt_t`, `std::variant`, `std::monostate` (for default-constructible variants), `std::visit`, `std::holds_alternative`, `std::get_if`, `std::bad_variant_access`, `std::pair`, `std::tuple`, `std::tie`, and `std::ignore`. Algebraic data types are the modern C++ replacement for error-code sentinels and unsafe unions.
""",
            "builtins": [
                {"name": "std::optional<T>", "signature": "opt.has_value(); opt.value_or(default); opt.reset();", "summary": "Explicit nullable value stored inline on the stack with zero heap allocation."},
                {"name": "std::nullopt", "signature": "return std::nullopt;", "summary": "Sentinel value representing a disengaged optional."},
                {"name": "std::variant<Ts...>", "signature": "std::variant<int, double, std::string> v;", "summary": "Type-safe discriminated union that tracks the active alternative index."},
                {"name": "std::visit", "signature": "std::visit(visitor, v);", "summary": "Compile-time exhaustive dispatch over a variant's active alternative."},
                {"name": "std::get_if", "signature": "if (auto* p = std::get_if<int>(&v)) { ... }", "summary": "Non-throwing checked access returning a pointer to the active alternative or nullptr."},
                {"name": "std::holds_alternative", "signature": "std::holds_alternative<std::string>(v)", "summary": "Returns true if the variant currently stores the named type."},
                {"name": "std::monostate", "signature": "std::variant<std::monostate, A, B> v;", "summary": "Empty placeholder type making a variant default-constructible."},
                {"name": "Structured Bindings", "signature": "auto [k, v] = *it; auto& [a, b] = pair_ref;", "summary": "Unpacks pairs, tuples, arrays, and aggregates into named variables."}
            ],
            "starter": r"""#include <iostream>
#include <optional>
#include <string>
#include <tuple>
#include <variant>

using Value = std::variant<int, double, std::string>;

std::optional<int> parse_port(int p) {
    if (p < 1 || p > 65535) return std::nullopt;
    return p;
}

std::tuple<int, const char*> describe(const Value& v) {
    return std::visit([](const auto& x) -> std::tuple<int, const char*> {
        using T = std::decay_t<decltype(x)>;
        if constexpr (std::is_same_v<T, int>) return {1, "int"};
        else if constexpr (std::is_same_v<T, double>) return {2, "double"};
        else return {3, "string"};
    }, v);
}

int main() {
    auto port = parse_port(4317);
    std::cout << "port=" << port.value_or(8080) << " bad=" << parse_port(70000).value_or(8080) << "\n";
    Value v = std::string("Phantom");
    auto [tag, kind] = describe(v);
    std::cout << "variant=" << std::get<std::string>(v) << " tag=" << tag << " kind=" << kind << "\n";
    return 0;
}
""",
            "quiz": [
                {
                    "id": "cpp-m07-q1", "kind": "concept",
                    "question": "Where does `std::optional<int>` store its integer value?",
                    "options": ["On the heap via `new`", "Inline inside the `optional` object itself (stack/value semantics, zero heap allocation)", "In a global pool", "In a `shared_ptr`"],
                    "answer": 1,
                    "explanation": "`std::optional<T>` stores `T` inline alongside a boolean flag — zero heap allocation."
                },
                {
                    "id": "cpp-m07-q2", "kind": "concept",
                    "question": "Why is `std::variant` safer than a raw C `union`?",
                    "options": ["It tracks the active alternative type at runtime and throws `std::bad_variant_access` on type mismatch", "It allocates on the heap", "It ignores constructors", "It is smaller than a raw union"],
                    "answer": 0,
                    "explanation": "`std::variant` properly runs constructors/destructors and prevents silently reading the wrong union member."
                },
                {
                    "id": "cpp-m07-q3", "kind": "predict",
                    "question": "What does `std::optional<int>{}.value_or(42)` return?",
                    "options": ["0", "42", "Throws std::bad_optional_access", "std::nullopt"],
                    "answer": 1,
                    "explanation": "An empty `optional` returns the fallback `42` from `.value_or(42)` without throwing."
                },
                {
                    "id": "cpp-m07-q4", "kind": "bug",
                    "question": "What happens when this code runs?",
                    "code": "std::optional<int> o;\nstd::cout << *o;",
                    "options": ["Prints 0", "Throws std::bad_optional_access", "Undefined behavior because `operator*` does not check engagement", "Compile error"],
                    "answer": 2,
                    "explanation": "`operator*` assumes the optional is engaged. Use `if (o)`, `.value_or(0)`, or `.value()` (which throws) instead."
                },
                {
                    "id": "cpp-m07-q5", "kind": "predict",
                    "question": "What is printed?",
                    "code": "std::variant<int, std::string> v = \"hi\";\nstd::cout << v.index() << ' ' << std::get<std::string>(v);",
                    "options": ["0 hi", "1 hi", "2 hi", "Compile error"],
                    "answer": 1,
                    "explanation": "`\"hi\"` converts to `std::string` (index 1 in the alternative list) and `std::get<std::string>` returns it."
                }
            ]
        },
        {
            "id": "cpp-08-concurrency",
            "order": 28,
            "language": "cpp",
            "module": 8,
            "day": 3,
            "sprint_minutes": 30,
            "title": "M8 · Modern C++ Concurrency: `std::jthread`, Mutexes & Atomics",
            "summary": "RAII threads (`jthread`), `scoped_lock` deadlock avoidance, `condition_variable`, and `std::atomic`.",
            "body_md": r"""## Module 8 · Modern C++ Concurrency: `std::jthread`, Mutexes & Atomics

### 1. RAII Threads: `std::thread` vs C++20 `std::jthread`

A `std::thread` object owns an OS thread handle. If a joinable `std::thread` is destroyed without `.join()` or `.detach()`, the standard calls `std::terminate()` and kills the process. C++20 `std::jthread` fixes this by requesting stop and joining in its destructor.

```cpp
#include <atomic>
#include <iostream>
#include <thread>
#include <vector>

int main() {
    std::atomic<int> total{0};
    {
        std::vector<std::jthread> workers;
        for (int t = 0; t < 4; ++t) {
            workers.emplace_back([&total, t]() {
                for (int i = 0; i < 1000; ++i)
                    total.fetch_add(1, std::memory_order_relaxed);
                std::cout << "worker " << t << " done\n";
            });
        }
    } // ~jthread requests stop and joins all four here
    std::cout << "Atomic total=" << total.load() << "\n";
    return 0;
}
// Output (worker line order may vary):
// worker 0 done
// worker 1 done
// worker 2 done
// worker 3 done
// Atomic total=4000
```

Thread lifecycle and stack boundaries:

```text
main stack frame                    worker thread stack
+--------------------------+        +--------------------------+
| workers: vector<jthread> |        | lambda closure (total&,t)|
|  [0] handle -------------+--OS--->| loop 1000x fetch_add     |
|  [1] handle -------------+--OS--->| ...                      |
+--------------------------+        +--------------------------+
          |
          +-- scope ends -> ~jthread(): request_stop(), join(), OS thread exits,
                            then vector storage freed (safe)
```

`std::jthread` also supplies a `std::stop_token` to its callable for cooperative cancellation: check `st.stop_requested()` in the loop, and let destruction (or `request_stop()`) signal the worker to exit cleanly. Explicit `.join()` still works when you want to wait before continuing.

| Thread tool | Auto-joins? | Cooperative stop? | When to use |
|---|---|---|---|
| `std::thread` | No (terminate if still joinable) | No | C++11 legacy, wrapping native APIs |
| `std::jthread` | Yes | Yes (`stop_token`/`stop_source`) | Default choice in C++20 |
| `std::async` | Yes (future destructor may block) | No | One-off task returning a value |
| Thread pool | Managed by pool | Usually | High-throughput servers / job systems |

### 2. Mutual Exclusion: `mutex`, `scoped_lock`, and Deadlock Avoidance

Data races are undefined behavior. Protect shared mutable state with RAII lock guards, never manual `lock()`/`unlock()` pairs.

```cpp
#include <iostream>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

struct Bank {
    std::mutex mtx;
    long long balance = 0;
    void deposit(long long amount) {
        std::scoped_lock lock(mtx);   // unlocks automatically on exit/exception
        balance += amount;
    }
};

int main() {
    Bank bank;
    std::vector<std::jthread> threads;
    for (int i = 0; i < 4; ++i)
        threads.emplace_back([&bank] { for (int k = 0; k < 250; ++k) bank.deposit(10); });
    threads.clear();                  // joins all workers
    std::cout << "balance=" << bank.balance << "\n";
    return 0;
}
// Output:
// balance=10000
```

Why lock ordering matters with two mutexes:

```text
Thread A: lock(m1) ... lock(m2)      Thread B: lock(m2) ... lock(m1)
           holds m1, waits m2                    holds m2, waits m1
                       \                     /
                        +--- DEADLOCK! -----+

Fix: std::scoped_lock lock(m1, m2);  // standard deadlock-avoidance algorithm
     locks both in a consistent internal order, or backs off and retries
```

```cpp
#include <iostream>
#include <mutex>

struct Account { long long balance; std::mutex mtx; };

void transfer(Account& from, Account& to, long long amount) {
    std::scoped_lock lock(from.mtx, to.mtx); // deadlock-free multi-lock
    if (from.balance >= amount) {
        from.balance -= amount;
        to.balance += amount;
    }
}

int main() {
    Account a{100}, b{50};
    transfer(a, b, 30);
    std::cout << "a=" << a.balance << " b=" << b.balance << "\n";
    return 0;
}
// Output:
// a=70 b=80
```

| Guard | Locks | Unlock | Notes |
|---|---|---|---|
| `std::lock_guard` | 1 mutex | Scope end | Lightweight, no manual unlock |
| `std::unique_lock` | 1 mutex | Scope end / `.unlock()` | Movable, works with condition_variable |
| `std::scoped_lock` | 1+ mutexes | Scope end | C++17 deadlock-free multi-lock |
| `std::shared_lock` | Shared/read lock | Scope end | Works with `std::shared_mutex` |

### 3. Atomics, Memory Ordering & Condition Variables

`std::atomic<T>` makes reads/writes indivisible and prevents data races. For a simple counter, `fetch_add(1, std::memory_order_relaxed)` is enough — atomicity is guaranteed even without ordering.

```cpp
#include <atomic>
#include <iostream>

int main() {
    std::atomic<int> counter{0};
    std::atomic<bool> ready{false};
    int payload = 0;

    // Producer-style ordering sketch (single-threaded demo)
    payload = 42;
    ready.store(true, std::memory_order_release);
    if (ready.load(std::memory_order_acquire)) {
        std::cout << "payload=" << payload << "\n";
    }

    int old = counter.fetch_add(5, std::memory_order_relaxed); // old=0, counter=5
    int expected = counter.load();
    bool swapped = counter.compare_exchange_strong(expected, 100); // expected 5 matches -> store 100
    std::cout << "old=" << old << " swapped=" << swapped << " final=" << counter.load() << "\n";
    return 0;
}
// Output:
// payload=42
// old=0 swapped=1 final=100
```

`std::condition_variable` blocks a thread until a predicate becomes true, avoiding busy-wait CPU burn. Always pair it with a `std::mutex` and a `std::unique_lock`, and check the predicate in a loop to handle spurious wakeups.

```cpp
#include <condition_variable>
#include <iostream>
#include <mutex>
#include <queue>
#include <thread>

int main() {
    std::mutex mtx;
    std::condition_variable cv;
    std::queue<int> q;
    bool done = false;

    std::jthread producer([&] {
        for (int i = 1; i <= 3; ++i) {
            {
                std::scoped_lock lock(mtx);
                q.push(i * 10);
            }
            cv.notify_one();
        }
        {
            std::scoped_lock lock(mtx);
            done = true;
        }
        cv.notify_all();
    });

    std::jthread consumer([&] {
        for (;;) {
            std::unique_lock lock(mtx);
            cv.wait(lock, [&] { return !q.empty() || done; });
            while (!q.empty()) {
                std::cout << "got " << q.front() << "\n";
                q.pop();
            }
            if (done) break;
        }
    });
    return 0;
}
// Output:
// got 10
// got 20
// got 30
```

| Memory order | Guarantees | Typical use |
|---|---|---|
| `memory_order_relaxed` | Atomicity only, no ordering | Reference counters, statistics |
| `memory_order_acquire` | Load: nothing after is reordered before | Consumer after flag load |
| `memory_order_release` | Store: nothing before is reordered after | Producer before flag store |
| `memory_order_acq_rel` | Both acquire and release | RMW operations like CAS |
| `memory_order_seq_cst` | Total sequential consistency (default) | Simple correct-by-default code |

### 4. High-Perf Systems Connection: Scaling Without Lock Contention

Sharding counters per thread and summing at the end avoids cache-line bouncing on a single atomic; padding structs to 64 bytes (a cache line) prevents **false sharing**. Lock-free queues and atomics give huge throughput only when the critical section is tiny; when locks protect complex invariants, a well-designed mutex + condition variable is often faster and far easier to verify.

```text
False sharing (bad):                 Padded per-thread counters (good):
alignas(64) struct {                 struct alignas(64) Slot { std::atomic<long> n{0}; };
  std::atomic<long> a, b;            Slot slots[4];   // each on its own cache line
};                                   // no cross-core invalidations
2 threads write adjacent fields
-> cache line ping-pongs
```

> **Famous Trap + Official Fix** — Destroying a joinable `std::thread` without calling `join()` or `detach()` calls `std::terminate()` immediately. Uncaught exception or early `return` does the same.
>
> **Official Fix:** Use `std::jthread` (auto-joins in its destructor) or wrap `std::thread` in a small RAII guard that joins in `~Guard()`. Never rely on `detach()` unless the thread truly outlives program structure and accesses no stack data.

> **Famous Trap + Official Fix** — Locking two mutexes in inconsistent order deadlocks. `std::lock_guard` on each separately does not prevent it.
>
> **Official Fix:** Lock all related mutexes together with `std::scoped_lock lock(m1, m2);`, or establish a global lock ordering and always acquire in that order. Never hold a lock while calling unknown user callbacks or blocking I/O.

> **Famous Trap + Official Fix** — Reading/writing a plain `int` from multiple threads without synchronization is a **data race** (UB), even if `counter++` often "works" in tests.
>
> **Official Fix:** Protect with a mutex or make it `std::atomic<int>` and use `fetch_add`. For condition variables, always check the predicate inside `cv.wait(lock, pred)` to handle spurious wakeups.

Related standard library symbols: `std::thread`, `std::jthread`, `std::stop_token`, `std::stop_source`, `std::mutex`, `std::recursive_mutex`, `std::shared_mutex`, `std::lock_guard`, `std::unique_lock`, `std::scoped_lock`, `std::shared_lock`, `std::condition_variable`, `std::atomic<T>`, `std::memory_order`, `std::atomic_ref`, `std::latch`, `std::barrier`, and `std::counting_semaphore` (C++20).
""",
            "builtins": [
                {"name": "std::jthread", "signature": "std::jthread t(worker);", "summary": "C++20 auto-joining thread with cooperative stop_token support."},
                {"name": "std::scoped_lock", "signature": "std::scoped_lock lk(m1, m2);", "summary": "RAII mutex guard supporting deadlock-free multi-mutex locking."},
                {"name": "std::lock_guard", "signature": "std::lock_guard lk(mtx);", "summary": "Minimal single-mutex RAII guard that unlocks at scope exit."},
                {"name": "std::unique_lock", "signature": "std::unique_lock lk(mtx); cv.wait(lk, pred);", "summary": "Movable lock guard required for condition_variable waits."},
                {"name": "std::condition_variable", "signature": "cv.wait(lock, [&]{ return ready; }); cv.notify_one();", "summary": "Blocks threads until notified while rechecking a predicate."},
                {"name": "std::atomic<T>", "signature": "std::atomic<int> n{0}; n.fetch_add(1, std::memory_order_relaxed);", "summary": "Atomic primitive operations without data races; CAS via compare_exchange_strong."},
                {"name": "std::stop_token", "signature": "while (!st.stop_requested()) { ... }", "summary": "Cooperative cancellation token passed to jthread callables."},
                {"name": "std::latch / std::barrier", "signature": "std::latch go{4}; go.arrive_and_wait();", "summary": "C++20 one-shot latch and reusable thread barrier for phase synchronization."}
            ],
            "starter": r"""#include <atomic>
#include <iostream>
#include <mutex>
#include <thread>
#include <vector>

int main() {
    std::atomic<int> total{0};
    {
        std::vector<std::jthread> workers;
        for (int t = 0; t < 4; ++t) {
            workers.emplace_back([&total]() {
                for (int i = 0; i < 1000; ++i) total.fetch_add(1, std::memory_order_relaxed);
            });
        }
    } // all 4 jthreads automatically join here!
    std::cout << "Atomic total=" << total.load() << "\n";

    long long guarded = 0;
    std::mutex mtx;
    {
        std::vector<std::jthread> workers;
        for (int t = 0; t < 4; ++t) {
            workers.emplace_back([&] {
                for (int i = 0; i < 250; ++i) {
                    std::scoped_lock lock(mtx);
                    guarded += 10;
                }
            });
        }
    }
    std::cout << "Guarded total=" << guarded << "\n";
    return 0;
}
""",
            "quiz": [
                {
                    "id": "cpp-m08-q1", "kind": "concept",
                    "question": "What happens if a joinable `std::thread` is destroyed without calling `.join()` or `.detach()`?",
                    "options": ["It joins automatically", "The program calls `std::terminate()` and crashes!", "It keeps running silently", "Compile error"],
                    "answer": 1,
                    "explanation": "That's why C++20 introduced `std::jthread`, which automatically requests stop and joins on destruction."
                },
                {
                    "id": "cpp-m08-q2", "kind": "concept",
                    "question": "Why prefer `std::scoped_lock` over calling `mtx.lock()` / `mtx.unlock()` manually?",
                    "options": ["RAII guarantees unlock even on exceptions or early returns, and locks multiple mutexes without deadlock", "scoped_lock is lock-free", "mtx.unlock() is deprecated", "scoped_lock skips OS calls"],
                    "answer": 0,
                    "explanation": "Manual unlock leaks the lock on any exception path; RAII `scoped_lock` cannot forget to unlock."
                },
                {
                    "id": "cpp-m08-q3", "kind": "predict",
                    "question": "What does the starter program ALWAYS print?",
                    "options": ["A random number <= 4000", "4000 and 10000", "10000 and 4000", "Deadlock"],
                    "answer": 1,
                    "explanation": "4 threads × 1000 atomic fetch_add gives 4000; 4 threads × 250 mutex-guarded additions of 10 gives 10000. Output order is fixed by the main thread."
                },
                {
                    "id": "cpp-m08-q4", "kind": "bug",
                    "question": "What is the bug in this code?",
                    "code": "std::mutex m1, m2;\nvoid a() { std::scoped_lock l(m1); std::scoped_lock l2(m2); }\nvoid b() { std::scoped_lock l(m2); std::scoped_lock l2(m1); }",
                    "options": ["Cannot lock two mutexes in one thread", "Potential deadlock if `a()` and `b()` run concurrently because lock order differs", "`scoped_lock` cannot take a single mutex", "Nothing is wrong"],
                    "answer": 1,
                    "explanation": "Use `std::scoped_lock l(m1, m2);` in both functions (or a consistent global lock order) to eliminate the circular wait."
                },
                {
                    "id": "cpp-m08-q5", "kind": "concept",
                    "question": "Why should `cv.wait(lock, predicate)` be used instead of a bare `cv.wait(lock)`?",
                    "options": ["It handles spurious wakeups and missed notifications by rechecking the predicate", "It is faster because it skips locking", "It replaces `notify_all()`", "It makes the mutex recursive"],
                    "answer": 0,
                    "explanation": "Condition variables may wake spuriously; the predicate form loops until the condition truly holds, preventing lost wakeup / spurious wakeup bugs."
                }
            ]
        },
        {
            "id": "cpp-09-perf-optimization",
            "order": 29,
            "language": "cpp",
            "module": 9,
            "day": 3,
            "sprint_minutes": 30,
            "title": "M9 · Performance Engineering: SoA vs AoS, Inlining & X-Ray `-O3`",
            "summary": "Data-oriented design, Small String Optimization (SSO), branchless code, and SIMD auto-vectorization.",
            "body_md": r"""## Module 9 · Performance Engineering: SoA vs AoS, Inlining & X-Ray `-O3`

### 1. Data-Oriented Design: Array-of-Structs vs Struct-of-Arrays

Modern CPUs load memory in 64-byte cache lines and prefetch sequential addresses. If a hot loop only needs `x` and `vx`, an Array-of-Structs (AoS) drags every cold field (`name`, `hp`, `texture_id`) into cache; a Struct-of-Arrays (SoA) packs only the hot field contiguously.

```cpp
#include <iostream>
#include <numeric>
#include <vector>

struct ParticleAoS { float x, y, z, vx, vy, vz; int hp; };

struct ParticlesSoA {
    std::vector<float> x, y, z, vx, vy, vz;
    explicit ParticlesSoA(std::size_t n)
        : x(n), y(n), z(n), vx(n, 10.f), vy(n), vz(n) {
        std::iota(x.begin(), x.end(), 0.f);
    }
    void step(float dt) {
        for (std::size_t i = 0; i < x.size(); ++i) {
            x[i] += vx[i] * dt;
            y[i] += vy[i] * dt;
            z[i] += vz[i] * dt;
        }
    }
    float sum_x() const { return std::accumulate(x.begin(), x.end(), 0.f); }
};

int main() {
    ParticlesSoA p(8);
    p.step(0.5f);
    std::cout << "sum_x=" << p.sum_x()
              << " sizeof_aos=" << sizeof(ParticleAoS) << "\n";
    return 0;
}
// Output:
// sum_x=68 sizeof_aos=28
```

Cache-line picture for a 4-particle update:

```text
AoS (28 bytes/particle, 2 particles per 64-byte line):
  line 0: [x y z vx vy vz hp | x y z vx vy vz hp]   <- update touches all 56 bytes, reads cold hp
  line 1: [x y z vx vy vz hp | x y z vx vy vz hp]

SoA (separate contiguous arrays):
  x : [0.0][1.0][2.0][3.0]...   <- 16 floats per cache line, only x is streamed
  vx: [10.0][10.0][10.0]...     <- perfect for AVX2: 8 floats per vector register
  y,z,vy,vz: untouched if not needed by the loop
```

| Layout | Memory per entity | Cache lines touched by `step()` | SIMD friendliness | Best for |
|---|---|---|---|---|
| AoS | struct size (28 B) | All fields fetched | Poor (gather/stride) | Per-entity operations touching all fields |
| SoA | SoA vectors | Only hot fields | Excellent (unit stride) | Physics, ECS, analytics, numeric kernels |
| Packed hot/cold split | Hot struct + cold side table | Hot fields only | Good | Mixed workloads |

### 2. Small String Optimization (SSO) & `std::string` Internals

In libstdc++, `std::string` is a 32-byte object: either a pointer+size+capacity heap descriptor, or a local buffer holding up to 15 characters (**SSO**) with zero heap allocation.

```cpp
#include <iostream>
#include <string>

int main() {
    std::string short_name = "phantom";                  // 7 chars -> SSO
    std::string long_name  = "PHANTOM-FORGE-INTERN-CARD"; // 25 chars -> heap
    std::cout << "short size=" << short_name.size() << " cap=" << short_name.capacity() << "\n";
    std::cout << "long  size=" << long_name.size()  << " cap>=" << (long_name.capacity() >= long_name.size()) << "\n";
    std::cout << "sizeof(string)=" << sizeof(std::string) << "\n";
    return 0;
}
// Output (libstdc++):
// short size=7 cap=15
// long  size=25 cap>=1
// sizeof(string)=32
```

Conceptual libstdc++ layout:

```text
std::string short_name = "phantom" (SSO, <= 15 chars):
  +-----------+--------+---------------------------------------+
  | size=7    | ptr -> | [ 'p','h','a','n','t','o','m','\0'...]|   <- inline buffer in the 32-byte object
  +-----------+--------+---------------------------------------+
  data() points inside the string object itself; NO malloc/free on creation or copy.

std::string long_name = "PHANTOM-FORGE-INTERN-CARD":
  +-----------+--------+--------+
  | size=25   | ptr ---+---+    |  heap buffer: [ 'P','H','A', ... , '\0' ]
  | capacity  | cap=39 |   |    |
  +-----------+--------+---+----+
  data() points to heap; copying allocates + memcpy; moving steals pointer O(1).
```

Practical consequences: passing short strings by `const&` costs an indirect load plus potential heap allocation on temporary creation; `std::string_view` avoids both. Returning by value from a local benefits from SSO/NRVO. Many small strings in a hot structure beat `std::vector<std::string>` memory overhead by keeping 15 chars inline, but 16+ chars still allocate individually.

```cpp
#include <iostream>
#include <string>
#include <string_view>

int main() {
    std::string owned = "forge";
    std::string_view view = owned;               // no allocation
    std::string copy = std::string(view);        // allocation/SSO copy only when owning needed
    std::cout << view.size() << ' ' << copy.size() << ' ' << (view.data() == owned.data()) << "\n";
    return 0;
}
// Output:
// 5 5 1
```

### 3. Branch Prediction, `[[likely]]` & Auto-Vectorization

Branches that mispredict flush the CPU pipeline (10–20 cycles penalty). Simple range checks often compile to branchless conditional moves (`cmov`/`vmin`/`vmax`), and contiguous float loops auto-vectorize to SSE/AVX under `-O3`.

```cpp
#include <algorithm>
#include <iostream>
#include <vector>

int clamp_branchy(int x, int lo, int hi) {
    if (x < lo) return lo;
    if (x > hi) return hi;
    return x;
}

int clamp_branchless(int x, int lo, int hi) {
    return std::min(std::max(x, lo), hi); // usually compiles to cmov/max/min
}

int main() {
    std::vector<float> xs(1024);
    for (int i = 0; i < 1024; ++i) xs[i] = static_cast<float>(i);
    float scale = 2.0f;
    for (float& x : xs) x = x * scale + 1.0f;   // -O3 auto-vectorizes this loop

    std::cout << clamp_branchy(150, 0, 100) << ' ' << clamp_branchless(-5, 0, 100)
              << ' ' << xs.back() << "\n";
    return 0;
}
// Output:
// 100 0 2047
```

Error-handling fast path with C++20 attributes:

```cpp
#include <iostream>
#include <vector>

int main() {
    std::vector<int> v{1, 2, 3, 4};
    for (int x : v) {
        if (x < 0) [[unlikely]] {
            std::cout << "negative!\n";
        } else {
            std::cout << x << ' ';
        }
    }
    std::cout << "\n";
    return 0;
}
// Output:
// 1 2 3 4
```

| Optimization lever | Mechanism | When it helps |
|---|---|---|
| `-O2` / `-O3` | Inlining, DCE, loop unrolling, auto-vectorization | Almost always for release builds |
| `reserve()` + `emplace_back` | Avoids reallocation and copies | Building large vectors |
| SoA layout | Keeps hot arrays in cache, enables SIMD | Entity/particle/analytics loops |
| `[[likely]]` / `[[unlikely]]` | Guides branch layout and inlining | Measured hot loops with rare errors |
| `'\n'` instead of `std::endl` | Avoids flushing every line | High-volume program output |
| `std::reduce` / parallel execution | Splits work across threads/hardware | Big numeric reductions |

### 4. High-Perf Systems Connection: Profile, Measure, Then Optimize

Performance engineering is a measurement discipline: compile with `-O3 -march=native` for experiments, profile with `perf record`/`perf stat` or X-Ray counters (cache misses, branch mispredicts, cycles/instruction), and change **one** variable at a time. Big-O tells you the asymptotics; memory layout, branch predictability, and allocation counts decide constant factors in real systems.

```text
Optimization loop:
  1. Reproducible benchmark + perf counters
  2. Identify hotspot (often 90% in <10% of code)
  3. Inspect generated assembly / cache behavior
  4. Apply targeted change (layout, allocation, branch, vectorization)
  5. Re-measure; keep only changes that win in production-like conditions
```

> **Famous Trap + Official Fix** — `std::vector<bool>` is a bit-packed specialization: `v[0]` returns a proxy object, not a real `bool&`, so taking references/pointers fails, concurrent writes to different bits can race, and generic code expecting `T&` breaks.
>
> **Official Fix:** Use `std::vector<std::uint8_t>` (1 byte per flag, simple and thread-friendly) or `std::vector<char>` for dynamic bitsets. Use `std::bitset<N>` only for fixed compile-time sizes, and `std::vector<std::uint64_t>` with explicit bit ops when compact dynamic bit storage is required.

> **Famous Trap + Official Fix** — Using `std::endl` in a hot logging or output loop forces a stream flush on every line, turning buffered output into many `write` syscalls.
>
> **Official Fix:** Use `'\n'` for newlines; explicitly `std::cout.flush()` / `std::endl` only when the output must be visible immediately (interactive prompts, crash logs).

> **Famous Trap + Official Fix** — Optimizing by guessing (e.g., manually unrolling before profiling) often makes code slower and less maintainable: instruction cache pressure, deoptimized compiler analysis, or fixing a cold path.
>
> **Official Fix:** Measure first with optimistic benchmarking, use profiling tools/compiler reports (`-fopt-info-vec-optimized`), keep the readable version alongside, and validate improvements on realistic data sizes. Reserve `-O3 -march=native` for release builds that actually deploy on the target CPU.

Standard library performance helpers worth knowing: `std::accumulate`, `std::reduce`, `std::transform_reduce`, `std::execution::par_unseq`, `std::pmr` monotonic buffers (arena allocation), `std::span`, `std::string_view`, `std::to_chars` (allocation-free integer formatting), `std::bit_cast`, and `std::assume_aligned` (C++20). Always let data layout and measured cache behavior guide the design before reaching for exotic tricks.
""",
            "builtins": [
                {"name": "std::accumulate / std::reduce", "signature": "auto sum = std::reduce(std::execution::par_unseq, v.begin(), v.end());", "summary": "Numeric reduction; std::reduce permits reordering and parallel/SIMD execution."},
                {"name": "[[likely]] / [[unlikely]]", "signature": "if (err) [[unlikely]] { ... }", "summary": "C++20 branch-prediction hints for hot loops and error paths."},
                {"name": "std::string_view", "signature": "void log(std::string_view msg);", "summary": "Zero-copy string parameter avoiding temporary allocations from literals."},
                {"name": "std::to_chars", "signature": "std::to_chars(buf, buf + n, value);", "summary": "Locale-independent, allocation-free integer/floating formatting into a buffer."},
                {"name": "std::pmr::monotonic_buffer_resource", "signature": "std::pmr::monotonic_buffer_resource pool;", "summary": "Arena allocator that frees all allocations at once, cutting malloc overhead."},
                {"name": "std::transform_reduce", "signature": "auto r = std::transform_reduce(v.begin(), v.end(), 0.0);", "summary": "Fused map-reduce loop friendly to vectorization and parallel execution."},
                {"name": "std::bit_cast", "signature": "auto bits = std::bit_cast<std::uint32_t>(f);", "summary": "C++20 type-punning with zero overhead and defined behavior."},
                {"name": "std::assume_aligned", "signature": "float* p = std::assume_aligned<64>(ptr);", "summary": "C++20 hint that a pointer is aligned, enabling aligned SIMD loads."}
            ],
            "starter": r"""#include <algorithm>
#include <iostream>
#include <numeric>
#include <string>
#include <vector>

struct ParticlesSoA {
    std::vector<float> x, vx;
    void step(float dt) {
        for (std::size_t i = 0; i < x.size(); ++i) x[i] += vx[i] * dt;
    }
};

int main() {
    ParticlesSoA p{{0.f, 1.f, 2.f, 3.f}, {10.f, 10.f, 10.f, 10.f}};
    p.step(0.5f);
    std::cout << "sum x=" << std::accumulate(p.x.begin(), p.x.end(), 0.0f) << "\n";

    std::string short_s = "phantom";
    std::string long_s = "PHANTOM-FORGE-INTERN-CARD";
    std::cout << "sso_cap=" << short_s.capacity() << " long_size=" << long_s.size()
              << " sizeof=" << sizeof(std::string) << "\n";

    std::vector<float> xs(8, 2.0f);
    std::transform(xs.begin(), xs.end(), xs.begin(), [](float x) { return x * 2.0f + 1.0f; });
    std::cout << "transformed=" << xs.front() << " clamp=" << std::clamp(150, 0, 100) << "\n";
    return 0;
}
""",
            "quiz": [
                {
                    "id": "cpp-m09-q1", "kind": "concept",
                    "question": "Why does Struct-of-Arrays (SoA) beat Array-of-Structs (AoS) in tight numeric/ECS loops?",
                    "options": ["Better CPU cache-line utilization and contiguous layout for SIMD vectorization", "SoA uses fewer variables", "AoS cannot be stored in `std::vector`", "SoA disables bounds checks"],
                    "answer": 0,
                    "explanation": "Loading only the hot arrays avoids polluting L1 cache with cold fields and lets compilers emit SIMD instructions."
                },
                {
                    "id": "cpp-m09-q2", "kind": "concept",
                    "question": "What is Small String Optimization (SSO) in `std::string`?",
                    "options": ["Compressing strings with gzip", "Storing short strings directly inside the `std::string` object buffer to avoid heap `malloc`", "Interning all strings globally", "Limiting strings to 15 chars"],
                    "answer": 1,
                    "explanation": "Most short strings never touch the heap thanks to SSO (15 chars in libstdc++)."
                },
                {
                    "id": "cpp-m09-q3", "kind": "concept",
                    "question": "What optimization flag enables aggressive loop auto-vectorization and inlining in `g++`?",
                    "options": ["-O0", "-g", "-O3", "-Wall"],
                    "answer": 2,
                    "explanation": "`-O3` enables loop vectorization, function cloning, and aggressive inlining."
                },
                {
                    "id": "cpp-m09-q4", "kind": "bug",
                    "question": "Why does this generic helper fail to compile?",
                    "code": "std::vector<bool> flags(8, true);\nbool* p = &flags[0];",
                    "options": ["`flags` must be resized first", "`std::vector<bool>` is bit-packed; `flags[0]` returns a proxy, not a `bool&`", "`&` is invalid for all vectors", "`vector<bool>` is C++23 only"],
                    "answer": 1,
                    "explanation": "The `vector<bool>` specialization packs bits and returns a proxy reference. Use `std::vector<std::uint8_t>` when real addressable booleans are needed."
                },
                {
                    "id": "cpp-m09-q5", "kind": "predict",
                    "question": "What does the starter print for the SSO line on libstdc++?",
                    "options": ["sso_cap=7 long_size=25 sizeof=32", "sso_cap=15 long_size=25 sizeof=32", "sso_cap=15 long_size=25 sizeof=8", "sso_cap=0 long_size=25 sizeof=32"],
                    "answer": 1,
                    "explanation": "libstdc++'s std::string is 32 bytes and its SSO buffer holds up to 15 chars, so `\"phantom\"` (7 chars) reports capacity 15."
                }
            ]
        },
        {
            "id": "cpp-10-capstone-lru",
            "order": 30,
            "language": "cpp",
            "module": 10,
            "day": 3,
            "sprint_minutes": 40,
            "title": "M10 · Capstone: O(1) Generic LRU Cache in Modern C++20",
            "summary": "Unite templates, `std::list::splice`, `unordered_map`, `std::optional`, and RAII into a real O(1) LRU Cache.",
            "body_md": r"""## Module 10 · Capstone: O(1) Generic LRU Cache in Modern C++20

### 1. Architecture: Hash Map + Doubly Linked List = O(1) Everything

An LRU (Least Recently Used) cache must support three operations in O(1): look up a key, move an item to "most recently used", and evict the "least recently used" item when capacity is exceeded. Neither `unordered_map` alone (no recency order) nor `list` alone (O(n) lookup) can do both. Combine them: the list stores `(key, value)` in recency order (front = MRU, back = LRU), and the map maps `key -> list iterator`.

```text
LRUCache<std::string, int> cap=3, state after put("a",1), put("b",2), put("c",3):

unordered_map<K, list::iterator>         std::list<pair<K,V>> (MRU front -> LRU back)
+-------+----------------------+          +---------------------------+
| "a"   | iterator ----------> |          | ("c", 3)  <- begin() MRU  |<---+
| "b"   | iterator ----------> |          | ("b", 2)                  |    |
| "c"   | iterator ----------> |          | ("a", 1)  <- back()  LRU  |    |
+-------+----------------------+          +---------------------------+    |
          every map value points directly to its node (O(1) access) -------+
```

Step-by-step `get("b")` — map lookup then `splice` to front:

```text
Step 1: map.find("b") -> iterator to list node ("b",2)         O(1)
Step 2: order_.splice(order_.begin(), order_, it->second)      O(1) pointer rewiring only
        before: [c] <-> [b] <-> [a]        after: [b] <-> [c] <-> [a]
        iterator in map for "b" remains VALID (splice does not invalidate iterators)
Step 3: return optional<int>{2}
```

Step-by-step `put("d",4)` when full — evict the tail, insert at front:

```text
Step 1: map.find("d") == end (new key)
Step 2: size == cap (3): victim = order_.back() = ("a",1)
        map_.erase("a")                     remove hash entry first
        order_.pop_back()                   destroy list node   O(1)
Step 3: order_.emplace_front("d", 4)        new MRU node        O(1) amortized
        map_["d"] = order_.begin()          store iterator      O(1) average
Final:  [d] <-> [b] <-> [c]     map: d->d, b->b, c->c
```

### 2. Building the Core: `get`, `put`, `splice`, and `std::optional`

The class is a template over key `K` and value `V`, owns a `std::list<std::pair<K, V>>` and an `std::unordered_map<K, iterator>`, and returns `std::optional<V>` from `get` so a cache miss is explicit and value-based.

```cpp
#include <iostream>
#include <list>
#include <optional>
#include <string>
#include <utility>
#include <unordered_map>

template <typename K, typename V>
class LRUCache {
    std::size_t cap_;
    std::list<std::pair<K, V>> order_;
    std::unordered_map<K, typename std::list<std::pair<K, V>>::iterator> map_;
public:
    explicit LRUCache(std::size_t cap) : cap_(cap) {}

    std::optional<V> get(const K& key) {
        auto it = map_.find(key);
        if (it == map_.end()) return std::nullopt;
        order_.splice(order_.begin(), order_, it->second);
        return it->second->second;
    }

    void put(const K& key, V value) {
        if (auto it = map_.find(key); it != map_.end()) {
            it->second->second = std::move(value);
            order_.splice(order_.begin(), order_, it->second);
            return;
        }
        if (cap_ == 0) return;
        if (order_.size() == cap_) {
            map_.erase(order_.back().first);
            order_.pop_back();
        }
        order_.emplace_front(key, std::move(value));
        map_.emplace(key, order_.begin());
    }

    std::size_t size() const { return order_.size(); }
    bool contains(const K& key) const { return map_.contains(key); }
};

int main() {
    LRUCache<std::string, int> cache(2);
    cache.put("joker", 99);
    cache.put("panther", 95);
    std::cout << "joker=" << cache.get("joker").value_or(-1) << "\n";
    cache.put("skull", 88);
    std::cout << "panther=" << cache.get("panther").value_or(-1)
              << " skull=" << cache.get("skull").value_or(-1)
              << " size=" << cache.size() << "\n";
    return 0;
}
// Output:
// joker=99
// panther=-1 skull=88 size=2
```

Why `std::list::splice` is the star: moving an existing node to the front rewires `prev`/`next` pointers in constant time with **zero allocation/deallocation** and **no iterator invalidation**. `erase` + `push_front` would allocate/free a node and force updating the map iterator, more work and more failure modes.

```cpp
#include <iostream>
#include <list>

int main() {
    std::list<int> order{3, 2, 1};          // MRU=3 ... LRU=1
    auto it = order.find(1);
    order.splice(order.begin(), order, it); // move 1 to front, pointer surgery only
    for (int x : order) std::cout << x << ' ';
    std::cout << "| it still points to " << *it << "\n";
    return 0;
}
// Output:
// 1 3 2 | it still points to 1
```

### 3. Correctness Details & Edge Cases

An O(1) data structure is only useful if it is correct on edge cases. Walk through each invariant before shipping:

- **Capacity 0:** `put` must do nothing (never call `order_.back()` on an empty list).
- **Updating an existing key:** overwrite the value, move the node to the front, and do **not** evict or change size.
- **Eviction order:** erase from `map_` using `order_.back().first` **before** `pop_back()` destroys the node; otherwise you hold a dangling reference in the list.
- **Map/List sync:** every list node has exactly one map entry and vice versa; size of both must match after every operation.
- **Move semantics:** `emplace_front(key, std::move(value))` and `emplace` avoid unnecessary copies of `V`.
- **Hash-key stability:** `map_` stores iterators, so rehashing is fine (list iterators never invalidate), but `list` nodes must not be erased without also erasing the map entry.

```cpp
#include <iostream>
#include <list>
#include <optional>
#include <string>
#include <unordered_map>

template <typename K, typename V>
class LRU {
    std::size_t cap_;
    std::list<std::pair<K, V>> order_;
    std::unordered_map<K, typename std::list<std::pair<K, V>>::iterator> map_;
public:
    explicit LRU(std::size_t cap) : cap_(cap) {}
    std::optional<V> get(const K& k) {
        auto it = map_.find(k);
        if (it == map_.end()) return std::nullopt;
        order_.splice(order_.begin(), order_, it->second);
        return it->second->second;
    }
    void put(const K& k, V v) {
        if (auto it = map_.find(k); it != map_.end()) {
            it->second->second = std::move(v);
            order_.splice(order_.begin(), order_, it->second);
            return;
        }
        if (cap_ == 0) return;
        if (order_.size() == cap_) {
            map_.erase(order_.back().first);
            order_.pop_back();
        }
        order_.emplace_front(k, std::move(v));
        map_.emplace(k, order_.begin());
    }
    std::size_t size() const { return order_.size(); }
};

int main() {
    LRU<std::string, int> zero(0);
    zero.put("x", 1);
    std::cout << "zero size=" << zero.size() << "\n";

    LRU<std::string, int> cache(2);
    cache.put("a", 1);
    cache.put("b", 2);
    cache.put("a", 10);                 // update promotes a, no eviction
    cache.put("c", 3);                  // evicts b (now LRU)
    std::cout << "a=" << cache.get("a").value_or(-1)
              << " b=" << cache.get("b").value_or(-1)
              << " c=" << cache.get("c").value_or(-1) << "\n";
    return 0;
}
// Output:
// zero size=0
// a=10 b=-1 c=3
```

| Operation | Data structures touched | Average complexity | Allocates/frees node? |
|---|---|---|---|
| `get` hit | hash lookup + `splice` | O(1) | No |
| `get` miss | hash lookup | O(1) | No |
| `put` update | hash lookup + `splice` | O(1) | No |
| `put` new, not full | `emplace_front` + `map_.emplace` | O(1) | 1 node alloc |
| `put` new, full | map erase + `pop_back` + insert | O(1) | 1 free + 1 alloc |
| `contains` | hash lookup | O(1) | No |

### 4. High-Perf Systems Connection: Cache-Aware LRU & Production Extensions

The classic list+hash LRU is textbook-clean but every node is a separate heap allocation, so pointer-chasing costs cache misses. Production caches add **sharding** (N independent caches with their own locks to reduce contention on multicore servers), **arena/Pmr allocation** for list nodes (`std::pmr::monotonic_buffer_resource` or a node pool), or **clock/segmented LRU** approximations that use simple arrays.

```text
Sharded LRU (4 shards):
  hash(key) % 4 -> shard 0..3, each with its own mutex + LRU
  [shard 0: mutex | list | map]  [shard 1 ...]  [shard 2 ...]  [shard 3 ...]
  Contention drops ~4x; each shard still O(1).
```

Global capacity can be enforced by dividing capacity roughly evenly or by an approximate global counter. For embedded/real-time systems, a fixed-capacity open-addressed table with an intrusive doubly linked list (indices instead of pointers) eliminates per-node `malloc` entirely and keeps the whole cache in a few contiguous arrays.

> **Famous Trap + Official Fix** — Using `map_[key]` inside `get()` to "simplify" lookup. `operator[]` **default-constructs and inserts** an entry for any missing key, so a cache miss silently creates a phantom entry with a default value, grows the cache, and can trigger eviction on a read!
>
> **Official Fix:** Always use `find()` (or `contains()`) in `get()` and return `std::nullopt` on miss; use `try_emplace` / `emplace` when you genuinely intend to insert.

> **Famous Trap + Official Fix** — Implementing recency with `std::vector` or `std::deque` of keys and `erase` + `push_front`, which is O(n) per access and invalidates iterators stored in the map; or calling `order_.erase(it)` and then trying to use the cached map iterator.
>
> **Official Fix:** Use `std::list` (stable node addresses) with `splice` for O(1) promotion, or store keys in an intrusive index-based doubly linked list in arrays. If you must erase a node, erase its map entry in the same operation using the key saved before deletion.

> **Famous Trap + Official Fix** — Ignoring capacity 0 or self-updates: `if (cap_ == 0) return;` is missing, so `order_.size() == cap_` is true on an empty list and `order_.back()` is undefined behavior.
>
> **Official Fix:** Handle `cap_ == 0` explicitly at the top of `put`, and handle the existing-key update branch before the eviction branch so updates never evict. Add unit tests for cap 0, cap 1, repeated updates, and eviction order.

> **Famous Trap + Official Fix** — Storing `std::optional` values inside the cache when `V` itself can already be optional, or calling `.value()` on the returned optional without checking. Cache misses would throw or be indistinguishable from cached "empty".
>
> **Official Fix:** Return `std::optional<V>` as the hit/miss channel (or a `std::pair<bool, V>` / `std::expected` in C++23) and let callers use `.value_or(default)` or `if (auto v = cache.get(k))`. Document whether `nullopt` means "absent" or "value not found".

This capstone unites every theme of the track: **RAII** (list/map/optional own their resources), **value semantics & moves** (`std::move` into storage), **templates** (generic over `K, V`), **STL containers & iterator stability** (`list`, `unordered_map`), **algebraic types** (`std::optional`), **zero-cost pointer rewiring** (`splice`), and **systems thinking** (cache locality, sharding, allocation cost). From here, try the **BOSS EXAM · C++20 Top-K Elements** and profile your LRU with a million-key workload in X-Ray.
""",
            "builtins": [
                {"name": "std::list::splice", "signature": "order.splice(order.begin(), order, it);", "summary": "Relinks a list node to another position in O(1) with zero heap allocation or iterator invalidation."},
                {"name": "std::list::emplace_front", "signature": "order_.emplace_front(k, std::move(v));", "summary": "Constructs a new MRU node in place at the front of the list."},
                {"name": "std::unordered_map::find", "signature": "auto it = map_.find(key);", "summary": "O(1) average lookup that does not insert missing keys (unlike operator[])."},
                {"name": "std::unordered_map::contains", "signature": "if (map_.contains(key)) { ... }", "summary": "C++20 membership test without constructing an iterator."},
                {"name": "std::unordered_map::emplace", "signature": "map_.emplace(key, order_.begin());", "summary": "Inserts a key/iterator pair in place without overwriting existing entries."},
                {"name": "std::optional<V>", "signature": "std::optional<V> get(const K& key);", "summary": "Value-based hit/miss return type avoiding sentinel values and exceptions."},
                {"name": "std::list::iterator", "signature": "std::unordered_map<K, std::list<std::pair<K,V>>::iterator> map_;", "summary": "Stable iterator type stored in the hash index; remains valid across splice and list growth."},
                {"name": "std::exchange / std::move", "signature": "it->second->second = std::move(value);", "summary": "Moves values into cache nodes without deep copying."}
            ],
            "starter": r"""#include <iostream>
#include <list>
#include <optional>
#include <string>
#include <unordered_map>
#include <utility>

template <typename K, typename V>
class LRUCache {
    std::size_t cap_;
    std::list<std::pair<K, V>> order_;
    std::unordered_map<K, typename std::list<std::pair<K, V>>::iterator> map_;
public:
    explicit LRUCache(std::size_t cap) : cap_(cap) {}
    std::optional<V> get(const K& k) {
        auto it = map_.find(k);
        if (it == map_.end()) return std::nullopt;
        order_.splice(order_.begin(), order_, it->second);
        return it->second->second;
    }
    void put(const K& k, V v) {
        if (auto it = map_.find(k); it != map_.end()) {
            it->second->second = std::move(v);
            order_.splice(order_.begin(), order_, it->second);
            return;
        }
        if (cap_ == 0) return;
        if (order_.size() == cap_) {
            map_.erase(order_.back().first);
            order_.pop_back();
        }
        order_.emplace_front(k, std::move(v));
        map_.emplace(k, order_.begin());
    }
    std::size_t size() const { return order_.size(); }
};

int main() {
    LRUCache<std::string, int> cache(2);
    cache.put("joker", 99);
    cache.put("panther", 95);
    std::cout << "joker=" << cache.get("joker").value_or(-1) << "\n";
    cache.put("skull", 88); // evicts panther!
    std::cout << "panther=" << cache.get("panther").value_or(-1)
              << " skull=" << cache.get("skull").value_or(-1)
              << " size=" << cache.size() << "\n";
    LRUCache<std::string, int> zero(0);
    zero.put("x", 1);
    std::cout << "zero_size=" << zero.size() << "\n";
    return 0;
}
""",
            "quiz": [
                {
                    "id": "cpp-m10-q1", "kind": "concept",
                    "question": "Why does `LRUCache` use `std::list::splice` instead of `erase` + `push_front`?",
                    "options": ["`splice` moves the existing node pointers in O(1) with ZERO memory allocation and keeps the map iterator valid", "`erase` is O(n)", "`push_front` invalidates the hash map", "No difference"],
                    "answer": 0,
                    "explanation": "`splice` only rewires prev/next pointers — zero malloc/free and zero iterator invalidation!"
                },
                {
                    "id": "cpp-m10-q2", "kind": "predict",
                    "question": "In the starter `main()`, which key gets evicted when `cache.put(\"skull\", 88)` runs?",
                    "options": ["joker", "panther (because `get(\"joker\")` promoted joker to MRU)", "skull", "None"],
                    "answer": 1,
                    "explanation": "Accessing `joker` moved it to the front, leaving `panther` at the LRU tail to be evicted."
                },
                {
                    "id": "cpp-m10-q3", "kind": "concept",
                    "question": "Why mark single-argument constructors like `explicit LRUCache(size_t cap)` as `explicit`?",
                    "options": ["Makes it faster", "Prevents accidental implicit conversions like `LRUCache c = 5;`", "Required by templates", "Allows copy construction"],
                    "answer": 1,
                    "explanation": "`explicit` prevents surprising implicit type conversions while keeping `LRUCache(2)` clean."
                },
                {
                    "id": "cpp-m10-q4", "kind": "bug",
                    "question": "Why does this `get` implementation corrupt the cache?",
                    "code": "std::optional<V> get(const K& k) {\n    auto& node = map_[k];          // missing key?\n    order_.splice(order_.begin(), order_, node);\n    return node->second;\n}",
                    "options": ["`splice` cannot take a single node", "`map_[k]` default-constructs and inserts a map entry on a miss, leaving a dangling/invalid list iterator", "It returns a copy of the optional", "`auto&` cannot bind to an iterator"],
                    "answer": 1,
                    "explanation": "`operator[]` inserts a default-constructed list iterator for missing keys, which is invalid and corrupts eviction/order invariants. Use `find()` and return `nullopt`."
                },
                {
                    "id": "cpp-m10-q5", "kind": "concept",
                    "question": "What is the average time complexity of `get`, `put`, and eviction in this LRU design?",
                    "options": ["O(n) for get, O(1) for put", "O(log n) for all operations", "O(1) average for get, put, update, and eviction", "O(n log n) because of the list"],
                    "answer": 2,
                    "explanation": "Hash map lookup is O(1) average and list splice/pop_front/pop_back are O(1), so every cache operation runs in constant average time."
                }
            ]
        }
    ]
