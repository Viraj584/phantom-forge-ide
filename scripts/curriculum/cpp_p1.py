"""C++20 bootcamp and core library labs. Each fenced program runs independently."""

from textwrap import indent


def _program(output, statements, headers="", definitions=""):
    includes = "".join(f"#include <{h}>\n" for h in ["iostream", *headers.split()])
    helpers = definitions.strip() + "\n\n" if definitions else ""
    return (f"{includes}\n{helpers}int main() {{\n"
            f"{indent(statements.strip(), '    ')}\n    std::cout << '\\n';\n}}\n"
            f"// Output: {output}\n")


def _chapter(n, slug, title, summary, model, diagram, first, analysis,
             second, trap, fix, starter, trace, cards, practice, drill, questions):
    phase = int(n > 4)
    lesson_id = f"cpp-{n:02}-{slug}"
    api = [dict(name=name, signature=sig, summary=description)
           for name, sig, description in cards]
    rows = "\n".join(f"| `{name}` | `{sig}` | {desc} |" for name, sig, desc in cards)
    quiz = []
    for i, (kind, question, right, wrong1, wrong2, wrong3, why) in enumerate(questions):
        options = [wrong1, wrong2, wrong3]
        answer = (n + i) % 4
        options.insert(answer, right)
        quiz.append(dict(id=f"cpp-m{n:02}-q{i+1}", kind=kind, question=question,
                         options=options, answer=answer, explanation=why))
    prompt, good, bad = drill
    assert starter.count(good) == 1
    solution, output = starter.rsplit("// Output: ", 1)
    broken = solution.replace(good, bad)
    body = f"""### 1. {title}

{summary}

{model}

**Draw the state**

```text
{diagram}
```

**First experiment**

```cpp
{first}```

### 2. {analysis[0]}

{analysis[1]}

```cpp
{second}```

> **Famous Trap + Official Fix**
>
> {trap}
>
> {fix}

**Compare the operations**

| Name | C++20 spelling | Contract |
| --- | --- | --- |
{rows}

### 3. Trace the starter

{trace[0]}

```cpp
{starter}```

**Follow one execution**

```text
{trace[1]}
```

{trace[2]}

**Try two changes independently**

1. {practice[0]}
2. {practice[2]}

**Check your predictions**

1. {practice[1]}
2. {practice[3]}

### 4. Repair the program

{prompt}

```cpp
{broken}```

**Target stdout**

```text
{output}```

**Verify the repair**

Save your edit as `lab.cpp`. Read the first diagnostic before changing a second line.

```sh
g++ -std=c++20 -pthread -O1 -Wall -Wextra -Wpedantic lab.cpp -o lab
./lab
```

**Solution and reasoning**

Replace `{bad}` with `{good}`.
{questions[-1][-1]}

**Recall without running**

{questions[0][1]}
"""
    return dict(id=lesson_id, order=60+n, language="cpp", module=n, phase=phase,
                phase_title=("Phase 1 · References, RAII & Core STL" if phase else
                             "Phase 0 · Complete Syntax Bootcamp"),
                day=1 if n <= 7 else 2, sprint_minutes=45, title=title,
                summary=summary, body_md=body, builtins=api, starter=starter,
                syntax_drill=dict(prompt=prompt, broken_code=broken, expected_stdout=output),
                quiz=quiz)


def lessons():
    return [
        _chapter(
            1, "syntax-init", "Modern C++20 initialization, deduction and output",
            "Convert a batch count into a price while making every type conversion visible.",
            """A translation unit starts here with `#include <iostream>`.
The header declares the standard stream objects in namespace `std`.
Execution enters `main`. Falling off its end reports success.

Read `int count{3}` from left to right. Choose a type, name storage and supply a value.
Empty braces give an integer zero. An uninitialized automatic `int count;` has no usable value.
List initialization checks for narrowing even when a compiler would accept ordinary assignment.
For example, `int n{2.0}` is ill-formed even though two fits exactly.
An integer constant expression can initialize a smaller integer type if its value fits.
That exception permits `unsigned char c{42}` on every conforming implementation.

Each insertion into `std::cout` returns the stream so another insertion can follow.
A newline separates records. Use `std::endl` only when you also want a flush.""",
            """namespace shop          main
    unit = 7  --------> count = 3
                         total = count * shop::unit
stream  <-------------- 21""",
            _program("21", """int count{3};
auto total = count * shop::unit;
std::cout << total;""", definitions="namespace shop { constexpr int unit{7}; }"),
            ("Decide what the compiler can deduce",
             """A namespace groups related names. The scope operator selects one definition.
Writing `shop::unit` keeps another library's `unit` available under its own qualifier.
Avoid importing every name from a namespace into a shared header.

With `auto`, the initializer supplies type information. The resulting type stays fixed.
A plain value declaration drops top-level const and copies an initialized lvalue.
Use `const auto&` to read the original through an alias.
Direct `auto n{3}` deduces int. Copy-list `auto n = {3}` deduces `std::initializer_list<int>`.
Include `<initializer_list>` when using the latter.

A const object may get its initial value from a runtime calculation.
A constexpr variable must satisfy constant initialization rules and is const.
Use `static_assert` to check a compile-time invariant before the program can run."""),
            _program("4 5", """constexpr int seats{4};
static_assert(seats > 0);
auto available = seats;
++available;
std::cout << seats << ' ' << available;"""),
            "Braces can select a list constructor. `std::vector<int>{3, 7}` contains two elements.",
            "For three copies of seven use `std::vector<int>(3, 7)`. Check constructor overloads before changing delimiters.",
            _program("3.5", """constexpr int cents{350};
const auto price = cents / 100.0;
std::cout << price;"""),
            ("Print the dollar value of a label stored in cents.",
             """cents        int       350
divisor      double    100.0
promotion    double    350.0
quotient     double    3.5""",
             """The divisor determines which arithmetic happens before deduction.
Two int operands would discard the remainder before any assignment to double.
Here the stream uses default formatting so it prints no trailing zero.
Keep monetary amounts in integer minor units when exact accounting matters."""),
            [("int", "int x{}", "Start at zero."),
             ("auto", "auto x = expr", "Deduce a value type."),
             ("const", "const int x{n}", "Freeze a value after initialization."),
             ("constexpr", "constexpr int k{4}", "Define a compile-time constant."),
             ("namespace", "namespace shop {}", "Group declarations."),
             ("std::cout", "std::cout << x", "Insert formatted output.")],
            ("Change cents to 375.", "The result becomes 3.75.",
             "Change the divisor to 100.0f.", "The quotient has type float and still prints 3.5."),
            ("Preserve the fractional dollar by changing only the divisor.", "100.0", "100"),
            [("predict", "What does int n{} initialize n to?", "0", "1", "Indeterminate", "A null pointer", "Empty braces value-initialize this scalar."),
             ("bug", "Which declaration narrows?", "int x{1.0}", "int x{1}", "double x{1}", "int x{}", "Floating to integer conversion is narrowing in a list."),
             ("concept", "What type does auto x{5} select?", "int", "double", "initializer_list<int>", "int&", "One direct-list element supplies the deduced type."),
             ("concept", "Which variable declaration requires a constant initializer?", "constexpr int k = expr", "const int k = expr", "auto k = expr", "int k = expr", "constexpr requires compile-time initialization here."),
             ("predict", "What is 350 / 100 with int operands?", "3", "3.5", "4", "0", "Integer division truncates toward zero. A double divisor converts the dividend before division.")]),
        _chapter(
            2, "syntax-control", "Scoped decisions, range loops and three-way comparison",
            "Read a sequence of score pairs and classify each round without leaking temporary state.",
            """An if initializer runs once before the condition.
Its names remain visible in the condition and both branches.
They disappear after the entire statement. This limits accidental reuse of a stale result.

A switch can use the same initializer form. Its selector can be an integer or enumeration.
Case labels are constant destinations within a single statement.
Control continues across labels unless a break, return or other transfer intervenes.
Mark deliberate continuation with `[[fallthrough]];` just before the next label.
Put local declarations in braces inside a case to avoid jumping past initialization.

A range loop evaluates its range once and walks from begin to end.
A continue advances to the next element. A break exits the innermost loop or switch.""",
            """round (2, 5)
    |
    +--> compare --> less    --> loss
                  --> equal   --> draw
                  --> greater --> win""",
            _program("draw", """if (int delta = 4 - 4; delta == 0)
    std::cout << "draw";
else
    std::cout << "decided";"""),
            ("Name the parts of a record",
             """For a vector v, `for (const auto& x : v)` binds a read-only alias each iteration.
Use `auto&` to edit elements and `auto` for independent copies of ordinary values.
A structured binding introduces names for components of one hidden object.
With `auto [a, b] = pair;` that object is a copy for a plain pair of integers.
With `const auto& [a, b]` the names refer into the existing pair.

The spaceship operator compares two integers and produces a `std::strong_ordering`.
Test it against zero. Its representation need not be an integer score.
A floating comparison can instead produce `std::partial_ordering::unordered` for NaN.
In that case less, equal and greater tests against zero all fail.
Check unordered explicitly when the domain permits it."""),
            _program("2 7", """std::pair p{2, 5};
auto [a, b] = p;
a += b;
std::cout << p.first << ' ' << a;""", "utility"),
            "Appending to a vector during a range loop can invalidate the saved end even with spare capacity.",
            "Collect additions separately and append after traversal. For a fixed input prefix, save its size and use indices.",
            _program("WDL", """std::vector<std::pair<int, int>> rounds{{3, 1}, {2, 2}, {0, 4}};
for (const auto& [a, b] : rounds) {
    if (auto cmp = a <=> b; cmp > 0) {
        std::cout << 'W';
    } else {
        switch (int(cmp == 0)) {
        case 1: std::cout << 'D'; break;
        default: std::cout << 'L';
        }
    }
}""", "compare utility vector"),
            ("Follow the first player's result through each branch.",
             """a   b   cmp       switch    stream
3   1   greater   skipped   W
2   2   equal     true      WD
0   4   less      false     WDL""",
             """The else branch knows the first score is at most the second.
The switch therefore needs just one equality test.
The break leaves the switch and control reaches the next loop iteration.
Reversing the comparison would change the viewpoint for every unequal pair."""),
            [("if", "if (int x = f(); x)", "Scope a test value."),
             ("switch", "switch (n)", "Dispatch by value."),
             ("break", "break;", "Exit one enclosing loop or switch."),
             ("for", "for (const auto& x : v)", "Borrow each element."),
             ("binding", "auto [x, y] = p", "Decompose a pair by value."),
             ("spaceship", "a <=> b", "Produce an ordering category for integers.")],
            ("Reverse a and b in the comparison.", "The stream reads LDW.",
             "Remove the break.", "The draw also emits L, producing WDLL."),
            ("Give draws their own branch without counting them as wins.", "cmp > 0", "cmp >= 0"),
            [("predict", "Which test holds for (2 <=> 5)?", "< 0", "> 0", "== 0", "unordered", "Two precedes five in integer order."),
             ("concept", "Where is an if initializer visible after the condition?", "Both branches", "Only then", "Only else", "Entire function", "Both substatements share the initializer scope."),
             ("bug", "Which loop declaration copies ordinary int elements and loses edits?", "auto x", "auto& x", "int& x", "auto&& x", "A value loop variable owns its own integer."),
             ("concept", "Which statement marks deliberate case continuation?", "[[fallthrough]];", "continue;", "break;", "return;", "The attribute documents the transition to another label."),
             ("bug", "Which comparison accepts ties as wins?", "cmp >= 0", "cmp > 0", "cmp < 0", "cmp != 0", "Equality produces a result equal to zero. Strict greater excludes draws.")]),
        _chapter(
            3, "syntax-functions", "Overloads, default arguments and parameter contracts",
            "Choose how a function receives data and predict which overload a call selects.",
            """A declaration gives the compiler a name, parameter types and return type.
Overloads share a name but differ in their parameter lists.
Return type alone cannot distinguish two calls with identical arguments.

At a call site, discard candidates that cannot accept the supplied arguments.
A visible default can fill a missing trailing argument.
Rank conversions for the remaining candidates. An exact match generally beats a promotion,
which generally beats an ordinary numeric conversion.
If neither candidate is better overall the call can be ambiguous.

A default expression is evaluated each time its argument is omitted.
Put defaults on the declaration visible to callers and avoid repeating them on the definition.
Adding `f(int, int = 0)` beside `f(int)` makes `f(1)` ambiguous.""",
            """scale(3)      -> int overload     -> factor defaults to 2
scale(3.0)    -> double overload  -> add half
scale(3, 4)   -> int overload     -> factor supplied""",
            _program("6 3.5", """std::cout << scale(3) << ' ' << scale(3.0);""",
                     definitions="""int scale(int x, int factor = 2) { return x * factor; }
double scale(double x) { return x + 0.5; }"""),
            ("Read a signature as a promise",
             """A value parameter creates a separate object. An lvalue string argument normally copies.
A const reference can observe an existing string without copying its characters.
A mutable lvalue reference requires a suitable lvalue and permits changes visible to the caller.
Neither reference parameter by itself guarantees a lifetime beyond the call.

The trailing form `auto size_of(const T& t) -> decltype(t.size())` can name a parameter
in its return type because that parameter has already been declared.
A fixed trailing `-> int` means the same return type as a leading int.

An inline function can have equivalent definitions in multiple translation units
under the one-definition rule, useful for definitions in ordinary headers.
Inlining machine instructions remains an optimizer decision.
A discarded `[[nodiscard]]` result invites a diagnostic. Inspect the result or explicitly discard it."""),
            _program("ab", """std::string name{"a"};
append(name, "b");
std::cout << name;""", "string",
                     """void append(std::string& out, const std::string& suffix) {
    out += suffix;
}"""),
            "Top-level const on a value parameter cannot create another overload. Both `f(int)` and `f(const int)` declare the same function.",
            "Choose one value signature. For different access permissions use distinct reference types such as `T&` and `const T&`.",
            _program("7 14", """int balance{5};
credit(balance);
std::cout << balance << ' ' << doubled(balance);""",
                     definitions="""inline void credit(int& account, int amount = 2) {
    account += amount;
}

[[nodiscard]] auto doubled(int value) -> int {
    return value * 2;
}"""),
            ("Distinguish the object updated in place from the value used for reporting.",
             """balance     5 ----> 7
account     ^ alias  |
value                +----> copy 7 ----> result 14""",
             """The default supplies amount before credit starts.
The assignment writes through the alias. Returning destroys only local parameter state.
The reporting function can change its own value without modifying balance.
For small arithmetic types, copying also keeps aliasing out of the computation."""),
            [("value", "void f(int x)", "Receive a separate integer."),
             ("read", "void f(const T& x)", "Borrow for reading."),
             ("write", "void f(T& x)", "Permit caller-visible edits."),
             ("default", "void f(int x = 1)", "Supply an omitted argument."),
             ("inline", "inline int f()", "Allow matching header definitions."),
             ("nodiscard", "[[nodiscard]] auto f() -> int", "Encourage checking a result.")],
            ("Supply 4 as the amount.", "The output becomes 9 18.",
             "Call doubled(3) instead.", "The balance still prints 7 followed by 6."),
            ("Make credit update its caller by changing the first parameter.", "int& account", "int account"),
            [("predict", "Which scale overload handles 3.0?", "double", "int", "Neither", "Both run", "An unsuffixed floating literal has type double."),
             ("bug", "What happens with f(int) and f(int,int=0) for f(2)?", "Ambiguous", "First wins", "Second wins", "Both run", "Both offer the same conversion for the single supplied argument."),
             ("concept", "What does inline permit in ordinary headers?", "Matching definitions across translation units", "Guaranteed expansion", "Automatic recursion removal", "Return-only overloads", "Inline changes definition rules independently of optimization."),
             ("concept", "What does nodiscard encourage?", "A diagnostic for an ignored result", "A runtime exception", "Deletion of the function", "A forced copy", "The compiler may warn when the return value is discarded."),
             ("predict", "With a value parameter, what balance remains after credit starts from 5?", "5", "7", "10", "14", "A value parameter updates a copy. A mutable reference writes directly to balance.")]),
        _chapter(
            4, "syntax-classes", "Class invariants and special members",
            "Build a small counter whose public interface controls initialization and mutation.",
            """Both struct and class can contain data, methods, constructors and access labels.
A struct defaults to public member access and public inheritance.
A class defaults to private member access and private inheritance.
Explicit access labels override those defaults for subsequent members.

An aggregate can expose related fields for direct initialization.
A class with a user-declared constructor in C++20 is no longer an aggregate.
Use a constructor to establish the conditions every later operation relies on.
A constructor has the class name and no return type.

A member initializer list follows a colon and constructs subobjects directly.
Assignment in the body happens after those subobjects have already been initialized.
References and const integers need initialization before the body runs.""",
            """Counter{4}
    |
    +-- initialize value_ from 4
    +-- run constructor body
    +-- allow reads and updates
    +-- destroy at scope exit""",
            _program("9", """Point origin{};
Point p{4, 5};
std::cout << p.x + p.y + origin.x;""", definitions="struct Point { int x; int y; };"),
            ("Control implicit conversions and observation",
             """An explicit one-argument constructor accepts direct initialization such as `Id id{7}`.
It prevents an integer from silently becoming an Id in a call expecting an Id.
Use a named type at the call site to show which unit or identifier is intended.

A trailing const qualifies the implicit object parameter.
A const member function can read ordinary fields but cannot change them through this.
It can be called on a const object. A non-const overload may provide a writable interface.

The compiler can generate construction, destruction, copying and moving.
Writing `= default` requests the usual operation when members support it.
A user-declared constructor suppresses automatic declaration of the default constructor.
A user-declared copy constructor or destructor can suppress implicit moves.
Leave the other special members implicit when the fields already behave correctly."""),
            _program("7", """const Id id{7};
std::cout << id.get();""", definitions="""class Id {
    int number_;
public:
    explicit Id(int n) : number_{n} {}
    int get() const { return number_; }
};"""),
            "Members initialize in declaration order. Listing a later field first cannot make its value available to an earlier field.",
            "Declare dependencies first and list initializers in the same order. Enable -Wreorder to catch mismatches.",
            _program("4 5", """Counter live{4};
const Counter snapshot = live;
live.tick();
std::cout << snapshot.read() << ' ' << live.read();""",
                     definitions="""class Counter {
    int value_{0};
public:
    Counter() = default;
    explicit Counter(int start) : value_{start} {}
    void tick() { ++value_; }
    int read() const { return value_; }
};"""),
            ("Copy the counter before advancing it once.",
             """live.value_       4 --------> 5
                  |
snapshot.value_   +-- copy -> 4""",
             """The default constructor uses the field initializer of zero.
The integer constructor overrides it for live.
Memberwise copying duplicates the integer. Each counter now has separate storage.
The const snapshot makes the observer's qualification part of the compile-time test."""),
            [("struct", "struct P {};", "Default to public access."),
             ("class", "class C {};", "Default to private access."),
             ("explicit", "explicit C(int n)", "Require deliberate construction."),
             ("initializer", "C(int n) : x{n} {}", "Construct a field directly."),
             ("observer", "int get() const", "Support const callers."),
             ("default", "C() = default;", "Request generated default construction.")],
            ("Use Counter live{}.", "The output becomes 0 1.",
             "Move tick before the copy.", "Both reads produce 5."),
            ("Allow read on the const snapshot without weakening the snapshot declaration.", "read() const", "read()"),
            [("concept", "What is the initial access in a class?", "private", "public", "protected", "package", "A class begins with private access."),
             ("predict", "What does Counter{}.read() return?", "0", "1", "4", "Indeterminate", "The defaulted constructor uses the field initializer."),
             ("bug", "Which initialization conflicts with explicit Counter(int)?", "Counter c = 4;", "Counter c{4};", "Counter c(4);", "Counter c{};", "Copy initialization from int excludes this explicit constructor."),
             ("concept", "What orders ordinary field initialization?", "Field declaration order", "Alphabetical order", "Initializer list order", "First use", "Subobjects follow their declarations regardless of initializer spelling."),
             ("bug", "Which qualifier lets snapshot call read?", "Trailing const", "Leading const on int", "explicit", "inline", "Trailing const permits a const receiver. Qualifying the returned integer alone leaves the receiver mutable.")]),
        _chapter(
            5, "raii-smart-ptrs", "RAII, the Rule of Zero and smart pointers",
            "Trace cleanup through nested scopes and choose ownership edges that allow a graph to disappear.",
            """Resource acquisition is initialization ties a resource to an object's lifetime.
A constructor establishes ownership and the destructor releases it.
Automatic objects leave a block in reverse order of completed construction.
This holds on a return and during exception unwinding to a handler.
If construction fails, already constructed subobjects are cleaned up.

A destructor should avoid throwing, especially while another exception is active.
Expose an explicit operation if the caller needs to handle a cleanup error.

The Rule of Zero delegates cleanup to fields with suitable ownership semantics.
A struct holding a string and vector can use generated special members.
A unique_ptr field naturally makes copying unavailable while allowing generated moves.""",
            """outer constructed
  inner constructed
  inner destroyed    -> B
outer destroyed      -> A
stream                  BA""",
            _program("BA", """{
    Guard outer{'A'};
    { Guard inner{'B'}; }
}""", definitions="""struct Guard {
    char tag;
    ~Guard() { std::cout << tag; }
};"""),
            ("Separate owners from observers",
             """Create one exclusive owner with `std::make_unique<T>(args...)`.
Moving the pointer transfers ownership and leaves the source empty.
Calling get gives a raw pointer for borrowing. Never create another owner from that address.

Use `std::make_shared` when several independent clients must keep an object alive.
A shared pointer copy participates in the same control block.
The last strong owner releases the managed object.
Weak observers can keep the control block around after object destruction.

A weak pointer does not contribute to the strong count.
Call lock once and hold its result through the entire access.
Testing expired and later assuming success leaves a gap where ownership could change.
Shared lifetime management alone provides no synchronization for writes to the pointee."""),
            _program("8 0", """auto first = std::make_unique<int>(8);
auto next = std::move(first);
std::cout << *next << ' ' << bool(first);""", "memory utility"),
            "Two nodes that own each other through shared pointers keep positive strong counts after all outside owners leave.",
            "Let the parent own the child and give the child a weak parent link. Lock the link before following it.",
            _program("7 0", """std::weak_ptr<Node> watch;
{
    auto root = std::make_shared<Node>();
    root->child = std::make_shared<Node>();
    root->child->parent = root;
    watch = root;
    if (auto p = root->child->parent.lock()) std::cout << p->id << ' ';
}
std::cout << bool(watch.lock());""", "memory",
                     """struct Node {
    int id{7};
    std::shared_ptr<Node> child;
    std::weak_ptr<Node> parent;
};"""),
            ("Check whether the root survives the last external owner.",
             """watch --weak--> root --strong--> child
                 ^                  |
                 +------weak--------+
root owners     1 -> 2 -> 1 -> 0""",
             """The local p keeps the root alive through the print.
Leaving the if releases p. Leaving the block releases root.
Destroying the root releases its child field and therefore the child.
The final lock fails safely and the stream prints zero for false."""),
            [("make_unique", "std::make_unique<T>()", "Create an exclusive owner."),
             ("move", "std::move(p)", "Allow a move from p."),
             ("make_shared", "std::make_shared<T>()", "Start shared ownership."),
             ("weak_ptr", "std::weak_ptr<T> w", "Observe without owning."),
             ("lock", "w.lock()", "Acquire ownership if still alive."),
             ("reset", "p.reset()", "Release this owner's interest.")],
            ("Set root->id to 9 before linking.", "The output becomes 9 0.",
             "Reset root before the closing brace after the if.", "Destruction happens earlier and the output stays 7 0."),
            ("Keep watch as an observer so lock remains available and the root can die.", "std::weak_ptr<Node> watch", "std::shared_ptr<Node> watch"),
            [("predict", "Which local guard leaves a nested scope first?", "Inner", "Outer", "Both simultaneously", "Neither", "The inner block ends first."),
             ("bug", "Which edge can keep a shared parent-child cycle alive?", "Strong child-to-parent link", "Weak parent link", "Integer id", "Empty weak observer", "The reverse strong edge sustains both counts."),
             ("concept", "What does make_unique return?", "Exclusive owner", "Shared owner", "Weak observer", "Raw address", "The returned unique_ptr controls destruction."),
             ("predict", "What does lock return after expiration?", "Empty shared_ptr", "Dangling reference", "New object", "Exception", "An expired object cannot be acquired again."),
             ("concept", "Which handle can observe without extending the shared object's lifetime?", "weak_ptr", "shared_ptr copy", "Another strong owner", "Successful lock result", "A weak_ptr supports lock while leaving the strong count unchanged until acquisition.")]),
        _chapter(
            6, "vector-array-memory", "Contiguous storage, vector growth and fixed arrays",
            "Distinguish constructed elements from spare storage and identify when an iterator must be replaced.",
            """A vector owns a sequence whose length can change at runtime.
For ordinary element types its elements occupy consecutive addresses.
The packed specialization `vector<bool>` has different reference and storage behavior.
An array such as `std::array<int, 4>` stores four integers inside the array object.
Its extent is part of its type and cannot grow.

Adjacent values often share a cache line. A sequential scan can use many bytes of a fetched line.
Hardware prefetching can also benefit from predictable addresses.
A vector of pointers keeps the pointers adjacent. Their targets may still be scattered.

Size counts live elements. Capacity measures how many fit before growth requires new storage.
The half-open range from begin to end spans only the live elements.
Even a successful reserve gives no permission to index beyond size.""",
            """reserve(5), size 2, one possible allocation
index      0     1     2     3     4
         [ 8 ] [ 9 ] [ . ] [ . ] [ . ]
           ^           ^
         begin        end""",
            _program("2 1", """std::vector<int> v{8, 9};
v.reserve(5);
std::cout << v.size() << ' ' << (v.capacity() >= 5);""", "vector"),
            ("Track invalidation at each operation",
             """Reserve requests a lower bound. A request above current capacity reallocates.
A smaller request leaves storage unchanged.
Resize grows by constructing elements or shrinks by destroying the tail.
For ordinary `vector<int>`, growing with one argument appends zeros.

Reallocation invalidates all element references, pointers and iterators.
With sufficient space, push_back preserves existing element references but changes end.
Insertion without reallocation invalidates iterators at and after the insertion point.
Erase invalidates iterators and references at or after its position.
Use the iterator returned by erase to resume a traversal.

Implementations often grow geometrically to achieve amortized constant append cost.
The growth factor is unspecified. Reserving exactly one more slot repeatedly can force quadratic work."""),
            _program("3 0", """std::vector<int> v{8};
v.resize(3);
std::cout << v.size() << ' ' << v.back();""", "vector"),
            "Writing v[0] after reserving space in an empty vector violates the index precondition.",
            "Append with push_back or create live elements with resize. Use at for checked access when an index is uncertain.",
            _program("3 12", """std::array<int, 3> input{2, 4, 6};
std::vector<int> samples;
samples.reserve(input.size());
for (int n : input)
    samples.push_back(n);
int sum{};
for (int n : samples)
    sum += n;
std::cout << samples.size() << ' ' << sum;""", "array vector"),
            ("Copy a fixed batch into a dynamic sequence and audit the count and total separately.",
             """operation      live sequence      size
reserve        []                   0
push 2         [2]                  1
push 4         [2,4]                2
push 6         [2,4,6]              3""",
             """A single reservation covers all three appends.
The sum alone cannot detect unexpected leading zeros.
Checking size catches a double initialization bug even when the total looks correct.
For this known length the original array also supports a direct sum without a copy."""),
            [("array", "std::array<int, N> a{}", "Own N zeroed integers."),
             ("size", "v.size()", "Count live elements."),
             ("capacity", "v.capacity()", "Measure available slots including live elements."),
             ("reserve", "v.reserve(n)", "Plan storage without changing length."),
             ("resize", "v.resize(n)", "Change the live count."),
             ("push_back", "v.push_back(x)", "Construct a new last element."),
             ("at", "v.at(i)", "Throw out_of_range for an invalid index.")],
            ("Reserve just one slot.", "The output stays 3 12 but growth may reallocate.",
             "Change 6 to 9.", "The size stays 3 and the sum reaches 15."),
            ("Plan space for the input without adding any elements before the loop.", "samples.reserve", "samples.resize"),
            [("predict", "What size follows reserve(10) on an empty vector?", "0", "10", "1", "Unspecified", "Reserve changes storage capacity only."),
             ("bug", "What survives vector reallocation as a usable position for an unchanged prefix?", "Saved numeric index", "Old iterator", "Old reference", "Old data pointer", "An index can be applied afresh to the new storage."),
             ("concept", "Where does std::array store elements?", "Inside the object", "Always in a separate allocation", "In a linked list", "In a hash table", "The fixed extent is part of the array type."),
             ("concept", "Which iterator changes on append with spare capacity?", "Old end", "First element of a nonempty vector", "Every existing element", "Only the second element", "The old past-the-end position is invalidated by append."),
             ("predict", "What size results from resize(3) then three appends?", "6", "3", "0", "9", "Resize creates three live elements. Reserve leaves the initial size zero so three appends produce exactly three elements.")]),
        _chapter(
            7, "views-span-stringview", "Borrowed text and buffers with string_view and span",
            "Parse a label and update a slice of readings without allocating a second buffer.",
            """An owning string manages its characters and supplies a terminating zero.
Many implementations keep short text in storage inside the string object.
This small string optimization (SSO) can avoid a separate allocation.
Neither its threshold nor its presence is a portable contract.
Moving a short string may copy its inline characters to a different address.

A string_view describes a sequence of characters through a pointer and a length.
Copying it copies the description. The original storage must remain valid.
A literal has static storage duration, so a view of a literal can survive a function return.
A view of a local string cannot safely survive destruction of that string.

A substring view may end before the owner's terminating zero.
Stream insertion respects the view length. A C string API generally searches for a zero.""",
            """owner      [c][p][u][:][4][2][0 terminator]
view        ^--------^
data        c          length 3
suffix                 ^----^ length 2""",
            _program("cpu 42", """std::string_view line{"cpu:42"};
auto key = line.substr(0, 3);
line.remove_prefix(4);
std::cout << key << ' ' << line;""", "string_view"),
            ("Choose element permissions independently of view lifetime",
             """A span describes contiguous elements of one type.
Dynamic extent stores a runtime count. A static extent such as `std::span<int, 3>` encodes it in the type.
A span can borrow a built-in array, std::array or ordinary vector.
Use `std::span<const int>` to restrict writes through the view.
A const span of mutable int still allows element writes.

Subspan takes an offset and optionally a count.
In C++20 validate the offset against size before subtracting it from size.
Then compare the count with the remaining length to avoid unsigned addition overflow.
Indexing a span requires a valid position. It supplies no automatic lifetime check.
After a vector reallocates, rebuild every span from the new storage."""),
            _program("9", """int values[]{1, 2, 3};
const std::span<int> all{values};
all.subspan(1, 1)[0] = 9;
std::cout << values[1];""", "span"),
            "Binding `std::string_view v = owner.substr(0, 3);` borrows a temporary string that dies at the semicolon.",
            "Take `std::string_view{owner}.substr(0, 3)` and keep owner alive and stable. Copy into a string if the result must escape.",
            _program("cpu 8 10", """std::string label{"cpu:42"};
std::string_view key = std::string_view{label}.substr(0, 3);
int data[]{1, 4, 5};
std::span<int> values{data};
for (int& n : values.subspan(1))
    n *= 2;
std::cout << key << ' ' << data[1] << ' ' << data[2];""", "span string string_view"),
            ("Keep both owners in main and identify the storage each view reaches.",
             """label     cpu:42    key   [0,3) -> cpu
data      1 4 5
tail        ^ ^     edits [1,3)
result    1 8 10""",
             """The temporary string_view wrapper can disappear because label owns the bytes.
The span loop uses references so each multiplication writes to data.
Neither operation changes an owner's length or capacity.
Returning key from this main-like scope would leave a view into destroyed storage."""),
            [("string", "std::string s", "Own text."),
             ("string_view", "std::string_view v{s}", "Borrow characters."),
             ("substr", "v.substr(pos, n)", "Slice a text view."),
             ("remove_prefix", "v.remove_prefix(n)", "Advance a view within its bounds."),
             ("span", "std::span<T> a", "Borrow contiguous elements."),
             ("subspan", "a.subspan(i, n)", "Select a valid interval.")],
            ("Use subspan(2).", "Only the last value doubles, producing cpu 4 10.",
             "Select four characters for key.", "The colon appears after cpu."),
            ("Borrow writable integers so the existing loop can update the array.", "std::span<int> values", "std::span<const int> values"),
            [("predict", "What does string_view of abc sliced with substr(1, 1) display?", "b", "a", "bc", "abc", "The second argument is a count."),
             ("bug", "Which result dangles after returning from a function?", "View of a local string", "Owned string by value", "View of a literal", "Copied integer", "The local owner's lifetime ends on return."),
             ("concept", "What SSO threshold does C++20 require?", "None", "15", "22", "31", "Inline storage is an implementation choice."),
             ("bug", "Why can passing a substring's data() to a C string printer overprint?", "No guaranteed zero at the slice end", "Views always allocate", "data always returns null", "Length includes two zeros", "The printer has no view length."),
             ("concept", "Which element type permits edits through a span?", "int", "const int", "const volatile int", "const unsigned", "A span of int exposes mutable references. A span of const int restricts access to reading.")]),
        _chapter(
            8, "associative-containers", "Ordered keys, hash tables and transparent lookup",
            "Index labels by name and distinguish inserting a new record from inspecting an existing one.",
            """A map stores unique keys paired with mapped values.
Iteration follows the comparison order and lookup takes logarithmic time.
A set uses the same ordering idea but stores just the unique keys.
Two keys are equivalent under an ordering when neither compares less than the other.
The comparator must provide a strict weak ordering.

An unordered_map uses a hash to narrow the search to a bucket.
Equality distinguishes keys that happen to collide.
Lookup is constant on average and linear in the worst case.
Iteration order is unspecified. Sort extracted keys if a report needs stable output.

A rehash redistributes elements and invalidates iterators.
Pointers and references to surviving elements remain valid across rehash.
Erasing an element ends its lifetime regardless of container choice.""",
            """ordered keys     ant -> bee -> cat
hash buckets     one possible layout
    0            bee
    1            ant, cat    compare keys within bucket
    2            empty""",
            _program("123", """std::set<int> seen{3, 1, 2, 1};
for (int key : seen)
    std::cout << key;""", "set"),
            ("Avoid unnecessary construction",
             """Use find when you need an iterator and contains when you need only presence.
Use at for a required mapping and handle out_of_range if absence is expected.
For a new key, try_emplace constructs the mapped object from the remaining arguments.
For a duplicate it preserves the stored value and avoids moving from a supplied rvalue.
Argument expressions still run before the call.

A transparent comparator such as `std::less<>` accepts compatible alternative key types.
That lets a map with owned string keys search with a borrowed string_view.
For heterogeneous unordered lookup in C++20 both hash and equality must be transparent.
Define `using is_transparent = void;` on the hasher and use `std::equal_to<>`.
Normalize both inputs to the same representation. Equivalent keys must hash identically.
The following hasher routes strings and views through one string_view operation."""),
            _program("6", """std::unordered_map<std::string, int, TextHash, std::equal_to<>> counts;
counts.try_emplace("red", 6);
if (auto it = counts.find(std::string_view{"red"}); it != counts.end())
    std::cout << it->second;""", "functional string string_view unordered_map",
                     """struct TextHash {
    using is_transparent = void;
    std::size_t operator()(std::string_view s) const noexcept {
        return std::hash<std::string_view>{}(s);
    }
};"""),
            "Reading counts[key] inserts a missing key with a value-initialized mapped value, changing the table during a query.",
            "Use find and check against end before dereferencing. Use contains for a pure membership test.",
            _program("0 4 1", """std::map<std::string, int, std::less<>> stock;
stock.try_emplace("ink", 4);
auto [it, added] = stock.try_emplace("ink", 9);
std::string_view query{"ink"};
std::cout << added << ' ' << it->second << ' ' << stock.contains(query);""", "functional map string string_view"),
            ("Keep the original stock level when a duplicate registration arrives.",
             """call               added     stored
insert ink 4        true      ink -> 4
insert ink 9        false     ink -> 4
contains ink        true      unchanged""",
             """The returned pair carries an iterator and an insertion flag.
Even a failed insertion gives access to the existing record.
The borrowed query needs no temporary owning string.
Use insert_or_assign instead when a new measurement should replace an older one."""),
            [("map", "std::map<K,V>", "Maintain key order."),
             ("set", "std::set<K>", "Keep distinct ordered keys."),
             ("unordered_map", "std::unordered_map<K,V>", "Use hashing and equality."),
             ("find", "m.find(k)", "Return an iterator or end."),
             ("contains", "m.contains(k)", "Test membership."),
             ("try_emplace", "m.try_emplace(k, args...)", "Construct only for a missing key."),
             ("insert_or_assign", "m.insert_or_assign(k, v)", "Overwrite an existing mapping.")],
            ("Change query to pen.", "Only the final flag changes to zero.",
             "Use pen for the second insertion.", "A new record gives 1 9 1."),
            ("Keep the first registered count on duplicate insertion.", 'stock.try_emplace("ink", 9)', 'stock.insert_or_assign("ink", 9)'),
            [("predict", "How many keys are in set<int>{3,3,1}?", "2", "1", "3", "0", "Duplicate keys collapse into one entry."),
             ("bug", "Which operation can insert a missing key in a map of integers?", "m[k]", "m.find(k)", "m.contains(k)", "m.at(k)", "Subscript supplies a default mapped value when absent."),
             ("concept", "Which relation must hold for equal hash-table keys?", "Same hash", "Distinct hashes", "Same address", "Different buckets", "Equal keys must reach the same bucket for lookup."),
             ("concept", "Which policies need transparency for heterogeneous unordered lookup?", "Hash and equality", "Hash only", "Allocator only", "Ordering only", "Lookup must both hash and compare the alternative type."),
             ("predict", "Which value remains after try_emplace of 9 over existing 4?", "4", "9", "13", "0", "try_emplace preserves an existing mapping. insert_or_assign would overwrite it.")]),
        _chapter(
            9, "lambdas-closures", "Lambda captures, closure objects and generic calls",
            "Build a stateful callable and follow its captured data across copies and returns.",
            """A lambda expression creates an object of an unnamed class type.
Read `[captures](parameters) mutable -> result { body }` from left to right.
The capture list describes access to enclosing local state.
The parameter list describes inputs supplied at invocation.
Mutable and the trailing result type are optional here.

A copy capture initializes state when the closure is created.
A reference capture observes the original object when the closure runs.
An empty list needs no enclosing automatic state for ordinary runtime use.
An init-capture like `[count = 0]` creates a new name inside the closure.
With `[p = std::move(owner)]` it can even take exclusive ownership.

By default a lambda's call operator is const in C++20.
Mutable allows changes to ordinary captured copies between calls.""",
            """outer n = 2       [n]          [&n]
                  copy 2        alias n
outer n = 8       reads 2       reads 8
closure dies      drops copy    leaves n alone""",
            _program("2 8", """int n{2};
auto snapshot = [n] { return n; };
auto live = [&n] { return n; };
n = 8;
std::cout << snapshot() << ' ' << live();"""),
            ("Translate the closure into a callable struct",
             """Imagine a captured integer as a field and the body as operator().
The following hand-written class models a mutable counter.
The real closure has a unique type and an implementation-defined layout.
A compiler need not represent a reference capture as a particular field.

Using auto in a parameter makes a generic lambda with a templated call operator.
For `[](auto x) { return x + x; }` each call deduces its own argument type.
A C++20 explicit template list such as `[]<class T>(T x, T y) { return x + y; }`
can require both parameters to deduce the same T.
A trailing return type can state an intended conversion across multiple return paths.
If no type is written, deduced return types must agree."""),
            _program("1 2", """Counter next{0};
std::cout << next() << ' ' << next();""", definitions="""struct Counter {
    int count;
    int operator()() { return ++count; }
};"""),
            "Returning a lambda that captures a local integer by reference leaves a dangling alias. Copying the closure preserves that alias.",
            "Capture the integer by value for independent state. For delayed work also inspect captured pointers and views because copying a handle can still leave a dangling target.",
            _program("11 13 11", """auto step = make_step(10);
auto other = step;
std::cout << step(1) << ' ' << step(2) << ' ' << other(1);""",
                     definitions="""auto make_step(int start) {
    return [total = start](auto delta) mutable -> int {
        total += delta;
        return total;
    };
}"""),
            ("Return an independent accumulator, then fork its state by copying the closure.",
             """operation       step.total    other.total
copy                10             10
step(1)             11             10
step(2)             13             10
other(1)            13             11""",
             """The init-capture reads start before make_step returns.
The parameter dies but the returned closure retains its own integer.
Each invocation adds to the same field of the selected object.
The chained stream insertions evaluate these calls from left to right in C++20."""),
            [("empty", "[] {}", "Create a captureless closure."),
             ("copy", "[x] { return x; }", "Read a snapshot."),
             ("alias", "[&x] { ++x; }", "Modify a live external variable."),
             ("init", "[x = 0] {}", "Initialize a closure member."),
             ("mutable", "[x]() mutable { ++x; }", "Change a captured copy."),
             ("generic", "[](auto x) { return x; }", "Deduce a parameter per call.")],
            ("Make other a reference to step.", "The last call shares state and prints 14.",
             "Start at zero.", "The independent counters print 1 3 1."),
            ("Allow the returned closure to change its own captured total.", "mutable -> int", "-> int"),
            [("predict", "After [n] captures 2 and n becomes 8, what does the copy read?", "2", "8", "0", "10", "The copy was initialized at creation."),
             ("bug", "Which capture is unsafe when the captured local int dies before access?", "[&n]", "[n]", "[x = n]", "[x = 2]", "A reference cannot extend the lifetime of the local."),
             ("concept", "What does an auto lambda parameter introduce?", "Templated call operator", "Virtual dispatch", "Heap allocation", "Reference capture", "The compiler invents a template parameter for the placeholder."),
             ("predict", "What does a copy of a fresh make_step(10) return on its first call with 3?", "13", "10", "3", "0", "Its own total starts at ten."),
             ("concept", "Which specifier allows updating an int captured by value?", "mutable", "explicit", "inline", "const", "Mutable removes the implicit const qualification of the call operator so total can change.")]),
        _chapter(
            10, "algorithms-ranges", "STL algorithms and lazy C++20 ranges",
            "Separate rearrangement, searching and reduction from a lazy pipeline over the same data.",
            """Classic algorithms usually consume a half-open iterator pair.
The first iterator is included and the last marks the stopping position.
An empty range has first equal to last. Never dereference its end.

Sort rearranges a random-access range in O(N log N) comparisons.
Supply a strict weak ordering. In particular, comparing an element with itself must yield false.
Equivalent elements need not keep their original order under sort.
Choose stable_sort if relative order carries meaning.

Partition moves elements satisfying a predicate ahead of those that fail.
It returns the boundary and need not preserve order within either group.
You can count matches by measuring the prefix without predicting its exact arrangement.
A partition for one predicate need not support a search for a different threshold.""",
            """input             5 2 4 1 3
partition even    4 2 | 5 1 3    one possible order
sort              1 2 3 4 5
lower_bound(3)    . . ^""",
            _program("2 3", """std::vector<int> v{5, 2, 4, 1, 3};
auto cut = std::partition(v.begin(), v.end(), [](int n) { return n % 2 == 0; });
std::cout << (cut - v.begin()) << ' ';
std::sort(v.begin(), v.end());
auto pos = std::lower_bound(v.begin(), v.end(), 3);
if (pos != v.end())
    std::cout << *pos;""", "algorithm vector"),
            ("Check search preconditions and choose an accumulator",
             """Lower_bound needs all elements comparing less than the target before the others.
Sorting with the same ordering satisfies that condition for every target.
The result is the first element that is not less, possibly end.
For an exact lookup verify equality after checking end.
There are logarithmically many comparisons but forward iterators can require linear movement.

Accumulate folds from left to right using the type of the initial value.
An integer seed can truncate fractional intermediate results on every step.
Use 0.0 for a double sum and choose a sufficiently wide type for integer totals.

A filter view skips failing elements as its iterator seeks the next match.
A transform view computes each mapped value on dereference.
Composing them over an lvalue vector borrows that vector without storing a second sequence."""),
            _program("0 1.5", """std::vector<double> v{0.75, 0.75};
std::cout << std::accumulate(v.begin(), v.end(), 0) << ' '
          << std::accumulate(v.begin(), v.end(), 0.0);""", "numeric vector"),
            "A lazy view returned over a local lvalue vector keeps a reference to destroyed storage. Deferred execution exposes the error later.",
            "Keep the source alive through traversal or collect the results into an owning vector before returning. Keep predicates free of order-dependent side effects.",
            _program("4 16 20", """std::vector<int> data{1, 2, 3, 4};
auto squares = data
    | std::views::filter([](int x) { return x % 2 == 0; })
    | std::views::transform([](int x) { return x * x; });
int total{};
for (int square : squares) {
    std::cout << square << ' ';
    total += square;
}
std::cout << total;""", "ranges vector"),
            ("Trace which input values reach the transformation during one traversal.",
             """input    filter     square    running sum
  1      reject       -           0
  2      accept       4           4
  3      reject       -           4
  4      accept      16          20""",
             """Constructing the pipeline describes the work. Iteration asks for its results.
The loop variable holds the mapped integer for both printing and addition.
A second traversal can repeat transformations because results are not memoized.
If repeated evaluation is costly, store the computed values in an owning container."""),
            [("sort", "std::sort(b, e)", "Order a random-access range."),
             ("lower_bound", "std::lower_bound(b, e, x)", "Find the first position not less than x."),
             ("partition", "std::partition(b, e, pred)", "Group matches before failures."),
             ("accumulate", "std::accumulate(b, e, seed)", "Fold into the seed type."),
             ("filter", "std::views::filter(pred)", "Select elements lazily."),
             ("transform", "std::views::transform(fn)", "Compute mapped values on access.")],
            ("Change the transform to x + 1.", "The stream reads 3 5 8.",
             "Use data containing only 1 and 3.", "The empty view leaves just the zero total."),
            ("Select even values before squaring them.", "x % 2 == 0", "x % 2 != 0"),
            [("predict", "Which value does lower_bound for 3 find in [1,4,6]?", "4", "1", "6", "end", "Four is the first value at least three."),
             ("bug", "Which comparator violates strict ordering for integers?", "a <= b", "a < b", "a > b", "b < a", "Less-or-equal accepts equal arguments."),
             ("concept", "What does partition return?", "Boundary iterator", "Sorted vector", "Number of swaps", "Sum", "The returned position separates matches from failures."),
             ("predict", "What is accumulate of two 0.75 values with seed 0?", "0", "1", "1.5", "2", "Each step converts the fractional result back to int."),
             ("predict", "Which values reach transform after filtering [1,2,3,4] for even numbers?", "2 and 4", "1 and 3", "All four", "None", "Remainder zero selects the even inputs. Their squares are four and sixteen.")]),
    ]
