"""Deep C17 Chapters 1 & 2: Complete Syntax & Types, Operators & Promotions."""


def lessons():
    ch01_starter = r'''#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint8_t last = 255;
    unsigned next = (unsigned)last + 1U;
    printf("%u %zu\n", next, sizeof last);
    return 0;
}
'''

    ch01_broken = r'''#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint8_t last = 255;
    uint8_t next = (unsigned)last + 1U;
    printf("%u %zu\n", (unsigned)next, sizeof last);
    return 0;
}
'''

    ch01_body = r'''### 1. The Big Picture & Mental Model (From Zero)

Welcome to C17! Take a deep breath — you do **not** need years of programming experience to understand C. In fact, C is *easier* to picture than many modern languages because it hides almost nothing from you. There is no invisible garbage collector quietly cleaning up behind your back, and no magic "infinite-size integer" hiding how numbers live in hardware. What you write in C maps directly to real bytes inside your computer's RAM and real instructions executed by your CPU.

Let's build three everyday mental models right now before we read a single line of syntax.

#### Mental Model A: RAM Is a Street of Numbered 1-Byte Mailboxes
Imagine a very long street lined with billions of tiny mailboxes. Each mailbox has:
- A unique **street address** (a number like `0x7ffd1000`, `0x7ffd1001`, `0x7ffd1002`, ...).
- Room for exactly **1 byte** — which on modern computers is **8 tiny light switches (bits)**, each either `0` (OFF) or `1` (ON).

Every variable you declare in C is simply you asking the compiler: *"Reserve a few neighboring mailboxes on this street, give them a friendly nickname like `count`, and remember how to interpret the switches inside them."*
- A `char` or `uint8_t` reserves **1 mailbox** (8 bits — enough for `2^8 = 256` patterns, from `0` to `255`).
- A `uint16_t` reserves **2 neighboring mailboxes** (16 bits — `0` to `65,535`).
- An `int32_t` reserves **4 neighboring mailboxes** (32 bits — roughly `-2.14 billion` to `+2.14 billion`).

#### Mental Model B: Two's Complement Is a Car Odometer
How does a computer store a **negative** number when RAM only holds `0` and `1` switches? There is no minus-sign switch! Instead, modern CPUs use **two's complement**, which works just like an old mechanical car odometer:
- At `00000000`, your value is `0`.
- Roll forward 1 mile: `00000001` (`+1`).
- Now roll **backward** 1 mile from `00000000`: every dial clicks over to its highest digit, giving `11111111` (hex `0xFF`). In **signed** 8-bit math (`int8_t`), that bit pattern means **`-1`**!
- Why is this genius? Because when the CPU adds `-1` (`11111111`) plus `+1` (`00000001`), ordinary binary addition produces `1_00000000`; dropping the 9th carry bit leaves `00000000` (`0`)! The CPU needs only **one** adder circuit for both signed and unsigned numbers.

The crucial twist: the **exact same 8 switches** (`11111111`) mean `255` if you tell C *"treat this mailbox as `uint8_t` (unsigned)"*, or `-1` if you tell C *"treat this mailbox as `int8_t` (signed)"*. **Bits have no meaning on their own — the C type is the lens that gives bits meaning.**

#### Mental Model C: The 4-Stage Build Factory
Unlike Python, which executes your source text through an interpreter, C translates your source file (`lab.c`) into raw CPU machine code before it runs:
1. **Preprocessor (`#include`, `#define`)**: A text-prep assistant. When it sees `#include <stdio.h>`, it pastes the official declarations for `printf` and friends into the top of your file so the compiler knows what `printf` expects.
2. **Compiler**: Checks every type, semicolon, and syntax rule, then translates your C statements into assembly instructions for your CPU.
3. **Assembler**: Turns assembly text into raw binary machine code inside an object file (`lab.o`).
4. **Linker**: Stitches your object file together with the C standard library (where the actual compiled body of `printf` lives) to produce an executable program (`./lab`).

#### Unpacking Every Token of Your First C17 Program
- `#include <stdio.h>` — Preprocessor directive (always starts with `#`, no semicolon at the end). Pulls in Standard Input/Output declarations.
- `int main(void)` — The mandatory starting point of every hosted C program. `int` says it returns a whole-number exit status to your operating system (`0` means "all good", nonzero means "error"). `(void)` explicitly promises that `main` takes **zero** arguments.
- `{ ... }` — Curly braces group statements into a **block**.
- `uint16_t count = 0x0123;` — A **declaration with an initializer**: reserve 2 bytes named `count` and store hex `0123` (decimal `291`). The semicolon `;` marks the end of the statement.
- `"..."` vs `'A'` — Double quotes build a **string** (a sequence of characters ending with an invisible zero byte). Single quotes like `'A'` form a single **integer character constant** (ASCII code `65`).
- `\n` — An **escape sequence** inside quotes representing a newline character.
- `// ...` — A single-line comment ignored by the compiler (`/* ... */` spans multiple lines).
- `sizeof` — A compile-time operator (not a function!) that tells you how many **C bytes** a variable or type occupies, returning type `size_t` (printed with `%zu`).

---

### 2. Under the Hood: Bytes, Addresses & Hardware Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Imagine writing the two-digit number `23` on two sticky notes side by side, except x86-64 CPUs put the *ones* sticky note in the first mailbox and the *tens* sticky note in the second mailbox. When you want to add `1` to a packed 1-byte jar holding `255` marbles, the CPU first pours those marbles into a giant 4-byte bucket padded with leading zeros so the `256`th marble does not spill over the rim.
>
> - **Storing the small-end sticky note in the lowest mailbox** → **`little-endian byte order`**: x86-64 and ARM store `uint16_t count = 0x0123` as `[0x23, 0x01]` in RAM (low byte at the lower address), whereas network `big-endian` stores `[0x01, 0x23]`.
> - **Pouring an 8-bit jar into a bigger 32-bit bucket with zeros up front** → **`zero-extension` (`(unsigned)last`)**: Casting `uint8_t last = 255` widens `0xFF` into `0x000000FF` inside register `EAX` so adding `1U` yields `0x00000100` (`256`) instead of wrapping to `0` inside 8 bits.
> - **Measuring the jar's label on the shelf without opening it** → **`sizeof` (compile-time operator)**: For fixed-size types, `sizeof last` checks only the static type (`uint8_t` → `1`) at compile time and never evaluates side effects like `last++`.

Suppose you run:
```text
uint16_t count = 0x0123;   // decimal 291 = 1 * 256 + 35 (0x23)
uint8_t  last  = 255;      // binary 11111111, hex 0xFF
```

On x86-64 and most ARM CPUs (**little-endian** machines), multi-byte integers store their **least-significant byte ("little end") at the lowest memory address**. Network protocols (like TCP/IP) typically use **big-endian** (most-significant byte first, just like we write numbers left-to-right on paper).

```text
BEFORE: Stack frame for main() — 2-byte uint16_t count = 0x0123 (decimal 291)

  Memory Address     0x7ffd1000   0x7ffd1001
                   +------------+------------+
  Little-endian    |    0x23    |    0x01    |   <-- low byte first (x86-64, ARM)
  (bits in RAM)    |  00100011  |  00000001  |
                   +------------+------------+
  Big-endian       |    0x01    |    0x23    |   <-- high byte first (network order)
                   +------------+------------+

AFTER: Widening uint8_t last = 255 into unsigned next (4 bytes) and adding 1U

  Address 0x7ffd1002 (1 byte: last)
  +----------+
  |   0xFF   |  = 11111111 (255)   <-- untouched! sizeof last == 1
  +----------+

  Step 1: Widen (unsigned)last into a 32-bit CPU register (zero-extension):
  register EAX:  00000000 00000000 00000000 11111111   (0x000000FF = 255)

  Step 2: Add 1U inside the 32-bit ALU:
  register EAX:  00000000 00000000 00000001 00000000   (0x00000100 = 256)

  Address 0x7ffd1004 .. 0x7ffd1007 (4 bytes: unsigned next, little-endian)
  +------+------+------+------+
  | 0x00 | 0x01 | 0x00 | 0x00 |  = 256   sizeof next == 4
  +------+------+------+------+

  What if you stored 256 back into a 1-byte uint8_t?
  Only the lowest 8 bits survive: 0x00 -> wraps silently to 0!
```

#### Line-by-Line Hand-Trace Table

| Step | Line | Address / Bytes / Variables | Why |
| --- | --- | --- | --- |
| 1 | `uint16_t count = 0x0123;` | `0x7ffd1000`: `[23, 01]` (`count = 291`) | Hex `0x0123` = `1*256 + 2*16 + 3 = 291`; stored in 2 bytes. |
| 2 | `uint8_t last = 255;` | `0x7ffd1002`: `[FF]` (`last = 255`) | `255` is the maximum value of an 8-bit unsigned byte (`2^8 - 1`). |
| 3 | `(unsigned)last` | CPU reg: `0x000000FF` (`255U`) | Explicit cast widens 8 bits to 32-bit `unsigned int` cleanly. |
| 4 | `unsigned next = (unsigned)last + 1U;` | `0x7ffd1004`: `[00, 01, 00, 00]` (`next = 256`) | Addition happens in `unsigned`; `256` fits effortlessly in 4 bytes. |
| 5 | `sizeof last` | Compile-time constant `(size_t)1` | `sizeof` inspects the **type** of `last` (`uint8_t`), not its runtime value. |
| 6 | `printf("%u %zu\n", next, sizeof last);` | stdout: `256 1` | `%u` matches `unsigned`; `%zu` matches `size_t`. |

Notice a subtle rule about `sizeof`: for normal fixed-size variables, `sizeof` does **not** evaluate its expression at runtime! If you write `sizeof(last++)`, the compiler looks only at the type of `last++` (`uint8_t`), substitutes `1`, and `last` is **never incremented**.

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Your First Byte-Aware C17 Program
This program introduces `#include`, exact-width types from `<stdint.h>`, hex literals, `sizeof`, and `CHAR_BIT` from `<limits.h>` (which guarantees at least 8 bits per C byte).

```c
#include <limits.h>
#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint16_t count = 0x0123;
    char letter = 'A';
    printf("count=%u bytes=%zu letter=%c ascii=%d bits_per_byte=%d\n",
           (unsigned)count, sizeof count, letter, letter, CHAR_BIT);
    return 0;
}
// Output: count=291 bytes=2 letter=A ascii=65 bits_per_byte=8
```

**Try This Experiment:** Change `0x0123` to `0x00FF` and `'A'` to `'0'`. Predict both numbers before running — remember `'0'` is the printable character zero (ASCII `48`), not the integer `0`!

#### Walkthrough 2 (Subtle Twist): Literals, Integer Division & Signed-vs-Unsigned Conversions
Watch three classic surprises in C17:
1. A leading `0` with no `x` means **octal (base 8)**! So `010` is `8`, and `012` is `10`.
2. Integer division `7 / 2` truncates toward zero (`3`), whereas `7.0 / 2.0` uses `double` (`3.5`).
3. Mixing a negative `int` with an `unsigned` converts the `int` to `unsigned` modulo `UINT_MAX + 1`, turning `-1` into a giant positive number (`4294967295` on 32-bit `unsigned`)!

```c
#include <stdio.h>

int main(void) {
    int delta = -1;
    unsigned limit = 3U;
    int octal_ten = 012;       /* base 8: 1*8 + 2 = 10 */
    int int_div = -7 / 2;      /* truncates toward zero -> -3 */
    double flt_div = 7.0 / 2;  /* double arithmetic -> 3.5 */

    int unsafe_cmp = (unsigned)delta > limit;
    int safe_cmp = (delta >= 0) && ((unsigned)delta < limit);

    printf("unsafe=%d safe=%d oct=%d div=%d flt=%.1f\n",
           unsafe_cmp, safe_cmp, octal_ten, int_div, flt_div);
    return 0;
}
// Output: unsafe=1 safe=0 oct=10 div=-3 flt=3.5
```

**Try This Experiment:** Change `delta` to `2` and trace both `unsafe_cmp` and `safe_cmp` by hand. Why does `safe_cmp` check `delta >= 0` *before* casting `(unsigned)delta`?

#### Walkthrough 3 (Production): Portable Exact-Width Formatting & Two's Complement Inspection
In real systems code (kernels, packet decoders, embedded firmware), ordinary `int` is only guaranteed to hold at least 16 bits. When a file format or hardware register requires *exactly* 32 bits, use `<stdint.h>` (`uint32_t`, `int32_t`) and `<inttypes.h>` format macros (`PRIu32`, `PRId32`) so your code compiles cleanly on 32-bit, 64-bit, Linux, macOS, and Windows without format mismatches.

```c
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

int main(void) {
    int8_t signed_val = -1;
    uint8_t raw_bits = (uint8_t)signed_val;
    uint32_t packet_bytes = 1024U;
    uint32_t header_bytes = 64U;
    uint32_t total = packet_bytes + header_bytes;

    printf("signed=%d raw_hex=0x%02X total=%" PRIu32 " sizeof_total=%zu\n",
           (int)signed_val, (unsigned)raw_bits, total, sizeof total);
    return 0;
}
// Output: signed=-1 raw_hex=0xFF total=1088 sizeof_total=4
```

**Try This Experiment:** Change `signed_val` from `-1` to `-2` and `-128`. Before running, calculate the 8-bit hex value using `256 + signed_val` (`254 = 0xFE`, `128 = 0x80`).

---

### 4. Side-by-Side Comparisons & Famous Traps

#### Choosing the Right Integer Type in C17

| Type | Header | Typical Size (64-bit) | Range & Behavior | Best Used For |
| --- | --- | --- | --- | --- |
| `char` | built-in | 1 byte (guaranteed) | Signedness is platform-defined! | Text characters only (never raw byte math) |
| `uint8_t` | `<stdint.h>` | 1 byte (exact) | `0` to `255` (wraps modulo 256) | Raw binary bytes, network octets, pixel channels |
| `int` | built-in | 4 bytes (at least 2) | Signed; **overflow is Undefined Behavior!** | Everyday small signed counters & exit codes |
| `unsigned` | built-in | 4 bytes (at least 2) | `0` to `UINT_MAX`; wraps modulo `2^N` | Bitmasks, flags, non-negative hardware counters |
| `int32_t` / `uint32_t` | `<stdint.h>` | 4 bytes (exact) | Exact 32-bit two's complement / unsigned | Wire protocols, binary file headers, checksums |
| `size_t` | `<stddef.h>` | 8 bytes on 64-bit | Unsigned; holds size of any object in RAM | Array indices, byte lengths, `sizeof` results (`%zu`) |

#### Literal Prefixes & Suffixes Cheat Sheet

| Literal | Base / Type | Decimal Value | Notes |
| --- | --- | --- | --- |
| `42` | Base 10, `int` | `42` | Default integer literal |
| `0x2A` | Base 16 (hex), `int` | `42` | Every hex digit = exactly 4 bits (`2`=`0010`, `A`=`1010`) |
| `052` | Base 8 (octal), `int` | `42` | Leading `0` triggers octal — never zero-pad decimal numbers! |
| `42U` / `42ULL` | `unsigned` / `unsigned long long` | `42` | Explicit unsigned type for masks and large limits |
| `2.5` vs `2.5f` | `double` vs `float` | `2.5` | Plain decimal point literals default to 64-bit `double` |

> **Famous Trap + Official Fix: Silent Signed-to-Unsigned Promotion & Signed Overflow**
>
> Beginners often write:
> ```text
> int idx = -1;
> size_t len = 10;
> if (idx < len) {
>     /* Looks true (-1 < 10), right? WRONG! */
> }
> ```
> **Why it fails:** C's *usual arithmetic conversions* convert `idx` (`int`) to `size_t` (unsigned 64-bit) before comparing. `-1` becomes `18,446,744,073,709,551,615` (`SIZE_MAX`), which is **greater** than `10`! The `if` body is silently skipped!
>
> Even worse, **signed integer overflow** (such as `INT_MAX + 1`) is **Undefined Behavior (UB)** in C17. The compiler is legally allowed to assume signed overflow *never happens* and delete your overflow check (`if (a + 1 < a)` can be optimized away to `false`!).
>
> **Official Fix:**
> 1. Check `idx >= 0` **before** converting to an unsigned type: `if (idx >= 0 && (size_t)idx < len)`.
> 2. Check headroom **before** adding, using subtraction: `if (a <= INT_MAX - b)` (when `b >= 0`). Never let signed addition overflow first and try to detect it afterward.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Before pouring a second bucket of water into a tank that holds at most `UINT32_MAX` drops, you measure the *empty space left at the top* instead of pouring first and hoping you notice the spill. If the second bucket does not fit, you never touch the answer notebook at all.
>
> - **Simple Rule** → **Engineering Invariant**: Check `out != NULL` and verify headroom `a <= UINT32_MAX - b` strictly *before* evaluating `a + b`, committing `*out = a + b` only on guaranteed representability.
> - **What Breaks First** → **Real Failure Mode**: Skipping the subtraction headroom check lets unsigned addition wrap modulo `2^32` (turning huge header + payload sizes into a tiny allocation size), while skipping the `NULL` guard causes an immediate dereference crash.

**Problem:** Write a reusable function `safe_add_u32(uint32_t a, uint32_t b, uint32_t *out)` that adds two 32-bit unsigned byte sizes (for example, a packet header size + payload size). If the true mathematical sum fits in `uint32_t`, store it in `*out` and return `1`. If it would wrap past `UINT32_MAX`, leave `*out` untouched and return `0`.

#### Step 1: Define the Contract
- **Inputs:** `uint32_t a`, `uint32_t b`, output pointer `uint32_t *out`.
- **Output:** Returns `1` on valid sum, `0` on overflow or `NULL` pointer.
- **Invariant:** No arithmetic wraparound ever gets accepted as a valid size; `*out` is never modified on failure.

#### Step 2: Edge-Case Interrogation (Think Before Typing!)
1. What if `out == NULL`? Guard it first so we never dereference null.
2. What if `a == 0` and `b == 0`? Sum is `0`, headroom is `UINT32_MAX - 0 >= 0` → valid!
3. What if `a == UINT32_MAX` and `b == 0`? `a <= UINT32_MAX - 0` → valid, sum is `UINT32_MAX`.
4. What if `a == UINT32_MAX` and `b == 1`? If we naively tested `(a + b) < a`, we'd rely on wraparound. Better: test **`a > UINT32_MAX - b`** *before* adding! Because `b <= UINT32_MAX`, the subtraction `UINT32_MAX - b` can **never** underflow.

#### Step 3: Plain-English Plan & Hand-Trace Table
1. Reject if `out` is `NULL`.
2. Compute remaining headroom: `UINT32_MAX - b`.
3. If `a` exceeds that headroom, reject (`return 0`).
4. Otherwise store `a + b` into `*out` and `return 1`.

| Case | `a` | `b` | `UINT32_MAX - b` | `a > headroom`? | Result |
| --- | --- | --- | --- | --- | --- |
| Normal | `1000` | `250` | `4294967045` | No | `*out = 1250`, return `1` |
| Exact boundary | `4294967295` | `0` | `4294967295` | No | `*out = 4294967295`, return `1` |
| Off-by-one overflow | `4294967295` | `1` | `4294967294` | Yes (`4294967295 > 4294967294`) | `*out` unchanged, return `0` |
| Both huge | `3000000000` | `2000000000` | `2294967295` | Yes | `*out` unchanged, return `0` |

#### Step 4: Annotated Clean Runnable C17 Code

```c
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

static int safe_add_u32(uint32_t a, uint32_t b, uint32_t *out) {
    if (out == NULL) {
        return 0;                       /* Guard against invalid output pointer */
    }
    if (a > UINT32_MAX - b) {           /* Subtraction cannot underflow: checks headroom */
        return 0;                       /* Reject BEFORE wraparound occurs */
    }
    *out = a + b;                       /* Guaranteed representable in uint32_t */
    return 1;
}

int main(void) {
    uint32_t total = 99U;
    int ok1 = safe_add_u32(1000U, 250U, &total);
    printf("case1: ok=%d total=%" PRIu32 "\n", ok1, total);

    int ok2 = safe_add_u32(UINT32_MAX, 1U, &total);
    printf("case2: ok=%d total=%" PRIu32 "\n", ok2, total);
    return 0;
}
// Output:
// case1: ok=1 total=1250
// case2: ok=0 total=1250
```

#### Step 5: Scientific Debugging Habit
Always compile with your compiler's sharpest radar turned on:
```sh
gcc -std=c17 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined lab.c -o lab
```
If GCC prints a `-Wsign-compare` or `-Wformat` warning, **never silence it with a blind cast**. Ask: *"What range of values can each side actually hold, and where could negative or huge values break my assumption?"*

---

### 6. Build-It-Yourself Mini-Project Lab

**Project: Hardware Byte-Budget & Type-Size Inspector**
A tiny embedded sensor reports its last occupied buffer index in an 8-bit unsigned register (`uint8_t last = 255`). Your job is to compute the total slot count (`last + 1`), report how many bytes the sensor register uses, and expand it into a full type-inspection tool.

**Starter Blueprint** (already loaded in the editor):
```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint8_t last = 255;
    unsigned next = (unsigned)last + 1U;
    printf("%u %zu\n", next, sizeof last);
    return 0;
}
// Output: 256 1
```

- **Level 1 · Core:** Run the starter. Then add a second line printing `sizeof(char)`, `sizeof(uint16_t)`, `sizeof(uint32_t)`, `sizeof(int)`, and `sizeof(size_t)` using `%zu`.
- **Level 2 · Edge-Case Armor:** Add a signed sensor delta `int offset = -3;` and safely check whether `offset` is non-negative and less than `next` **without** triggering a signed-to-unsigned promotion bug.
- **Level 3 · Senior Engineer Upgrade:** Integrate `safe_add_u32` from Section 5 to sum two 32-bit packet lengths (`header_len + payload_len`) and print `"OVERFLOW"` whenever the sum would exceed `UINT32_MAX`, plus print the hex representation (`0x%02X`) of `int8_t(-1)` and `int8_t(-128)`.

**Repair exercise**

Widen the destination variable so it holds the full count (`256`) instead of wrapping around in 8 bits. Keep the input byte `last` unchanged (`sizeof last` must stay `1`).

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint8_t last = 255;
    uint8_t next = (unsigned)last + 1U;
    printf("%u %zu\n", (unsigned)next, sizeof last);
    return 0;
}
```

**Target stdout**

```text
256 1
```

**Verify the repair**

```sh
gcc -std=c17 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined lab.c -o lab
./lab
```

**Hint & Reasoning:** Although `(unsigned)last + 1U` accurately computes `256U` in a temporary register, storing `256U` into `uint8_t next` keeps only the lowest 8 bits (`256 % 256 == 0`). Changing `uint8_t next` to `unsigned next` preserves all bits of `256`.
'''

    ch01 = {
        "id": "c-01-syntax-types",
        "order": 41,
        "language": "c",
        "module": 1,
        "phase": 0,
        "phase_title": "Phase 0 · Complete Syntax Bootcamp",
        "day": 1,
        "sprint_minutes": 45,
        "title": "Complete C17 syntax from #include to sizeof",
        "summary": "Build a hosted C17 program from scratch, understand bytes and two's complement in RAM, choose exact-width integer types, and predict conversions before they happen.",
        "body_md": ch01_body,
        "builtins": [
            {"name": "uint8_t", "signature": "uint8_t b = 255;", "summary": "Exact 8-bit unsigned integer from <stdint.h> (range 0..255, wraps mod 256)."},
            {"name": "int32_t", "signature": "int32_t x = -42;", "summary": "Exact 32-bit signed two's complement integer from <stdint.h>."},
            {"name": "size_t", "signature": "size_t n = sizeof x;", "summary": "Unsigned type from <stddef.h> large enough for any in-memory byte count; print with %zu."},
            {"name": "sizeof", "signature": "sizeof expr / sizeof(Type)", "summary": "Compile-time operator returning an object or type size in C bytes without evaluating fixed-size operands."},
            {"name": "CHAR_BIT", "signature": "CHAR_BIT", "summary": "Number of bits in one C byte from <limits.h> (at least 8; exactly 8 on modern desktop/server CPUs)."},
            {"name": "PRIu32", "signature": 'printf("%" PRIu32 "\\n", v);', "summary": "Portable printf format macro from <inttypes.h> for uint32_t values."},
            {"name": "main", "signature": "int main(void)", "summary": "Hosted program entry point taking zero arguments and returning an OS exit code (0 = success)."},
        ],
        "starter": ch01_starter,
        "syntax_drill": {
            "prompt": "Widen the destination so it holds the full count (256) without wrapping in 8 bits. Keep the input byte unchanged.",
            "broken_code": ch01_broken,
            "expected_stdout": "256 1\n",
        },
        "quiz": [
            {
                "id": "c-m01-q1",
                "kind": "concept",
                "question": "How many C bytes does a char occupy according to the C17 standard?",
                "options": ["8", "1", "CHAR_BIT", "4"],
                "answer": 1,
                "explanation": "By definition in the C standard, sizeof(char) is always 1 C byte (holding CHAR_BIT bits, at least 8).",
            },
            {
                "id": "c-m01-q2",
                "kind": "concept",
                "question": "Which integer literal represents decimal ten (10) in C17?",
                "options": ["010", "0x10", "012", "10.0"],
                "answer": 2,
                "explanation": "A leading zero selects octal (base 8): 012 is 1*8 + 2 = 10, whereas 010 is 8 and 0x10 is 16.",
            },
            {
                "id": "c-m01-q3",
                "kind": "concept",
                "question": "Which printf conversion specifier prints a size_t value (such as the result of sizeof) in decimal?",
                "options": ["%zu", "%d", "%f", "%c"],
                "answer": 0,
                "explanation": "The 'z' length modifier matches size_t and 'u' formats it as an unsigned decimal integer.",
            },
            {
                "id": "c-m01-q4",
                "kind": "concept",
                "question": "What value does the explicit conversion (unsigned)-1 produce in C17?",
                "options": ["0", "UINT_MAX", "Undefined behavior", "-1"],
                "answer": 1,
                "explanation": "Converting a negative integer to unsigned reduces modulo (UINT_MAX + 1), yielding UINT_MAX (all 1-bits).",
            },
            {
                "id": "c-m01-q5",
                "kind": "concept",
                "question": "What happens when you store the value 256 into a uint8_t variable?",
                "options": ["It clamps to 255", "It triggers a compiler error", "It wraps modulo 256 to 0", "It stores 256 automatically"],
                "answer": 2,
                "explanation": "An 8-bit unsigned destination retains only the low 8 bits (256 % 256 == 0). Widen to unsigned int to hold 256.",
            },
        ],
    }

    # ════════════════════════════════════════════════════════════════════════
    # CHAPTER 2: Operators, promotions and sequence points
    # ════════════════════════════════════════════════════════════════════════
    ch02_starter = r'''#include <stdio.h>

int main(void) {
    unsigned bits = 4U;
    int i = 4;
    int enabled = (bits & 4U) != 0;
    if (enabled && i < 10) {
        ++i;
    }
    printf("%d %d\n", enabled, i);
    return 0;
}
'''

    ch02_broken = r'''#include <stdio.h>

int main(void) {
    unsigned bits = 4U;
    int i = 4;
    int enabled = bits & 4U != 0;
    if (enabled && i < 10) {
        ++i;
    }
    printf("%d %d\n", enabled, i);
    return 0;
}
'''

    ch02_body = r'''### 1. The Big Picture & Mental Model (From Zero)

Once you have data sitting in mailboxes (variables), you need **operators** to compute with it, inspect individual bits, make yes/no decisions, and update counters. In C, almost every weird bug beginners hit with operators comes down to confusing **two completely separate questions**:

1. **Grouping (Precedence & Associativity):** *"Which numbers belong to which operator?"* Just like `2 + 3 * 4` means `2 + (3 * 4)` in school algebra, C has a strict pecking order for operators.
2. **Timing (Sequencing / Evaluation Order):** *"Which piece of code finishes running BEFORE another piece starts?"* Surprisingly, parentheses control grouping, **not** execution order!

Let's anchor this chapter in three vivid mental models.

#### Mental Model A: Bitwise Operators Are a Row of Light Switches
Imagine an airplane cockpit panel with 8 toggle switches numbered right-to-left from bit `0` to bit `7`. Each switch can be `0` (OFF) or `1` (ON). Instead of wasting 8 separate `int` variables (32 bytes!) to remember 8 yes/no settings like `READ`, `WRITE`, `EXEC`, `READY`, systems programmers pack all 8 flags into **one single unsigned byte**.

A **bitmask** is a cardboard stencil with cutouts over the exact switches you care about:
- **`&` (Bitwise AND — "Keep only switches ON in BOTH"):** Press your stencil over the panel to *read/test* switches or *clear* unwanted ones.
- **`|` (Bitwise OR — "Flip ON any switch marked in the stencil"):** Turn specific switches ON without disturbing the other switches.
- **`^` (Bitwise XOR — "Flip/Toggle every switch marked in the stencil"):** `0` becomes `1`, `1` becomes `0`.
- **`~` (Bitwise NOT — "Invert every switch"):** Turns every `0` into `1` and every `1` into `0`.
- **`<<` and `>>` (Bit Shifts):** Slide the whole row of bits left (multiplying unsigned numbers by powers of 2) or right (dividing unsigned numbers by powers of 2).

#### Mental Model B: Short-Circuit Operators Are Two-Stage Security Doors
Logical operators (`&&`, `||`, `!`) treat **zero as false** and **any nonzero value as true**, and always produce `int` `0` or `1`.
Think of `A && B` as two locked security doors in a hallway:
- If Door `A` fails (`0`), the guard **immediately stops** and never even walks to Door `B`!
- That's why `d != 0 && (12 / d > 2)` is 100% safe when `d == 0`: the division `12 / d` is **never executed**.
- Conversely, in `A || B`, if Door `A` succeeds (nonzero), the answer is already guaranteed to be `1`, so `B` is skipped.

#### Mental Model C: Integer Promotions (The CPU's Full-Size Scratchpad)
Modern CPUs love doing math in their native word width (`int`, typically 32 bits) rather than tiny 8-bit slices. So before C performs arithmetic or `~` on any type narrower than `int` (like `char`, `uint8_t`, or `int16_t`), C automatically **promotes** it to `int` (whenever `int` can hold all values of that smaller type). If you forget this promotion when flipping bits with `~`, a 1-byte `uint8_t` suddenly turns into a 32-bit negative `int`!

#### Precedence Ladder (Highest → Lowest)
Memorize the big bands — and when in doubt, add parentheses so human readers never have to guess:
1. Postfix: `a[i]`, `f()`, `x++`, `x--`
2. Unary: `++x`, `--x`, `-x`, `!x`, `~x`, `(type)x`, `sizeof`
3. Multiplicative: `*`, `/`, `%`
4. Additive: `+`, `-`
5. Shifts: `<<`, `>>`
6. Relational: `<`, `<=`, `>`, `>=`
7. Equality: `==`, `!=`  *(Notice: ABOVE bitwise AND/XOR/OR!)*
8. Bitwise AND (`&`), then XOR (`^`), then OR (`|`)
9. Logical AND (`&&`), then Logical OR (`||`)
10. Ternary conditional: `cond ? yes : no`
11. Assignment: `=`, `+=`, `&=`, `|=` (groups right-to-left)
12. Comma operator: `expr1, expr2` (evaluates `expr1`, discards it, sequences, then returns `expr2`)

---

### 2. Under the Hood: Bytes, Addresses & Hardware Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Suppose you ask a robot to check if switch #2 is flipped ON, but because C's grammar glues `==` tighter than `&`, the robot first checks whether your stencil equals itself (getting `1`) and accidentally tests switch #0 instead! And when you flip every switch on an 8-switch strip with `~`, the CPU first drops your strip onto a 32-switch workbench and flips all 24 extra zeros above it into `1`s.
>
> - **Tighter glue around comparisons than around bitmasks** → **`operator precedence` (`==`/`!=` vs `&`)**: Because `==` binds tighter than `&`, `flags & mask == mask` parses as `flags & (mask == mask)` — you must write `(flags & mask) == mask`.
> - **Moving an 8-bit strip onto a 32-bit workbench before flipping** → **`integer promotion` (`~value`)**: Promoting `uint8_t value = 1` to 32 bits turns `~value` into `0xFFFFFFFE`, so isolating the low byte requires `& 0xFFU`.
> - **Two security gates where Gate 1 finishes before Gate 2 is touched** → **`&&` short-circuit sequence point**: In `if (enabled && i < 10)`, the left operand completes completely before the right operand runs (or skips the right side entirely if false).

Look closely at what happens inside the CPU's ALU (Arithmetic Logic Unit) in two crucial scenarios:
1. Why **`flags & mask == mask`** breaks while **`(flags & mask) == mask`** works.
2. Why **`~value`** on `uint8_t value = 1` flips **32 bits**, not just 8!

```text
SCENARIO 1: Why Precedence Matters (flags = 12 = 0b1100, mask = 4 = 0b0100)

  Bit position:       3  2  1  0
  flags (12U):        1  1  0  0   (bit 3 and bit 2 are ON)
  mask  ( 4U):        0  1  0  0   (bit 2 is ON)

  CORRECT: (flags & mask) == mask
    Step A (AND):     1100 & 0100  -->  0100 (4U)
    Step B (==):      0100 == 0100 -->  1 (TRUE: bit 2 IS set!)

  BUGGY:   flags & mask == mask    <-- '==' binds TIGHTER than '&'!
    Parsed as:        flags & (mask == mask)
    Step A (==):      0100 == 0100 -->  0001 (1)
    Step B (AND):     1100 & 0001  -->  0000 (0 = FALSE! Tested bit 0 by mistake!)

SCENARIO 2: Integer Promotion on uint8_t value = 1

  BEFORE: uint8_t value in RAM (1 byte)
  +----------+
  | 00000001 |  (0x01)
  +----------+

  Step 1: Promote to 32-bit unsigned (or int) in CPU register:
  00000000 00000000 00000000 00000001   (0x00000001)

  Step 2: Apply bitwise NOT (~): ALL 32 bits flip!
  11111111 11111111 11111111 11111110   (0xFFFFFFFE = -2 as int, 4294967294U as unsigned)

  Step 3: Mask with & 0xFFU to isolate the low 8 bits cleanly:
  00000000 00000000 00000000 11111110   (0x000000FE = 254U)
```

#### Line-by-Line Hand-Trace Table

Trace our bit-gated counter step by step:

| Step | Line | Register / Variables | Why |
| --- | --- | --- | --- |
| 1 | `unsigned bits = 4U;` | `bits = 0b0100` (`4U`) | Bit 2 (`1U << 2`) is ON; bits 0, 1, 3 are OFF. |
| 2 | `int i = 4;` | `i = 4` | Signed loop/event counter starts at 4. |
| 3 | `bits & 4U` | ALU temp: `0b0100 & 0b0100 = 4U` | Parentheses force bitwise AND to run first. |
| 4 | `(bits & 4U) != 0` | `enabled = 1` | Nonzero mask result converts cleanly to boolean `1`. |
| 5 | `if (enabled && i < 10)` | `1` (true) → sequence point → `4 < 10` (`1`) | Left side is true, so `&&` evaluates right side `i < 10`. |
| 6 | `++i;` | `i`: `4 -> 5` | Prefix increment stores `5` into `i`; statement ends with a sequence point. |
| 7 | `printf("%d %d\n", enabled, i);` | stdout: `1 5` | Prints `enabled` (`1`) and updated `i` (`5`). |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Setting, Clearing, Toggling, and Testing Bit Flags
Never memorize magic decimal numbers like `12` or `4` when working with bits. Define named bitmasks using `1U << bit_index` so every reader immediately sees *which* switch you mean.

```c
#include <stdio.h>

int main(void) {
    const unsigned FLAG_READ  = 1U << 0; /* 0b0001 = 1 */
    const unsigned FLAG_WRITE = 1U << 1; /* 0b0010 = 2 */
    const unsigned FLAG_EXEC  = 1U << 2; /* 0b0100 = 4 */

    unsigned perms = FLAG_READ | FLAG_EXEC;          /* 0b0101 = 5: turn ON read + exec */
    int can_exec = (perms & FLAG_EXEC) != 0;         /* test bit 2 -> 1 */
    perms |= FLAG_WRITE;                             /* 0b0111 = 7: add write */
    perms &= ~FLAG_EXEC;                             /* 0b0011 = 3: clear exec */
    perms ^= FLAG_READ;                              /* 0b0010 = 2: toggle read OFF */

    printf("can_exec=%d final_perms=%u\n", can_exec, perms);
    return 0;
}
// Output: can_exec=1 final_perms=2
```

**Try This Experiment:** Add a second `perms ^= FLAG_READ;` right before `printf`. Why does toggling twice always restore the original bit?

#### Walkthrough 2 (Subtle Twist): Integer Promotion, Unsigned Masking & Short-Circuit Guards
Watch how `~(unsigned)value & 0xFFU` avoids signed bit-flip surprises, and how `&&` shields `12 / d` from ever dividing by zero. Notice also how `-7 % 3` produces `-1` in C17 (the remainder takes the sign of the dividend `-7`, because `(-7 / 3) * 3 + (-7 % 3) == (-2)*3 + (-1) == -7`).

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint8_t value = 1;
    unsigned inverse = ~(unsigned)value & 0xFFU;

    int d = 0;
    int safe_check = (d != 0) && (12 / d > 2);
    int rem = -7 % 3;

    printf("inverse=%u safe_check=%d rem=%d\n", inverse, safe_check, rem);
    return 0;
}
// Output: inverse=254 safe_check=0 rem=-1
```

**Try This Experiment:** Change `d = 0` to `d = 3`. What does `safe_check` print now, and why did `12 / d > 2` actually run this time?

#### Walkthrough 3 (Production): Prefix vs Postfix, Ternary Selection & Safe Signed Division
In production C, signed division has **two** fatal traps, not one:
1. Dividing by `0` (`b == 0`) → crash / Undefined Behavior.
2. Dividing `INT_MIN` (`-2147483648`) by `-1` → the mathematical answer `+2147483648` does not fit in a 32-bit signed `int` (`INT_MAX` is `2147483647`), causing hardware `SIGFPE` (crash) on x86-64!

Guard **both** before dividing!

```c
#include <limits.h>
#include <stdio.h>

static int safe_div(int a, int b, int *quotient) {
    if (quotient == NULL) return 0;
    if (b == 0 || (a == INT_MIN && b == -1)) {
        return 0;
    }
    *quotient = a / b;
    return 1;
}

int main(void) {
    int x = 5;
    int before = x++;   /* postfix: yields OLD value 5, then x becomes 6 */
    int after  = ++x;   /* prefix:  x becomes 7, yields NEW value 7 */

    int q1 = 0, q2 = 0;
    int ok1 = safe_div(20, 3, &q1);
    int ok2 = safe_div(INT_MIN, -1, &q2);
    const char *label = ok2 ? "ok" : "rejected";

    printf("before=%d after=%d q1=%d(ok=%d) min_div=%s\n",
           before, after, q1, ok1, label);
    return 0;
}
// Output: before=5 after=7 q1=6(ok=1) min_div=rejected
```

**Try This Experiment:** Call `safe_div(-20, 3, &q1)` and print both `q1` and `-20 % 3`. Verify the C17 identity `(a / b) * b + (a % b) == a`.

---

### 4. Side-by-Side Comparisons & Famous Traps

#### Bitwise vs Logical Operators (Never Mix Them Up!)

| Feature | Bitwise (`&`, `\|`, `~`) | Logical (`&&`, `\|\|`, `!`) |
| --- | --- | --- |
| Operates on | Every individual bit in parallel | Whole truth value (`0` = false, nonzero = true) |
| Return value | Integer with resulting bit pattern | Always `int` `0` or `1` |
| Short-circuits? | **NO!** Always evaluates **both** sides! | **YES!** Stops as soon as answer is known |
| Sequence point? | **NO!** Compiler can evaluate sides in any order | **YES!** Left side finishes completely before right |
| Example: `0 & (1/0)` | **CRASHES!** Evaluates `1/0` anyway | `0 && (1/0)` is **SAFE** (evaluates to `0`) |

#### Sequencing Rules: What Guarantees Order vs What Does NOT

| Construct | Guarantees Left-to-Right Execution? | Example |
| --- | --- | --- |
| Separate statements (`;`) | **YES** | `int a = i++; int b = i++;` (well-defined) |
| `&&`, `\|\|`, `?:`, comma operator `,` | **YES** (sequence point after first operand) | `p != NULL && *p > 0` (well-defined) |
| Parentheses `(...)` | **NO** (grouping only, NOT execution order!) | `(i++) + (i++)` (**Undefined Behavior!**) |
| Function argument commas | **NO** (argument separator, NOT comma operator!) | `printf("%d %d", i++, i++)` (**Undefined Behavior!**) |

> **Famous Trap + Official Fix #1: Precedence Ambush (`bits & mask != 0`)**
>
> ```text
> unsigned bits = 4U;                 /* binary 0100 */
> int enabled = bits & 4U != 0;       /* BUG! Parsed as: bits & (4U != 0) */
> ```
> Because `!=` has **higher precedence** than `&`, C evaluates `4U != 0` first (producing `1`), then computes `0100 & 0001 = 0`! Your check returns `0` even though bit 2 is unmistakably ON!
>
> **Official Fix:** Always parenthesize bitwise mask operations before comparing:
> `(bits & 4U) != 0` (tests whether *any* selected bit is set) or `(bits & mask) == mask` (tests whether *all* selected bits are set).

> **Famous Trap + Official Fix #2: Unsequenced Modifications & Invalid Shifts**
>
> ```text
> int i = 1;
> printf("%d %d\n", i++, i++);        /* UNDEFINED BEHAVIOR! */
> unsigned x = 1U << 32;              /* UNDEFINED BEHAVIOR on 32-bit unsigned! */
> ```
> **Why:** Modifying `i` twice without a sequence point between the modifications is Undefined Behavior — different compilers (or even different `-O` optimization levels!) produce different answers. Similarly, shifting by a negative count or by `>=` the bit width of the promoted left operand is Undefined Behavior.
>
> **Official Fix:** Put each side effect in its own statement (`int a = i++; int b = i++;`), use `unsigned` operands for shifts, and verify shift counts satisfy `0 <= shift && shift < 32`.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Before starting a machine, check that BOTH green "ready" lights are ON and the red "overheat" alarm light is OFF — and only then read the speed dial from the top four switches. If anything is wrong, walk away without scribbling over the caller's saved speed number.
>
> - **Simple Rule** → **Engineering Invariant**: Promote `uint8_t reg` to `unsigned r`, parenthesize every mask comparison (`(r & required) == required` and `(r & BIT_OVERHEAT) == 0U`), and extract the upper nibble via `(r >> 4U) & 0x0FU` with a shift count strictly `< 32`.
> - **What Breaks First** → **Real Failure Mode**: Omitting parentheses around `&` silently tests bit `0` instead of the readiness/overheat bits, while shifting a signed or out-of-range operand (`>= 32`) invokes Undefined Behavior.

**Problem:** An industrial controller sends an 8-bit hardware status byte `reg`:
- Bit `0` (`0x01`): `POWER_OK`
- Bit `1` (`0x02`): `SENSOR_READY`
- Bit `2` (`0x04`): `OVERHEAT` (fault bit!)
- Bits `4..7`: 4-bit unsigned priority level (`0..15`), extracted by shifting right 4 bits and masking with `0x0FU`.

Write `can_dispatch(uint8_t reg, unsigned *out_priority)` that returns `1` only when `POWER_OK` and `SENSOR_READY` are **both** ON, `OVERHEAT` is **OFF**, and writes the extracted priority into `*out_priority`.

#### Step 1: Define the Contract
- **Inputs:** `uint8_t reg`, `unsigned *out_priority`.
- **Outputs:** Returns `1` if safe to run (writing `0..15` to `*out_priority`), else returns `0` without modifying `*out_priority`.
- **Invariant:** All bitwise operations happen on promoted `unsigned` values, masks are parenthesized, and shift count `4` is strictly `< 32`.

#### Step 2: Edge-Case Interrogation
1. `out_priority == NULL` → return `0` immediately.
2. `reg == 0x00` → `POWER_OK` is off → return `0`.
3. `reg == 0x53` (`0b0101_0011`) → priority = `5`, `POWER_OK=1`, `SENSOR_READY=1`, `OVERHEAT=0` → return `1`, `*out_priority = 5`.
4. `reg == 0x57` (`0b0101_0111`) → `OVERHEAT` bit 2 is ON → MUST reject even though power and sensor are ready!

#### Step 3: Plain-English Plan & Hand-Trace Table
1. Validate `out_priority != NULL`.
2. Promote `reg` to `unsigned r = reg;` so every bitwise operation is cleanly unsigned.
3. Require `(r & (POWER_OK | SENSOR_READY)) == (POWER_OK | SENSOR_READY)` AND `(r & OVERHEAT) == 0`.
4. Extract priority via `(r >> 4U) & 0x0FU`, write to `*out_priority`, return `1`.

| `reg` (hex) | Binary | `(r & 0x03) == 0x03` | `(r & 0x04) == 0` | `(r >> 4) & 0x0F` | Result |
| --- | --- | --- | --- | --- | --- |
| `0x53` | `0101 0011` | `1` (both ON) | `1` (not hot) | `5` | `1` (`*out = 5`) |
| `0x57` | `0101 0111` | `1` (both ON) | `0` (OVERHEAT!) | skipped | `0` (`*out` unchanged) |
| `0xF1` | `1111 0001` | `0` (sensor off) | skipped (short-circuit!) | skipped | `0` (`*out` unchanged) |

#### Step 4: Annotated Clean Runnable C17 Code

```c
#include <stdint.h>
#include <stdio.h>

enum {
    BIT_POWER_OK     = 1U << 0,
    BIT_SENSOR_READY = 1U << 1,
    BIT_OVERHEAT     = 1U << 2
};

static int can_dispatch(uint8_t reg, unsigned *out_priority) {
    if (out_priority == NULL) return 0;

    unsigned r = (unsigned)reg;                      /* Avoid signed promotion surprises */
    unsigned required = BIT_POWER_OK | BIT_SENSOR_READY;

    if ((r & required) != required) return 0;        /* Both readiness bits must be ON */
    if ((r & BIT_OVERHEAT) != 0U) return 0;          /* Fault bit overrides readiness */

    *out_priority = (r >> 4U) & 0x0FU;               /* Safe unsigned shift (4 < 32) */
    return 1;
}

int main(void) {
    uint8_t samples[] = {0x53, 0x57, 0xF1};
    for (size_t i = 0; i < 3; ++i) {
        unsigned prio = 99U;
        int ok = can_dispatch(samples[i], &prio);
        printf("reg=0x%02X ok=%d prio=%u\n", (unsigned)samples[i], ok, prio);
    }
    return 0;
}
// Output:
// reg=0x53 ok=1 prio=5
// reg=0x57 ok=0 prio=99
// reg=0xF1 ok=0 prio=99
```

#### Step 5: Scientific Debugging Habit
GCC's `-Wparentheses` (included inside `-Wall`) catches suspicious expressions like `bits & 4U != 0` and `-fsanitize=undefined` catches out-of-range shifts and `INT_MIN / -1` crashes instantly at runtime with the exact file and line number!

---

### 6. Build-It-Yourself Mini-Project Lab

**Project: Bit-Gated Event Counter & Register Decoder**
You are building a lightweight event throttle that increments an active counter only when an enable flag (bit 2) is set and the counter stays below its ceiling.

**Starter Blueprint** (already loaded in the editor):
```c
#include <stdio.h>

int main(void) {
    unsigned bits = 4U;
    int i = 4;
    int enabled = (bits & 4U) != 0;
    if (enabled && i < 10) {
        ++i;
    }
    printf("%d %d\n", enabled, i);
    return 0;
}
// Output: 1 5
```

- **Level 1 · Core:** Run the starter. Then test two changes independently: set `bits = 1U` (predict: `0 4`), and keep `bits = 4U` while starting `i = 10` (predict: `1 10`).
- **Level 2 · Edge-Case Armor:** Add a second bit `const unsigned MASK_SAFE = 1U << 3;` (`8U`). Require **both** bit 2 and bit 3 to be ON using `(bits & (4U | MASK_SAFE)) == (4U | MASK_SAFE)` before incrementing `i`.
- **Level 3 · Senior Engineer Upgrade:** Build a helper `void print_binary8(uint8_t x)` that loops `for (int b = 7; b >= 0; --b)` and prints `(x >> (unsigned)b) & 1U` so you can visually inspect any byte's 8 switches before and after `&`, `|`, `^`, and `~`!

**Repair exercise**

Group the bitwise mask operation before the comparison so `enabled` tests bit 2 instead of bit 0.

```c
#include <stdio.h>

int main(void) {
    unsigned bits = 4U;
    int i = 4;
    int enabled = bits & 4U != 0;
    if (enabled && i < 10) {
        ++i;
    }
    printf("%d %d\n", enabled, i);
    return 0;
}
```

**Target stdout**

```text
1 5
```

**Verify the repair**

```sh
gcc -std=c17 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined lab.c -o lab
./lab
```

**Hint & Reasoning:** Because `!=` has higher precedence than `&`, `bits & 4U != 0` evaluates `4U != 0` (`1`) first and computes `4U & 1U == 0`. Wrapping `(bits & 4U)` in parentheses forces the bitmask test to happen before `!= 0`.
'''

    ch02 = {
        "id": "c-02-syntax-operators",
        "order": 42,
        "language": "c",
        "module": 2,
        "phase": 0,
        "phase_title": "Phase 0 · Complete Syntax Bootcamp",
        "day": 1,
        "sprint_minutes": 45,
        "title": "Operators, promotions and sequence points",
        "summary": "Decode hardware status bits, understand integer promotions, guard risky divisions with short-circuiting, and separate operator precedence from execution order.",
        "body_md": ch02_body,
        "builtins": [
            {"name": "& (bitwise AND)", "signature": "(flags & mask) == mask", "summary": "Keeps only bits set to 1 in both operands; lower precedence than == and !=."},
            {"name": "| (bitwise OR)", "signature": "flags |= mask;", "summary": "Sets every bit marked in mask to 1 while leaving other bits untouched."},
            {"name": "^ (bitwise XOR)", "signature": "flags ^= mask;", "summary": "Toggles (flips) every bit marked in mask."},
            {"name": "~ (bitwise NOT)", "signature": "~(unsigned)b & 0xFFU", "summary": "Inverts all bits of the promoted operand; mask back when keeping narrow widths."},
            {"name": "% (remainder)", "signature": "a % b", "summary": "Remainder of truncating division; nonzero result carries the sign of the dividend a."},
            {"name": "&& / || (short-circuit)", "signature": "d != 0 && 12 / d > 2", "summary": "Logical operators with a sequence point that skip evaluating the right side when the left decides the result."},
            {"name": "?: (conditional)", "signature": "cond ? a : b", "summary": "Evaluates cond completely, then evaluates only the selected branch."},
        ],
        "starter": ch02_starter,
        "syntax_drill": {
            "prompt": "Group the mask operation before the comparison so bit 2 is tested properly.",
            "broken_code": ch02_broken,
            "expected_stdout": "1 5\n",
        },
        "quiz": [
            {
                "id": "c-m02-q1",
                "kind": "concept",
                "question": "What type does a uint8_t operand promote to before addition or bitwise NOT (~) on a standard 32-bit int platform?",
                "options": ["uint8_t", "double", "int", "size_t"],
                "answer": 2,
                "explanation": "Integer promotions widen types narrower than int to int whenever int can represent every value of the smaller type (0..255 fits in int).",
            },
            {
                "id": "c-m02-q2",
                "kind": "concept",
                "question": "Which expression guarantees that the function call f() is NEVER executed?",
                "options": ["0 && f()", "0 & f()", "1 && f()", "0 || f()"],
                "answer": 0,
                "explanation": "Logical AND (&&) short-circuits when its left operand is 0 (false), skipping f(). Bitwise & always evaluates both operands.",
            },
            {
                "id": "c-m02-q3",
                "kind": "concept",
                "question": "What is the exact value of -7 % 3 in C17?",
                "options": ["2", "-1", "1", "-2"],
                "answer": 1,
                "explanation": "In C17, -7 / 3 truncates toward zero to -2, leaving remainder -7 - (-2)*3 = -1 (matching the sign of the dividend -7).",
            },
            {
                "id": "c-m02-q4",
                "kind": "concept",
                "question": "Which construct legally sequences two increments of the same variable i?",
                "options": ["Parentheses alone: (i++) + (i++)", "Function argument commas: printf(\"%d %d\", i++, i++)", "Separate statements ending in semicolons", "Bitwise AND: (i++) & (i++)"],
                "answer": 2,
                "explanation": "Full expressions separated by semicolons are sequenced; parentheses, argument commas, and bitwise operators do not sequence modifications.",
            },
            {
                "id": "c-m02-q5",
                "kind": "concept",
                "question": "Which operator has higher precedence (binds tighter) in C17: != or binary &?",
                "options": ["Binary & binds tighter", "They have equal precedence", "!= binds tighter", "It depends on optimization flags"],
                "answer": 2,
                "explanation": "Equality operators (==, !=) bind tighter than bitwise AND (&), so always write (bits & 4U) != 0.",
            },
        ],
    }

    return [ch01, ch02]
