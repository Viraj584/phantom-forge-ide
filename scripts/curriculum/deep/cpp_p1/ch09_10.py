"""Deep C++20 Chapters 9 and 10: Lambdas/Closures and STL Algorithms/C++20 Ranges."""


def ch09():
    starter = r"""#include <iostream>

auto make_step(int start) {
    return [total = start](auto delta) mutable -> int {
        total += delta;
        return total;
    };
}

int main() {
    auto step = make_step(10);
    auto other = step;
    std::cout << step(1) << ' ' << step(2) << ' ' << other(1) << '\n';
}
// Output: 11 13 11
"""
    broken = r"""#include <iostream>

auto make_step(int start) {
    return [total = start](auto delta) -> int {
        total += delta;
        return total;
    };
}

int main() {
    auto step = make_step(10);
    auto other = step;
    std::cout << step(1) << ' ' << step(2) << ' ' << other(1) << '\n';
}
"""
    body = r"""### 1. The Big Picture & Mental Model (From Zero)

Square-bracket expressions like `[n](int x) { return x + n; }` look mysterious at first, until you learn the one secret that makes lambdas 100% transparent:

> **The Pocket Calculator With a Sticky Note Analogy:**
> A C++ **lambda** is NOT runtime magic and does NOT allocate on the heap! It is literally **an unnamed `struct` the compiler builds for you on the spot** — holding your captured variables as private fields (the sticky note) and your body inside `operator()` (the button you press!).

Read a C++20 lambda left-to-right:
```text
[ captures ] <T>( parameters ) mutable -> Ret { body }
  1. Sticky   2. C++20  3. Inputs  4. Allow    5. Optional  6. Code
     note of     type      at call    updating    return       to
     state       params    time       copies      type         run
```

Unpack every piece in plain English:
1. **Capture List `[...]`:**
   - `[]` — Stateless (captures nothing; convertible to a plain C function pointer!).
   - `[n]` — **Value capture (Snapshot Photo):** Copies `n` at creation time; later changes to outer `n` do NOT change the snapshot.
   - `[&n]` — **Reference capture (Live Leash):** Aliases outer `n` directly — safe ONLY while `n` stays alive!
   - `[total = start]` — **Init-Capture (C++14/20):** Declares a closure member from any expression — including **`[p = std::move(ptr)]`** to move an exclusive `std::unique_ptr` straight into a lambda!
2. **Why `mutable` Exists:** By default, a closure's `operator()` is **`const`**, blocking edits to value-captured fields (`total += delta;` won't compile!). Writing **`mutable`** removes that `const` so the closure can update its own captured copies!
3. **Generic (`auto`) & C++20 Explicit Template Lambdas (`<class T>`):**
   `[](auto x)` makes `operator()` a member function template; C++20 **`[]<class T>(T a, T b)`** enforces both arguments share the exact same type `T`!

---

### 2. Under the Hood: Stack, Heap, Layout & Compiler Desugaring

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Behind the scenes, the compiler turns your lambda into a tiny ordinary `struct` holding your captured numbers as private pockets — taking a photo (`[n]`) freezes the number forever, tying a leash (`[&n]`) watches the live box, and photocopying the whole closure (`other = step`) gives the copy its own separate pocket! Writing `mutable` simply unlocks the closure's own pocket so pressing its button can update its saved tally.
>
> - **Secret ordinary `struct` with a button** → **Compiler-generated closure (`__Closure_MakeStep` + `operator()`)**: `make_step` produces a zero-overhead, stack-allocated functor with `int total` and a templated `operator()(D delta)`.
> - **Unlocking the closure's own pocket** → **`mutable` specifier**: Removes the default `const` from `operator()`, permitting `total += delta` on value-captured fields.
> - **Frozen photo vs live leash vs forked pocket** → **`[n]` vs `[&n]` & closure copying (`other = step`)**: Value captures snapshot `2`, reference captures track live edits (`8`), and copying `step` into `other` forks two independent `total` counters.

See the exact unnamed `struct` the compiler generates for `make_step` — **ZERO heap allocation, ZERO virtual calls, fully inlineable!**

```text
YOUR C++20 LAMBDA                              COMPILER-GENERATED CLOSURE STRUCT
--------------------------------------------   ---------------------------------------------
auto make_step(int start) {                    struct __Closure_MakeStep {
    return [total = start](auto delta)             int total;   // Init-captured field!
           mutable -> int {
        total += delta;                            // `mutable` => non-const operator()!
        return total;                              template <typename D>
    };                                             int operator()(D delta) {
}                                                      total += delta;
                                                       return total;
                                                   }
                                               };
```

Watch stack memory for `[n]` vs `[&n]` and copying a mutable closure (`auto other = step;`):

```text
1) SNAPSHOT [n] vs LIVE ALIAS [&n]
   int n{2};  snapshot = [n]{return n;};   live = [&n]{return n;};
   n = 8;     snapshot() -> 2 (photo!)     live() -> 8 (live alias!)

2) FORKING STATE BY COPYING A CLOSURE
   step  { total: 10 }   --step(1)--> 11  --step(2)--> 13
   other { total: 10 }   (separate copy!) --other(1)-> 11  (step stays 13!)
```

**Line-by-Line Hand-Trace Table** (tracing `make_step(10)` and `other = step`):

| Step | Expression | `step.total` | `other.total` | Result | Why |
| --- | --- | --- | --- | --- | --- |
| 1 | `auto step = make_step(10);` | `10` | — | — | Init-capture copies `start` (`10`); `start` dies safely! |
| 2 | `auto other = step;` | `10` | `10` | — | Memberwise copy creates an independent closure. |
| 3 | `step(1)` | **`11`** | `10` | `11` | `mutable` permits `total += 1` (C++20 `<<` evaluates left-to-right!). |
| 4 | `step(2)` | **`13`** | `10` | `13` | Advances `step.total` to `13`. |
| 5 | `other(1)` | `13` | **`11`** | `11` | Advances `other`'s separate `total` to `11`. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): `[n]` vs `[&n]` & Functor Equivalence

```cpp
#include <iostream>

struct Counter {                 // Hand-written struct identical to a mutable lambda!
    int count;
    int operator()() { return ++count; }
};

int main() {
    int n{2};
    auto snapshot = [n] { return n; };       // Snapshot copy of 2
    auto live = [&n] { return n; };          // Live alias to outer `n`
    n = 8;

    Counter next{0};
    auto lambda_next = [count = 0]() mutable { return ++count; };

    std::cout << snapshot() << ' ' << live() << " | "
              << next() << ',' << next() << " | "
              << lambda_next() << ',' << lambda_next() << '\n';
}
// Output: 2 8 | 1,2 | 1,2
```

- **Try This Experiment:** Change `[&n] { return n; }` to `[&n] { return ++n; }` — notice reference captures do NOT require `mutable` because the reference binding itself never changes!

#### Walkthrough 2 (Subtle Twist): Move-Capturing `std::unique_ptr` via Init-Capture

```cpp
#include <iostream>
#include <memory>
#include <utility>

int main() {
    auto token = std::make_unique<int>(42);
    auto reader = [owned = std::move(token)](int bonus) {
        return *owned + bonus;
    };

    std::cout << "token_empty=" << !bool(token) << " result=" << reader(8) << '\n';
} // Closure destructor automatically deletes `owned`!
// Output: token_empty=1 result=50
```

- **Try This Experiment:** Write `auto copy = reader;` — the compiler refuses because `reader` holds a move-only `std::unique_ptr`!

#### Walkthrough 3 (Production): Generic Lambdas vs C++20 Explicit Template Lambdas

```cpp
#include <algorithm>
#include <iostream>
#include <string>
#include <vector>

int main() {
    auto flexible_add = [](auto a, auto b) { return a + b; };              // Mixed types allowed
    auto same_max = []<class T>(const T& a, const T& b) -> T {             // Enforces same T!
        return (a < b) ? b : a;
    };

    std::vector<int> scores{40, 10, 35, 20};
    const int threshold{25};
    // Direct lambda into STL algorithm: 0 heap allocs, 0 std::function overhead!
    const auto above = std::count_if(scores.begin(), scores.end(),
                                     [threshold](int s) { return s >= threshold; });

    std::cout << flexible_add(2, 3.5) << ' ' << same_max(7, 12) << ' '
              << same_max(std::string{"cat"}, std::string{"dog"})
              << " above=" << above << '\n';
}
// Output: 5.5 12 dog above=2
```

- **Try This Experiment:** Call `same_max(7, 12.5)` and watch C++20 reject mismatched `int` and `double` cleanly!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Capture | Meaning | Safe After Scope Exit? | Guidance |
| --- | --- | --- | --- |
| `[]` | Capture nothing | **Always** | Default when no outer state is needed. |
| `[x]` | Snapshot copy of `x` | Safe if `x` owns its target | **Preferred** for escaping/stored lambdas. |
| `[&x]` | Live alias to `x` | **NO (DANGLES!)** | Immediate synchronous calls (`std::sort`) only. |
| `[y = expr]` | Init/move capture | Safe if `y` owns target | Precomputing or moving `unique_ptr` in. |
| `[=]` | Implicit copy of used locals | **Trap in methods (`this`)!** | Prefer explicit capture lists. |
| `[&]` | Implicit ref to used locals | **NO (DANGLES!)** | Short immediate inline lambdas only. |
| `[*this]` | Copy whole enclosing object | **Safe** (C++17/20) | Escaping lambdas inside class methods. |

> **Famous Trap + Official Fix — Dangling `[&]` Captures, Copied Views & Missing `mutable`**
>
> **Trap A (Returning `[&]`):** Returning `[&start](int d) { return start + d; }` captures a dying stack parameter by reference (UB!). Even copying that closure still holds the dangling alias!
> **Trap B (Capturing a View by Value):** `[sv]` copies the 16-byte `string_view` ruler — if the owning `std::string` dies, `sv` still dangles!
> **Trap C (Missing `mutable`):** `[n = 0]() { return ++n; }` fails to compile because `operator()` is `const` by default!
>
> ```text
> // BUG A: Dangling reference capture! `start` dies on return!
> auto bad_adder(int start) { return [&start](int d) { return start + d; }; }
>
> // BUG B: Compile error — cannot increment value-captured `n` without `mutable`!
> auto bad_counter = [n = 0]() { return ++n; };
> ```
>
> **Official C++20 Fixes:** Capture escaping state explicitly by value (`[total = start]`, `[owned = std::string{sv}]`, or `[*this]`), and add `mutable` whenever a closure updates its own captured copies.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Whenever a factory hands out a pocket gadget that will leave the room, pack every needed setting right inside the gadget by value (sorting swapped bounds like `30` and `10` once up front) so it never tries to reach back into a workbench that already got cleared away!
>
> - **Simple Rule** → **Engineering Invariant**: Normalize bounds once with `std::minmax(a, b)` and capture all escaping closure state strictly by value (`[low, high]` and `[limit, streak = 0]`) so returned or copied closures stay self-contained and dangling-free.
> - **What Breaks First** → **Real Failure Mode**: Capturing factory parameters by reference (`[&]` or `[&limit]`) creates a dangling stack alias the instant the factory returns, and skipping `std::minmax` breaks reversed bounds like `(30, 10)`.

Let's design two **Dangling-Free Closure Factories** (`make_band_filter` and `make_streak_detector`) that callers can freely return, store, or copy.

1. **Contract (Inputs, Outputs & Lifetime Invariant):**
   - `make_band_filter(a, b)`: returns `const`-callable predicate testing `low <= x <= high`.
   - `make_streak_detector(limit)`: returns `mutable` closure counting consecutive readings `>= limit` (resets to `0` on `< limit`).
   - **Invariant:** 100% value-owned captures (`[low, high]` and `[limit, streak = 0]`) — zero dangling pointers!
2. **Edge-Case Interrogation:**
   - Reversed bounds `(30, 10)` -> normalize ONCE with `std::minmax(a, b)` inside the factory!
   - Copying a streak detector mid-stream -> forks an independent `streak` counter cleanly.
3. **Plain-English Plan + Hand-Trace Table:**
   - Normalize `(a, b)` into `[low, high]`. Build `hot_streak` with `[limit, streak = 0]`. Process `{12, 22, 28, 15, 45}`.

| Sample | `in_band` (`[10,30]`) | `hot_streak` (`>=20`) | Max Streak |
| --- | --- | --- | --- |
| `12` | `true` | `0` | `0` |
| `22` | `true` | `1` | `1` |
| `28` | `true` | `2` | `2` |
| `15` | `true` | `0` (reset!) | `2` |
| `45` | `false` | `1` | `2` |

4. **Annotated Clean Runnable C++20 Code:**

```cpp
#include <algorithm>
#include <iostream>
#include <vector>

auto make_band_filter(int a, int b) {
    const auto [low, high] = std::minmax(a, b);   // Normalize once at factory call!
    return [low, high](int x) { return x >= low && x <= high; };
}

auto make_streak_detector(int limit) {
    return [limit, streak = 0](int x) mutable {
        streak = (x >= limit) ? (streak + 1) : 0;
        return streak;
    };
}

int main() {
    const auto in_band = make_band_filter(30, 10);
    auto hot_streak = make_streak_detector(20);

    int valid{0}, max_streak{0};
    for (int x : std::vector<int>{12, 22, 28, 15, 45}) {
        if (in_band(x)) ++valid;
        max_streak = std::max(max_streak, hot_streak(x));
    }
    std::cout << "in_band=" << valid << " max_streak=" << max_streak << '\n';
}
// Output: in_band=4 max_streak=2
```

5. **Scientific Debugging Habit:** Ban `[&]` and `[=]` on any lambda returned from a function or stored in a member — audit every capture explicitly for ownership!

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Forkable Step Accumulator** in the split editor!

#### Starter Blueprint

```cpp
#include <iostream>

auto make_step(int start) {
    return [total = start](auto delta) mutable -> int {
        total += delta;
        return total;
    };
}

int main() {
    auto step = make_step(10);
    auto other = step;
    std::cout << step(1) << ' ' << step(2) << ' ' << other(1) << '\n';
}
// Output: 11 13 11
```

- **Level 1 · Core:** Change `auto other = step;` to `auto& shared = step;` and observe `shared(1)` advancing the shared counter to `14`.
- **Level 2 · Edge-Case Armor:** Use a C++20 explicit template lambda (`[total = start]<class T>(T delta) mutable -> int`) and ignore negative `delta` updates.
- **Level 3 · Senior Engineer Upgrade:** Build `make_capped_step(int start, std::unique_ptr<int> cap)` using move-capture `[total = start, cap = std::move(cap)]` capping `total` at `*cap`.

**Repair exercise**

Allow the returned closure to update its own captured `total` so the program compiles and prints `11 13 11`.

```cpp
#include <iostream>

auto make_step(int start) {
    return [total = start](auto delta) -> int {
        total += delta;
        return total;
    };
}

int main() {
    auto step = make_step(10);
    auto other = step;
    std::cout << step(1) << ' ' << step(2) << ' ' << other(1) << '\n';
}
```

**Target stdout**

```text
11 13 11
```

**Verify the repair**

```sh
g++ -std=c++20 -pthread -O1 -Wall -Wextra -Wpedantic lab.cpp -o lab
./lab
```

**Solution and reasoning**

Replace `-> int` with `mutable -> int`. Without `mutable`, the closure's generated `operator()` is `const` and rejects mutating value-captured `total`.
"""
    return {
        "id": "cpp-09-lambdas-closures",
        "order": 69,
        "language": "cpp",
        "module": 9,
        "phase": 1,
        "phase_title": "Phase 1 · References, RAII & Core STL",
        "day": 2,
        "sprint_minutes": 45,
        "title": "Lambda captures, closure objects and generic calls",
        "summary": "Demystify lambdas as compiler-generated closure structs, master value/reference/init/move captures, mutable state, and C++20 template lambdas.",
        "body_md": body,
        "builtins": [
            {"name": "[] {}", "signature": "auto f = [](int x) { return x * 2; };", "summary": "Stateless closure with zero captured state; convertible to a function pointer."},
            {"name": "[x]", "signature": "[x](int y) { return x + y; }", "summary": "Capture `x` by value (snapshot at creation); unaffected by later outer edits."},
            {"name": "[&x]", "signature": "[&x]() { ++x; }", "summary": "Capture `x` by reference (live alias); unsafe if closure outlives `x`."},
            {"name": "[y = expr]", "signature": "[p = std::move(ptr)] { ... }", "summary": "Init-capture declaring a closure field from an expression or moved unique_ptr."},
            {"name": "mutable", "signature": "[n = 0]() mutable { return ++n; }", "summary": "Remove default const from operator() so a closure can mutate its copies."},
            {"name": "[](auto x)", "signature": "auto dup = [](auto x) { return x + x; };", "summary": "Generic lambda generating a member function template operator()."},
            {"name": "[]<class T>", "signature": "[]<class T>(T a, T b) { return a + b; }", "summary": "C++20 explicit template lambda enforcing matching parameter types."},
            {"name": "operator()", "signature": "struct F { int operator()(int); };", "summary": "Call operator on a functor struct — exactly what lambdas desugar into."},
        ],
        "starter": starter,
        "syntax_drill": {
            "prompt": "Allow the returned closure to change its own captured total.",
            "broken_code": broken,
            "expected_stdout": "11 13 11\n",
        },
        "quiz": [
            {
                "id": "cpp-m09-q1",
                "kind": "predict",
                "question": "If `int n{2}; auto snap = [n] { return n; }; n = 8;`, what does `snap()` return?",
                "options": ["8", "2", "0", "10"],
                "answer": 1,
                "explanation": "Value capture `[n]` copies `2` at closure creation; mutating `n` later does not change `snap`.",
            },
            {
                "id": "cpp-m09-q2",
                "kind": "bug",
                "question": "Which capture is unsafe inside a lambda returned from a function for a local `int n`?",
                "options": ["[n]", "[x = n]", "[&n]", "[x = 2]"],
                "answer": 2,
                "explanation": "`[&n]` captures a reference to local `n`, which dies on return and leaves a dangling alias.",
            },
            {
                "id": "cpp-m09-q3",
                "kind": "concept",
                "question": "What does using `auto` in a lambda parameter (`[](auto x)`) introduce?",
                "options": ["Virtual dispatch", "Heap allocation", "Implicit reference capture", "A templated `operator()`"],
                "answer": 3,
                "explanation": "Each `auto` parameter creates a template parameter on the closure's `operator()`.",
            },
            {
                "id": "cpp-m09-q4",
                "kind": "predict",
                "question": "If `auto a = make_step(10); auto b = a;`, what does `b(3)` return on its first call?",
                "options": ["13", "10", "14", "3"],
                "answer": 0,
                "explanation": "`b` owns its own independent copy of `total` starting at `10`, so `b(3)` returns `13`.",
            },
            {
                "id": "cpp-m09-q5",
                "kind": "concept",
                "question": "Which specifier lets a lambda modify a value-captured variable (`[total = start]`)?",
                "options": ["explicit", "mutable", "inline", "const"],
                "answer": 1,
                "explanation": "`mutable` removes the implicit `const` from `operator()` so value-captured fields can change.",
            },
        ],
    }


def ch10():
    starter = r"""#include <iostream>
#include <ranges>
#include <vector>

int main() {
    std::vector<int> data{1, 2, 3, 4};
    auto squares = data
        | std::views::filter([](int x) { return x % 2 == 0; })
        | std::views::transform([](int x) { return x * x; });
    int total{};
    for (int square : squares) {
        std::cout << square << ' ';
        total += square;
    }
    std::cout << total << '\n';
}
// Output: 4 16 20
"""
    broken = r"""#include <iostream>
#include <ranges>
#include <vector>

int main() {
    std::vector<int> data{1, 2, 3, 4};
    auto squares = data
        | std::views::filter([](int x) { return x % 2 != 0; })
        | std::views::transform([](int x) { return x * x; });
    int total{};
    for (int square : squares) {
        std::cout << square << ' ';
        total += square;
    }
    std::cout << total << '\n';
}
"""
    body = r"""### 1. The Big Picture & Mental Model (From Zero)

Chapter 10 unites everything from Chapters 1–9 into the expressive crown jewel of modern C++20: **STL Algorithms (`<algorithm>`, `<numeric>`) and Lazy C++20 Ranges (`<ranges>`)**.

Instead of writing hand-rolled `for` loops prone to off-by-one bugs, picture a **factory assembly line** with two complementary toolkits:

1. **Classic STL Algorithms — Precision Machines Over `[begin, end)`:**
   Algorithms operate on a **half-open interval `[first, last)`**: `first` is included, `last` is the **one-past-the-end fencepost** (never dereferenced!). Empty ranges have `first == last`.
   - **`std::partition(b, e, pred)`:** Groups matching elements ahead of failures in O(N) and returns the exact boundary iterator.
   - **`std::sort(b, e)`:** Sorts random-access ranges in O(N log N) comparisons (use **`std::stable_sort`** to preserve relative order of ties).
   - **`std::lower_bound(b, e, x)`:** Binary-searches a sorted range in O(log N) comparisons for the **first element `>= x`** (or `end()`).
   - **`std::accumulate(b, e, seed)`:** Folds left-to-right into the **exact static type of `seed`** (`0.0` for `double`, `0LL` for wide integer totals!).
2. **C++20 `std::views` Pipelines (`|`) — Lazy Snap-On Faucet Nozzles!**
   Naively filtering then squaring a million numbers allocates two giant temporary `std::vector`s on the heap. With C++20 **`std::views`**, you snap tiny lazy nozzles directly onto `data`:
   `data | std::views::filter(is_even) | std::views::transform(square)`
   Constructing the pipeline allocates **ZERO heap memory** and computes **ZERO elements** until your loop turns on the tap and pulls values through on demand!

---

### 2. Under the Hood: Stack, Heap, Layout & Compiler Desugaring

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Classic STL algorithms shuffle items right inside one existing shelf (`[begin, end)`), so sorting the shelf first lets binary search (`lower_bound`) jump straight to the target in a few hops. Meanwhile, snapping C++20 `std::views` nozzles onto a vector builds a tiny 24-byte recipe on the stack — zero extra boxes are allocated, and elements only flow through `filter` and `transform` one by one as your loop asks for them!
>
> - **Shuffling one shelf before jumping straight to a spot** → **In-place `[begin, end)` algorithms (`partition`, `sort`, `lower_bound`)**: Mutating one buffer avoids copies, and sorting establishes the precondition `lower_bound` needs to locate the first element `>= 3` in O(log N).
> - **Tiny recipe instead of two giant spare boxes** → **Lazy C++20 `std::views` adapter (~24B, 0 heap allocs)**: Building `squares` allocates no temporary vectors and executes neither lambda until iteration begins.
> - **Faucet pulling one drop at a time** → **Pull-on-demand pipeline evaluation**: Odd numbers (`1`, `3`) fail `filter` and never invoke `transform`, while even numbers (`2`, `4`) stream straight into `total`.

Trace **in-place algorithms** transforming one contiguous buffer `[begin, end)`:

```text
  Start:            [ 5 ][ 2 ][ 4 ][ 1 ][ 3 ]   (begin = &v[0], end = 1 past last)
  partition(even):  [ 4 ][ 2 | 5 ][ 1 ][ 3 ]    cut - begin == 2 (intra-half order unspecified)
  sort:             [ 1 ][ 2 ][ 3 ][ 4 ][ 5 ]   sorted -> safe for binary search!
  lower_bound(3):               ^               pos -> first element >= 3 (*pos == 3)
```

Compare **Eager Vectors** vs **Lazy C++20 View Pipeline**:

```text
EAGER: data [1,2,3,4] --> Heap Vec1 [2,4] --> Heap Vec2 [4,16] --> sum = 20  (2 heap allocs!)

LAZY:  Stack adapter `squares` (~24B: ref to `data` + 2 lambdas, 0 heap allocs!)
       Loop pulls 1 element at a time:
         1 -> filter(F) -> skipped (transform NOT called)
         2 -> filter(T) -> transform(4)  -> total = 4
         3 -> filter(F) -> skipped (transform NOT called)
         4 -> filter(T) -> transform(16) -> total = 20
```

**Line-by-Line Hand-Trace Table** (tracing the lazy starter pipeline over `{1, 2, 3, 4}`):

| Step | Input Pulled | `filter` (`x % 2 == 0`) | `transform` (`x * x`) | Printed | Running `total` |
| --- | --- | --- | --- | --- | --- |
| 0 | Build `squares` | **Not run!** | **Not run!** | — | `0` |
| 1 | `1` | `false` | skipped | — | `0` |
| 2 | `2` | `true` | `4` | `"4 "` | `4` |
| 3 | `3` | `false` | skipped | — | `4` |
| 4 | `4` | `true` | `16` | `"16 "` | `20` |
| 5 | Loop ends | — | — | `"20\n"` | `20` |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): `partition`, `sort` & Exact `lower_bound` Check

```cpp
#include <algorithm>
#include <iostream>
#include <vector>

int main() {
    std::vector<int> v{5, 2, 4, 1, 3};
    auto cut = std::partition(v.begin(), v.end(), [](int n) { return n % 2 == 0; });
    std::cout << "evens=" << (cut - v.begin()) << ' ';

    std::sort(v.begin(), v.end());
    auto pos = std::lower_bound(v.begin(), v.end(), 3);
    if (pos != v.end() && *pos == 3) {       // Always check BOTH end() AND equality!
        std::cout << "found=" << *pos << ' ';
    }
    std::cout << "miss_end=" << (std::lower_bound(v.begin(), v.end(), 6) == v.end()) << '\n';
}
// Output: evens=2 found=3 miss_end=1
```

- **Try This Experiment:** Search `{1, 4, 6}` with `lower_bound(..., 3)` — it lands on `4` (first element `>= 3`), NOT `end()`!

#### Walkthrough 2 (Subtle Twist): `std::accumulate` Seed Trap & C++20 `ranges::sort` Projections

```cpp
#include <algorithm>
#include <iostream>
#include <numeric>
#include <ranges>
#include <string>
#include <vector>

struct Item { std::string name; int price; };

int main() {
    std::vector<double> halves{0.75, 0.75};
    const int wrong_sum = std::accumulate(halves.begin(), halves.end(), 0);     // Truncates to 0!
    const double right_sum = std::accumulate(halves.begin(), halves.end(), 0.0);

    // C++20 ranges::sort with projection (&Item::price) — zero lambda boilerplate!
    std::vector<Item> items{{"pen", 3}, {"book", 15}, {"ink", 7}};
    std::ranges::sort(items, {}, &Item::price);

    std::cout << "wrong=" << wrong_sum << " right=" << right_sum << " |";
    for (const auto& it : items) std::cout << ' ' << it.name << ':' << it.price;
    std::cout << '\n';
}
// Output: wrong=0 right=1.5 | pen:3 ink:7 book:15
```

- **Try This Experiment:** Swap `{}` for `std::ranges::greater{}` to sort highest-price first!

#### Walkthrough 3 (Production): Proving True Laziness With `filter | transform | take`

Watch both counters carefully: `before=0` proves pipeline setup does **ZERO** work, `transformed=2` proves ONLY two elements (`2` and `4`) are ever squared, and `inspected=6` over `{1..10}` proves `7, 8, 9, 10` are **NEVER** even visited! (Why `6` instead of `4`? At the end of iteration 2, `for`'s `++it` steps `filter_view` forward past `5` to pre-position on the next even `6`, then `take(2)` sees its count hit 0 and stops!)

```cpp
#include <iostream>
#include <ranges>
#include <vector>

int main() {
    const std::vector<int> nums{1, 2, 3, 4, 5, 6, 7, 8, 9, 10};
    int inspected{0};
    int transformed{0};

    auto pipeline = nums
        | std::views::filter([&inspected](int x) { ++inspected; return x % 2 == 0; })
        | std::views::transform([&transformed](int x) { ++transformed; return x * x; })
        | std::views::take(2);

    std::cout << "before=" << inspected << " vals:";
    for (int v : pipeline) {
        std::cout << ' ' << v;
    }
    std::cout << " transformed=" << transformed << " inspected=" << inspected << '\n';
}
// Output: before=0 vals: 4 16 transformed=2 inspected=6
```

- **Note on Reuse:** Views do NOT cache/memoize results — iterating `pipeline` twice re-runs `transform`. Materialize into a `std::vector` if you traverse an expensive transform multiple times.

---

### 4. Side-by-Side Comparisons & Famous Traps

| Tool | Header | Complexity | Mutates? | Key Rule / Precondition |
| --- | --- | --- | --- | --- |
| `std::sort` / `ranges::sort` | `<algorithm>` | O(N log N) | **Yes** | Random-access range; strict weak ordering (`<`). |
| `std::stable_sort` | `<algorithm>` | O(N log N) | **Yes** | Preserves relative order of equivalent elements. |
| `std::partition` | `<algorithm>` | O(N) | **Yes** | Returns match/fail boundary; order inside halves unspecified. |
| `std::lower_bound` | `<algorithm>` | O(log N) comps | No | Range MUST be sorted/partitioned! Check `*it == x` for exact hit. |
| `std::accumulate` | `<numeric>` | O(N) | No | **Accumulator type = seed type!** Use `0.0` or `0LL`. |
| `views::filter` / `transform` | `<ranges>` | O(1) setup | No | Lazy, non-owning; zero intermediate vectors! |
| `views::take(k)` / `reverse` | `<ranges>` | O(1) setup | No | Early cutoff (`take` safe if size `< k`) / O(1) backward walk. |

> **Famous Trap + Official Fix — Dangling Lazy Views, `accumulate(..., 0)` & `<=` Comparators**
>
> **Trap A (Returning a View Over a Local Vector):** Returning `local | std::views::filter(...)` compiles and immediately **dangles** when `local` dies on return!
> **Trap B (Wrong `accumulate` Seed):** `std::accumulate(doubles.begin(), doubles.end(), 0)` truncates every step to `int`!
> **Trap C (`<=` Comparator):** `[](int a, int b) { return a <= b; }` returns `true` for `a == b`, violating strict weak ordering -> **UB / crash** in `std::sort`!
>
> ```text
> // BUG A: Dangling lazy view! `local` dies on return!
> auto bad_evens() {
>     std::vector<int> local{1, 2, 3, 4};
>     return local | std::views::filter([](int x) { return x % 2 == 0; });  // UB!
> }
>
> // BUG B: Broken comparator (`a <= b` violates strict weak ordering -> UB!)
> // std::sort(v.begin(), v.end(), [](int a, int b) { return a <= b; });
> ```
>
> **Official C++20 Fixes:** Keep source containers alive across view traversal (or collect into an owning `std::vector` before returning); match `accumulate` seed type (`0.0` / `0LL`); always use strict `<` or `>` comparators.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Sort the alert stack once from lowest to highest, count everything `>= 50` with one quick binary-search jump, and then walk backward through a lazy strainer that keeps only active alerts and stops the instant it collects `2` — zero spare piles needed!
>
> - **Simple Rule** → **Engineering Invariant**: Sort once by `&Alert::severity` before calling `ranges::lower_bound`, then stream top-2 active alerts lazily via `views::reverse | views::filter | views::take(2) | views::transform` into a 64-bit `long long` sum with zero temporary `std::vector`s.
> - **What Breaks First** → **Real Failure Mode**: Calling `lower_bound` on an unsorted vector silently yields wrong counts, returning a lazy view over a local vector dangles, and accumulating into a 32-bit `int` risks overflow on large severities.

Let's design a **Zero-Allocation Top-2 Priority Alert Scorer**: sort `Alert`s by severity with a C++20 projection, binary-search the threshold with `ranges::lower_bound`, and score the top 2 active alerts lazily via `views::reverse | views::filter | views::take | views::transform`!

1. **Contract (Inputs, Outputs & Invariant):**
   - **Input:** `std::vector<Alert>` (`{id, severity, active}`).
   - **Output:** Count with `severity >= 50` AND weighted sum (`severity * 10LL`) of top 2 active alerts.
   - **Invariant:** Zero temporary `std::vector`s; safe on empty input or `< 2` active alerts; 64-bit `long long` sum prevents overflow.
2. **Edge-Case Interrogation:**
   - Empty `alerts` -> `lower_bound` returns `end()` (count `0`), `views::take(2)` yields 0 items cleanly.
   - Ascending sort for `lower_bound`, highest-first for top 2 -> snap O(1) `std::views::reverse` instead of re-sorting!
3. **Plain-English Plan + Hand-Trace Table:**
   - `ranges::sort(alerts, {}, &Alert::severity)`. Measure `alerts.end() - ranges::lower_bound(alerts, 50, {}, &Alert::severity)`. Walk `alerts | reverse | filter(&Alert::active) | take(2) | transform(sev * 10LL)`.

| Sorted Alert (`sev`) | Reverse Visit | `active`? | `take(2)` | Score (`sev * 10`) |
| --- | --- | --- | --- | --- |
| `{id:4, sev:90, T}` | 1st | `true` | Slot #1 | `900` |
| `{id:3, sev:80, F}` | 2nd | `false` (skip) | — | — |
| `{id:2, sev:55, T}` | 3rd | `true` | Slot #2 -> stop! | `550` |
| `{id:1, sev:20, T}` | never visited | — | — | — |

4. **Annotated Clean Runnable C++20 Code:**

```cpp
#include <algorithm>
#include <iostream>
#include <ranges>
#include <vector>

struct Alert { int id; int severity; bool active; };

int main() {
    std::vector<Alert> alerts{{3, 80, false}, {1, 20, true}, {4, 90, true}, {2, 55, true}};

    std::ranges::sort(alerts, {}, &Alert::severity);
    auto first_high = std::ranges::lower_bound(alerts, 50, {}, &Alert::severity);
    const auto high_count = alerts.end() - first_high;

    auto top2 = alerts
        | std::views::reverse
        | std::views::filter(&Alert::active)
        | std::views::take(2)
        | std::views::transform([](const Alert& a) { return a.severity * 10LL; });

    long long top2_score{0};
    for (long long score : top2) top2_score += score;

    std::cout << "high_count=" << high_count << " top2_score=" << top2_score << '\n';
}
// Output: high_count=3 top2_score=1450
```

5. **Scientific Debugging Habit:** Keep range lambdas pure (no side effects or container mutation during iteration). Peel off the rightmost `| std::views::...` stage one at a time when diagnosing a pipeline mismatch.

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Lazy Even-Square Pipeline** in the split editor!

#### Starter Blueprint

```cpp
#include <iostream>
#include <ranges>
#include <vector>

int main() {
    std::vector<int> data{1, 2, 3, 4};
    auto squares = data
        | std::views::filter([](int x) { return x % 2 == 0; })
        | std::views::transform([](int x) { return x * x; });
    int total{};
    for (int square : squares) {
        std::cout << square << ' ';
        total += square;
    }
    std::cout << total << '\n';
}
// Output: 4 16 20
```

- **Level 1 · Core:** Expand `data` to `{1, 2, 3, 4, 5, 6, 7, 8}` and snap `| std::views::take(3)` to emit `4 16 36 56`.
- **Level 2 · Edge-Case Armor:** Test `{1, 3, 5}` (no evens) and `{}` (empty) and confirm total cleanly prints `0`.
- **Level 3 · Senior Engineer Upgrade:** Sort a vector with `std::ranges::sort`, find `pos = std::ranges::lower_bound(v, 4)`, build `std::ranges::subrange(pos, v.end())`, and pipe through `filter` + `transform` into a `long long` total!

**Repair exercise**

Select **even** values before squaring them so the output is `4 16 20` instead of `1 9 10`.

```cpp
#include <iostream>
#include <ranges>
#include <vector>

int main() {
    std::vector<int> data{1, 2, 3, 4};
    auto squares = data
        | std::views::filter([](int x) { return x % 2 != 0; })
        | std::views::transform([](int x) { return x * x; });
    int total{};
    for (int square : squares) {
        std::cout << square << ' ';
        total += square;
    }
    std::cout << total << '\n';
}
```

**Target stdout**

```text
4 16 20
```

**Verify the repair**

```sh
g++ -std=c++20 -pthread -O1 -Wall -Wextra -Wpedantic lab.cpp -o lab
./lab
```

**Solution and reasoning**

Replace `x % 2 != 0` with `x % 2 == 0`. Remainder `0` selects the even numbers (`2` and `4`), whose squares (`4` and `16`) sum to `20`.
"""
    return {
        "id": "cpp-10-algorithms-ranges",
        "order": 70,
        "language": "cpp",
        "module": 10,
        "phase": 1,
        "phase_title": "Phase 1 · References, RAII & Core STL",
        "day": 2,
        "sprint_minutes": 45,
        "title": "STL algorithms and lazy C++20 ranges",
        "summary": "Replace raw loops with STL partition, sort, lower_bound, and accumulate, and compose zero-allocation lazy C++20 std::views pipelines.",
        "body_md": body,
        "builtins": [
            {"name": "std::sort / ranges::sort", "signature": "std::ranges::sort(v, {}, &Item::price);", "summary": "Order a random-access range in O(N log N) with optional C++20 projections."},
            {"name": "std::stable_sort", "signature": "std::stable_sort(b, e);", "summary": "Sort while preserving the original relative order of equivalent elements."},
            {"name": "std::partition", "signature": "auto cut = std::partition(b, e, pred);", "summary": "Group matching elements before failures in O(N) and return the boundary."},
            {"name": "std::lower_bound", "signature": "auto it = std::lower_bound(b, e, x);", "summary": "Binary-search a sorted range for the first element >= x (or end())."},
            {"name": "std::accumulate", "signature": "std::accumulate(b, e, 0.0);", "summary": "Fold left-to-right into the exact static type of the initial seed."},
            {"name": "std::views::filter", "signature": "data | std::views::filter(pred)", "summary": "Lazily skip non-matching elements on traversal with zero allocations."},
            {"name": "std::views::transform", "signature": "view | std::views::transform(fn)", "summary": "Lazily compute mapped values on dereference without temporary buffers."},
            {"name": "std::views::take / reverse", "signature": "view | std::views::reverse | std::views::take(k)", "summary": "Lazily walk backward or stop early after at most k elements in O(1) setup."},
        ],
        "starter": starter,
        "syntax_drill": {
            "prompt": "Select even values before squaring them.",
            "broken_code": broken,
            "expected_stdout": "4 16 20\n",
        },
        "quiz": [
            {
                "id": "cpp-m10-q1",
                "kind": "predict",
                "question": "In the sorted vector `[1, 4, 6]`, which element does `std::lower_bound(v.begin(), v.end(), 3)` point to?",
                "options": ["1", "6", "4", "v.end()"],
                "answer": 2,
                "explanation": "`lower_bound` finds the first element not less than `3` (`>= 3`), which is `4`.",
            },
            {
                "id": "cpp-m10-q2",
                "kind": "bug",
                "question": "Which comparator violates strict weak ordering and causes Undefined Behavior in `std::sort`?",
                "options": ["a < b", "a > b", "b < a", "a <= b"],
                "answer": 3,
                "explanation": "Strict weak ordering requires `comp(x, x) == false`, which `a <= b` violates when `a == b`.",
            },
            {
                "id": "cpp-m10-q3",
                "kind": "concept",
                "question": "What does `std::partition(v.begin(), v.end(), pred)` return?",
                "options": ["An iterator to the boundary separating matches from failures", "A newly allocated sorted vector", "The swap count", "The sum of matches"],
                "answer": 0,
                "explanation": "`std::partition` returns the iterator pointing to the first element for which `pred` is `false`.",
            },
            {
                "id": "cpp-m10-q4",
                "kind": "predict",
                "question": "What does `std::accumulate(v.begin(), v.end(), 0)` return for `std::vector<double> v{0.75, 0.75}`?",
                "options": ["1.5", "0", "1", "2"],
                "answer": 1,
                "explanation": "The seed `0` is `int`, truncating each fractional addition back to `0`; pass `0.0` for `1.5`.",
            },
            {
                "id": "cpp-m10-q5",
                "kind": "predict",
                "question": "In `data | std::views::filter([](int x) { return x % 2 == 0; }) | std::views::transform(...)` over `{1, 2, 3, 4}`, which values reach `transform`?",
                "options": ["1 and 3", "All four", "2 and 4", "None"],
                "answer": 2,
                "explanation": "`x % 2 == 0` selects only the even values `2` and `4` lazily; odd values never reach `transform`.",
            },
        ],
    }
