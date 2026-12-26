"""Python Chapters 13 & 14: Exceptions, Files/Formats, and Stdlib Event Processing."""
from . import build_lesson


def ch13():
    starter = r"""import json

for line in ['{"count": 2}', 'bad', '{}']:
    try:
        row = json.loads(line)
        count = row["count"]
    except json.JSONDecodeError:
        print("bad JSON")
    except KeyError:
        print("missing count")
    else:
        print(count)
# Output: 2
# Output: bad JSON
# Output: missing count"""

    body_md = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine running an air-traffic control tower. Every incoming packet (a file, an environment variable, an LLM's JSON reply) might arrive clean, half-written, or garbled. Ignoring errors silently corrupts state; catching *everything* with bare `except:` accidentally traps Ctrl+C (`KeyboardInterrupt`) and hides real bugs!

Python's **exception model** is an emergency fire-escape chute: when an operation fails, execution unwinds up the call stack to the first handler matching that *exact* error class while guaranteeing every `finally` and `with` cleanup runs on the way out.

When data leaves RAM for disk, picture **files and formats** as shipping containers:
- **`pathlib.Path`**: The shipping address — building a `Path` touches **no disk** until you open/read/write it.
- **Explicit `encoding="utf-8"`**: Converts Unicode text (`str`, e.g. `"café"`) to raw disk bytes consistently across Linux, macOS, and Windows.
- **`with open(...) as f:`**: An automatic hotel keycard guaranteeing the OS file descriptor closes on both normal exit and exceptions.
- **JSON & CSV**: JSON preserves nested structures (`dict`, `list`, `int`, `None`); CSV preserves tabular rows where quoted fields safely contain commas and embedded newlines.

Let's unpack key terms in plain English:
- **Exception Chaining (`raise ConfigError(...) from e`)**: Translates a low-level crash into a stable domain error while attaching the root cause on `__cause__`.
- **Exclusive Create (`mode="x"`)**: Creates a brand-new file and raises `FileExistsError` if it already exists — preventing accidental overwrites.
- **`io.StringIO`**: An in-memory text stream ideal for testing CSV/JSON pipelines cleanly without writing temporary files.

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Picture a science lab with four rooms: you run one risky test (`try`), have an emergency mop crew (`except`), a victory shelf (`else`) for follow-up steps you do *not* want the mop crew hiding, and a mandatory hand-washing sink (`finally`) that ALWAYS runs—even if you already grabbed your coat to leave (`return`)! Meanwhile, building fire alarms (`BaseException`) sit above normal spills (`Exception`) so you never accidentally muffle Ctrl+C.
>
> - **Victory Shelf Outside the Mop Zone** → **`try / else Separation`**: Code inside `else:` runs only when `try:` completes normally, and exceptions raised in `else:` bypass the preceding `except:` clauses cleanly.
> - **Mandatory Sink Before Exiting** → **`finally: Intercepting Parked Returns`**: `finally:` always executes—even pausing a pending `return` value in mid-air until cleanup finishes—so resources close deterministically.
> - **Building Alarm vs Lab Spill** → **`BaseException vs Exception Hierarchy`**: Custom domain errors inherit from `Exception`, keeping `KeyboardInterrupt`, `SystemExit`, and `GeneratorExit` untouched by normal error handlers.

#### A. The 4-Branch `try / except / else / finally` Machine
Why does `else:` exist? **Exceptions raised inside `else:` bypass the preceding `except:` clauses**, keeping your `try:` block laser-focused! Also note: `return`/`break`/`continue` inside `try:` skips `else:`, while `finally:` **always** runs before a pending return completes or an unhandled exception propagates.

```text
                    ┌──────────────────┐
                    │   Enter  try:    │
                    └────────┬─────────┘
         ┌───────────────────┼───────────────────┐
         ▼                   ▼                   ▼
  [Fall-through]     [Matched except:]    [Unhandled error OR
         │                   │             return/break in try]
         ▼                   ▼                   │
  ┌─────────────┐     ┌─────────────┐            │
  │ Run  else:  │     │ Run except: │            │
  └──────┬──────┘     └──────┬──────┘            │
         └─────────┬─────────┴───────────────────┘
                   ▼
        ┌─────────────────────┐
        │  ALWAYS run finally │  <── runs BEFORE parked return leaves frame!
        └──────────┬──────────┘
                   ▼
     [Deliver return value OR propagate exception]
```

#### B. Hierarchy: Why Custom Errors Inherit from `Exception`, Never `BaseException`
```text
BaseException
 ├── SystemExit / KeyboardInterrupt / GeneratorExit  <── DO NOT catch casually!
 └── Exception                                       <── Inherit custom errors here
      ├── ValueError / KeyError / OSError (FileNotFoundError, FileExistsError)
      └── ConfigError (your domain boundary error)
```

| Step | Line | Memory / State | Why |
| --- | --- | --- | --- |
| 1 | `parse("4")`: `value = int("4")` | `value = 4` (succeeds). | `try` finishes normally → enters `else:`. |
| 2 | `else: return value * 2` | Computes `8`, parks pending return `8`. | `finally:` intercepts frame exit first! |
| 3 | `finally: print("finished")` | Prints `"finished"`, then delivers `8`. | Caller prints `"8"` *after* `"finished"`. |
| 4 | `parse("?")`: `int("?")` | Raises `ValueError` → jumps to `except:`. | `else:` is skipped completely. |
| 5 | `except:` → `finally:` | Prints `"invalid"`, parks `None`, prints `"finished"`, returns `None`. | Cleanup runs identically on error exit. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Tracing All Four Exits

```python
def parse(text):
    try:
        value = int(text)
    except ValueError:
        print("invalid")
        return None
    else:
        return value * 2
    finally:
        print("finished")


print(parse("4"))
print(parse("?"))
# Output: finished
# Output: 8
# Output: invalid
# Output: finished
# Output: None
```

**Try This Experiment:** Call `parse(None)` inside `try / except TypeError` and observe that `"finished"` still prints before `TypeError` escapes!

#### Walkthrough 2 (Subtle Twist): Translating Errors at a Boundary with `raise ... from e`
Inject `env` as an optional parameter so tests never mutate global `os.environ`.

```python
import os


class ConfigError(Exception):
    pass


def read_limit(env=None):
    source = os.environ if env is None else env
    raw = source.get("LIMIT", "8")
    try:
        limit = int(raw)
    except ValueError as err:
        raise ConfigError(f"invalid LIMIT: {raw!r}") from err
    if limit < 1:
        raise ConfigError(f"nonpositive LIMIT: {limit}")
    return limit


print("default:", read_limit({}))
try:
    read_limit({"LIMIT": "many"})
except ConfigError as error:
    print("cause:", type(error.__cause__).__name__)
# Output: default: 8
# Output: cause: ValueError
```

**Try This Experiment:** Pass `{"LIMIT": "0"}` and check `error.__cause__` — since no underlying exception triggered the range check, `__cause__` is `None`.

#### Walkthrough 3 (Production): `Path`, Exclusive `"x"`, UTF-8 JSON & `TemporaryDirectory`

```python
import json
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as folder:
    path = Path(folder) / "job.json"
    with open(path, "x", encoding="utf-8") as out:
        json.dump({"labels": ["café"]}, out, ensure_ascii=False)
    with path.open("r", encoding="utf-8") as source:
        record = json.load(source)
    print(source.closed, record["labels"][0])
    print(json.loads(path.read_text(encoding="utf-8")) == record)
print("exists after cleanup?", path.exists())
# Output: True café
# Output: True
# Output: exists after cleanup? False
```

**Try This Experiment:** Open `path` a second time with `"x"` before exiting the `TemporaryDirectory` block and catch `FileExistsError`.

#### Walkthrough 4 (Tabular Data): CSV Quoting, Commas & Embedded Newlines (`newline=""`)

```python
import csv
from io import StringIO

with StringIO(newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=["id", "label"])
    writer.writeheader()
    writer.writerow({"id": 7, "label": "one,two"})
    writer.writerow({"id": 8, "label": "line1\nline2"})
    stream.seek(0)
    rows = list(csv.DictReader(stream))
    for row in rows:
        print(int(row["id"]) + 1, repr(row["label"]))
# Output: 8 'one,two'
# Output: 9 'line1\nline2'
```

**Try This Experiment:** Compare `len(rows)` (`2`) against `len(stream.getvalue().splitlines())` (`4`) — proving why `line.split(",")` destroys quoted multi-line CSVs!

---

### 4. Side-by-Side Comparisons & Famous Traps

| File Mode / Format | If Target Exists | If Missing | Best Use Case |
| --- | --- | --- | --- |
| `"r"` (UTF-8) | Reads from byte 0 | `FileNotFoundError` | Safe read-only loading |
| `"w"` (UTF-8) | **Truncates to 0 bytes!** | Creates new file | Writing a fresh sibling `.tmp` file |
| `"x"` (UTF-8) | Raises `FileExistsError` | Creates new file | Never overwrite existing artifacts |
| `"a"` (UTF-8) | Appends at EOF | Creates new file | Append-only logs |
| `json` vs `csv` | Nested objects/types | Flat quoted tables (`newline=""`) | Configs/checkpoints vs datasets |

> **Famous Trap + Official Fix**
> **Returning Inside `finally:` Swallows Active Exceptions:** Putting `return "ok"` inside `finally:` silently **discards** any exception raised in `try:` and **overwrites** any pending return value!
> **Official Fix:** Keep `finally:` strictly for releasing resources; place return statements in `else:` or after the `try` block.

**Quick Reference (Fluent Python 2e & Effective Python 3e)**

| Signature | Behavior |
| --- | --- |
| `open(path, mode, encoding="utf-8")` | Acquire a stream with explicit text encoding (or binary `"rb"`/`"wb"`). |
| `pathlib.Path(text)` | Compose filesystem paths with `/` without touching disk. |
| `Path.read_text(encoding="utf-8")` | Read and deterministically close a UTF-8 file in one call. |
| `json.dump(obj, fp)` | Serialize Python values to a JSON text stream. |
| `json.loads(text)` | Parse a JSON string (`null` → `None`). |
| `csv.DictReader(stream)` | Parse RFC-4180 CSV rows into header-keyed dicts. |
| `csv.DictWriter(stream, fieldnames)` | Emit properly quoted CSV rows (open file with `newline=""`). |
| `os.environ.get(key, default)` | Read optional process configuration strings safely. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Never erase the only copy of your homework while rewriting it—check your answers first, write the new version on a fresh scratch sheet right next to it (`.tmp`), and swap it into place in one instant move (`replace`) only once it's finished!
>
> - **Simple Rule** → **Engineering Invariant**: Validate the full config schema before any disk I/O, write to a sibling `.tmp` file and swap atomically via `tmp.replace(path)`, and chain load failures with `raise ConfigError(...) from err`.
> - **What Breaks First** → **Real Failure Mode**: Opening the live file with `"w"` truncates it to 0 bytes so a mid-write crash leaves corrupt JSON on disk, and skipping `type(v) is int` lets booleans slip past validation.

**Problem:** Build an **atomic JSON config writer and strict reader** (`save_config` / `load_config`) so a mid-write crash NEVER leaves a half-written or 0-byte config file on disk.

- **Contract:** `save_config(path, data)` requires `dict[str, int]` with positive ints; `load_config(path)` returns validated `dict` or raises `ConfigError` with `__cause__`. Invariant: `path` always contains either the complete previous valid file or the complete new valid file.
- **Edge-Case Interrogation:** Validation fails → reject BEFORE opening any file! Disk write fails partway → write to a sibling `.tmp` file in the same directory, delete `.tmp` on error, and call atomic `tmp.replace(path)` ONLY on success. Top-level JSON is `[1, 2]` → reject non-`dict`.
- **Plain-English Plan + Hand-Trace:** Validate schema → write sibling `.tmp` → `tmp.replace(path)` → on load, catch `(OSError, JSONDecodeError)` and chain `from err`.

| Step | Action | Disk State | Invariant |
| --- | --- | --- | --- |
| 1 | `save_config(p, {"max_tokens": 256})` | Writes `settings.json.tmp` → atomic replace | Complete valid JSON ✓ |
| 2 | `save_config(p, {"bad": -5})` | Rejected before disk I/O | Previous file untouched ✓ |
| 3 | `load_config(p)` | Returns `{"max_tokens": 256}` | Exact round-trip ✓ |

```python
import json
from pathlib import Path
from tempfile import TemporaryDirectory


class ConfigError(Exception):
    pass


def save_config(path: Path, data: dict) -> None:
    if not isinstance(data, dict) or not all(
        isinstance(k, str) and type(v) is int and v > 0 for k, v in data.items()
    ):
        raise ConfigError("config must map string keys to positive ints")
    tmp = path.with_suffix(path.suffix + ".tmp")
    try:
        with tmp.open("w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
        tmp.replace(path)  # Atomic rename on the same filesystem!
    except OSError as err:
        tmp.unlink(missing_ok=True)
        raise ConfigError(f"failed to save {path.name}") from err


def load_config(path: Path) -> dict:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        raise ConfigError(f"cannot load {path.name}") from err
    if not isinstance(raw, dict):
        raise ConfigError("top-level JSON must be an object")
    return raw


with TemporaryDirectory() as td:
    cfg = Path(td) / "settings.json"
    save_config(cfg, {"max_tokens": 256})
    try:
        save_config(cfg, {"bad": -5})
    except ConfigError as err:
        print("rejected:", err)
    print("preserved:", load_config(cfg))
# Output: rejected: config must map string keys to positive ints
# Output: preserved: {'max_tokens': 256}
```

- **Scientific Debugging Habit:** Print `repr(raw_bytes[:80])` to reveal hidden BOMs or `\r\n`; inspect `err.__cause__` and `err.__context__`; reproduce in `TemporaryDirectory` or `StringIO` before touching real data.

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Resilient NDJSON-to-CSV Ingestion Pipeline** in your split editor.

**Starter Blueprint**

```python
__STARTER_CODE__
```

- **Level 1 · Core Implementation:** Wrap the starter loop into `ingest(lines)` returning `{"valid": ..., "bad_json": ..., "missing_key": ...}` without crashing on corrupt lines.
- **Level 2 · Edge-Case Armor:** Reject non-`dict` JSON lines (e.g. `"[1, 2]"`) and reject booleans or non-positive values for `count` (`type(count) is int and count > 0`).
- **Level 3 · Senior Engineer Upgrade:** Export valid rows to a CSV inside `TemporaryDirectory` using `csv.DictWriter(..., newline="")`, reload with `csv.DictReader`, and verify quoted commas round-trip identically.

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
        id="py-13-exceptions-files",
        module=13,
        phase=2,
        day=3,
        title="Exceptions, paths and durable data formats",
        summary="Master try/except/else/finally execution semantics, explicit exception chaining, pathlib UTF-8 I/O, atomic writes, and JSON/CSV round-trips.",
        body_md=body_md,
        builtins=[
            ("open(path, mode, encoding='utf-8')", "Acquire a file stream with explicit text encoding or binary mode."),
            ("Path(text)", "Represent and compose filesystem paths without performing disk I/O."),
            ("Path.read_text(encoding='utf-8')", "Read and deterministically close a UTF-8 text file in one call."),
            ("json.dump(obj, fp)", "Serialize a Python object graph to a JSON text stream."),
            ("json.loads(text)", "Decode a JSON string into Python values (JSON null becomes None)."),
            ("csv.DictReader(stream)", "Parse RFC-4180 CSV records into header-keyed dictionaries."),
            ("csv.DictWriter(stream, fieldnames)", "Serialize dictionaries into properly quoted CSV rows (use newline='')."),
            ("os.environ.get(key, default)", "Safely read optional process configuration strings with a default."),
        ],
        starter=starter,
        drill=(
            "Catch the conversion error by its specific class.",
            "try:\n    int('two')\nexcept KeyError:\n    print('invalid')",
            "invalid",
        ),
        questions=[
            ("concept", "Which open() mode requires the file to be brand new and raises FileExistsError otherwise?",
             ["a", "x", "w", "r"], 1,
             "Mode `'x'` performs exclusive creation, rejecting any path that already exists."),
            ("predict", "What prints?", ["A", "B", "AB", "BA"], 2,
             "`else` runs after normal completion of `try`, and `finally` runs after `else`.",
             "try:\n    pass\nexcept ValueError:\n    pass\nelse:\n    print('A', end='')\nfinally:\n    print('B')"),
            ("bug", "Which tool correctly preserves a comma inside a quoted CSV field?",
             ["split", "strip", "partition", "csv.reader"], 3,
             "The `csv` parser handles RFC-4180 quoting rules across embedded commas and newlines."),
            ("concept", "Where does explicit chaining (`raise DomainError() from e`) attach the original exception?",
             ["__cause__", "__name__", "args[0] always", "message"], 0,
             "`raise ... from e` binds the direct root cause on `error.__cause__`."),
            ("predict", "What prints?", ["None", "null", "False", "0"], 0,
             "JSON `null` decodes to Python's `None` singleton.",
             "import json\nprint(json.loads('null'))"),
        ],
    )


def ch14():
    starter = r"""from collections import Counter, deque
import re

levels = Counter()
last = deque(maxlen=2)
for line in ["OK:1", "bad", "OK:3", "NO:2"]:
    match = re.fullmatch(r"([A-Z]+):([0-9]+)", line)
    if match:
        levels[match[1]] += 1
        last.append(int(match[2]))
print(levels["OK"], list(last))
# Output: 2 [3, 2]"""

    body_md = r"""### 1. The Big Picture & Mental Model (From Zero)

Python ships **"batteries included."** Before adding external dependencies, senior engineers reach for the Standard Library (`collections`, `re`, `datetime`, `zoneinfo`, `logging`, `inspect`, `subprocess`) — C-optimized, rock-solid modules that power real event processors and AI gateways.

Picture four specialized stations inside a real-time **event processing warehouse**:
1. **Purpose-Built Storage (`collections`)**:
   - `Counter`: A **tally board** — reading an unseen key returns `0` *without* mutating the board!
   - `deque(maxlen=N)`: A **sliding conveyor belt** — pushing on the right automatically drops the oldest item off the left in $O(1)$ time (unlike `list.pop(0)`, which shifts all elements in $O(n)$!).
   - `defaultdict(factory)`: An **auto-labeled shelf** — indexing a missing key (`recent["a"]`) builds and stores a fresh container via `factory()`.
2. **Strict Grammar (`re`)**: `fullmatch` verifies the *entire* string obeys your grammar, whereas `search` finds a match buried inside junk.
3. **Universal Time (`datetime` + `zoneinfo`)**: Local wall clocks repeat or skip hours during Daylight Saving Time! Store and subtract instants in **UTC**, converting to local `ZoneInfo` only for display.
4. **Observable Boundaries (`logging`, `inspect`, `subprocess`)**: Named module loggers, call-shape validation via `inspect.signature().bind()`, and shell-free child processes (`shell=False, check=True, timeout=5`).

---

### 2. Under the Hood: How Python Actually Executes This

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A `Counter` is a scoreboard that politely answers "0" for an unlisted player without scribbling them onto the board, whereas a `defaultdict` builds a brand-new locker the instant you peek with `[]`! A bounded `deque` is a 2-slot marble slide that pops the oldest marble off the back whenever a new one enters, and during Daylight Saving fall-back (when 1:30 AM happens twice!), converting to one universal UTC clock is the only honest way to subtract minutes.
>
> - **Polite Scoreboard vs Auto-Locker vs 2-Slot Slide** → **`Counter` vs `defaultdict` vs Bounded `deque(maxlen)`**: `Counter[k]` returns `0` without inserting, `defaultdict[k]` mutates by inserting `factory()` on missing `[]` reads, and `deque(maxlen)` evicts oldest entries in $O(1)$ C blocks.
> - **Two 1:30 AMs on One Wall Clock** → **`ZoneInfo, PEP 495 fold & astimezone(timezone.utc)`**: Ambiguous DST wall times (`fold=0` vs `fold=1`) must be converted to UTC before subtracting durations.
> - **Wall-to-Wall Inspector vs Substring Finder** → **`re.fullmatch` vs `re.match` / `re.search`**: `fullmatch` verifies the entire string start-to-end, whereas `match` silently ignores trailing junk like `"INFO:42!"`.

#### A. `Counter` vs `defaultdict` vs Bounded `deque` in Memory
`deque` uses a C doubly-linked list of 64-pointer blocks, giving $O(1)$ append/pop at both ends. Crucially, `Counter.__missing__` returns `0` **without inserting**, whereas `defaultdict.__missing__` **inserts** `factory()` on indexed reads (`[]`) — which is why `.get()` stays read-only!

```text
Stream: ("a", 1) -> ("b", 9) -> ("a", 2) -> ("a", 3)

BEFORE ("a", 3):  recent["a"] = deque([1, 2], maxlen=2)
AFTER  ("a", 3):  recent["a"] = deque([2, 3], maxlen=2)  <-- 1 evicted in O(1)!

MISSING-KEY READ PROBES:
  counts["c"]     -> 0     ("c" in counts == False  -- clean!)
  recent.get("c") -> None  ("c" in recent == False  -- clean!)
  recent["c"]     -> []    ("c" in recent == True   -- MUTATED!)
```

#### B. DST Fall-Back & PEP 495 `fold`
On Nov 3, 2024 in `America/New_York`, **01:30 AM happened twice** (EDT `fold=0`, then EST `fold=1`). Always convert both aware datetimes with `.astimezone(timezone.utc)` before subtracting!

```text
01:30 EDT (fold=0, UTC-4) ──► astimezone(UTC) ──► 05:30:00+00:00
                                                       │  delta = 3600.0 s
01:30 EST (fold=1, UTC-5) ──► astimezone(UTC) ──► 06:30:00+00:00
```

| Step | Call | Input | Result | Why |
| --- | --- | --- | --- | --- |
| 1 | `event.fullmatch("INFO:42")` | `"INFO:42"` | Match `('INFO', '42')` | Whole string matches start-to-end. |
| 2 | `event.fullmatch("INFO:42!")` | `"INFO:42!"` | `None` (rejected) | Trailing `"!"` violates end anchor. |
| 3 | `event.match("INFO:42!")` | `"INFO:42!"` | Match `('INFO', '42')` | `match` ignores trailing junk! |
| 4 | `event.search("x WARN:7")` | `"x WARN:7"` | Span `(2, 8)` | Scans past `"x "` to locate substring. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): `Counter` + `defaultdict` + Bounded `deque`

```python
from collections import Counter, defaultdict, deque

counts = Counter()
recent = defaultdict(lambda: deque(maxlen=2))

for source, value in [("a", 1), ("b", 9), ("a", 2), ("a", 3)]:
    counts[source] += 1
    recent[source].append(value)

print("top:", counts.most_common(1), "| recent a:", list(recent["a"]))
print("probes:", recent.get("c"), counts["c"], "c" in recent, "c" in counts)
# Output: top: [('a', 3)] | recent a: [2, 3]
# Output: probes: None 0 False False
```

**Try This Experiment:** Index `recent["c"]` and print `"c" in recent` — observe how `[]` mutates a `defaultdict` while `.get()` does not.

#### Walkthrough 2 (Subtle Twist): Compiled Named-Group Regex (`fullmatch` vs `search`)

```python
import re

event_re = re.compile(r"(?P<level>[A-Z]{2,5}):(?P<count>[0-9]+)")

for line in ["INFO:42", "INFO:42!", "x WARN:7"]:
    m = event_re.fullmatch(line)
    print(f"{m['level']} {int(m['count'])}" if m else f"reject:{line}")

found = event_re.search("x WARN:7")
print("span:", found.span(), "| digits:", re.findall(r"\d+", "x3 y12"))
# Output: INFO 42
# Output: reject:INFO:42!
# Output: reject:x WARN:7
# Output: span: (2, 8) | digits: ['3', '12']
```

**Try This Experiment:** Replace `fullmatch` with `match` and see `"INFO:42!"` slip right past validation.

#### Walkthrough 3 (Subtle Twist): DST-Safe UTC Arithmetic with `ZoneInfo` & `fold`

```python
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ny = ZoneInfo("America/New_York")
first = datetime(2024, 11, 3, 1, 30, tzinfo=ny, fold=0)
second = first.replace(fold=1)

a, b = first.astimezone(timezone.utc), second.astimezone(timezone.utc)
print(a.isoformat(), "|", b.isoformat())
print("elapsed:", (b - a).total_seconds(), "| roundtrip fold:", b.astimezone(ny).fold)
# Output: 2024-11-03T05:30:00+00:00 | 2024-11-03T06:30:00+00:00
# Output: elapsed: 3600.0 | roundtrip fold: 1
```

**Try This Experiment:** Print `(second - first).total_seconds()` without converting to UTC — PEP 495 wall arithmetic returns `0.0`, proving why duration math belongs in UTC!

#### Walkthrough 4 (Production): `logging`, `inspect.signature().bind()`, and Safe `subprocess`
In real packages (`events/core.py` + `events/__main__.py` + `pyproject.toml`), request module loggers via `logging.getLogger(__name__)`, bind arguments before dispatch, and keep `shell=False` on `subprocess.run`.

```python
import inspect
import logging
import subprocess
import sys


def report(count: int) -> None:
    logging.getLogger(__name__).info("count=%d", count)


logging.basicConfig(level=logging.INFO, stream=sys.stdout, format="%(levelname)s %(message)s")
result = subprocess.run(
    [sys.executable, "-I", "-B", "-c", "print(3)"],
    capture_output=True, text=True, timeout=5, check=True,
)
bound = inspect.signature(report).bind(int(result.stdout.strip()))
report(*bound.args, **bound.kwargs)
# Output: INFO count=3
```

**Try This Experiment:** Pass two arguments to `inspect.signature(report).bind(3, 4)` inside `try / except TypeError` — structural mismatches fail *before* `report` executes.

---

### 4. Side-by-Side Comparisons & Famous Traps

| Task | Fragile Pattern | Production Stdlib Pattern | Why It Wins |
| --- | --- | --- | --- |
| Rolling window of `K` | `lst.append(x); lst.pop(0)` | `deque(maxlen=K)` | $O(1)$ vs $O(n)$ + built-in cap |
| Validate full string | `re.search` / `re.match` | `re.fullmatch` | Anchors start AND end |
| Elapsed duration | Subtract local wall times | Convert to `timezone.utc` | Immune to DST transitions |
| Structured logging | `logger.info(f"x={v}")` | `logger.info("x=%s", v)` | Skips formatting when level muted |
| Run external CLI | `subprocess.run(cmd, shell=True)` | `subprocess.run([exe, arg], check=True)` | Blocks shell injection; checks exit |

> **Famous Trap + Official Fix**
> **Command Injection via `shell=True`:** Interpolating untrusted input into `subprocess.run(f"grep {q} f.txt", shell=True)` lets `"; rm -rf /"` run arbitrary shell syntax!
> **Official Fix:** Keep `shell=False` (default), pass an explicit list of argument strings, pin a trusted executable, set `timeout=...` and `check=True`, and validate arguments.

**Quick Reference (Fluent Python 2e & Effective Python 3e)**

| Signature | Behavior |
| --- | --- |
| `collections.Counter(items)` | Count hashable items; absent keys read as `0` without insertion. |
| `collections.deque(maxlen=n)` | $O(1)$ double-ended queue automatically evicting past `maxlen`. |
| `collections.defaultdict(factory)` | Create and store default values on missing indexed (`[]`) lookups. |
| `re.compile(pattern)` | Pre-compile regex once for repeated `fullmatch`/`search` calls. |
| `zoneinfo.ZoneInfo(key)` | Load IANA timezone rules for DST-aware datetimes. |
| `logging.getLogger(__name__)` | Retrieve a hierarchical module logger cleanly. |
| `inspect.signature(fn).bind(...)` | Verify argument structure before invoking a callable. |
| `subprocess.run(args, check=True)` | Run child process without shell interpolation and raise on failure. |

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** At a stadium turnstile, check every ticket from edge to edge with a fast rule that can never stall, reject any ticket missing a timezone stamp, convert all times to one master UTC clock, and keep only the newest `window` lap times per runner.
>
> - **Simple Rule** → **Engineering Invariant**: Validate the full line with linear-time disjoint regex classes (`fullmatch`), reject naive timestamps (`dt.tzinfo is None`), normalize to `timezone.utc`, and cap per-service history at `len <= window`.
> - **What Breaks First** → **Real Failure Mode**: Naive timestamps break aware datetime comparisons, `re.match` lets trailing junk corrupt counts, and ambiguous nested regex quantifiers invite catastrophic ReDoS stalls.

**Problem:** Build a **Multi-Service Telemetry Aggregator** parsing `"ISO_UTC|SERVICE|LEVEL|MS"` lines with bounded per-service latency history, strict UTC enforcement, and linear-time regex validation.

- **Contract:** Input: iterable of raw lines, `window >= 1`. Output: `levels`, per-service `recent` (each `len <= window`), `latest_utc`, and `rejected` count. Invariant: naive timestamps and malformed lines never corrupt counts.
- **Edge-Case Interrogation:** Naive timestamp (`tzinfo is None`) → reject! Offset like `+02:00` → convert to `timezone.utc`. Catastrophic regex backtracking (ReDoS) → use disjoint bounded classes separated by literal `|` delimiters.
- **Plain-English Plan + Hand-Trace:** Pre-compile `LINE_RE` → `fullmatch` each line → parse aware ISO timestamp → normalize to UTC → update `Counter` & `deque(maxlen=window)`.

| Step | Input | State After | Invariant |
| --- | --- | --- | --- |
| 1 | `2025-01-01T10:00:00+02:00\|api\|INFO\|40` | UTC `08:00`, `api=[40]`, `INFO=1` | Aware UTC ✓ |
| 2 | `2025-01-01T08:01:00+00:00\|api\|WARN\|95` | `api=[40, 95]`, `WARN=1` | `len <= 2` ✓ |
| 3 | `2025-01-01T08:02:00+00:00\|api\|INFO\|20` | `api=[95, 20]` (`40` evicted) | Bounded $O(1)$ ✓ |
| 4 | `2025-01-01T08:03:00\|api\|INFO\|10` | Naive → `rejected += 1` | No state leak ✓ |

```python
from collections import Counter, defaultdict, deque
from datetime import datetime, timezone
import re

# Disjoint bounded classes separated by '|' guarantee linear-time matching (no ReDoS).
LINE_RE = re.compile(
    r"(?P<ts>[^|]{10,40})\|(?P<svc>[a-z0-9_-]{1,24})\|(?P<lvl>INFO|WARN|ERROR)\|(?P<ms>[0-9]{1,6})"
)


def aggregate_events(lines, window=2):
    levels = Counter()
    recent = defaultdict(lambda: deque(maxlen=window))
    latest_utc, rejected = {}, 0

    for line in lines:
        m = LINE_RE.fullmatch(line.strip())
        if not m:
            rejected += 1
            continue
        try:
            dt = datetime.fromisoformat(m["ts"])
        except ValueError:
            rejected += 1
            continue
        if dt.tzinfo is None:  # Reject ambiguous naive timestamps.
            rejected += 1
            continue
        utc_dt = dt.astimezone(timezone.utc)
        svc = m["svc"]
        levels[m["lvl"]] += 1
        recent[svc].append(int(m["ms"]))
        if svc not in latest_utc or utc_dt > latest_utc[svc]:
            latest_utc[svc] = utc_dt

    return {
        "levels": dict(levels),
        "recent": {k: list(v) for k, v in recent.items()},
        "latest_utc": {k: ts.isoformat() for k, ts in latest_utc.items()},
        "rejected": rejected,
    }


sample = [
    "2025-01-01T10:00:00+02:00|api|INFO|40",
    "2025-01-01T08:01:00+00:00|api|WARN|95",
    "2025-01-01T08:02:00+00:00|api|INFO|20",
    "2025-01-01T08:03:00|api|INFO|10",
    "corrupt line",
]
rep = aggregate_events(sample, window=2)
print(rep["levels"], rep["recent"], "rejected=", rep["rejected"])
print("latest:", rep["latest_utc"]["api"])
# Output: {'INFO': 2, 'WARN': 1} {'api': [95, 20]} rejected= 2
# Output: latest: 2025-01-01T08:02:00+00:00
```

- **Scientific Debugging Habit:** Print `repr(line)` on a failing line to expose invisible spaces/tabs; inspect `dt.tzinfo` and `dt.utcoffset()`; test regexes against both valid and adversarial inputs before deploying.

---

### 6. Build-It-Yourself Mini-Project Lab

Build a **Standard-Library Event Processor & Command Router** in your split editor.

**Starter Blueprint**

```python
__STARTER_CODE__
```

- **Level 1 · Core Implementation:** Upgrade to named regex groups `(?P<level>[A-Z]+):(?P<value>[0-9]+)` and store a bounded `deque(maxlen=3)` per level inside a `defaultdict`.
- **Level 2 · Edge-Case Armor:** Prefix events with ISO timestamps, normalize all instants with `.astimezone(timezone.utc)`, and reject naive timestamps cleanly.
- **Level 3 · Senior Engineer Upgrade:** Add a command router validating CLI arguments with `inspect.signature(fn).bind(...)` and reporting metrics via `logging.getLogger(__name__)`.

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
        id="py-14-stdlib-mastery",
        module=14,
        phase=2,
        day=3,
        title="Build a standard-library event processor",
        summary="Combine Counter, bounded deque, defaultdict, strict compiled regexes, DST-safe ZoneInfo UTC instants, logging, inspect, and safe subprocess calls.",
        body_md=body_md,
        builtins=[
            ("collections.Counter(items)", "Count hashable keys; missing reads return 0 without mutating the mapping."),
            ("collections.deque(maxlen=n)", "Double-ended O(1) queue that automatically bounds history to the newest n items."),
            ("collections.defaultdict(factory)", "Automatically create and store values on missing indexed lookups."),
            ("re.compile(pattern)", "Compile a regular expression once for repeated fullmatch/search operations."),
            ("zoneinfo.ZoneInfo(key)", "Resolve IANA timezone and Daylight Saving Time rules for aware datetimes."),
            ("logging.getLogger(name)", "Obtain a named hierarchical logger (conventionally __name__)."),
            ("inspect.signature(fn)", "Introspect callable parameters and validate argument shapes via .bind()."),
            ("subprocess.run(args, check=True)", "Run an external process safely without shell interpolation and raise on failure."),
        ],
        starter=starter,
        drill=(
            "Require the entire string to match.",
            "import re\nprint(bool(re.search('OK', 'OK!')))",
            "False",
        ),
        questions=[
            ("predict", "What prints?", ["1", "2", "3", "None"], 1,
             "With `maxlen=2`, adding `3` evicts `1`, leaving `[2, 3]` whose element `[0]` is `2`.",
             "from collections import deque\nprint(deque([1, 2, 3], maxlen=2)[0])"),
            ("bug", "Which datetime method converts an aware instant to another timezone without changing the real moment?",
             ["replace", "strptime", "astimezone", "date"], 2,
             "`.astimezone(tz)` converts the physical instant; `.replace(tzinfo=...)` merely relabels wall fields."),
            ("concept", "Which subprocess.run argument raises CalledProcessError on a nonzero exit code?",
             ["check=True", "text=True", "shell=True", "capture_output=True"], 0,
             "`check=True` automatically raises `CalledProcessError` whenever `returncode != 0`."),
            ("concept", "What can inspect.signature(fn).bind(...) catch before calling fn?",
             ["negative numbers", "wrong currency", "duplicate rows", "missing required arguments"], 3,
             "`.bind()` checks structural call arity and parameter names, leaving domain value checks to the function."),
            ("predict", "What prints?", ["None", "0", "1", "False"], 1,
             "`Counter` returns `0` for absent keys without inserting them.",
             "from collections import Counter\nprint(Counter()['z'])"),
        ],
    )
