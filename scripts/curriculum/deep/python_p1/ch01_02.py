"""Deep Python Chapters 1 and 2: Syntax, Variables, Literals, Operators & Truth Tests."""
from . import build_chapter


CH01_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Welcome! Before we build anything complex, let us create a calm, visual mental picture of what a Python program actually *is*.

Imagine writing a **recipe card** for a very literal robot chef. The robot reads from the **first character at the top** straight down to the **last character at the bottom**, one instruction at a time. When a step belongs inside a condition (like *"only if the oven is hot"*), the robot needs crystal-clear grouping.

Older languages (C, C++, Java) wrap grouped steps in curly braces `{ ... }`. Python made a human-friendly choice: **indentation (leading spaces) IS the grouping**. Lines pushed in by **4 spaces** belong to the header ending with a colon (`:`) right above them. Stepping back out to the left margin (**dedent**) ends that block.

Let us unpack the five core words you will see on every line of Python:

- **Script:** A plain text file ending in `.py` (like `hello.py`). Running `python3 hello.py` hands that file to Python to execute top to bottom.
- **Statement:** One complete instruction (like `budget = 1024` or `print("done")`). A newline normally ends a statement, unless you are inside paired brackets `( )`, `[ ]`, or `{ }`, where one statement can span multiple lines cleanly.
- **Literal:** A raw value typed directly in code. `"12"` is a **string** (text); `12` is an **integer** (whole number); `12.0` is a **float** (decimal); `True`/`False` are **booleans**; and `None` means *"no value / missing / not set yet"*.
- **Variable (Name):** Here is the single biggest mental shift in Python. In C/C++, people picture a variable as a **cardboard box** holding a value. **In Python, a variable is NOT a box — it is a sticky note (label) stuck onto an object sitting in RAM.**
- **Assignment (`=`):** Attaching a sticky note. `x = 10` does *not* mean "x equals 10 forever"; it means *"evaluate `10`, ensure that object exists in memory, and stick the label `x` onto it."*

Picture `None` with a simple survey question — *"How many messages did you send today?"*:
- `count = 0` → You answered, and the number is zero.
- `count = ""` → You typed an empty string.
- `count = False` → You answered "No".
- `count = None` → **You haven't answered at all** (truly absent).

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Picture a toy room where every toy sits on a shelf wearing a counter of how many name stickers point to it, and before two kids trade stickers, you place both toys on a small tray so neither gets lost. Meanwhile, a doorway checker measures how far each instruction steps inward so it knows which steps belong together.
>
> - **Doorway Step Counter** → **`Tokenizer (INDENT / DEDENT tokens)`**: CPython tracks leading spaces on a stack and emits hidden `INDENT` and `DEDENT` tokens so the parser knows exact block boundaries.
> - **Toy on a Shelf with a Sticker Tally** → **`Heap Object & Reference Count`**: Every value (even `3`) lives on the heap with a type pointer, its data, and a reference count of every sticky note pointing to it.
> - **Trading Tray Before Moving Stickers** → **`Right-Hand Temp Tuple & Namespace`**: Python evaluates the entire right-hand side of `left, right = right, left` into a temporary tuple before rebinding any variable name in the namespace.

When you run `python3 script.py`, CPython (the standard Python runtime) executes three clean stages:

1. **Tokenizer:** Breaks your text into tokens (`NAME`, `NUMBER`, `STRING`, `:`) and tracks indentation depth with a stack, emitting hidden `INDENT` and `DEDENT` tokens when your 4-space margin shifts. Mixing tabs and spaces triggers `TabError` because Python refuses to guess tab width.
2. **Parser → Bytecode:** Converts tokens into a syntax tree and compiles compact bytecode instructions for Python's virtual machine.
3. **Heap Objects + Namespace:** Every value — even a tiny integer like `3` — is a **heap object** storing a **type pointer**, a **reference count** (how many sticky notes point to it), and its **data**. Your variable names live in a namespace mapping each sticky note to its object's memory address.

Watch what happens in RAM during Python's one-line swap `left, right = right, left`:

```text
BEFORE: left, right = 3, 8
  Sticky Notes (Namespace)         Heap (Objects in RAM)
  left   ────────────────────────► [ int: 3 ]
  right  ────────────────────────► [ int: 8 ]

STEP A (Right-hand side evaluates COMPLETELY FIRST into a temp tuple):
  temp   ────────────────────────► ( <addr of 8>, <addr of 3> )

AFTER: left, right = right, left  (Unpacks left-to-right)
  left   ──────────┐           ┌─► [ int: 3 ]
                   ▼           │
  right  ──────────┼───────────┘
                   └─────────────► [ int: 8 ]
```

Because Python **evaluates the entire right-hand side before moving any sticky note on the left**, `left, right = right, left` swaps cleanly with zero temporary variable!

What about the **walrus operator `:=`** (assignment expression, Python 3.8+)? Plain `=` is a *statement* (binds a name, yields nothing). `:=` is an *expression* — it binds a sticky note **and** returns that value straight into an enclosing `if` or `while` test so you don't compute `len(text)` twice.

#### Line-by-Line Hand-Trace Table

Trace `role, *tokens, stop = ["bot", 4, 8, "."]`, `count = len(tokens)`, `count += 1`:

| Step | Line | Memory / Variable State | Why |
| --- | --- | --- | --- |
| 1 | `["bot", 4, 8, "."]` | Heap allocates 4-item `list` | Right side always evaluates fully before unpacking |
| 2 | Bind `role`, `stop` | `role ──► "bot"`, `stop ──► "."` | Outer targets claim first and last positions |
| 3 | Bind `*tokens` | `tokens ──► [4, 8]` (new `list`) | Starred target always collects surplus items into a `list` |
| 4 | `count = len(tokens)` | `count ──► int(2)` | `len()` reads stored list length in O(1) time |
| 5 | `count += 1` | `count ──► int(3)` (new object!) | `int` is immutable, so sticky note moves to `3` |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Indentation, Comments & Implicit Line Joining
Comments start with `#` (except inside quotes). Inside paired brackets `( )`, expressions span multiple lines cleanly.

```python
# A comment runs until the end of the line
is_ready = True
if is_ready:
    print("# inside quotes is text, not a comment")
    total = (
        20  # prompt tokens
        + 5  # reply tokens
    )
    print("inside block:", total)

print("after dedent: always runs")
# Output: # inside quotes is text, not a comment
# Output: inside block: 25
# Output: after dedent: always runs
```

**Try This Experiment:** Change `is_ready = True` to `False`. Which `print` still runs after the dedent?

#### Walkthrough 2 (Subtle Twist): Literals, Number Bases & Text vs Numbers
Underscores (`1_024`) aid readability; `0b`/`0o`/`0x` write binary/octal/hex. Notice `{}` makes an empty `dict`, while `{"qa", "qa"}` makes a duplicate-free `set`.

```python
budget = 1_024
bits = 0b101
print(budget, bits, 0o10, 0xFF)

record = {"active": True, "error": None}
tags = {"qa", "qa", "prod"}
print(record["active"], record["error"] is None, len(tags))
print(2e2, 3j, b"hi")
print("12" + "3", 12 + 3)
# Output: 1024 5 8 255
# Output: True True 2
# Output: 200.0 3j b'hi'
# Output: 123 15
```

**Try This Experiment:** Compare `"C:\new"` with raw string `r"C:\new"`. How does the leading `r` preserve backslashes?

#### Walkthrough 3 (Subtle Twist): Unpacking, Starred Targets & Type Annotations
One starred name per level gathers surplus items into a `list` — even when empty (`[]`). Annotations like `count: int = 2` document intent for tools without enforcing runtime types.

```python
left, right = 3, 8
left, right = right, left
print("swapped:", left, right)

role, *tokens, stop = ["bot", 4, 8, "."]
count: int = len(tokens)
count += 1
print(role, tokens, stop, count)

role2, *empty_tokens, stop2 = ["bot", "."]
print(role2, empty_tokens, stop2, type(empty_tokens).__name__)
# Output: swapped: 8 3
# Output: bot [4, 8] . 3
# Output: bot [] . list
```

**Try This Experiment:** Remove both numbers from `["bot", 4, 8, "."]` — why is `tokens` still a `list` of length `0`?

#### Walkthrough 4 (Production Pattern): Walrus `:=` & Parentheses
Comparison (`>`) binds tighter than `:=`. Always parenthesize `(n := len(text)) > 2` so `n` captures `4`, not `True`!

```python
text = "chat"
if (n := len(text)) > 2:
    print("with parens, n =", n)

if wrong_n := len(text) > 2:
    print("without parens, wrong_n =", wrong_n)
# Output: with parens, n = 4
# Output: without parens, wrong_n = True
```

**Try This Experiment:** Set `text = ""` and print `n` after the `if`. Notice `n` is still bound to `0` because the condition had to evaluate to discover it was `False`!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Syntax | Meaning | Example & Behavior |
| --- | --- | --- |
| `x = 5` | Assignment statement | Moves sticky note `x` to `5`; produces no value |
| `x == 5` | Equality check | Tests equal values; returns `True` or `False` |
| `(x := 5)` | Walrus expression | Moves sticky note `x` to `5` AND evaluates to `5` |
| `None` | Absence singleton | "No value set" (`None == 0` is `False`) |
| `0` / `""` | Real empty values | Concrete integer zero or empty string (`0 is None` is `False`) |

> **Famous Trap + Official Fix**
> **Trap:** Chaining `a = b = []` does **NOT** make two empty lists — it creates **one** list in RAM and puts both sticky notes on it!
>
> ```text
> # BUGGY:
> user1 = user2 = []
> user1.append("secret key")
> print(user2)   # ['secret key']  <-- LEAKED ACROSS USERS!
>
> RAM:  user1 ──┐
>               ▼
>       user2 ──► [ list: 'secret key' ]
> ```
>
> **Why:** Python evaluates the single `[]` on the right once, then binds both names to that same list address.
> **Official Fix:** Use `a, b = [], []` (two separate `[]` literals) so Python allocates two independent lists.

```python
user1, user2 = [], []
user1.append("secret key")
print("user1:", user1, "| user2:", user2, "| same?", user1 is user2)
# Output: user1: ['secret key'] | user2: [] | same? False
```

#### Quick Reference · Chapter 1 Built-ins (Official Python 3.13+ Docs)

| Call | What to expect |
| --- | --- |
| `print(*objects, sep=' ', end='\n')` | Display values separated by `sep` with ending `end`. |
| `len(obj)` | Count items in a sized container in O(1) time. |
| `type(obj)` | Return the exact runtime class of an object. |
| `int(text, base=10)` | Parse a string in the chosen base or truncate a float. |
| `str(obj)` | Convert an object to readable text. |
| `list(iterable)` | Collect items into a mutable `list` in order. |
| `tuple(iterable)` | Pack items into an immutable `tuple`. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Before opening a sealed letter that must have a sender on the front and a stamp on the back, always check that at least two pieces are inside—even when the middle message is empty. And treat a missing stamp (`None`) differently from a blank line (`""`).
>
> - **Simple Rule** → **Engineering Invariant**: Enforce `len(envelope) >= 2` before unpacking so `len(envelope) == 2 + len(words)` always holds, and check `raw_status is None` explicitly.
> - **What Breaks First** → **Real Failure Mode**: Unpacking a 1-item malformed tuple like `("broken",)` crashes with `ValueError`, and truthiness checks confuse missing `None` with an empty string `""`.

**Mini-Problem:** An AI client returns raw reply envelopes as tuples `(role, word_1, ..., stop_reason)`. Extract `role`, middle `words`, word count, and `stop_reason` cleanly — even when zero words arrive or `stop_reason` is `None`.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Input:* Sequence `envelope` with `>= 2` items (role first, stop reason last, 0+ words between).
   - *Output:* Formatted summary line showing role, count, status, and body text.
   - *Invariant:* `len(envelope) == 2 + len(words)` always holds after unpacking.
2. **Edge-Case Interrogation:**
   - *Zero words:* `("assistant", "length")` → `*words` safely becomes `[]`.
   - *Too short:* `("broken",)` → unpacking 2 required targets raises `ValueError`, so guard `len(envelope) < 2` first!
   - *Missing status:* `stop_reason = None` → test `is None` so we don't confuse missing status with `""`.
3. **Plain-English Plan + Hand-Trace Table:**
   Check length `>= 2` → unpack `role, *words, raw_status` → replace `None` status with `"unknown"` → bind `word_count := len(words)` and format.

| Input `envelope` | `role` | `words` | `status` | Output |
| --- | --- | --- | --- | --- |
| `("assistant", "hi", "there", "stop")` | `"assistant"` | `["hi", "there"]` | `"stop"` | `[assistant] 2 words (stop): hi there` |
| `("assistant", None)` | `"assistant"` | `[]` | `"unknown"` | `[assistant] 0 words (unknown): (empty)` |
| `("broken",)` | — | — | — | `invalid envelope` |

4. **Annotated Clean Runnable Python Code:**

```python
envelopes = [
    ("assistant", "hi", "there", "stop"),
    ("assistant", None),
    ("broken",),
]

for env in envelopes:
    # Enforce contract BEFORE unpacking to prevent ValueError
    if len(env) < 2:
        print("invalid envelope")
        continue

    role, *words, raw_status = env
    assert len(env) == 2 + len(words)
    status = "unknown" if raw_status is None else raw_status

    # Bind word_count once via walrus and reuse it in the message
    body = " ".join(words) if (word_count := len(words)) > 0 else "(empty)"
    print(f"[{role}] {word_count} words ({status}): {body}")
# Output: [assistant] 2 words (stop): hi there
# Output: [assistant] 0 words (unknown): (empty)
# Output: invalid envelope
```

5. **Scientific Debugging Habit:** Whenever a variable surprises you, print **three facts on one line**: `print(repr(x), type(x).__name__, id(x))` — revealing hidden quotes/spaces, exact runtime type (`"12"` vs `12`), and shared RAM identity.

---

### 6. Build-It-Yourself Mini-Project Lab

Open the split editor and build an **LLM Reply Envelope Inspector** from this starter blueprint:

```python
reply = ("assistant", "hello", "world", "stop")
role, *words, status = reply
if (size := len(words)) > 0:
    print(role, size, status)
    print(*words)
```

- **Level 1 · Core:** Add `reply_2 = ("user", "explain", "sticky", "notes", "end")`, unpack it, and print the combined character length of its words.
- **Level 2 · Edge-Case Armor:** Handle an empty-body reply `("assistant", "content_filter")` so it prints `"assistant 0 content_filter [no words]"` instead of a blank line, and verify `a, b = [], []` gives `a is not b`.
- **Level 3 · Senior Engineer Upgrade:** Loop over 4 envelopes (including a 1-item malformed tuple and a `None` status), assert `len(env) == 2 + len(words)`, and route results into two independent lists `valid_logs, error_logs = [], []`.

**Repair exercise**

Capture all middle numbers in a list.

```python
a, mid, z = [1, 2, 3, 4]
print(mid)
```

Expected stdout

```text
[2, 3]
```
"""


CH02_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine a coffee-shop sign reading *"$2 off + 2 × espresso shots ^ 2"*. If two baristas read that in different orders, one charges $6 and the other charges $14! In Python, **operator precedence** is the strict traffic controller that guarantees every expression has one exact meaning.

Beyond basic math, operators do four core jobs in real software:

1. **Arithmetic (`+`, `-`, `*`, `/`, `//`, `%`, `**`, `@`):** Compute exact numbers, whole batches (`//`), remainders (`%`), and matrix multiplication (`@`).
2. **Bitwise (`|`, `&`, `^`, `~`, `<<`, `>>`):** Treat an integer as a row of **on/off light switches** (bits `0` and `1`), letting operating systems and permission flags pack many Yes/No switches into a single integer.
3. **Comparisons & Membership (`<`, `<=`, `>`, `>=`, `==`, `!=`, `is`, `in`):** Ask questions about values, RAM identity, or container membership.
4. **Logical Gates (`not`, `and`, `or`):** Act as **safety gates** that stop early (**short-circuit**) so Python never divides by zero or reads an empty list!

Unpack two ideas that trip up almost everyone at first:
- **Floor division (`//`)** always rounds **down toward negative infinity** — not merely "drop the decimal." So `7 // 3 == 2`, while `-7 // 3 == -3` (because `-3` sits below `-2.333...` on the number line).
- **Truthiness:** Python can treat *any* value as truthy or falsy in `if`/`and`/`or`/`not`. Zero (`0`, `0.0`), `None`, `False`, and empty containers (`""`, `[]`, `{}`, `set()`) are falsy; everything else — including the non-empty string `"False"`! — is truthy.

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Imagine a bakery assembly line where the frosting boss always goes before the sprinkle helper, and a safety gatekeeper stops the line the instant a tray is empty so nobody reaches into a hot empty oven. When slicing negative dough into equal pans, you step down to the next lower whole pan so the leftover always matches the pan's direction.
>
> - **Strict Line-Order Bosses** → **`Precedence Ladder & Right-Associative ** `**: Tighter operators evaluate first—so `-2 ** 2` computes `-(2 ** 2)` (`-4`) and `2 ** 3 ** 2` groups from the right as `2 ** (3 ** 2)`.
> - **Stepping Down to the Previous Whole Pan** → **`Floor-Division & Modulo Invariant (// and %)`**: Floor division rounds toward negative infinity so `a == (a // b) * b + (a % b)` always holds and the remainder matches the divisor's sign.
> - **Gatekeeper Returning the Deciding Tray** → **`Short-Circuit Operand Return (and / or)`**: `and` and `or` stop as soon as the outcome is decided and return that actual operand directly, preventing `items[0]` or `100 / d` from crashing.

#### 2.1 Precedence Ladder (Tightest at Top)

```text
TIGHTEST (evaluated first)
  1. Access & Calls      : (x), f(x), a[i], a[i:j], obj.attr
  2. Power (RIGHT->LEFT) : a ** b ** c  ==  a ** (b ** c)
  3. Unary ops           : +x, -x, ~x   (so -2 ** 2 == -(2 ** 2) == -4!)
  4. Mult / Div / Mod    : *, @, /, //, %
  5. Add / Sub           : +, -
  6. Shifts              : <<, >>
  7. Bitwise             : &  then  ^  then  |
  8. Comparisons (chain) : <, <=, >, >=, ==, !=, is, in
  9. Logical             : not  ->  and  ->  or
 10. Conditional / :=    : a if cond else b  ...  :=
LOOSEST (evaluated last)
```

#### 2.2 The Floor-Division & Modulo Invariant

For every integer `a` and non-zero `b`, Python enforces one ironclad rule:

```text
  a  ==  (a // b) * b  +  (a % b)

Example: a = -7, b = 3
  Number line:   -9  -8  [-7]  -6  ...  0
                  ▲        ▲
               -3 * 3    +2 steps forward

  -7 // 3  = -3    (floor: largest multiple of 3 that is <= -7 is -9)
  -7 %  3  =  2    (remainder always matches the sign of divisor b!)
  Check: (-3) * 3 + 2 = -7  ✓
```

That is why clock arithmetic works effortlessly in Python: `(1 - 3) % 24 == 22` (10:00 PM) with zero extra `if` statements.

#### 2.3 How `and` / `or` Short-Circuit (They Return Operands!)

Surprise: **`and` and `or` do NOT force a `bool`!** They return whichever **actual operand** decided the result:

```text
Evaluating:  items and items[0]

Case A: items = []  (falsy)
  1. Read `items` ──► []  (falsy -> STOP! Never touches `items[0]`!)
  2. Returns: []

Case B: items = ["alpha"]  (truthy)
  1. Read `items` ──► truthy, must check right side
  2. Read `items[0]` ──► "alpha"
  3. Returns: "alpha"
```

#### Line-by-Line Hand-Trace Table

Trace `read, write = 1, 2`, `perms = read | write`, `score = 7`, `allowed = bool(perms & read) and 0 <= score < 10`:

| Step | Expression | Value / State | Why |
| --- | --- | --- | --- |
| 1 | `perms = read \| write` | `3` (`0b011`) | Bitwise OR turns on both bit 0 and bit 1 |
| 2 | `perms & read` | `1` (`0b001`) | Bitwise AND isolates the `read` switch |
| 3 | `bool(1)` | `True` | Non-zero int is truthy; `and` proceeds right |
| 4 | `0 <= score < 10` | `0 <= 7` (`True`) then `7 < 10` (`True`) | Chained comparison reads `score` ONCE |
| 5 | `True and True` | `True` | Both sides passed; returns right operand `True` |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Precedence, Right-Associative `**` & Negative `//`
Notice `2 ** 3 ** 2` computes `3 ** 2 = 9` first, then `2 ** 9 = 512`. Always add parentheses whenever grouping isn't immediately obvious.

```python
print("-2**2 =", -2 ** 2, "| (-2)**2 =", (-2) ** 2)
print("2**-1 =", 2 ** -1, "| 2**3**2 =", 2 ** 3 ** 2)

a, b = -7, 3
q, r = a // b, a % b
print("true div:", round(a / b, 4))
print("floor & mod:", q, r, "| check:", q * b + r == a)
# Output: -2**2 = -4 | (-2)**2 = 4
# Output: 2**-1 = 0.5 | 2**3**2 = 512
# Output: true div: -2.3333
# Output: floor & mod: -3 2 | check: True
```

**Try This Experiment:** Set `a, b = 7, -3` and check `(a // b) * b + (a % b)`. Notice `a % b` takes the negative sign of `b`!

#### Walkthrough 2 (Subtle Twist): Bitwise Flags & Two's Complement
Think of `READ = 0b001`, `WRITE = 0b010` as light switches: `|` turns ON, `&` tests, `^` toggles, and `&= ~flag` turns OFF. Because Python ints have infinite sign bits, `~x == -x - 1`; mask with `& 0b1111` to inspect 4 bits.

```python
READ, WRITE = 0b001, 0b010
flags = READ | WRITE
flags ^= WRITE  # toggle WRITE off
print("has READ:", bool(flags & READ), "| has WRITE:", bool(flags & WRITE))

mask = 0b1111
print("~2 raw:", ~2, "| 4-bit:", ~2 & mask, bin(~2 & mask))
print("shifts:", 3 << 2, 9 >> 1)
# Output: has READ: True | has WRITE: False
# Output: ~2 raw: -3 | 4-bit: 13 0b1101
# Output: shifts: 12 4
```

**Try This Experiment:** Clear `READ` twice with `flags &= ~READ` vs toggling twice with `flags ^= READ`. Why is `&= ~READ` safer?

#### Walkthrough 3 (Subtle Twist): Identity vs Equality, `in` on Dicts & Chained Ranges
Watch out: **`2 in {"x": 2}` is `False`** because `in` checks dictionary **keys**, not values!

```python
a = [2]
b = [2]
print("a == b:", a == b, "| a is b:", a is b)
print("2 in list:", 2 in a, "| 2 in dict:", 2 in {"x": 2}, "| 'x' in dict:", "x" in {"x": 2})

score = 9
print("0 <= score < 10:", 0 <= score < 10)
print("score is not None:", score is not None)
# Output: a == b: True | a is b: False
# Output: 2 in list: True | 2 in dict: False | 'x' in dict: True
# Output: 0 <= score < 10: True
# Output: score is not None: True
```

**Try This Experiment:** Change `score = 10`. Why do engineers prefer half-open ranges `0 <= score < 10` for bucket intervals?

#### Walkthrough 4 (Production Pattern): Short-Circuit Guards & Zero-Preserving Defaults
Using `limit or 10` destroys a valid `0`! Whenever `0` or `""` is legitimate data, check `is None` explicitly.

```python
items = []
print("guarded peek:", items and items[0])
print("bool('False'):", bool("False"), "| not 'False':", not "False")

limit = 0
print("limit or 10:", limit or 10)
print("is None guard:", 10 if limit is None else limit)

for d in [0, 4]:
    print(f"d={d} ->", d and (100 / d))
# Output: guarded peek: []
# Output: bool('False'): True | not 'False': False
# Output: limit or 10: 10
# Output: is None guard: 0
# Output: d=0 -> 0
# Output: d=4 -> 25.0
```

**Try This Experiment:** Set `limit = None`. Notice `10 if limit is None else limit` supplies `10` for `None` while preserving every integer including `0`!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Pair | Left | Right | Engineering Rule |
| --- | --- | --- | --- |
| `/` vs `//` | True float division (`7 / 2 == 3.5`) | Floor division (`-7 // 3 == -3`) | Use `//` for whole batches, `/` for ratios |
| `==` vs `is` | Equal values/contents | Exact same RAM object (`id(a) == id(b)`) | Use `is` ONLY for `None`; `==` for values |
| `x or 10` vs `10 if x is None else x` | Replaces ANY falsy value (`0`, `""`, `None`) | Replaces ONLY `None` | Always use `is None` when `0` is meaningful |
| `&` vs `and` | Bitwise AND on bits (no short-circuit) | Logical short-circuit AND | Never use `&` as a replacement for `and` |

> **Famous Trap + Official Fix**
> **Trap:** Comparing numbers with `is` looks fine on small integers and then silently fails on larger ones!
>
> ```text
> # BUGGY: depends on CPython's internal small-int cache (-5..256)
> a, b = 100, int("100")
> print(a is b)   # True  (cached singleton!)
>
> x, y = 1000, int("1000")
> print(x is y)   # False (two distinct heap objects for 1000!)
> ```
>
> **Why:** CPython pre-allocates integers `-5` to `256` to save memory, so small ints share addresses while larger ints do not.
> **Official Fix:** Always compare numbers and strings with `==` / `!=`. Use `is` / `is not` only for singletons like `None`.

```python
x, y = 1000, int("1000")
print("equal value?", x == y, "| same object?", x is y)
# Output: equal value? True | same object? False
```

#### Quick Reference · Chapter 2 Built-ins (Official Python 3.13+ Docs)

| Call | What to expect |
| --- | --- |
| `bool(x)` | Convert any object to `True` or `False` using truthiness rules. |
| `pow(a, b, mod=None)` | Raise `a` to power `b`, with optional fast integer modulus. |
| `divmod(a, b)` | Return `(a // b, a % b)` in one step. |
| `bin(n)` | Format an integer as a `'0b...'` binary string. |
| `abs(x)` | Return the non-negative magnitude of a number. |
| `any(iterable)` | Short-circuit and return `True` on the first truthy item. |
| `all(iterable)` | Short-circuit and return `False` on the first falsy item. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** At a carnival ride, you check the wristband and height ruler before letting anyone on, and you treat a posted sign saying "0 seats open (paused)" completely differently from "no sign posted (use default 4)". You never try to split riders into groups of zero seats.
>
> - **Simple Rule** → **Engineering Invariant**: Resolve defaults with `batch_size is None` (preserving `0`) and guarantee `effective_batch > 0` before calling `divmod` so `full * effective_batch + rem == total`.
> - **What Breaks First** → **Real Failure Mode**: Writing `batch_size or 4` silently overrides an intentional `0` (un-pausing a paused service), and skipping the `effective <= 0` guard triggers `ZeroDivisionError`.

**Mini-Problem:** Build an **API Access & Batch Quota Gate**. Given `perms` (bitmask), `score`, `batch_size` (`None` = default `4`, `0` = paused!), and `total` requests, decide if the call is `"blocked"`, `"paused"`, or `"allowed"` with `(full_batches, remainder)`.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Inputs:* `perms: int`, `score: int`, `batch_size: int | None`, `total: int`.
   - *Output:* Status string; when allowed & active, exact `(full, rem)`.
   - *Invariant:* Whenever `divmod` runs, `effective_batch > 0` AND `full * effective_batch + rem == total`.
2. **Edge-Case Interrogation:**
   - *`batch_size == 0` vs `None`:* Must use `is None`, never `batch_size or 4`!
   - *Zero/negative divisor:* Short-circuit before `divmod` when `effective_batch <= 0`.
   - *Boundary `score == 10`:* Excluded by `0 <= score < 10`.
   - *Negative `total`:* Reject `total < 0` so floor division never yields negative batches.
3. **Plain-English Plan + Hand-Trace Table:**
   Validate `READ` bit, score in `[0, 10)`, `total >= 0` → resolve `effective_batch` via `is None` → guard `<= 0` → compute `divmod`.

| `perms` | `score` | `batch_size` | `total` | `effective` | Result |
| --- | --- | --- | --- | --- | --- |
| `READ \| WRITE` | `7` | `None` | `11` | `4` | `allowed: 2 full + 3 rem` |
| `READ` | `5` | `0` | `11` | `0` | `paused` |
| `READ` | `10` | `3` | `9` | `3` | `blocked` |
| `WRITE` | `5` | `3` | `9` | `3` | `blocked` |

4. **Annotated Clean Runnable Python Code:**

```python
READ, WRITE = 0b001, 0b010
cases = [
    (READ | WRITE, 7, None, 11),
    (READ, 5, 0, 11),
    (READ, 10, 3, 9),
    (WRITE, 5, 3, 9),
]

for perms, score, batch_size, total in cases:
    # Step 1: check READ permission bit, half-open score range, non-negative count
    allowed = bool(perms & READ) and (0 <= score < 10) and (total >= 0)
    # Step 2: preserve explicit 0; default only None to 4
    effective = 4 if batch_size is None else batch_size

    if not allowed:
        print("blocked")
    elif effective <= 0:
        print("paused")
    else:
        full, rem = divmod(total, effective)
        assert full * effective + rem == total
        print(f"allowed: {full} full + {rem} rem")
# Output: allowed: 2 full + 3 rem
# Output: paused
# Output: blocked
# Output: blocked
```

5. **Scientific Debugging Habit:** Never stare at a huge compound boolean expression when it misbehaves — print each clause separately (`print(bin(perms), 0 <= score < 10, batch_size is None)`) to pinpoint the exact gate in two seconds.

---

### 6. Build-It-Yourself Mini-Project Lab

Open the split editor and build an **Access & Quota Evaluator** from this starter blueprint:

```python
read, write = 1, 2
permissions = read | write
score = 7
allowed = bool(permissions & read) and 0 <= score < 10
print(allowed, score // 3, score % 3)
```

- **Level 1 · Core:** Add `admin = 4` (`0b100`). Toggle `write` off with `^=`, grant `admin` with `|=`, and display `bin(permissions)` plus `divmod(score, 3)`.
- **Level 2 · Edge-Case Armor:** Add `quota = 0`, compute `effective_quota` preserving `0` while defaulting `None` to `8`, and write a short-circuit guard `effective_quota and (100 / effective_quota)` that never crashes.
- **Level 3 · Senior Engineer Upgrade:** Check 4 user records in a loop, verify `(a // b) * b + (a % b) == a` on a negative wrap-around clock offset `(1 - 5) % 24`, and report whether all records pass via `all([...])`.

**Repair exercise**

Preserve zero and use 8 only for None.

```python
n = 0
print(n or 8)
```

Expected stdout

```text
0
```
"""


def lessons() -> list[dict]:
    return [
        build_chapter(
            number=1,
            slug="syntax-vars",
            title="First lines, indentation, literals and assignment",
            summary="Read a Python script from the first character, master sticky-note assignment, literals, unpacking, and the walrus operator.",
            body_md=CH01_BODY,
            builtins=[
                {"name": "print", "signature": "print(*objects, sep=' ', end='\\n')", "summary": "Display values with configurable separators and line terminator."},
                {"name": "len", "signature": "len(obj)", "summary": "Count items in a sized container in O(1) time."},
                {"name": "type", "signature": "type(obj)", "summary": "Inspect the exact runtime class of an object or literal."},
                {"name": "int", "signature": "int(text, base=10)", "summary": "Parse an integer string in the selected base or truncate a float."},
                {"name": "str", "signature": "str(obj)", "summary": "Produce a human-readable string representation."},
                {"name": "list", "signature": "list(iterable)", "summary": "Collect items into a new mutable list in order."},
                {"name": "tuple", "signature": "tuple(iterable)", "summary": "Pack items into a new immutable tuple sequence."},
            ],
            starter=(
                'reply = ("assistant", "hello", "world", "stop")\n'
                'role, *words, status = reply\n'
                'if (size := len(words)) > 0:\n'
                '    print(role, size, status)\n'
                '    print(*words)'
            ),
            drill_prompt="Capture all middle numbers in a list.",
            drill_broken="a, mid, z = [1, 2, 3, 4]\nprint(mid)",
            drill_expected="[2, 3]",
            # E2E TEST LOCK: answer indices MUST remain EXACTLY [1, 2, 0, 1, 3]!
            questions=[
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["1", "2", "3", "NameError"],
                    "answer": 1,
                    "explanation": "Python evaluates the entire right-hand tuple (2, x) -> (2, 1) first, then binds x to 2 and y to 1.",
                    "code": "x = 1\nx, y = 2, x\nprint(x)",
                },
                {
                    "kind": "bug",
                    "question": "Which variable name is illegal in Python?",
                    "options": ["_2", "item2", "2items", "Items"],
                    "answer": 2,
                    "explanation": "Identifiers must start with a letter or underscore; a leading digit causes SyntaxError.",
                },
                {
                    "kind": "concept",
                    "question": "What container type does a starred unpack target (*mid) always collect?",
                    "options": ["list", "tuple", "set", "string"],
                    "answer": 0,
                    "explanation": "A starred unpack target always creates a new list, even when zero items are leftover ([]).",
                },
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["4", "True", "False", "0"],
                    "answer": 1,
                    "explanation": "Comparison (>) binds tighter than the walrus operator (:=), so Python computes n := (4 > 2), binding n to True.",
                    "code": "print((n := 4 > 2))",
                },
                {
                    "kind": "bug",
                    "question": "How do you end an indented code suite in Python?",
                    "options": ["end", "}", ";", "dedent"],
                    "answer": 3,
                    "explanation": "Python ends a block by dedenting (returning to an outer indentation level); there is no closing brace or end keyword.",
                },
            ],
        ),
        build_chapter(
            number=2,
            slug="syntax-operators",
            title="Operators, precedence and truth tests",
            summary="Master evaluation order, negative floor division, bitmask flags, chained comparisons, truthiness, and short-circuit guards.",
            body_md=CH02_BODY,
            builtins=[
                {"name": "bool", "signature": "bool(x)", "summary": "Apply Python's truth protocol to classify any object as True or False."},
                {"name": "pow", "signature": "pow(a, b, mod=None)", "summary": "Raise a to power b, with optional fast integer modulus."},
                {"name": "divmod", "signature": "divmod(a, b)", "summary": "Return (a // b, a % b) floor quotient and remainder together."},
                {"name": "bin", "signature": "bin(n)", "summary": "Format an integer with a 0b binary prefix to inspect bit flags."},
                {"name": "abs", "signature": "abs(x)", "summary": "Return the non-negative magnitude of a number."},
                {"name": "any", "signature": "any(iterable)", "summary": "Short-circuit and return True on the first truthy item."},
                {"name": "all", "signature": "all(iterable)", "summary": "Short-circuit and return False on the first falsy item."},
            ],
            starter=(
                "read, write = 1, 2\n"
                "permissions = read | write\n"
                "score = 7\n"
                "allowed = bool(permissions & read) and 0 <= score < 10\n"
                "print(allowed, score // 3, score % 3)"
            ),
            drill_prompt="Preserve zero and use 8 only for None.",
            drill_broken="n = 0\nprint(n or 8)",
            drill_expected="0",
            questions=[
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["-9", "9", "6", "-6"],
                    "answer": 0,
                    "explanation": "Exponentiation (**) binds tighter than unary minus (-), so Python evaluates -(3 ** 2) = -9.",
                    "code": "print(-3**2)",
                },
                {
                    "kind": "predict",
                    "question": "Which value prints?",
                    "options": ["True", "False", "7", "0"],
                    "answer": 2,
                    "explanation": "0 is falsy, so `or` evaluates and returns its right-hand operand directly: 7 (not True).",
                    "code": "print(0 or 7)",
                },
                {
                    "kind": "concept",
                    "question": "Which operator tests object identity (same object in RAM)?",
                    "options": ["==", "is", "in", "!="],
                    "answer": 1,
                    "explanation": "`is` checks whether two sticky notes point to the exact same object (id(a) == id(b)).",
                },
                {
                    "kind": "bug",
                    "question": "Which short-circuit guard safely avoids dividing by zero for integer d?",
                    "options": ["1/d and d", "d or 1/d", "1/d or d", "d and 1/d"],
                    "answer": 3,
                    "explanation": "`d and 1/d` stops immediately and returns 0 when d is 0, never evaluating 1/d.",
                },
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["-2", "-3", "2", "3"],
                    "answer": 1,
                    "explanation": "Python's floor division (//) always rounds downward toward negative infinity: -2.5 floors to -3.",
                    "code": "print(-5 // 2)",
                },
            ],
        ),
    ]
