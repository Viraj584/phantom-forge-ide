"""C17 lectures. Render the API cards and editor programs from the same examples."""


def _program(headers, definitions, statements):
    includes = "".join(f"#include <{name}.h>\n" for name in headers.split())
    helpers = definitions.strip() + "\n\n" if definitions else ""
    lines = "\n".join("    " + line if line else "" for line in statements.strip().splitlines())
    return f"{includes}\n{helpers}int main(void) {{\n{lines}\n    return 0;\n}}\n"


def _lesson(number, slug, minutes, title, summary, *, model, diagram, example,
            steps, experiment, trace, comparison, trap, fix, starter, walkthrough,
            systems, exercises, api, questions):
    cards = [dict(name=name, signature=signature, summary=description)
             for name, signature, description in api]
    rows = "\n".join(f"| `{name}` | `{sig}` | {desc} |" for name, sig, desc in api)
    choices = "\n".join(f"| `{name}` | {use} | {limit} |" for name, use, limit in comparison)
    quiz = []
    for i, (kind, prompt, options, answer, why, *code) in enumerate(questions, 1):
        quiz.append(dict(id=f"c-m{number:02}-q{i}", kind=kind, question=prompt,
                         options=options.split("|"), answer=answer, explanation=why))
        if code:
            quiz[-1]["code"] = code[0]

    body = f"""### 1. {title}

{summary}

{model}

**Draw the state before executing the first instruction.**

```text
{diagram}
```

**First experiment**

Cover the output comments and predict each line before running the program.

```c
{example.rstrip()}
```

**Trace the evaluation**

1. {steps[0]}
2. {steps[1]}
3. {steps[2]}

### 2. {experiment[0]}

{experiment[1]}

```c
{experiment[2].rstrip()}
```

**Follow the change one step at a time.**

```text
{trace}
```

{experiment[3]}

| API / Approach | Use it for | Boundary to check |
| --- | --- | --- |
{choices}

> **Famous Trap + Official Fix**
>
> **Trap.** {trap}
>
> **C17 fix.** {fix}

### 3. Lab · {walkthrough[0]}

{walkthrough[1]}

```c
{starter.rstrip()}
```

**Read the program in execution order.**

1. {walkthrough[2]}
2. {walkthrough[3]}
3. {walkthrough[4]}

**Standard library reference**

The signatures below show representative calls. Match each return value to its job.

| Function | Call | Contract |
| --- | --- | --- |
{rows}

### 4. Systems / Kernel connection · {systems[0]}

{systems[1]}

```text
{systems[2]}
```

{systems[3]}

**Practice with the starter**

Make each change independently. Restore the original program between runs.

**A. Predict a change**

{exercises[0]}

**Check your reasoning**

{exercises[1]}

**B. Test a boundary**

{exercises[2]}

**Check your reasoning**

{exercises[3]}
"""
    return dict(id=f"c-{number:02}-{slug}", order=10 + number, language="c",
                module=number, day=1 if number <= 4 else 2 if number <= 7 else 3,
                sprint_minutes=minutes, title=f"M{number} · {title}", summary=summary,
                body_md=body, builtins=cards, starter=starter, quiz=quiz)


_PRINT = ("printf", 'printf("%zu", n)', "Print a size_t and return the character count or a negative error.")
_PUTS = ("puts", "puts(message)", "Write a string and newline to stdout. EOF signals failure.")
_COPY = ("memcpy", "memcpy(dst, src, n)", "Copy n bytes between valid, nonoverlapping ranges.")
_MOVE = ("memmove", "memmove(dst, src, n)", "Copy n bytes as if through temporary storage. Overlap is allowed.")
_SET = ("memset", "memset(dst, c, n)", "Fill n bytes with c converted to unsigned char.")
_ALLOC = ("malloc", "malloc(bytes)", "Request uninitialized storage. Check for NULL before use.")
_FREE = ("free", "free(p)", "Release a live allocation by its base pointer. NULL is accepted.")
_LENGTH = ("strlen", "strlen(s)", "Count bytes before the first NUL in a valid string.")
_FORMAT = ("snprintf", 'snprintf(buf, cap, "%s", s)', "A nonnegative result counts bytes needed excluding NUL. A result at least cap signals insufficient space.")


def lessons():
    return [
        _lesson(
            1, "pointers", 30, "Stack memory, typed objects and pointers",
            "Follow an address from a local variable through a function call and back.",
            model="""Draw a box for every object, including the pointer itself.
An int stores a number. An int pointer can store the address of that number.
In a declaration, `int *p` describes the type of p.
In an expression, `*p` designates the object reached by following p.

Here is one possible stack layout with four-byte ints and eight-byte pointers.
C specifies object lifetimes even when an optimizer keeps values in registers.
The addresses and gaps are illustrative.""",
            diagram="""address   object    stored value
0x1000    hp        [50] <----------------+
0x1004    copy      [50]                  |
0x1008    p         [0x1000] -------------+
          &p        0x1008
          &hp       0x1000""",
            example=_program("stdio", "", r"""
int hp = 50;
int copy = hp;
int *p = &hp;
*p += 7;
printf("%d %d\n", hp, copy); // Output: 57 50
printf("%d\n", p == &hp);    // Output: 1"""),
            steps=("Copying hp snapshots its current value into independent storage.",
                   "Taking its address gives p a route back to the original box.",
                   "The compound assignment reads 50 through p and writes 57 to the same box."),
            experiment=("What crosses a call boundary?",
                        "C passes arguments by value. Copying an address lets two pointer objects reach the same target. Reassign the parameter and watch which change survives.",
                        _program("stdio", """static void edit(int *slot) {
    *slot = 9;
    slot = NULL;
}""", r"""
int x = 2;
int *p = &x;
edit(p);
printf("%d\n", x);         // Output: 9
printf("%d\n", p == &x);   // Output: 1"""),
                        "To replace the caller's pointer, return a new pointer or pass its address as an `int **`. The replacement must still designate live storage when used."),
            trace="""enter    p ----> x [2] <---- slot
store    p ----> x [9] <---- slot
rebind   p ----> x [9]       slot ----> NULL
return   p ----> x [9]       slot gone""",
            comparison=[("int x", "Independent value", "Changes stay local"),
                        ("const int *p", "Read through p", "Other aliases can still write a mutable target"),
                        ("int *const p", "Fixed pointer", "Target may be writable"),
                        ("int **out", "Replace a pointer", "Validate each level before following it")],
            trap="Returning `&local` from a function leaves the caller with an expired target. A non-null check cannot establish lifetime.",
            fix="Return the integer by value or accept writable storage owned by the caller. Document whether NULL means no destination.",
            starter=_program("stdio", """static int read_hp(const int *source, int *out) {
    if (!source || !out) {
        return 0;
    }
    *out = *source;
    return 1;
}""", r"""
int hp = 50;
int saved = -1;
int *p = &hp;

if (!read_hp(p, &saved)) {
    return 1;
}
*p *= 2;
printf("%d %d\n", hp, saved); // Output: 100 50

int ok = read_hp(NULL, &saved);
printf("%d %d\n", ok, saved); // Output: 0 50"""),
            walkthrough=("Save a snapshot through an output parameter", "Separate success from the integer being returned. Even zero could be a valid health reading.",
                         "Both locals in main remain alive throughout the call.",
                         "The assignment reads the source once. Later writes through p leave saved unchanged.",
                         "The rejected call takes the early return before either dereference. The previous snapshot survives."),
            systems=("Borrowing a buffer", "A synchronous driver helper can borrow a caller's buffer while the caller waits. Queuing a pointer for later use changes the lifetime requirement.",
                     """caller frame -> local buffer
submit       -> queue stores address
return       -> local lifetime ends
worker       -> too late to use that address""",
                     "A deferred operation can own a copy or keep a reference to longer-lived storage until completion. In X-Ray, look for the store through the argument. Inlining may remove the whole call."),
            exercises=("Move the doubling above the first call. What does saved hold?", "Both readings are 100. The copy observes the value at call time.",
                       "Pass NULL as the second argument of the last call instead of the first.", "With a valid source and missing destination, the second guard rejects the call. The result remains 0 50."),
            api=[_PRINT, _PUTS, _FORMAT, _COPY, ("strtol", "strtol(s, &end, 10)", "Store the first unparsed position through a char **. Check conversion and range.")],
            questions=[
                ("predict", "What does this snippet print?", "10|15|5|An address", 1, "The write through p updates x directly.",
                 'int x = 10;\nint *p = &x;\n*p += 5;\nprintf("%d", x);'),
                ("concept", "What type is &p for an int *p?", "int|int *|int **|void", 2, "Taking the address adds a pointer level."),
                ("bug", "Why is `int *p; *p=42;` invalid for an uninitialized automatic p?", "No live target established|42 is too large|Missing cast|Pointers are immutable", 0, "Using this indeterminate pointer has undefined behavior."),
                ("predict", "Two pointers alias x. One stores 8 and the other then adds 3. What is x?", "8|3|Unknown|11", 3, "Both operations use the same object in sequence."),
                ("concept", "Which argument matches %p for an int pointer p?", "*p|(void *)p|sizeof p|&p as int **", 1, "The variadic conversion expects a void pointer."),
            ],
        ),
        _lesson(
            2, "arrays-strings", 30, "Array stride and NUL-terminated strings",
            "Track element counts, byte capacities and string lengths separately.",
            model="""An array reserves adjacent slots of one type.
In most expressions its name converts to a pointer to the first element.
Adding one steps over one complete element.
Indexing `a[i]` means `*(a + i)`.

Assume four bytes per int in this drawing.
The end pointer is useful for comparisons inside a traversal.
Reading through it would step outside the array.""",
            diagram="""index       0       1       2       3
address   1000    1004    1008    1012
value     [11]    [22]    [33]    end
           ^               ^       ^
           a               a+2     a+3""",
            example=_program("stdio", "", r"""
int a[] = {11, 22, 33};
size_t n = sizeof a / sizeof a[0];
int *end = a + n;
printf("%d\n", end[-1]); // Output: 33
printf("%td\n", end - a); // Output: 3"""),
            steps=("sizeof preserves the array type here. Dividing by the slot size gives three.",
                   "Stepping back from end reaches a real element at index two.",
                   "Pointer subtraction within this array measures elements. %td prints ptrdiff_t."),
            experiment=("Where does a string stop?", "The array object can continue past the logical end. A zero byte terminates a C string, while the digit '0' is ordinary text.",
                        _program("stdio string", "", r"""
char s[6] = "cat";
printf("%zu %zu\n", sizeof s, strlen(s)); // Output: 6 3
s[1] = '\0';
puts(s);                 // Output: c
printf("%c\n", s[2]);    // Output: t"""),
                        "A parameter declared `char s[6]` adjusts to a pointer. Inside that function sizeof s measures a pointer. Pass capacity separately."),
            trace="""offset    0   1   2   3   4   5
initial  [c] [a] [t] [0] [0] [0]
write    [c] [0] [t] [0] [0] [0]
scan      ^---stop
tail              t still present""",
            comparison=[("strlen", "Logical byte length", "Needs a reachable NUL"),
                        ("sizeof", "Storage size", "Check whether the expression is an array"),
                        ("memchr", "Search a bounded span", "Supply the readable byte count"),
                        ("snprintf", "Format into a buffer", "Check errors and truncation")],
            trap="`char s[3] = \"cat\";` fits the letters alone. Passing s to puts reads beyond the object looking for NUL.",
            fix="Let the compiler infer the size with `char s[] = \"cat\";`. For raw bytes, search within the known extent before treating them as text.",
            starter=_program("stdio string", """static int prefix(char *s, size_t cap, char c) {
    size_t n = strlen(s);
    if (n + 1 >= cap) {
        return 0;
    }
    memmove(s + 1, s, n + 1);
    s[0] = c;
    return 1;
}""", r"""
char tag[5] = "cat";
if (!prefix(tag, sizeof tag, '#')) {
    return 1;
}
puts(tag); // Output: #cat

int ok = prefix(tag, sizeof tag, '+');
printf("%d %s\n", ok, tag); // Output: 0 #cat"""),
            walkthrough=("Insert one character in place", "Require a valid writable string and its actual array capacity. Reserve space for both the prefix and the terminator.",
                         "Three letters plus NUL occupy four slots. The fifth permits insertion.",
                         "Move all four bytes right. The ranges overlap, so memmove preserves unread input.",
                         "The second insertion needs six slots. Check before moving to preserve the old string."),
            systems=("Packet payloads", "Network reads deliver counts. A payload may contain embedded zeros or fill every available slot.",
                     """receive -> [A][0][B][C]   count 4
strlen  -> 1
binary  -> process all 4 bytes
text    -> validate encoding and termination""",
                     "A length-aware parser carries the remaining count with the cursor. Check the requested field length before advancing."),
            exercises=("Grow tag to six bytes.", "The second insertion succeeds and prints 1 +#cat.",
                       "Start with an empty string.", "The first move copies one byte, the terminator. Both insertions fit and the final string is +#."),
            api=[_LENGTH, _MOVE, _COPY, _FORMAT, _PUTS, ("memchr", "memchr(p, 0, n)", "Find the first zero byte within n bytes or return NULL.")],
            questions=[
                ("predict", "With four-byte ints and a base at 0x1000, where is a[3] in a four-int array?", "0x1003|0x1008|0x100C|0x1010", 2, "Three strides add twelve bytes."),
                ("concept", "What does sizeof a measure inside void f(int a[10])?", "Pointer size|Ten ints|Length|First int", 0, "Array parameters adjust to pointers."),
                ("bug", "Which copy handles overlapping ranges?", "strcpy|memcpy|strcat|memmove", 3, "memmove preserves the original source bytes."),
                ("predict", "For char s[8] = \"hi\", what is strlen(s)?", "8|2|3|7", 1, "The first NUL occurs at index two."),
                ("bug", "Which operation on a three-int array a accesses outside it?", "a+3|a[2]|*(a+3) as a value|sizeof a", 2, "The end pointer cannot supply an element."),
            ],
        ),
        _lesson(
            3, "structs-alignment", 30, "Struct layout, padding and tagged unions",
            "Calculate member offsets and see why a record can occupy more bytes than its fields.",
            model="""A struct keeps members in declaration order.
Its first ordinary member starts at offset zero.
The implementation can insert gaps to meet alignment requirements.
A final gap can align the next element in an array.

Work through a typical ABI with four-byte ints aligned to four.
Each char occupies one byte. Dots mark padding.
The actual compiler is the authority for your target.""",
            diagram="""offset  0 1 2 3 4 5 6 7 8 9 A B
row 0  [a . . . b b b b c . . .]
row 1  [a . . . b b b b c . . .]
base   0x1000 -> 0x100C -> 0x1018
stride 12 bytes""",
            example=_program("stdio stddef", """struct Row {
    char a;
    int b;
    char c;
};""", r"""
// Output assumes the ABI above.
printf("%zu\n", offsetof(struct Row, b)); // Output: 4
printf("%zu\n", sizeof(struct Row));      // Output: 12
printf("%zu\n", _Alignof(struct Row));    // Output: 4"""),
            steps=("After a, offset one needs three extra bytes to reach four.",
                   "b ends just before offset eight. c takes that byte.",
                   "Round nine up to twelve so the next b will also be aligned."),
            experiment=("Can declaration order save space?", "Place the strictest member first. Check whether the remaining fields can share one alignment interval.",
                        _program("stdio stddef", """struct Small {
    int b;
    char a;
    char c;
};""", r"""
struct Small rows[2] = {{.b = 7}, {.b = 8}};
printf("%d\n", rows[1].b); // Output: 8
// Same illustrative ABI
printf("%zu\n", sizeof rows); // Output: 16"""),
                        "This saves four bytes per record on the example target. Reordering exported fields can break existing binary clients, even when source names stay identical."),
            trace="""start   [b b b b]
append  [b b b b a c]
round   [b b b b a c . .]
pair    [row 0   ][row 1   ]
total   8 + 8 -> 16""",
            comparison=[("struct", "Simultaneous fields", "Include padding in stride"),
                        ("union", "Alternative values", "Track which member was stored"),
                        ("offsetof", "Byte displacement", "Avoid bit-fields"),
                        ("_Alignof", "Required alignment", "Target dependent")],
            trap="memcmp over two structs can report a difference even when every logical field compares equal. Padding bytes can differ.",
            fix="Compare members explicitly. Encode external data field by field with defined widths and byte order.",
            starter=_program("stdio", """enum Kind { COUNT, LETTER };
struct Value {
    enum Kind kind;
    union {
        int count;
        char letter;
    } data;
};

static void show(struct Value v) {
    switch (v.kind) {
    case COUNT:
        printf("%d\\n", v.data.count);
        break;
    case LETTER:
        printf("%c\\n", v.data.letter);
        break;
    }
}""", """
struct Value v = {.kind = COUNT, .data.count = 42};
show(v); // Output: 42

v = (struct Value){.kind = LETTER, .data.letter = 'Q'};
show(v); // Output: Q"""),
            walkthrough=("Dispatch on a tag", "Store one of two alternatives in shared space. Keep the discriminating enum beside that space.",
                         "The initializer selects count and records COUNT.",
                         "The switch chooses a matching format and member.",
                         "Replacing the entire struct changes both tag and payload together. The old count is no longer available."),
            systems=("Device descriptors", "A device may require a length field at a fixed byte offset. A compiler's default layout might insert an unexpected gap.",
                     """specification -> length at byte 4
compiler      -> offsetof(struct Row, b)
build         -> _Static_assert checks offset
transfer      -> encode required byte order""",
                     "Checking one offset does not establish endianness or total size. Check every required property or serialize into an explicit byte array."),
            exercises=("Add another COUNT entry with value zero.", "The tag still selects the numeric branch. Zero is a legitimate payload.",
                       "Add a third alternative for a double. What changes?", "Add a tag, union member and switch case. Recheck alignment and stride because the new member may require more space."),
            api=[_PRINT, _COPY, _SET, ("memcmp", "memcmp(a, b, n)", "Compare byte sequences lexicographically as unsigned bytes."), ("fwrite", "fwrite(buf, 1, n, fp)", "Return the count of complete one-byte items written.")],
            questions=[
                ("predict", "Under the illustrated ABI, where does c start in Row?", "5|8|9|12", 1, "b occupies bytes four through seven."),
                ("concept", "Why include tail padding?", "Terminate strings|Store a tag|Align successive array elements|Count fields", 2, "The next record starts one sizeof stride away."),
                ("concept", "Which type shares storage among alternatives?", "union|struct|enum|array", 0, "Union members begin at the same location."),
                ("bug", "What can defeat bytewise equality of equal records?", "Field names|Braces|Member order in source initializers|Padding", 3, "Padding can contain different bytes."),
                ("predict", "With an eight-byte stride, how many bytes do five records occupy?", "32|40|48|64", 1, "Stride already includes padding."),
            ],
        ),
        _lesson(
            4, "dynamic-mem", 35, "Heap allocation, ownership and resizing",
            "Grow an array without losing the original allocation when a request fails.",
            model="""An automatic pointer and its allocated target have different lifetimes.
The pointer disappears on return. The allocation survives until released.
Give one owner responsibility for cleanup and label other pointers as borrowers.

For a positive count, calculate bytes from the pointed-to type.
Check multiplication before evaluating it.
Otherwise unsigned wrap can turn a large request into a small allocation.""",
            diagram="""stack                 allocated storage
owner p ----+-------> [0][0][0]
borrow q ---+             ^
                          p + 1
free(p) ------------> storage lifetime ends
                      both routes expire""",
            example=_program("stdio stdlib", "", r"""
int *p = calloc(3, sizeof *p);
if (!p) return 1;
int *q = p + 1;
*q = 6;
printf("%d %d\n", p[0], p[1]); // Output: 0 6
free(p);"""),
            steps=("calloc clears all bytes. For int this represents zero.",
                   "q borrows the second element. Its store changes p[1].",
                   "Release the base exactly once. An interior pointer is invalid input to free."),
            experiment=("How many elements fit?", "Use division to compute the greatest safe count before multiplying. A tiny artificial byte budget makes the boundary visible.",
                        _program("stdio", "", r"""
size_t budget = 15;
size_t stride = 4;
size_t max = budget / stride;
printf("%zu\n", max);     // Output: 3
printf("%d\n", 4 > max); // Output: 1"""),
                        "Substitute SIZE_MAX for the budget to check representability. Passing that test still leaves the allocator free to reject the request."),
            trace="""15 bytes -> [....][....][....][...]
3 slots  -> 12 bytes used
remainder -> 3 bytes
4 slots  -> need 16 -> reject""",
            comparison=[("malloc", "Fresh storage", "Initialize before reading"),
                        ("calloc", "Zero bytes", "All-zero bits need not represent a null pointer"),
                        ("realloc", "Resize a live block", "Positive size and checked product"),
                        ("free", "End ownership", "Invalidate every borrower")],
            trap="Assigning `p = realloc(p, bytes)` discards the only owner when a positive-size request fails.",
            fix="Store the result in a temporary. On success rebuild interior pointers from saved indices, even when the numeric base address appears unchanged.",
            starter=_program("stdio stdlib stdint", """static int grow(int **owner, size_t count) {
    if (!count || count > SIZE_MAX / sizeof **owner) {
        return 0;
    }
    int *next = realloc(*owner, count * sizeof **owner);
    if (!next) return 0;
    *owner = next;
    return 1;
}""", r"""
int *a = NULL;
if (!grow(&a, 1)) return 1;
a[0] = 17;

if (!grow(&a, 2)) {
    free(a);
    return 1;
}
a[1] = 25;
printf("%d\n", a[0] + a[1]); // Output: 42
printf("%d\n", grow(&a, 0)); // Output: 0
free(a);"""),
            walkthrough=("Commit a resize only after success", "Require owner to point to a valid pointer variable containing NULL or an allocation base.",
                         "With NULL, the first positive request works like malloc.",
                         "Growth preserves the old prefix. Initialize the new slot explicitly.",
                         "Reject zero by policy so the caller retains a clear cleanup obligation."),
            systems=("Growing a process buffer", "A library allocator can reuse space from a larger mapping. One allocation call need not cause a kernel transition.",
                     """application -> request 8 bytes
allocator   -> check available blocks
slow path   -> obtain more storage if needed
free        -> block may stay cached""",
                     "Measure live allocations separately from resident memory. Retaining a reusable block can keep the process footprint high after free."),
            exercises=("Change the second count to three. Can you print a[2]?", "Initialize it first. Growth preserves a[0] but supplies no initial integer for the extra slot.",
                       "Pass zero to the second request.", "The early return leaves a live. The caller frees it and exits with status one."),
            api=[_ALLOC, _FREE, _COPY, ("calloc", "calloc(n, size)", "Allocate an array with all bytes cleared."), ("realloc", "realloc(p, bytes)", "For positive bytes, failure leaves the original allocation intact.")],
            questions=[
                ("bug", "What can direct reassignment from realloc lose on failure?", "The type|Only padding|The sole owner|The element count variable", 2, "NULL can overwrite the last route to the block."),
                ("concept", "What does free(NULL) do?", "Nothing|Abort|Allocate|Set errno to zero", 0, "C permits a null argument."),
                ("predict", "For budget 31 and stride 8, how many complete slots fit?", "4|8|2|3", 3, "Integer division discards seven excess bytes."),
                ("bug", "Which pointer can release a live three-int malloc block based at p?", "p+1|p|p+3|&p", 1, "free requires the allocation base or NULL."),
                ("predict", "What does the starter's zero-count call do to a?", "Clears it|Frees it|Leaves it unchanged|Doubles it", 2, "The guard returns before realloc."),
            ],
        ),
        _lesson(
            5, "bitwise", 25, "Unsigned flags, masks and registers",
            "Update a field without damaging neighboring bits.",
            model="""Number bits from zero at the right.
A mask selects positions. Its meaning comes from the operator.
OR sets selected positions and XOR flips them.
AND with a complemented mask clears them.

Read these diagrams as the low eight bits of unsigned values.
The printed decimal results refer to the complete values.
Bit positions in a value are independent of byte order in memory.""",
            diagram="""position   76543210
flags      00000101    5
mask       00000010    2
OR         00000111    7
XOR again  00000101    5""",
            example=_program("stdio", "", r"""
unsigned flags = 5u;
unsigned write_bit = 1u << 1;
flags |= write_bit;
printf("%u\n", flags); // Output: 7
flags &= ~1u;
printf("%u\n", flags); // Output: 6"""),
            steps=("The shifted one selects position one.",
                   "OR preserves bits two and zero while setting one.",
                   "The complement has a zero only at position zero. AND clears that position."),
            experiment=("Extract a multi-bit field", "Read bits four through two as a three-bit integer. Remove unwanted high bits and slide the result down to bit zero.",
                        _program("stdio", "", r"""
unsigned word = 0xB6u;
unsigned mask = 7u << 2;
printf("%u\n", word & mask);        // Output: 20
printf("%u\n", (word & mask) >> 2); // Output: 5"""),
                        "An equivalent extraction shifts first and then applies 7u. Decide whether your mask is expressed in the original coordinates or the shifted ones."),
            trace="""word     10110110
mask     00011100
AND      00010100
>> 2     00000101
value    4 + 1 -> 5""",
            comparison=[("x & m", "Test any selected bit", "Compare with m to require all"),
                        ("x ^ m", "Toggle", "Repeating restores x"),
                        ("x >> k", "Unsigned division by powers of two", "Validate k first"),
                        ("x && m", "Logical truth", "Result is zero or one")],
            trap="On a 32-bit int target, `1 << 31` overflows the signed result. A shift by the promoted operand width is undefined even for unsigned values.",
            fix="Use an unsigned left operand and validate the count against its value width. Parenthesize tests like `(flags & mask) == 0`.",
            starter=_program("stdio", """static int set_mode(unsigned *word, unsigned mode) {
    const unsigned mask = 7u << 2;
    if (mode > 7u) return 0;
    unsigned kept = *word & ~mask;
    *word = kept | (mode << 2);
    return 1;
}""", r"""
unsigned word = 0xB6u;
if (!set_mode(&word, 3u)) return 1;
printf("%02X\n", word); // Output: AE

int ok = set_mode(&word, 8u);
printf("%d %02X\n", ok, word); // Output: 0 AE"""),
            walkthrough=("Replace a mode field", "Treat the word as ordinary RAM. A valid mode occupies exactly three bits.",
                         "Clearing the field leaves 0xA2. The high three and low two bits survive.",
                         "Three shifted left twice gives 0x0C. Combining yields 0xAE.",
                         "Eight needs a fourth bit. Reject it before writing any state."),
            systems=("Write-one-to-clear status", "Some devices interpret a written one as an acknowledgement. Copying the entire observed status back can clear unrelated events.",
                     """pending     00000101
ack bit 0   00000001
remaining   00000100
write both  00000101 -> would acknowledge both""",
                     "Use the device specification and platform accessors. A volatile access alone supplies neither inter-thread atomicity nor a device-specific ordering protocol."),
            exercises=("Choose mode zero.", "The field stays cleared. The first line becomes A2.",
                       "Choose mode seven for the first call.", "All three positions become one. The word is BE and the rejected update leaves it intact."),
            api=[_PRINT, _FORMAT, _PUTS, ("strtoul", "strtoul(s, &end, 16)", "Parse hexadecimal text. Check range, sign policy and trailing input."), ("putchar", "putchar(bit ? '1' : '0')", "Emit one digit and check for EOF.")],
            questions=[
                ("predict", "What is 12u & 11u?", "8|12|11|15", 0, "1100 and 1011 share the high bit only."),
                ("concept", "Which operation toggles selected bits?", "OR|AND|XOR|Logical AND", 2, "XOR with one flips a bit."),
                ("bug", "On a 32-bit unsigned int target, which shift is undefined?", "1u << 0|1u << 31|0u >> 1|1u << 32", 3, "The count must be below the width."),
                ("predict", "What is (20u >> 2) & 7u?", "4|5|7|20", 1, "Shifting yields five, which fits three bits."),
                ("concept", "Which expression clears mask m in unsigned x?", "x & ~m|x ^ m|x + m|x & m", 0, "Complement and AND preserve every unselected bit."),
            ],
        ),
        _lesson(
            6, "fn-pointers", 30, "Function pointers and generic callbacks",
            "Separate an algorithm from the operation it calls on each element.",
            model="""Read a declarator outward from its name.
In `int (*op)(int)`, the parentheses group the star with op.
The pointer designates a function taking one int and returning one int.
Removing those parentheses declares a function returning an int pointer.

A typedef gives the entire callback type a convenient name.
Assigning a function designator supplies its address.
Calling through the variable dispatches to the selected function.""",
            diagram="""op table        code              input
slot 0 --------> twice             4 -> 8
slot 1 --------> negate            4 -> -4
index 1 -------> load pointer
                 call negate(4)""",
            example=_program("stdio", """typedef int (*Operation)(int);
static int twice(int x) { return 2 * x; }
static int negate(int x) { return -x; }""", r"""
Operation ops[] = {twice, negate};
printf("%d\n", ops[0](4)); // Output: 8
printf("%d\n", ops[1](4)); // Output: -4"""),
            steps=("Both functions match the same prototype.",
                   "Indexing the array produces one function pointer.",
                   "The call supplies four to the selected body. Validate external indices before lookup."),
            experiment=("What type did the caller erase?", "A void pointer carries an object address without its element type. Recover the agreed type and preserve const qualification before reading.",
                        _program("stdio", """static int compare(const void *left, const void *right) {
    const int *a = left;
    const int *b = right;
    return (*a > *b) - (*a < *b);
}""", r"""
int a = 2, b = 8;
printf("%d\n", compare(&a, &b)); // Output: -1
printf("%d\n", compare(&b, &b)); // Output: 0"""),
                        "Each relational expression yields zero or one. Subtracting those small results gives a sign even for inputs at opposite ends of the int range."),
            trace="""left  -> int [2]
right -> int [8]
2 > 8 -> 0
2 < 8 -> 1
0 - 1 -> -1 -> left precedes right""",
            comparison=[("Operation", "Select executable behavior", "Call through a compatible type"),
                        ("void *", "Carry object context", "Recover the correct type"),
                        ("qsort", "Reorder an array", "Consistent comparison required"),
                        ("bsearch", "Find a key", "Use compatible sorted order")],
            trap="A comparator returning `a - b` can overflow signed int. Casting a callback with incompatible parameters also leaves an invalid call.",
            fix="Declare the exact comparator prototype and subtract relational results. Compare the pointed-to elements consistently on every call.",
            starter=_program("stdio stdlib", """static int order(const void *lhs, const void *rhs) {
    int a = *(const int *)lhs;
    int b = *(const int *)rhs;
    return (a > b) - (a < b);
}""", r"""
int items[] = {9, 1, 4, 4};
size_t n = sizeof items / sizeof items[0];
qsort(items, n, sizeof items[0], order);
printf("%d %d\n", items[0], items[n - 1]); // Output: 1 9

int key = 4;
int *found = bsearch(&key, items, n, sizeof items[0], order);
if (!found) return 1;
printf("%d\n", *found); // Output: 4"""),
            walkthrough=("Sort once and search by key", "The library needs a base address, element count, byte stride and ordering rule. It cannot infer any of these from a void pointer.",
                         "qsort passes addresses of elements to order. Its choice of comparisons is unspecified.",
                         "After sorting, equal values are adjacent. Their original relative order is not guaranteed.",
                         "bsearch compares the key against elements. Either matching four is acceptable."),
            systems=("Filesystem operation tables", "A filesystem can supply a table of functions implementing common operations. The caller selects behavior through the table and passes object-specific state.",
                     """file -> operations table
        read  -> implementation A
        write -> implementation B
file -> private state -> callback argument""",
                     "A missing optional operation needs a defined fallback. Keep both the callback code and its private state alive until outstanding calls finish."),
            exercises=("Reverse the comparator for both calls.", "The endpoints become 9 and 1. Search still succeeds because both calls agree.",
                       "Search for six.", "The endpoints print first. The null result triggers the guard before dereference."),
            api=[_PRINT, _PUTS, ("qsort", "qsort(a, n, width, cmp)", "Sort n elements in place."), ("bsearch", "bsearch(&key, a, n, width, cmp)", "Return a matching element pointer or NULL."), ("atexit", "atexit(cleanup)", "Register a void(void) callback for normal termination. Zero means success.")],
            questions=[
                ("bug", "What can go wrong with signed a-b in a comparator?", "Always unsigned|Signed overflow|Always zero|Memory leak", 1, "Extreme inputs can exceed the int range."),
                ("concept", "What is needed to read an int through const void *?", "A byte count alone|A function pointer|A writable cast|A live int and conversion to const int *", 3, "The caller and reader must agree on type and lifetime."),
                ("predict", "What does ops[1](3) produce in the first example?", "6|3|-3|0", 2, "Index one selects negate."),
                ("bug", "What breaks the search precondition?", "Sorting ascending and searching with descending order on distinct values|Duplicate keys|A local key|An even count", 0, "The comparator must agree with the array ordering."),
                ("predict", "What does order return for two equal ints?", "1|0|-1|Their sum", 1, "Both relational tests are false."),
            ],
        ),
        _lesson(
            7, "preprocessor-linkage", 25, "Macro expansion, headers and linkage",
            "Trace source tokens into translation units and decide which names the linker can share.",
            model="""A preprocessing directive works on tokens before ordinary C type checking.
A function-like macro substitutes arguments wherever its parameters occur.
Expansion can alter precedence and duplicate expressions.

A translation unit includes the source and the headers it pulls in.
Compile each unit separately and link their object files.
A header guard remembers inclusion only during one preprocessing run.""",
            diagram="""main.c -> include api.h -> main.o --+
                                   +--> executable
api.c  -> include api.h -> api.o ---+
          separate macro state
          shared declarations""",
            example=_program("stdio", """#define BAD(x) x * x
#define SQUARE(x) ((x) * (x))""", r"""
printf("%d\n", BAD(2 + 3));    // Output: 11
printf("%d\n", SQUARE(2 + 3)); // Output: 25"""),
            steps=("BAD expands to 2 + 3 * 2 + 3.",
                   "Multiplication binds first, giving 2 + 6 + 3.",
                   "Parenthesizing each substitution preserves addition as one operand."),
            experiment=("How many evaluations occur?", "Use a typed helper where evaluation count matters. Inline permits ordinary function semantics even when the optimizer removes call overhead.",
                        _program("stdio", """static inline int square(int x) {
    return x * x;
}""", r"""
int i = 3;
int y = square(i++);
printf("%d\n", y); // Output: 9
printf("%d\n", i); // Output: 4"""),
                        "The increment finishes before the function body runs. The helper still requires a representable square. Inline never guarantees machine-code substitution."),
            trace="""argument i++ -> value 3
caller i     -> 4
parameter x  -> 3
x * x        -> 9
return       -> y = 9""",
            comparison=[("#define", "Conditional compilation", "Textual substitution"),
                        ("static inline", "Small typed header helper", "Each unit has its own function"),
                        ("extern int total", "Declare shared storage", "Supply one definition when used"),
                        ("static int total", "File-local storage at file scope", "Each unit gets a separate object")],
            trap="Expanding `SQUARE(i++)` creates two unsequenced modifications of i. Extra parentheses cannot fix that undefined behavior.",
            fix="Use a typed function or evaluate the argument once into a temporary before expansion.",
            starter=_program("stdio limits", """#ifndef DEMO_COUNTER_H
#define DEMO_COUNTER_H
#define STEP 2
static inline int advance(int n) {
    return n + STEP;
}
#endif

_Static_assert(STEP > 0 && STEP <= INT_MAX / 2, "invalid step");
static int total;

static void tick(void) {
    total = advance(total);
}""", r"""
printf("%d\n", total); // Output: 0
tick();
tick();
printf("%d\n", total); // Output: 4"""),
            walkthrough=("Separate a header from private state", "The guarded region could live in demo_counter.h. Keep total and tick in the implementation file.",
                         "The guard defines its marker on first inclusion. Later inclusions in that unit skip the region.",
                         "The static assertion checks the two-step range at translation time.",
                         "File-scope total has static storage duration and starts at zero. Each call updates the same object."),
            systems=("Build-time configuration", "A kernel build can select optional implementations before compilation. Two units disagreeing about a configuration macro can disagree about layout.",
                     """shared config -> header selects fields
producer.c    -> computes record size
consumer.c    -> computes member offsets
link          -> names may match despite incompatible layouts""",
                     "Use one configuration header and rebuild dependent units after changes. Inspect preprocessed output with gcc -E to see the exact tokens each compiler receives."),
            exercises=("Change STEP to three.", "The assertion passes and the second line becomes six.",
                       "Change STEP to zero.", "Translation fails at the static assertion. There is no runtime branch to test."),
            api=[_PRINT, _PUTS, ("getenv", 'getenv("MODE")', "Look up a runtime setting or return NULL. Leave the returned string unchanged."), ("exit", "exit(EXIT_FAILURE)", "Terminate normally with failure status and run registered handlers."), ("abort", "abort()", "Request abnormal termination without normal exit handling.")],
            questions=[
                ("bug", "Why is SQUARE(i++) undefined?", "Missing include|Two unsequenced writes|Wrong linkage|Too few operands", 1, "Both substitutions modify i without sequencing."),
                ("concept", "What linkage does a file-scope static helper have?", "External|None|Internal|Dynamic", 2, "Its name refers to the helper within that unit."),
                ("concept", "When is _Static_assert checked?", "Translation|Program exit|First call|Linker startup", 0, "Its condition must be an integer constant expression."),
                ("predict", "What is BAD(1 + 2) with the first macro?", "9|6|3|5", 3, "Expansion gives 1 + 2 * 1 + 2."),
                ("bug", "Why can a guarded header defining int shared = 1 cause link errors?", "Guards disable types|Each unit still defines shared|Integers need malloc|One guard covers all files", 1, "Use an extern declaration and one implementation definition."),
            ],
        ),
        _lesson(
            8, "file-io-posix", 30, "Buffered streams, descriptors and short reads",
            "Distinguish bytes delivered, end of input and errors at the C and POSIX boundaries.",
            model="""A FILE pointer refers to a library stream.
It can track buffering, a logical position and sticky status indicators.
A POSIX file descriptor is an integer indexing a process resource.
A stream on a POSIX file can own a descriptor beneath its buffer.

Count complete items when using fread or fwrite.
Choosing an item size of one makes that count a byte count.
The examples assume successful temporary file creation and output.""",
            diagram="""application -> fwrite 3 items of size 1
stream      -> [A][B][C] buffered bytes
flush       -> transfer pending output
descriptor  -> kernel file state
storage     -> durability is a separate question""",
            example=_program("stdio", "", r"""
FILE *fp = tmpfile();
if (!fp) return 1;
size_t n = fwrite("ABC", 1, 3, fp);
printf("%zu\n", n); // Output: 3
if (fseek(fp, 0, SEEK_SET)) return 1;
printf("%c\n", fgetc(fp)); // Output: A
if (fclose(fp)) return 1;"""),
            steps=("tmpfile opens a binary update stream. Three bytes exclude the string terminator.",
                   "Successful positioning handles the change from writing to reading and moves back to byte zero.",
                   "fgetc returns an int. In general compare it with EOF before converting to char."),
            experiment=("When does EOF become visible?", "Read exactly the available byte. The stream has reached the end position, but no operation has tried to read past it yet.",
                        _program("stdio", "", r"""
FILE *fp = tmpfile();
if (!fp) return 1;
if (fputc('Z', fp) == EOF) return 1;
if (fseek(fp, 0, SEEK_SET)) return 1;
if (fgetc(fp) != 'Z') return 1;
printf("%d\n", !!feof(fp)); // Output: 0
if (fgetc(fp) != EOF) return 1;
printf("%d\n", !!feof(fp)); // Output: 1
if (fclose(fp)) return 1;"""),
                        "feof can return any nonzero value for true. Double negation normalizes the result. Inspect ferror when an input operation stops unexpectedly."),
            trace="""file      [Z] |
cursor     ^
read Z        ^   EOF flag clear
read again    ^   EOF flag set
seek to 0  ^      EOF flag cleared on success""",
            comparison=[("fread", "C stream input", "Check count and indicators"),
                        ("fwrite", "C stream output", "Check short writes and final flush"),
                        ("read", "POSIX descriptor input", "Positive count may be short"),
                        ("write", "POSIX descriptor output", "Advance by actual bytes written")],
            trap="A loop controlled by `!feof(fp)` can process stale data after a failed read or spin on an error.",
            fix="Drive the loop with the read result. Consume only returned items. Check ferror after the loop and check fclose for delayed failures.",
            starter=_program("stdio", "", r"""
FILE *fp = tmpfile();
if (!fp) return 1;
if (fwrite("ABCDE", 1, 5, fp) != 5 ||
    fseek(fp, 0, SEEK_SET) != 0) {
    fclose(fp);
    return 1;
}

unsigned char buf[3];
size_t n, total = 0;
while ((n = fread(buf, 1, sizeof buf, fp)) > 0) {
    total += n;
    printf("%zu %c\n", n, buf[0]);
}
// Output: 3 A
// Output: 2 D
int failed = ferror(fp);
if (fclose(fp) || failed) return 1;
printf("%zu\n", total); // Output: 5"""),
            walkthrough=("Read five bytes through three slots", "Use a private temporary stream so repeated runs need no input files. A chunk is a counted byte span.",
                         "The first request fills all three slots. The first byte is A.",
                         "The second request returns two. Ignore the last slot even if it still contains C.",
                         "A zero count ends the loop. Capture the error indicator before closing the stream."),
            systems=("Partial POSIX transfers", "A successful write can accept only a prefix. Keep a pointer to the first unsent byte and a count of remaining bytes.",
                     """queue   [A B C D E]  remaining 5
write -> 2 accepted
cursor      [C D E]  remaining 3
write -> 3 accepted  remaining 0""",
                     "On -1 inspect errno promptly. Retry EINTR when appropriate, wait for readiness on EAGAIN and handle other errors. Avoid spinning on zero progress. Keep one buffering layer in charge of the file position."),
            exercises=("Reduce the buffer size to two.", "The chunks start with A, C and E. Their lengths are two, two and one.",
                       "Set the capacity to five.", "The first read fills the buffer exactly. The next request discovers EOF. Total remains five."),
            api=[("tmpfile", "tmpfile()", "Open a temporary binary update stream or return NULL."),
                 ("fread", "fread(buf, 1, n, fp)", "Return the number of bytes read with item size one."),
                 ("fwrite", "fwrite(buf, 1, n, fp)", "Report complete bytes accepted by the stream."),
                 ("fseek", "fseek(fp, 0, SEEK_SET)", "Position at the beginning. Zero signals success."),
                 ("feof", "feof(fp)", "Test the end-of-file indicator."),
                 ("ferror", "ferror(fp)", "Test the stream error indicator."),
                 ("fclose", "fclose(fp)", "Close the stream. EOF signals failure."),
                 ("read", "read(fd, buf, n)", "POSIX. Return bytes read, zero at EOF for a positive regular-file request, or -1 on error."),
                 ("write", "write(fd, buf, n)", "POSIX. Return bytes written or -1 on error.")],
            questions=[
                ("concept", "Which POSIX descriptor conventionally represents standard error?", "0|1|2|3", 2, "Standard input, output and error use 0, 1 and 2 respectively."),
                ("predict", "How many bytes did fwrite(p, 4, 3, fp) accept if it returns 3?", "12|3|4|7", 0, "Three complete four-byte items were accepted."),
                ("bug", "Why avoid storing fgetc directly into char before checking EOF?", "Slow buffering|It closes fp|It skips spaces|The conversion may lose the sentinel distinction", 3, "Keep the int result until checking EOF."),
                ("predict", "After writing two bytes of a seven-byte request, how many remain?", "2|5|7|9", 1, "Only the accepted prefix advances the cursor."),
                ("concept", "Which call tests the stream error indicator?", "feof|ftell|ferror|fseek", 2, "ferror reports the sticky stream error state."),
            ],
        ),
        _lesson(
            9, "atomics-concurrency", 30, "Data races, atomics and publication",
            "Choose between an indivisible update, an ordering guarantee and a shared lock.",
            model="""A plain increment reads a value, computes a successor and stores it.
Two threads accessing the same location can conflict when at least one writes.
Without a happens-before ordering, conflicting accesses with at least one non-atomic access constitute a data race.
A C data race has undefined behavior.

Visualize a lost update using separate atomic loads and stores.
Each individual access is safe, yet the compound operation can lose work.
The examples replay selected schedules in one thread for deterministic output.""",
            diagram="""time    worker A       worker B       atomic count
t0                                    0
t1      load -> 0
t2                     load -> 0
t3      store 1                       1
t4                     store 1        1""",
            example=_program("stdio stdatomic", "", r"""
atomic_int count = ATOMIC_VAR_INIT(0);
int a = atomic_load(&count);
int b = atomic_load(&count);
atomic_store(&count, a + 1);
atomic_store(&count, b + 1);
printf("%d\n", atomic_load(&count)); // Output: 1"""),
            steps=("Both snapshots hold zero before either store.",
                   "Each store publishes the same successor.",
                   "Even sequential consistency permits this order. Combine the read and write into one atomic operation."),
            experiment=("Which value does fetch-add return?", "Use a relaxed counter for independent events. Each operation occupies one place in the modification order of this object.",
                        _program("stdio stdatomic", "", r"""
atomic_uint count = ATOMIC_VAR_INIT(5u);
unsigned a = atomic_fetch_add_explicit(&count, 2u, memory_order_relaxed);
unsigned b = atomic_fetch_add_explicit(&count, 3u, memory_order_relaxed);
printf("%u %u\n", a, b); // Output: 5 7
printf("%u\n", atomic_load(&count)); // Output: 10"""),
                        "The returned value is the old count. Relaxed operations protect this update but supply no publication guarantee for an unrelated payload."),
            trace="""initial       [5]
fetch_add 2 -> old 5 -> [7]
fetch_add 3 -> old 7 -> [10]
load        -> 10
difference  -> 5 total events""",
            comparison=[("volatile", "Observable accesses", "No thread synchronization"),
                        ("relaxed", "Independent atomic statistics", "No cross-object publication"),
                        ("release/acquire", "Publish initialized data", "Acquire must observe the relevant release"),
                        ("mtx_lock", "Protect a multi-field invariant", "All participants must follow the lock protocol")],
            trap="A volatile ready flag shared across threads cannot safely publish ordinary data. Concurrent unsynchronized flag accesses can themselves race.",
            fix="Initialize the payload, then release-store an atomic flag. Read the payload only after an acquire load observes that publication. Prevent concurrent reuse.",
            starter=_program("stdio stdatomic", "", r"""
atomic_int state = ATOMIC_VAR_INIT(0);
int expected = 1;
int ok = atomic_compare_exchange_strong(&state, &expected, 2);
printf("%d %d\n", ok, expected); // Output: 0 0

ok = atomic_compare_exchange_strong(&state, &expected, 1);
printf("%d %d\n", ok, atomic_load(&state)); // Output: 1 1

int payload = 42;
atomic_store_explicit(&state, 2, memory_order_release);
if (atomic_load_explicit(&state, memory_order_acquire) == 2) {
    printf("%d\n", payload); // Output: 42
}"""),
            walkthrough=("Trace a one-shot state transition", "Use zero for idle, one for claimed and two for ready. The first deliberately mismatched comparison demonstrates the failure path.",
                         "Strong compare-exchange sees zero instead of one. It writes zero into expected and leaves state unchanged.",
                         "The second comparison matches zero and claims the slot. A real producer must check success before proceeding.",
                         "The owner initializes data before publishing ready. This single-thread trace illustrates the operations without testing scheduling."),
            systems=("Handing off a completed request", "Consider one producer and one consumer sharing a slot initialized before both threads start. Only the producer writes the payload.",
                     """producer                     consumer
write payload
    | sequenced before
release ready ----reads-from---> acquire ready
                                     |
                                 read payload""",
                     "The synchronizes-with edge orders the payload accesses. Reusing the slot requires another handoff so the producer cannot overwrite data during consumption. A mutex around both fields can simplify that protocol."),
            exercises=("Change the payload to 99.", "Only the final line changes. The state transitions use independent values.",
                       "Set the initial expected value to zero. Trace the first two comparisons.", "The first succeeds and stores two prematurely. The second fails and refreshes expected to two. Never use that transition to publish uninitialized data."),
            api=[("atomic_init", "atomic_init(&x, 0)", "Initialize before concurrent use."),
                 ("atomic_load", "atomic_load(&x)", "Read one atomic value with sequential consistency."),
                 ("atomic_store", "atomic_store(&x, v)", "Replace one atomic value with sequential consistency."),
                 ("atomic_fetch_add", "atomic_fetch_add(&x, n)", "Indivisibly add and return the old value."),
                 ("atomic_compare_exchange_strong", "atomic_compare_exchange_strong(&x, &e, v)", "Store v on equality or refresh e on mismatch."),
                 ("mtx_lock", "mtx_lock(&lock)", "Acquire an initialized C threads mutex. Check for thrd_success."),
                 ("mtx_unlock", "mtx_unlock(&lock)", "Release a mutex held by the calling thread.")],
            questions=[
                ("bug", "What makes volatile count++ unsafe across unsynchronized writers?", "Missing newline|No atomicity or synchronization|Signed formatting|Excess padding", 1, "Conflicting ordinary accesses can race."),
                ("predict", "Two atomic fetch-adds each add one to zero. Final count after both finish?", "0|1|2|Unspecified", 2, "Both indivisible additions take effect."),
                ("predict", "Strong CAS sees 7 with expected 3. What does expected become?", "7|3|0|The desired value", 0, "Failure stores the observed value in expected."),
                ("concept", "What can protect a pair of related fields as one critical section?", "Two volatile fields|A delay|Two relaxed loads|One consistently used mutex", 3, "The lock excludes other participants during the update."),
                ("bug", "What is missing if a consumer uses only a relaxed ready load before reading a producer's ordinary payload?", "A larger integer|Acquire synchronization|A second payload|A cast", 1, "A relaxed load alone does not synchronize with the producer's release."),
            ],
        ),
        _lesson(
            10, "arena-capstone", 40, "Capstone · Build a checked arena allocator",
            "Allocate a batch of objects from one block, account for alignment and reclaim the batch together.",
            model="""An arena groups allocations by lifetime.
Keep a base pointer, a capacity in bytes and a cursor named used.
The invariant is `used <= cap`. Only the unused suffix can satisfy a new request.
Successful requests advance the cursor. Failure must leave it unchanged.

Start with a base aligned for the types you intend to store.
An offset aligned to eight preserves that alignment only if the base has it too.
Here the example base is 0x1000 and the capacity is sixteen.""",
            diagram="""offset   0    5  8   12  16
start    [................]
take 5   [AAAAA...........]
align 8  [AAAAA---........]
take 4   [AAAAA---BBBB....]
used     5 -> 8 -> 12""",
            example=_program("stdio", "", r"""
size_t used = 5, align = 8;
size_t rem = used % align;
size_t pad = rem ? align - rem : 0;
printf("%zu\n", pad);        // Output: 3
printf("%zu\n", used + pad); // Output: 8"""),
            steps=("The remainder measures progress through an alignment interval.",
                   "Subtract it from the alignment only when the remainder is nonzero.",
                   "Three skipped bytes are internal waste. Reset recovers them together with the payload."),
            experiment=("Can the request fit without wrapping?", "Check the unused suffix before forming a sum. Use short-circuit evaluation to protect each unsigned subtraction.",
                        _program("stdio", """static int fits(size_t free_bytes, size_t pad, size_t n) {
    return pad <= free_bytes && n <= free_bytes - pad;
}""", r"""
printf("%d\n", fits(11, 3, 8)); // Output: 1
printf("%d\n", fits(11, 3, 9)); // Output: 0
printf("%d\n", fits(2, 3, 1));  // Output: 0"""),
                        "When padding alone exceeds the suffix, the second comparison never runs. Once both tests pass, the final cursor cannot exceed capacity."),
            trace="""cap 16 - used 5 -> 11 free
11 - pad 3      -> 8 usable
request 8       -> exact fit -> commit 16
request 9       -> too large -> retain 5""",
            comparison=[("malloc", "Independent lifetimes", "Each allocation needs cleanup"),
                        ("arena", "One phase of work", "Padding and unused suffix consume space"),
                        ("reset", "Reuse a whole batch", "No clients may retain live claims"),
                        ("free(base)", "Release backing storage", "Never free interior slices")],
            trap="Testing `used + pad + n > cap` can accept an oversized request after unsigned wrap. Casting a declared char array to arbitrary object pointers can also violate effective type rules.",
            fix="Use malloc-backed storage for fundamental alignments. Bound each increment by remaining space and initialize typed objects through suitable lvalues.",
            starter=_program("stdio stdlib stddef", """typedef struct {
    unsigned char *base;
    size_t cap, used;
} Arena;

static void *take(Arena *a, size_t n, size_t align) {
    if (!n || !align || align > _Alignof(max_align_t) ||
        (align & (align - 1)) || a->used > a->cap) {
        return NULL;
    }
    size_t rem = a->used % align;
    size_t pad = rem ? align - rem : 0;
    size_t left = a->cap - a->used;
    if (pad > left || n > left - pad) return NULL;

    size_t start = a->used + pad;
    a->used = start + n;
    return a->base + start;
}""", r"""
Arena a = {malloc(64), 64, 0};
if (!a.base) return 1;
char *tag = take(&a, 1, _Alignof(char));
int *score = take(&a, sizeof *score, _Alignof(int));
if (!tag || !score) {
    free(a.base);
    return 1;
}
*tag = 'A';
*score = 42;
printf("%c %d\n", *tag, *score); // Output: A 42

size_t mark = a.used;
void *too_big = take(&a, a.cap, 1);
printf("%d %d\n", too_big == NULL, a.used == mark); // Output: 1 1

a.used = 0;
printf("%zu\n", a.used); // Output: 0
free(a.base);"""),
            walkthrough=("Allocate a tag and a score", "Require a live arena with its true capacity. Callers pass the size and fundamental alignment of each requested object.",
                         "The tag consumes one byte. With four-byte int alignment, three bytes of padding precede the score.",
                         "A request for the entire capacity fails because the cursor has already moved. Compare against mark to check rollback.",
                         "Reset changes only the cursor. Treat previous slices as expired by contract. Finally release the single owning base."),
            systems=("Request-scoped scratch space", "A parser can keep tokens and syntax nodes until one request finishes. A single cursor reset takes constant time regardless of node count.",
                     """accept -> create scratch region
parse  -> tokens -> nodes -> response
finish -> copy escaping results
       -> close external resources
       -> reset for next request""",
                     "Reset does not erase bytes or close files. A response queued for later transmission needs independent storage or a longer-lived arena. Concurrent requests need separate arenas or coordinated access and reset."),
            exercises=("Replace the oversized request with exactly a.cap - a.used bytes at alignment one, assuming space remains.", "It consumes the entire suffix. Both checks print zero because the result is valid and the cursor changed.",
                       "Pass alignment zero to the oversized request.", "The first guard rejects it before remainder arithmetic. The original mark survives."),
            api=[_ALLOC, _FREE, _SET, _COPY, ("aligned_alloc", "aligned_alloc(align, bytes)", "For supported alignment and a size multiple of it, request aligned storage. Check for NULL.")],
            questions=[
                ("concept", "What is the cursor reset cost for ten thousand slices?", "Linear|Quadratic|Constant|Logarithmic", 2, "One assignment resets the cursor without visiting slices."),
                ("predict", "With used 5 and alignment 8, what is the next aligned offset?", "8|5|12|16", 0, "Three bytes of padding reach eight."),
                ("bug", "Why can used + n > cap miss an oversized request?", "Padding always vanishes|Pointers shrink|malloc rounds down|Unsigned addition can wrap", 3, "Compare n with cap minus validated used first."),
                ("predict", "At used 8 with alignment 4, how much padding is needed?", "4|0|2|8", 1, "The remainder is already zero."),
                ("bug", "Why is a queued pointer unsafe after arena reset?", "Reset closes the queue|Every reset calls free|A later allocation may overwrite its bytes|Pointers cannot be queued", 2, "Reset permits immediate reuse of every slice."),
            ],
        ),
    ]
