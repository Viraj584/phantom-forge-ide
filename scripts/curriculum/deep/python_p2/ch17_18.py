"""Python Chapters 17 & 18: Async Concurrency, Descriptors, Slots & Metaclasses."""
from . import build_lesson


def ch17():
    starter = r"""import asyncio


async def main():
    gate = asyncio.Semaphore(2)

    async def size(text):
        async with gate:
            await asyncio.sleep(0)
            return len(text)

    print(await asyncio.gather(size("hi"), size("there")))


asyncio.run(main())
# Output: [2, 5]"""

    body_md = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine a **single master chef** cooking three dishes simultaneously: she puts pasta water on the stove (`await fetch_doc_1()`), and instead of staring blankly at the pot, she **yields control** to her checklist and chops onions (`await fetch_doc_2()`) and preheats the oven (`await fetch_doc_3()`). Whenever a timer dings, she jumps right back to the ready pot!

That single master chef is Python's **`asyncio` event loop** — **cooperative concurrency** on one OS thread. GenAI apps (`ainvoke`, `astream`, `abatch`) spend ~99% of their time waiting on network I/O; overlapping 10 two-second LLM calls turns 20 seconds into ~2 seconds!

Compare Python's three concurrency tools in plain English:
- **`asyncio` (Event Loop)**: 1 thread, thousands of concurrent I/O tasks pausing cooperatively at `await`. One blocking call freezes every task!
- **`ThreadPoolExecutor` (OS Threads)**: Shared memory; ideal for offloading unavoidable blocking I/O (`asyncio.to_thread`). Under the GIL, threads do not parallelize pure-Python CPU loops.
- **`ProcessPoolExecutor` (OS Processes)**: Separate interpreters and GILs for true multi-core CPU parallelism, paying serialization (pickle) overhead.

Key `asyncio` terms unpacked:
- **Coroutine Object**: Calling an `async def` builds a paused coroutine without executing its body — it only runs via `await`, `asyncio.run(...)`, or `create_task(...)`.
- **`asyncio.gather(*coros)`**: Runs coroutines concurrently and returns results in **original argument order**.
- **`asyncio.TaskGroup` (Python 3.11+)**: Structured concurrency — waits for all child tasks at block exit, cancels unfinished siblings on error, and raises `ExceptionGroup` (caught with `except*`).
- **`asyncio.Semaphore(n)`**: Caps simultaneous active tasks at `n`.
- **`aiter` / `anext` / `aclosing`**: Async iterator equivalents powering `astream()` token loops.

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** One chef runs an entire kitchen using a wall of timers (OS selector): every time a dish hits `await`, she sets a timer and immediately starts another dish on the counter! Even if Dish B finishes before Dish A, `gather` plates them back in the exact order printed on the ticket, while a `Semaphore(2)` hands out only 2 stove burners so extra dishes wait quietly in line (`_waiters`) until a burner opens.
>
> - **One Chef + Wall of Timers** → **`Event Loop Ready Queue & OS Selector (epoll/kqueue)`**: At `await`, a coroutine suspends its heap frame, yields a `Future` to the OS selector, and hands control to the next ready task on the same thread.
> - **Plating Back in Order-Ticket Sequence** → **`asyncio.gather Input-Order Preservation`**: Tasks wake in completion order (`1, 2, 3`), yet `gather` places each result into its original argument slot (`[9, 1, 4]`).
> - **Limited Stove Burners + Waiting Line** → **`asyncio.Semaphore(n) & _waiters`**: At most `n` tasks hold permits simultaneously; additional tasks pause in `_waiters` until a holder exits `async with gate:`.

An `asyncio` coroutine uses the same **heap-suspended frame** machinery as a generator. When a task hits `await`, it yields a `Future`, registers its timer/socket with the OS selector (`epoll`/`kqueue`), and lets the next ready task run immediately.

```text
Single Thread — Event Loop Ready Queue + OS Selector:

  Tick 1: Task A hits `await io(30ms)` -> SUSPENDS (registered on selector)
  Tick 2: Task B hits `await io(10ms)` -> SUSPENDS (registered on selector)
  Tick 3: Task C hits `await io(20ms)` -> SUSPENDS (registered on selector)

  Selector wakes in COMPLETION order:
    10ms: Task B finishes -> slot[1]
    20ms: Task C finishes -> slot[2]
    30ms: Task A finishes -> slot[0]

  asyncio.gather(A, B, C) returns: [result_A, result_B, result_C]  <-- INPUT ORDER!
```

With `asyncio.Semaphore(2)` and 4 jobs:
```text
Semaphore(2):
  Job 0, Job 1 acquire permits (2 -> 0) -> RUNNING
  Job 2, Job 3 hit `async with gate:`   -> WAITING in gate._waiters deque
  Job 0 releases permit                 -> wakes Job 2 immediately!
```

| Step | Pattern | Event Loop Timeline | Why |
| --- | --- | --- | --- |
| 1 | `[await fetch(n) for n in (3, 1, 2)]` | Finishes `3`, then `1`, then `2` sequentially. | `await` inside a comprehension serializes calls! |
| 2 | `jobs = [fetch(n) for n in (3, 1, 2)]` | Creates 3 paused coroutine objects. | Calling `async def` does zero work yet. |
| 3 | `await asyncio.gather(*jobs)` | Schedules all 3 concurrently; finishes `1, 2, 3`. | All waits overlap; output keeps input order `[9, 1, 4]`. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Concurrent `asyncio.gather` Preserving Input Order

```python
import asyncio


async def fetch(n, finished):
    await asyncio.sleep(n * 0.005)
    finished.append(n)
    return n * n


async def main():
    finished = []
    jobs = [fetch(n, finished) for n in (3, 1, 2)]
    results = await asyncio.gather(*jobs)
    print("completion order:", finished)
    print("gathered results:", results)


asyncio.run(main())
# Output: completion order: [1, 2, 3]
# Output: gathered results: [9, 1, 4]
```

**Try This Experiment:** Rewrite `jobs` as `[await fetch(n, finished) for n in (3, 1, 2)]` and notice `completion order` flips to `[3, 1, 2]` (sequential!).

#### Walkthrough 2 (Subtle Twist): `TaskGroup`, `Semaphore`, and `except*`

```python
import asyncio


async def run_batch(fail_zero=False):
    gate = asyncio.Semaphore(2)

    async def job(i):
        async with gate:
            await asyncio.sleep(0)
            if fail_zero and i == 0:
                raise ValueError("bad item 0")
            return i + 1

    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(job(i)) for i in range(4)]
    return [t.result() for t in tasks]


async def main():
    print("ok:", await run_batch(False))
    try:
        await run_batch(True)
    except* ValueError as eg:
        print("subgroup:", [str(e) for e in eg.exceptions])


asyncio.run(main())
# Output: ok: [1, 2, 3, 4]
# Output: subgroup: ['bad item 0']
```

**Try This Experiment:** Notice `TaskGroup` automatically cancels unfinished siblings when job 0 raises, preventing leaked background tasks.

#### Walkthrough 3 (Async Streaming): `aiter`, `anext`, `async for`, and `aclosing`
Watch carefully when `"async stream closed"` prints: exhausting `it` inside `[word async for word in it]` immediately executes `tokens()`'s `finally:` block *before* `print("rest:", rest)` runs!

```python
import asyncio
from contextlib import aclosing


async def tokens():
    try:
        for word in ["a", "b", "c"]:
            await asyncio.sleep(0)
            yield word
    finally:
        print("async stream closed")


async def main():
    async with aclosing(tokens()) as source:
        it = aiter(source)
        print("first:", await anext(it))
        rest = [word async for word in it]
        print("rest:", rest)
        print("after end:", await anext(it, "end"))


asyncio.run(main())
# Output: first: a
# Output: async stream closed
# Output: rest: ['b', 'c']
# Output: after end: end
```

**Try This Experiment:** Replace the comprehension with a `for` loop that `break`s after `"b"` — `aclosing` awaits `aclose()` right at block exit so `finally:` still runs deterministically!

#### Walkthrough 4 (Production Bridge): Offloading Blocking Work (`to_thread` & `ThreadPoolExecutor`)

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor


def blocking_sum(n):
    return sum(range(n))


async def main():
    a, b = await asyncio.gather(
        asyncio.to_thread(blocking_sum, 5),
        asyncio.to_thread(blocking_sum, 10),
    )
    print("to_thread:", a, b)


asyncio.run(main())
with ThreadPoolExecutor(max_workers=2) as pool:
    print("threads:", [f.result() for f in [pool.submit(abs, n) for n in (-3, -1)]])
# Output: to_thread: 10 45
# Output: threads: [3, 1]
```

**Try This Experiment:** For heavy pure-Python CPU work, use `ProcessPoolExecutor` with top-level picklable functions and `if __name__ == "__main__":`.

---

### 4. Side-by-Side Comparisons & Famous Traps

| Primitive | Execution Model | Memory Sharing | Ideal Workload | Watch-Out |
| --- | --- | --- | --- | --- |
| `asyncio` tasks | Cooperative (1 thread) | Shared | Thousands of network/LLM I/O waits | Blocking calls freeze entire loop! |
| `asyncio.TaskGroup` | Structured scope | Shared | Fan-out needing automatic cleanup | Cancels siblings on first error |
| `asyncio.Semaphore` | Permit counter | Shared | Cap simultaneous open requests | Caps concurrency, not req/sec |
| `ThreadPoolExecutor` | OS threads | Shared (needs locks) | Blocking sync I/O (`to_thread`) | GIL serializes pure-Python CPU |
| `ProcessPoolExecutor` | Separate OS processes | Isolated (pickled) | Pure-Python CPU number crunching | Startup & pickle serialization cost |

> **Famous Trap + Official Fix**
> **Calling `time.sleep(...)` or Blocking `requests.get(...)` Inside `async def`:** Because the event loop runs on ONE thread, any synchronous blocking call stalls EVERY concurrent coroutine and heartbeat!
> **Official Fix:** Use `await asyncio.sleep(...)` for async delays, native async clients (`httpx.AsyncClient`) for network calls, and `await asyncio.to_thread(fn, *args)` for unavoidable blocking libraries.

**Quick Reference (Fluent Python 2e & Effective Python 3e)**

| Signature | Behavior |
| --- | --- |
| `asyncio.run(main())` | Create an event loop, drive the top-level coroutine, and shut down cleanly. |
| `asyncio.gather(*jobs)` | Run awaitables concurrently and return results in input order. |
| `asyncio.TaskGroup()` | Scoped concurrency block joining children and cancelling siblings on failure. |
| `asyncio.Semaphore(n)` | Limit simultaneous holders entering an `async with` section. |
| `aiter(src)` / `anext(it, default)` | Acquire and advance async iterators (exhaustion raises `StopAsyncIteration`). |
| `contextlib.aclosing(agen)` | Deterministically `await agen.aclose()` on block exit or early `break`. |
| `asyncio.to_thread(fn, *args)` | Run blocking synchronous work on a worker thread without stalling the loop. |
| `ThreadPoolExecutor` / `ProcessPoolExecutor` | Manage OS thread (I/O) or process (CPU) worker pools cleanly. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Start each runner's stopwatch *after* they step onto the track (not while waiting at the gate!), allow at most `max_concurrent` runners on the track at once, and if one trips or times out, record their slip without knocking over other runners—while still obeying a stadium evacuation whistle (`CancelledError`).
>
> - **Simple Rule** → **Engineering Invariant**: Place `asyncio.timeout` *inside* `async with gate:` so active calls stay `<= max_concurrent` without timing out queued work, and catch `Exception` (never `BaseException`) so `CancelledError` propagates cleanly.
> - **What Breaks First** → **Real Failure Mode**: Putting `asyncio.timeout` outside the semaphore times out healthy queued tasks, catching `BaseException` swallows `asyncio.CancelledError` and breaks cancellation, and awaiting sequentially inside a loop destroys concurrency.

**Problem:** Build `fan_out(items, worker, max_concurrent, per_item_timeout)` to run async tool calls with bounded concurrency, per-task deadlines (`asyncio.timeout`), failure isolation, and exact input-order results.

- **Contract:** Inputs: `items`, async `worker`, `max_concurrent >= 1`, `per_item_timeout > 0`. Output: list of `{"item", "ok", "value", "error"}` aligned with `items`. Invariant: active calls `<= max_concurrent`; slow/failing items never hang or abort healthy siblings.
- **Edge-Case Interrogation:** Empty `items` → return `[]`. Place `asyncio.timeout` *inside* `async with gate:` so tasks aren't unfairly timed out while waiting for a permit. Catch `Exception` (never `BaseException`!) so `asyncio.CancelledError` still propagates cleanly.
- **Plain-English Plan + Hand-Trace:** Validate params → build `Semaphore` → launch wrappers in `TaskGroup` → isolate `TimeoutError` and `Exception` per item → return ordered results.

| Step | Item (`delay`) | Permits | Timeout (`0.03s`) | Recorded Result |
| --- | --- | --- | --- | --- |
| 1 | `"fast"` (`0.005s`) | 1/2 acquired | Finishes ✓ | `ok=True, value="FAST"` |
| 2 | `"slow"` (`0.200s`) | 2/2 acquired | Fires at 30ms | `ok=False, error="timeout"` |
| 3 | `"bad"` (raises) | Runs after `"fast"` | Raises `ValueError` | `ok=False, error="bad input"` |

```python
import asyncio


async def fan_out(items, worker, *, max_concurrent=2, per_item_timeout=0.03):
    if max_concurrent < 1 or per_item_timeout <= 0:
        raise ValueError("max_concurrent >= 1 and per_item_timeout > 0 required")
    if not items:
        return []
    gate = asyncio.Semaphore(max_concurrent)

    async def run_one(item):
        async with gate:  # Bound simultaneous active calls.
            try:
                async with asyncio.timeout(per_item_timeout):  # Time active work, not queue wait.
                    return {"item": item, "ok": True, "value": await worker(item), "error": None}
            except TimeoutError:
                return {"item": item, "ok": False, "value": None, "error": "timeout"}
            except Exception as err:  # Lets CancelledError (BaseException) propagate!
                return {"item": item, "ok": False, "value": None, "error": str(err)}

    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(run_one(x)) for x in items]
    return [t.result() for t in tasks]


async def fake_tool(name):
    if name == "slow":
        await asyncio.sleep(0.2)
    elif name == "bad":
        raise ValueError("bad input")
    else:
        await asyncio.sleep(0.005)
    return name.upper()


async def main():
    for row in await fan_out(["fast", "slow", "bad"], fake_tool):
        print(row["item"], "ok=" + str(row["ok"]), row["value"] or row["error"])


asyncio.run(main())
# Output: fast ok=True FAST
# Output: slow ok=False timeout
# Output: bad ok=False bad input
```

- **Scientific Debugging Habit:** Enable `asyncio.run(main(), debug=True)` to automatically warn on unawaited coroutines and blocking callbacks >100ms; audit loops for accidental sequential `await`; ensure every async generator uses `aclosing(...)`.

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Bounded Async Tool Runner & Token Streamer** in your split editor.

**Starter Blueprint**

```python
__STARTER_CODE__
```

- **Level 1 · Core Implementation:** Refactor to `asyncio.TaskGroup()` across 6 words with `Semaphore(2)`, tracking peak active concurrency to prove it never exceeds `2`.
- **Level 2 · Edge-Case Armor:** Add `asyncio.timeout(0.02)` inside the semaphore, make one word sleep `0.1s`, and return `"timeout"` for that word without crashing healthy siblings.
- **Level 3 · Senior Engineer Upgrade:** Build an async generator `stream_ready(...)` yielding results as they finish (`asyncio.as_completed`), stop after 2 results inside `async with aclosing(...)`, and verify cleanup runs immediately.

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
        id="py-17-async-concurrency",
        module=17,
        phase=3,
        day=4,
        title="Cooperative scheduling and worker pools",
        summary="Master the asyncio event loop, gather vs TaskGroup structured concurrency, Semaphore throttling, async generators, and offloading blocking work.",
        body_md=body_md,
        builtins=[
            ("asyncio.run(main())", "Start a fresh event loop, execute the entry coroutine, and tear down cleanly."),
            ("asyncio.gather(*jobs)", "Run multiple awaitables concurrently and return results in input order."),
            ("asyncio.TaskGroup()", "Structured concurrency block that joins children and cancels siblings on error."),
            ("asyncio.Semaphore(n)", "Bound the maximum number of coroutines executing concurrently."),
            ("aiter(source)", "Built-in function returning an asynchronous iterator from an async iterable."),
            ("anext(it, default)", "Built-in returning an awaitable for the next item (or default on exhaustion)."),
            ("asyncio.to_thread(fn, *args)", "Offload a blocking synchronous function to a thread pool without stalling the loop."),
            ("ThreadPoolExecutor(max_workers=n)", "Manage OS worker threads for blocking I/O (or ProcessPoolExecutor for CPU work)."),
        ],
        starter=starter,
        drill=(
            "Await the coroutine before printing.",
            "import asyncio\nasync def value():\n    return 4\nasync def main():\n    print(value())\nasyncio.run(main())",
            "4",
        ),
        questions=[
            ("concept", "Which asyncio primitive limits simultaneous active entries into a critical section?",
             ["Semaphore", "gather", "aiter", "sleep"], 0,
             "`asyncio.Semaphore(n)` hands out at most `n` concurrent permits."),
            ("bug", "Which delay yields control so other asyncio tasks keep running?",
             ["time.sleep", "await asyncio.sleep", "input", "join"], 1,
             "`await asyncio.sleep(...)` suspends only the current task; `time.sleep` freezes the entire event loop."),
            ("predict", "What prints?", ["[1, 2]", "3", "[2, 1]", "None"], 2,
             "`asyncio.gather` preserves argument order, returning `[2, 1]`.",
             "import asyncio\nasync def main():\n    print(await asyncio.gather(asyncio.sleep(0, 2), asyncio.sleep(0, 1)))\nasyncio.run(main())"),
            ("concept", "Which worker pool bypasses the conventional GIL for pure-Python CPU-bound work?",
             ["threads", "tasks", "semaphore", "processes"], 3,
             "`ProcessPoolExecutor` runs separate Python interpreter processes with independent GILs."),
            ("concept", "Which exception signals exhaustion of an asynchronous iterator?",
             ["StopIteration", "StopAsyncIteration", "None", "EOFError"], 1,
             "`async for` and `anext` detect completion via `StopAsyncIteration`."),
        ],
    )


def ch18():
    starter = r"""class Upper:
    def __get__(self, obj, owner=None):
        if obj is None:
            return self
        return obj.name.upper()


class Entry:
    __slots__ = ("name",)
    label = Upper()


entry = Entry()
entry.name = "reader"
print(entry.label)
# Output: READER"""

    body_md = r"""### 1. The Big Picture & Mental Model (From Zero)

Here is Python's greatest behind-the-scenes revelation:
> **`@property`, bound methods, `@classmethod`, `@staticmethod`, AND `__slots__` are ALL built on ONE tiny mechanism called the Descriptor Protocol!**

Picture a building with a **VIP Security Desk** (`object.__getattribute__`). Whenever you access `obj.attr`:
1. **VIP Data Descriptors (`__get__` + `__set__`, living on the class)** have **top authority** — even if someone injects `"attr"` directly into `obj.__dict__`, the data descriptor intercepts first!
2. **The Guest's Own Pocket (`obj.__dict__`)** is checked SECOND.
3. **Non-Data Descriptors (only `__get__`, like regular functions/methods!)** and plain class attributes are checked THIRD — so `obj.__dict__` can shadow them!

Now zoom one level higher: *even a class is an object*, manufactured by **`type`** (Python's built-in **metaclass**). When Python runs a `class` block, it executes the body into a namespace dict, calls `type(name, bases, ns)` (or a custom metaclass), notifies every descriptor via `__set_name__`, and calls the parent's `__init_subclass__`.

Finally, inspecting **CPython bytecode (`dis`)** reveals why `total += n` spans multiple bytecode ops — proving the GIL is NOT a transaction lock and shared updates require a `threading.Lock()`!

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Asking `obj.attr` walks through a strict 3-tier VIP line: security guards who control BOTH entering and leaving (**data descriptors**) always go ahead of what's in the guest's pocket (`obj.__dict__`), while the guest's pocket beats read-only greeters (**non-data descriptors** like methods). Meanwhile, `total += n` takes 3 separate footsteps (`LOAD`, `ADD`, `STORE`), so without a room key (`threading.Lock`), two threads can read `0` at the same time and erase each other's work!
>
> - **3-Tier VIP Doorway** → **`object.__getattribute__ Descriptor Precedence`**: Data descriptors (`__get__` + `__set__`) always beat `obj.__dict__`, whereas `obj.__dict__` beats non-data descriptors (`__get__` only) and plain class attributes.
> - **Factory Line Building a Class** → **`Meta.__new__ → __set_name__ → __init_subclass__`**: Class construction executes the body dict, calls the metaclass (`type`), notifies descriptors of their field names, and runs the parent's `__init_subclass__`.
> - **3 Footsteps Without a Door Lock** → **`Non-Atomic Bytecode (LOAD / BINARY_OP / STORE)`**: Because `total += n` spans multiple bytecode ops, a thread switch mid-update causes lost writes unless serialized by `threading.Lock()`.

#### A. The 5-Step `object.__getattribute__(obj, name)` Lookup Chain

```text
Evaluating:  obj.name   (cls = type(obj))

  1. Search cls.__mro__ for `name`. Is it a DATA DESCRIPTOR (__get__ + __set__/__delete__)?
       ├── YES -> return D.__get__(obj, cls)      [BEATS obj.__dict__!]
       └── NO  -> Step 2
  2. Is `name` inside obj.__dict__?
       ├── YES -> return obj.__dict__[name]       [BEATS non-data descriptors!]
       └── NO  -> Step 3
  3. Found a NON-DATA DESCRIPTOR (only __get__, e.g. a function)?
       ├── YES -> return D.__get__(obj, cls)      [Creates a bound method!]
       └── NO  -> return plain class attr if found, else call __getattr__ or raise AttributeError
```

#### B. Class Construction & Non-Atomic Bytecode

```text
class Reader(metaclass=Meta):
  body -> ns dict -> Meta.__new__(Meta, name, bases, ns) -> type.__new__
                  -> desc.__set_name__(Reader, attr) -> Base.__init_subclass__(Reader)

Why `total += n` loses updates across threads without Lock():
  T1: LOAD_GLOBAL total (0) -> BINARY_OP +3 (3) -> [thread switch!]
  T2: LOAD_GLOBAL total (0) -> BINARY_OP +4 (4) -> STORE_GLOBAL total (4)
  T1: [resumes]                                 -> STORE_GLOBAL total (3!)  <-- LOST +4!
```

| Step | Line | Memory / State | Why |
| --- | --- | --- | --- |
| 1 | `class Account: balance = Positive()` | Calls `Positive.__set_name__(Account, "balance")` → `storage="_balance"`. | Learns field name automatically. |
| 2 | `a = Account(); a.balance = 5` | `Positive.__set__` validates `5 > 0`, sets `a._balance = 5`. | Data descriptor guards writes. |
| 3 | `vars(a)["balance"] = 99` | Poisons `a.__dict__["balance"] = 99`. | Bypassed `__set__` directly. |
| 4 | `a.balance` | Step 1 finds data descriptor `Positive` → returns `5`! | Data descriptor ALWAYS beats `__dict__`. |
| 5 | `Account.balance` | Calls `__get__(None, Account)` → returns `Positive` itself. | Class access supports introspection. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Reusable Validated Data Descriptor (`__set_name__`)
Always store per-instance values on `obj` (NEVER on descriptor `self`, which is shared by every instance!).

```python
class Positive:
    def __set_name__(self, owner, name):
        self.storage = "_" + name

    def __get__(self, obj, owner=None):
        if obj is None:
            return self
        return getattr(obj, self.storage)

    def __set__(self, obj, value):
        if type(value) not in (int, float) or value <= 0:
            raise ValueError("positive only")
        setattr(obj, self.storage, value)


class Account:
    balance = Positive()


a = Account()
a.balance = 5
vars(a)["balance"] = 99  # Attempt to shadow via __dict__!
print("a.balance:", a.balance, "| storage:", Account.balance.storage)
# Output: a.balance: 5 | storage: _balance
```

**Try This Experiment:** Assign `a.balance = 0` inside `try / except ValueError` and confirm `a.balance` remains `5`.

#### Walkthrough 2 (Subtle Twist): `__slots__` Descriptors & `__init_subclass__` Registry
Prefer `__init_subclass__` over a metaclass whenever you only need subclass validation or registration! Notice `__slots__ = ()` on the base prevents an inherited `__dict__`.

```python
registry = {}


class Plugin:
    __slots__ = ()

    def __init_subclass__(cls, *, key, **kwargs):
        super().__init_subclass__(**kwargs)
        if key in registry:
            raise ValueError(f"duplicate key: {key}")
        registry[key] = cls


class Echo(Plugin, key="echo"):
    __slots__ = ("text",)


item = registry["echo"]()
item.text = "ok"
print(item.text, "| has __dict__?", hasattr(item, "__dict__"), "| slot:", type(Echo.text).__name__)
# Output: ok | has __dict__? False | slot: member_descriptor
```

**Try This Experiment:** Remove `__slots__ = ()` from `Plugin` and watch `hasattr(item, "__dict__")` flip to `True`!

#### Walkthrough 3 (Class Creation): 3-Arg `type(...)` & Custom Metaclass

```python
def label(self):
    return self.name.upper()


Dynamic = type("Dynamic", (), {"name": "demo", "label": label})
print(Dynamic().label())


class Meta(type):
    def __new__(mcls, name, bases, ns):
        ns["tag"] = name.lower()
        return super().__new__(mcls, name, bases, ns)


class Reader(metaclass=Meta):
    pass


print(type(Reader).__name__, Reader.tag)
# Output: DEMO
# Output: Meta reader
```

**Try This Experiment:** Subclass `class FastReader(Reader): pass` and verify `FastReader.tag == "fastreader"` automatically inherits `Meta`.

#### Walkthrough 4 (Bytecode & Thread Safety): `dis` + `threading.Lock`

```python
from concurrent.futures import ThreadPoolExecutor
import dis
from threading import Lock

lock = Lock()
total = 0


def add(n):
    global total
    with lock:
        total += n


ops = [ins.opname for ins in dis.get_instructions(add)]
print("has bytecode?", bool(ops), "| has BINARY_OP?", "BINARY_OP" in ops)
with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(add, range(100)))
print("locked total:", total)
# Output: has bytecode? True | has BINARY_OP? True
# Output: locked total: 4950
```

**Try This Experiment:** Print `ops` to inspect the exact bytecode instructions CPython compiled for `add`.

---

### 4. Side-by-Side Comparisons & Famous Traps

| Mechanism | Defines | Precedence vs `obj.__dict__` | Primary Use Case |
| --- | --- | --- | --- |
| Data descriptor | `__get__` + `__set__` | **Beats** `obj.__dict__` | `@property`, validated fields, `__slots__` |
| Non-data descriptor | Only `__get__` | **Beaten by** `obj.__dict__` | Methods, `@cached_property` |
| `__init_subclass__` | Hook on base class | Post-creation hook | Plugin registries, subclass checks (95% of cases) |
| Custom `metaclass` | Subclass of `type` | Controls `__prepare__`/`__new__` | Framework DSLs (`Enum`, ORMs, Pydantic) |
| `threading.Lock()` | Mutual exclusion | Serializes critical sections | Compound shared-state invariants |

> **Famous Trap + Official Fix**
> **Read-Only Non-Data Descriptor Shadowed by `obj.__dict__`:** A descriptor defining *only* `__get__` can be bypassed completely by `obj.attr = "hacked"`, which writes to `obj.__dict__` and beats non-data descriptors!
> **Official Fix:** Define `__set__(self, obj, val)` (even if it simply raises `AttributeError("read-only")`) so it becomes a **data descriptor** with top precedence!

**Quick Reference (Fluent Python 2e & Effective Python 3e)**

| Signature | Behavior |
| --- | --- |
| `__get__(self, obj, owner)` | Control descriptor reads (`obj is None` on class access). |
| `__set__(self, obj, value)` | Intercept writes and make the descriptor a top-priority data descriptor. |
| `__set_name__(self, owner, name)` | Learn the declared class attribute name automatically. |
| `__slots__` | Replace per-instance `__dict__` with fixed `member_descriptor` storage. |
| `__init_subclass__(cls, **kw)` | Customize/register subclasses cleanly without a metaclass. |
| `type(name, bases, ns)` | Dynamically manufacture a class object at runtime. |
| `dis.get_instructions(fn)` | Inspect compiled CPython bytecode instructions. |
| `threading.Lock()` | Protect multi-step shared invariants across threads. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Never write a customer's account balance on the shared bank teller's forehead (descriptor `self`)—write it inside *that specific customer's* vault (`obj._retries`)! Check that every deposit is a true integer inside `[low, high]` (never `True`), and lock the master ledger before registering a new branch name.
>
> - **Simple Rule** → **Engineering Invariant**: Store validated values per instance on `obj` via `self.priv` (never on descriptor `self`), reject `bool` via `type(value) is not int`, and register unique `schema_id`s inside `with _LOCK:`.
> - **What Breaks First** → **Real Failure Mode**: Storing state on descriptor `self` leaks values across every instance, omitting `__set__` allows `vars(a)["retries"] = 999` to shadow validation, and skipping `_LOCK` risks duplicate-registration races.

**Problem:** Build a **Thread-Safe, Descriptor-Validated Schema Registry** (`BoundedInt` + `SchemaBase`) guaranteeing per-instance isolation, rejecting `bool` as `int`, and refusing duplicate `schema_id` registrations.

- **Contract:** `BoundedInt(low, high)` enforces strict `int` in `[low, high]`; `SchemaBase` registers unique `schema_id` under `_LOCK`. Invariant: two instances never share values; invalid writes preserve old values; `__dict__` poisoning cannot bypass validation.
- **Edge-Case Interrogation:** Storing value on descriptor `self` → catastrophic cross-instance leak! Always store on `obj` via `self.private_name`. Passing `True` → `type(value) is not int` blocks `bool`. Reading before setting → clear `AttributeError`.
- **Plain-English Plan + Hand-Trace:** `BoundedInt` validates bounds, binds names in `__set_name__`, guards reads/writes on `obj`; `SchemaBase.__init_subclass__` locks `_LOCK` and registers `cls`.

| Step | Action | Storage / Registry | Invariant |
| --- | --- | --- | --- |
| 1 | `class JobCfg(SchemaBase, schema_id="job"): retries = BoundedInt(1, 5)` | `REGISTRY["job"] = JobCfg`, `private="_retries"` | Registered under lock ✓ |
| 2 | `a, b = JobCfg(3), JobCfg(1)` | `a._retries=3`, `b._retries=1` | Isolated per instance ✓ |
| 3 | `a.retries = True` | Raises `ValueError`; `a._retries` still `3` | Bool rejected, old value kept ✓ |

```python
from threading import Lock

SCHEMA_REGISTRY, _LOCK = {}, Lock()


class BoundedInt:
    def __init__(self, low: int, high: int):
        if low > high:
            raise ValueError("low must be <= high")
        self.low, self.high = low, high

    def __set_name__(self, owner, name):
        self.pub, self.priv = name, f"_{name}"  # Per-instance storage name!

    def __get__(self, obj, owner=None):
        if obj is None:
            return self
        if not hasattr(obj, self.priv):
            raise AttributeError(f"{self.pub!r} unset")
        return getattr(obj, self.priv)

    def __set__(self, obj, value):
        if type(value) is not int or not (self.low <= value <= self.high):
            raise ValueError(f"{self.pub} must be int in [{self.low}, {self.high}]")
        setattr(obj, self.priv, value)


class SchemaBase:
    def __init_subclass__(cls, *, schema_id: str, **kwargs):
        super().__init_subclass__(**kwargs)
        with _LOCK:
            if schema_id in SCHEMA_REGISTRY:
                raise ValueError(f"duplicate schema_id: {schema_id!r}")
            SCHEMA_REGISTRY[schema_id] = cls


class JobConfig(SchemaBase, schema_id="job"):
    retries = BoundedInt(1, 5)

    def __init__(self, retries: int):
        self.retries = retries


a, b = JobConfig(3), JobConfig(1)
vars(a)["retries"] = 999
print("values:", a.retries, b.retries, "| registered:", "job" in SCHEMA_REGISTRY)
try:
    a.retries = True
except ValueError as err:
    print("rejected:", err, "| still:", a.retries)
# Output: values: 3 1 | registered: True
# Output: rejected: retries must be int in [1, 5] | still: 3
```

- **Scientific Debugging Habit:** Check `[c.__dict__.get(name) for c in type(obj).__mro__]` and `hasattr(desc, "__set__")` to verify descriptor precedence; print `type(Cls)` to confirm its metaclass.

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Descriptor-Driven Slotted Record Engine** in your split editor.

**Starter Blueprint**

```python
__STARTER_CODE__
```

- **Level 1 · Core Implementation:** Turn `Upper` into a read-only **data descriptor** by adding `__set__` raising `AttributeError("read-only")` so assignment cannot shadow it.
- **Level 2 · Edge-Case Armor:** Add a `NonEmptyStr` data descriptor using `__set_name__` backed by `__slots__ = ("_name",)` rejecting blank strings (`"   "`).
- **Level 3 · Senior Engineer Upgrade:** Add `RecordBase` (`__slots__ = ()`) with `__init_subclass__(cls, *, kind)` storing subclasses in a `Lock`-protected registry.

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
        id="py-18-descriptors-metaclasses",
        module=18,
        phase=4,
        day=4,
        title="Inside attribute access and class creation",
        summary="Master the 5-step descriptor lookup protocol, __set_name__, __slots__, __init_subclass__, dynamic type() metaclasses, bytecode dis, and Lock safety.",
        body_md=body_md,
        builtins=[
            ("__get__(self, obj, owner)", "Intercept attribute reads; return self when obj is None for class access."),
            ("__set__(self, obj, value)", "Intercept attribute writes and elevate a descriptor to top-priority data descriptor."),
            ("__set_name__(self, owner, name)", "Receive the declared attribute name automatically when the owner class is built."),
            ("__slots__", "Reserve compact fixed C-level member descriptors instead of per-instance __dict__."),
            ("__init_subclass__(cls, **kwargs)", "Customize and register newly defined subclasses without writing a metaclass."),
            ("type(name, bases, namespace)", "Dynamically construct a new class object at runtime."),
            ("dis.get_instructions(fn)", "Inspect CPython bytecode instructions compiled for a function."),
            ("threading.Lock()", "Provide mutual exclusion for multi-step shared invariants across threads."),
        ],
        starter=starter,
        drill=(
            "Declare the slot that the assignment needs.",
            "class Row:\n    __slots__ = ()\nr = Row()\nr.x = 2\nprint(r.x)",
            "2",
        ),
        questions=[
            ("predict", "What prints?", ["A", "type", "object", "None"], 1,
             "`type('A', (), {})` constructs a class whose own type (metaclass) is `type`.",
             "A = type('A', (), {})\nprint(type(A).__name__)"),
            ("concept", "Which descriptor hook automatically learns the field name declared on the owner class?",
             ["__get__", "__init__", "__set_name__", "__call__"], 2,
             "During class construction, Python calls `descriptor.__set_name__(owner, name)`."),
            ("bug", "What reliably protects a multi-step read-modify-write invariant across threads?",
             ["shared lock", "slots", "dis", "repr"], 0,
             "All cooperating threads must acquire the same `threading.Lock` around the invariant."),
            ("concept", "Which standard library module inspects CPython bytecode instructions?",
             ["inspect only", "enum", "sysconfig", "dis"], 3,
             "`dis` disassembles Python code objects into readable bytecode instructions."),
            ("predict", "What prints?", ["True", "False", "None", "0"], 1,
             "Defining `__slots__ = ()` eliminates the per-instance `__dict__`.",
             "class A:\n    __slots__ = ()\nprint(hasattr(A(), '__dict__'))"),
        ],
    )
