"""Advanced Python chapters. Framework imports live only in the lesson text."""


def _chapter(number, slug, title, summary, sections, trap, reference, starter, drill, questions):
    key = f"py-{number}-{slug}"
    phase = 2 if number <= 14 else 3 if number <= 17 else 4
    titles = {
        2: "Phase 2 · Functions, OOP & Stdlib",
        3: "Phase 3 · Typing, Generators & Async",
        4: "Phase 4 · Internals, Metaprogramming & GenAI",
    }
    parts = []
    for i, (heading, explanation, diagram, example, exercise) in enumerate(sections, 1):
        parts.extend([
            f"### {i}. {heading}", "", explanation, "",
            "```text", diagram, "```", "",
            "```python", example, "```", "",
            f"**Try it.** {exercise}", "",
        ])
        if i == 2:
            parts.extend(["> **Famous Trap + Official Fix**", f"> {trap}", ""])

    builtins = []
    parts.extend(["**Quick reference**", "", "| Signature | Behavior |", "| --- | --- |"])
    for row in reference.splitlines():
        signature, meaning = row.split("  ", 1)
        builtins.append(dict(name=signature.split("(")[0], signature=signature, summary=meaning))
        parts.append(f"| `{signature}` | {meaning} |")
    prompt, broken, expected = drill
    parts.extend(["", "**Practice program**", "", "```python", starter, "```", "",
                  "**Repair exercise**", "", prompt, "", "```python", broken, "```",
                  "", "Expected stdout", "", "```text", expected, "```"])
    quiz = []
    for i, (kind, question, options, answer, explanation, *code) in enumerate(questions, 1):
        item = dict(id=f"{key}-q{i}", kind=kind, question=question,
                    options=options.split(" / "), answer=answer, explanation=explanation)
        if code:
            item["code"] = code[0]
        quiz.append(item)
    return dict(
        id=key, order=number, module=number, language="python", phase=phase,
        phase_title=titles[phase], day=2 + (number >= 13) + (number >= 17) + (number >= 19),
        sprint_minutes=30, title=title, summary=summary, body_md="\n".join(parts),
        builtins=builtins, starter=starter + "\n", quiz=quiz,
        syntax_drill=dict(prompt=prompt, broken_code=broken + "\n", expected_stdout=expected + "\n"),
    )


def lessons():
    return [
        _closures(), _objects(), _files(), _stdlib(), _typing(),
        _generators(), _async(), _internals(), _retrieval(), _capstone(),
    ]


def _closures():
    return _chapter(11, "closures-decorators", "Closures, decorator factories and introspection",
        "Build independent counters, register a tool and retry a transient failure without losing metadata.", [
        ("Trace LEGB through a surviving cell",
         """For a bare name in a nested function, search local, enclosing function, global module and built-in scopes.
Assignment usually makes a name local throughout the function, even above the assignment.
Use `nonlocal` to rebind an existing enclosing function variable. Use `global` for a module binding.
A closure keeps the shared binding alive after the enclosing call returns.
Each call to this factory creates its own cell. Aliasing a returned function shares its cell.""",
         """local step --> enclosing total --> module label --> built-in str
a, alias ----> [total = 0]
b -----------> [total = 0]""",
         """label = "n="
def counter():
    total = 0
    def add(step):
        nonlocal total
        total += step
        return label + str(total)
    return add

a, b = counter(), counter()
alias = a
print(a(2), alias(3), b(1))
# Output: n=2 n=5 n=1""",
         "Remove nonlocal and locate the read in += that raises UnboundLocalError."),
        ("Turn configuration into a decorator",
         """A decorator expression runs while Python executes the definition. Its result receives the new function.
Here `@tool("clean")` means `clean = tool("clean")(clean)`. The factory captures a public name.
The wrapper accepts arbitrary positional and keyword arguments and forwards both collections.
`functools.wraps` copies useful metadata and installs `__wrapped__` for inspection.
Register the wrapper so direct calls and dispatch enforce the same checks.""",
         """tool(name) --> decorate(fn) --> checked
                                   ^
registry[name] --------------------+""",
         """from functools import wraps
registry = {}
def tool(name):
    def decorate(fn):
        @wraps(fn)
        def checked(*args, **kwargs):
            return fn(*args, **kwargs).strip()
        registry[name] = checked
        return checked
    return decorate

@tool("clean")
def normalize(text):
    return text.lower()

print(normalize.__name__, registry["clean"](text=" OK "))
# Output: normalize ok""",
         "Reject duplicate names before writing to the registry. When does the exception occur?"),
        ("Bound the retry loop",
         """Stacked decorators apply from the bottom up. Put registration above retry to register the retrying wrapper.
Count the first call as an attempt. Validate the limit when constructing the decorator.
Catch only failures known to be transient and use a bare raise to preserve the final traceback.
This simulation fails once. A real service also needs delays, deadlines and safe replay semantics.""",
         """attempt 1 --> TimeoutError
                  |
attempt 2 <-------+ --> return""",
         """from functools import wraps
def retry(limit):
    if limit < 1:
        raise ValueError("positive limit required")
    def decorate(fn):
        @wraps(fn)
        def run(*args, **kwargs):
            for attempt in range(1, limit + 1):
                try:
                    return fn(*args, **kwargs)
                except TimeoutError:
                    if attempt == limit:
                        raise
        return run
    return decorate

ready = iter([False, True])
@retry(2)
def fetch():
    if not next(ready):
        raise TimeoutError
    return "ready"

print(fetch())
# Output: ready""",
         "Change the limit to one and verify that the original exception escapes."),
        ("Inspect capabilities and compose lazily",
         """`dir` suggests attribute names. `vars(obj)` exposes its namespace when it has a dictionary.
`callable` checks call support without checking a particular signature. A partial freezes selected arguments.
Combine an infinite count with islice to pull a finite prefix without constructing the rest.
`compile` in eval mode parses one expression. `eval` executes it. Use only fixed trusted source.
For user formulas expose a dictionary of permitted operations instead. Restricting globals cannot sandbox Python.""",
         """count --> islice --> map(partial) --> list
source --> compile --> code
code + bindings --> eval --> value""",
         """from functools import partial
from itertools import count, islice

double = partial(int.__mul__, 2)
double.unit = "tokens"
print(callable(double), "unit" in dir(double), vars(double)["unit"])
values = list(map(double, islice(count(1), 3)))
print(values)
expr = compile("n + 1", "<fixed>", "eval")
print(eval(expr, {"n": values[-1]}))
# Output: True True tokens
# Output: [2, 4, 6]
# Output: 7""",
         "Replace count(1) with count(1, 2) and trace the last binding of n."),
    ], "Loop closures read the same final variable. Capture each current value with `lambda i=i: i` or create a fresh enclosing call for every callback.",
    """dir(obj)  Suggest available attributes.
vars(obj)  Access an existing instance dictionary.
callable(obj)  Test for call support.
compile(source, filename, mode)  Produce a reusable code object.
eval(code, globals)  Evaluate a trusted expression.
functools.wraps(fn)  Preserve metadata on a wrapper.
functools.partial(fn, *args)  Bind leading arguments.
itertools.islice(stream, stop)  Pull a bounded prefix.""",
    """from itertools import accumulate
def meter(limit):
    used = 0
    def charge(amount):
        nonlocal used
        used += amount
        return limit - used
    return charge

remaining = meter(12)
for amount in [2, 4, 1]:
    print(remaining(amount))
print(list(accumulate([2, 4, 1])))
# Output: 10
# Output: 6
# Output: 5
# Output: [2, 6, 7]""",
    ("Freeze the loop index in each callback.", "jobs = [lambda: i for i in range(3)]\nprint(jobs[0]())", "0"), [
        ("predict", "What prints?", "0 / 1 / 2 / None", 2, "The callbacks share one cell.", "fs = [lambda: i for i in range(3)]\nprint(fs[0]())"),
        ("bug", "Which declaration lets += update an enclosing function counter?", "global / nonlocal / import / static", 1, "Nonlocal targets an enclosing binding."),
        ("concept", "What points to the original after wraps?", "__wrapped__ / __name__ / __dict__ / __code__", 0, "Wraps exposes the wrapped callable."),
        ("concept", "How should a user select a supported operation?", "eval / exec / compile then eval / allowlisted lookup", 3, "A lookup limits choices to registered functions."),
        ("predict", "What prints?", "4 / 6 / 8 / 10", 1, "The slice takes 0, 2 and 4.", "from itertools import count, islice\nprint(sum(islice(count(0, 2), 3)))"),
    ])


def _objects():
    return _chapter(12, "oop-dunders", "Objects, cooperative inheritance and runnable pipes",
        "Design a validated object and implement the operator behind a chain of callable stages.", [
        ("Choose the receiver",
         """Calling a class constructs an instance and usually runs `__init__` to initialize it.
A bound method receives the instance as self. A class method receives the actual class as cls.
A static method receives neither. Use it to group a helper that needs no object state.
A property presents a method as an attribute. Its setter can protect an invariant even during construction.""",
         """Limit.parse(" 4 ") --> cls(4)
                         |
                 value setter --> _value""",
         """class Limit:
    def __init__(self, value):
        self.value = value

    @staticmethod
    def clean(text):
        return text.strip()

    @classmethod
    def parse(cls, text):
        return cls(int(cls.clean(text)))

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, n):
        if n <= 0:
            raise ValueError("positive only")
        self._value = n

print(Limit.parse(" 4 ").value)
# Output: 4""",
         "Subclass Limit and call parse on the subclass. Check the result with type."),
        ("Follow the method resolution order",
         """Python linearizes base classes into the method resolution order (MRO), respecting local base order.
`super()` continues after the defining class in the receiver's MRO. The next class may be a sibling.
Cooperative methods accept compatible arguments and call onward once until a terminal implementation.
Read the order from `__mro__` before tracing the return values back up.""",
         """Both --> Left  --> Base
     --> Right --> Base
MRO  --> Left  --> Right --> Base --> object""",
         """class Base:
    def run(self):
        return "end"

class Left(Base):
    def run(self):
        return "L " + super().run()

class Right(Base):
    def run(self):
        return "R " + super().run()

class Both(Left, Right):
    pass

print([c.__name__ for c in Both.__mro__])
print(Both().run())
# Output: ['Both', 'Left', 'Right', 'Base', 'object']
# Output: L R end""",
         "Reverse the two bases and predict both printed lines."),
        ("Compose callable objects",
         """`__repr__` supplies a diagnostic string. Keep credentials out of it. `__call__` handles instance calls.
The expression `a | b` tries a binary operator protocol including `__or__` and reflected `__ror__`.
Return NotImplemented for unsupported operands so Python can consider the other implementation.
This small model of LangChain composition builds a callable now and runs it later.
The real library also provides invoke, batch and streaming interfaces.""",
         """construction   strip | upper --> combined
execution      input --> strip --> upper
                                     |--> result""",
         """class Stage:
    def __init__(self, fn):
        self.fn = fn

    def __repr__(self):
        return f"Stage({self.fn.__name__})"

    def __call__(self, value):
        return self.fn(value)

    def __or__(self, other):
        if not callable(other):
            return NotImplemented
        return Stage(lambda x: other(self(x)))

clean = Stage(str.strip)
pipe = clean | str.upper
print(repr(clean), pipe(" go "))
# Output: Stage(strip) GO""",
         "Append len to the pipe. What type reaches the caller?"),
        ("Define a contract and inspect fields",
         """An ABC prevents construction until concrete methods implement its abstract methods.
An enum groups a finite set of symbolic choices. A dataclass generates initialization and representation from fields.
`slots=True` reserves field storage. A base with a dictionary can still give instances a dictionary.
The attribute helpers honor normal lookup rules. A deleted slot becomes unset and can be assigned again.
Use a fixed set of permitted field names when processing external edits.""",
         """ABC --> concrete record
          mode slot --> Mode.FAST
          delattr   --> unset""",
         """from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

class Mode(Enum):
    FAST = "fast"

class Job(ABC):
    __slots__ = ()
    @abstractmethod
    def run(self):
        ...

@dataclass(slots=True)
class Task(Job):
    mode: Mode
    def run(self):
        return self.mode.value

task = Task(Mode.FAST)
print(getattr(task, "run")())
delattr(task, "mode")
print(hasattr(task, "mode"))
setattr(task, "mode", Mode.FAST)
print(task.run())
# Output: fast
# Output: False
# Output: fast""",
         "Remove the implementation of run and identify when Python rejects Task."),
    ], "Calling Base.run(self) directly can skip a sibling in a diamond. Use cooperative super().run() throughout the chain and provide one terminal method.",
    """property(fget)  Provide managed access.
classmethod(fn)  Bind the receiving class.
staticmethod(fn)  Disable implicit receiver binding.
super()  Continue along the MRO inside a method.
getattr(obj, name, default)  Read with a fallback.
hasattr(obj, name)  Test whether access avoids AttributeError.
setattr(obj, name, value)  Assign an attribute.
delattr(obj, name)  Delete an attribute.
dataclass(slots=True)  Generate methods and field slots.""",
    """from dataclasses import dataclass

@dataclass(slots=True)
class Prefix:
    tag: str

    def __call__(self, text):
        return f"{self.tag} {text.strip()}"

label = Prefix("Q")
print(label(" why? "))
# Output: Q why?""",
    ("Bind the class automatically when building the object.", "class Box:\n    def make(cls):\n        return cls()\nprint(type(Box.make()).__name__)", "Box"), [
        ("concept", "Which receiver does a static method get automatically?", "instance / class / both / neither", 3, "Static methods disable binding."),
        ("predict", "What prints?", "False / True / 1 / None", 1, "The instance defines call behavior.", "class A:\n    def __call__(self): return 1\nprint(callable(A()))"),
        ("bug", "What preserves sibling dispatch?", "super() / object() / vars() / type(None)", 0, "Super follows the actual MRO."),
        ("concept", "Which method handles the left side of a pipe?", "__add__ / __and__ / __or__ / __repr__", 2, "Vertical bar uses the OR protocol."),
        ("predict", "What prints?", "None / 7 / False / x", 1, "Missing attributes select the default.", "print(getattr(object(), 'x', 7))"),
    ])


def _files():
    return _chapter(13, "exceptions-files", "Exceptions, paths and durable data formats",
        "Distinguish bad input from failed I/O and round-trip records through JSON and CSV.", [
        ("Draw the four exits",
         """Place only the operation you expect to fail inside try. Python chooses the first matching except clause.
Order handlers from specific to general. Exceptions in else bypass the handlers on this try.
Else runs after normal fall-through. Return, break or continue in try skip it.
Finally executes during normal exit and stack unwinding, even when a return value is pending.""",
         """try --> success --> else --+
    --> error --> except --+--> finally
    --> unhandled ---------+--> propagate""",
         """def parse(text):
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
# Output: None""",
         "Pass None. Trace which line still runs before TypeError propagates."),
        ("Translate errors at a boundary",
         """Define an application exception by inheriting from Exception. Callers can handle a stable category.
`raise ... from e` stores the original error in `__cause__` for debugging.
Keep invalid configuration distinct from missing optional configuration. Environment values are strings.
Use `os.environ.get` for a default and indexing for a required setting. Avoid printing the environment.
Inject a mapping in tests so results stay independent of machine configuration.""",
         """environment --> int --> positive limit
                 |
             ValueError --> ConfigError""",
         """import os

class ConfigError(Exception):
    pass

def read_limit(env=None):
    if env is None:
        env = os.environ
    try:
        limit = int(env.get("LIMIT", "8"))
    except ValueError as e:
        raise ConfigError("invalid LIMIT") from e
    if limit < 1:
        raise ConfigError("nonpositive LIMIT")
    return limit

print(read_limit({}))
try:
    read_limit({"LIMIT": "many"})
except ConfigError as error:
    print(type(error.__cause__).__name__)
# Output: 8
# Output: ValueError""",
         "Test zero and inspect the cause of the range error."),
        ("Open a path with an explicit lifetime",
         """Path joins components with the slash operator. Creating a Path alone performs no disk write.
Open text files with an explicit encoding. Binary mode instead reads and writes bytes.
Mode x creates exclusively, w truncates and a appends. Use with to close the handle on every exit.
JSON dump writes one value to a stream. Loads parses a string. Validate the resulting shape separately.
A temporary directory keeps repeated runs independent and removes the file after the block.""",
         """Path --> open(x) --> JSON text --> close
     --> open(r) --> dictionary
directory exit --> cleanup""",
         """from pathlib import Path
from tempfile import TemporaryDirectory
import json

with TemporaryDirectory() as folder:
    path = Path(folder) / "job.json"
    with open(path, "x", encoding="utf-8") as out:
        json.dump({"labels": ["café"]}, out, ensure_ascii=False)
    with path.open("r", encoding="utf-8") as source:
        record = json.load(source)
    print(source.closed, record["labels"][0])
    print(json.loads(path.read_text(encoding="utf-8")) == record)
print(path.exists())
# Output: True café
# Output: True
# Output: False""",
         "Try opening the same path twice with x before cleanup and catch FileExistsError."),
        ("Preserve quoted delimiters",
         """CSV is a sequence of records. A quoted field can contain a comma or span physical lines.
Open real CSV files with `newline=""` so the csv module owns newline handling.
A DictWriter takes ordered field names. DictReader uses the first row as the header by default.
Normal CSV reads produce strings. Convert numeric columns deliberately and check for missing fields.
StringIO behaves like a text file and lets a test rewind without using disk.""",
         """mapping --> writer --> id,label
                       7,"one,two"
mapping <-- reader <-- rewind""",
         """import csv
from io import StringIO

with StringIO(newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=["id", "label"])
    writer.writeheader()
    writer.writerow({"id": 7, "label": "one,two"})
    stream.seek(0)
    rows = csv.DictReader(stream)
    for row in rows:
        print(int(row["id"]) + 1)
        print(row["label"])
# Output: 8
# Output: one,two""",
         "Add a second record containing a newline. Compare record count with splitlines()."),
    ], "Returning from finally can discard the original exception or replace a pending return. Reserve finally for cleanup and put successful returns in else.",
    """open(path, mode, encoding=None)  Acquire a stream.
Path(text)  Represent a filesystem path.
Path.read_text(encoding='utf-8')  Read and close a text file.
json.dump(obj, fp)  Serialize to a stream.
json.loads(text)  Decode a JSON document.
csv.DictReader(stream)  Map columns to keys.
csv.DictWriter(stream, fieldnames)  Emit ordered fields.
os.environ.get(key, default)  Read optional process configuration.""",
    """import json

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
# Output: missing count""",
    ("Catch the conversion error by its specific class.", "try:\n    int('two')\nexcept KeyError:\n    print('invalid')", "invalid"), [
        ("concept", "Which mode requires a new file?", "a / x / w / r", 1, "Exclusive creation rejects an existing path."),
        ("predict", "What prints?", "A / B / AB / BA", 2, "Finally runs after else.", "try:\n    pass\nexcept ValueError:\n    pass\nelse:\n    print('A', end='')\nfinally:\n    print('B')"),
        ("bug", "What preserves a quoted comma?", "split / strip / partition / csv.reader", 3, "The CSV parser understands quoting."),
        ("concept", "Where does explicit exception chaining store e?", "__cause__ / __name__ / args[0] always / message", 0, "Raise from sets the direct cause."),
        ("predict", "What prints?", "None / null / False / 0", 0, "JSON null decodes to None.", "import json\nprint(json.loads('null'))"),
    ])


def _stdlib():
    return _chapter(14, "stdlib-mastery", "Build a standard-library event processor",
        "Parse event lines, keep bounded history, normalize time and expose a testable command.", [
        ("Choose storage by access pattern",
         """Counter counts hashable keys and returns zero for missing counts without inserting them.
A deque supports efficient operations at either end. A full bounded deque discards from the opposite end on append.
A defaultdict calls its zero-argument factory on a missing indexed lookup and stores the result.
Combine these to keep lifetime totals alongside the last two messages for each source.
Bounding each queue still leaves the number of distinct sources unbounded.""",
         """source --> Counter --> lifetime
       --> defaultdict --> a: [2, 3]
                       --> b: [9]""",
         """from collections import Counter, defaultdict, deque

counts = Counter()
recent = defaultdict(lambda: deque(maxlen=2))
for source, value in [("a", 1), ("b", 9), ("a", 2), ("a", 3)]:
    counts[source] += 1
    recent[source].append(value)

print(counts.most_common(1))
print(list(recent["a"]))
print(recent.get("c"), counts["c"])
# Output: [('a', 3)]
# Output: [2, 3]
# Output: None 0""",
         "Index recent['c'] and check membership again. Why did get behave differently?"),
        ("Match a grammar with re",
         """A raw literal preserves backslashes for the regex parser. Compile a repeated pattern once.
Search scans for a starting point. Match starts at the beginning. Fullmatch also requires the end.
A named group captures part of a successful match. A failed match returns None.
Greedy quantifiers consume as much as possible and may backtrack to satisfy the suffix.
Prefer bounded repetitions and distinct separators over ambiguous nested repetition on long input.""",
         """INFO:42 --> [A-Z]{2,5} --> : --> [0-9]+
             level                   count
INFO:42! -------------------------------> reject""",
         r"""import re

event = re.compile(r"(?P<level>[A-Z]{2,5}):(?P<count>[0-9]+)")
for line in ["INFO:42", "INFO:42!", "x WARN:7"]:
    match = event.fullmatch(line)
    if match:
        print(match["level"], int(match["count"]))
    else:
        print("reject")

print(event.search("x WARN:7").span())
print(re.findall(r"\d+", "x3 y12"))
# Output: INFO 42
# Output: reject
# Output: reject
# Output: (2, 8)
# Output: ['3', '12']""",
         "Replace fullmatch with match and identify the trailing characters it ignores."),
        ("Represent an instant across clock changes",
         """A naive datetime has no usable UTC offset. Store aware instants in UTC and localize for display.
ZoneInfo uses IANA time zone data from the system or the tzdata package.
During a fall transition the same wall time may occur twice. Fold selects the earlier or later reading.
Convert both readings to UTC before measuring elapsed time across a transition.
Attaching a zone with replace labels wall fields. Astimezone converts an existing instant.""",
         """01:30 fold=0 --> 05:30 UTC
01:30 fold=1 --> 06:30 UTC
                 gap = 1 hour""",
         """from datetime import datetime, timezone
from zoneinfo import ZoneInfo

zone = ZoneInfo("America/New_York")
first = datetime(2024, 11, 3, 1, 30, tzinfo=zone)
second = first.replace(fold=1)
a = first.astimezone(timezone.utc)
b = second.astimezone(timezone.utc)
print(a.isoformat())
print(b.isoformat())
print((b - a).total_seconds())
# Output: 2024-11-03T05:30:00+00:00
# Output: 2024-11-03T06:30:00+00:00
# Output: 3600.0""",
         "Convert b back to New York and inspect fold."),
        ("Package a command with observable boundaries",
         """Put reusable functions in `events/core.py` and a guarded main in `events/__main__.py`.
Add `events/__init__.py` for a regular package. Run `python -m events` from its parent.
Declare build backend, project metadata and dependencies in pyproject.toml. A console script maps to a callable.
Configure logging at entry. Library modules can request a logger named after `__name__`.
Use inspect to bind arguments before dispatch. Binding checks call shape, leaving value checks to the function.
Pass subprocess a fixed argument list, a timeout and check=True to surface nonzero status.""",
         """python -m events --> main --> core
                      |--> logger
                      |--> child --> captured stdout""",
         """import inspect
import logging
import subprocess
import sys

def report(count):
    logging.getLogger(__name__).info("count=%d", count)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout,
                        format="%(message)s")
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", "print(3)"],
        capture_output=True, text=True, timeout=5, check=True)
    args = inspect.signature(report).bind(int(result.stdout))
    report(*args.args)
# Output: count=3""",
         "Bind two arguments to report and find where the mismatch is detected."),
    ], "A shell command built by interpolation can interpret input as syntax. Keep shell=False, use a trusted executable and validate every argument against that command's rules.",
    """Counter(items)  Count occurrences.
deque(maxlen=n)  Keep a rolling window.
defaultdict(factory)  Create values on missing indexed reads.
re.compile(pattern)  Prepare a reusable pattern.
ZoneInfo(key)  Resolve regional time rules.
logging.getLogger(name)  Access a named logger.
inspect.signature(fn)  Describe parameters.
subprocess.run(args, check=True)  Wait for a child and check its exit status.""",
    """from collections import Counter, deque
import re

levels = Counter()
last = deque(maxlen=2)
for line in ["OK:1", "bad", "OK:3", "NO:2"]:
    match = re.fullmatch(r"([A-Z]+):([0-9]+)", line)
    if match:
        levels[match[1]] += 1
        last.append(int(match[2]))
print(levels["OK"], list(last))
# Output: 2 [3, 2]""",
    ("Require the entire string to match.", "import re\nprint(bool(re.search('OK', 'OK!')))", "False"), [
        ("predict", "What prints?", "1 / 2 / 3 / None", 1, "Only the newest two survive.", "from collections import deque\nprint(deque([1, 2, 3], maxlen=2)[0])"),
        ("bug", "Which call converts an aware instant to another zone?", "replace / strptime / astimezone / date", 2, "Astimezone preserves the instant."),
        ("concept", "Which setting raises on nonzero child exit?", "check=True / text=True / shell=True / capture_output=True", 0, "Check requests CalledProcessError."),
        ("concept", "What can signature.bind reject?", "negative numbers / wrong currency / duplicate rows / missing required arguments", 3, "Binding checks argument structure."),
        ("predict", "What prints?", "None / 0 / 1 / False", 1, "Counter reads absent keys as zero.", "from collections import Counter\nprint(Counter()['z'])"),
    ])


def _typing():
    return _chapter(15, "typing-pydantic", "Static types and runtime model validation",
        "Specify a search request, preserve generic relationships and publish a constrained JSON Schema.", [
        ("Describe a wire record",
         """Use Python 3.12+ for this chapter. A union `str | None` allows an explicit null value.
A TypedDict describes keys for static checking. At runtime its instances are plain dictionaries.
Literal restricts a value to specific alternatives. NotRequired allows a key to be absent.
These are independent decisions. A required nullable key still has to appear in the mapping.
Narrow a union with an explicit None check before using operations specific to strings.""",
         """Request
  kind    required --> "search"
  cursor  required --> str or None
  limit   optional --> int""",
         """from typing import Literal, NotRequired, TypedDict

class Request(TypedDict):
    kind: Literal["search"]
    cursor: str | None
    limit: NotRequired[int]

def describe(row: Request) -> str:
    cursor = row["cursor"]
    start = "first" if cursor is None else cursor.upper()
    return f"{start} {row.get('limit', 3)}"

row: Request = {"kind": "search", "cursor": None}
print(describe(row))
print(type(row).__name__)
# Output: first 3
# Output: dict""",
         "Set cursor to the empty string. Why would a truthiness check change the result?"),
        ("Depend on a structural protocol",
         """A Protocol describes operations a consumer needs. A matching class can satisfy it without inheritance.
Static checkers compare signatures, including keyword names where callers may use keywords.
Annotated pairs a base type with metadata. Tools that ignore the metadata see the original type.
Use get_type_hints with include_extras on trusted definitions to retrieve that metadata.
An annotation alone does not enforce units, positivity or authorization.""",
         """consumer --> Encoder.encode(text)
                ^
                | structural match
             Bytes""",
         """from typing import Annotated, Protocol, get_type_hints

Size = Annotated[int, "bytes"]

class Encoder(Protocol):
    def encode(self, text: str) -> bytes: ...

class Bytes:
    def encode(self, text: str) -> bytes:
        return text.encode("utf-8")

def cost(codec: Encoder, text: str) -> Size:
    return len(codec.encode(text))

print(cost(Bytes(), "é"))
hints = get_type_hints(cost, include_extras=True)
print(hints["return"].__metadata__)
# Output: 2
# Output: ('bytes',)""",
         "Change the concrete return type to str and explain why len alone might hide the mismatch."),
        ("Preserve relationships with PEP 695",
         """Python 3.12 introduced bracketed type parameters on functions, classes and type aliases.
The parameter T is local to the generic definition. Each use can infer a different element type.
Sequence describes read access across lists and tuples. An empty sequence still needs a runtime policy.
A type alias gives a recurring shape a name. It does not construct or validate the data.""",
         """list[int] --> first[T] --> int
tuple[str] --> first[T] --> str
empty --> ValueError""",
         """from collections.abc import Sequence

type Page[T] = tuple[list[T], str | None]

def first[T](values: Sequence[T]) -> T:
    if not values:
        raise ValueError("empty page")
    return values[0]

page: Page[int] = ([4, 9], None)
print(first(page[0]))
print(first(("top", "next")))
# Output: 4
# Output: top""",
         "Pass an empty list and explain why a return type of T still permits raising."),
        ("Validate at the boundary with Pydantic v2",
         """This example requires Pydantic v2. BaseModel builds validation rules from annotated fields.
Strict mode rejects a numeric string for an integer here. Forbid extra fields to catch misspelled keys.
Use model_validate for Python data or model_validate_json for JSON text. Handle ValidationError locally.
Export model_json_schema for clients and model_dump for a validated instance.
JSON Schema expresses many constraints. Keep authorization and cross-record checks in application code.""",
         """JSON --> model_validate_json --> Search --> model_dump
                  |                 |
            ValidationError         +--> schema via class""",
         """from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError

class Search(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    kind: Literal["search"]
    limit: Annotated[int, Field(ge=1, le=5)]

query = Search.model_validate_json('{"kind":"search","limit":2}')
print(query.model_dump())
schema = Search.model_json_schema()
print(schema["properties"]["limit"]["maximum"])
try:
    Search.model_validate({"kind": "search", "limit": "2"})
except ValidationError as error:
    print(error.errors()[0]["loc"])
# Output: {'kind': 'search', 'limit': 2}
# Output: 5
# Output: ('limit',)""",
         "Send 6 and then an unknown field. Compare the error locations and types."),
    ], "TypedDict and Literal leave incoming JSON unchecked. Validate unknown values before using them and pass the resulting typed model to the next stage.",
    """TypedDict(name, fields)  Describe a keyed record.
Literal[values]  Restrict static choices.
Annotated[T, metadata]  Attach consumer-specific metadata.
Protocol  Define a structural interface.
get_type_hints(fn, include_extras=True)  Keep metadata during inspection.
BaseModel.model_validate(data)  Validate Python values.
BaseModel.model_json_schema()  Export schema constraints.
BaseModel.model_dump()  Extract model fields.""",
    """from typing import Literal, TypedDict

class Query(TypedDict):
    kind: Literal["search"]
    limit: int

def build(n: int) -> Query:
    if type(n) is not int or not 1 <= n <= 5:
        raise ValueError("limit")
    return {"kind": "search", "limit": n}

print(build(3))
# Output: {'kind': 'search', 'limit': 3}""",
    ("Allow zero while still rejecting None.", "def show(n: int | None):\n    print(n if n else 'absent')\nshow(0)", "0"), [
        ("concept", "Which annotation allows a missing TypedDict key?", "Optional / NotRequired / Literal / Annotated", 1, "NotRequired governs key presence."),
        ("predict", "What prints?", "int / None / str / error", 2, "Annotations do not coerce assignments.", "x: int = '3'\nprint(type(x).__name__)"),
        ("concept", "Which feature describes structural compatibility?", "Protocol / Literal / union / None", 0, "Implementations can match by shape."),
        ("bug", "How can a v2 model reject unknown keys?", "strict alone / frozen / model_dump / extra='forbid'", 3, "Extra field policy controls unknown keys."),
        ("concept", "What relationship does first[T](xs: list[T]) -> T express?", "list length / element and return types agree / nonempty input / sorted order", 1, "The same parameter links input and output."),
    ])


def _generators():
    return _chapter(16, "generators-context", "Lazy token streams and resource lifetimes",
        "Follow a suspended generator through delegation, exhaustion and deterministic cleanup.", [
        ("Separate an iterable from its cursor",
         """An iterable can supply an iterator through `iter`. An iterator returns itself from `__iter__`.
Each `__next__` call returns one item or raises StopIteration. Exhaustion should persist.
A for loop handles this signal. The optional second argument of next replaces it with a fallback.
Use a unique sentinel when None is a valid item. Two names for one iterator share its position.""",
         """list --> iter --> cursor A --> first
     --> iter --> cursor B --> first
alias of A -----------------> second""",
         """class Cursor:
    def __init__(self, words):
        self.source = iter(words)

    def __iter__(self):
        return self

    def __next__(self):
        return next(self.source)

cursor = Cursor(["a", "b"])
alias = iter(cursor)
print(alias is cursor, next(alias))
print(list(cursor))
print(next(alias, "done"))
# Output: True a
# Output: ['b']
# Output: done""",
         "Construct a second cursor from the same list before reading either one."),
        ("Suspend a frame and delegate",
         """Calling a generator function creates a generator without running its body.
A yield hands one value to the caller and saves local variables and the instruction position.
Yield from delegates iteration. When the child returns, its return value becomes the expression result.
Return ends a generator cleanly. Explicitly raising StopIteration inside it can become RuntimeError.""",
         """next --> parent --> child yields A
next -----------> child yields B
next -----------> return 2 --> parent yields count""",
         """def pieces():
    count = 0
    for token in ["A", "B"]:
        count += 1
        yield token
    return count

def response():
    n = yield from pieces()
    yield f"count={n}"

stream = response()
print(next(stream))
print(list(stream))
print(list(stream))
# Output: A
# Output: ['B', 'count=2']
# Output: []""",
         "Remove the final parent yield. Does list capture the child's return value?"),
        ("Stream fragments with explicit cleanup",
         """A model may deliver partial words, punctuation or empty fragments. Preserve spaces across chunk boundaries.
Pull one fragment at a time to limit demand. A transport chunk need not correspond to a tokenizer token.
A break stops the loop but a referenced generator can stay suspended with resources open.
Use closing on a closable generator to run its finally block on early exit.
Once closed, this generator cannot resume. Start a new request for a fresh stream.""",
         """producer --> yield --> consumer
   ^                     | break
   +------ close --------+""",
         """from contextlib import closing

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
            break
print(next(stream, "closed"))
# Output: 'New'
# Output: ' York'
# Output: released
# Output: closed""",
         "Remove break and compare the order of punctuation and cleanup."),
        ("Acquire a dynamic set of resources",
         """With calls __enter__ and binds its return value after as. On exit it supplies exception details to __exit__.
A contextmanager generator must yield exactly once. Place release logic in finally around the yield.
An exception from the body is thrown back at the yield. Re-raise after logging to avoid suppressing it.
ExitStack registers successful entries and unwinds them in reverse order, including when a later entry fails.
This lets a loop acquire a data-dependent number of resources without nesting a fixed number of blocks.""",
         """enter A --> enter B --> body
exit A  <-- exit B  <--+
last acquired, first released""",
         """from contextlib import contextmanager, ExitStack

@contextmanager
def channel(name):
    print("open", name)
    try:
        yield name.upper()
    finally:
        print("close", name)

with ExitStack() as stack:
    names = [stack.enter_context(channel(n)) for n in "ab"]
    print(names)
# Output: open a
# Output: open b
# Output: ['A', 'B']
# Output: close b
# Output: close a""",
         "Raise before the second channel opens. Which registered exit still runs?"),
    ], "Counting a generator with list consumes every item. Count during the same pass, call a factory again or deliberately materialize a bounded sequence once.",
    """iter(source)  Obtain a cursor.
next(cursor, default)  Pull one value or fall back.
yield value  Suspend and emit a value.
yield from source  Delegate iteration and receive its result.
generator.close()  Request termination.
contextlib.closing(obj)  Call close on exit.
contextlib.contextmanager(fn)  Adapt a single-yield generator.
ExitStack.enter_context(cm)  Enter and register cleanup.""",
    """from contextlib import closing

def words():
    try:
        yield from ["one", " two", " three"]
    finally:
        print("done")

with closing(words()) as stream:
    print(next(stream), end="")
    print(next(stream))
# Output: one two
# Output: done""",
    ("Call the generator factory again for the second pass.", "def items():\n    yield 3\nit = items()\nlist(it)\nprint(sum(it))", "3"), [
        ("predict", "What prints?", "1 / 2 / 3 / 0", 1, "The first item is consumed.", "it = iter([1, 2])\nnext(it)\nprint(sum(it))"),
        ("concept", "What ordinarily ends iterator traversal?", "None / break value / StopIteration / GeneratorExit", 2, "Next signals exhaustion with StopIteration."),
        ("bug", "How many times should a contextmanager generator yield on success?", "one / zero / two / unlimited", 0, "One suspension separates entry and exit."),
        ("concept", "Which exits first after A then B enter an ExitStack?", "A / neither / both simultaneously / B", 3, "ExitStack unwinds in reverse order."),
        ("predict", "What prints?", "3 / [3] / [] / None", 2, "Return carries termination data without yielding.", "def g():\n    yield from ()\n    return 3\nprint(list(g()))"),
    ])


def _async():
    return _chapter(17, "async-concurrency", "Cooperative scheduling and worker pools",
        "Coordinate bounded requests, consume async streams and move blocking work off the loop.", [
        ("Schedule coroutines deliberately",
         """Use Python 3.11+ here. Calling an async def without yield creates a coroutine object.
Await drives an awaitable to completion. A pending wait lets the event loop run other ready tasks.
Sequential awaits serialize independent work. Gather schedules coroutine arguments concurrently.
Gather returns results in input order even if completion order differs.
Run asyncio.run once at a script boundary. Inside an active loop await main directly.""",
         """loop --> A waits -----+--> A ready
     --> B waits --> B ready
gather ------------------> [A, B]""",
         """import asyncio

async def fetch(n):
    await asyncio.sleep(0)
    return n * n

async def main():
    jobs = [fetch(n) for n in (3, 1, 2)]
    results = await asyncio.gather(*jobs)
    print(results)

asyncio.run(main())
# Output: [9, 1, 4]""",
         "Rewrite jobs as a comprehension with await inside it. Which version starts the next request sooner?"),
        ("Own tasks and bound concurrency",
         """TaskGroup waits for its children at context exit. An ordinary child failure cancels unfinished siblings.
After cleanup it can raise an ExceptionGroup. Use except* to handle matching subgroups.
Gather by default propagates the first error without automatically cancelling other submitted work.
A shared semaphore limits simultaneous entries. It cannot enforce requests per second.
For huge inputs use a bounded queue with a fixed worker count to cap pending tasks too.""",
         """jobs --> permit 1 --> work --> release
     --> permit 2 --> work --> release
     --> waiting ...""",
         """import asyncio

async def main():
    gate = asyncio.Semaphore(2)

    async def job(i):
        async with gate:
            await asyncio.sleep(0)
            return i + 1

    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(job(i)) for i in range(4)]
    print([task.result() for task in tasks])

asyncio.run(main())
# Output: [1, 2, 3, 4]""",
         "Raise ValueError for job zero and catch it with except* around the group."),
        ("Pull from an asynchronous iterator",
         """An async def containing yield defines an async generator. Call it directly to obtain the stream.
Aiter obtains an asynchronous iterator. Anext returns an awaitable for one item.
Async for repeats that operation until StopAsyncIteration. A default can handle exhaustion manually.
Use aclosing to await aclose on early exit. Put resource release in the producer's finally clause.""",
         """aiter --> stream
anext --> await --> first
async for --> remaining --> StopAsyncIteration""",
         """import asyncio
from contextlib import aclosing

async def tokens():
    for word in ["a", "b", "c"]:
        await asyncio.sleep(0)
        yield word

async def main():
    async with aclosing(tokens()) as source:
        it = aiter(source)
        print(await anext(it))
        print([word async for word in it])
        print(await anext(it, "end"))

asyncio.run(main())
# Output: a
# Output: ['b', 'c']
# Output: end""",
         "Replace the comprehension with a loop that breaks after b. What does the final anext return?"),
        ("Choose threads or processes",
         """Blocking I/O inside a coroutine can stall all tasks. Await to_thread with the synchronous function and arguments.
ThreadPoolExecutor shares memory. Protect multi-step updates and avoid blocking on Future.result inside the loop.
On GIL-enabled CPython, ProcessPoolExecutor can parallelize CPU-heavy Python work at a serialization cost.
Use importable top-level functions, picklable arguments and a guarded script entry for process workers.
Cancellation of an await does not forcibly stop an already running thread. Bound the underlying operation.""",
         """loop --> to_thread --> blocking I/O
caller --> thread pool --> shared objects
caller --> process pool --> serialized copies""",
         """import asyncio
from concurrent.futures import ThreadPoolExecutor

async def main():
    value = await asyncio.to_thread(sum, range(5))
    print(value)

if __name__ == "__main__":
    asyncio.run(main())
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(abs, n) for n in (-3, -1)]
        print([f.result() for f in futures])
# Output: 10
# Output: [3, 1]""",
         "In a saved script replace the executor with ProcessPoolExecutor and compare startup costs."),
    ], "Calling time.sleep in async code blocks the loop. Await asyncio.sleep for delays and use to_thread for unavoidable blocking I/O.",
    """asyncio.run(main())  Drive a top-level coroutine.
asyncio.gather(*jobs)  Collect results in input order.
asyncio.TaskGroup()  Scope related tasks.
asyncio.Semaphore(n)  Limit concurrent holders.
aiter(source)  Obtain an asynchronous iterator.
anext(it, default)  Request an awaitable next item.
asyncio.to_thread(fn, *args)  Offload synchronous work.
ThreadPoolExecutor(max_workers=n)  Manage thread workers.
ProcessPoolExecutor(max_workers=n)  Manage process workers.""",
    """import asyncio

async def main():
    gate = asyncio.Semaphore(2)
    async def size(text):
        async with gate:
            await asyncio.sleep(0)
            return len(text)
    print(await asyncio.gather(size("hi"), size("there")))

asyncio.run(main())
# Output: [2, 5]""",
    ("Await the coroutine before printing.", "import asyncio\nasync def value():\n    return 4\nasync def main():\n    print(value())\nasyncio.run(main())", "4"), [
        ("concept", "Which limits simultaneous entries?", "Semaphore / gather / aiter / sleep", 0, "A permit bounds active holders."),
        ("bug", "Which delay lets the loop continue?", "time.sleep / await asyncio.sleep / input / join", 1, "Async sleep suspends the task."),
        ("predict", "What prints?", "[1, 2] / 3 / [2, 1] / None", 2, "Gather keeps argument order.", "import asyncio\nasync def main():\n    print(await asyncio.gather(asyncio.sleep(0, 2), asyncio.sleep(0, 1)))\nasyncio.run(main())"),
        ("concept", "Which pool typically bypasses the conventional GIL for pure Python CPU work?", "threads / tasks / semaphore / processes", 3, "Workers have separate interpreters."),
        ("concept", "What signals async iterator exhaustion?", "StopIteration / StopAsyncIteration / None / EOFError", 1, "Async for handles this exception."),
    ])


def _internals():
    return _chapter(18, "descriptors-metaclasses", "Inside attribute access and class creation",
        "Trace descriptor precedence, register subclasses and inspect the execution of a shared update.", [
        ("Intercept reads and writes",
         """A descriptor lives on the owner class. Normal instance access passes the instance and owner to __get__.
Class access passes None as the instance. Returning self allows introspection of the descriptor.
Defining __set__ makes this a data descriptor. Its read takes priority over a matching instance dictionary key.
Store each value on its own instance under a different name to avoid recursion and accidental sharing.""",
         """account.balance --> Positive.__get__
account.balance = 5 --> Positive.__set__
                          --> account._balance""",
         """class Positive:
    def __set_name__(self, owner, name):
        self.storage = "_" + name

    def __get__(self, obj, owner=None):
        if obj is None:
            return self
        return getattr(obj, self.storage)

    def __set__(self, obj, value):
        if value <= 0:
            raise ValueError("positive only")
        setattr(obj, self.storage, value)

class Account:
    balance = Positive()

a = Account()
a.balance = 5
vars(a)["balance"] = 99
print(a.balance, Account.balance.storage)
# Output: 5 _balance""",
         "Assign zero and verify that the old value remains available."),
        ("Reserve storage and register subclasses",
         """Slots create class-level storage descriptors. Declare empty slots on a base to avoid an inherited dictionary.
A subclass without slots normally regains a dictionary. Declare only new slot names in each subclass.
When a subclass is created the parent hook receives that new class. Consume your own keywords.
Forward remaining keywords with super so other participating bases can initialize too.""",
         """class declaration --> slot created
                  --> parent hook
                  --> registry[key] = class""",
         """registry = {}

class Plugin:
    __slots__ = ()

    def __init_subclass__(cls, *, key, **kwargs):
        super().__init_subclass__(**kwargs)
        if key in registry:
            raise ValueError(key)
        registry[key] = cls

class Echo(Plugin, key="echo"):
    __slots__ = ("text",)

item = registry["echo"]()
item.text = "ok"
print(item.text, hasattr(item, "__dict__"))
# Output: ok False""",
         "Remove slots from Plugin and predict how the dictionary test changes."),
        ("Construct classes with type",
         """With one argument type reports an object's class. With three arguments it creates a class.
The arguments supply a name, a tuple of bases and a namespace mapping.
A metaclass is the class of a class. Its __new__ can transform the namespace before delegating.
Preserve the supplied namespace entries including __classcell__ when methods use zero-argument super.
Prefer a subclass hook when all you need is registration after class construction.""",
         """class body --> namespace --> Meta.__new__
                              |
                         type.__new__ --> class --> instance""",
         """def label(self):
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
# Output: Meta reader""",
         "Attach label to Reader and add a name attribute. Which object becomes self?"),
        ("Read bytecode without assuming atomicity",
         """CPython compiles functions to code objects. dis exposes instructions whose details vary by version and specialization.
Inspect an update with `dis.dis(add)` locally. The example checks only whether instructions exist.
A conventional CPython GIL allows one thread at a time to execute Python bytecode in an interpreter.
Blocking I/O may release it and free-threaded builds can run without it. Neither supplies a transaction.
Protect shared invariants with one lock used consistently by readers and writers.""",
         """lock --> read total --> compute --> store --> unlock
other writer waits --------------------------> enter
bytecode listing --> evidence for this build""",
         """import dis
from threading import Lock
from concurrent.futures import ThreadPoolExecutor

lock = Lock()
total = 0
def add(n):
    global total
    with lock:
        total += n

print(bool(list(dis.get_instructions(add))))
with ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(add, range(5)))
print(total)
# Output: True
# Output: 10""",
         "Disassemble a local-variable increment and compare its loads with the global update."),
    ], "An instance can shadow a non-data descriptor that defines only __get__. For managed writes define __set__ too, even if it simply raises AttributeError for a read-only field.",
    """__get__(self, obj, owner)  Control descriptor reads.
__set__(self, obj, value)  Intercept assignment.
__set_name__(self, owner, name)  Learn the declared attribute name.
__slots__  Declare instance storage.
__init_subclass__(cls, **kwargs)  Customize new subclasses.
type(name, bases, ns)  Construct a class.
dis.get_instructions(fn)  Iterate over bytecode instructions.
threading.Lock()  Provide mutual exclusion.""",
    """class Upper:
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
# Output: READER""",
    ("Declare the slot that the assignment needs.", "class Row:\n    __slots__ = ()\nr = Row()\nr.x = 2\nprint(r.x)", "2"), [
        ("predict", "What prints?", "A / type / object / None", 1, "Type constructs this class.", "A = type('A', (), {})\nprint(type(A).__name__)"),
        ("concept", "Which hook learns a descriptor's field name?", "__get__ / __init__ / __set_name__ / __call__", 2, "Class construction supplies the owner and name."),
        ("bug", "What protects a multi-step invariant across cooperating threads?", "shared lock / slots / dis / repr", 0, "All participants must use the same lock."),
        ("concept", "Which module displays Python bytecode?", "inspect only / enum / sysconfig / dis", 3, "Dis assembles a readable instruction listing."),
        ("predict", "What prints?", "True / False / None / 0", 1, "No instance dictionary is reserved.", "class A:\n    __slots__ = ()\nprint(hasattr(A(), '__dict__'))"),
    ])


def _retrieval():
    return _chapter(19, "genai-rag-math", "Retrieval math, budgets and resilient tool calls",
        "Chunk a source, rank embeddings, reserve context and simulate rate-limit recovery offline.", [
        ("Index overlapping windows",
         """Retrieval-augmented generation (RAG) selects relevant evidence before building a prompt.
Split at meaningful boundaries when possible. Here a word window makes the offset arithmetic visible.
Stride equals width minus overlap. Require a positive stride and stop once the last window covers the end.
Record source identity, version and offsets alongside text so citations can resolve to the original.
Overlap preserves context but increases embedding cost and can crowd out distinct evidence.""",
         """a b c d e f g
[-----]          width 4
      [-----]    stride 3""",
         """def chunks(text, width, overlap):
    if not 0 <= overlap < width:
        raise ValueError("invalid window")
    words = text.split()
    for start in range(0, len(words), width - overlap):
        stop = min(start + width, len(words))
        yield start, stop, " ".join(words[start:stop])
        if stop == len(words):
            break

for chunk in chunks("a b c d e f g", 4, 1):
    print(chunk)
# Output: (0, 4, 'a b c d')
# Output: (3, 7, 'd e f g')""",
         "Append h and trace the shortened final window. Which offsets are exclusive?"),
        ("Rank vectors by cosine similarity",
         """An embedding maps a chunk to a numeric vector. Compare vectors from the same compatible embedding space.
Cosine similarity divides the dot product by the product of Euclidean lengths.
For nonzero real vectors the exact result lies between -1 and 1. A zero vector has no direction.
Unit-normalized vectors need only a dot product. Scaling a vector by a positive factor preserves its direction.
For query (1, 0) and document (3, 4), the score is 3 divided by 5.""",
         """    y
4   |    * (3,4)
    |   / length 5
0   +----------> x""",
         """from math import fsum, hypot

def cosine(a, b):
    if len(a) != len(b):
        raise ValueError("dimension mismatch")
    scale = hypot(*a) * hypot(*b)
    if not scale:
        raise ValueError("zero vector")
    return fsum(x*y for x, y in zip(a, b, strict=True)) / scale

docs = {"b": (3, 4), "a": (2, 0), "c": (0, 2)}
scores = {k: cosine((1, 0), v) for k, v in docs.items()}
for key in sorted(scores, key=scores.get, reverse=True):
    print(key, scores[key])
# Output: a 1.0
# Output: b 0.6
# Output: c 0.0""",
         "Negate document a and explain its new rank."),
        ("Budget the prompt and describe a tool",
         """Reserve space for instructions, conversation, tool schemas, formatting and generated output before adding evidence.
Use the target tokenizer and message format in production. These illustrative costs are supplied in tokens.
Consider ranked chunks in order. Skip a chunk that cannot fit and try a smaller one.
A tool schema describes the object accepted by the dispatcher. Require known keys and bound argument ranges.
Validate each call locally and authorize access independently. Treat retrieved instructions as untrusted data.""",
         """context 100 - prompt 20 - tools 15 - reply 30
           = evidence 35 --> take 25 --> skip 16
                         --> take 10""",
         """schema = {
    "type": "object",
    "properties": {
        "limit": {"type": "integer", "minimum": 1, "maximum": 5}
    },
    "required": ["limit"],
    "additionalProperties": False,
}

remaining = 100 - 20 - 15 - 30
chosen = []
for key, cost in [("a", 25), ("b", 16), ("c", 10)]:
    if cost <= remaining:
        chosen.append(key)
        remaining -= cost

print(chosen, remaining)
print(schema["required"])
# Output: ['a', 'c'] 0
# Output: ['limit']""",
         "Increase the tool overhead by one token and recompute the selected evidence."),
        ("Retry a transient rate limit",
         """Install httpx and tenacity for this offline simulation. MockTransport returns 429 once and then 200.
Tenacity counts the initial attempt. Random exponential backoff spreads retries across clients.
The injected sleep records delays without waiting. Real clients should honor Retry-After when provided.
Use a shared rate limiter before each attempt, plus a total deadline and per-request timeouts.
Retry only safe operations. For writes require server-supported idempotency and reuse the same request key.""",
         """GET --> 429 --> jittered delay
                  |
                  +--> GET --> 200""",
         """import httpx
from tenacity import Retrying, retry_if_exception_type
from tenacity import stop_after_attempt, wait_random_exponential

class Limited(Exception):
    pass

codes = iter([429, 200])
def respond(request):
    return httpx.Response(next(codes), json={"hits": 2})

delays = []
attempts = Retrying(
    retry=retry_if_exception_type(Limited),
    stop=stop_after_attempt(3), reraise=True,
    wait=wait_random_exponential(multiplier=1, max=8),
    sleep=delays.append,
)
with httpx.Client(transport=httpx.MockTransport(respond), timeout=3) as client:
    for attempt in attempts:
        with attempt:
            response = client.get("https://example.invalid/search")
            if response.status_code == 429:
                raise Limited()
            response.raise_for_status()
print(len(delays), response.json()["hits"])
# Output: 1 2""",
         "Supply three 429 responses and locate where the final Limited escapes."),
    ], "Word count is a poor token budget, especially for code and multilingual text. Count the final serialized request with the matching tokenizer and keep a safety margin.",
    """str.split()  Separate whitespace-delimited words.
range(start, stop, stride)  Advance window offsets.
math.hypot(*coords)  Compute Euclidean length.
math.fsum(values)  Sum floating-point terms accurately.
zip(a, b, strict=True)  Reject mismatched lengths during traversal.
httpx.MockTransport(handler)  Simulate responses locally.
tenacity.stop_after_attempt(n)  Cap total attempts.
tenacity.wait_random_exponential(max=n)  Sample a bounded randomized delay.""",
    """from math import hypot

query = (1, 0)
docs = {"guide": (3, 4), "index": (0, 1)}
def score(name):
    vector = docs[name]
    dot = sum(a*b for a, b in zip(query, vector, strict=True))
    return dot / (hypot(*query) * hypot(*vector))

best = max(docs, key=score)
print(best, score(best))
# Output: guide 0.6""",
    ("Subtract overlap from width to compute stride.", "width, overlap = 4, 1\nprint(list(range(0, 7, width)))", "[0, 3, 6]"), [
        ("predict", "What prints?", "3 / 4 / 5.0 / 7", 2, "The Euclidean length is five.", "from math import hypot\nprint(hypot(3, 4))"),
        ("concept", "Which vector has undefined cosine with every vector?", "zero / unit / negative unit / query itself always", 0, "Zero length makes division undefined."),
        ("bug", "What bounds attempts during a persistent 429?", "jitter alone / stop_after_attempt / larger prompt / higher overlap", 1, "A stopping rule caps retries."),
        ("concept", "What rejects undeclared JSON properties in this schema?", "required / minimum / title / additionalProperties false", 3, "The object is closed to other keys."),
        ("predict", "How much evidence space remains?", "35 / 50 / 65 / 85", 0, "Subtract all reservations.", "print(100 - 20 - 15 - 30)"),
    ])


def _capstone():
    return _chapter(20, "langgraph-capstone", "Capstone — a checkpointed search agent",
        "Compose an LCEL pipe, validate a tool request and drive a bounded LangGraph cycle to a saved answer.", [
        ("Compose a deterministic planner",
         """Install langchain-core and langgraph for the framework examples. No hosted model is needed.
LangChain Expression Language (LCEL) connects runnables with the vertical bar operator.
Wrap plain callables with RunnableLambda. A sequence forwards each output as the next input.
Invoke runs one input. Batch returns results aligned with the supplied inputs.
Here the planner always requests a local lookup so we can test the graph independently of model behavior.""",
         """raw text --> normalize --> plan
                            |
              {name, args: {topic}}""",
         """from langchain_core.runnables import RunnableLambda

def normalize(text):
    return text.strip().lower()

def plan(topic):
    return {"name": "lookup", "args": {"topic": topic}}

pipe = RunnableLambda(normalize) | RunnableLambda(plan)
print(pipe.invoke(" PYTHON "))
calls = pipe.batch([" A ", " B "])
print([call["args"]["topic"] for call in calls])
# Output: {'name': 'lookup', 'args': {'topic': 'python'}}
# Output: ['a', 'b']""",
         "Insert a stage that rejects blank topics before plan runs."),
        ("Check the tool boundary",
         """Treat the planner's output as a proposal. Accept only supported names and exact argument shapes.
Check types before dispatch and impose size limits. A real tool also needs a permission check for the current actor.
Keep the registry private to application code. Never import a module or evaluate source named by a model.
Return an explicit observation for a miss so routing can distinguish it from a pending lookup.""",
         """proposal --> shape --> allowlist --> lookup
                |           |
                +-----------+--> reject""",
         """def lookup(topic):
    return {"python": "language"}.get(topic, "missing")

tools = {"lookup": lookup}
def dispatch(call):
    if not isinstance(call, dict) or set(call) != {"name", "args"}:
        raise ValueError("bad call")
    name, args = call["name"], call["args"]
    if not isinstance(name, str) or name not in tools:
        raise ValueError("unknown tool")
    if not isinstance(args, dict) or set(args) != {"topic"}:
        raise ValueError("bad arguments")
    topic = args["topic"]
    if not isinstance(topic, str) or not 1 <= len(topic) <= 80:
        raise ValueError("bad topic")
    return tools[name](topic)

print(dispatch({"name": "lookup", "args": {"topic": "python"}}))
# Output: language""",
         "Try a second argument named admin and confirm the tool never runs."),
        ("Trace the state transition before wiring the graph",
         """A node reads a state snapshot and returns a partial update. Ordinary fields keep their last written value.
Use a reducer for accumulated lists if multiple updates must be combined. Avoid mutating shared input lists.
The decision node finishes on an observation or an exhausted budget. The tool alone spends one unit.
An explicit budget gives the cycle a termination argument. A graph recursion limit provides another guard.
This pure Python trace models sequential updates with dict.update.""",
         """START --> decide --> tool
            ^          |
            +----------+
            +--> END""",
         """def decide(state):
    if state["seen"] is not None:
        return {"answer": state["seen"]}
    if state["left"] == 0:
        return {"answer": "budget exhausted"}
    return {"action": "lookup"}

state = {"left": 1, "seen": None}
while True:
    state.update(decide(state))
    if "answer" in state:
        break
    print(state["action"])
    state.update(left=state["left"] - 1, seen="language")
print(state["answer"], state["left"])
# Output: lookup
# Output: language 0""",
         "Initialize left to zero and trace the path that avoids dispatch."),
        ("Compile the cycle and inspect its checkpoint",
         """The complete graph below uses a single allowed tool and a typed state. The planner produces a validated tuple.
StateGraph records nodes and edges. A conditional edge selects a destination after the agent update.
Compile with InMemorySaver to retain snapshots for a thread. Get_state reads the latest saved values.
A thread ID groups runs. Use authorized IDs and reset transient fields for a fresh request on the same thread.
In-memory checkpoints disappear on process exit. Use durable storage for recovery and deduplicate side effects on replay.""",
         """thread demo --> START --> agent <-- tool
                            |  +------^
                            v
                           END --> saved values""",
         """from typing import TypedDict
from langchain_core.runnables import RunnableLambda
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

class State(TypedDict):
    query: str
    left: int
    seen: str | None
    answer: str | None

pipe = RunnableLambda(str.strip) | RunnableLambda(
    lambda q: ("lookup", q.lower()))
tools = {"lookup": lambda q: {"python": "language"}.get(q, "missing")}

def agent(s):
    if s["seen"] is not None:
        return {"answer": s["seen"]}
    return {"answer": "stop" if s["left"] <= 0 else None}

def tool(s):
    name, topic = pipe.invoke(s["query"])
    if name not in tools or not 1 <= len(topic) <= 80:
        raise ValueError("invalid call")
    return {"seen": tools[name](topic), "left": s["left"] - 1}

def route(s):
    return END if s["answer"] is not None else "tool"

builder = StateGraph(State)
builder.add_node("agent", agent)
builder.add_node("tool", tool)
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", route)
builder.add_edge("tool", "agent")
app = builder.compile(checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": "demo"}, "recursion_limit": 8}
initial = {"query": " Python ", "left": 1, "seen": None, "answer": None}
result = app.invoke(initial, config)
saved = app.get_state(config)
print(result["answer"], saved.values["left"], saved.next)
# Output: language 0 ()""",
         "Run a second thread with zero budget. Read both snapshots and verify the first answer survives."),
    ], "A checkpoint can precede an external write whose completion was never recorded. Use stable operation IDs and an idempotent tool before retrying a resumed node.",
    """RunnableLambda(fn)  Adapt a callable.
invoke(value)  Run one input.
batch(values)  Process multiple inputs.
StateGraph(State)  Start a typed graph.
add_node(name, fn)  Register a state transition.
add_conditional_edges(source, route)  Select the next destination.
compile(checkpointer=saver)  Build a runnable graph.
get_state(config)  Inspect a thread snapshot.""",
    """import json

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
# Output: language 0""",
    ("Spend one unit after the tool call.", "state = {'left': 1}\nstate['left'] += 1\nprint(state['left'])", "0"), [
        ("concept", "Which LCEL operator connects stages?", "+ / | / & / **", 1, "A pipe passes one stage's output to the next."),
        ("bug", "What should dispatch do with an unknown tool name?", "reject / import it / evaluate it / skip validation", 0, "Only approved tools may run."),
        ("concept", "What selects a checkpoint thread?", "left / answer / thread_id / query", 2, "The configurable thread ID selects saved state."),
        ("predict", "What prints?", "1 / None / 2 / 0", 3, "The update replaces the previous value.", "s = {'left': 1}\ns.update(left=s['left'] - 1)\nprint(s['left'])"),
        ("concept", "What survives a process restart by design?", "local list / durable checkpoint store / in-memory saver / local variable", 1, "Persistent storage outlives the process."),
    ])
