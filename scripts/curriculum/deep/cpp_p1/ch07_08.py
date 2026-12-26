"""Deep C++20 Chapters 7 and 8: Borrowed Views (string_view/span) and Associative Containers."""


def ch07():
    starter = r"""#include <iostream>
#include <span>
#include <string>
#include <string_view>

int main() {
    std::string label{"cpu:42"};
    std::string_view key = std::string_view{label}.substr(0, 3);
    int data[]{1, 4, 5};
    std::span<int> values{data};
    for (int& n : values.subspan(1)) {
        n *= 2;
    }
    std::cout << key << ' ' << data[1] << ' ' << data[2] << '\n';
}
// Output: cpu 8 10
"""
    broken = r"""#include <iostream>
#include <span>
#include <string>
#include <string_view>

int main() {
    std::string label{"cpu:42"};
    std::string_view key = std::string_view{label}.substr(0, 3);
    int data[]{1, 4, 5};
    std::span<const int> values{data};
    for (int& n : values.subspan(1)) {
        n *= 2;
    }
    std::cout << key << ' ' << data[1] << ' ' << data[2] << '\n';
}
"""
    body = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine reading a 500-page manual and wanting to highlight `"cpu"` for a helper function. Would you print a whole new booklet containing just `"cpu"` and throw it away two milliseconds later?

Yet that is what old C++ did whenever you called `std::string::substr()` or passed a literal `"cpu:42"` to `const std::string&`! Modern **C++17/C++20** eliminates that waste with two zero-allocation **non-owning views**: **`std::string_view`** (read-only text) and **`std::span<T>`** (contiguous elements).

1. **`std::string_view` — A Transparent Plastic Ruler Held Over Existing Text:**
   It owns ZERO memory — just two numbers (`{data_ptr, size}` = 16 bytes, passed **by value**!). Sliding the ruler (`substr(0, 3)`, `remove_prefix(4)`) takes **O(1) time and ZERO heap allocations**!
2. **`std::span<T>` (C++20) — A Highlighter Window Bracket Over Contiguous Lockers:**
   Replaces error-prone `(int* ptr, std::size_t n)` pairs with ONE range-`for`-ready view over a **C array**, **`std::array`**, OR **`std::vector`** — no templates, no copies!
   - `std::span<int>`: mutates underlying elements in place.
   - `std::span<const int>`: read-only view (compiler blocks edits).
   - `std::span<int, 3>`: static extent baked into the type (8 bytes!).
3. **Small String Optimization (SSO):**
   An owning `std::string` always appends `'\0'`. Most standard libraries keep short strings inline inside the `std::string` object (SSO), **but C++20 mandates no specific byte threshold**, and moving an SSO string copies its inline bytes to a **new address** — invalidating views into it!
4. **Golden Rule of Views:** The **owner MUST outlive every view** (and never reallocate while viewed!).

---

### 2. Under the Hood: Stack, Heap, Layout & Compiler Desugaring

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Both `string_view` and `span` are just two-finger window frames held over someone else's letters or blocks — they never copy a single byte, and a `string_view` slice does NOT stick a stop-sign (`'\0'`) after its last letter. If you hold your window frame over a disposable scratch copy (`label.substr(...)`) that gets thrown out at the semicolon, your frame is left staring at trash!
>
> - **Two-finger window with no stop-sign at the edge** → **`std::string_view` `{ptr, len}` without `'\0'`**: `key = {&label[0], 3}` reads `"cpu"` via `len`, whereas C APIs like `printf("%s", key.data())` ignore `len` and overprint `"cpu:42"`.
> - **Writable bracket directly over the real blocks** → **`std::span<int>::subspan(1)`**: Borrowing `{&data[1], 2}` lets `for (int& n : ...)` double `data[1]` and `data[2]` in place with zero copies.
> - **Framing a paper that gets shredded at `;`** → **Dangling temporary owner**: `label.substr(0, 3)` returns a temporary `std::string` destroyed at `;`, whereas `std::string_view{label}.substr(0, 3)` safely borrows `label`'s live buffer.

Inspect the memory layout of BOTH views and why `owner.substr()` dangles:

```text
1) std::string_view OVER std::string label{"cpu:42"}
   index:    0   1   2   3   4   5    6
   bytes:   [c] [p] [u] [:] [4] [2] ['\0']
             ^           ^
   key = { &label[0], len=3 }   --> prints "cpu" (NO '\0' at index 3!)
   val = { &label[4], len=2 }   --> prints "42"
   WARNING: std::cout << key uses len (3); printf("%s", key.data()) overprints "cpu:42"!

2) std::span<int> OVER int data[]{1, 4, 5}
   BEFORE: [ 1 ] [ 4 ] [ 5 ]    values.subspan(1) = { &data[1], count=2 }
   AFTER:  [ 1 ] [ 8 ] [ 10 ]   (loop mutates data[1..2] directly in place!)

3) DANGLING TEMPORARY TRAP
   DANGER: std::string_view bad  = label.substr(0, 3);                    // Temporary std::string dies at ';'!
   SAFE:   std::string_view good = std::string_view{label}.substr(0, 3);  // Points directly into `label`!
```

**Line-by-Line Hand-Trace Table** (tracing the starter program):

| Step | Line | Owner Storage | View `{ptr, len}` | Why |
| --- | --- | --- | --- | --- |
| 1 | `std::string label{"cpu:42"};` | `"cpu:42\0"` | — | Owner stays alive for all of `main()`. |
| 2 | `key = std::string_view{label}.substr(0, 3);` | unchanged | `{&label[0], 3}` | Slices view directly over `label` (0 heap allocs). |
| 3 | `int data[]{1, 4, 5};` | `[1, 4, 5]` | — | Contiguous stack array. |
| 4 | `std::span<int> values{data};` | `[1, 4, 5]` | `{&data[0], 3}` | Writable view (`int`, not `const int`). |
| 5 | `for (int& n : values.subspan(1)) n *= 2;` | **`[1, 8, 10]`** | `{&data[1], 2}` | Doubles `data[1]` and `data[2]` in place! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Zero-Allocation Text Slicing (`substr` & `remove_prefix`)

```cpp
#include <iostream>
#include <string_view>

void split_once(std::string_view line) {
    const auto sep = line.find(':');
    if (sep == std::string_view::npos) {
        std::cout << "raw=" << line << '\n';
        return;
    }
    const std::string_view key = line.substr(0, sep);
    line.remove_prefix(sep + 1);
    std::cout << "key=" << key << " val=" << line << '\n';
}

int main() {
    split_once("cpu:42");              // Literal has static storage duration -> safe!
    std::string_view raw{"mem:88"};
    auto head = raw.substr(0, 3);
    raw.remove_prefix(4);
    std::cout << head << ' ' << raw << '\n';
}
// Output:
// key=cpu val=42
// mem 88
```

- **Try This Experiment:** Call `split_once("no-colon");` and watch the `npos` check prevent out-of-bounds slicing!

#### Walkthrough 2 (Subtle Twist): `const std::span<int>` vs `std::span<const int>`

```cpp
#include <array>
#include <iostream>
#include <span>
#include <vector>

int sum_view(std::span<const int> items) {   // Accepts C-array, std::array, AND std::vector!
    int total{0};
    for (int x : items) total += x;
    return total;
}

int main() {
    int c_arr[]{1, 2, 3};
    std::array<int, 3> std_arr{4, 5, 6};
    std::vector<int> vec{7, 8, 9};

    // `const std::span<int>` freezes the view handle, NOT the elements!
    const std::span<int> all{c_arr};
    all.subspan(1, 1)[0] = 9;                // Mutates c_arr[1] -> 9!

    std::cout << c_arr[1] << " | sums: "
              << sum_view(c_arr) << ' ' << sum_view(std_arr) << ' ' << sum_view(vec) << '\n';
}
// Output: 9 | sums: 13 15 24
```

- **Try This Experiment:** Change `const std::span<int> all{c_arr};` to `std::span<const int> all{c_arr};` and confirm the compiler immediately rejects `all.subspan(1, 1)[0] = 9;`.

#### Walkthrough 3 (Production): Overflow-Safe `subspan` Windowing

In C++20, validate `offset <= src.size()` FIRST, then compare `count` against `src.size() - offset` (never `offset + count`, which can overflow unsigned `std::size_t`!):

```cpp
#include <cstddef>
#include <iostream>
#include <span>
#include <vector>

std::span<const int> safe_window(std::span<const int> src,
                                 std::size_t offset,
                                 std::size_t count) {
    if (offset >= src.size()) return {};
    const std::size_t remaining = src.size() - offset;
    return src.subspan(offset, count < remaining ? count : remaining);
}

int main() {
    const std::vector<int> metrics{10, 20, 30, 40, 50};
    for (int x : safe_window(metrics, 2, 100)) {
        std::cout << x << ' ';
    }
    std::cout << "| empty=" << safe_window(metrics, 99, 5).empty() << '\n';
}
// Output: 30 40 50 | empty=1
```

- **Try This Experiment:** Pass `std::size_t(-1)` (`SIZE_MAX`) as `count` — notice subtraction `src.size() - offset` never wraps around!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Type | Owns Bytes? | Allocates? | Null-Terminated? | Mutates Elements? | Pass By |
| --- | --- | --- | --- | --- | --- |
| `std::string` | **Yes** | Above SSO | **Yes** | Yes | `const std::string&` |
| `std::string_view` | **No** | **Never** | **NO (Trap!)** | No | **Value** (16 B) |
| `const char*` | No | Never | Expected | No | Value (loses length) |
| `std::span<T>` | **No** | **Never** | N/A | **Yes** | **Value** (16 B) |
| `std::span<const T>` | **No** | **Never** | N/A | **No** | **Value** (16 B) |
| `std::span<T, N>` | **No** | **Never** | N/A | Yes (fixed `N`) | **Value** (8 B) |

> **Famous Trap + Official Fix — Dangling Views, C-String Overprints & Vector Reallocation**
>
> **Trap A (Temporary Owner):** `std::string_view v = owner.substr(0, 3);` borrows a temporary `std::string` that dies at `;` (UB!).
> **Trap B (Returning Local View):** Returning `string_view` to a local `std::string` dangles immediately!
> **Trap C (Missing `'\0'`):** Passing a slice's `sv.data()` to `printf("%s", ...)` reads past `sv.size()`!
> **Trap D (Stale `span`):** Reallocating a `std::vector` invalidates every `std::span` viewing it!
>
> ```text
> // BUG A: Dangling view of temporary std::string!
> std::string_view bad = owner.substr(0, 3);
>
> // BUG B: Dangling view of destroyed local!
> std::string_view broken_tag(int id) { std::string s = "job-" + std::to_string(id); return s; }
>
> // BUG C: C string printer ignores length and overprints "cpu:42"!
> // std::printf("%s\n", std::string_view{"cpu:42"}.substr(0, 3).data());
> ```
>
> **Official C++20 Fixes:** Slice via `std::string_view{owner}.substr(0, 3)` while keeping `owner` alive; return owning `std::string` when constructing new text; rebuild spans after reallocation; print with `std::cout << sv`.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** To split `"  timeout = 30  "` without copying a single letter, slide your fingers inward from both ends to skip spaces — always checking that at least one letter is still between your fingers before peeking — and split on the very first `=` so extra `=` signs stay inside the value!
>
> - **Simple Rule** → **Engineering Invariant**: Returned `key` and `value` `std::string_view`s borrow directly from `line` (zero heap allocations), `trim_spaces` checks `!sv.empty()` before `front()`/`back()`, and `ok == true` guarantees a non-empty `key`.
> - **What Breaks First** → **Real Failure Mode**: Calling `sv.front()` or `sv.back()` on an empty or all-spaces string triggers UB, and skipping the `npos` or `key.empty()` guards lets malformed lines (`"bad"`, `" = 42"`) produce bogus pairs.

Let's design a **Zero-Allocation `key=value` Config Line Parser** (`parse_kv`) trimming spaces and splitting `"  timeout = 30  "` with ZERO heap allocations!

1. **Contract (Inputs, Outputs & Lifetime Invariant):**
   - **Input:** `std::string_view line`.
   - **Output:** `struct KvPair { std::string_view key, value; bool ok{false}; };`.
   - **Lifetime Invariant:** Returned views point inside `line`'s backing storage — zero allocations, valid while caller keeps backing storage alive.
2. **Edge-Case Interrogation:**
   - Empty or all-spaces string -> ALWAYS check `!sv.empty()` before `front()`/`back()` (calling `front()` on empty view is UB!).
   - Missing `'='` or empty key (`" = 42"`) -> return `{ok = false}`.
   - Value containing `'='` (`"url=a=b"`) -> `find('=')` splits on the **first** `'='`, preserving `"a=b"`.
3. **Plain-English Plan + Hand-Trace Table:**
   - Write `trim_spaces(sv)` using `remove_prefix(1)` / `remove_suffix(1)`. Find `'='`, trim both halves, reject if `key.empty()`.

| Input | `pos` | Trimmed `key` | Trimmed `value` | `ok` |
| --- | --- | --- | --- | --- |
| `"  timeout = 30  "` | `10` | `"timeout"` | `"30"` | `true` |
| `"url=a=b"` | `3` | `"url"` | `"a=b"` | `true` |
| `"  = 42"` | `2` | `""` | `"42"` | **`false`** |
| `"bad"` | `npos` | `""` | `""` | **`false`** |

4. **Annotated Clean Runnable C++20 Code:**

```cpp
#include <iostream>
#include <string_view>

struct KvPair {
    std::string_view key;
    std::string_view value;
    bool ok{false};
};

std::string_view trim_spaces(std::string_view sv) {
    while (!sv.empty() && sv.front() == ' ') sv.remove_prefix(1);
    while (!sv.empty() && sv.back() == ' ') sv.remove_suffix(1);
    return sv;
}

KvPair parse_kv(std::string_view line) {
    const auto pos = line.find('=');
    if (pos == std::string_view::npos) return {};
    const auto key = trim_spaces(line.substr(0, pos));
    const auto val = trim_spaces(line.substr(pos + 1));
    if (key.empty()) return {};
    return {key, val, true};
}

int main() {
    bool first{true};
    for (std::string_view sample : {"  timeout = 30  ", "url=a=b", "  = 42", "bad"}) {
        if (!first) std::cout << ' ';
        first = false;
        const auto [k, v, ok] = parse_kv(sample);
        if (ok) std::cout << '[' << k << "]->[" << v << ']';
        else std::cout << "INVALID";
    }
    std::cout << '\n';
}
// Output: [timeout]->[30] [url]->[a=b] INVALID INVALID
```

5. **Scientific Debugging Habit:** For every `string_view` or `span`, point directly at its **owning object** and confirm: *"Does that owner outlive this view and avoid reallocation?"*

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Zero-Copy Label & Buffer Window Processor** in the split editor!

#### Starter Blueprint

```cpp
#include <iostream>
#include <span>
#include <string>
#include <string_view>

int main() {
    std::string label{"cpu:42"};
    std::string_view key = std::string_view{label}.substr(0, 3);
    int data[]{1, 4, 5};
    std::span<int> values{data};
    for (int& n : values.subspan(1)) {
        n *= 2;
    }
    std::cout << key << ' ' << data[1] << ' ' << data[2] << '\n';
}
// Output: cpu 8 10
```

- **Level 1 · Core:** Extract both `key` and `val` dynamically using `find(':')` and `remove_prefix` so `"memory:128"` parses without hardcoded index `3`.
- **Level 2 · Edge-Case Armor:** Add `void scale_tail(std::span<int> s, std::size_t start, int factor)` checking `if (start >= s.size()) return;` before calling `subspan`.
- **Level 3 · Senior Engineer Upgrade:** Add `int sum_first_two(std::span<const int, 2> pair)` using static extent (`values.first<2>()`) so the compiler checks length at compile time!

**Repair exercise**

Borrow writable integers through `values` so the existing loop doubles `data[1]` and `data[2]` (target stdout `cpu 8 10`).

```cpp
#include <iostream>
#include <span>
#include <string>
#include <string_view>

int main() {
    std::string label{"cpu:42"};
    std::string_view key = std::string_view{label}.substr(0, 3);
    int data[]{1, 4, 5};
    std::span<const int> values{data};
    for (int& n : values.subspan(1)) {
        n *= 2;
    }
    std::cout << key << ' ' << data[1] << ' ' << data[2] << '\n';
}
```

**Target stdout**

```text
cpu 8 10
```

**Verify the repair**

```sh
g++ -std=c++20 -pthread -O1 -Wall -Wextra -Wpedantic lab.cpp -o lab
./lab
```

**Solution and reasoning**

Replace `std::span<const int> values` with `std::span<int> values`. A `std::span<const int>` exposes `const int&` references and forbids binding mutable `int& n`; removing `const` from the element type restores in-place edits.
"""
    return {
        "id": "cpp-07-views-span-stringview",
        "order": 67,
        "language": "cpp",
        "module": 7,
        "phase": 1,
        "phase_title": "Phase 1 · References, RAII & Core STL",
        "day": 1,
        "sprint_minutes": 45,
        "title": "Borrowed text and buffers with string_view and span",
        "summary": "Eliminate temporary copies with zero-allocation string_view and C++20 span views while respecting owner lifetimes and element constness.",
        "body_md": body,
        "builtins": [
            {"name": "std::string", "signature": "std::string s{\"cpu:42\"};", "summary": "Owning, null-terminated dynamic string (SSO threshold is implementation-defined)."},
            {"name": "std::string_view", "signature": "std::string_view sv{s};", "summary": "Non-owning {ptr, len} read-only text view passed by value with zero allocations."},
            {"name": "sv.substr(pos, n)", "signature": "auto head = sv.substr(0, 3);", "summary": "Return an O(1) sub-view without allocating; NOT guaranteed null-terminated."},
            {"name": "sv.remove_prefix(n)", "signature": "sv.remove_prefix(4);", "summary": "Advance a view's start in O(1) without mutating underlying storage."},
            {"name": "std::span<T>", "signature": "std::span<int> sp{arr};", "summary": "C++20 non-owning {ptr, count} view over C-arrays, std::array, or std::vector."},
            {"name": "sp.subspan(off, n)", "signature": "auto tail = sp.subspan(1, 2);", "summary": "Borrow a contiguous sub-window; validate offset <= size() and count <= size() - offset."},
            {"name": "sp.first / sp.last", "signature": "sp.first(n) / sp.first<2>()", "summary": "Borrow leading/trailing elements with runtime or compile-time static extent."},
        ],
        "starter": starter,
        "syntax_drill": {
            "prompt": "Borrow writable integers so the existing loop can update the array.",
            "broken_code": broken,
            "expected_stdout": "cpu 8 10\n",
        },
        "quiz": [
            {
                "id": "cpp-m07-q1",
                "kind": "predict",
                "question": "What does `std::string_view{\"abc\"}.substr(1, 1)` represent?",
                "options": ["a", "bc", "abc", "b"],
                "answer": 3,
                "explanation": "Offset `1` starts at `'b'` and count `1` selects one character, yielding `\"b\"`.",
            },
            {
                "id": "cpp-m07-q2",
                "kind": "bug",
                "question": "Which function return value leaves a dangling view after returning?",
                "options": ["A `std::string_view` pointing into a local `std::string`", "An owned `std::string` by value", "A `std::string_view` of a string literal", "A copied `int`"],
                "answer": 0,
                "explanation": "The local `std::string` dies on return, leaving any returned `string_view` dangling (UB).",
            },
            {
                "id": "cpp-m07-q3",
                "kind": "concept",
                "question": "What Small String Optimization (SSO) threshold does C++20 mandate?",
                "options": ["15 bytes", "None — SSO is an implementation choice, not a standard requirement", "22 bytes", "31 bytes"],
                "answer": 1,
                "explanation": "Standard libraries choose different inline thresholds; C++20 guarantees no fixed SSO size.",
            },
            {
                "id": "cpp-m07-q4",
                "kind": "bug",
                "question": "Why can passing a substring `sv.data()` to a C string API like `printf(\"%s\", ...)` overprint?",
                "options": ["Views always allocate", "`data()` returns `nullptr`", "No guaranteed `'\\0'` terminator exists at `sv.size()`", "Length includes two zeros"],
                "answer": 2,
                "explanation": "C string APIs ignore `sv.size()` and keep reading until they hit a `'\\0'` byte.",
            },
            {
                "id": "cpp-m07-q5",
                "kind": "concept",
                "question": "Which `std::span` element type permits mutating elements through the span?",
                "options": ["const int", "const volatile int", "const unsigned", "int (`std::span<int>`)"],
                "answer": 3,
                "explanation": "`std::span<int>` exposes writable `int&` references; `std::span<const int>` is read-only.",
            },
        ],
    }


def ch08():
    starter = r"""#include <functional>
#include <iostream>
#include <map>
#include <string>
#include <string_view>

int main() {
    std::map<std::string, int, std::less<>> stock;
    stock.try_emplace("ink", 4);
    auto [it, added] = stock.try_emplace("ink", 9);
    std::string_view query{"ink"};
    std::cout << added << ' ' << it->second << ' ' << stock.contains(query) << '\n';
}
// Output: 0 4 1
"""
    broken = r"""#include <functional>
#include <iostream>
#include <map>
#include <string>
#include <string_view>

int main() {
    std::map<std::string, int, std::less<>> stock;
    stock.try_emplace("ink", 4);
    auto [it, added] = stock.insert_or_assign("ink", 9);
    std::string_view query{"ink"};
    std::cout << added << ' ' << it->second << ' ' << stock.contains(query) << '\n';
}
"""
    body = r"""### 1. The Big Picture & Mental Model (From Zero)

When you look up records by **name or ID** — like checking `"ink"`'s inventory count — scanning a `std::vector` takes O(N) time. C++20 gives you **two associative container families**, pictured through an everyday library analogy:

1. **Ordered Containers (`std::map<K, V>` & `std::set<K>`) — A Sorted Library Card Catalog:**
   Backed by a self-balancing **Red-Black Tree**. Keys stay unique and strictly **sorted**; lookup/insert/erase take **O(log N)** guaranteed (~20 steps for a million records!). Iteration is always deterministic, and range queries (`lower_bound`) work natively. `std::set<K>` stores unique sorted keys only.
2. **Hash Containers (`std::unordered_map<K, V>` & `std::unordered_set<K>`) — Numbered Coat-Check Cubbies:**
   A **hash function** maps `"red"` to a bucket index in **O(1) average time** (O(N) worst-case under heavy collisions). Equal keys **MUST produce identical hashes** so lookup lands in the right bucket! Iteration order is unspecified — extract & sort keys when you need deterministic output.

Meet **three modern C++17/C++20 upgrades**:
- **`m.contains(k)` (C++20):** Pure `bool` presence test — cleaner than `m.find(k) != m.end()`, and **never inserts** missing keys!
- **`try_emplace(k, args...)` vs `insert_or_assign(k, v)`:** Both return `{iterator, bool added}`. `try_emplace` inserts ONLY when missing (leaving existing values and rvalue args untouched on duplicates!). `insert_or_assign` inserts OR overwrites cleanly.
- **Transparent Heterogeneous Lookup (`std::less<>` & `is_transparent`):** Normally, searching a `map<std::string, int>` with a `string_view` allocated a throwaway temporary `std::string`! Adding `std::less<>` (for `map`) or a transparent hasher (`using is_transparent = void;`) + `std::equal_to<>` (for C++20 `unordered_map`) lets you search by `std::string_view` with **ZERO allocations**!

---

### 2. Under the Hood: Stack, Heap, Layout & Compiler Desugaring

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A `std::map` is an alphabetical tree where walking left-to-right always visits cards in sorted order, while a `std::unordered_map` drops each card into a numbered cubbyhole linked by chains — when the cubby wall expands (`rehash`), the hallway signs (`iterators`) change, yet the individual card boxes themselves never move! And when looking up `"ink"`, `try_emplace` politely refuses to overwrite an existing card, whereas `m["pen"]` secretly writes a brand-new blank `0` card!
>
> - **Alphabetical tree vs expanding cubbyhole wall** → **`std::map` balanced tree vs `std::unordered_map` buckets & rehash**: Tree traversal is always sorted, whereas rehashing invalidates all hash-table iterators while keeping surviving node pointers and references valid.
> - **Keep existing card vs overwrite vs accidental blank card** → **`try_emplace` vs `insert_or_assign` vs `m[k]`**: On an existing key `"ink"`, `try_emplace` preserves `4` and returns `{it, false}`, `insert_or_assign` overwrites `9`, and `m["pen"]` mutates the map by inserting `0`.
> - **Checking a label without printing a temporary card** → **Transparent `std::less<>` lookup**: Comparing `std::string_view{"ink"}` directly against stored `std::string` keys achieves zero-allocation `contains()`/`find()`.

Compare the memory structure of `std::map` vs `std::unordered_map` (and what happens on **rehash**):

```text
1) std::map<std::string, int>   (Balanced Binary Tree)
                  [ "bee" -> 2 ]
                   /          \
       [ "ant" -> 1 ]        [ "cat" -> 3 ]     In-order walk: ant -> bee -> cat (ALWAYS sorted!)

2) std::unordered_map<std::string, int>   (Bucket Array -> Stable Heap Nodes)
   bucket[0] ---> [ "bee" -> 2 | null ]
   bucket[1] ---> [ "ant" -> 1 ] ---> [ "cat" -> 3 | null ]   (collision resolved by `==`)
   bucket[2] ---> nullptr

   ON REHASH: Bucket array grows and nodes relink!
   - ALL iterators are INVALIDATED!
   - Surviving element POINTERS & REFERENCES remain VALID (nodes never move in memory!).
```

Compare how insertion/lookup calls behave on `{ "ink" -> 4 }`:

```text
  m.try_emplace("ink", 9)      -> key exists: keeps 4!        returns {it -> ("ink",4), false}
  m.insert_or_assign("ink", 9) -> key exists: overwrites 9!   returns {it -> ("ink",9), false}
  m.contains("pen")            -> key absent: map unchanged   returns false
  m["pen"]    <-- TRAP!        -> key absent: INSERTS "pen"->0 and mutates map!
```

**Line-by-Line Hand-Trace Table** (tracing the starter program):

| Step | Line | `stock` State | `added` | `it->second` | Why |
| --- | --- | --- | --- | --- | --- |
| 1 | `std::map<std::string, int, std::less<>> stock;` | `{}` | — | — | Transparent `std::less<>` enables `string_view` lookup. |
| 2 | `stock.try_emplace("ink", 4);` | `{"ink": 4}` | (`true`) | `4` | Missing key -> constructs `"ink" -> 4`. |
| 3 | `auto [it, added] = stock.try_emplace("ink", 9);` | `{"ink": 4}` | **`0`** | **`4`** | Duplicate key -> keeps `4`, returns iterator to existing node! |
| 4 | `stock.contains(std::string_view{"ink"})` | `{"ink": 4}` | `0` | `4` | Zero-allocation transparent comparison -> `1` (`true`). |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): `std::set` Deduplication & Safe Lookups on `const std::map`

```cpp
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>

int main() {
    std::set<int> seen{3, 1, 2, 1, 3};   // Deduplicates & sorts -> {1, 2, 3}
    for (int key : seen) std::cout << key;
    std::cout << ' ';

    const std::map<std::string, int> prices{{"tea", 3}, {"coffee", 5}};
    std::cout << "has_tea=" << prices.contains("tea") << ' ';
    if (auto it = prices.find("coffee"); it != prices.end()) {
        std::cout << "coffee=" << it->second << ' ';
    }
    try {
        std::cout << prices.at("soda");
    } catch (const std::out_of_range&) {
        std::cout << "no_soda\n";
    }
}
// Output: 123 has_tea=1 coffee=5 no_soda
```

- **Try This Experiment:** Try writing `prices["tea"]` on that `const` map — the compiler rejects it because `operator[]` can mutate!

#### Walkthrough 2 (Subtle Twist): `try_emplace` vs `insert_or_assign`

```cpp
#include <iostream>
#include <map>
#include <string>

int main() {
    std::map<std::string, int> scores;
    auto [it1, added1] = scores.try_emplace("ada", 100);
    auto [it2, added2] = scores.try_emplace("ada", 50);       // Keeps 100!
    const int after_try = it2->second;                        // Snapshot 100 before overwrite
    auto [it3, added3] = scores.insert_or_assign("ada", 120); // Overwrites -> 120!
    auto [it4, added4] = scores.insert_or_assign("lin", 95);  // Inserts -> 95!

    std::cout << "try=" << added1 << ',' << added2 << ':' << after_try
              << " assign=" << it3->second << '(' << added3 << "),"
              << it4->second << '(' << added4 << ")\n";
}
// Output: try=1,0:100 assign=120(0),95(1)
```

- **Try This Experiment:** Note that unlike `emplace`, `try_emplace` guarantees an rvalue argument like `std::move(heavy_obj)` is NOT moved from when the key already exists!

#### Walkthrough 3 (Production): C++20 Transparent Lookup on `std::unordered_map`

```cpp
#include <cstddef>
#include <functional>
#include <iostream>
#include <string>
#include <string_view>
#include <unordered_map>

struct TextHash {
    using is_transparent = void;       // Required by C++20 heterogeneous lookup!
    std::size_t operator()(std::string_view s) const noexcept {
        return std::hash<std::string_view>{}(s);
    }
};

int main() {
    std::unordered_map<std::string, int, TextHash, std::equal_to<>> counts;
    counts.try_emplace("red", 6);
    counts.try_emplace("blue", 4);

    if (auto it = counts.find(std::string_view{"red"}); it != counts.end()) {
        std::cout << "found=" << it->second << ' ';
    }
    std::cout << "green=" << counts.contains(std::string_view{"green"}) << '\n';
}
// Output: found=6 green=0
```

- **Try This Experiment:** Comment out `using is_transparent = void;` — `counts.find(std::string_view{"red"})` immediately fails to compile because BOTH hash and equality must be transparent!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Dimension | `std::map` / `std::set` | `std::unordered_map` / `std::unordered_set` |
| --- | --- | --- |
| Structure | Red-Black Tree | Hash table (buckets + chains) |
| Lookup / Insert | **O(log N)** guaranteed | **O(1)** avg, O(N) worst-case |
| Iteration Order | **Sorted** by comparator | **Unspecified** |
| Transparent C++20 Lookup | `std::less<>` | Transparent `Hash` **+** `std::equal_to<>` |
| Invalidation | Erased element only | Rehash invalidates iterators (element refs survive!) |

| Operation | Mutates if Missing? | Overwrites if Found? | Returns |
| --- | --- | --- | --- |
| `m.contains(k)` / `m.find(k)` | **No** | No | `bool` / `iterator` |
| `m.at(k)` | **No** (throws) | No | `V&` / `const V&` |
| `m[k]` | **YES (inserts `V{}`!)** | No | `V&` |
| `m.try_emplace(k, args...)` | Yes | **No** | `pair<iterator, bool>` |
| `m.insert_or_assign(k, v)` | Yes | **Yes** | `pair<iterator, bool>` |

> **Famous Trap + Official Fix — Ghost Insertions via `m[k]` & Broken Comparators/Hashes**
>
> **Trap A (`m[k]` During a Read):** `if (counts["ghost"] == 0)` silently inserts `"ghost" -> 0` and grows `counts.size()`!
> **Trap B (`<=` Comparator):** Violates strict weak ordering (`comp(x, x)` must be `false`) -> tree corruption / UB!
> **Trap C (Hash != Equality):** Equal keys with different hashes vanish into the wrong bucket!
>
> ```text
> // BUG A: Silently inserts "ghost" -> 0 during a query!
> std::map<std::string, int> counts;
> if (counts["ghost"] == 0) { /* counts.size() is now 1! */ }
>
> // BUG B: Broken comparator (`<=` accepts equal keys -> UB!)
> struct BadLess { bool operator()(int a, int b) const { return a <= b; } };
> ```
>
> **Official C++20 Fixes:** Use `find()` or `contains()` for queries; keep comparators strict (`<`); route all transparent key types through one normalized `string_view` hash so equal keys always hash identically!

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Only print a new word card the very first time you see a word — every time you see that word again, just tick up its tally in place without making a throwaway card, skip blank slips, and line the finished word labels up alphabetically before reading them out!
>
> - **Simple Rule** → **Engineering Invariant**: Skip empty tokens, probe via transparent `freq.find(tok)` so repeat hits allocate zero `std::string`s (allocating only on first insertion), and sort borrowed `std::string_view` keys before printing for deterministic output.
> - **What Breaks First** → **Real Failure Mode**: Iterating `std::unordered_map` directly produces unpredictable order across runs, while querying with `freq[key]` forces temporary `std::string` allocations and silently inserts ghost `0` entries.

Let's design a **Zero-Allocation Token Frequency Counter** that counts `std::string_view` tokens in an `unordered_map` (allocating `std::string` ONLY on first sight!) and prints keys in deterministic sorted order.

1. **Contract (Inputs, Outputs & Invariant):**
   - **Input:** `std::vector<std::string_view> tokens`.
   - **Output:** Deterministic sorted `word:count` summary.
   - **Invariant:** Repeat sightings allocate ZERO `std::string`s; empty tokens ignored.
2. **Edge-Case Interrogation:**
   - Empty token `""` -> skip before lookup.
   - Unspecified `unordered_map` iteration order -> collect borrowed `std::string_view` keys into a `std::vector`, sort, then print.
3. **Plain-English Plan + Hand-Trace Table:**
   - For each non-empty `tok`: `if (auto it = freq.find(tok); it != freq.end()) ++it->second;` else `freq.emplace(std::string{tok}, 1);`. Sort borrowed keys and print.

| Token | `find(tok)` | `std::string` Alloc? | Map After |
| --- | --- | --- | --- |
| `"log"` | miss | Yes (once) | `{"log":1}` |
| `"cpu"` | miss | Yes (once) | `{"log":1, "cpu":1}` |
| `"log"` | **hit** | **No (0 allocs)** | `{"log":2, "cpu":1}` |
| `""` | skipped | No | unchanged |

4. **Annotated Clean Runnable C++20 Code:**

```cpp
#include <algorithm>
#include <cstddef>
#include <functional>
#include <iostream>
#include <string>
#include <string_view>
#include <unordered_map>
#include <vector>

struct TextHash {
    using is_transparent = void;
    std::size_t operator()(std::string_view s) const noexcept {
        return std::hash<std::string_view>{}(s);
    }
};

int main() {
    const std::vector<std::string_view> tokens{"log", "cpu", "log", "", "net", "log", "cpu"};
    std::unordered_map<std::string, int, TextHash, std::equal_to<>> freq;

    for (std::string_view tok : tokens) {
        if (tok.empty()) continue;
        if (auto it = freq.find(tok); it != freq.end()) {
            ++it->second;                      // Repeat hit: 0 allocations!
        } else {
            freq.emplace(std::string{tok}, 1); // First sight: allocate once!
        }
    }

    std::vector<std::string_view> ordered;
    ordered.reserve(freq.size());
    for (const auto& [k, _] : freq) ordered.push_back(k);
    std::sort(ordered.begin(), ordered.end());

    for (std::size_t i = 0; i < ordered.size(); ++i) {
        if (i > 0) std::cout << ' ';
        std::cout << ordered[i] << ':' << freq.find(ordered[i])->second;
    }
    std::cout << '\n';
}
// Output: cpu:2 log:3 net:1
```

5. **Scientific Debugging Habit:** Whenever a map's `.size()` mysteriously grows during read-only logic, search for `[` — a stray `m[key]` read silently inserted a zero entry!

---

### 6. Build-It-Yourself Mini-Project Lab

Build an **Inventory First-Registration Guard** in the split editor!

#### Starter Blueprint

```cpp
#include <functional>
#include <iostream>
#include <map>
#include <string>
#include <string_view>

int main() {
    std::map<std::string, int, std::less<>> stock;
    stock.try_emplace("ink", 4);
    auto [it, added] = stock.try_emplace("ink", 9);
    std::string_view query{"ink"};
    std::cout << added << ' ' << it->second << ' ' << stock.contains(query) << '\n';
}
// Output: 0 4 1
```

- **Level 1 · Core:** Register `"pen"` (`12`) and `"paper"` (`50`), iterate with `for (const auto& [item, qty] : stock)`, and verify alphabetical order (`ink`, `paper`, `pen`).
- **Level 2 · Edge-Case Armor:** Write `int lookup_or_zero(const std::map<std::string, int, std::less<>>& m, std::string_view key)` using `find()` and confirm querying `"tape"` returns `0` without changing `m.size()`.
- **Level 3 · Senior Engineer Upgrade:** Port to `std::unordered_map<std::string, int, TextHash, std::equal_to<>>` and add `restock(item, delta)` using `try_emplace`.

**Repair exercise**

Keep the first registered count (`4`) on duplicate insertion instead of overwriting it with `9` (target stdout `0 4 1`).

```cpp
#include <functional>
#include <iostream>
#include <map>
#include <string>
#include <string_view>

int main() {
    std::map<std::string, int, std::less<>> stock;
    stock.try_emplace("ink", 4);
    auto [it, added] = stock.insert_or_assign("ink", 9);
    std::string_view query{"ink"};
    std::cout << added << ' ' << it->second << ' ' << stock.contains(query) << '\n';
}
```

**Target stdout**

```text
0 4 1
```

**Verify the repair**

```sh
g++ -std=c++20 -pthread -O1 -Wall -Wextra -Wpedantic lab.cpp -o lab
./lab
```

**Solution and reasoning**

Replace `stock.insert_or_assign("ink", 9)` with `stock.try_emplace("ink", 9)`. `insert_or_assign` overwrites existing keys (`4 -> 9`), whereas `try_emplace` preserves `4` and returns `{it, false}`.
"""
    return {
        "id": "cpp-08-associative-containers",
        "order": 68,
        "language": "cpp",
        "module": 8,
        "phase": 1,
        "phase_title": "Phase 1 · References, RAII & Core STL",
        "day": 2,
        "sprint_minutes": 45,
        "title": "Ordered keys, hash tables and transparent lookup",
        "summary": "Choose between sorted std::map/set and O(1) std::unordered_map, avoid operator[] ghost insertions, and use C++20 transparent heterogeneous lookup.",
        "body_md": body,
        "builtins": [
            {"name": "std::map<K, V, Cmp>", "signature": "std::map<std::string, int, std::less<>> m;", "summary": "Sorted unique-key dictionary backed by a balanced tree with O(log N) lookup."},
            {"name": "std::set<K>", "signature": "std::set<int> s{3, 1, 2};", "summary": "Sorted collection of unique keys; automatically deduplicates on insertion."},
            {"name": "std::unordered_map", "signature": "std::unordered_map<K, V, H, Eq> m;", "summary": "Hash-table dictionary with O(1) average lookup and unspecified iteration order."},
            {"name": "m.find(k)", "signature": "if (auto it = m.find(k); it != m.end())", "summary": "Non-mutating lookup returning an iterator to the entry or end()."},
            {"name": "m.contains(k)", "signature": "if (m.contains(k))", "summary": "C++20 pure membership check returning bool without inserting missing keys."},
            {"name": "m.try_emplace(k, ...)", "signature": "auto [it, added] = m.try_emplace(k, args...);", "summary": "Insert only when missing; leaves existing values and rvalue args untouched."},
            {"name": "m.insert_or_assign", "signature": "auto [it, added] = m.insert_or_assign(k, v);", "summary": "Insert a new mapping or overwrite the existing mapped value cleanly."},
            {"name": "is_transparent", "signature": "using is_transparent = void; / std::less<>", "summary": "Enable zero-allocation heterogeneous lookup (e.g., querying string keys via string_view)."},
        ],
        "starter": starter,
        "syntax_drill": {
            "prompt": "Keep the first registered count on duplicate insertion.",
            "broken_code": broken,
            "expected_stdout": "0 4 1\n",
        },
        "quiz": [
            {
                "id": "cpp-m08-q1",
                "kind": "predict",
                "question": "How many elements are stored in `std::set<int>{3, 3, 1}`?",
                "options": ["2", "1", "3", "0"],
                "answer": 0,
                "explanation": "`std::set` collapses duplicates into one entry, leaving `{1, 3}` (size `2`).",
            },
            {
                "id": "cpp-m08-q2",
                "kind": "bug",
                "question": "Which operation on `std::map<std::string, int> m` silently inserts a new entry if `k` is missing?",
                "options": ["m.find(k)", "m[k]", "m.contains(k)", "m.at(k)"],
                "answer": 1,
                "explanation": "Subscript `m[k]` inserts `k -> 0` when absent, mutating the map during a read.",
            },
            {
                "id": "cpp-m08-q3",
                "kind": "concept",
                "question": "In `std::unordered_map`, what MUST hold whenever two keys compare equal?",
                "options": ["Distinct hashes", "Same memory address", "Identical hash values", "Different buckets"],
                "answer": 2,
                "explanation": "Lookup checks only the bucket chosen by `hash(key)`, so equal keys must hash identically.",
            },
            {
                "id": "cpp-m08-q4",
                "kind": "concept",
                "question": "In C++20, which policies must be transparent for heterogeneous lookup in `std::unordered_map`?",
                "options": ["Hash only", "Allocator only", "Ordering only", "Both Hash AND Equality"],
                "answer": 3,
                "explanation": "Heterogeneous unordered lookup needs both a transparent hasher and transparent equality (`std::equal_to<>`).",
            },
            {
                "id": "cpp-m08-q5",
                "kind": "predict",
                "question": "If `stock` maps `\"ink\" -> 4`, what value remains after `stock.try_emplace(\"ink\", 9)`?",
                "options": ["4", "9", "13", "0"],
                "answer": 0,
                "explanation": "`try_emplace` preserves the existing mapping (`4`); `insert_or_assign` would overwrite it.",
            },
        ],
    }
