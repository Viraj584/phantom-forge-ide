"""Deep C++20 Chapters 3 and 4: Functions/Parameter Contracts and Classes/Invariants."""


def ch03():
    starter = r"""#include <iostream>

inline void credit(int& account, int amount = 2) {
    account += amount;
}

[[nodiscard]] auto doubled(int value) -> int {
    return value * 2;
}

int main() {
    int balance{5};
    credit(balance);
    std::cout << balance << ' ' << doubled(balance) << '\n';
}
// Output: 7 14
"""
    broken = r"""#include <iostream>

inline void credit(int account, int amount = 2) {
    account += amount;
}

[[nodiscard]] auto doubled(int value) -> int {
    return value * 2;
}

int main() {
    int balance{5};
    credit(balance);
    std::cout << balance << ' ' << doubled(balance) << '\n';
}
"""
    body = r"""### 1. The Big Picture & Mental Model (From Zero)

As programs grow, you split work into focused **functions**. In C, sharing data with a function meant passing raw pointers (`*` / `&`) and constantly guarding against `NULL`. **Modern C++20 turns every function signature into an ironclad, self-documenting contract!**

Picture a **workshop pass-through window** between caller (`main`) and callee, with **three clear ways** to hand data across:

1. **Pass by Value (`int value`) — Handing Over a Photocopy:**
   The worker gets an independent copy inside their own room. Scribbling on it never touches your original. Ideal for small cheap types (`int`, `double`, `bool`, `string_view`, `span`).
2. **Pass by `const` Reference (`const std::string& s`) — Sliding Under a Glass Display Case:**
   Copying a 10 MB string just to read it wastes time and RAM! With `const T&`, you slide your original under locked glass: **zero copying**, lightning fast, and the compiler forbids any edit.
3. **Pass by Mutable Reference (`int& account`) — Handing Over the Real Notebook With a Pen:**
   The worker gets a non-null, unreseatable alias directly to your variable. Every edit writes straight into your original box — no `nullptr` check needed!

Unpack four more essential C++20 function tools:
- **Overloading:** Functions can share one clean name (`scale(int)` and `scale(double)`) if their **parameter lists** differ. The compiler picks the best match at compile time — **return type alone never distinguishes overloads**.
- **Default Arguments (`int amount = 2`):** Omitted trailing arguments are filled in at the call site. Put defaults on the visible declaration once, never repeated on the definition.
- **Trailing Return Type (`auto f(int x) -> int`):** Equivalent to `int f(int x)`, and essential in generic code when the return type references parameters (`-> decltype(t.size())`).
- **`inline` & `[[nodiscard]]`:** **`inline` does NOT force machine-code inlining!** Its C++ language job is relaxing the **One-Definition Rule (ODR)** so matching definitions can live safely in shared headers. **`[[nodiscard]]`** warns loudly whenever a caller ignores an important return value (like a status `bool` or computed result).

---

### 2. Under the Hood: Stack, Heap, Layout & Compiler Desugaring

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Calling a helper function opens a fresh work desk right next to `main()`'s desk: when you pass by reference (`int&`), you point a finger directly at `main()`'s real piggy bank so adding coins changes the real bank, but when you pass by value (`int`), you place a photocopied number on the new desk that gets shredded when the helper leaves. Meanwhile, when two helpers share a name, the compiler plays a sorting game at compile time to pick the exact match without any guessing at runtime!
>
> - **Pointing straight at `main()`'s real piggy bank** → **Mutable reference (`int& account`)**: `credit()`'s stack frame binds `account` directly to `balance`'s address (`0x1000`), so `account += amount` mutates `main::balance` in place.
> - **Photocopied number on a separate desk** → **Pass-by-value stack slot (`int value`)**: `doubled()` copies `7` into its own stack slot (`0x1040`), so modifying `value` can never touch `main::balance`.
> - **Compile-time sorting game picking the best helper** → **Overload resolution funnel**: Exact parameter type matches (`scale(3.0)` → `double`, `scale(3)` → `int` with default `factor = 2`) win over implicit conversions at compile time.

Watch `main()`'s **call stack** when calling `credit(balance)` (mutable reference) versus `doubled(balance)` (value copy):

```text
STEP 1: credit(balance)        [int& account, int amount = 2]
  [main() Frame]                      [credit() Frame]
  +------------------------+          +----------------------------------+
  | balance (@ 0x1000):    | <==REF== | account (int&: alias to 0x1000)  |
  |   5  --->  7           |          | amount  (int:  2 from default)   |
  +------------------------+          +----------------------------------+
  `account += amount` writes DIRECTLY into 0x1000! Frame pops -> balance is 7!

STEP 2: doubled(balance)       [int value]
  [main() Frame]                      [doubled() Frame]
  +------------------------+          +----------------------------------+
  | balance (@ 0x1000): 7  | --COPY-> | value (@ 0x1040): 7 -> ret 14    |
  +------------------------+          +----------------------------------+
  Separate stack slot! Editing `value` can NEVER touch `balance`.
```

Overload Resolution Funnel (`scale(int, int = 2)` vs `scale(double)`):

```text
  scale(3)     --> int overload: EXACT int (factor=2)  vs double: int->double  ==> WINS: int
  scale(3.0)   --> int overload: double->int           vs double: EXACT double ==> WINS: double
  scale(3, 4)  --> int overload: EXACT x2              vs double: wrong arity  ==> WINS: int
```

**Line-by-Line Hand-Trace Table** (tracing `credit` and `doubled`):

| Step | Line | `main::balance` | Callee Frame | Why |
| --- | --- | --- | --- | --- |
| 1 | `int balance{5};` | `5` (`@ 0x1000`) | — | Brace-initialized `int` on stack. |
| 2 | `credit(balance);` | `5` (`@ 0x1000`) | `account -> 0x1000`, `amount = 2` | Default supplies `2`; `account` aliases `balance`. |
| 3 | `account += amount;` | **`7`** (`@ 0x1000`) | `account -> 0x1000` | Writes directly through alias into `balance`. |
| 4 | `credit` returns | `7` | Callee popped | `balance` retains `7`. |
| 5 | `doubled(balance)` | `7` | `value = 7` (`@ 0x1040`) | Copies `7`, returns `14`; prints `7 14`. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Overload Resolution & Default Arguments

```cpp
#include <iostream>

int scale(int x, int factor = 2) {
    return x * factor;
}

double scale(double x) {
    return x + 0.5;
}

int main() {
    std::cout << scale(3) << ' '       // scale(int, int=2) -> 6
              << scale(3, 4) << ' '    // scale(int, int=2) -> 12
              << scale(3.0) << '\n';   // scale(double)     -> 3.5
}
// Output: 6 12 3.5
```

- **Try This Experiment:** Call `scale(3.0f)` — `float -> double` is a promotion (beats `float -> int` conversion), so `scale(double)` wins!

#### Walkthrough 2 (Subtle Twist): Proving Address Identity (Copy vs Reference)

```cpp
#include <iostream>
#include <string>

void inspect_copy(std::string copy_s, const std::string* orig_addr) {
    std::cout << "copy_same=" << (&copy_s == orig_addr) << ' ';
    copy_s += "!";   // Only mutates the local photocopy!
}

void append_ref(std::string& out, const std::string& suffix, const std::string* orig_addr) {
    std::cout << "ref_same=" << (&out == orig_addr) << ' ';
    out += suffix;   // Mutates caller's actual string!
}

int main() {
    std::string name{"a"};
    inspect_copy(name, &name);
    append_ref(name, "b", &name);
    std::cout << "final=" << name << '\n';
}
// Output: copy_same=0 ref_same=1 final=ab
```

- **Try This Experiment:** Notice `"b"` bound cleanly to `const std::string& suffix`, whereas passing a literal to mutable `std::string& out` fails to compile!

#### Walkthrough 3 (Production): `[[nodiscard]]`, Trailing Return & Self-Aliasing Guard

```cpp
#include <iostream>
#include <string>

struct Account {
    std::string owner;
    int cents{0};
};

[[nodiscard]] inline auto transfer(Account& from, Account& to, int amount) -> bool {
    if (amount <= 0 || from.cents < amount) {
        return false;
    }
    if (&from == &to) {   // Self-transfer guard: valid no-op!
        return true;
    }
    from.cents -= amount;
    to.cents += amount;
    return true;
}

int main() {
    Account alice{"Alice", 500};
    Account bob{"Bob", 100};

    const bool ok1 = transfer(alice, bob, 200);
    const bool ok2 = transfer(alice, bob, 999);
    std::cout << "ok=" << ok1 << ',' << ok2
              << " alice=" << alice.cents << " bob=" << bob.cents << '\n';
}
// Output: ok=1,0 alice=300 bob=300
```

- **Try This Experiment:** Drop `const bool ok2 =` and compile with `-Wall -Wextra` — `[[nodiscard]]` immediately warns that you threw away a failure flag!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Parameter Form | Copies? | Mutates Caller? | Binds Temporaries? | Best For |
| --- | --- | --- | --- | --- |
| `T x` | Yes | No | Yes | Small cheap values (`int`, `double`, `string_view`, `span`). |
| `const T& x` | **No** | No (enforced) | **Yes** | Large read-only objects (`std::string`, `std::vector`, structs). |
| `T& x` | **No** | **Yes** | No | In-out mutation parameters (`credit(balance)`). |
| `T* p` | Ptr only | If non-null | No | Optional non-owning pointer where `nullptr` means absent. |

> **Famous Trap + Official Fix — Top-Level `const`, Ambiguous Defaults & Dangling Returns**
>
> **Trap A (Not an Overload!):** `void f(int)` and `void f(const int)` declare the **exact same signature** (redefinition error!).
> **Trap B (Ambiguous Default):** Having BOTH `g(int)` AND `g(int, int = 0)` makes `g(2)` **ambiguous**!
> **Trap C (Dangling Return Reference):** Returning `int&` to a local variable hands back a dead stack address (UB)!
>
> ```text
> // BUG A: Redefinition error — top-level const on value params is ignored!
> void f(int x) {}
> void f(const int x) {}
>
> // BUG B: g(2) is AMBIGUOUS between g(int) and g(int, int=0)!
> int g(int x);
> int g(int x, int y = 0);
>
> // BUG C: Dangling reference UB! `res` dies on return!
> int& bad_double(int x) { int res = x * 2; return res; }
> ```
>
> **Official C++20 Fixes:** Overload on `T&` vs `const T&` (not value `const`); avoid overlapping defaulted overloads; always return new values **by value** (`int doubled(int x)`).

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Imagine moving a toy car along a ruler that starts at `0` and ends at `100` — first you write down where it started, then you do the big push on an extra-long yardstick so the number can't wrap around, and finally you stop the car at the bumper walls (`0` or `100`) and measure how far it actually moved.
>
> - **Simple Rule** → **Engineering Invariant**: Widen `score + delta` to `long long`, clamp into `[min_score, max_score]` back into `int& score`, and return the exact applied change `score - before` so `min_score <= score <= max_score` always holds.
> - **What Breaks First** → **Real Failure Mode**: Adding a huge `delta` in 32-bit `int` overflows with Undefined Behavior before `std::clamp` runs, and forgetting `&` on `int& score` silently mutates a throwaway copy.

Let's design a **Clamped Score Adjuster** (`apply_delta`) that updates `int& score` inside `[min_score, max_score]` and returns the actual delta applied.

1. **Contract (Inputs, Outputs & Invariant):**
   - **Inputs:** `int& score`, `int delta`, `int min_score = 0`, `int max_score = 100`.
   - **Output:** `[[nodiscard]] int` actual change (`new_score - old_score`).
   - **Invariant:** `min_score <= score <= max_score` after every call.
2. **Edge-Case Interrogation:**
   - Huge positive/negative `delta`: adding in 32-bit `int` can overflow (UB) -> widen to `long long` first!
   - Already at ceiling (`100`) with `+10` -> stays `100`, returns `0`.
   - Negative overshoot (`100` with `-150`) -> clamps to `0`, returns `-100`.
3. **Plain-English Plan + Hand-Trace Table:**
   - Snapshot `before = score`, compute `long long widened = static_cast<long long>(score) + delta`, clamp to `[min_score, max_score]`, assign back to `score`, return `score - before`.

| Call | Before | `delta` | `widened` | After `score` | Returned Delta |
| --- | --- | --- | --- | --- | --- |
| 1 | `80` | `+15` | `95` | `95` | `+15` |
| 2 | `95` | `+20` | `115` | `100` | `+5` |
| 3 | `100` | `-150` | `-50` | `0` | `-100` |

4. **Annotated Clean Runnable C++20 Code:**

```cpp
#include <algorithm>
#include <iostream>

[[nodiscard]] inline auto apply_delta(int& score, int delta,
                                      int min_score = 0,
                                      int max_score = 100) -> int {
    const int before = score;
    const long long widened = static_cast<long long>(score) + delta;
    score = static_cast<int>(std::clamp<long long>(widened, min_score, max_score));
    return score - before;
}

int main() {
    int score{80};
    const int d1 = apply_delta(score, 15);
    const int d2 = apply_delta(score, 20);
    const int d3 = apply_delta(score, -150);
    std::cout << "score=" << score << " deltas=" << d1 << ',' << d2 << ',' << d3 << '\n';
}
// Output: score=0 deltas=15,5,-100
```

5. **Scientific Debugging Habit:** When a helper function appears to "do nothing" to a caller's variable, check its parameter list first for a missing `&` — pass-by-value silently edits a throwaway copy!

---

### 6. Build-It-Yourself Mini-Project Lab

Build an **Account Credit & Projection Utility** in the split editor!

#### Starter Blueprint

```cpp
#include <iostream>

inline void credit(int& account, int amount = 2) {
    account += amount;
}

[[nodiscard]] auto doubled(int value) -> int {
    return value * 2;
}

int main() {
    int balance{5};
    credit(balance);
    std::cout << balance << ' ' << doubled(balance) << '\n';
}
// Output: 7 14
```

- **Level 1 · Core:** Add an overload `inline void credit(int& account, double pct)` that adds `static_cast<int>(account * pct)`, and call both `credit(balance, 4)` and `credit(balance, 0.5)`.
- **Level 2 · Edge-Case Armor:** Change `credit` to return `[[nodiscard]] bool` returning `false` without mutating `account` when `amount < 0`.
- **Level 3 · Senior Engineer Upgrade:** Add `void print_summary(const std::string& label, int bal)` (zero-copy `const&`) and a `[[nodiscard]] bool debit(int& account, int amount)` refusing overdrafts.

**Repair exercise**

Make `credit` update its caller's `balance` by changing only the first parameter so output is `7 14` instead of `5 10`.

```cpp
#include <iostream>

inline void credit(int account, int amount = 2) {
    account += amount;
}

[[nodiscard]] auto doubled(int value) -> int {
    return value * 2;
}

int main() {
    int balance{5};
    credit(balance);
    std::cout << balance << ' ' << doubled(balance) << '\n';
}
```

**Target stdout**

```text
7 14
```

**Verify the repair**

```sh
g++ -std=c++20 -pthread -O1 -Wall -Wextra -Wpedantic lab.cpp -o lab
./lab
```

**Solution and reasoning**

Replace `int account` with `int& account`. A value parameter mutates only a local copy that vanishes on return, leaving `balance` at `5`. Adding `&` aliases `balance` directly so `credit` updates it to `7`.
"""
    return {
        "id": "cpp-03-syntax-functions",
        "order": 63,
        "language": "cpp",
        "module": 3,
        "phase": 0,
        "phase_title": "Phase 0 · Complete Syntax Bootcamp",
        "day": 1,
        "sprint_minutes": 45,
        "title": "Overloads, default arguments and parameter contracts",
        "summary": "Design self-documenting C++20 function signatures using value vs const-ref vs mutable-ref contracts, overload resolution, inline, and [[nodiscard]].",
        "body_md": body,
        "builtins": [
            {"name": "Pass by value", "signature": "void f(int x)", "summary": "Receive an independent local copy; ideal for small cheap scalars."},
            {"name": "const reference", "signature": "void f(const T& x)", "summary": "Borrow an existing object or temporary for fast read-only access without copying."},
            {"name": "Mutable reference", "signature": "void f(T& x)", "summary": "Bind a non-null alias to a caller's lvalue to apply caller-visible mutations."},
            {"name": "Default argument", "signature": "void f(int x, int step = 2)", "summary": "Supply a fallback value when a trailing argument is omitted at the call site."},
            {"name": "Overload resolution", "signature": "scale(int) / scale(double)", "summary": "Select the best matching function at compile time by ranking parameter conversions."},
            {"name": "inline", "signature": "inline void f() { ... }", "summary": "Permit matching definitions across translation units (headers) under the ODR."},
            {"name": "[[nodiscard]] & -> T", "signature": "[[nodiscard]] auto f(int x) -> int", "summary": "Warn when callers discard a result and support trailing return types."},
        ],
        "starter": starter,
        "syntax_drill": {
            "prompt": "Make credit update its caller by changing the first parameter.",
            "broken_code": broken,
            "expected_stdout": "7 14\n",
        },
        "quiz": [
            {
                "id": "cpp-m03-q1",
                "kind": "predict",
                "question": "Given `int scale(int, int = 2)` and `double scale(double)`, which overload handles `scale(3.0)`?",
                "options": ["int scale(int, int = 2)", "Neither — compile error", "Both run sequentially", "double scale(double)"],
                "answer": 3,
                "explanation": "An unsuffixed floating literal like `3.0` has type `double`, matching `double scale(double)` exactly.",
            },
            {
                "id": "cpp-m03-q2",
                "kind": "bug",
                "question": "What happens if both `int f(int)` and `int f(int, int = 0)` are visible and you call `f(2)`?",
                "options": ["Compile error: ambiguous call", "The 1-parameter overload wins", "The 2-parameter overload wins", "Both execute"],
                "answer": 0,
                "explanation": "Both overloads accept one `int` with an exact match, so overload resolution fails as ambiguous.",
            },
            {
                "id": "cpp-m03-q3",
                "kind": "concept",
                "question": "What is the primary C++ language effect of marking a function `inline` in a header?",
                "options": ["Forces machine-code expansion", "Allows identical definitions across multiple translation units under the ODR", "Disables recursion", "Allows return-only overloading"],
                "answer": 1,
                "explanation": "`inline` relaxes the One-Definition Rule for headers; actual CPU inlining remains an optimizer decision.",
            },
            {
                "id": "cpp-m03-q4",
                "kind": "concept",
                "question": "What does the `[[nodiscard]]` attribute encourage?",
                "options": ["Throwing an exception on ignore", "Deleting the function", "A compiler diagnostic when a caller discards the return value", "Forcing pass-by-reference"],
                "answer": 2,
                "explanation": "`[[nodiscard]]` warns callers who accidentally ignore an important return value.",
            },
            {
                "id": "cpp-m03-q5",
                "kind": "predict",
                "question": "If `credit(int account, int amount = 2)` takes `account` by value and `balance` starts at `5`, what is `balance` after `credit(balance)`?",
                "options": ["7", "10", "14", "5"],
                "answer": 3,
                "explanation": "A value parameter edits only a local copy; mutating `balance` requires a mutable reference `int& account`.",
            },
        ],
    }


def ch04():
    starter = r"""#include <iostream>

class Counter {
    int value_{0};
public:
    Counter() = default;
    explicit Counter(int start) : value_{start} {}
    void tick() { ++value_; }
    int read() const { return value_; }
};

int main() {
    Counter live{4};
    const Counter snapshot = live;
    live.tick();
    std::cout << snapshot.read() << ' ' << live.read() << '\n';
}
// Output: 4 5
"""
    broken = r"""#include <iostream>

class Counter {
    int value_{0};
public:
    Counter() = default;
    explicit Counter(int start) : value_{start} {}
    void tick() { ++value_; }
    int read() { return value_; }
};

int main() {
    Counter live{4};
    const Counter snapshot = live;
    live.tick();
    std::cout << snapshot.read() << ' ' << live.read() << '\n';
}
"""
    body = r"""### 1. The Big Picture & Mental Model (From Zero)

Leaving raw variables like `int balance` and `int limit` exposed lets any line of code accidentally set `balance = -9999`. C++ gives you `struct` and `class` to bundle data cleanly — and knowing **when to pick each** unlocks rock-solid design:

1. **The Open Parts Tray (`struct` Aggregate):**
   Picture an open tray `{int x; int y;}` where **every combination of `x` and `y` is valid**. Use **`struct`** (defaults to `public:` members), letting callers write `Point p{4, 5};` directly with zero boilerplate.
2. **The Sealed Bank Vault (`class` With an Invariant):**
   Customers don't walk into a bank vault — they interact through **public teller windows** (`tick()`, `read()`), while data (`value_`) stays behind **`private:`** (`class` defaults to `private:` access).
   The golden rule inside the vault is the **Class Invariant**: a promise that holds the instant construction finishes and after every public method (e.g., *"0 <= level_ <= max_"*).

Unpack four core C++20 class mechanics:
- **Constructors & Member Initializer Lists (`Counter(int s) : value_{s} {}`):** Putting `: value_{s}` before `{}` builds `value_` **directly in place** instead of default-constructing and reassigning. Required for `const` and reference fields!
- **`explicit` Constructors:** Without `explicit`, a 1-arg constructor `Counter(int)` lets the compiler silently convert any `int` into a `Counter`! Marking it **`explicit`** requires intentional `Counter{4}` construction.
- **Trailing `const` Methods (`int read() const`):** Promises the compiler *"this method only reads fields; it never mutates `*this`."* Without trailing `const`, you CANNOT call `read()` on a `const Counter` or `const Counter&`!
- **Special Members & `= default`:** C++ auto-generates up to 6 special operations (default ctor, dtor, copy ctor/assign, move ctor/assign). Declaring ANY custom constructor suppresses the automatic default constructor — writing **`Counter() = default;`** restores it using your in-class defaults (`int value_{0};`).

---

### 2. Under the Hood: Stack, Heap, Layout & Compiler Desugaring

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Even if a robot toy knows 20 tricks, the instruction book is printed only once in the factory while each toy box holds just its single battery number — when you tell a specific toy to do a trick, the factory secretly slips that toy's address card into the instruction book! And when assembling a toy, the factory always snaps parts in top-to-bottom blueprint order before running the final setup steps.
>
> - **Instruction book printed once vs battery inside each box** → **Code segment vs object layout (`sizeof(Counter) == 4`)**: Member functions live once in the code segment and add `0` bytes to each `Counter` instance on the stack.
> - **Secret address card slipped into every method call** → **Hidden `this` pointer (`const Counter* this`)**: `snapshot.read()` desugars to `Counter::read(&snapshot)`, which compiles on a `const` object only because `read() const` accepts `const Counter*`.
> - **Top-to-bottom factory assembly line** → **Member declaration-order construction**: Fields initialize strictly in class declaration order before the constructor body `{ ... }` runs, and destructors fire automatically on scope exit.

Adding 20 methods to `class Counter` adds **ZERO bytes** to each object! Methods live ONCE in executable code; every object stores ONLY its fields (`sizeof(Counter) == 4` bytes). Calling `snapshot.read()` secretly passes `&snapshot` as the hidden **`this`** pointer:

```text
STACK OBJECTS (main)                                 CODE SEGMENT (Stored ONCE)
  live     (@ 0x2000, 4B): [ value_: 4 -> 5 ]          Counter::tick(Counter* this)
  snapshot (@ 0x2004, 4B): [ value_: 4 ] (const)       Counter::read(const Counter* this)

COMPILER DESUGARING:
  live.tick()      --> Counter::tick(&live)       // Counter* OK!
  snapshot.read()  --> Counter::read(&snapshot)   // const Counter* OK ONLY because read() is const!
  snapshot.tick()  --> Counter::tick(&snapshot)   // COMPILE ERROR! const Counter* -> Counter*
```

Constructor Execution Order (critical to remember!):

```text
  Counter live{4};
    1. Construct members in DECLARATION ORDER (top-to-bottom inside class!)
    2. Run constructor body { ... }
    3. Object is live (methods rely on invariant)
    4. Scope exits '}' -> destructor runs automatically!
```

**Line-by-Line Hand-Trace Table** (tracing `live` and `snapshot`):

| Step | Line | `live.value_` | `snapshot.value_` | Why |
| --- | --- | --- | --- | --- |
| 1 | `Counter live{4};` | `4` | — | `explicit Counter(int)` initializes `value_` directly to `4`. |
| 2 | `const Counter snapshot = live;` | `4` | `4` | Generated copy constructor duplicates `value_` into `const` `snapshot`. |
| 3 | `live.tick();` | **`5`** | `4` | Separate stack boxes; `snapshot` stays `4`. |
| 4 | `snapshot.read()` | `5` | `4` | Works because `read() const` accepts `const Counter* this` -> `4`. |
| 5 | `live.read()` | `5` | `4` | Non-`const` object can always call `const` methods -> `5`. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Aggregate `struct` vs Encapsulated `class` With `explicit`

```cpp
#include <iostream>

struct Point { int x{}; int y{}; };   // Aggregate: public by default

class UserId {                        // Encapsulated: private by default
    int number_;
public:
    explicit UserId(int n) : number_{n} {}
    int get() const { return number_; }
};

void print_user(const UserId& id) {
    std::cout << "uid=" << id.get() << '\n';
}

int main() {
    Point origin{};
    Point p{4, 5};
    const UserId id{7};
    // print_user(7);                 // Blocked by `explicit`!
    std::cout << "sum=" << (p.x + p.y + origin.x) << ' ';
    print_user(id);
}
// Output: sum=9 uid=7
```

- **Note:** In C++20, declaring ANY user constructor (even `= default`) makes a type no longer an aggregate — keep aggregates constructor-free!
- **Try This Experiment:** Remove `explicit` and see `print_user(99);` silently compile; put `explicit` back to restore type safety.

#### Walkthrough 2 (Subtle Twist): Member Initializer Lists for `const` & Reference Fields

```cpp
#include <iostream>
#include <string>
#include <utility>

class TaggedMeter {
    const std::string name_;     // MUST be initialized before body!
    int& audit_total_;           // Reference MUST be bound before body!
    int readings_{0};
public:
    TaggedMeter(std::string name, int& total)
        : name_{std::move(name)}, audit_total_{total} {}

    void record(int delta) { ++readings_; audit_total_ += delta; }
    void show() const {
        std::cout << name_ << ":count=" << readings_ << " total=" << audit_total_ << '\n';
    }
};

int main() {
    int shared_total{0};
    TaggedMeter m{"cpu", shared_total};
    m.record(10);
    m.record(25);
    m.show();
}
// Output: cpu:count=2 total=35
```

- **Try This Experiment:** Move `name_ = ...` into the constructor `{}` body and watch the compiler reject assigning to a `const` field!

#### Walkthrough 3 (Production): Invariant-Enforcing `BoundedGauge`

```cpp
#include <algorithm>
#include <iostream>

class BoundedGauge {
    int max_{100};      // Declared BEFORE level_ so level_ can clamp using max_!
    int level_{0};
public:
    BoundedGauge() = default;
    explicit BoundedGauge(int max_limit, int start = 0)
        : max_{std::max(1, max_limit)},
          level_{std::clamp(start, 0, max_)} {}

    void add(int delta) { level_ = std::clamp(level_ + delta, 0, max_); }
    int level() const { return level_; }
    int max() const { return max_; }
    bool is_full() const { return level_ == max_; }
};

int main() {
    BoundedGauge g{50, 40};
    g.add(30);
    const BoundedGauge copy = g;
    g.add(-100);
    std::cout << "copy=" << copy.level() << '/' << copy.max()
              << " full=" << copy.is_full() << " live=" << g.level() << '\n';
}
// Output: copy=50/50 full=1 live=0
```

- **Try This Experiment:** Construct `BoundedGauge bad{-10, 500};` and confirm `bad.max() == 1` and `bad.level() == 1`!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Feature | `struct` | `class` |
| --- | --- | --- |
| Default access / inheritance | `public:` | `private:` |
| Idiomatic C++20 role | Passive aggregates (`Point`, `Alert`) | Types with private state & invariants (`Counter`) |

| Method Signature | Meaning | Works on `const Obj`? |
| --- | --- | --- |
| `int read() const` | `*this` is `const` (observer) | **Yes** |
| `int read()` | `*this` is mutable | **No** |
| `const int read()` | Only return value is `const`; `*this` still mutable! | **No (Trap!)** |

> **Famous Trap + Official Fix — Member Initialization Order & Copy-Init on `explicit`**
>
> **Trap A (Declaration Order Wins!):** C++ ALWAYS initializes members in **class declaration order**, ignoring `: ...` order!
> **Trap B (Implicit Conversion Conflict):** `Counter c = 4;` is copy-initialization and fails when `Counter(int)` is `explicit`.
>
> ```text
> // BUG A: UB! `level_` is declared BEFORE `max_`, so `level_{max_}` reads GARBAGE!
> class BrokenGauge {
>     int level_;      // 1st -> initialized BEFORE max_!
>     int max_;        // 2nd -> UNINITIALIZED during level_ init!
> public:
>     BrokenGauge(int m) : max_{m}, level_{max_} {}  // DANGER!
> };
>
> // BUG B: Rejected by `explicit Counter(int)`:
> Counter c = 4;       // ERROR! Write `Counter c{4};` instead.
> ```
>
> **Official C++20 Fixes:** Declare independent fields first AND match initializer order to declaration order (`-Wall` warns via `-Wreorder`). Mark 1-arg constructors `explicit` by default.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Think of a coin jar that holds at most `capacity` tokens: you can only take out a positive handful if enough tokens are actually inside (otherwise you put nothing in and take nothing out), and refilling extra tokens always stops right at the rim instead of overflowing the jar.
>
> - **Simple Rule** → **Engineering Invariant**: Declare `capacity_` before `tokens_` and enforce `capacity_ >= 1` and `0 <= tokens_ <= capacity_` across construction, all-or-nothing `try_consume`, and `long long`-widened `refill`.
> - **What Breaks First** → **Real Failure Mode**: Allowing `cost <= 0` lets negative charges mint free tokens, `refill(INT_MAX)` overflows 32-bit `int` (UB) without `long long`, and declaring `tokens_` before `capacity_` reads uninitialized memory during construction.

Let's design a **Token Bucket Rate Limiter** (`TokenBucket`) used in API gateways to bound request bursts.

1. **Contract (Inputs, Outputs & Class Invariant):**
   - **Private state:** `int capacity_`, `int tokens_`.
   - **Class Invariant:** `capacity_ >= 1` AND `0 <= tokens_ <= capacity_` ALWAYS.
   - **Operations:** `explicit TokenBucket(int cap)`, `[[nodiscard]] bool try_consume(int cost = 1)` (all-or-nothing), `void refill(int added)`, `int available() const`.
2. **Edge-Case Interrogation:**
   - `cost <= 0`: return `false` (never let negative cost mint tokens!).
   - `refill(-5)`: ignore (`if (added <= 0) return;`).
   - `refill(INT_MAX)`: add in `long long` before clamping to `capacity_` (prevents signed overflow UB).
   - Failed `try_consume`: `tokens_` remains 100% untouched.
3. **Plain-English Plan + Hand-Trace Table:**
   - Declare `capacity_` before `tokens_`; construct `tokens_{capacity_}`. Guard `try_consume` atomically; widen `refill` to `long long`.

| Call | `tokens_` Before | `tokens_` After | Return | Invariant OK? |
| --- | --- | --- | --- | --- |
| `TokenBucket{5}` | — | `5` | — | `0 <= 5 <= 5` |
| `try_consume(3)` | `5` | `2` | `true` | `0 <= 2 <= 5` |
| `try_consume(4)` | `2` | `2` (untouched) | `false` | `0 <= 2 <= 5` |
| `try_consume(-2)` | `2` | `2` (rejected) | `false` | `0 <= 2 <= 5` |
| `refill(10)` | `2` | `5` (capped) | `void` | `0 <= 5 <= 5` |

4. **Annotated Clean Runnable C++20 Code:**

```cpp
#include <algorithm>
#include <iostream>

class TokenBucket {
    int capacity_;   // Declared FIRST so tokens_ can initialize from it!
    int tokens_;
public:
    explicit TokenBucket(int cap)
        : capacity_{std::max(1, cap)}, tokens_{capacity_} {}

    [[nodiscard]] bool try_consume(int cost = 1) {
        if (cost <= 0 || cost > tokens_) {
            return false;
        }
        tokens_ -= cost;
        return true;
    }

    void refill(int added) {
        if (added <= 0) return;
        const long long next = static_cast<long long>(tokens_) + added;
        tokens_ = static_cast<int>(std::min<long long>(next, capacity_));
    }

    int available() const { return tokens_; }
};

int main() {
    TokenBucket bucket{5};
    const bool a = bucket.try_consume(3);
    const bool b = bucket.try_consume(4);
    const bool c = bucket.try_consume(-2);
    bucket.refill(10);
    std::cout << "res=" << a << b << c << " avail=" << bucket.available() << '\n';
}
// Output: res=100 avail=5
```

5. **Scientific Debugging Habit:** Write every class's **1-sentence invariant** above `private:` and test every constructor and non-`const` method against negative, zero, and huge inputs.

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Snapshot-Capable Counter** in the split editor!

#### Starter Blueprint

```cpp
#include <iostream>

class Counter {
    int value_{0};
public:
    Counter() = default;
    explicit Counter(int start) : value_{start} {}
    void tick() { ++value_; }
    int read() const { return value_; }
};

int main() {
    Counter live{4};
    const Counter snapshot = live;
    live.tick();
    std::cout << snapshot.read() << ' ' << live.read() << '\n';
}
// Output: 4 5
```

- **Level 1 · Core:** Add `void reset()` and `void advance(int steps)` (ignoring `steps <= 0`); verify `snapshot.read()` stays `4` when `live` advances.
- **Level 2 · Edge-Case Armor:** Clamp negative starts to `0` in `Counter(int start)` and add C++20 defaulted `bool operator==(const Counter&) const = default;` to compare `snapshot == live`.
- **Level 3 · Senior Engineer Upgrade:** Add `int limit_{100}` declared BEFORE `value_`, cap `tick()`/`advance()` at `limit_`, and expose `int remaining() const`.

**Repair exercise**

Allow `read` to be called on `const Counter snapshot` without weakening `snapshot`'s `const` declaration.

```cpp
#include <iostream>

class Counter {
    int value_{0};
public:
    Counter() = default;
    explicit Counter(int start) : value_{start} {}
    void tick() { ++value_; }
    int read() { return value_; }
};

int main() {
    Counter live{4};
    const Counter snapshot = live;
    live.tick();
    std::cout << snapshot.read() << ' ' << live.read() << '\n';
}
```

**Target stdout**

```text
4 5
```

**Verify the repair**

```sh
g++ -std=c++20 -pthread -O1 -Wall -Wextra -Wpedantic lab.cpp -o lab
./lab
```

**Solution and reasoning**

Replace `int read()` with `int read() const`. A `const` receiver (`snapshot`) can only invoke `const`-qualified member functions (`const Counter* this`).
"""
    return {
        "id": "cpp-04-syntax-classes",
        "order": 64,
        "language": "cpp",
        "module": 4,
        "phase": 0,
        "phase_title": "Phase 0 · Complete Syntax Bootcamp",
        "day": 1,
        "sprint_minutes": 45,
        "title": "Class invariants and special members",
        "summary": "Encapsulate state behind class invariants using private fields, member initializer lists, explicit constructors, const methods, and = default.",
        "body_md": body,
        "builtins": [
            {"name": "struct", "signature": "struct Point { int x; int y; };", "summary": "User-defined type defaulting to public access; ideal for passive aggregates."},
            {"name": "class", "signature": "class Counter { ... };", "summary": "User-defined type defaulting to private access; ideal for enforcing invariants."},
            {"name": "Member initializer list", "signature": "C(int n) : value_{n} {}", "summary": "Construct fields directly before body runs; required for const/ref members."},
            {"name": "explicit", "signature": "explicit Counter(int n)", "summary": "Block accidental implicit conversions while permitting direct construction."},
            {"name": "const member function", "signature": "int read() const", "summary": "Promise not to mutate *this, enabling calls on const objects and const&."},
            {"name": "= default", "signature": "Counter() = default;", "summary": "Request compiler-generated special members using in-class defaults."},
            {"name": "= delete", "signature": "C(const C&) = delete;", "summary": "Forbid an unwanted operation (like copying a unique resource) at compile time."},
        ],
        "starter": starter,
        "syntax_drill": {
            "prompt": "Allow read on the const snapshot without weakening the snapshot declaration.",
            "broken_code": broken,
            "expected_stdout": "4 5\n",
        },
        "quiz": [
            {
                "id": "cpp-m04-q1",
                "kind": "concept",
                "question": "What is the default member access inside a `class` before any access label?",
                "options": ["private", "public", "protected", "package"],
                "answer": 0,
                "explanation": "A `class` defaults to `private:` access (and private inheritance), whereas `struct` defaults to `public:`.",
            },
            {
                "id": "cpp-m04-q2",
                "kind": "predict",
                "question": "Given `class Counter { int value_{0}; public: Counter() = default; int read() const { return value_; } };`, what does `Counter{}.read()` return?",
                "options": ["1", "0", "4", "Indeterminate garbage"],
                "answer": 1,
                "explanation": "The defaulted constructor initializes `value_` from its in-class initializer `{0}`.",
            },
            {
                "id": "cpp-m04-q3",
                "kind": "bug",
                "question": "Which initialization is rejected when `Counter` declares `explicit Counter(int)`?",
                "options": ["Counter c{4};", "Counter c(4);", "Counter c = 4;", "Counter c{};"],
                "answer": 2,
                "explanation": "`Counter c = 4;` is copy-initialization, which refuses to call an `explicit` converting constructor.",
            },
            {
                "id": "cpp-m04-q4",
                "kind": "concept",
                "question": "What determines the order in which a class's non-static data members are initialized?",
                "options": ["Alphabetical order", "Order in the constructor's `: ...` list", "First use in body", "Their declaration order inside the class"],
                "answer": 3,
                "explanation": "Members always initialize strictly in their top-to-bottom declaration order inside the class.",
            },
            {
                "id": "cpp-m04-q5",
                "kind": "bug",
                "question": "Which qualifier on `read` lets `const Counter snapshot` call `snapshot.read()`?",
                "options": ["Trailing `const` (`int read() const`)", "Leading `const` (`const int read()`)", "`explicit`", "`inline`"],
                "answer": 0,
                "explanation": "Trailing `const` qualifies the implicit `this` pointer as `const Counter*`, permitting calls on `const` receivers.",
            },
        ],
    }
