"""Deep Python Chapters 7 and 8: Lists, Tuples, Slicing, Copy Depth, Hash Tables, Dicts & Sets."""
from . import build_chapter


CH07_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Almost every real program handles **ordered sequences of things**: chat messages in chronological order, rows in a spreadsheet, or RGB color triples. In Python, your two everyday sequence workhorses are **`list`** and **`tuple`**.

Picture both using our sticky-note mental model — this single insight prevents 90% of beginner bugs:

- A **`list`** is a **resizable magnetic rail of sticky-note slots**. You can append new slots at the end, pop slots off, insert in the middle, or replace whole sections (**slices**) in place. Notice a list does NOT swallow objects inside a cardboard box — each slot simply holds a **reference (arrow)** pointing to an object sitting in RAM!
- A **`tuple`** is a **sealed record with fixed slots**. Once built, you can never add, remove, or redirect any slot of a tuple. Wait — here is the subtle twist (*Fluent Python*): if a tuple slot points to a **mutable `list`** (like `("bot", [1, 2])`), the tuple's slot stays locked onto that list forever, **but the list itself can still grow!**
- **Slicing (`seq[start:stop:step]`)** is like sliding a clean picture frame across a sequence to take a window — and unlike single-index access `seq[99]` (which crashes with `IndexError`), slicing politely clips out-of-bounds edges without crashing!
- **Copy depth** answers one crucial question when you duplicate a nested structure like `rows = [["a"], ["b"]]`:
  1. **Alias (`b = a`):** Zero new lists — two sticky notes pointing at the exact same outer list.
  2. **Shallow copy (`b = a[:]` or `a.copy()`):** New outer list, **shared inner lists**!
  3. **Deep copy (`copy.deepcopy(a)`):** New outer list AND recursively copied inner lists — total independence!

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A Python `list` is a bookshelf that keeps a few extra empty slots at the right end so adding a book at the back is instant, while shoving one in at the front forces you to slide every single book over! A shallow copy builds a brand-new shelf whose labels still point to the **same** inner notebooks, whereas a deep copy photocopies every inner notebook too.
>
> - **Extra Bookends at the Right End** → **`Over-Allocated C Pointer Array`**: CPython over-allocates list storage so `.append()` and `.pop()` at the tail run in amortized O(1), while `.insert(0)` and `.pop(0)` shift every pointer in O(n) time.
> - **New Shelf vs Photocopied Notebooks** → **`Shallow Copy (a[:]) vs Deep Copy (deepcopy)`**: A shallow copy creates only a new outer list sharing inner mutable pointers, whereas `deepcopy` recursively clones nested containers for full independence.
> - **Smart Ruler That Flips Backward** → **`slice.indices(length)`**: Slicing clips out-of-bounds edges safely and—when `step` is negative—defaults omitted `start` to `n - 1` and walks past index `0`.

#### 2.1 How Lists and Tuples Live in CPython RAM

Under the hood, a CPython `list` allocates a contiguous C array of object pointers — **over-allocated** slightly (e.g., space for 8 pointers when holding 5 items). That is why:
- `xs.append(x)` and `xs.pop()` at the **end** run in blazing **amortized O(1)** time.
- `xs.insert(0, x)` and `xs.pop(0)` at the **front** must shift every single pointer right or left — **O(n)** work! (Use `collections.deque` when you frequently pop from the left.)
- A `tuple` allocates the **exact** number of slots needed (zero over-allocation, smaller RAM footprint, slightly faster construction).

#### 2.2 Visualizing Alias vs Shallow Copy vs Deep Copy in RAM

Watch what happens when `a = [[1]]`, `b = a[:]` (shallow), `c = deepcopy(a)` (deep), and then we run `a[0].append(2)`:

```text
BEFORE a[0].append(2):
  a ──► [ ptr0 ] ──┐
                   ▼
             [ inner list: 1 ]    <-- SHARED BY BOTH `a` AND `b`!
                   ▲
  b ──► [ ptr0 ] ──┘   (shallow copy: NEW outer list, SAME inner pointer!)

  c ──► [ ptr0 ] ────► [ inner list copy: 1 ]   (deepcopy: FULLY SEPARATE!)

AFTER a[0].append(2):
  a == [[1, 2]]
  b == [[1, 2]]   <-- SURPRISE! Shallow copy saw the inner mutation!
  c == [[1]]      <-- SAFE! Deep copy stayed untouched!
```

#### 2.3 How `slice.indices(length)` Normalizes Slicing

Whenever you write `s[start:stop:step]`:
- Positive indices run `0` to `n - 1` from the left; negative indices run `-1` (last item) down to `-n` (first item).
- `start` is **included**, `stop` is **excluded**, and `step == 0` is illegal (`ValueError`).
- When `step` is **negative** (walking backward!), omitted `start` defaults to the **last index (`n - 1`)** and omitted `stop` walks all the way past index `0`!

```text
Value:       'a'   'b'   'c'   'd'   'e'
Forward:      0     1     2     3     4
Backward:    -5    -4    -3    -2    -1

s[4:0:-2]  -> starts at 4 ('e'), steps -2 to 2 ('c'), STOPS BEFORE 0! -> 'ec'
s[::-2]    -> slice(None, None, -2).indices(5) == (4, -1, -2)         -> 'eca'
```

#### Line-by-Line Hand-Trace Table

Trace `a = [1, 2, 3]`, `alias = a`, `a[1:2] = [8, 9]`, `a[::2] = [10, 20]`:

| Step | Line | `a` (same RAM list!) | `alias` | Why |
| --- | --- | --- | --- | --- |
| 1 | `a = [1, 2, 3]; alias = a` | `[1, 2, 3]` | `[1, 2, 3]` | Both sticky notes point to the same list object |
| 2 | `a[1:2] = [8, 9]` | `[1, 8, 9, 3]` | `[1, 8, 9, 3]` | Contiguous slice assignment can GROW or SHRINK in place! |
| 3 | `a[::2] = [10, 20]` | `[10, 8, 20, 3]` | `[10, 8, 20, 3]` | Extended slice (`step != 1`) replaces exact matching slot count |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): List Mutators vs Tuples & Nested Unpacking
Watch the famous contrast between `.append([2])` (adds ONE element — the list `[2]` itself!) and `.extend([3, 4])` (unpacks and adds EACH item!). Also notice the trailing comma in `(role,)` — parentheses alone like `("bot")` are just grouping, NOT a tuple!

```python
xs = [1]
xs.append([2])       # adds ONE nested list item
xs.extend([3, 4])    # adds 3 and 4 individually
last = xs.pop()      # removes & returns rightmost item
print("popped:", last, "| xs:", xs)

record = ("bot", [1, 2])
role, (first, last_num) = record   # nested unpacking!
single_tuple = (role,)
not_a_tuple = (role)
print(single_tuple, type(single_tuple).__name__, "|", type(not_a_tuple).__name__)
print("nested unpack:", first, last_num)
# Output: popped: 4 | xs: [1, [2], 3]
# Output: ('bot',) tuple | str
# Output: nested unpack: 1 2
```

**Try This Experiment:** Run `record[1].append(99)` and print `record`. Notice `id(record[1])` never changed — the tuple's slot still points to the same list, even though that list's contents mutated!

#### Walkthrough 2 (Subtle Twist): Negative Indexing, Reversing & Reusable `slice()` Objects
You can store a slice as a named object with `slice(start, stop, step)` — super readable in financial/log parsers instead of mysterious magic numbers like `row[4:12]`!

```python
s = "abcde"
print("last:", s[-1], "| clipped:", s[1:99], "| backward:", s[4:0:-2])
print("reversed:", s[::-1])

window = slice(None, None, -2)
data = list("abcde")
print("normalized indices:", window.indices(len(data)))
print("applied window:    ", data[window])
# Output: last: e | clipped: bcde | backward: ec
# Output: reversed: edcba
# Output: normalized indices: (4, -1, -2)
# Output: applied window:     ['e', 'c', 'a']
```

**Try This Experiment:** Compare `s[::-1]` (omitted stop → includes index `0`) with `s[4:-1:-1]` (here `-1` means index `4`, so start==stop and you get `""`!). Let `window.indices(len(s))` show you why!

#### Walkthrough 3 (Subtle Twist): In-Place Slice Editing & Preserving Identity
Assigning to `a[:] = new_items` replaces the *contents* of `a` while keeping the exact same list object in RAM (so existing aliases see the update). Assigning to an empty slice `a[1:1] = [99]` cleanly inserts without deleting anything!

```python
a = [1, 2, 3]
alias = a
a[1:2] = [8, 9]         # replaces [2] with [8, 9] in place
print("alias after grow:", alias, "| same id?", a is alias)

a[1:1] = [7]            # empty slice -> pure insertion at index 1!
print("after insert:    ", a)

b = [0, 1, 2, 3]
b[::2] = [8, 9]         # extended slice: MUST match selected length (2 == 2)
del b[1::2]             # deletes indices 1 and 3 in place
print("after extended:  ", b)
# Output: alias after grow: [1, 8, 9, 3] | same id? True
# Output: after insert:     [1, 7, 8, 9, 3]
# Output: after extended:   [8, 9]
```

**Try This Experiment:** Replace `a[1:2] = [8, 9]` with `a = [1, 8, 9, 3]`. Now `a` moved to a new list, so `alias` stays `[1, 2, 3]`!

#### Walkthrough 4 (Production Pattern): Shallow Copy vs `deepcopy` & The `[[]] * 2` Trap
Repeating a list of mutable lists (`[[]] * 2`) copies the **reference**, NOT the inner list! Every row becomes an alias of row 0. Always use a comprehension `[[] for _ in range(2)]` to create distinct inner lists.

```python
from copy import deepcopy

a = [[1]]
shallow = a[:]
deep = deepcopy(a)
a[0].append(2)
print("shallow:", shallow, "| deep:", deep)

bad = [[]] * 2
good = [[] for _ in range(2)]
bad[0].append(7)
good[0].append(7)
print("bad (aliased):", bad, "| rows identical?", bad[0] is bad[1])
print("good (fresh): ", good, "| rows identical?", good[0] is good[1])
# Output: shallow: [[1, 2]] | deep: [[1]]
# Output: bad (aliased): [[7], [7]] | rows identical? True
# Output: good (fresh):  [[7], []] | rows identical? False
```

**Try This Experiment:** Run `cloned = deepcopy(bad)` and check `cloned[0] is cloned[1]`. Surprise! Because `deepcopy` maintains a memo table to preserve internal graph structure, `cloned[0]` and `cloned[1]` STILL alias each other inside `cloned`!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Feature | `list` | `tuple` |
| --- | --- | --- |
| Mutable slots? | Yes (`.append`, `.pop`, slice assign) | No (fixed slots forever) |
| Hashable (dict key)? | Never (`TypeError`) | Yes, *if* every element inside is hashable |
| Memory overhead | Over-allocated array for fast growth | Compact exact-size array |
| Singleton syntax | `[1]` | `(1,)` — trailing comma required! |

> **Famous Trap + Official Fix**
> **Trap:** Writing `xs = xs.sort()` destroys your list and sets `xs` to `None` — AND writing `grid = [[0] * 3] * 3` creates 3 aliases to ONE row!
>
> ```text
> # BUG 1:
> nums = [3, 1, 2]
> nums = nums.sort()      # .sort() mutates in place & returns None!
> print(nums)             # None
>
> # BUG 2:
> grid = [[0] * 3] * 3    # Outer *3 copies the SAME inner row pointer 3 times!
> grid[0][0] = 9
> print(grid)             # [[9, 0, 0], [9, 0, 0], [9, 0, 0]]  <-- ALL 3 ROWS CHANGED!
> ```
>
> **Official Fix:** Call `nums.sort()` on its own line (in-place) OR `ordered = sorted(nums)` (returns a new list). For 2D grids, allocate a fresh inner list per row via `[[0] * 3 for _ in range(3)]`.

```python
nums = [3, 1, 2]
ordered = sorted(nums)        # non-mutating new list
nums.sort()                   # in-place, not assigned
grid = [[0] * 3 for _ in range(3)]
grid[0][0] = 9
print("ordered:", ordered, "| nums:", nums)
print("grid:   ", grid)
# Output: ordered: [1, 2, 3] | nums: [1, 2, 3]
# Output: grid:    [[9, 0, 0], [0, 0, 0], [0, 0, 0]]
```

#### Quick Reference · Chapter 7 Built-ins (Official Python 3.13+ Docs)

| Call | What to expect |
| --- | --- |
| `list(iterable)` | Materialize a new mutable list (shallow copy of an existing list). |
| `tuple(iterable)` | Pack elements into an immutable fixed-slot sequence. |
| `slice(start, stop, step=None)` | Store a reusable slice window; inspect bounds with `.indices(n)`. |
| `len(obj)` | Count top-level slots in O(1) time. |
| `range(start, stop, step=1)` | Enumerate index progressions matching normalized slice bounds. |
| `sorted(iterable, *, key=None, reverse=False)` | Return a brand-new stably sorted list without mutating the original. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** If you want to scribble test notes on every second page of an important master notebook, don't just clip bookmarks to the real pages (a shallow slice)—photocopy those pages first (`deepcopy`) so your scribbles never stain the original!
>
> - **Simple Rule** → **Engineering Invariant**: Validate `step >= 1` and wrap `turns[::step]` in `deepcopy(...)` so mutating any inner list of `experiment` leaves `prod_turns` 100% untouched.
> - **What Breaks First** → **Real Failure Mode**: A bare slice `turns[::step]` shares inner list references so `experiment[0].append(...)` silently corrupts production history, and `step == 0` crashes with `ValueError`.

**Mini-Problem:** Build a **Conversation Turn Sampler & Safe Experimental Branch Cloner**. Given `turns` (a list of nested mutable message lists `[role, text]`), take every 2nd turn via slicing, make an **isolated deep backup** so experimental edits on the sample never corrupt `turns` OR the backup, and verify both invariants.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Input:* `turns: list[list[str]]`, `step: int` (`>= 1`).
   - *Output:* A detached deep copy of `turns[::step]` that can be mutated freely.
   - *Invariant:* Mutating any inner list of `experiment` MUST leave `turns` 100% unchanged!
2. **Edge-Case Interrogation:**
   - *What if we only wrote `experiment = turns[::step]`?* Slicing makes a **shallow** copy — `experiment[0]` still aliases `turns[0]`, corrupting production history!
   - *`step <= 0`:* `step == 0` raises `ValueError`; negative steps reverse order. Guard `step >= 1`.
   - *Empty `turns = []`:* `turns[::2]` cleanly returns `[]`, and `deepcopy([])` is `[]` (never crashes!).
3. **Plain-English Plan + Hand-Trace Table:**
   Validate `step >= 1` → slice window `turns[::step]` → `deepcopy` to detach inner lists → mutate `experiment` safely if non-empty.

| `turns` | `step` | Shallow Slice | `deepcopy` Edited | `turns` Preserved? |
| --- | --- | --- | --- | --- |
| `[["u", "hi"], ["a", "yo"], ["u", "ok"]]` | `2` | `[["u", "hi"], ["u", "ok"]]` | `[["u", "hi", "*"], ["u", "ok"]]` | Yes (`turns[0]` still `["u", "hi"]`) |
| `[]` | `2` | `[]` | `[]` | Yes |

4. **Annotated Clean Runnable Python Code:**

```python
from copy import deepcopy

def sample_isolated(turns: list[list[str]], step: int = 2) -> list[list[str]]:
    if step < 1:
        raise ValueError("step must be >= 1")
    # Slice selects the window; deepcopy detaches every inner mutable list!
    return deepcopy(turns[::step])

prod_turns = [["user", "hi"], ["bot", "hello"], ["user", "bye"]]
experiment = sample_isolated(prod_turns, step=2)
if experiment:
    experiment[0].append("EDITED")

print("prod_turns:", prod_turns)
print("experiment:", experiment)
print("shared inner?", prod_turns[0] is experiment[0])
# Output: prod_turns: [['user', 'hi'], ['bot', 'hello'], ['user', 'bye']]
# Output: experiment: [['user', 'hi', 'EDITED'], ['user', 'bye']]
# Output: shared inner? False
```

5. **Scientific Debugging Habit:** Whenever mutating a copy accidentally alters the original, test `original[0] is copy[0]`. If it prints `True`, you performed a shallow copy where a `deepcopy` (or immutable tuples!) was needed.

---

### 6. Build-It-Yourself Mini-Project Lab

Open the split editor and build a **Nested Record Sampler & Backup Tool** from this starter blueprint:

```python
from copy import deepcopy

rows = [["a"], ["b"], ["c"]]
sample = rows[::2]
backup = deepcopy(sample)
sample[0].append("edited")
print(rows, backup)
```

- **Level 1 · Core:** Notice `rows[0]` changed when `sample[0]` was edited! Inspect `rows[0] is sample[0]` (`True`) vs `rows[0] is backup[0]` (`False`). Reverse `backup` using a `slice(None, None, -1)` object.
- **Level 2 · Edge-Case Armor:** Use slice assignment `rows[1:2] = [["b1"], ["b2"]]` to expand the middle in place without changing `id(rows)`, and build a `3 x 3` independent board with `[[0] * 3 for _ in range(3)]` proving editing cell `(0, 0)` never alters row `1`.
- **Level 3 · Senior Engineer Upgrade:** Convert each row to an immutable tuple `tuple(r)` so shallow copies become completely safe from inner edits, and write a helper that prints `window.indices(len(rows))` before slicing.

**Repair exercise**

Build two independent rows.

```python
rows = [[]] * 2
rows[0].append(1)
print(rows)
```

Expected stdout

```text
[[1], []]
```
"""


CH08_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine searching a warehouse of **100,000 boxes** for `"user_42"`.
- In a **`list`**, you check box by box (**O(n) linear time**).
- In a **hash table** (powering Python's **`dict`** and **`set`**), `hash("user_42")` calculates the locker slot immediately — **ONE jump (O(1) average time)** whether you have 10 items or 10 million!

Connect the three hash-powered containers:
- **`dict`:** Pairs **unique, hashable keys** with any values and **preserves insertion order** (since Python 3.7). Updating a key keeps its slot; deleting and reinserting moves it to the end.
- **`set`:** Unique hashable items only — deduplicates automatically and speaks Venn-diagram math (`|` union, `&` intersection, `-` difference, `^` symmetric difference). Remember: **`{}` is an empty `dict`**, so use **`set()`** for an empty set!
- **`frozenset`:** Immutable set — hashable, so it works as a **`dict` key** or inside another `set`.

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Imagine a coatroom with two halves: a fast numbered pegboard (`indices`) that jumps straight to a ticket number, and a neat logbook (`entries`) listing coats in the exact order guests arrived! If two coats aim for the same peg, the clerk checks the next peg, and if you peek through a live window (`d.keys()`), you can't rip out racks while someone is counting them—print a checklist snapshot first!
>
> - **Pegboard + Arrival Logbook** → **`Compact Hash Table (indices + Dense entries)`**: CPython maps `hash(key) & mask` in a sparse `indices` table to a dense `entries` array, delivering O(1) average lookup AND exact insertion order.
> - **Two Coats Aiming for One Peg** → **`Hash Collision, Probing & Key Equivalence`**: Lookup verifies both hash and equality (`entry.key == k`), probing on collision—which also makes `1`, `True`, and `1.0` overwrite one single entry.
> - **Live Window vs Printed Checklist** → **`Live Dict Views vs Frozen Snapshot (list(d))`**: `d.keys()`/`d.items()` reflect live updates; changing dict size while iterating raises `RuntimeError` unless you iterate over a `list(d)` snapshot.

#### 2.1 CPython's Compact Hash Table (Why Dicts Are Fast AND Ordered!)

Since Python 3.6, CPython stores a `dict` in **two compact arrays** instead of one sparse table:

```text
d = {"b": 2, "a": 1}

  1. Sparse `indices` table (indexed by hash(key) & mask):
     slot 0: [empty]
     slot 1: [entry #1]  ◄── hash("a") & 7 == 1
     slot 2: [empty]
     slot 3: [entry #0]  ◄── hash("b") & 7 == 3
     ...

  2. Dense `entries` array (ALWAYS in exact insertion order!):
     entry #0: ( hash("b"), key="b", value=2 )
     entry #1: ( hash("a"), key="a", value=1 )
```

Watch what happens step by step when you look up `d[k]`:
1. Compute `h = hash(k)` (instant `TypeError` if `k` is unhashable like a `list`).
2. Jump to slot `h & mask` in `indices`.
3. If the slot points to an entry, check: **is `entry.hash == h` AND (`entry.key is k` OR `entry.key == k`)?**
4. If YES → return `entry.value`! If NO (**hash collision** — two different keys landed on the same starting slot) → probe the next deterministic candidate slot until you hit a match or an empty slot (`KeyError`).

That exact step 3 also explains one of Python's wildest trivia puzzles:
```text
d = {1: "one", True: "yes", 1.0: "float"}
  1. Insert 1 -> stored as key=1, value="one"
  2. Insert True -> hash(True) == hash(1) AND True == 1 -> UPDATES value to "yes", KEEPS key 1!
  3. Insert 1.0  -> hash(1.0) == hash(1) AND 1.0 == 1   -> UPDATES value to "float", KEEPS key 1!
  Result: {1: "float"}  (len == 1!)
```

#### 2.2 Live Views vs Frozen Snapshots

Calling `d.keys()`, `d.values()`, or `d.items()` does **NOT** copy the dictionary into a list! It returns a lightweight **live view** that immediately reflects future changes to `d`. Because resizing `d` while walking a live view would break internal pointers, Python raises `RuntimeError: dictionary changed size during iteration` if you add or delete keys inside `for k in d:`. Freeze a snapshot with `list(d)` first whenever deleting!

#### Line-by-Line Hand-Trace Table

Trace `groups = {}` over `[("qa", "read"), ("qa", "read"), ("dev", "write")]` using `groups.setdefault(role, set()).add(tool)`:

| Step | `(role, tool)` | `setdefault` Action | `groups` State | Why |
| --- | --- | --- | --- | --- |
| 1 | `("qa", "read")` | `"qa"` absent → inserts new `set()`, returns it | `{"qa": {"read"}}` | `.add("read")` mutates the newly stored set |
| 2 | `("qa", "read")` | `"qa"` present → returns existing set | `{"qa": {"read"}}` | Sets automatically ignore duplicate `"read"` |
| 3 | `("dev", "write")` | `"dev"` absent → inserts new `set()`, returns it | `{"qa": {"read"}, "dev": {"write"}}` | Independent set per role |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Insertion Order & Numeric Key Equivalence
Updating `"b"` leaves `"b"` first; deleting and reinserting `"b"` moves `"b"` to the end. And `{1, True, 1.0}` collapses to a single entry because all three have equal hash AND equal value!

```python
d = {"b": 2, "a": 1}
d["b"] = 9                        # update keeps original slot
print("after update:", list(d), list(d.values()))

del d["b"]
d["b"] = 9                        # re-insert moves to the end!
print("after reinsert:", list(d))

merged_nums = {1: "one", True: "yes", 1.0: "float"}
print("numeric collapse:", len(merged_nums), merged_nums)
# Output: after update: ['b', 'a'] [9, 1]
# Output: after reinsert: ['a', 'b']
# Output: numeric collapse: 1 {1: 'float'}
```

**Try This Experiment:** Check `len({0, False, 0.0})` — same rule applies because `0 == False == 0.0`!

#### Walkthrough 2 (Subtle Twist): Choosing the Right Missing-Key Policy
Watch how `d.get("a", 7)` returns `None` (NOT `7`) when `"a"` IS present with value `None`! Use `"a" in d` when `None` is valid data. And notice why `setdefault` persists the bucket while `get` throws it away!

```python
d = {"a": None}
print("get existing None:", d.get("a", 7), "| get missing:", d.get("b", 7))
print("'a' in d:", "a" in d, "| 'b' in d:", "b" in d)

groups = {}
for name, score in [("a", 2), ("a", 5), ("b", 9)]:
    groups.setdefault(name, []).append(score)
print("grouped:", groups)

popped = groups.pop("missing", [])   # safe pop with fallback, no KeyError!
print("safe pop:", popped)
# Output: get existing None: None | get missing: 7
# Output: 'a' in d: True | 'b' in d: False
# Output: grouped: {'a': [2, 5], 'b': [9]}
# Output: safe pop: []
```

**Try This Experiment:** Note that `groups.setdefault(name, [])` allocates a fresh empty `[]` argument *even when `name` already exists* (and discards it on hits). For hot loops, `collections.defaultdict(list)` avoids creating throwaway lists!

#### Walkthrough 3 (Subtle Twist): Merging Dicts (`|` / `|=`) & Live Views
Python 3.9+ introduced `left | right` (returns a **new shallowly merged dict** where the right side wins on duplicate keys) and `left |= right` (mutates `left` in place). Remember: merging is **shallow** — nested dicts are replaced as whole values, not deep-merged!

```python
defaults = {"n": 2, "mode": "fast"}
opts = defaults | {"n": 5}        # right side wins; defaults stays untouched
print("defaults:", defaults["n"], "| opts:", opts["n"])

live_keys = defaults.keys()       # live view, NOT a copy!
snapshot = list(live_keys)        # frozen list snapshot
defaults |= {"timeout": 30}
print("live view:", list(live_keys), "| snapshot:", snapshot)

# Safe deletion while iterating: iterate over a frozen snapshot list(d)!
for k in list(defaults):
    if k == "mode":
        del defaults[k]
print("after safe delete:", defaults)
# Output: defaults: 2 | opts: 5
# Output: live view: ['n', 'mode', 'timeout'] | snapshot: ['n', 'mode']
# Output: after safe delete: {'n': 2, 'timeout': 30}
```

**Try This Experiment:** Try `{"cfg": {"a": 1, "b": 2}} | {"cfg": {"b": 9}}`. Notice key `"a"` disappears because `|` replaced the entire `"cfg"` value!

#### Walkthrough 4 (Production Pattern): Set Algebra, `discard` vs `remove` & `frozenset` Keys
Set operators make permission checks and diffing crystal clear:
- `a | b` (**union**): in `a` OR `b`
- `a & b` (**intersection**): in BOTH `a` AND `b`
- `a - b` (**difference**): in `a` but NOT `b`
- `a ^ b` (**symmetric difference**): in EXACTLY ONE side (not both)
- `a <= b` (**subset**): every element of `a` is in `b`

```python
a, b = {1, 2}, {2, 3}
print("union:", sorted(a | b), "| inter:", sorted(a & b))
print("diff: ", sorted(a - b), "| sym_diff:", sorted(a ^ b))

a.discard(999)    # silent no-op if missing (unlike a.remove(999) -> KeyError)

required = frozenset(["read"])
role_labels = {required: "basic"}   # frozenset is hashable -> valid dict key!
print("is subset?", required <= {"read", "write"})
print("lookup:", role_labels[frozenset({"read"})])
print("disjoint?", {"x"}.isdisjoint({"y", "z"}))
# Output: union: [1, 2, 3] | inter: [2]
# Output: diff:  [1] | sym_diff: [1, 3]
# Output: is subset? True
# Output: lookup: basic
# Output: disjoint? True
```

**Try This Experiment:** Sort set outputs with `sorted(...)` whenever printing or writing tests — sets do not promise a deterministic display order across runs!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Method / Policy | Key Exists | Key Missing | Mutates Dict? |
| --- | --- | --- | --- |
| `d[k]` | Returns `d[k]` | Raises `KeyError` | No |
| `d.get(k, default)` | Returns `d[k]` | Returns `default` (default `None`) | No |
| `d.setdefault(k, default)` | Returns `d[k]` | Stores `d[k] = default` & returns it | Yes (on miss) |
| `d.pop(k, default)` | Deletes & returns `d[k]` | Returns `default` (or `KeyError` if omitted) | Yes (on hit) |

> **Famous Trap + Official Fix**
> **Trap:** Initializing dictionary buckets with `dict.fromkeys(names, [])` attaches **ONE shared list** to every single key! Appending to `"alice"` secretly mutates `"bob"` too!
>
> ```text
> # BUGGY:
> buckets = dict.fromkeys(["alice", "bob"], [])
> buckets["alice"].append("read")
> print(buckets)   # {'alice': ['read'], 'bob': ['read']}  <-- SHARED LIST!
>
> RAM:  "alice" ──┐
>                 ▼
>       "bob"   ──► [ list: 'read' ]   <-- SAME OBJECT!
> ```
>
> **Why:** `dict.fromkeys` evaluates `[]` once and places that single sticky-note reference into every key slot.
> **Official Fix:** Use a dict comprehension `{name: [] for name in names}` so Python evaluates a brand-new `[]` for every key!

```python
names = ["alice", "bob"]
buckets = {name: [] for name in names}
buckets["alice"].append("read")
print("fixed buckets:", buckets, "| shared?", buckets["alice"] is buckets["bob"])
# Output: fixed buckets: {'alice': ['read'], 'bob': []} | shared? False
```

#### Quick Reference · Chapter 8 Built-ins (Official Python 3.13+ Docs)

| Call | What to expect |
| --- | --- |
| `dict(**kwargs)` | Build a new insertion-ordered mapping from pairs or keyword args. |
| `set(iterable)` | Build a mutable set of unique hashable elements (`set()` for empty). |
| `frozenset(iterable)` | Build an immutable, hashable set usable as a dict key. |
| `hash(obj)` | Compute integer hash used by dict/set tables. |
| `len(obj)` | Count distinct keys or set elements in O(1) time. |
| `sorted(iterable)` | Materialize a deterministically ordered list for display/tests. |
| `list(iterable)` | Snapshot a live dict view before mutating keys. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** When tweaking house rules for a weekend party, write the merged rules on a fresh sheet (`|`) instead of scribbling over the master rulebook, drop each guest's badges into a no-duplicates jar (`set`), and alphabetize the missing-badge list so every audit printout matches.
>
> - **Simple Rule** → **Engineering Invariant**: Merge configs non-destructively with `defaults | overrides`, deduplicate grants into per-role `set`s, and sort every set diff (`required - tools`, `tools - required`) for deterministic output.
> - **What Breaks First** → **Real Failure Mode**: Mutating `defaults` in place leaks overrides across environments, raw lists let duplicate grants inflate counts, and printing unsorted sets causes nondeterministic test failures.

**Mini-Problem:** Build a **Role-Based Permission Auditor & Config Merger**. Merge base server config with per-environment overrides without mutating base defaults; group raw `(role, tool)` grants into deduplicated sets per role; and compute the exact missing required tools (and unexpected extra tools) for each role deterministically.

1. **Contract (Inputs, Outputs & Invariant):**
   - *Inputs:* `defaults: dict`, `overrides: dict`, `grants: list[tuple[str, str]]`, `required: set[str]`.
   - *Output:* Merged config (leaving `defaults` untouched) + sorted `missing` and `extra` tools per role.
   - *Invariant:* `defaults` is never mutated; output order is deterministic (`sorted(...)`); duplicate grants never inflate counts.
2. **Edge-Case Interrogation:**
   - *Duplicate grants `("qa", "read")` twice:* Storing a `set` per role deduplicates automatically!
   - *Empty `grants = []`:* Loop prints cleanly without crashing.
   - *Role with ALL required tools:* `required - granted` is `set()`, `sorted(set())` is `[]` (compliant!).
   - *Role with unknown extra tools:* `granted - required` cleanly surfaces over-privileged roles!
3. **Plain-English Plan + Hand-Trace Table:**
   Merge `cfg = defaults | overrides` → group into `role_tools.setdefault(role, set()).add(tool)` → for each role compute `missing = sorted(required - tools)` and `extra = sorted(tools - required)`.

| Role | Granted Set | `required` | `missing` (`req - granted`) | `extra` (`granted - req`) |
| --- | --- | --- | --- | --- |
| `"qa"` | `{"read"}` | `{"read", "write"}` | `["write"]` | `[]` |
| `"dev"` | `{"read", "write", "deploy"}` | `{"read", "write"}` | `[]` | `["deploy"]` |

4. **Annotated Clean Runnable Python Code:**

```python
defaults = {"retries": 2, "mode": "safe"}
overrides = {"retries": 5}
config = defaults | overrides     # shallow merge; defaults stays intact!

grants = [("qa", "read"), ("qa", "read"), ("dev", "read"), ("dev", "write"), ("dev", "deploy")]
required = frozenset({"read", "write"})

role_tools: dict[str, set[str]] = {}
for role, tool in grants:
    role_tools.setdefault(role, set()).add(tool)

print("config:", config, "| defaults untouched:", defaults["retries"] == 2)
for role, tools in role_tools.items():
    missing = sorted(required - tools)
    extra = sorted(tools - required)
    compliant = required <= tools
    print(f"{role:<4} compliant={str(compliant):<5} missing={missing} extra={extra}")
# Output: config: {'retries': 5, 'mode': 'safe'} | defaults untouched: True
# Output: qa   compliant=False missing=['write'] extra=[]
# Output: dev  compliant=True  missing=[] extra=['deploy']
```

5. **Scientific Debugging Habit:** Whenever a dict lookup unexpectedly returns `None` or raises `KeyError`, check `repr(key)` and `list(d.keys())` together — 90% of mystery `KeyError`s are either `"1"` vs `1` type mismatches or trailing whitespace `"user "` vs `"user"`.

---

### 6. Build-It-Yourself Mini-Project Lab

Open the split editor and build a **Permission Gap Analyzer** from this starter blueprint:

```python
groups = {}
for role, tool in [("qa", "read"), ("qa", "read"), ("dev", "write")]:
    groups.setdefault(role, set()).add(tool)
required = {"read", "write"}
for role, tools in groups.items():
    print(role, sorted(required - tools))
```

- **Level 1 · Core:** Compute and print the tools shared by BOTH `"qa"` and `"dev"` using `&`, plus the tools held by ONLY ONE of them using `^`.
- **Level 2 · Edge-Case Armor:** Map `frozenset({"read", "write"})` to `"full-access"` in a `tiers` dict and look up each role's tier safely with `.get(frozenset(tools), "partial")`. Verify `{role: [] for role in groups}` creates independent audit lists (unlike `dict.fromkeys`).
- **Level 3 · Senior Engineer Upgrade:** Safely prune every role from `groups` that has zero missing permissions by iterating over a frozen snapshot `list(groups)` (never mutating while walking a live view!), and merge final policy overrides with `defaults | overrides`.

**Repair exercise**

Persist the bucket on first access.

```python
d = {}
d.get("a", []).append(3)
print(d)
```

Expected stdout

```text
{'a': [3]}
```
"""


def lessons() -> list[dict]:
    return [
        build_chapter(
            number=7,
            slug="lists-tuples-slicing",
            title="Lists, tuples, slices and copy depth",
            summary="Master list vs tuple internals, slice.indices normalization, in-place slice edits, and alias vs shallow vs deep copies.",
            body_md=CH07_BODY,
            builtins=[
                {"name": "list", "signature": "list(iterable)", "summary": "Materialize a new mutable list (shallow copy of a list)."},
                {"name": "tuple", "signature": "tuple(iterable)", "summary": "Fix an immutable sequence of object references."},
                {"name": "slice", "signature": "slice(start, stop, step=None)", "summary": "Store a reusable slice window and normalize via .indices(n)."},
                {"name": "len", "signature": "len(obj)", "summary": "Count top-level items in O(1) time."},
                {"name": "range", "signature": "range(start, stop, step=1)", "summary": "Enumerate integer indices matching normalized slice bounds."},
                {"name": "sorted", "signature": "sorted(iterable, *, key=None, reverse=False)", "summary": "Return a brand-new stably sorted list without mutating input."},
            ],
            starter=(
                "from copy import deepcopy\n\n"
                'rows = [["a"], ["b"], ["c"]]\n'
                "sample = rows[::2]\n"
                "backup = deepcopy(sample)\n"
                'sample[0].append("edited")\n'
                "print(rows, backup)"
            ),
            drill_prompt="Build two independent rows.",
            drill_broken="rows = [[]] * 2\nrows[0].append(1)\nprint(rows)",
            drill_expected="[[1], []]",
            questions=[
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["abc", "bd", "ac", "ad"],
                    "answer": 2,
                    "explanation": "Step 2 starts at index 0 ('a') and advances by 2 to index 2 ('c'), producing 'ac'.",
                    "code": "print('abcd'[::2])",
                },
                {
                    "kind": "bug",
                    "question": "Which expression creates a 1-element (singleton) tuple?",
                    "options": ["(1)", "(1,)", "[1]", "tuple(1)"],
                    "answer": 1,
                    "explanation": "A trailing comma creates a singleton tuple `(1,)`; `(1)` is just the integer `1` in grouping parentheses.",
                },
                {
                    "kind": "concept",
                    "question": "What does a shallow full-list slice `b = a[:]` still share with `a`?",
                    "options": ["Outer list", "Length counter", "No references", "Element objects"],
                    "answer": 3,
                    "explanation": "`a[:]` allocates a brand-new outer list, but fills its slots with references to the exact same element objects.",
                },
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["3", "1", "2", "Error"],
                    "answer": 0,
                    "explanation": "Negative index `-1` always selects the final element of a non-empty sequence: 3.",
                    "code": "print([1,2,3][-1])",
                },
                {
                    "kind": "bug",
                    "question": "Which slice step value is always invalid (`ValueError`)?",
                    "options": ["-1", "0", "1", "2"],
                    "answer": 1,
                    "explanation": "A stride of `0` cannot move forward or backward through a sequence, so Python raises `ValueError`.",
                },
            ],
        ),
        build_chapter(
            number=8,
            slug="dicts-sets",
            title="Hash tables, dictionaries and set algebra",
            summary="Understand CPython's compact hash table, missing-key policies, dict merging, live views, set math, and frozenset keys.",
            body_md=CH08_BODY,
            builtins=[
                {"name": "dict", "signature": "dict(**kwargs)", "summary": "Create an insertion-ordered mapping from pairs or keyword args."},
                {"name": "set", "signature": "set(iterable)", "summary": "Collect distinct hashable elements (use set() for an empty set)."},
                {"name": "frozenset", "signature": "frozenset(iterable)", "summary": "Build an immutable, hashable set usable as a dict key."},
                {"name": "hash", "signature": "hash(obj)", "summary": "Compute the integer hash driving dict and set slot lookups."},
                {"name": "len", "signature": "len(obj)", "summary": "Count distinct keys or set members in O(1) time."},
                {"name": "sorted", "signature": "sorted(iterable)", "summary": "Return a deterministically ordered list for display and tests."},
                {"name": "list", "signature": "list(iterable)", "summary": "Freeze a live dict view into an independent list snapshot."},
            ],
            starter=(
                "groups = {}\n"
                'for role, tool in [("qa", "read"), ("qa", "read"), ("dev", "write")]:\n'
                "    groups.setdefault(role, set()).add(tool)\n"
                'required = {"read", "write"}\n'
                "for role, tools in groups.items():\n"
                "    print(role, sorted(required - tools))"
            ),
            drill_prompt="Persist the bucket on first access.",
            drill_broken='d = {}\nd.get("a", []).append(3)\nprint(d)',
            drill_expected="{'a': [3]}",
            questions=[
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["1", "2", "3", "Error"],
                    "answer": 0,
                    "explanation": "`True == 1 == 1.0` and all three share the same hash, so the set collapses them into 1 unique member.",
                    "code": "print(len({True, 1, 1.0}))",
                },
                {
                    "kind": "concept",
                    "question": "Which set operator keeps ONLY elements present in BOTH sets?",
                    "options": ["^", "-", "&", "union"],
                    "answer": 2,
                    "explanation": "Intersection (`&`) retains only items that belong to both sets.",
                },
                {
                    "kind": "bug",
                    "question": "Which object can legally serve as a dictionary key?",
                    "options": ["[]", "frozenset()", "{}", "set()"],
                    "answer": 1,
                    "explanation": "`frozenset()` is immutable and hashable; lists, dicts, and mutable sets raise `TypeError`.",
                },
                {
                    "kind": "predict",
                    "question": "What prints?",
                    "options": ["1", "None", "Error", "2"],
                    "answer": 3,
                    "explanation": "In a dict merge `left | right`, values from the right-hand mapping override duplicate keys from the left.",
                    "code": "print(({'x': 1} | {'x': 2})['x'])",
                },
                {
                    "kind": "concept",
                    "question": "Which dictionary method inserts and returns a fallback value ONLY when the key is missing?",
                    "options": ["get", "keys", "setdefault", "items"],
                    "answer": 2,
                    "explanation": "`setdefault(k, fallback)` stores `d[k] = fallback` on a miss and returns it; `.get()` never mutates the dict.",
                },
            ],
        ),
    ]
