"""Offline Python 3.10+ bootcamp and core data model."""


def _chapter(number, slug, title, summary, sections, trap, reference, starter, drill, questions):
    key = f"py-{number:02}-{slug}"
    phase = int(number > 4)
    builtins = []
    for line in reference.strip().splitlines():
        signature, meaning = line.split("  ", 1)
        builtins.append(dict(name=signature.split("(")[0], signature=signature, summary=meaning))

    parts = []
    for index, (heading, prose, diagram, first, second, experiment) in enumerate(sections, 1):
        parts.extend([
            f"### {index}. {heading}", "", prose, "",
            "```text", diagram, "```", "",
            "```python", first, "```", "",
            "```python", second, "```", "",
            f"**Try it.** {experiment}", "",
        ])
        if index == 2:
            parts.extend(["> **Famous Trap + Official Fix**", f"> {trap}", ""])
    parts.extend(["**Quick reference**", "", "| Call | What to expect |", "| --- | --- |"])
    parts.extend(f"| `{item['signature']}` | {item['summary']} |" for item in builtins)
    prompt, broken, expected = drill
    parts.extend(["", "**Practice program**", "", "```python", starter, "```",
                  "", "**Repair exercise**", "", prompt, "", "```python", broken, "```",
                  "", "Expected stdout", "", "```text", expected, "```"])
    quiz = []
    for i, (kind, question, choices, answer, reason, *snippet) in enumerate(questions, 1):
        item = dict(id=f"{key}-q{i}", kind=kind, question=question,
                    options=choices.split(" / "), answer=answer, explanation=reason)
        if snippet:
            item["code"] = snippet[0]
        quiz.append(item)
    return dict(
        id=key, order=number, module=number, language="python", phase=phase,
        phase_title=("Phase 0 · Complete Syntax Bootcamp", "Phase 1 · Data Model & Core Built-ins")[phase],
        day=1 if number <= 7 else 2, sprint_minutes=30, title=title, summary=summary,
        body_md="\n".join(parts), builtins=builtins, starter=starter + "\n",
        syntax_drill=dict(prompt=prompt, broken_code=broken + "\n", expected_stdout=expected + "\n"),
        quiz=quiz,
    )


def lessons():
    return [
        _chapter(1, "syntax-vars", "First lines, indentation, literals and assignment",
                 "Read a script from the first character and unpack a model response into useful names.", [
            ("Read a logical line",
             """Save a file as `hello.py` and run `python3 hello.py`. A script needs an explicit call to display a value.
A newline normally ends a statement. Inside paired brackets the expression can span physical lines.
A colon opens an indented suite after a header such as `if True`. Use four spaces per level.
A dedent returns to the enclosing suite. Mixing tabs and spaces can make indentation ambiguous.""",
             """script --> header
           +--> indented statement
       <-- dedent resumes script""",
             """# A comment runs to the newline
if True:
    print("# inside quotes")
print("done")
# Output: # inside quotes
# Output: done""",
             """total = (
    20  # prompt
    + 5  # reply
)
print(total)
# Output: 25""",
             "Change True to False. Which print survives the dedent?"),
            ("Choose a literal",
             """Names are case sensitive. Start with a letter or underscore and add digits as needed. Avoid keywords such as `class`.
Single and double quotes both make text. Triple quotes allow literal newlines. A leading `r` preserves backslashes in paths.
A decimal point or exponent produces a float. The suffix `j` denotes an imaginary component.
Use brackets for lists, commas for tuples and braces for dictionaries or nonempty sets.""",
             """source --> value
'12'   --> text
12     --> integer
12.0   --> float""",
             """budget = 1_024
bits = 0b101
print(budget, bits, 0o10, 0xff)
# Output: 1024 5 8 255""",
             """record = {"active": True, "error": None}
tags = {"qa", "qa"}
print(record["active"], len(tags))
print(2e2, 3j, b"hi")
# Output: True 1
# Output: 200.0 3j b'hi'""",
             "Compare adding two quoted digits with adding two integers. Which operation joins text?"),
            ("Bind and unpack",
             """Evaluate the right side before assigning targets from left to right. A swap can therefore read both old values.
A sequence target consumes one item per name. Too many or too few raises ValueError.
One starred name per level gathers surplus items into a new list, even when empty.
An annotation like `count: int = 2` documents intent without enforcing it at runtime.""",
             """[role, a, b, end]
  |    +--+   |
  v      v    v
first   rest last""",
             """left, right = 3, 8
left, right = right, left
print(left, right)
# Output: 8 3""",
             """role, *tokens, stop = ["bot", 4, 8, "."]
count: int = len(tokens)
count += 1
print(role, tokens, stop, count)
# Output: bot [4, 8] . 3""",
             "Remove both numeric tokens. Predict the type and length of tokens."),
            ("Keep an intermediate result",
             """Plain `=` binds a target in a statement. An assignment expression `:=` also yields the bound value.
Use it when a test computes something the body needs. The target must be a simple name.
Parenthesize the binding before comparing it so the name receives the measurement.
When there is no reuse, a direct test is often clearer.""",
             """text --> len --> n
                 |
                 v
               n > 2 --> branch""",
             """text = "chat"
if (n := len(text)) > 2:
    print(n)
# Output: 4""",
             """text = "chat"
if n := len(text) > 2:
    print(n)
# Output: True""",
             "Use an empty string and print n after each conditional. Does binding depend on entering the block?"),
        ], "Chaining `a = b = []` shares one list. Use `a, b = [], []` for independent histories.",
        """print(*objects, sep=' ', end='\\n')  Display values with separators and a terminator.
len(obj)  Count items in a sized object.
type(obj)  Inspect the runtime class of a literal.
int(text, base=10)  Parse a string in the selected base.
str(obj)  Produce readable text.
list(iterable)  Collect items in order.
tuple(iterable)  Pack items into an immutable sequence.""",
        """reply = ("assistant", "hello", "world", "stop")
role, *words, status = reply
if (size := len(words)) > 0:
    print(role, size, status)
    print(*words)""",
        ("Capture all middle numbers in a list.", """a, mid, z = [1, 2, 3, 4]
print(mid)""", "[2, 3]"), [
            ("predict", "What prints?", "1 / 2 / 3 / NameError", 1, "The first target receives 2 and y receives the old x.", "x = 1\nx, y = 2, x\nprint(x)"),
            ("bug", "Which name starts illegally?", "_2 / item2 / 2items / Items", 2, "A digit cannot start an identifier."),
            ("concept", "What does a starred unpack target collect?", "list / tuple / set / string", 0, "Surplus items form a list."),
            ("predict", "What prints?", "4 / True / False / 0", 1, "Comparison binds more tightly than the walrus.", "print((n := 4 > 2))"),
            ("bug", "How do you end an indented suite?", "end / } / ; / dedent", 3, "Return to an outer indentation level."),
        ]),

        _chapter(2, "syntax-operators", "Operators, precedence and truth tests",
                 "Trace evaluation order from numeric expressions to short-circuit guards.", [
            ("Group before calculating",
             """Calls, indexing, slicing and attribute access bind tightly. Parentheses override the default grouping.
Power associates rightward. A leading minus on its left applies after exponentiation, while a negative exponent is legal.
Then come unary +, - and `~` (bit inversion), followed by *, @, /, // and %, then binary + and -.
The @ operator delegates matrix multiplication to supporting types. Plain lists do not implement it.""",
             """-2 ** 2 --> -(2 ** 2)
         --> -4
(-2)**2 --> 4""",
             """print(-2**2, 2**-1)
print(2**3**2)
# Output: -4 0.5
# Output: 512""",
             """a, b = -7, 3
print(a / b > -3)
print(a // b, a % b)
# Output: True
# Output: -3 2""",
             "Reconstruct a as (a // b) * b + a % b. Try a negative divisor."),
            ("Read integer flags",
             """Shifts << and >> come below addition, then bitwise AND (&), XOR (^), OR (|) in that order.
For integers a left shift by n multiplies by 2**n. Right shift floors division by that power.
Inversion follows the rule that complementing x gives -x-1. Mask to retain a fixed width.
Augmented forms `+= -= *= @= /= //= %= **= <<= >>= &= ^= |=` evaluate the target once and may mutate it.""",
             """read  001
write 010
OR    011 --> both permissions""",
             """read, write = 1, 2
flags = read | write
flags ^= write
print(flags & read)
# Output: 1""",
             """mask = 0b1111
print(~2 & mask)
print(3 << 2, 9 >> 1)
# Output: 13
# Output: 12 4""",
             "Clear read with `flags &= ~read`. Compare clearing twice with toggling twice."),
            ("Compare values and identities",
             """All comparisons share one level. Use < <= > >= to order compatible values and == != to compare contents.
Identity tests is and is not compare objects. Use is None for the missing-value singleton.
Membership in and not in examines dictionary keys, sequence items or substrings depending on the container.
A chain evaluates its middle expression once and skips later comparisons after failure.""",
             """0 <= score < 10
  | true --> score < 10
  | false --> stop""",
             """a = [2]
b = [2]
print(a == b, a is b)
print(2 in a, 2 in {\"x\": 2})
# Output: True False
# Output: True False""",
             """score = 9
print(0 <= score < 10)
print(score is not None)
# Output: True
# Output: True""",
             "Try score = 10. Explain why the right boundary is excluded."),
            ("Follow the selected operand",
             """Below comparisons come not, and, or, then conditional expressions, lambda and finally :=.
Zero, None, False and empty built-in containers are falsey. A nonempty string such as 'False' is truthy.
The and operator stops at the first falsey operand. The or operator stops at the first truthy one.
Otherwise each yields its final operand. Only not always produces a Boolean among these three.""",
             """items --> empty --> return items
      --> full  --> read items[0]""",
             """items = []
print(items and items[0])
print(not \"False\")
# Output: []
# Output: False""",
             """limit = 0
print(limit or 10)
print(10 if limit is None else limit)
# Output: 10
# Output: 0""",
             "Replace limit with None. Which expression preserves every supplied integer?"),
        ], "Using is for numbers can appear to work when objects are reused. Compare numeric values with ==.",
        """bool(x)  Apply the truth protocol.
pow(a, b)  Raise a to power b.
divmod(a, b)  Return floor quotient and remainder.
bin(n)  Display a binary integer with prefix.
abs(x)  Measure magnitude.
any(iterable)  Stop on a truthy item.
all(iterable)  Stop on a falsey item.""",
        """read, write = 1, 2
permissions = read | write
score = 7
allowed = bool(permissions & read) and 0 <= score < 10
print(allowed, score // 3, score % 3)""",
        ("Preserve zero and use 8 only for None.", "n = 0\nprint(n or 8)", "0"), [
            ("predict", "What prints?", "-9 / 9 / 6 / -6", 0, "Power groups before unary minus.", "print(-3**2)"),
            ("predict", "Which value prints?", "True / False / 7 / 0", 2, "Zero falls through to the right operand.", "print(0 or 7)"),
            ("concept", "Which tests identity?", "== / is / in / !=", 1, "is checks for one shared object."),
            ("bug", "Which guard avoids dividing by zero for integer d?", "1/d and d / d or 1/d / 1/d or d / d and 1/d", 3, "The and expression stops when d is zero."),
            ("predict", "What prints?", "-2 / -3 / 2 / 3", 1, "Floor rounds toward negative infinity.", "print(-5 // 2)"),
        ]),

        _chapter(3, "syntax-control", "Branches, loops and structural patterns",
                 "Route incoming events and distinguish a completed search from an early exit.", [
            ("Select one branch",
             """Python tests an if header first and visits elif headers in order until one succeeds.
The optional else catches all remaining cases. Put narrower overlapping tests first.
Indent the suite consistently. Use pass as a placeholder when a suite intentionally does nothing.
A conditional expression chooses one value. Only the selected expression runs.""",
             """n < 0 --> invalid
else n == 0 --> empty
else --> ready""",
             """n = 0
if n < 0:
    print(\"invalid\")
elif n == 0:
    print(\"empty\")
else:
    print(\"ready\")
# Output: empty""",
             """items = []
first = items[0] if items else \"missing\"
print(first)
# Output: missing""",
             "Replace elif with a separate if and try -1. Which header owns the else?"),
            ("Choose an iteration rule",
             """A for loop requests successive values from an iterable. A range excludes its stop value.
A while loop tests before every pass, including the first. Ensure some reachable step changes the condition.
Continue jumps to the next request or condition test. Update a manual counter before a possible continue.
The loop target remains bound after a nonempty for loop at module level.""",
             """test --> false --> leave
  | true
  v
body --> test""",
             """total = 0
for n in range(5):
    if n % 2:
        continue
    total += n
print(total)
# Output: 6""",
             """budget = 3
while budget > 0:
    budget -= 1
    if budget == 1:
        continue
    print(budget)
# Output: 2
# Output: 0""",
             "Start budget at zero. How many times does the body execute?"),
            ("Prove a search failed",
             """Break leaves the nearest loop. An else aligned with for runs when the iterator runs out.
For while, else runs when the condition becomes false. An empty search also completes normally.
An early return or uncaught exception leaves the construct without reaching its else.
Use this form when one matching item is enough and failure needs its own action.""",
             """candidate --> match --> break --> after
          --> miss  --> next
exhausted --> else  --> after""",
             """for word in [\"a\", \"ok\", \"b\"]:
    if len(word) == 2:
        print(word)
        break
else:
    print(\"missing\")
# Output: ok""",
             """for word in []:
    print(word)
    break
else:
    print(\"missing\")
# Output: missing""",
             "Remove break from the successful search. Why does missing now print too?"),
            ("Destructure an event in Python 3.10+",
             """Match evaluates the subject once. Cases try patterns in order and the first success with a passing guard wins.
A mapping pattern requires the listed keys and accepts extras. A sequence pattern can gather a starred tail.
An OR pattern uses | and its alternatives must bind the same names. A wildcard _ discards its subject.
A class pattern such as int(n) checks the type and captures the integer. Guards run after binding.""",
             """event --> shape matches?
          yes --> guard --> body
          no  --> next case""",
             """event = {\"kind\": \"text\", \"body\": \"Hi\", \"id\": 7}
match event:
    case {\"kind\": \"text\", \"body\": str(s)} if s:
        print(s)
    case _:
        print(\"skip\")
# Output: Hi""",
             """command = [\"add\", 3, 4]
match command:
    case [\"add\" | \"sum\", *values]:
        print(sum(values))
    case _:
        print(\"unknown\")
# Output: 7""",
             "Change the event body to an empty string. Which part rejects it?"),
        ], "A bare name in a case captures the subject. Quote a string literal or qualify a constant as Status.OK to compare it.",
        """range(start, stop, step=1)  Describe a half-open integer progression.
enumerate(iterable, start=0)  Pair a counter with each value.
len(obj)  Count elements for a branch.
sum(iterable, start=0)  Accumulate a numeric total.
isinstance(obj, classinfo)  Check a runtime type including subclasses.
next(iterator, default)  Supply a fallback on exhaustion.
iter(iterable)  Request an iterator.""",
        """events = [(\"debug\", 1), (\"text\", \"\"), (\"text\", \"ready\")]
for event in events:
    match event:
        case (\"text\", body) if body:
            print(body)
            break
else:
    print(\"no usable text\")""",
        ("Stop the search after printing the first hit.", "for n in [1, 2, 2]:\n    if n == 2:\n        print(n)\nelse:\n    print(\"miss\")", "2"), [
            ("concept", "What does continue skip?", "Entire function / Rest of this pass / Next two passes / Loop else", 1, "Control returns to the loop header."),
            ("predict", "What prints?", "0 / Nothing / done / Error", 2, "Empty iteration reaches else.", "for x in []:\n    break\nelse:\n    print('done')"),
            ("bug", "Which case compares with literal ok?", "case ok: / case _: / case value: / case 'ok':", 3, "Unqualified names capture and underscore ignores."),
            ("predict", "What prints?", "3 / 2 / 1 / 0", 0, "Only the false branch is evaluated.", "print(1/0 if False else 3)"),
            ("concept", "When is a case guard tested?", "Before matching / After pattern success / After every case / At import only", 1, "The guard can use captured values."),
        ]),

        _chapter(4, "syntax-functions-io", "Function signatures, calls and formatted I/O",
                 "Separate input conversion, calculation and display in a small cost reporter.", [
            ("Define a contract",
             """Executing def creates a function and binds its name. The indented body waits for a call.
Parameters are local names bound to arguments supplied by callers. A first string statement documents the function.
Return immediately sends one object back. Commas pack several results into a tuple.
A bare return or falling off the end produces None.""",
             """caller --> arguments --> locals
result <-- return <---- body""",
             """def share(total, n):
    \"Divide into shares and leftovers.\"
    return total // n, total % n

print(share(11, 4))
# Output: (2, 3)""",
             """def show(x):
    print(x)

print(show(5))
# Output: 5
# Output: None""",
             "Replace the inner print with return. Count visible lines."),
            ("Restrict argument binding",
             """Parameters before / require positions. Ordinary parameters accept a position or keyword.
After a bare * or *args, named parameters require keywords.
Defaults are evaluated when def runs. Omission reuses the stored object.""",
             """def fee(n, /, rate=2, *, tax=0)
        |       |        |
     position either   keyword""",
             """def fee(n, /, rate=2, *, tax=0):
    return n * rate + tax

print(fee(3), fee(3, tax=1))
# Output: 6 7""",
             """def log(x, history=None):
    if history is None:
        history = []
    history.append(x)
    return history

print(log(1), log(2))
# Output: [1] [2]""",
             "Pass one shared history to both calls. Why do both results show two entries?"),
            ("Collect and expand",
             """In a signature *args gathers extra positions into a tuple. **kwargs gathers remaining keywords into a dictionary.
At a call site * expands an iterable and ** expands a mapping with string keys.
Supplying two values for one ordinary parameter raises TypeError before the body starts.""",
             """call *[1, 2] --> 1, 2
def  *args   --> (1, 2)""",
             """def report(*samples, **opts):
    print(sum(samples), opts.get(\"unit\", \"s\"))

report(*[2, 3], **{\"unit\": \"ms\"})
# Output: 5 ms""",
             """def label(prefix, *words, sep=\"-\"):
    return prefix + sep.join(words)

print(label(\"#\", \"a\", \"b\", sep=\"/\"))
# Output: #a/b""",
             "Call report without arguments. What total and unit appear?"),
            ("Read and display",
             """The call input(\"Count? \") writes a prompt and reads text without the final newline. End of input raises EOFError.
Simulate returned text here. Invalid integer text raises ValueError during conversion.
Inside f-strings !r requests repr. After a colon specify fill, alignment, sign, width, grouping, precision and type as needed.
Double literal braces. Print joins objects with sep and writes end after the last.""",
             """\"12\" --> int --> 12
12 * rate --> formatted amount""",
             """raw = \"12\"
n = int(raw)
print(f\"{n:04d}\", f\"{n * 1.25:,.2f}\", sep=\" | \")
# Output: 0012 | 15.00""",
             """name = \"qa\"
print(f\"{{{name:*>5}}}\", end=\" \")
print(f\"{0.875:.1%} {name!r}\")
# Output: {***qa} 87.5% 'qa'""",
             "Change > to <. Where do the stars move?"),
        ], "A default history=[] persists between calls. Allocate inside the function when history is None to preserve caller-supplied empty lists.",
        """input(prompt='')  Read one line as text.
print(*objects, sep=' ', end='\\n')  Write objects to a stream.
format(value, spec='')  Apply a format specification.
repr(obj)  Get the representation used by !r.
int(text)  Parse decimal input.
float(text)  Parse a floating-point value.
callable(obj)  Check whether an object appears callable.""",
        """def invoice(count, /, *extras, rate=0.25):
    return count * rate + sum(extras)


raw = \"12\"
amount = invoice(int(raw), 1, 2, rate=0.5)
print(f\"Total {amount:.2f}\")""",
        ("Pass rate by keyword.", "def fee(n, *, rate):\n    return n * rate\nprint(fee(2, 3))", "6"), [
            ("concept", "What holds *args?", "dict / tuple / list / set", 1, "Extra positions arrive as a tuple."),
            ("bug", "Which call respects def f(x, /, *, y)?", "f(x=1,y=2) / f(1,2) / f(1,y=2) / f(y=2)", 2, "x requires a position and y requires a keyword."),
            ("predict", "What prints?", "03 / 3.0 / 3 / None", 0, "Zero padding fills width two.", "print(f'{3:02d}')"),
            ("concept", "When is a default evaluated?", "Each call / First use / On return / When def runs", 3, "The function keeps the resulting object."),
            ("predict", "What prints?", "0 / None / False / Error", 1, "A bare return supplies None.", "def f():\n    return\nprint(f())"),
        ]),

        _chapter(5, "data-model", "Sticky-note references and the Python data model",
                 "Draw object graphs and choose identity, equality or type checks for each decision.", [
            ("Move a sticky note",
             """Imagine each name as a sticky note attached to an object. Assignment moves the note after evaluating the right side.
Two names pointing at the same object are aliases. Mutation changes what both paths see.
Rebinding one name leaves the other path intact. Deleting a name removes that binding.""",
             """a --> [1] <-- b
append --> [1, 2]
rebind b --> [9]""",
             """a = [1]
b = a
b.append(2)
print(a, a is b)
# Output: [1, 2] True""",
             """a = [1]
b = a
b = b + [2]
print(a, b)
# Output: [1] [1, 2]""",
             "Replace b = b + [2] with b += [2]. List addition in place preserves the shared object."),
            ("Track identity across time",
             """An object's id is unique among simultaneously living objects and stable throughout its lifetime.
Python may reuse an ID after the original dies. Keep both objects alive when comparing IDs.
Equality follows type-specific rules. Lists compare corresponding elements, even for distinct containers.""",
             """a --> [1]    id A
b --> [1]    id B
contents equal, A != B""",
             """a = [1]
b = a.copy()
print(a == b, id(a) == id(b))
# Output: True False""",
             """a = []
before = id(a)
a.extend([4, 5])
print(before == id(a))
# Output: True""",
             "Copy a nested list and compare the identities of its first children."),
            ("Distinguish absence from type",
             """Use is None for absence. Truth testing also treats zero and empty containers as false.
Type returns the concrete class. Isinstance accepts subclasses and a tuple of possible classes.
Issubclass asks about classes directly. Booleans inherit integer behavior, which matters when validating counts.""",
             """object
  ^
 int
  ^
 bool""",
             """for x in [None, 0, \"\"]:
    print(x is None, bool(x))
# Output: True False
# Output: False False
# Output: False False""",
             """print(type(True) is int)
print(isinstance(True, (int, float)))
print(issubclass(bool, int))
# Output: False
# Output: True
# Output: True""",
             "Write a predicate accepting integer subclasses except bool. Test it with False and 0."),
            ("Choose a representation and a key",
             """Str favors readable output. Repr often reveals quotes and escapes, useful when inspecting invisible whitespace.
A hashable object must keep its hash stable. Equal hashable objects must hash equally.
Distinct objects can collide, so equality still matters. A tuple containing a list cannot be hashed.
Text hashes may vary across processes. Store the original key for future runs.""",
             """key --> hash --> candidate slots
                 |
                 +--> equality check""",
             """s = \"a\\nb\"
print(str(s))
print(repr(s))
# Output: a
# Output: b
# Output: 'a\\nb'""",
             """key = (\"model\", 1)
other = (\"model\", True)
print(key == other)
print(hash(key) == hash(other))
# Output: True
# Output: True""",
             "Use repr on a string ending in a tab. Which characters reveal it?"),
        ], "A mutator such as list.append returns None. Call it on its own line so the original name still points to the list.",
        """id(obj)  Inspect identity during the object lifetime.
type(obj)  Read the concrete class.
isinstance(obj, classinfo)  Include instances of derived classes.
issubclass(cls, classinfo)  Check inheritance or the same class.
hash(obj)  Obtain a hash integer for a hashable object.
str(obj)  Request human-readable text.
repr(obj)  Request a diagnostic representation.
bool(obj)  Apply truth testing.""",
        """history = [\"hello\"]
alias = history
snapshot = history.copy()
alias.append(\"reply\")
print(history is alias, snapshot == history)
print(repr(snapshot))""",
        ("Append without losing the list.", "xs = [1]\nxs = xs.append(2)\nprint(xs)", "[1, 2]"), [
            ("predict", "What prints?", "True / False / 1 / Error", 1, "Two list displays allocate distinct objects.", "print([] is [])"),
            ("concept", "Which test isolates absence?", "not x / x == 0 / x is None / bool(x)", 2, "None has a singleton identity."),
            ("bug", "Which key raises TypeError?", "(1,) / 'a' / None / ([], )", 3, "The list inside the tuple is unhashable."),
            ("predict", "What prints?", "True / False / int / Error", 0, "bool derives from int.", "print(isinstance(False, int))"),
            ("concept", "When may an ID be reused?", "On mutation / After object death / At each call / During equality", 1, "Uniqueness covers overlapping lifetimes."),
        ]),

        _chapter(6, "numbers-bytes", "Numbers, code points and binary buffers",
                 "Convert numeric text, budget batches and inspect a UTF-8 message without copying its buffer.", [
            ("Pick a numeric domain",
             """Integers have arbitrary precision subject to memory. Give int a base for text parsing or zero to recognize prefixes.
Converting a finite float to int truncates toward zero. Binary floating point approximates many decimal fractions.
Complex values have real and imaginary components. Their magnitude comes from abs and they lack a natural Python ordering.
Bool has two values. Converting text checks emptiness, even if the text spells zero.""",
             """\"0xff\" --> int(base 0) --> 255
\"-2.9\" --> float --> int --> -2""",
             """print(int(\"0xff\", 0), int(-2.9))
print(bool(\"0\"), int(False))
# Output: 255 -2
# Output: True 0""",
             """z = complex(3, 4)
print(z.real, z.imag, abs(z))
print(0.1 + 0.2 == 0.3)
# Output: 3.0 4.0 5.0
# Output: False""",
             "Compare abs(-4) with abs(4j). Inspect their result types."),
            ("Calculate batches and summaries",
             """Divmod gives full batches and the remainder in one operation. For positive sizes the remainder is below the batch size.
Round chooses the even neighbor on exact ties. A float such as 2.675 may already be below its intended decimal value.
Three-argument pow computes a modular power with integers. Sum starts at zero by default.
Min and max can compare by key and accept a default for an empty iterable.""",
             """17 items --> 4 groups of 4
         --> 1 remaining
check: 4 * 4 + 1""",
             """sizes = [3, 5, 9]
print(min(sizes), max(sizes), sum(sizes))
print(divmod(sum(sizes), 4))
# Output: 3 9 17
# Output: (4, 1)""",
             """print(round(2.5), round(3.5))
print(round(2.675, 2))
print(pow(2, 5, 7))
# Output: 2 4
# Output: 2.67
# Output: 4""",
             "Try max([], default=0). Decide whether zero could also be a valid measurement."),
            ("Separate code points from bytes",
             """Ord maps a single Unicode character to its code point. Chr reverses the mapping for values through 0x10ffff.
Bin, oct and hex produce prefixed strings representing the same integer in different bases.
Encoding chooses a byte sequence. UTF-8 can use multiple bytes for a single code point.
Indexing bytes returns an integer from 0 to 255. A slice preserves the bytes type.""",
             """'é' --> U+00E9
      --> UTF-8 --> c3 a9""",
             """n = ord(\"A\")
print(chr(n), bin(n), oct(n), hex(n))
# Output: A 0b1000001 0o101 0x41""",
             """data = \"é\".encode(\"utf-8\")
print(len(data), data[0], data.hex())
print(data.decode(\"utf-8\"))
# Output: 2 195 c3a9
# Output: é""",
             "Encode A and compare lengths. Why can slicing the first byte of é break decoding?"),
            ("Share or snapshot a buffer",
             """Bytes is immutable. Bytearray supports replacement of individual bytes and slices.
A memoryview exposes a buffer through a window. Slicing the view shares storage while bytes(view) snapshots it.
A view of a writable bytearray permits edits. A view over bytes is read-only.
Release exported views before resizing the bytearray. The context manager releases its view on exit.""",
             """bytearray --> [65, 66, 67]
                    ^   ^
view[1:] -----------+---+""",
             """buf = bytearray(b\"ABC\")
snapshot = bytes(buf)
buf[0] = ord(\"Z\")
print(snapshot, buf.decode())
# Output: b'ABC' ZBC""",
             """buf = bytearray(b\"ABC\")
with memoryview(buf)[1:] as tail:
    tail[0] = 120
buf.append(33)
print(buf.decode())
# Output: AxC!""",
             "Change tail[0] to tail[1]. Which original position changes?"),
        ], "bytes(3) allocates three zero bytes. Use bytes([3]) for one byte with value three or str(3).encode() for the digit.",
        """int(text, base=10)  Parse an integer in a specified radix.
float(x)  Convert a number or parse floating-point text.
complex(real, imag=0)  Construct a complex value.
round(number, ndigits=None)  Round to a decimal position.
pow(base, exp, mod=None)  Exponentiate with optional modulus.
divmod(a, b)  Pair floor division and remainder.
ord(c)  Return a character code.
bytes(source)  Build immutable binary data.
bytearray(source)  Build a mutable buffer.
memoryview(obj)  Expose an existing buffer.""",
        """message = bytearray(\"café\", \"utf-8\")
with memoryview(message) as view:
    view[0] = ord(\"C\")
    print(view.nbytes, view.hex())
print(message.decode())""",
        ("Construct a single byte with value 65.", "data = bytes(65)\nprint(data.decode())", "A"), [
            ("predict", "What prints?", "3 / 2 / 2.5 / Error", 1, "Exact halves round to even.", "print(round(2.5))"),
            ("concept", "Which object supports direct byte edits?", "bytes / str / bytearray / tuple", 2, "Bytearrays are mutable."),
            ("predict", "What prints?", "65 / A / b'A' / 1", 0, "Byte indexing gives an integer.", "print(b'A'[0])"),
            ("bug", "Which call fails?", "ord('A') / chr(65) / bin(8) / ord('ab')", 3, "Ord requires one character."),
            ("predict", "What prints?", "7 / 5.0 / 25 / 1", 1, "Complex magnitude uses both components.", "print(abs(3+4j))"),
        ]),

        _chapter(7, "lists-tuples-slicing", "Lists, tuples, slices and copy depth",
                 "Predict which edits reach the original when you take windows and copy nested records.", [
            ("Choose a sequence",
             """Lists grow and shrink. Append adds one object, extend consumes items and insert shifts later positions.
Pop removes by position and returns the item. Remove deletes the first equal value or raises ValueError.
Tuples fix their slots. A trailing comma creates a singleton tuple, while grouping parentheses alone preserve the expression.
Unpacking accepts any iterable with a compatible number of items, including nested records.""",
             """record --> (role, payload)
                    |
                    v
                  [1, 2]""",
             """xs = [1]
xs.append([2])
xs.extend([3, 4])
print(xs.pop(), xs)
# Output: 4 [1, [2], 3]""",
             """record = (\"bot\", [1, 2])
role, (first, last) = record
print((role,), first, last)
# Output: ('bot',) 1 2""",
             "Append to record[1]. Which tuple slot changed identity?"),
            ("Walk a slice",
             """Index zero selects the first item. Negative indices count back from the end, beginning at -1.
A slice start:stop:step includes start and excludes stop. The default step is one and zero is invalid.
Missing endpoints depend on direction. A negative step starts at the last item by default.
Slice bounds clip to the available range. A single invalid index raises IndexError.""",
             """value   a  b  c  d  e
index   0  1  2  3  4
back   -5 -4 -3 -2 -1
4:0:-2  e --> c""",
             """s = \"abcde\"
print(s[-1], s[1:99], s[4:0:-2])
print(s[::-1])
# Output: e bcde ec
# Output: edcba""",
             """window = slice(None, None, -2)
data = list(\"abcde\")
print(window.indices(len(data)))
print(data[window])
# Output: (4, -1, -2)
# Output: ['e', 'c', 'a']""",
             "Feed the normalized indices into range. Compare an omitted reverse stop with an explicit -1."),
            ("Edit through a slice",
             """Assigning to a contiguous slice can grow or shrink a list. Assigning to an empty slice inserts at that boundary.
Extended slices with step other than one require exactly as many replacements as selected positions.
Del removes selected slots. Replacing the entire slice preserves the list identity for other readers.""",
             """[1, 2, 3] --> replace [1:2]
          --> [1, 8, 9, 3]""",
             """a = [1, 2, 3]
alias = a
a[1:2] = [8, 9]
print(alias)
# Output: [1, 8, 9, 3]""",
             """a = [0, 1, 2, 3]
a[::2] = [8, 9]
del a[1::2]
print(a)
# Output: [8, 9]""",
             "Replace the first slice assignment with a = [1, 8, 9, 3]. Predict alias."),
            ("Copy the right layer",
             """A full list slice, list.copy and list(existing_list) create new outer lists referencing the original elements.
Deepcopy recursively copies supported children and remembers earlier copies to preserve internal sharing.
Repeating a list multiplies references. Even a deep copy can preserve unwanted sharing inside the new graph.
Build a fresh row on each pass when independent writes are required.""",
             """outer A --> row <-- outer B
deep C  --> copied row""",
             """from copy import deepcopy
a = [[1]]
b = a[:]
c = deepcopy(a)
a[0].append(2)
print(b, c)
# Output: [[1, 2]] [[1]]""",
             """bad = [[]] * 2
good = [[] for _ in range(2)]
bad[0].append(7)
good[0].append(7)
print(bad, good)
# Output: [[7], [7]] [[7], []]""",
             "Deep-copy bad and compare the two copied rows with is. Why does the alias survive?"),
        ], "Assigning xs = xs.sort() loses the list because sort mutates and returns None. Use xs.sort() alone or assign sorted(xs).",
        """list(iterable)  Materialize a mutable sequence.
tuple(iterable)  Fix the sequence of references.
slice(start, stop, step=None)  Store a reusable window.
len(obj)  Count top-level items.
range(start, stop, step=1)  Enumerate normalized slice positions.
sorted(iterable, *, key=None, reverse=False)  Build a sorted list.""",
        """from copy import deepcopy

rows = [[\"a\"], [\"b\"], [\"c\"]]
sample = rows[::2]
backup = deepcopy(sample)
sample[0].append(\"edited\")
print(rows, backup)""",
        ("Build two independent rows.", "rows = [[]] * 2\nrows[0].append(1)\nprint(rows)", "[[1], []]"), [
            ("predict", "What prints?", "abc / bd / ac / ad", 2, "Step two visits zero and two.", "print('abcd'[::2])"),
            ("bug", "Which makes a singleton tuple?", "(1) / (1,) / [1] / tuple(1)", 1, "The trailing comma packs one item."),
            ("concept", "What does a full list slice share?", "Outer list / Length counter / No references / Element objects", 3, "Only the outer list is new."),
            ("predict", "What prints?", "3 / 1 / 2 / Error", 0, "Negative one selects the end.", "print([1,2,3][-1])"),
            ("bug", "Which step is invalid?", "-1 / 0 / 1 / 2", 1, "A zero stride cannot advance."),
        ]),

        _chapter(8, "dicts-sets", "Hash tables, dictionaries and set algebra",
                 "Group events by key, merge settings and compare distinct permissions.", [
            ("Follow a lookup",
             """A dictionary maps hashable keys to arbitrary values. Hashing narrows the search to candidate slots.
A collision can send distinct keys to the same starting slot. Equality distinguishes candidates as lookup proceeds.
Lookup is usually constant time on average with well-distributed hashes. Many collisions can force linear work.
Insertion order governs iteration. Updating an existing key leaves its position unchanged.""",
             """key --> hash --> slot
                 | occupied by another key
                 v
              probe next candidate""",
             """d = {\"b\": 2, \"a\": 1}
d[\"b\"] = 9
print(list(d), list(d.values()))
# Output: ['b', 'a'] [9, 1]""",
             """d = {1: \"one\", True: \"yes\", 1.0: \"float\"}
print(len(d), d[1])
# Output: 1 float""",
             "Delete b and reinsert it. Where does it appear now?"),
            ("Choose a missing-key policy",
             """Indexing a missing key raises KeyError. Get returns a fallback without inserting and defaults to None.
Use membership when None itself is valid data. Setdefault inserts the supplied fallback only when absent.
Both evaluate arguments before calling the method. An expensive fallback may run even on a hit.
Pop removes a value and can return a fallback if the key is absent.""",
             """missing --> get --> fallback only
        --> setdefault --> store and return""",
             """d = {\"a\": None}
print(d.get(\"a\", 7), d.get(\"b\", 7))
print(\"b\" in d)
# Output: None 7
# Output: False""",
             """groups = {}
for name, score in [(\"a\", 2), (\"a\", 5)]:
    groups.setdefault(name, []).append(score)
print(groups)
# Output: {'a': [2, 5]}""",
             "Replace setdefault with get. Why does the first bucket disappear?"),
            ("Merge layers and observe views",
             """For two dictionaries, left | right creates a shallow merge. The right value wins for repeated keys.
The |= form updates its left operand. Nested mappings are replaced as whole values unless you merge them separately.
Keys, values and items return live views. List conversion freezes the current sequence of entries.
Avoid adding or deleting keys while walking a live view. Iterate over a list of keys when deleting.""",
             """defaults --> merge <-- overrides
                 |
                 v
             new mapping""",
             """base = {\"n\": 2, \"mode\": \"fast\"}
opts = base | {\"n\": 5}
print(base[\"n\"], opts[\"n\"])
# Output: 2 5""",
             """d = {\"a\": 1}
keys = d.keys()
snapshot = list(keys)
d |= {\"b\": 2}
print(list(keys), snapshot)
# Output: ['a', 'b'] ['a']""",
             "Try merging two different settings under the same nested key. Which inner settings survive?"),
            ("Calculate permissions with sets",
             """A set stores distinct hashable elements without a promised iteration order. Use set() for an empty one.
Union | keeps either side, intersection & keeps both, difference - removes matches and symmetric difference ^ keeps exactly one side.
Use <= for subset, < for proper subset and isdisjoint to ask whether overlap is empty.
Frozenset supports hashing and can represent an unordered group as a mapping key. Sort comparable elements for stable output.""",
             """A only    shared    B only
   1         2         3
   +---------+---------+ --> union""",
             """a, b = {1, 2}, {2, 3}
print(sorted(a | b), sorted(a & b))
print(sorted(a - b), sorted(a ^ b))
# Output: [1, 2, 3] [2]
# Output: [1] [1, 3]""",
             """required = frozenset([\"read\"])
labels = {required: \"basic\"}
print(required <= {\"read\", \"write\"})
print(labels[frozenset({\"read\"})])
# Output: True
# Output: basic""",
             "Compare discard and remove on a missing set member. Which one tolerates absence?"),
        ], "dict.fromkeys(names, []) shares one list across keys. Build a fresh list per key with {name: [] for name in names}.",
        """dict(**kwargs)  Create a mapping with string keys.
set(iterable)  Collect distinct hashable elements.
frozenset(iterable)  Build an immutable set.
hash(obj)  Compute the hash used in lookup.
len(obj)  Count distinct keys or elements.
sorted(iterable)  Return an ordered list for display.
list(iterable)  Snapshot iteration order.""",
        """groups = {}
for role, tool in [(\"qa\", \"read\"), (\"qa\", \"read\"), (\"dev\", \"write\")]:
    groups.setdefault(role, set()).add(tool)
required = {\"read\", \"write\"}
for role, tools in groups.items():
    print(role, sorted(required - tools))""",
        ("Persist the bucket on first access.", "d = {}\nd.get(\"a\", []).append(3)\nprint(d)", "{'a': [3]}"), [
            ("predict", "What prints?", "1 / 2 / 3 / Error", 0, "The numeric keys compare equal.", "print(len({True, 1, 1.0}))"),
            ("concept", "Which operator keeps only common set members?", "^ / - / & / union", 2, "Intersection requires both memberships."),
            ("bug", "Which can serve as a dictionary key?", "[] / frozenset() / {} / set()", 1, "A frozen set is hashable."),
            ("predict", "What prints?", "1 / None / Error / 2", 3, "The right mapping wins.", "print(({'x': 1} | {'x': 2})['x'])"),
            ("concept", "Which lookup inserts a missing fallback?", "get / keys / setdefault / items", 2, "Setdefault saves and returns the fallback."),
        ]),

        _chapter(9, "comprehensions-strings", "Comprehensions, generators and the string toolkit",
                 "Turn noisy text into normalized lists, indexes and lazy streams, then navigate every public str method.", [
            ("Translate a loop",
             """Read a comprehension from its for clause. Bind an item, apply any trailing if filter and evaluate the leading expression for survivors.
A list preserves order and duplicates. A set removes duplicates. A dictionary stores one value per key with the last assignment winning.
A conditional expression before for changes values without dropping items. A trailing if changes the output count.
Iteration names stay local to the comprehension. Nested for clauses follow the same order as nested loops.""",
             """raw --> bind word --> if word
                        | yes
                        v
                     transform --> collect""",
             """words = [\"Hi\", \"\", \"Hi\", \"OK\"]
clean = [w.lower() for w in words if w]
unique = {w.lower() for w in words if w}
print(clean, sorted(unique))
# Output: ['hi', 'hi', 'ok'] ['hi', 'ok']""",
             """rows = [[\"a\", \"b\"], [\"a\"]]
flat = [w for row in rows for w in row]
index = {w: i for i, w in enumerate(flat)}
print(flat, index)
# Output: ['a', 'b', 'a'] {'a': 2, 'b': 1}""",
             "Move the filter to a leading conditional that substitutes a dash. Compare output lengths."),
            ("Defer expensive work",
             """A generator expression returns a one-pass iterator. Its leftmost iterable is evaluated immediately, while transformations wait for demand.
Use next for one result or pass the expression directly to sum, any or another consumer.
A generator saves storage for intermediate results. A later list call still allocates all remaining values.
Lazy expressions can observe changes to names before consumption. Materialize early when you need a snapshot.""",
             """source --> generator --> next --> first
                 |
                 +--> list --> remainder""",
             """lengths = (len(s) for s in [\"a\", \"abc\", \"\"])
print(next(lengths))
print(list(lengths), list(lengths))
# Output: 1
# Output: [3, 0] []""",
             """factor = 2
values = (n * factor for n in range(3))
factor = 5
print(sum(values))
# Output: 15""",
             "Change parentheses to brackets around the comprehension. When is factor read now?"),
            ("Split, locate and replace",
             """Strings are immutable Unicode sequences. Methods that transform text return a result you must retain.
Use `split()` or `rsplit()` with maxsplit to limit cuts from one side. Whitespace splitting collapses runs while explicit delimiters preserve empty fields.
Use `splitlines()` for line boundaries, `partition()` or `rpartition()` for a fixed three-part result and `join()` on the separator to rebuild text.
`find()` and `rfind()` return -1 for absence. `index()` and `rindex()` raise ValueError. `count()` finds non-overlapping occurrences.
`startswith()` and `endswith()` check boundaries and accept tuples of alternatives. `removeprefix()` and `removesuffix()` cut one exact match.
`strip()`, `lstrip()` and `rstrip()` trim character sets. `replace()` substitutes substrings. `maketrans()` builds a table for `translate()`.""",
             """\"role: a:b\" --> partition(':')
             --> role | : |  a:b
             --> strip --> a:b""",
             """line = \"role: a:b\"
key, sep, value = line.partition(\":\")
print(key, value.strip())
print(\"|\".join(\"a,,b\".split(\",\")))
# Output: role a:b
# Output: a||b""",
             """table = str.maketrans({\"-\": \"_\", \"!\": None})
s = \"id:a-b!\".removeprefix(\"id:\").translate(table)
print(s, s.find(\"x\"), s.count(\"_\"))
# Output: a_b -1 1""",
             "Compare partition and rpartition on the same line. What happens if the delimiter is absent?"),
            ("Normalize, classify and format",
             """`lower()` and `upper()` change case. `casefold()` performs stronger caseless normalization. `swapcase()` flips case, `capitalize()` adjusts the first character and `title()` acts on word boundaries.
Use `islower()`, `isupper()` and `istitle()` to test case. `isalpha()` checks letters, `isalnum()` includes numbers and `isspace()` recognizes whitespace.
`isdecimal()` accepts decimal digits, `isdigit()` adds forms such as superscripts and `isnumeric()` includes fractions. These tests require nonempty input.
`isascii()` also accepts empty text. `isprintable()` tests printable characters. `isidentifier()` checks spelling and keyword.iskeyword catches reserved words.
Use `center()`, `ljust()` and `rjust()` to pad, `zfill()` for sign-aware zero padding and `expandtabs()` for tab stops.
`format()` accepts positional and named fields. `format_map()` uses a mapping directly. `encode()` converts text to bytes.""",
             """\"Straße\" --> casefold --> \"strasse\"
\"²\" --> digit --> yes
    --> decimal --> no""",
             """print(\"Straße\".casefold())
print(\"²\".isdecimal(), \"²\".isdigit(), \"½\".isnumeric())
print(\"a_b\".isidentifier(), \"\".isascii())
# Output: strasse
# Output: False True True
# Output: True True""",
             """fields = {\"n\": 7}
print(\"{n:03d}\".format_map(fields))
print(\"-7\".zfill(4), \"ok\".center(4, \".\"))
print(\"x\".encode())
# Output: 007
# Output: -007 .ok.
# Output: b'x'""",
             "Try isidentifier on class. Why does a source-code name check need a separate keyword test?"),
        ], "strip(\"ab\") removes any run of either character from both ends. Use removeprefix(\"ab\") to remove one literal prefix.",
        """str(obj)  Convert to text.
list(iterable)  Eagerly collect values.
set(iterable)  Deduplicate hashable results.
dict(iterable)  Consume key-value pairs.
enumerate(iterable, start=0)  Generate indexes alongside values.
next(iterator)  Pull one result.
sum(iterable)  Consume numeric results.
len(text)  Count Unicode code points.""",
        """raw = [\" QA \", \"qa\", \"\", \" Dev \"]
clean = [s.strip().casefold() for s in raw if s.strip()]
counts = {s: clean.count(s) for s in sorted(set(clean))}
print(counts)
print(\", \".join(counts))""",
        ("Remove exactly one prefix while keeping the second copy.", "print(\"ababcat\".lstrip(\"ab\"))", "abcat"), [
            ("predict", "What prints?", "3 / 1 / 2 / 0", 2, "The set keeps each remainder once.", "print(len({n % 2 for n in range(4)}))"),
            ("concept", "Which returns -1 for missing text?", "find / index / count / split", 0, "Find uses a sentinel for absence."),
            ("bug", "Which removes one exact suffix?", "strip / rstrip / replace / removesuffix", 3, "Removesuffix targets one ending."),
            ("predict", "What prints?", "[0] / [] / None / Error", 1, "The first list exhausted the generator.", "g = (i for i in range(1))\nlist(g)\nprint(list(g))"),
            ("concept", "Which method supports strong caseless matching?", "title / upper / casefold / capitalize", 2, "Casefold handles distinctions such as German sharp s."),
        ]),

        _chapter(10, "iteration-builtins", "Iteration built-ins and one-pass pipelines",
                 "Track consumption, validate paired streams and order records without losing their original positions.", [
            ("Request items explicitly",
             """An iterable can supply an iterator. An iterator carries a cursor and returns itself from iter.
Next advances that cursor. Exhaustion raises StopIteration unless a default is supplied.
A for loop handles exhaustion automatically. A reusable list can supply another independent cursor.
The two-argument iter form repeatedly calls a zero-argument callable until its result equals the sentinel, which is excluded.""",
             """list --> iter --> cursor --> next --> a
                       --> next --> b
                       --> next --> default""",
             """items = [\"a\", \"b\"]
it = iter(items)
print(iter(it) is it, next(it))
print(list(it), next(it, \"done\"))
# Output: True a
# Output: ['b'] done""",
             """from io import StringIO
stream = StringIO(\"a\\nb\\n\")
lines = iter(stream.readline, \"\")
print([s.strip() for s in lines])
# Output: ['a', 'b']""",
             "Insert a blank line. Why does a newline character differ from the end-of-file sentinel?"),
            ("Align streams",
             """Range stores progression parameters and computes integers on demand. A negative step walks downward toward an excluded stop.
Enumerate pairs each item with an independent counter. A custom start changes labels without skipping data.
Zip lazily builds tuples in lockstep. By default it stops at the shortest input and may already have fetched an unmatched item.
Python 3.10+ strict mode raises ValueError on a detected length mismatch. Consume fully to check every row.""",
             """names   a   b   c
scores  4   8   ?
        |   |   +--> strict error""",
             """print(list(range(5, 0, -2)))
print(list(enumerate(\"ab\", start=1)))
# Output: [5, 3, 1]
# Output: [(1, 'a'), (2, 'b')]""",
             """pairs = zip(\"abc\", [4, 8], strict=True)
print(next(pairs))
try:
    list(pairs)
except ValueError:
    print(\"length mismatch\")
# Output: ('a', 4)
# Output: length mismatch""",
             "Remove strict mode. Which pair survives after the first next call?"),
            ("Reverse or sort",
             """Reversed walks backward using reverse iteration support or the indexed sequence protocol. It does not sort.
Sorted consumes an iterable and returns a new list. The key callable supplies a comparison value once per item.
Sorting is stable, so equal keys preserve input order even under reverse=True.
For two ordering rules you can sort by a tuple key or apply a stable secondary sort before the primary one.""",
             """input      b:2 a:2 c:1
reversed   c:1 a:2 b:2
score asc  c:1 b:2 a:2""",
             """rows = [(\"b\", 2), (\"a\", 2), (\"c\", 1)]
print(list(reversed(rows)))
print(sorted(rows, key=lambda row: row[1]))
# Output: [('c', 1), ('a', 2), ('b', 2)]
# Output: [('c', 1), ('b', 2), ('a', 2)]""",
             """words = [\"bbb\", \"a\", \"cc\"]
print(sorted(words, key=len, reverse=True))
print(words)
# Output: ['bbb', 'cc', 'a']
# Output: ['bbb', 'a', 'cc']""",
             "Use (row[1], row[0]) as the key. Which tied row comes first now?"),
            ("Compose and consume",
             """Map applies a callable to successive items. With several iterables the default behavior stops at the shortest.
Filter keeps original items whose predicate passes. Passing None tests each item directly.
Any stops at the first truthy item. All stops at the first falsey item. Both return Booleans.
An empty iterable has no counterexample to all and no witness for any. Check nonemptiness separately if required.""",
             """text --> map(int) --> filter --> any
                                |
                          stop at hit""",
             """numbers = map(int, [\"0\", \"3\", \"5\"])
positive = filter(lambda n: n > 0, numbers)
print(any(positive))
print(list(positive))
# Output: True
# Output: [5]""",
             """print(all([]), any([]))
print(list(filter(None, [0, \"\", 2, \"x\"])))
print(list(map(pow, [2, 3], [3, 2])))
# Output: True False
# Output: [2, 'x']
# Output: [8, 9]""",
             "Replace any with all on the positive iterator. How much remains for list?"),
        ], "Constructing zip(strict=True) alone cannot validate lengths. Materialize the pairs before performing side effects when input is finite and every pair must be valid.",
        """range(start, stop, step=1)  Represent a finite integer progression.
enumerate(iterable, start=0)  Pair counters with values.
zip(*iterables, strict=False)  Align streams lazily.
reversed(seq)  Return a backward iterator.
sorted(iterable, *, key=None, reverse=False)  Build a stable ordered list.
all(iterable)  Require every truth test to pass.
any(iterable)  Search for a passing truth test.
map(function, iterable, *iterables)  Transform corresponding items.
filter(function, iterable)  Retain passing items.
next(iterator, default)  Advance with an exhaustion fallback.""",
        """names = [\"Ada\", \"Bea\", \"Cal\"]
scores = map(int, [\"8\", \"9\", \"8\"])
rows = list(zip(names, scores, strict=True))
ranked = sorted(rows, key=lambda row: row[1], reverse=True)
for rank, (name, score) in enumerate(ranked, 1):
    print(rank, name, score)""",
        ("Number the first line one without skipping it.", "for i, word in enumerate([\"hi\"]):\n    print(i, word)", "1 hi"), [
            ("predict", "What prints?", "False False / True True / True False / False True", 2, "All finds no failure and any finds no success.", "print(all([]), any([]))"),
            ("bug", "How can zip detect unequal lengths?", "reverse=True / strict=True / start=1 / key=len", 1, "Strict mode checks lengths during consumption."),
            ("predict", "What prints?", "3 / 2 / 1 / 0", 0, "The stop value is excluded.", "print(len(range(1, 7, 2)))"),
            ("concept", "Which returns a list immediately?", "map / filter / reversed / sorted", 3, "Sorting materializes an ordered result."),
            ("predict", "What prints?", "1 / 2 / 3 / None", 1, "Any stops just after consuming one.", "it = iter([0, 1, 2])\nany(it)\nprint(next(it))"),
        ]),
    ]
