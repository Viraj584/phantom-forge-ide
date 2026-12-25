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
            "body_md": """## 1. Mental Model: RAII — Resource Acquisition Is Initialization
In C you remember to call `free()`, `fclose()`, and `unlock()` on every return path. In modern C++, **scope IS lifetime**:
```
{
    auto p = std::make_unique<int>(9001);   // owns heap int
    // ... even if an exception or early return happens ...
} // <-- ~unique_ptr() AUTOMATICALLY calls delete here! Zero leaks, zero GC!
```
- **Rule of Zero:** Prefer `std::unique_ptr`, `std::vector`, `std::string`, and `std::lock_guard` so you NEVER write raw `new` or `delete`!
- **References (`const T&`)**: non-null alias — pass large objects by `const T&` to avoid copying.

## 2. Systems Connection
Toggle **X-Ray** at `-O2`: `std::unique_ptr` compiles down to the **exact same machine code** as a raw C pointer!""",
            "builtins": [
                {"name": "std::make_unique<T>", "signature": "auto p = std::make_unique<T>(args...);", "summary": "Creates sole-ownership heap pointer with zero overhead vs raw pointer."},
                {"name": "std::make_shared<T>", "signature": "auto s = std::make_shared<T>(args...);", "summary": "Atomic refcounted shared ownership (single allocation for object + control block)."},
                {"name": "const T&", "signature": "void print(const std::string& s);", "summary": "Read-only reference parameter avoiding deep copies."}
            ],
            "starter": """#include <iostream>
#include <memory>

struct ScopeGuard {
    const char* name;
    ~ScopeGuard() { std::cout << "Cleaned up: " << name << "\\n"; }
};

int main() {
    ScopeGuard g{"PalaceSession"};
    auto score = std::make_unique<int>(9001);
    std::cout << "Score: " << *score << "\\n";
    return 0;
}
""",
            "quiz": [
                {
                    "id": "cpp-m01-q1", "kind": "concept",
                    "question": "Can you copy a `std::unique_ptr<int>` with `auto b = a;`?",
                    "options": ["Yes, it deep-copies the int", "No — `unique_ptr` is move-only (`std::move(a)`) to enforce single ownership", "Yes, it increments a refcount", "Only in C++20"],
                    "answer": 1,
                    "explanation": "`unique_ptr` deletes its copy constructor so two pointers can never double-free the same object."
                },
                {
                    "id": "cpp-m01-q2", "kind": "concept",
                    "question": "Why prefer `std::make_shared<T>(...)` over `std::shared_ptr<T>(new T(...))`?",
                    "options": ["Single combined heap allocation for object + control block (better cache locality & exception safety)", "make_shared uses stack memory", "shared_ptr(new T) doesn't compile", "make_shared avoids atomic refcounts"],
                    "answer": 0,
                    "explanation": "`make_shared` fuses the control block and object into 1 heap allocation instead of 2."
                },
                {
                    "id": "cpp-m01-q3", "kind": "predict",
                    "question": "When does `~ScopeGuard()` run in the starter code?",
                    "options": ["Never", "Deterministically when `main()` exits its scope (after printing Score)", "Whenever the garbage collector runs", "Before printing Score"],
                    "answer": 1,
                    "explanation": "C++ runs destructors deterministically in reverse order of construction on scope exit."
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
            "body_md": """## 1. Mental Model: Default to `std::vector` (Contiguous Memory Wins!)
```
std::vector<int>:   [ 10 | 20 | 30 | 40 | _ | _ ]  <── 1 cache line! Hardware prefetcher loves it!
std::list<int>:     [10]──► ... ──► [20]──► ...    <── pointer chasing = cache misses!
```
- **Non-owning Views (Zero Copy!):**
  - `std::string_view`: `(const char* ptr, size_t len)` — slices strings in O(1) with ZERO heap allocation!
  - `std::span<T>`: non-owning view over any contiguous `vector`, `std::array`, or C array!
- **Trap:** `v.push_back(x)` may reallocate the backing array — invalidating existing pointers/iterators into `v`! Call `v.reserve(N)` upfront when size is known.

## 2. Systems Connection
Passing `std::string_view` instead of `const std::string&` eliminates hidden heap allocations when callers pass string literals.""",
            "builtins": [
                {"name": "std::vector<T>", "signature": "v.reserve(1024); v.emplace_back(...);", "summary": "Contiguous dynamic array — default container for 90% of C++ code."},
                {"name": "std::string_view", "signature": "void parse(std::string_view sv);", "summary": "Zero-copy non-owning string slice (16 bytes: ptr + len)."},
                {"name": "std::span<T>", "signature": "int sum(std::span<const int> xs);", "summary": "Bounds-aware non-owning view over any contiguous buffer (C++20)."},
                {"name": "std::unordered_map", "signature": "auto [it, ok] = m.try_emplace(k, v);", "summary": "Hash map with O(1) average lookup; try_emplace avoids wasted construction."}
            ],
            "starter": """#include <iostream>
#include <span>
#include <string_view>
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
    std::cout << tag.substr(0, 7) << " sum=" << sum_view(v) << "\\n";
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
            "body_md": """## 1. Mental Model: Lambdas Are Anonymous Structs with `operator()`
```cpp
int scale = 2;
auto fn = [scale](int x) { return x * scale; };
// Compiles to: struct __Lambda { int scale; int operator()(int x) const { return x * scale; } };
```
- **Capture Trap:** Never return a lambda capturing local variables by reference `[&]` after the function returns (dangling reference!).
- **C++20 Ranges:** Compose lazy pipelines with `|` (`std::views::filter | std::views::transform`) — zero intermediate `vector` allocations!

## 2. Systems Connection
STL algorithms like `std::ranges::sort`, `std::partition`, and `std::lower_bound` are heavily vectorized and battle-tested against subtle edge cases.""",
            "builtins": [
                {"name": "std::ranges::sort", "signature": "std::ranges::sort(v, std::greater<>{});", "summary": "C++20 range sort without noisy `.begin(), .end()` boilerplate."},
                {"name": "std::views::filter / transform", "signature": "v | views::filter(p) | views::transform(f)", "summary": "Lazy zero-allocation data pipeline views."},
                {"name": "std::lower_bound", "signature": "std::ranges::lower_bound(v, key)", "summary": "O(log n) binary search returning first element >= key."}
            ],
            "starter": """#include <algorithm>
#include <iostream>
#include <ranges>
#include <vector>

int main() {
    std::vector<int> v{42, 7, 19, 3, 25, 12};
    std::ranges::sort(v, std::greater<>{});
    auto pipeline = v | std::views::filter([](int x) { return x >= 10; })
                      | std::views::transform([](int x) { return x * 2; });
    for (int x : pipeline) std::cout << x << ' ';
    std::cout << "\\n";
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
            "body_md": """## 1. Mental Model: Templates Generate Specialized Machine Code Per Type
```
clamp_val<int>    ──► specialized native int instructions (zero vtable!)
clamp_val<double> ──► specialized SSE double instructions
```
- **C++20 Concepts (`template <std::integral T>` or `auto clamp(std::integral auto x)`):** Replace 200-line cryptic template errors with crisp 1-line constraint diagnostics!
- **`constexpr` / `consteval`:** Evaluates functions **at compile time** — the runtime binary simply loads the precomputed constant!

## 2. Systems Connection
Inspect `constexpr` lookup tables in **X-Ray**: the loop vanishes completely into a single `mov` constant!""",
            "builtins": [
                {"name": "std::integral / floating_point", "signature": "template <std::integral T>", "summary": "Standard C++20 concepts in <concepts>."},
                {"name": "requires clause", "signature": "requires(T a) { a + a; }", "summary": "Custom compile-time interface constraints."},
                {"name": "constexpr / if constexpr", "signature": "if constexpr (sizeof(T) == 8)", "summary": "Compile-time evaluation and dead-branch elimination."}
            ],
            "starter": """#include <concepts>
#include <iostream>

template <std::integral T>
constexpr T clamp_val(T x, T lo, T hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

constexpr int precomputed = clamp_val(150, 0, 100);

int main() {
    std::cout << "compile-time=" << precomputed
              << " runtime=" << clamp_val(-5, 0, 100) << "\\n";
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
            "body_md": """## 1. Mental Model: `std::move` Steals the Internal Pointer in O(1)
```
Copy std::string (O(n)):   allocates new heap buffer + memcpy all bytes!
Move std::string (O(1)):   steals (ptr, size, cap) & nulls out source!
```
- **Crucial Truth:** `std::move(x)` **does NOT move anything itself** — it is simply a compile-time cast `static_cast<T&&>(x)` telling overload resolution *"you are allowed to steal from `x`!"*
- **Trap:** NEVER write `return std::move(local);` — that **disables** Named Return Value Optimization (NRVO) which constructs the object directly in the caller's slot with ZERO moves!

## 2. Systems Connection
Move semantics let `std::vector<std::string>` grow 1,000,000 strings by transferring 24-byte headers instead of copying gigabytes of characters.""",
            "builtins": [
                {"name": "std::move", "signature": "auto b = std::move(a);", "summary": "Casts an lvalue to an rvalue reference (enabling move constructor/assignment)."},
                {"name": "std::forward<T>", "signature": "std::forward<T>(arg)", "summary": "Preserves lvalue/rvalue category inside forwarding templates."},
                {"name": "std::exchange", "signature": "std::exchange(ptr, nullptr)", "summary": "Replaces a value and returns its old value — ideal for writing move constructors."}
            ],
            "starter": """#include <iostream>
#include <string>
#include <utility>

int main() {
    std::string card = "TAKE YOUR HEART — PHANTOM FORGE";
    const void* before = card.data();
    std::string moved = std::move(card);
    std::cout << "Moved: " << moved << "\\n"
              << "Same heap buffer? " << (before == moved.data() ? "YES (O(1) steal!)" : "SSO copy")
              << " | old size=" << card.size() << "\\n";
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
            "body_md": """## 1. Mental Model: How Virtual Dispatch Works in Memory
Every object with a `virtual` method carries a hidden 8-byte `vptr` pointing to its class's static table of function pointers:
```
Derived obj:  [ vptr ──► Derived::vtable [ &Derived::run, &Derived::~Derived ] | fields... ]
```
### 3 Rules of Safe C++ OOP
1. **Always add `virtual ~Base() = default;`** on any polymorphic base class (otherwise `delete base_ptr` leaks derived fields — UB!).
2. **Always mark overrides `override`** so typos fail at compile time.
3. **Avoid Object Slicing:** Store polymorphic objects via `std::unique_ptr<Base>` — NEVER by value in `std::vector<Base>`!""",
            "builtins": [
                {"name": "virtual / override / final", "signature": "void tick() override final;", "summary": "Explicit polymorphic dispatch; `final` enables compiler devirtualization."},
                {"name": "virtual ~Base() = default", "signature": "virtual ~Node() = default;", "summary": "Guarantees derived destructors run through base pointers."}
            ],
            "starter": """#include <iostream>
#include <memory>
#include <vector>

struct Pass {
    virtual ~Pass() = default;
    virtual const char* name() const = 0;
};
struct Lexer final : Pass { const char* name() const override { return "Lexer"; } };
struct CodeGen final : Pass { const char* name() const override { return "CodeGen"; } };

int main() {
    std::vector<std::unique_ptr<Pass>> passes;
    passes.push_back(std::make_unique<Lexer>());
    passes.push_back(std::make_unique<CodeGen>());
    for (const auto& p : passes) std::cout << "Running pass: " << p->name() << "\\n";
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
            "body_md": """## 1. Mental Model: Value-Based Error & AST Modeling (No Exceptions Needed!)
Modern C++ brings Rust-style algebraic data types directly onto the stack with **zero heap allocation**:
- **`std::optional<T>`**: either a `T` or `std::nullopt` (replaces magic `-1` / `nullptr` sentinel returns!).
- **`std::variant<A, B, C>`**: type-safe tagged union — awesome for JSON/AST nodes without `virtual` vtable overhead!
- **`std::visit`**: compile-time exhaustive pattern match over every alternative in a `variant`.

## 2. Systems Connection
Parsers, game states, and network protocol packets modeled with `std::variant` stay flat on the stack in contiguous vectors.""",
            "builtins": [
                {"name": "std::optional<T>", "signature": "opt.value_or(default)", "summary": "Explicit nullable value on the stack with zero heap allocation."},
                {"name": "std::variant<Ts...>", "signature": "std::visit(visitor, v)", "summary": "Type-safe discriminated union with exhaustive compile-time dispatch."},
                {"name": "Structured Bindings", "signature": "auto [k, v] = *it;", "summary": "Unpacks pairs, tuples, and structs cleanly."}
            ],
            "starter": """#include <iostream>
#include <optional>
#include <string>
#include <variant>

using Value = std::variant<int, double, std::string>;

std::optional<int> parse_port(int p) {
    if (p < 1 || p > 65535) return std::nullopt;
    return p;
}

int main() {
    auto port = parse_port(4317);
    std::cout << "port=" << port.value_or(8080) << "\\n";
    Value v = std::string("Phantom");
    std::visit([](const auto& x) { std::cout << "variant=" << x << "\\n"; }, v);
}
""",
            "quiz": [
                {
                    "id": "cpp-m07-q1", "kind": "concept",
                    "question": "Where does `std::optional<int>` store its integer value?",
                    "options": ["On the heap via `new`", "Inline inside the `optional` object itself (stack/value semantics, zero heap allocation)", "In a global pool", "In a `shared_ptr`"],
                    "answer": 1,
                    "explanation": "`std::optional<T>` stores `T` inline alongside a `bool` flag — zero heap allocation."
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
            "body_md": """## 1. Mental Model: RAII Makes Concurrency Exception-Safe
- **`std::jthread` (C++20):** Automatically calls `.join()` in its destructor (unlike `std::thread`, which calls `std::terminate()` if you forget to join!).
- **`std::scoped_lock lock(m1, m2);`:** Locks multiple mutexes simultaneously using a deadlock-avoidance algorithm AND unlocks on scope exit.
- **`std::atomic<T>`:** Lock-free atomic counters & flags with explicit memory ordering.

## 2. Systems Connection
High-throughput C++ backends combine thread pools (`jthread`), bounded queues (`mutex` + `condition_variable`), and lock-free `std::atomic` telemetry counters.""",
            "builtins": [
                {"name": "std::jthread", "signature": "std::jthread t(worker);", "summary": "C++20 auto-joining thread with cooperative stop_token."},
                {"name": "std::scoped_lock", "signature": "std::scoped_lock lk(mtx);", "summary": "RAII mutex guard (supports locking multiple mutexes deadlock-free)."},
                {"name": "std::atomic<T>", "signature": "std::atomic<int> n{0}; n.fetch_add(1);", "summary": "Lock-free thread-safe primitive operations."}
            ],
            "starter": """#include <atomic>
#include <iostream>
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
    std::cout << "Atomic total=" << total.load() << "\\n";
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
                    "options": ["A random number <= 4000", "4000", "1000", "Deadlock"],
                    "answer": 1,
                    "explanation": "4 threads × 1000 atomic `fetch_add(1)` operations joined before reading guarantees exact `4000`."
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
            "body_md": """## 1. Mental Model: Optimize for the CPU Cache, Not Just Big-O
```
AoS (Array of Structs):  [x,y,z,hp,name...] [x,y,z,hp,name...]  <-- drags unused fields into L1 cache
SoA (Struct of Arrays):  xs:[x,x,x,x]  ys:[y,y,y,y]             <-- packs 8 floats per AVX2 SIMD register!
```
- **Small String Optimization (SSO):** Short `std::string`s (<= 15 bytes in libstdc++) live directly inside the 32-byte stack object with **ZERO heap allocation**!
- **Auto-Vectorization:** Simple contiguous loops over `std::vector<float>` compile under `-O3` to AVX/SSE vector instructions — verify right now in **X-Ray**!""",
            "builtins": [
                {"name": "std::accumulate / reduce", "signature": "std::reduce(v.begin(), v.end())", "summary": "Associative reduction friendly to SIMD auto-vectorization."},
                {"name": "[[likely]] / [[unlikely]]", "signature": "if (err) [[unlikely]] { ... }", "summary": "C++20 branch-prediction hints for hot loops."}
            ],
            "starter": """#include <iostream>
#include <numeric>
#include <vector>

struct ParticlesSoA {
    std::vector<float> x, vx;
    void step(float dt) {
        for (size_t i = 0; i < x.size(); ++i) x[i] += vx[i] * dt;
    }
};

int main() {
    ParticlesSoA p{{0.f, 1.f, 2.f, 3.f}, {10.f, 10.f, 10.f, 10.f}};
    p.step(0.5f);
    std::cout << "sum x=" << std::accumulate(p.x.begin(), p.x.end(), 0.0f) << "\\n";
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
                    "explanation": "Most short strings never touch the heap thanks to SSO."
                },
                {
                    "id": "cpp-m09-q3", "kind": "concept",
                    "question": "What optimization flag enables aggressive loop auto-vectorization and inlining in `g++`?",
                    "options": ["-O0", "-g", "-O3", "-Wall"],
                    "answer": 2,
                    "explanation": "`-O3` enables loop vectorization, function cloning, and aggressive inlining."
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
            "body_md": """## 1. Mental Model: Combining Hash Map + Doubly Linked List for O(1) Everything
```
unordered_map<K, list::iterator> ──► O(1) jump directly to node in std::list!
std::list<pair<K, V>>:  [MRU Front] <--> [...] <--> [LRU Back (evict!)]
`list.splice(begin(), list, it)` moves any node to the front in O(1) with ZERO allocations!
```

## 2. Hardcore Capstone Task
Run this generic O(1) C++20 LRU Cache, inspect its output, then conquer **BOSS EXAM · C++20 Top-K Elements**!""",
            "builtins": [
                {"name": "std::list::splice", "signature": "order.splice(order.begin(), order, it);", "summary": "Relinks a list node to the front in O(1) with zero heap allocations or iterator invalidation."}
            ],
            "starter": """#include <iostream>
#include <list>
#include <optional>
#include <string>
#include <unordered_map>

template <typename K, typename V>
class LRUCache {
    size_t cap_;
    std::list<std::pair<K, V>> order_;
    std::unordered_map<K, typename std::list<std::pair<K, V>>::iterator> map_;
public:
    explicit LRUCache(size_t cap) : cap_(cap) {}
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
        if (order_.size() == cap_) {
            map_.erase(order_.back().first);
            order_.pop_back();
        }
        order_.emplace_front(k, std::move(v));
        map_[k] = order_.begin();
    }
};

int main() {
    LRUCache<std::string, int> cache(2);
    cache.put("joker", 99);
    cache.put("panther", 95);
    std::cout << "joker=" << cache.get("joker").value_or(-1) << "\\n";
    cache.put("skull", 88); // evicts panther!
    std::cout << "panther=" << cache.get("panther").value_or(-1)
              << " skull=" << cache.get("skull").value_or(-1) << "\\n";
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
                }
            ]
        },
    ]
