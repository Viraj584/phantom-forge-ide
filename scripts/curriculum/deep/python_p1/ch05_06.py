"""Deep Python Chapters 5 and 6: Python Data Model, References, Numbers, Unicode & Binary Buffers."""
from . import build_chapter


CH05_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Welcome to **Phase 1: Python's Data Model** — the chapter that turns "I guess it works?" into crystal-clear x-ray vision!

In Python, **EVERYTHING is an object**: integers, strings, lists, functions, even `None` and classes themselves. And every variable name is just a **sticky note (reference)** attached to an object sitting in RAM.

Watch why this single visual explains **mutability** (can an object change in place?) and **aliasing** (two sticky notes pointing at the exact same object!):

- **Immutable objects** (`int`, `float`, `complex`, `bool`, `str`, `tuple`, `frozenset`, `bytes`) are carved in **stone** — never edited in place. Writing `x = x + 1` creates a new object and moves sticky note `x`.
- **Mutable objects** (`list`, `dict`, `set`, `bytearray`) are **whiteboards** — editable in place (`.append()`, `.extend()`). If two sticky notes point to the same whiteboard, **both** see every edit!

Remember why `None` stands apart: `0` is zero, `""` is empty text, `False` is "No", while **`None` means "truly absent"** — and Python keeps **only ONE `None` singleton** for the entire process.

Finally, **hashability**: `hash(obj)` computes a fixed locker-number fingerprint for dicts and sets. If a key mutated after filing, Python could never locate it again! Only immutable hashable objects can be dict keys — even a `tuple` becomes unhashable if it holds a `list`, like `([1, 2],)`!

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Every toy in RAM wears a tiny luggage tag showing its locker number (`id`), what kind of toy it is (`ob_type`), and how many kids are holding strings tied to it (`ob_refcnt`). Drawing on a shared whiteboard changes what every kid sees (mutation), whereas moving your string to a brand-new whiteboard leaves everyone else looking at the old one (rebinding).
>
> - **Toy's Luggage Tag** → **`PyObject Header (id, ob_refcnt, ob_type)`**: Every heap object tracks its address, exact class pointer, and reference count; once `ob_refcnt` hits zero, CPython frees it and may reuse that `id()` later.
> - **Drawing on the Board vs Moving Your String** → **`In-Place Mutation vs Rebinding`**: `.append()` and `+=` mutate a shared mutable object at the same address (visible to all aliases), while `b = b + [2]` allocates a new list and moves only sticky note `b`.
> - **Matching Fingerprints for Twin Values** → **`Hash Invariant & bool Subclassing int`**: Because `bool` inherits from `int`, `1 == True == 1.0`, and Python guarantees that equal objects share the exact same `hash()` (while mutable containers remain unhashable).

#### 2.1 Inside Every CPython Object (`PyObject`)

Every object on Python's heap carries an invisible header alongside its value:

```text
  ┌────────────────────────────────────────────────────────┐
  │ PyObject at address 0x7f10a4 (returned by id(obj))     │
  │   ob_refcnt : 2               <-- how many sticky notes│
  │   ob_type   : <class 'list'>  <-- returned by type(obj)│
  │   payload   : [ ──► int(1) ]                           │
  └────────────────────────────────────────────────────────┘
```

Now compare **in-place mutation** (`b.append(2)` or `b += [2]`) against **rebinding** (`b = b + [2]`):

```text
START:  a = [1]; b = a
  a ───┐
       ▼
  b ───► [ list: 1 ]    (id: A, refcnt=2)

PATH 1 (IN-PLACE MUTATION):  b.append(2)   (or b += [2])
  a ───┐
       ▼
  b ───► [ list: 1, 2 ] (id: A UNCHANGED! Both a and b see [1, 2]!)

PATH 2 (REBINDING):  b = b + [2]
  a ───► [ list: 1 ]    (id: A, untouched!)
  b ───► [ list: 1, 2 ] (id: B, brand-new list! Only sticky note b moved!)
```

#### 2.2 Three Crucial Data-Model Laws

1. **Object Lifetime & `id()` Reuse:** `id(obj)` is guaranteed unique *only among objects alive at the same time*. Once an object's `ob_refcnt` hits `0`, CPython frees its RAM and may hand that exact address to a brand-new object later! Keep both objects alive when comparing IDs.
2. **Inheritance (`bool` IS an `int`!):**
   ```text
     object  ◄───  int  ◄───  bool
   ```
   Because `bool` subclasses `int`, `isinstance(True, int)` is `True`, `True == 1`, and `True + True == 2`! Meanwhile `type(True) is int` is `False` because `type()` checks the *exact* class without subclasses.
3. **The Hash Invariant & Hash Randomization:** Python requires: **if `a == b`, then `hash(a) == hash(b)`** (that's why `hash(1) == hash(True) == hash(1.0)`!). Two *different* objects may occasionally share a hash (**collision**), so dicts always double-check equality. Also, CPython randomizes string hashes per process (`PYTHONHASHSEED`) for security — never save `hash("text")` to disk!

#### Line-by-Line Hand-Trace Table

Trace `history = ["hi"]`, `alias = history`, `snap = history.copy()`, `alias.append("bye")`:

| Step | Line | `history` | `alias` | `snap` | Memory Insight |
| --- | --- | --- | --- | --- | --- |
| 1 | `history = ["hi"]` | `addr A: ["hi"]` | — | — | Allocates list A (`refcnt=1`) |
| 2 | `alias = history` | `addr A` | `addr A` | — | Sticky note copied, NOT list (`refcnt=2`) |
| 3 | `snap = history.copy()` | `addr A` | `addr A` | `addr B: ["hi"]` | Brand-new list B with equal contents (`A != B`) |
| 4 | `alias.append("bye")` | `["hi", "bye"]` | `["hi", "bye"]` | `["hi"]` | Mutated A in place; `history` changed, `snap` stayed safe! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Aliasing vs Rebinding vs `.copy()` with `id()` Proof
Notice the subtle difference between `b = b + [2]` (creates a new list and rebinds `b`) and `b += [2]` (calls `list.__iadd__`, mutating the shared list in place!).

```python
a = [1]
b = a
before_id = id(a)
b.append(2)
print("after append:", a, "| same object?", a is b, "| id unchanged?", id(a) == before_id)

# Rebinding with + allocates a fresh list and moves ONLY sticky note b
b = b + [3]
print("after b = b + [3]: a =", a, "| b =", b, "| same?", a is b)

# Copying decouples the outer list
c = a.copy()
c.append(99)
print("equal values?", a == c, "| original safe:", a)
# Output: after append: [1, 2] | same object? True | id unchanged? True
# Output: after b = b + [3]: a = [1, 2] | b = [1, 2, 3] | same? False
# Output: equal values? False | original safe: [1, 2]
```

**Try This Experiment:** Replace `b = b + [3]` with `b += [3]`. Why does `a` now become `[1, 2, 3]` too?

#### Walkthrough 2 (Subtle Twist): `is None` vs Truthiness & `bool` Inside `int`
Watch how `for x in [None, 0, ""]:` separates true absence (`is None`) from falsy values (`bool(x)`), and how `isinstance(True, int)` catches newcomers who validate numeric inputs!

```python
for x in [None, 0, "", False]:
    print(f"{x!r:<6} -> is None: {str(x is None):<5} | bool(x): {bool(x)}")

print("type(True) is int:      ", type(True) is int)
print("isinstance(True, int):  ", isinstance(True, int))
print("issubclass(bool, int):  ", issubclass(bool, int))

# Clean predicate: accept int (and subclasses) EXCEPT bool!
def is_strict_int(val):
    return isinstance(val, int) and not isinstance(val, bool)

print("strict int 0:", is_strict_int(0), "| strict int False:", is_strict_int(False))
# Output: None   -> is None: True  | bool(x): False
# Output: 0      -> is None: False | bool(x): False
# Output: ''     -> is None: False | bool(x): False
# Output: False  -> is None: False | bool(x): False
# Output: type(True) is int:       False
# Output: isinstance(True, int):   True
# Output: issubclass(bool, int):   True
# Output: strict int 0: True | strict int False: False
```

**Try This Experiment:** Test `isinstance(3.5, int | float)` (Python 3.10+ union syntax). Prefer `isinstance()` over `type(x) == ...` everywhere except when intentionally excluding subclasses.

#### Walkthrough 3 (Subtle Twist): `str()` vs `repr()` — Catching Invisible Bugs
When an LLM prompt fails to match a keyword, 9 times out of 10 there is an invisible `\n`, `\t`, or trailing space hiding at the end! `str()` renders whitespace invisibly; `repr()` exposes every escape sequence clearly.

```python
raw = "hello\tworld\n"
print("--- str() ---")
print(str(raw))
print("--- repr() ---")
print(repr(raw))

# Two strings that LOOK identical via print()!
a, b = "ok", "ok "
print("same via repr?", repr(a), "vs", repr(b), "| equal?", a == b)
# Output: --- str() ---
# Output: hello	world
# Output: 
# Output: --- repr() ---
# Output: 'hello\tworld\n'
# Output: same via repr? 'ok' vs 'ok ' | equal? False
```

**Try This Experiment:** Call `repr("ok\r\n")` (Windows line ending). Notice how `repr()` instantly flags `\r\n` vs `\n`!

#### Walkthrough 4 (Production Pattern): Hashability & Equal Keys Having Equal Hashes
Because `1 == True`, Python guarantees `hash(("model", 1)) == hash(("model", True))`. And notice how a tuple containing a mutable list raises `TypeError: unhashable type: 'list'`.

```python
key_a = ("model", 1)
key_b = ("model", True)
print("keys equal?", key_a == key_b, "| hashes equal?", hash(key_a) == hash(key_b))

for candidate in [(1, 2), "gpt-4", None, ([1],)]:
    try:
        _ = hash(candidate)
        print(f"{candidate!r:<10} -> hashable")
    except TypeError as err:
        print(f"{candidate!r:<10} -> NOT hashable ({err})")
# Output: keys equal? True | hashes equal? True
# Output: (1, 2)     -> hashable
# Output: 'gpt-4'    -> hashable
# Output: None       -> hashable
# Output: ([1],)     -> NOT hashable (unhashable type: 'list')
```

**Try This Experiment:** Replace `([1],)` with `(frozenset([1]),)`. Why does freezing the inner container make the outer tuple hashable?

---

### 4. Side-by-Side Comparisons & Famous Traps

#### Mutable vs Immutable Built-in Types

| Immutable (Safe as dict keys if elements are hashable) | Mutable (Editable in place; UNHASHABLE) |
| --- | --- |
| `int`, `float`, `complex`, `bool`, `NoneType` | `list` |
| `str`, `bytes` | `dict` |
| `tuple` (if all items are hashable), `frozenset` | `set`, `bytearray` |

> **Famous Trap + Official Fix**
> **Trap:** Assigning the return value of an in-place mutator like `xs = xs.append(2)` or `xs = xs.sort()` **erases your entire list and replaces `xs` with `None`!**
>
> ```text
> # BUGGY:
> xs = [1]
> xs = xs.append(2)   # .append() mutates [1] -> [1, 2], then returns None!
> print(xs)           # None  <-- your sticky note now points to None!
>
> RAM BEFORE:  xs ──► [ list: 1 ]
> RAM AFTER:          [ list: 1, 2 ]  (orphaned -> garbage-collected!)
>              xs ──► [ None ]
> ```
>
> **Why:** Python follows *Command-Query Separation*: methods that mutate an object in place (`list.append`, `list.extend`, `list.sort`, `list.reverse`, `dict.update`) intentionally return `None` to remind you they modified the original object!
> **Official Fix:** Call mutators on their own statement line (`xs.append(2)`), never assign their return value.

```python
xs = [3, 1]
xs.append(2)    # mutates in place; do NOT assign!
xs.sort()       # mutates in place; do NOT assign!
print("fixed:", xs)
# Output: fixed: [1, 2, 3]
```

#### Quick Reference · Chapter 5 Built-ins (Official Python 3.13+ Docs)

| Call | What to expect |
| --- | --- |
| `id(obj)` | Unique integer identity (CPython memory address) during `obj`'s lifetime. |
| `type(obj)` | Exact concrete class of `obj` (ignores subclasses). |
| `isinstance(obj, classinfo)` | `True` if `obj` is an instance of class or any subclass (accepts tuple or `A \| B`). |
| `issubclass(cls, classinfo)` | `True` if `cls` is the same class or a subclass of `classinfo`. |
| `hash(obj)` | Integer hash for hashable objects; raises `TypeError` for mutable containers. |
| `str(obj)` | Human-readable text representation. |
| `repr(obj)` | Unambiguous developer diagnostic representation. |
| `bool(obj)` | Truth-value test (`True` or `False`). |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Before filing an order inside a locked cabinet, make sure nobody snuck a "Yes/No" switch (`True`) into the number slot—even though Python treats `True` like `1`—and freeze any erasable list into a sealed card so the cabinet label can never shift.
>
> - **Simple Rule** → **Engineering Invariant**: Reject `bool` explicitly before accepting `int` (while keeping `0` valid via `is None`), never mutate caller `stop_words`, and freeze the key into a hashable `tuple`.
> - **What Breaks First** → **Real Failure Mode**: `isinstance(True, int)` silently accepts booleans as token counts, `if not max_tokens:` wrongly rejects `0`, and placing a raw `list` in a cache key crashes with `TypeError: unhashable type: 'list'`.

**Mini-Problem:** Build a **Cache Key & Metric Validator** for an AI service. Given a `model_name` (string that may have hidden whitespace), a `max_tokens` value (must be a true non-negative `int`, NOT `bool` and NOT `None`), and a list of `stop_words` (mutable `list`), validate everything and produce a **hashable cache key** without mutating the caller's list.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Inputs:* `model_name: str`, `max_tokens: object`, `stop_words: list[str]`.
   - *Output:* A guaranteed-hashable `tuple` `(clean_model, max_tokens, tuple(stop_words))` or a clear rejection message.
   - *Invariant:* Caller's `stop_words` list is NEVER mutated; `hash(result)` ALWAYS succeeds.
2. **Edge-Case Interrogation:**
   - *`max_tokens = True`:* `isinstance(True, int)` is `True`! Must reject `bool` explicitly!
   - *`max_tokens = 0`:* Valid integer (`0` is NOT `None`!) — never test `if not max_tokens:`!
   - *`stop_words` is a `list`:* Cannot hash a list directly → convert to `tuple(stop_words)`.
   - *Hidden whitespace:* `"gpt-4\n"` vs `"gpt-4"` → `.strip()` normalizes and `repr()` logs cleanly.
3. **Plain-English Plan + Hand-Trace Table:**
   Check `isinstance(model_name, str)` and clean → reject `None` / `bool` / non-`int` / `< 0` → freeze `stop_words` as `tuple` → return key.

| `model_name` | `max_tokens` | `stop_words` | Outcome |
| --- | --- | --- | --- |
| `" gpt-4\n"` | `0` | `["END"]` | Valid key: `('gpt-4', 0, ('END',))` |
| `"gpt-4"` | `True` | `[]` | Rejected: `bool is not a valid token count` |
| `"gpt-4"` | `None` | `[]` | Rejected: `missing max_tokens` |

4. **Annotated Clean Runnable Python Code:**

```python
def make_cache_key(model_name, max_tokens, stop_words):
    if not isinstance(model_name, str) or not model_name.strip():
        return None, f"invalid model: {model_name!r}"
    if max_tokens is None:
        return None, "missing max_tokens"
    # Reject bool BEFORE accepting int, because issubclass(bool, int) is True!
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or max_tokens < 0:
        return None, f"invalid max_tokens: {max_tokens!r} ({type(max_tokens).__name__})"

    # Convert mutable list to immutable tuple so the key is guaranteed hashable
    key = (model_name.strip(), max_tokens, tuple(stop_words))
    _ = hash(key)  # verify hashability invariant immediately
    return key, "ok"

stops = ["END"]
for model, limit in [(" gpt-4\n", 0), ("gpt-4", True), ("gpt-4", None)]:
    key, status = make_cache_key(model, limit, stops)
    print(f"{status:<40} -> {key!r}")
# Output: ok                                       -> ('gpt-4', 0, ('END',))
# Output: invalid max_tokens: True (bool)          -> None
# Output: missing max_tokens                       -> None
```

5. **Scientific Debugging Habit:** Whenever shared state mysteriously changes "by itself" in another part of your program, log `id(container)` at creation and at mutation — if the IDs match, you found an unwanted sticky-note alias!

---

### 6. Build-It-Yourself Mini-Project Lab

Open the split editor and build a **Reference & Snapshot Inspector** from this starter blueprint:

```python
history = ["hello"]
alias = history
snapshot = history.copy()
alias.append("reply")
print(history is alias, snapshot == history)
print(repr(snapshot))
```

- **Level 1 · Core:** Print `id(history)`, `id(alias)`, and `id(snapshot)`. Then rebind `alias = alias + ["extra"]` and prove `history is alias` flips from `True` to `False`.
- **Level 2 · Edge-Case Armor:** Write `is_true_int(x)` that accepts `0` and `-5` while rejecting `True`, `False`, `None`, and `"5"`. Test it on all six values and print `repr(x)` next to each verdict.
- **Level 3 · Senior Engineer Upgrade:** Build a small `cache = {}` dictionary that stores LLM responses keyed by `(model, tuple(tags))`, verifying `hash(key)` works, demonstrating that `("m", 1)` and `("m", True)` collide as the SAME key, and safely cloning any returned list so callers cannot corrupt your cache!

**Repair exercise**

Append without losing the list.

```python
xs = [1]
xs = xs.append(2)
print(xs)
```

Expected stdout

```text
[1, 2]
```
"""


CH06_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Computers only store `0`s and `1`s — yet Python lets you calculate trillion-digit integers, measure floating-point scores, display emoji and accented text (`"café"`), and patch raw network packets without wasting memory. How do all four worlds connect?

Think of **two clean layers**:

1. **The Number World (`int`, `float`, `complex`):**
   - **`int` (integers):** Exact whole numbers with **unlimited size** (as big as your RAM allows — Python integers never overflow like C's 32-bit `int`!).
   - **`float` (binary floating-point):** Fast decimal approximations stored in 64 binary bits (IEEE 754). Just like `1/3 = 0.333333...` can never be written finitely in base-10, **`0.1` and `0.2` repeat forever in base-2!** That is why `0.1 + 0.2` is `0.30000000000000004`, not exact `0.3`.
   - **`complex`:** Two floats paired as `real + imag*j` (used in signal processing, physics, and FFTs).
2. **The Text vs Bytes World (`str` vs `bytes` / `bytearray` / `memoryview`):**
   - A **`str`** is a sequence of human **Unicode characters (code points)** — abstract symbols like `'A'` (`U+0041`) or `'é'` (`U+00E9`).
   - A **`bytes`** object is a sequence of raw **8-bit numbers (0 to 255)** — the concrete bytes written to disk or sent over Wi-Fi.
   - **Encoding (`str.encode("utf-8")`)** translates human characters → raw bytes. **Decoding (`bytes.decode("utf-8")`)** translates raw bytes → human characters.
   - **`bytearray`** is a **mutable** byte buffer (editable in place!), and **`memoryview`** is a **glass window** looking directly at an existing buffer so you can slice and edit megabytes of binary data with **zero copying**!

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Think of `"café"` as four story letters where plain English letters fit in one shipping box each, while `'é'` is taller and needs TWO boxes taped together (`0xc3`, `0xa9`)—cut between them and the letter breaks! A `memoryview` is a clear glass window over a shelf of boxes so you can repaint one box without copying the shelf, while a safety latch locks the shelf's length until you step away.
>
> - **Two Boxes Taped Together for One Tall Letter** → **`Unicode Code Points (str) vs Multi-Byte UTF-8 (bytes)`**: `len("café")` counts 4 code points, while `.encode("utf-8")` produces 5 raw bytes (`0..255`) because `'é'` occupies two bytes (`c3 a9`).
> - **Clear Glass Window Over the Shelf** → **`Zero-Copy memoryview Slice`**: Slicing a `memoryview` adjusts a pointer and length without copying bytes, so assigning `tail[0] = 120` mutates the backing `bytearray` directly.
> - **Safety Latch Locking Shelf Length** → **`Buffer Lock & BufferError`**: While a `memoryview` is active, Python blocks resizing the underlying `bytearray` (preventing dangling memory pointers) until `with` exits and calls `.release()`.

#### 2.1 Unicode Code Points vs UTF-8 Multi-Byte Storage

Here is why `len("café")` is `4` characters while `len("café".encode("utf-8"))` is `5` bytes:

```text
HUMAN TEXT (str — 4 Unicode code points):
  Index:      0        1        2        3
  Char:      'c'      'a'      'f'      'é'
  CodePoint: U+0063   U+0061   U+0066   U+00E9
                │        │        │        │
                ▼        ▼        ▼        ▼   .encode("utf-8")
RAW BYTES (bytes — 5 raw integers in 0..255):
  Index:      0        1        2        3        4
  Hex:       0x63     0x61     0x66     0xc3     0xa9
  Decimal:    99       97      102      195      169
                                        └────┬────┘
                                    'é' takes TWO UTF-8 bytes!
```

Look closely at byte index `3` and `4`! Because `'é'` spans **two bytes** (`c3 a9`), slicing `data[:4]` cuts `'é'` right in half and triggers `UnicodeDecodeError` when you try to decode it!

#### 2.2 Zero-Copy `memoryview` Window & Buffer Lock

Normally, slicing `bytes` or `bytearray` allocates a brand-new copy in RAM. Slicing a **`memoryview`** copies **zero bytes** — it simply moves a start pointer and length!

```text
BEFORE:  buf = bytearray(b"ABC")
  RAM Buffer:   [ 65 ('A') | 66 ('B') | 67 ('C') ]
                              ▲          ▲
  tail = memoryview(buf)[1:] ─┴──────────┘   (NO COPY! Points into `buf`!)

EDIT VIA VIEW:  tail[0] = 120 ('x')
  RAM Buffer:   [ 65 ('A') | 120 ('x') | 67 ('C') ]
  `buf` immediately becomes bytearray(b"AxC")!

AFTER `with` EXIT:  tail.release() runs automatically -> `buf.append(33)` now allowed!
```

Why must you use `with memoryview(buf) as view:` before calling `buf.append(...)`? Because while an active view points into `buf`'s memory address, resizing `buf` could relocate it in RAM and leave the view dangling — so Python protects you with `BufferError` until the view is released!

#### Line-by-Line Hand-Trace Table

Trace `buf = bytearray(b"ABC")`, `snap = bytes(buf)`, `with memoryview(buf)[1:] as tail: tail[0] = 120`, `buf.append(33)`:

| Step | Line | `buf` | `snap` | Why |
| --- | --- | --- | --- | --- |
| 1 | `buf = bytearray(b"ABC")` | `[65, 66, 67]` | — | Allocates mutable 3-byte buffer |
| 2 | `snap = bytes(buf)` | `[65, 66, 67]` | `b"ABC"` | Creates independent immutable snapshot copy |
| 3 | `tail = memoryview(buf)[1:]` | `[65, 66, 67]` (locked) | `b"ABC"` | Zero-copy window over indices 1..2; locks `buf` length |
| 4 | `tail[0] = 120` | `[65, 120, 67]` (`AxC`) | `b"ABC"` | Writes directly into `buf[1]`; `snap` untouched |
| 5 | Exit `with` → `buf.append(33)` | `[65, 120, 67, 33]` (`AxC!`) | `b"ABC"` | View released → resize succeeds! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Parsing Bases, Float Truncation, Complex & IEEE 754
Passing `base=0` to `int()` tells Python to auto-detect `0b`, `0o`, or `0x` prefixes! Notice also that `int(-2.9)` truncates **toward zero** (`-2`), unlike floor division, and `bool("0")` is `True` because `"0"` is a non-empty string!

```python
import math

print("base=0:", int("0xff", 0), int("0b1010", 0), "| truncate:", int(-2.9))
print("bool('0'):", bool("0"), "| int(False):", int(False))

z = complex(3, 4)
print("complex:", z.real, z.imag, "| magnitude:", abs(z))
print("0.1 + 0.2 == 0.3:", 0.1 + 0.2 == 0.3)
print("math.isclose:    ", math.isclose(0.1 + 0.2, 0.3))
# Output: base=0: 255 10 | truncate: -2
# Output: bool('0'): True | int(False): 0
# Output: complex: 3.0 4.0 | magnitude: 5.0
# Output: 0.1 + 0.2 == 0.3: False
# Output: math.isclose:     True
```

**Try This Experiment:** Compare `type(abs(-4))` (`int`) with `type(abs(4j))` (`float`). And check `0.1 + 0.2` via `repr()` to see the exact binary rounding tail!

#### Walkthrough 2 (Subtle Twist): Batch Math, Banker's Rounding & Modular `pow`
Python's `round()` uses **round-half-to-even (Banker's Rounding)**: exact `.5` ties round to the nearest **even** integer (`round(2.5) == 2`, `round(3.5) == 4`) so statistical totals don't drift upward! And watch `round(2.675, 2)` give `2.67` because binary float `2.675` is actually `2.67499999999999982...` in RAM! (Use `decimal.Decimal` for exact money.)

```python
sizes = [3, 5, 9]
print("min/max/sum:", min(sizes), max(sizes), sum(sizes))
print("batches of 4:", divmod(sum(sizes), 4))

print("banker's ties:", round(2.5), round(3.5))
print("binary float round(2.675, 2):", round(2.675, 2))
print("fast modular pow (2^5 mod 7):", pow(2, 5, 7))
print("safe max on empty:", max([], default=None))
# Output: min/max/sum: 3 9 17
# Output: batches of 4: (4, 1)
# Output: banker's ties: 2 4
# Output: binary float round(2.675, 2): 2.67
# Output: fast modular pow (2^5 mod 7): 4
# Output: safe max on empty: None
```

**Try This Experiment:** Compare `max(["cat", "elephant", "ox"], key=len)` — notice `key=len` compares lengths while returning the original winning string `"elephant"`!

#### Walkthrough 3 (Subtle Twist): Code Points (`ord`/`chr`), Bases & UTF-8 Bytes
Remember one golden rule about indexing `bytes`: **`data[0]` returns an `int` (0..255)**, whereas a slice **`data[0:1]` returns a 1-byte `bytes` object**!

```python
n = ord("A")
print("A ->", n, chr(n), bin(n), oct(n), hex(n))

text = "é"
data = text.encode("utf-8")
print("chars:", len(text), "| bytes:", len(data))
print("data[0] (int):", data[0], "| data[0:1] (bytes):", data[0:1], "| hex:", data.hex())
print("decoded back:", data.decode("utf-8"))
# Output: A -> 65 A 0b1000001 0o101 0x41
# Output: chars: 1 | bytes: 2
# Output: data[0] (int): 195 | data[0:1] (bytes): b'\xc3' | hex: c3a9
# Output: decoded back: é
```

**Try This Experiment:** Encode `"🚀"` in UTF-8 and check `len("🚀")` (`1`) vs `len("🚀".encode("utf-8"))` (`4`). Never assume 1 character == 1 byte!

#### Walkthrough 4 (Production Pattern): `bytearray` Mutation, Immutable Snapshot & `memoryview`
Use `with memoryview(...)` so the buffer lock always releases cleanly, allowing subsequent `.append()` resizing without `BufferError`.

```python
buf = bytearray(b"ABC")
snapshot = bytes(buf)          # frozen copy before edits
buf[0] = ord("Z")
print("snapshot:", snapshot, "| edited buf:", buf.decode("ascii"))

buf2 = bytearray(b"ABC")
with memoryview(buf2)[1:] as tail:
    tail[0] = ord("x")         # zero-copy write directly into buf2[1]!
buf2.append(ord("!"))          # safe now that view is released
print("after view + append:", buf2.decode("ascii"))
# Output: snapshot: b'ABC' | edited buf: ZBC
# Output: after view + append: AxC!
```

**Try This Experiment:** Change `tail[0] = ord("x")` to `tail[1] = ord("x")`. Which index of `buf2` changed?

---

### 4. Side-by-Side Comparisons & Famous Traps

| Type | Mutable? | Element Type on Indexing `x[0]` | Primary Job |
| --- | --- | --- | --- |
| `str` | No | 1-char `str` (`"A"`) | Human Unicode text |
| `bytes` | No | `int` in `0..255` (`65`) | Immutable binary wire/file data |
| `bytearray` | Yes | `int` in `0..255` (`65`) | In-place binary buffer editing |
| `memoryview` | Depends on target | `int` in `0..255` (`65`) | Zero-copy slice window over a buffer |

> **Famous Trap + Official Fix**
> **Trap:** Passing a single integer to `bytes(65)` does **NOT** create one byte with value `65` (`b'A'`) — it allocates **65 zero bytes** (`b'\x00\x00...'`)!
>
> ```text
> # BUGGY:
> data = bytes(65)
> print(len(data))    # 65  (65 null zero bytes b'\x00' * 65!)
>
> # WHY: bytes(n) takes an integer LENGTH to zero-fill, whereas
> # bytes([65]) takes an ITERABLE of byte values (0..255)!
> ```
>
> **Official Fix:** Wrap single byte values in a list/tuple `bytes([65])` → `b'A'`, or encode text directly with `"A".encode("utf-8")` (or `str(65).encode()` for ASCII digits `"65"`).

```python
print("bytes(3)       ->", bytes(3),       "| len =", len(bytes(3)))
print("bytes([65])    ->", bytes([65]),    "| decoded =", bytes([65]).decode())
print("str(65).encode ->", str(65).encode())
# Output: bytes(3)       -> b'\x00\x00\x00' | len = 3
# Output: bytes([65])    -> b'A' | decoded = A
# Output: str(65).encode -> b'65'
```

#### Quick Reference · Chapter 6 Built-ins (Official Python 3.13+ Docs)

| Call | What to expect |
| --- | --- |
| `int(text, base=10)` | Parse integer in given radix (`base=0` auto-detects `0b`/`0o`/`0x`). |
| `float(x)` | Convert number or numeric text to IEEE 754 binary64 float. |
| `complex(real, imag=0)` | Build a complex number; use `abs(z)` for magnitude. |
| `round(number, ndigits=None)` | Round with round-half-to-even (Banker's Rounding). |
| `pow(base, exp, mod=None)` | Fast exponentiation, supporting modular arithmetic `(base**exp) % mod`. |
| `divmod(a, b)` | Return `(a // b, a % b)` batch quotient and remainder together. |
| `ord(c)` / `chr(i)` | Map 1 Unicode character ↔ integer code point (`0..0x10ffff`). |
| `bytes(source)` | Construct immutable binary sequence (`bytes([n])` for one byte!). |
| `bytearray(source)` | Construct mutable binary buffer editable in place. |
| `memoryview(obj)` | Zero-copy view exposing an object's raw memory buffer. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Before stamping the first letter of a shipping box into a capital letter, first check that the box isn't empty AND verify its first byte is a plain lowercase `'a'`–`'z'`—not the front half of a two-byte special character like `'é'`.
>
> - **Simple Rule** → **Engineering Invariant**: Maintain `full * batch_size + rem == len(messages)`, always release `memoryview` via `with`, and guard `view.nbytes > 0` plus `ord('a') <= view[0] <= ord('z')` before subtracting `32`.
> - **What Breaks First** → **Real Failure Mode**: Indexing an empty buffer raises `IndexError`, and subtracting `32` from a non-ASCII UTF-8 lead byte (`0xc3 = 195` in `"élan"`) corrupts the multi-byte sequence and triggers `UnicodeDecodeError`.

**Mini-Problem:** Build a **UTF-8 Payload Framer & Batch Budgeter**. Given a list of message strings and a fixed `batch_size`, compute how many full batches + leftover items exist, encode each message into a mutable UTF-8 `bytearray`, uppercase its ASCII prefix byte in-place via `memoryview` (zero-copy!), and report both character length and exact wire byte length.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Inputs:* `messages: list[str]`, `batch_size: int` (`> 0`).
   - *Output:* Batch summary `(full, rem)` plus each message's char count, wire byte count, and patched UTF-8 text.
   - *Invariant:* `full * batch_size + rem == len(messages)`; `memoryview` is always released via `with` before any buffer resize; multi-byte trailing characters (`é`) are never split mid-sequence!
2. **Edge-Case Interrogation:**
   - *Empty message `""`:* `len(buf) == 0` → indexing `view[0]` would raise `IndexError`! Guard `view.nbytes > 0`.
   - *First byte is non-ASCII (`>= 128`, e.g. `"é"` starts with `0xc3 = 195`):* Subtracting `32` to uppercase ASCII would corrupt UTF-8! Only uppercase when `ord('a') <= view[0] <= ord('z')`.
   - *Empty `messages` list:* `divmod(0, batch_size)` cleanly gives `(0, 0)`.
3. **Plain-English Plan + Hand-Trace Table:**
   Validate `batch_size > 0` → `divmod(len(messages), batch_size)` → encode each string to `bytearray` → inside `with memoryview(buf)`, check `view.nbytes > 0` and ASCII lowercase range → patch `view[0]` → decode cleanly.

| Input | `len(str)` | `nbytes` | First Byte | Patched? | Decoded Result |
| --- | --- | --- | --- | --- | --- |
| `"café"` | `4` | `5` | `99` (`'c'`) | Yes → `67` (`'C'`) | `"Café"` |
| `"élan"` | `4` | `5` | `195` (`0xc3`) | No (non-ASCII lead) | `"élan"` |
| `""` | `0` | `0` | — | Skipped safely | `""` |

4. **Annotated Clean Runnable Python Code:**

```python
messages = ["café", "élan", ""]
batch_size = 2

full, rem = divmod(len(messages), batch_size)
assert full * batch_size + rem == len(messages)
print(f"batches: {full} full + {rem} rem")

for msg in messages:
    buf = bytearray(msg, "utf-8")
    with memoryview(buf) as view:
        # Guard empty buffer AND ensure byte 0 is lowercase ASCII ('a'..'z')
        if view.nbytes > 0 and ord("a") <= view[0] <= ord("z"):
            view[0] -= 32  # zero-copy ASCII uppercase in place!
        byte_len = view.nbytes
    print(f"chars={len(msg)} bytes={byte_len} -> {buf.decode('utf-8')!r}")
# Output: batches: 1 full + 1 rem
# Output: chars=4 bytes=5 -> 'Café'
# Output: chars=4 bytes=5 -> 'élan'
# Output: chars=0 bytes=0 -> ''
```

5. **Scientific Debugging Habit:** Whenever text looks garbled (`Ã©` instead of `é`) or crashes with `UnicodeDecodeError`, print `data.hex()` and `len(data)` right away — inspecting exact hex bytes exposes encoding mismatches immediately.

---

### 6. Build-It-Yourself Mini-Project Lab

Open the split editor and build a **Zero-Copy UTF-8 Message Patcher** from this starter blueprint:

```python
message = bytearray("café", "utf-8")
with memoryview(message) as view:
    view[0] = ord("C")
    print(view.nbytes, view.hex())
print(message.decode())
```

- **Level 1 · Core:** Take an immutable `before = bytes(message)` snapshot BEFORE patching, change `message[0]` via `memoryview`, and prove `before.decode()` stays `"café"` while `message.decode()` becomes `"Café"`.
- **Level 2 · Edge-Case Armor:** Parse a hex byte string like `"0x21"` (`!`) using `int("0x21", 0)`, append it to `message` *after* exiting the `with memoryview(...)` block, and verify `divmod(len(message), 2)` computes whole 2-byte frames + remainder.
- **Level 3 · Senior Engineer Upgrade:** Handle an input list `["café", "naïve", "🚀go", ""]` safely — never corrupting multi-byte UTF-8 leading bytes (`>= 128`), comparing exact float cost sums using `math.isclose()`, and displaying a clean table of `(chars, bytes, hex)`.

**Repair exercise**

Construct a single byte with value 65.

```python
data = bytes(65)
print(data.decode())
```

Expected stdout

```text
A
```
"""


def lessons() -> list[dict]:
    return [
        build_chapter(
            number=5,
            slug="data-model",
            title="Sticky-note references and the Python data model",
            summary="Draw CPython object graphs, master aliasing vs rebinding, None vs falsiness, type vs isinstance, repr vs str, and hashability.",
            body_md=CH05_BODY,
            builtins=[
                {"name": "id", "signature": "id(obj)", "summary": "Inspect an object's unique identity during its lifetime."},
                {"name": "type", "signature": "type(obj)", "summary": "Read the exact concrete class of an object."},
                {"name": "isinstance", "signature": "isinstance(obj, classinfo)", "summary": "Check class membership including derived subclasses."},
                {"name": "issubclass", "signature": "issubclass(cls, classinfo)", "summary": "Check whether one class inherits from (or equals) another."},
                {"name": "hash", "signature": "hash(obj)", "summary": "Compute the integer hash used by dict and set lookups."},
                {"name": "str", "signature": "str(obj)", "summary": "Produce a human-readable string representation."},
                {"name": "repr", "signature": "repr(obj)", "summary": "Produce a diagnostic representation exposing quotes and escapes."},
                {"name": "bool", "signature": "bool(obj)", "summary": "Evaluate truthiness via Python's truth protocol."},
            ],
            starter=(
                'history = ["hello"]\n'
                'alias = history\n'
                'snapshot = history.copy()\n'
                'alias.append("reply")\n'
                'print(history is alias, snapshot == history)\n'
                'print(repr(snapshot))'
            ),
            drill_prompt="Append without losing the list.",
            drill_broken="xs = [1]\nxs = xs.append(2)\nprint(xs)",
            drill_expected="[1, 2]",
            questions=[
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["True", "False", "1", "Error"],
                    "answer": 1,
                    "explanation": "Each `[]` literal allocates a distinct list object in RAM, so `[] is []` is False (though `[] == []` is True).",
                    "code": "print([] is [])",
                },
                {
                    "kind": "concept",
                    "question": "Which test isolates true absence (`None`) without catching `0` or `''`?",
                    "options": ["not x", "x == 0", "x is None", "bool(x)"],
                    "answer": 2,
                    "explanation": "`None` is a unique singleton object; `x is None` matches only `None` and never confuses it with `0`, `False`, or `''`.",
                },
                {
                    "kind": "bug",
                    "question": "Which candidate dictionary key raises `TypeError` when hashed?",
                    "options": ["(1,)", "'a'", "None", "([], )"],
                    "answer": 3,
                    "explanation": "A tuple is only hashable if every element inside it is hashable; the inner list `[]` makes `([],)` unhashable.",
                },
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["True", "False", "int", "Error"],
                    "answer": 0,
                    "explanation": "In Python, `bool` is a subclass of `int`, so `isinstance(False, int)` returns True.",
                    "code": "print(isinstance(False, int))",
                },
                {
                    "kind": "concept",
                    "question": "When may CPython reuse an integer ID returned earlier by `id()`?",
                    "options": ["On mutation", "After object death", "At each call", "During equality"],
                    "answer": 1,
                    "explanation": "Object IDs are unique across simultaneously living objects; once an object is freed, its address may be reused.",
                },
            ],
        ),
        build_chapter(
            number=6,
            slug="numbers-bytes",
            title="Numbers, code points and binary buffers",
            summary="Master arbitrary-precision ints, IEEE 754 floats, Banker's rounding, Unicode vs UTF-8 bytes, bytearray, and zero-copy memoryview.",
            body_md=CH06_BODY,
            builtins=[
                {"name": "int", "signature": "int(text, base=10)", "summary": "Parse an integer in a specified radix (0 auto-detects prefix)."},
                {"name": "float", "signature": "float(x)", "summary": "Convert a number or parse floating-point text."},
                {"name": "round", "signature": "round(number, ndigits=None)", "summary": "Round using round-half-to-even (Banker's Rounding)."},
                {"name": "divmod", "signature": "divmod(a, b)", "summary": "Return (a // b, a % b) floor quotient and remainder together."},
                {"name": "ord", "signature": "ord(c)", "summary": "Return the integer Unicode code point of a single character."},
                {"name": "bytes", "signature": "bytes(source)", "summary": "Build immutable binary data (bytes([n]) for a single byte value)."},
                {"name": "bytearray", "signature": "bytearray(source)", "summary": "Build a mutable byte buffer editable in place."},
                {"name": "memoryview", "signature": "memoryview(obj)", "summary": "Expose an existing buffer with zero-copy slicing."},
            ],
            starter=(
                'message = bytearray("café", "utf-8")\n'
                'with memoryview(message) as view:\n'
                '    view[0] = ord("C")\n'
                '    print(view.nbytes, view.hex())\n'
                'print(message.decode())'
            ),
            drill_prompt="Construct a single byte with value 65.",
            drill_broken="data = bytes(65)\nprint(data.decode())",
            drill_expected="A",
            questions=[
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["3", "2", "2.5", "Error"],
                    "answer": 1,
                    "explanation": "Python's `round()` uses round-half-to-even (Banker's Rounding), so exact 2.5 rounds to even 2.",
                    "code": "print(round(2.5))",
                },
                {
                    "kind": "concept",
                    "question": "Which binary/text type supports direct in-place byte edits like `buf[0] = 65`?",
                    "options": ["bytes", "str", "bytearray", "tuple"],
                    "answer": 2,
                    "explanation": "`bytearray` is mutable and permits replacing individual bytes and slices in place.",
                },
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["65", "A", "b'A'", "1"],
                    "answer": 0,
                    "explanation": "Indexing a single position of a `bytes` object returns an integer in 0..255 (ASCII 'A' is 65).",
                    "code": "print(b'A'[0])",
                },
                {
                    "kind": "bug",
                    "question": "Which call raises `TypeError`?",
                    "options": ["ord('A')", "chr(65)", "bin(8)", "ord('ab')"],
                    "answer": 3,
                    "explanation": "`ord()` requires a string of length 1 (a single Unicode character); `'ab'` has length 2.",
                },
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["7", "5.0", "25", "1"],
                    "answer": 1,
                    "explanation": "The magnitude of complex number 3 + 4j is sqrt(3^2 + 4^2) = 5.0.",
                    "code": "print(abs(3+4j))",
                },
            ],
        ),
    ]
