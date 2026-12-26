"""Python Chapters 11 & 12: Closures, Decorators, OOP, MRO & Runnable Pipes."""
from . import build_lesson


def ch11():
    starter = r"""from itertools import accumulate


def meter(limit):
    used = 0

    def charge(amount):
        nonlocal used
        used += amount
        return limit - used

    return charge


remaining = meter(12)
for amount in [2, 4, 1]:
    print(remaining(amount))
print(list(accumulate([2, 4, 1])))
# Output: 10
# Output: 6
# Output: 5
# Output: [2, 6, 7]"""

    body_md = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine walking into a workshop (`counter()`), packing a **zip-up backpack** containing a sticky note (`total = 0`), handing that backpack to a helper (`add`), and then **demolishing the workshop** when `counter()` returns. Normally, when a Python function exits, every local variable inside it vanishes. Yet `add` still remembers `total`, reads it, and updates it on every call!

That surviving backpack is a **closure**.

Now imagine a second pattern: **gift-wrapping a function without rewriting its insides**. Suppose you built 15 AI tool functions (`search_docs`, `query_sql`, `send_alert`), and now every tool needs to register itself, clean inputs, and retry transient timeouts. Copy-pasting retry loops 15 times creates a maintenance disaster. Because Python functions are **first-class objects**, you can pass a function into another function, wrap it, and hand back the wrapped version. A **decorator** (`@tool("clean")`, `@retry(2)`) is simply Python's syntax for gift-wrapping a function at the exact moment `def` finishes.

Let's unpack every term in plain English:
- **LEGB Rule**: The 4-layer search order for bare names: **L**ocal → **E**nclosing function → **G**lobal module → **B**uilt-in (`len`, `str`, `int`).
- **Closure Cell**: A tiny heap-allocated container (`PyCellObject`) holding a free variable so an inner function shares it even after the enclosing function returns.
- **Decorator / Decorator Factory**: A decorator receives `fn` and returns a wrapper. A decorator **factory** takes config (`@retry(3)`) and *returns* a decorator.
- **Introspection**: Inspecting a live object at runtime (`callable`, `dir`, `vars`, `__name__`, `__wrapped__`).

**GenAI Connection:** `@tool` in LangChain, `@app.get("/chat")` in FastAPI, and `@retry` in Tenacity are all decorator factories powered by closures.

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Before a helper enters a room, Python scans the whole recipe to see which labels the helper writes on—if you try to update an outer counter without saying "use the outer backpack!" (`nonlocal`), Python assumes you meant a brand-new empty label and trips! When the outer room closes, any shared variable survives inside a tiny floating lunchbox (`Cell`), while `@decorator` gift-wraps the function the instant `def` finishes.
>
> - **Pre-Flight Label Scanner** → **`Compile-Time Scope Analysis & nonlocal`**: CPython marks any assigned name as local across the whole function before it runs; `nonlocal` points `+=` to the enclosing cell instead of raising `UnboundLocalError`.
> - **Floating Shared Lunchbox** → **`Heap Cell Object (__closure__ / LOAD_DEREF)`**: Free variables outlive the outer stack frame inside a heap `PyCellObject`; each factory call allocates an independent cell, while aliases (`alias = a`) share the same cell.
> - **3-Step Gift-Wrap at Import Time** → **`Decorator Factory Rebinding & __wrapped__`**: `@tool("clean")` evaluates `dec = tool("clean")`, builds `raw_fn`, and rebinds `normalize = dec(raw_fn)` while `@wraps` preserves `__wrapped__`.

Before a function ever runs, CPython scans every assignment (`=`, `+=`, `for`, `def`, `import`) inside its body at **compile time**:
1. Any name assigned anywhere inside a function becomes **local** for the entire body — unless declared `nonlocal` (enclosing cell) or `global` (module dict). Without `nonlocal total`, `total += step` crashes with `UnboundLocalError` because CPython marked `total` local and tried to read an empty slot!
2. When an inner function references an outer local variable, CPython puts that variable inside a heap **cell object**. Both frames point to that cell, so when the outer stack frame disappears, the cell stays alive in `inner.__closure__`.

```text
AFTER a = counter(); b = counter(); alias = a:

  a ─────┐
         ▼
  alias ─► [ fn add #1 ] ──► __closure__ = (Cell_1,) ──► [ Cell: total -> int 0 ]
  b ─────► [ fn add #2 ] ──► __closure__ = (Cell_2,) ──► [ Cell: total -> int 0 ]

AFTER a(2), alias(3), b(1):
  Cell_1.cell_contents -> 5  (shared by a and alias!)
  Cell_2.cell_contents -> 1  (isolated!)
```

At import time, `@tool("clean")` above `def normalize(text):` executes in three steps:
```text
1. dec = tool("clean")           # captures name="clean" in a cell
2. raw_fn = <function normalize> # builds original function object
3. normalize = dec(raw_fn)       # wraps, registers, sets __wrapped__ -> raw_fn
```

| Step | Line | Memory / State | Why |
| --- | --- | --- | --- |
| 1 | `a = counter()` | Allocates `Cell_1(0)`, returns `add_1` holding `Cell_1`. | Heap cell outlives `counter`'s stack frame. |
| 2 | `b = counter()` | Allocates fresh `Cell_2(0)`, returns `add_2`. | Each factory call gets independent cells. |
| 3 | `alias = a` | `alias` points to `add_1` (NO new cell). | Assignment copies references, not closures. |
| 4 | `a(2)` | `LOAD_DEREF(Cell_1)`→`0`, stores `2` in `Cell_1`. | `nonlocal` rebinds enclosing cell in place. |
| 5 | `alias(3)` | `LOAD_DEREF(Cell_1)`→`2`, stores `5` in `Cell_1`. | `alias` shares `Cell_1` with `a`. |
| 6 | `b(1)` | `LOAD_DEREF(Cell_2)`→`0`, stores `1` in `Cell_2`. | `b`'s cell is completely untouched. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): LEGB & Inspecting Live Closure Cells

```python
label = "n="  # Global scope


def counter():
    total = 0  # Enclosing cell

    def add(step):  # Local scope
        nonlocal total
        total += step
        return label + str(total)  # Global + Built-in

    return add


a, b = counter(), counter()
alias = a
print(a(2), alias(3), b(1))
print("freevars:", a.__code__.co_freevars, "| cells:", a.__closure__[0].cell_contents, b.__closure__[0].cell_contents)
print("same cell?", a.__closure__[0] is alias.__closure__[0], a.__closure__[0] is b.__closure__[0])
# Output: n=2 n=5 n=1
# Output: freevars: ('total',) | cells: 5 1
# Output: same cell? True False
```

**Try This Experiment:** Delete `nonlocal total` and locate the exact read inside `+=` that raises `UnboundLocalError`.

#### Walkthrough 2 (Subtle Twist): Decorator Factory + `@wraps` Metadata Preservation

```python
from functools import wraps

registry = {}


def tool(name):
    def decorate(fn):
        if name in registry:
            raise ValueError(f"duplicate tool: {name}")

        @wraps(fn)
        def checked(*args, **kwargs):
            return fn(*args, **kwargs).strip()

        registry[name] = checked
        return checked

    return decorate


@tool("clean")
def normalize(text):
    '''Lowercase and clean a prompt string.'''
    return text.lower()


print(normalize.__name__, "|", normalize.__wrapped__(" HI "))
print("via registry:", registry["clean"](text=" OK "))
# Output: normalize |  hi 
# Output: via registry: ok
```

**Try This Experiment:** Comment out `@wraps(fn)` and print `normalize.__name__` — without it, every decorated tool gets renamed to `"checked"`.

#### Walkthrough 3 (Production): Stacked Bounded Retry Decorator
Stacked decorators apply **bottom-up** at definition time, so the top decorator runs **first** on call. Catch only transient errors and use a bare `raise` to preserve the original traceback.

```python
from functools import wraps


def retry(limit):
    if limit < 1:
        raise ValueError("limit must be >= 1")

    def decorate(fn):
        @wraps(fn)
        def run(*args, **kwargs):
            for attempt in range(1, limit + 1):
                try:
                    return fn(*args, **kwargs)
                except TimeoutError:
                    if attempt == limit:
                        raise

        return run

    return decorate


ready = iter([False, True])


@retry(2)
def fetch():
    if not next(ready):
        raise TimeoutError("hiccup")
    return "ready"


print(fetch())
# Output: ready
```

**Try This Experiment:** Change `@retry(2)` to `@retry(1)` and verify the original `TimeoutError` escapes immediately.

#### Walkthrough 4 (Introspection & Safe Dispatch): `partial`, `islice`, and Allowlisted Lookup

```python
from functools import partial
from itertools import count, islice

double = partial(int.__mul__, 2)
double.unit = "tokens"
print(callable(double), "unit" in dir(double), vars(double)["unit"])
values = list(map(double, islice(count(1), 3)))
print(values)

# Safe allowlisted operation lookup (never pass untrusted user input to eval!)
OPS = {"add": lambda x, y: x + y, "mul": lambda x, y: x * y}
print("safe op:", OPS["mul"](values[-1], 3))

# compile + eval ONLY on fixed trusted source expressions
expr = compile("n + 1", "<trusted>", "eval")
print("trusted eval:", eval(expr, {"n": values[-1]}))
# Output: True True tokens
# Output: [2, 4, 6]
# Output: safe op: 18
# Output: trusted eval: 7
```

**Try This Experiment:** Replace `count(1)` with `count(1, 2)` and predict `values` and `trusted eval` before running.

---

### 4. Side-by-Side Comparisons & Famous Traps

| Mechanism | Target Scope | When Evaluated | Best For |
| --- | --- | --- | --- |
| `x = 1` | Current **Local** frame | Every call | Ephemeral local state |
| `nonlocal x` | Nearest **Enclosing** cell | Compile-time binding | Private closure state (counters, meters) |
| `global x` | Module **Global** dict | Compile-time binding | Rare module constants/singletons |
| `functools.partial` | Freezes leading args | At `partial()` creation | Safe callbacks without loop-capture bugs |
| `@factory(arg)` | Rebinds function name | At `def` execution | Configurable retry, auth, registration |

> **Famous Trap + Official Fix**
> **Late-Binding Loop Closures:** `jobs = [lambda: i for i in range(3)]` prints `2` for EVERY callback!
> **Why under the hood:** The loop variable `i` lives in **one shared closure cell**. Lambdas look up `i` when *called*, after the loop already ended at `2`.
> **Official Fix:** Capture each iteration's value eagerly via a default argument (`[lambda i=i: i for i in range(3)]`) or `functools.partial`.

**Quick Reference (Fluent Python 2e & Effective Python 3e)**

| Signature | Behavior |
| --- | --- |
| `callable(obj)` | Return `True` if `obj` supports call syntax `()`. |
| `dir(obj)` | List reachable attribute names for interactive inspection. |
| `vars(obj)` | Access an object's `__dict__` (or `locals()` with no args). |
| `functools.wraps(fn)` | Copy `__name__`/`__doc__` and set `__wrapped__ = fn` on wrappers. |
| `functools.partial(fn, *args)` | Freeze selected arguments into a reusable callable. |
| `itertools.islice(stream, stop)` | Pull a bounded prefix lazily from any iterator. |
| `compile(src, filename, mode)` | Compile trusted source into a reusable code object. |
| `eval(code, globals)` | Evaluate a trusted expression; never use on untrusted user strings. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** At an arcade machine with a 2-token punch card (`calls`), always punch the card *before* starting the game—otherwise a player whose game crashes could replay forever for free! Give every game its own separate punch card and reject blank or duplicate names before opening the arcade.
>
> - **Simple Rule** → **Engineering Invariant**: Maintain `0 <= calls <= max_calls` inside a dedicated closure cell per tool, validate unique non-empty names and `max_calls >= 1` at decoration time, and charge `calls += 1` *before* calling `fn`.
> - **What Breaks First** → **Real Failure Mode**: Charging after `fn()` lets a crashing tool bypass its budget endlessly, and omitting `@wraps(fn)` erases `__name__` and `__wrapped__` for introspection.

**Problem:** Design `@guarded_tool(registry, name, max_calls)` to register an agent tool, enforce an isolated call quota inside a closure cell, and preserve metadata.

- **Contract:** Inputs: `registry: dict`, non-empty unique `name: str`, `max_calls >= 1`. Output: registered wrapped callable. Invariant: `0 <= calls <= max_calls`; quota is charged before invocation so crashing tools cannot loop forever.
- **Edge-Case Interrogation:** Invalid `max_calls <= 0` or empty `name` → fail fast at decoration time. Duplicate `name` → raise `ValueError`. Two tools → separate closure cells. Inspection/unwrapping → guaranteed by `@wraps(fn)`.
- **Plain-English Plan + Hand-Trace:** Validate config in factory → check uniqueness in `decorate` → keep `calls = 0` in closure cell → check quota, increment via `nonlocal`, forward `*args, **kwargs`.

| Step | Action | State Before → After | Invariant |
| --- | --- | --- | --- |
| 1 | `@guarded_tool(reg, "ping", 2)` | `reg={"ping": wrapper}`, `Cell(calls=0)` | `0 <= 0 <= 2` ✓ |
| 2 | `ping("a")`, `ping("b")` | `calls: 0 → 1 → 2` | `0 <= 2 <= 2` ✓ |
| 3 | `ping("c")` | Raises `RuntimeError`, `calls` stays `2` | Quota never exceeded ✓ |

```python
from functools import wraps


def guarded_tool(registry, name, max_calls):
    if not name or not isinstance(name, str):
        raise ValueError("non-empty tool name required")
    if max_calls < 1:
        raise ValueError("max_calls must be >= 1")

    def decorate(fn):
        if name in registry:
            raise ValueError(f"duplicate tool: {name!r}")
        calls = 0  # Dedicated closure cell per registered tool.

        @wraps(fn)
        def wrapper(*args, **kwargs):
            nonlocal calls
            if calls >= max_calls:
                raise RuntimeError(f"tool {name!r} exceeded budget ({max_calls})")
            calls += 1  # Charge attempt up front so failures cannot bypass limit.
            return fn(*args, **kwargs)

        registry[name] = wrapper
        return wrapper

    return decorate


tools = {}


@guarded_tool(tools, "ping", max_calls=2)
def ping(msg):
    return f"PONG:{msg}"


print(ping.__name__, tools["ping"]("a"), ping("b"))
try:
    ping("c")
except RuntimeError as err:
    print("blocked:", err)
# Output: ping PONG:a PONG:b
# Output: blocked: tool 'ping' exceeded budget (2)
```

- **Scientific Debugging Habit:** Check `fn.__name__` & `hasattr(fn, "__wrapped__")` to confirm stacking order; inspect `fn.__code__.co_freevars` and `[c.cell_contents for c in (fn.__closure__ or ())]`; call `fn.__wrapped__` directly to isolate wrapper vs core bugs.

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Closure-Based Token Budget Meter & Decorated Tool Harness** in your split editor.

**Starter Blueprint**

```python
__STARTER_CODE__
```

- **Level 1 · Core Implementation:** Reject `amount <= 0` with `ValueError` and raise `RuntimeError("budget exhausted")` when `used + amount > limit` without modifying `used`.
- **Level 2 · Edge-Case Armor:** Return `(charge, snapshot)` sharing one closure cell so `snapshot()` reports `{"used": used, "remaining": limit - used}` without spending budget.
- **Level 3 · Senior Engineer Upgrade:** Stack `@tool(name)` above `@retry(2)` with your `meter`, verifying `__name__` survives and failed retries stay bounded.

**Repair exercise**

__DRILL_PROMPT__

```python
__DRILL_BROKEN__
```

Expected stdout

```text
__DRILL_EXPECTED__
```
"""

    return build_lesson(
        id="py-11-closures-decorators",
        module=11,
        phase=2,
        day=2,
        title="Closures, decorator factories and introspection",
        summary="Build independent closure cells, craft metadata-preserving decorator factories, stack bounded retries, and inspect callables safely.",
        body_md=body_md,
        builtins=[
            ("callable(obj)", "Return True if obj supports call syntax (), without checking parameter arity."),
            ("dir(obj)", "Suggest reachable attribute names on an object for introspection."),
            ("vars(obj)", "Return an object's __dict__ namespace (or locals() with no arguments)."),
            ("functools.wraps(fn)", "Copy function metadata (__name__, __doc__) and bind __wrapped__ on a wrapper."),
            ("functools.partial(fn, *args)", "Freeze leading positional or keyword arguments into a new callable."),
            ("itertools.islice(stream, stop)", "Lazily slice a bounded prefix from any iterator."),
            ("compile(source, filename, mode)", "Compile trusted Python source into a reusable code object."),
            ("eval(code, globals)", "Evaluate a trusted expression object; never pass untrusted user input."),
        ],
        starter=starter,
        drill=(
            "Freeze the loop index in each callback.",
            "jobs = [lambda: i for i in range(3)]\nprint(jobs[0]())",
            "0",
        ),
        questions=[
            ("predict", "What prints?", ["0", "1", "2", "None"], 2,
             "All three lambdas share the same loop cell, whose final value is 2.",
             "fs = [lambda: i for i in range(3)]\nprint(fs[0]())"),
            ("bug", "Which declaration lets += update an enclosing function counter?",
             ["global", "nonlocal", "import", "static"], 1,
             "`nonlocal` targets an existing variable cell in an enclosing function scope."),
            ("concept", "Which attribute installed by functools.wraps points to the original function?",
             ["__wrapped__", "__name__", "__dict__", "__code__"], 0,
             "`@wraps(fn)` sets `wrapper.__wrapped__ = fn` for clean unwrapping and introspection."),
            ("concept", "How should a program let an untrusted user pick from supported operations?",
             ["eval", "exec", "compile then eval", "allowlisted lookup"], 3,
             "An explicit allowlist dictionary restricts execution strictly to approved functions."),
            ("predict", "What prints?", ["4", "6", "8", "10"], 1,
             "`islice(count(0, 2), 3)` yields 0, 2, and 4, whose sum is 6.",
             "from itertools import count, islice\nprint(sum(islice(count(0, 2), 3)))"),
        ],
    )


def ch12():
    starter = r"""from dataclasses import dataclass


@dataclass(slots=True)
class Prefix:
    tag: str

    def __call__(self, text):
        return f"{self.tag} {text.strip()}"


label = Prefix("Q")
print(label(" why? "))
# Output: Q why?"""

    body_md = r"""### 1. The Big Picture & Mental Model (From Zero)

Think of a Python **class** as an architectural blueprint posted on a bulletin board, and each **instance** (`Limit(4)`) as a house built from it with its own personal notebook (`__dict__` or fixed `__slots__`).

Every syntax hook in Python maps directly to a **dunder ("double-underscore") method**:
- `obj(x)` calls `type(obj).__call__(obj, x)` — making any object callable!
- `a | b` calls `type(a).__or__(a, b)` — **literally how LangChain's `prompt | llm | parser` pipe syntax works!**
- `repr(obj)` calls `type(obj).__repr__(obj)` — unambiguous developer picture (never put secrets in it!).

Let's unpack every OOP term in plain English:
- **Instance Method (`self`)**: Receives the individual instance automatically.
- **Class Method (`@classmethod`, `cls`)**: Receives the actual class (or subclass!), ideal for alternate constructors (`Limit.parse("4")`).
- **Static Method (`@staticmethod`)**: Receives neither `self` nor `cls` — a stateless helper grouped in the class namespace.
- **Property (`@property`)**: Runs getter/setter validation behind normal `obj.value` syntax.
- **MRO & `super()`**: The Method Resolution Order (`cls.__mro__`) is the linear list Python walks during lookup. **`super()` does NOT mean "my parent"** — it means *"the next class after the defining class in `type(self).__mro__`"* (which can be a sibling!).
- **ABC & `@dataclass(slots=True)`**: `ABC` enforces method contracts before instantiation; `dataclass(slots=True)` auto-generates `__init__`/`__repr__`/`__eq__` with compact fixed slots.

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Imagine a relay race (`Both.__mro__`) where every runner hands the baton to whoever is **next on the official roster** (`super()`), even if that's a sibling in the next lane (`Right`), so the finish line (`Base`) is crossed once—never twice! And when two Lego blocks try to snap together with `|`, the left block tries first (`__or__`), and if it politely says "not my shape!" (`NotImplemented`), Python asks the right block to try (`__ror__`).
>
> - **Official Relay Roster** → **`C3 MRO & Cooperative super()`**: `super()` advances to the next class in `type(self).__mro__` (so `Left.run` dispatches to sibling `Right.run`), ensuring `Base.run` runs exactly once in a diamond hierarchy.
> - **Polite "Not My Shape" Pass** → **`__or__ / NotImplemented / __ror__ Protocol`**: Returning the singleton `NotImplemented` (instead of raising) lets Python fall back to `type(right).__ror__(right, left)` before raising `TypeError`.
> - **Snapping Bricks Before Pressing Play** → **`Lazy Pipe Composition & __call__`**: `clean | str.upper` constructs a composed `Stage` without processing text yet; calling `pipe(" go ")` triggers `Stage.__call__`.

#### A. Cooperative `super()` Along the C3 MRO
In a diamond hierarchy (`Both(Left, Right)` inheriting from `Base`), CPython computes C3 linearization:

```text
         Base
        /    \
     Left    Right     Both.__mro__ = [Both -> Left -> Right -> Base -> object]
        \    /
         Both

Both().run() execution:
  Left.run(self)  ──► super().run() ──► RIGHT.run(self)  (sibling in Both.__mro__!)
  Right.run(self) ──► super().run() ──► Base.run(self)   (terminal: returns "end")
  Unwind back up  ──► "R end" ──► "L R end"              (Base runs ONCE!)
```

#### B. Binary Operator Protocol (`a | b`)

```text
Evaluate:  left | right
  1. Call type(left).__or__(left, right)
       ├── Returns value          ──► DONE
       └── Returns NotImplemented ──► Step 2
  2. Call type(right).__ror__(right, left)
       ├── Returns value          ──► DONE
       └── Returns NotImplemented ──► raise TypeError
```

Returning the singleton `NotImplemented` (not raising `NotImplementedError`) gives the right-hand operand a chance to handle the pipe!

| Step | Line | Memory / State | Why |
| --- | --- | --- | --- |
| 1 | `clean = Stage(str.strip)` | `Stage #1` with `fn = str.strip`. | Stores stage callable. |
| 2 | `pipe = clean \| str.upper` | Calls `Stage.__or__(clean, str.upper)`. | Builds `Stage #2` lazily; no text processed yet. |
| 3 | `pipe(" go ")` | Calls `Stage.__call__(pipe, " go ")`. | Triggers composed lambda. |
| 4 | `clean(" go ")` | `str.strip(" go ")` → `"go"`. | First stage executes. |
| 5 | `str.upper("go")` | Returns `"GO"`. | Second stage transforms output. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Receivers & Subclass-Safe `@classmethod` + `@property`

```python
class Limit:
    def __init__(self, value):
        self.value = value  # Routes through @value.setter even on construction!

    @staticmethod
    def clean(text):
        return text.strip()

    @classmethod
    def parse(cls, text):
        return cls(int(cls.clean(text)))

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, n):
        if n <= 0:
            raise ValueError("positive only")
        self._value = n


class StrictLimit(Limit):
    pass


item = StrictLimit.parse(" 4 ")
print(type(item).__name__, item.value)
# Output: StrictLimit 4
```

**Try This Experiment:** Replace `cls(...)` with `Limit(...)` inside `parse` and watch `StrictLimit.parse(" 4 ")` accidentally return a plain `Limit`!

#### Walkthrough 2 (Subtle Twist): Diamond Inheritance & C3 MRO

```python
class Base:
    def run(self):
        return "end"


class Left(Base):
    def run(self):
        return "L " + super().run()


class Right(Base):
    def run(self):
        return "R " + super().run()


class Both(Left, Right):
    pass


print([c.__name__ for c in Both.__mro__])
print(Both().run())
# Output: ['Both', 'Left', 'Right', 'Base', 'object']
# Output: L R end
```

**Try This Experiment:** Swap `Both(Left, Right)` to `Both(Right, Left)` and predict both printed lines before running.

#### Walkthrough 3 (Production): Composable Runnable Pipe (`__call__`, `__or__`, `__ror__`)

```python
class Stage:
    def __init__(self, fn, name=None):
        self.fn = fn
        self.name = name or getattr(fn, "__name__", type(fn).__name__)

    def __repr__(self):
        return f"Stage({self.name})"

    def __call__(self, value):
        return self.fn(value)

    def __or__(self, other):
        if not callable(other):
            return NotImplemented
        other_name = getattr(other, "name", getattr(other, "__name__", "fn"))
        return Stage(lambda x: other(self(x)), name=f"{self.name}|{other_name}")

    def __ror__(self, other):
        if not callable(other):
            return NotImplemented
        other_name = getattr(other, "__name__", "fn")
        return Stage(lambda x: self(other(x)), name=f"{other_name}|{self.name}")


pipe = Stage(str.strip) | str.upper | len
rev = str.strip | Stage(str.upper)
print(repr(pipe), "->", pipe(" go "))
print(repr(rev), "->", rev(" hi "))
# Output: Stage(strip|upper|len) -> 2
# Output: Stage(strip|upper) -> HI
```

Real-world LangChain comparison:
```text
# langchain_core Runnable uses this exact __or__ / __ror__ protocol:
#   chain = prompt_template | chat_model | StrOutputParser()
#   answer = chain.invoke({"topic": "MRO"})
```

**Try This Experiment:** Test `Stage(str.strip) | 123` inside `try / except TypeError` — returning `NotImplemented` yields a clean `TypeError`.

#### Walkthrough 4 (Contracts & Slots): `ABC`, `Enum`, `@dataclass(slots=True)`, Attribute Helpers

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class Mode(Enum):
    FAST = "fast"
    ACCURATE = "accurate"


class Job(ABC):
    __slots__ = ()

    @abstractmethod
    def run(self):
        ...


@dataclass(slots=True)
class Task(Job):
    mode: Mode

    def run(self):
        return self.mode.value


task = Task(Mode.FAST)
print("has __dict__?", hasattr(task, "__dict__"), "| run:", getattr(task, "run")())
delattr(task, "mode")
print("after delattr:", hasattr(task, "mode"))
setattr(task, "mode", Mode.ACCURATE)
print("after setattr:", task.run())
# Output: has __dict__? False | run: fast
# Output: after delattr: False
# Output: after setattr: accurate
```

**Try This Experiment:** Remove `def run(self)` from `Task` and observe `TypeError` when attempting `Task(Mode.FAST)`.

---

### 4. Side-by-Side Comparisons & Famous Traps

| Feature | Implicit First Arg | Best Use Case | Polymorphism Note |
| --- | --- | --- | --- |
| Instance method | `self` | Behavior using per-object state | Dispatches via MRO |
| `@classmethod` | `cls` | Alternate constructors (`parse`, `from_json`) | Constructs subclass via `cls(...)` |
| `@staticmethod` | None | Pure helper grouped inside class | No implicit binding |
| `@property` | `self` | Validated/computed attribute syntax | Setter protects invariants in `__init__` |
| `@dataclass(slots=True)` | Auto-generated | Compact records with fixed attributes | Put `__slots__ = ()` on bases too |

> **Famous Trap + Official Fix**
> **Calling `Base.run(self)` Directly in Diamond Inheritance:** Hardcoding `Base.run(self)` inside `Left.run` completely **skips `Right.run`** (or runs `Base` twice!).
> **Official Fix:** Use cooperative `super().run()` across all participating classes and provide one terminal implementation on `Base`.

**Quick Reference (Fluent Python 2e & Effective Python 3e)**

| Signature | Behavior |
| --- | --- |
| `property(fget, fset)` | Guard attribute reads/writes behind plain dot syntax. |
| `classmethod(fn)` | Bind the actual class (`cls`) for subclass-safe factories. |
| `staticmethod(fn)` | Disable receiver binding for namespace-grouped helpers. |
| `super()` | Continue method dispatch along `type(self).__mro__`. |
| `getattr(obj, name, default)` | Read attribute by name with optional fallback value. |
| `hasattr(obj, name)` | Return `True` if attribute lookup avoids `AttributeError`. |
| `setattr(obj, name, val)` / `delattr` | Dynamically assign or delete attributes/slots safely. |
| `dataclass(slots=True)` | Generate `__init__`/`__repr__`/`__eq__` plus compact slot storage. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Build every pipeline block so plain tools can snap onto either its left or right side, and stick a privacy cover over any secret password whenever a block prints its own name tag (`__repr__`) so logs never spill credentials!
>
> - **Simple Rule** → **Engineering Invariant**: Return `NotImplemented` for non-callable operands so `__or__` and `__ror__` compose symmetrically, reject empty `api_key`, and guarantee `repr(step)` never exposes `_api_key`.
> - **What Breaks First** → **Real Failure Mode**: Raising `TypeError` directly in `__or__` breaks reflected `__ror__` fallback, and an unmasked `__repr__` leaks production API keys into logs and tracebacks.

**Problem:** Build an `ABC`-backed `Step` pipeline supporting `|` in both directions while redacting secrets (`api_key`) inside `__repr__` so credentials never leak into logs or tracebacks.

- **Contract:** Inputs: callables or `Step` objects; string at call time. Output: composed `Step`. Invariant: `repr(step)` never contains raw `_api_key`; non-callable operands return `NotImplemented`.
- **Edge-Case Interrogation:** Empty `api_key` → reject with `ValueError`. `plain_fn | step` vs `step | plain_fn` → support both via `__ror__` and `__or__`. Logging a composed chain → `ChainStep.__repr__` delegates to `repr(left)` / `repr(right)`, keeping secrets masked everywhere.
- **Plain-English Plan + Hand-Trace:** `Step(ABC)` defines abstract `__call__` + concrete `__or__`/`__ror__`; `ChainStep` runs `right(left(v))`; `SignedStep` masks `_api_key` in `__repr__`.

| Step | Action | State / Result | Invariant |
| --- | --- | --- | --- |
| 1 | `s = SignedStep("sk-secret-99")` | `_api_key` stored privately | `repr(s)` prints `'***'` ✓ |
| 2 | `p = str.strip \| s \| str.upper` | `ChainStep(ChainStep(strip, s), upper)` | Both `__ror__` & `__or__` work ✓ |
| 3 | `p(" hello ")` | `"hello"` → `"[auth:12] hello"` → `"[AUTH:12] HELLO"` | Composed left-to-right ✓ |

```python
from abc import ABC, abstractmethod


class Step(ABC):
    @abstractmethod
    def __call__(self, value):
        ...

    def __or__(self, other):
        if not callable(other):
            return NotImplemented  # Polite fallback so Python checks other.__ror__.
        return ChainStep(self, other)

    def __ror__(self, other):
        if not callable(other):
            return NotImplemented
        return ChainStep(other, self)


class ChainStep(Step):
    def __init__(self, left, right):
        self.left, self.right = left, right

    def __repr__(self):
        return f"({self.left!r} | {self.right!r})"

    def __call__(self, value):
        return self.right(self.left(value))


class SignedStep(Step):
    def __init__(self, api_key):
        if not api_key:
            raise ValueError("api_key required")
        self._api_key = api_key

    def __repr__(self):
        return "SignedStep(api_key='***')"  # Never leak credentials into logs!

    def __call__(self, text):
        return f"[auth:{len(self._api_key)}] {text}"


signer = SignedStep("sk-secret-99")
pipeline = str.strip | signer | str.upper
print("safe repr:", repr(signer))
print("result:", pipeline(" hello "))
# Output: safe repr: SignedStep(api_key='***')
# Output: result: [AUTH:12] HELLO
```

- **Scientific Debugging Habit:** Print `[c.__name__ for c in type(obj).__mro__]` before tracing inheritance; call `type(a).__or__(a, b)` directly to verify `NotImplemented`; inspect `getattr(obj, "__dict__", "<slotted>")` to locate stored state.

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Slotted, Pipe-Composable Prompt Formatter** in your split editor.

**Starter Blueprint**

```python
__STARTER_CODE__
```

- **Level 1 · Core Implementation:** Add `__or__` and `__ror__` to `Prefix` so `Prefix("Q:") | str.upper` and `str.strip | Prefix("Q:")` both produce callable pipelines.
- **Level 2 · Edge-Case Armor:** Add `@classmethod def from_env(cls, mapping, key="TAG")` that strips whitespace, rejects empty tags, and returns `cls(...)` so subclasses work cleanly.
- **Level 3 · Senior Engineer Upgrade:** Extract `TextStage(ABC)` with `__slots__ = ()` and add a `.batch(items)` method that runs any composed pipe across a sequence of prompts.

**Repair exercise**

__DRILL_PROMPT__

```python
__DRILL_BROKEN__
```

Expected stdout

```text
__DRILL_EXPECTED__
```
"""

    return build_lesson(
        id="py-12-oop-dunders",
        module=12,
        phase=2,
        day=2,
        title="Objects, cooperative inheritance and runnable pipes",
        summary="Master receivers, C3 MRO with cooperative super(), dunder operator pipes (__or__/__call__), ABC contracts, and slotted dataclasses.",
        body_md=body_md,
        builtins=[
            ("property(fget, fset)", "Expose validated or computed behavior behind standard attribute access."),
            ("classmethod(fn)", "Receive the actual class (cls) as the first argument for subclass-safe constructors."),
            ("staticmethod(fn)", "Group a stateless helper function inside a class with no implicit receiver."),
            ("super()", "Dispatch to the next class after the defining class along type(self).__mro__."),
            ("getattr(obj, name, default)", "Fetch an attribute dynamically with an optional fallback value."),
            ("hasattr(obj, name)", "Test whether attribute access succeeds without raising AttributeError."),
            ("setattr(obj, name, value)", "Assign an attribute dynamically while respecting properties and slots."),
            ("dataclass(slots=True)", "Generate boilerplate dunders and compact fixed-slot instance storage."),
        ],
        starter=starter,
        drill=(
            "Bind the class automatically when building the object.",
            "class Box:\n    def make(cls):\n        return cls()\nprint(type(Box.make()).__name__)",
            "Box",
        ),
        questions=[
            ("concept", "Which receiver does a @staticmethod get automatically?",
             ["instance", "class", "both", "neither"], 3,
             "`@staticmethod` disables descriptor binding so neither self nor cls is passed."),
            ("predict", "What prints?", ["False", "True", "1", "None"], 1,
             "Implementing `__call__` makes instances of `A` callable.",
             "class A:\n    def __call__(self): return 1\nprint(callable(A()))"),
            ("bug", "What preserves sibling method dispatch in diamond inheritance?",
             ["super()", "object()", "vars()", "type(None)"], 0,
             "`super()` advances along the receiver's actual C3 MRO, visiting sibling classes."),
            ("concept", "Which dunder method handles the left side of a pipe (`a | b`)?",
             ["__add__", "__and__", "__or__", "__repr__"], 2,
             "The vertical bar `|` dispatches to `__or__` (and reflected `__ror__` on NotImplemented)."),
            ("predict", "What prints?", ["None", "7", "False", "x"], 1,
             "`getattr` returns its third argument when the attribute does not exist.",
             "print(getattr(object(), 'x', 7))"),
        ],
    )
