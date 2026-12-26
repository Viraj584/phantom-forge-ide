"""Python Chapters 15 & 16: Typing/Runtime Validation, Generators & Context Managers."""
from . import build_lesson


def ch15():
    starter = r"""from typing import Literal, TypedDict


class Query(TypedDict):
    kind: Literal["search"]
    limit: int


def build(n: int) -> Query:
    if type(n) is not int or not 1 <= n <= 5:
        raise ValueError("limit must be an int in 1..5")
    return {"kind": "search", "limit": n}


print(build(3))
# Output: {'kind': 'search', 'limit': 3}"""

    body_md = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine building a skyscraper with two different safety checks:
1. **Static Type Checking (`mypy`, `pyright`, IDE hints):** Architects read your blueprints (`TypedDict`, `Protocol`, `def first[T]`) before code runs.
2. **Runtime Boundary Validation (Pydantic v2 / validators):** Security scanners inspect every untrusted JSON payload (HTTP APIs, LLM tool calls) arriving at runtime!

> **The #1 Python typing rule:** CPython does **NOT** enforce annotations at runtime (`x: int = "3"` runs without error!). Annotations are metadata read statically by checkers AND read at runtime by frameworks like **Pydantic v2** to validate JSON and emit tool schemas.

Key Python 3.12+ terms in plain English:
- **Union (`str | None`)**: Either `str` or `None`. Narrow with `is None` — never `if not x:` (since `""` and `0` are falsy!).
- **`TypedDict` & `NotRequired[int]`**: Static schema for a plain `dict`. `NotRequired` allows key *absence*; `str | None` allows a required key to hold `None`.
- **`Literal["search"]`**: Exact allowed constant choices.
- **`Protocol`**: Structural subtyping ("static duck typing") — satisfied by shape without inheritance.
- **`Annotated[T, meta]` & PEP 695 (`def first[T]`, `type Page[T]`)**: Attach inspectable metadata and scope generic type parameters cleanly.

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Python type hints are like sticky-note labels on building blueprints—the architect (`mypy`) catches mix-ups before construction, but the construction crew (`CPython`) never stops someone from stuffing `"3"` into an `int` box! That is why runtime validators like Pydantic read those blueprint notes (`get_type_hints`) at the front door to inspect untrusted JSON before letting it inside.
>
> - **Blueprint Labels Ignored by the Crew** → **`Static Annotations vs CPython Runtime`**: CPython emits zero runtime type-check bytecode (`TypedDict` is a plain `dict` at runtime, and `x: int = "3"` runs without error).
> - **Doorway Scanner Reading Blueprint Notes** → **`Annotated[T, meta] & get_type_hints(include_extras=True)`**: Runtime validators and JSON Schema exporters inspect `Annotated` metadata to enforce strict `int` checks, bounds, and `extra="forbid"`.
> - **Missing Box vs Empty Box** → **`NotRequired[T]` vs `T | None`**: `NotRequired` allows omitting a `TypedDict` key entirely, whereas `str | None` requires the key to be present with either a `str` or `None`.

CPython stores annotations on objects (lazily in Python 3.14 via PEP 649 `__annotate__`) and emits **zero runtime type-check bytecode** for assignments or function calls.

```text
  STATIC WORLD (mypy / pyright)               RUNTIME WORLD (CPython)
  ─────────────────────────────               ───────────────────────
  row: Request = {"kind":"search",            type(row) ──► <class 'dict'>
                  "cursor": None}             (TypedDict has zero runtime wrapper!)

  x: int = "3"   <── STATIC ERROR!            x ──► [ str: "3" ]  (runs cleanly!)

  Annotated[int, FieldRule(1, 5)]             get_type_hints(cls, include_extras=True)
  (checker sees plain int)                    ──► validator enforces strict int in [1, 5]
                                              ──► JSON Schema emits minimum=1, maximum=5
```

Visualizing `TypedDict` key presence vs nullability:
```text
Request:
  "kind"   : Literal["search"]  ──► key REQUIRED, value MUST be "search"
  "cursor" : str | None         ──► key REQUIRED, value may be str OR None
  "limit"  : NotRequired[int]   ──► key OPTIONAL; if present, value is int
```

| Step | Input Payload | Runtime Check | Result | Why |
| --- | --- | --- | --- | --- |
| 1 | `{"kind":"search","limit":2}` | Extra keys `set()`, `type(2) is int`, `1<=2<=5` | Valid `Search` ✓ | Passes strict + range checks. |
| 2 | `{"kind":"search","limit":"2"}` | `type("2") is int` → `False` | `ValidationError(('limit',))` | Strict mode blocks string coercion. |
| 3 | `{"kind":"search","limit":True}` | `type(True) is int` → `False` | `ValidationError(('limit',))` | `isinstance(True, int)` is `True`! |
| 4 | `{"kind":"search","limit":2,"x":1}` | Extra key `{'x'}` found | `ValidationError(('x',))` | `extra="forbid"` catches typos. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): `TypedDict`, `Literal`, `NotRequired` & Explicit `None` Narrowing

```python
from typing import Literal, NotRequired, TypedDict


class Request(TypedDict):
    kind: Literal["search"]
    cursor: str | None
    limit: NotRequired[int]


def describe(row: Request) -> str:
    cursor = row["cursor"]
    start = "first" if cursor is None else f"after:{cursor.upper()}"
    return f"{start} limit={row.get('limit', 3)}"


r1: Request = {"kind": "search", "cursor": None}
r2: Request = {"kind": "search", "cursor": "", "limit": 5}
print(describe(r1), "|", describe(r2))
print("runtime type:", type(r1).__name__)
# Output: first limit=3 | after: limit=5
# Output: runtime type: dict
```

**Try This Experiment:** Replace `cursor is None` with `not cursor` — watch `""` get silently treated as `"first"`!

#### Walkthrough 2 (Subtle Twist): Structural `Protocol` & `Annotated` Metadata

```python
from typing import Annotated, Protocol, get_type_hints

ByteCount = Annotated[int, "bytes"]


class Encoder(Protocol):
    def encode(self, text: str) -> bytes: ...


class Utf8Encoder:  # Satisfies Encoder structurally — NO inheritance!
    def encode(self, text: str) -> bytes:
        return text.encode("utf-8")


def byte_cost(codec: Encoder, text: str) -> ByteCount:
    return len(codec.encode(text))


print("cost of 'é':", byte_cost(Utf8Encoder(), "é"))
print("metadata:", get_type_hints(byte_cost, include_extras=True)["return"].__metadata__)
# Output: cost of 'é': 2
# Output: metadata: ('bytes',)
```

**Try This Experiment:** Call `get_type_hints(byte_cost)` *without* `include_extras=True` and notice Python strips `Annotated` back to plain `int`.

#### Walkthrough 3 (PEP 695 Generics): Scoped Type Parameters & Type Aliases

```python
from collections.abc import Sequence

type Page[T] = tuple[list[T], str | None]


def first[T](values: Sequence[T]) -> T:
    if not values:
        raise ValueError("empty sequence")
    return values[0]


page: Page[int] = ([4, 9], None)
print(first(page[0]), first(("top", "next")))
# Output: 4 top
```

**Try This Experiment:** Call `first(())` — raising `ValueError` still obeys `-> T` because exceptions exit without returning a value.

#### Walkthrough 4 (Production): Pure-Python Strict Boundary Validator & JSON Schema Exporter
Here is the exact mechanism Pydantic v2 runs under the hood — implemented cleanly in ~35 lines of Python stdlib!

```python
from dataclasses import dataclass
import json
from typing import Annotated, Literal, get_args, get_origin, get_type_hints


@dataclass(frozen=True)
class Bounds:
    ge: int
    le: int


class ValidationError(Exception):
    def __init__(self, errors: list[tuple[str, str]]):
        self.errors = errors
        super().__init__(str(errors))


def validate_model(cls, raw_json: str):
    data = json.loads(raw_json)
    hints = get_type_hints(cls, include_extras=True)
    errs = [(k, "extra forbidden") for k in sorted(set(data) - set(hints))]
    for name, hint in hints.items():
        if name not in data:
            errs.append((name, "required"))
            continue
        val, base, rule = data[name], hint, None
        if get_origin(hint) is Annotated:
            base, rule = get_args(hint)[0], get_args(hint)[1]
        if get_origin(base) is Literal and val not in get_args(base):
            errs.append((name, f"expected {get_args(base)}"))
        elif base is int and (type(val) is not int or (rule and not rule.ge <= val <= rule.le)):
            errs.append((name, "strict int out of bounds"))
    if errs:
        raise ValidationError(errs)
    return cls(**data)


def json_schema(cls) -> dict:
    hints, props = get_type_hints(cls, include_extras=True), {}
    for name, hint in hints.items():
        base = get_args(hint)[0] if get_origin(hint) is Annotated else hint
        rule = get_args(hint)[1] if get_origin(hint) is Annotated else None
        if get_origin(base) is Literal:
            props[name] = {"enum": list(get_args(base))}
        elif base is int:
            props[name] = {"type": "integer", "minimum": rule.ge, "maximum": rule.le}
    return {"type": "object", "properties": props, "required": list(hints), "additionalProperties": False}


@dataclass(frozen=True)
class Search:
    kind: Literal["search"]
    limit: Annotated[int, Bounds(1, 5)]


ok = validate_model(Search, '{"kind":"search","limit":2}')
print("ok:", ok, "| schema max:", json_schema(Search)["properties"]["limit"]["maximum"])
try:
    validate_model(Search, '{"kind":"search","limit":"2","typo":1}')
except ValidationError as err:
    print("errors:", [loc for loc, _ in err.errors])
# Output: ok: Search(kind='search', limit=2) | schema max: 5
# Output: errors: ['typo', 'limit']
```

Production **Pydantic v2** equivalent (used across FastAPI & LangChain):
```text
# from pydantic import BaseModel, ConfigDict, Field, ValidationError
# class Search(BaseModel):
#     model_config = ConfigDict(strict=True, extra="forbid")
#     kind: Literal["search"]
#     limit: Annotated[int, Field(ge=1, le=5)]
# query  = Search.model_validate_json('{"kind":"search","limit":2}')
# schema = Search.model_json_schema()   # Publish directly to LLM tool APIs!
```

**Try This Experiment:** Pass `'{"kind":"search","limit":true}'` to `validate_model` and confirm `type(val) is not int` catches `bool` cleanly!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Construct | Checked Statically? | Enforced at Runtime? | Runtime Type | Best For |
| --- | --- | --- | --- | --- |
| `TypedDict` | Yes | **No** | Plain `dict` | Zero-overhead static typing of dicts |
| `Protocol` | Yes | **No** | Interface | Decoupled structural contracts |
| `@dataclass` | Yes | **No** | Custom class | Clean internal domain records |
| `Annotated[T, meta]` | Checker sees `T` | Only via `get_type_hints` | `_AnnotatedAlias` | Validation constraints & DI markers |
| Pydantic v2 `BaseModel` | Yes | **Yes!** | Model instance | Untrusted JSON, HTTP APIs, LLM tools |

> **Famous Trap + Official Fix**
> **Trusting `TypedDict` or `x: int` at an External Boundary:** Annotations never stop untrusted JSON (`{"limit": "five"}` or `{"limt": 3}`) from entering your program at runtime!
> **Official Fix:** Validate untrusted payloads once at the system boundary (strict types, bounds, `extra="forbid"`), then pass the validated typed record downstream.

**Quick Reference (Fluent Python 2e & Effective Python 3e)**

| Signature | Behavior |
| --- | --- |
| `TypedDict` | Specify expected keys/types of a `dict` for static analysis. |
| `Literal[values]` | Restrict a type to exact constant values. |
| `NotRequired[T]` | Allow a `TypedDict` key to be omitted completely. |
| `Protocol` | Define structural compatibility without subclassing. |
| `Annotated[T, meta]` | Attach runtime-inspectable metadata to a type. |
| `get_type_hints(obj, include_extras=True)` | Resolve runtime annotations preserving `Annotated` metadata. |
| `collections.abc.Sequence[T]` | Read-only ordered sequence protocol (`list`, `tuple`, `str`). |
| `type Page[T] = ...` | PEP 695 generic type alias syntax (Python 3.12+). |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Treat every incoming JSON message from an LLM like an unopened package at airport security: verify it's actually a box (`dict`), ban any unapproved extra compartments, make sure the number dial isn't a disguised Yes/No switch (`bool`), and lock the approved order in a frozen case.
>
> - **Simple Rule** → **Engineering Invariant**: Verify `isinstance(raw, dict)`, forbid extra keys via `set(raw) - ALLOWED_KEYS`, enforce strict `type(limit) is int` in `1..10`, and validate `cursor` as `str | None`.
> - **What Breaks First** → **Real Failure Mode**: Trusting `TypedDict` alone lets malformed JSON pass at runtime, `isinstance(True, int)` accepts JSON `true` as `limit=1`, and allowing unknown keys silently masks typos or injected fields like `"admin": 1`.

**Problem:** Build a **Strict Boundary Tool-Call Parser** (`parse_tool_call`) turning raw LLM JSON into a frozen `ToolCall` (`tool`, `limit` in `1..10`, optional `cursor: str | None`) with zero false positives.

- **Contract:** Input: JSON `str`. Output: frozen `ToolCall` or `ValueError`. Invariant: no unknown key, no `bool` masquerading as `int`, no out-of-range `limit`, no non-object JSON passes.
- **Edge-Case Interrogation:** JSON list `"[1, 2]"` → reject non-`dict`. `"limit": true` → `type(limit) is not int` rejects `bool`. Extra key `"admin": 1` → reject via `set(raw) - ALLOWED_KEYS`.
- **Plain-English Plan + Hand-Trace:** Decode JSON → verify `dict` → forbid unknown keys → check `tool` allowlist → check strict `int` range → check `cursor`.

| Step | Payload | Check | Outcome |
| --- | --- | --- | --- |
| 1 | `'{"tool":"search","limit":3}'` | All checks pass; `cursor=None` | `ToolCall('search', 3, None)` ✓ |
| 2 | `'{"tool":"search","limit":true}'` | `type(True) is int` → `False` | `ValueError` (bool blocked) ✓ |
| 3 | `'{"tool":"search","limit":3,"admin":1}'` | Extra key `['admin']` | `ValueError` (extra blocked) ✓ |

```python
from dataclasses import dataclass
import json
from typing import Literal

ALLOWED_TOOLS = ("search", "fetch")
ALLOWED_KEYS = frozenset({"tool", "limit", "cursor"})


@dataclass(frozen=True, slots=True)
class ToolCall:
    tool: Literal["search", "fetch"]
    limit: int
    cursor: str | None = None


def parse_tool_call(payload: str) -> ToolCall:
    try:
        raw = json.loads(payload)
    except json.JSONDecodeError as err:
        raise ValueError("malformed JSON") from err
    if not isinstance(raw, dict):
        raise ValueError("expected JSON object")
    extras = sorted(set(raw) - ALLOWED_KEYS)
    if extras:
        raise ValueError(f"unknown keys: {extras}")
    tool, limit = raw.get("tool"), raw.get("limit")
    if tool not in ALLOWED_TOOLS:
        raise ValueError(f"unsupported tool: {tool!r}")
    if type(limit) is not int or not 1 <= limit <= 10:  # Rejects bool & str!
        raise ValueError("limit must be int in 1..10")
    cursor = raw.get("cursor", None)
    if cursor is not None and not isinstance(cursor, str):
        raise ValueError("cursor must be str or None")
    return ToolCall(tool=tool, limit=limit, cursor=cursor)


print(parse_tool_call('{"tool":"search","limit":3}'))
for bad in ['{"tool":"search","limit":true}', '{"tool":"search","limit":3,"admin":1}']:
    try:
        parse_tool_call(bad)
    except ValueError as e:
        print("blocked:", e)
# Output: ToolCall(tool='search', limit=3, cursor=None)
# Output: blocked: limit must be int in 1..10
# Output: blocked: unknown keys: ['admin']
```

- **Scientific Debugging Habit:** Always print `type(val)` alongside `repr(val)` (`"3"` and `3` look identical in `print`!); inspect `get_type_hints(obj, include_extras=True)`; write boundary unit tests covering `None`, `""`, `0`, `True`, and unknown keys.

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Strict Typed Request Validator & Schema Generator** in your split editor.

**Starter Blueprint**

```python
__STARTER_CODE__
```

- **Level 1 · Core Implementation:** Add `cursor: str | None` and `strict: NotRequired[bool]` to `Query`, validating every field with exact `type(...)` checks.
- **Level 2 · Edge-Case Armor:** Add `parse_query_json(text)` that rejects unknown keys, rejects `bool` for `limit`, and distinguishes `cursor=""` from `cursor=None`.
- **Level 3 · Senior Engineer Upgrade:** Add a PEP 695 generic `paginate[T](items: Sequence[T], q: Query) -> list[T]` and a `Tokenizer(Protocol)` satisfied by two unrelated concrete classes.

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
        id="py-15-typing-pydantic",
        module=15,
        phase=3,
        day=3,
        title="Static types and runtime model validation",
        summary="Bridge static typing (TypedDict, Literal, Protocol, Annotated, PEP 695 generics) with strict runtime boundary validation and JSON Schema generation.",
        body_md=body_md,
        builtins=[
            ("TypedDict", "Describe expected dictionary keys and types for static checking; plain dict at runtime."),
            ("Literal[values]", "Restrict a type to specific constant choices."),
            ("NotRequired[T]", "Allow a TypedDict key to be absent (distinct from nullable T | None)."),
            ("Protocol", "Define a structural interface satisfied by shape without inheritance."),
            ("Annotated[T, metadata]", "Attach inspectable validation or domain metadata to a base type."),
            ("get_type_hints(obj, include_extras=True)", "Resolve runtime annotations while preserving Annotated metadata."),
            ("collections.abc.Sequence[T]", "Generic read-only sequence protocol covering list, tuple, and str."),
            ("type Alias[T] = ...", "PEP 695 generic type alias syntax introduced in Python 3.12+."),
        ],
        starter=starter,
        drill=(
            "Allow zero while still rejecting None.",
            "def show(n: int | None):\n    print(n if n else 'absent')\nshow(0)",
            "0",
        ),
        questions=[
            ("concept", "Which annotation allows a TypedDict key to be omitted completely?",
             ["Optional", "NotRequired", "Literal", "Annotated"], 1,
             "`NotRequired` controls key presence; `Optional` / `| None` only permits a `None` value."),
            ("predict", "What prints?", ["int", "None", "str", "error"], 2,
             "CPython does not enforce or coerce type annotations at runtime, so `x` remains a `str`.",
             "x: int = '3'\nprint(type(x).__name__)"),
            ("concept", "Which typing construct enables structural compatibility without inheritance?",
             ["Protocol", "Literal", "union", "None"], 0,
             "`Protocol` checks whether an object implements the required methods and attributes by shape."),
            ("bug", "How do you configure a Pydantic v2 model (or strict boundary validator) to reject misspelled unknown keys?",
             ["strict alone", "frozen", "model_dump", "extra='forbid'"], 3,
             "`extra='forbid'` rejects undeclared fields instead of ignoring them."),
            ("concept", "What guarantee does `def first[T](xs: Sequence[T]) -> T` communicate?",
             ["list length", "element and return types agree", "nonempty input", "sorted order"], 1,
             "Sharing the type parameter `T` ties the return type to the element type of `xs`."),
        ],
    )


def ch16():
    starter = r"""from contextlib import closing


def words():
    try:
        yield from ["one", " two", " three"]
    finally:
        print("done")


with closing(words()) as stream:
    print(next(stream), end="")
    print(next(stream))
# Output: one two
# Output: done"""

    body_md = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine reading a **10 GB log file** or streaming an **LLM reply token by token**:
- A **`list`** photocopies the entire library into your backpack upfront — crashing RAM and making the user stare at a blank screen until the final word!
- A **generator** reads one page at a time with a **glowing bookmark**: each `next(stream)` computes *one* item, hands it over (`yield`), and **freezes its local variables and exact line number** until you ask for the next item!

And if the user hits "Stop" halfway through? Leaving a paused generator holding an open socket or file leaks resources! **Context managers** (`with`, `@contextmanager`, `closing`, `ExitStack`) act like an automatic **revolving door with badge checkout**, releasing every resource in strict reverse order even on early `break` or exceptions.

Let's unpack every term in plain English:
- **Iterable vs Iterator**: An **iterable** (`list`, `str`) hands out fresh cursors via `iter(obj)` repeatedly. An **iterator** is a single-use cursor returning `self` from `__iter__()` and advancing via `__next__()` until `StopIteration`.
- **Generator Function**: Any `def` with `yield`. Calling it runs zero body lines — it returns a lazy generator iterator.
- **`yield from subgen()`**: Delegates yields to a child generator AND receives the child's `return` value!
- **`contextlib.closing(gen)`**: Calls `gen.close()` immediately on `with` exit, running `finally:` deterministically.
- **`ExitStack`**: Acquires a runtime-variable list of context managers and unwinds them in strict **LIFO** order.

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A normal function tosses its desk in the trash when it returns, but a generator keeps its entire desk (`gi_frame`) in a storage locker on the heap with a glowing bookmark (`f_lasti`)! When `yield from` hands the microphone to a helper generator, it even catches the helper's goodbye note (`StopIteration.value`), and if you hang up early (`closing`), Python drops a "pack up now!" signal (`GeneratorExit`) right at the bookmark so `finally:` cleans up immediately.
>
> - **Desk Kept in a Storage Locker** → **`Heap-Suspended PyGenObject (gi_frame)`**: Calling a generator runs zero lines; each `next()` resumes `gi_frame` at `f_lasti` with locals intact until exhaustion sets `gi_frame = None`.
> - **Catching the Helper's Goodbye Note** → **`yield from & StopIteration.value`**: `yield from pieces()` forwards yielded tokens AND captures the subgenerator's `return count` transported inside `StopIteration(value=count)`.
> - **Early Hang-Up Signal** → **`gen.close() & GeneratorExit (closing)`**: Exiting `with closing(gen):` early calls `gen.close()`, injecting `GeneratorExit` at the paused `yield` so `finally:` unwinds deterministically.

Normal functions destroy their stack frame on `return`. A **generator (`PyGenObject`)** keeps its frame (`gi_frame`) alive **on the heap** between `next()` calls!

```text
Step 0: stream = response()    (ZERO lines executed yet!)
  stream -> [ PyGenObject: gi_frame=START ]

Step 1: next(stream) -> delegates via `n = yield from pieces()`
  pieces yields "A" and SUSPENDS on the heap:
  pieces_gen -> [ gi_frame.f_lasti = line(yield token), locals = {count:1, token:"A"} ]

Step 2: next(stream) -> resumes right after yield -> count=2, yields "B", suspends.

Step 3: next(stream) -> `return 2` raises StopIteration(value=2) inside pieces!
  `yield from` catches StopIteration(2), binds n = 2, yields "count=2".

Step 4: next(stream) -> response() ends -> raises StopIteration (gi_frame = None).
```

When `with closing(gen)` exits early on `break`, CPython's `gen.close()` injects `GeneratorExit` (a `BaseException`) at the paused `yield`, immediately unwinding its `finally:` block!

| Step | Line | Memory / State | Why |
| --- | --- | --- | --- |
| 1 | `cursor = Cursor(["a", "b"])` | Cursor points at index 0 (`"a"`). | Fresh iterator created. |
| 2 | `alias = iter(cursor)` | `alias is cursor` → `True`. | Iterators return `self` from `__iter__`. |
| 3 | `next(alias)` | Returns `"a"`; position advances to `"b"`. | Both names share ONE cursor! |
| 4 | `list(cursor)` | Pulls remaining `["b"]` → hits `StopIteration`. | `"a"` was already consumed. |
| 5 | `next(alias, "done")` | Exhausted → returns fallback `"done"`. | Exhaustion persists permanently. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Iterator Aliasing & Sentinel Pattern for `None`

```python
class Cursor:
    def __init__(self, words):
        self.source = iter(words)

    def __iter__(self):
        return self

    def __next__(self):
        return next(self.source)


cursor = Cursor(["a", "b"])
alias = iter(cursor)
print(alias is cursor, next(alias), list(cursor), next(alias, "done"))

# Unique sentinel when None is a valid stream item:
_END = object()
it = iter([None, "token"])
while (item := next(it, _END)) is not _END:
    print("saw:", repr(item))
# Output: True a ['b'] done
# Output: saw: None
# Output: saw: 'token'
```

**Try This Experiment:** Build two separate `Cursor(words)` instances from the same list and verify they advance independently.

#### Walkthrough 2 (Subtle Twist): Heap-Suspended Frames & `yield from` Return Values

```python
def pieces():
    count = 0
    for token in ["A", "B"]:
        count += 1
        yield token
    return count  # Returned via StopIteration.value to `yield from`!


def response():
    n = yield from pieces()
    yield f"count={n}"


stream = response()
print("frame active?", stream.gi_frame is not None, "| first:", next(stream))
print("rest:", list(stream), "| second pass:", list(stream))
print("frame cleared?", stream.gi_frame is None)
# Output: frame active? True | first: A
# Output: rest: ['B', 'count=2'] | second pass: []
# Output: frame cleared? True
```

**Try This Experiment:** Remove `yield f"count={n}"` and verify `list(response())` ignores `return count` (only `yield from` captures a generator's return value).

#### Walkthrough 3 (Production): Streaming LLM Fragments with Deterministic `closing()`

```python
from contextlib import closing


def fragments():
    try:
        yield "New"
        yield " York"
        yield "!"
    finally:
        print("released")


with closing(fragments()) as stream:
    for part in stream:
        print(repr(part))
        if part.startswith(" "):
            break  # closing() calls stream.close() immediately on exit!

print("after block:", next(stream, "closed"))
# Output: 'New'
# Output: ' York'
# Output: released
# Output: after block: closed
```

**Try This Experiment:** Remove `break` and notice `"!"` prints before `"released"` when the stream finishes naturally.

#### Walkthrough 4 (Production): `@contextmanager` & Dynamic LIFO `ExitStack`

```python
from contextlib import ExitStack, contextmanager


@contextmanager
def channel(name):
    print("open", name)
    if name == "bad":
        raise RuntimeError("refused")
    try:
        yield name.upper()  # Single yield separates __enter__ and __exit__!
    finally:
        print("close", name)


with ExitStack() as stack:
    print("active:", [stack.enter_context(channel(n)) for n in ("a", "b")])

try:
    with ExitStack() as stack:
        for n in ("x", "bad"):
            stack.enter_context(channel(n))
except RuntimeError as err:
    print("caught:", err)
# Output: open a
# Output: open b
# Output: active: ['A', 'B']
# Output: close b
# Output: close a
# Output: open x
# Output: open bad
# Output: close x
# Output: caught: refused
```

**Try This Experiment:** Watch `"close x"` run right after `"open bad"` fails — `ExitStack` automatically unwinds every previously entered resource!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Mechanism | Memory | Reusable? | Early-Exit Cleanup | Best For |
| --- | --- | --- | --- | --- |
| `list` comprehension | $O(N)$ upfront | Yes | Already finished | Small bounded indexed data |
| Generator (`yield`) | $O(1)$ cursor | **No** (one pass) | Wrap with `closing()` | Large files, infinite/LLM streams |
| Class `__iter__` → gen | $O(1)$ per pass | **Yes!** | Caller wraps in `closing()` | Reusable lazy views |
| `@contextmanager` | 1 paused frame | Call again per `with` | `finally:` around `yield` | Clean single-resource guards |
| `ExitStack` | $O(K)$ stack | Fresh per `with` | Automatic strict LIFO | Dynamic count of resources |

> **Famous Trap + Official Fix**
> **Accidentally Consuming a Generator Twice:** Debugging with `print(len(list(gen)))` drives `gen` to `StopIteration`; the next line `"".join(gen)` silently returns `""`!
> **Official Fix:** Compute counts and text in **one single pass**, pass a **generator factory** callable so each pass creates a fresh stream, or intentionally materialize small bounded streams once into a `tuple`.

**Quick Reference (Fluent Python 2e & Effective Python 3e)**

| Signature | Behavior |
| --- | --- |
| `iter(source)` | Obtain a fresh iterator from an iterable (or `self` from an iterator). |
| `next(cursor, default)` | Pull next item or return `default` instead of `StopIteration`. |
| `yield value` | Suspend heap frame and emit one lazy value. |
| `yield from source` | Delegate iteration and capture the subgenerator's `return` value. |
| `generator.close()` | Inject `GeneratorExit` to run `finally:` deterministically. |
| `contextlib.closing(obj)` | Call `obj.close()` automatically upon exiting a `with` block. |
| `contextlib.contextmanager(fn)` | Adapt a single-yield generator into a `with` context manager. |
| `ExitStack.enter_context(cm)` | Dynamically enter and unwind resources in strict LIFO order. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Catch words falling off a live conveyor belt into one basket until you spot the `"<END>"` sign or hit your basket cap, glue all collected words together once at the end, and always pull the shut-off lever (`closing`) when you step away!
>
> - **Simple Rule** → **Engineering Invariant**: Wrap consumption in `with closing(stream):` so `.close()` always runs, enforce `len(parts) <= max_chunks`, and assemble text in one pass via `parts.append()` + `"".join(parts)`.
> - **What Breaks First** → **Real Failure Mode**: Omitting `closing()` leaks open sockets/files on early `break`, skipping `max_chunks` lets runaway streams exhaust RAM, and a debug `list(stream)` silently drains the one-pass generator to `""`.

**Problem:** Build a **Single-Pass Streaming Collector** (`collect_until_stop`) that stops on `"<END>"` or `max_chunks`, guarantees deterministic cleanup, and computes assembled text + chunk count in one pass.

- **Contract:** Inputs: closable `stream`, `stop_token`, `max_chunks >= 1`. Output: `{"text", "chunks", "stopped_early"}`. Invariant: `stream.close()` ALWAYS runs before returning; at most `max_chunks` items pulled; $O(N)$ final string join.
- **Edge-Case Interrogation:** Stop token on first chunk → `chunks=0`, `text=""`, stream still closed. Runaway infinite stream → bounded by `max_chunks`. String `+=` inside loop → use `parts.append()` + single `"".join(parts)`.
- **Plain-English Plan + Hand-Trace:** Validate `max_chunks >= 1` → enter `with closing(stream):` → check stop token before appending → break on cap → return summary.

| Step | Yielded Chunk | `parts` | `stopped_early` | Stream State |
| --- | --- | --- | --- | --- |
| 1 | `"Hello"` | `["Hello"]` | `False` | Suspended |
| 2 | `" world"` | `["Hello", " world"]` | `False` | Suspended |
| 3 | `"<END>"` | Unchanged | `True` (`break`) | `closing()` triggers `finally:` → CLOSED ✓ |

```python
from contextlib import closing


def fake_llm_stream():
    try:
        for chunk in ["Hello", " world", "<END>", "NEVER_PULLED"]:
            yield chunk
    finally:
        print("stream cleanup complete")


def collect_until_stop(stream, stop_token="<END>", max_chunks=100):
    if max_chunks < 1:
        raise ValueError("max_chunks must be >= 1")
    parts, stopped_early = [], False
    with closing(stream):  # Deterministic close() even on early break or error!
        for chunk in stream:
            if chunk == stop_token:
                stopped_early = True
                break
            parts.append(chunk)
            if len(parts) >= max_chunks:
                stopped_early = True
                break
    return {"text": "".join(parts), "chunks": len(parts), "stopped_early": stopped_early}


print(collect_until_stop(fake_llm_stream()))
# Output: stream cleanup complete
# Output: {'text': 'Hello world', 'chunks': 2, 'stopped_early': True}
```

- **Scientific Debugging Habit:** Check `gen.gi_frame is None` (proves exhaustion/closure); audit any debug `list(gen)` calls; verify deterministic `finally:` logging on early `break`.

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Lazy Token Streamer with `yield from` and `ExitStack` Lifecycle Guards** in your split editor.

**Starter Blueprint**

```python
__STARTER_CODE__
```

- **Level 1 · Core Implementation:** Write `multi_part()` using `yield from` across two sub-generators, sum their returned chunk counts, and yield a final `f" [total={n}]"` footer.
- **Level 2 · Edge-Case Armor:** Wrap consumption in `closing(...)` with a `stop_after` cutoff and confirm `finally:` runs in both child and parent generators.
- **Level 3 · Senior Engineer Upgrade:** Use `ExitStack` to open a variable list of `io.StringIO` sinks alongside the stream, tee every token in one pass, and verify LIFO cleanup.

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
        id="py-16-generators-context",
        module=16,
        phase=3,
        day=3,
        title="Lazy token streams and resource lifetimes",
        summary="Understand iterators vs iterables, heap-suspended generator frames, yield from return values, deterministic generator closing, and ExitStack.",
        body_md=body_md,
        builtins=[
            ("iter(source)", "Return a fresh iterator from an iterable (or self from an iterator)."),
            ("next(cursor, default)", "Advance an iterator by one item, returning default on StopIteration."),
            ("yield value", "Suspend a generator frame on the heap and emit one value lazily."),
            ("yield from source", "Delegate iteration to a subgenerator and receive its return value."),
            ("generator.close()", "Inject GeneratorExit at the suspended yield to execute finally cleanup."),
            ("contextlib.closing(obj)", "Guarantee obj.close() runs on exit from a with block."),
            ("contextlib.contextmanager(fn)", "Adapt a single-yield generator into a reusable context manager."),
            ("ExitStack.enter_context(cm)", "Dynamically enter and unwind resources in strict LIFO order."),
        ],
        starter=starter,
        drill=(
            "Call the generator factory again for the second pass.",
            "def items():\n    yield 3\nit = items()\nlist(it)\nprint(sum(it))",
            "3",
        ),
        questions=[
            ("predict", "What prints?", ["1", "2", "3", "0"], 1,
             "`next(it)` consumes `1`, leaving only `2` for `sum(it)`.",
             "it = iter([1, 2])\nnext(it)\nprint(sum(it))"),
            ("concept", "Which exception normally signals the end of an iterator?",
             ["None", "break value", "StopIteration", "GeneratorExit"], 2,
             "`__next__` raises `StopIteration` when no items remain; `for` loops catch it cleanly."),
            ("bug", "How many times must a @contextmanager generator yield on a normal run?",
             ["one", "zero", "two", "unlimited"], 0,
             "Exactly one `yield` separates `__enter__` setup from `__exit__` teardown."),
            ("concept", "If A then B enter an ExitStack, which exits first?",
             ["A", "neither", "both simultaneously", "B"], 3,
             "`ExitStack` unwinds entered resources in strict LIFO (reverse) order: B, then A."),
            ("predict", "What prints?", ["3", "[3]", "[]", "None"], 2,
             "`return 3` attaches `3` to `StopIteration.value` without yielding an item to `list()`.",
             "def g():\n    yield from ()\n    return 3\nprint(list(g()))"),
        ],
    )
