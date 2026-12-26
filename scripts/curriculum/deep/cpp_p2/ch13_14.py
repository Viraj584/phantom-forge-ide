"""Deep C++20 Chapters 13-14: Templates/Concepts/Constexpr & Optional/Variant/Errors."""

from . import make_lesson

# ─────────────────────────────────────────────────────────────────────────────
# CHAPTER 13 · Templates, concepts and constant evaluation
# ─────────────────────────────────────────────────────────────────────────────

_CH13_STARTER = r"""#include <concepts>
#include <iostream>

template <class T>
requires std::integral<T>
constexpr int sign(T x) {
    if constexpr (std::signed_integral<T>) {
        if (x < 0) return -1;
    }
    return x != 0;
}

int main() {
    static_assert(sign(-8) == -1);
    unsigned u = 7;
    std::cout << sign(-2) << ' ' << sign(u) << ' ' << sign(0) << '\n';
}
"""

_CH13_BROKEN = r"""#include <concepts>
#include <iostream>

template <class T>
requires std::signed_integral<T>
constexpr int sign(T x) {
    if constexpr (std::signed_integral<T>) {
        if (x < 0) return -1;
    }
    return x != 0;
}

int main() {
    static_assert(sign(-8) == -1);
    unsigned u = 7;
    std::cout << sign(-2) << ' ' << sign(u) << ' ' << sign(0) << '\n';
}
"""

_CH13_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Before C++20, writing generic C++ code felt like stepping into a dark room: you wrote `template <class T>` and prayed every caller passed a `T` that supported `+`, `<`, or `.size()`. If a caller accidentally passed `std::string` to a math function, the compiler tried to substitute `std::string` deep inside the function body and exploded with **400 lines of cryptic error messages** pointing inside standard library headers!

C++20 solved this cleanly with **Concepts** — and paired them with **`if constexpr`** and **`constexpr` / `consteval`** compile-time execution.

#### The Everyday Analogy: A CNC Blueprint + Factory Door Quality Gate
- A **template** (`template <class T>`) is a **CNC blueprint**. When code requests `Cell<int>` and `Cell<double>`, the compiler stamps out two separate, hand-tailored classes — called **monomorphization**.
- A **C++20 `concept`** is a **quality-control inspector at the factory door** checking a readable contract (like `std::integral<T>`) *before* entering the body — turning 400-line error novels into crisp 3-line messages!
- **`if constexpr`** is **compile-time scissors**: for `sign<unsigned>`, the compiler discards `if (x < 0)` completely before type-checking it.
- **`constexpr`** runs at compile time on constant inputs (enforced by `static_assert`) and at runtime otherwise.

Two quick terms: **CTAD** lets `Cell{3}` deduce `Cell<int>`, and **Concept Subsumption** automatically prefers a more-constrained overload (`signed_integral` over `integral`) with zero ambiguity!

---

### 2. Under the Hood: Object Layout, CPU Cache & Compiler Internals

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Before the compiler stamps out a fresh copy of `sign` for a type, a bouncer at the door checks if the type is a whole number (`std::integral<T>`) and bounces `double` right away with a short note. For each allowed type, the compiler builds a totally separate specialized function — and for `unsigned`, compile-time scissors (`if constexpr`) snip out the `< 0` check before code generation even starts!
>
> - **Bouncer rejecting `double` right at the door** → **Concept gate (`requires std::integral<T>`)**: Eliminates non-integral candidates before body instantiation, avoiding sprawling template error novels.
> - **Stamping out separate tailored parts per type** → **Monomorphization (`sign<int>`, `sign<unsigned>`, `Cell<int>` vs `Cell<double>`)**: Produces distinct zero-indirection functions and independent layouts (`4B` vs `8B`) with no `vptr`.
> - **Compile-time scissors snipping dead code per type** → **`if constexpr (std::signed_integral<T>)`**: Keeps `if (x < 0)` for `int` and completely discards it for `unsigned`, leaving only `return x != 0;`.

Templates cost **zero runtime indirection** — there is no `vptr`, no `vtable`, and no boxing. Instead, work shifts to compile time:

```text
C++20 TEMPLATE & CONCEPT COMPILATION PIPELINE
==========================================================================
  Source code:
    template <class T> requires std::integral<T>
    constexpr int sign(T x) { ... }

  Call 1: sign(-2)  [T = int]
    1. Concept Gate: std::integral<int>        --> PASS!
    2. Monomorphize: generate sign<int>(int)
    3. if constexpr (signed_integral<int>)     --> TRUE: keep `if (x < 0)`
    4. Codegen: direct instructions (or folded to constant -1 at compile time!)

  Call 2: sign(7u)  [T = unsigned]
    1. Concept Gate: std::integral<unsigned>   --> PASS!
    2. Monomorphize: generate sign<unsigned>(unsigned)
    3. if constexpr (signed_integral<unsigned>)--> FALSE: DISCARD branch!
    4. Codegen: ONLY `return x != 0;` (zero negative-check warning!)

  Call 3: sign(0.5) [T = double]
    1. Concept Gate: std::integral<double>     --> FAIL at the door!
    2. Body NEVER instantiated -> crisp 2-line diagnostic at call site!
```

Notice that `Cell<int>` and `Cell<double>` are **unrelated types** with independent memory layouts and independent `static` data members:

```text
  Cell<int>    : [ int value (4B)    ]   sizeof = 4, alignof = 4
  Cell<double> : [ double value (8B) ]   sizeof = 8, alignof = 8
```

#### Line-by-Line Hand-Trace Table (`sign` with `static_assert` and Runtime Calls)

| Step | Line / Expression | Compiler / Runtime Phase | Active Branch / Result | Why |
|---|---|---|---|---|
| 1 | `static_assert(sign(-8) == -1);` | **Compile time** | `T = int`, signed branch runs → `-1 == -1` (pass) | `static_assert` demands constant evaluation; `sign` is `constexpr`. |
| 2 | `sign(-2)` | Runtime (or constant-folded) | `T = int`, `-2 < 0` → returns `-1` | `signed_integral<int>` is `true`, so `if (x < 0)` executes. |
| 3 | `unsigned u = 7; sign(u)` | Runtime | `T = unsigned`, signed branch **discarded** → `7 != 0` → `1` | `if constexpr` eliminates the `< 0` test for unsigned types. |
| 4 | `sign(0)` | Runtime | `T = int`, `0 < 0` is false → `0 != 0` → `0` | `bool` converts cleanly to `int` (`false` → `0`, `true` → `1`). |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Class Templates, CTAD, and `constexpr`
Here one blueprint (`Cell<T>` and `twice`) generates specialized zero-overhead code for both `int` and `double`, and `static_assert` proves the `int` computation ran inside the compiler!

```cpp
#include <iostream>

template <class T>
struct Cell {
    T value;
};

template <class T>
constexpr T twice(Cell<T> c) {
    return c.value + c.value;
}

int main() {
    static_assert(twice(Cell<int>{3}) == 6);  // Proven at compile time!
    // CTAD deduces Cell<int> and Cell<double> automatically:
    std::cout << twice(Cell{3}) << ' ' << twice(Cell{1.25}) << '\n';
}
```

#### Walkthrough 2 (Subtle Twist): Custom `concept`, Compound Requirements & Subsumption
You can write your own named `concept` using a **`requires` expression** that probes operations *without executing them*. Notice `{ x.size() } -> std::integral;` — a **compound requirement** checking both that `x.size()` compiles AND that its return type satisfies `std::integral`! And watch how `describe` uses concept subsumption to pick the most specific overload automatically:

```cpp
#include <concepts>
#include <iostream>
#include <string>
#include <vector>

template <class T>
concept Sized = requires(const T& x) {
    { x.size() } -> std::integral;
};

template <class T>
concept NonEmptyCheckable = Sized<T> && requires(const T& x) {
    { x.empty() } -> std::convertible_to<bool>;
};

template <Sized T>
const char* describe(const T&) { return "sized-only"; }

// More constrained (subsumes Sized<T>) -> wins automatically with zero ambiguity!
template <NonEmptyCheckable T>
const char* describe(const T& x) { return x.empty() ? "empty-container" : "filled-container"; }

struct FixedBox {
    int size() const { return 4; }
};

static_assert(!Sized<int>);
static_assert(Sized<FixedBox> && !NonEmptyCheckable<FixedBox>);
static_assert(NonEmptyCheckable<std::string>);

int main() {
    FixedBox box;
    std::vector<int> empty_vec;
    std::string word = "lamp";
    std::cout << describe(box) << " | "
              << describe(empty_vec) << " | "
              << describe(word) << '\n';
}
```

#### Walkthrough 3 (Production): `consteval` Lookup Tables & `if constexpr` Type Dispatch
While `constexpr` means *"can run at compile time OR runtime"*, C++20 **`consteval`** (immediate functions) means **"*MUST* run at compile time — zero runtime cost guaranteed!"** Combine that with `if constexpr` to handle signed, unsigned, and floating-point values cleanly:

```cpp
#include <array>
#include <concepts>
#include <iostream>

consteval std::array<int, 5> make_squares() {
    std::array<int, 5> out{};
    for (int i = 0; i < 5; ++i) out[i] = i * i;
    return out;
}

template <class T>
requires (std::integral<T> || std::floating_point<T>)
constexpr const char* category(T) {
    if constexpr (std::same_as<T, bool>)            return "bool";
    else if constexpr (std::signed_integral<T>)     return "signed-int";
    else if constexpr (std::unsigned_integral<T>)   return "unsigned-int";
    else                                            return "float";
}

int main() {
    constexpr auto squares = make_squares();  // Baked directly into .rodata!
    static_assert(squares[4] == 16);
    std::cout << squares[3] << " "
              << category(true) << " "
              << category(-5) << " "
              << category(5u) << " "
              << category(2.5) << '\n';
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Mechanism | Checked When? | Runtime Cost | Best Use Case |
|---|---|---|---|
| Unconstrained `template<class T>` | Deep inside body instantiation | Zero | Avoid in public APIs; hard-to-read errors |
| C++20 `concept` + `requires` | **Before** overload selection | Zero | Clear API contracts, clean overload subsumption |
| `if constexpr (cond)` | Compile time per specialization | Zero (dead branch pruned) | Branching on type properties inside one function |
| `constexpr` / `consteval` | Compile time (optional / mandatory) | Zero when constant-evaluated | Tables, hashes, math verified via `static_assert` |

> **Famous Trap + Official Fix — Plain `if` Instead of `if constexpr` Fails to Compile**
>
> **Trap:** Writing a normal runtime `if (std::is_integral_v<T>)` inside a template forces the compiler to **type-check BOTH branches** for every `T`! So if branch A calls `x % 2` and `T` is `std::string`, compilation fails even though the `if` would be `false` at runtime:
> ```text
> // BUG: plain `if` still compiles `x % 2` when T = std::string!
> template <class T>
> auto inspect(T x) {
>     if (std::is_integral_v<T>) return x % 2;   // ERROR for std::string!
>     else return x.size();                      // ERROR for int!
> }
> ```
> **Official Fix:** Use `if constexpr (std::integral<T>)` so the compiler discards the untaken branch completely for each instantiation. (Note: both branches must still be syntactically valid C++ grammar!)

> **Famous Trap + Official Fix — `bool` and `char` Satisfy `std::integral<T>`!**
>
> **Trap:** Many engineers assume `std::integral<T>` means "just `int`/`long`." In C++, `bool`, `char`, `signed char`, and `unsigned char` are ALL integral types! Writing a math algorithm constrained only by `std::integral<T>` will silently accept `bool` (where `true + true` promotes to `2`).
>
> **Official Fix:** Define a strict domain concept such as `template<class T> concept StrictInt = std::integral<T> && !std::same_as<std::remove_cv_t<T>, bool>;` and test edge types with `static_assert` right below your concept.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Before doubling a number on a fixed-size odometer, check whether it is already past the halfway mark (`max / 2` or `min / 2`) so you stop right at the peg instead of rolling over — and lock the door against `bool` and decimals at compile time!
>
> - **Simple Rule** → **Engineering Invariant**: Constrain `sat_double` with `StrictInt` (excluding `bool` and floats), compare `x > hi / 2` and (via `if constexpr` for signed types) `x < lo / 2` *before* computing `x * 2`, and verify both positive and negative cases with `static_assert`.
> - **What Breaks First** → **Real Failure Mode**: Multiplying `INT_MAX * 2` or negating `INT_MIN` triggers signed integer overflow UB (also breaking `constexpr`), while constraining only with `std::integral<T>` silently accepts `bool`.

**Systems Design Problem:** Write a compile-time-verified **Overflow-Safe Saturating Doubler** (`sat_double(T x)`) for strict integers that works for both signed and unsigned types, never triggers Signed Integer Overflow (which is Undefined Behavior!), and rejects `bool`, `float`, and pointers at compile time.

1. **Contract:** Accept any strict integer `T` (signed or unsigned, excluding `bool`); return `2 * x` clamped to `[min, max]` with **zero signed overflow UB** in `constexpr` contexts.
2. **Edge-Case Interrogation:** `INT_MAX * 2` and `-INT_MIN` both overflow → compare `x > max / 2` and `x < min / 2` *before* multiplying! Prune the lower-bound test for `unsigned` via `if constexpr`; reject `bool`/`double` at the `StrictInt` concept gate.
3. **Plan & Hand-Trace:** Guard upper bound, conditionally guard lower bound for signed types, then double safely.

| Step | Call | Concept Check | Branch Taken | Result | Why |
|---|---|---|---|---|---|
| 1 | `sat_double(100)` | `StrictInt<int>` = true | neither clamp | `200` | Safe in range. |
| 2 | `sat_double(INT_MAX)` | `StrictInt<int>` = true | `x > max/2` | `INT_MAX` | Clamped *before* multiplying — zero UB! |
| 3 | `sat_double(INT_MIN)` | `StrictInt<int>` = true | `x < min/2` | `INT_MIN` | Avoids negating `INT_MIN`! |
| 4 | `sat_double(200u)` (`uint8_t`) | `StrictInt<uint8_t>` = true | `200 > 127` | `255` | Signed branch discarded via `if constexpr`. |

4. **Annotated Clean Runnable C++20 Code**

```cpp
#include <concepts>
#include <cstdint>
#include <iostream>
#include <limits>
#include <type_traits>

template <class T>
concept StrictInt = std::integral<T> && !std::same_as<std::remove_cv_t<T>, bool>;

template <StrictInt T>
constexpr T sat_double(T x) noexcept {
    constexpr T hi = std::numeric_limits<T>::max();
    if (x > hi / 2) return hi;

    if constexpr (std::signed_integral<T>) {
        constexpr T lo = std::numeric_limits<T>::min();
        if (x < lo / 2) return lo;
    }
    return static_cast<T>(x * 2);
}

// Compile-time unit tests for both the concept AND edge-case math!
static_assert(!StrictInt<bool>);
static_assert(!StrictInt<double>);
static_assert(sat_double<std::int8_t>(100) == 127);
static_assert(sat_double<std::int8_t>(-100) == -128);
static_assert(sat_double<std::uint8_t>(200) == 255);

int main() {
    std::cout << static_cast<int>(sat_double<std::int8_t>(40)) << ' '
              << static_cast<int>(sat_double<std::int8_t>(100)) << ' '
              << static_cast<int>(sat_double<std::int8_t>(-100)) << ' '
              << static_cast<int>(sat_double<std::uint8_t>(200)) << '\n';
}
```

5. **Scientific Debugging Habit**
   Every time you author a `concept`, immediately place 3–4 `static_assert` tests underneath it — **both positive cases AND negative cases (`!MyConcept<BadType>`)**. If your constraint ever drifts, the compiler catches it in milliseconds instead of waiting for a downstream caller to break.

---

### 6. Build-It-Yourself Mini-Project Lab

#### Starter Blueprint (Matches the Split Editor)
Run this starter and see how `sign` accepts both `int` and `unsigned`, executes at compile time in `static_assert`, and prunes the negative test for unsigned types.

```cpp
#include <concepts>
#include <iostream>

template <class T>
requires std::integral<T>
constexpr int sign(T x) {
    if constexpr (std::signed_integral<T>) {
        if (x < 0) return -1;
    }
    return x != 0;
}

int main() {
    static_assert(sign(-8) == -1);
    unsigned u = 7;
    std::cout << sign(-2) << ' ' << sign(u) << ' ' << sign(0) << '\n';
}
```

- **Level 1 · Core:** Write a `concept Numeric = (std::integral<T> || std::floating_point<T>) && !std::same_as<T, bool>;` and implement `constexpr T clamp_val(T x, T lo, T hi)` constrained by `Numeric`, verified with `static_assert` for `int`, `unsigned`, and `double`.
- **Level 2 · Edge-Case Armor:** Add a `constexpr` `safe_abs(T x)` for `StrictInt` that returns `std::make_unsigned_t<T>` so even `safe_abs(std::numeric_limits<int>::min())` computes the exact positive magnitude without signed overflow UB!
- **Level 3 · Senior Engineer Upgrade:** Write a `concept PrintableRange` requiring `x.begin()`, `x.end()`, and `std::cout << *x.begin()`, and implement two overloaded `summarize` functions using **concept subsumption** (one for `Sized` only, one for `PrintableRange && Sized`).

**Repair exercise**

The broken `sign` function below over-constrains its signature to `std::signed_integral<T>`, rejecting `unsigned u = 7`. Widen the outer `requires` clause to `std::integral<T>` so both signed and unsigned integers compile and print `-1 1 0`.

```cpp
// Broken version: rejects unsigned arguments at the concept gate!
template <class T>
requires std::signed_integral<T>
constexpr int sign(T x) {
    if constexpr (std::signed_integral<T>) {
        if (x < 0) return -1;
    }
    return x != 0;
}
```
"""

# ─────────────────────────────────────────────────────────────────────────────
# CHAPTER 14 · Represent absence and failure explicitly
# ─────────────────────────────────────────────────────────────────────────────

_CH14_STARTER = r"""#include <iostream>
#include <variant>

struct Invalid {};
using Result = std::variant<int, Invalid>;

template <class... F>
struct Overload : F... {
    using F::operator()...;
};

Result digit(char c) noexcept {
    if (c >= '0' && c <= '9') return c - '0';
    return Invalid{};
}

int display(Result r) {
    return std::visit(Overload{
        [](int n) { return n; },
        [](Invalid) { return -1; }
    }, r);
}

int main() {
    std::cout << display(digit('7')) << ' ' << display(digit('x')) << '\n';
}
"""

_CH14_BROKEN = r"""#include <iostream>
#include <variant>

struct Invalid {};
using Result = std::variant<int, Invalid>;

template <class... F>
struct Overload : F... {
    using F::operator()...;
};

Result digit(char c) noexcept {
    if (c >= '0' && c < '7') return c - '0';
    return Invalid{};
}

int display(Result r) {
    return std::visit(Overload{
        [](int n) { return n; },
        [](Invalid) { return -1; }
    }, r);
}

int main() {
    std::cout << display(digit('7')) << ' ' << display(digit('x')) << '\n';
}
"""

_CH14_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Old C and C++ codebases are full of **magic sentinel values**: a function returns `-1` for "not found," `0` for "error," or `nullptr` for "missing." That breaks down the instant `-1` or `0` is a **real valid answer** (like a temperature of `-1°C`, a bank balance of `0`, or a map key whose stored value is `0`!).

Modern C++20 lets the **type system itself** force callers to acknowledge absence or failure — using two stack-allocated algebraic types:

#### The Everyday Analogy: The Latched Gift Box vs. The Labeled Toolbox
1. **`std::optional<T>` (The Latched Gift Box):** Holds **zero or one `T`** plus a 1-byte `engaged` latch. Latch closed (`std::nullopt`) = empty; latch open = real `T` — even `0` or `false`! Zero confusion between *"missing"* and *"present with value 0."*
2. **`std::variant<A, B, C>` (The Labeled Toolbox — Type-Safe Tagged Union):** Holds **exactly one** listed type at a time, stamped with an index tag (`0` for `int`, `1` for `ParseError`) so you never misread bytes as the wrong type!
3. **`std::visit`:** Compile-time exhaustiveness check — add a new error type and every `std::visit` call that forgets to handle it refuses to compile.

**Exceptions vs. Algebraic Types:** Use `optional`/`variant` for expected local outcomes; use exceptions for rare cross-layer failures where RAII stack unwinding cleans up automatically. Only add `noexcept` when no exception can escape (otherwise `std::terminate()` aborts immediately).

---

### 2. Under the Hood: Object Layout, CPU Cache & Compiler Internals

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Neither `std::optional` nor `std::variant` rents a storage unit on the heap — both sit right on your stack desk! An `optional<int>` is just the 4-byte integer plus a 1-byte "occupied?" sticker (so `0` with the sticker ON is totally different from empty), while a `variant` is one shared drawer sized to its biggest possible item plus an `index` tag telling `std::visit` which handler to call.
>
> - **4-byte slot plus a 1-byte "occupied?" sticker on the stack** → **`std::optional<int>` inline layout (`8B`, `engaged` flag)**: Stores value or uninitialized bytes directly on the stack with zero heap allocation, cleanly separating `0` from `std::nullopt`.
> - **Shared drawer sized to the largest item plus a type tag** → **`std::variant` (`max(sizes) + index + pad`)**: Every instance pays for the largest alternative inline, which is why giant rare alternatives should be boxed behind `std::unique_ptr`.
> - **Reading the tag to pick the exact matching handler** → **`std::visit` + `Overload`**: Dispatches on the active `index` (`0` → `int`, `1` → `Invalid`) with compile-time exhaustiveness checking.

A huge misconception among learners is thinking `std::optional` or `std::variant` allocates on the heap. **Neither one allocates heap memory for its wrapper!** Both store their payload **inline right on the stack** (just like a `struct` or `union`), with proper alignment:

```text
MEMORY LAYOUT ON 64-BIT x86-64 (ZERO HEAP ALLOCATION FOR WRAPPERS!)
==========================================================================
1) std::optional<int>  (sizeof = 8 bytes, alignof = 4)
   EMPTY:    [ xxxx (uninitialized 4B) | engaged = 0 (1B) | 3B pad ]
   VALUE 0:  [ 0x00000000 (4B int = 0) | engaged = 1 (1B) | 3B pad ]

2) std::variant<int, double, ParseError>  (sizeof = max(sizes) + index + pad)
   Suppose ParseError = { int col; const char* msg; } (16 bytes, align 8)

   ACTIVE index = 0 (int = 42):
   +------------------------------------------+-----------+---------+
   | 42 (4B) | unused 12B of shared union     | index = 0 | 7B pad  | = 24B
   +------------------------------------------+-----------+---------+

   ACTIVE index = 2 (ParseError{3, "bad"}):
   +------------------------------------------+-----------+---------+
   | col=3 (4B+4B pad) | msg="bad" (8B)       | index = 2 | 7B pad  | = 24B
   +------------------------------------------+-----------+---------+
```

**Cache & Footprint Insight:** Notice that EVERY `std::variant` instance is as large as its **largest** alternative plus the index tag and alignment padding! Putting one giant `std::array<char, 4096>` alternative inside a `std::variant<int, BigBuf>` makes *every single `int`* in a `std::vector` consume over 4 KB! (When one alternative is huge and rare, wrap only that rare alternative in `std::unique_ptr<BigBuf>`.)

#### Line-by-Line Hand-Trace Table (`digit` + `std::visit` with `Overload`)

| Step | Expression | Active Index | Stack State | Why |
|---|---|---|---|---|
| 1 | `digit('7')` | `0` (`int`) | `Result{ index=0, int=7 }` | `'7' >= '0' && '7' <= '9'` → converts `'7' - '0'` to `int` alternative. |
| 2 | `display(r)` on `'7'` | `0` | `std::visit` jumps to `[](int n)` → `7` | `Overload` inherits both lambdas' `operator()`; dispatch matches `int`. |
| 3 | `digit('x')` | `1` (`Invalid`) | `Result{ index=1, Invalid{} }` | Fails digit check → constructs `Invalid` alternative; `noexcept` guaranteed. |
| 4 | `display(r)` on `'x'` | `1` | `std::visit` jumps to `[](Invalid)` → `-1` | Exhaustive visitor maps typed failure to display sentinel only at the UI edge. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): `std::optional` Distinguishing "Missing" from `0` and `false`
Look closely at `opt_flag` below: an engaged `std::optional<bool>` holding `false` is **truthy** in `if (opt_flag)` because `operator bool()` asks *"Is the box non-empty?"*, NOT *"Is the inner bool true?"*

```cpp
#include <iostream>
#include <optional>

std::optional<int> lookup_score(int id) {
    if (id == 4) return 0;         // Found! Valid score of zero!
    return std::nullopt;           // Absent!
}

int main() {
    auto hit = lookup_score(4);
    auto miss = lookup_score(99);
    std::optional<bool> opt_flag = false;

    std::cout << "hit? " << hit.has_value()
              << " val=" << hit.value_or(-1)
              << " | miss? " << miss.has_value()
              << " fallback=" << miss.value_or(-1)
              << " | opt_flag engaged? " << static_cast<bool>(opt_flag)
              << " inner=" << *opt_flag << '\n';
}
```

#### Walkthrough 2 (Subtle Twist): `std::get_if` vs. Exhaustive `std::visit` + `Overload`
Calling `std::get<T>(v)` throws `std::bad_variant_access` if another alternative is active. When you only care about one type, use the non-throwing pointer API `std::get_if<T>(&v)` (returns `nullptr` on mismatch). When handling *all* cases, use the C++20 `Overload` idiom with `std::visit` — the compiler enforces 100% exhaustiveness!

```cpp
#include <iostream>
#include <string>
#include <variant>

struct MissingKey { std::string key; };
struct BadFormat  { std::string raw; };
using PortResult = std::variant<int, MissingKey, BadFormat>;

template <class... Fs>
struct Overload : Fs... {
    using Fs::operator()...;
};

int main() {
    PortResult samples[] = {
        8080,
        MissingKey{"PORT"},
        BadFormat{"80x0"}
    };

    for (const auto& res : samples) {
        if (const int* p = std::get_if<int>(&res)) {
            std::cout << "fast-path port=" << *p << '\n';
            continue;
        }
        std::visit(Overload{
            [](int) {},
            [](const MissingKey& e) { std::cout << "missing: " << e.key << '\n'; },
            [](const BadFormat& e)  { std::cout << "bad format: " << e.raw << '\n'; }
        }, res);
    }
}
```

#### Walkthrough 3 (Production): Exceptions, RAII Stack Unwinding & Catching by `const&`
When a failure crosses multiple layers (say, an invariant violation inside a deep calculation), exceptions shine because **every already-constructed stack object has its destructor run automatically during stack unwinding**. Always catch exception classes by **`const&`** — catching by value slices derived exception types!

```cpp
#include <iostream>
#include <stdexcept>
#include <string>

struct ScopeGuard {
    std::string name;
    explicit ScopeGuard(std::string n) : name(std::move(n)) {
        std::cout << "enter " << name << '\n';
    }
    ~ScopeGuard() {
        std::cout << "unwind " << name << '\n';
    }
};

double safe_reciprocal(int n) {
    ScopeGuard g("reciprocal");
    if (n == 0) throw std::domain_error("division by zero");
    return 1.0 / n;
}

int main() {
    try {
        std::cout << safe_reciprocal(0) << '\n';
    } catch (const std::exception& e) {   // const& preserves dynamic type & avoids copy
        std::cout << "caught: " << e.what() << '\n';
    }
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Strategy | Carries Error Details? | Compiler Forces Handling? | Heap Allocation? | Best Used For |
|---|---|---|---|---|
| `std::optional<T>` | No (present / empty) | Via type check (`has_value()`) | None (inline) | Lookups, optional config fields, "none" results |
| `std::variant<T, Err>` | Yes (rich error structs) | Yes via `std::visit` | None (inline) | Parsers, state machines, expected domain errors |
| Exceptions (`throw`) | Yes (polymorphic hierarchy) | No (unchecked) | On throw path only | Rare failures crossing deep call stacks |
| Sentinel (`-1`, `nullptr`) | No | No | None | Legacy C interop only — avoid in new C++20 |

> **Famous Trap + Official Fix — Dereferencing Empty `std::optional` Is Undefined Behavior**
>
> **Trap:** `*opt` and `opt->member` do **NOT** check whether `opt` is engaged — dereferencing `std::nullopt` is immediate **Undefined Behavior**! Meanwhile `opt.value()` checks and throws `std::bad_optional_access`. Also remember: `opt.value_or(expensive_fn())` **always evaluates** `expensive_fn()` eagerly even when `opt` is full!
> ```text
> // BUG 1: UB if opt is empty!
> std::optional<int> x = std::nullopt;
> int bad = *x;
> // BUG 2: eager evaluation of fallback!
> std::string s = opt_str.value_or(load_huge_default_from_disk());
> ```
> **Official Fix:** Guard `*opt` with `if (opt.has_value())` (or `if (opt)`), use `value_or` only for cheap values, and use `if (opt) ... else compute_fallback()` when the fallback is expensive.

> **Famous Trap + Official Fix — Letting an Exception Escape a `noexcept` Function**
>
> **Trap:** Marking a function `noexcept` does **not** magically suppress exceptions or turn them into error codes — if *anything* inside throws and isn't caught locally (including copying a `std::string` return value!), the runtime immediately invokes `std::terminate()` and crashes the program without running outer `catch` blocks!
>
> **Official Fix:** Only mark a function `noexcept` after auditing every operation inside it (including return-value construction). A `noexcept` function *may* use `try/catch` internally as long as nothing escapes.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** When reading `"port=8080"` one digit at a time without throwing exceptions or touching the heap, check the `"port="` label first, point to the exact bad character if a letter sneaks in, and stop immediately the moment the running total passes `65535` instead of letting a giant number spill over!
>
> - **Simple Rule** → **Engineering Invariant**: `parse_port` is `noexcept` and zero-heap, validating `"port="` via `starts_with`, checking `port > 65535` on *every* digit iteration, rejecting `0`, and returning either valid `int` in `[1, 65535]` or typed `ParseError{kind, pos}`.
> - **What Breaks First** → **Real Failure Mode**: Waiting until after the loop to range-check overflows 32-bit `int` (UB) on `"port=9999999999"`, dereferencing an unguarded `std::optional` is UB, and letting an exception escape a `noexcept` function immediately calls `std::terminate()`.

**Systems Design Problem:** Build a **`noexcept` Config Port Parser** (`parse_port(std::string_view)`) that parses strings like `"port=8080"` into `std::variant<int, ParseError>` without throwing a single exception or allocating on the heap.

1. **Contract:** `noexcept`, zero-heap parser converting `"port=<digits>"` into `std::variant<int, ParseError>` with port in `[1, 65535]`.
2. **Edge-Case Interrogation:** Missing `"port="` → `MissingPrefix`; empty digits → `EmptyValue`; non-digit → `InvalidDigit` with exact index; `"port=0"` or `"port=99999999999"` → check `port > 65535` *inside the loop* to prevent 32-bit overflow!
3. **Plan & Hand-Trace:** Verify prefix via `starts_with`, parse digits checking bounds on every iteration, reject `0`.

| Step | Input | Check / Loop | Output Alternative | Why |
|---|---|---|---|---|
| 1 | `"port=8080"` | prefix ok, digits `8,0,8,0` → `8080` | `int{8080}` | In `[1, 65535]`. |
| 2 | `"host=8080"` | `!starts_with("port=")` | `ParseError{MissingPrefix, 0}` | Fails cleanly at byte 0. |
| 3 | `"port=80x0"` | `c == 'x'` at index 7 | `ParseError{InvalidDigit, 7}` | Exact offset reported. |
| 4 | `"port=9999999999"` | on digit 6: `acc = 999999 > 65535` | `ParseError{OutOfRange, 10}` | Stops before 32-bit overflow! |

4. **Annotated Clean Runnable C++20 Code**

```cpp
#include <cstddef>
#include <iostream>
#include <string_view>
#include <variant>

enum class ErrorKind { MissingPrefix, EmptyValue, InvalidDigit, OutOfRange };

struct ParseError {
    ErrorKind kind;
    std::size_t pos;
};

using PortResult = std::variant<int, ParseError>;

template <class... Fs>
struct Overload : Fs... { using Fs::operator()...; };

PortResult parse_port(std::string_view line) noexcept {
    constexpr std::string_view prefix = "port=";
    if (!line.starts_with(prefix)) return ParseError{ErrorKind::MissingPrefix, 0};

    std::size_t i = prefix.size();
    if (i == line.size()) return ParseError{ErrorKind::EmptyValue, i};

    int port = 0;
    for (; i < line.size(); ++i) {
        char c = line[i];
        if (c < '0' || c > '9') return ParseError{ErrorKind::InvalidDigit, i};
        port = port * 10 + (c - '0');
        if (port > 65535) return ParseError{ErrorKind::OutOfRange, i};  // Prevents overflow!
    }
    if (port == 0) return ParseError{ErrorKind::OutOfRange, prefix.size()};
    return port;
}

int main() {
    for (std::string_view s : {"port=8080", "port=0", "port=80x0", "port=999999999"}) {
        std::visit(Overload{
            [&](int p) { std::cout << s << " -> OK(" << p << ")\n"; },
            [&](ParseError e) {
                std::cout << s << " -> ERR(kind=" << static_cast<int>(e.kind)
                          << ", pos=" << e.pos << ")\n";
            }
        }, parse_port(s));
    }
}
```

5. **Scientific Debugging Habit**
   Put `static_assert(sizeof(PortResult) <= 24);` right next to performance-sensitive `std::variant` aliases! That single line catches accidental footprint bloat the day someone adds a giant struct alternative to your result type.

---

### 6. Build-It-Yourself Mini-Project Lab

#### Starter Blueprint (Matches the Split Editor)
Run this starter and see how `digit()` keeps failure as a distinct type (`Invalid`) until `display()` converts it at the boundary.

```cpp
#include <iostream>
#include <variant>

struct Invalid {};
using Result = std::variant<int, Invalid>;

template <class... F>
struct Overload : F... {
    using F::operator()...;
};

Result digit(char c) noexcept {
    if (c >= '0' && c <= '9') return c - '0';
    return Invalid{};
}

int display(Result r) {
    return std::visit(Overload{
        [](int n) { return n; },
        [](Invalid) { return -1; }
    }, r);
}

int main() {
    std::cout << display(digit('7')) << ' ' << display(digit('x')) << '\n';
}
```

- **Level 1 · Core:** Extend `Result` to `std::variant<int, EmptyInput, NonDigit>` so `digit('\0')` and `digit('x')` produce distinct error types handled exhaustively by `std::visit`.
- **Level 2 · Edge-Case Armor:** Write `std::optional<int> parse_two_digits(std::string_view s)` that rejects strings of length `!= 2`, correctly distinguishes `"00"` (engaged `0`) from `"ab"` (`std::nullopt`), and never dereferences an empty `optional`.
- **Level 3 · Senior Engineer Upgrade:** Add a `static_assert(sizeof(Result) <= 16)` footprint guard and write a helper `template <class T, class E> std::optional<T> ok_or_none(const std::variant<T, E>& v)` using `std::get_if<T>`.

**Repair exercise**

The broken `digit` function cuts off decimal digits too early (`c < '7'`), falsely rejecting `'7'`, `'8'`, and `'9'`. Repair the upper bound so `digit('7')` succeeds and prints `7 -1`.

```cpp
// Broken version: rejects '7', '8', and '9'!
Result digit(char c) noexcept {
    if (c >= '0' && c < '7') return c - '0';
    return Invalid{};
}
```
"""


def lessons() -> list[dict]:
    return [
        make_lesson(
            num=13,
            slug="templates-concepts",
            phase=2,
            phase_title="Phase 2 · OOP, Move Semantics & Templates",
            day=3,
            title="Templates, concepts and constant evaluation",
            summary="Replace cryptic template errors with C++20 concepts, prune type-specific branches with if constexpr, and prove compile-time invariants using constexpr/consteval.",
            body_md=_CH13_BODY,
            builtins=[
                {"name": "template", "signature": "template <class T>", "summary": "Defines a generic blueprint monomorphized per concrete type argument at compile time."},
                {"name": "concept", "signature": "template <class T> concept Sized = ...", "summary": "Names a reusable compile-time Boolean predicate constraining template parameters."},
                {"name": "requires clause", "signature": "requires std::integral<T>", "summary": "Filters candidates out of overload resolution before body instantiation."},
                {"name": "requires expression", "signature": "requires(const T& x) { { x.size() } -> std::integral; }", "summary": "Probes whether expressions and return types are valid without executing them."},
                {"name": "if constexpr", "signature": "if constexpr (std::signed_integral<T>)", "summary": "Discards the untaken branch at compile time for each template specialization."},
                {"name": "constexpr", "signature": "constexpr int sign(T x)", "summary": "Permits compile-time evaluation on constant inputs while remaining callable at runtime."},
                {"name": "consteval", "signature": "consteval auto make_table()", "summary": "Guarantees immediate compile-time-only evaluation with zero runtime cost."},
                {"name": "static_assert", "signature": "static_assert(sign(-8) == -1);", "summary": "Verifies a Boolean constant expression during compilation."},
            ],
            starter=_CH13_STARTER,
            syntax_drill={
                "prompt": "Accept both signed and unsigned integer arguments in sign() while keeping the signed check inside if constexpr.",
                "broken_code": _CH13_BROKEN,
                "expected_stdout": "-1 1 0\n",
            },
            quiz=[
                {
                    "id": "cpp-m13-q1",
                    "kind": "predict",
                    "question": "What does `sign(0u)` return when `sign` is constrained with `std::integral<T>` and returns `x != 0` after the signed `if constexpr` branch?",
                    "options": ["1", "-1", "0", "Compile error"],
                    "answer": 2,
                    "explanation": "For `unsigned`, the `if constexpr (std::signed_integral<T>)` branch is discarded, and `0u != 0` evaluates to `false`, converting to `int` `0`.",
                },
                {
                    "id": "cpp-m13-q2",
                    "kind": "concept",
                    "question": "Which of these types satisfies the standard C++20 concept `std::integral<T>`?",
                    "options": ["`bool`", "`float`", "`int*`", "`std::string`"],
                    "answer": 0,
                    "explanation": "In C++, `bool` and character types (`char`, `char8_t`, etc.) are integral types and satisfy `std::integral`.",
                },
                {
                    "id": "cpp-m13-q3",
                    "kind": "bug",
                    "question": "Which mechanism rejects `sign(0.5)` cleanly during overload resolution before instantiating the function body?",
                    "options": ["An `assert` inside `main`", "A `requires std::integral<T>` constraint", "Marking the function `constexpr`", "Adding `inline`"],
                    "answer": 1,
                    "explanation": "An unsatisfied `requires` clause removes the template from the candidate set immediately instead of failing deep inside body instantiation.",
                },
                {
                    "id": "cpp-m13-q4",
                    "kind": "concept",
                    "question": "Which context guarantees that a `constexpr` function is evaluated at compile time?",
                    "options": ["Passing a literal to a regular runtime statement", "Using the call inside a `static_assert(...)` condition", "Putting the call inside a `for` loop", "Printing the result to `std::cout`"],
                    "answer": 1,
                    "explanation": "`static_assert` (and `constexpr` variable initializers / `consteval`) requires a constant expression evaluated during translation.",
                },
                {
                    "id": "cpp-m13-q5",
                    "kind": "predict",
                    "question": "Even on a platform where `sizeof(int) == sizeof(long)`, how many distinct C++ types are `Cell<int>` and `Cell<long>`?",
                    "options": ["One — identical byte width merges them", "Zero — templates are not types", "Two — distinct template arguments always form distinct types", "Depends on optimization level `-O3`"],
                    "answer": 2,
                    "explanation": "In C++, `int` and `long` are distinct types regardless of byte width, so `Cell<int>` and `Cell<long>` are completely distinct specializations.",
                },
            ],
        ),
        make_lesson(
            num=14,
            slug="optional-variant-errors",
            phase=2,
            phase_title="Phase 2 · OOP, Move Semantics & Templates",
            day=3,
            title="Represent absence and failure explicitly",
            summary="Model absence with std::optional, build exhaustive zero-allocation error flows with std::variant and std::visit, and choose exception vs. noexcept boundaries cleanly.",
            body_md=_CH14_BODY,
            builtins=[
                {"name": "std::optional", "signature": "std::optional<T>", "summary": "Stack-allocated wrapper storing zero or one T without stealing a sentinel value."},
                {"name": "std::nullopt", "signature": "return std::nullopt;", "summary": "Explicit constant constructing an empty std::optional."},
                {"name": "value_or", "signature": "opt.value_or(fallback)", "summary": "Returns the contained value or an eagerly evaluated fallback when empty."},
                {"name": "std::variant", "signature": "std::variant<T, Error>", "summary": "Type-safe tagged union storing exactly one active alternative inline."},
                {"name": "std::visit", "signature": "std::visit(Overload{...}, v)", "summary": "Dispatches exhaustively on a variant's active alternative with compile-time completeness checks."},
                {"name": "std::get_if", "signature": "std::get_if<T>(&v)", "summary": "Non-throwing pointer check returning nullptr if T is not the active alternative."},
                {"name": "noexcept", "signature": "Result parse(sv) noexcept", "summary": "Contracts that no exception escapes; an escaping exception calls std::terminate()."},
            ],
            starter=_CH14_STARTER,
            syntax_drill={
                "prompt": "Include all ten decimal digits '0' through '9' in digit() so '7' succeeds instead of returning Invalid.",
                "broken_code": _CH14_BROKEN,
                "expected_stdout": "7 -1\n",
            },
            quiz=[
                {
                    "id": "cpp-m14-q1",
                    "kind": "predict",
                    "question": "How does `if (std::optional<int>{0})` evaluate?",
                    "options": ["False because 0 is falsy", "True because the optional is engaged", "Throws `std::bad_optional_access`", "Compile error"],
                    "answer": 1,
                    "explanation": "`std::optional::operator bool()` checks whether a value is present (`has_value()`), not the truthiness of the contained value (`0` or `false`).",
                },
                {
                    "id": "cpp-m14-q2",
                    "kind": "bug",
                    "question": "What happens if an uncaught exception tries to escape a function declared `noexcept`?",
                    "options": ["The caller's `catch` block handles it normally", "It returns a default-constructed value", "`std::terminate()` is called immediately", "The compiler silently ignores the `throw`"],
                    "answer": 2,
                    "explanation": "A `noexcept` boundary forbids exception propagation; if an exception reaches the boundary, the C++ runtime invokes `std::terminate()`.",
                },
                {
                    "id": "cpp-m14-q3",
                    "kind": "concept",
                    "question": "Which return type preserves structured diagnostic fields explaining *why* an operation failed without throwing?",
                    "options": ["`std::optional<int>`", "`std::variant<int, ParseError>`", "`bool`", "`int` returning `-1`"],
                    "answer": 1,
                    "explanation": "`std::optional<int>` only represents absence, whereas `std::variant<int, ParseError>` carries a rich error object on the failure path.",
                },
                {
                    "id": "cpp-m14-q4",
                    "kind": "predict",
                    "question": "Given `std::variant<int, Invalid> r = Invalid{};`, what does `std::get_if<int>(&r)` return?",
                    "options": ["`nullptr`", "A pointer to `0`", "Throws `std::bad_variant_access`", "Undefined behavior"],
                    "answer": 0,
                    "explanation": "`std::get_if<T>(&v)` is the safe non-throwing query API: it returns a valid `T*` if `T` is active and `nullptr` otherwise.",
                },
                {
                    "id": "cpp-m14-q5",
                    "kind": "bug",
                    "question": "Which `std::optional` operation throws `std::bad_optional_access` when called on `std::nullopt`?",
                    "options": ["`has_value()`", "`reset()`", "`value()`", "`operator bool()`"],
                    "answer": 2,
                    "explanation": "`opt.value()` performs a checked read and throws `std::bad_optional_access` when empty (whereas `*opt` is unchecked UB!).",
                },
            ],
        ),
    ]
