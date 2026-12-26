"""Deep C++20 Chapters 17-18: Variadic Templates/Folds & Coroutines/Modules."""

from . import make_lesson

# ─────────────────────────────────────────────────────────────────────────────
# CHAPTER 17 · Packs, folds and compile-time traversal
# ─────────────────────────────────────────────────────────────────────────────

_CH17_STARTER = r"""#include <cstddef>
#include <iostream>
#include <tuple>
#include <utility>

struct Row {
    int id;
    char tag;
    int count;
};

template <class Tuple, std::size_t... I>
void emit(const Tuple& t, std::index_sequence<I...>) {
    ((void)(std::cout << (I == 0 ? "" : ":") << std::get<I>(t)), ...);
}

int main() {
    Row row{7, 'A', 3};
    auto fields = std::tie(row.id, row.tag, row.count);
    constexpr auto n = std::tuple_size_v<decltype(fields)>;
    emit(fields, std::make_index_sequence<n>{});
    std::cout << '\n';
}
"""

_CH17_BROKEN = r"""#include <cstddef>
#include <iostream>
#include <tuple>
#include <utility>

struct Row {
    int id;
    char tag;
    int count;
};

template <class Tuple, std::size_t... I>
void emit(const Tuple& t, std::index_sequence<I...>) {
    ((void)(std::cout << (I == 0 ? "" : ":") << std::get<I>(t)), ...);
}

int main() {
    Row row{7, 'A', 3};
    auto fields = std::tie(row.id, row.tag, row.count);
    constexpr auto n = std::tuple_size_v<decltype(fields)>;
    emit(fields, std::make_index_sequence<n - 1>{});
    std::cout << '\n';
}
"""

_CH17_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine building a logging function `log(42, "ms", 3.14, 'A')` or serializing a `struct Row { int id; char tag; int count; }` into `"7:A:3"`. A normal C++ array or `std::vector` can only hold elements of **one single type** — and a runtime `for (int i = 0; i < 3; ++i)` loop cannot call `std::get<i>(tuple)` because `std::get<0>` returns `int`, `std::get<1>` returns `char`, and C++ must know every expression's exact return type at compile time!

That is why C++ gives us **variadic templates** (parameter packs), **fold expressions**, **type traits**, and **`std::index_sequence`**.

#### The Everyday Analogy: Conveyor Belt, Automated Stamp, and Punch Card
1. **Parameter Pack (`template <class... Args>` / `Args... args`):** Picture a **conveyor belt** carrying zero, one, or twenty differently shaped boxes (`int`, `char`, `const char*`). The `...` to the **left** of a name declares a pack; the `...` to the **right** of a pattern **expands** (stamps out) that pattern once per box! `sizeof...(Args)` counts how many boxes are on the belt at compile time without running anything.
2. **Fold Expression (`(... + args)` / `(args + ...)`):** Picture an **automated assembly arm** that drops a binary operator between every neighboring box on the belt at compile time — generating flat, straight-line machine code with zero recursion and zero runtime loops!
   - **Unary Left Fold** `(... - args)`: groups from the left → `((a - b) - c)`.
   - **Unary Right Fold** `(args - ...)`: groups from the right → `(a - (b - c))`.
   - **Binary Fold** `(0 + ... + args)`: includes an explicit identity seed `0`, so even an **empty pack** works cleanly!
3. **`std::index_sequence<0, 1, 2>` (The Compile-Time Punch Card):** Since a runtime `i` can't be passed to `std::get<I>(t)`, `std::make_index_sequence<3>{}` creates an empty zero-byte tag whose **type** carries the compile-time pack `0, 1, 2`. Expanding `std::get<I>(t)` over `I...` generates three separate, statically typed calls!

---

### 2. Under the Hood: Object Layout, CPU Cache & Compiler Internals

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Parentheses change subtraction — `8 - (3 - 1)` is `6` while `(8 - 3) - 1` is `4` — so where you put `...` decides whether a fold groups from the right or the left, and adding a starter `0` keeps an empty conveyor belt from crashing the build! To print a mixed-type tuple (`int`, `char`, `int`), the compiler stamps out a compile-time punch card (`0, 1, 2`) and unfolds three strictly ordered print statements with `(void)` protecting the comma.
>
> - **Grouping from right vs left & starter seed for an empty belt** → **Fold associativity (`(args - ...)` vs `(... - args)`) & binary seed `(0 + ... + args)`**: Right vs left grouping changes non-associative results (`6` vs `4`), while an explicit seed makes empty packs well-formed.
> - **Compile-time punch card `0, 1, 2` replacing a runtime `for` index** → **`std::make_index_sequence<3>` + `std::get<I>(t)`**: Expands `std::get<0>`, `std::get<1>`, and `std::get<2>` statically over `std::tie` references (`int&`, `char&`, `int&`) with zero runtime dispatch.
> - **Shielding each comma step from custom overloads** → **`(void)` cast in comma fold**: Forces the built-in left-to-right comma operator so fields always print in exact `0, 1, 2` order.

Watch how the compiler expands folds and `std::index_sequence` into straight-line code BEFORE machine code generation:

```text
1) RIGHT FOLD vs. LEFT FOLD ASSOCIATIVITY (pack = 8, 3, 1)
==========================================================================
  Unary Right Fold: (args - ...)   ==>   8 - (3 - 1)   =  8 - 2  =  6
  Unary Left  Fold: (... - args)   ==>  (8 - 3) - 1    =  5 - 1  =  4
  Binary Left Fold: (0 + ... + args) on EMPTY pack ()  ==>  0  (valid!)
  Unary Fold:       (args + ...)     on EMPTY pack ()  ==>  COMPILE ERROR!

2) COMPILE-TIME TUPLE TRAVERSAL WITH std::index_sequence
==========================================================================
  Row row{7, 'A', 3};
  auto fields = std::tie(row.id, row.tag, row.count);
  // Type of fields: std::tuple<int&, char&, int&>  (non-owning references!)

  std::make_index_sequence<3>{}  ==>  std::index_sequence<0, 1, 2>{}

  Compiler expands: ((void)(std::cout << (I==0 ? "" : ":") << std::get<I>(t)), ...);
  into THREE strictly ordered statements (comma operator runs left-to-right!):
    (void)(std::cout << ""  << std::get<0>(t)),   // prints 7  (int&)
    (void)(std::cout << ":" << std::get<1>(t)),   // prints :A (char&)
    (void)(std::cout << ":" << std::get<2>(t));   // prints :3 (int&)
```

Why cast each element to **`(void)`** inside a comma fold? Because C++ allows weird user-defined types to overload `operator,`! Casting each sub-expression to `void` guarantees the compiler uses the **built-in comma operator**, which always evaluates strictly left-to-right with zero surprises.

#### Line-by-Line Hand-Trace Table (`emit` on `Row{7, 'A', 3}`)

| Step | Compile-Time `I` | `std::get<I>(t)` Type | Separator | Output Appended | Why |
|---|---|---|---|---|---|
| 1 | `I = 0` | `int&` (`row.id = 7`) | `""` (`I == 0`) | `"7"` | First item prints without leading colon. |
| 2 | `I = 1` | `char&` (`row.tag = 'A'`) | `":"` | `":A"` | Resolves `operator<<(char)` directly at compile time! |
| 3 | `I = 2` | `int&` (`row.count = 3`) | `":"` | `":3"` | Zero runtime type switches or virtual calls. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Parameter Packs, `sizeof...`, and Fold Associativity
Notice the parentheses around every fold expression — `(args - ...)` — they are a **required** part of C++ fold grammar! And see how seeding a binary fold `(0 + ... + args)` safely handles `sum_all()` with zero arguments.

```cpp
#include <iostream>

template <class... Args>
void compare_folds(Args... args) {
    std::cout << "count=" << sizeof...(Args)
              << " right=" << (args - ...)
              << " left=" << (... - args) << '\n';
}

template <class... Args>
int sum_all(Args... args) {
    return (0 + ... + args);   // Seed 0 makes empty sum_all() == 0!
}

int main() {
    compare_folds(8, 3, 1);
    std::cout << "sum3=" << sum_all(10, 20, 30)
              << " sum0=" << sum_all() << '\n';
}
```

#### Walkthrough 2 (Subtle Twist): Type Traits (`remove_cvref_t`) + `if constexpr` Filtering
If you pass `const int&` to `std::is_integral_v<T>`, it returns **`false`** because a *reference* is not an integer! Always normalize `T` with **`std::remove_cvref_t<T>`** (strips `const`, `volatile`, `&`, and `&&` in one shot) before querying type traits:

```cpp
#include <iostream>
#include <type_traits>

template <class T>
int extract_int(T&& x) {
    using Clean = std::remove_cvref_t<T>;
    if constexpr (std::is_integral_v<Clean> && !std::is_same_v<Clean, bool>) {
        return static_cast<int>(x);
    } else {
        return 0;   // Skip strings, floats, bools cleanly at compile time!
    }
}

template <class... Args>
int sum_integers_only(const Args&... args) {
    return (0 + ... + extract_int(args));
}

int main() {
    int n = 5;
    std::cout << sum_integers_only(2, "skip", true, n, 3.5)
              << ' ' << sum_integers_only() << '\n';
}
```

#### Walkthrough 3 (Production): Zero-Overhead Reflection Protocol via `std::tie` + `std::apply`
C++20 does not yet have built-in reflection over arbitrary class fields, so production libraries expose a tiny 1-line `tie_fields()` method returning `std::tie(...)`. Once you have a tuple, **`std::apply`** (or `std::make_index_sequence`) unlocks generic printing, equality, and hashing for any struct!

```cpp
#include <cstddef>
#include <iostream>
#include <string>
#include <tuple>
#include <utility>

struct Metric {
    std::string host;
    int cpu;
    int mem;
    auto tie_fields() const { return std::tie(host, cpu, mem); }
};

template <class Tuple, std::size_t... I>
void print_csv_impl(const Tuple& t, std::index_sequence<I...>) {
    ((void)(std::cout << (I == 0 ? "" : ",") << std::get<I>(t)), ...);
    std::cout << '\n';
}

template <class Record>
void print_csv(const Record& rec) {
    auto fields = rec.tie_fields();
    constexpr std::size_t N = std::tuple_size_v<decltype(fields)>;
    print_csv_impl(fields, std::make_index_sequence<N>{});
}

int main() {
    Metric m{"node-01", 64, 128};
    print_csv(m);
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Tool | Heterogeneous Types? | Runtime Overhead | Empty Input Behavior | Best Use Case |
|---|---|---|---|---|
| Fold expression (`...`) | **Yes** | Zero (inlined) | Binary fold uses seed; `&&`=true, `\|\|`=false, `,`=void | Variadic logging, checks, reductions |
| `std::index_sequence` | **Yes** (with `std::tuple`) | Zero (compile-time tag) | Generates 0 statements | Indexing tuples, zipping packs |
| `std::initializer_list<T>` | No (single `T` only) | Tiny pointer+length | Empty list `{}` | Homogeneous braces `{1, 2, 3}` |
| C++11 recursive templates | **Yes** | Zero (but slower compile) | Needs separate base overload | Legacy pre-C++17 code |

> **Famous Trap + Official Fix — Runtime Index `i` Cannot Index `std::get<i>(tuple)`**
>
> **Trap:** Writing `for (size_t i = 0; i < 3; ++i) std::cout << std::get<i>(t);` fails to compile! Because `i` is a runtime variable, the compiler cannot know which return type (`int` vs `char` vs `std::string`) `std::get<i>(t)` produces!
> ```text
> // DOES NOT COMPILE: `i` is not a compile-time constant expression!
> for (std::size_t i = 0; i < 3; ++i) std::cout << std::get<i>(fields);
> ```
> **Official Fix:** Pass `std::make_index_sequence<std::tuple_size_v<Tuple>>{}` to a helper template parameterized by `std::size_t... I` and expand with a comma fold!

> **Famous Trap + Official Fix — Returning `std::tie(local)` Creates Dangling References!**
>
> **Trap:** `std::tie(a, b)` builds a `std::tuple<int&, int&>` holding **references** (NOT copies!). Returning `std::tie(local_a, local_b)` from a function returns references to dead stack variables (UB!). Similarly, never drop `(void)` from a comma fold or forget that `std::is_integral_v<const int&>` is `false` without `std::remove_cvref_t<T>`.
>
> **Official Fix:** Return `std::tuple{a, b}` / `std::make_tuple(a, b)` when returning by value; only use `std::tie` when the referenced struct outlives the tuple!

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Asking "are all apples in this basket fresh?" stops inspecting the very moment you hit the first rotten apple (and says "yes" for an empty basket!), while counting fresh apples starts from `0` so even an empty basket cleanly returns `0` — all without copying a single apple!
>
> - **Simple Rule** → **Engineering Invariant**: Implement `all_match` with a unary `&&` fold `(static_cast<bool>(pred(args)) && ...)` (short-circuiting left-to-right, `true` on empty packs) and `count_matching` with a `std::size_t{0}`-seeded binary `+` fold over `const Args&...` in `constexpr`.
> - **What Breaks First** → **Real Failure Mode**: An unseeded unary `+` fold fails to compile on zero arguments, missing `std::remove_cvref_t<T>` makes traits like `std::is_integral_v<const int&>` return `false`, and returning `std::tie` to locals creates dangling references.

**Systems Design Problem:** Build a compile-time **`all_match(pred, args...)`** and **`count_matching(pred, args...)`** variadic query toolkit that checks heterogeneous arguments with short-circuit evaluation and works cleanly even when called with **zero arguments**.

1. **The Contract**
   - *Input:* A predicate `pred` plus 0 or more arguments `Args&&...`.
   - *Output:* `all_match` returns `bool` (`true` for empty pack, short-circuiting on first `false`); `count_matching` returns `std::size_t` count of elements where `pred(x)` is `true` (`0` for empty pack).
   - *Invariants:* Arguments are evaluated left-to-right; no unnecessary copies (`const Args&...`); works in `constexpr`.
2. **Edge-Case Interrogation**
   - *Empty pack `all_match(pred)`?* → Built-in unary `&&` fold `(pred(args) && ...)` evaluates to `true` (vacuous truth), and `(std::size_t{0} + ... + ...)` evaluates to `0`!
   - *Does `all_match` short-circuit like normal `&&`?* → **Yes!** C++ guarantees built-in `&&` and `||` folds evaluate left-to-right and stop immediately once the result is determined.
   - *What about compile-time bloat?* → Keep variadic packs small (log fields, struct members); use loops for homogeneous runtime vectors!
3. **Plain-English Plan & Hand-Trace**
   - `all_match`: `return (static_cast<bool>(pred(args)) && ...);`
   - `count_matching`: `return (std::size_t{0} + ... + (pred(args) ? std::size_t{1} : std::size_t{0}));`

| Step | Call | Expanded Fold | Evaluations | Result |
|---|---|---|---|---|
| 1 | `all_match(pos, 3, 5, 8)` | `pos(3) && pos(5) && pos(8)` | 3 | `true` |
| 2 | `all_match(pos, 3, -1, 8)` | `pos(3) && pos(-1) && [SKIPPED]` | 2 (short-circuited!) | `false` |
| 3 | `all_match(pos)` | empty unary `&&` fold | 0 | `true` |
| 4 | `count_matching(pos, 3, -1, 8)` | `0 + 1 + 0 + 1` | 3 | `2` |

4. **Annotated Clean Runnable C++20 Code**

```cpp
#include <cstddef>
#include <iostream>

template <class Pred, class... Args>
constexpr bool all_match([[maybe_unused]] Pred pred, const Args&... args) {
    return (static_cast<bool>(pred(args)) && ...);
}

template <class Pred, class... Args>
constexpr std::size_t count_matching([[maybe_unused]] Pred pred, const Args&... args) {
    return (std::size_t{0} + ... + (pred(args) ? std::size_t{1} : std::size_t{0}));
}

int main() {
    auto positive = [](auto x) { return x > 0; };
    static_assert(all_match(positive, 1, 2.5, 9));
    static_assert(all_match(positive));
    static_assert(count_matching(positive, 3, -1, 8.5, 0) == 2);

    int calls = 0;
    auto tracked = [&](int x) { ++calls; return x > 0; };
    bool ok = all_match(tracked, 5, -2, 9);   // Short-circuits before 9!
    std::cout << "ok=" << ok << " calls=" << calls
              << " matches=" << count_matching(positive, 3, -1, 8.5, 0) << '\n';
}
```

5. **Scientific Debugging Habit**
   Whenever a trait or pack expansion behaves surprisingly, print `sizeof...(Args)` and lock your assumptions with `static_assert(std::same_as<std::remove_cvref_t<T>, int>);`. Compile-time assertions give instant truth with zero runtime noise.

---

### 6. Build-It-Yourself Mini-Project Lab

#### Starter Blueprint (Matches the Split Editor)
Run this starter and observe how `std::make_index_sequence<n>` visits `int`, `char`, and `int` in one zero-overhead fold.

```cpp
#include <cstddef>
#include <iostream>
#include <tuple>
#include <utility>

struct Row {
    int id;
    char tag;
    int count;
};

template <class Tuple, std::size_t... I>
void emit(const Tuple& t, std::index_sequence<I...>) {
    ((void)(std::cout << (I == 0 ? "" : ":") << std::get<I>(t)), ...);
}

int main() {
    Row row{7, 'A', 3};
    auto fields = std::tie(row.id, row.tag, row.count);
    constexpr auto n = std::tuple_size_v<decltype(fields)>;
    emit(fields, std::make_index_sequence<n>{});
    std::cout << '\n';
}
```

- **Level 1 · Core:** Write `print_joined(const char* sep, const Args&... args)` using a comma fold that prints any heterogeneous list separated by `sep` and handles 0 arguments cleanly.
- **Level 2 · Edge-Case Armor:** Add a `double weight` field to `Row`, update `std::tie`, and write `sum_numeric_tuple(tuple)` using `std::remove_cvref_t` + `if constexpr` so `char` tags are skipped while numeric fields are summed.
- **Level 3 · Senior Engineer Upgrade:** Implement a generic `bool tuple_all_equal(const TupleA& a, const TupleB& b)` using `std::index_sequence` that compares two same-length tuples element-by-element with short-circuiting `&&`.

**Repair exercise**

The broken code passes `n - 1` to `std::make_index_sequence`, silently dropping `row.count` (`3`) from the output! Fix the sequence count so all three fields print `7:A:3`.

```cpp
// Broken version: upper bound is exclusive, so n - 1 omits index 2!
emit(fields, std::make_index_sequence<n - 1>{});
```
"""

# ─────────────────────────────────────────────────────────────────────────────
# CHAPTER 18 · Coroutine frames and module boundaries
# ─────────────────────────────────────────────────────────────────────────────

_CH18_STARTER = r"""#include <coroutine>
#include <exception>
#include <iostream>

struct Stream {
    struct promise_type {
        int current = 0;
        Stream get_return_object() {
            return Stream{Handle::from_promise(*this)};
        }
        std::suspend_always initial_suspend() noexcept { return {}; }
        std::suspend_always final_suspend() noexcept { return {}; }
        std::suspend_always yield_value(int n) noexcept {
            current = n;
            return {};
        }
        void return_void() noexcept {}
        void unhandled_exception() { std::terminate(); }
    };
    using Handle = std::coroutine_handle<promise_type>;
    Handle h;
    explicit Stream(Handle p) : h(p) {}
    Stream(const Stream&) = delete;
    Stream& operator=(const Stream&) = delete;
    ~Stream() { if (h) h.destroy(); }

    bool next() {
        if (!h || h.done()) return false;
        h.resume();
        return !h.done();
    }
};

Stream numbers() {
    for (int i = 4; i <= 5; ++i) co_yield i;
}

int main() {
    auto s = numbers();
    const char* sep = "";
    while (s.next()) {
        std::cout << sep << s.h.promise().current;
        sep = " ";
    }
    std::cout << '\n';
}
"""

_CH18_BROKEN = r"""#include <coroutine>
#include <exception>
#include <iostream>

struct Stream {
    struct promise_type {
        int current = 0;
        Stream get_return_object() {
            return Stream{Handle::from_promise(*this)};
        }
        std::suspend_always initial_suspend() noexcept { return {}; }
        std::suspend_always final_suspend() noexcept { return {}; }
        std::suspend_never yield_value(int n) noexcept {
            current = n;
            return {};
        }
        void return_void() noexcept {}
        void unhandled_exception() { std::terminate(); }
    };
    using Handle = std::coroutine_handle<promise_type>;
    Handle h;
    explicit Stream(Handle p) : h(p) {}
    Stream(const Stream&) = delete;
    Stream& operator=(const Stream&) = delete;
    ~Stream() { if (h) h.destroy(); }

    bool next() {
        if (!h || h.done()) return false;
        h.resume();
        return !h.done();
    }
};

Stream numbers() {
    for (int i = 4; i <= 5; ++i) co_yield i;
}

int main() {
    auto s = numbers();
    const char* sep = "";
    while (s.next()) {
        std::cout << sep << s.h.promise().current;
        sep = " ";
    }
    std::cout << '\n';
}
"""

_CH18_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Every normal C++ function you have ever written has **two** operations: **call** and **return**. The instant it returns, its stack frame is wiped out — every local variable vanishes forever.

A **C++20 coroutine** adds two new superpowers: **suspend** (pause right in the middle of a loop!) and **resume** (jump back to that exact line later with all your local variables still intact!). Any function whose body uses `co_yield`, `co_await`, or `co_return` is automatically compiled into a **resumable state machine**.

#### The Everyday Analogy: Bookmarked Study Room (Coroutines) & Pre-Printed Menu (Modules)
- **Coroutine Frame = Bookmarked Study Room:** A normal function clears its stack desk on `return`. Any function using `co_yield`, `co_await`, or `co_return` is compiled into a **resumable state machine** storing its bookmark (`suspend_index`) and surviving locals in a **coroutine frame** (usually heap-allocated unless elided). `co_yield 4` pauses with `i = 4` still intact; calling `h.resume()` via your room key (`std::coroutine_handle`) picks up right after the bookmark — **with zero OS threads created!**
- **C++20 Modules = Pre-Compiled Interface Menus:** Instead of `#include` copy-pasting 30,000 lines of headers and leaking macros into every `.cpp`, `export module counts;` compiles its public API once into a Binary Module Interface (BMI) consumed cleanly via `import counts;`.

The 3 coroutine actors: **`promise_type`** (lifecycle hooks: `initial_suspend`, `yield_value`, `return_void`, `unhandled_exception`, `final_suspend`), **Awaiter** (`await_ready`, `await_suspend`, `await_resume`), and **`std::coroutine_handle`** (non-owning 8-byte frame pointer — wrap in move-only RAII!).

---

### 2. Under the Hood: Object Layout, CPU Cache & Compiler Internals

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** When you call a coroutine, it rents a tiny bookmarked locker on the heap holding its "where did I pause?" number (`suspend_index`), its `promise`, and its loop counter `i` — each `next()` unlocks the locker, runs to the next `co_yield`, updates the bookmark, and pauses, until `~Stream()` cleans out the locker! Meanwhile, a C++20 module pre-compiles its public menu (`BMI`) once so importers don't re-chew huge headers.
>
> - **Heap locker storing bookmark + locals between pauses** → **Coroutine frame (`resume_fn*`, `destroy_fn*`, `suspend_index`, `promise`, `i`)**: Preserves local state across `co_yield` without spawning an OS thread.
> - **Pause at start, pause at each yield, pause at finish for RAII cleanup** → **`initial_suspend` / `yield_value` / `final_suspend` (`std::suspend_always`)**: Keeps `h.done() == true` at completion so `~Stream()`'s `h.destroy()` frees the frame safely once.
> - **Pre-compiled public menu vs private kitchen** → **C++20 Named Modules (`export module counts;` → BMI + `.o`)**: Exports only marked symbols via `import counts;` with zero macro leakage.

Look at what the compiler builds inside the coroutine frame when `numbers()` is called and resumed:

```text
COROUTINE FRAME LAYOUT (Heap state machine; move-only RAII handle)
  Stack (caller)              Heap (Coroutine Frame)
  +------------------+        +------------------------------------+
  | Stream s         |        | resume_fn* | destroy_fn*           |
  |  h: 0x6020 ------+------► | suspend_index (0=init,1=yield,2=end)|
  +------------------+        | promise { current=4 } | local i=4  |
                              +------------------------------------+

LIFECYCLE (Lazy Generator: initial_suspend = suspend_always)
  numbers() -> allocates frame, pauses at index 0
  next() #1 -> resume -> i=4 -> co_yield 4 -> current=4 -> PAUSE
  next() #2 -> resume -> i=5 -> co_yield 5 -> current=5 -> PAUSE
  next() #3 -> resume -> loop ends -> final_suspend (done()=true)
  ~Stream() -> h.destroy() frees frame cleanly!
```

And visualize **C++20 Named Modules** (build the module interface unit BEFORE any importer):

```text
  counts.cppm  export module counts; export int next_count(int n);  // -> BMI + .o
  counts.cpp   module counts; int next_count(int n) { return n+1; } // Private impl
  client.cpp   import counts; int x = next_count(4);                // Fast rebuilds!
```

#### Line-by-Line Hand-Trace Table (`Stream numbers()` Yielding `4`, `5`)

| Step | Caller Action | Coroutine Position | `i` in Frame | `promise.current` | `h.done()` |
|---|---|---|---|---|---|
| 1 | `auto s = numbers();` | Paused at `initial_suspend` | uninitialized | `0` | `false` |
| 2 | `s.next()` (call 1) | Runs `i = 4`, pauses at `co_yield 4` | `4` | `4` | `false` |
| 3 | `s.next()` (call 2) | Resumes, `++i` (`5`), pauses at `co_yield 5` | `5` | `5` | `false` |
| 4 | `s.next()` (call 3) | Resumes, `++i` (`6` > `5`), hits `final_suspend` | destroyed | `5` | **`true`** |
| 5 | `~Stream()` | Calls `h.destroy()` | frame freed | frame freed | — |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Inspecting the Standard Awaiters
Every `co_await expr` runs the 3-step awaiter protocol (`await_ready`, `await_suspend`, `await_resume`). C++20 ships two trivial built-in awaiters: `std::suspend_always` (`await_ready() == false`, always pauses) and `std::suspend_never` (`await_ready() == true`, skips pausing):

```cpp
#include <coroutine>
#include <iostream>

template <class Awaiter>
bool is_ready_now(Awaiter a) {
    return a.await_ready();
}

int main() {
    std::cout << "suspend_always.await_ready()=" << is_ready_now(std::suspend_always{})
              << " suspend_never.await_ready()=" << is_ready_now(std::suspend_never{}) << '\n';
}
```

#### Walkthrough 2 (Subtle Twist): Move-Only `Generator<T>` with Exception Propagation & Lazy Pipeline
A reusable `Generator<T>` stores `std::exception_ptr` to rethrow coroutine exceptions cleanly on `next()`, implements move ownership with `std::exchange(o.h_, {})`, AND chains an infinite source into an even-number filter in **O(1) memory** (notice `src` is taken **by value** so nothing dangles!):

```cpp
#include <coroutine>
#include <exception>
#include <iostream>
#include <utility>

template <class T>
struct Generator {
    struct promise_type {
        T current{};
        std::exception_ptr ex{};
        Generator get_return_object() { return Generator{Handle::from_promise(*this)}; }
        std::suspend_always initial_suspend() noexcept { return {}; }
        std::suspend_always final_suspend() noexcept { return {}; }
        std::suspend_always yield_value(T v) noexcept { current = std::move(v); return {}; }
        void return_void() noexcept {}
        void unhandled_exception() noexcept { ex = std::current_exception(); }
    };
    using Handle = std::coroutine_handle<promise_type>;
    Handle h_;
    explicit Generator(Handle h) : h_(h) {}
    Generator(const Generator&) = delete;
    Generator(Generator&& o) noexcept : h_(std::exchange(o.h_, {})) {}
    ~Generator() { if (h_) h_.destroy(); }
    bool next() {
        if (!h_ || h_.done()) return false;
        h_.resume();
        if (h_.promise().ex) std::rethrow_exception(h_.promise().ex);
        return !h_.done();
    }
    const T& value() const { return h_.promise().current; }
};

Generator<int> naturals(int n) { for (;; ++n) co_yield n; }
Generator<int> evens(Generator<int> src) {
    while (src.next()) if (src.value() % 2 == 0) co_yield src.value();
}

int main() {
    auto s = evens(naturals(1));
    for (int k = 0; k < 4 && s.next(); ++k)
        std::cout << s.value() << (k == 3 ? '\n' : ' ');
}
```

#### Walkthrough 3 (Production): Clean Declaration / Implementation Split (Module-Ready API)
Whether you compile with headers today or C++20 named modules (`export module counts;` / `import counts;`) tomorrow, isolate volatile implementation details behind a narrow declaration boundary so consumers rarely recompile:

```cpp
#include <iostream>

int next_count(int n);          // Exportable interface declaration

int next_count(int n) {         // Implementation unit body
    return n + 1;
}

int main() {
    std::cout << next_count(4) << '\n';
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Feature | C++20 Coroutines | OS Threads (`std::jthread`) | C++20 Modules vs. `#include` |
|---|---|---|---|
| Concurrency model | Cooperative single-thread suspend/resume | Preemptive parallel execution | Build-time interface isolation |
| Memory footprint | Tens of bytes (frame) | ~1–8 MB OS thread stack | Binary Module Interface (BMI) |
| Context switch cost | ~few nanoseconds (function call) | ~microseconds (OS kernel) | Faster incremental rebuilds |
| Isolation / safety | Watch reference lifetimes! | Watch data races / locks! | No macro leakage across `import` |

> **Famous Trap + Official Fix — Dangling Reference Parameters Across Suspension!**
>
> **Trap:** Copying a reference into a coroutine frame **does NOT extend the lifetime of a temporary argument!**
> ```text
> // CATASTROPHIC BUG: temporary std::string dies at the semicolon!
> IntGen scan_chars(const std::string& text) {
>     for (char c : text) co_yield c;   // Suspended at initial_suspend!
> }
> auto g = scan_chars(std::string("hello")); // Temporary DESTROYED here!
> g.next();                                  // USE-AFTER-FREE on `text`!
> ```
> **Official Fix:** Pass parameters **by value** into coroutines (`IntGen scan_chars(std::string text)`) so the coroutine frame owns its own copy safely for as long as the coroutine lives!

> **Famous Trap + Official Fix — Resuming a Finished Coroutine or Double-Destroying a Handle**
>
> **Trap:** Calling `h.resume()` when `h.done()` is already `true` — or letting two copies of a `Stream` both call `h.destroy()` — is immediate **Undefined Behavior**! Also, if `final_suspend()` returned `std::suspend_never`, the frame would self-destruct automatically and then `~Stream()`'s `h.destroy()` would **double-free** it!
>
> **Official Fix:** Always keep `final_suspend() noexcept` returning `std::suspend_always`, check `if (!h || h.done()) return false;` before `h.resume()`, delete copy operations, and null out the source handle in the move constructor (`std::exchange(o.h, {})`).

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Give the lazy slicer its own owned copy of the snack tray (never a borrowed reference to a temporary tray!), quit immediately if asked for size-`0` slices, shrink the final slice when leftovers don't fill a full chunk, and make the handle move-only so the frame gets destroyed once even if the caller stops early!
>
> - **Simple Rule** → **Engineering Invariant**: Accept `std::vector<int> data` by value into the coroutine frame, guard `if (sz == 0) co_return;`, clamp uneven tails with `std::min(i + sz, data.size())`, and manage `Handle h` in a move-only RAII type whose `final_suspend` returns `std::suspend_always`.
> - **What Breaks First** → **Real Failure Mode**: Taking `const std::vector<int>&` dangles across suspension on temporaries, omitting `if (sz == 0) co_return` causes an infinite loop, and returning `std::suspend_never` from `final_suspend` triggers a double-free in `~ChunkGen()`.

**Systems Design Problem:** Build a **Lazy Chunked Batch Generator** (`chunks_of(std::vector<int> data, std::size_t chunk_size)`) that yields consecutive slices of a dataset on demand — safely handling empty input, zero chunk size, early consumer exit, and exceptions without leaking a single coroutine frame.

1. **Contract:** Accept `std::vector<int> data` **by value** and `chunk_size`; lazily yield slices of up to `chunk_size` elements; `chunk_size == 0` yields nothing; early `break` destroys frame cleanly.
2. **Edge-Case Interrogation:** Temporary vector arg → safe because taken by value; `chunk_size == 0` → `co_return` immediately (no infinite loop); uneven tail → clamp with `std::min(i + chunk_size, data.size())`.
3. **Plan & Hand-Trace:** Move-only `ChunkGen` owning `coroutine_handle`, looping `i += chunk_size`.

| Step | Call | `[i, end)` | Yielded Chunk | `h.done()` |
|---|---|---|---|---|
| 1 | `chunks_of({10,20,30,40,50}, 2)` | — | paused at `initial_suspend` | `false` |
| 2 | `g.next()` #1 / #2 | `[0,2)` / `[2,4)` | `[10,20]` / `[30,40]` | `false` |
| 3 | `g.next()` #3 | `[4,5)` | `[50]` | `false` |
| 4 | `g.next()` #4 | `6 >= 5` | `final_suspend` | `true` |

4. **Annotated Clean Runnable C++20 Code**

```cpp
#include <algorithm>
#include <coroutine>
#include <cstddef>
#include <exception>
#include <iostream>
#include <utility>
#include <vector>

struct ChunkGen {
    struct promise_type {
        std::vector<int> cur;
        ChunkGen get_return_object() { return ChunkGen{Handle::from_promise(*this)}; }
        std::suspend_always initial_suspend() noexcept { return {}; }
        std::suspend_always final_suspend() noexcept { return {}; }
        std::suspend_always yield_value(std::vector<int> c) noexcept { cur = std::move(c); return {}; }
        void return_void() noexcept {}
        void unhandled_exception() { std::terminate(); }
    };
    using Handle = std::coroutine_handle<promise_type>;
    Handle h;
    explicit ChunkGen(Handle p) : h(p) {}
    ChunkGen(const ChunkGen&) = delete;
    ChunkGen(ChunkGen&& o) noexcept : h(std::exchange(o.h, {})) {}
    ~ChunkGen() { if (h) h.destroy(); }
    bool next() { if (!h || h.done()) return false; h.resume(); return !h.done(); }
    const std::vector<int>& value() const { return h.promise().cur; }
};

ChunkGen chunks_of(std::vector<int> data, std::size_t sz) {
    if (sz == 0) co_return;
    for (std::size_t i = 0; i < data.size(); i += sz)
        co_yield std::vector<int>(data.begin() + i, data.begin() + std::min(i + sz, data.size()));
}

int main() {
    auto g = chunks_of({10, 20, 30, 40, 50}, 2);
    while (g.next()) std::cout << g.value().size() << ' ';
    std::cout << '\n';
}
```

5. **Scientific Debugging Habit:** Always test coroutines under `-fsanitize=address` with BOTH full drain and early `break` after 1 item — ASan catches leaked frames, double `h.destroy()`, and dangling ref params instantly.

---

### 6. Build-It-Yourself Mini-Project Lab

#### Starter Blueprint (Matches the Split Editor)

```cpp
#include <coroutine>
#include <exception>
#include <iostream>

struct Stream {
    struct promise_type {
        int current = 0;
        Stream get_return_object() { return Stream{Handle::from_promise(*this)}; }
        std::suspend_always initial_suspend() noexcept { return {}; }
        std::suspend_always final_suspend() noexcept { return {}; }
        std::suspend_always yield_value(int n) noexcept { current = n; return {}; }
        void return_void() noexcept {}
        void unhandled_exception() { std::terminate(); }
    };
    using Handle = std::coroutine_handle<promise_type>;
    Handle h;
    explicit Stream(Handle p) : h(p) {}
    Stream(const Stream&) = delete;
    Stream& operator=(const Stream&) = delete;
    ~Stream() { if (h) h.destroy(); }
    bool next() { if (!h || h.done()) return false; h.resume(); return !h.done(); }
};

Stream numbers() { for (int i = 4; i <= 5; ++i) co_yield i; }

int main() {
    auto s = numbers();
    const char* sep = "";
    while (s.next()) { std::cout << sep << s.h.promise().current; sep = " "; }
    std::cout << '\n';
}
```

- **Level 1 · Core:** Add a move constructor and move assignment operator to `Stream` using `std::exchange(other.h, {})`, and write `Stream range(int lo, int hi)` yielding `[lo, hi)`.
- **Level 2 · Edge-Case Armor:** Store `std::exception_ptr ex` in `promise_type`, capture exceptions inside `unhandled_exception()`, rethrow in `next()`, and verify a throwing coroutine is caught cleanly in `main()` without calling `std::terminate()`.
- **Level 3 · Senior Engineer Upgrade:** Add minimal `begin()` / `end()` input-iterator support to `Stream` so callers can write `for (int x : numbers()) std::cout << x;` directly!

**Repair exercise**

The broken `yield_value` returns `std::suspend_never`, causing the coroutine to race straight through both yields to completion on the very first `resume()` without pausing for the caller! Change `yield_value` to return `std::suspend_always` so the program prints `4 5`.

```cpp
// Broken version: never pauses after yielding 4 or 5!
std::suspend_never yield_value(int n) noexcept {
    current = n;
    return {};
}
```
"""


def lessons() -> list[dict]:
    return [
        make_lesson(
            num=17,
            slug="variadic-metaprog",
            phase=4,
            phase_title="Phase 4 · Metaprogramming, Internals & Capstone",
            day=4,
            title="Packs, folds and compile-time traversal",
            summary="Expand heterogeneous parameter packs with fold expressions, normalize types with std::remove_cvref_t, and traverse std::tuple at compile time using std::index_sequence.",
            body_md=_CH17_BODY,
            builtins=[
                {"name": "parameter pack", "signature": "template <class... Args>", "summary": "Captures zero or more template types or function arguments for compile-time expansion."},
                {"name": "sizeof...", "signature": "sizeof...(Args)", "summary": "Returns the compile-time element count of a parameter pack without evaluating it."},
                {"name": "fold expression", "signature": "(0 + ... + args)", "summary": "Reduces a parameter pack with a binary operator; seeded binary folds handle empty packs cleanly."},
                {"name": "std::remove_cvref_t", "signature": "std::remove_cvref_t<T>", "summary": "Strips reference and top-level const/volatile qualifiers before testing type traits."},
                {"name": "std::is_integral_v", "signature": "std::is_integral_v<Clean>", "summary": "Compile-time Boolean type trait checking whether a type is integral."},
                {"name": "std::tie", "signature": "std::tie(row.id, row.tag)", "summary": "Creates a non-owning tuple of lvalue references to existing fields."},
                {"name": "std::make_index_sequence", "signature": "std::make_index_sequence<N>{}", "summary": "Generates compile-time index pack 0, 1, ..., N-1 for static std::get<I> tuple traversal."},
            ],
            starter=_CH17_STARTER,
            syntax_drill={
                "prompt": "Generate all N compile-time indices (0, 1, 2) so the third tuple field is included in the output.",
                "broken_code": _CH17_BROKEN,
                "expected_stdout": "7:A:3\n",
            },
            quiz=[
                {
                    "id": "cpp-m17-q1",
                    "kind": "predict",
                    "question": "For parameter pack `args = (8, 3, 1)`, what does the unary right fold `(args - ...)` evaluate to?",
                    "options": ["4", "6", "12", "-6"],
                    "answer": 1,
                    "explanation": "Unary right fold groups from the right: `8 - (3 - 1) = 8 - 2 = 6` (whereas left fold `(... - args)` gives `(8 - 3) - 1 = 4`).",
                },
                {
                    "id": "cpp-m17-q2",
                    "kind": "bug",
                    "question": "How do you make an integer addition fold expression accept an empty parameter pack `sum()`?",
                    "options": ["Remove the outer parentheses", "Use a binary fold seeded with `0`: `(0 + ... + args)`", "Switch to a unary right fold `(args + ...)`", "Index the pack with a runtime `for` loop"],
                    "answer": 1,
                    "explanation": "An unseeded unary `+` fold over an empty pack is ill-formed; seeding it with `0` supplies the identity value when the pack is empty.",
                },
                {
                    "id": "cpp-m17-q3",
                    "kind": "concept",
                    "question": "What type does `std::remove_cvref_t<const int&>` yield?",
                    "options": ["`const int`", "`int&`", "`int`", "`int*`"],
                    "answer": 2,
                    "explanation": "`std::remove_cvref_t` strips both the reference (`&`/`&&`) and top-level `const`/`volatile` qualifiers, leaving plain `int`.",
                },
                {
                    "id": "cpp-m17-q4",
                    "kind": "predict",
                    "question": "Which compile-time indices are encoded in `std::make_index_sequence<2>`?",
                    "options": ["`1, 2`", "`0, 1, 2`", "`0, 1`", "`2` only"],
                    "answer": 2,
                    "explanation": "`std::make_index_sequence<N>` generates `N` indices starting from `0` up to `N - 1`, so `N = 2` produces `0, 1`.",
                },
                {
                    "id": "cpp-m17-q5",
                    "kind": "bug",
                    "question": "Why is returning `std::tie(local_a, local_b)` for automatic stack variables inside a function a bug?",
                    "options": ["It leaks heap memory", "It causes object slicing", "It returns a tuple of dangling references to destroyed locals", "It triggers a deadlock"],
                    "answer": 2,
                    "explanation": "`std::tie` creates a tuple of references; once the function returns, `local_a` and `local_b` are destroyed and those references dangle.",
                },
            ],
        ),
        make_lesson(
            num=18,
            slug="coroutines-modules",
            phase=4,
            phase_title="Phase 4 · Metaprogramming, Internals & Capstone",
            day=4,
            title="Coroutine frames and module boundaries",
            summary="Understand C++20 coroutine frames, promises, awaiters, and RAII handles alongside named module interfaces without dangling references or double destroys.",
            body_md=_CH18_BODY,
            builtins=[
                {"name": "promise_type", "signature": "struct Generator::promise_type", "summary": "Compiler-discovered controller customizing coroutine creation, suspension, yields, and errors."},
                {"name": "co_yield", "signature": "co_yield value;", "summary": "Publishes a value via promise.yield_value(value) and suspends according to the returned awaiter."},
                {"name": "co_await", "signature": "co_await awaiter;", "summary": "Executes the 3-hook awaiter protocol: await_ready, await_suspend, await_resume."},
                {"name": "std::coroutine_handle", "signature": "h.resume() / h.done() / h.destroy()", "summary": "Non-owning handle referencing a suspended coroutine frame; must be wrapped in move-only RAII."},
                {"name": "std::suspend_always", "signature": "std::suspend_always initial_suspend() noexcept", "summary": "Standard awaiter whose await_ready() returns false, forcing suspension."},
                {"name": "std::exception_ptr", "signature": "std::current_exception() / rethrow_exception", "summary": "Captures an exception thrown inside a coroutine so the caller can catch it on resume."},
                {"name": "export module / import", "signature": "export module counts; / import counts;", "summary": "C++20 named module syntax separating compiled binary interfaces (BMIs) from private implementations."},
            ],
            starter=_CH18_STARTER,
            syntax_drill={
                "prompt": "Suspend the coroutine after each co_yield so the caller observes both 4 and 5.",
                "broken_code": _CH18_BROKEN,
                "expected_stdout": "4 5\n",
            },
            quiz=[
                {
                    "id": "cpp-m18-q1",
                    "kind": "predict",
                    "question": "In the starter `numbers()` yielding `4` and `5`, how many total times does `while (s.next())` call `s.next()`?",
                    "options": ["2", "3", "1", "4"],
                    "answer": 1,
                    "explanation": "Call 1 yields `4` (`true`), call 2 yields `5` (`true`), and call 3 runs past the loop to `final_suspend` and returns `false` — 3 calls total.",
                },
                {
                    "id": "cpp-m18-q2",
                    "kind": "bug",
                    "question": "What bug occurs if two owning `Stream` objects copy the same `std::coroutine_handle`?",
                    "options": ["Two independent coroutine frames are created", "Automatic mutex locking", "Double destruction (`h.destroy()` called twice — Undefined Behavior)", "A background thread is spawned"],
                    "answer": 2,
                    "explanation": "`std::coroutine_handle` is a non-owning pointer; copying it gives two destructors the same address, causing double-free UB unless copying is deleted.",
                },
                {
                    "id": "cpp-m18-q3",
                    "kind": "concept",
                    "question": "Which awaiter hook supplies the resulting value of a `co_await` expression after resuming?",
                    "options": ["`await_ready()`", "`initial_suspend()`", "`await_resume()`", "`destroy()`"],
                    "answer": 2,
                    "explanation": "`await_ready` tests whether to suspend, `await_suspend` handles pausing, and `await_resume` produces the final value of the `co_await` expression.",
                },
                {
                    "id": "cpp-m18-q4",
                    "kind": "concept",
                    "question": "What must be compiled BEFORE compiling a translation unit that writes `import counts;`?",
                    "options": ["Linking the final executable", "Building the `counts` named module interface (BMI)", "Running the program once", "Enabling a thread pool"],
                    "answer": 1,
                    "explanation": "An importer consumes the compiled module interface (BMI) produced from `export module counts;` so it knows the exported declarations.",
                },
                {
                    "id": "cpp-m18-q5",
                    "kind": "bug",
                    "question": "Which coroutine parameter is most likely to dangle across a suspension point?",
                    "options": ["A `const std::string&` bound to a temporary string at the call site", "An `int` passed by value", "A `std::vector<int>` passed by value", "A compile-time integer literal"],
                    "answer": 0,
                    "explanation": "Temporary arguments die at the end of the full-expression creating the coroutine; passing a reference stores a dangling reference inside the suspended frame.",
                },
            ],
        ),
    ]
