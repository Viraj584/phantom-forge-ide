"""Deep C++20 Chapters 11-12: OOP/Vtables & Move Semantics/Perfect Forwarding."""

from . import make_lesson

# ─────────────────────────────────────────────────────────────────────────────
# CHAPTER 11 · Virtual dispatch, slicing and static polymorphism
# ─────────────────────────────────────────────────────────────────────────────

_CH11_STARTER = r"""#include <iostream>

struct Base {
    virtual int code() const { return 1; }
    virtual ~Base() = default;
};

struct Child final : Base {
    int code() const override { return 2; }
};

int read(const Base& b) {
    return b.code();
}

int main() {
    Child child;
    Base copy = child;  // Slicing! Only the Base subobject is copied.
    std::cout << read(child) << ' ' << read(copy) << '\n';
}
"""

_CH11_BROKEN = r"""#include <iostream>

struct Base {
    virtual int code() const { return 1; }
    virtual ~Base() = default;
};

struct Child final : Base {
    int code() const override { return 2; }
};

int read(Base b) {
    return b.code();
}

int main() {
    Child child;
    Base copy = child;  // Slicing! Only the Base subobject is copied.
    std::cout << read(child) << ' ' << read(copy) << '\n';
}
"""

_CH11_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Let's slow down and picture a real-world problem before touching a single keyword.

Suppose you are writing a graphics engine or a billing system. Your main loop has a list of shapes — `Circle`, `Square`, `Triangle` — and later a plugin author might add `Hexagon` *without recompiling your main loop*. You want your engine to ask every item, *"What is your area?"* without writing a giant `if / else if` chain checking every possible type.

In C++, this superpower is called **dynamic polymorphism** (literally *"many shapes, chosen at runtime"*), and it is powered by **virtual functions**.

#### The Everyday Analogy: A Dish Stamped with Its Kitchen's Menu Card
Imagine every object in memory is a **plate of food** on a counter:
- A plain `struct` (no `virtual` functions) carries only its data (`int side = 3;`) — **zero hidden paperwork**.
- The moment you mark even **one** method `virtual`, the compiler stamps a hidden **menu-card pointer** — a **`vptr`** (8 bytes on 64-bit CPUs) — onto every instance of that class.
- That `vptr` points to a shared, read-only lookup sheet stored once per class — a **`vtable`** (virtual method table) listing the exact function addresses for *that* concrete class (`Square::area`, `Square::~Square`).

Unpack two essential terms:
1. **Static type:** the type written in source code (`const Shape& s`). The compiler checks legal member names and overloads against the static type.
2. **Dynamic type:** the actual concrete object at that address at runtime (`Square`). Calling a `virtual` function through a pointer or reference follows `vptr` → `vtable` to the dynamic type's overrider!

**Object slicing** happens when you copy a derived object into a base value (`Base copy = child;`): like stuffing a 3-layer cake into a 1-layer box, C++ copies **only** the `Base` subobject and sets `copy`'s `vptr` to `Base`'s `vtable`. The derived state is permanently lost.

> **Standard vs. ABI:** ISO C++20 specifies virtual dispatch *behavior*, not table layout; `vptr`/`vtable` is the universal ABI implementation (Itanium C++ ABI on Linux/macOS, MSVC ABI on Windows).

---

### 2. Under the Hood: Object Layout, CPU Cache & Compiler Internals

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A `Child` box is taller because it holds both a pointer card to the `Child` recipe sheet AND its own extra toy (`extra = 99`), so handing someone a reference (`const Base&`) lets them read the real `Child` card without copying anything. But stuffing `Child` into a smaller `Base` box (`Base copy = child;`) lops off the extra toy and swaps the card for the `Base` sheet — so `copy` permanently forgets it was ever a `Child`!
>
> - **Pointer card aimed at a shared recipe sheet** → **`vptr` & read-only `.rodata` `vtable`**: Calling `ref.code()` loads `*(ref.vptr)[0]`, jumping to `Child::code()` (`2`) via the dynamic type with zero bytes copied.
> - **Lopping off the extra toy to fit a smaller box** → **Object slicing (`Base copy = child`)**: Copies only the 8-byte `Base` subobject, discards `extra`, and resets `copy`'s `vptr` to `Base`'s `vtable` (`1`).
> - **Skip the card lookup when every shape is known early** → **Devirtualization (`final`) & CRTP**: Marking leaf classes `final` helps compilers eliminate indirect `CALL`s, and CRTP resolves dispatch at compile time with zero `vptr` overhead.

Inspect the exact 64-bit memory layout (`sizeof(void*) == 8`) BEFORE and AFTER slicing `Child` into `Base`:

```text
BEFORE SLICING: Child child{ extra = 99 }  (16 bytes on stack)
  child (0x7ff0)                        Read-only .rodata
  +------------------+                  +-------------------------+
  | vptr = 0x402100 -+----------------► | Child vtable (0x402100) |
  | int extra = 99   | (4B + 4B pad)    |  [0] Child::code()      |
  +------------------+                  |  [1] Child::~Child()    |
                                        +-------------------------+
  const Base& ref = child;   // ZERO bytes copied! Dynamic type stays Child.
  ref.code()  ==>  *(ref.vptr)[0]  ==>  Child::code()  ==>  2

AFTER SLICING: Base copy = child;  (8 bytes — Child fields GONE!)
  copy (0x7fe8)                         Read-only .rodata
  +------------------+                  +-------------------------+
  | vptr = 0x402080 -+----------------► | Base vtable (0x402080)  |
  +------------------+                  |  [0] Base::code()       |
  (NO room for extra!)                  |  [1] Base::~Base()      |
                                        +-------------------------+
  copy.code() ==>  *(copy.vptr)[0] ==>  Base::code()   ==>  1
```

A virtual call does two pointer loads (`vptr`, then `vtable[slot]`) plus an indirect `CALL` — blocking inlining unless the compiler proves the exact type (**devirtualization**, aided by `final`). When the type set is closed and hot loops demand full inlining, use **CRTP** static polymorphism!

#### Line-by-Line Hand-Trace Table (Reference vs. Sliced Copy)

| Step | Line | Memory / State | Why |
|---|---|---|---|
| 1 | `Child child;` | `child` gets `vptr` → `Child` vtable. | Derived ctor installs `Child`'s vtable after constructing `Base`. |
| 2 | `Base copy = child;` | New `Base` object `copy` (`vptr` → `Base` vtable). | Copies only `Base` subobject; `Child` state is sliced off. |
| 3 | `read(child)` | `const Base& b` aliases `child` at `0x7ff0`. | Reference binding makes zero copies; dynamic type stays `Child`. |
| 4 | `b.code()` on `child` | `vptr` → `Child::code()` → returns `2`. | Virtual dispatch uses the object's dynamic type. |
| 5 | `read(copy)` → `b.code()` | `b` aliases `copy` → `Base::code()` → `1`. | `copy` is a real `Base`; binding a ref cannot restore sliced data. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Abstract Interface & Safe Polymorphic Ownership
When you write `= 0` on a virtual method, you create a **pure virtual** function. Any class with at least one pure virtual function is **abstract** — you cannot instantiate it directly, which makes accidental slicing into a `Shape` value a **compile-time error**! Notice we store heterogeneous shapes via `std::unique_ptr<Shape>` and give `Shape` a `virtual ~Shape() = default;`.

```cpp
#include <iostream>
#include <memory>
#include <vector>

struct Shape {
    virtual int area() const = 0;      // Pure virtual: every derived class MUST implement
    virtual ~Shape() = default;        // Crucial: enables safe deletion through Shape*
};

struct Square final : Shape {
    int side;
    explicit Square(int s) : side(s) {}
    int area() const override { return side * side; }
};

struct Rect final : Shape {
    int w, h;
    Rect(int width, int height) : w(width), h(height) {}
    int area() const override { return w * h; }
};

int main() {
    std::vector<std::unique_ptr<Shape>> canvas;
    canvas.push_back(std::make_unique<Square>(4));
    canvas.push_back(std::make_unique<Rect>(3, 5));

    int total = 0;
    for (const auto& shape : canvas) {
        total += shape->area();  // Dynamic dispatch via each object's vptr!
    }
    std::cout << "Total area: " << total << '\n';
}
```

#### Walkthrough 2 (Subtle Twist): Measuring `vptr` Overhead & Construction/Destruction Dispatch
Watch two facts that surprise almost every C++ learner:
1. Adding `virtual` increases `sizeof` by one pointer (plus alignment padding) — `Plain` is 4 bytes, while `Poly` is 16 bytes on 64-bit platforms!
2. During `Base`'s constructor and destructor, the object **is not yet (or no longer) a `Derived`**. So calling a virtual method from `Base`'s constructor dispatches to `Base`'s version, never `Derived`'s (which hasn't even initialized its members yet!).

```cpp
#include <iostream>

struct Plain { int x = 1; };
struct Poly {
    int x = 1;
    virtual int id() const { return 10; }
    virtual ~Poly() = default;
};

struct LoggerBase {
    LoggerBase() { std::cout << "ctor sees tag=" << tag() << '\n'; }
    virtual int tag() const { return 1; }
    virtual ~LoggerBase() = default;
};

struct LoggerDerived final : LoggerBase {
    int secret = 99;
    int tag() const override { return secret; }
};

int main() {
    std::cout << "sizeof(Plain)=" << sizeof(Plain)
              << " sizeof(Poly)=" << sizeof(Poly) << '\n';
    LoggerDerived d;
    std::cout << "after ctor tag=" << d.tag() << '\n';
}
```

#### Walkthrough 3 (Production): Zero-Overhead Static Polymorphism with CRTP
What if your physics engine calls `.value()` 100 million times per second on a closed set of known types? Paying for an 8-byte `vptr` and an indirect call per object can hurt cache density and block inlining. Enter **CRTP (Curiously Recurring Template Pattern)**: pass the derived class `D` as a template parameter to its own base `Twice<D>`. Notice the **private constructor + `friend D`** guard — it stops someone from accidentally writing `struct Bug : Twice<OtherClass>`!

```cpp
#include <iostream>

template <class Derived>
class Measurable {
    friend Derived;              // Only Derived itself can construct Measurable<Derived>
    Measurable() = default;
public:
    int doubled() const {
        // Compile-time downcast: zero vptr, zero vtable, 100% inlinable!
        return 2 * static_cast<const Derived&>(*this).raw_value();
    }
};

struct Meter : Measurable<Meter> {
    int reading;
    explicit Meter(int r) : reading(r) {}
    int raw_value() const { return reading; }
};

int main() {
    Meter m{21};
    std::cout << "sizeof(Meter)=" << sizeof(Meter)
              << " doubled=" << m.doubled() << '\n';
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Dimension | Dynamic Polymorphism (`virtual`) | Static Polymorphism (CRTP) |
|---|---|---|
| Dispatch time | Runtime (via `vptr` → `vtable`) | Compile time (via template instantiation) |
| Object memory overhead | +1 pointer (`vptr`, typically 8B) per object | 0 bytes (Empty Base Optimization applies) |
| Heterogeneous containers | Yes: `std::vector<std::unique_ptr<Base>>` | No: `Base<A>` and `Base<B>` are distinct types |
| Compiler inlining | Hard (requires devirtualization proof) | Trivial — completely inlined |
| Best used for | Plugins, UI trees, open-ended interfaces | Hot numeric loops, mixins, zero-overhead abstractions |

> **Famous Trap + Official Fix — Missing `virtual ~Base()` Causes Undefined Behavior**
>
> **Trap:** Deleting a `Derived` object through a `Base*` (including `std::unique_ptr<Base>`) when `~Base()` is **not** `virtual` is **Undefined Behavior**! In practice, `Derived`'s destructor never runs, leaking every `std::string`, `std::vector`, or file handle inside `Derived`.
>
> ```text
> // BUG: non-virtual destructor!
> struct Base { ~Base() {} };
> struct Derived : Base { std::vector<int> data{1, 2, 3}; };
> std::unique_ptr<Base> p = std::make_unique<Derived>();
> // Scope ends -> calls ~Base() ONLY -> UB & leaked Derived::data!
> ```
>
> **Official Fix (Herb Sutter's Guideline):** A polymorphic base class destructor must be **either** `public` and `virtual` (`virtual ~Base() = default;`), **or** `protected` and non-virtual (which forbids `delete base_ptr` at compile time). Also mark every overriding method with `override` so a missing `const` or mismatched parameter type becomes an immediate compiler error instead of silently creating a brand-new unrelated function!

> **Famous Trap + Official Fix — Object Slicing in Function Parameters or Value Containers**
>
> **Trap:** Writing `void process(Base b)` or `std::vector<Base>` copies only the `Base` subobject and silently discards all derived members and derived overrides.
>
> **Official Fix:** Accept polymorphic objects by `const Base&` (read-only) or `Base&` (mutating), store owning collections as `std::vector<std::unique_ptr<Base>>`, and make base classes **abstract** (`= 0`) or delete copy operations on polymorphic bases (`Base(const Base&) = delete;`).

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Never let anyone photocopy a base plug (`Sink`) into a plain box, always make sure unplugging a base handle knows how to clean up whatever real gadget is attached, and ignore empty (`nullptr`) slots before broadcasting a signal!
>
> - **Simple Rule** → **Engineering Invariant**: Keep `Sink` abstract and non-copyable (`Sink(const Sink&) = delete;`) with `virtual ~Sink() = default;`, own concrete `final` sinks via `std::unique_ptr<Sink>`, and guard `if (s)` before calling `s->emit(v)`.
> - **What Breaks First** → **Real Failure Mode**: Omitting `virtual ~Sink()` triggers Undefined Behavior (and leaks derived resources) when `std::unique_ptr<Sink>` destroys a `Derived` object, while copyable bases invite silent object slicing and missing `override` hides signature typos.

**Systems Problem:** Build a **Telemetry Sink Router** broadcasting metrics to heterogeneous sinks (`SumSink`, `PeakSink`) with guaranteed derived cleanup and compile-time slicing immunity.

1. **Contract:** Own polymorphic `Sink` objects via `std::unique_ptr<Sink>`; `Sink` is abstract and non-copyable (`virtual ~Sink() = default;`); `publish(int)` dispatches to every registered sink.
2. **Edge-Case Interrogation:** Missing `const`/typos → caught by `override`; `nullptr` sink passed to `add()` → ignored defensively; unwanted subclassing → closed with `final` (also enables devirtualization).
3. **Plain-English Plan & Hand-Trace:** Abstract non-copyable `Sink` base, `final` concrete sinks, `Router` holding `std::vector<std::unique_ptr<Sink>>`.

| Step | Call | `SumSink::total` | `PeakSink::peak` | Why |
|---|---|---|---|---|
| 1 | `router.publish(12)` | `12` | `12` | Dispatches through each sink's `vptr`. |
| 2 | `router.publish(5)` | `17` | `12` | `PeakSink` keeps `12` (`5 < 12`). |
| 3 | `router.publish(20)` | `37` | `20` | Both sinks update cleanly. |
| 4 | `~Router()` | destroyed | destroyed | `unique_ptr<Sink>` calls `virtual ~Sink()`. |

4. **Annotated Clean Runnable C++20 Code**

```cpp
#include <algorithm>
#include <iostream>
#include <limits>
#include <memory>
#include <vector>

class Sink {
public:
    virtual ~Sink() = default;
    virtual void emit(int value) = 0;
    Sink(const Sink&) = delete;             // Blocks accidental slicing!
    Sink& operator=(const Sink&) = delete;
protected:
    Sink() = default;
};

struct SumSink final : Sink {
    int total = 0;
    void emit(int v) override { total += v; }
};

struct PeakSink final : Sink {
    int peak = std::numeric_limits<int>::min();
    void emit(int v) override { peak = std::max(peak, v); }
};

int main() {
    auto sum = std::make_unique<SumSink>();
    auto peak = std::make_unique<PeakSink>();
    const SumSink* sv = sum.get();
    const PeakSink* pv = peak.get();

    std::vector<std::unique_ptr<Sink>> sinks;
    sinks.push_back(std::move(sum));
    sinks.push_back(std::move(peak));
    for (int v : {12, 5, 20}) {
        for (auto& s : sinks) if (s) s->emit(v);
    }
    std::cout << "sum=" << sv->total << " peak=" << pv->peak << '\n';
}
```

5. **Scientific Debugging Habit:** When virtual dispatch misbehaves, (1) add `override` to catch silent signature mismatches, (2) temporarily delete `Base(const Base&)` so the compiler flags every hidden slice site, and (3) run `-fsanitize=address` to confirm derived destructors ran with zero leaks.

---

### 6. Build-It-Yourself Mini-Project Lab

#### Starter Blueprint (Matches the Split Editor)

```cpp
#include <iostream>

struct Base {
    virtual int code() const { return 1; }
    virtual ~Base() = default;
};

struct Child final : Base {
    int code() const override { return 2; }
};

int read(const Base& b) {
    return b.code();
}

int main() {
    Child child;
    Base copy = child;  // Slicing! Only the Base subobject is copied.
    std::cout << read(child) << ' ' << read(copy) << '\n';
}
```

- **Level 1 · Core:** Replace `Base` with an abstract `LineItem` (`virtual int cents() const = 0; virtual ~LineItem() = default;`), build `FlatItem` and `QuantityItem`, store them in `std::vector<std::unique_ptr<LineItem>>`, and print the total.
- **Level 2 · Edge-Case Armor:** Delete copy operations on `LineItem` to forbid slicing, mark concrete items `final`, and clamp negative discounts with `std::max(0, ...)`.
- **Level 3 · Senior Engineer Upgrade:** Build a CRTP mixin `Printable<Derived>` calling `static_cast<const Derived&>(*this).cents()` and prove zero `vptr` overhead via `static_assert(sizeof(FastItem) == sizeof(int))`.

**Repair exercise**

Fix the broken `read` function so `child` keeps its dynamic type across the call boundary and prints `2 1` instead of `1 1`.

```cpp
// Broken version: `read` takes `Base` by value and slices `child`!
int read(Base b) {
    return b.code();
}
```
"""

# ─────────────────────────────────────────────────────────────────────────────
# CHAPTER 12 · Value categories and ownership transfer
# ─────────────────────────────────────────────────────────────────────────────

_CH12_STARTER = r"""#include <iostream>
#include <utility>

const char* route(int&) { return "borrow"; }
const char* route(int&&) { return "consume"; }

template <class T>
const char* relay(T&& value) {
    return route(std::forward<T>(value));
}

int main() {
    int n = 9;
    std::cout << relay(n) << ' ' << relay(9) << '\n';
}
"""

_CH12_BROKEN = r"""#include <iostream>
#include <utility>

const char* route(int&) { return "borrow"; }
const char* route(int&&) { return "consume"; }

template <class T>
const char* relay(T&& value) {
    return route(std::move(value));
}

int main() {
    int n = 9;
    std::cout << relay(n) << ' ' << relay(9) << '\n';
}
"""

_CH12_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine owning a moving truck packed with 10,000 boxes (`std::vector<int>` owning a 10 MB heap buffer):
- **Copying** buys a second truck and clones all 10,000 boxes ($O(N)$), then crushes the temporary source truck!
- **Moving** hands over the truck's keys (`b.ptr = a.ptr; a.ptr = nullptr;`) in **$O(1)$** — zero allocations, zero byte copies!

To know *when* stealing keys is safe, C++ classifies every **expression** into a **value category**:
1. **`lvalue`:** has persistent identity (`n`, `a[i]`, and even a named `int&& x`!). Cannot be stolen automatically.
2. **`prvalue`:** pure temporary (`42`, `Box{7}`). Since C++17, returning a prvalue constructs directly in place (**guaranteed copy elision**).
3. **`xvalue`:** expiring object whose resources may be stolen — produced by `std::move(x)`!

> **`std::move(x)` moves ZERO bytes!** It is purely `static_cast<T&&>(x)` — labeling `x` as an expiring xvalue so a receiving `T&&` overload can steal its resource. And **`std::forward<T>(x)`** inside a forwarding wrapper `template<class T> f(T&& x)` is a **conditional cast** that forwards lvalues as lvalues and rvalues as rvalues!

---

### 2. Under the Hood: Object Layout, CPU Cache & Compiler Internals

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Instead of hauling 1,024 boxes into a second moving truck, moving just hands truck `a`'s warehouse key (`0x6000`) to truck `b` and wipes `a`'s pocket clean (`nullptr`) so `a` doesn't accidentally bulldoze the warehouse later. And inside a forwarding relay (`T&&`), any lvalue sticky note (`&`) always beats `&&` when reference types collapse — so `std::forward<T>` hands lvalues along gently while letting temporaries be stolen!
>
> - **Stamping "keep," "expiring," or "brand-new" on every expression** → **C++20 value categories (`lvalue`, `xvalue`, `prvalue`)**: Persistent named objects (`n`, even a named `int&&`) are lvalues, `std::move(n)` tags an expiring xvalue, and literals (`42`) are prvalues.
> - **Handing over the key and wiping the old pocket to `nullptr`** → **Move transfer via `std::exchange(other.data_, nullptr)`**: Transfers heap ownership in O(1) with zero allocations, leaving `a` empty so `delete[] nullptr` is a guaranteed no-op.
> - **Sticky `&` winning whenever references merge** → **Reference collapsing & `std::forward<T>(value)`**: `int& &&` collapses to `int&` (`route(int&)` → `"borrow"`), while `int &&` stays `int&&` (`route(int&&)` → `"consume"`), preserving caller category where bare `value` would always be an lvalue.

First, visualize the C++20 Value Category taxonomy:

```text
                       [ C++20 Expression ]
                       /                  \
              [ glvalue ]                [ rvalue ]
             (has identity)          (safe to steal from)
              /         \                /          \
        [ lvalue ]     [ xvalue ] <-----+        [ prvalue ]
       e.g. `n`,      e.g. `std::move(n)`       e.g. `42`, `Box{7}`
       named `int&&`  (identity + expiring!)    (temporary initializer)
```

Now trace the exact heap pointer ownership BEFORE and AFTER moving a RAII `Buffer` (using `std::exchange(other.data_, nullptr)`):

```text
BEFORE MOVE: Buffer a(1024);   // a owns heap block at 0x6000
=======================================================================
  Stack:                                   Heap:
  a = [ data_: 0x6000 | size_: 1024 ] ───► [ 1024 bytes of payload ]

STEP: Buffer b(std::move(a));  // Calls Buffer::Buffer(Buffer&& other) noexcept
  1. b.data_ = std::exchange(a.data_, nullptr);
  2. b.size_ = std::exchange(a.size_, 0);

AFTER MOVE:  ZERO heap allocations! ZERO byte copies!
=======================================================================
  Stack:                                   Heap:
  a = [ data_: nullptr | size_: 0   ]      (a is now in a valid, empty state!)
  b = [ data_: 0x6000  | size_: 1024] ───► [ 1024 bytes of payload ]

When `a` dies: `delete[] nullptr;` is a guaranteed no-op!
When `b` dies: `delete[] 0x6000;` frees the buffer exactly once!
```

Now look at how **Reference Collapsing** makes forwarding references (`template<class T> void relay(T&& value)`) work under the hood:
- Rule: Whenever references collapse, **an lvalue reference `&` is sticky — it always wins!**
  - `T&  &&` → `T&`
  - `T&& & ` → `T&`
  - `T&  & ` → `T&`
  - `T&& &&` → `T&&` (the ONLY way to end up with `&&`!)

#### Line-by-Line Hand-Trace Table (`relay(n)` vs `relay(9)`)

| Step | Expression | Deduced `T` | Parameter `T&&` after collapsing | `std::forward<T>(value)` result | Overload selected |
|---|---|---|---|---|---|
| 1 | `int n = 9;` | — | — | — | `n` is an lvalue on the stack (`0x7ff0`). |
| 2 | `relay(n)` | `T = int&` | `int& &&` → `int&` | `static_cast<int& &&>(value)` → `int&` (lvalue) | `route(int&)` → `"borrow"` |
| 3 | `relay(9)` | `T = int` | `int &&` → `int&&` | `static_cast<int&&>(value)` → `int&&` (xvalue) | `route(int&&)` → `"consume"` |
| 4 | Inside `relay`, writing bare `value` | either | named variable! | Bare `value` is ALWAYS an lvalue! | Would call `route(int&)` every time without `std::forward`! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Proving a Named `int&&` Is Still an Lvalue!
Read this carefully and predict the output before looking! `x` has type `int&&`, yet inside `pick(x)` it has a **name** and a persistent address — so the expression `x` is an **lvalue**!

```cpp
#include <iostream>
#include <utility>

char pick(int&)       { return 'L'; }
char pick(const int&) { return 'C'; }
char pick(int&&)      { return 'R'; }

int main() {
    int&& x = 4;             // x binds to temporary 4, extending its lifetime
    const int k = 10;

    std::cout << pick(x) << ' '              // L: named variable x is an lvalue!
              << pick(std::move(x)) << ' '   // R: std::move(x) produces an xvalue
              << pick(4) << ' '              // R: literal 4 is a prvalue
              << pick(std::move(k)) << '\n'; // C: const int&& cannot bind to int&& -> falls back to copy/const&!
}
```

#### Walkthrough 2 (Subtle Twist): Why `noexcept` on Your Move Constructor Is Worth 10x Speed
When `std::vector` grows its capacity and relocates elements to a bigger heap buffer, it promises the **strong exception guarantee** (if an element throws halfway through relocation, the original vector remains uncorrupted). If moving element #5 threw an exception, elements #0–#4 would already be gutted! Therefore, **`std::vector` refuses to call your move constructor unless it is marked `noexcept`** — it silently falls back to **copying** every element! Watch the live counter prove it:

```cpp
#include <iostream>
#include <vector>

struct LoudNoThrow {
    inline static int copies = 0, moves = 0;
    LoudNoThrow() = default;
    LoudNoThrow(const LoudNoThrow&) { ++copies; }
    LoudNoThrow(LoudNoThrow&&) noexcept { ++moves; }  // noexcept unlocks vector moves!
};

struct LoudMayThrow {
    inline static int copies = 0, moves = 0;
    LoudMayThrow() = default;
    LoudMayThrow(const LoudMayThrow&) { ++copies; }
    LoudMayThrow(LoudMayThrow&&) { ++moves; }         // Missing noexcept -> vector COPIES!
};

int main() {
    std::vector<LoudNoThrow> a;
    for (int i = 0; i < 8; ++i) a.emplace_back();

    std::vector<LoudMayThrow> b;
    for (int i = 0; i < 8; ++i) b.emplace_back();

    std::cout << "noexcept: copies=" << LoudNoThrow::copies
              << " moves=" << LoudNoThrow::moves << '\n';
    std::cout << "throwing: copies=" << LoudMayThrow::copies
              << " moves=" << LoudMayThrow::moves << '\n';
}
```

#### Walkthrough 3 (Production): Rule of Five vs. Rule of Zero + Move-Only Owner
First choice in C++20: **Rule of Zero** — compose `std::unique_ptr`, `std::vector`, `std::string`, and write **zero** custom destructors or move/copy operations; the compiler generates optimal `noexcept` moves for you.
Only when you directly manage a raw handle (raw pointer, OS file descriptor, GPU buffer) should you write the **Rule of Five** — because declaring a custom destructor *suppresses* implicit move generation!

```cpp
#include <cstddef>
#include <iostream>
#include <utility>

class RawPacket {
    int* data_ = nullptr;
    std::size_t len_ = 0;
public:
    explicit RawPacket(std::size_t n, int fill) : data_(new int[n]), len_(n) {
        for (std::size_t i = 0; i < len_; ++i) data_[i] = fill;
    }
    ~RawPacket() { delete[] data_; }

    // Move-only: forbid accidental expensive copies
    RawPacket(const RawPacket&) = delete;
    RawPacket& operator=(const RawPacket&) = delete;

    // Steal pointer & length atomically with std::exchange
    RawPacket(RawPacket&& other) noexcept
        : data_(std::exchange(other.data_, nullptr)),
          len_(std::exchange(other.len_, 0)) {}

    RawPacket& operator=(RawPacket&& other) noexcept {
        if (this != &other) {                       // Critical self-move guard!
            delete[] data_;                         // Release our old buffer first
            data_ = std::exchange(other.data_, nullptr);
            len_ = std::exchange(other.len_, 0);
        }
        return *this;
    }

    std::size_t size() const noexcept { return len_; }
    int first() const { return len_ ? data_[0] : -1; }
};

int main() {
    RawPacket p1(4, 77);
    RawPacket p2 = std::move(p1);
    std::cout << "p1.size=" << p1.size()
              << " p2.size=" << p2.size()
              << " p2.first=" << p2.first() << '\n';
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Idiom | What It Does | When to Use | Classic Pitfall |
|---|---|---|---|
| `std::move(x)` | Unconditional cast to `T&&` (xvalue) | Handing off a local/member you will not read again | Moving a `const` object silently copies! |
| `std::forward<T>(x)` | Casts to `T&&` *only* if `T` wasn't deduced as lvalue ref | Inside `template<class T> f(T&& x)` forwarding wrappers | Forwarding the same parameter twice! |
| `std::exchange(a, b)` | Replaces `a` with `b` and returns old `a` | Move constructors & move assignment operators | Forgetting to zero out `size_` alongside `ptr_` |
| `return local;` | Eligible for **NRVO** (zero copy, zero move!) or implicit move | Returning local variables by value | Writing `return std::move(local);` **blocks NRVO**! |

> **Famous Trap + Official Fix — `return std::move(local);` Makes Code SLOWER!**
>
> **Trap:** Beginners try to "help" the compiler optimize a return value by writing:
> ```text
> std::string make_banner() {
>     std::string s = "Phantom Forge";
>     return std::move(s);  // PESSIMIZATION! Breaks NRVO!
> }
> ```
> **Why:** Named Return Value Optimization (NRVO) constructs `s` directly inside the caller's stack slot — **0 copies AND 0 moves**. Wrapping `s` in `std::move(s)` changes the returned expression from a local variable name to a function call returning `std::string&&`, legally forbidding NRVO! Even when NRVO cannot apply, C++20 automatically treats an eligible returned local as an rvalue anyway.
>
> **Official Fix:** Simply write `return s;`. Let NRVO eliminate even the move!

> **Famous Trap + Official Fix — Moving a `const` Object Silently Copies**
>
> **Trap:** `const std::string s = "huge"; std::string t = std::move(s);` compiles with zero warnings, yet performs a full **heap copy**! Because `std::move(s)` produces `const std::string&&`, which cannot bind to `std::string(std::string&&)` (moving needs to mutate the source!), so overload resolution silently selects `std::string(const std::string&)`.
>
> **Official Fix:** Never declare an object `const` if you intend to move from it.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** A good mailroom forwards every package exactly as the sender labeled it — photocopying a letter the sender still needs, moving a disposable package straight into the envelope once (never twice!), and promising the post office it won't drop the box mid-move.
>
> - **Simple Rule** → **Engineering Invariant**: Rely on Rule of Zero + `std::forward<Args>(args)...` (forwarded at most once) and prvalue guaranteed copy elision in `make_envelope`, backed by `static_assert(std::is_nothrow_move_constructible_v<Envelope<T>>)`.
> - **What Breaks First** → **Real Failure Mode**: Writing `std::move` instead of `std::forward` steals a caller's live lvalue, forwarding an argument twice reads a gutted object, and omitting `noexcept` forces `std::vector` to fall back to O(N) copying on growth.

**Systems Problem:** Build a **Zero-Copy Generic Factory (`make_envelope`)** wrapping both copyable (`Tracked`) and move-only (`std::unique_ptr`) payloads while preserving exact caller value categories.

1. **Contract:** Forward arbitrary `Args&&...` straight into `T payload` with **0 redundant copies**; `static_assert(std::is_nothrow_move_constructible_v<Envelope<T>>)` holds whenever `T` is nothrow-movable.
2. **Edge-Case Interrogation:** Lvalue arg → must copy (never steal caller's live variable!); rvalue/moved arg → must move; self-move `e = std::move(e)` → must leave valid state; never forward an argument twice!
3. **Plain-English Plan & Hand-Trace:** Use **Rule of Zero** on `Envelope<T>` + perfect-forwarding constructor + prvalue return (C++17 guaranteed copy elision).

| Step | Call | Deduced Category | Copies | Moves | State |
|---|---|---|---|---|---|
| 1 | `make_envelope<Tracked>(1, a)` | lvalue `Tracked&` | `1` | `0` | `a` stays intact; envelope gets copy. |
| 2 | `make_envelope<Tracked>(2, std::move(a))` | xvalue `Tracked&&` | `1` | `1` | Ownership stolen cleanly from `a`. |
| 3 | `make_envelope<unique_ptr<int>>(3, ...)` | prvalue | `0` | `1` | Move-only types compile cleanly! |

4. **Annotated Clean Runnable C++20 Code**

```cpp
#include <iostream>
#include <memory>
#include <string>
#include <type_traits>
#include <utility>

struct Tracked {
    inline static int copies = 0, moves = 0;
    std::string label;
    explicit Tracked(std::string s) : label(std::move(s)) {}
    Tracked(const Tracked& o) : label(o.label) { ++copies; }
    Tracked(Tracked&& o) noexcept : label(std::move(o.label)) { ++moves; }
};

template <class T>
struct Envelope {
    int id;
    T payload;
    template <class... Args>
    explicit Envelope(int i, Args&&... args) : id(i), payload(std::forward<Args>(args)...) {}
};

template <class T, class... Args>
Envelope<T> make_envelope(int id, Args&&... args) {
    return Envelope<T>(id, std::forward<Args>(args)...);  // Guaranteed copy elision!
}

static_assert(std::is_nothrow_move_constructible_v<Envelope<Tracked>>);

int main() {
    Tracked a("alpha");
    auto e1 = make_envelope<Tracked>(1, a);
    auto e2 = make_envelope<Tracked>(2, std::move(a));
    auto e3 = make_envelope<std::unique_ptr<int>>(3, std::make_unique<int>(99));
    std::cout << "copies=" << Tracked::copies << " moves=" << Tracked::moves
              << " e1=" << e1.payload.label << " e3=" << *e3.payload << '\n';
}
```

5. **Scientific Debugging Habit:** Put `static_assert(std::is_nothrow_move_constructible_v<MyType>);` beside every value class stored in `std::vector`, and verify `copies == 0` on hot paths using a 6-line `Tracked` spy class in unit tests.

---

### 6. Build-It-Yourself Mini-Project Lab

#### Starter Blueprint (Matches the Split Editor)

```cpp
#include <iostream>
#include <utility>

const char* route(int&) { return "borrow"; }
const char* route(int&&) { return "consume"; }

template <class T>
const char* relay(T&& value) {
    return route(std::forward<T>(value));
}

int main() {
    int n = 9;
    std::cout << relay(n) << ' ' << relay(9) << '\n';
}
```

- **Level 1 · Core:** Build a move-only `OwnedArray` (Rule of Five with `std::exchange`) managing `int* data_` and `std::size_t len_`. Prove with `std::vector<OwnedArray>` that `emplace_back` causes 0 copies when `noexcept` is present.
- **Level 2 · Edge-Case Armor:** Test self-move assignment (`a = std::move(a);`) and verify `a.size()` stays intact with zero ASan errors.
- **Level 3 · Senior Engineer Upgrade:** Refactor `OwnedArray` into **Rule of Zero** using `std::unique_ptr<int[]>`, and assert `std::is_nothrow_move_assignable_v<OwnedArray>`.

**Repair exercise**

Fix `relay` so it preserves each argument's original value category instead of unconditionally moving every argument. Required stdout: `borrow consume`.

```cpp
// Broken version: std::move steals even the caller's lvalue `n`!
template <class T>
const char* relay(T&& value) {
    return route(std::move(value));
}
```
"""


def lessons() -> list[dict]:
    return [
        make_lesson(
            num=11,
            slug="oop-vtables",
            phase=2,
            phase_title="Phase 2 · OOP, Move Semantics & Templates",
            day=2,
            title="Virtual dispatch, slicing and static polymorphism",
            summary="Trace vptr/vtable dispatch in memory, prevent object slicing and missing virtual destructors, and apply zero-overhead CRTP when types are known at compile time.",
            body_md=_CH11_BODY,
            builtins=[
                {"name": "virtual", "signature": "virtual int area() const", "summary": "Enables runtime dynamic dispatch through base pointers or references."},
                {"name": "override", "signature": "int area() const override", "summary": "Asks the compiler to verify a function truly overrides a base virtual function."},
                {"name": "final", "signature": "struct Square final : Shape", "summary": "Closes a class or virtual method against further derivation/overriding and enables devirtualization."},
                {"name": "virtual destructor", "signature": "virtual ~Base() = default;", "summary": "Ensures deleting a derived object through Base* runs the derived destructor first."},
                {"name": "pure virtual", "signature": "virtual int area() const = 0;", "summary": "Marks a base class abstract so concrete subclasses must supply an implementation."},
                {"name": "std::unique_ptr<Base>", "signature": "std::make_unique<Derived>(...)", "summary": "Owns a heap-allocated polymorphic object safely without slicing."},
                {"name": "CRTP", "signature": "struct D : Base<D>", "summary": "Achieves compile-time static polymorphism via static_cast<Derived&>(*this) with zero vptr overhead."},
            ],
            starter=_CH11_STARTER,
            syntax_drill={
                "prompt": "Keep Child's dynamic type across the read() function boundary without slicing it.",
                "broken_code": _CH11_BROKEN,
                "expected_stdout": "2 1\n",
            },
            quiz=[
                {
                    "id": "cpp-m11-q1",
                    "kind": "predict",
                    "question": "After `Child child; Base copy = child;`, what does `read(copy)` return when `Base::code()` returns 1 and `Child::code()` returns 2?",
                    "options": ["2", "0", "1", "Undefined behavior"],
                    "answer": 2,
                    "explanation": "`Base copy = child` slices off the `Child` subobject and creates a genuine `Base` whose `vptr` points to `Base`'s vtable, so `read(copy)` returns 1.",
                },
                {
                    "id": "cpp-m11-q2",
                    "kind": "bug",
                    "question": "What makes `delete base_ptr;` (or destroying `std::unique_ptr<Base>`) safe when it points to a `Derived` object?",
                    "options": ["A public `virtual` destructor on `Base`", "Marking `Derived` as `final`", "Making `Base` fields `private`", "Having at least one `virtual` method"],
                    "answer": 0,
                    "explanation": "Ordinary deletion through `Base*` requires a virtual destructor on `Base`; otherwise destroying a `Derived` object via `Base*` is Undefined Behavior.",
                },
                {
                    "id": "cpp-m11-q3",
                    "kind": "concept",
                    "question": "Which exact vtable memory layout does the ISO C++20 Standard mandate?",
                    "options": ["One `vptr` at byte offset 0", "Two `vptr`s per object", "No specific layout — only the runtime dispatch behavior", "One vtable copy allocated per object instance"],
                    "answer": 2,
                    "explanation": "C++ specifies the observable behavior of virtual calls; the `vptr`/`vtable` layout is a platform ABI convention (like Itanium C++ ABI), not mandated by the standard.",
                },
                {
                    "id": "cpp-m11-q4",
                    "kind": "bug",
                    "question": "Which specifier catches an accidentally missing `const` on a derived class method intended to override a `const` base virtual function?",
                    "options": ["`inline`", "`override`", "`mutable`", "`explicit`"],
                    "answer": 1,
                    "explanation": "Without `override`, omitting `const` silently defines a new unrelated function that hides the base method; `override` turns that mismatch into a compile error.",
                },
                {
                    "id": "cpp-m11-q5",
                    "kind": "concept",
                    "question": "How does a CRTP base class `Measurable<Meter>` know which concrete method to call without a `vtable`?",
                    "options": ["Via a runtime type tag", "Via its compile-time template argument `Meter`", "Via a dynamic heap lookup", "Via a virtual destructor"],
                    "answer": 1,
                    "explanation": "In CRTP, `Derived` is passed as a template parameter, allowing `static_cast<const Derived&>(*this)` to resolve and inline the call completely at compile time.",
                },
            ],
        ),
        make_lesson(
            num=12,
            slug="move-forwarding",
            phase=2,
            phase_title="Phase 2 · OOP, Move Semantics & Templates",
            day=2,
            title="Value categories and ownership transfer",
            summary="Master lvalues, xvalues, prvalues, noexcept Rule-of-Five move transfers, NRVO, and reference-collapsing perfect forwarding without silent copies.",
            body_md=_CH12_BODY,
            builtins=[
                {"name": "std::move", "signature": "std::move(x)", "summary": "Unconditionally casts an expression to an xvalue (T&&) to enable move overload resolution."},
                {"name": "std::forward", "signature": "std::forward<T>(x)", "summary": "Conditionally casts a deduced forwarding reference back to its original lvalue/rvalue category."},
                {"name": "std::exchange", "signature": "std::exchange(obj, new_val)", "summary": "Replaces obj with new_val and returns its previous value—ideal for move constructors."},
                {"name": "move constructor", "signature": "T(T&& other) noexcept", "summary": "Transfers ownership from an expiring object in O(1); noexcept lets std::vector relocate via move."},
                {"name": "move assignment", "signature": "T& operator=(T&& other) noexcept", "summary": "Disposes of existing resources, guards self-move, and steals state from other."},
                {"name": "= delete", "signature": "T(const T&) = delete;", "summary": "Explicitly forbids copying to enforce unique ownership at compile time."},
                {"name": "std::is_nothrow_move_constructible_v", "signature": "static_assert(std::is_nothrow_move_constructible_v<T>)", "summary": "Compile-time check guaranteeing STL containers will move rather than copy T during reallocation."},
            ],
            starter=_CH12_STARTER,
            syntax_drill={
                "prompt": "Preserve the caller's value category across relay() so lvalues choose borrow and rvalues choose consume.",
                "broken_code": _CH12_BROKEN,
                "expected_stdout": "borrow consume\n",
            },
            quiz=[
                {
                    "id": "cpp-m12-q1",
                    "kind": "predict",
                    "question": "Given `int&& x = 4;`, which overload does `route(x)` call when `route(int&)` and `route(int&&)` both exist?",
                    "options": ["`route(int&)` (borrow)", "`route(int&&)` (consume)", "Ambiguous compile error", "Neither — ill-formed"],
                    "answer": 0,
                    "explanation": "A named variable is always an lvalue expression, even if its declared type is `int&&`, so `route(x)` selects `route(int&)`. You need `std::move(x)` to pass it as an xvalue.",
                },
                {
                    "id": "cpp-m12-q2",
                    "kind": "concept",
                    "question": "How many bytes of memory does calling `std::move(buf)` transfer by itself?",
                    "options": ["All bytes of `buf`", "Only the heap pointer", "Zero — it is purely a compile-time cast", "8 bytes"],
                    "answer": 2,
                    "explanation": "`std::move` generates no runtime movement on its own; it simply casts to an rvalue reference so a subsequent move constructor or assignment can steal resources.",
                },
                {
                    "id": "cpp-m12-q3",
                    "kind": "bug",
                    "question": "Which change prevents Named Return Value Optimization (NRVO) when returning a local `std::string s` by value?",
                    "options": ["Renaming `s` to `result`", "Writing `return std::move(s);`", "Reserving capacity on `s`", "Adding `const` to a parameter"],
                    "answer": 1,
                    "explanation": "NRVO only applies to returning a plain local variable name; `return std::move(s);` returns a function-call expression and blocks NRVO.",
                },
                {
                    "id": "cpp-m12-q4",
                    "kind": "bug",
                    "question": "Why does `std::vector<T>` silently fall back to copying elements during reallocation if `T(T&&)` is missing `noexcept`?",
                    "options": ["C++ forbids calling move constructors inside templates", "To preserve the strong exception guarantee if a relocation throws midway", "Because `std::vector` never supports move-only types", "Because `noexcept` is required for `std::move` to compile"],
                    "answer": 1,
                    "explanation": "If a move threw halfway through moving elements into a new buffer, the old buffer would already be partially gutted; marking the move constructor `noexcept` guarantees rollback is never needed.",
                },
                {
                    "id": "cpp-m12-q5",
                    "kind": "concept",
                    "question": "What happens when you write `const std::string s = \"data\"; auto t = std::move(s);`?",
                    "options": ["Compile error because `s` is `const`", "O(1) pointer theft from `s`", "Silent deep copy via `std::string(const std::string&)`", "Undefined behavior"],
                    "answer": 2,
                    "explanation": "`std::move(s)` yields `const std::string&&`, which cannot bind to the non-const `std::string&&` move constructor, so overload resolution silently selects the copy constructor.",
                },
            ],
        ),
    ]
