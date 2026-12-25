"""C17 bootcamp and memory labs. Each fenced C program runs independently."""

from textwrap import indent


def _program(output, statements, headers="", definitions=""):
    includes = "".join(f"#include <{h}.h>\n" for h in ["stdio", *headers.split()])
    helpers = definitions.strip() + "\n\n" if definitions else ""
    return (f"{includes}\n{helpers}int main(void) {{\n"
            f"{indent(statements.strip(), '    ')}\n    return 0;\n}}\n"
            f"// Output: {output}\n")


def _chapter(n, slug, title, summary, model, diagram, first, analysis,
             second, trap, fix, starter, trace, cards, practice, drill, questions):
    phase = int(n > 4)
    lesson_id = f"c-{n:02}-{slug}"
    api = [dict(name=name, signature=sig, summary=description)
           for name, sig, description in cards]
    rows = "\n".join(f"| `{name}` | `{sig}` | {desc} |" for name, sig, desc in cards)
    quiz = []
    for i, (question, right, wrong1, wrong2, why) in enumerate(questions):
        options = [wrong1, wrong2]
        answer = (n + i) % 3
        options.insert(answer, right)
        quiz.append(dict(id=f"c-m{n:02}-q{i+1}", kind="concept", question=question,
                         options=options, answer=answer, explanation=why))
    prompt, good, bad = drill
    assert starter.count(good) == 1
    solution, output = starter.rsplit("// Output: ", 1)
    broken = solution.replace(good, bad)
    body = f"""### 1. {title}

{summary}

{model}

**Draw the state**

```text
{diagram}
```

**First experiment**

```c
{first}```

### 2. {analysis[0]}

{analysis[1]}

```c
{second}```

> **Famous Trap + Official Fix**
>
> {trap}
>
> {fix}

**Compare the operations**

| Name | C17 spelling | Contract |
| --- | --- | --- |
{rows}

### 3. Trace the starter

{trace[0]}

```c
{starter}```

**Follow one execution**

```text
{trace[1]}
```

{trace[2]}

**Try two changes independently**

1. {practice[0]}
2. {practice[2]}

**Check your predictions**

1. {practice[1]}
2. {practice[3]}

### 4. Repair the program

{prompt}

```c
{broken}```

**Target stdout**

```text
{output}```

**Verify the repair**

Save your edit as `lab.c`. Read the first diagnostic before changing a second line.

```sh
gcc -std=c17 -O1 -Wall -Wextra -Wpedantic lab.c -o lab
./lab
```

**Solution and reasoning**

Replace `{bad}` with `{good}`.
{questions[-1][-1]}

**Recall without running**

{questions[0][0]}
"""
    return dict(id=lesson_id, order=40+n, language="c", module=n, phase=phase,
                phase_title=("Phase 1 · Pointers, Memory & Data Layout" if phase else
                             "Phase 0 · Complete Syntax Bootcamp"),
                day=1 if n <= 7 else 2, sprint_minutes=45, title=title,
                summary=summary, body_md=body, builtins=api, starter=starter,
                syntax_drill=dict(prompt=prompt, broken_code=broken, expected_stdout=output),
                quiz=quiz)


def lessons():
    return [
        _chapter(
            1, "syntax-types", "Complete C17 syntax from #include to sizeof",
            "Build a hosted program, choose integer types for a byte counter and predict a conversion before it happens.",
            """Read the first program from the top down.
A preprocessing directive begins with `#` and ends at the logical newline.
`#include <stdio.h>` makes declarations such as printf available.
The compiler checks calls against declarations. The linker resolves external references.

In `int main(void)`, int describes the exit status and void means no parameters.
Braces delimit a block. A declaration gives a name a type and an initializer supplies its first value.
A semicolon ends each declaration or expression statement here.
Double quotes enclose a string, single quotes like `'A'` form an integer character constant.
A backslash followed by n in a string encodes a newline. Two slashes introduce a line comment.
Returning zero tells the host that execution succeeded.

A C byte holds CHAR_BIT bits, at least eight. Every char occupies one such byte.
These labs target GCC with eight-bit bytes and the optional exact-width types.
The diagram shows a possible object representation with the low byte first.""",
            """uint16_t count = 0x0123
address       +0       +1
            +------+------+
little      | 23   | 01   |  hexadecimal bytes
            +------+------+
big         | 01   | 23   |  same value, reversed order
            +------+------+""",
            _program("291 2", r"""uint16_t count = 0x0123;
printf("%u %zu\n", (unsigned)count, sizeof count);""", "stdint"),
            ("Choose the type before doing arithmetic",
             """The prefix 0x selects hexadecimal. A leading zero alone selects octal, so 010 means eight.
An unsuffixed decimal integer tries int, long and long long in order.
U requests unsigned candidates and LL requests long long rank or higher where applicable.
A floating literal like 2.5 has type double while 2.5f has type float.
Integer division discards the fractional part toward zero.

Use stdint.h for exact sizes where provided. uint16_t has exactly sixteen value bits.
For a minimum width use uint_least16_t. Ordinary int may have only sixteen bits.
Use inttypes.h format macros such as PRIu32 for portable uint32_t output.
Here an explicit cast to unsigned suffices for all uint16_t values.

Arithmetic with int and unsigned int converts the int to unsigned int.
Conversion to unsigned reduces modulo one more than the maximum.
Signed arithmetic overflow has undefined behavior. Check bounds before computing."""),
            _program("1 0 8", r"""int delta = -1;
unsigned limit = 3U;
printf("%d %d %d\n", (unsigned)delta > limit,
       delta >= 0 && (unsigned)delta < limit, 010);"""),
            "A negative index compared directly with an unsigned limit can become a huge positive value.",
            "Check the sign first. Compare in a common type that represents both remaining ranges.",
            _program("256 1", r"""uint8_t last = 255;
unsigned next = (unsigned)last + 1U;
printf("%u %zu\n", (unsigned)next, sizeof last);""", "stdint"),
            ("A sensor reports its last occupied slot in eight bits. The count needs room for one more.",
             """last      11111111       255
widen     0000000011111111
add one   0000000100000000
next      256             last still occupies one byte""",
             """sizeof yields a size_t byte count. Print it with %zu.
Parentheses are required around a type name as in `sizeof(int)`.
For ordinary fixed-size operands the expression is unevaluated, so `sizeof(last++)` leaves last alone.
Variable length array types can require runtime evaluation."""),
            [("uint8_t", "uint8_t b", "Exact unsigned octet when available."),
             ("int32_t", "int32_t x", "Exact signed 32-bit integer when available."),
             ("sizeof", "sizeof x", "Measure the object type in C bytes."),
             ("CHAR_BIT", "CHAR_BIT", "Bits per byte from limits.h."),
             ("unsigned", "unsigned n = 1U", "Arithmetic wraps modulo UINT_MAX plus one."),
             ("main", "int main(void)", "Hosted entry with no arguments.")],
            ("Replace 255 with 0xff.", "The value stays 255 and the count stays 256.",
             "Measure next instead of last.", "The second number becomes sizeof(unsigned), often four."),
            ("Widen the destination so it holds the full count. Keep the input byte unchanged.",
             "unsigned next", "uint8_t next"),
            [("How many C bytes does char occupy?", "1", "8", "CHAR_BIT", "sizeof(char) is one by definition."),
             ("Which literal means decimal ten?", "012", "010", "0x10", "Octal 12 is eight plus two."),
             ("What prints size_t in decimal?", "%zu", "%d", "%f", "The z modifier selects the size type."),
             ("What is (unsigned)-1?", "UINT_MAX", "0", "Undefined", "Unsigned conversion reduces modulo UINT_MAX plus one."),
             ("What does converting 256 to uint8_t produce?", "0", "255", "256", "An eight-bit unsigned destination reduces 256 modulo 256. An unsigned int can store the full count.")]),
        _chapter(
            2, "syntax-operators", "Operators, promotions and sequence points",
            "Decode status bits, guard a division and separate grouping from execution order.",
            """Start with two questions. Which operands belong to each operator?
Which evaluations have to finish before another begins?
Precedence and associativity answer the first question. Sequencing rules answer the second.

Postfix operators such as x++ bind tightly, followed by unary operators such as ! and ~.
Multiplication, division and remainder bind more tightly than addition and subtraction.
Shifts come next, then relational comparisons, then equality.
Bitwise AND, XOR and OR come below equality in that order.
Logical AND and OR come below the bitwise operators.
The conditional operator selects one branch. Assignment groups right to left.
The comma operator sits at the bottom.

Read a mask as a set of positions. AND keeps positions present in both inputs.
OR sets selected bits, XOR toggles them and AND with a complemented mask clears them.""",
            """position     3 2 1 0
flags        1 1 0 0    12
mask         0 1 0 0     4
             -------
AND          0 1 0 0     4
mask == 4    0 0 0 1     1
flags & 1    0 0 0 0     0""",
            _program("1 0", r"""unsigned flags = 12U, mask = 4U;
printf("%d %u\n", (flags & mask) == mask,
       flags & (mask == 4U));"""),
            ("Promote small operands and guard risky operations",
             """A uint8_t promotes to int because int can represent every value.
The complement operator therefore flips an int's worth of bits on this target.
Mask the result to keep only the low eight. Use unsigned operands for shifts.
A negative shift count or one at least the promoted left operand's width is undefined.

Logical operators yield int zero or one. Any nonzero scalar is true.
There is a sequence point after the first operand of && and of logical OR.
A false left side skips the right side of &&. A true left side skips the right side of logical OR.
The conditional operator also finishes the test before evaluating just the selected arm.
For signed division guard both zero and the unrepresentable INT_MIN divided by -1 case on typical targets."""),
            _program("254 0", r"""uint8_t value = 1;
unsigned inverse = ~(unsigned)value & 255U;
int d = 0;
int ok = d != 0 && 12 / d > 2;
printf("%u %d\n", inverse, ok);""", "stdint"),
            "In `flags & mask == mask`, equality runs as the right operand of AND. That tests bit zero.",
            "Write `(flags & mask) == mask` for all selected bits or `(flags & mask) != 0` for any.",
            _program("1 5", r"""unsigned bits = 4U;
int i = 4;
int enabled = (bits & 4U) != 0;
if (enabled && i < 10) {
    ++i;
}
printf("%d %d\n", enabled, i);"""),
            ("Increment a counter once if bit two is set and the counter is below its limit.",
             """bits        0100
AND 0100    0100
nonzero     true
4 < 10      true
i           4 -> 5""",
             """Prefix increment yields the new value. Postfix increment yields the old value.
Each full expression here finishes before the next. Parentheses alone provide no sequencing.
In `printf("%d %d", i++, i++)` the modifications are unsequenced and behavior is undefined.
The comma separating arguments differs from the comma operator in `(i++, i)`, which sequences its operands."""),
            [("AND", "a & b", "Keep common bits."),
             ("XOR", "a ^ b", "Toggle positions selected by b."),
             ("remainder", "a % b", "For defined division a nonzero remainder has the sign of a."),
             ("guard", "a && b", "Evaluate b only if a is true."),
             ("conditional", "a ? b : c", "Evaluate one arm."),
             ("compound assignment", "x += y", "Evaluate the left designator once.")],
            ("Set bits to 1U.", "The mask yields zero and i stays four.",
             "Start i at ten.", "The bit passes but the bound fails. Output becomes 1 10."),
            ("Group the mask operation before the comparison.", "(bits & 4U) != 0", "bits & 4U != 0"),
            [("What type does uint8_t promote to for addition?", "int", "uint8_t", "double", "Every value from zero through 255 fits in int."),
             ("Which expression skips f()?", "0 && f()", "0 & f()", "1 && f()", "Logical AND stops at false."),
             ("What is -7 % 3?", "-1", "2", "1", "The quotient truncates to -2, leaving -1."),
             ("What sequences two increments?", "Separate statements", "Argument separators", "Parentheses alone", "Full expressions execute in sequence."),
             ("Which binds tighter?", "!=", "& (binary)", "Equal precedence", "Equality operators bind above bitwise AND. Grouping the mask first prevents a test against one.")]),
        _chapter(
            3, "syntax-control", "Control flow from if to structured cleanup",
            "Route commands through a switch, walk a bounded range and release a resource on every exit.",
            """A condition treats zero as false and nonzero as true.
An else belongs to the nearest unmatched if. Braces make that choice visible.
An assignment also yields a value, so use == for a comparison.

A switch evaluates an integer expression once and applies integer promotions.
Case labels are distinct integer constant expressions after conversion.
Execution jumps to the matching label or to default if present.
If neither exists, control continues after the switch.
Labels mark entry points. Reaching the next label by ordinary execution does nothing special.

Group labels when two commands share a body.
When one command performs extra work before joining a second, document the fallthrough.
A break exits only the nearest enclosing loop or switch.""",
            """command stored in cmd
         |
         +-- 'r' --+
         +-- 'R' --+--> read --> break --+
         +-- 'w' -----> write -> break --+
         +-- default -> reject ----------+
                                         |
                                      resume""",
            _program("read", """char cmd = 'R';
switch (cmd) {
case 'r':
case 'R':
    puts("read");
    break;
case 'w':
    puts("write");
    break;
default:
    puts("reject");
}"""),
            ("Choose when to test the condition",
             """A for loop runs initialization once, checks the test before each body and runs the step after it.
A continue in a for loop transfers to the step. In a while loop it transfers to the test.
Advance the cursor before a possible continue in a while loop.
A do-while tests after the body and needs a trailing semicolon.
It suits an operation that must happen at least once, such as issuing a first request.

Inside a switch nested in a loop, continue still targets the loop.
Use a return to leave the function when no cleanup is pending.
For the next example, track how many times each test succeeds."""),
            _program("6 2 1", r"""int sum = 0;
for (int i = 0; i < 5; ++i) {
    if (i % 2) continue;
    sum += i;
}
int n = 0;
while (n < 2) {
    ++n;
}
int attempts = 0;
do {
    ++attempts;
} while (attempts < 0);
printf("%d %d %d\n", sum, n, attempts);"""),
            "A missing break can run a second handler and overwrite a successful result.",
            "End independent cases with break or return. Stack labels only for shared behavior.",
            _program("6", r"""int sum = 0;
int *items = malloc(4 * sizeof *items);
if (!items) return 1;
int status = 1;
for (int i = 0; i < 4; ++i) {
    items[i] = i;
    if (items[i] < 0) goto cleanup;
    sum += items[i];
}
status = 0;
cleanup:
free(items);
if (status) return status;
printf("%d\n", sum);""", "stdlib"),
            ("Simulate checking four records. After allocation, both rejection and success pass through one release.",
             """allocate --> failure --> return 1
    |
    +--> 0 -> 1 -> 3 -> 6 --> status = 0
           rejection |           |
                     v           v
                   cleanup: free once
                     |
                   inspect status""",
             """The pointer holds storage for four ints. A null result means there is nothing to release.
Each element receives a value before inspection. Only the success path clears status.
A goto can target a label within the same function. Avoid jumping past required initialization.
C17 forbids jumping from outside into the scope of a variably modified identifier.
Put a statement after a label. In C17 a bare declaration cannot serve as that statement."""),
            [("branch", "if (x) f();", "Execute for nonzero x."),
             ("dispatch", "switch (x)", "Select an integer label."),
             ("pretest", "while (x)", "May skip the body."),
             ("posttest", "do { f(); } while (x);", "Always enter once."),
             ("break", "break;", "Exit the nearest loop or switch."),
             ("continue", "continue;", "Start the loop continuation step."),
             ("transfer", "goto cleanup;", "Jump to a function-local label.")],
            ("Assign -1 when i is two.", "Cleanup runs with status one. There is no success line.",
             "Use i + 1 for each value.", "The sum becomes ten after four iterations."),
            ("Process all four slots without stepping outside the allocation.", "i < 4", "i < 3"),
            [("Which loop always enters once when reached?", "do-while", "while", "for with a test", "A do-while checks after its first body."),
             ("What ends an independent switch case?", "break", "Another label", "Indentation", "Labels alone allow fallthrough."),
             ("Where does continue go in a for loop with a step?", "Step", "Initialization", "After the loop", "The step precedes the next test."),
             ("Where can goto target a label?", "Same function", "Caller", "Any source file", "Label names have function scope."),
             ("What is the last index of four slots?", "3", "4", "2", "Starting at zero, the strict upper bound four admits indices zero through three.")]),
        _chapter(
            4, "syntax-functions-io", "Function prototypes, out-pointers and formatted I/O",
            "Separate a function's status from its result and match each format conversion to its argument.",
            """Read `int half(int value, int *out);` as a promise to accept an int and an address and return an int.
The semicolon ends the prototype. A definition supplies the body.
Place the prototype before a call so the compiler can check arguments.
In C17 an empty parameter list in a declaration leaves parameters unspecified.
Use (void) to promise zero parameters.

C passes every argument by value. A parameter is a separate local object.
Copying a pointer still leaves two paths to the same target.
An output parameter uses that fact to publish a result after validation.
State whether a null pointer is permitted and what happens to the output on failure.""",
            """caller                    half
input [ 8 ] --copy------> value [ 8 -> 4 ]
result[ 0 ] <------------- *out
   ^                         |
   +------ address copied ---+
return status 1 = success""",
            _program("8 4", r"""int input = 8, result = 0;
if (!half(input, &result)) return 1;
printf("%d %d\n", input, result);""", "", """int half(int value, int *out);

int half(int value, int *out) {
    if (!out || value % 2) return 0;
    value /= 2;
    *out = value;
    return 1;
}"""),
            ("Read and write through a format string",
             """printf reads trailing values according to its format. float promotes to double, so %f prints either.
For scanf, %f requires float * and %lf requires double *. No pointer promotion repairs a mismatch.
Use `if (scanf("%7s", word) == 1)` for a char word[8] and one whitespace-delimited token.
The width leaves space for the terminator. Excess input stays in the stream.
A %c conversion skips no whitespace unless the format supplies a preceding space.
Check the assignment count. Zero can mean a matching failure and EOF can mean input ended first.
For arbitrary numeric input prefer fgets and checked strtol because out-of-range scanf conversions can be undefined.

sscanf applies the same conversion rules to an existing string.
The fixed input below keeps the numeric conversion in range.
The const qualifier prevents writes through the source pointer."""),
            _program("Ada 12", r"""const char *line = "Ada 12";
char name[8];
int score;
if (sscanf(line, "%7s %d", name, &score) != 2) return 1;
printf("%s %d\n", name, score);"""),
            "Passing score to scanf's %d supplies an integer where the function needs a writable address.",
            "Use &score. For %s a writable char array already converts to a pointer to its first element.",
            _program("ID-42", r"""char tag[6];
const char *prefix = "ID";
int n = snprintf(tag, sizeof tag, "%s-%d", prefix, 42);
if (n < 0 || (size_t)n >= sizeof tag) return 1;
puts(tag);"""),
            ("A six-byte field must contain a complete identifier. Reject truncation before displaying it.",
             """offset       0   1   2   3   4   5
tag        [ I | D | - | 4 | 2 | 0 ]
needed       <------ 5 ------>  NUL
capacity     <-------- 6 -------->""",
             """snprintf returns the required character count excluding the final zero or a negative error.
Check negativity before converting to size_t. Equality with capacity already means truncation.
A positive capacity allows room for a terminator on a successful conversion even when text is clipped.
Keep untrusted text in a %s argument so percent characters in it remain data."""),
            [("prototype", "int f(void);", "Declare no parameters."),
             ("input", "const int *p", "Read through p."),
             ("output", "int *out", "Write to a live modifiable int."),
             ("printf", 'printf("%p", (void *)p)', "Pass a void pointer for an address."),
             ("scanf", 'scanf("%d", &x)', "Supply int storage for a representable number."),
             ("snprintf", "snprintf(dst, cap, fmt, ...)", "Include terminator space in cap."),
             ("sscanf", "sscanf(src, fmt, ...)", "Read from a string.")],
            ("Use 420 as the identifier.", "Six visible characters leave no room for NUL. The guard returns one.",
             "Use a prefix containing a percent sign in place of ID.", "A single percent prints literally and the result fits."),
            ("Pass the entire available capacity to the formatter.", "sizeof tag,", "sizeof tag - 1,"),
            [("Does changing a copied int parameter change the caller's int?", "No", "Always", "Only for zero", "The parameter occupies a separate object."),
             ("Which scanf conversion takes double *?", "%lf", "%f", "%d", "The l modifier selects double for floating input."),
             ("How many assignments succeed for two matched %d fields?", "2", "1", "Number of bytes", "The input function counts successful assignments."),
             ("Which declaration specifies zero arguments?", "int f(void);", "int f();", "int f(int);", "A void parameter list explicitly specifies none."),
             ("What capacity holds five visible bytes as a string?", "6 minimum", "5 minimum", "4 minimum", "The formatter reserves one byte of the supplied capacity for the terminator.")]),
        _chapter(
            5, "pointers-memory", "Memory as bytes, typed pointers and double indirection",
            "Draw a pointer as its own object and distinguish changing an address from changing the value reached through it.",
            """Imagine a row of addressable bytes. A declared object occupies a particular span for a limited lifetime.
A type tells the compiler how much storage to access and what alignment is required.
The row is a model. C gives no permission to walk freely between unrelated objects.
You may inspect an initialized object's representation through unsigned char pointers.

In a declaration the star belongs to a declarator. In `int *p, q;` only p is a pointer.
In an expression &x obtains x's address and *p designates the pointed-to object.
Reading *p fetches a value. Assigning to *p stores into the target.
Changing p itself redirects future accesses.

Pointers have sizes of their own. On many 64-bit systems int occupies four bytes and int * eight.
Measure both on your target. Different pointer types need not all have the same size.""",
            """illustrative addresses, four-byte int
1000 1001 1002 1003       2000 ... 2007
+-----------------+       +-------------+
| x = 7           | <---- | p = &x      |
+-----------------+       +-------------+
  *p = 9 changes x          p = NULL changes p""",
            _program("9 1", r"""int x = 7;
int *p = &x;
*p = 9;
p = NULL;
printf("%d %d\n", x, p == NULL);"""),
            ("Qualify the correct level",
             """Read outward from the name. In `const int *view`, view can move but cannot write the int.
In `int *const fixed`, fixed stays bound while the int can change.
Combine both as `const int *const pin` for a fixed read-only path.
An independent writable path can change a non-const object seen through view.
Casting away const and modifying an object defined as const is undefined.

NULL expresses a missing pointer. A null test filters out that one case.
A non-null pointer can still be stale, misaligned or outside the usable range.
Establish lifetime and bounds separately before dereferencing."""),
            _program("8 3", r"""int a = 2, b = 3;
const int *view = &a;
int *const fixed = &a;
*fixed = 8;
printf("%d ", *view);
view = &b;
printf("%d\n", *view);"""),
            "Assigning a new address to a function's local int * parameter leaves the caller's pointer unchanged.",
            "Pass the address of the caller's pointer and assign through an int ** parameter.",
            _program("4 12", r"""int a = 4, b = 9;
int *cursor = &a;
select_int(&cursor, &b);
*cursor = 12;
printf("%d %d\n", a, b);""", "", """static void select_int(int **slot, int *target) {
    *slot = target;
}"""),
            ("The caller promises a writable pointer slot and a target that stays alive after the call.",
             """slot --> cursor --> a [4]
target -----------> b [9]
*slot = target
slot --> cursor --> b [9]
*cursor = 12 -----> b [12]""",
             """slot contains &cursor. One dereference designates cursor, two reach an int.
The assignment copies &b while both caller objects are alive.
The function parameter disappears at return but the caller's cursor persists.
Returning the address of an ordinary local int created inside select_int would leave no live target."""),
            [("address", "&x", "Obtain a pointer to x."),
             ("indirection", "*p", "Designate a live target."),
             ("read-only view", "const int *p", "Restrict writes through p."),
             ("fixed pointer", "int *const p = &x", "Initialize once."),
             ("slot", "int **s", "Point at an int pointer."),
             ("pointer size", "sizeof p", "Measure pointer storage."),
             ("target size", "sizeof *p", "Measure the int type for an int pointer.")],
            ("Skip select_int.", "The write reaches a and prints 12 9.",
             "Redirect to a again after selecting b.", "Only the last target receives the write."),
            ("Fix the assignment inside select_int so the caller’s cursor points to b.", "*slot = target", "**slot = *target"),
            [("For int *p, what is the type of &p?", "int **", "int", "int *", "Taking the address of a pointer adds one level."),
             ("Which allows *p = 2 for a writable target?", "int *const p", "const int *p", "const int *const p", "The pointer itself can be fixed while its target is writable."),
             ("Does a non-null test prove lifetime?", "No", "Always", "Only for int", "An object's lifetime can end independently of other pointers."),
             ("What does sizeof *p measure for int *p?", "An int", "A pointer", "An address value", "The operand has type int."),
             ("Which address should become cursor to change b?", "&b", "&a", "&cursor", "Double indirection copies the integer into a. A single dereference designates cursor itself, so assigning target redirects the next store to b.")]),
        _chapter(
            6, "arrays-arithmetic", "Contiguous arrays, pointer arithmetic and restrict",
            "Compute an element count before decay, preserve row width in a function and reason about overlapping spans.",
            """An array of four ints contains four consecutive elements with no gaps between elements.
Its total size is four times sizeof(int). Indexing starts at zero.
In most expressions the array name converts to a pointer to its first element.
The conversion does not carry a count. Pass that count separately.

Within the declaring scope sizeof a measures the complete array and &a points at the whole array.
The type of &a for int a[4] is int (*)[4].
Adding one to &a steps over the entire array. Adding one to a steps over a single int.
A string literal initializing a character array also supplies elements directly.

The expression p[i] means *(p + i). Pointer arithmetic already scales by the element size.
Form pointers only within the same array or one position past its end.""",
            """int a[4] = {2, 4, 6, 8}   assuming four-byte int
offset      0     4     8    12    16
           +-----+-----+-----+-----+
           |  2  |  4  |  6  |  8  |
           +-----+-----+-----+-----+
            a           a+2         a+4
                                    stop, no load""",
            _program("6 4", r"""int a[] = {2, 4, 6, 8};
size_t n = sizeof a / sizeof a[0];
int *end = a + n;
printf("%d %td\n", *(a + 2), end - a);""", "stddef"),
            ("Preserve the shape of a matrix",
             """Subtracting pointers into the same array yields a distance in elements of type ptrdiff_t.
The distance must be representable. A one-past pointer is useful as a loop sentinel.
In a parameter declaration int a[4] adjusts to int *a, so sizeof a there measures a pointer.

A real two-dimensional array is an array of rows. The last index varies fastest.
For int grid[2][3], grid converts to a pointer to an array of three ints.
A function can receive int rows[][3] or equivalently int (*rows)[3].
Parentheses distinguish that type from int *rows[3], an array of pointers in an object declaration.
Stay inside each row's bounds even when the next row follows immediately."""),
            _program("4 6", r"""int grid[2][3] = {{1, 2, 3}, {4, 5, 6}};
int (*rows)[3] = grid;
printf("%d %d\n", rows[1][0], *(*(rows + 1) + 2));"""),
            "Multiplying an index by sizeof(int) before adding it to an int pointer scales twice.",
            "Add the element index directly. For raw byte offsets use an appropriate character view within the object.",
            _program("3 5 7", r"""int src[] = {2, 4, 6};
int dst[3];
copy_plus_one(dst, src, sizeof src / sizeof src[0]);
printf("%d %d %d\n", dst[0], dst[1], dst[2]);""", "", """static void copy_plus_one(int *restrict dst,
                          const int *restrict src, size_t n) {
    for (size_t i = 0; i < n; ++i)
        dst[i] = *(src + i) + 1;
}"""),
            ("Transform distinct input and output arrays. Each input must have room for an increment in int.",
             """i         0   1   2
src      [2] [4] [6]    read
          |   |   |
         +1  +1  +1
dst      [3] [5] [7]    write""",
             """restrict makes an access promise for an execution of the block.
Here every destination element is modified. Accessing it also via the independent source pointer violates that promise.
Use disjoint ranges for this routine. Aliasing between exclusively read paths alone is different.
The compiler can optimize using the promise and need not check it at runtime."""),
            [("count", "sizeof a / sizeof a[0]", "Use before decay."),
             ("subscript", "p[i]", "Dereference element i."),
             ("sentinel", "a + n", "One past n elements."),
             ("distance", "end - start", "Count elements in one array."),
             ("row pointer", "int (*r)[3]", "Stride by three ints."),
             ("restricted path", "int *restrict dst", "Observe the access promise for modified objects.")],
            ("Replace *(src + i) by src[i].", "Both expressions read the same element.",
             "Add a fourth source element.", "Grow dst as well or the count would authorize an out-of-bounds write."),
            ("Read the matching source element on each iteration.", "*(src + i)", "*src"),
            [("How far does p + 2 advance for int *p?", "Two ints", "Two bits", "Two pointer objects", "Pointer arithmetic counts elements of the pointed-to type."),
             ("Which position can be formed but never read for int a[4]?", "a + 4", "a + 3", "a + 5", "Only the first position past the end is permitted as a sentinel."),
             ("What survives grid decay for int grid[2][3]?", "Row width three", "Outer count two", "An int **", "The pointed-to type is an array of three ints."),
             ("Which call respects the starter contract for n = 3?", "Distinct arrays of three", "Identical arrays", "One shared element", "The two paths must not read and write the same element here."),
             ("Which reads element i?", "*(src + i)", "*src", "*src + i", "Dereference after advancing. A plain *src keeps reading element zero.")]),
        _chapter(
            7, "strings-buffers", "NUL-terminated strings, bounded buffers and strtol",
            "Track capacity, payload length and the terminating byte separately while editing and parsing text.",
            r"""A C string ends at the first zero byte, written `'\0'`.
The character `'0'` is a printable digit with a different value.
NULL represents a null pointer constant. An empty string still needs an accessible zero byte.

A literal such as "cat" creates an array with static storage duration.
Implementations often place literals in .rodata and may share their storage.
Modification through any pointer has undefined behavior. Use const char * for a view.
An array initialized from the literal owns a separate writable copy.

strlen from string.h walks until NUL. Its result counts bytes before that point.
An embedded zero ends the string early. A multibyte character can consume several bytes.
A missing terminator can send the scan beyond the object. Establish termination before calling strlen.""",
            """char word[6] = "cat"
index      0   1   2   3   4   5
         +---+---+---+---+---+---+
         | c | a | t | 0 | 0 | 0 |
         +---+---+---+---+---+---+
strlen     <---3--->   ^
sizeof     <---------6----------->""",
            _program("Cat 3 6", r"""char word[6] = "cat";
word[0] = 'C';
printf("%s %zu %zu\n", word, strlen(word), sizeof word);""", "string"),
            ("Move bytes with an explicit count",
             """memcpy copies exactly n bytes between nonoverlapping ranges.
memmove handles overlap as if it first saved the original bytes elsewhere.
Neither examines the contents or appends a terminator.
Both require enough accessible storage for the requested count.
For a complete string include strlen(s) + 1 bytes.

To remove the first letter of a four-letter word, copy the last three letters and the zero.
The source starts one byte later than the destination and the ranges overlap.
A second copy below goes to a separate array, so memcpy suffices.
For formatted output use snprintf from stdio.h and test its return against capacity."""),
            _program("ear", """char word[] = "pear";
memmove(word, word + 1, strlen(word));
char copy[4];
memcpy(copy, word, sizeof copy);
puts(copy);""", "string"),
            "A declaration such as `char s[3] = \"cat\"` fits the letters but omits the terminator in C.",
            "Let the compiler infer the bound with char s[] or reserve a fourth byte explicitly.",
            _program("42", r"""const char *text = "42";
char *end;
errno = 0;
long value = strtol(text, &end, 10);
if (end == text || *end != '\0' || errno == ERANGE)
    return 1;
if (value < 0 || value > 100) return 1;
printf("%ld\n", value);""", "errno stdlib"),
            ("Accept a decimal score from zero to one hundred with no trailing characters.",
             """text --> [4][2][0]
                digits ^
                       end
return   42
errno    0
range    0 <= 42 <= 100""",
             """strtol from stdlib.h skips leading whitespace and accepts an optional sign.
Base ten avoids interpreting leading zeros as octal. Clear errno first because success need not clear it.
No conversion leaves end equal to text. A leftover character indicates an incomplete parse.
ERANGE signals a result outside long's range. Check application bounds separately before narrowing.
For a digits-only grammar, reject leading whitespace and signs as an additional step."""),
            [("length", "strlen(s)", "Requires a terminated string."),
             ("format", "snprintf(dst, cap, fmt, ...)", "Check for negative or at least cap."),
             ("copy", "memcpy(d, s, n)", "Disjoint byte spans."),
             ("move", "memmove(d, s, n)", "Overlap allowed."),
             ("convert", "strtol(s, &end, 10)", "Inspect the first unused character."),
             ("range", "errno == ERANGE", "Check immediately after conversion.")],
            ('Use "42ms".', "end points to m and the parser rejects the suffix.",
             'Use "000".', "The parser consumes three digits and accepts a valid zero."),
            ("Parse the score using decimal place values.", "&end, 10", "&end, 16"),
            [("What is strlen of an empty string?", "0", "1", "Undefined", "The terminator is at index zero and contributes nothing to length."),
             ("Which handles overlapping spans?", "memmove", "memcpy", "strlen", "memmove preserves the original source bytes during a move."),
             ("Which declaration gives a writable copy?", 'char a[] = "x";', 'char *a = "x";', 'const char *a = "x";', "Array initialization creates separate storage."),
             ("How do you recognize no conversion?", "end == text", "value == 0", "errno == 0", "A valid zero also returns zero. Check the end pointer."),
             ("Which base reads 42 as four tens plus two?", "10", "16", "8", "Base ten gives 42. Base sixteen computes four times sixteen plus two, or 66.")]),
        _chapter(
            8, "structs-alignment", "Struct alignment, flexible arrays and tagged unions",
            "Locate fields by offset, account for padding and pair variable-sized data with a trustworthy length.",
            """A struct groups named members into one object. Ordinary fields appear in declaration order.
Use a dot on an object and an arrow on a pointer. p->id means (*p).id.
Designated initializers name fields explicitly and omitted members receive zero initialization.

Every complete object type has an alignment requirement.
_Alignof(T) reports it in bytes. A compiler can insert gaps to satisfy a field's alignment.
There is no padding before the initial member. Tail padding can keep array elements aligned.
offsetof from stddef.h measures the offset of an ordinary member from the start in bytes.
Do not apply it to a bit-field.

Sketch the layout below for a target with four-byte ints aligned to four.
Then use the program to test portable relationships independent of the exact offsets.""",
            """struct Record { char kind; int id; char flag; };
offset     0  1  2  3  4  5  6  7  8  9 10 11
          [K][.][.][.][I][I][I][I][F][.][.][.]
              internal                 tail
array     |<----------- stride 12 ----------->|
next      12 is a multiple of four""",
            _program("7 1", r"""struct Record r = {.kind = 'A', .id = 7};
struct Record *p = &r;
printf("%d %d\n", p->id,
       offsetof(struct Record, id) % _Alignof(int) == 0);""", "stddef",
                     "struct Record { char kind; int id; char flag; };"),
            ("Share storage with an explicit tag",
             """A union provides space for its largest member plus any required padding.
Its members start at the same address. A write changes the shared representation.
An enum tag next to the union tells readers which interpretation the producer intended.
Maintain the invariant whenever a variant changes. C does not update the tag for you.

A switch lets each branch use the matching field and format.
Reading a different member can reinterpret bytes and can encounter a trap representation.
Use an explicit conversion when the goal is a numeric conversion.
For external data validate the tag before selecting a payload."""),
            _program("12", r"""struct Value v = {.tag = COUNT, .data.count = 12};
switch (v.tag) {
case COUNT: printf("%d\n", v.data.count); break;
case LETTER: printf("%c\n", v.data.letter); break;
default: return 1;
}""", "", """enum Kind { COUNT, LETTER };
struct Value {
    enum Kind tag;
    union { int count; char letter; } data;
};"""),
            "memcmp on entire structs can compare padding bytes that differ even when all named fields match.",
            "Compare the meaningful fields individually. Encode protocol bytes explicitly to control offsets and byte order.",
            _program("3 ABC", r"""size_t n = 3;
if (n > SIZE_MAX - sizeof(struct Packet)) return 1;
struct Packet *p = malloc(sizeof *p + n);
if (!p) return 1;
p->len = n;
memcpy(p->bytes, "ABC", n);
printf("%zu %.*s\n", p->len, (int)p->len, p->bytes);
free(p);""", "stdint stdlib string", "struct Packet { size_t len; char bytes[]; };"),
            ("Allocate one header and enough space for three payload bytes. The payload carries no terminator.",
             """allocation base
     |
     v
     [ len = 3 ][ A ][ B ][ C ]
                 ^         ^
              bytes[0]   bytes[2]
display limit = 3""",
             """A flexible array member comes last in a struct with at least one other named member.
sizeof accounts for the fixed part including possible padding. Add space for the actual elements.
For wider elements check n against (SIZE_MAX - header) / element_size before multiplying.
The precision in %.*s limits reads here to three bytes. Three fits in int.
For arbitrary binary data including zeros use fwrite with an explicit length.
Ordinary structure assignment does not copy a dynamic tail as a sequence of elements."""),
            [("member", "obj.id", "Select a field by name."),
             ("arrow", "p->id", "Select through a pointer."),
             ("offset", "offsetof(T, id)", "Measure member displacement."),
             ("alignment", "_Alignof(T)", "Required alignment in bytes."),
             ("variant", "union Data", "Overlap member storage."),
             ("flexible tail", "char bytes[]", "Supply extra storage at allocation.")],
            ("Move flag beside kind in the diagram.", "On the illustrated ABI the two chars can share the first four-byte region, reducing stride to eight.",
             "Reduce n to two.", "Only A and B are copied and the precision limits display to AB."),
            ("Use the complete payload length as the display precision.", "(int)p->len,", "(int)p->len - 1,"),
            [("Why can a struct have tail padding?", "Align the next array element", "Store a tag automatically", "Terminate every member", "The array stride must permit the next element to begin suitably aligned."),
             ("What equals p->id?", "(*p).id", "*p.id", "&p", "The dot operator binds more tightly than unary indirection."),
             ("Which reports a field's byte displacement?", "offsetof", "_Alignof", "strlen", "offsetof measures from the structure base."),
             ("What tracks the intended union member here?", "An explicit enum tag", "sizeof", "A hidden field", "The program maintains the tag together with the payload."),
             ("How many nonzero bytes may %.*s print at precision three?", "At most three", "Exactly two", "Unlimited", "Precision caps the number of bytes displayed. All three payload bytes are nonzero.")]),
        _chapter(
            9, "heap-ownership", "Stack and heap lifetimes, realloc and ownership",
            "Track the one path responsible for release, grow a buffer without losing it and invalidate old aliases.",
            """Automatic locals typically live on a stack. Allocated objects typically come from a heap.
C specifies their lifetimes independently of that physical arrangement.
An ordinary local lasts through its block activation. Each recursive call gets its own instance.
An allocation survives the function that created it until release or successful replacement.

malloc from stdlib.h returns uninitialized storage or a null pointer on failure for a positive request.
Use sizeof *p so a change to the element type also changes the allocation size.
In C the void pointer result converts directly to an object pointer.
Write each element before reading its value.

Document who owns the allocation and who merely borrows access.
A borrower must finish before the owner releases or replaces the object.
Copying the pointer creates another path to the same allocation.""",
            """make_pair activation        allocated storage
local p [address] --------> [ 5 ][ 8 ]
            |
            +-- return address
caller pair [address] ----> [ 5 ][ 8 ]
local p has ended             still live
free(pair)                    lifetime ends""",
            _program("13", r"""int *pair = make_pair();
if (!pair) return 1;
printf("%d\n", pair[0] + pair[1]);
free(pair);
pair = NULL;""", "stdlib", """static int *make_pair(void) {
    int *p = malloc(2 * sizeof *p);
    if (!p) return NULL;
    p[0] = 5;
    p[1] = 8;
    return p;
}"""),
            ("Calculate a representable allocation size",
             """Unsigned size arithmetic can wrap before malloc sees the requested byte count.
For a nonzero element size, divide SIZE_MAX by that size before multiplying.
Reject a negative signed count before converting it to size_t.
Choose an explicit policy for zero length, such as keeping a null pointer and count zero.

calloc accepts a count and element size separately and initializes all bits to zero.
That gives integer zeros. Portable code initializes pointer and floating fields explicitly when needed.
free accepts NULL or a live allocation base returned by the allocation family.
An interior address, a local array and a previously released address are invalid arguments."""),
            _program("0 9", r"""size_t count = 3;
int *p = NULL;
if (!count || count > SIZE_MAX / sizeof *p) return 1;
p = calloc(count, sizeof *p);
if (!p) return 1;
p[2] = 9;
printf("%d %d\n", p[0], p[2]);
free(p);""", "stdint stdlib"),
            "With p = realloc(p, bytes), a failed positive-size request overwrites the only pointer to the original block.",
            "Keep the result in a temporary. On failure retain or release the original according to the caller's contract.",
            _program("7 11", r"""int *p = malloc(sizeof *p);
if (!p) return 1;
p[0] = 7;
size_t count = 2;
if (count > SIZE_MAX / sizeof *p) {
    free(p);
    return 1;
}
int *tmp = realloc(p, count * sizeof *p);
if (!tmp) {
    free(p);
    return 1;
}
p = tmp;
*(p + 1) = 11;
printf("%d %d\n", p[0], p[1]);
free(p);
p = NULL;""", "stdint stdlib"),
            ("Double a one-element allocation. This caller releases the original and exits if growth fails.",
             """before       p --> [7]
failure      p --> [7]        tmp = NULL
success      old lifetime ends
             tmp --> [7][?]
commit       p   --> [7][11]
release      p = NULL""",
             """On success realloc preserves bytes up to the smaller of the two sizes.
Initialize the added region before reading it. Rebuild any interior pointers from saved indices.
Even if the numerical address appears unchanged, the old object's lifetime has ended.
Assigning NULL after free clears just that variable. It cannot repair other aliases.
Handle a requested size of zero separately with free to avoid C17's implementation-dependent corner cases."""),
            [("allocate", "malloc(bytes)", "Check before writing."),
             ("zero-fill", "calloc(n, sizeof *p)", "Initialize every bit to zero."),
             ("resize", "realloc(p, bytes)", "Use a temporary and positive size."),
             ("release", "free(p)", "Release a live allocation once."),
             ("clear", "p = NULL", "Remove the stale value from this slot."),
             ("limit", "SIZE_MAX / sizeof *p", "Largest count whose byte size fits size_t.")],
            ("Change the initial value to 21.", "Successful growth preserves it and prints 21 11.",
             "Need to keep a pointer to element zero across growth?", "Save index zero and recompute &p[0] after committing tmp."),
            ("Initialize the newly added element to eleven without changing the preserved first element.",
             "*(p + 1) = 11", "*p + 1 = 11"),
            [("Who releases make_pair's successful result?", "Caller", "Returning function", "Compiler automatically", "The caller takes ownership of the returned allocation."),
             ("Which call accepts a null pointer as a no-op?", "free(NULL)", "strlen(NULL)", "puts(NULL)", "free explicitly permits a null pointer."),
             ("What survives failed positive-size realloc?", "Original allocation", "Only the new allocation", "Neither allocation", "Failure leaves the original object unchanged."),
             ("Which check prevents count times size wrapping for positive size?", "count <= SIZE_MAX / size", "count > 0", "size > 1", "Division checks representability before multiplication."),
             ("Which slot is new after growing from one int to two?", "p[1]", "p[0]", "p[2]", "The expression *p + 1 is a computed value. Parenthesize p + 1 before dereferencing to designate the second element.")]),
        _chapter(
            10, "enums-typedefs-storage", "typedef, enum, storage classes and linkage",
            "Give states readable names and predict which declarations share identity across calls and translation units.",
            """Separate three questions when reading a declaration.
Scope tells you where a name is visible.
Linkage tells you which declarations refer to the same entity.
Storage duration tells you how long storage for an object lasts.

A typedef introduces an alias for an existing type. It creates no object or independent runtime tag.
Structure and enumeration tags have a separate namespace from ordinary identifiers.
This allows the same spelling for a tag and its typedef name.
In C17 enumeration constants have type int and their values must fit in int.
The first defaults to zero. Each omitted value follows the preceding one by one.
The compatible integer type of the enum itself is implementation-defined.
Use explicit values and a defined encoding for persistent or transmitted state.""",
            """typedef enum State { IDLE, BUSY = 4, DONE } State;
             tag      0      4          5     alias
                                              |
State current = DONE; <-----------------------+
current [ value 5 ]      one object""",
            _program("0 4 5", r"""State current = DONE;
printf("%d %d %d\n", IDLE, BUSY, (int)current);""", "",
                     "typedef enum State { IDLE, BUSY = 4, DONE } State;"),
            ("Compare automatic and static locals",
             """An ordinary block variable has automatic storage duration by default.
The explicit auto storage class in C17 still requires a type. It performs no type inference.
An uninitialized automatic int has an indeterminate value. Initialize it before reading.
A block static has the same local visibility but keeps its value across calls.
Both of these local names have no linkage.

Objects of static storage duration are initialized before program startup.
An omitted initializer for a static int yields zero. Static pointer objects default to a null pointer.
A static initializer must meet C's constant initialization rules. A runtime function call cannot supply it.
A shared mutable counter needs synchronization if multiple threads update it concurrently."""),
            _program("1/1 1/2", r"""sample();
putchar(' ');
sample();
putchar('\n');""", "", r"""static void sample(void) {
    auto int local = 0;
    static int total;
    ++local;
    ++total;
    printf("%d/%d", local, total);
}"""),
            "Putting a file-scope static counter definition in a shared header gives each translation unit its own counter.",
            "For shared state put an extern declaration in the header and supply one external definition in a source file.",
            _program("1 2 2", r"""int first = advance();
int second = advance();
printf("%d %d %d\n", first, second, visits);""", "", """extern int visits;
int visits = 0;
static int step = 1;

static int advance(void) {
    visits += step;
    return visits;
}"""),
            ("Model a public counter with a private step in one file. Each call updates the same object.",
             """header           extern int visits;
                          |
counter.c        int visits = 0;    static int step = 1;
                      ^                       |
advance()             +-----------------------+
calls                 0 -> 1 -> 2
main                  first=1 second=2 visits=2""",
             """A translation unit includes a source file and the headers incorporated by preprocessing.
At file scope static gives step and advance internal linkage. Other files can reuse those names independently.
The declaration extern int visits refers here to the object defined by int visits = 0.
An extern declaration with an initializer at file scope is itself a definition.
A plain file-scope int visits without initializer is a tentative definition. Avoid placing it in a shared header.
To split this program, also expose an advance prototype and remove static from its definition.
Keep the calls in separate statements so evaluation order determines the printed sequence unambiguously."""),
            [("alias", "typedef unsigned Count;", "Give unsigned another spelling."),
             ("enumeration", "enum Mode { OFF, ON };", "Define named integer constants."),
             ("automatic", "auto int x = 0;", "Initialize per block entry."),
             ("persistent local", "static int calls;", "Retain state across calls."),
             ("internal linkage", "static int step = 1;", "At file scope limit identity to one translation unit."),
             ("external declaration", "extern int visits;", "Refer here to one shared definition."),
             ("thread storage", "_Thread_local int n;", "At file scope provide a distinct instance per thread.")],
            ("Set step to two.", "The first call returns two, the next four and visits remains four.",
             "Move step into advance as static int step = 1.", "The output stays the same while only advance can name step."),
            ("Accumulate each step into the existing counter instead of resetting it.", "visits += step", "visits = step"),
            [("Does typedef allocate an object?", "No", "Once per call", "Once per program", "A typedef introduces another name for a type."),
             ("What follows BUSY = 4 without an explicit value?", "5", "0", "4", "An implicit enumerator increments the preceding value."),
             ("Which local retains state across calls?", "static int total", "auto int total", "int total = 0", "A block static has static storage duration."),
             ("What linkage does a file-scope static function have?", "Internal", "External", "None", "Its name identifies a function within that translation unit."),
             ("What does visits += step do here?", "Add to the previous total", "Reset to step", "Create a local", "The same file-scope object survives both calls. Compound assignment reads its previous value before storing the sum.")]),
    ]
