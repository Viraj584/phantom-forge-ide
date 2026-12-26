"""Python Chapters 19 & 20: RAG Math, Resilient Retries, and Checkpointed Agent Capstone."""
from . import build_lesson


def ch19():
    starter = r"""from math import hypot

query = (1, 0)
docs = {"guide": (3, 4), "index": (0, 1)}


def score(name):
    vector = docs[name]
    dot = sum(a * b for a, b in zip(query, vector, strict=True))
    return dot / (hypot(*query) * hypot(*vector))


best = max(docs, key=score)
print(best, score(best))
# Output: guide 0.6"""

    body_md = r"""### 1. The Big Picture & Mental Model (From Zero)

Every production **RAG (Retrieval-Augmented Generation)** system solves **four concrete engineering problems** before calling an LLM — like preparing an open-book exam under strict page and time limits:

1. **Overlapping Chunking (Index Cards):** Slice large documents into windows with **overlap** so critical sentences aren't severed across boundaries, while storing `(start, stop)` offsets so citations resolve back to the exact source.
2. **Cosine Similarity (Compass Angles):** Embeddings turn text into vectors. **Cosine similarity** compares *direction* (ignoring vector length!): `+1.0` = identical direction, `0.0` = perpendicular (unrelated), `-1.0` = opposite.
3. **Token Budgeting (Carry-On Suitcase):** Subtract fixed overhead — system prompt, conversation history, tool JSON schemas, and reserved reply tokens — BEFORE packing ranked evidence into the remaining context window.
4. **Jittered Exponential Backoff (Polite Redialing):** When an API returns `429 Too Many Requests`, randomizing wait times across exponential ceilings prevents thousands of clients from creating a synchronized **thundering-herd** retry storm!

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Picture reading a long ribbon of words through a 4-word magnifying glass that slides forward 3 words at a time (`width - overlap`)—stopping the moment it touches the ribbon's end so you don't re-read a tiny leftover stub. To compare two arrow directions fairly regardless of arrow length, `hypot` measures each arrow without breaking the ruler, `fsum` prevents tiny rounding pennies from drifting, and `strict=True` catches mismatched rulers immediately.
>
> - **Sliding Magnifying Glass** → **`Chunk Stride (width - overlap) & Exact Termination`**: Enforcing `0 <= overlap < width` guarantees positive stride, and breaking at `stop == len(words)` eliminates redundant tail chunks.
> - **Safe Compass Angle Math** → **`Cosine Similarity (fsum / hypot / zip strict=True)`**: `math.fsum` eliminates floating-point cancellation drift, `math.hypot` prevents norm overflow/underflow, and `zip(..., strict=True)` rejects dimension mismatches.
> - **Packing Fixed Gear Before Souvenirs** → **`Context-Window Budget Reservation`**: Subtracting system prompt, tool schemas, and reply reserves upfront leaves the exact token ceiling (`remaining`) for greedy evidence packing.

#### A. Window Stride Math & Exact Termination
With `0 <= overlap < width`, **`stride = width - overlap`** (strictly positive!). Break immediately when `stop == len(words)` so you never emit redundant tail chunks already covered by the previous window:

```text
words (len=7):  [0:a] [1:b] [2:c] [3:d] [4:e] [5:f] [6:g]
width=4, overlap=1  -->  stride = 3

  Chunk 1: [0:4] -> "a b c d"
  Chunk 2: [3:7] -> "d e f g"   (stop == 7 -> BREAK! No redundant [6:7]!)
```

#### B. Cosine Geometry & Numerical Stability
```text
                        a · b              fsum(x*y for x, y in zip(a, b, strict=True))
  cos(theta)  =  ───────────────────  =  ──────────────────────────────────────────────
                   ||a|| * ||b||                   hypot(*a) * hypot(*b)

  query=(1, 0), doc=(3, 4):  dot = 3, hypot(3, 4) = 5.0  -->  cosine = 3 / 5 = 0.6
```
- **`math.hypot(*v)`** scales internally to prevent floating-point overflow/underflow.
- **`math.fsum(...)`** uses compensated summation to eliminate floating-point cancellation drift across thousands of dimensions.
- **`zip(a, b, strict=True)`** rejects dimension mismatches immediately instead of silently truncating!

| Step | Candidate (`cost`) | `remaining` Before | Decision | `remaining` After |
| --- | --- | --- | --- | --- |
| 0 | Context `100 - 20 - 15 - 30` | `100` | Reserve prompt, tools, reply | `35` |
| 1 | Rank #1 `"a"` (`25`) | `35` | `25 <= 35` → **TAKE `"a"`** | `10` |
| 2 | Rank #2 `"b"` (`16`) | `10` | `16 > 10` → **SKIP `"b"`** | `10` |
| 3 | Rank #3 `"c"` (`10`) | `10` | `10 <= 10` → **TAKE `"c"`** | `0` |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Overlapping Window Chunker with Offsets

```python
def chunks(text: str, width: int, overlap: int):
    if not 0 <= overlap < width:
        raise ValueError("require 0 <= overlap < width")
    words = text.split()
    for start in range(0, len(words), width - overlap):
        stop = min(start + width, len(words))
        yield start, stop, " ".join(words[start:stop])
        if stop == len(words):
            break


for span in chunks("a b c d e f g", width=4, overlap=1):
    print(span)
# Output: (0, 4, 'a b c d')
# Output: (3, 7, 'd e f g')
```

**Try This Experiment:** Append `" h"` and verify the final shortened window `(6, 8, 'g h')` uses an exclusive `stop` index.

#### Walkthrough 2 (Numerical Math): Stable Cosine Similarity Ranking

```python
from math import fsum, hypot


def cosine(a, b) -> float:
    if len(a) != len(b):
        raise ValueError("dimension mismatch")
    scale = hypot(*a) * hypot(*b)
    if scale == 0.0:
        raise ValueError("zero vector has undefined cosine")
    return fsum(x * y for x, y in zip(a, b, strict=True)) / scale


docs = {"b": (3, 4), "a": (2, 0), "c": (0, 2), "d": (-1, 0)}
scores = {k: cosine((1, 0), v) for k, v in docs.items()}
for key in sorted(scores, key=scores.get, reverse=True):
    print(key, round(scores[key], 4))
# Output: a 1.0
# Output: b 0.6
# Output: c 0.0
# Output: d -1.0
```

**Try This Experiment:** Notice scaling `"a"` to `(200, 0)` keeps its cosine at `1.0`; if embeddings are unit-normalized at index time, cosine reduces to just the dot product!

#### Walkthrough 3 (Budget & Tool Schema): Context Reservation + Closed Schema

```python
TOOL_SCHEMA = {
    "type": "object",
    "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 5}},
    "required": ["limit"],
    "additionalProperties": False,
}

remaining = 100 - 20 - 15 - 30  # context - prompt - tools - reply
chosen = []
for key, cost in [("a", 25), ("b", 16), ("c", 10)]:
    if cost <= remaining:
        chosen.append(key)
        remaining -= cost

print(chosen, remaining, "| closed?", TOOL_SCHEMA["additionalProperties"] is False)
# Output: ['a', 'c'] 0 | closed? True
```

**Try This Experiment:** Increase tool overhead from `15` to `16` (`remaining = 34`) and trace why `"c"` no longer fits after `"a"`.

#### Walkthrough 4 (Production Resilience): Offline Backoff + Full Jitter + `Retry-After`

```python
import random


class RateLimited(Exception):
    def __init__(self, retry_after: float | None = None):
        self.retry_after = retry_after
        super().__init__(f"429 (retry_after={retry_after})")


def call_with_backoff(fn, *, max_attempts=3, base=1.0, cap=8.0, rng=None, sleep=None):
    rng = rng or random.Random(0)
    sleep = sleep or (lambda _s: None)
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except RateLimited as err:
            if attempt == max_attempts:
                raise
            ceiling = min(cap, base * (2 ** (attempt - 1)))
            delay = err.retry_after if err.retry_after is not None else round(rng.uniform(0, ceiling), 3)
            sleep(delay)


codes = iter([(429, 1.5, None), (429, None, None), (200, None, {"hits": 2})])


def mock_get():
    code, ra, body = next(codes)
    if code == 429:
        raise RateLimited(ra)
    return body


delays = []
print(call_with_backoff(mock_get, rng=random.Random(42), sleep=delays.append), "delays=", delays)
# Output: {'hits': 2} delays= [1.5, 1.279]
```

Production **`httpx` + `tenacity`** equivalent:
```text
# with httpx.Client(transport=httpx.MockTransport(handler), timeout=3) as client:
#     for attempt in Retrying(retry=retry_if_exception_type(RateLimited),
#                             stop=stop_after_attempt(3), reraise=True,
#                             wait=wait_random_exponential(multiplier=1, max=8)):
#         with attempt:
#             r = client.get("https://api.example/search")
#             if r.status_code == 429: raise RateLimited()
#             r.raise_for_status()
```

**Try This Experiment:** Supply three `429` tuples and verify `RateLimited` escapes cleanly on attempt 3 with no extra sleep.

---

### 4. Side-by-Side Comparisons & Famous Traps

| Strategy | Behavior | Advantage | Hidden Risk |
| --- | --- | --- | --- |
| Zero-overlap chunks | `stride == width` | Minimum embedding cost | Cuts key facts mid-sentence |
| Overlapping chunks | `stride = width - overlap` | Preserves boundary context | Higher index cost & near-duplicates |
| Cosine similarity | Direction angle (`-1..+1`) | Invariant to vector scale | Undefined on zero vector; model-specific |
| Fixed retry sleep | All clients retry together | Trivial code | **Thundering-herd** retry spikes |
| Exponential + full jitter | Random in `[0, min(cap, 2^k)]` | Smooths load recovery | Needs hard cap + idempotent requests |

> **Famous Trap + Official Fix**
> **Using Word Count (`len(text.split())`) as Your Token Budget:** Code, JSON, URLs, and multilingual text often expand to **3–8 tokens per word**, silently overflowing context limits or truncating replies!
> **Official Fix:** Count tokens on the **final serialized request** with the model's exact tokenizer, subtract system + tools + reply reservations first, and leave a safety margin.

**Quick Reference (Fluent Python 2e & Effective Python 3e)**

| Signature | Behavior |
| --- | --- |
| `str.split()` | Split whitespace-separated words for window chunking. |
| `range(start, stop, stride)` | Step across overlapping window offsets (`width - overlap`). |
| `math.hypot(*coords)` | Overflow/underflow-safe Euclidean vector norm. |
| `math.fsum(values)` | High-precision compensated floating-point sum. |
| `zip(a, b, strict=True)` | Elementwise vector pairing rejecting dimension mismatches. |
| `sorted(keys, key=scores.get, reverse=True)` | Rank document IDs from highest to lowest similarity. |
| `random.Random(seed)` | Isolated deterministic RNG for reproducible jitter tests. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** If the user's search compass is broken (zero `query_vec`), stop right away because you can't point anywhere—but if ONE book on the shelf has a torn barcode (`(0, 0)`), simply set that one book aside (`skipped_invalid`) instead of shutting down the whole library, and pack qualifying books until your backpack (`budget`) is full!
>
> - **Simple Rule** → **Engineering Invariant**: Fail fast on a zero `query_vec`, quarantine invalid corpus vectors without aborting search, retain only `sim >= min_score`, and guarantee `used_tokens <= budget`.
> - **What Breaks First** → **Real Failure Mode**: Dividing by `hypot(0, 0)` crashes with `ZeroDivisionError` (failing the entire query over one corrupt row), and stopping at the first oversized chunk misses smaller qualifying evidence that still fits.

**Problem:** Build an offline **Mini-RAG Retriever & Context Packer** (`retrieve_context`) that scores chunks against `query_vec`, quarantines corrupt zero vectors instead of crashing, enforces `min_score`, and packs evidence inside `budget`.

- **Contract:** Inputs: `corpus`, `query_vec`, `budget`, `min_score`. Output: `{"selected", "used_tokens", "skipped_invalid"}`. Invariant: `used_tokens <= budget`; all scores `>= min_score`; zero `query_vec` fails fast while bad corpus vectors are quarantined.
- **Edge-Case Interrogation:** Zero `query_vec` → raise `ValueError`. One corrupt `(0, 0)` doc → increment `skipped_invalid`, continue serving healthy docs. Oversized high-rank chunk → skip and try smaller qualifying chunks.
- **Plain-English Plan + Hand-Trace:** Validate `query_vec` → score valid docs → sort by `(score, -tokens)` descending → greedily pack within `budget`.

| Step | Candidate | Score (`min=0.5`) | Cost (`budget=30`) | Action |
| --- | --- | --- | --- | --- |
| 1 | `d1` `(2, 0)` | `1.00` | `20` | TAKE (`used=20`) |
| 2 | `d3` `(4, 3)` | `0.80` | `10` | TAKE (`used=30`) |
| 3 | `d2` `(3, 4)` | `0.60` | `15` | SKIP (`15 > 0`) |
| 4 | `d4` `(0, 0)` | Zero vector | `5` | QUARANTINE (`bad=1`) |

```python
from math import fsum, hypot


def cosine(a, b) -> float:
    if len(a) != len(b):
        raise ValueError("dimension mismatch")
    scale = hypot(*a) * hypot(*b)
    if scale == 0.0:
        raise ValueError("zero vector")
    return fsum(x * y for x, y in zip(a, b, strict=True)) / scale


def retrieve_context(corpus, query_vec, *, budget: int, min_score: float = 0.5):
    if hypot(*query_vec) == 0.0:
        raise ValueError("query vector cannot be zero")
    scored, skipped_invalid = [], 0
    for doc in corpus:
        try:
            sim = cosine(query_vec, doc["vec"])
        except ValueError:
            skipped_invalid += 1  # Quarantine corrupt row instead of failing search.
            continue
        if sim >= min_score:
            scored.append((sim, doc))
    scored.sort(key=lambda p: (p[0], -p[1]["tokens"]), reverse=True)
    selected, used = [], 0
    for sim, doc in scored:
        if used + doc["tokens"] <= budget:
            selected.append({"id": doc["id"], "score": round(sim, 4)})
            used += doc["tokens"]
    return {"selected": selected, "used_tokens": used, "skipped_invalid": skipped_invalid}


corpus = [
    {"id": "d1", "vec": (2, 0), "tokens": 20},
    {"id": "d2", "vec": (3, 4), "tokens": 15},
    {"id": "d3", "vec": (4, 3), "tokens": 10},
    {"id": "d4", "vec": (0, 0), "tokens": 5},
    {"id": "d5", "vec": (-1, 0), "tokens": 5},
]
res = retrieve_context(corpus, (1, 0), budget=30, min_score=0.5)
print([r["id"] for r in res["selected"]], "used=", res["used_tokens"], "bad=", res["skipped_invalid"])
# Output: ['d1', 'd3'] used= 30 bad= 1
```

- **Scientific Debugging Habit:** Log the top-5 `(doc_id, score, preview)` BEFORE calling the LLM (most "hallucinations" are retrieval bugs!); verify query & index use the same embedding model; assert `prompt + evidence + reply <= context_limit`.

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Local RAG Math & Resilient Retry Toolkit** in your split editor.

**Starter Blueprint**

```python
__STARTER_CODE__
```

- **Level 1 · Core Implementation:** Upgrade `score` to use `math.fsum`, validate dimensions, reject zero vectors, and return all docs ranked descending.
- **Level 2 · Edge-Case Armor:** Add `chunks(text, width, overlap)` yielding `(start, stop, text)` plus `pack_budget(ranked, remaining)` skipping oversized chunks.
- **Level 3 · Senior Engineer Upgrade:** Wrap a simulated `429 -> 429 -> 200` retriever in jittered exponential backoff honoring `Retry-After` and capping `max_attempts`.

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
        id="py-19-genai-rag-math",
        module=19,
        phase=4,
        day=5,
        title="Retrieval math, budgets and resilient tool calls",
        summary="Master overlapping chunk strides, numerically stable cosine similarity, context-window token budgeting, closed tool schemas, and jittered retries.",
        body_md=body_md,
        builtins=[
            ("str.split()", "Split text on whitespace runs into word lists for window chunking."),
            ("range(start, stop, stride)", "Generate overlapping chunk start offsets using stride = width - overlap."),
            ("math.hypot(*coords)", "Compute overflow-safe Euclidean length for vector normalization."),
            ("math.fsum(values)", "Compute high-precision compensated floating-point sums for dot products."),
            ("zip(a, b, strict=True)", "Iterate vector coordinates while rejecting dimension mismatches immediately."),
            ("sorted(keys, key=scores.get, reverse=True)", "Rank candidate chunks in descending similarity order."),
            ("random.Random(seed)", "Create an isolated deterministic RNG for testable exponential-backoff jitter."),
        ],
        starter=starter,
        drill=(
            "Subtract overlap from width to compute stride.",
            "width, overlap = 4, 1\nprint(list(range(0, 7, width)))",
            "[0, 3, 6]",
        ),
        questions=[
            ("predict", "What prints?", ["3", "4", "5.0", "7"], 2,
             "`hypot(3, 4)` computes the Euclidean length 5.0.",
             "from math import hypot\nprint(hypot(3, 4))"),
            ("concept", "Which vector has undefined cosine similarity with every vector?",
             ["zero", "unit", "negative unit", "query itself always"], 0,
             "A zero vector has Euclidean length 0, making division by `||a|| * ||b||` undefined."),
            ("bug", "What guarantees a retry loop stops during a prolonged 429 outage?",
             ["jitter alone", "stop_after_attempt", "larger prompt", "higher overlap"], 1,
             "A hard attempt cap (or total deadline) bounds retries so clients never loop forever."),
            ("concept", "Which JSON Schema property forbids undeclared keys in a tool call?",
             ["required", "minimum", "title", "additionalProperties false"], 3,
             "`additionalProperties: false` closes the object schema against unknown fields."),
            ("predict", "How much evidence space remains?", ["35", "50", "65", "85"], 0,
             "`100 - 20 - 15 - 30 = 35` tokens remain after subtracting all fixed reservations.",
             "print(100 - 20 - 15 - 30)"),
        ],
    )


def ch20():
    starter = r"""import json

tools = {"lookup": lambda q: {"python": "language"}.get(q, "missing")}
state = {"query": " Python ", "left": 1, "seen": None}
history = []
while state["seen"] is None and state["left"] > 0:
    topic = state["query"].strip().lower()
    state["seen"] = tools["lookup"](topic)
    state["left"] -= 1
    history.append(json.dumps(state))
restored = json.loads(history[-1])
print(restored["seen"], restored["left"])
# Output: language 0"""

    body_md = r"""### 1. The Big Picture & Mental Model (From Zero)

Welcome to your **Python Mastery Capstone**! Chapters 11–19 — closures, `__or__` pipes, exception boundaries, `TypedDict` validation, generators, `asyncio`, descriptors, and RAG budgeting — now unite into **one production architecture**: a **checkpointed, cyclic search agent** (the exact design behind **LangGraph**!).

Picture a research assistant moving through a **secured flowchart of rooms**:
1. **Shared Clipboard (`State`)**: A typed dict (`query`, `left`, `seen`, `answer`) passed between nodes; each node returns a **partial update** without mutating prior snapshots.
2. **Pipe Planner (`normalize | plan`)**: An LCEL `__or__` pipe turning messy text into a structured tool call.
3. **Security Gate (`dispatch`)**: Treats every proposal as untrusted data — checking exact keys, private allowlists, types, and length bounds (never `eval`!).
4. **Conditional Router + Double Guard**: `route(state)` picks `"tool"` or `END`; both `left` budget AND `recursion_limit` guarantee termination.
5. **Checkpointer (`thread_id`)**: Saves an immutable JSON snapshot `(values, next)` after every node for debugging, thread isolation, and crash recovery.

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Picture a board-game loop where a robot walks between the "Think" room (`agent`) and the "Search" room (`tool`), paying 1 coin (`left -= 1`) every time it searches until it finds an answer or runs out of coins. After every room visit, a camera snaps a sealed Polaroid (`Checkpointer`) for that player's lane (`thread_id`), and any growing log list is always copied onto a fresh sheet (**pure reducer**) so old Polaroids never change!
>
> - **Coin-Metered Room Loop** → **`Cyclic StateGraph & Dual Termination Guards`**: Each `tool` hop spends `left -= 1` while the engine enforces `steps <= recursion_limit`, mathematically guaranteeing the cycle reaches `END`.
> - **Sealed Polaroid Per Room Visit** → **`Thread-Scoped Checkpointer (values, next)`**: Serializing immutable JSON snapshots keyed by `thread_id` isolates concurrent sessions and records exact resume nodes (`next`).
> - **Fresh Sheet Instead of Erasing Old Photos** → **`Pure State Reducers ([*old, *new])`**: Merging list updates into brand-new lists (never mutating in place) preserves every historical checkpoint snapshot intact.

```text
  START ──► [ agent ] ──(route -> END)──► END
               ▲  │
        fixed  │  │ (route -> "tool")
               │  ▼
            [  tool  ]  (spends 1 unit: left -= 1)

CHECKPOINT LOG for thread_id="demo" (serialized immutable snapshots):
  1 (agent): {query:" Python ", left:1, seen:None,       answer:None}       next=("tool",)
  2 (tool) : {query:" Python ", left:0, seen:"language", answer:None}       next=("agent",)
  3 (agent): {query:" Python ", left:0, seen:"language", answer:"language"} next=() <-- DONE!
```

When merging a partial update into `state`: scalar fields use last-write-wins (`new[k] = update[k]`), while accumulated lists (like `trace` or `messages`) use a **pure reducer** (`[*old_list, *new_items]`) so earlier checkpoints in memory are NEVER silently mutated!

| Step | Active Node | State Before | Partial Update | Next (`route`) |
| --- | --- | --- | --- | --- |
| 1 | `agent` | `left=1, seen=None` | `{"answer": None}` | `"tool"` |
| 2 | `tool` | `left=1, seen=None` | `{"seen": "language", "left": 0}` | `"agent"` |
| 3 | `agent` | `left=0, seen="language"` | `{"answer": "language"}` | `END` (`next=()`) ✓ |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Pure-Python LCEL Runnable Pipe (`|`, `invoke`, `batch`)

```python
class RunnableLambda:
    def __init__(self, fn):
        self.fn = fn

    def invoke(self, value):
        return self.fn(value)

    def batch(self, values):
        return [self.invoke(v) for v in values]

    def __or__(self, other):
        other = other if isinstance(other, RunnableLambda) else RunnableLambda(other)
        return RunnableLambda(lambda x: other.invoke(self.invoke(x)))


def normalize(text: str) -> str:
    cleaned = text.strip().lower()
    if not cleaned:
        raise ValueError("blank topic")
    return cleaned


pipe = RunnableLambda(normalize) | RunnableLambda(lambda t: {"name": "lookup", "args": {"topic": t}})
print("invoke:", pipe.invoke(" PYTHON "))
print("batch:", [c["args"]["topic"] for c in pipe.batch([" A ", " B "])])
# Output: invoke: {'name': 'lookup', 'args': {'topic': 'python'}}
# Output: batch: ['a', 'b']
```

Real-world `langchain_core` comparison:
```text
# from langchain_core.runnables import RunnableLambda
# pipe = RunnableLambda(normalize) | RunnableLambda(plan)
# pipe.invoke(" PYTHON ")  # Identical operator & methods!
```

**Try This Experiment:** Call `pipe.invoke("   ")` inside `try / except ValueError` and confirm `normalize` stops blank topics before planning.

#### Walkthrough 2 (Security Boundary): Hardened Allowlisted Tool Dispatch

```python
TOOLS = {"lookup": lambda t: {"python": "language"}.get(t, "missing")}


def dispatch(call: dict) -> str:
    if not isinstance(call, dict) or set(call) != {"name", "args"}:
        raise ValueError("bad call")
    name, args = call["name"], call["args"]
    if not isinstance(name, str) or name not in TOOLS:
        raise ValueError("unknown tool")
    if not isinstance(args, dict) or set(args) != {"topic"}:
        raise ValueError("bad arguments")
    topic = args["topic"]
    if not isinstance(topic, str) or not 1 <= len(topic) <= 80:
        raise ValueError("bad topic")
    return TOOLS[name](topic)


print("hit:", dispatch({"name": "lookup", "args": {"topic": "python"}}))
print("miss:", dispatch({"name": "lookup", "args": {"topic": "cobol"}}))
# Output: hit: language
# Output: miss: missing
```

**Try This Experiment:** Pass `{"name": "lookup", "args": {"topic": "python", "admin": True}}` and confirm the tool never runs.

#### Walkthrough 3 (Capstone Engine): Mini `StateGraph` + Thread-Scoped `InMemorySaver`
This complete ~40-line stdlib engine mirrors LangGraph's exact API (`add_node`, `add_edge`, `add_conditional_edges`, `compile`, `invoke`, `get_state`, `recursion_limit`)!

```python
from dataclasses import dataclass
import json
from typing import TypedDict

START, END = "__start__", "__end__"


@dataclass(frozen=True)
class Snapshot:
    values: dict
    next: tuple[str, ...]


class InMemorySaver:
    def __init__(self):
        self._store: dict[str, list[str]] = {}

    def save(self, tid: str, values: dict, nxt: tuple[str, ...]):
        self._store.setdefault(tid, []).append(json.dumps({"values": values, "next": list(nxt)}))

    def latest(self, tid: str) -> Snapshot:
        raw = json.loads(self._store[tid][-1])
        return Snapshot(raw["values"], tuple(raw["next"]))


class StateGraph:
    def __init__(self, schema):
        self.nodes, self.edges, self.cond = {}, {}, {}

    def add_node(self, name, fn): self.nodes[name] = fn
    def add_edge(self, src, dst): self.edges[src] = dst
    def add_conditional_edges(self, src, router): self.cond[src] = router

    def compile(self, *, checkpointer: InMemorySaver):
        return Compiled(self.nodes, self.edges, self.cond, checkpointer)


class Compiled:
    def __init__(self, nodes, edges, cond, cp):
        self.nodes, self.edges, self.cond, self.cp = nodes, edges, cond, cp

    def invoke(self, initial: dict, config: dict) -> dict:
        tid, limit = config["configurable"]["thread_id"], config.get("recursion_limit", 8)
        state, cur, steps = dict(initial), self.edges[START], 0
        while cur != END:
            steps += 1
            if steps > limit:
                raise RuntimeError("recursion_limit exceeded")
            state = {**state, **self.nodes[cur](dict(state))}
            nxt = self.cond[cur](state) if cur in self.cond else self.edges[cur]
            self.cp.save(tid, state, () if nxt == END else (nxt,))
            cur = nxt
        return state

    def get_state(self, config: dict) -> Snapshot:
        return self.cp.latest(config["configurable"]["thread_id"])


class State(TypedDict):
    query: str
    left: int
    seen: str | None
    answer: str | None


tools = {"lookup": lambda q: {"python": "language"}.get(q, "missing")}


def agent(s: State):
    return {"answer": s["seen"]} if s["seen"] is not None else {"answer": "stop" if s["left"] <= 0 else None}


def tool(s: State):
    topic = s["query"].strip().lower()
    return {"seen": tools["lookup"](topic), "left": s["left"] - 1}


g = StateGraph(State)
g.add_node("agent", agent)
g.add_node("tool", tool)
g.add_edge(START, "agent")
g.add_conditional_edges("agent", lambda s: END if s["answer"] is not None else "tool")
g.add_edge("tool", "agent")
app = g.compile(checkpointer=InMemorySaver())

c1 = {"configurable": {"thread_id": "t1"}, "recursion_limit": 8}
c2 = {"configurable": {"thread_id": "t2"}, "recursion_limit": 8}
r1 = app.invoke({"query": " Python ", "left": 1, "seen": None, "answer": None}, c1)
r2 = app.invoke({"query": " Python ", "left": 0, "seen": None, "answer": None}, c2)
s1, s2 = app.get_state(c1), app.get_state(c2)
print("t1:", r1["answer"], s1.values["left"], s1.next)
print("t2:", r2["answer"], s2.values["left"], s2.next)
# Output: t1: language 0 ()
# Output: t2: stop 0 ()
```

Production **LangGraph** equivalent (identical API):
```text
# from langgraph.graph import StateGraph, START, END
# from langgraph.checkpoint.memory import InMemorySaver
# g = StateGraph(State); g.add_node("agent", agent); g.add_node("tool", tool)
# g.add_edge(START, "agent"); g.add_conditional_edges("agent", route); g.add_edge("tool", "agent")
# app = g.compile(checkpointer=InMemorySaver())
# app.invoke(initial, {"configurable": {"thread_id": "demo"}, "recursion_limit": 8})
```

**Try This Experiment:** Compare `len(app.cp._store["t1"])` (`3`) vs `len(app.cp._store["t2"])` (`1`) — both threads stay isolated!

---

### 4. Side-by-Side Comparisons & Famous Traps

| Concern | Fragile Prototype | Production Agent Design | Why It Matters |
| --- | --- | --- | --- |
| Loop exit | `while not done:` | `left` budget + `recursion_limit` | Guarantees bounded cost & termination |
| List state | `state["trace"].append(x)` | Pure reducer `[*old, *new]` | Preserves immutable historical snapshots |
| Tool calls | `eval` / dynamic `__import__` | Closed schema + private allowlist | Neutralizes prompt injection |
| Persistence | `InMemorySaver` (RAM only) | Durable Postgres/SQLite store | Survives restarts & deploys |
| Multi-tenant | Shared global dict | Authorized `thread_id` per session | Prevents cross-user leaks |

> **Famous Trap + Official Fix**
> **Duplicate External Writes on Checkpoint Replay:** If a process crashes *after* a tool charges a card or sends an email, but *before* the checkpointer saves the post-tool state, resuming from the last checkpoint executes that external write a **second time**!
> **Official Fix:** Pair durable checkpointing with deterministic **`operation_id` idempotency keys** (`f"{thread_id}:step-{n}:{tool}"`) so replayed side effects deduplicate safely!

**Quick Reference (Fluent Python 2e, Effective Python 3e & LangGraph)**

| Signature | Behavior |
| --- | --- |
| `RunnableLambda(fn)` | Wrap any callable into an `invoke` / `batch` / `|` composable stage. |
| `pipe.invoke(val)` / `pipe.batch(xs)` | Execute a composed runnable on one input or an ordered list. |
| `StateGraph(State)` | Declare a typed cyclic state-transition graph. |
| `add_node(name, fn)` | Register a node returning a partial state update dict. |
| `add_conditional_edges(src, route)` | Dynamically branch to the next node name or `END`. |
| `compile(checkpointer=saver)` | Lock graph topology and attach per-thread checkpoint storage. |
| `get_state(config)` | Inspect the latest saved state values and pending `next` nodes. |
| `recursion_limit` | Hard step ceiling protecting cyclic graphs from runaway loops. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Stamp a unique receipt number (`thread-7:step-1:lookup`) on every purchase so if the power blinks right after the card is charged and the robot retries that step, the cashier sees the stamped receipt and hands back the saved result instead of charging twice!
>
> - **Simple Rule** → **Engineering Invariant**: Gate external side effects behind a durable `op_id` receipt (`exec_count <= 1` per `op_id`) and merge trace updates purely (`[*old, *new]`) so `initial["trace"]` is never mutated.
> - **What Breaks First** → **Real Failure Mode**: Replaying a step after a crash-before-checkpoint executes duplicate external writes (double charges or duplicate emails), and mutating `state["trace"].append(...)` in place silently corrupts historical snapshots.

**Problem:** Add **replay-safe idempotency** and a **pure `trace` reducer** to our agent so re-executing a tool step after a simulated crash-before-checkpoint executes the side effect **at most once** and never mutates prior snapshots.

- **Contract:** `idempotent_lookup(op_id, topic)` returns `(result, mode)` with `exec_count <= 1` per `op_id`; `apply_update` appends `"trace"` purely without mutating input `state`.
- **Edge-Case Interrogation:** Same topic across two threads → include `thread_id` in `op_id`. Replay after crash → check durable `receipt_store` BEFORE running side effect. History integrity → `initial["trace"]` remains `[]` after update.
- **Plain-English Plan + Hand-Trace:** Run tool with `op_key`, simulate crash before checkpoint save, replay with identical `op_key`, merge trace via pure reducer, assert `exec_count == 1`.

| Step | Event | `op_id` Cached? | `exec_count` | Returned |
| --- | --- | --- | --- | --- |
| 1 | First `tool` run | No → executes & stores receipt | `0 → 1` | `("language", "executed_fresh")` |
| 2 | Crash before checkpoint | Receipt persists in store ✓ | `1` | (restart) |
| 3 | Replay same `op_id` | **Yes!** Skips side effect | Still `1` ✓ | `("language", "replayed_cached")` |

```python
def apply_update(state: dict, update: dict) -> dict:
    merged = dict(state)
    for k, v in update.items():
        merged[k] = [*merged.get("trace", []), *v] if k == "trace" else v
    return merged


receipt_store, exec_count = {}, 0


def idempotent_lookup(op_id: str, topic: str) -> tuple[str, str]:
    global exec_count
    if op_id in receipt_store:
        return receipt_store[op_id], "replayed_cached"
    exec_count += 1  # Executes AT MOST ONCE per op_id!
    result = {"python": "language"}.get(topic, "missing")
    receipt_store[op_id] = result
    return result, "executed_fresh"


initial = {"query": "python", "seen": None, "trace": []}
op_key = "thread-7:step-1:lookup"
v1, m1 = idempotent_lookup(op_key, initial["query"])  # Crash simulated before checkpoint!
v2, m2 = idempotent_lookup(op_key, initial["query"])  # Safe replay on resume!
final = apply_update(initial, {"seen": v2, "trace": [m1, m2]})

print("exec_count:", exec_count, "| seen:", final["seen"])
print("initial trace:", initial["trace"], "| final trace:", final["trace"])
# Output: exec_count: 1 | seen: language
# Output: initial trace: [] | final trace: ['executed_fresh', 'replayed_cached']
```

- **Scientific Debugging Habit:** Dump the ordered checkpoint sequence for `thread_id` rather than guessing; verify every `route()` path terminates when `left == 0` or `answer is not None`; unit-test `dispatch` in isolation with malformed payloads.

---

### 6. Build-It-Yourself Mini-Project Lab

Build your **Capstone Checkpointed Search Agent** in the split editor!

**Starter Blueprint**

```python
__STARTER_CODE__
```

- **Level 1 · Core Implementation:** Extract a hardened `dispatch(call)` allowlist validator and a `decide(state)` router with a `recursion_limit` ceiling.
- **Level 2 · Edge-Case Armor:** Add a multi-thread `Checkpointer` mapping `thread_id -> list[str]` JSON snapshots and run threads `"t1"` (`left=1`) and `"t2"` (`left=0`) without state bleed.
- **Level 3 · Senior Engineer Upgrade:** Add a pure `trace` reducer, a `RunnableLambda` pipe (`normalize | plan`), and an `op_id` idempotency store preventing duplicate side effects on replay.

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
        id="py-20-langgraph-capstone",
        module=20,
        phase=4,
        day=5,
        title="Capstone — a checkpointed search agent",
        summary="Unite LCEL runnable pipes, hardened allowlisted tool dispatch, cyclic StateGraphs, reducers, thread-scoped checkpoints, and replay-safe idempotency.",
        body_md=body_md,
        builtins=[
            ("RunnableLambda(fn)", "Adapt a Python callable into a composable pipe supporting |, invoke, and batch."),
            ("pipe.invoke(value)", "Run a composed runnable pipeline synchronously on a single input."),
            ("pipe.batch(values)", "Run a composed runnable pipeline across a sequence of inputs in order."),
            ("StateGraph(State)", "Construct a typed cyclic state-transition graph."),
            ("builder.add_node(name, fn)", "Register a state-transition node returning partial state updates."),
            ("builder.add_conditional_edges(src, route)", "Route dynamically from a node to the next destination or END."),
            ("builder.compile(checkpointer=saver)", "Compile a graph topology with per-thread checkpoint persistence."),
            ("app.get_state(config)", "Inspect the latest checkpointed state values and pending next nodes for a thread."),
        ],
        starter=starter,
        drill=(
            "Spend one unit after the tool call.",
            "state = {'left': 1}\nstate['left'] += 1\nprint(state['left'])",
            "0",
        ),
        questions=[
            ("concept", "Which operator composes LCEL runnable stages left-to-right?",
             ["+", "|", "&", "**"], 1,
             "The pipe operator `|` connects stages via Python's `__or__` dunder protocol."),
            ("bug", "What should a tool dispatcher do when an LLM proposes an unknown tool name?",
             ["reject", "import it", "evaluate it", "skip validation"], 0,
             "Allowlisted dispatch must strictly reject any unapproved tool name."),
            ("concept", "Which configuration key selects a saved checkpoint thread?",
             ["left", "answer", "thread_id", "query"], 2,
             "`config['configurable']['thread_id']` isolates checkpoint history per session."),
            ("predict", "What prints?", ["1", "None", "2", "0"], 3,
             "`state.update(left=state['left'] - 1)` replaces `left` with `0`.",
             "s = {'left': 1}\ns.update(left=s['left'] - 1)\nprint(s['left'])"),
            ("concept", "Which storage survives a process restart by design?",
             ["local list", "durable checkpoint store", "in-memory saver", "local variable"], 1,
             "Only durable external storage (such as SQLite/Postgres) outlives process termination."),
        ],
    )
