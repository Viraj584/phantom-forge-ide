"""Deep Python Chapters 9 and 10: Comprehensions, Generators, String Toolkit & Iteration Built-ins."""
from . import build_chapter


CH09_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Real-world data is **messy**: stray spaces, mixed case, noisy prefixes (`"id:a-b!"`), and millions of rows. Python gives you three superpowers to tame all of it cleanly:

1. **Comprehensions (`[...]`, `{...}`, `{k: v ...}`):** A one-line **assembly line** — read items, optionally drop unwanted ones with a trailing `if`, transform survivors, and collect into a `list`, `set`, or `dict`.
2. **Generator Expressions (`(x * 2 for x in data)`):** Swap `[...]` for `(...)` and the assembly line becomes **lazy (on-demand)** — computing one item at a time in tiny O(1) RAM instead of allocating a giant list!
3. **The Immutable `str` Toolkit:** Every string is an immutable Unicode sequence; every method (`.strip()`, `.casefold()`, `.removeprefix()`) returns a **new string**, so always save its return value.

Two shortcuts save hours: start reading a comprehension at `for`, and remember **trailing `if`** *drops items* (shorter output) while **leading `a if cond else b`** *replaces values* (same length!).

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A list comprehension bakes an entire tray of 100 cookies up front and fills the counter, whereas a generator expression is a tiny dough dispenser that squeezes out ONE cookie only when you ask—and once empty, it stays empty forever! Even wilder: if someone swaps the spice jar (`factor`) before you squeeze, the dispenser uses the *new* spice, not the old one.
>
> - **Full Cookie Tray vs One-at-a-Time Tube** → **`Eager List Comprehension vs Lazy Generator Expression`**: `[...]` allocates every item immediately for reuse, while `(...)` holds a tiny paused generator (~200 bytes) that yields one item per `next()` and exhausts after one pass.
> - **Swapping the Spice Jar Before Squeezing** → **`Late Binding in Generators`**: Only the outermost iterable evaluates at creation; outer variables like `factor` are looked up later when values are actually pulled.
> - **Gluing Strips Once vs Re-Copying Each Time** → **`str.join()` O(n) Allocation vs Repeated `+=`**: Because strings are immutable, repeated `+=` copies prefixes up to O(n²), whereas `sep.join(parts)` allocates once in O(n).

#### 2.1 Eager List Comprehension vs Lazy Generator Expression in RAM

Watch the huge memory difference between `[...]` and `(...)`:

```text
EAGER LIST COMPREHENSION:   [len(s) for s in ["a", "abc", ""]]
  1. Allocates full list in RAM IMMEDIATELY:   [ 1, 3, 0 ]
  2. Can be indexed, measured with len(), and looped over MANY times.

LAZY GENERATOR EXPRESSION:  lengths = (len(s) for s in ["a", "abc", ""])
  At creation:
    lengths ──► [ Generator Object (~200 bytes!) ]
                  ├─ iterator cursor on ["a", "abc", ""]  (evaluated NOW!)
                  └─ bytecode for `len(s)`                (PAUSED!)

  next(lengths)  ──► wakes up -> computes len("a") = 1 -> PAUSES!
  list(lengths)  ──► drains remaining -> [3, 0] -> EXHAUSTED!
  list(lengths)  ──► []   (one-pass only — empty forever!)
```

Three CPython mechanics every engineer knows:
1. **Isolated Scope:** Comprehension loop variables stay **local** — `[w for w in words]` never overwrites an outer `w`.
2. **Late Binding in Generators:** Only the outermost iterable evaluates immediately; outer names like `factor` inside `(n * factor for n in range(3))` are read **when pulled later**!
3. **`"".join(parts)` vs `+=`:** Repeated `out += chunk` copies immutable strings repeatedly (up to O(n²)); `sep.join(parts)` allocates once in O(n) time!

#### Line-by-Line Hand-Trace Table

Trace `factor = 2`, `values = (n * factor for n in range(3))`, `factor = 5`, `total = sum(values)`:

| Step | Line | `factor` | `values` State | Result / Insight |
| --- | --- | --- | --- | --- |
| 1 | `factor = 2` | `2` | — | Sticky note `factor` points to `2` |
| 2 | `values = (n * factor for n in range(3))` | `2` | Generator paused on `iter(range(3))` | `range(3)` evaluated NOW; `n * factor` has NOT run yet! |
| 3 | `factor = 5` | `5` | Still paused | `factor` moved to `5` before generator pulled anything |
| 4 | `sum(values)` | `5` | Pulls `0*5`, `1*5`, `2*5` → exhausted | Yields `0 + 5 + 10 = 15` (NOT `6`!) |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): List, Set, Dict & Nested Comprehensions
Notice the order of nested `for` clauses matches regular nested `for` loops from outer to inner (`for row in rows:` then `for w in row:`), and in a dict comprehension, duplicate keys keep the **last** assigned value.

```python
words = ["Hi", "", "Hi", "OK"]
clean = [w.lower() for w in words if w]                      # drops ""
replaced = [w.lower() if w else "-" for w in words]          # keeps length 4!
unique = {w.lower() for w in words if w}                     # set deduplicates
print("clean:", clean, "| replaced:", replaced)
print("unique:", sorted(unique))

rows = [["a", "b"], ["a"]]
flat = [w for row in rows for w in row]
last_index = {w: i for i, w in enumerate(flat)}              # 'a' updated to 2
print("flat:", flat, "| last_index:", last_index)
# Output: clean: ['hi', 'hi', 'ok'] | replaced: ['hi', '-', 'hi', 'ok']
# Output: unique: ['hi', 'ok']
# Output: flat: ['a', 'b', 'a'] | last_index: {'a': 2, 'b': 1}
```

**Try This Experiment:** Check if `w` exists after the comprehension — Python keeps comprehension targets cleanly isolated so they don't pollute your surrounding variables!

#### Walkthrough 2 (Subtle Twist): One-Pass Generator Exhaustion & Late Binding
You can pass a generator expression straight into `sum(...)` or `any(...)` without double parentheses (`sum(n * n for n in range(4))`). Just remember: once consumed, a generator is permanently empty!

```python
lengths = (len(s) for s in ["a", "abc", ""])
print("first:", next(lengths))
print("rest: ", list(lengths), "| second pass:", list(lengths))

# Late binding: generator reads `factor` WHEN CONSUMED, not at creation!
factor = 2
lazy_vals = (n * factor for n in range(3))
eager_vals = [n * factor for n in range(3)]
factor = 5
print("lazy sum (factor=5): ", sum(lazy_vals))
print("eager sum (factor=2):", sum(eager_vals))
# Output: first: 1
# Output: rest:  [3, 0] | second pass: []
# Output: lazy sum (factor=5):  15
# Output: eager sum (factor=2): 6
```

**Try This Experiment:** Why did `eager_vals` sum to `6` while `lazy_vals` summed to `15`? Because `[...]` computed all values immediately while `factor` was still `2`!

#### Walkthrough 3 (Subtle Twist): Splitting, Partitioning, Searching & Translating Strings
Key tools from official Python 3.13 docs: `partition(":")` always returns a safe 3-tuple `(before, sep, after)`; `split()` collapses whitespace while `split(",")` preserves empty fields; `find()` returns `-1` (`index()` raises `ValueError`); `removeprefix()`/`removesuffix()` cut ONE exact match; `str.maketrans()` + `.translate()` swaps/deletes multiple characters in one C-speed pass.

```python
line = "role: a:b"
key, sep, value = line.partition(":")
print("partition:", key, "|", value.strip())
print("join/split:", "|".join("a,,b".split(",")), "| maxsplit:", "a:b:c".rsplit(":", 1))

table = str.maketrans({"-": "_", "!": None})  # replace '-' -> '_', delete '!'
cleaned = "id:a-b!".removeprefix("id:").translate(table)
print("cleaned:", cleaned, "| find 'x':", cleaned.find("x"), "| count '_':", cleaned.count("_"))
print("tuple startswith:", cleaned.startswith(("a_", "b_")))
# Output: partition: role | a:b
# Output: join/split: a||b | maxsplit: ['a:b', 'c']
# Output: cleaned: a_b | find 'x': -1 | count '_': 1
# Output: tuple startswith: True
```

**Try This Experiment:** Run `"no_colon".partition(":")` and `"role: a:b".rpartition(":")`. Notice how `partition` splits on the FIRST match while `rpartition` splits on the LAST!

#### Walkthrough 4 (Production Pattern): Unicode Casefolding, Digit Classification & Formatting
Use `.casefold()` for international caseless matching (`"Straße"` → `"strasse"`). Know `isdecimal()` (`"2"`) ⊂ `isdigit()` (adds `"²"`) ⊂ `isnumeric()` (adds `"½"`), all `False` on `""`, while `"".isascii()` is `True`. Pair `isidentifier()` with `keyword.iskeyword()` to reject reserved words like `"class"`.

```python
import keyword

print("casefold:", "Straße".casefold(), "| lower:", "Straße".lower())
print("² -> dec/dig/num:", "²".isdecimal(), "²".isdigit(), "²".isnumeric())
print("½ -> dec/dig/num:", "½".isdecimal(), "½".isdigit(), "½".isnumeric())
print("class valid var?:", "class".isidentifier(), "is keyword?", keyword.iskeyword("class"))
print("empty isascii:", "".isascii(), "| printable:", "hi\n".isprintable())

fields = {"n": 7}
print("format_map:", "{n:03d}".format_map(fields))
print("zfill & center:", "-7".zfill(4), "ok".center(6, "."), "| encode:", "x".encode())
# Output: casefold: strasse | lower: straße
# Output: ² -> dec/dig/num: False True True
# Output: ½ -> dec/dig/num: False False True
# Output: class valid var?: True is keyword? True
# Output: empty isascii: True | printable: False
# Output: format_map: 007
# Output: zfill & center: -007 ..ok.. | encode: b'x'
```

**Try This Experiment:** Test `int("²")` vs `int("2")`. Only `isdecimal()` characters (plus whitespace/sign) are safe inputs to `int()` — `"²"` is a digit, NOT a decimal digit, so `int("²")` raises `ValueError`!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Method A | Method B | Crucial Difference |
| --- | --- | --- |
| `s.strip("ab")` | `s.removeprefix("ab")` | `strip` removes ANY run of `'a'` or `'b'` characters from both ends; `removeprefix` removes ONE exact `"ab"` prefix |
| `s.find("x")` | `s.index("x")` | `find` returns `-1` when missing; `index` raises `ValueError` |
| `s.lower()` | `s.casefold()` | `casefold` performs full Unicode caseless normalization (`"ß"` → `"ss"`) |
| `[f(x) for x in xs]` | `(f(x) for x in xs)` | List comp allocates everything eagerly; generator computes one item lazily |

> **Famous Trap + Official Fix**
> **Trap:** Using `.lstrip("ab")` or `.strip("ab")` thinking it removes the literal prefix `"ab"`! It actually treats `"ab"` as a **set of characters** (`{'a', 'b'}`) and eats EVERY `'a'` and `'b'` it encounters!
>
> ```text
> # BUGGY:
> print("ababcat".lstrip("ab"))      # "cat"    <-- ATE BOTH "ab"s!
> print("banana.py".rstrip(".py"))   # "banana" <-- Wait: try "happy.py".rstrip(".py") -> "ha"!!
> ```
>
> **Why:** `strip`/`lstrip`/`rstrip` strip *any* character present in the argument string until hitting a character outside that set — `"happy.py".rstrip(".py")` strips `'y'`, `'p'`, `'.'`, `'y'`, `'p'`, `'p'` right off `"happy"` leaving `"ha"`!
> **Official Fix:** Always use **`.removeprefix(...)`** and **`.removesuffix(...)`** (Python 3.9+) when removing a literal prefix or file extension!

```python
print("buggy rstrip:      ", "happy.py".rstrip(".py"))
print("fixed removesuffix:", "happy.py".removesuffix(".py"))
print("fixed removeprefix:", "ababcat".removeprefix("ab"))
# Output: buggy rstrip:       ha
# Output: fixed removesuffix: happy
# Output: fixed removeprefix: abcat
```

#### Quick Reference · Chapter 9 Built-ins (Official Python 3.13+ Docs)

| Call | What to expect |
| --- | --- |
| `str(obj)` | Convert an object to immutable Unicode text. |
| `list(iterable)` | Eagerly materialize a generator or iterable into a `list`. |
| `set(iterable)` | Collect unique hashable items. |
| `dict(iterable)` | Construct a mapping from `(key, value)` pairs. |
| `enumerate(iterable, start=0)` | Generate `(index, item)` pairs for dict/list comprehensions. |
| `next(iterator, default)` | Pull one value lazily from a generator expression. |
| `sum(iterable, start=0)` | Consume a numeric generator in O(1) extra memory. |
| `len(text)` | Count Unicode code points in a string. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Clean each messy name badge in a strict order—trim spaces, lowercase international letters like `'ß'`, peel off *one* `"tag:"` sticker, trim again, drop blanks—and tally them in ONE walk past the table instead of recounting the whole pile for every name.
>
> - **Simple Rule** → **Engineering Invariant**: Normalize via `.strip().casefold().removeprefix("tag:").strip()`, filter blanks after stripping, and count in a single O(n) dict pass with zero empty keys.
> - **What Breaks First** → **Real Failure Mode**: `.lstrip("tag:")` strips matching characters out of the tag body itself, `.lower()` fails to merge `"Straße"` with `"strasse"`, and `clean.count(x)` inside a comprehension degrades to O(n²).

**Mini-Problem:** Build a **Messy Tag Normalizer & Frequency Counter** for strings like `[" tag:QA ", "tag:qa", "  ", "tag:Straße", "TAG:strasse", "Dev"]`: strip spaces, remove one optional `"tag:"` prefix case-insensitively, casefold Unicode, drop blanks, count in O(n) time, and join deterministically.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Input:* `raw_tags: list[str]`. *Output:* Sorted `dict[str, int]` + `", ".join(...)` summary.
   - *Invariant:* Zero empty keys; `"tag:tag:qa"` strips ONLY ONE `"tag:"`; O(n) single-pass counting (no `clean.count(s)` loop!).
2. **Edge-Case Interrogation:**
   - Whitespace `"   "` → filter AFTER `.strip()`. Uppercase `"TAG:"` → `.casefold()` BEFORE `.removeprefix("tag:")`. Bare `"tag:  "` → strip again & drop! `"Straße"` vs `"strasse"` → merged by `.casefold()`.
3. **Plain-English Plan + Hand-Trace Table:**
   Lazy generator cleans & drops empties → single-pass dict tally → sorted dict + `", ".join(...)`.

| Raw Input | `.strip().casefold()` | `.removeprefix("tag:").strip()` | Kept? |
| --- | --- | --- | --- |
| `" tag:QA "` | `"tag:qa"` | `"qa"` | Yes |
| `"tag:Straße"` | `"tag:strasse"` | `"strasse"` | Yes |
| `"TAG:strasse"` | `"tag:strasse"` | `"strasse"` | Yes (merges!) |
| `"tag:   "` | `"tag:"` | `""` | Dropped! |

4. **Annotated Clean Runnable Python Code:**

```python
raw_tags = [" tag:QA ", "tag:qa", "  ", "tag:Straße", "TAG:strasse", "tag:   ", "Dev"]

# Lazy generator cleans each string in one pass without building temp lists
normalized = (
    cleaned
    for s in raw_tags
    if (cleaned := s.strip().casefold().removeprefix("tag:").strip())
)

# Single-pass O(n) tally (much faster than O(n^2) clean.count(x)!)
counts: dict[str, int] = {}
for tag in normalized:
    counts[tag] = counts.get(tag, 0) + 1

ordered = {tag: counts[tag] for tag in sorted(counts)}
print("counts:", ordered)
print("summary:", ", ".join(f"{k}={v}" for k, v in ordered.items()))
# Output: counts: {'dev': 1, 'qa': 2, 'strasse': 2}
# Output: summary: dev=1, qa=2, strasse=2
```

5. **Scientific Debugging Habit:** Whenever a comprehension becomes hard to read in one glance (e.g., 3 nested loops or tangled conditions), **unroll it into a plain `for` loop**! Readability beats cleverness every single time in production code.

---

### 6. Build-It-Yourself Mini-Project Lab

Open the split editor and build a **Text Normalizer & Tag Counter** from this starter blueprint:

```python
raw = [" QA ", "qa", "", " Dev "]
clean = [s.strip().casefold() for s in raw if s.strip()]
counts = {s: clean.count(s) for s in sorted(set(clean))}
print(counts)
print(", ".join(counts))
```

- **Level 1 · Core:** Add `"Straße"` and `"STRASSE"` to `raw` and verify `.casefold()` merges them into one key (`"strasse": 2`), whereas `.lower()` would fail!
- **Level 2 · Edge-Case Armor:** Strip a literal `"env:"` prefix from `"env:env:prod"` using `.removeprefix("env:")` (confirming the second `"env:"` survives!), and parse `"key: a:b:c"` using `.partition(":")` so colons inside the value stay intact.
- **Level 3 · Senior Engineer Upgrade:** Upgrade the O(n²) `clean.count(s)` comprehension into an O(n) single-pass generator pipeline using `(s.strip().casefold() for s in raw if s.strip())` + `counts.get(tag, 0) + 1`, and compute total character length lazily via `sum(len(k) * v for k, v in counts.items())`.

**Repair exercise**

Remove exactly one prefix while keeping the second copy.

```python
print("ababcat".lstrip("ab"))
```

Expected stdout

```text
abcat
```
"""


CH10_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

How does ONE `for` loop walk lists, strings, dicts, sets, ranges, and generators effortlessly? Because Python plugs all of them into the **Iterator Protocol**!

Think of a **book** vs a **bookmark**:
- An **Iterable** (`list`, `tuple`, `str`, `dict`, `range`) is a **book** — you can reopen it anytime with independent bookmarks.
- An **Iterator** (`iter(xs)`, generators, `map`, `filter`, `zip`, `enumerate`, `reversed`) is a **single one-way bookmark (cursor)**. Each `next(it)` moves forward one item until exhaustion (`StopIteration`) — and it NEVER rewinds!

That split snaps Python's iteration built-ins into **one-pass streaming pipelines**: `range` (O(1) RAM numbers), `enumerate` (1-based labels), `zip(..., strict=True)` (aligned streams), `map`/`filter` (lazy transforms), `any`/`all` (short-circuit checks), `reversed` (lazy backward walk), and `sorted` (eager stable `list`).

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Think of a book (iterable) versus a one-way paper bookmark (iterator): you can only flip forward, never backward, and if you ask "is there *any* red page?" (`any`), you stop flipping on the very first red page—leaving the bookmark parked right before the rest of the book! Meanwhile, an empty checklist has zero failed boxes, so "did *all* boxes pass?" vacuously says Yes!
>
> - **One-Way Paper Bookmark** → **`Iterator Protocol (iter(it) is it)`**: An iterator returns itself from `iter()`, advances strictly forward via `next()`, and stays permanently exhausted after `StopIteration`.
> - **Stopping Mid-Book on the First Hit** → **`Short-Circuit Consumption (any / all)`**: `any(it)` stops pulling the instant it sees a truthy element, leaving the cursor positioned right before the remaining unread items.
> - **Empty Checklist Rule & Tie-Preserving Sort** → **`Vacuous Truth & Stable Timsort (sorted)`**: `all([])` is `True` and `any([])` is `False` (zero counterexamples/witnesses), while `sorted()` uses Timsort so tied keys preserve their original order.

#### 2.1 The Iterator Protocol & Partial Consumption

Watch the exact lifecycle of an iterator cursor in RAM:

```text
BOOK (Iterable):    items = ["a", "b"]
                       │
                       ▼  it = iter(items)   (calls items.__iter__())
BOOKMARK (Iterator): it ──► [ cursor_pos = 0, source = items ]

  NOTE: iter(it) is it  -->  True!  (Every iterator returns ITSELF from iter()!)

STEP 1: next(it)          ──► returns "a", advances cursor_pos = 1
STEP 2: list(it)          ──► pulls remaining ["b"], advances cursor_pos = 2 (EXHAUSTED!)
STEP 3: next(it, "done")  ──► catches StopIteration internally, returns default "done"!
```

Now watch **short-circuit consumption** when you pass a live iterator into `any(it)`! This is a famous interview question AND a real production gotcha:

```text
it = iter([0, 1, 2])
  any(it) pulls:
    - 0 -> falsy, keep pulling...
    - 1 -> TRUTHY! STOP IMMEDIATELY and return True!
  Cursor is NOW parked right in front of `2`!
  Calling next(it) immediately returns `2`!
```

#### 2.2 Three Under-the-Hood Facts Every Senior Knows

1. **Stable Timsort (`sorted`):** Calls `key(item)` **once per item** and guarantees **stability** — equal keys keep their original relative order even under `reverse=True`!
2. **Vacuous Truth (`all([]) == True`, `any([]) == False`):** `all()` asks *"zero falsy counterexamples?"* (`True` on empty); `any()` asks *"at least one truthy witness?"* (`False` on empty). Check non-emptiness separately if empty input must fail!
3. **Sentinel `iter(callable, sentinel)`:** Repeatedly invokes a zero-arg callable (e.g. `stream.readline`) until it returns exact `sentinel` (`""`), stopping cleanly without yielding the sentinel.

#### Line-by-Line Hand-Trace Table

Trace `numbers = map(int, ["0", "3", "5"])`, `positive = filter(lambda n: n > 0, numbers)`, `any(positive)`, `list(positive)`:

| Step | Expression | Pulled From Source | `positive` Cursor State | Return Value |
| --- | --- | --- | --- | --- |
| 1 | `numbers = map(...)` | Nothing yet! | Lazy pipeline built | `<map object>` |
| 2 | `positive = filter(...)` | Nothing yet! | Lazy pipeline built | `<filter object>` |
| 3 | `any(positive)` | `"0"`→`0` (filtered out), `"3"`→`3` (truthy!) | STOPS right before `"5"`! | `True` |
| 4 | `list(positive)` | `"5"`→`5` (only unread item left!) | Exhausted | `[5]` |

Notice `"0"` and `"3"` were consumed by `any(positive)`, leaving ONLY `[5]` in `positive`!

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Explicit `iter()` / `next()` & Sentinel Streaming
Notice `iter(it) is it` is `True` (proving `it` is an iterator), and notice how `StringIO("a\n\nb\n")` keeps a blank line `"\n"` distinct from the end-of-file sentinel `""`!

```python
from io import StringIO

items = ["a", "b"]
it = iter(items)
print("iterator returns self?", iter(it) is it, "| first:", next(it))
print("remaining:", list(it), "| exhausted fallback:", next(it, "done"))

# Two-argument sentinel iter(): stops ONLY on exact "", NOT on blank line "\n"!
stream = StringIO("a\n\nb\n")
lines = iter(stream.readline, "")
print("streamed lines:", [s.strip() for s in lines])
# Output: iterator returns self? True | first: a
# Output: remaining: ['b'] | exhausted fallback: done
# Output: streamed lines: ['a', '', 'b']
```

**Try This Experiment:** Create two separate iterators `it1 = iter(items)` and `it2 = iter(items)`. Advance `it1` and check `next(it2)` — two bookmarks in the same book move completely independently!

#### Walkthrough 2 (Subtle Twist): `range`, `enumerate(start=1)` & `zip(..., strict=True)`
`enumerate(items, start=1)` changes the **displayed label** to start at `1` WITHOUT skipping index `0`! And Python 3.10+ `zip(..., strict=True)` protects you from silently dropping unmatched rows when two parallel lists have different lengths!

```python
print("countdown range:", list(range(5, 0, -2)))
print("1-based labels: ", list(enumerate("ab", start=1)))

pairs = zip("abc", [4, 8], strict=True)
print("first pair:", next(pairs))   # ('a', 4) succeeds!
try:
    list(pairs)                     # pulls ('b', 8), then detects 'c' has no partner!
except ValueError:
    print("caught length mismatch!")
# Output: countdown range: [5, 3, 1]
# Output: 1-based labels:  [(1, 'a'), (2, 'b')]
# Output: first pair: ('a', 4)
# Output: caught length mismatch!
```

**Try This Experiment:** Remove `strict=True` and run `list(pairs)`. Notice `('c', ...)` silently vanishes without a warning — that is why `strict=True` is mandatory whenever parallel sequences MUST have equal length!

#### Walkthrough 3 (Subtle Twist): `reversed()` vs Stable `sorted(key=..., reverse=...)`
Never confuse `reversed()` (just walks backward in O(1) memory, zero sorting!) with `sorted()` (returns a new list ordered by `key`). Watch Timsort stability in action: `"b"` came before `"a"` with tied score `2`, so `"b"` stays ahead of `"a"` even after sorting!

```python
rows = [("b", 2), ("a", 2), ("c", 1)]
print("reversed (no sort):", list(reversed(rows)))
print("stable by score:   ", sorted(rows, key=lambda r: r[1]))
print("tie-break by name: ", sorted(rows, key=lambda r: (r[1], r[0])))

words = ["bbb", "a", "cc"]
print("by len desc:", sorted(words, key=len, reverse=True))
print("original unchanged:", words)
# Output: reversed (no sort): [('c', 1), ('a', 2), ('b', 2)]
# Output: stable by score:    [('c', 1), ('b', 2), ('a', 2)]
# Output: tie-break by name:  [('c', 1), ('a', 2), ('b', 2)]
# Output: by len desc: ['bbb', 'cc', 'a']
# Output: original unchanged: ['bbb', 'a', 'cc']
```

**Try This Experiment:** Sort `rows` descending by score (`-r[1]`) and ascending alphabetically by name (`r[0]`) using `key=lambda r: (-r[1], r[0])`!

#### Walkthrough 4 (Production Pattern): Composing `map` → `filter` → `any` / `all`
Watch `filter(None, ...)` (drops every falsy value cleanly!), multi-iterable `map(pow, [2, 3], [3, 2])` (`2**3, 3**2`), and vacuous truth on `[]`.

```python
numbers = map(int, ["0", "3", "5"])
positive = filter(lambda n: n > 0, numbers)
print("any positive?", any(positive))   # consumes "0" and "3", stops!
print("leftover in iterator:", list(positive))

print("vacuous truth -> all([]):", all([]), "| any([]):", any([]))
print("filter(None):", list(filter(None, [0, "", None, 2, "x"])))
print("2-arg map(pow):", list(map(pow, [2, 3], [3, 2])))
# Output: any positive? True
# Output: leftover in iterator: [5]
# Output: vacuous truth -> all([]): True | any([]): False
# Output: filter(None): [2, 'x']
# Output: 2-arg map(pow): [8, 9]
```

**Try This Experiment:** Replace `any(positive)` with `all(positive)`. Because `all` must inspect every item to prove there is no failure, what remains for `list(positive)`? (`[]`!)

---

### 4. Side-by-Side Comparisons & Famous Traps

| Tool | Eager or Lazy? | Returns | Reusable? |
| --- | --- | --- | --- |
| `range(1, 10)` | Lazy | Sequence (`range` object) | Yes (it's a reusable iterable!) |
| `sorted(xs)` | **Eager** | New `list` | Yes |
| `reversed(xs)` | Lazy | One-pass iterator | No (exhausts once) |
| `enumerate`, `zip`, `map`, `filter` | Lazy | One-pass iterator | No (exhausts once) |
| `any(xs)`, `all(xs)` | Short-circuiting | `bool` (`True` / `False`) | N/A (consumes iterator up to decision) |

> **Famous Trap + Official Fix**
> **Trap:** Constructing `zip(a, b, strict=True)` does **NOT** check lengths immediately! If you emit side effects (like printing invoices or charging cards) inside the loop before reaching the end, half your actions already fired BEFORE `ValueError` triggers!
>
> ```text
> # BUGGY SIDE-EFFECT ORDER:
> for name, score in zip(["Ada", "Bea", "Cal"], [8, 9], strict=True):
>     charge_or_print(name, score)   # Fires for Ada & Bea, THEN crashes on Cal!
> ```
>
> **Why:** `zip` is lazy — it pulls one pair per iteration, so it cannot discover the length mismatch until one iterable runs out first.
> **Official Fix:** When inputs are finite and all-or-nothing validation matters, materialize `pairs = list(zip(names, scores, strict=True))` **BEFORE** performing any side effects (and validate non-emptiness before calling `all()`!).

```python
names = ["Ada", "Bea"]
raw_scores = ["8", "9"]

# Materialize and validate ALL pairs atomically BEFORE printing/writing!
pairs = list(zip(names, map(int, raw_scores), strict=True))
all_passing = bool(pairs) and all(score >= 5 for _, score in pairs)
print("validated pairs:", pairs, "| all_passing:", all_passing)
# Output: validated pairs: [('Ada', 8), ('Bea', 9)] | all_passing: True
```

#### Quick Reference · Chapter 10 Built-ins (Official Python 3.13+ Docs)

| Call | What to expect |
| --- | --- |
| `range(start, stop, step=1)` | O(1)-memory reusable integer progression (`stop` excluded). |
| `enumerate(iterable, start=0)` | Lazy `(counter, item)` pairs without skipping elements. |
| `zip(*iterables, strict=False)` | Align iterables lazily; `strict=True` raises `ValueError` on length mismatch. |
| `reversed(seq)` | Return a lazy backward iterator (does NOT sort). |
| `sorted(iterable, *, key=None, reverse=False)` | Eagerly build a stably sorted `list` (Timsort). |
| `all(iterable)` | Short-circuiting check: `False` on first falsy item (`True` on empty). |
| `any(iterable)` | Short-circuiting search: `True` on first truthy item (`False` on empty). |
| `map(func, iterable, *iterables)` | Lazily apply `func` across corresponding elements. |
| `filter(func, iterable)` | Lazily retain items passing `func` (or truthy items if `func is None`). |
| `iter(obj)` / `next(it, default)` | Obtain an iterator cursor and advance it safely one step at a time. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Never start announcing race winners over the loudspeaker until you have verified that every runner's name actually has a matching finish time! Check the whole sheet first, make sure the list isn't empty, keep tied runners in their original order, and start numbering at `#1`.
>
> - **Simple Rule** → **Engineering Invariant**: Materialize and validate atomically via `list(zip(..., strict=True))` before any output side effects, guard empty batches explicitly, and preserve ties with stable Timsort.
> - **What Breaks First** → **Real Failure Mode**: Iterating lazily over `zip(..., strict=True)` prints partial output before crashing with `ValueError` on a length mismatch, and skipping the empty check lets `all([])` falsely report a passing batch.

**Mini-Problem:** Build a **Strict Atomic Leaderboard Pipeline**: parse string scores lazily with `map(int, ...)`, pair parallel `names` and scores via `zip(..., strict=True)` so mismatches fail BEFORE any output prints, rank descending with Timsort stability preserving ties, and label from `1` via `enumerate`.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Inputs:* `names: list[str]`, `raw_scores: list[str]`. *Output:* Ranked lines `"#1 Ada: 9"` or `"rejected batch"`.
   - *Invariant:* Atomicity (ALL rows validate before printing, or NONE print); ties preserve original order.
2. **Edge-Case Interrogation:**
   - Length mismatch → materialize `list(zip(..., strict=True))` upfront! Tied scores under `reverse=True` → Timsort keeps original tie order (`Ada` before `Cal`). Empty input → guard `if not rows:` to avoid vacuous truth.
3. **Plain-English Plan + Hand-Trace Table:**
   `rows = list(zip(names, map(int, raw_scores), strict=True))` → guard empty → `sorted(..., reverse=True)` → `enumerate(..., 1)`.

| Stage | Data State | Why |
| --- | --- | --- |
| Input | `["Ada", "Bea", "Cal"]`, `["8", "9", "8"]` | Parallel unvalidated inputs |
| `list(zip(..., strict=True))` | `[("Ada", 8), ("Bea", 9), ("Cal", 8)]` | Atomic length + `int` validation complete |
| `sorted(..., reverse=True)` | `[("Bea", 9), ("Ada", 8), ("Cal", 8)]` | Timsort keeps `Ada` before `Cal` on tie! |
| `enumerate(..., start=1)` | `1 Bea 9`, `2 Ada 8`, `3 Cal 8` | Human 1-based ranking without skipping index 0 |

4. **Annotated Clean Runnable Python Code:**

```python
def render_leaderboard(names: list[str], raw_scores: list[str]) -> None:
    try:
        # Atomic validation: consumes both iterables fully BEFORE printing anything!
        rows = list(zip(names, map(int, raw_scores), strict=True))
    except ValueError as err:
        print(f"rejected batch: {err}")
        return

    if not rows:
        print("empty leaderboard")
        return

    # Stable Timsort: equal scores ('Ada'=8, 'Cal'=8) keep original order!
    ranked = sorted(rows, key=lambda row: row[1], reverse=True)
    for rank, (name, score) in enumerate(ranked, start=1):
        print(f"#{rank} {name}: {score}")

render_leaderboard(["Ada", "Bea", "Cal"], ["8", "9", "8"])
render_leaderboard(["Ada", "Bea"], ["8"])
# Output: #1 Bea: 9
# Output: #2 Ada: 8
# Output: #3 Cal: 8
# Output: rejected batch: zip() argument 2 is shorter than argument 1
```

5. **Scientific Debugging Habit:** Whenever a loop or `list(pipeline)` mysteriously yields `[]` on the second use, ask immediately: **"Is this an iterable (reusable book) or an iterator (one-pass bookmark)?"** Check `iter(x) is x` — if `True`, it is a one-pass iterator that already ran dry!

---

### 6. Build-It-Yourself Mini-Project Lab

Open the split editor and build a **Ranked Scoreboard Pipeline** from this starter blueprint:

```python
names = ["Ada", "Bea", "Cal"]
scores = map(int, ["8", "9", "8"])
rows = list(zip(names, scores, strict=True))
ranked = sorted(rows, key=lambda row: row[1], reverse=True)
for rank, (name, score) in enumerate(ranked, 1):
    print(rank, name, score)
```

- **Level 1 · Core:** Add a fourth player `"Dan"` with score `"9"`, sort descending by score with alphabetical tie-breaking using `key=lambda r: (-r[1], r[0])`, and print bottom-to-top using `reversed(ranked)` without sorting again.
- **Level 2 · Edge-Case Armor:** Test a mismatched input `(["Ada", "Bea"], ["8"])` inside `try / except ValueError:` proving zero partial rows print when you materialize `list(zip(..., strict=True))` upfront. Also test `bool(rows) and all(s >= 5 for _, s in rows)` on `[]`.
- **Level 3 · Senior Engineer Upgrade:** Stream lines from `io.StringIO("Ada,8\n\nBea,9\n")` using two-argument `iter(stream.readline, "")`, skip blank lines with `filter(None, map(str.strip, lines))`, prove `any()` leaves the iterator mid-stream via `next(..., "done")`, and render the final 1-based leaderboard!

**Repair exercise**

Number the first line one without skipping it.

```python
for i, word in enumerate(["hi"]):
    print(i, word)
```

Expected stdout

```text
1 hi
```
"""


def lessons() -> list[dict]:
    return [
        build_chapter(
            number=9,
            slug="comprehensions-strings",
            title="Comprehensions, generators and the string toolkit",
            summary="Build list/set/dict comprehensions, lazy one-pass generator expressions, and master Python's immutable Unicode string methods.",
            body_md=CH09_BODY,
            builtins=[
                {"name": "str", "signature": "str(obj)", "summary": "Convert an object to immutable Unicode text."},
                {"name": "list", "signature": "list(iterable)", "summary": "Eagerly materialize an iterable or generator into a list."},
                {"name": "set", "signature": "set(iterable)", "summary": "Collect unique hashable items."},
                {"name": "dict", "signature": "dict(iterable)", "summary": "Build a mapping from key-value pairs."},
                {"name": "enumerate", "signature": "enumerate(iterable, start=0)", "summary": "Generate running indexes alongside values."},
                {"name": "next", "signature": "next(iterator, default)", "summary": "Pull one result lazily from a generator expression."},
                {"name": "sum", "signature": "sum(iterable, start=0)", "summary": "Consume a numeric generator without intermediate lists."},
                {"name": "len", "signature": "len(text)", "summary": "Count Unicode code points in a string."},
            ],
            starter=(
                'raw = [" QA ", "qa", "", " Dev "]\n'
                "clean = [s.strip().casefold() for s in raw if s.strip()]\n"
                "counts = {s: clean.count(s) for s in sorted(set(clean))}\n"
                "print(counts)\n"
                'print(", ".join(counts))'
            ),
            drill_prompt="Remove exactly one prefix while keeping the second copy.",
            drill_broken='print("ababcat".lstrip("ab"))',
            drill_expected="abcat",
            questions=[
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["3", "1", "2", "0"],
                    "answer": 2,
                    "explanation": "`n % 2` over `range(4)` produces `0, 1, 0, 1`; the set comprehension deduplicates to `{0, 1}` of length 2.",
                    "code": "print(len({n % 2 for n in range(4)}))",
                },
                {
                    "kind": "concept",
                    "question": "Which string method returns `-1` when a substring is not found?",
                    "options": ["find", "index", "count", "split"],
                    "answer": 0,
                    "explanation": "`str.find()` returns `-1` on absence, whereas `str.index()` raises `ValueError`.",
                },
                {
                    "kind": "bug",
                    "question": "Which method removes ONE exact literal suffix (like '.py') safely?",
                    "options": ["strip", "rstrip", "replace", "removesuffix"],
                    "answer": 3,
                    "explanation": "`removesuffix('.py')` targets one exact trailing match; `rstrip('.py')` strips individual characters from a set.",
                },
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["[0]", "[]", "None", "Error"],
                    "answer": 1,
                    "explanation": "A generator expression is single-pass: the first `list(g)` exhausted it, so the second `list(g)` yields `[]`.",
                    "code": "g = (i for i in range(1))\nlist(g)\nprint(list(g))",
                },
                {
                    "kind": "concept",
                    "question": "Which string method performs the strongest Unicode caseless normalization?",
                    "options": ["title", "upper", "casefold", "capitalize"],
                    "answer": 2,
                    "explanation": "`casefold()` handles international distinctions such as German `'ß'` -> `'ss'` that `.lower()` preserves.",
                },
            ],
        ),
        build_chapter(
            number=10,
            slug="iteration-builtins",
            title="Iteration built-ins and one-pass pipelines",
            summary="Master the Iterator Protocol, range/enumerate/zip(strict=True), reversed vs stable sorted, and lazy map/filter/any/all pipelines.",
            body_md=CH10_BODY,
            builtins=[
                {"name": "enumerate", "signature": "enumerate(iterable, start=0)", "summary": "Pair running counters with values without skipping items."},
                {"name": "zip", "signature": "zip(*iterables, strict=False)", "summary": "Align streams lazily; strict=True rejects unequal lengths."},
                {"name": "reversed", "signature": "reversed(seq)", "summary": "Return a lazy backward iterator (does not sort)."},
                {"name": "sorted", "signature": "sorted(iterable, *, key=None, reverse=False)", "summary": "Eagerly build a stably sorted list using Timsort."},
                {"name": "all", "signature": "all(iterable)", "summary": "Short-circuit and return False on the first falsy item (True on empty)."},
                {"name": "any", "signature": "any(iterable)", "summary": "Short-circuit and return True on the first truthy item (False on empty)."},
                {"name": "map", "signature": "map(function, iterable, *iterables)", "summary": "Lazily transform corresponding items across iterables."},
                {"name": "filter", "signature": "filter(function, iterable)", "summary": "Lazily retain items passing a predicate (or truthy when None)."},
            ],
            starter=(
                'names = ["Ada", "Bea", "Cal"]\n'
                'scores = map(int, ["8", "9", "8"])\n'
                "rows = list(zip(names, scores, strict=True))\n"
                "ranked = sorted(rows, key=lambda row: row[1], reverse=True)\n"
                "for rank, (name, score) in enumerate(ranked, 1):\n"
                "    print(rank, name, score)"
            ),
            drill_prompt="Number the first line one without skipping it.",
            drill_broken='for i, word in enumerate(["hi"]):\n    print(i, word)',
            drill_expected="1 hi",
            questions=[
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["False False", "True True", "True False", "False True"],
                    "answer": 2,
                    "explanation": "By vacuous truth, `all([])` finds zero falsy counterexamples (True) and `any([])` finds zero truthy witnesses (False).",
                    "code": "print(all([]), any([]))",
                },
                {
                    "kind": "bug",
                    "question": "Which keyword argument makes `zip()` raise `ValueError` on unequal-length inputs?",
                    "options": ["reverse=True", "strict=True", "start=1", "key=len"],
                    "answer": 1,
                    "explanation": "Python 3.10+ `zip(..., strict=True)` detects length mismatches during consumption and raises `ValueError`.",
                },
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["3", "2", "1", "0"],
                    "answer": 0,
                    "explanation": "`range(1, 7, 2)` yields `1, 3, 5` (stop `7` is excluded), so its length is 3.",
                    "code": "print(len(range(1, 7, 2)))",
                },
                {
                    "kind": "concept",
                    "question": "Which built-in eagerly materializes and returns a `list` immediately?",
                    "options": ["map", "filter", "reversed", "sorted"],
                    "answer": 3,
                    "explanation": "`sorted()` must see all items to order them, so it always returns a brand-new `list`; the other three return lazy iterators.",
                },
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["1", "2", "3", "None"],
                    "answer": 1,
                    "explanation": "`any(it)` pulls `0` (falsy), then `1` (truthy) and immediately stops — leaving the iterator cursor right in front of `2`.",
                    "code": "it = iter([0, 1, 2])\nany(it)\nprint(next(it))",
                },
            ],
        ),
    ]
