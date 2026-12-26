"""Deep C++20 Chapters 1 and 2: Initialization/Deduction and Control Flow/Spaceship."""


def ch01():
    starter = r"""#include <iostream>

int main() {
    constexpr int cents{350};
    const auto price = cents / 100.0;
    std::cout << price << '\n';
}
// Output: 3.5
"""
    broken = r"""#include <iostream>

int main() {
    constexpr int cents{350};
    const auto price = cents / 100;
    std::cout << price << '\n';
}
"""
    body = r"""### 1. The Big Picture & Mental Model (From Zero)

Welcome to **modern C++20**! Let's start from absolute zero, step by step, with zero mysterious jargon.

If you have seen Python or JavaScript, variables work like floating sticky notes. **C++ works completely differently — and that difference is why C++ powers game engines, browsers, databases, and flight software.**

Picture a C++ variable as a **labeled safety-deposit box built into a bank wall**:
- Every box has a **fixed size and shape** chosen before your program runs (its **type**, like `int` for whole numbers or `double` for decimals).
- You cannot cram a decimal into an integer box without agreeing to chop off the fraction.
- At runtime, the CPU jumps straight to that exact box at top speed — no wrapper objects, no runtime type guessing, no garbage collector pauses.

Modern **C++20** was designed to eliminate the sharpest traps of old C and 1990s C++:

1. **The Dirty Locker Problem (`int count;` vs `int count{};`):**
   Writing `int count;` rents a stack locker **without wiping whatever garbage bytes the previous renter left behind**. Reading it before writing is **Undefined Behavior (UB)** — random garbage today, silent corruption tomorrow. Writing **empty curly braces** `int count{};` tells the compiler: *"Sweep this box clean to zero right now!"*
2. **The Silent Chopping Problem (`int n = 2.9;` vs `int n{2.9};`):**
   Old assignment `int n = 2.9;` silently drops `.9` and stores `2`. Modern **brace initialization** (list initialization) acts like a strict bouncer: `int n{2.9};` **refuses to compile** because `double -> int` is a **narrowing conversion** that loses data. (Constant integer expressions that provably fit, like `unsigned char c{42};`, are allowed.)
3. **The Name Collision Problem (`namespace`):**
   If two libraries both define `unit`, wrapping declarations in `namespace shop { ... }` puts each name in its own labeled drawer (`shop::unit`) so names never clash.
4. **Every Piece of a Minimal Program Unpacked:**
   - `#include <iostream>` loads standard stream declarations (`std::cout` in namespace `std`).
   - `int main() { ... }` is the entry door. Falling off its closing `}` automatically returns `0` (success).
   - `std::cout << total << '\n';` streams formatted output. Each `<<` returns `std::cout` for chaining. Use `'\n'` by default; use `std::endl` only when you deliberately want to force a slow flush.
   - `auto` asks the compiler to deduce the fixed static type from the initializer — C++ stays 100% statically typed!
   - `const` locks a box after initialization (runtime or compile-time). `constexpr` is stronger: its value MUST be computed at **compile time**, letting `static_assert` verify invariants before your binary ever runs!

---

### 2. Under the Hood: Stack, Heap, Layout & Compiler Desugaring

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Before your lemonade stand even opens, you already wrote the fixed price (`7` cents) on the sign so it takes zero space on your counter, while your cash drawers on the counter either hold old leftover coins (`bad`) or get wiped spotless (`zero{}`). When you divide `350` pennies by `100` whole dollars without adding a decimal point, the coin sorter throws away the leftover `50` cents before handing you the answer!
>
> - **Pre-written price sign taking zero counter space** → **`constexpr` compile-time folding**: `shop::unit` and `cents` are resolved during compilation and occupy `0` stack bytes at runtime.
> - **Unwiped drawer vs wiped-clean drawer** → **CPU stack frame (`int bad` vs `int zero{}`)**: `bad` leaves indeterminate `[?? ?? ?? ??]` garbage bytes on `main()`'s stack, whereas `zero{}` zeroes all 4 bytes to `0`.
> - **Coin sorter chopping leftovers before `auto` looks** → **Integer division vs floating-point promotion**: `cents / 100` performs `int / int` truncation (`3`) before `auto` deduces `int`, whereas `cents / 100.0` promotes `cents` to `double` so `auto` deduces `double` (`3.5`).

Let's look inside `main()`'s **CPU Stack Frame** versus what the compiler folds away at **compile time**:

```text
SOURCE (C++20)                                 COMPILED RUNTIME STATE
--------------------------------------------   ----------------------------------------
namespace shop { constexpr int unit{7}; }      [Compile-Time Only: 0 stack bytes]
                                                 shop::unit -> literal 7
int main() {                                     cents      -> literal 350
    int bad;                                   [Stack Frame of main()]
    int zero{};                                  bad   (4B int): [?? ?? ?? ??] GARBAGE!
    int count{3};                                zero  (4B int): [00 00 00 00] -> 0
    auto total = count * shop::unit;             count (4B int): [00 00 00 03] -> 3
    constexpr int cents{350};                    total (4B int): [00 00 00 15] -> 21
    const auto price = cents / 100.0;            price (8B dbl): [IEEE-754: 3.5] locked
}
```

Now trace **why `cents / 100` vs `cents / 100.0` produce totally different types and answers** BEFORE `auto` deduces anything:

```text
  cents / 100  (int / int)              cents / 100.0  (int / double)
    350 / 100  --> chops .5               350 --promote--> 350.0 / 100.0
    Result: int(3)                        Result: double(3.5)
    auto deduces: int                     auto deduces: double
```

**Line-by-Line Hand-Trace Table** (tracing `seats`, `available`, `cents`, and `price`):

| Step | Line | Stack / Compile-Time State | Why |
| --- | --- | --- | --- |
| 1 | `constexpr int seats{4};` | Compile-time `seats = 4` (`const int`) | Verified before execution; immutable. |
| 2 | `static_assert(seats > 0);` | Compile check passes (`4 > 0`) | Zero runtime cost; fails build if violated. |
| 3 | `auto available = seats;` | Stack: `available` (`int`) = `4` | Plain `auto` copies and **drops top-level `const`**. |
| 4 | `++available;` | `available = 5`, `seats` still `4` | Independent box; mutating copy never touches `seats`. |
| 5 | `constexpr int cents{350};` | Compile-time `cents = 350` | Exact minor-unit integer avoids float drift. |
| 6 | `const auto price = cents / 100.0;` | Stack: `price` (`const double`) = `3.5` | `100.0` promotes `cents` to `double` before dividing. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Safe Brace Init, Namespaces & Stream Chaining

```cpp
#include <iostream>

namespace shop {
    constexpr int unit_price{7};
}

int main() {
    int empty_box{};                 // Guaranteed 0 (never garbage!)
    int count{3};                    // Exact int box
    unsigned char badge{42};         // Constant 42 fits in [0..255]: allowed!
    auto total = count * shop::unit_price;

    std::cout << "empty=" << empty_box
              << " total=" << total
              << " badge=" << static_cast<int>(badge) << '\n';
}
// Output: empty=0 total=21 badge=42
```

- **Why `static_cast<int>(badge)`?** `std::cout` prints `unsigned char` as an ASCII character (`*`) unless explicitly converted to `int`.
- **Try This Experiment:** Change `int count{3};` to `int count{3.5};` and compile — watch brace initialization block the silent truncation!

#### Walkthrough 2 (Subtle Twist): `auto` Deduction, `const` Dropping & `initializer_list`

```cpp
#include <initializer_list>
#include <iostream>
#include <type_traits>

int main() {
    constexpr int seats{4};
    static_assert(seats > 0, "Need at least one seat");

    auto available = seats;          // Drops top-level const -> mutable int
    const auto& alias = seats;       // Read-only alias -> const int& (no copy)
    ++available;

    auto single{5};                  // Direct-list single value -> int
    auto pack = {5, 6};              // Copy-list with '=' -> std::initializer_list<int>

    static_assert(std::is_same_v<decltype(single), int>);
    static_assert(std::is_same_v<decltype(pack), std::initializer_list<int>>);

    std::cout << seats << ' ' << available << ' ' << alias
              << " pack_size=" << pack.size() << '\n';
}
// Output: 4 5 4 pack_size=2
```

- **Try This Experiment:** Change `const auto& alias = seats;` to `auto& alias = seats;` — because `seats` is `const`, `alias` still deduces `const int&` and rejects `++alias;`.

#### Walkthrough 3 (Production): Exact Minor-Unit Accounting vs Display Formatting

Production billing keeps balances in **integer cents** because binary `double` cannot represent `0.1 + 0.2` exactly, converting only when formatting display text:

```cpp
#include <iomanip>
#include <iostream>

namespace billing {
    constexpr int tax_percent{8};
    static_assert(tax_percent >= 0 && tax_percent <= 25, "Tax out of range");
}

int main() {
    constexpr int item_cents{350};
    constexpr int qty{3};
    const int subtotal = item_cents * qty;                       // 1050
    const int tax = (subtotal * billing::tax_percent) / 100;     // 84
    const int grand = subtotal + tax;                            // 1134

    std::cout << "Exact: $" << (grand / 100) << '.'
              << std::setw(2) << std::setfill('0') << (grand % 100)
              << " | Float: " << (grand / 100.0) << '\n';
}
// Output: Exact: $11.34 | Float: 11.34
```

- **Try This Experiment:** Set `item_cents{301}`, `qty{1}`, `tax_percent{0}` and confirm `std::setw(2) << std::setfill('0')` formats `$3.01` instead of `$3.1`.

---

### 4. Side-by-Side Comparisons & Famous Traps

| C++20 Spelling | Deduced Type | Initial Value | Blocks Narrowing? | Mutable? |
| --- | --- | --- | --- | --- |
| `int x;` | `int` | **Garbage (UB!)** | N/A | Yes |
| `int x{};` | `int` | `0` (guaranteed) | Yes | Yes |
| `int x = 3.9;` | `int` | `3` (chops `.9`!) | **No** | Yes |
| `int x{3.9};` | Compile Error | Rejected | **Yes** | Yes |
| `auto x{5};` | `int` | `5` | Yes | Yes |
| `auto x = {5};` | `initializer_list<int>` | `{5}` | Yes | Yes |
| `const int x{n};` | `const int` | Runtime/compile `n` | Yes | **No** |
| `constexpr int x{4};` | `const int` | **Compile-time `4`** | Yes | **No** |

> **Famous Trap + Official Fix — Vector Brace Hijack & Integer Division Truncation**
>
> **Trap A (`std::vector` Braces):** Braces strongly prefer `std::initializer_list` constructors, so `std::vector<int>{3, 7}` holds **two elements `[3, 7]`**, NOT three `7`s!
> **Trap B (Truncating Before Promotion):** `double price = 350 / 100;` divides two `int`s (`3`) BEFORE widening to `3.0`!
>
> ```text
> // BUG A: 2 elements [3, 7], NOT three 7s!
> std::vector<int> v{3, 7};
>
> // BUG B: int/int happens first -> stores 3.0 instead of 3.5!
> double price = 350 / 100;
>
> // BUG C: narrowing rejected by braces (good!)
> int whole{2.0};   // COMPILE ERROR: narrowing conversion
> ```
>
> **Official C++20 Fixes:** Use parentheses `std::vector<int>(3, 7)` for `(count, value)` constructors; make at least one operand `double` (`cents / 100.0`) before dividing, or keep financial math in integer cents.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** If you owe someone `5` cents, you first write down one minus sign, move the number onto a bigger chalkboard so flipping its sign can never spill off the edge, and then split the plain positive pennies into whole dollars and two-digit cents (`$0.05`). That way you never print goofy prices like `$-1.-5` or forget the minus sign when the dollars are `0`!
>
> - **Simple Rule** → **Engineering Invariant**: Record `is_neg = total_cents < 0`, widen to `long long` before negating to a non-negative magnitude `mag`, and format exact integer `$D.CC` (`[00..99]`) with zero floating-point drift.
> - **What Breaks First** → **Real Failure Mode**: Negating 32-bit `INT_MIN` triggers signed overflow UB, `-105 % 100 == -5` prints negative cents (`$-1.-5`), and testing `dollars < 0` silently drops the minus sign on `-5` cents (`-$0.05`).

Let's design a **Signed Cents-to-Currency Printer** (`print_currency`) that formats positive, zero, and negative refund amounts with zero floating-point drift.

1. **Contract (Inputs, Outputs & Invariant):**
   - **Input:** `int total_cents` (positive, zero, or negative).
   - **Output:** `$D.CC` or `-$D.CC` with exact 2-digit cents `[00..99]`.
   - **Invariant:** No float rounding error; minus sign appears once before `$`, never `$-1.-5`.
2. **Edge-Case Interrogation:**
   - `0` -> `$0.00`; `5` -> `$0.05` (zero-padded, not `$0.5`).
   - `-105`: in C++, `-105 % 100 == -5`! Must take non-negative magnitude first.
   - `-5`: `dollars == 0`, so checking `dollars < 0` misses the sign — MUST check `total_cents < 0`!
   - `INT_MIN`: negating in 32-bit `int` overflows (UB)! Widen to `long long` BEFORE negating.
3. **Plain-English Plan + Hand-Trace Table:**
   - Record `is_neg = total_cents < 0`, widen to `long long`, negate if negative to get `mag`, split `mag / 100` and `mag % 100`, print `'-'` if `is_neg`, then `'$'`, dollars, `'.'`, and zero-padded cents.

| Input | `is_neg` | `mag` (`long long`) | `dollars` | `rem` | Output |
| --- | --- | --- | --- | --- | --- |
| `350` | `false` | `350` | `3` | `50` | `$3.50` |
| `5` | `false` | `5` | `0` | `5` | `$0.05` |
| `-5` | `true` | `5` | `0` | `5` | `-$0.05` |
| `-105` | `true` | `105` | `1` | `5` | `-$1.05` |

4. **Annotated Clean Runnable C++20 Code:**

```cpp
#include <iomanip>
#include <iostream>

void print_currency(int total_cents) {
    const bool is_neg = total_cents < 0;
    // Widen to long long BEFORE negating so even INT_MIN never overflows.
    const long long wide = static_cast<long long>(total_cents);
    const long long mag = is_neg ? -wide : wide;

    if (is_neg) {
        std::cout << '-';
    }
    std::cout << '$' << (mag / 100) << '.'
              << std::setw(2) << std::setfill('0') << (mag % 100) << '\n';
}

int main() {
    print_currency(350);
    print_currency(5);
    print_currency(-5);
    print_currency(-105);
}
// Output:
// $3.50
// $0.05
// -$0.05
// -$1.05
```

5. **Scientific Debugging Habit:** Compile with `-Wall -Wextra -Wconversion`. Whenever a quotient looks unexpectedly rounded down, check the static type of **both** operands before `/` executes.

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Price Tag & Tax Label Calculator** in the split editor!

#### Starter Blueprint

```cpp
#include <iostream>

int main() {
    constexpr int cents{350};
    const auto price = cents / 100.0;
    std::cout << price << '\n';
}
// Output: 3.5
```

- **Level 1 · Core:** Add `constexpr int quantity{4};`, compute `const int total_cents = cents * quantity;`, and print both `total_cents` and `total_cents / 100.0`.
- **Level 2 · Edge-Case Armor:** Add `static_assert(cents >= 0 && quantity > 0);` and format exact `$14.00` using integer quotient and zero-padded remainder (`std::setw(2) << std::setfill('0')`).
- **Level 3 · Senior Engineer Upgrade:** Move `unit_cents` and `tax_bps` (`825` = `8.25%`) into `namespace pricing` and compute exact rounded tax with `long long` math: `(subtotal * tax_bps + 5000) / 10000`.

**Repair exercise**

Preserve the fractional dollar by changing only the divisor so `price` prints `3.5` instead of `3`.

```cpp
#include <iostream>

int main() {
    constexpr int cents{350};
    const auto price = cents / 100;
    std::cout << price << '\n';
}
```

**Target stdout**

```text
3.5
```

**Verify the repair**

```sh
g++ -std=c++20 -pthread -O1 -Wall -Wextra -Wpedantic lab.cpp -o lab
./lab
```

**Solution and reasoning**

Replace `100` with `100.0`. Two `int` operands (`350 / 100`) perform truncating integer division (`3`) BEFORE `auto` deduces the type. Using `100.0` (`double`) promotes `cents` to `350.0` and yields `3.5`.
"""
    return {
        "id": "cpp-01-syntax-init",
        "order": 61,
        "language": "cpp",
        "module": 1,
        "phase": 0,
        "phase_title": "Phase 0 · Complete Syntax Bootcamp",
        "day": 1,
        "sprint_minutes": 45,
        "title": "Modern C++20 initialization, deduction and output",
        "summary": "Master brace initialization, narrowing guards, auto deduction, constexpr invariants, and exact arithmetic without silent truncation.",
        "body_md": body,
        "builtins": [
            {"name": "int x{}", "signature": "T name{};", "summary": "Value-initialize scalars to zero and guard against narrowing conversions."},
            {"name": "auto", "signature": "auto x = expr;", "summary": "Deduce the fixed static value type at compile time (drops top-level const)."},
            {"name": "const", "signature": "const T x{expr};", "summary": "Lock an object against mutation after runtime or compile-time initialization."},
            {"name": "constexpr", "signature": "constexpr T k{expr};", "summary": "Require compile-time constant evaluation for static_assert and array bounds."},
            {"name": "static_assert", "signature": "static_assert(cond, msg);", "summary": "Verify a compile-time invariant and fail compilation cleanly if violated."},
            {"name": "namespace", "signature": "namespace shop { ... }", "summary": "Group declarations under a qualified scope (`shop::unit`) to avoid collisions."},
            {"name": "std::cout", "signature": "std::cout << x << '\\n';", "summary": "Stream formatted output; prefer '\\n' over std::endl to avoid forced flushes."},
        ],
        "starter": starter,
        "syntax_drill": {
            "prompt": "Preserve the fractional dollar by changing only the divisor.",
            "broken_code": broken,
            "expected_stdout": "3.5\n",
        },
        "quiz": [
            {
                "id": "cpp-m01-q1",
                "kind": "predict",
                "question": "What value does `int n{};` initialize `n` to?",
                "options": ["1", "0", "Indeterminate garbage", "A null pointer"],
                "answer": 1,
                "explanation": "Empty braces value-initialize scalar types like `int` to `0`, preventing uninitialized-read Undefined Behavior.",
            },
            {
                "id": "cpp-m01-q2",
                "kind": "bug",
                "question": "Which declaration is rejected by the compiler as a narrowing conversion?",
                "options": ["int x{1}", "double x{1}", "int x{1.0}", "int x{}"],
                "answer": 2,
                "explanation": "Floating-point to integer conversion is always narrowing inside `{...}` list initialization, even for `1.0`.",
            },
            {
                "id": "cpp-m01-q3",
                "kind": "concept",
                "question": "In modern C++20, what type does `auto x{5};` deduce?",
                "options": ["double", "std::initializer_list<int>", "int&", "int"],
                "answer": 3,
                "explanation": "Direct-list initialization with one element (`auto x{5}`) deduces `int`; copy-list (`auto x = {5}`) deduces `std::initializer_list<int>`.",
            },
            {
                "id": "cpp-m01-q4",
                "kind": "concept",
                "question": "Which declaration guarantees constant evaluation at compile time?",
                "options": ["constexpr int k = expr;", "const int k = expr;", "auto k = expr;", "int k{expr};"],
                "answer": 0,
                "explanation": "`constexpr` enforces compile-time constant initialization, whereas `const` allows runtime initializers.",
            },
            {
                "id": "cpp-m01-q5",
                "kind": "predict",
                "question": "What value does `const auto price = 350 / 100;` compute?",
                "options": ["3.5", "3", "4", "0"],
                "answer": 1,
                "explanation": "Both operands are `int`, so integer division truncates toward zero and produces `int(3)`. Use `100.0` to promote to `double`.",
            },
        ],
    }


def ch02():
    starter = r"""#include <compare>
#include <iostream>
#include <utility>
#include <vector>

int main() {
    std::vector<std::pair<int, int>> rounds{{3, 1}, {2, 2}, {0, 4}};
    for (const auto& [a, b] : rounds) {
        if (auto cmp = a <=> b; cmp > 0) {
            std::cout << 'W';
        } else {
            switch (int(cmp == 0)) {
            case 1: std::cout << 'D'; break;
            default: std::cout << 'L';
            }
        }
    }
    std::cout << '\n';
}
// Output: WDL
"""
    broken = r"""#include <compare>
#include <iostream>
#include <utility>
#include <vector>

int main() {
    std::vector<std::pair<int, int>> rounds{{3, 1}, {2, 2}, {0, 4}};
    for (const auto& [a, b] : rounds) {
        if (auto cmp = a <=> b; cmp >= 0) {
            std::cout << 'W';
        } else {
            switch (int(cmp == 0)) {
            case 1: std::cout << 'D'; break;
            default: std::cout << 'L';
            }
        }
    }
    std::cout << '\n';
}
"""
    body = r"""### 1. The Big Picture & Mental Model (From Zero)

Every real program must **make decisions** (`if`, `switch`) and **repeat work over data** (`for`, `while`). Old C control flow leaked temporary variables across whole functions and relied on fragile manual index loops (`for (int i = 0; i < n; ++i)`).

Modern **C++20** upgrades control flow with four clean tools. Picture each with an everyday analogy:

1. **`if (init; cond)` & `switch (init; cond)` — The Clean Prep Bowl:**
   When you crack an egg into a small bowl to inspect it, you wash that bowl right after — you don't leave it cluttering the counter all night!
   Writing `if (int delta = a - b; delta == 0)` scopes `delta` strictly to the condition, the `if` branch, and the `else` branch. After the `if/else` ends, `delta` disappears — zero stale-variable bugs!
2. **Range-Based `for` — The Conveyor Belt Scanner:**
   Instead of juggling raw indices, write `for (const auto& item : items)`. Each item glides past your scanner:
   - `for (auto x : v)` **photocopies** each item (edits affect only the copy).
   - `for (auto& x : v)` grabs the **live element** to edit in place.
   - `for (const auto& x : v)` **peeks without copying** and blocks accidental edits — your default choice!
3. **Structured Bindings (`const auto& [a, b] = pair;`) — Unpacking a Labeled Box:**
   Instead of cryptic `p.first` and `p.second`, unpack pairs, tuples, or aggregates into meaningful names `a` and `b` right in the loop header or declaration.
4. **C++20 Three-Way Spaceship Operator (`a <=> b`) — The Referee Whistle:**
   Ask the referee **once** how `a` and `b` relate:
   - For integers, `<=>` returns **`std::strong_ordering`** (`less`, `equal`, `greater`), tested cleanly against `0` (`cmp < 0`, `cmp == 0`, `cmp > 0`).
   - For `double`/`float`, IEEE-754 **`NaN`** ("Not a Number") is neither less, equal, nor greater than anything! So `double <=> double` returns **`std::partial_ordering`**, which includes `std::partial_ordering::unordered`.

---

### 2. Under the Hood: Stack, Heap, Layout & Compiler Desugaring

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Before walking down a row of toy boxes, the compiler puts a chalk mark right past the last box and never moves that chalk mark while you walk, and for each box it pulls out a tiny scratchpad that gets tossed in the trash as soon as that turn's decision ends. When comparing two scores, normal whole numbers always have a clear winner or tie, while broken decimal numbers (`NaN`) make the referee throw up their hands and say "uncomparable"!
>
> - **Fixed chalk mark at the end of the row** → **Range-`for` cached `__end` (`auto __end = __r.end()`)**: The compiler desugars range-`for` by caching `end()` once up front, which is why mutating (`push_back`) the vector mid-loop breaks iteration.
> - **Scratchpad tossed after one turn** → **Scoped `if`-initializer (`auto cmp = a <=> b`)**: Desugaring wraps `cmp` in an inner `{ ... }` block so `cmp` is destroyed immediately when the `if`/`else` finishes.
> - **Clear winner vs referee shrugging at `NaN`** → **`std::strong_ordering` vs `std::partial_ordering`**: Integer `<=>` yields only `< 0`, `== 0`, or `> 0`, whereas `double <=> double` adds `std::partial_ordering::unordered` for `NaN`.

Watch how the compiler desugars range-`for`, structured bindings, and `if`-initializers with **zero hidden runtime cost**:

```text
YOUR C++20 CODE                           COMPILER DESUGARING
---------------------------------------   --------------------------------------------
for (const auto& [a, b] : rounds) {       {
    if (auto cmp = a <=> b; cmp > 0) {        auto&& __r = rounds;
        std::cout << 'W';                     auto __it  = __r.begin();
    } else { ... }                            auto __end = __r.end();  // CACHED ONCE!
}                                             for (; __it != __end; ++__it) {
                                                  const auto& __e = *__it;
                                                  // a -> __e.first, b -> __e.second
                                                  {
                                                      auto cmp = a <=> b;
                                                      if (cmp > 0) { ... } else { ... }
                                                  } // <-- cmp destroyed right here!
                                              }
                                          }
```

Notice `auto __end = __r.end(); // CACHED ONCE!` — that single line explains why calling `rounds.push_back(...)` inside a range-`for` breaks iteration even when capacity exists!

```text
  int    a <=> b  --> std::strong_ordering  :  < 0 (less) | == 0 (equal) | > 0 (greater)
  double x <=> y  --> std::partial_ordering :  < 0 | == 0 | > 0 | unordered (NaN!)
```

**Line-by-Line Hand-Trace Table** (tracing `rounds{{3, 1}, {2, 2}, {0, 4}}`):

| Step | Pair `{a, b}` | `cmp = a <=> b` | Branch Executed | `std::cout` |
| --- | --- | --- | --- | --- |
| 1 | `{3, 1}` | `greater` (`> 0`) | `if` branch -> prints `'W'` | `"W"` |
| 2 | `{2, 2}` | `equal` (`== 0`) | `else` -> `switch(1)` -> `case 1` prints `'D'`, `break` exits switch | `"WD"` |
| 3 | `{0, 4}` | `less` (`< 0`) | `else` -> `switch(0)` -> `default` prints `'L'` | `"WDL"` |
| 4 | Done | `__it == __end` | Exits loop, prints `'\n'` | `"WDL\n"` |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Scoped `if`/`switch` Initializers & `[[fallthrough]]`

```cpp
#include <iostream>

int main() {
    if (int delta = 4 - 4; delta == 0) {
        std::cout << "draw ";
    } else {
        std::cout << "delta=" << delta << ' ';
    }

    int tier{2};
    switch (int bonus = tier * 10; tier) {
    case 3:
        bonus += 50;
        [[fallthrough]];   // Documents deliberate fallthrough (silences -Wimplicit-fallthrough)
    case 2:
        bonus += 20;
        std::cout << "bonus=" << bonus << '\n';
        break;
    default:
        std::cout << "bonus=" << bonus << '\n';
        break;
    }
}
// Output: draw bonus=40
```

- **Try This Experiment:** Change `int tier{2};` to `int tier{3};` and verify `bonus` prints `100` (`30 + 50 + 20`).

#### Walkthrough 2 (Subtle Twist): Structured Bindings — Copy vs Live Alias

```cpp
#include <iostream>
#include <utility>
#include <vector>

int main() {
    std::pair<int, int> p{2, 5};
    auto [copy_a, copy_b] = p;       // Copies p; edits stay local!
    copy_a += copy_b;                // copy_a = 7, p.first stays 2

    auto& [ref_a, ref_b] = p;        // Aliases p directly!
    ref_a += 10;                     // Mutates p.first to 12

    std::vector<int> nums{1, 2, 3};
    int copy_sum{0};
    for (auto x : nums) { x *= 10; copy_sum += x; }  // Edits copies; nums stays {1,2,3}!
    for (auto& x : nums) { x *= 10; }                // Edits live elements -> {10,20,30}!

    std::cout << p.first << ' ' << copy_a << " copy_sum=" << copy_sum << " |";
    for (const auto& x : nums) {
        std::cout << ' ' << x;
    }
    std::cout << '\n';
}
// Output: 12 7 copy_sum=60 | 10 20 30
```

- **Try This Experiment:** Change `auto& [ref_a, ref_b] = p;` to `const auto& [ref_a, ref_b] = p;` and watch the compiler immediately forbid `ref_a += 10;`.

#### Walkthrough 3 (Production): Catching `NaN` Cleanly With `std::partial_ordering`

A naive `if (r > limit) ... else ...` silently classifies `NaN` as "safe" because `NaN > limit` is `false`! C++20 `<=>` surfaces `unordered` explicitly:

```cpp
#include <compare>
#include <iostream>
#include <limits>
#include <vector>

int main() {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double target{50.0};
    const std::vector<double> readings{45.0, 50.0, 62.5, nan};

    for (std::size_t i = 0; i < readings.size(); ++i) {
        if (i > 0) std::cout << ' ';
        if (auto cmp = readings[i] <=> target; cmp == std::partial_ordering::unordered) {
            std::cout << "ERR";
        } else if (cmp > 0) {
            std::cout << "HIGH";
        } else if (cmp < 0) {
            std::cout << "LOW";
        } else {
            std::cout << "OK";
        }
    }
    std::cout << '\n';
}
// Output: LOW OK HIGH ERR
```

- **Try This Experiment:** Notice for `nan`, `cmp < 0`, `cmp == 0`, and `cmp > 0` are ALL `false` — confirm why checking `unordered` explicitly prevents `NaN` from slipping into an `else` branch!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Loop Binding | Copies Element? | Mutates Container? | Best Use |
| --- | --- | --- | --- |
| `for (auto x : v)` | Yes | No | Cheap scalars when you want an independent local copy. |
| `for (const auto& x : v)` | **No** | No (enforced) | **Default** for strings, pairs, structs, and generic code. |
| `for (auto& x : v)` | **No** | **Yes** | In-place mutation of live elements. |
| `for (const auto& [a, b] : v)` | **No** | No | Unpacking pairs/structs cleanly without `first`/`second`. |

| `<compare>` Category | Example Types | Supports `unordered`? | Equivalent == Identical? |
| --- | --- | --- | --- |
| `std::strong_ordering` | `int`, `std::string` | No | Yes |
| `std::weak_ordering` | Case-insensitive strings | No | No (`"Hi"` equiv `"hi"`) |
| `std::partial_ordering` | `float`, `double` | **Yes (`NaN`)** | No (`-0.0` equiv `+0.0`) |

> **Famous Trap + Official Fix — Vector Mutation in Range-`for` & Unbraced `case` Declarations**
>
> **Trap A (Push-Back Inside Range-`for`):** Range-`for` caches `v.end()` once upfront — appending during traversal invalidates `__end` (and reallocating invalidates `__begin`), causing **Undefined Behavior**!
> **Trap B (Variable Inside `case` Without Braces):** Declaring `int tmp = 1;` directly inside a `case:` fails to compile because another `case:` can jump past its initialization.
>
> ```text
> // BUG A: UB! push_back invalidates cached __end (even with spare capacity!)
> for (int x : v) { if (x > 0) v.push_back(x * 2); }
>
> // BUG B: Compile error — jump bypasses initialization of `tmp`
> switch (n) { case 1: int tmp = 1; break; case 2: break; }
> ```
>
> **Official C++20 Fixes:** Collect additions in a separate vector and append afterward (or snapshot `const auto n = v.size();` and loop by index `0..n-1`). Always wrap `case` blocks that declare locals in `{ ... }`.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** When checking game scorecards, you must look for the big red "STOP THE TOURNAMENT" card (`{-999, -999}`) before you toss out ordinary smudged negative cards (`< 0`). Otherwise, your "skip bad cards" rule will accidentally throw the red STOP card in the trash and keep counting games after the tournament was supposed to end!
>
> - **Simple Rule** → **Engineering Invariant**: Test the specific abort sentinel `{-999, -999}` (`break`) strictly before the broad negative-score guard (`continue`), guaranteeing `W + D + L + skip` equals the exact rounds processed before any abort.
> - **What Breaks First** → **Real Failure Mode**: Checking `a < 0 || b < 0` first swallows `{-999, -999}` via `continue`, silently skipping the abort and misclassifying trailing rounds (or `>=` vs `>` merging draws into wins).

Let's design a **Tournament Match Auditor** that classifies `(home, away)` rounds, skips corrupt negative scores (`continue`), aborts on sentinel `{-999, -999}` (`break`), and audits Win/Draw/Loss totals.

1. **Contract (Inputs, Outputs & Invariant):**
   - **Input:** `std::vector<std::pair<int, int>> rounds`.
   - **Output:** `W`, `D`, `L`, `skip`, and `aborted`.
   - **Invariant:** `W + D + L + skip` equals exact rounds processed prior to any abort sentinel.
2. **Edge-Case Interrogation:**
   - Empty `rounds` -> all zeros, no crash.
   - Sentinel `{-999, -999}` MUST be tested **BEFORE** `a < 0 || b < 0`, otherwise `continue` swallows the abort!
   - `{0, 0}` is a valid draw (only `< 0` is invalid); `{3, -1}` (one negative) is still invalid.
3. **Plain-English Plan + Hand-Trace Table:**
   - Iterate `const auto& [a, b] : rounds`. Check sentinel -> `aborted = true; break;`. Check `< 0` -> `++skipped; continue;`. Classify once with `if (auto cmp = a <=> b; cmp > 0)`.

| Round | `{a, b}` | Sentinel? | Negative? | `a <=> b` | `(W, D, L, Skip)` |
| --- | --- | --- | --- | --- | --- |
| 0 | `{3, 1}` | No | No | `greater` | `(1, 0, 0, 0)` |
| 1 | `{-1, 2}` | No | Yes (`continue`) | skipped | `(1, 0, 0, 1)` |
| 2 | `{0, 0}` | No | No | `equal` | `(1, 1, 0, 1)` |
| 3 | `{1, 4}` | No | No | `less` | `(1, 1, 1, 1)` |
| 4 | `{-999, -999}` | Yes (`break`) | — | stops | `(1, 1, 1, 1)`, `aborted=1` |

4. **Annotated Clean Runnable C++20 Code:**

```cpp
#include <compare>
#include <iostream>
#include <utility>
#include <vector>

int main() {
    const std::vector<std::pair<int, int>> rounds{
        {3, 1}, {-1, 2}, {0, 0}, {1, 4}, {-999, -999}, {9, 0}
    };

    int wins{}, draws{}, losses{}, skipped{};
    bool aborted{false};

    for (const auto& [a, b] : rounds) {
        if (a == -999 && b == -999) {       // Specific sentinel checked FIRST!
            aborted = true;
            break;
        }
        if (a < 0 || b < 0) {               // Broad negative guard checked SECOND!
            ++skipped;
            continue;
        }
        if (auto cmp = a <=> b; cmp > 0) {
            ++wins;
        } else if (cmp == 0) {
            ++draws;
        } else {
            ++losses;
        }
    }

    std::cout << "W=" << wins << " D=" << draws << " L=" << losses
              << " skip=" << skipped << " aborted=" << aborted << '\n';
}
// Output: W=1 D=1 L=1 skip=1 aborted=1
```

5. **Scientific Debugging Habit:** Trace boundary cases (`a == b`, `0`, negatives, and condition priority order) on paper first — most branch bugs are `>=` vs `>` or checking a broad filter before a specific sentinel.

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Match Scoreboard Classifier** in the split editor!

#### Starter Blueprint

```cpp
#include <compare>
#include <iostream>
#include <utility>
#include <vector>

int main() {
    std::vector<std::pair<int, int>> rounds{{3, 1}, {2, 2}, {0, 4}};
    for (const auto& [a, b] : rounds) {
        if (auto cmp = a <=> b; cmp > 0) {
            std::cout << 'W';
        } else {
            switch (int(cmp == 0)) {
            case 1: std::cout << 'D'; break;
            default: std::cout << 'L';
            }
        }
    }
    std::cout << '\n';
}
// Output: WDL
```

- **Level 1 · Core:** Accumulate league points (`W = 3`, `D = 1`, `L = 0`) and print `Points: 4` on the second line.
- **Level 2 · Edge-Case Armor:** Skip any corrupted round with `a < 0 || b < 0` using `continue` and print a skipped counter.
- **Level 3 · Senior Engineer Upgrade:** Add a `double` tie-breaker comparison using `std::partial_ordering`, explicitly printing `"INVALID"` when a rating is `quiet_NaN()`.

**Repair exercise**

Give draws their own branch without counting them as wins so the output is `WDL` instead of `WWL`.

```cpp
#include <compare>
#include <iostream>
#include <utility>
#include <vector>

int main() {
    std::vector<std::pair<int, int>> rounds{{3, 1}, {2, 2}, {0, 4}};
    for (const auto& [a, b] : rounds) {
        if (auto cmp = a <=> b; cmp >= 0) {
            std::cout << 'W';
        } else {
            switch (int(cmp == 0)) {
            case 1: std::cout << 'D'; break;
            default: std::cout << 'L';
            }
        }
    }
    std::cout << '\n';
}
```

**Target stdout**

```text
WDL
```

**Verify the repair**

```sh
g++ -std=c++20 -pthread -O1 -Wall -Wextra -Wpedantic lab.cpp -o lab
./lab
```

**Solution and reasoning**

Replace `cmp >= 0` with `cmp > 0`. Equality produces `cmp == 0`, so `cmp >= 0` mistakenly treats draws as wins (`W`), making the `case 1` draw branch unreachable. Strict `cmp > 0` routes draws to `else` cleanly.
"""
    return {
        "id": "cpp-02-syntax-control",
        "order": 62,
        "language": "cpp",
        "module": 2,
        "phase": 0,
        "phase_title": "Phase 0 · Complete Syntax Bootcamp",
        "day": 1,
        "sprint_minutes": 45,
        "title": "Scoped decisions, range loops and three-way comparison",
        "summary": "Scope temporary state with if/switch initializers, iterate cleanly with structured bindings, and classify orderings with C++20 <=>.",
        "body_md": body,
        "builtins": [
            {"name": "if (init; cond)", "signature": "if (auto x = f(); x > 0)", "summary": "Scope a temporary decision variable strictly to the if and else branches."},
            {"name": "switch + [[fallthrough]]", "signature": "switch (init; val) { ... }", "summary": "Dispatch on integral/enum values; document deliberate fallthrough with [[fallthrough]];."},
            {"name": "break / continue", "signature": "break; / continue;", "summary": "Exit the innermost loop/switch (`break`) or skip to the next iteration (`continue`)."},
            {"name": "for (const auto& x : r)", "signature": "for (const auto& x : range)", "summary": "Walk a range without copying elements or managing raw indices."},
            {"name": "Structured bindings", "signature": "const auto& [a, b] = pair;", "summary": "Unpack pairs, tuples, or aggregates into readable named aliases or copies."},
            {"name": "operator<=>", "signature": "auto cmp = a <=> b;", "summary": "C++20 spaceship operator returning an ordering category tested against 0."},
            {"name": "std::partial_ordering", "signature": "cmp == std::partial_ordering::unordered", "summary": "Floating-point ordering category that safely represents IEEE-754 NaN comparisons."},
        ],
        "starter": starter,
        "syntax_drill": {
            "prompt": "Give draws their own branch without counting them as wins.",
            "broken_code": broken,
            "expected_stdout": "WDL\n",
        },
        "quiz": [
            {
                "id": "cpp-m02-q1",
                "kind": "predict",
                "question": "Which comparison against zero holds true for `(2 <=> 5)`?",
                "options": ["> 0", "== 0", "< 0", "unordered"],
                "answer": 2,
                "explanation": "Two is strictly less than five, so `(2 <=> 5)` yields `std::strong_ordering::less`, which compares `< 0`.",
            },
            {
                "id": "cpp-m02-q2",
                "kind": "concept",
                "question": "Where is a variable declared in an `if (int x = f(); x > 0)` initializer visible?",
                "options": ["Only in the `then` branch", "Only in the `else` branch", "Across the entire enclosing function", "In the condition, the `then` branch, and the `else` branch"],
                "answer": 3,
                "explanation": "An `if`-initializer stays in scope across the condition and both branches, then is destroyed immediately after the statement.",
            },
            {
                "id": "cpp-m02-q3",
                "kind": "bug",
                "question": "Which range-`for` declaration edits only a local copy, leaving a `std::vector<int>` unchanged?",
                "options": ["auto x", "auto& x", "int& x", "auto&& x"],
                "answer": 0,
                "explanation": "`auto x` copies each `int` into a fresh local variable per iteration; use `auto& x` to mutate elements in place.",
            },
            {
                "id": "cpp-m02-q4",
                "kind": "concept",
                "question": "Which C++ attribute marks deliberate continuation from one `switch` case into the next?",
                "options": ["continue;", "[[fallthrough]];", "break;", "return;"],
                "answer": 1,
                "explanation": "`[[fallthrough]];` documents intentional case continuation and suppresses compiler fallthrough warnings.",
            },
            {
                "id": "cpp-m02-q5",
                "kind": "bug",
                "question": "When `auto cmp = a <=> b;`, which condition mistakenly treats ties as wins?",
                "options": ["cmp > 0", "cmp < 0", "cmp >= 0", "cmp != 0"],
                "answer": 2,
                "explanation": "Equality yields `cmp == 0`, so `cmp >= 0` accepts both wins and ties; strict `cmp > 0` matches wins only.",
            },
        ],
    }
