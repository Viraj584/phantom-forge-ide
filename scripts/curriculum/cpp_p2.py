"""C++20 labs on polymorphism, systems programming and generic design."""

from textwrap import indent


def _cpp(output, headers, definitions, statements):
    includes = "".join(f"#include <{h}>\n" for h in ["iostream", *headers.split()])
    return (f"{includes}\n{definitions.strip()}\n\nint main() {{\n"
            f"{indent(statements.strip(), '    ')}\n}}\n// Output: {output}\n")


def _chapter(n, slug, title, summary, model, diagram, first, heading, analysis,
             second, trap, fix, starter, trace, cards, practice, drill, questions):
    phase = 2 if n <= 14 else 3 if n <= 16 else 4
    phases = {2: "Phase 2 · OOP, Move Semantics & Templates",
              3: "Phase 3 · Algebraic Types, Concurrency & Perf",
              4: "Phase 4 · Metaprogramming, Internals & Capstone"}
    api = [dict(name=name, signature=sig, summary=desc) for name, sig, desc in cards]
    rows = "\n".join(f"| `{name}` | `{sig}` | {desc} |" for name, sig, desc in cards)
    quiz = []
    for i, (kind, question, right, a, b, c, why) in enumerate(questions):
        options = [a, b, c]
        answer = (n + i * 3) % 4
        options.insert(answer, right)
        quiz.append(dict(id=f"cpp-m{n:02}-q{i+1}", kind=kind, question=question,
                         options=options, answer=answer, explanation=why))
    prompt, good, bad, reason = drill
    solution, output = starter.rsplit("// Output: ", 1)
    assert solution.count(good) == 1
    broken = solution.replace(good, bad)
    body = f"""### 1. {title}

{summary}

{model}

**Mental model**

```text
{diagram}
```

```cpp
{first}```

### 2. {heading}

{analysis}

**Second experiment**

```cpp
{second}```

> **Famous Trap + Official Fix**
>
> {trap}
>
> {fix}

**Reference card**

| Feature | C++20 spelling | Contract |
| --- | --- | --- |
{rows}

### 3. Guided lab

{trace[0]}

```cpp
{starter}```

**Trace the program**

```text
{trace[1]}
```

{trace[2]}

**Change one input at a time**

1. {practice[0]}
2. {practice[2]}

<details>
<summary>Compare your predictions</summary>

1. {practice[1]}
2. {practice[3]}

</details>

### 4. Repair and verify

{prompt}

**Required stdout**

```text
{output}```

Save the repaired program as `lab.cpp` and run it with warnings enabled.

```sh
g++ -std=c++20 -O1 -pthread -Wall -Wextra -Wpedantic lab.cpp -o lab
./lab
```

<details>
<summary>Show the repair</summary>

Replace `{bad}` with `{good}`.

{reason}

</details>

"""
    return dict(id=f"cpp-{n:02}-{slug}", order=60+n, language="cpp", module=n,
                phase=phase, phase_title=phases[phase], day=(2 if n <= 12 else
                3 if n <= 15 else 4 if n <= 18 else 5), sprint_minutes=45,
                title=title, summary=summary, body_md=body, builtins=api,
                starter=starter, syntax_drill=dict(prompt=prompt, broken_code=broken,
                                                  expected_stdout=output), quiz=quiz)


def lessons():
    return [
        _chapter(
            11, "oop-vtables", "Virtual dispatch, slicing and static polymorphism",
            "Follow a call through a base reference and decide when the concrete type must survive.",
            """A drawing tool knows how to ask any Shape for its area. A plugin supplies a Square.
The static type determines which names and overloads the compiler considers.
For a virtual function the final overrider depends on the dynamic type of the object.
A common ABI stores a hidden vptr in a polymorphic base subobject.
It points into a vtable shared by instances with that layout.
The call loads the slot and passes the object address as the implicit receiver.
C++ specifies the result. It leaves table layout and even the existence of a table open.""",
            """Shape& ----> [ Square | side = 3 ]
              [ vptr ] ---> Square table
                            area ----> Square::area
                            cleanup -> Square destructor""",
            _cpp("9", "memory", """struct Shape {
    virtual int area() const = 0;
    virtual ~Shape() = default;
};
struct Square final : Shape {
    int side = 3;
    int area() const override { return side * side; }
};""", """std::unique_ptr<Shape> p = std::make_unique<Square>();
std::cout << p->area() << '\\n';"""),
            "Choose what can vary",
            """Ordinary deletion of a derived object through Base* requires a virtual base destructor.
The default deleter of unique_ptr<Base> performs that same delete.
For an interface that forbids deletion through the base, a protected nonvirtual destructor is another design.
During base construction and destruction virtual calls dispatch within the current construction stage.

An omitted const can introduce a different overload. `override` makes that mistake a diagnostic.
A final class closes inheritance. A final virtual function closes just one slot.
If the compiler can prove the target it may replace an indirect call with a direct call.

For a closed set of types, the curiously recurring template pattern (CRTP) passes the derived type into its base.
Each specialization can inline the derived operation. Different specializations have different base types.
Keep the base constructor private and friend the intended derived class to guard the downcast.""",
            _cpp("12", "", """template<class D>
class Twice {
    friend D;
    Twice() = default;
public:
    int run() const {
        return 2 * static_cast<const D&>(*this).value();
    }
};
struct Six : Twice<Six> {
    Six() = default;
    int value() const { return 6; }
};""", r"""Six x;
std::cout << x.run() << '\n';"""),
            "Copying a derived object into a Base value slices away the derived state.",
            "Accept a const Base& for observation. Store owning smart pointers for heterogeneous objects.",
            _cpp("2 1", "", """struct Base {
    virtual int code() const { return 1; }
    virtual ~Base() = default;
};
struct Child final : Base {
    int code() const override { return 2; }
};
int read(const Base& b) {
    return b.code();
}""", r"""Child child;
Base copy = child;
std::cout << read(child) << ' ' << read(copy) << '\n';"""),
            ("Compare two calls with identical syntax inside read.",
             """child -> bind reference -> Child::code -> 2
copy  -> bind reference -> Base::code  -> 1""",
             """Both calls use virtual dispatch. The copy is a complete Base with its own identity.
Binding a reference later cannot reconstruct the lost subobject.
Making Base abstract would reject the copy at compile time."""),
            [("virtual", "virtual int f()", "Enable dynamic dispatch."),
             ("override", "int f() override", "Require a matching virtual."),
             ("final", "struct D final", "Forbid further derivation."),
             ("destructor", "virtual ~Base()", "Support polymorphic deletion."),
             ("pure virtual", "virtual void f() = 0", "Require a concrete overrider for instantiation."),
             ("CRTP", "struct D : B<D>", "Specialize behavior per derived type.")],
            ("Bind copy as const Base&.", "Both calls print 2.",
             "Remove const from Child::code.", "override rejects the signature."),
            ("Keep the dynamic type across the read boundary.", "const Base& b", "Base b",
             "The reference aliases the caller's object for the duration of the call."),
            [("predict", "What does read(copy) return after Base copy = child?", "1", "2", "0", "Undefined",
              "The new Base object uses Base::code, which returns 1."),
             ("bug", "What makes ordinary delete through Base* safe for a derived object?", "Public virtual destructor", "Virtual area only", "Private data", "Final child", "Deletion must dispatch to derived cleanup."),
             ("concept", "Which layout does C++ require for virtual dispatch?", "No particular table layout", "One pointer at byte zero", "Two vptrs", "One table per object", "The language specifies behavior independently of the ABI."),
             ("bug", "Which specifier diagnoses a missing const on an intended override?", "override", "mutable", "inline", "explicit", "Member cv qualifiers must match."),
             ("concept", "Where does Twice<Six> learn the concrete type?", "Template argument", "Runtime tag", "Allocator", "Virtual destructor", "Substitution makes D equal to Six.")]),
        _chapter(
            12, "move-forwarding", "Value categories and ownership transfer",
            "Distinguish a cast from a transfer and preserve the caller's intent across a wrapper.",
            """A value category belongs to an expression. An lvalue identifies an object with a persistent identity.
An xvalue identifies an object whose resources may be reused. Both are glvalues.
A prvalue such as `Box{}` initializes a result object directly in many contexts.
An xvalue and a prvalue are both rvalues, so either can bind to a matching rvalue reference.

A named variable is an lvalue expression even when declared as T&&.
`std::move(x)` casts to an rvalue reference. Only a subsequent operation can transfer state.
A const source usually selects copying because a consuming constructor needs mutable access.""",
            """name x       -> lvalue -- move(x) --> xvalue
temporary T{} -> prvalue                 |
                     +-------------------+--> T&& overload""",
            _cpp("L R R", "utility", """char pick(int&) { return 'L'; }
char pick(int&&) { return 'R'; }""", r"""int&& x = 4;
std::cout << pick(x) << ' ' << pick(std::move(x))
          << ' ' << pick(4) << '\n';"""),
            "Return values and the Rule of Five",
            """Returning T{} as T constructs the result directly since C++17.
For `T local; return local;` named return value optimization (NRVO) is optional.
If it is skipped, an eligible local can move. Writing return std::move(local) blocks NRVO.

Prefer the Rule of Zero when standard owners can handle cleanup.
If you define a destructor, review both constructors and both assignments for copy and move.
A user-declared destructor suppresses implicit move generation.
The move-only owner below deletes copying and transfers a pointer with exchange.
Move assignment first disposes of the destination's old allocation and guards self-assignment.
A truthful noexcept move lets a vector relocate elements while preserving stronger failure guarantees.""",
            _cpp("0 7", "utility", """struct Box {
    int* p;
    explicit Box(int n) : p(new int(n)) {}
    ~Box() { delete p; }
    Box(const Box&) = delete;
    Box& operator=(const Box&) = delete;
    Box(Box&& b) noexcept : p(std::exchange(b.p, nullptr)) {}
    Box& operator=(Box&& b) noexcept {
        if (this != &b) {
            delete p;
            p = std::exchange(b.p, nullptr);
        }
        return *this;
    }
};""", r"""Box a(7);
Box b(std::move(a));
std::cout << bool(a.p) << ' ' << *b.p << '\n';"""),
            "Moving every named parameter in a generic adapter can consume a caller's lvalue.",
            "Use std::forward<T> with a deduced forwarding reference T&&.",
            _cpp("borrow consume", "utility", """const char* route(int&) { return "borrow"; }
const char* route(int&&) { return "consume"; }

template<class T>
const char* relay(T&& value) {
    return route(std::forward<T>(value));
}""", r"""int n = 9;
std::cout << relay(n) << ' ' << relay(9) << '\n';"""),
            ("Deduce T separately for each call before applying reference collapsing.",
             """relay(n)  T = int&   int& && -> int&   borrow
relay(9)  T = int    int&&   -> int&&  consume""",
             """An lvalue reference wins whenever either collapsed reference is an lvalue reference.
The parameter name alone would select borrow twice.
Forward a potentially consumed argument once. A second use can observe moved-from state."""),
            [("move", "std::move(x)", "Produce an xvalue for an object."),
             ("forward", "std::forward<T>(x)", "Recover the deduced category."),
             ("exchange", "std::exchange(x, y)", "Replace x and return the old value."),
             ("delete", "T(const T&) = delete", "Reject copying."),
             ("move constructor", "T(T&&) noexcept", "Construct from an expiring object."),
             ("move assignment", "T& operator=(T&&)", "Replace a live object's state.")],
            ("Call relay(std::move(n)) first.", "Both calls choose consume.",
             "Pass n twice.", "Both calls choose borrow. Neither route mutates n."),
            ("Preserve the category of each argument.", "std::forward<T>(value)", "std::move(value)",
             "Forwarding casts back to int& when T was deduced as int&."),
            [("predict", "Which route receives a named int&& used directly?", "borrow", "consume", "Neither", "Ambiguous", "A named variable expression is an lvalue and selects borrow."),
             ("concept", "What does std::move alone transfer?", "Nothing", "All bytes", "The allocation", "Only pointers", "The cast enables overload selection."),
             ("bug", "Which change blocks NRVO for an eligible local x returned by name?", "Return std::move(x)", "Rename x consistently", "Add a comment", "Mark x [[maybe_unused]]", "The cast replaces the eligible local name with a call expression."),
             ("concept", "What does exchange return?", "Previous value", "Replacement", "Address of replacement", "void", "It saves the original before assigning."),
             ("bug", "Why delete copying for Box?", "Avoid two owners deleting one pointer", "Enable NRVO", "Force heap allocation", "Prevent default construction", "Memberwise pointer copying duplicates the address.")]),
        _chapter(
            13, "templates-concepts", "Templates, concepts and constant evaluation",
            "Define an algorithm's domain and select valid implementations during instantiation.",
            """A template describes a family of declarations. Function arguments often determine the type parameter.
A class template builds distinct types such as Cell<int> and Cell<double>.
Their static members are separate and their layouts may differ.
Instantiation substitutes arguments into a definition when a specialization is needed.
This generation of concrete implementations is often called monomorphization.
The optimizer can inline calls or merge identical machine code.
Keep definitions visible at instantiation, usually in a header, or explicitly instantiate a finite set.""",
            """Cell<int>    -> value: int    -> twice<int>
Cell<double> -> value: double -> twice<double>
same source  -> distinct types -> optimizer""",
            _cpp("6 2.5", "", """template<class T>
struct Cell {
    T value;
};
template<class T>
constexpr T twice(Cell<T> c) {
    return c.value + c.value;
}""", r"""static_assert(twice(Cell<int>{3}) == 6);
std::cout << twice(Cell{3}) << ' ' << twice(Cell{1.25}) << '\n';"""),
            "Filter candidates before compiling their bodies",
            """A concept is a named Boolean constraint. std::integral includes bool and character types.
A requires clause controls participation in overload resolution.
A requires expression probes whether dependent expressions are valid without executing them.
A compound requirement can also constrain the result type.
Use named concepts consistently so overload ordering can recognize shared atomic constraints.

constexpr permits evaluation at compile time when the inputs and executed operations allow it.
A static_assert demands a constant expression. A normal call can use runtime input.
if constexpr discards the unselected branch for a specialization.
Dependent operations in that branch need not exist for the chosen type. Both branches must still parse.""",
            _cpp("4", "concepts string", """template<class T>
concept Sized = requires(const T& x) {
    { x.size() } -> std::integral;
};
template<class T> requires Sized<T>
auto count(const T& x) {
    return x.size();
}""", r"""static_assert(!Sized<int>);
std::cout << count(std::string("lamp")) << '\n';"""),
            "A function body full of invalid expressions can still be selected by overload resolution.",
            "Constrain the signature and use if constexpr for implementation choices within the accepted domain.",
            _cpp("-1 1 0", "concepts", """template<class T>
requires std::integral<T>
constexpr int sign(T x) {
    if constexpr (std::signed_integral<T>) {
        if (x < 0) return -1;
    }
    return x != 0;
}""", r"""static_assert(sign(-8) == -1);
unsigned u = 7;
std::cout << sign(-2) << ' ' << sign(u)
          << ' ' << sign(0) << '\n';"""),
            ("Separate overload eligibility from the branch selected inside sign.",
             """int      -2 -> signed branch -> -1
unsigned  7 -> skip branch   -> true  -> 1
int       0 -> fall through  -> false -> 0""",
             """The return type int converts the comparison result to zero or one.
The unsigned specialization contains no comparison against a negative range.
Avoid computing an absolute value here. Negating the minimum signed value can overflow."""),
            [("template", "template<class T>", "Introduce a type parameter."),
             ("integral", "std::integral<T>", "Recognize integral types."),
             ("requires clause", "requires Sized<T>", "Constrain a declaration."),
             ("requires expression", "requires(T t) { t.f(); }", "Probe a call."),
             ("constexpr", "constexpr int f()", "Permit constant evaluation."),
             ("static_assert", "static_assert(ok)", "Require compile-time truth.")],
            ("Try sign(false).", "bool satisfies integral and false yields zero.",
             "Pass 0.5.", "double fails the constraint before body instantiation."),
            ("Accept both signed and unsigned integers.", "requires std::integral<T>", "requires std::signed_integral<T>",
             "The outer constraint admits unsigned inputs. The inner branch handles signed behavior."),
            [("predict", "What is sign(0u)?", "0", "1", "-1", "Ill-formed", "Unsigned zero skips the signed branch and converts false to 0."),
             ("concept", "Which type satisfies std::integral?", "bool", "float", "int*", "std::string", "bool is an integral type."),
             ("bug", "Which check rejects double at overload selection?", "requires std::integral<T>", "An assert in main", "A comment", "constexpr alone", "Unsatisfied constraints remove the candidate."),
             ("concept", "Which context requires constant evaluation?", "static_assert condition", "Normal argument", "Runtime loop", "Stream insertion", "The assertion must be decided during translation."),
             ("predict", "How many distinct types are Cell<int> and Cell<long>?", "Two", "One", "Zero", "Depends on byte size", "Type identity depends on template arguments even when widths match.")]),
        _chapter(
            14, "optional-variant-errors", "Represent absence and failure explicitly",
            "Design a lookup that distinguishes a missing value, a valid zero and invalid input.",
            """A sentinel steals a value from the payload domain. optional<T> adds a separate empty state.
A variant<A,B> represents a tagged choice between alternatives. A struct holds both fields together.
For a local wrapper the active object lives inside the wrapper, typically on the stack.
The wrapper needs space for alignment and state. A contained string can still allocate separately.
Choosing a large alternative increases the footprint of every variant in an array.

Check engagement before dereferencing. An engaged optional<bool> containing false still tests true.
value() throws bad_optional_access on absence. value_or returns a value and evaluates its argument eagerly.""",
            """optional<int>  [empty] or [engaged | 0]
variant        [index 0 | int         ]
               [index 1 | ParseError  ]""",
            _cpp("1 0 8", "optional", """std::optional<int> lookup(int key) {
    if (key == 4) return 0;
    return std::nullopt;
}""", r"""auto hit = lookup(4);
std::cout << hit.has_value() << ' ' << hit.value_or(8)
          << ' ' << lookup(3).value_or(8) << '\n';"""),
            "Design the failure boundary",
            """Use optional when every miss has the same meaning. Use a variant when the caller needs a reason.
Exceptions let a failure cross several layers until a handler can recover.
Stack unwinding destroys completed automatic objects on the way to the handler.
Catch class exceptions by const reference to preserve dynamic type.
Translate exceptions at a boundary only when you can preserve useful information.

noexcept is a promise about escaping exceptions. An exception escaping that boundary calls terminate.
A noexcept function can catch an exception internally. A normal error return can also be noexcept.
Check all operations, including construction of the returned object, before making the promise.
In this example a zero denominator is exceptional and all other inputs are small.""",
            _cpp("zero", "stdexcept", """double reciprocal(int n) {
    if (!n) throw std::domain_error("zero");
    return 1.0 / n;
}""", r"""try {
    std::cout << reciprocal(0);
} catch (const std::domain_error& e) {
    std::cout << e.what() << '\n';
}"""),
            "std::get<int> throws if a different alternative is active.",
            "Visit all alternatives or test the pointer returned by std::get_if<int> before use.",
            _cpp("7 -1", "variant", """struct Invalid {};
using Result = std::variant<int, Invalid>;
template<class... F>
struct Overload : F... { using F::operator()...; };

Result digit(char c) noexcept {
    if (c >= '0' && c <= '9') return c - '0';
    return Invalid{};
}
int display(Result r) {
    return std::visit(Overload{
        [](int n) { return n; },
        [](Invalid) { return -1; }
    }, r);
}""", r"""std::cout << display(digit('7')) << ' '
          << display(digit('x')) << '\n';"""),
            ("Keep the error as a type until the display layer chooses its numeric representation.",
             """'7' -> index 0 -> lambda(int)     -> 7
'x' -> index 1 -> lambda(Invalid) -> -1""",
             """C++20 aggregate deduction supplies the lambda types. Each base contributes one call operator.
std::visit checks invocability and matching result types across alternatives.
A throwing type-changing operation can leave a variant valueless. Visiting that state throws bad_variant_access.
These tiny alternatives have no throwing moves."""),
            [("optional", "std::optional<T>", "Represent zero or one value."),
             ("nullopt", "std::nullopt", "Construct the empty state."),
             ("value_or", "x.value_or(v)", "Supply a fallback."),
             ("variant", "std::variant<A,B>", "Store a tagged alternative."),
             ("visit", "std::visit(f,v)", "Dispatch on the active type."),
             ("get_if", "std::get_if<T>(&v)", "Return null for a mismatch."),
             ("noexcept", "void f() noexcept", "Terminate on exception escape.")],
            ("Replace x with 0 as the second input character.", "The second result becomes 0.",
             "Remove the Invalid lambda.", "The visitor cannot handle every alternative and compilation fails."),
            ("Include the upper endpoint of the digit range. Test with 9 as well as 7.", "c <= '9'", "c < '7'",
             "All ten decimal digits are contiguous. The inclusive comparison admits 7, 8 and 9."),
            [("predict", "How does optional<int>{0} test in an if?", "True", "False", "Throws", "Ill-formed", "The engagement bit is set even for zero."),
             ("bug", "What happens if an exception escapes noexcept?", "terminate", "Default return", "Caller catches normally", "Retry", "The exception specification forbids propagation."),
             ("concept", "Which type retains a structured error reason alongside a success alternative?", "variant<int,Error>", "optional<int>", "bool", "unsigned", "The Error alternative can carry diagnostic fields."),
             ("predict", "What does get_if<int> return for active Invalid?", "Null pointer", "Zero integer", "Invalid object", "Throws", "The pointer API reports a mismatch with null."),
             ("bug", "Which optional access throws on empty?", "value()", "has_value()", "reset()", "operator bool()", "Checked value access throws bad_optional_access.")]),
        _chapter(
            15, "concurrency-jthread", "Cooperative cancellation and shared state",
            "Build a handoff with a predicate and identify which operation makes the payload visible.",
            """A data race occurs when conflicting accesses in different threads lack ordering and at least one is non-atomic.
Undefined behavior can arise even if an aligned machine word fits in one instruction.
Choose a mutex for a compound invariant. Use an atomic for a small independent state transition.
A joinable jthread requests stop and joins on destruction.
The worker receives a stop_token when its callable accepts one in the first position.
Cancellation is cooperative. Ignoring the token can delay destruction indefinitely.
Declare the worker after the data it borrows so reverse destruction joins before cleanup.""",
            """main   create ---- request_stop ---------- join -> read
worker       start ------------ observe -> write -> exit""",
            _cpp("1", "thread stop_token", """void work(std::stop_token stop, int& done) {
    while (!stop.stop_requested())
        std::this_thread::yield();
    done = 1;
}""", r"""int done = 0;
std::jthread t([&](std::stop_token s) { work(s, done); });
t.request_stop();
t.join();
std::cout << done << '\n';"""),
            "Order publication and avoid circular waits",
            """The polling loop above illustrates cancellation but can waste CPU.
For two distinct mutexes use std::scoped_lock guard(a,b) to acquire both with deadlock avoidance.
Release happens at scope exit. Avoid calling unknown code while holding locks.
A condition_variable needs a unique_lock because waiting unlocks and later reacquires the mutex.
Change the predicate under that mutex. Notification alone retains no history.
A stop request alone does not wake a plain condition_variable. Include shutdown in the predicate and notify.

An atomic release store publishes preceding writes to an acquire load that observes it.
Relaxed operations give atomicity for that object without publishing unrelated data.
atomic_flag is guaranteed lock-free. atomic<bool> has an implementation-dependent lock-free property.
A spin loop using a lock-free flag can still stall if the owner stops running.""",
            _cpp("42", "atomic thread", """std::atomic_flag ready{};
int payload = 0;""", r"""std::jthread producer([] {
    payload = 42;
    ready.test_and_set(std::memory_order_release);
    ready.notify_one();
});
ready.wait(false, std::memory_order_acquire);
std::cout << payload << '\n';"""),
            "An unconditional wait can miss an earlier notification or resume spuriously.",
            "Pass a predicate that reads the protected state under the same mutex as the producer.",
            _cpp("21", "condition_variable mutex thread", """struct Slot {
    std::mutex mutex;
    std::condition_variable changed;
    bool full = false;
    int value = 0;
};""", r"""Slot s;
std::jthread writer([&] {
    {
        std::scoped_lock lock(s.mutex);
        s.value = 21;
        s.full = true;
    }
    s.changed.notify_one();
});
std::unique_lock lock(s.mutex);
s.changed.wait(lock, [&] { return s.full; });
std::cout << s.value << '\n';"""),
            ("Trace both possible orders for this single producer and consumer.",
             """reader first -> false -> unlock and wait -> relock -> true
writer first -> full = true -> reader checks -> no sleep""",
             """The writer releases the mutex before notifying. The reader locks before inspecting full.
A spurious wakeup repeats the predicate test. No timing assumption determines the result.
For repeated delivery, reset full under the lock and coordinate producers to prevent overwrites."""),
            [("jthread", "std::jthread t(f)", "Join on destruction if joinable."),
             ("stop_token", "s.stop_requested()", "Poll cancellation."),
             ("scoped_lock", "std::scoped_lock g(a,b)", "Lock distinct mutexes together."),
             ("unique_lock", "std::unique_lock l(m)", "Allow temporary unlocking."),
             ("wait", "cv.wait(l,pred)", "Recheck after each wake."),
             ("atomic", "std::atomic<int>", "Protect individual operations."),
             ("atomic_flag", "f.test_and_set()", "Set and return the previous bit.")],
            ("Publish 42 instead.", "The reader sees 42 regardless of scheduling.",
             "Join writer before acquiring the reader lock.", "The predicate is already true. The wait returns immediately."),
            ("Use a lock that the condition variable can release and reacquire.", "std::unique_lock lock", "std::scoped_lock lock",
             "condition_variable::wait takes a unique_lock<mutex>&. A scoped_lock cannot be unlocked manually."),
            [("predict", "If full is already true on entry, how many times does wait block?", "Zero", "One", "Two", "Forever", "The first predicate check succeeds."),
             ("bug", "Why can jthread destruction hang?", "Worker ignores cancellation and never exits", "Token is copied", "Worker has returned", "Token is const", "Join waits for actual completion."),
             ("concept", "Which is guaranteed lock-free?", "atomic_flag operations", "atomic<double>", "mutex", "condition_variable", "The standard guarantees lock-free operations for atomic_flag."),
             ("concept", "Which pair publishes earlier data when the load reads the store?", "Release store and acquire load", "Two relaxed operations", "Two plain accesses", "Two sleeps", "The release synchronizes with the observing acquire."),
             ("bug", "How should two distinct mutexes be acquired together?", "scoped_lock(a,b) with a named guard", "Lock in opposite orders", "Lock one twice", "Sleep between locks", "The multi-mutex constructor uses deadlock avoidance.")]),
        _chapter(
            16, "perf-soa-simd", "Data layout, cache lines and vectorization",
            "Reshape a particle update around the fields it reads and measure the cost per element.",
            """A core fetches nearby bytes together in cache lines. Assume 64 bytes per line and four bytes per float.
An aligned line could supply sixteen consecutive x coordinates.
If a record occupies 32 bytes, scanning just x in an array of structures (AoS) uses two floats per line.
A structure of arrays (SoA) packs the x column together and makes unit-stride loads possible.
The ratio of useful bytes changes from 8/64 to 64/64 for that scan.
This estimate ignores prefetching, cache reuse and edges. It predicts traffic, not elapsed time.
When a kernel consumes whole records, AoS can improve locality and simplify insertion.""",
            """AoS  [x y z mass][x y z mass][x y z mass]
SoA  [x x x] [y y y] [z z z] [mass mass mass]
SIMD  lane 0   lane 1   lane 2   ...""",
            _cpp("5", "array", """struct Point { int x, y; };
struct Columns {
    std::array<int, 2> x, y;
};""", r"""Point rows[] = {{2, 8}, {3, 9}};
Columns cols{{rows[0].x, rows[1].x},
             {rows[0].y, rows[1].y}};
std::cout << cols.x[0] + cols.x[1] << '\n';"""),
            "Separate coherence costs from branch costs",
            """Two threads can update different atomics on one line without a data race.
Each writer still needs ownership of the line. Repeated invalidations create false sharing.
On a target with 64-byte lines, alignas(64) on each counter type separates consecutive array elements.
Aligning only the start of the array leaves adjacent counters packed.
Padding increases footprint. Prefer private accumulation and a final reduction when possible.

A branchless expression such as std::max(0,x) may compile to a conditional move or a SIMD maximum.
A predictable branch can be cheaper than computing both alternatives.
`[[likely]]` gives an optimizer a hint about a path. It guarantees neither layout nor prediction.
Never replace a guard with unconditional evaluation of a potentially invalid operation.""",
            _cpp("7", "atomic", """struct alignas(64) Counter {
    std::atomic<int> n{0};
};
int positive(int x) {
    if (x > 0) [[likely]] return x;
    return 0;
}""", r"""Counter counters[2];
counters[0].n.fetch_add(positive(7), std::memory_order_relaxed);
std::cout << counters[0].n.load() << '\n';"""),
            "Timing a loop whose result is unused can measure an empty program.",
            "Consume a checksum outside the timed region. Compare equal workloads and inspect optimization reports.",
            _cpp("3 0 7 0", "algorithm array", """struct Particles {
    std::array<int, 4> x;
    std::array<int, 4> velocity;
};
void step(Particles& p) {
    for (std::size_t i = 0; i < p.x.size(); ++i)
        p.x[i] = std::max(0, p.x[i] + p.velocity[i]);
}""", r"""Particles p{{2, 1, 4, 0}, {1, -3, 3, -1}};
step(p);
for (std::size_t i = 0; i < p.x.size(); ++i)
    std::cout << p.x[i] << (i + 1 == p.x.size() ? '\n' : ' ');"""),
            ("Clamp each new coordinate at zero. Assume every signed sum fits in int.",
             """x          2   1   4   0
velocity   1  -3   3  -1
sum        3  -2   7  -1
clamped    3   0   7   0""",
             """Try `g++ -std=c++20 -O3 -fopt-info-vec-all lab.cpp` and locate the step loop in the report.
Four known inputs may be folded entirely. For measurement use runtime data larger than cache and repeat trials.
Independent iterations invite SIMD. Possible aliasing, loop-carried dependencies and tails can change the plan.
Compare median time per particle and verify the same checksum at both optimization levels."""),
            [("alignas", "alignas(64)", "Request 64-byte alignment on supported targets."),
             ("array", "std::array<T,N>", "Store contiguous fixed-size elements."),
             ("max", "std::max(a,b)", "Select the larger input."),
             ("likely", "[[likely]]", "Hint at a frequent path."),
             ("fetch_add", "a.fetch_add(1)", "Atomically increment and return the old value."),
             ("optimization", "-O3", "Enable aggressive GCC optimizations.")],
            ("Set velocity[1] to 2.", "The second coordinate becomes 3.",
             "Run step twice on the original data.", "The result is 4 0 10 0."),
            ("Clamp negative coordinates while retaining positive values.", "std::max(0,", "std::min(0,",
             "The greater of zero and the signed sum is always nonnegative."),
            [("predict", "How many aligned four-byte floats fit in 64 bytes?", "16", "8", "32", "64", "64 divided by 4 gives sixteen."),
             ("bug", "Why do independent atomic writes slow each other on one line?", "False sharing", "Slicing", "Integer promotion", "Virtual dispatch", "Coherence moves ownership of the entire line."),
             ("concept", "What does [[likely]] guarantee about speed?", "Nothing", "Twofold speedup", "No branches", "SIMD", "It conveys a likelihood hint."),
             ("concept", "Which layout packs only x coordinates together?", "SoA", "AoS with other fields", "Linked records", "Pointer tree", "A separate column provides unit stride."),
             ("bug", "What threatens independent SIMD lanes?", "Reading the previous iteration's new result", "Contiguous input", "Constant bounds", "Distinct outputs", "A recurrence constrains parallel execution.")]),
        _chapter(
            17, "variadic-metaprog", "Packs, folds and compile-time traversal",
            "Expand a heterogeneous tuple into a sequence of checked operations without runtime indexing.",
            """A parameter pack represents zero or more template arguments or function parameters.
Args names a type pack. args names the corresponding function parameter pack.
An expansion repeats its pattern for each element. sizeof...(Args) counts elements without evaluating them.
A fold reduces the expansion using a binary operator. Its parentheses are part of the grammar.
`(args + ...)` groups from the right. `(... + args)` groups from the left.
Association matters for subtraction, floating-point rounding and overloaded operators.
Grouping alone does not order side effects for addition.""",
            """pack              8    3    1
right fold        8 - (3 - 1) = 6
left fold        (8 - 3) - 1  = 4""",
            _cpp("6 4", "", """template<class... Args>
void show(Args... args) {
    std::cout << (args - ...) << ' '
              << (... - args) << '\\n';
}""", "show(8, 3, 1);"),
            "Build a small reflection protocol",
            """An empty unary plus fold is ill-formed. Seed a binary fold with a suitable identity.
Empty unary folds over &&, logical OR and comma yield true, false and void respectively.
For ordered visits fold over built-in comma and cast each result to void to avoid overloaded comma.
A type trait exposes a compile-time fact. remove_cvref_t normalizes a reference before classification.
An if constexpr branch can exclude unsupported operations from instantiation.

C++20 has no general enumeration of arbitrary class members.
Expose selected fields with std::tie and keep the source object alive while references are used.
A tuple then supplies a field count and std::get<I> selects a statically typed element.
This gives explicit control over field order and which fields are visible.""",
            _cpp("5 0", "type_traits", """template<class T>
int integer(T&& x) {
    if constexpr (std::is_integral_v<std::remove_cvref_t<T>>)
        return static_cast<int>(x);
    else
        return 0;
}
template<class... Args>
int total(const Args&... args) {
    return (0 + ... + integer(args));
}""", r"""std::cout << total(2, "skip", 3) << ' ' << total() << '\n';"""),
            "A runtime loop variable cannot serve as the template argument of std::get<I>.",
            "Generate a pack of constant indices and expand one get expression per index.",
            _cpp("7:A:3", "tuple utility", """struct Row { int id; char tag; int count; };
template<class Tuple, std::size_t... I>
void emit(const Tuple& t, std::index_sequence<I...>) {
    ((void)(std::cout << (I == 0 ? "" : ":")
                      << std::get<I>(t)), ...);
}""", r"""Row row{7, 'A', 3};
auto fields = std::tie(row.id, row.tag, row.count);
constexpr auto n = std::tuple_size_v<decltype(fields)>;
emit(fields, std::make_index_sequence<n>{});
std::cout << '\n';"""),
            ("Expand the comma fold on paper before changing the field order.",
             """I = 0 -> get<0> -> int  -> 7
I = 1 -> get<1> -> char -> :A
I = 2 -> get<2> -> int  -> :3""",
             """The sequence object carries its indices in its type. No runtime array of indices is needed.
Each insertion resolves its own stream overload. The char prints as a character.
Large expansions can increase compile time and code size. Use a loop for homogeneous runtime collections."""),
            [("pack", "class... Args", "Declare a type pack."),
             ("count", "sizeof...(Args)", "Count pack elements."),
             ("fold", "(args + ...)", "Group additions from the right."),
             ("trait", "std::is_integral_v<T>", "Inspect a type."),
             ("tie", "std::tie(a,b)", "Create a tuple of references."),
             ("indices", "std::make_index_sequence<N>", "Generate zero through N minus one.")],
            ("Tie tag before id.", "The output becomes A:7:3.",
             "Set row.count to 9 after tie.", "The final field prints 9 through its reference."),
            ("Include the last field in the expansion.", "make_index_sequence<n>", "make_index_sequence<n-1>",
             "The upper bound is exclusive. A count of three supplies indices zero, one and two."),
            [("predict", "What is (args - ...) for 8, 3, 1?", "6", "4", "12", "-6", "Right grouping gives 8 minus (3 minus 1)."),
             ("bug", "How can an integer addition fold accept an empty pack?", "Seed it with zero", "Remove parentheses", "Reverse an unseeded fold", "Use a runtime index", "The seed supplies the empty result."),
             ("concept", "What does remove_cvref_t<const int&> yield?", "int", "const int", "int&", "int*", "Both reference and top-level cv are removed."),
             ("predict", "What indices does make_index_sequence<2> carry?", "0,1", "1,2", "0,1,2", "2", "The count is two and indexing starts at zero."),
             ("bug", "Why avoid returning tie(local) for an automatic int?", "Dangling reference", "Heap leak", "Slicing", "Deadlock", "The local dies when the function returns.")]),
        _chapter(
            18, "coroutines-modules", "Coroutine frames and module boundaries",
            "Trace a suspended computation and separate its runtime costs from the cost of compiling its interface.",
            """A function containing co_await, co_yield or co_return can be lowered to a resumable state machine.
The compiler obtains a promise type through coroutine_traits, usually from the return type's promise_type.
A frame holds the promise, parameter copies and locals that survive a suspension.
The frame often needs dynamic storage. An optimizer may embed it in the caller when lifetimes permit.
The promise creates the return object before initial_suspend determines whether the body starts immediately.
A coroutine_handle identifies a frame. Copying the handle does not duplicate ownership.
Suspension alone starts no thread and supplies no scheduler.""",
            """call -> frame -> initial_suspend
                  resume -> body -> yield -> suspend
                  resume -> finish -> final_suspend -> destroy""",
            _cpp("0 1", "coroutine", """template<class Awaiter>
bool ready(Awaiter a) {
    return a.await_ready();
}""", r"""std::cout << ready(std::suspend_always{}) << ' '
          << ready(std::suspend_never{}) << '\n';"""),
            "Inspect the await protocol and isolate its dependencies",
            """For a simple awaiter, await_ready decides whether to bypass suspension.
Otherwise await_suspend receives the handle. A void return leaves the coroutine suspended.
A bool result of false continues execution. A returned handle can transfer control to another coroutine.
await_resume supplies the expression result. co_yield x typically awaits promise.yield_value(x).

Headers distribute source tokens into each translation unit. Include guards operate within one unit.
A named module interface begins its module declaration with `export module counts;`.
Export the public declarations and write `import counts;` in a consumer.
Build the interface before its importers. The compiler consumes a compiled module interface during translation.
Link the required object files too. Treat compiled interfaces as specific to the toolchain and build options.
Measure clean builds separately from incremental rebuilds after an implementation-only change.
Keep frequently changing dependencies in implementation units to reduce invalidation of importers.
For the next experiment, imagine separating the declaration, definition and call like this.

```text
counts.cppm   export module counts; export int next_count(int);
counts.cpp    module counts; int next_count(int n) { return n + 1; }
client.cpp    import counts; int answer = next_count(4);
```""",
            _cpp("5", "", """// Interface declaration suitable for export in a module.
int next_count(int);

// Definition suitable for a separate implementation unit.
int next_count(int n) {
    return n + 1;
}""", r"""std::cout << next_count(4) << '\n';"""),
            "Resuming a coroutine at final suspension has undefined behavior.",
            "Test done() on a valid suspended handle before resuming. Destroy the frame exactly once.",
            _cpp("4 5", "coroutine exception", """struct Stream {
    struct promise_type {
        int current = 0;
        Stream get_return_object() {
            return Stream{Handle::from_promise(*this)};
        }
        std::suspend_always initial_suspend() { return {}; }
        std::suspend_always final_suspend() noexcept { return {}; }
        std::suspend_always yield_value(int n) {
            current = n;
            return {};
        }
        void return_void() {}
        void unhandled_exception() { std::terminate(); }
    };
    using Handle = std::coroutine_handle<promise_type>;
    Handle h;
    explicit Stream(Handle p) : h(p) {}
    Stream(const Stream&) = delete;
    Stream& operator=(const Stream&) = delete;
    ~Stream() { h.destroy(); }
    bool next() {
        if (h.done()) return false;
        h.resume();
        return !h.done();
    }
};
Stream numbers() {
    for (int i = 4; i <= 5; ++i) co_yield i;
}""", r"""auto s = numbers();
const char* separator = "";
while (s.next()) {
    std::cout << separator << s.h.promise().current;
    separator = " ";
}
std::cout << '\n';"""),
            ("Follow a lazy generator with one owner and no external scheduler.",
             """next 1 -> yield 4 -> current = 4
next 2 -> yield 5 -> current = 5
next 3 -> return  -> done = true""",
             """The loop index survives suspension in the frame. Each next resumes after the prior suspension.
Final suspension keeps the frame alive for done and destroy. Early loop exit also runs the owner's destructor.
This teaching stream terminates on failure. A recoverable design can store exception_ptr and rethrow in next."""),
            [("promise_type", "R::promise_type", "Customize coroutine behavior."),
             ("co_yield", "co_yield x", "Publish through yield_value."),
             ("co_await", "co_await a", "Run the await protocol."),
             ("resume", "h.resume()", "Continue a suspended unfinished frame."),
             ("destroy", "h.destroy()", "Dispose of a suspended frame."),
             ("module", "export module counts;", "Declare a named module interface."),
             ("import", "import counts;", "Consume exported declarations.")],
            ("Start i at 5.", "Only 5 is yielded.",
             "Break after the first value.", "Destruction releases the suspended frame without finishing the loop."),
            ("Pause after each yield so the caller observes both values.", "std::suspend_always yield_value", "std::suspend_never yield_value",
             "An always-ready yield would continue to completion in the first resume."),
            [("predict", "How many next calls does the original loop make?", "3", "2", "1", "4", "Two successful calls are followed by a final false result."),
             ("bug", "What can two owning copies of one handle cause?", "Double destruction", "Two independent frames", "Automatic locking", "A new thread", "A handle is a non-owning reference to the same frame."),
             ("concept", "Which operation supplies the await result?", "await_resume", "await_ready", "initial_suspend", "destroy", "The await expression obtains its value on continuation."),
             ("concept", "What must precede compilation of a named module importer?", "Building the needed interface", "Running the program", "Launching a scheduler", "Linking the executable", "The importer needs exported declarations."),
             ("bug", "What can dangle across suspension?", "A reference to an expired caller local", "A copied int parameter", "A live frame's int member", "An integer literal", "Copying a reference into a frame does not extend its referent's lifetime.")]),
        _chapter(
            19, "custom-allocators-pmr", "Allocator lifetimes and bounded storage",
            "Separate obtaining storage from constructing objects and budget a batch without heap fallback.",
            """Allocation supplies suitably sized and aligned bytes. Construction starts an object's lifetime there.
Ordinary new combines these steps. Placement new uses storage provided by the caller.
Use the returned pointer to access the constructed object and destroy it before recycling its slot.
A byte array must satisfy both sizeof(T) and alignof(T). Its owner controls the storage lifetime.
Calling delete on an object placed in a local buffer would attempt an invalid deallocation.
For nontrivial objects ensure cleanup on every exit path, typically with a scope owner.
std::construct_at and std::destroy_at express these lifetime operations through typed pointers.""",
            """raw slot -> construct -> live T -> destroy -> raw slot
              pool checkout             pool return""",
            _cpp("8", "cstddef memory new", """struct Item {
    int value;
    explicit Item(int v) : value(v) {}
};""", r"""alignas(Item) std::byte slot[sizeof(Item)];
auto* p = ::new (slot) Item(8);
int result = p->value;
std::destroy_at(p);
std::cout << result << '\n';"""),
            "Select a recycling strategy",
            """A fixed-size object pool keeps free slots in a list or stack of indices.
Checkout pops an index and constructs T. Restore the index if construction throws.
Return destroys T and pushes the index back. Reject stale handles with a generation counter when needed.
An unsynchronized_pool_resource groups allocations by size and can reuse individually returned blocks.
Use it from one thread or provide external synchronization.

A monotonic resource advances through a buffer, paying for alignment gaps along the way.
Individual deallocations do nothing. release discards all allocations together.
A polymorphic_allocator routes requests through a memory_resource chosen at runtime.
A pmr vector can change resource at construction without changing its static container type.
By default a monotonic resource can obtain extra blocks upstream. A null upstream makes exhaustion visible.""",
            _cpp("full", "memory_resource new", """void probe() {
    auto* r = std::pmr::null_memory_resource();
    (void)r->allocate(1);
}""", r"""try {
    probe();
} catch (const std::bad_alloc&) {
    std::cout << "full\n";
}"""),
            "Releasing an arena while a vector still owns its capacity invalidates the vector's storage.",
            "Destroy every client before release. clear() alone leaves capacity attached.",
            _cpp("10", "cstddef memory_resource vector", """int batch(std::pmr::memory_resource* resource) {
    std::pmr::vector<int> values(resource);
    values.reserve(4);
    for (int i = 1; i <= 4; ++i)
        values.push_back(i);
    int sum = 0;
    for (int n : values) sum += n;
    return sum;
}""", r"""alignas(int) std::byte buffer[256];
std::pmr::monotonic_buffer_resource arena(
    buffer, sizeof buffer, std::pmr::null_memory_resource());
int result = batch(&arena);
arena.release();
std::cout << result << '\n';"""),
            ("Reserve before the hot loop and return only the computed value.",
             """buffer alive -> arena alive -> vector reserves
four pushes -> sum -> vector destroyed -> release""",
             """The four pushes require no vector growth. The reservation itself still requests storage.
Repeated growth would strand old buffers until the arena reset.
Nested ordinary strings can allocate independently. Use allocator-aware elements and instrument upstream calls.
The guarantee here covers the integer insertion loop. Stream output can have separate costs."""),
            [("placement new", "::new (ptr) T(v)", "Construct in supplied storage."),
             ("destroy_at", "std::destroy_at(p)", "End the object lifetime."),
             ("resource", "std::pmr::memory_resource", "Abstract storage operations."),
             ("arena", "std::pmr::monotonic_buffer_resource", "Release a batch together."),
             ("null upstream", "std::pmr::null_memory_resource()", "Throw on allocation."),
             ("reserve", "v.reserve(n)", "Prepare capacity for n elements.")],
            ("Start i at 2.", "The sum decreases to 9.",
             "Call batch again after release.", "A fresh vector reuses the buffer and returns 10."),
            ("Give the vector the caller's arena through the pointer parameter.", "values(resource)", "values(&resource)",
             "The allocator accepts a memory_resource pointer. Taking its address adds an extra pointer level."),
            [("predict", "What does the batch return for 1 through 4?", "10", "4", "256", "0", "The four integers sum to 10 before vector destruction."),
             ("bug", "Which operation leaves vector capacity attached?", "clear", "Destroying the vector", "Destroying its enclosing owner", "Ending its automatic lifetime", "clear removes elements but keeps storage."),
             ("concept", "Which resource refuses every allocation?", "null_memory_resource()", "new_delete_resource()", "Default pool", "Arena with free space", "A null resource throws bad_alloc."),
             ("bug", "Why align a placement buffer?", "Meet T's alignment requirement", "Enable copying", "Prevent exceptions", "Double capacity", "Size alone cannot ensure a valid object address."),
             ("concept", "When does monotonic storage become reusable as a batch?", "On release", "After each pop_back", "After each erase", "On each element assignment", "Individual deallocation does not reset the allocation cursor.")]),
        _chapter(
            20, "capstone-lru", "Build a generic thread-safe LRU cache",
            "Combine a hash index and a recency list so a cache hit can promote an entry without searching twice.",
            """Put the most recently used key at the front. Evict from the back.
Every key occurs once in the list and maps to its own list iterator in the index.
The sizes agree and never exceed capacity at a public operation boundary.
A hit changes order. A miss returns nullopt and leaves both containers untouched.
List iterators survive same-list splice. Hash rehashing invalidates map iterators, so store list iterators.
Hash operations are expected O(1) with good distribution and worst-case linear under collisions.
Account separately for the cost of hashing keys, copying values and waiting for the lock.""",
            """front [B:2] <-> [A:1] back
       ^         ^
index  B         A""",
            _cpp("1 1", "list", "", r"""std::list<int> keys{2, 1};
auto it = keys.begin();
++it;
keys.splice(keys.begin(), keys, it);
std::cout << keys.front() << ' ' << *it << '\n';"""),
            "Protect both containers as one invariant",
            """A single mutex serializes lookup, promotion and eviction. Even a successful get needs exclusive access.
Return a snapshot by value so no reference escapes the critical section.
Use copyable keys and values with stable, nonthrowing hash and equality and nonthrowing value move assignment.
Avoid reentrant user operations under the lock. The mutex also disables unsafe memberwise cache copying.
Insert the list node first. If indexing fails, undo that node before propagating the exception.
Only evict after indexing succeeds. Budget transient space for one extra entry.
The following miss check uses find because operator[] would create a new entry.""",
            _cpp("0", "unordered_map", "", r"""std::unordered_map<int, int> index;
if (index.find(7) == index.end())
    std::cout << index.size() << '\n';"""),
            "Erasing just the list tail leaves a dangling iterator in the index.",
            "Erase the index entry using the live tail key before popping the node.",
            _cpp("10 0 30", "list mutex optional unordered_map utility", """template<class K, class V>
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
};""", r"""Lru<int, int> cache(2);
cache.put(1, 10);
cache.put(2, 20);
auto first = cache.get(1);
cache.put(3, 30);
std::cout << first.value_or(-1) << ' '
          << cache.get(2).has_value() << ' '
          << cache.get(3).value_or(-1) << '\n';"""),
            ("Trace the two-slot cache from front to back.",
             """put 1, put 2 -> [2,1]
get 1        -> [1,2] returns 10
put 3        -> [3,1,2] -> [3,1]""",
             """Key 2 misses because the earlier read protected key 1.
If copying a result throws, the hit has still been promoted. The index remains valid.
Join all users before destroying the cache. A mutex protects operations only during the cache lifetime."""),
            [("list", "std::list<T>", "Own stable nodes."),
             ("splice", "l.splice(l.begin(),l,it)", "Promote one node."),
             ("find", "index.find(k)", "Probe without insertion."),
             ("optional", "std::optional<V>", "Return an independent snapshot."),
             ("scoped_lock", "std::scoped_lock g(m)", "Serialize changes."),
             ("pop_back", "l.pop_back()", "Remove the oldest node.")],
            ("Set capacity to zero.", "All reads miss and print -1 0 -1.",
             "Replace put(3,30) with put(2,99).", "The update promotes 2 and prints 10 1 -1."),
            ("Keep both slots occupied until an insertion exceeds capacity.", "items.size() > limit", "items.size() >= limit",
             "Equality is a valid full cache. Premature eviction loses key 1 before its first read."),
            [("predict", "Which key is evicted after put 1, put 2, get 1, put 3 at capacity two?", "2", "1", "3", "None", "Reading 1 promotes it and leaves 2 at the tail."),
             ("bug", "Why lock a hit?", "It mutates recency", "It clears the cache", "It rehashes every time", "It always allocates a node", "Splice modifies shared links."),
             ("concept", "What survives promotion by same-list splice?", "Iterator to the moved node", "Original position", "Original rank", "Original neighbors in every case", "The node keeps its identity while links change."),
             ("bug", "What must happen if indexing a fresh node throws here?", "Pop the new front", "Pop the old tail", "Clear the index", "Ignore the error", "Rollback restores one list node per index entry."),
             ("concept", "What is the worst-case hash lookup cost for n colliding keys?", "O(n)", "O(1)", "O(log n)", "O(n squared)", "One bucket may require comparing all n keys.")]),
    ]
