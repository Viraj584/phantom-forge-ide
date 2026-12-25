"""Python 10-Module Complete Curriculum — modeled directly on conversation_export.md (all 71 built-ins + stdlib + GenAI/LangChain)."""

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
            "summary": "Sticky-note references, mutability traps, == vs is, None, and core numeric/type/byte built-ins (31/71).",
            "body_md": """## 1. Mental Model: Sticky Notes, Not Boxes
In C/C++ a variable is a memory box. In Python, **every value is an object** on the heap and a variable is a **sticky note (reference)** stuck onto it.

```
# Immutable int: reassignment moves the sticky note
x = 10   ->  x ---> [int: 10]
y = x    ->  x ---> [int: 10] <--- y
y = 20   ->  x ---> [int: 10]      y ---> [int: 20]

# Mutable list: .append() edits the SAME object in place!
a = [1, 2]
b = a         ->  a ---> [list: 1, 2] <--- b
b.append(3)   ->  a ---> [list: 1, 2, 3] <--- b   (a changed too!)
```

### Reassignment vs Mutation (The Golden Rule)
- **Reassignment (`q = ...`)** moves only `q`'s sticky note to a new object.
- **Mutation (`q.append(x)`, `q[0] = x`)** edits the object in place — every label pointing to it sees the edit.
- Use `.copy()` (or `copy.deepcopy()`) when creating isolated state.

### Equality (`==`) vs Identity (`is`) & `None`
- `==` compares **values/contents**. `is` compares **memory address (`id(a) == id(b)`)**.
- Use `is None` / `is not None` **only for singletons** (`None`, `True`, `False`). Never use `is` for numbers or strings (CPython caches `-5..256` which hides bugs!).
- Trap: `if not temperature:` is `True` when `temperature = 0.0`! Always check `if temperature is None:`.

## 2. GenAI / LangChain Connection
LangGraph passes a mutable `state` dict and `messages` list between nodes. Sharing `base_messages = [...]` without `.copy()` leaks User 1's conversation into User 2's prompt. LangChain also relies on `isinstance(msg, BaseMessage | str)` everywhere.

## 3. Hardcore Sprint Task
Run the starter code to watch `id()` prove mutability vs reassignment, inspect `bytes` vs `bytearray`, and see `bool` as a subclass of `int` (`True + True == 2`).""",
            "builtins": [
                {"name": "id(obj)", "signature": "id(x) -> int", "summary": "Unique identity (CPython memory address) of an object during its lifetime."},
                {"name": "type(obj)", "signature": "type(x) / type(name, bases, ns)", "summary": "Exact class of obj (or dynamically creates a class — used by Pydantic)."},
                {"name": "isinstance(obj, cls)", "signature": "isinstance(x, int | float)", "summary": "Checks class or subclass membership; prefer over type(x) == ..."},
                {"name": "issubclass(cls, base)", "signature": "issubclass(bool, int) -> True", "summary": "Checks inheritance hierarchy (bool subclasses int)."},
                {"name": "hash(obj)", "signature": "hash('gpt-4o') -> int", "summary": "Hash value for dict keys / sets. Fails with TypeError on mutable list/dict."},
                {"name": "repr / str / ascii", "signature": "repr('a\\n') -> \"'a\\\\n'\"", "summary": "Developer-exact debugging string vs human string vs ASCII-escaped string."},
                {"name": "bool / int / float / complex", "signature": "int('ff', 16) -> 255", "summary": "Core scalar constructors & truthiness conversion."},
                {"name": "abs / round / pow / divmod", "signature": "divmod(17, 5) -> (3, 2)", "summary": "Numeric helpers; round uses banker's rounding; pow(a,b,mod) does modular exp."},
                {"name": "min / max / sum / len", "signature": "max(items, key=len)", "summary": "Aggregations & container length via __len__."},
                {"name": "ord / chr / bin / oct / hex", "signature": "ord('A') -> 65, hex(255) -> '0xff'", "summary": "Unicode codepoints and base formatting."},
                {"name": "bytes / bytearray / memoryview", "signature": "memoryview(bytearray(4))", "summary": "Immutable bytes, mutable byte buffer, and zero-copy slice view."},
                {"name": "print / input / format", "signature": "format(3.14159, '.2f')", "summary": "Console I/O and format-spec rendering."}
            ],
            "starter": """a = [10, 20]
b = a
c = a.copy()
b.append(30)

print("a == b:", a == b, "| a is b:", a is b, "| id match:", id(a) == id(b))
print("a == c:", a == c, "| a is c:", a is c)
print("bool is int subclass:", issubclass(bool, int), "| True + True =", True + True)
print("divmod(25, 4) =", divmod(25, 4), "| hex(255) =", hex(255))

temp = 0.0
print("BUG check (not temp):", not temp, "| SAFE check (temp is None):", temp is None)
""",
            "quiz": [
                {
                    "id": "py-m01-q1", "kind": "predict",
                    "question": "What does this snippet print?",
                    "code": "p = [10, 20]\nq = p\nq = [10, 20, 30]\nprint(p, q)",
                    "options": ["[10, 20, 30] [10, 20, 30]", "[10, 20] [10, 20, 30]", "[10, 20] [10, 20]", "TypeError"],
                    "answer": 1,
                    "explanation": "`q = [10, 20, 30]` is reassignment — it moves `q`'s sticky note to a brand-new list without mutating `p`."
                },
                {
                    "id": "py-m01-q2", "kind": "bug",
                    "question": "Why does `cache[['gpt-4o', 0.7]] = 'ok'` raise TypeError, and how do you fix it?",
                    "code": "cache = {}\ncache[['gpt-4o', 0.7]] = 'ok'",
                    "options": ["Lists are unhashable (mutable); use a tuple ('gpt-4o', 0.7) as key", "Dicts only accept string keys", "Floats cannot be inside dict keys", "You must call hash() manually first"],
                    "answer": 0,
                    "explanation": "Dict keys must be hashable (immutable). A `list` is mutable so `hash(...)` raises `TypeError`; switching to a `tuple` fixes it immediately."
                },
                {
                    "id": "py-m01-q3", "kind": "predict",
                    "question": "What are the outputs of `isinstance(True, int)` and `type(True) == int`?",
                    "code": "print(isinstance(True, int), type(True) == int)",
                    "options": ["True True", "False False", "True False", "False True"],
                    "answer": 2,
                    "explanation": "`bool` is a subclass of `int`, so `isinstance(True, int)` is `True`, whereas `type(True)` is exact (`bool`), so `type(True) == int` is `False`."
                }
            ]
        },
        {
            "id": "py-m02-collections-iter",
            "order": 2,
            "language": "python",
            "module": 2,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M2 · Collections, Slicing, Comprehensions & Iteration Built-ins",
            "summary": "Lists, tuples, dicts, sets, slicing, comprehensions, and all 17 iteration built-ins.",
            "body_md": """## 1. Choosing the Right Container (Complexity Map)
```
list       -> ordered, mutable, dynamic array     | append O(1), lookup by idx O(1), `in` O(n)
tuple      -> ordered, immutable, hashable        | fixed records, dict keys, fast unpacking
dict       -> hash table (insertion-ordered 3.7+) | get/set/`in` O(1) avg
set        -> unique hashable elements            | membership `in` O(1), union/intersection
frozenset  -> immutable hashable set              | can be a dict key or inside another set
```

### Slicing & Star Unpacking
- `seq[start:stop:step]` returns a **shallow copy** (`s[::-1]` reverses; `slice(1, 5, 2)` creates reusable slice objects).
- Unpacking: `head, *middle, tail = [1, 2, 3, 4, 5]` → `head=1, middle=[2,3,4], tail=5`.
- Dict merging (Python 3.9+): `merged = defaults | overrides` (non-mutating!).

### Comprehensions Beat Manual Loops
```python
# List / Dict / Set comprehensions
tokens = [w.lower() for w in text.split() if len(w) > 2]
lengths = {w: len(w) for w in tokens}
unique_first = {w[0] for w in tokens}
```

## 2. GenAI / LangChain Connection
Batching prompts with `zip(prompts, responses)`, numbering retrieved chunks with `enumerate(docs, start=1)`, checking tool guardrails with `all(...)` / `any(...)`, and merging config dicts with `base_cfg | runtime_cfg`.

## 3. Hardcore Sprint Task
Run the starter code to practice `zip(..., strict=True)`, `enumerate`, `sorted(..., key=...)`, and `iter`/`next` with a sentinel.""",
            "builtins": [
                {"name": "list / tuple / dict / set / frozenset", "signature": "dict(zip(keys, vals))", "summary": "Core built-in collection constructors."},
                {"name": "range / slice", "signature": "range(0, 10, 2) / slice(None, None, -1)", "summary": "Lazy arithmetic sequences and reusable slice objects."},
                {"name": "enumerate(it, start=0)", "signature": "for i, x in enumerate(xs, 1):", "summary": "Yields (index, element) pairs cleanly without manual counters."},
                {"name": "zip(*its, strict=False)", "signature": "zip(a, b, strict=True)", "summary": "Pairs elements across iterables; strict=True catches length mismatches."},
                {"name": "sorted / reversed", "signature": "sorted(xs, key=lambda x: -x)", "summary": "sorted returns a new list (Timsort O(n log n)); reversed returns a lazy iterator."},
                {"name": "all / any", "signature": "all(x > 0 for x in nums)", "summary": "Short-circuit boolean checks across any iterable."},
                {"name": "map / filter", "signature": "map(str.strip, lines)", "summary": "Lazy functional transforms and predicates."},
                {"name": "iter / next", "signature": "next(it, default)", "summary": "Pulls an iterator protocol object and advances one item at a time."}
            ],
            "starter": """models = ["gpt-4o", "claude-3.7", "qwen3-coder"]
latencies = [420, 380, 95]

paired = sorted(zip(models, latencies, strict=True), key=lambda pair: pair[1])
for rank, (name, ms) in enumerate(paired, start=1):
    print(f"#{rank}: {name:<12} {ms}ms")

it = iter(models)
print("First:", next(it), "| Next:", next(it), "| Safe default:", next(iter([]), "EMPTY"))
print("Any ultra-fast (<100ms):", any(ms < 100 for ms in latencies))
""",
            "quiz": [
                {
                    "id": "py-m02-q1", "kind": "predict",
                    "question": "What does `a, *b, c = [10, 20, 30, 40, 50]` bind to `b`?",
                    "code": "a, *b, c = [10, 20, 30, 40, 50]\nprint(b)",
                    "options": ["(20, 30, 40)", "[20, 30, 40]", "20", "SyntaxError"],
                    "answer": 1,
                    "explanation": "Starred unpacking ALWAYS captures remaining items into a `list` (even if empty or from a tuple)."
                },
                {
                    "id": "py-m02-q2", "kind": "concept",
                    "question": "What is the key difference between `xs.sort()` and `sorted(xs)`?",
                    "options": ["xs.sort() mutates in place and returns None; sorted(xs) returns a new list", "sorted(xs) only works on lists", "xs.sort() returns the sorted list", "They are identical"],
                    "answer": 0,
                    "explanation": "`.sort()` mutates a list in place and returns `None` (a classic trap when writing `xs = xs.sort()`). `sorted()` accepts ANY iterable and returns a new list."
                },
                {
                    "id": "py-m02-q3", "kind": "predict",
                    "question": "What does `all([])` evaluate to in Python?",
                    "code": "print(all([]), any([]))",
                    "options": ["False False", "True True", "True False", "False True"],
                    "answer": 2,
                    "explanation": "`all([])` is vacuously `True` (no element is falsy), while `any([])` is `False` (no element is truthy)."
                }
            ]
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
            "body_md": """## 1. Mental Model: Functions Are First-Class Objects
Functions can be stored in dicts, passed as arguments, and returned from other functions.

### The #1 Python Function Trap: Mutable Default Arguments
```python
# BUG! The default list [] is created ONCE at `def` time, NOT per call!
def add_msg(msg, history=[]):
    history.append(msg)
    return history

# FIX: always default to None and allocate inside!
def add_msg(msg, history=None):
    if history is None:
        history = []
    history.append(msg)
    return history
```

### Parameter Order & LEGB Scope
`def fn(pos_only, /, normal, *args, kw_only=1, **kwargs):`
Scope lookup follows **L → E → G → B** (Local → Enclosing closure → Global module → Built-ins). Use `nonlocal` to rebind an enclosing variable.

### How Decorators Work Under the Hood
```
@retry(times=3)
def call_llm(): ...
        │
        ▼  (syntactic sugar for:)
call_llm = retry(times=3)(call_llm)
```
Always put `@functools.wraps(fn)` on your wrapper so `__name__`, `__doc__`, and type annotations survive (LangChain's `@tool` inspects `__doc__` and signature to build LLM schemas!).

## 2. GenAI / LangChain Connection
`@tool`, `@chain`, and `@lru_cache` are all decorators. `functools.partial` binds model parameters cleanly, and `itertools.batched` chunks embeddings.""",
            "builtins": [
                {"name": "callable(obj)", "signature": "callable(fn) -> True", "summary": "Checks if obj can be invoked with () (functions, classes, __call__ instances)."},
                {"name": "globals / locals / vars", "signature": "vars(obj) -> dict", "summary": "Inspects namespace dictionaries (vars(obj) returns obj.__dict__)."},
                {"name": "dir / help", "signature": "dir(obj) -> list[str]", "summary": "Lists attributes/methods on an object and displays docstrings."},
                {"name": "eval / exec / compile", "signature": "compile(src, '<str>', 'eval')", "summary": "Dynamic Python compilation/execution (NEVER run on untrusted input!)."},
                {"name": "breakpoint()", "signature": "breakpoint()", "summary": "Drops into pdb debugger (configurable via PYTHONBREAKPOINT)."}
            ],
            "starter": """from functools import wraps, partial

def trace_tool(tag: str):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            print(f"[{tag}] calling {fn.__name__} args={args} kwargs={kwargs}")
            return fn(*args, **kwargs)
        return wrapper
    return decorator

@trace_tool("TOOL")
def search_docs(query: str, *, limit: int = 3) -> str:
    \"\"\"Search vector store.\"\"\"
    return f"top {limit} hits for '{query}'"

print(search_docs("decorators", limit=5))
print("Preserved metadata:", search_docs.__name__, "|", search_docs.__doc__)
quick_search = partial(search_docs, limit=1)
print(quick_search("closures"))
""",
            "quiz": [
                {
                    "id": "py-m03-q1", "kind": "predict",
                    "question": "What does calling `f(1); print(f(2))` output?",
                    "code": "def f(x, acc=[]):\n    acc.append(x)\n    return acc\nf(1)\nprint(f(2))",
                    "options": ["[2]", "[1, 2]", "None", "TypeError"],
                    "answer": 1,
                    "explanation": "Default arguments are evaluated ONCE when `def` executes, so `acc` persists across calls and holds `[1, 2]`."
                },
                {
                    "id": "py-m03-q2", "kind": "concept",
                    "question": "Why is `@functools.wraps(fn)` essential when writing a decorator like `@tool`?",
                    "options": ["It makes the function run 10x faster", "It preserves __name__, __doc__, and __wrapped__ signature metadata", "It catches all exceptions automatically", "Python raises SyntaxError without it"],
                    "answer": 1,
                    "explanation": "Without `@wraps(fn)`, the decorated function's `__name__` becomes `'wrapper'` and its docstring disappears — breaking LangChain/FastAPI introspection."
                },
                {
                    "id": "py-m03-q3", "kind": "bug",
                    "question": "What happens when you call `connect('localhost', 8080)`?",
                    "code": "def connect(host, *, port=443):\n    return f'{host}:{port}'",
                    "options": ["Returns 'localhost:8080'", "Raises TypeError because port is keyword-only after *", "Returns 'localhost:443'", "Raises ValueError"],
                    "answer": 1,
                    "explanation": "Parameters after `*` can ONLY be passed by keyword: `connect('localhost', port=8080)`."
                }
            ]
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
            "body_md": """## 1. Mental Model: Attribute Lookup & Dunder Protocols
When you write `a | b` or `obj(x)` or `len(obj)`, Python translates syntax directly into **dunder (magic) methods**:
```
a | b        --->  a.__or__(b)      (THIS powers LangChain LCEL: prompt | llm | parser!)
obj(x)       --->  obj.__call__(x)  (callable objects / PyTorch nn.Module)
len(obj)     --->  obj.__len__()
repr(obj)    --->  obj.__repr__()
obj[k]       --->  obj.__getitem__(k)
```

### Instance vs Class Attributes & `super()`
- Class attributes are shared by ALL instances; instance attributes live in `self.__dict__`.
- `super()` follows the class **MRO** (`Cls.__mro__`, C3 linearization) — crucial for mixins & multiple inheritance.
- `@dataclass(frozen=True, slots=True)` auto-generates `__init__`, `__repr__`, `__eq__`, immutability, and cuts RAM by removing `__dict__`!

## 2. GenAI / LangChain Connection
Now you know the "magic" behind `chain = prompt | model | StrOutputParser()` — `Runnable` literally implements `__or__(self, other)` returning a `RunnableSequence`!""",
            "builtins": [
                {"name": "object / super", "signature": "super().__init__()", "summary": "Universal base class and cooperative MRO method dispatch."},
                {"name": "property / classmethod / staticmethod", "signature": "@property / @classmethod", "summary": "Descriptors for computed attributes, alternate constructors, and namespaced helpers."},
                {"name": "getattr / setattr / hasattr / delattr", "signature": "getattr(obj, 'rank', 0)", "summary": "Dynamic attribute reflection used by ORMs, serializers, and agent frameworks."}
            ],
            "starter": """from dataclasses import dataclass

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
print(chain.invoke("  take your heart  "))
""",
            "quiz": [
                {
                    "id": "py-m04-q1", "kind": "concept",
                    "question": "Which dunder method enables LangChain's `prompt | llm | parser` pipe syntax?",
                    "options": ["__pipe__", "__or__", "__rshift__", "__matmul__"],
                    "answer": 1,
                    "explanation": "The bitwise OR operator `|` calls `left.__or__(right)` — LangChain's `Runnable.__or__` composes steps into a sequence."
                },
                {
                    "id": "py-m04-q2", "kind": "predict",
                    "question": "What does `getattr(obj, 'missing', 'N/A')` return if `obj` has no `missing` attribute?",
                    "options": ["Raises AttributeError", "Returns None", "Returns 'N/A'", "Creates obj.missing = 'N/A'"],
                    "answer": 2,
                    "explanation": "Providing a 3rd default argument to `getattr` safely returns that default instead of raising `AttributeError`."
                },
                {
                    "id": "py-m04-q3", "kind": "concept",
                    "question": "What does `@dataclass(frozen=True, slots=True)` give you?",
                    "options": ["Mutable class with JSON export", "Immutable, hashable instances with lower memory footprint (no per-instance __dict__)", "Automatic SQLite persistence", "Thread locking on every field"],
                    "answer": 1,
                    "explanation": "`frozen=True` prevents field mutation (making it hashable if fields are hashable), and `slots=True` replaces `__dict__` with fixed slots."
                }
            ]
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
            "body_md": """## 1. Mental Model: Static Annotations + Runtime Schemas
Python's interpreter does **not** enforce type hints at runtime — it stores them in `__annotations__`.
Libraries like **Pydantic v2**, **FastAPI**, and **LangGraph** read `__annotations__` at runtime to validate JSON, coerce types, and emit **OpenAI/Anthropic Tool JSON Schemas**!

```
def extract(text: str) -> ToolResult: ...
        │
        ▼  inspect / typing.get_type_hints()
   Pydantic / LangGraph reads:
     - TypedDict + Annotated[list, add_messages]  -> Graph state reducer!
     - Literal["low", "high"]                     -> JSON Schema enum!
     - Protocol                                   -> Structural duck-typing interface!
```

### Key Modern Syntax (Python 3.10–3.13)
- Use `int | str` instead of `Union[int, str]`, and `list[str]` instead of `List[str]`.
- `TypedDict`: typed shape for plain dicts (LangGraph `AgentState`).
- `Protocol`: structural typing ("if it has `.invoke()`, it matches — no inheritance required!").
- `Annotated[T, metadata]`: attaches validators or reducers to a type.

## 2. GenAI / LangChain Connection
Every LangGraph state definition uses `TypedDict` + `Annotated[list[Any], operator.add]`, and every structured LLM output uses Pydantic `BaseModel` with `Field(description=...)`.""",
            "builtins": [
                {"name": "typing.TypedDict", "signature": "class State(TypedDict): messages: list[str]", "summary": "Declares exact key/value types for runtime dict objects."},
                {"name": "typing.Annotated", "signature": "Annotated[list[str], reducer]", "summary": "Attaches runtime metadata (validators, LangGraph reducers) to types."},
                {"name": "typing.Literal", "signature": "Literal['easy', 'hard']", "summary": "Restricts a value to specific exact constants (maps to JSON Schema enum)."},
                {"name": "typing.Protocol", "signature": "class Retriever(Protocol): ...", "summary": "Structural typing interface — zero inheritance needed."},
                {"name": "typing.get_type_hints", "signature": "get_type_hints(fn, include_extras=True)", "summary": "Resolves annotations + Annotated metadata at runtime."}
            ],
            "starter": """from typing import Annotated, Literal, Protocol, TypedDict, get_type_hints

class AgentState(TypedDict):
    messages: Annotated[list[str], "append_reducer"]
    mode: Literal["plan", "execute"]

class Scorer(Protocol):
    def score(self, text: str) -> float: ...

class LengthScorer:
    def score(self, text: str) -> float:
        return min(1.0, len(text) / 20.0)

def run_scorer(s: Scorer, text: str) -> float:
    return s.score(text)

print("Type hints:", get_type_hints(AgentState, include_extras=True))
print("Protocol score:", run_scorer(LengthScorer(), "Phantom Forge IDE"))
""",
            "quiz": [
                {
                    "id": "py-m05-q1", "kind": "concept",
                    "question": "What happens in standard CPython if you pass an `int` to `def greet(name: str) -> str:`?",
                    "options": ["Python immediately raises TypeError", "Nothing fails automatically — CPython stores hints in __annotations__ without enforcing them", "Python casts the int to str", "SyntaxError"],
                    "answer": 1,
                    "explanation": "Type hints are metadata for static checkers (`mypy`/`pyright`) and runtime schema frameworks (`Pydantic`/`FastAPI`), not enforced by CPython itself."
                },
                {
                    "id": "py-m05-q2", "kind": "concept",
                    "question": "Why does LangGraph use `Annotated[list[str], operator.add]` inside a `TypedDict`?",
                    "options": ["To make the list immutable", "To attach a reducer function as metadata so graph nodes append instead of overwriting state", "To sort the list automatically", "Because TypedDict cannot hold lists otherwise"],
                    "answer": 1,
                    "explanation": "`Annotated[T, meta]` preserves the type `T` for type checkers while letting frameworks like LangGraph read `meta` (`operator.add`) at runtime."
                },
                {
                    "id": "py-m05-q3", "kind": "concept",
                    "question": "How does `typing.Protocol` differ from `abc.ABC`?",
                    "options": ["Protocol uses structural (duck) typing without requiring explicit inheritance", "Protocol is faster at runtime", "ABC cannot have methods", "Protocol only works on dataclasses"],
                    "answer": 0,
                    "explanation": "Any class implementing the required method signatures satisfies a `Protocol` automatically without inheriting from it."
                }
            ]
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
            "body_md": """## 1. Mental Model: Paused Stack Frames (`yield`)
A normal function runs to `return` and destroys its stack frame. A **generator function (`yield`)** pauses execution, hands back one item, and **freezes its local variables** until `next()` resumes it!

```
def stream_tokens():
    yield "Take"   <── pauses here, returns "Take" (0 extra RAM!)
    yield "your"   <── next() resumes here!
    yield "heart"  <── next() resumes here, then StopIteration
```
- **One-shot trap:** Generators are **exhausted** after one pass (`list(g)` works once; the second `list(g)` is `[]`!).
- **`yield from sub_gen`** delegates streaming cleanly to a nested generator.

### Context Managers (`with`) — Guaranteed Cleanup
`with open(path) as f:` guarantees `f.__exit__()` runs even if an exception is thrown halfway through. Write custom context managers in 5 lines with `@contextlib.contextmanager`.

## 2. GenAI / LangChain Connection
`llm.stream(prompt)` returns a generator yielding tokens one-by-one as HTTP chunks arrive so users see text immediately instead of waiting 10 seconds for the full reply.""",
            "builtins": [
                {"name": "open(file, mode, encoding)", "signature": "with open('a.txt', 'r', encoding='utf-8') as f:", "summary": "Opens files as context managers; always specify encoding='utf-8'."},
                {"name": "yield / yield from", "signature": "yield token", "summary": "Suspends generator state and emits values lazily on demand."},
                {"name": "contextlib.contextmanager", "signature": "@contextmanager def timer(): ...", "summary": "Turns a single-yield generator into a `with` context manager."},
                {"name": "contextlib.ExitStack", "signature": "with ExitStack() as stack:", "summary": "Manages a dynamic number of context managers safely."}
            ],
            "starter": """from contextlib import contextmanager
import time

def stream_chunks(words):
    for w in words:
        yield w + " "

def stream_reply():
    yield "[LLM] "
    yield from stream_chunks(["Phantom", "Forge", "streams", "lazily!"])

@contextmanager
def timed(label: str):
    t0 = time.perf_counter()
    try:
        yield
    finally:
        print(f"\\n[{label}] {(time.perf_counter() - t0)*1000:.2f} ms")

with timed("stream"):
    gen = stream_reply()
    for tok in gen:
        print(tok, end="")
    print(" | second pass:", list(gen))
""",
            "quiz": [
                {
                    "id": "py-m06-q1", "kind": "predict",
                    "question": "What does the second `list(g)` print?",
                    "code": "g = (x * 2 for x in range(3))\nprint(list(g), list(g))",
                    "options": ["[0, 2, 4] [0, 2, 4]", "[0, 2, 4] []", "[] []", "StopIteration"],
                    "answer": 1,
                    "explanation": "A generator expression is a single-use iterator. Once exhausted by the first `list(g)`, the second pass yields `[]`."
                },
                {
                    "id": "py-m06-q2", "kind": "concept",
                    "question": "When does `__exit__` run on a `with` context manager?",
                    "options": ["Only when no exception occurs", "Always when leaving the `with` block, even on exception or early `return`", "Only when the garbage collector runs", "Only if you call `.close()`"],
                    "answer": 1,
                    "explanation": "The `with` protocol guarantees `__exit__` executes on normal exit, `return`, `break`, or exception."
                },
                {
                    "id": "py-m06-q3", "kind": "concept",
                    "question": "Why does `llm.stream()` return a generator instead of a `list[str]`?",
                    "options": ["Lists cannot hold strings", "Generators yield tokens incrementally with O(1) memory as they arrive instead of buffering the entire reply", "Generators run on multiple CPU cores", "Python forbids returning lists from HTTP calls"],
                    "answer": 1,
                    "explanation": "Lazy streaming gives immediate time-to-first-token and constant memory usage."
                }
            ]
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
            "body_md": """## 1. Mental Model: Full Exception Lifecycle
```python
try:
    data = json.loads(raw)          # code that may fail
except json.JSONDecodeError as err:
    raise ValueError("bad payload") from err  # preserve root cause!
else:
    process(data)                   # runs ONLY if try succeeded (keeps try narrow!)
finally:
    cleanup()                       # ALWAYS runs
```
Never catch bare `except:` (that swallows `KeyboardInterrupt`!). Catch specific exceptions or at most `except Exception as e:`.

### Essential Modern Stdlib Modules
- **`pathlib.Path`**: object-oriented paths (`Path.home() / ".config" / "app.toml"`), `.read_text()`, `.mkdir(parents=True, exist_ok=True)`.
- **`json`**: `loads` / `dumps` (always check `ensure_ascii=False` for Unicode).
- **`collections`**: `Counter`, `defaultdict`, `deque(maxlen=...)` (O(1) pops from both ends!).
- **`re`**: compiled regexes (`re.compile(r"...")`) for prompt parsing & tool-call extraction.
- **`logging`**: structured levels (`DEBUG`, `INFO`, `WARNING`, `ERROR`) instead of scattered `print()`.

## 2. GenAI / LangChain Connection
Parsing flaky JSON from LLMs, extracting fenced code blocks with `re`, loading API keys via `os.environ`, and keeping rolling chat memory with `deque(maxlen=20)`.""",
            "builtins": [
                {"name": "__import__(name)", "signature": "importlib.import_module('json')", "summary": "Low-level import hook behind `import`; prefer `importlib` in user code."},
                {"name": "pathlib.Path", "signature": "Path('a') / 'b.json'", "summary": "Cross-platform path manipulation and file I/O."},
                {"name": "collections.Counter / deque", "signature": "Counter(words).most_common(3)", "summary": "Frequency maps and O(1) bounded double-ended queues."},
                {"name": "json.loads / dumps", "signature": "json.loads(text)", "summary": "Parse and serialize JSON safely."}
            ],
            "starter": """import json, re
from collections import Counter, deque

raw = 'LLM output: ```json\\n{"tool": "search", "args": ["rust", "python", "rust"]}\\n```'
m = re.search(r"```json\\s*(\\{.*?\\})\\s*```", raw, re.S)
if not m:
    raise RuntimeError("No JSON block found")
payload = json.loads(m.group(1))
print("Parsed tool:", payload["tool"], "| Counts:", Counter(payload["args"]))

ring = deque(maxlen=3)
for msg in ["m1", "m2", "m3", "m4"]:
    ring.append(msg)
print("Rolling window:", list(ring))
""",
            "quiz": [
                {
                    "id": "py-m07-q1", "kind": "concept",
                    "question": "When does the `else:` block in `try / except / else / finally` execute?",
                    "options": ["When an exception IS caught", "Only when the `try` block completes with NO exception", "Always, just like `finally`", "Only when `finally` fails"],
                    "answer": 1,
                    "explanation": "`else` runs strictly when `try` succeeds without raising — keeping the `try` block minimal so you don't accidentally catch unrelated bugs."
                },
                {
                    "id": "py-m07-q2", "kind": "bug",
                    "question": "Why is bare `except:` considered dangerous in Python?",
                    "options": ["It is slower than `except Exception:`", "It catches BaseException subclasses like KeyboardInterrupt (Ctrl+C) and SystemExit", "It doesn't catch ValueError", "It is removed in Python 3.12"],
                    "answer": 1,
                    "explanation": "Bare `except:` catches `KeyboardInterrupt` and `SystemExit`, making your script ignore Ctrl+C!"
                },
                {
                    "id": "py-m07-q3", "kind": "predict",
                    "question": "What is `list(d)` after appending `1, 2, 3, 4` to `d = deque(maxlen=2)`?",
                    "options": ["[1, 2]", "[3, 4]", "[4, 3]", "Raises IndexError"],
                    "answer": 1,
                    "explanation": "A bounded `deque(maxlen=2)` automatically evicts the oldest items from the left, keeping `[3, 4]`."
                }
            ]
        },
        {
            "id": "py-m08-async-concurrency",
            "order": 8,
            "language": "python",
            "module": 8,
            "day": 3,
            "sprint_minutes": 35,
            "title": "M8 · Concurrency, Event Loop & `async` / `await` (`aiter` / `anext`)",
            "summary": "Cooperative multitasking, asyncio.gather, TaskGroup, Semaphore rate-limiting, async generators & executors.",
            "body_md": """## 1. Mental Model: Single-Thread Cooperative Event Loop
```
Sync (3 LLM calls × 1s each):   [==Call 1==][==Call 2==][==Call 3==]  -> 3.0s
Async (concurrent I/O):         [==Call 1==]
                                [==Call 2==]                          -> 1.0s!
                                [==Call 3==]
```
- `async def` defines a **coroutine function**. Calling it returns a coroutine object — it does NOT run until awaited (`await coro`) or scheduled (`asyncio.create_task`).
- **`await`** hands control back to the event loop while waiting on network/disk I/O.
- **Golden Rule:** NEVER call blocking `time.sleep()` or sync `requests.get()` inside an `async def` — it freezes every concurrent task! Use `asyncio.sleep()`, `httpx.AsyncClient`, or `asyncio.to_thread()`.
- **Rate Limiting:** `async with asyncio.Semaphore(5):` caps concurrent API calls cleanly.

## 2. GenAI / LangChain Connection
`await llm.ainvoke()`, `async for chunk in llm.astream()`, and `await chain.abatch(prompts)` all run on `asyncio` using `aiter()` / `anext()` under the hood!""",
            "builtins": [
                {"name": "aiter / anext", "signature": "await anext(async_gen, None)", "summary": "Async equivalents of iter() and next() (completes all 71 Python built-ins!)."},
                {"name": "asyncio.gather / TaskGroup", "signature": "async with asyncio.TaskGroup() as tg:", "summary": "Runs coroutines concurrently; TaskGroup cancels siblings on failure."},
                {"name": "asyncio.Semaphore", "signature": "sem = asyncio.Semaphore(4)", "summary": "Bounds concurrent I/O requests to prevent API 429 rate-limits."},
                {"name": "asyncio.to_thread", "signature": "await asyncio.to_thread(cpu_fn, x)", "summary": "Offloads blocking sync code to a worker thread safely."}
            ],
            "starter": """import asyncio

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

asyncio.run(main())
""",
            "quiz": [
                {
                    "id": "py-m08-q1", "kind": "bug",
                    "question": "Why does calling `time.sleep(2)` inside an `async def` hurt an async server?",
                    "options": ["It raises RuntimeError", "It blocks the entire event loop thread so no other coroutines can progress", "It only sleeps for 2 milliseconds", "It leaks memory"],
                    "answer": 1,
                    "explanation": "Because `asyncio` runs coroutines cooperatively on one thread, blocking `time.sleep` freezes every task. Always use `await asyncio.sleep(2)`."
                },
                {
                    "id": "py-m08-q2", "kind": "concept",
                    "question": "What is `asyncio.Semaphore(5)` used for when calling an LLM API on 100 prompts?",
                    "options": ["Spawning 5 Python processes", "Limiting concurrency so at most 5 requests are in-flight simultaneously", "Retrying failed requests 5 times", "Caching 5 responses"],
                    "answer": 1,
                    "explanation": "A semaphore gates entry to `async with sem:`, protecting you from hitting API rate limits while still maximizing throughput."
                },
                {
                    "id": "py-m08-q3", "kind": "concept",
                    "question": "What do the built-ins `aiter()` and `anext()` operate on?",
                    "options": ["Lists and tuples", "Async iterables and async iterators (like `llm.astream()`)", "File descriptors", "Thread pools"],
                    "answer": 1,
                    "explanation": "`aiter()` calls `__aiter__()` and `await anext()` calls `__anext__()`, powering `async for` token streaming."
                }
            ]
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
            "body_md": """## 1. Mental Model: What Happens Inside Every RAG / AI Stack
Even without external packages, every GenAI library (`httpx`, `tenacity`, `numpy`, `tiktoken`, `fastapi`) is built on 4 core patterns you can implement cleanly in pure Python:

```
Document ─► Overlapping Chunks ─► Vector Embeddings ─► Cosine Similarity Top-K ─► LLM Prompt
                                                          ▲
                                           dot(a, b) / (||a|| * ||b||)
```
1. **Sliding-Window Chunking:** Split text with overlap so context across boundaries isn't severed.
2. **Cosine Similarity:** Measures angle between normalized embedding vectors (`1.0` = identical meaning, `0.0` = unrelated).
3. **Exponential Backoff (`tenacity` pattern):** Retry transient HTTP `429`/`503` errors with `base * 2**attempt + jitter`.
4. **Structured API Envelopes:** Always set timeouts (`timeout=30.0`) on HTTP clients (`httpx.AsyncClient`).

## 2. Hardcore Sprint Task
Run the starter code to compute pure-Python cosine similarity for mini-embeddings and test overlapping document chunking!""",
            "builtins": [
                {"name": "math.sqrt / math.fsum", "signature": "math.sqrt(sum(x*x for x in v))", "summary": "Vector L2 norm and high-precision floating-point sums."},
                {"name": "httpx.AsyncClient", "signature": "async with httpx.AsyncClient(timeout=30) as c:", "summary": "Modern async/sync HTTP client used across OpenAI & LangChain SDKs."},
                {"name": "tenacity.retry", "signature": "@retry(wait=wait_exponential(), stop=stop_after_attempt(3))", "summary": "Declarative retry decorator for flaky network/LLM calls."},
                {"name": "tiktoken", "signature": "enc.encode(text)", "summary": "Fast BPE tokenizer for exact context-window budgeting."}
            ],
            "starter": """import math

def cosine_sim(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0

def chunk_words(text: str, size: int = 4, overlap: int = 1) -> list[str]:
    words = text.split()
    step = max(1, size - overlap)
    return [" ".join(words[i:i+size]) for i in range(0, len(words), step)]

q = [0.9, 0.1, 0.0]
docs = [("Rust ownership", [0.85, 0.15, 0.05]), ("Baking bread", [0.05, 0.1, 0.98])]
ranked = sorted(docs, key=lambda d: cosine_sim(q, d[1]), reverse=True)
for title, vec in ranked:
    print(f"{title}: sim={cosine_sim(q, vec):.3f}")
print("Chunks:", chunk_words("one two three four five six seven", size=4, overlap=1))
""",
            "quiz": [
                {
                    "id": "py-m09-q1", "kind": "concept",
                    "question": "Why do RAG document chunkers use an overlap (e.g., 50-100 tokens) between consecutive chunks?",
                    "options": ["To compress the text", "To prevent splitting a sentence or idea across chunk boundaries and losing retrieval context", "To double the vector dimension", "Because databases require duplicate text"],
                    "answer": 1,
                    "explanation": "Overlap ensures facts that sit right on a split boundary still appear intact in at least one chunk."
                },
                {
                    "id": "py-m09-q2", "kind": "concept",
                    "question": "What cosine similarity score indicates two embedding vectors point in the exact same semantic direction?",
                    "options": ["0.0", "1.0", "-1.0", "Infinity"],
                    "answer": 1,
                    "explanation": "Cosine similarity ranges from `-1.0` (opposite) through `0.0` (orthogonal) to `1.0` (identical direction)."
                },
                {
                    "id": "py-m09-q3", "kind": "concept",
                    "question": "Why add random jitter to exponential backoff retries?",
                    "options": ["To make logs prettier", "To prevent thundering-herd synchronized retry spikes hitting an overloaded API at the exact same millisecond", "To reduce JSON size", "Because asyncio requires randomness"],
                    "answer": 1,
                    "explanation": "Jitter spreads retries across time so hundreds of failed workers don't DDOS the API together on every retry."
                }
            ]
        },
        {
            "id": "py-m10-langgraph-capstone",
            "order": 10,
            "language": "python",
            "module": 10,
            "day": 3,
            "sprint_minutes": 40,
            "title": "M10 · Capstone: Reading & Building LangChain / LangGraph State Machines",
            "summary": "Put all 9 modules together: Runnables, Tool Registry, State Graph Nodes, Conditional Edges & Async Loops.",
            "body_md": """## 1. Mental Model: Everything in LangChain / LangGraph Demystified
Look at any real LangGraph agent file now — every single line uses concepts you just mastered in Modules 1–9:
```
TypedDict State (M5) ──► Node Function (M3) ──► Conditional Router ──► Tool Call (M4)
        ▲                                                                   │
        └────────────────── Reducer merges new messages ◄───────────────────┘
```
1. **State** is a `TypedDict` with reducers (`Annotated`).
2. **Nodes** are plain (or `async`) functions taking `state` and returning a **partial state update dict** (merged cleanly without mutating the old dict!).
3. **Tools** are decorated functions (`@tool`) stored in a dispatch dict (`tools[name](**args)`).
4. **Edges** route dynamically (`if state["tool_calls"]: "tools" else "end"`).

## 2. Hardcore Capstone Task
Run this mini LangGraph-style agent loop built in 35 lines of pure Python — then head straight to **BOSS EXAM · Python** to prove mastery!""",
            "builtins": [
                {"name": "RunnableSequence (`|`)", "signature": "prompt | llm | parser", "summary": "Composes steps via __or__ with uniform invoke/ainvoke/stream/batch API."},
                {"name": "StateGraph", "signature": "graph.add_node / add_conditional_edges", "summary": "Cyclic directed state machine for multi-step AI agents."},
                {"name": "Tool Calling Loop", "signature": "tools[name](**kwargs)", "summary": "Model emits structured JSON args -> Python executes tool -> feeds observation back."}
            ],
            "starter": """from typing import Callable, TypedDict

class AgentState(TypedDict):
    messages: list[str]
    steps: int
    done: bool

TOOLS: dict[str, Callable[..., str]] = {
    "calc": lambda expr: str(eval(expr, {"__builtins__": {}}, {})),
}

def planner_node(state: AgentState) -> dict:
    if state["steps"] == 0:
        obs = TOOLS["calc"]("6 * 7")
        return {"messages": state["messages"] + [f"tool:calc -> {obs}"], "steps": 1}
    return {"messages": state["messages"] + ["final: Answer is 42"], "done": True}

def run_graph(state: AgentState) -> AgentState:
    cur = dict(state)
    while not cur["done"] and cur["steps"] < 5:
        cur = cur | planner_node(cur)
    return cur

final = run_graph({"messages": ["user: compute 6*7"], "steps": 0, "done": False})
for m in final["messages"]:
    print(m)
""",
            "quiz": [
                {
                    "id": "py-m10-q1", "kind": "concept",
                    "question": "Why do LangGraph node functions return a partial update dict (`{'steps': 1}`) instead of mutating `state` in place?",
                    "options": ["Python dicts cannot be mutated", "Returning partial updates lets the graph engine apply reducers, checkpoint snapshots, and support time-travel replay cleanly", "Partial dicts use less CPU", "To avoid JSON serialization"],
                    "answer": 1,
                    "explanation": "Immutable-style partial updates enable LangGraph checkpointing, parallel branch merging via reducers, and state replay."
                },
                {
                    "id": "py-m10-q2", "kind": "bug",
                    "question": "Why must an agent loop always enforce a maximum step limit (`cur['steps'] < 5` / `recursion_limit`)?",
                    "options": ["To prevent infinite tool-calling loops that burn tokens/money forever", "Python only allows 5 iterations in a while loop", "Dictionaries overflow after 5 keys", "Asyncio cancels loops after 5 ticks"],
                    "answer": 0,
                    "explanation": "LLMs can hallucinate repeated tool calls; a hard recursion/step cap guarantees termination."
                },
                {
                    "id": "py-m10-q3", "kind": "predict",
                    "question": "In Python 3.9+, what does `{'a': 1, 'b': 2} | {'b': 9, 'c': 3}` produce?",
                    "options": ["{'a': 1, 'b': 2, 'c': 3}", "{'a': 1, 'b': 9, 'c': 3}", "TypeError", "{'b': 9, 'c': 3}"],
                    "answer": 1,
                    "explanation": "The dict union operator `|` returns a new dict where right-hand keys override left-hand keys."
                }
            ]
        },
    ]
