"""Deep Python Chapters 3 and 4: Control Flow, Pattern Matching, Functions & Formatted I/O."""
from . import build_chapter


CH03_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Until now, our code walked straight down the page like a train on one track. Real software must **branch**, **loop**, and **sort incoming messages by shape** using **control flow**.

Picture four everyday machines — each maps directly to one Python tool:

1. **Railway Switch (`if` / `elif` / `else`):** Takes **at most ONE track** — the *first* truthy condition — then skips every remaining `elif` and `else`.
2. **Conveyor Belt (`for`):** Pulls **one item at a time** from any collection (`list`, `range`, `str`) until nothing remains.
3. **Thermostat (`while`):** Repeats **while a condition stays truthy**, checking *before* every pass.
4. **Mailroom Shape Sorter (`match` / `case`, Python 3.10+):** Holds up a **pattern stencil** (dict keys, list prefix, tuple shape) to validate structure AND unpack pieces in one step!

Two small keywords often surprise beginners:
- **`pass`** means *"do nothing"* — a legal placeholder wherever Python requires an indented block.
- **`for ... else`** (and `while ... else`) should be read as **`no-break`**: it runs **ONLY if the loop finished normally without hitting `break`**, cleanly signaling *"search failed."*

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A `for` loop doesn't count on its fingers—it taps a candy dispenser one click at a time until the dispenser rings "all empty!" If you shout "stop!" early (`break`), you walk straight past the "nothing found" sign (`else`), while a mailroom stencil (`match`/`case`) checks a package's shape, unpacks its pieces, and only then tests any extra rule on the sticky note (`if` guard).
>
> - **One-Click Dispenser & Empty Bell** → **`Iterator Protocol (iter / next / StopIteration)`**: Python calls `iter()` once and pulls items via `next()` until internal `StopIteration` ends the loop normally.
> - **The "Nothing Found" Sign Past the Exit** → **`for ... else (No-Break Clause)`**: The `else:` block runs if and only if the loop finishes without hitting `break` (including on an empty sequence).
> - **Shape Stencil Then Extra Rule Check** → **`Structural Pattern Matching (match / case + if Guard)`**: Python evaluates the subject once, verifies pattern shape and binds capture names first, and runs the `if` guard afterward.

#### 2.1 How `for` Loops Work Under the Hood (No Hidden Index!)

Unlike C's `for (int i = 0; i < n; i++)`, Python's `for` loop never invents a numeric index. It speaks the **Iterator Protocol**:

```text
BEFORE LOOP:  words = ["a", "ok", "b"]
  1. Python secretly calls:  it = iter(words)    (creates a cursor at index 0)

PASS 1:  word = next(it)  ──► "a"   | len("a") == 2? False
PASS 2:  word = next(it)  ──► "ok"  | len("ok") == 2? True -> prints "ok" -> BREAK!
                                                                 │
  ┌──────────────────────────────────────────────────────────────┘
  ▼  (BREAK jumps COMPLETELY PAST the `else:` block!)
AFTER LOOP (continues right after `else:`)

WHAT IF NO ITEM MATCHED (or words = [])?
  next(it) raises internal StopIteration ──► loop ends NORMALLY
                                                 │
                                                 ▼
                                          ENTERS `else:` block ("missing")!
```

Two important runtime facts to know:
- **Loop variable stays bound:** After a non-empty `for word in words:`, the sticky note `word` still points to the last visited item! (If `words` was empty, `word` is never bound.)
- **How `match` / `case` executes:** Python evaluates the subject expression **once**, then tries each `case` pattern top-to-bottom. For each case: (1) check structural shape & literal values → (2) bind capture names → (3) if there is an `if` guard, test the guard *after* binding. If the guard fails, Python moves on to the next `case`!

#### Line-by-Line Hand-Trace Table

Trace a `while` loop with `continue` where `budget = 3`:
```text
budget = 3
while budget > 0:
    budget -= 1
    if budget == 1:
        continue
    print(budget)
```

| Step | Line | `budget` | Action / Output | Why |
| --- | --- | --- | --- | --- |
| 1 | `while budget > 0:` | `3` | Enters pass 1 (`3 > 0` is `True`) | `while` checks condition BEFORE each pass |
| 2 | `budget -= 1` | `2` | Rebinds `budget` to `2` | Decrementing BEFORE `continue` avoids infinite loops! |
| 3 | `if budget == 1:` → `print(budget)` | `2` | Prints `2` | `2 == 1` is `False`, so body finishes |
| 4 | `while budget > 0:` → `budget -= 1` | `1` | Enters pass 2, decrements to `1` | `2 > 0` is `True` |
| 5 | `if budget == 1: continue` | `1` | Jumps straight back to `while` header! | `continue` skips `print(1)` for this pass only |
| 6 | `while budget > 0:` → `budget -= 1` → `print` | `0` | Prints `0` | `1 > 0` is `True`, decrements to `0`, prints `0` |
| 7 | `while budget > 0:` | `0` | Loop exits (`0 > 0` is `False`) | Condition failed before pass 4 |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Narrow-to-Broad `if/elif/else` & Lazy Conditional Expression
Always place **narrower, more specific** tests before broader ones. Notice also that a conditional expression `a if cond else b` is **lazy** — it evaluates *only* the winning branch, so `1 / 0 if False else 3` never crashes!

```python
for n in [-2, 0, 5]:
    if n < 0:
        label = "invalid"
    elif n == 0:
        label = "empty"
    else:
        label = "ready"
    print(f"n={n:>2} -> {label}")

items = []
first = items[0] if items else "missing"
safe_value = 1 / 0 if False else 3
print("first:", first, "| safe_value:", safe_value)
# Output: n=-2 -> invalid
# Output: n= 0 -> empty
# Output: n= 5 -> ready
# Output: first: missing | safe_value: 3
```

**Try This Experiment:** Replace `elif n == 0:` with a separate `if n == 0:` and trace `n = -2`. Which `if` now owns the `else:`? (You'll see `-2` print BOTH `"invalid"` and `"ready"` — classic bug!)

#### Walkthrough 2 (Subtle Twist): `for` over `range` vs `while` with `continue`
Remember: `range(5)` produces `0, 1, 2, 3, 4` (stops **before** `5`). And inside a `while` loop, ALWAYS update your loop counter *before* any `continue`, or the loop repeats forever!

```python
total = 0
for n in range(5):
    if n % 2:  # odd numbers have remainder 1 (truthy)
        continue
    total += n
print("even sum:", total)

budget = 3
seen = []
while budget > 0:
    budget -= 1
    if budget == 1:
        continue
    seen.append(budget)
print("while seen:", seen)
# Output: even sum: 6
# Output: while seen: [2, 0]
```

**Try This Experiment:** Set `budget = 0` before the `while` loop. How many times does the body execute? (Zero — `while` always tests before pass 1.)

#### Walkthrough 3 (Subtle Twist): Proving Search Failure with `for ... break ... else`
Watch how clean `for ... else` makes "find first match or report missing" — zero ugly `found = False` flag variable needed! And notice that an **empty** list also completes normally and triggers `else`.

```python
def find_two_letter_word(words):
    for word in words:
        if len(word) == 2:
            print("found:", word)
            break
    else:
        print("missing")

find_two_letter_word(["a", "ok", "b"])
find_two_letter_word(["alpha", "beta"])
find_two_letter_word([])
# Output: found: ok
# Output: missing
# Output: missing
```

**Try This Experiment:** Remove `break` from the first loop. Why do BOTH `"found: ok"` AND `"missing"` print now? (Because without `break`, the loop finishes normally and falls into `else`!)

#### Walkthrough 4 (Production Pattern): Structural Pattern Matching (`match` / `case`, Python 3.10+)
In GenAI and backend routers, events arrive as dicts or command lists. Notice four superpowers here:
- **Mapping pattern** `{"kind": "text", "body": str(s)}` matches dicts containing those keys AND silently accepts extra keys like `"id": 7`.
- **Class pattern** `str(s)` checks `isinstance(..., str)` AND binds `s`!
- **Guard** `if s:` runs *after* `s` is bound, rejecting empty strings `""`.
- **OR + Starred pattern** `["add" | "sum", *values]` matches either command word and captures all numbers into a list.

```python
events = [
    {"kind": "text", "body": "Hi", "id": 7},
    {"kind": "text", "body": "", "id": 8},
    ["add", 3, 4],
    ["sum", 10, 20, 5],
    {"kind": "ping"},
]

for event in events:
    match event:
        case {"kind": "text", "body": str(s)} if s:
            print("text:", s)
        case ["add" | "sum", *values]:
            print("math:", sum(values))
        case _:
            print("skip:", event)
# Output: text: Hi
# Output: skip: {'kind': 'text', 'body': '', 'id': 8}
# Output: math: 7
# Output: math: 35
# Output: skip: {'kind': 'ping'}
```

**Try This Experiment:** In `{"kind": "text", "body": ""}`, why didn't the first `case` match even though `"body"` IS a `str`? (The pattern succeeded and bound `s = ""`, then the `if s:` guard rejected it!)

---

### 4. Side-by-Side Comparisons & Famous Traps

| Keyword / Form | What It Does | When to Use It |
| --- | --- | --- |
| `break` | Exits the nearest loop immediately AND skips its `else:` | Search succeeded; stop looking |
| `continue` | Skips the rest of *this* pass and jumps to the loop header | Skip one bad/irrelevant item |
| `pass` | Does nothing (no-op syntax placeholder) | Empty stub block during drafting |
| `for x in seq:` | Pulls each item via iterator until `StopIteration` | You have an iterable collection or `range` |
| `while cond:` | Repeats while condition stays truthy | Stopping depends on changing state / retries |

> **Famous Trap + Official Fix**
> **Trap:** Writing a bare variable name in `match`/`case` like `case ok:` does **NOT** compare against a variable named `ok` — it treats `ok` as a **wildcard capture name** that matches EVERYTHING and overwrites `ok`!
>
> ```text
> # BUGGY:
> OK = "ok"
> status = "error"
> match status:
>     case OK:               # SyntaxError / or silently captures EVERY value!
>         print("matched!")
>
> # WHY: In PEP 634 structural pattern matching, an unqualified name (`ok`, `OK`)
> # is ALWAYS a capture target, NOT a value comparison!
> ```
>
> **Official Fix:** To match an exact value, use either a **literal** (`case "ok":`) OR a **dotted attribute name** (`case Status.OK:`) — Python treats dotted names as value lookups, never captures!

```python
class Status:
    OK = "ok"
    ERR = "error"

for status in ["error", "ok"]:
    match status:
        case Status.OK:      # dotted name -> VALUE comparison!
            print("matched Status.OK")
        case "error":        # literal -> VALUE comparison!
            print("matched literal error")
        case _:
            print("fallback")
# Output: matched literal error
# Output: matched Status.OK
```

#### Quick Reference · Chapter 3 Built-ins (Official Python 3.13+ Docs)

| Call | What to expect |
| --- | --- |
| `range(start, stop, step=1)` | Lazy half-open integer progression (`stop` excluded). |
| `enumerate(iterable, start=0)` | Yield `(index, item)` pairs alongside any iterable. |
| `len(obj)` | Count elements for guard conditions. |
| `sum(iterable, start=0)` | Accumulate a numeric total. |
| `isinstance(obj, classinfo)` | Check runtime type including subclasses. |
| `iter(iterable)` | Obtain an iterator cursor from an iterable. |
| `next(iterator, default)` | Pull the next item or return `default` when exhausted. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Imagine checking boxes on a moving conveyor belt to find the very first envelope holding real written words—not numbers or blank spaces. The instant you find it, you hit the stop button; only if the whole belt empties without a match do you announce "none found."
>
> - **Simple Rule** → **Engineering Invariant**: Validate payload type with `str(body)` before calling `.strip()`, `break` immediately on the first usable text, and let `for ... else` report exhaustion.
> - **What Breaks First** → **Real Failure Mode**: Calling `.strip()` on `("text", None)` raises `AttributeError`, forgetting `break` falls into `else:` and prints both a match and `"no usable text"`, and `"   "` slips past a bare `if body:` check.

**Mini-Problem:** An LLM tool stream produces mixed event tuples: `("debug", code)`, `("text", content)`, or malformed entries. Scan the stream in order and return the **first non-empty text message**; if none exists, report `"no usable text"`.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Input:* Iterable `events` containing arbitrary tuples/objects.
   - *Output:* First non-empty string `body` from a `("text", body)` event, or `"no usable text"`.
   - *Invariant:* Stop scanning immediately upon finding the first usable text (never inspect trailing events needlessly).
2. **Edge-Case Interrogation:**
   - *Empty stream `[]`:* Loop never runs → `for ... else` cleanly emits `"no usable text"`.
   - *Blank or whitespace-only text `("text", "   ")`:* Checking `isinstance(body, str)` AND `body.strip()` catches both `""` and `"   "`.
   - *Non-string payload `("text", None)` or `("text", 42)`:* Class pattern `str(body)` rejects non-strings automatically without crashing `.strip()`!
   - *Multiple valid texts:* `break` guarantees only the FIRST valid one is chosen.
3. **Plain-English Plan + Hand-Trace Table:**
   Loop over `events` → `match event` against `("text", str(body)) if body.strip()` → print `body.strip()` and `break` → `else:` print `"no usable text"`.

| Event | Pattern `("text", str(body))` | Guard `body.strip()` | Action |
| --- | --- | --- | --- |
| `("debug", 1)` | No (`"debug" != "text"`) | — | Next event |
| `("text", None)` | No (`None` is not `str`) | — | Next event |
| `("text", "   ")` | Yes (`body="   "`) | Fails (`""` is falsy) | Next event |
| `("text", " ready ")` | Yes (`body=" ready "`) | Passes (`"ready"`) | Print `"ready"`, `break` (skip `else`) |

4. **Annotated Clean Runnable Python Code:**

```python
streams = [
    [("debug", 1), ("text", None), ("text", "   "), ("text", " ready "), ("text", "second")],
    [("debug", 2), ("text", "")],
    [],
]

for stream in streams:
    for event in stream:
        match event:
            # Class pattern str(body) ensures .strip() can NEVER fail with AttributeError
            case ("text", str(body)) if body.strip():
                print("selected:", body.strip())
                break
    else:
        # Runs ONLY when no break occurred (including empty streams)
        print("no usable text")
# Output: selected: ready
# Output: no usable text
# Output: no usable text
```

5. **Scientific Debugging Habit:** When a loop runs too many times, too few times, or skips `else`, add a temporary one-line trace at the top of the loop body (`print("TRACE:", repr(event))`) and verify your loop's **termination progress** (for `while`, prove which line strictly shrinks the remaining work on *every* path including `continue`).

---

### 6. Build-It-Yourself Mini-Project Lab

Open the split editor and build a **Structured Event Dispatcher** from this starter blueprint:

```python
events = [("debug", 1), ("text", ""), ("text", "ready")]
for event in events:
    match event:
        case ("text", body) if body:
            print(body)
            break
else:
    print("no usable text")
```

- **Level 1 · Core:** Add a `("metric", name, value)` case that prints `"metric <name>=<value>"` without breaking out of the loop, while still stopping on the first usable `"text"` event.
- **Level 2 · Edge-Case Armor:** Guard against non-string text payloads like `("text", 123)` and whitespace-only strings `("text", "   ")` using `str(body)` and `if body.strip():`. Verify an all-debug stream reaches `else:`.
- **Level 3 · Senior Engineer Upgrade:** Build a small retry loop (`while attempts > 0:`) that consumes events via `iter()` / `next(..., None)`, skips `"retry"` events with `continue` (decrementing `attempts` *before* `continue`!), and uses a dotted `Status.DONE` constant in `match`/`case`.

**Repair exercise**

Stop the search after printing the first hit.

```python
for n in [1, 2, 2]:
    if n == 2:
        print(n)
else:
    print("miss")
```

Expected stdout

```text
2
```
"""


CH04_BODY = r'''### 1. The Big Picture & Mental Model (From Zero)

Imagine running a busy kitchen where every time someone orders a latte, you have to re-read a 10-step manual from scratch. Exhausting — and if you fix one step, you have to update it in 12 places!

A **function** is a named kitchen station with a clear order ticket (**parameters**), a clean private counter (**local variables**), and a serving window (**`return` value**). You write the recipe **once** with `def`, and call it cleanly from anywhere.

Four beginner-friendly mental models will make Python functions click permanently:

- **Defining (`def`) vs Calling (`fn()`):** Running `def share(total, n): ...` does **NOT** run the indented body yet! It simply builds a **function object** in RAM and sticks the label `share` onto it. The body only runs later when you add parentheses: `share(11, 4)`.
- **Parameters vs Arguments:** *Parameters* are the blank slots named on the recipe (`total`, `n`). *Arguments* are the concrete values you hand in on a specific order (`11`, `4`).
- **Every Python function returns an object:** Unlike C/Java, Python has no `void`. If a function finishes without `return`, or executes a bare `return`, Python automatically hands back `None`! And writing `return a, b` packs both objects into a single **tuple** `(a, b)`.
- **Separate I/O from Calculation:** Great engineers never mix `input()`/`print()` inside core math functions. Keep math functions pure (take numbers, `return` numbers) and format text neatly at the outer edge with **f-strings** (`f"{amount:,.2f}"`).

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Writing a recipe (`def`) hangs one permanent laminated card on the kitchen wall—along with any default topping bowl clipped to it—while every customer order gets a brand-new disposable prep tray that goes straight into the trash when the dish is served. Dividers on the order ticket tell waiters which items must arrive in order and which must be written by name.
>
> - **Laminated Wall Card + Clipped Bowl** → **`Function Object & __defaults__ (Evaluated at def Time)`**: Python creates the function object and evaluates default expressions exactly once when `def` executes—sharing those default objects across calls.
> - **Disposable Prep Tray Per Order** → **`Call Stack Frame`**: Each call pushes a fresh local namespace onto the call stack and destroys it the moment `return` sends back an object (or `None`).
> - **Order Ticket Dividers** → **`Signature Barriers (/, *args, *, **kwargs)`**: `/` enforces positional-only parameters on the left, `*args` packs extra positionals into a `tuple`, `*` requires keyword-only names on the right, and `**kwargs` gathers extra named args into a `dict`.

#### 2.1 Function Objects on the Heap vs Stack Frames per Call

Here is the secret behind almost every subtle Python function rule (including the famous mutable-default bug!):

```text
AT `def` TIME (runs ONCE when Python reads `def fee(...)`):
  Namespace:  fee ──────► [ Function Object on Heap ]
                            ├─ code: bytecode for `return n * rate + tax`
                            └─ __defaults__: (2,)   <-- EVALUATED ONCE HERE!

AT CALL TIME:  fee(3, tax=1)
  Call Stack pushes a BRAND-NEW Frame:
  ┌──────────────────────────────────────────┐
  │ Frame: fee()                             │
  │   n    ──► int(3)      (positional-only) │
  │   rate ──► int(2)      (from __defaults__)│
  │   tax  ──► int(1)      (keyword-only)    │
  └──────────────────────────────────────────┘
       │
       ▼  `return 7` sends `int(7)` back to caller AND destroys the Frame!
```

Because each call gets its own fresh **stack frame**, local variables vanish when `return` runs — *except* default argument objects stored inside `__defaults__` on the function object itself, which live forever across calls!

#### 2.2 The Complete Signature Map (`/`, `*args`, `*`, `**kwargs`)

Python lets you enforce *how* callers pass arguments so APIs stay clean and future-proof:

```text
def api(pos_only, /, normal=1, *args, kw_only=0, **kwargs):
         ▲            ▲         ▲      ▲          ▲
         │            │         │      │          └─ extra named args -> dict
         │            │         │      └─ MUST pass by name (kw_only=5)
         │            │         └─ extra positional args -> tuple
         │            └─ accepts position OR keyword
         └─ MUST pass by position (before `/`)
```

#### Line-by-Line Hand-Trace Table

Trace `def invoice(count, /, *extras, rate=0.25): return count * rate + sum(extras)` called as `invoice(12, 1, 2, rate=0.5)`:

| Step | Action | Frame State | Why |
| --- | --- | --- | --- |
| 1 | Bind `count` (before `/`) | `count = 12` | First positional argument fills positional-only `count` |
| 2 | Gather `*extras` | `extras = (1, 2)` (a `tuple`) | Remaining positional arguments pack into `*extras` |
| 3 | Bind `rate` (after `*extras`) | `rate = 0.5` | Parameters after `*args` are automatically keyword-only! |
| 4 | Compute `count * rate + sum(extras)` | `6.0 + 3` → `9.0` | Multiplies `12 * 0.5`, adds `sum((1, 2))` |
| 5 | `return 9.0` | Frame destroyed; caller receives `9.0` | Single float object returned to caller |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Docstrings, Tuple Returns & `print` vs `return`
Compare `share()` (returns data you can reuse) with `show()` (prints to screen and secretly returns `None`).

```python
def share(total, n):
    """Divide total into equal shares and leftovers."""
    return total // n, total % n

def show(x):
    print("inside show:", x)

quotient, leftover = share(11, 4)
print("unpacked:", quotient, leftover, "| raw:", share(11, 4))

returned = show(5)
print("show returned:", returned)
# Output: unpacked: 2 3 | raw: (2, 3)
# Output: inside show: 5
# Output: show returned: None
```

**Try This Experiment:** Replace `print("inside show:", x)` with `return x`. How many lines print now, and what is `returned`?

#### Walkthrough 2 (Subtle Twist): Positional-Only (`/`), Keyword-Only (`*`) & Safe `None` Defaults
Why do senior engineers put `*` before flags like `tax=0`? Because `fee(3, tax=1)` is self-documenting at the call site, whereas `fee(3, 2, 1)` forces readers to guess what `1` means!

```python
def fee(n, /, rate=2, *, tax=0):
    return n * rate + tax

print(fee(3), fee(3, 4), fee(3, rate=4, tax=1))

def log_event(item, history=None):
    if history is None:
        history = []
    history.append(item)
    return history

print("call 1:", log_event("start"))
print("call 2:", log_event("stop"))
# Output: 6 12 13
# Output: call 1: ['start']
# Output: call 2: ['stop']
```

**Try This Experiment:** Pass the SAME caller list `shared = []` to `log_event("a", shared)` and `log_event("b", shared)`. Notice how `if history is None:` respects an empty list passed explicitly by the caller (unlike `history = history or []`, which would ignore the caller's empty list!).

#### Walkthrough 3 (Subtle Twist): Collecting (`*args`, `**kwargs`) vs Expanding at Call Sites
Think of `*` and `**` as mirror twins:
- In a **`def` signature**, `*` **packs** extra positional values into a `tuple`, and `**` **packs** extra keywords into a `dict`.
- At a **call site**, `*` **unpacks** a list/tuple into positional arguments, and `**` **unpacks** a dict into keyword arguments!

```python
def report(*samples, **opts):
    unit = opts.get("unit", "s")
    print(f"count={len(samples)} total={sum(samples)}{unit}")

data = [2, 3, 5]
settings = {"unit": "ms"}
report(*data, **settings)
report()  # zero args -> samples=(), opts={}

def label(prefix, *words, sep="-"):
    return prefix + sep.join(words)

print(label("#", "api", "v2", sep="/"))
# Output: count=3 total=10ms
# Output: count=0 total=0s
# Output: #api/v2
```

**Try This Experiment:** What happens if you call `label("#", "a", prefix="!")`? Python catches the duplicate binding for `prefix` and raises `TypeError` before the body even starts.

#### Walkthrough 4 (Production Pattern): Parsing Input & The F-String Formatting Mini-Language
In interactive terminals, `input("Count? ")` reads a text string (stripping the final newline) and you convert it with `int()` or `float()`. Here we simulate `raw = "12"` so our script runs cleanly without blocking.
Inside `{value!r:fill align sign width , .precision type}`:
- `!r` calls `repr()` (reveals quotes/escapes).
- `04d` zero-pads an integer to width 4.
- `,.2f` adds thousands commas and 2 decimal places.
- `.1%` multiplies by 100 and appends `%`.
- `{{` and `}}` output literal curly braces.

```python
raw = "12"
n = int(raw)
print(f"{n:04d}", f"{n * 125.5:,.2f}", sep=" | ")

name = "qa"
print(f"{{{name:*>5}}}", end=" ")
print(f"{0.875:.1%} {name!r}")
# Output: 0012 | 1,506.00
# Output: {***qa} 87.5% 'qa'
```

**Try This Experiment:** Change `>` (right-align) to `<` (left-align) and `^` (center). Watch the `*` fill characters slide around `"qa"`!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Concept A | Concept B | Crucial Difference |
| --- | --- | --- |
| `print(x)` inside function | `return x` | `print` writes to screen and yields `None`; `return` hands data back to the caller |
| `def f(*args):` | `f(*items)` | In `def`, `*` **packs** into a tuple; in a call, `*` **unpacks** an iterable |
| `pos_only, /` | `*, kw_only` | `/` forbids keywords on the left; `*` requires keywords on the right |
| `f"{s}"` (`str`) | `f"{s!r}"` (`repr`) | `!r` reveals quotes, tabs `\t`, and trailing spaces during debugging |

> **Famous Trap + Official Fix**
> **Trap:** Writing a mutable default argument like `def log(x, history=[]):` creates **ONE shared list** stored inside `log.__defaults__` when `def` runs — every future call that omits `history` silently appends to the SAME list!
>
> ```text
> # BUGGY:
> def bad_log(x, history=[]):
>     history.append(x)
>     return history
>
> print(bad_log(1))   # [1]
> print(bad_log(2))   # [1, 2]  <-- SURPRISE! Where did 1 come from?!
>
> Heap:  bad_log.__defaults__ ──► ( [1, 2], )   # mutated across calls!
> ```
>
> **Official Fix:** Use `history=None` as the default and create a fresh `[]` inside the function body ONLY when `history is None`. (Avoid `history = history or []`, because that breaks callers who intentionally pass an empty list `[]`!)

```python
def safe_log(x, history=None):
    if history is None:
        history = []
    history.append(x)
    return history

caller_list = []
print("default 1:", safe_log("a"))
print("default 2:", safe_log("b"))
safe_log("c", caller_list)
print("caller_list mutated as expected:", caller_list)
# Output: default 1: ['a']
# Output: default 2: ['b']
# Output: caller_list mutated as expected: ['c']
```

#### Quick Reference · Chapter 4 Built-ins (Official Python 3.13+ Docs)

| Call | What to expect |
| --- | --- |
| `input(prompt='')` | Print `prompt` and read one line from stdin as `str` (without trailing `\n`). |
| `print(*objects, sep=' ', end='\n')` | Format objects with `str()` and write to stdout (or `file=...`). |
| `format(value, spec='')` | Apply the format mini-language dynamically (e.g., `format(12.5, ".2f")`). |
| `repr(obj)` | Produce developer-facing string representation (same as `!r`). |
| `int(text, base=10)` | Parse numeric text into an integer; raises `ValueError` on bad text. |
| `float(text)` | Parse decimal or scientific-notation text into a float. |
| `callable(obj)` | Return `True` if `obj` can be invoked with `(...)`. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Keep the cashier who reads messy handwritten orders, the calculator that computes the price, and the receipt printer at three separate desks. That way you can test the math quietly without printing paper, and force anyone applying a rate or discount to name it clearly.
>
> - **Simple Rule** → **Engineering Invariant**: Separate parsing, pure calculation (never calling `print()`), and formatting while enforcing `count >= 0`, `0.0 <= discount_pct <= 1.0`, and keyword-only pricing parameters after `*extras`.
> - **What Breaks First** → **Real Failure Mode**: Mixing `print()` into math functions makes them return `None` and untestable, while positional pricing flags allow silent argument-order mix-ups between `rate` and `discount_pct`.

**Mini-Problem:** Build a clean **LLM Token Cost Reporter** with three separated responsibilities: (1) parse raw string input safely, (2) compute cost using a clean API (`count` positional-only, optional `*extras` fees, keyword-only `rate` and `discount_pct`), and (3) format an aligned invoice line.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Inputs:* `raw_count: str`, `*extras: float`, `rate: float = 0.25`, `discount_pct: float = 0.0`.
   - *Output:* Formatted report string showing padded count, discount percentage, and currency total.
   - *Invariant:* `count >= 0`, `0.0 <= discount_pct <= 1.0`, and pure math never calls `print()`.
2. **Edge-Case Interrogation:**
   - *Whitespace around raw text:* `" 12 "` → `int(" 12 ")` handles spaces cleanly, while `"abc"` raises `ValueError`.
   - *Zero extras:* `sum(()) == 0` works automatically when `*extras` is empty!
   - *100% discount (`discount_pct = 1.0`):* Must yield `$0.00`, never negative.
   - *Accidental positional rate:* Marking `rate` and `discount_pct` after `*extras` forces callers to name them explicitly.
3. **Plain-English Plan + Hand-Trace Table:**
   `parse_count(raw)` → `compute_total(count, *extras, rate=..., discount_pct=...)` → `format_line(...)`.

| `raw_count` | `*extras` | `rate` | `discount_pct` | Subtotal | Final Total | Formatted |
| --- | --- | --- | --- | --- | --- | --- |
| `"12"` | `(1.0, 2.0)` | `0.50` | `0.10` | `9.00` | `8.10` | `Count=0012 \| Disc=10.0% \| Total=$8.10` |
| `"0"` | `()` | `0.50` | `0.00` | `0.00` | `0.00` | `Count=0000 \| Disc=0.0% \| Total=$0.00` |

4. **Annotated Clean Runnable Python Code:**

```python
def parse_count(raw: str) -> int:
    """Convert raw text to a validated non-negative integer."""
    value = int(raw.strip())
    if value < 0:
        raise ValueError("count must be non-negative")
    return value

def compute_total(count: int, /, *extras: float, rate: float = 0.25, discount_pct: float = 0.0) -> float:
    """Pure calculation: never prints, easy to unit-test."""
    subtotal = count * rate + sum(extras)
    return subtotal * (1.0 - discount_pct)

def format_invoice(count: int, total: float, *, discount_pct: float = 0.0) -> str:
    """Formatting layer separated from math."""
    return f"Count={count:04d} | Disc={discount_pct:.1%} | Total=${total:,.2f}"

for raw, extras, rate, disc in [(" 12 ", (1.0, 2.0), 0.50, 0.10), ("0", (), 0.50, 0.0)]:
    c = parse_count(raw)
    amt = compute_total(c, *extras, rate=rate, discount_pct=disc)
    print(format_invoice(c, amt, discount_pct=disc))
# Output: Count=0012 | Disc=10.0% | Total=$8.10
# Output: Count=0000 | Disc=0.0% | Total=$0.00
```

5. **Scientific Debugging Habit:** Whenever a function returns `None` unexpectedly, inspect every code path for a missing `return` statement (especially inside an `if`/`else` branch!). And check `fn.__defaults__` if a function weirdly "remembers" values from an earlier call.

---

### 6. Build-It-Yourself Mini-Project Lab

Open the split editor and build a **Token Invoice Formatter** from this starter blueprint:

```python
def invoice(count, /, *extras, rate=0.25):
    return count * rate + sum(extras)


raw = "12"
amount = invoice(int(raw), 1, 2, rate=0.5)
print(f"Total {amount:.2f}")
```

- **Level 1 · Core:** Add a keyword-only `currency="$"` parameter to `format_total(amount, *, currency="$")` and print a thousands-separated total like `$1,250.50` using `f"{currency}{amount:,.2f}"`.
- **Level 2 · Edge-Case Armor:** Add a `record_invoice(amount, log=None)` helper using the safe `None` sentinel pattern. Verify calling `record_invoice(5.0)` twice does NOT leak values between calls, while passing an explicit `ledger = []` appends to `ledger`.
- **Level 3 · Senior Engineer Upgrade:** Build a batch runner that stores invoice specs as dicts (`{"count": 12, "rate": 0.5}`), unpacks them with `*` and `**` into `invoice`, checks `callable(invoice)`, and prints an aligned receipt table with `{label:<10}` and `{amount:>8.2f}`.

**Repair exercise**

Pass rate by keyword.

```python
def fee(n, *, rate):
    return n * rate
print(fee(2, 3))
```

Expected stdout

```text
6
```
'''


def lessons() -> list[dict]:
    return [
        build_chapter(
            number=3,
            slug="syntax-control",
            title="Branches, loops and structural patterns",
            summary="Master if/elif/else ordering, iterator-driven for loops, safe while loops, for-else search proofs, and Python 3.10+ match/case.",
            body_md=CH03_BODY,
            builtins=[
                {"name": "range", "signature": "range(start, stop, step=1)", "summary": "Describe a lazy half-open integer progression."},
                {"name": "enumerate", "signature": "enumerate(iterable, start=0)", "summary": "Pair a running counter with each item from an iterable."},
                {"name": "len", "signature": "len(obj)", "summary": "Count elements to drive guards and branch checks."},
                {"name": "sum", "signature": "sum(iterable, start=0)", "summary": "Accumulate a numeric total across an iterable."},
                {"name": "isinstance", "signature": "isinstance(obj, classinfo)", "summary": "Check runtime class membership including subclasses."},
                {"name": "iter", "signature": "iter(iterable)", "summary": "Request a fresh iterator cursor from an iterable."},
                {"name": "next", "signature": "next(iterator, default)", "summary": "Pull the next value or return default upon exhaustion."},
            ],
            starter=(
                'events = [("debug", 1), ("text", ""), ("text", "ready")]\n'
                'for event in events:\n'
                '    match event:\n'
                '        case ("text", body) if body:\n'
                '            print(body)\n'
                '            break\n'
                'else:\n'
                '    print("no usable text")'
            ),
            drill_prompt="Stop the search after printing the first hit.",
            drill_broken='for n in [1, 2, 2]:\n    if n == 2:\n        print(n)\nelse:\n    print("miss")',
            drill_expected="2",
            questions=[
                {
                    "kind": "concept",
                    "question": "What does `continue` skip inside a loop?",
                    "options": ["Entire function", "Rest of this pass", "Next two passes", "Loop else"],
                    "answer": 1,
                    "explanation": "`continue` abandons the remaining statements of the current iteration and jumps straight back to the loop header.",
                },
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["0", "Nothing", "done", "Error"],
                    "answer": 2,
                    "explanation": "An empty iterable completes normally without hitting `break`, so the loop's `else` clause executes and prints 'done'.",
                    "code": "for x in []:\n    break\nelse:\n    print('done')",
                },
                {
                    "kind": "bug",
                    "question": "Which `case` clause compares against the string literal 'ok'?",
                    "options": ["case ok:", "case _:", "case value:", "case 'ok':"],
                    "answer": 3,
                    "explanation": "Unqualified names (`ok`, `value`) capture any subject and `_` discards it; quote `'ok'` (or use a dotted constant) to compare by value.",
                },
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["3", "2", "1", "0"],
                    "answer": 0,
                    "explanation": "Conditional expressions are lazy: because the condition is False, `1/0` is never evaluated and `3` is returned.",
                    "code": "print(1/0 if False else 3)",
                },
                {
                    "kind": "concept",
                    "question": "When is an `if` guard on a `case` pattern evaluated?",
                    "options": ["Before matching", "After pattern success", "After every case", "At import only"],
                    "answer": 1,
                    "explanation": "The pattern matches and binds captured names first; only then does Python evaluate the `if` guard using those bound names.",
                },
            ],
        ),
        build_chapter(
            number=4,
            slug="syntax-functions-io",
            title="Function signatures, calls and formatted I/O",
            summary="Master function objects, stack frames, positional/keyword barriers, *args/**kwargs, safe defaults, and f-string formatting.",
            body_md=CH04_BODY,
            builtins=[
                {"name": "input", "signature": "input(prompt='')", "summary": "Write an optional prompt and read one line of text from stdin."},
                {"name": "print", "signature": "print(*objects, sep=' ', end='\\n')", "summary": "Format objects with str() and write them to stdout or a file."},
                {"name": "format", "signature": "format(value, spec='')", "summary": "Apply Python's format specification mini-language dynamically."},
                {"name": "repr", "signature": "repr(obj)", "summary": "Return the developer-facing representation used by f-string !r."},
                {"name": "int", "signature": "int(text, base=10)", "summary": "Parse numeric string input into an integer."},
                {"name": "float", "signature": "float(text)", "summary": "Parse floating-point text or convert a number to float."},
                {"name": "callable", "signature": "callable(obj)", "summary": "Check whether an object can be called with parentheses."},
            ],
            starter=(
                'def invoice(count, /, *extras, rate=0.25):\n'
                '    return count * rate + sum(extras)\n'
                '\n'
                '\n'
                'raw = "12"\n'
                'amount = invoice(int(raw), 1, 2, rate=0.5)\n'
                'print(f"Total {amount:.2f}")'
            ),
            drill_prompt="Pass rate by keyword.",
            drill_broken="def fee(n, *, rate):\n    return n * rate\nprint(fee(2, 3))",
            drill_expected="6",
            questions=[
                {
                    "kind": "concept",
                    "question": "What container type holds extra positional arguments captured by `*args`?",
                    "options": ["dict", "tuple", "list", "set"],
                    "answer": 1,
                    "explanation": "`*args` always packs surplus positional arguments into a tuple (while `**kwargs` packs keyword arguments into a dict).",
                },
                {
                    "kind": "bug",
                    "question": "Which call respects `def f(x, /, *, y):`?",
                    "options": ["f(x=1,y=2)", "f(1,2)", "f(1,y=2)", "f(y=2)"],
                    "answer": 2,
                    "explanation": "`x` precedes `/` so it must be passed positionally; `y` follows `*` so it must be passed by keyword.",
                },
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["03", "3.0", "3", "None"],
                    "answer": 0,
                    "explanation": "Format spec `02d` pads the decimal integer 3 with leading zeros to width 2, producing '03'.",
                    "code": "print(f'{3:02d}')",
                },
                {
                    "kind": "concept",
                    "question": "When is a default parameter expression (like `history=[]`) evaluated?",
                    "options": ["Each call", "First use", "On return", "When def runs"],
                    "answer": 3,
                    "explanation": "Default values are evaluated exactly once when `def` executes and stored on the function object's `__defaults__`.",
                },
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["0", "None", "False", "Error"],
                    "answer": 1,
                    "explanation": "A bare `return` (or falling off the end of a function) always returns the singleton `None`.",
                    "code": "def f():\n    return\nprint(f())",
                },
            ],
        ),
    ]
