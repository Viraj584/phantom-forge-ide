"""C17 systems labs for Linux. Each C fence is a standalone translation unit."""

from textwrap import indent


def _program(output, statements, headers="", definitions=""):
    includes = "".join(f"#include <{h}.h>\n" for h in ["stdio", *headers.split()])
    helpers = definitions.strip() + "\n\n" if definitions else ""
    feature = "#define _POSIX_C_SOURCE 200809L\n" if "signal" in headers.split() else ""
    return (f"{feature}{includes}\n{helpers}int main(void) {{\n"
            f"{indent(statements.strip(), '    ')}\n    return 0;\n}}\n"
            f"// Output: {output}\n")


_PHASES = {
    2: "Phase 2 · Bitwise, Callbacks & Build Pipeline",
    3: "Phase 3 · POSIX I/O, Processes & Atomics",
    4: "Phase 4 · UB, Sanitizers & Systems Architecture",
}


def _chapter(n, slug, title, summary, model, diagram, first, heading, analysis,
             second, trap, fix, starter, trace, notes, cards, practice, drill, questions):
    phase = 2 if n <= 14 else 3 if n <= 16 else 4
    api = [dict(name=name, signature=sig, summary=desc) for name, sig, desc in cards]
    rows = "\n".join(f"| `{name}` | `{sig}` | {desc} |" for name, sig, desc in cards)
    quiz = []
    for i, (kind, question, correct, a, b, c, why) in enumerate(questions):
        options = [a, b, c]
        answer = (n + i) % 4
        options.insert(answer, correct)
        quiz.append(dict(id=f"c-m{n:02}-q{i+1}", kind=kind, question=question,
                         options=options, answer=answer, explanation=why))
    prompt, good, bad = drill
    solution, output = starter.rsplit("// Output: ", 1)
    assert solution.count(good) == 1
    broken = solution.replace(good, bad)
    faulty_line = next(line.strip() for line in broken.splitlines() if bad in line)
    body = f"""### 1. {title}

{summary}

{model}

**Draw the state**

```text
{diagram}
```

```c
{first}```

### 2. {heading}

{analysis}

```c
{second}```

> **Famous Trap + Official Fix**
>
> {trap}
>
> {fix}

**Compare the operations**

| Name | Spelling | Contract |
| --- | --- | --- |
{rows}

### 3. Trace the starter

{notes}

```c
{starter}```

**Follow one execution**

```text
{trace}
```

**Try two changes independently**

1. {practice[0]}
2. {practice[2]}

**Check your predictions**

1. {practice[1]}
2. {practice[3]}

### 4. Repair the program

The drill replaces one starter line with the following code.

```text
{faulty_line}
```

{prompt}

**Target stdout**

```text
{output}```

Save the repaired program as `lab.c` and verify it on Linux.
```sh
gcc -std=c17 -O1 -pthread -Wall -Wextra -Werror lab.c -o lab
./lab
```

**Solution and reasoning**

Replace `{bad}` with `{good}`.
{questions[-1][-1]}

"""
    return dict(id=f"c-{n:02}-{slug}", order=40+n, language="c", module=n, phase=phase,
                phase_title=_PHASES[phase], day=2 if n <= 12 else 3 if n <= 15 else 4 if n <= 18 else 5,
                sprint_minutes=45, title=title, summary=summary, body_md=body,
                builtins=api, starter=starter, quiz=quiz,
                syntax_drill=dict(prompt=prompt, broken_code=broken, expected_stdout=output))


def lessons():
    return [
        _chapter(
            11, "bitwise-endianness", "Bit masks, byte order and device registers",
            "Change one field of a control word and send the result in network order.",
            """Number bits from zero at the least significant end of the value.
A mask selects positions by putting ones there and zeros everywhere else.
OR sets selected bits because either input can supply a one.
AND with a complemented mask preserves every unselected bit.
XOR toggles because equal bits cancel. Applying it twice restores the original.
Test any selected bit with `(x & mask) != 0` and all with `(x & mask) == mask`.

Start with an unsigned operand wide enough for the shift.
Check the count against the promoted left operand's width before shifting.
Small unsigned types can promote to signed int, even under complement.
Explicitly narrow the final result when keeping only a byte.""",
            """bit       7 6 5 4 3 2 1 0
initial   0 0 0 0 1 0 0 1
set 2     0 0 0 0 1 1 0 1
clear 0   0 0 0 0 1 1 0 0
toggle 3  0 0 0 0 0 1 0 0""",
            _program("4 1", r"""unsigned x = 9u;
x |= 1u << 2;
x &= ~1u;
x ^= 1u << 3;
printf("%u %d\n", x, (x & 4u) != 0);"""),
            "Separate a value from its byte representation",
            """The number 0x1234 has the same magnitude on both common byte orders.
On little-endian machines the lower address holds 34 hex. Big-endian stores 12 first.
POSIX `htons` converts a host 16-bit value to network order, which is big-endian.
Use `ntohs` on input. The corresponding 32-bit pair is `htonl` and `ntohl`.
A bswap operation such as GCC's `__builtin_bswap16` always reverses the bytes.
It would incorrectly reverse an already big-endian host value for this protocol.

Inspect storage through unsigned char pointers. This access is permitted for any object.
The Linux examples assume eight-bit bytes and exact-width integer types.""",
            _program("12 34", r"""uint16_t net = htons(0x1234);
const unsigned char *p = (const unsigned char *)&net;
printf("%02x %02x\n", (unsigned)p[0], (unsigned)p[1]);""", "arpa/inet"),
            "A C bitfield declaration looks like a register diagram. Allocation order and padding depend on the implementation.",
            "Use documented masks and device accessors. Check the required access width and write-one-to-clear rules before reading or writing.",
            _program("ab 35", r"""volatile uint16_t simulated = 0xab05;
unsigned old = simulated;
unsigned mode = 3;
unsigned next = (old & ~MODE) | ((mode << 4) & MODE);
simulated = (uint16_t)next;
uint16_t net = htons(simulated);
const unsigned char *p = (const unsigned char *)&net;
printf("%02x %02x\n", (unsigned)p[0], (unsigned)p[1]);""", "arpa/inet",
                     "enum { MODE = 0x70u };"),
            """old     ab05
mask    0070     bits 6..4
insert  0030
next    ab35
wire    ab 35""",
            """Treat simulated as a plain read/write register with no competing writer.
Volatile makes accesses observable under the implementation's rules.
It provides neither atomic read-modify-write nor inter-thread synchronization.
Real devices may require platform barriers or separate set and clear addresses.
For a write-one-to-clear status register, writing the old ones back may acknowledge unrelated events.
The mask here silently truncates large modes. Validate at the interface if that is an error.""",
            [("select", "1u << k", "Require a valid shift count."),
             ("clear", "x &= ~m", "Remove selected ones."),
             ("toggle", "x ^= m", "Invert selected bits."),
             ("extract", "(x & m) >> k", "Move a field to bit zero."),
             ("encode", "htons(x)", "Produce network representation."),
             ("decode", "ntohs(x)", "Recover a host value.")],
            ("Set mode to seven.", "The low byte becomes 75 hex.",
             "Start at 0xab75.", "Clearing the field first still yields ab 35."),
            ("Place the mode in bits 6 through 4.", "mode << 4", "mode << 1"),
            [("predict", "What is 9u ^ 8u?", "1", "17", "8", "0", "Only bit three flips."),
             ("bug", "What happens with a 32-bit unsigned int and 1u << 32?", "Undefined behavior", "Zero", "One", "Saturation", "The count must be less than 32."),
             ("concept", "Which byte starts network 0x1234?", "0x12", "0x34", "0x21", "Host dependent", "Network order places the most significant octet first."),
             ("bug", "Why avoid a volatile bitfield for a portable wire header?", "Layout varies", "It always swaps bytes", "It is atomic", "It cannot hold flags", "Volatile leaves allocation order implementation-defined."),
             ("predict", "What does mode 3 contribute to mask 0x70?", "0x30", "0x03", "0x06", "0x70", "The field starts at bit four. Shifting three left four places aligns both ones with the mask.")]),
        _chapter(
            12, "fn-pointers-vtables", "Function pointers, search callbacks and vtables",
            "Choose a handler at runtime and give a library a consistent ordering rule.",
            """Read a declaration outward from the identifier.
In `int (*op)(int)` the parentheses bind the star to op.
Follow the star to a function accepting int and returning int.
In `int *op(int)` the call binds first and the function returns an int pointer.
A typedef can give the complete pointer type a short name.
An array of that type becomes a jump table indexed by an opcode.

Validate the opcode before indexing. Check for null slots in a sparse table.
A function designator converts to a function pointer in the initializer.
Calling through an incompatible type has undefined behavior even after a cast.""",
            """opcode    table           argument
  0 ----> twice --------> 6 -> 12
  1 ----> negate -------> 6 -> -6
  2 ----> reject before load""",
            _program("-6", r"""Op table[] = {twice, negate};
size_t code = 1;
if (code >= sizeof table / sizeof table[0]) return 1;
printf("%d\n", table[code](6));""", "", """typedef int (*Op)(int);
static int twice(int x) { return x * 2; }
static int negate(int x) { return -x; }"""),
            "Sort once and search under the same ordering",
            """qsort passes addresses of elements to a comparator.
Recover the actual element type and read through const pointers.
For an array of pointers there is another level of indirection.
Return a negative result for less, zero for equivalent and positive for greater.
Keep the relation consistent across calls, including after elements move.
Equal records may change relative position during qsort.

bsearch passes the key first and an element second.
Supply the element count and byte stride separately to both routines.
A miss returns NULL. Any equivalent element can satisfy a duplicate search.""",
            _program("7", r"""int values[] = {INT_MAX, 7, INT_MIN};
int key = 7;
qsort(values, 3, sizeof values[0], cmp);
int *hit = bsearch(&key, values, 3, sizeof values[0], cmp);
if (!hit) return 1;
printf("%d\n", *hit);""", "stdlib limits", """static int cmp(const void *a, const void *b) {
    int x = *(const int *)a;
    int y = *(const int *)b;
    return (x > y) - (x < y);
}"""),
            "Returning x - y can overflow for INT_MAX and INT_MIN and invalidate the entire sort.",
            "Subtract the two comparison results. Each is zero or one, so the difference always fits.",
            _program("12", r"""int state = 10;
File f = {&counter_ops, &state};
if (!f.ops || !f.ops->write) return 1;
printf("%d\n", f.ops->write(f.ctx, 2));""", "", """typedef int (*Write)(void *, int);
struct file_operations { Write write; };
typedef struct {
    const struct file_operations *ops;
    void *ctx;
} File;

static int add(void *ctx, int amount) {
    int *count = ctx;
    return *count += amount;
}
static const struct file_operations counter_ops = {add};"""),
            """File.ops -> counter_ops.write -> add
File.ctx -> state = 10             |
              ^--------------------+
                      +2 -> 12""",
            """This small interface borrows the Linux file_operations pattern.
Each instance pairs a shared operation table with private state.
The table lives for the entire program. The local counter lives through the call.
The callback relies on its caller to supply a live, aligned int and a representable sum.
A second implementation could send bytes to a stream with its own context type.
Keep construction in one function per implementation to prevent mismatched pairs.""",
            [("alias", "typedef int (*Op)(int)", "Name a callback pointer."),
             ("invoke", "op(x)", "Pass one argument."),
             ("table", "Op ops[2]", "Store two pointers."),
             ("sort", "qsort(a,n,width,cmp)", "Reorder in place."),
             ("lookup", "bsearch(k,a,n,width,cmp)", "Search ordered records."),
             ("context", "void *ctx", "Borrow an object pointer.")],
            ("Pass five instead of two.", "The callback returns 15.",
             "Start state at zero.", "The stored total becomes two."),
            ("Make the writer accumulate the amount.", "*count += amount", "*count = amount"),
            [("concept", "What is int (*f)(int)?", "Function pointer", "Function returning int pointer", "Array", "Pointer to int", "Parentheses group the star with f."),
             ("predict", "What does cmp return for equal ints?", "0", "1", "-1", "Their value", "Both comparisons produce zero."),
             ("bug", "What can fail in return x - y for int keys?", "Signed overflow", "Pointer decay", "Double free", "Recursion", "The mathematical difference can exceed INT_MAX."),
             ("concept", "Which duplicate must bsearch return?", "Any match", "First", "Last", "All", "The contract does not select a particular equal record."),
             ("predict", "What state follows adding two to ten?", "12", "2", "10", "8", "Compound assignment reads the existing counter and stores the sum through the context pointer.")]),
        _chapter(
            13, "preprocessor-linkage", "From macro expansion to a linked executable",
            "Inspect four build stages and decide which definitions a header can safely share.",
            """The compiler driver coordinates tools. Stop it early to isolate a failure.
Preprocessing expands includes and macros and selects conditional groups.
Compilation checks types and lowers the translation unit to assembly.
Assembly encodes instructions and records relocations in an object file.
Linking resolves external names across objects and libraries.

A missing include fails before type checking. A missing definition can survive compilation.
An object can contain a call whose final destination remains unknown until linking or loading.
Inspect the preprocessed expression when a diagnostic points inside a macro.
The intermediate files below are alternate stopping points of the same driver.""",
            """app.c + api.h
   | gcc -E app.c -o app.i
 app.i
   | gcc -S app.i -o app.s
 app.s
   | gcc -c app.s -o app.o
 app.o + api.o ---> gcc app.o api.o -o app""",
            _program("16", r"""unsigned a = 3;
printf("%u\n", SQUARE(a + 1));""", "",
                     "#define SQUARE(x) ((x) * (x))"),
            "Choose between substitution and a typed call",
            r"""Parentheses preserve grouping but SQUARE(i++) still expands to unsequenced updates.
Use a static inline function to evaluate the argument once and check its type.
Static gives internal linkage. Inline leaves the optimizer free to emit a call.
For a statement macro, a do loop with a constant false condition forms one statement.
The caller supplies its semicolon, so an adjacent else keeps its intended if.

Guard api.h with `#ifndef PROJECT_API_H`, `#define PROJECT_API_H` and a closing `#endif`.
The guard prevents repeated inclusion within one translation unit.
Put `extern unsigned total;` and `void add(unsigned);` inside the guard.
Include api.h in api.c and app.c so the compiler checks both against the declarations.
Define total and add exactly once in api.c, then link both objects as shown above.""",
            _program("9 4", r"""unsigned i = 3;
unsigned result = square(i++);
if (result) REPORT(result, i);
else puts("zero");""", "", r"""static inline unsigned square(unsigned x) {
    return x * x;
}
#define REPORT(x, y) do { \
    printf("%u ", (x)); \
    printf("%u\n", (y)); \
} while (0)"""),
            "A guarded header containing unsigned total = 0 defines an external object in every including source file.",
            "Declare total with extern in the header. Keep the initialized definition in one source file.",
            _program("8 5", r"""unsigned n = 4;
unsigned bytes = twice(n++);
printf("%u %u\n", bytes, n);""", "limits", """#ifndef PROJECT_SCALE_H
#define PROJECT_SCALE_H
_Static_assert(CHAR_BIT == 8, "requires octets");
static inline unsigned twice(unsigned x) {
    return x + x;
}
#endif"""),
            """preprocessor   retains first guarded block
compiler       checks CHAR_BIT
call           x = 4, n becomes 5
return         4 + 4 = 8""",
            """The starter embeds a miniature header so it builds as one file.
Move the guarded region into scale.h with its own limits.h include for reuse.
The assertion checks a constant expression during translation and emits no runtime branch.
Try requiring sixteen bits per byte on Linux and read the diagnostic.
Each translation unit gets its own internal function identity if an address is needed.
Two independent increments in separate function arguments would still be unsafe.""",
            [("expand", "gcc -E app.c", "Show preprocessed text."),
             ("compile", "gcc -S app.c", "Stop at assembly."),
             ("assemble", "gcc -c app.c", "Produce an object."),
             ("link", "gcc app.o api.o", "Resolve references."),
             ("guard", "#ifndef PROJECT_API_H", "Test a macro name."),
             ("assert", '_Static_assert(ok, "why")', "Require a constant condition.")],
            ("Initialize n to seven.", "The pair becomes 14 8.",
             "Call twice with ++n.", "The increment supplies five and the pair becomes 10 5."),
            ("Double the captured value in the helper.", "return x + x;", "return x + 1;"),
            [("concept", "Which stage expands macros?", "Preprocessing", "Assembly", "Linking", "Loading", "The compiler proper receives expanded tokens."),
             ("bug", "Why is SQUARE(i++) unsafe here?", "Unsequenced updates", "Missing cast", "Link failure", "Lost scope", "The expansion modifies i twice without sequencing."),
             ("concept", "Which flag produces an object without linking?", "-c", "-E", "-S", "-Wall", "The driver stops after assembly."),
             ("bug", "What does a header guard fail to prevent?", "Definitions across translation units", "Repeated inclusion in one unit", "A second guarded typedef in one unit", "Repeated guarded expansion in one unit", "Each source starts with its own preprocessor state."),
             ("predict", "What does twice(4u) return?", "8", "5", "4", "16", "Adding x to itself doubles the captured argument without evaluating the caller's expression again.")]),
        _chapter(
            14, "stdio-posix-io", "Buffered streams and short POSIX transfers",
            "Read a line through a stream and deliver every byte through a descriptor.",
            """A FILE pointer refers to library state including buffers and error indicators.
A POSIX file descriptor is a small integer indexing a process table.
By convention 0, 1 and 2 represent standard input, output and error.
Redirection changes where they lead. A descriptor can also be closed.
`open(path, O_RDONLY)` returns a nonnegative descriptor or -1.
When creating a file with O_CREAT supply a mode argument such as 0600.

A stream may read ahead or delay output. Avoid mixing raw and buffered operations on one open file description.
Check fflush or fclose for delayed errors. Flushing alone does not guarantee durable storage.
Use binary modes for portable byte streams even though Linux treats text and binary alike.""",
            """application -> fwrite -> FILE buffer
                              |
                           flush
                              v
application -> write -----> fd 1 -> kernel -> pipe or file""",
            _program("cat", r"""FILE *f = tmpfile();
if (!f) return 1;
if (fwrite("cat\n", 1, 4, f) != 4) return 1;
if (fseek(f, 0, SEEK_SET)) return 1;
char line[8];
if (!fgets(line, sizeof line, f)) return 1;
fputs(line, stdout);
if (fclose(f)) return 1;"""),
            "Count completed items and preserve the error",
            """fgets stores at most capacity minus one characters and terminates a successful read.
A newline fits only if space remains. A long line can require several calls.
fread and fwrite return counts of complete elements. Use size one for byte counts.
On a short fread inspect ferror and feof. EOF becomes observable after a read encounters it.
A positioning call also handles the transition from writing to reading on an update stream.

read returns a signed byte count. A positive short result is progress.
For a regular file and positive request, zero means end of file.
After -1 save errno before another operation and report it with strerror.
Never interpret stale errno as evidence that a successful call failed.""",
            _program("3 1", r"""FILE *f = tmpfile();
if (!f) return 1;
if (fwrite("abc", 1, 3, f) != 3) return 1;
if (fseek(f, 0, SEEK_SET)) return 1;
unsigned char buf[8];
size_t n = fread(buf, 1, sizeof buf, f);
if (ferror(f)) return 1;
printf("%zu %d\n", n, !!feof(f));
if (fclose(f)) return 1;"""),
            "Retrying the original buffer after a short write duplicates its prefix.",
            "Advance the pointer and decrease the remaining count by the same positive result. Retry EINTR without advancing.",
            _program("ready", r"""const char msg[] = "ready\n";
if (send_all(STDOUT_FILENO, msg, sizeof msg - 1)) {
    int err = errno;
    fprintf(stderr, "%s\n", strerror(err));
    return 1;
}""", "unistd errno string", """static int send_all(int fd, const char *p, size_t left) {
    while (left) {
        ssize_t n = write(fd, p, left);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return -1;
        if (!n) { errno = EIO; return -1; }
        p += n;
        left -= (size_t)n;
    }
    return 0;
}"""),
            """possible result    offset    left
start                  0       6
write -> 2             2       4
write -> EINTR         2       4
write -> 4             6       0""",
            """Use a blocking descriptor and a small message that fits in ssize_t.
The loop maintains offset plus left equal to the original length.
Reject zero progress to avoid spinning. An error may follow partial delivery.
A nonblocking service should preserve the offset on EAGAIN and wait for readiness.
A pipe with no reader can raise SIGPIPE before the caller sees EPIPE.""",
            [("line", "fgets(buf, cap, f)", "Keep a newline if it fits."),
             ("items", "fread(p, size, n, f)", "Count complete items."),
             ("buffer", "fwrite(p, 1, n, f)", "Submit n bytes."),
             ("open", "open(path, O_RDONLY)", "Obtain a descriptor."),
             ("input", "read(fd, p, n)", "Return a signed byte count."),
             ("output", "write(fd, p, n)", "Allow partial success."),
             ("release", "close(fd)", "Release the descriptor.")],
            ("Pass zero as the length.", "The loop exits without a syscall.",
             "Pass three as the length.", "Only rea reaches stdout, without a newline."),
            ("Send the whole message including its newline and excluding the string terminator.", "sizeof msg - 1", "sizeof msg - 2"),
            [("predict", "How many whole 4-byte items fit in 10 bytes?", "2", "10", "3", "4", "A partial third element does not count."),
             ("concept", "Which descriptor conventionally carries stderr?", "2", "0", "1", "3", "Descriptors zero and one conventionally carry input and output."),
             ("bug", "What follows a write of 3 from 8 bytes?", "Advance 3 and send 5", "Resend 8", "Advance 5", "Assume completion", "The prefix is already delivered."),
             ("concept", "Which result warrants checking errno after read?", "-1", "0", "1", "Any short success", "Failure sets errno. Success may leave an old value."),
             ("predict", "How many bytes carry ready plus newline?", "6", "5", "7", "8", "The array includes five letters, a newline and a terminating zero. Subtract only the zero byte.")]),
        _chapter(
            15, "processes-pipes-signals", "Process lifetimes, pipe ownership and signal delivery",
            "Launch a child, redirect its output and distinguish EOF from process termination.",
            """fork returns zero in the child and the child's PID in the parent.
On failure only the caller continues with -1. Scheduling after success is unspecified.
Linux normally shares private pages until a write requires a copy.
Descriptor tables are copied, but corresponding descriptors share open file descriptions.
Buffered stdio state is copied too. Flush pending output before forking.

execve replaces the calling process image while retaining its PID.
It accepts a path and null-terminated argument and environment vectors.
Descriptors survive unless marked close-on-exec. Success never returns.
After a failed exec in the child use _exit to avoid flushing copied streams.
After fork in a multithreaded process restrict child operations to async-signal-safe calls until exec.""",
            """parent -- fork --> child
   |                 | dup2(write_end, 1)
   |                 | execve
   | read <--- pipe <+ stdout
   | waitpid         | exit
   +---- status <----+""",
            _program("7", r"""pid_t pid = fork();
if (pid < 0) return 1;
if (!pid) _exit(7);
int status;
if (waitpid(pid, &status, 0) < 0) return 1;
if (!WIFEXITED(status)) return 1;
printf("%d\n", WEXITSTATUS(status));""", "unistd sys/wait"),
            "Move work out of signal handlers",
            """A signal may interrupt a library call while its internal state is inconsistent.
Calling printf or malloc in the handler can reenter that state or deadlock.
Install a handler with sigaction and initialize its signal mask.
Assign a volatile sig_atomic_t flag and do reporting in ordinary control flow.
A flag records that something happened. Several deliveries can collapse into one observation.
Volatile alone does not coordinate threads.

The example uses raise for deterministic delivery with SIGUSR1 unblocked.
In an event loop, account for interrupted syscalls and the race between testing and sleeping.
Use a signal mask with pselect for an atomic transition into a wait.""",
            _program("1", r"""struct sigaction sa = {0};
sa.sa_handler = mark;
sigemptyset(&sa.sa_mask);
if (sigaction(SIGUSR1, &sa, NULL)) return 1;
if (raise(SIGUSR1)) return 1;
printf("%d\n", (int)seen);""", "signal", """static volatile sig_atomic_t seen;
static void mark(int sig) {
    (void)sig;
    seen = 1;
}"""),
            "A reader waits forever for EOF while the parent still holds a write descriptor.",
            "Close every unused end in both processes. Drain potentially large output before waiting so the child can finish writing.",
            _program("ok", r"""int p[2], status;
if (pipe(p)) return 1;
pid_t pid = fork();
if (pid < 0) return 1;
if (!pid) {
    close(p[0]);
    if (dup2(p[1], 1) < 0) _exit(126);
    if (p[1] != 1) close(p[1]);
    char *args[] = {"echo", "ok", NULL};
    char *env[] = {NULL};
    execve("/bin/echo", args, env);
    _exit(127);
}
close(p[1]);
char buf[16];
ssize_t n;
while ((n = read(p[0], buf, sizeof buf)) > 0)
    fwrite(buf, 1, (size_t)n, stdout);
close(p[0]);
if (waitpid(pid, &status, 0) < 0 || n < 0) return 1;
if (!WIFEXITED(status) || WEXITSTATUS(status)) return 1;""", "unistd sys/wait"),
            """parent    p[0] open     p[1] closed
child     p[0] closed   fd 1 -> pipe
echo      writes o k LF then exits
parent    reads bytes, sees EOF, reaps PID""",
            """Assume Linux with /bin/echo and standard descriptors open.
dup2 atomically makes descriptor one refer to the pipe writer.
The parent drains a byte stream without assuming a single read per write.
A successful wait reaps the child even if it already exited before the call.
For a service, retry EINTR on read and waitpid and propagate output errors.""",
            [("clone", "fork()", "Branch on the returned PID."),
             ("channel", "pipe(p)", "Read at index zero."),
             ("redirect", "dup2(src, dst)", "Replace the destination."),
             ("replace", "execve(path, argv, envp)", "Load another program."),
             ("reap", "waitpid(pid, &s, 0)", "Collect status."),
             ("install", "sigaction(sig, &sa, NULL)", "Set a signal disposition.")],
            ("Replace ok with done.", "The parent forwards done and a newline.",
             "Shrink buf to one byte.", "Three successful reads now carry the same output."),
            ("Launch echo with the required argument.", '"echo", "ok"', '"echo", "no"'),
            [("predict", "What PID value does fork return in the child?", "0", "-1", "Parent PID", "Child PID", "Zero identifies the child branch."),
             ("bug", "What prevents EOF on an empty pipe?", "An open writer", "A closed writer with no others", "A large buffer", "A reaped child alone", "All write references must disappear."),
             ("concept", "Which operation belongs in this handler?", "Assign the signal flag", "printf", "malloc", "exit", "A simple sig_atomic_t assignment avoids library reentry."),
             ("concept", "When can WEXITSTATUS be used here?", "After WIFEXITED succeeds", "After fork alone", "On wait failure", "Only after a signal death", "The exit code is meaningful for normal termination."),
             ("predict", "What does echo receive as argv[1] after repair?", "ok", "echo", "/bin/echo", "NULL", "The first slot names the program. The second supplies the text that reaches the pipe.")]),
        _chapter(
            16, "pthreads-atomics", "Mutexes, condition variables and atomic publication",
            "Coordinate a one-slot mailbox and implement a conditional atomic update.",
            """Two conflicting actions on one object race if different threads perform them,
at least one is non-atomic and neither happens before the other.
A data race has undefined behavior. A lost increment is just one possible symptom.
Protect every access to a shared invariant with the same mutex.
Unlocking it and a subsequent acquisition establish visibility for protected writes.

A condition variable lets a thread sleep until a predicate may have changed.
pthread_cond_wait releases the held mutex and waits atomically with respect to the producer's lock.
It reacquires the mutex before returning. Test the predicate in a while loop.
Wakeups can be spurious or another consumer may have taken the item.
The predicate lives in shared data even if a signal arrives before anyone waits.""",
            """consumer                 producer
lock, ready == 0
wait -> unlock           lock
                         value = 42, ready = 1
                         signal, unlock
relock, ready == 1
read value, unlock""",
            _program("42", r"""pthread_t t;
if (pthread_create(&t, NULL, produce, NULL)) return 1;
pthread_mutex_lock(&mu);
while (!ready) pthread_cond_wait(&cv, &mu);
int result = value;
pthread_mutex_unlock(&mu);
if (pthread_join(t, NULL)) return 1;
printf("%d\n", result);""", "pthread", """static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cv = PTHREAD_COND_INITIALIZER;
static int value, ready;
static void *produce(void *arg) {
    pthread_mutex_lock(&mu);
    value = 42;
    ready = 1;
    pthread_cond_signal(&cv);
    pthread_mutex_unlock(&mu);
    return arg;
}"""),
            "Publish a payload or update one atomic object",
            """C11 introduced <stdatomic.h>, available in this C17 build.
A release store publishes preceding writes to an acquire load that reads that store.
For a one-shot handoff, write the payload once and never mutate it after publication.
Relaxed operations provide atomicity on the object without that publication guarantee.
Default seq_cst operations additionally participate in a single total order of seq_cst operations.
Separate atomic loads and stores still allow another writer between them.

The next sequential example isolates the two sides of a publication protocol.
With separate threads a consumer could observe zero and need to retry.""",
            _program("17", r"""atomic_int ready = 0;
int payload = 17;
atomic_store_explicit(&ready, 1, memory_order_release);
if (atomic_load_explicit(&ready, memory_order_acquire))
    printf("%d\n", payload);""", "stdatomic"),
            "Computing a replacement once outside a compare-and-swap loop can install a stale result after contention.",
            "Recheck the limit and recompute the desired value from the refreshed expected value on every retry.",
            _program("1 0 3", r"""atomic_uint used = 2;
int first = claim(&used, 3);
int second = claim(&used, 3);
printf("%d %d %u\n", first, second, atomic_load(&used));""", "stdatomic",
                     """static int claim(atomic_uint *p, unsigned limit) {
    unsigned old = atomic_load(p);
    while (old < limit) {
        if (atomic_compare_exchange_weak(p, &old, old + 1))
            return 1;
    }
    return 0;
}"""),
            """old = 2   desired = 3   CAS succeeds
old = 3   limit = 3     reject
racing case
old = 2   actual = 3    CAS fails -> old = 3 -> reject""",
            """The counter measures reservations only. It does not identify completed payloads.
Weak compare-and-swap (CAS) may fail spuriously, so keep the loop.
On mismatch the operation writes the observed value into old.
The strict limit also makes the increment representable even at UINT_MAX.
Atomic operations can use internal locks. Check atomic_is_lock_free when that matters.""",
            [("lock", "pthread_mutex_lock(&mu)", "Acquire exclusive access."),
             ("sleep", "pthread_cond_wait(&cv, &mu)", "Return holding the lock."),
             ("wake", "pthread_cond_signal(&cv)", "Notify a waiter if present."),
             ("join", "pthread_join(t, NULL)", "Wait for completion."),
             ("load", "atomic_load(p)", "Read with seq_cst ordering."),
             ("CAS", "atomic_compare_exchange_weak(p,&x,y)", "Try replacing x with y.")],
            ("Initialize used to one.", "Both claims succeed and used reaches three.",
             "Initialize used to three.", "Both claims fail and used stays three."),
            ("Reject a claim when the count equals the limit.", "old < limit", "old <= limit"),
            [("concept", "What does a C data race imply?", "Undefined behavior", "Only stale reads", "Automatic locking", "A compiler error", "The language gives no execution guarantee for a race."),
             ("bug", "Why loop on the condition predicate?", "A wakeup can be spurious", "wait never locks", "signal stores the value", "Locks reset variables", "Always inspect shared state again under the lock."),
             ("concept", "Which load pairs with release for publication?", "Acquire reading that store", "Relaxed", "Plain int read", "Volatile read", "The matching acquire establishes visibility of earlier writes."),
             ("predict", "Expected is 2 and actual 4 on a CAS mismatch. What is expected afterward?", "4", "2", "3", "0", "Failure updates the expected argument from the object."),
             ("predict", "How many claims fit at count two with limit three?", "1", "2", "3", "0", "A strict comparison permits the transition to three and rejects the next attempt.")]),
        _chapter(
            17, "ub-sanitizers", "Undefined behavior and sanitizer diagnostics",
            "Prove arithmetic and pointer preconditions, then isolate a failure with an instrumented build.",
            """Undefined behavior removes the language's guarantees for that execution.
An optimizer can reason that defined signed addition never overflows.
A test like `x + 1 < x` on int may therefore disappear entirely.
Check x against INT_MAX before incrementing. For general addition split on the sign of the addend.
Unsigned arithmetic wraps modulo its range but wrapped allocation sizes are still dangerous.
Before multiplying count by width, require width zero or count no greater than SIZE_MAX / width.

A pointer one past an array may be formed for comparison but cannot be dereferenced.
Even forming a pointer farther outside the array can already be undefined.
Check the index before pointer arithmetic, including negative values from signed inputs.
A non-null pointer can still be dangling, misaligned or too short for the access.""",
            """int a[3]
index       0       1       2        3
         +-------+-------+-------+   |
         | valid | valid | valid |   +-- one past
         +-------+-------+-------+
read         yes     yes     yes        no""",
            _program("rejected", r"""int x = INT_MAX, y = 1;
if ((y > 0 && x > INT_MAX - y) ||
    (y < 0 && x < INT_MIN - y))
    puts("rejected");
else
    printf("%d\n", x + y);""", "limits"),
            "Distinguish aliasing mistakes from address errors",
            """Strict aliasing lets the optimizer assume many incompatible typed accesses do not overlap.
Reading a float through a cast int pointer can break the effective type rules even at equal sizes.
Inspect bytes through unsigned char or copy a valid representation with memcpy.
Do not infer that arbitrary byte patterns are valid values of every destination type.

Start with `-Wall -Wextra -Werror` to turn enabled warnings into build failures.
Build a second executable with debug symbols and frame pointers for readable backtraces.
AddressSanitizer (ASan) checks many out-of-bounds and use-after-free accesses.
UBSan instruments operations such as signed overflow, bad shifts and misaligned accesses.
Neither generally proves strict aliasing compliance. Untested paths remain unexamined.

```sh
gcc -std=c17 -O1 -g -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all lab.c -o checked
./checked
```""",
            _program("1", r"""float original = 1.0f;
unsigned char bytes[sizeof original];
memcpy(bytes, &original, sizeof bytes);
float restored;
memcpy(&restored, bytes, sizeof restored);
printf("%.0f\n", (double)restored);""", "string"),
            "Checking for null after reading through the pointer comes too late. Earlier dereferences can also let the optimizer discard the check.",
            "Validate the pointer and bounds before forming the element address. Require the caller to supply a live array with the promised extent.",
            _program("20 miss", r"""int a[] = {10, 20};
int out;
if (!get(a, 2, 1, &out)) return 1;
printf("%d ", out);
puts(get(a, 2, 2, &out) ? "hit" : "miss");""", "", """static int get(const int *a, size_t n, size_t i, int *out) {
    if (!a || !out || i >= n) return 0;
    *out = a[i];
    return 1;
}"""),
            """i = 1     1 < 2     load a[1] -> out = 20
i = 2     2 >= 2    return 0  -> out unchanged
a = NULL             return 0  -> no arithmetic""",
            """The return value distinguishes a failed lookup from an element whose value is zero.
To investigate a report, read the operation, access size and first frame in your code.
Compare the faulting address to the reported allocation extent and lifetime.
An ASan read just beyond a region suggests checking loop bounds and byte versus element counts.
Fix the earliest invalid operation, rerun the same input and add it to regression tests.
The drill below rejects too much so you can reproduce a logic failure without invoking UB.""",
            [("limit", "INT_MAX", "Largest int."),
             ("extent", "sizeof a / sizeof a[0]", "Count elements of an actual array."),
             ("copy", "memcpy(dst, src, n)", "Require valid nonoverlapping ranges."),
             ("warnings", "-Wall -Wextra -Werror", "Reject enabled warnings."),
             ("addresses", "-fsanitize=address", "Instrument memory accesses."),
             ("operations", "-fsanitize=undefined", "Check selected undefined operations.")],
            ("Use index zero in the first call.", "The first value becomes ten.",
             "Pass NULL for a in the second call.", "The null check still produces miss."),
            ("Accept the last valid element without permitting the one-past index.", "i >= n", "i >= n || i + 1 == n"),
            [("concept", "Which pointer may be formed but never read through?", "One past an array", "Two past an array", "First int of a live initialized array", "Last initialized element", "One past is a legal sentinel."),
             ("bug", "Why can x + 1 < x fail as an int overflow test?", "Addition already invokes UB at INT_MAX", "All ints wrap", "Comparison runs first", "The literal is unsigned", "The guard must precede the operation."),
             ("concept", "Which tool targets heap use after free?", "ASan", "Preprocessor", "Linker", "Header guard", "AddressSanitizer tracks the accessibility of heap regions."),
             ("bug", "What can violate strict aliasing for a float object?", "Reading through int *", "memcpy to bytes", "Reading via unsigned char *", "Reading via float *", "Equal sizes alone do not authorize incompatible typed reads."),
             ("predict", "Which indices pass for a valid two-element array?", "0 and 1", "0 alone", "1 and 2", "0 through 2", "Rejecting i >= n preserves the last element and works even when n is zero.")]),
        _chapter(
            18, "binary-protocols-mmap", "Binary frames, ring buffers and mapped files",
            "Decode a length-prefixed record directly from bytes and keep every borrowed range valid.",
            """Specify the frame independently of the compiler's struct layout.
Use two big-endian length octets followed by the payload and one checksum byte.
The checksum here is the sum of payload bytes modulo 256.
It catches a single altered byte but misses permutations and compensating errors.
Use it only to illustrate accidental corruption detection.

Check the minimum frame size before subtracting overhead.
Compare the decoded length against the remaining capacity before forming payload pointers.
An exact comparison accepts one frame. A stream parser instead consumes a prefix.
A packed struct cast can violate alignment or effective type rules and still leave byte order wrong.
Copy into a properly aligned uint16_t and convert from network order, or assemble the value explicitly.""",
            """offset   0   1   2   3   4
hex     00  02  41  42  83
         \\___/   \\___/   |
         len=2    A B    sum=131""",
            _program("2", r"""unsigned char wire[] = {99, 0, 2};
uint16_t length;
memcpy(&length, wire + 1, sizeof length);
printf("%u\n", (unsigned)ntohs(length));""", "string arpa/inet"),
            "Handle wrapping and mapping boundaries",
            """A circular buffer stores unread bytes between tail and head.
Reserve one slot so equality means empty and next(head) == tail means full.
For a power-of-two capacity, mask the increment by capacity minus one.
A record crossing the physical end needs two spans or a copy into contiguous scratch space.
Never pass the logical length as a contiguous extent without checking that split.
This single-threaded design needs additional synchronization for concurrent use.

For a stable regular file use fstat and validate a positive size representable by size_t.
Map from offset zero with `mmap(NULL, size, PROT_READ, MAP_PRIVATE, fd, 0)`.
Compare the result to MAP_FAILED. After success the descriptor can be closed.
Page faults still bring data into memory. The parser avoids a separate user-space read buffer.
Concurrent truncation can cause SIGBUS. Arrange a stable file lifetime before mapping.
Call munmap after the last slice expires. Nonzero mapping offsets require page alignment on Linux.""",
            _program("AB", r"""unsigned char ring[4] = {0};
size_t head = 3, tail = 3;
for (unsigned char c = 65; c <= 66; ++c) {
    size_t next = (head + 1) & 3u;
    if (next == tail) return 1;
    ring[head] = c;
    head = next;
}
while (tail != head) {
    putchar(ring[tail]);
    tail = (tail + 1) & 3u;
}
putchar('\n');"""),
            "A decoded length can be valid as an integer while extending beyond the actual mapping.",
            "Pass the verified byte count alongside the base. Subtract fixed overhead only after the minimum-size check.",
            _program("AB", r"""const unsigned char frame[] = {0, 2, 65, 66, 131};
if (!show(frame, sizeof frame)) return 1;""", "", r"""static int show(const unsigned char *p, size_t size) {
    if (size < 3) return 0;
    size_t n = ((size_t)p[0] << 8) | p[1];
    if (n != size - 3) return 0;
    unsigned sum = 0;
    for (size_t i = 0; i < n; ++i) sum += p[2 + i];
    if ((sum & 255u) != p[2 + n]) return 0;
    if (fwrite(p + 2, 1, n, stdout) != n) return 0;
    return putchar('\n') != EOF;
}"""),
            """size = 5 -> overhead fits
n = 2    -> 5 - 3 matches
65 + 66  -> 131 matches frame[4]
output   -> frame[2..4)""",
            """Use a constant byte fixture so the parser is independent of filesystem state.
The same function can take a live mapped range. It never retains the address.
The length bound proves that the checksum index is exactly size minus one.
fwrite handles embedded zeros because it consumes a count.
A zero-length payload still needs two length bytes and a zero checksum.""",
            [("copy", "memcpy(&x, p, 2)", "Copy two validated bytes."),
             ("decode", "ntohs(x)", "Convert a network short."),
             ("advance", "(head + 1) & (cap - 1)", "Wrap a power-of-two ring."),
             ("inspect", "fstat(fd, &st)", "Query file metadata."),
             ("map", "mmap(NULL,n,prot,flags,fd,0)", "Request a file view."),
             ("release", "munmap(base, n)", "Invalidate the mapped range.")],
            ("Flip the checksum to 130.", "Validation fails before output.",
             "Swap the two payload bytes.", "BA passes because addition is commutative."),
            ("Accept all lengths consistent with the frame size, including two.", "n != size - 3", "n != size - 3 || n < 3"),
            [("predict", "What length does 01 02 hex encode in big-endian order?", "258", "513", "12", "3", "The first byte contributes 256."),
             ("bug", "Why can a packed cast still decode the wrong length?", "Host order may differ", "Packing converts endian", "Checksums change", "The file becomes writable", "Packing does not convert byte order."),
             ("concept", "What indicates mmap failure?", "MAP_FAILED", "EOF", "NULL by contract", "A zero file offset", "The mapping API defines a specific failure sentinel."),
             ("predict", "How many bytes fit in an eight-slot ring reserving one?", "7", "8", "9", "4", "The spare slot distinguishes full from empty."),
             ("predict", "How many payload bytes belong in a five-byte frame?", "2", "3", "4", "5", "Subtract two length octets and one checksum octet after validating the minimum size.")]),
        _chapter(
            19, "custom-allocators", "Aligned arenas, free lists and slabs",
            "Choose an allocation strategy from object lifetimes and prove the bounds of each reservation.",
            """A bump arena keeps a base, capacity and offset of the next unused byte.
Choose a positive power-of-two alignment A supported by the backing storage.
When the base is aligned, rounding the offset aligns the resulting address.
The expression `(off + A - 1) & ~(A - 1)` clears the low log2(A) bits after adding padding.
Compute A - 1 in size_t and check addition against SIZE_MAX before rounding.
Check the rounded start against capacity before subtracting it from capacity.
Only then compare the requested length to remaining space.

A failed request must leave the cursor unchanged.
A reset recovers the entire region at once. All clients must finish before that reset.
Track peak usage and alignment waste separately to size the next arena.""",
            """base aligned to 8
offset   0 1 2 3 4 5 6 7 8 9
         [used] [padding][new]
off = 3   mask = 7
3 + 7 = 10 -> clear low bits -> 8""",
            _program("8", r"""size_t off = 3, a = 8;
if (!a || (a & (a - 1))) return 1;
size_t mask = a - 1;
if (off > SIZE_MAX - mask) return 1;
size_t start = (off + mask) & ~mask;
printf("%zu\n", start);""", "stdint"),
            "Recycle equal-sized objects independently",
            """A pool can store the next free link inside an unused slot.
A union makes each slot large and aligned enough for either a link or the live object.
Pop the head before writing the payload. Push a slot only after its last user finishes.
A double return can create a cycle and hand the same slot to two clients.
A production pool can track membership and allocation state with a bitmap.

A slab groups many slots of one size class under one occupancy record.
Allocate from a partial slab before opening another to reduce stranded space.
An empty slab can return to the backing allocator after all references are gone.
Per-thread caches reduce contention but require a policy for remote frees and idle memory.
Measure fragmentation and tail latency alongside throughput.""",
            _program("42 1", r"""Slot slots[2];
slots[0].next = &slots[1];
slots[1].next = NULL;
Slot *head = slots;
Slot *item = head;
head = item->next;
item->value = 42;
int saved = item->value;
item->next = head;
head = item;
printf("%d %d\n", saved, head == slots);""", "", """typedef union Slot Slot;
union Slot {
    Slot *next;
    int value;
};"""),
            "Rounding an offset cannot fix an under-aligned base. A declared byte array also has a declared type even if specially aligned.",
            "For typed objects use suitably aligned allocated storage and establish effective type by a valid store. Restrict declared byte buffers to byte operations.",
            _program("8 10", r"""Arena a = {malloc(32), 32, 0};
if (!a.base) return 1;
void *x = take(&a, 3, 1);
void *y = take(&a, 2, 8);
if (!x || !y) { free(a.base); return 1; }
printf("%td %zu\n", (unsigned char *)y - a.base, a.off);
free(a.base);""", "stdlib stdint stddef", """typedef struct {
    unsigned char *base;
    size_t cap, off;
} Arena;

static void *take(Arena *a, size_t n, size_t align) {
    if (!n || !align || align > _Alignof(max_align_t)) return NULL;
    size_t mask = align - 1;
    if ((align & mask) || a->off > SIZE_MAX - mask) return NULL;
    size_t start = (a->off + mask) & ~mask;
    if (start > a->cap || n > a->cap - start) return NULL;
    a->off = start + n;
    return a->base + start;
}"""),
            """take(3,1)   start 0   end 3
take(2,8)   start 8   end 10
padding     [3,8)     five bytes
free        original malloc pointer only""",
            """This Linux example assumes malloc supports eight-byte alignment.
The arena rejects zero sizes and alignments beyond fundamental alignment.
For over-aligned objects choose appropriate backing storage and an explicit alignment contract.
The caller owns the allocation. Interior pointers never go to free.
Concurrent callers need synchronization or independent arenas.""",
            [("requirement", "_Alignof(T)", "Query alignment in bytes."),
             ("maximum", "max_align_t", "Represent fundamental alignment needs."),
             ("backing", "malloc(n)", "Check for allocation failure."),
             ("mask", "align - 1", "Select low bits for power-of-two alignment."),
             ("remaining", "cap - start", "Subtract after validating start."),
             ("destroy", "free(base)", "Release the original allocation.")],
            ("Use alignment four for the second call.", "The output becomes 4 6.",
             "Request 25 bytes at alignment eight after the first call.", "Only 24 remain and the cursor stays at three."),
            ("Round up to the next aligned offset.", "(a->off + mask) & ~mask", "a->off & ~mask"),
            [("predict", "Where does offset nine round up for alignment eight?", "16", "8", "9", "17", "The first multiple at least nine is sixteen."),
             ("bug", "What must precede cap - start?", "Check start <= cap", "Reset the arena", "Free the base", "Increment start", "Unsigned subtraction could wrap into an apparent surplus."),
             ("concept", "What makes an arena reset safe?", "All borrowers are done", "Half the bytes are free", "The base is aligned", "The offset is odd", "Reuse invalidates outstanding reservations."),
             ("bug", "What can double insertion into a free list create?", "A cycle", "A bigger slab", "Better alignment", "A new allocation", "A repeated head can link to itself."),
             ("predict", "Where should a second allocation aligned to eight begin after three bytes?", "8", "0", "3", "7", "Adding the mask before clearing low bits rounds upward. Rounding down would overlap the live prefix.")]),
        _chapter(
            20, "systems-capstone", "Capstone: a zero-copy C17 command dispatcher",
            "Borrow command bytes from a stable input, allocate token descriptors in an arena and dispatch by exact name.",
            """Define the grammar before writing the scanner.
A request consists of a command and one argument separated by ASCII spaces.
Leading, repeated and trailing spaces are allowed. Tabs remain ordinary bytes.
Each token is a pointer plus a byte count. No terminator belongs to the contract.
The input owner promises a live contiguous range until the handler returns.
The scanner advances its local view without modifying or copying the source.

Use a typed arena of Slice objects for natural alignment and simple bounds checks.
Two slots suffice for a valid command. Reject a third token instead of truncating it.
A local arena expires at return. A long-lived service can reuse one after each completed request.
The core below uses only ISO C17 facilities.""",
            """input     ' ' 'l' 'e' 'n' ' ' ' ' 'c' 'a' 't'
               |-----------|         |-----------|
arena[0]      p + 1, n = 3            |
arena[1]                             p + 6, n = 3
dispatch      len -----------------> print 3""",
            _program("cat", r"""const unsigned char line[] = "len cat";
Slice arg = {line + 4, 3};
if (fwrite(arg.p, 1, arg.n, stdout) != arg.n) return 1;
putchar('\n');""", "", """typedef struct {
    const unsigned char *p;
    size_t n;
} Slice;"""),
            "Match counted names and preserve binary arguments",
            """A borrowed slice can end immediately before another token.
Passing its pointer to strcmp or printf with %s can consume unrelated bytes.
Require equal lengths first. Then memcmp reads only the proven extent.
For fixed literal names, sizeof literal minus one excludes the implicit terminator.
Keep the literal in scope as an array when computing its size.

Use one callback signature for every operation.
A length handler prints the logical byte count, including embedded zero bytes.
An echo handler can use fwrite with an explicit count.
Reject malformed input before invoking either callback to avoid partial execution.
A linear table keeps lookup easy to audit for a small command set.""",
            _program("3 1", r"""const unsigned char arg[] = {'a', 0, 'b'};
const char name[] = "len";
size_t n = sizeof name - 1;
int match = n == 3 && memcmp(name, "len", n) == 0;
printf("%zu %d\n", sizeof arg, match);""", "string"),
            "A queued callback can outlive both the token arena and the input buffer. Copying the descriptor alone still borrows the same bytes.",
            "Finish synchronous callbacks before reset. For deferred work retain the input owner or copy the required bytes into owned storage.",
            _program("3", r"""const unsigned char line[] = " len  cat ";
if (dispatch((Slice){line, sizeof line - 1})) return 1;""", "string", r"""typedef struct { const unsigned char *p; size_t n; } Slice;
typedef struct { Slice slots[2]; size_t used; } Arena;
typedef int (*Handler)(Slice);
typedef struct { char name[4]; Handler run; } Command;

static int length(Slice s) {
    return printf("%zu\n", s.n) < 0;
}
static int echo(Slice s) {
    return fwrite(s.p, 1, s.n, stdout) != s.n || putchar('\n') == EOF;
}
static const Command ops[] = {{"len", length}, {"say", echo}};

static int dispatch(Slice in) {
    Arena a = {0};
    while (in.n) {
        if (*in.p == ' ') {
            ++in.p;
            --in.n;
            continue;
        }
        if (a.used == 2) return 1;
        size_t k = 0;
        while (k < in.n && in.p[k] != ' ') ++k;
        a.slots[a.used++] = (Slice){in.p, k};
        in.p += k;
        in.n -= k;
    }
    if (a.used != 2) return 1;
    Slice cmd = a.slots[0];
    for (size_t i = 0; i < sizeof ops / sizeof ops[0]; ++i)
        if (cmd.n == 3 && memcmp(cmd.p, ops[i].name, 3) == 0)
            return ops[i].run(a.slots[1]);
    return 1;
}"""),
            """cursor    remaining    action
0         10           skip one space
1          9           capture len
4          6           skip two spaces
6          4           capture cat
9          1           skip last space
10         0           call length with three bytes""",
            """Prove termination by tracking in.n. Each iteration consumes a space or a nonempty token.
The bound check precedes every byte read, including the scan at the end of the input.
Only the two descriptors enter the arena. Both point directly into line.
Each registered name is exactly three bytes. Generalize the table with name lengths for mixed widths.
Test empty input, spaces alone, a missing argument, an extra token and an unknown command.
Each should return failure without writing output. Test `say cat` for the second handler.""",
            [("view", "Slice", "Borrow a pointer and count."),
             ("arena", "Arena a = {0}", "Begin with two available slots."),
             ("reserve", "a.slots[a.used++]", "Consume one checked slot."),
             ("compare", "memcmp(p, q, n)", "Compare n accessible bytes."),
             ("invoke", "ops[i].run(arg)", "Call a matched handler."),
             ("emit", "fwrite(p, 1, n, stdout)", "Preserve embedded zeros.")],
            ("Change the request to say cat.", "The echo handler writes cat and a newline.",
             "Use len cats without trailing space.", "The scanner stops at the extent and length prints four."),
            ("Pass the argument length unchanged to printf.", r'printf("%zu\n", s.n)',
             r'printf("%zu\n", s.n + 1)'),
            [("concept", "Who owns the token bytes?", "The input owner", "The handler", "The descriptor arena", "memcmp", "The arena stores views into the original input."),
             ("bug", "Why check the length before comparing three bytes?", "A shorter range may end before byte three", "memcmp adds a null", "Spaces are always ignored", "Pointers sort by length", "The comparison requires both ranges to contain three bytes."),
             ("predict", "What does len a followed by two spaces print?", "1", "3", "0", "2", "Separators are excluded from the captured argument."),
             ("bug", "What happens with say a b?", "Rejected before dispatch", "Prints a", "Prints b", "Overwrites the first slot", "The capacity check rejects a third token."),
             ("predict", "What does len cat print?", "3", "4", "7", "2", "The slice counts exactly three payload bytes. No terminator or separator belongs in that count.")]),
    ]
