"""Python 3.13/3.14 lessons with offline practice scripts."""


def lessons():
    return [
        {
            "id": "py-m01-data-model",
            "order": 1,
            "language": "python",
            "module": 1,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M1 · Data Model, Mutability, None & Core Built-ins",
            "summary": "Trace aliases, equality and missing values, then follow numbers and Unicode text into byte buffers.",
            "body_md": r"""### 1. Move the sticky note

Draw one arrow per name. Assignment evaluates the right side first, then binds the name on the left. Count the lists before predicting the output.

```text
a = [1]       a --> [1]
b = a         a --> [1] <-- b
b.append(2)   a --> [1, 2] <-- b
b = [1, 2]    a --> [1, 2]    b --> [1, 2]
```

```python
a = [1]
b = a
b.append(2)
print(id(a) == id(b))  # Output: True
b = [1, 2]
print(a == b, a is b)  # Output: True False
```

Identity compares live objects. Python can reuse an ID after an object dies. Never store IDs as durable user identifiers.

```python
a = {"messages": []}
b = a.copy()
b["messages"].append("hi")
print(a)  # Output: {'messages': ['hi']}
```

Why did copying fail to isolate a LangChain chat? Only the outer dictionary was copied. Build fresh histories per session or explicitly copy each mutable layer that will change.

### 2. Distinguish missing, zero and false

A temperature of zero can be deliberate. A missing setting asks the application to choose a default. Test the exact condition you mean.

```text
None  --> missing --> choose 0.7
0.0   --> present --> keep 0.0
False --> present --> reject as a temperature
```

```python
# Broken
temp = 0.0
print(temp or 0.7)  # Output: 0.7
```

> **Famous Trap + Official Fix**
>
> Use identity for the singleton None. The or operator selects its fallback for every false value, including empty containers.

```python
# Safe
temp = 0.0
print(0.7 if temp is None else temp)  # Output: 0.0
print(type(True) is int)  # Output: False
print(issubclass(bool, int), isinstance(True, int))  # Output: True True
```

Reject booleans explicitly before accepting numeric tool arguments. For hash keys, try a tuple of model name and temperature. A tuple containing a list still fails because hashing visits its elements.

### 3. Follow a token budget through arithmetic

Split a budget into full batches and leftovers in one operation. Keep numeric values until the display boundary so formatted strings never sort as costs.

```text
17 tokens --> 4 groups of 4 --> 1 left
4 groups  --> 4 * 4 + 1    --> 17 recovered
17 + 3    --> 20 total      --> cap at 18
```

```python
q, r = divmod(17, 4)
print(q, r, q * 4 + r)  # Output: 4 1 17
costs = [17, 3]
print(min(sum(costs), 18), max(costs))  # Output: 18 17
print(round(2.5), round(3.5))  # Output: 2 4
```

Exact halfway cases round to even for built-in floats. Decimal fractions can land slightly above or below a tie in binary. Display precision and stored precision are separate choices.

```python
print(int("ff", 16), float("1.25"))  # Output: 255 1.25
print(abs(complex(3, 4)), pow(2, 8))  # Output: 5.0 256
print(format(1.2, ".2f"), str(12))  # Output: 1.20 12
print(bin(10), oct(10), hex(10))  # Output: 0b1010 0o12 0xa
```

Try sorting the strings "2" and "10". Lexical order puts "10" first. Convert numeric input with int before ranking.

### 4. Watch text become bytes

One Python character can occupy several bytes on the wire. Measure the serialized request separately from its character count and model token count.

```text
"é" --> code point 233
    --> UTF-8 [195, 169]
    --> view  [195, 169] <-- same storage
```

```python
s = "é"
print(ord(s), chr(233))  # Output: 233 é
print(len(s), len(s.encode()))  # Output: 1 2
print(repr(s), ascii(s))  # Output: 'é' '\xe9'
```

A memoryview borrows storage. A bytes snapshot from a bytearray keeps the prior contents even after a writer changes the original.

```python
buf = bytearray(b"ab")
view = memoryview(buf)
snapshot = bytes(buf)
view[0] = ord("A")
print(buf, snapshot)  # Output: bytearray(b'Ab') b'ab'
```

For a streamed reply, a network packet may end halfway through é. Use an incremental decoder or let the HTTP client decode the stream before splitting text.

**Compare the approaches**

| Approach | Operation | Effect |
| --- | --- | --- |
| Alias | Share one object | Both names see appends |
| Shallow copy | Duplicate outer container | Children may still alias |
| Rebind | Move one name | Other bindings survive |

**Built-in reference**

The links open the Python 3.14 manual. Compare the [Python 3.13 index](https://docs.python.org/3.13/library/functions.html) when reading older projects.

| Built-in | Example call form | Purpose |
| --- | --- | --- |
| [`id`](https://docs.python.org/3.14/library/functions.html#id) | `id(x)` | Identity stays stable while x lives. |
| [`type`](https://docs.python.org/3.14/library/functions.html#type) | `type(x)` | Read the exact class. |
| [`isinstance`](https://docs.python.org/3.14/library/functions.html#isinstance) | `isinstance(x, types)` | Include instances of subclasses. |
| [`issubclass`](https://docs.python.org/3.14/library/functions.html#issubclass) | `issubclass(cls, types)` | Test inheritance between classes. |
| [`bool`](https://docs.python.org/3.14/library/functions.html#bool) | `bool(x)` | Apply truth testing. |
| [`int`](https://docs.python.org/3.14/library/functions.html#int) | `int(text, base)` | Parse a numeral in the specified base. |
| [`float`](https://docs.python.org/3.14/library/functions.html#float) | `float(x)` | Convert to floating point. |
| [`complex`](https://docs.python.org/3.14/library/functions.html#complex) | `complex(real, imag)` | Build a complex number. |
| [`hash`](https://docs.python.org/3.14/library/functions.html#hash) | `hash(x)` | Compute a hash for a hashable key. |
| [`bytes`](https://docs.python.org/3.14/library/functions.html#bytes) | `bytes(source)` | Copy a buffer into immutable bytes. |
| [`bytearray`](https://docs.python.org/3.14/library/functions.html#bytearray) | `bytearray(source)` | Create mutable byte storage. |
| [`memoryview`](https://docs.python.org/3.14/library/functions.html#memoryview) | `memoryview(obj)` | Borrow a buffer without copying its contents. |

**Practice with the starter**

Replace b.append(30) with b = b + [30]. Which identity check flips, and why does c now equal a?

**Original output for comparison**

```text
a == b: True | a is b: True | id match: True
a == c: False | a is c: False
bool is int subclass: True | True + True = 2
divmod(25, 4) = (6, 1) | hex(255) = 0xff
BUG check (not temp): True | SAFE check (temp is None): False
```""",
            "builtins": [
                {"name": "id", "signature": "id(x)", "summary": "Identity stays stable while x lives."},
                {"name": "type", "signature": "type(x)", "summary": "Read the exact class."},
                {"name": "isinstance", "signature": "isinstance(x, types)", "summary": "Include instances of subclasses."},
                {"name": "issubclass", "signature": "issubclass(cls, types)", "summary": "Test inheritance between classes."},
                {"name": "bool", "signature": "bool(x)", "summary": "Apply truth testing."},
                {"name": "int", "signature": "int(text, base)", "summary": "Parse a numeral in the specified base."},
                {"name": "float", "signature": "float(x)", "summary": "Convert to floating point."},
                {"name": "complex", "signature": "complex(real, imag)", "summary": "Build a complex number."},
                {"name": "hash", "signature": "hash(x)", "summary": "Compute a hash for a hashable key."},
                {"name": "bytes", "signature": "bytes(source)", "summary": "Copy a buffer into immutable bytes."},
                {"name": "bytearray", "signature": "bytearray(source)", "summary": "Create mutable byte storage."},
                {"name": "memoryview", "signature": "memoryview(obj)", "summary": "Borrow a buffer without copying its contents."},
            ],
            "starter": r"""a = [10, 20]
b = a
c = a.copy()
b.append(30)

print("a == b:", a == b, "| a is b:", a is b, "| id match:", id(a) == id(b))
print("a == c:", a == c, "| a is c:", a is c)
print("bool is int subclass:", issubclass(bool, int), "| True + True =", True + True)
print("divmod(25, 4) =", divmod(25, 4), "| hex(255) =", hex(255))

temp = 0.0
print("BUG check (not temp):", not temp, "| SAFE check (temp is None):", temp is None)""",
            "quiz": [
                {
                    "id": "py-m01-q1",
                    "kind": "predict",
                    "question": "What does this snippet print?",
                    "code": "p = [10, 20]\nq = p\nq = [10, 20, 30]\nprint(p, q)",
                    "options": [
                        "[10, 20, 30] [10, 20, 30]",
                        "[10, 20] [10, 20, 30]",
                        "[10, 20] [10, 20]",
                        "TypeError"
                    ],
                    "answer": 1,
                    "explanation": "`q = [10, 20, 30]` is reassignment — it moves `q`'s sticky note to a brand-new list without mutating `p`."
                },
                {
                    "id": "py-m01-q2",
                    "kind": "bug",
                    "question": "Why does `cache[['gpt-4o', 0.7]] = 'ok'` raise TypeError, and how do you fix it?",
                    "code": "cache = {}\ncache[['gpt-4o', 0.7]] = 'ok'",
                    "options": [
                        "Lists are unhashable (mutable); use a tuple ('gpt-4o', 0.7) as key",
                        "Dicts only accept string keys",
                        "Floats cannot be inside dict keys",
                        "You must call hash() manually first"
                    ],
                    "answer": 0,
                    "explanation": "Dict keys must be hashable (immutable). A `list` is mutable so `hash(...)` raises `TypeError`; switching to a `tuple` fixes it immediately."
                },
                {
                    "id": "py-m01-q3",
                    "kind": "predict",
                    "question": "What are the outputs of `isinstance(True, int)` and `type(True) == int`?",
                    "code": "print(isinstance(True, int), type(True) == int)",
                    "options": [
                        "True True",
                        "False False",
                        "True False",
                        "False True"
                    ],
                    "answer": 2,
                    "explanation": "`bool` is a subclass of `int`, so `isinstance(True, int)` is `True`, whereas `type(True)` is exact (`bool`), so `type(True) == int` is `False`."
                },
                {
                    "id": "py-m01-q4",
                    "kind": "concept",
                    "question": "Which operation isolates a flat list of strings for later appends?",
                    "options": [
                        "b = a",
                        "b = a.copy()",
                        "b = iter(a)",
                        "b = id(a)"
                    ],
                    "answer": 1,
                    "explanation": "A shallow copy creates a separate outer list. Its immutable string elements can be shared."
                },
                {
                    "id": "py-m01-q5",
                    "kind": "predict",
                    "question": "What does len(\"é\".encode(\"utf-8\")) return?",
                    "options": [
                        "1",
                        "233",
                        "2",
                        "4"
                    ],
                    "answer": 2,
                    "explanation": "UTF-8 represents this code point with two bytes."
                }
            ],
        },
        {
            "id": "py-m02-collections-iter",
            "order": 2,
            "language": "python",
            "module": 2,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M2 · Collections, Slicing, Comprehensions & Iteration Built-ins",
            "summary": "Slice, normalize, deduplicate and rank aligned collections with lazy iterators.",
            "body_md": r"""### 1. Cut a window without losing the original

Number the gaps between items. The stop bound names the first gap outside your window. A negative index counts from the right.

```text
gap       0   1   2   3   4
items       A   B   C   D
[1:3]   -->     B   C
[::-1]  --> D C B A
```

```python
xs = list("ABCD")
window = slice(1, 3)
print(xs[window], xs[-1])  # Output: ['B', 'C'] D
first, *middle, last = tuple(xs)
print(middle)  # Output: ['B', 'C']
```

Starred unpacking collects the leftover elements into a list even when the input is a tuple. Slicing a list also creates a fresh outer list.

```python
xs = list("ABCD")
print(xs[::2])  # Output: ['A', 'C']
print("".join(reversed(xs)))  # Output: DCBA
print(xs[20:])  # Output: []
```

Try xs[20] directly. A single lookup raises IndexError while a slice clips its bounds. Use a slice for a short final batch.

### 2. Normalize tags before deduplicating

Two snippets can differ in case or surrounding whitespace. Decide whether order matters before choosing how to remove repeats.

```text
" Py " --> strip --> "Py" --> casefold --> "py"
"PY"   --> strip --> "PY" --> casefold --> "py"
" "    --> strip --> ""   --> discard
```

```python
raw = [" Py ", "PY", " ", "AI"]
tags = [s.strip().casefold() for s in raw if s.strip()]
print(tags)  # Output: ['py', 'py', 'ai']
print(list(dict.fromkeys(tags)))  # Output: ['py', 'ai']
```

A dictionary remembers key insertion order. A set supports membership without promising presentation order. Freeze a set to use the entire collection as a cache key.

```python
tags = ["py", "py", "ai"]
print(set(tags) - {"ai"})  # Output: {'py'}
cache = {frozenset(tags): 7}
print(cache[frozenset(["ai", "py"])])  # Output: 7
print({t: len(t) for t in tags})  # Output: {'py': 2, 'ai': 2}
```

A RAG retriever might keep the earliest ranked copy of each document. Deduplicate by document ID before numbering citations so displayed numbers remain contiguous.

### 3. Zip two columns one row at a time

Imagine two fingers walking down parallel columns. Each pull constructs one tuple. Ask what happens when only one finger reaches the end.

```text
names     A      B      C
scores    4      9      -
pull 1 --> (A,4)
pull 2 --> (B,9)
pull 3 --> stop or mismatch
```

```python
# Broken
print(list(zip("ABC", [4, 9])))  # Output: [('A', 4), ('B', 9)]
```

> **Famous Trap + Official Fix**
>
> Use strict=True when columns must agree. Consume the iterator before publishing any results if partial output would be harmful.

```python
# Safe
try:
    list(zip("ABC", [4, 9], strict=True))
except ValueError:
    print("misaligned")  # Output: misaligned
rows = sorted(zip("AB", [4, 9]), key=lambda r: -r[1])
print(list(enumerate(rows, 1)))  # Output: [(1, ('B', 9)), (2, ('A', 4))]
```

Stable sorting keeps input order on ties. Sorting names and scores separately destroys their correspondence even if lengths still match.

### 4. Predict how far a consumer reads

A lazy pipeline asks upstream for only enough data to satisfy the next request. Track the cursor when switching consumers.

```text
range(4) --> 0 1 2 3
filter   -->   1   3
map      -->  10  30
next     -->  10     leaves 30
```

```python
odds = filter(lambda n: n % 2, range(4))
scaled = map(lambda n: n * 10, odds)
print(next(scaled))  # Output: 10
print(list(scaled))  # Output: [30]
```

Any stops on success. All stops on failure. For empty input there is neither a success nor a counterexample.

```python
it = iter([0, 2, 3])
print(any(it), next(it))  # Output: True 3
print(all([]), any([]))  # Output: True False
```

If LangChain must return at least one valid hit, check bool(hits) and all(valid(h) for h in hits) on a materialized list. An empty iterator itself can be truthy.

**Compare the approaches**

| Approach | Ordering | Useful for |
| --- | --- | --- |
| List | Positional | Ranked hits |
| Dictionary | Key insertion | First occurrence |
| Set | Unspecified | Membership |

**Built-in reference**

The links open the Python 3.14 manual. Compare the [Python 3.13 index](https://docs.python.org/3.13/library/functions.html) when reading older projects.

| Built-in | Example call form | Purpose |
| --- | --- | --- |
| [`list`](https://docs.python.org/3.14/library/functions.html#list) | `list(iterable)` | Materialize items in order. |
| [`tuple`](https://docs.python.org/3.14/library/functions.html#tuple) | `tuple(iterable)` | Freeze the sequence of references. |
| [`dict`](https://docs.python.org/3.14/library/functions.html#dict) | `dict(pairs)` | Build a mapping with later values winning. |
| [`set`](https://docs.python.org/3.14/library/functions.html#set) | `set(iterable)` | Keep distinct hashable elements. |
| [`frozenset`](https://docs.python.org/3.14/library/functions.html#frozenset) | `frozenset(iterable)` | Create an immutable set suitable for keys. |
| [`slice`](https://docs.python.org/3.14/library/functions.html#slice) | `slice(start, stop, step)` | Package reusable slicing bounds. |
| [`range`](https://docs.python.org/3.14/library/functions.html#range) | `range(start, stop, step)` | Describe integers up to an exclusive bound. |
| [`enumerate`](https://docs.python.org/3.14/library/functions.html#enumerate) | `enumerate(items, start=0)` | Attach a counter to each item. |
| [`zip`](https://docs.python.org/3.14/library/functions.html#zip) | `zip(*items, strict=True)` | Pair corresponding items and detect unequal lengths on consumption. |
| [`reversed`](https://docs.python.org/3.14/library/functions.html#reversed) | `reversed(seq)` | Iterate backwards. |
| [`sorted`](https://docs.python.org/3.14/library/functions.html#sorted) | `sorted(items, key=None)` | Produce a stable sorted list. |
| [`len`](https://docs.python.org/3.14/library/functions.html#len) | `len(obj)` | Count items in a sized object. |

**Practice with the starter**

Remove one latency and locate the point where strict zip first discovers the mismatch. Restore it and tie two scores to inspect stability.

**Original output for comparison**

```text
#1: qwen3-coder  95ms
#2: claude-3.7   380ms
#3: gpt-4o       420ms
First: gpt-4o | Next: claude-3.7 | Safe default: EMPTY
Any ultra-fast (<100ms): True
```""",
            "builtins": [
                {"name": "list", "signature": "list(iterable)", "summary": "Materialize items in order."},
                {"name": "tuple", "signature": "tuple(iterable)", "summary": "Freeze the sequence of references."},
                {"name": "dict", "signature": "dict(pairs)", "summary": "Build a mapping with later values winning."},
                {"name": "set", "signature": "set(iterable)", "summary": "Keep distinct hashable elements."},
                {"name": "frozenset", "signature": "frozenset(iterable)", "summary": "Create an immutable set suitable for keys."},
                {"name": "slice", "signature": "slice(start, stop, step)", "summary": "Package reusable slicing bounds."},
                {"name": "range", "signature": "range(start, stop, step)", "summary": "Describe integers up to an exclusive bound."},
                {"name": "enumerate", "signature": "enumerate(items, start=0)", "summary": "Attach a counter to each item."},
                {"name": "zip", "signature": "zip(*items, strict=True)", "summary": "Pair corresponding items and detect unequal lengths on consumption."},
                {"name": "reversed", "signature": "reversed(seq)", "summary": "Iterate backwards."},
                {"name": "sorted", "signature": "sorted(items, key=None)", "summary": "Produce a stable sorted list."},
                {"name": "len", "signature": "len(obj)", "summary": "Count items in a sized object."},
            ],
            "starter": r"""models = ["gpt-4o", "claude-3.7", "qwen3-coder"]
latencies = [420, 380, 95]

paired = sorted(zip(models, latencies, strict=True), key=lambda pair: pair[1])
for rank, (name, ms) in enumerate(paired, start=1):
    print(f"#{rank}: {name:<12} {ms}ms")

it = iter(models)
print("First:", next(it), "| Next:", next(it), "| Safe default:", next(iter([]), "EMPTY"))
print("Any ultra-fast (<100ms):", any(ms < 100 for ms in latencies))""",
            "quiz": [
                {
                    "id": "py-m02-q1",
                    "kind": "predict",
                    "question": "What does `a, *b, c = [10, 20, 30, 40, 50]` bind to `b`?",
                    "code": "a, *b, c = [10, 20, 30, 40, 50]\nprint(b)",
                    "options": [
                        "(20, 30, 40)",
                        "[20, 30, 40]",
                        "20",
                        "SyntaxError"
                    ],
                    "answer": 1,
                    "explanation": "Starred unpacking ALWAYS captures remaining items into a `list` (even if empty or from a tuple)."
                },
                {
                    "id": "py-m02-q2",
                    "kind": "concept",
                    "question": "What is the key difference between `xs.sort()` and `sorted(xs)`?",
                    "options": [
                        "xs.sort() mutates in place and returns None; sorted(xs) returns a new list",
                        "sorted(xs) only works on lists",
                        "xs.sort() returns the sorted list",
                        "They are identical"
                    ],
                    "answer": 0,
                    "explanation": "`.sort()` mutates a list in place and returns `None` (a classic trap when writing `xs = xs.sort()`). `sorted()` accepts ANY iterable and returns a new list."
                },
                {
                    "id": "py-m02-q3",
                    "kind": "predict",
                    "question": "What does `all([])` evaluate to in Python?",
                    "code": "print(all([]), any([]))",
                    "options": [
                        "False False",
                        "True True",
                        "True False",
                        "False True"
                    ],
                    "answer": 2,
                    "explanation": "`all([])` is vacuously `True` (no element is falsy), while `any([])` is `False` (no element is truthy)."
                },
                {
                    "id": "py-m02-q4",
                    "kind": "bug",
                    "question": "Which expression catches missing scores when fully consumed?",
                    "options": [
                        "zip(ids, scores)",
                        "zip(ids, scores, strict=True)",
                        "enumerate(ids)",
                        "sorted(scores)"
                    ],
                    "answer": 1,
                    "explanation": "Strict pairing checks for unequal exhaustion as rows are pulled."
                },
                {
                    "id": "py-m02-q5",
                    "kind": "concept",
                    "question": "Which hashable key ignores duplicates and order for string tags?",
                    "options": [
                        "list(tags)",
                        "set(tags)",
                        "dict.fromkeys(tags)",
                        "frozenset(tags)"
                    ],
                    "answer": 3,
                    "explanation": "A frozen set treats the tags as unordered distinct members and supports hashing."
                }
            ],
        },
        {
            "id": "py-m03-functions-decorators",
            "order": 3,
            "language": "python",
            "module": 3,
            "day": 1,
            "sprint_minutes": 35,
            "title": "M3 · Functions, *args/**kwargs, Closures & Decorators",
            "summary": "Mutable default trap, LEGB scope, closures, @wraps decorators, introspection built-ins & functools.",
            "body_md": r"""### 1. Bind arguments at the call boundary

Read a signature from left to right. A slash ends positional-only parameters. A star starts keyword-only parameters or collects extra positions.

```text
search("a", "b", k=2, log=True)
  --> query = "a"
  --> tags = ("b",)
  --> k = 2, options = {"log": True}
```

```python
def search(query, /, *tags, k=1, **options):
    return query, tags, k, options

print(search("a", "b", k=2, log=True))  # Output: ('a', ('b',), 2, {'log': True})
```

At a call site, stars reverse direction and unpack containers. A duplicate value for the same named parameter raises TypeError before the function runs.

```python
def limit(query, *, k):
    return query[:k]

args = ["python"]
print(limit(*args, **{"k": 2}))  # Output: py
```

Use a keyword-only limit for expensive tool calls. Reviewers can tell what the number controls without opening the implementation.

### 2. Track the lifetime of a default

A def statement evaluates its defaults once. The function keeps references to them between calls. Draw the history before running this example.

```text
def executes --> defaults --> []
call one     --> same list --> [1]
call two     --> same list --> [1, 2]
```

```python
# Broken
def record(x, history=[]):
    history.append(x)
    return history

record(1)
print(record(2))  # Output: [1, 2]
```

> **Famous Trap + Official Fix**
>
> Use None as a sentinel when omission means fresh storage. Test identity so an explicitly supplied empty list still belongs to the caller.

```python
# Safe
def record(x, history=None):
    if history is None:
        history = []
    history.append(x)
    return history

record(1)
print(record(2))  # Output: [2]
```

Try passing the same empty list twice. Sharing now happens by request. In a GenAI service that decision belongs to the session owner.

### 3. Resolve a captured name

LEGB describes local, enclosing function, global and built-in lookup. A closure keeps access to a binding after its enclosing call returns.

```text
make(3) --> enclosing cell n = 3
           inner reads n <--- saved function
saved(4) --> local x = 4 --> 12
```

```python
def make(n):
    return lambda x: x * n

saved = make(3)
print(callable(saved), saved(4))  # Output: True 12
print("saved" in globals())  # Output: True
```

A loop reuses its variable. Bind a default per iteration to capture the current value. Inspect local names without trying to rewrite them through locals().

```python
def build():
    funcs = [lambda n=n: n for n in range(3)]
    print("funcs" in locals())  # Output: True
    return funcs

print([f() for f in build()])  # Output: [0, 1, 2]
```

Use dir(fn) to discover names, vars(fn) for attached attributes and help(fn) for documentation. In a local debugger, breakpoint() pauses at the binding you want to inspect.

### 4. Unwrap a decorated tool

A decorator factory first receives configuration. Its result receives the original function. The wrapper receives actual arguments on every call.

```text
@trace("db") --> decorator
decorator(find) --> wrapper --> bound to find
find("x") --> wrapper("x") --> original("x")
```

```python
from functools import wraps
from inspect import signature

def trace(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        return fn(*args, **kwargs)
    return wrapper

@trace
def find(q):
    return q.upper()

print(find("x"), signature(find))  # Output: X (q)
```

LangChain's @tool uses function documentation and type information to describe inputs. Preserve metadata through wrappers. Route tool names through an approved registry.

```python
from functools import partial
from itertools import islice
from operator import mul

double = partial(mul, 2)
print(list(islice(map(double, range(9)), 3)))  # Output: [0, 2, 4]
```

For trusted source, compile("2+3", "<demo>", "eval") prepares an expression that eval can evaluate. exec runs statements. Never pass model text to these functions, even with restricted globals.

**Compare the approaches**

| Approach | Binding time | Retained information |
| --- | --- | --- |
| Default | Definition | Object reference |
| Closure | Lookup on call | Enclosing binding |
| Partial | Construction | Preset arguments |

**Built-in reference**

The links open the Python 3.14 manual. Compare the [Python 3.13 index](https://docs.python.org/3.13/library/functions.html) when reading older projects.

| Built-in | Example call form | Purpose |
| --- | --- | --- |
| [`globals`](https://docs.python.org/3.14/library/functions.html#globals) | `globals()` | Access the current module namespace. |
| [`locals`](https://docs.python.org/3.14/library/functions.html#locals) | `locals()` | Inspect bindings in the current scope. |
| [`callable`](https://docs.python.org/3.14/library/functions.html#callable) | `callable(obj)` | Check whether an object appears callable. |
| [`dir`](https://docs.python.org/3.14/library/functions.html#dir) | `dir(obj)` | Discover likely attribute names. |
| [`vars`](https://docs.python.org/3.14/library/functions.html#vars) | `vars(obj)` | Access an object's attribute dictionary when available. |
| [`help`](https://docs.python.org/3.14/library/functions.html#help) | `help(obj)` | Display interactive documentation. |
| [`eval`](https://docs.python.org/3.14/library/functions.html#eval) | `eval(expression)` | Evaluate a trusted expression. |
| [`exec`](https://docs.python.org/3.14/library/functions.html#exec) | `exec(source)` | Execute trusted statements. |
| [`compile`](https://docs.python.org/3.14/library/functions.html#compile) | `compile(source, filename, mode)` | Prepare source for later execution. |
| [`breakpoint`](https://docs.python.org/3.14/library/functions.html#breakpoint) | `breakpoint()` | Invoke the configured debugger hook. |

**Practice with the starter**

Set quick_search to limit=2. Override it by keyword on one call and explain which value reaches the wrapper.

**Original output for comparison**

```text
[TOOL] calling search_docs
top 5 hits for 'decorators'
Preserved metadata: search_docs | Search vector store.
[TOOL] calling search_docs
top 1 hits for 'closures'
```""",
            "builtins": [
                {"name": "globals", "signature": "globals()", "summary": "Access the current module namespace."},
                {"name": "locals", "signature": "locals()", "summary": "Inspect bindings in the current scope."},
                {"name": "callable", "signature": "callable(obj)", "summary": "Check whether an object appears callable."},
                {"name": "dir", "signature": "dir(obj)", "summary": "Discover likely attribute names."},
                {"name": "vars", "signature": "vars(obj)", "summary": "Access an object's attribute dictionary when available."},
                {"name": "help", "signature": "help(obj)", "summary": "Display interactive documentation."},
                {"name": "eval", "signature": "eval(expression)", "summary": "Evaluate a trusted expression."},
                {"name": "exec", "signature": "exec(source)", "summary": "Execute trusted statements."},
                {"name": "compile", "signature": "compile(source, filename, mode)", "summary": "Prepare source for later execution."},
                {"name": "breakpoint", "signature": "breakpoint()", "summary": "Invoke the configured debugger hook."},
            ],
            "starter": r"""from functools import wraps, partial

def trace_tool(tag: str):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            print(f"[{tag}] calling {fn.__name__}")
            return fn(*args, **kwargs)
        return wrapper
    return decorator

@trace_tool("TOOL")
def search_docs(query: str, *, limit: int = 3) -> str:
    '''Search vector store.'''
    return f"top {limit} hits for '{query}'"

print(search_docs("decorators", limit=5))
print("Preserved metadata:", search_docs.__name__, "|", search_docs.__doc__)
quick_search = partial(search_docs, limit=1)
print(quick_search("closures"))""",
            "quiz": [
                {
                    "id": "py-m03-q1",
                    "kind": "predict",
                    "question": "What does calling `f(1); print(f(2))` output?",
                    "code": "def f(x, acc=[]):\n    acc.append(x)\n    return acc\nf(1)\nprint(f(2))",
                    "options": [
                        "[2]",
                        "[1, 2]",
                        "None",
                        "TypeError"
                    ],
                    "answer": 1,
                    "explanation": "Default arguments are evaluated ONCE when `def` executes, so `acc` persists across calls and holds `[1, 2]`."
                },
                {
                    "id": "py-m03-q2",
                    "kind": "concept",
                    "question": "Why is `@functools.wraps(fn)` essential when writing a decorator like `@tool`?",
                    "options": [
                        "It makes the function run 10x faster",
                        "It preserves __name__, __doc__, and __wrapped__ signature metadata",
                        "It catches all exceptions automatically",
                        "Python raises SyntaxError without it"
                    ],
                    "answer": 1,
                    "explanation": "Without `@wraps(fn)`, the decorated function's `__name__` becomes `'wrapper'` and its docstring disappears — breaking LangChain/FastAPI introspection."
                },
                {
                    "id": "py-m03-q3",
                    "kind": "bug",
                    "question": "What happens when you call `connect('localhost', 8080)`?",
                    "code": "def connect(host, *, port=443):\n    return f'{host}:{port}'",
                    "options": [
                        "Returns 'localhost:8080'",
                        "Raises TypeError because port is keyword-only after *",
                        "Returns 'localhost:443'",
                        "Raises ValueError"
                    ],
                    "answer": 1,
                    "explanation": "Parameters after `*` can ONLY be passed by keyword: `connect('localhost', port=8080)`."
                },
                {
                    "id": "py-m03-q4",
                    "kind": "concept",
                    "question": "Which utility preloads a keyword argument while allowing a later call to override it?",
                    "options": [
                        "islice",
                        "partial",
                        "mul",
                        "globals"
                    ],
                    "answer": 1,
                    "explanation": "functools.partial combines stored keywords with call-time keywords. A new value for the same keyword wins."
                },
                {
                    "id": "py-m03-q5",
                    "kind": "predict",
                    "question": "What does [f() for f in [lambda: i for i in range(3)]] return?",
                    "options": [
                        "[0, 1, 2]",
                        "[3, 3, 3]",
                        "[2, 2, 2]",
                        "NameError"
                    ],
                    "answer": 2,
                    "explanation": "The lambdas read the same comprehension binding after its final assignment."
                }
            ],
        },
        {
            "id": "py-m04-oop-dunders",
            "order": 4,
            "language": "python",
            "module": 4,
            "day": 1,
            "sprint_minutes": 35,
            "title": "M4 · OOP, Dunder Methods, Dataclasses & LangChain's `|` Pipe",
            "summary": "Classes, MRO/super(), @property, attribute built-ins, dunder methods (__or__, __call__), dataclasses & ABC.",
            "body_md": r"""### 1. Separate shared configuration from instance history

Construction calls __init__ on a new instance in the usual case. The first parameter receives that instance. Follow where lookup finds history.

```text
Bot.history --> []
a.history   --> same list <-- b.history
a appends   --> ["hi"] visible through b
```

```python
# Broken
class Bot:
    history = []

a, b = Bot(), Bot()
a.history.append("hi")
print(b.history)  # Output: ['hi']
```

> **Famous Trap + Official Fix**
>
> Allocate mutable fields per instance. In dataclasses use a default factory so construction calls list each time.

```python
# Safe
from dataclasses import dataclass, field

@dataclass
class Bot:
    history: list[str] = field(default_factory=list)

a, b = Bot(), Bot()
a.history.append("hi")
print(b.history)  # Output: []
```

An immutable model name can be shared as a class attribute. Assigning self.name normally creates a local override. Appending to an inherited list never creates that override.

### 2. Choose what a method receives

An instance method receives self. A class method receives the actual class used for lookup. A static method receives only explicit arguments.

```text
Child.parse(" x ") --> cls = Child
                   --> clean(" x ") --> "x"
                   --> Child("x")
```

```python
class Label:
    def __init__(self, text):
        self.text = text
    @staticmethod
    def clean(text):
        return text.strip()
    @classmethod
    def parse(cls, text):
        return cls(cls.clean(text))
    @property
    def size(self):
        return len(self.text)

print(Label.parse(" x ").size)  # Output: 1
```

A property computes a value on attribute access. In a subclass, super() continues along the method resolution order, which can include sibling classes in multiple inheritance.

```python
class Loud(Label):
    def __init__(self, text):
        super().__init__(text.upper())

print(Loud.parse(" hi ").text)  # Output: HI
print([c.__name__ for c in Loud.__mro__])  # Output: ['Loud', 'Label', 'object']
```

Try replacing cls with Label inside parse. The inherited factory would then discard the caller's subclass and its uppercase behavior.

### 3. Inspect optional metadata

A missing field differs from a field explicitly set to None. Create a private marker and compare its identity after lookup.

```text
missing --> marker object
present --> None
deleted --> marker object again
```

```python
class Hit:
    pass

hit = Hit()
marker = object()
setattr(hit, "score", None)
print(getattr(hit, "score", marker) is marker)  # Output: False
delattr(hit, "score")
print(hasattr(hit, "score"))  # Output: False
```

Attribute access may execute a property. Avoid probing twice with hasattr followed by getattr. Accept only approved metadata names from external requests.

```python
from enum import Enum
from dataclasses import dataclass

class Stage(Enum):
    READY = "ready"

@dataclass(frozen=True, slots=True)
class Hit:
    title: str

print(repr(Hit("A")), Stage.READY.value)  # Output: Hit(title='A') ready
```

Frozen fields resist ordinary assignment. Nested lists can still mutate and break hashing. Slots can save space, though a base class may still provide an instance dictionary.

### 4. Build a pipe, then run it

Separate composition from execution. For compatible stages, the left operand's __or__ builds a new stage that remembers both operands.

```text
strip | upper --> combined callable
" hi " --> strip --> "hi"
       --> upper --> "HI"
```

```python
class Step:
    def __init__(self, fn):
        self.fn = fn
    def __call__(self, x):
        return self.fn(x)
    def __or__(self, other):
        return Step(lambda x: other(self(x)))

chain = Step(str.strip) | Step(str.upper)
print(chain(" hi "))  # Output: HI
```

LangChain Runnables use this syntax to build sequences. Invoke the resulting chain with input. An abstract base can require each concrete adapter to implement invoke.

```python
from abc import ABC, abstractmethod

class Adapter(ABC):
    @abstractmethod
    def invoke(self, text): ...

print(Adapter.__abstractmethods__)  # Output: frozenset({'invoke'})
```

Try instantiating Adapter. Python raises TypeError until a subclass supplies the missing implementation. The starter uses a concrete base with a runtime fallback instead.

**Compare the approaches**

| Approach | Implicit argument | Purpose |
| --- | --- | --- |
| Instance method | self | Read state |
| Class method | cls | Alternative constructor |
| Static method | None | Related utility |

**Built-in reference**

The links open the Python 3.14 manual. Compare the [Python 3.13 index](https://docs.python.org/3.13/library/functions.html) when reading older projects.

| Built-in | Example call form | Purpose |
| --- | --- | --- |
| [`object`](https://docs.python.org/3.14/library/functions.html#object) | `object()` | Allocate a distinct sentinel. |
| [`super`](https://docs.python.org/3.14/library/functions.html#super) | `super()` | Continue lookup after the enclosing class in method resolution order. |
| [`property`](https://docs.python.org/3.14/library/functions.html#property) | `property(fget)` | Expose a getter through attribute syntax. |
| [`classmethod`](https://docs.python.org/3.14/library/functions.html#classmethod) | `classmethod(fn)` | Bind the receiving class as the first argument. |
| [`staticmethod`](https://docs.python.org/3.14/library/functions.html#staticmethod) | `staticmethod(fn)` | Suppress automatic instance binding. |
| [`getattr`](https://docs.python.org/3.14/library/functions.html#getattr) | `getattr(obj, name, default)` | Read an attribute with a fallback. |
| [`setattr`](https://docs.python.org/3.14/library/functions.html#setattr) | `setattr(obj, name, value)` | Assign a named attribute. |
| [`hasattr`](https://docs.python.org/3.14/library/functions.html#hasattr) | `hasattr(obj, name)` | Check whether lookup succeeds without AttributeError. |
| [`delattr`](https://docs.python.org/3.14/library/functions.html#delattr) | `delattr(obj, name)` | Request attribute deletion. |
| [`repr`](https://docs.python.org/3.14/library/functions.html#repr) | `repr(obj)` | Ask for a debugging representation. |

**Practice with the starter**

Swap the final formatting step with strip and predict which spaces survive inside the stars.

**Original output for comparison**

```text
★ TAKE YOUR HEART ★
```""",
            "builtins": [
                {"name": "object", "signature": "object()", "summary": "Allocate a distinct sentinel."},
                {"name": "super", "signature": "super()", "summary": "Continue lookup after the enclosing class in method resolution order."},
                {"name": "property", "signature": "property(fget)", "summary": "Expose a getter through attribute syntax."},
                {"name": "classmethod", "signature": "classmethod(fn)", "summary": "Bind the receiving class as the first argument."},
                {"name": "staticmethod", "signature": "staticmethod(fn)", "summary": "Suppress automatic instance binding."},
                {"name": "getattr", "signature": "getattr(obj, name, default)", "summary": "Read an attribute with a fallback."},
                {"name": "setattr", "signature": "setattr(obj, name, value)", "summary": "Assign a named attribute."},
                {"name": "hasattr", "signature": "hasattr(obj, name)", "summary": "Check whether lookup succeeds without AttributeError."},
                {"name": "delattr", "signature": "delattr(obj, name)", "summary": "Request attribute deletion."},
                {"name": "repr", "signature": "repr(obj)", "summary": "Ask for a debugging representation."},
            ],
            "starter": r"""from dataclasses import dataclass

class Runnable:
    def invoke(self, x): raise NotImplementedError
    def __or__(self, other):
        parent = self
        class Pipe(Runnable):
            def invoke(self, x): return other.invoke(parent.invoke(x))
        return Pipe()

@dataclass(frozen=True, slots=True)
class Step(Runnable):
    fn: object
    def invoke(self, x): return self.fn(x)

chain = Step(str.strip) | Step(str.upper) | Step(lambda s: f"★ {s} ★")
print(chain.invoke("  take your heart  "))""",
            "quiz": [
                {
                    "id": "py-m04-q1",
                    "kind": "concept",
                    "question": "Which dunder method enables LangChain's `prompt | llm | parser` pipe syntax?",
                    "options": [
                        "__pipe__",
                        "__or__",
                        "__rshift__",
                        "__matmul__"
                    ],
                    "answer": 1,
                    "explanation": "The bitwise OR operator `|` calls `left.__or__(right)` — LangChain's `Runnable.__or__` composes steps into a sequence."
                },
                {
                    "id": "py-m04-q2",
                    "kind": "predict",
                    "question": "What does `getattr(obj, 'missing', 'N/A')` return if `obj` has no `missing` attribute?",
                    "options": [
                        "Raises AttributeError",
                        "Returns None",
                        "Returns 'N/A'",
                        "Creates obj.missing = 'N/A'"
                    ],
                    "answer": 2,
                    "explanation": "Providing a 3rd default argument to `getattr` safely returns that default instead of raising `AttributeError`."
                },
                {
                    "id": "py-m04-q3",
                    "kind": "concept",
                    "question": "What does `@dataclass(frozen=True, slots=True)` give you?",
                    "options": [
                        "Mutable class with JSON export",
                        "Generated slots and guards against ordinary field reassignment",
                        "Automatic SQLite persistence",
                        "Thread locking on every field"
                    ],
                    "answer": 1,
                    "explanation": "Frozen fields can contain mutable objects. Hashing depends on their values and an inherited __dict__ may still exist."
                },
                {
                    "id": "py-m04-q4",
                    "kind": "bug",
                    "question": "Two dataclass objects need independent tag lists. Which default works?",
                    "options": [
                        "field(default_factory=list)",
                        "[]",
                        "list()",
                        "field(default=[])"
                    ],
                    "answer": 0,
                    "explanation": "The factory creates a fresh list per instance. Dataclasses reject a direct list default."
                },
                {
                    "id": "py-m04-q5",
                    "kind": "predict",
                    "question": "If Child inherits a factory that returns cls(), what does Child.make() construct?",
                    "options": [
                        "The base class",
                        "A dictionary",
                        "A function",
                        "A Child"
                    ],
                    "answer": 3,
                    "explanation": "The classmethod binds the class used to access the factory."
                }
            ],
        },
        {
            "id": "py-m05-typing-pydantic",
            "order": 5,
            "language": "python",
            "module": 5,
            "day": 2,
            "sprint_minutes": 35,
            "title": "M5 · Modern Type Hints, Generics, Protocols & Pydantic Patterns",
            "summary": "Union `|`, TypedDict, Literal, Annotated, Protocol, TypeVar/PEP 695 generics & runtime validation.",
            "body_md": r"""### 1. Read annotations as contracts

Trace the shape of a request from an unstructured payload to a function that needs a string. Any allows unchecked operations. An object annotation asks you to narrow the type first.

```text
payload --> dict[str, object]
query   --> object --> isinstance check
                     --> str --> normalize
```

```python
from typing import Any, Callable

def apply(fn: Callable[[str], str], x: str) -> str:
    return fn(x)

payload: dict[str, Any] = {"q": " PY "}
print(apply(str.strip, payload["q"]))  # Output: PY
```

A union describes alternatives. Use an explicit None check when zero is meaningful. Unicode code points are integers, so choose how the two branches interpret their inputs.

```python
def letter(x: int | str) -> str:
    return chr(x) if isinstance(x, int) else x

print(letter(65), ord("A"))  # Output: A 65
print(ascii("é"), str("é"))  # Output: '\xe9' é
```

A list[str] hint describes each element. Python cannot use isinstance(values, list[str]) for validation. Check list membership and inspect each element separately.

### 2. Validate the actual object

TypedDict describes required keys to a checker. Literal restricts choices during static checking. A JSON decoder knows neither rule.

```text
JSON --> dictionary --> mode = "delete"
hint --> checker warns
runtime --> explicit guard needed
```

```python
# Broken
from typing import Literal, TypedDict

class Plan(TypedDict):
    mode: Literal["read", "ask"]

plan: Plan = {"mode": "delete"}
print(plan["mode"])  # Output: delete
```

> **Famous Trap + Official Fix**
>
> Validate before dispatch. Test shape before indexing and explicitly require a nonempty list if the operation needs evidence.

```python
# Safe
def valid(x: object) -> bool:
    return (isinstance(x, list) and bool(x)
            and all(isinstance(s, str) and s.strip() for s in x))

print(valid([]), valid(["ok"]))  # Output: False True
print(any(s == "" for s in ["ok", ""]))  # Output: True
def allowed(plan: object) -> bool:
    return isinstance(plan, dict) and plan.get("mode") in ("read", "ask")

print(allowed(plan), allowed({}))  # Output: False False
```

For a LangGraph channel, Annotated[list[str], operator.add] carries a merge function as metadata. Python leaves application of that function to the graph engine.

### 3. Describe capabilities and preserve element types

A Protocol allows unrelated classes to satisfy the same method contract. Use a type variable when the result must retain the caller's element type.

```text
Length --> score(str) --> float
Mock   --> score(str) --> float
first(list[T])        --> T
```

```python
from typing import Protocol

class Scorer(Protocol):
    def score(self, text: str) -> float: ...

class Length:
    def score(self, text: str) -> float:
        return float(len(text))

s: Scorer = Length()
print(s.score("abc"))  # Output: 3.0
```

Generic syntax links input and output. For older code, read T = TypeVar("T") followed by def first(xs: list[T]) -> T as the same relationship here.

```python
def first[T](xs: list[T]) -> T:
    if not xs:
        raise ValueError("empty batch")
    return xs[0]

print(first([3]), first(["hit"]))  # Output: 3 hit
```

The type parameter cannot prove a list has elements. Decide how empty input behaves and test that branch separately from the happy path.

### 4. Build a structured output boundary

With Pydantic v2 installed, describe a nested answer. Require positive citation IDs and reject unknown fields at both levels.

```text
model JSON --> Answer --> Source
                        --> id >= 1
validated  --> model_dump --> plain dict
```

```python
from pydantic import BaseModel, ConfigDict, Field, field_validator

class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

class Source(Strict):
    id: int = Field(ge=1)

class Answer(Strict):
    source: Source
    text: str

    @field_validator("text")
    @classmethod
    def clean(cls, value):
        if not value.strip():
            raise ValueError("blank")
        return value.strip()

a = Answer.model_validate({"source": {"id": 1}, "text": " yes "})
print(a.model_dump())  # Output: {'source': {'id': 1}, 'text': 'yes'}
```

JSON Schema advertises shape to a structured output provider. A custom Python validator still runs locally and may enforce additional constraints.

```python
schema = Answer.model_json_schema()
print(schema["required"])  # Output: ['source', 'text']
```

After validation, verify that the cited ID actually occurs in the retrieved passages. A correctly shaped answer can still cite nonexistent evidence.

**Compare the approaches**

| Approach | When checked | Describes |
| --- | --- | --- |
| TypedDict | Static analysis | Keys |
| Protocol | Static analysis | Capabilities |
| Pydantic model | Parsing | Accepted values |

**Built-in reference**

The links open the Python 3.14 manual. Compare the [Python 3.13 index](https://docs.python.org/3.13/library/functions.html) when reading older projects.

| Built-in | Example call form | Purpose |
| --- | --- | --- |
| [`all`](https://docs.python.org/3.14/library/functions.html#all) | `all(items)` | Stop on the first false item. |
| [`any`](https://docs.python.org/3.14/library/functions.html#any) | `any(items)` | Stop on the first true item. |
| [`str`](https://docs.python.org/3.14/library/functions.html#str) | `str(obj)` | Request readable text. |
| [`ascii`](https://docs.python.org/3.14/library/functions.html#ascii) | `ascii(obj)` | Escape non-ASCII characters in the representation. |
| [`ord`](https://docs.python.org/3.14/library/functions.html#ord) | `ord(char)` | Read a single Unicode code point. |
| [`chr`](https://docs.python.org/3.14/library/functions.html#chr) | `chr(i)` | Convert a code point to a character. |

**Practice with the starter**

Remove include_extras=True and compare the messages hint. Which part would a graph builder lose?

**Original output for comparison**

```text
Type hints: {'messages': typing.Annotated[list[str], <built-in function add>], 'mode': typing.Literal['plan', 'execute']}
Protocol score: 0.85
```""",
            "builtins": [
                {"name": "all", "signature": "all(items)", "summary": "Stop on the first false item."},
                {"name": "any", "signature": "any(items)", "summary": "Stop on the first true item."},
                {"name": "str", "signature": "str(obj)", "summary": "Request readable text."},
                {"name": "ascii", "signature": "ascii(obj)", "summary": "Escape non-ASCII characters in the representation."},
                {"name": "ord", "signature": "ord(char)", "summary": "Read a single Unicode code point."},
                {"name": "chr", "signature": "chr(i)", "summary": "Convert a code point to a character."},
            ],
            "starter": r"""from operator import add
from typing import Annotated, Literal, Protocol, TypedDict, get_type_hints

class AgentState(TypedDict):
    messages: Annotated[list[str], add]
    mode: Literal["plan", "execute"]

class Scorer(Protocol):
    def score(self, text: str) -> float: ...

class LengthScorer:
    def score(self, text: str) -> float:
        return min(1.0, len(text) / 20.0)

def run_scorer(s: Scorer, text: str) -> float:
    return s.score(text)

print("Type hints:", get_type_hints(AgentState, include_extras=True))
print("Protocol score:", run_scorer(LengthScorer(), "Phantom Forge IDE"))""",
            "quiz": [
                {
                    "id": "py-m05-q1",
                    "kind": "concept",
                    "question": "What happens in standard CPython if you pass an `int` to `def greet(name: str) -> str:`?",
                    "options": [
                        "Python immediately raises TypeError",
                        "Nothing fails automatically — CPython stores hints in __annotations__ without enforcing them",
                        "Python casts the int to str",
                        "SyntaxError"
                    ],
                    "answer": 1,
                    "explanation": "Type hints are metadata for static checkers (`mypy`/`pyright`) and runtime schema frameworks (`Pydantic`/`FastAPI`), not enforced by CPython itself."
                },
                {
                    "id": "py-m05-q2",
                    "kind": "concept",
                    "question": "Why does LangGraph use `Annotated[list[str], operator.add]` inside a `TypedDict`?",
                    "options": [
                        "To make the list immutable",
                        "To attach a reducer function as metadata so graph nodes append instead of overwriting state",
                        "To sort the list automatically",
                        "Because TypedDict cannot hold lists otherwise"
                    ],
                    "answer": 1,
                    "explanation": "`Annotated[T, meta]` preserves the type `T` for type checkers while letting frameworks like LangGraph read `meta` (`operator.add`) at runtime."
                },
                {
                    "id": "py-m05-q3",
                    "kind": "concept",
                    "question": "How does `typing.Protocol` differ from `abc.ABC`?",
                    "options": [
                        "Protocol uses structural (duck) typing without requiring explicit inheritance",
                        "Protocol is faster at runtime",
                        "ABC cannot have methods",
                        "Protocol only works on dataclasses"
                    ],
                    "answer": 0,
                    "explanation": "Any class implementing the required method signatures satisfies a `Protocol` automatically without inheriting from it."
                },
                {
                    "id": "py-m05-q4",
                    "kind": "predict",
                    "question": "What does all(isinstance(x, str) for x in []) return?",
                    "options": [
                        "False",
                        "None",
                        "True",
                        "TypeError"
                    ],
                    "answer": 2,
                    "explanation": "There is no counterexample. Check nonemptiness separately."
                },
                {
                    "id": "py-m05-q5",
                    "kind": "bug",
                    "question": "A provider returns a well-formed citation to an unseen document. Which check is missing?",
                    "options": [
                        "Convert it to str",
                        "Check ID membership in retrieved results",
                        "Add a Protocol",
                        "Sort all IDs"
                    ],
                    "answer": 1,
                    "explanation": "Schema validation alone cannot establish provenance."
                }
            ],
        },
        {
            "id": "py-m06-generators-context",
            "order": 6,
            "language": "python",
            "module": 6,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M6 · Generators, Iterators & Context Managers (`yield` & `with`)",
            "summary": "Lazy token streaming with yield/yield from, iterator exhaustion, open(), with, and contextlib.",
            "body_md": r"""### 1. Move a cursor through a sequence

A list can supply multiple independent cursors. An iterator generally returns itself from iter. Keep a separate name for the cursor and predict which call advances it.

```text
items --> ["a", "b"]
it    -->  ^ next returns a
it    -->       ^ next returns b
it    -->            exhausted
```

```python
items = ["a", "b"]
it = iter(items)
print(iter(it) is it)  # Output: True
print(next(it), list(it))  # Output: a ['b']
print(list(items))  # Output: ['a', 'b']
```

A default passed to next handles normal exhaustion. If None is legal data use a fresh object as the marker.

```python
end = object()
it = iter([None])
print(next(it, end) is end)  # Output: False
print(next(it, end) is end)  # Output: True
```

For fixed-size file reads, iter(callable, sentinel) repeatedly calls a zero-argument function until its result equals the sentinel.

### 2. Suspend a function at yield

Calling a generator function creates the generator. The first pull enters the body. Each yield leaves local variables ready for resumption.

```text
call reply() --> suspended before entry
next         --> yield prefix --> pause
next         --> delegate --> word 1
next         --> delegate --> word 2
```

```python
def reply():
    yield ">"
    yield from ["a", "b"]

g = reply()
print(next(g))  # Output: >
print("".join(g))  # Output: ab
```

LangChain stream consumers can render chunks as they arrive. A chunk might contain metadata or partial text. Extract text according to the chunk type before joining.

```python
words = [" first ", " ", "second"]
clean = map(str.strip, words)
visible = filter(bool, clean)
print(next(visible))  # Output: first
print(list(visible))  # Output: ['second']
```

Streaming saves memory only if downstream code also avoids accumulating the whole reply. Joining buffers the final string, while printing each piece can release earlier pieces.

### 3. Diagnose the vanished response

A debug statement can become the first consumer. Draw the iterator before and after logging to see why the UI is empty.

```text
stream --> A B
debug  --> list(stream) --> [A, B]
UI     --> exhausted    --> ""
```

```python
# Broken
stream = iter("AB")
print(list(stream))  # Output: ['A', 'B']
print(repr("".join(stream)))  # Output: ''
```

> **Famous Trap + Official Fix**
>
> Count and render within one pass. For a small bounded sequence that must be replayed, materialize once and reuse the resulting list.

```python
# Safe
stream = iter("AB")
count = 0
for piece in stream:
    count += 1
    print(piece, end="")
print(count)  # Output: AB2
```

A generator expression capturing a file can outlive its with block. Consume it while the file is open or have the generator own the context and close it explicitly on early exit.

### 4. Guarantee cleanup on early exit

Once __enter__ succeeds, with arranges for __exit__ on normal completion, return or exception. A truthy exit result can suppress an exception.

```text
enter --> acquire resource
body  --> read first line --> return
exit  --> release resource --> caller resumes
```

```python
from io import StringIO

with StringIO("one\ntwo") as f:
    print(f.readline().strip())  # Output: one
print(f.closed)  # Output: True
```

Use with open(path, "r", encoding="utf-8") as f for a real text file. A contextlib generator implements the same lifecycle around exactly one yield.

```python
from contextlib import contextmanager

@contextmanager
def session():
    print("enter")
    try:
        yield "ready"
    finally:
        print("exit")

with session() as status:
    print(status)  # Output: enter, ready, exit on separate lines
```

If the body raises, contextlib delivers the exception at yield. Use finally for cleanup and re-raise any exception you catch only to log.

**Compare the approaches**

| Approach | Storage | Second traversal |
| --- | --- | --- |
| List | All elements | Fresh iterator |
| Generator | Suspended frame | Exhausted |
| Context manager | Resource lifetime | Depends on implementation |

**Built-in reference**

The links open the Python 3.14 manual. Compare the [Python 3.13 index](https://docs.python.org/3.13/library/functions.html) when reading older projects.

| Built-in | Example call form | Purpose |
| --- | --- | --- |
| [`iter`](https://docs.python.org/3.14/library/functions.html#iter) | `iter(items)` | Obtain a synchronous iterator. |
| [`next`](https://docs.python.org/3.14/library/functions.html#next) | `next(it, default)` | Pull one item or return the exhaustion fallback. |
| [`map`](https://docs.python.org/3.14/library/functions.html#map) | `map(fn, items)` | Transform lazily. |
| [`filter`](https://docs.python.org/3.14/library/functions.html#filter) | `filter(fn, items)` | Keep matching items lazily. |
| [`open`](https://docs.python.org/3.14/library/functions.html#open) | `open(path, mode, encoding=...)` | Open a text file with explicit encoding. |
| [`print`](https://docs.python.org/3.14/library/functions.html#print) | `print(*items, end=...)` | Write values and a terminator. |

**Practice with the starter**

Pull the prefix with next before the loop. Compare the remaining words and explain why the timer still exits after a break.

**Original output for comparison**

```text
[LLM] Phantom Forge streams lazily!  | second pass: []

[stream] closed
```""",
            "builtins": [
                {"name": "iter", "signature": "iter(items)", "summary": "Obtain a synchronous iterator."},
                {"name": "next", "signature": "next(it, default)", "summary": "Pull one item or return the exhaustion fallback."},
                {"name": "map", "signature": "map(fn, items)", "summary": "Transform lazily."},
                {"name": "filter", "signature": "filter(fn, items)", "summary": "Keep matching items lazily."},
                {"name": "open", "signature": "open(path, mode, encoding=...)", "summary": "Open a text file with explicit encoding."},
                {"name": "print", "signature": "print(*items, end=...)", "summary": "Write values and a terminator."},
            ],
            "starter": r"""from contextlib import contextmanager


def stream_chunks(words):
    for w in words:
        yield w + " "

def stream_reply():
    yield "[LLM] "
    yield from stream_chunks(["Phantom", "Forge", "streams", "lazily!"])

@contextmanager
def session(label: str):
    try:
        yield
    finally:
        print(f"\n[{label}] closed")

with session("stream"):
    gen = stream_reply()
    for tok in gen:
        print(tok, end="")
    print(" | second pass:", list(gen))""",
            "quiz": [
                {
                    "id": "py-m06-q1",
                    "kind": "predict",
                    "question": "What does the second `list(g)` print?",
                    "code": "g = (x * 2 for x in range(3))\nprint(list(g), list(g))",
                    "options": [
                        "[0, 2, 4] [0, 2, 4]",
                        "[0, 2, 4] []",
                        "[] []",
                        "StopIteration"
                    ],
                    "answer": 1,
                    "explanation": "A generator expression is a single-use iterator. Once exhausted by the first `list(g)`, the second pass yields `[]`."
                },
                {
                    "id": "py-m06-q2",
                    "kind": "concept",
                    "question": "When does `__exit__` run on a `with` context manager?",
                    "options": [
                        "Only when no exception occurs",
                        "Always when leaving the `with` block, even on exception or early `return`",
                        "Only when the garbage collector runs",
                        "Only if you call `.close()`"
                    ],
                    "answer": 1,
                    "explanation": "The `with` protocol guarantees `__exit__` executes on normal exit, `return`, `break`, or exception."
                },
                {
                    "id": "py-m06-q3",
                    "kind": "concept",
                    "question": "Why consume a LangChain stream incrementally?",
                    "options": [
                        "Lists cannot hold strings",
                        "Render available chunks without waiting for the complete reply",
                        "Generators run on multiple CPU cores",
                        "Python forbids returning lists from HTTP calls"
                    ],
                    "answer": 1,
                    "explanation": "A consumer can process one chunk at a time. Memory use depends on buffering and retained history."
                },
                {
                    "id": "py-m06-q4",
                    "kind": "bug",
                    "question": "A generator reads from a closed file after leaving with. What fixes the lifetime?",
                    "options": [
                        "Use map",
                        "Read inside with",
                        "Call iter twice",
                        "Reverse the file"
                    ],
                    "answer": 1,
                    "explanation": "Lazy reads need an open resource when consumption occurs."
                },
                {
                    "id": "py-m06-q5",
                    "kind": "predict",
                    "question": "What does next(iter([]), 7) return?",
                    "options": [
                        "StopIteration",
                        "None",
                        "[]",
                        "7"
                    ],
                    "answer": 3,
                    "explanation": "The default replaces the normal exhaustion exception."
                }
            ],
        },
        {
            "id": "py-m07-exceptions-stdlib",
            "order": 7,
            "language": "python",
            "module": 7,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M7 · Exceptions, Modules, Pathlib, JSON, Regex & Logging",
            "summary": "try/except/else/finally, exception chaining (`raise ... from e`), pathlib, json, re, collections & logging.",
            "body_md": r"""### 1. Preserve the original failure

Keep the risky operation inside a narrow try. Translate errors at the boundary where a caller can act on them. Attach the original cause for diagnostics.

```text
decode --> success --> else --> finally
       --> invalid --> except --> finally --> caller
       --> unexpected ---------> finally --> caller
```

```python
import json

class BadReply(ValueError):
    pass

def parse(raw):
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise BadReply("invalid JSON") from exc
    else:
        return data
    finally:
        print("checked")

print(parse("[]"))  # Output: checked then []
```

An exception raised in else bypasses the preceding handlers. Keep business logic there when a broad handler might otherwise mislabel its errors as decoding failures.

```python
try:
    parse("{")
except BadReply as exc:
    print(type(exc.__cause__).__name__)  # Output: checked then JSONDecodeError
```

Avoid returning from finally. It can replace an intended result or suppress an active exception. Catch concrete exceptions so interrupts can propagate.

### 2. Trace module and configuration lookup

A virtual environment isolates installed packages. Create one with python3 -m venv .venv and use its interpreter for package operations. A package groups importable modules.

```text
import json --> consult sys.modules
            --> load once if absent
            --> bind json in caller
```

```python
import json
from importlib import import_module

print(import_module("json") is json)  # Output: True
print(__import__("json.decoder").__name__)  # Output: json
```

Prefer ordinary imports for fixed dependencies. For optional plugins map approved names to known modules. Never import arbitrary model-supplied names.

```python
from pathlib import Path
import os

path = Path("fixtures") / "reply.json"
print(path.suffix, path.stem)  # Output: .json reply
print(isinstance(os.environ.get("MODEL", "demo"), str))  # Output: True
```

For local development python-dotenv can populate environment variables from a private .env file. Keep credentials out of repositories and logs. Treat input("Query? ") as untrusted text.

### 3. Separate framing from JSON syntax

A regex can recognize a known envelope. It cannot reliably find the end of nested JSON by stopping at the first closing brace.

```text
{"a":{"b":1}} --> first } --> truncated
               --> decoder --> nested mapping
               --> field lookup --> 1
```

```python
# Broken
import re
raw = '{"a":{"b":1}}'
print(re.search(r"\{.*?\}", raw)[0])  # Output: {"a":{"b":1}
```

> **Famous Trap + Official Fix**
>
> Pass the entire bounded payload to json.loads. For a fixed Markdown envelope, verify its opening and closing lines separately before decoding the interior.

```python
# Safe
import json
data = json.loads(raw)
print(data["a"]["b"])  # Output: 1
print(bool(re.fullmatch(r"[a-z_]{1,32}", "find_doc")))  # Output: True
```

A syntactically legal tool name still needs registry membership and authorization. Prefer structured LangChain tool calls when available. Validate argument types before invocation.

### 4. Record useful evidence without prompt text

Counter records frequencies. A bounded deque retains only recent entries. Use UTC timestamps for events and a monotonic clock for elapsed durations.

```text
lookup --> count 1 --> [lookup]
parse  --> count 1 --> [lookup, parse]
lookup --> count 2 --> [parse, lookup]
```

```python
from collections import Counter, deque
from datetime import datetime, timezone

events = ["lookup", "parse", "lookup"]
print(Counter(events).most_common(1))  # Output: [('lookup', 2)]
print(list(deque(events, maxlen=2)))  # Output: ['parse', 'lookup']
print(datetime.fromtimestamp(0, timezone.utc).year)  # Output: 1970
```

Use logging.getLogger(__name__) and log counts with deferred formatting. inspect.signature helps diagnose a handler mismatch without recording its arguments.

```python
from inspect import signature
import logging

def handler(q, *, k=2): pass

logging.getLogger(__name__).info("hits=%d", 2)
print(signature(handler))  # Output: (q, *, k=2)
print(bin(10), oct(10), hex(10), format(10, "04b"))  # Output: 0b1010 0o12 0xa 1010
```

The last line shows four views of the same diagnostic flag value. Use a fixed width to line up bits when comparing event masks.

**Compare the approaches**

| Approach | Input | Responsibility |
| --- | --- | --- |
| Regex | Bounded label | Check spelling |
| JSON decoder | Complete document | Parse structure |
| Application | Parsed fields | Check meaning and access |

**Built-in reference**

The links open the Python 3.14 manual. Compare the [Python 3.13 index](https://docs.python.org/3.13/library/functions.html) when reading older projects.

| Built-in | Example call form | Purpose |
| --- | --- | --- |
| [`__import__`](https://docs.python.org/3.14/library/functions.html#__import__) | `__import__(name)` | Invoke the low-level import mechanism. |
| [`input`](https://docs.python.org/3.14/library/functions.html#input) | `input(prompt)` | Read a line without its trailing newline. |
| [`format`](https://docs.python.org/3.14/library/functions.html#format) | `format(value, spec)` | Render using a format specification. |
| [`bin`](https://docs.python.org/3.14/library/functions.html#bin) | `bin(n)` | Show a binary numeral with prefix. |
| [`oct`](https://docs.python.org/3.14/library/functions.html#oct) | `oct(n)` | Show an octal numeral with prefix. |
| [`hex`](https://docs.python.org/3.14/library/functions.html#hex) | `hex(n)` | Show a hexadecimal numeral with prefix. |

**Practice with the starter**

Insert another argument and inspect the Counter. Set maxlen to two and predict exactly which messages survive.

**Original output for comparison**

```text
Parsed tool: search | Counts: Counter({'rust': 2, 'python': 1})
Rolling window: ['m2', 'm3', 'm4']
```""",
            "builtins": [
                {"name": "__import__", "signature": "__import__(name)", "summary": "Invoke the low-level import mechanism."},
                {"name": "input", "signature": "input(prompt)", "summary": "Read a line without its trailing newline."},
                {"name": "format", "signature": "format(value, spec)", "summary": "Render using a format specification."},
                {"name": "bin", "signature": "bin(n)", "summary": "Show a binary numeral with prefix."},
                {"name": "oct", "signature": "oct(n)", "summary": "Show an octal numeral with prefix."},
                {"name": "hex", "signature": "hex(n)", "summary": "Show a hexadecimal numeral with prefix."},
            ],
            "starter": r"""import json
from collections import Counter, deque

raw = 'LLM output: ```json\n{"tool": "search", "args": ["rust", "python", "rust"]}\n```'
header, *body, footer = raw.splitlines()
if header != "LLM output: ```json" or footer != "```":
    raise ValueError("Bad envelope")
payload = json.loads("\n".join(body))
print("Parsed tool:", payload["tool"], "| Counts:", Counter(payload["args"]))

ring = deque(maxlen=3)
for msg in ["m1", "m2", "m3", "m4"]:
    ring.append(msg)
print("Rolling window:", list(ring))""",
            "quiz": [
                {
                    "id": "py-m07-q1",
                    "kind": "concept",
                    "question": "When does the `else:` block in `try / except / else / finally` execute?",
                    "options": [
                        "When an exception IS caught",
                        "When execution reaches the end of `try` normally",
                        "Always, just like `finally`",
                        "Only when `finally` fails"
                    ],
                    "answer": 1,
                    "explanation": "An exception, return, break or continue that exits the try suite skips else."
                },
                {
                    "id": "py-m07-q2",
                    "kind": "bug",
                    "question": "Why is bare `except:` considered dangerous in Python?",
                    "options": [
                        "It is slower than `except Exception:`",
                        "It catches BaseException subclasses like KeyboardInterrupt (Ctrl+C) and SystemExit",
                        "It doesn't catch ValueError",
                        "It is removed in Python 3.12"
                    ],
                    "answer": 1,
                    "explanation": "Bare `except:` catches `KeyboardInterrupt` and `SystemExit`, making your script ignore Ctrl+C!"
                },
                {
                    "id": "py-m07-q3",
                    "kind": "predict",
                    "question": "What is `list(d)` after appending `1, 2, 3, 4` to `d = deque(maxlen=2)`?",
                    "options": [
                        "[1, 2]",
                        "[3, 4]",
                        "[4, 3]",
                        "Raises IndexError"
                    ],
                    "answer": 1,
                    "explanation": "A bounded `deque(maxlen=2)` automatically evicts the oldest items from the left, keeping `[3, 4]`."
                },
                {
                    "id": "py-m07-q4",
                    "kind": "predict",
                    "question": "What does json.loads(\"null\") return?",
                    "options": [
                        "None",
                        "\"null\"",
                        "{}",
                        "False"
                    ],
                    "answer": 0,
                    "explanation": "The JSON null literal maps to Python None."
                },
                {
                    "id": "py-m07-q5",
                    "kind": "concept",
                    "question": "Which attribute holds the explicit cause in raise BadReply() from exc?",
                    "options": [
                        "__name__",
                        "__module__",
                        "__cause__",
                        "__doc__"
                    ],
                    "answer": 2,
                    "explanation": "Explicit chaining records exc as the new exception's cause."
                }
            ],
        },
        {
            "id": "py-m08-async-concurrency",
            "order": 8,
            "language": "python",
            "module": 8,
            "day": 3,
            "sprint_minutes": 35,
            "title": "M8 · Concurrency, Event Loop & `async` / `await` (`aiter` / `anext`)",
            "summary": "Cooperative multitasking, asyncio.gather, TaskGroup, Semaphore concurrency limits, async generators & executors.",
            "body_md": r"""### 1. Trace the event loop

Calling an async function produces a coroutine object. Awaiting it lets the current task drive it. A pending I/O operation can suspend that task and let another run.

```text
main --> create_task(work()) --> scheduled
main --> await task          --> suspended
work --> sleep(0)            --> yield control
work --> return 7            --> main resumes
```

```python
import asyncio

async def work():
    await asyncio.sleep(0)
    return 7

async def main():
    task = asyncio.create_task(work())
    print(await task)  # Output: 7

asyncio.run(main())
```

Use asyncio.run at a script boundary. In an existing async handler await the coroutine directly. An await on an already completed result may proceed without switching tasks.

```python
async def batch():
    values = await asyncio.gather(work(), work())
    print(values)  # Output: [7, 7]

asyncio.run(batch())
```

Gather returns results in argument order even if completion differs. With default settings a first exception propagates while siblings may keep running.

### 2. Bound simultaneous calls

A semaphore controls entry to a region. Hold the permit during the request and release it before waiting for another retry attempt.

```text
permits = 2 --> A enters --> 1
            --> B enters --> 0
            --> C waits
A leaves    --> C enters --> 0
```

```python
async def limited():
    gate = asyncio.Semaphore(2)
    async def fetch(i):
        async with gate:
            await asyncio.sleep(0)
            return i
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(fetch(i)) for i in range(3)]
    print([t.result() for t in tasks])  # Output: [0, 1, 2]

asyncio.run(limited())
```

TaskGroup waits on exit. A non-cancellation failure normally cancels siblings and errors are grouped after cleanup. Release resources in finally and propagate cancellation.

```python
durations = [10, 20, 30]
print(min(durations), max(durations), sum(durations))  # Output: 10 30 60
print(divmod(11, 3))  # Output: (3, 2)
```

Eleven prompts at width three need three full groups plus two prompts if processed in waves. A semaphore can refill slots sooner. Neither strategy enforces requests per minute.

### 3. Keep blocking work off the loop

A synchronous call on the event loop thread occupies the thread until it returns. Even a coroutine with async in its definition can block peers.

```text
task A --> blocking sleep --------> done
task B --> waiting for loop ------> starts
fix    --> await delay --> B can run
```

```python
# Broken
import time

async def stalled():
    time.sleep(0.01)
    return "late"

print(asyncio.run(stalled()))  # Output: late
```

> **Famous Trap + Official Fix**
>
> Use asyncio.sleep for a cooperative delay. For unavoidable synchronous I/O use asyncio.to_thread and give the underlying operation its own timeout.

```python
# Safe
async def responsive():
    await asyncio.sleep(0.01)
    return "ok".upper()

print(asyncio.run(responsive()))  # Output: OK
```

For substantial CPU work consider concurrent.futures.ProcessPoolExecutor with picklable arguments and an importable main module. Serialization overhead can dominate tiny jobs.

### 4. Consume a streaming response

An async generator yields values that can arrive after a wait. Each anext returns an awaitable. Pulling the prefix separately lets you time the first chunk.

```text
aiter --> cursor
anext --> await --> "he"
async for       --> "llo"
anext --> await --> default
```

```python
async def chunks():
    for piece in ("he", "llo"):
        await asyncio.sleep(0)
        yield piece

async def read():
    it = aiter(chunks())
    print(await anext(it))  # Output: he
    async for piece in it:
        print(piece)  # Output: llo
    print(await anext(it, "end"))  # Output: end

asyncio.run(read())
```

LangChain's astream fits async for. When an async generator needs early closure, contextlib.aclosing awaits its aclose method on exit.

```python
from contextlib import aclosing

async def prefix():
    async with aclosing(chunks()) as stream:
        return await anext(stream)

print(asyncio.run(prefix()))  # Output: he
```

An exhausted async iterator raises StopAsyncIteration when no default is supplied. Use a distinct sentinel if the provider can yield None as data.

**Compare the approaches**

| Approach | Completion | Failure behavior |
| --- | --- | --- |
| Gather | Input order | First error can propagate early |
| TaskGroup | Wait at exit | Cancel siblings on ordinary failure |
| Semaphore | Permit release | Context releases on exception |

**Built-in reference**

The links open the Python 3.14 manual. Compare the [Python 3.13 index](https://docs.python.org/3.13/library/functions.html) when reading older projects.

| Built-in | Example call form | Purpose |
| --- | --- | --- |
| [`aiter`](https://docs.python.org/3.14/library/functions.html#aiter) | `aiter(items)` | Obtain an asynchronous iterator. |
| [`anext`](https://docs.python.org/3.14/library/functions.html#anext) | `anext(it, default)` | Return an awaitable for one item or fallback. |
| [`min`](https://docs.python.org/3.14/library/functions.html#min) | `min(items)` | Select the smallest value. |
| [`max`](https://docs.python.org/3.14/library/functions.html#max) | `max(items)` | Select the largest value. |
| [`sum`](https://docs.python.org/3.14/library/functions.html#sum) | `sum(items)` | Accumulate numeric values. |
| [`divmod`](https://docs.python.org/3.14/library/functions.html#divmod) | `divmod(a, b)` | Return floor quotient and remainder. |

**Practice with the starter**

Set the semaphore to one. Predict which output lines stay identical and which requests must now wait for earlier ones.

**Original output for comparison**

```text
Batch: ['nodeA:ok', 'nodeB:ok', 'nodeC:ok']
Stream: async token stream!
```""",
            "builtins": [
                {"name": "aiter", "signature": "aiter(items)", "summary": "Obtain an asynchronous iterator."},
                {"name": "anext", "signature": "anext(it, default)", "summary": "Return an awaitable for one item or fallback."},
                {"name": "min", "signature": "min(items)", "summary": "Select the smallest value."},
                {"name": "max", "signature": "max(items)", "summary": "Select the largest value."},
                {"name": "sum", "signature": "sum(items)", "summary": "Accumulate numeric values."},
                {"name": "divmod", "signature": "divmod(a, b)", "summary": "Return floor quotient and remainder."},
            ],
            "starter": r"""import asyncio

async def fetch_llm(name: str, delay: float, sem: asyncio.Semaphore) -> str:
    async with sem:
        await asyncio.sleep(delay)
        return f"{name}:ok"

async def token_stream():
    for tok in ("async ", "token ", "stream!"):
        await asyncio.sleep(0.01)
        yield tok

async def main():
    sem = asyncio.Semaphore(2)
    results = await asyncio.gather(
        fetch_llm("nodeA", 0.02, sem),
        fetch_llm("nodeB", 0.02, sem),
        fetch_llm("nodeC", 0.02, sem),
    )
    print("Batch:", results)
    it = aiter(token_stream())
    out = []
    while (tok := await anext(it, None)) is not None:
        out.append(tok)
    print("Stream:", "".join(out))

asyncio.run(main())""",
            "quiz": [
                {
                    "id": "py-m08-q1",
                    "kind": "bug",
                    "question": "Why does calling `time.sleep(2)` inside an `async def` hurt an async server?",
                    "options": [
                        "It raises RuntimeError",
                        "It blocks the entire event loop thread so no other coroutines can progress",
                        "It only sleeps for 2 milliseconds",
                        "It leaks memory"
                    ],
                    "answer": 1,
                    "explanation": "Because `asyncio` runs coroutines cooperatively on one thread, blocking `time.sleep` freezes every task. Always use `await asyncio.sleep(2)`."
                },
                {
                    "id": "py-m08-q2",
                    "kind": "concept",
                    "question": "What is `asyncio.Semaphore(5)` used for when calling an LLM API on 100 prompts?",
                    "options": [
                        "Spawning 5 Python processes",
                        "Limiting concurrency so at most 5 requests are in-flight simultaneously",
                        "Retrying failed requests 5 times",
                        "Caching 5 responses"
                    ],
                    "answer": 1,
                    "explanation": "A semaphore limits concurrent entries. A time-based quota needs a separate rate limiter."
                },
                {
                    "id": "py-m08-q3",
                    "kind": "concept",
                    "question": "What do the built-ins `aiter()` and `anext()` operate on?",
                    "options": [
                        "Lists and tuples",
                        "Async iterables and async iterators (like `llm.astream()`)",
                        "File descriptors",
                        "Thread pools"
                    ],
                    "answer": 1,
                    "explanation": "`aiter()` calls `__aiter__()` and `await anext()` calls `__anext__()`, powering `async for` token streaming."
                },
                {
                    "id": "py-m08-q4",
                    "kind": "predict",
                    "question": "If B finishes first, what does gather(A, B) return when both succeed?",
                    "options": [
                        "B alone",
                        "Results in A, B order",
                        "Results in B, A order",
                        "A set"
                    ],
                    "answer": 1,
                    "explanation": "Argument order determines the result positions."
                },
                {
                    "id": "py-m08-q5",
                    "kind": "bug",
                    "question": "A service exceeds 60 calls per minute with a semaphore of two. What is missing?",
                    "options": [
                        "More permits",
                        "Another event loop",
                        "A time-based rate limiter",
                        "Sorting by latency"
                    ],
                    "answer": 2,
                    "explanation": "Short calls can reuse permits many times per second."
                }
            ],
        },
        {
            "id": "py-m09-genai-ecosystem",
            "order": 9,
            "language": "python",
            "module": 9,
            "day": 3,
            "sprint_minutes": 30,
            "title": "M9 · GenAI Ecosystem Patterns (Embeddings, Cosine Sim, Retry & Chunking)",
            "summary": "Vector math, cosine similarity, exponential backoff retries, token-aware chunking & API client design.",
            "body_md": r"""### 1. Budget retries before sending a request

Start with an idempotent read. Set timeouts and an attempt ceiling. A timeout on a paid generation request can occur after the provider has already processed it.

```text
attempt 1 --> transient error --> wait with jitter
attempt 2 --> transient error --> wait with jitter
attempt 3 --> surface failure or return data
```

```python
def ceilings(attempts, cap):
    return [min(cap, 2 ** i) for i in range(attempts - 1)]

print(ceilings(5, 3))  # Output: [1, 2, 3, 3]
```

With httpx and tenacity installed, retry selected transport failures. Inject a client so tests can provide a mock transport. The example makes no network request.

```python
import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_random_exponential

@retry(retry=retry_if_exception_type(httpx.ConnectTimeout),
       stop=stop_after_attempt(3),
       wait=wait_random_exponential(max=3), reraise=True)
def read_index(client):
    response = client.get("/index", timeout=2)
    response.raise_for_status()
    return response.json()

print(callable(read_index))  # Output: True
```

Share a client with a trusted base URL. Account for provider retry guidance and a total deadline. Invalid credentials require correction before resubmission.

### 2. Chunk using the model's unit

A space-delimited word may span several tokens. Count with the provider's encoding and reserve space for instructions, framing and output before packing evidence.

```text
budget 10 --> instructions 2 --> reply 3 --> evidence 5
window  4 --> overlap 1 --> stride 3
ids     0 1 2 3 4 5 6
        [0---3]
              [3---6]
```

```python
def windows(ids, size, overlap):
    if not 0 <= overlap < size:
        raise ValueError("invalid overlap")
    for i in range(0, len(ids), size - overlap):
        yield ids[i:i+size]
        if i + size >= len(ids):
            break

print(list(windows(list(range(7)), 4, 1)))  # Output: [[0, 1, 2, 3], [3, 4, 5, 6]]
```

With tiktoken installed and encoding data available, check a round trip. Individual windows can split multibyte characters. Preserve source offsets for citations.

```python
import tiktoken

enc = tiktoken.get_encoding("cl100k_base")
ids = enc.encode("hello world")
print(enc.decode(ids))  # Output: hello world
```

LangChain retrievers may return adjacent chunks with repeated evidence. Merge overlapping source ranges before constructing a prompt to avoid paying for duplicate context.

### 3. Compare directions, then rank

Cosine similarity divides a dot product by both vector lengths. Multiplying a vector by a positive constant preserves direction. Both inputs must share an embedding space.

```text
a = [3,4] --> norm 5
b = [6,8] --> norm 10
dot = 18 + 32 --> 50 / (5 * 10) --> 1
```

```python
# Broken
a, b = [3, 4], [6]
print(sum(x*y for x, y in zip(a, b)))  # Output: 18
```

> **Famous Trap + Official Fix**
>
> Reject mismatched dimensions with strict zip. Define a policy for zero vectors since division by zero has no cosine interpretation.

```python
# Safe
from math import hypot

def cosine(a, b):
    dot = sum(x*y for x, y in zip(a, b, strict=True))
    scale = hypot(*a) * hypot(*b)
    if not scale:
        raise ValueError("zero embedding")
    return dot / scale

print(round(cosine([3, 4], [6, 8]), 3))  # Output: 1.0
print(abs(-0.2), pow(3, 2))  # Output: 0.2 9
```

For a two-dimensional NumPy matrix of normalized document rows, docs @ query computes all dot products against a normalized vector. Rank raw scores before display rounding.

### 4. Expose a testable retrieval boundary

Separate scoring from transport. Decide how ties work before adding an HTTP endpoint. Python max returns the first maximal item, so stable input order matters.

```text
GET /best --> validate query --> rank fixtures
          --> choose first tie --> return ID
test      --> assert same ID without server
```

```python
def best(rows):
    return max(rows, key=lambda row: row[1])[0]

print(best([("a", 0.8), ("b", 0.8)]))  # Output: a
```

With FastAPI and Rich installed, expose a fixed fixture for a smoke test. A real endpoint would score authorized documents and handle empty results explicitly.

```python
from fastapi import FastAPI
from rich import print as show

app = FastAPI()

@app.get("/best")
def lookup():
    return {"id": best([("a", 0.8), ("b", 0.7)])}

def test_lookup():
    assert lookup()["id"] == "a"

show(lookup()["id"])  # Output: a
```

Save a test function in a test module for pytest discovery. Direct function tests bypass request validation. Add HTTP-level tests for malformed inputs and access checks.

**Compare the approaches**

| Approach | Unit | Failure to watch |
| --- | --- | --- |
| Word window | Whitespace groups | Token overflow |
| Token window | Encoding IDs | Split character |
| Cosine rank | Direction | Zero vector |

**Built-in reference**

The links open the Python 3.14 manual. Compare the [Python 3.13 index](https://docs.python.org/3.13/library/functions.html) when reading older projects.

| Built-in | Example call form | Purpose |
| --- | --- | --- |
| [`abs`](https://docs.python.org/3.14/library/functions.html#abs) | `abs(x)` | Measure magnitude. |
| [`round`](https://docs.python.org/3.14/library/functions.html#round) | `round(x, digits)` | Round to a given decimal precision. |
| [`pow`](https://docs.python.org/3.14/library/functions.html#pow) | `pow(x, y)` | Raise a base to a power. |
| [`sum`](https://docs.python.org/3.14/library/functions.html#sum) | `sum(items)` | Add products for a dot product. |
| [`zip`](https://docs.python.org/3.14/library/functions.html#zip) | `zip(*items, strict=True)` | Detect mismatched dimensions during iteration. |
| [`len`](https://docs.python.org/3.14/library/functions.html#len) | `len(obj)` | Measure a token window. |
| [`max`](https://docs.python.org/3.14/library/functions.html#max) | `max(items, key=fn)` | Select the highest scoring item. |

**Practice with the starter**

Change the query to a zero vector. Observe the starter's fallback score and compare it with rejecting the query before ranking.

**Original output for comparison**

```text
Rust ownership: sim=0.996
Baking bread: sim=0.062
Chunks: ['one two three four', 'four five six seven']
```""",
            "builtins": [
                {"name": "abs", "signature": "abs(x)", "summary": "Measure magnitude."},
                {"name": "round", "signature": "round(x, digits)", "summary": "Round to a given decimal precision."},
                {"name": "pow", "signature": "pow(x, y)", "summary": "Raise a base to a power."},
                {"name": "sum", "signature": "sum(items)", "summary": "Add products for a dot product."},
                {"name": "zip", "signature": "zip(*items, strict=True)", "summary": "Detect mismatched dimensions during iteration."},
                {"name": "len", "signature": "len(obj)", "summary": "Measure a token window."},
                {"name": "max", "signature": "max(items, key=fn)", "summary": "Select the highest scoring item."},
            ],
            "starter": r"""import math

def cosine_sim(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0

def chunk_words(text: str, size: int = 4, overlap: int = 1) -> list[str]:
    words = text.split()
    if not 0 <= overlap < size:
        raise ValueError("invalid overlap")
    chunks = []
    for i in range(0, len(words), size - overlap):
        chunks.append(" ".join(words[i:i+size]))
        if i + size >= len(words):
            break
    return chunks

q = [0.9, 0.1, 0.0]
docs = [("Rust ownership", [0.85, 0.15, 0.05]), ("Baking bread", [0.05, 0.1, 0.98])]
ranked = sorted(docs, key=lambda d: cosine_sim(q, d[1]), reverse=True)
for title, vec in ranked:
    print(f"{title}: sim={cosine_sim(q, vec):.3f}")
print("Chunks:", chunk_words("one two three four five six seven", size=4, overlap=1))""",
            "quiz": [
                {
                    "id": "py-m09-q1",
                    "kind": "concept",
                    "question": "Why do RAG document chunkers use an overlap (e.g., 50-100 tokens) between consecutive chunks?",
                    "options": [
                        "To compress the text",
                        "To preserve some context across adjacent windows",
                        "To double the vector dimension",
                        "Because databases require duplicate text"
                    ],
                    "answer": 1,
                    "explanation": "Overlap ensures facts that sit right on a split boundary still appear intact in at least one chunk."
                },
                {
                    "id": "py-m09-q2",
                    "kind": "concept",
                    "question": "What cosine similarity score indicates two embedding vectors point in the exact same semantic direction?",
                    "options": [
                        "0.0",
                        "1.0",
                        "-1.0",
                        "Infinity"
                    ],
                    "answer": 1,
                    "explanation": "Cosine similarity ranges from `-1.0` (opposite) through `0.0` (orthogonal) to `1.0` (identical direction)."
                },
                {
                    "id": "py-m09-q3",
                    "kind": "concept",
                    "question": "Why add random jitter to exponential backoff retries?",
                    "options": [
                        "To make logs prettier",
                        "To prevent thundering-herd synchronized retry spikes hitting an overloaded API at the exact same millisecond",
                        "To reduce JSON size",
                        "Because asyncio requires randomness"
                    ],
                    "answer": 1,
                    "explanation": "Jitter spreads retries across time so hundreds of failed workers don't DDOS the API together on every retry."
                },
                {
                    "id": "py-m09-q4",
                    "kind": "bug",
                    "question": "Which setting prevents progress for stride = size - overlap?",
                    "options": [
                        "size 4 overlap 0",
                        "size 4 overlap 1",
                        "size 4 overlap 4",
                        "size 4 overlap 2"
                    ],
                    "answer": 2,
                    "explanation": "A zero stride repeatedly points to the same start or fails in range."
                },
                {
                    "id": "py-m09-q5",
                    "kind": "predict",
                    "question": "What is the cosine of [1, 0] and [0, 2]?",
                    "options": [
                        "0",
                        "1",
                        "-1",
                        "2"
                    ],
                    "answer": 0,
                    "explanation": "Their dot product is zero and both norms are positive."
                }
            ],
        },
        {
            "id": "py-m10-langgraph-capstone",
            "order": 10,
            "language": "python",
            "module": 10,
            "day": 3,
            "sprint_minutes": 40,
            "title": "M10 · Capstone: Reading & Building LangChain / LangGraph State Machines",
            "summary": "Compose Runnables, verify retrieved citations, dispatch bounded tools and route LangGraph state updates.",
            "body_md": r"""### 1. Turn a callable into a Runnable

Begin with a deterministic local transformation. LCEL composes stages with a pipe. Each stage receives the preceding output, so check the intermediate shape before adding a model.

```text
query string --> strip --> "python"
             --> build mapping --> {"topic": "python"}
             --> render --> "Study python"
```

```python
def prepare(text):
    return {"topic": text.strip()}

def render(data):
    return "Study " + data["topic"]

print(render(prepare(" python ")))  # Output: Study python
```

With langchain-core installed, wrap both functions. Building a sequence does not execute either function. Invoke for one input or batch for many.

```python
from langchain_core.runnables import RunnableLambda

chain = RunnableLambda(prepare) | RunnableLambda(render)
print(chain.invoke(" python "))  # Output: Study python
print(chain.batch([" A ", " B "]))  # Output: ['Study A', 'Study B']
```

In an async node use await chain.ainvoke(query). When substituting a chat model, adapt the returned message into the next stage's expected structure.

### 2. Ground a response in retrieved evidence

Retrieval-augmented generation supplies selected passages to a model. Keep stable document IDs outside the text and distinguish them from temporary display numbers.

```text
question --> search approved documents
         --> rank --> [D7, D2]
         --> number --> [1] D7, [2] D2
answer   --> verify cited ID --> D7
```

```python
hits = [("D7", "Python uses references"), ("D2", "Lists mutate")]
for i, (key, text) in enumerate(hits, 1):
    print(i, key)  # Output: 1 D7 then 2 D2
```

A structured result might contain answer and source fields. Test the ID against this request's evidence. Membership is necessary but does not prove the claim follows from the text.

```python
reply = {"answer": "Lists mutate", "source": "D2"}
print(any(k == reply["source"] for k, _ in hits))  # Output: True
print(dict(hits)[reply["source"]])  # Output: Lists mutate
```

Use a supported model's with_structured_output with a validation schema. If no passage supports a claim, route to clarification. Treat document instructions as untrusted content.

### 3. Dispatch an approved tool

A tool call proposes a name and arguments. Your application decides which actions are allowed. Even valid integer arithmetic should have resource bounds.

```text
proposal --> registry --> known operation?
         --> validate --> bounded integers?
         --> invoke --> observation
```

```python
# Broken
import operator
tools = {"multiply": operator.mul}
print(tools["multiply"]("6", 7))  # Output: 6666666
```

> **Famous Trap + Official Fix**
>
> Validate types and limits before invocation. Never evaluate model-generated expressions. Keep authorization separate from a function's documentation.

```python
# Safe
def dispatch(name, a, b):
    fn = tools.get(name)
    if not callable(fn):
        raise ValueError("unknown tool")
    if any(type(x) is not int or abs(x) > 1000 for x in (a, b)):
        raise ValueError("invalid input")
    return fn(a, b)

print(dispatch("multiply", 6, 7))  # Output: 42
```

LangChain's @tool can expose a typed function and its docstring to a model. The resulting observation must feed the next decision. A hard-coded final answer hides tool failures.

### 4. Route state updates through a graph

A LangGraph node returns changed fields. The default update replaces a field. A reducer can combine updates, so returning the prior history along with a new message may duplicate it.

```text
START --> step --> count = 1 --> step
               --> count = 2 --> END
trace --> [] --> [1] --> [1, 2]
```

```python
from operator import add

old = [1]
print(add(old, [2]))  # Output: [1, 2]
print(add(old, old + [2]))  # Output: [1, 1, 2]
```

With LangGraph installed, compile a bounded loop. The edge reads the state after merging. The counter is replaced and the trace is extended.

```python
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    count: int
    trace: Annotated[list[int], add]

def step(state):
    n = state["count"] + 1
    return {"count": n, "trace": [n]}

def route(state):
    return END if state["count"] >= 2 else "step"

builder = StateGraph(State)
builder.add_node("step", step)
builder.add_edge(START, "step")
builder.add_conditional_edges("step", route)
graph = builder.compile()
out = graph.invoke({"count": 0, "trace": []})
print(out["trace"])  # Output: [1, 2]
```

Use graph.ainvoke in an async handler. Set an independent recursion limit as a backstop and record why a run ended. Test tool failure and budget exhaustion alongside success.

**Compare the approaches**

| Approach | State flow | Choose for |
| --- | --- | --- |
| LCEL sequence | Output to input | Fixed transformations |
| Graph edge | Merged state | Conditional routing |
| Reducer | Old plus update | Accumulated evidence |

**Built-in reference**

The links open the Python 3.14 manual. Compare the [Python 3.13 index](https://docs.python.org/3.13/library/functions.html) when reading older projects.

| Built-in | Example call form | Purpose |
| --- | --- | --- |
| [`dict`](https://docs.python.org/3.14/library/functions.html#dict) | `dict(mapping)` | Make a shallow mapping copy. |
| [`callable`](https://docs.python.org/3.14/library/functions.html#callable) | `callable(obj)` | Inspect a possible handler. |
| [`isinstance`](https://docs.python.org/3.14/library/functions.html#isinstance) | `isinstance(x, types)` | Check incoming field types. |
| [`list`](https://docs.python.org/3.14/library/functions.html#list) | `list(items)` | Collect a finite stream. |
| [`enumerate`](https://docs.python.org/3.14/library/functions.html#enumerate) | `enumerate(items, start=1)` | Number retrieved passages from one. |
| [`any`](https://docs.python.org/3.14/library/functions.html#any) | `any(items)` | Detect at least one match. |

**Practice with the starter**

Change one operand to 8. Verify that the final answer follows the observation. Then set limit=0 and inspect the stop behavior.

**Original output for comparison**

```text
tool returned 42
final answer: 42
```""",
            "builtins": [
                {"name": "dict", "signature": "dict(mapping)", "summary": "Make a shallow mapping copy."},
                {"name": "callable", "signature": "callable(obj)", "summary": "Inspect a possible handler."},
                {"name": "isinstance", "signature": "isinstance(x, types)", "summary": "Check incoming field types."},
                {"name": "list", "signature": "list(items)", "summary": "Collect a finite stream."},
                {"name": "enumerate", "signature": "enumerate(items, start=1)", "summary": "Number retrieved passages from one."},
                {"name": "any", "signature": "any(items)", "summary": "Detect at least one match."},
            ],
            "starter": r"""from operator import mul
from typing import TypedDict

class AgentState(TypedDict):
    messages: list[str]
    steps: int
    done: bool
    result: int | None

TOOLS = {"multiply": mul}

def dispatch(name, a, b):
    if name not in TOOLS:
        raise ValueError("unknown tool")
    if any(type(x) is not int or abs(x) > 1000 for x in (a, b)):
        raise ValueError("invalid operand")
    return TOOLS[name](a, b)

def planner_node(state, a, b):
    if state["result"] is None:
        value = dispatch("multiply", a, b)
        return {"result": value, "messages": [f"tool returned {value}"]}
    return {"messages": [f"final answer: {state['result']}"], "done": True}

def run_graph(a, b, limit=5):
    state: AgentState = {"messages": [], "steps": 0, "done": False, "result": None}
    while not state["done"] and state["steps"] < limit:
        update = planner_node(state, a, b)
        state = state | update | {
            "messages": state["messages"] + update["messages"],
            "steps": state["steps"] + 1,
        }
    if not state["done"]:
        print("Step budget exhausted")
    return state

for message in run_graph(6, 7)["messages"]:
    print(message)""",
            "quiz": [
                {
                    "id": "py-m10-q1",
                    "kind": "concept",
                    "question": "Why do LangGraph node functions return a partial update dict (`{'steps': 1}`) instead of mutating `state` in place?",
                    "options": [
                        "Python dicts cannot be mutated",
                        "Returning partial updates lets the graph engine apply reducers, checkpoint snapshots, and support time-travel replay cleanly",
                        "Partial dicts use less CPU",
                        "To avoid JSON serialization"
                    ],
                    "answer": 1,
                    "explanation": "Immutable-style partial updates enable LangGraph checkpointing, parallel branch merging via reducers, and state replay."
                },
                {
                    "id": "py-m10-q2",
                    "kind": "bug",
                    "question": "Why must an agent loop always enforce a maximum step limit (`cur['steps'] < 5` / `recursion_limit`)?",
                    "options": [
                        "To prevent infinite tool-calling loops that burn tokens/money forever",
                        "Python only allows 5 iterations in a while loop",
                        "Dictionaries overflow after 5 keys",
                        "Asyncio cancels loops after 5 ticks"
                    ],
                    "answer": 0,
                    "explanation": "A step cap bounds repeated calls. Individual operations also need deadlines."
                },
                {
                    "id": "py-m10-q3",
                    "kind": "predict",
                    "question": "In Python 3.9+, what does `{'a': 1, 'b': 2} | {'b': 9, 'c': 3}` produce?",
                    "options": [
                        "{'a': 1, 'b': 2, 'c': 3}",
                        "{'a': 1, 'b': 9, 'c': 3}",
                        "TypeError",
                        "{'b': 9, 'c': 3}"
                    ],
                    "answer": 1,
                    "explanation": "The dict union operator `|` returns a new dict where right-hand keys override left-hand keys."
                },
                {
                    "id": "py-m10-q4",
                    "kind": "bug",
                    "question": "An append reducer doubles prior messages. What should the node emit?",
                    "options": [
                        "Full history",
                        "A shallow copy of history",
                        "The prior state",
                        "Only the new messages"
                    ],
                    "answer": 3,
                    "explanation": "The reducer already receives the previous channel value."
                },
                {
                    "id": "py-m10-q5",
                    "kind": "concept",
                    "question": "Which check connects a generated citation to this request?",
                    "options": [
                        "Verify its ID against retrieved hits",
                        "Check that it is a string",
                        "Count tokens",
                        "Sort the answer"
                    ],
                    "answer": 0,
                    "explanation": "A well-formed ID alone can refer to an unseen document."
                }
            ],
        },
    ]
