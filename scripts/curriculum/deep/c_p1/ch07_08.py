"""Deep C17 Chapters 7 & 8: NUL-Terminated Strings & strtol, Structs, Alignment & Tagged Unions."""


def lessons():
    ch07_starter = r'''#include <errno.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    const char *text = "42";
    char *end = NULL;
    errno = 0;
    long value = strtol(text, &end, 10);
    if (end == text || *end != '\0' || errno == ERANGE) {
        return 1;
    }
    if (value < 0 || value > 100) {
        return 1;
    }
    printf("%ld\n", value);
    return 0;
}
'''

    ch07_broken = r'''#include <errno.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    const char *text = "42";
    char *end = NULL;
    errno = 0;
    long value = strtol(text, &end, 16);
    if (end == text || *end != '\0' || errno == ERANGE) {
        return 1;
    }
    if (value < 0 || value > 100) {
        return 1;
    }
    printf("%ld\n", value);
    return 0;
}
'''

    ch07_body = r'''### 1. The Big Picture & Mental Model (From Zero)

If you have ever used Python or JavaScript, strings probably felt magical: `"cat"` knew its own length, grew automatically when you glued words together, and never corrupted memory. In C, **there is no built-in `String` object at all!** Understanding what a C string *really* is down to the individual bytes is one of the highest-leverage milestones in systems programming (and explains why buffer overflows were the most famous security vulnerability of the past 40 years).

Let's anchor this chapter in three crystal-clear everyday pictures.

#### Mental Model A: A C String Is a Freight Train Ending with a Red Caboose (`'\0'`)
A C string is simply a contiguous array of `char` bytes in RAM whose end is marked by a single **zero byte**, written **`'\0'`** (numerical value `0x00`, called the **NUL terminator**).
- Whenever `printf("%s", s)` or `strlen(s)` runs, it starts at byte `0` and walks forward one mailbox at a time (`'c'`, `'a'`, `'t'`, ...) until it sees the red caboose **`0x00`**, and then stops!
- **Crucial consequence:**
  - `'\0'` (NUL byte) is numerical **`0`** (`0x00`).
  - `'0'` (the printable digit zero) is ASCII **`48`** (`0x30`) — completely different!
  - `NULL` is a **null pointer** (`(void *)0`), meaning *"no address at all"* — NOT a character!
  - Even an empty string `""` occupies **1 byte** in RAM (`[0x00]`), so `strlen("") == 0` while `sizeof "" == 1`.
  - Forget the `'\0'` caboose, and `strlen` keeps marching straight off the end of your array into neighboring stack variables or unmapped RAM!

#### Mental Model B: Capacity vs Payload Length vs Terminator
Always keep three separate numbers distinct in your head whenever you touch a `char` buffer:
1. **Capacity (`sizeof word`):** The total physical size of the shipping crate in bytes (e.g. `char word[6]` has capacity `6`).
2. **Payload Length (`strlen(word)`):** The count of visible text bytes *before* the first `'\0'` (e.g. `"cat"` has length `3`).
3. **Mandatory Caboose (`+ 1` byte):** Every valid string of length `L` requires **`L + 1`** bytes of storage! When copying with `memcpy` or `memmove`, copying only `strlen(s)` bytes leaves the caboose behind — always copy **`strlen(s) + 1`**!

#### Mental Model C: Stack Writable Copy vs `.rodata` Read-Only Literal
Look carefully at these two declarations that look almost identical:
- `const char *lit = "cat";` — The compiler places `"cat\0"` in a **read-only** region of your executable (often called `.rodata`). `lit` is just an 8-byte pointer pointing there. Trying to write `lit[0] = 'C'` is **Undefined Behavior** and usually triggers an instant crash (`SIGSEGV`)!
- `char word[6] = "cat";` — C allocates **6 fresh writable bytes on your stack** and copies `'c'`, `'a'`, `'t'`, `'\0'`, `'\0'`, `'\0'` into them. Because `word` owns its own private copy, `word[0] = 'C';` is 100% legal and safe!

---

### 2. Under the Hood: Bytes, Addresses & Hardware Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Writing `char word[6] = "cat"` hands you your own writable chalkboard with a red `'\0'` caboose at box 3, whereas `const char *lit = "cat"` points at a museum plaque behind glass—trying to erase a letter on the plaque triggers an alarm (`SIGSEGV`). When sliding letters left inside the same word, `memmove` moves them cleanly without clobbering overlaps, and `strtol` walks each digit and parks a bookmark (`end`) on the very first leftover byte.
>
> - **Your private chalkboard vs a glass-cased museum plaque** → **`.rodata` string literal vs stack `char[]`**: `word[6]` copies `"cat\0"` into writable stack RAM, while `lit` points into read-only `.rodata` memory where writes cause `SIGSEGV`.
> - **Sliding overlapping train cars left without smashing them** → **`memmove` (overlap-safe byte shift)**: `memmove(word, word + 1, strlen(word))` shifts `'e','a','r','\0'` safely across overlapping indices `1..3`, whereas `memcpy` on overlapping spans is UB.
> - **The bookmark left right after the last digit** → **`strtol` `end`-pointer & `errno == ERANGE`**: Clearing `errno = 0` first and checking `end == text || *end != '\0' || errno == ERANGE` catches empty strings, trailing junk (`"42ms"`), and `long` overflow.

Let's inspect the exact RAM bytes of `char word[6] = "cat"`, the overlapping `memmove` shift on `"pear"` → `"ear"`, and how `strtol(text, &end, 10)` walks characters and parks `end` right on the first unused byte!

```text
DIAGRAM 1: Stack Writable Array vs Read-Only String Literal

  char word[6] = "cat";   (Stack: writable! Remaining slots zero-filled!)
  Address:  0x7ffd1000  +1     +2     +3     +4     +5
           +----------+------+------+------+------+------+
  RAM:     |   'c'    | 'a'  | 't'  | '\0' | '\0' | '\0' |
  Hex:     |   0x63   | 0x61 | 0x74 | 0x00 | 0x00 | 0x00 |
           +----------+------+------+------+------+------+
  strlen:  |<------- 3 bytes ------->| ^ stops at first 0x00!
  sizeof:  |<---------------- 6 bytes total ---------------->|

  const char *lit = "cat"; (Pointer on stack -> .rodata read-only memory!)
  Stack 0x7ffd1008: [ 0x402004 ]  =====>  .rodata 0x402004: ['c']['a']['t']['\0']
                                          (OS marks page READ-ONLY -> write = SIGSEGV!)

DIAGRAM 2: Overlapping Shift — memmove(word, word + 1, strlen(word))

  BEFORE: char word[] = "pear";  (sizeof == 5, strlen == 4)
  Index:      0     1     2     3     4
            +-----+-----+-----+-----+------+
  word:     | 'p' | 'e' | 'a' | 'r' | '\0' |
            +-----+-----+-----+-----+------+
              ^     |<----- 4 bytes to move ----->|
              dst   src (overlaps dst at indices 1, 2, 3!)

  AFTER memmove(word, word + 1, 4):  (copies 'e','a','r','\0' safely left by 1)
  Index:      0     1     2     3     4
            +-----+-----+-----+-----+------+
  word:     | 'e' | 'a' | 'r' | '\0'| '\0' |
            +-----+-----+-----+-----+------+
            |<--- "ear" --->| ^ new caboose at index 3!

DIAGRAM 3: How strtol("42", &end, 10) Validates Every Character

  text ---> [ '4' ][ '2' ][ '\0' ]
              0x34   0x32   0x00
                             ^
                             end points here after consuming '4' and '2'!
  Checks:
    1. end == text?   NO  (at least one digit was parsed)
    2. *end != '\0'?  NO  (no trailing junk like "42ms")
    3. errno == ERANGE? NO (did not overflow `long`)
```

#### Line-by-Line Hand-Trace Table (`strtol` Bulletproof Parser Starter)

| Step | Line | `text` / `*end` / `errno` / `value` | Why |
| --- | --- | --- | --- |
| 1 | `const char *text = "42";` | `text -> ['4','2','\0']` | Read-only view of input string; `const` guards against writes. |
| 2 | `char *end = NULL; errno = 0;` | `end = NULL`, `errno = 0` | **Must clear `errno` first** — `strtol` never resets `errno` to `0` on success! |
| 3 | `long value = strtol(text, &end, 10);` | `value = 42L`, `end = text + 2` (`*end == '\0'`), `errno = 0` | Walks `'4'` (`4`), then `'2'` (`4*10 + 2 = 42`), stops at `'\0'`, writes `&text[2]` into `end`. |
| 4 | `if (end == text \|\| *end != '\0' \|\| errno == ERANGE)` | `0 \|\| 0 \|\| 0` → false (passes!) | Confirms: digits found, zero trailing garbage, no overflow. |
| 5 | `if (value < 0 \|\| value > 100)` | `42 < 0` false, `42 > 100` false | Enforces domain range `[0, 100]` separately from `long` overflow. |
| 6 | `printf("%ld\n", value);` | stdout: `42` | `%ld` matches `long`. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Writable Copy, `strlen` vs `sizeof`, and `'\0'` vs `'0'`
Watch how mutating `word[0] = 'C'` succeeds on a stack array, and notice how inserting a `'\0'` in the middle immediately shortens `strlen` while leaving `sizeof` untouched at `6`!

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    char word[6] = "cat";
    word[0] = 'C';
    printf("word=%s strlen=%zu sizeof=%zu\n", word, strlen(word), sizeof word);

    /* Prove '\0' (0) and '0' (48) are totally different bytes */
    printf("NUL_byte=%d digit_zero=%d\n", (int)'\0', (int)'0');

    word[1] = '\0';                 /* Place a stop sign at index 1! */
    printf("truncated=%s new_strlen=%zu same_sizeof=%zu\n",
           word, strlen(word), sizeof word);
    return 0;
}
// Output:
// word=Cat strlen=3 sizeof=6
// NUL_byte=0 digit_zero=48
// truncated=C new_strlen=1 same_sizeof=6
```

**Try This Experiment:** What happens if you inspect `word[2]` right after `word[1] = '\0'`? The byte `'t'` is **still sitting there in RAM**! `strlen` and `printf("%s")` just stopped early when they hit the `'\0'` at index `1`.

#### Walkthrough 2 (Subtle Twist): `memmove` (Overlap Safe) vs `memcpy` (Disjoint Only)
Neither `memcpy` nor `memmove` cares about `'\0'` — they blindly copy **exactly `n` raw bytes**.
- Use **`memmove`** whenever source and destination might overlap (like shifting characters left inside the same buffer). Calling `memcpy` on overlapping spans is **Undefined Behavior**!
- Use **`memcpy`** only when source and destination are guaranteed non-overlapping, and always pass `strlen(src) + 1` to carry the `'\0'` caboose along!

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    char word[] = "pear";                  /* 5 bytes: 'p','e','a','r','\0' */
    /* Drop first char: move 'e','a','r','\0' (4 bytes = strlen("pear")) left by 1 */
    memmove(word, word + 1, strlen(word));

    char copy[4];
    size_t needed = strlen(word) + 1;      /* 3 letters + 1 NUL = 4 bytes */
    if (needed <= sizeof copy) {
        memcpy(copy, word, needed);        /* Disjoint arrays: memcpy is valid */
    }
    printf("word=%s copy=%s equal=%d\n", word, copy, strcmp(word, copy) == 0);
    return 0;
}
// Output: word=ear copy=ear equal=1
```

**Try This Experiment:** Why did `strcmp(word, copy) == 0` check `== 0` instead of `word == copy`? Because `word == copy` compares **memory addresses** (always false for two separate arrays!), while `strcmp` compares their **characters** and returns `0` when identical!

#### Walkthrough 3 (Production): Why Production Systems Ban `atoi()` and Use `strtol()`
Never use `atoi("abc")` or `atoi("99999999999999999999")`! `atoi("abc")` silently returns `0` (indistinguishable from `"0"`), and overflow in `atoi` is **Undefined Behavior**! `strtol` reports every failure mode cleanly. Note: `strtol` skips leading spaces and allows signs (`+`/`-`); if you want strict digits-only input, add a check on `text[0]`.

```c
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>

static int parse_port(const char *text, int *out_port) {
    if (text == NULL || out_port == NULL || text[0] == '\0') {
        return 0;
    }
    /* Reject leading whitespace or '+'/'-' if we demand strictly digits */
    if (text[0] < '0' || text[0] > '9') {
        return 0;
    }
    char *end = NULL;
    errno = 0;
    long val = strtol(text, &end, 10);
    if (end == text || *end != '\0' || errno == ERANGE) {
        return 0;
    }
    if (val < 1 || val > 65535) {
        return 0;
    }
    *out_port = (int)val;
    return 1;
}

int main(void) {
    const char *inputs[] = {"8080", "42ms", "99999999999999999999999", "0", " 80"};
    for (size_t i = 0; i < 5; ++i) {
        int port = -1;
        int ok = parse_port(inputs[i], &port);
        printf("in=\"%s\" -> ok=%d port=%d\n", inputs[i], ok, port);
    }
    return 0;
}
// Output:
// in="8080" -> ok=1 port=8080
// in="42ms" -> ok=0 port=-1
// in="99999999999999999999999" -> ok=0 port=-1
// in="0" -> ok=0 port=-1
// in=" 80" -> ok=0 port=-1
```

**Try This Experiment:** Notice how `"0"` failed `val < 1`, `"42ms"` failed `*end != '\0'`, the huge number failed `errno == ERANGE`, and `" 80"` failed our strict leading-digit guard!

---

### 4. Side-by-Side Comparisons & Famous Traps

#### Three Things Beginners Constantly Confuse: `'\0'` vs `'0'` vs `NULL`

| Token | Type | Numeric Value | What It Actually Means |
| --- | --- | --- | --- |
| `'\0'` | `int` (char constant) | `0` (`0x00`) | NUL byte marking the **end of a C string** |
| `'0'` | `int` (char constant) | `48` (`0x30`) | Printable ASCII digit zero |
| `NULL` | pointer constant | null address | Pointer pointing to **no object** (never put `NULL` inside a `char`!) |

#### `char s[] = "cat"` vs `const char *s = "cat"`

| Property | `char s[] = "cat";` | `const char *s = "cat";` |
| --- | --- | --- |
| Where bytes live | Stack array (private writable copy) | `.rodata` static storage (read-only!) |
| Can edit `s[0] = 'C'`? | **YES** | **NO** (compile error with `const`; UB/crash without `const`) |
| `sizeof s` | `4` (3 chars + `'\0'`) | `8` (size of a pointer on 64-bit!) |
| `strlen(s)` | `3` | `3` |
| Can reassign `s = "dog";`? | **NO** (array name is not a modifiable variable) | **YES** (pointer can point to another literal) |

#### String & Byte Operations Compared

| Function | Overlap Safe? | Stops at `'\0'`? | Writes `'\0'`? | Main Rule |
| --- | --- | --- | --- | --- |
| `strlen(s)` | N/A | Yes | No | **Undefined Behavior** if `s` has no `'\0'`! |
| `memcpy(d, s, n)` | **NO (UB!)** | No | No | Copies exact `n` bytes between **disjoint** spans |
| `memmove(d, s, n)` | **YES** | No | No | Safe even when `d` and `s` overlap |
| `snprintf(d, cap, ...)` | No | Reads `'\0'` on `%s` | **YES** (when `cap > 0`) | Check `n < 0 \|\| (size_t)n >= cap` |
| `strtol(s, &end, base)` | N/A | Stops at non-digit/`'\0'` | No | Reset `errno = 0`, check `end`, `*end`, `ERANGE` |

> **Famous Trap + Official Fix #1: Missing NUL Byte (`char s[3] = "cat"`) & Classic `strcpy` Overflow**
>
> ```text
> char s[3] = "cat";        /* LEGAL C syntax, DEADLY TRAP! Stores ['c','a','t'] with NO '\0'! */
> size_t n = strlen(s);     /* UNDEFINED BEHAVIOR! Walks off the stack hunting for a 0x00 byte! */
> ```
> And similarly, `strcpy(dst, untrusted)` has **no capacity parameter**, so a long input blindly overwrites adjacent stack variables and return addresses (the classic stack buffer overflow!).
>
> **Official Fix:** Let the compiler size string arrays (`char s[] = "cat";`) or leave room for `+ 1` byte explicitly (`char s[4] = "cat";`). Never use `strcpy`/`strcat`/`gets` — use `snprintf`, or measure `len = strlen(src)` and verify `len + 1 <= cap` before calling `memcpy(dst, src, len + 1)`.

> **Famous Trap + Official Fix #2: Comparing Strings with `==` Instead of `strcmp`**
>
> ```text
> char a[] = "cat";
> char b[] = "cat";
> if (a == b) { ... }       /* ALWAYS FALSE! Compares &a[0] vs &b[0] (two different addresses)! */
> ```
> **Official Fix:** Always compare C strings with `strcmp(a, b) == 0` (from `<string.h>`).

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** To split `"alpha=85"` safely, find the `=` fence, check that the name on the left isn't empty and leaves one empty box for its `'\0'` caboose, verify the number on the right has zero leftover letters and fits `0..100`, and only *then* copy the answer out.
>
> - **Simple Rule** → **Engineering Invariant**: Validate `strchr(line, '=')`, enforce `0 < key_len < key_cap` (reserving `+ 1` byte for `'\0'`), and pass every `strtol` + range check before executing `memcpy(key_out, line, key_len)` and `key_out[key_len] = '\0'`.
> - **What Breaks First** → **Real Failure Mode**: Allowing `key_len == key_cap` omits or overwrites the NUL terminator (causing an out-of-bounds `strlen`/`printf` overrun), while forgetting `errno = 0` or `*end != '\0'` silently misreads stale errors or trailing garbage like `"beta=42ms"`.

**Problem:** Write `parse_kv_score(const char *line, char *key_out, size_t key_cap, long *val_out)` that splits a configuration line like `"alpha=85"` at the first `'='`, safely copies the key into `key_out` (rejecting empty keys or truncation), and parses the right-hand side with `strtol` (base 10, no trailing junk, no `ERANGE`, range `0..100`).

#### Step 1: Define the Contract
- **Inputs:** `const char *line`, output `char *key_out` with capacity `key_cap`, output `long *val_out`.
- **Outputs:** Returns `1` on valid `"<key>=<0..100>"` and populates both outputs; returns `0` on any malformed input or tight buffer.
- **Invariant:** `key_out` is ALWAYS NUL-terminated on success and NEVER written past `key_cap` bytes.

#### Step 2: Edge-Case Interrogation
1. Any `NULL` pointer or `key_cap == 0` → reject immediately.
2. No `'='` found (`strchr(line, '=') == NULL`) → reject!
3. Empty key (`"=42"` → `key_len == 0`) → reject!
4. Key too long (`key_len >= key_cap` — remember `+ 1` for `'\0'`!) → reject!
5. Bad value (`"alpha="`, `"alpha=42x"`, `"alpha=999"`, `"alpha=999999999999999999999"`) → rejected cleanly by `strtol` + range check!

#### Step 3: Plain-English Plan & Hand-Trace Table
1. Validate pointers and `key_cap > 0`.
2. Locate `const char *eq = strchr(line, '=');` — fail if `NULL`.
3. Compute `size_t key_len = (size_t)(eq - line);` — fail if `key_len == 0 || key_len >= key_cap`.
4. Parse `eq + 1` via `strtol` with `errno = 0`, rejecting `end == eq + 1`, `*end != '\0'`, `errno == ERANGE`, or outside `[0, 100]`.
5. Only **after** every check succeeds, `memcpy(key_out, line, key_len); key_out[key_len] = '\0'; *val_out = val; return 1;`.

| Input `line` | `eq - line` (`key_len`) | `eq + 1` | `strtol` & bounds | Result |
| --- | --- | --- | --- | --- |
| `"alpha=85"` (`cap=8`) | `5` (`5 < 8` OK) | `"85"` | `85` in `[0,100]` | `1` (`key="alpha"`, `val=85`) |
| `"=85"` (`cap=8`) | `0` (empty key!) | — | skipped | `0` |
| `"toolongkey=10"` (`cap=8`) | `10` (`10 >= 8`!) | — | skipped | `0` |
| `"beta=42ms"` (`cap=8`) | `4` OK | `"42ms"` | `*end == 'm' != '\0'` | `0` |

#### Step 4: Annotated Clean Runnable C17 Code

```c
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int parse_kv_score(const char *line,
                          char *key_out, size_t key_cap,
                          long *val_out) {
    if (!line || !key_out || !val_out || key_cap == 0) {
        return 0;
    }
    const char *eq = strchr(line, '=');
    if (!eq) {
        return 0;                       /* Missing '=' delimiter */
    }
    size_t key_len = (size_t)(eq - line);
    if (key_len == 0 || key_len >= key_cap) {
        return 0;                       /* Empty key or no room for key + '\0' */
    }

    const char *rhs = eq + 1;
    char *end = NULL;
    errno = 0;                          /* Clear stale errno BEFORE calling strtol */
    long val = strtol(rhs, &end, 10);
    if (end == rhs || *end != '\0' || errno == ERANGE) {
        return 0;
    }
    if (val < 0 || val > 100) {
        return 0;
    }

    /* Commit outputs ONLY after all validation has passed */
    memcpy(key_out, line, key_len);
    key_out[key_len] = '\0';            /* Explicitly place the NUL caboose! */
    *val_out = val;
    return 1;
}

int main(void) {
    const char *tests[] = {"alpha=85", "=85", "toolongkey=10", "beta=42ms"};
    for (size_t i = 0; i < 4; ++i) {
        char key[8] = "";
        long val = -1;
        int ok = parse_kv_score(tests[i], key, sizeof key, &val);
        printf("test%zu: ok=%d key=%s val=%ld\n", i + 1, ok, ok ? key : "-", val);
    }
    return 0;
}
// Output:
// test1: ok=1 key=alpha val=85
// test2: ok=0 key=- val=-1
// test3: ok=0 key=- val=-1
// test4: ok=0 key=- val=-1
```

#### Step 5: Scientific Debugging Habit
String bugs are **off-by-one** bugs 90% of the time (forgetting `+ 1` for `'\0'`). Compile with `-fsanitize=address,undefined`: ASan catches a 1-byte buffer overrun in `memcpy`/`strlen` the very millisecond it touches the redzone byte!

---

### 6. Build-It-Yourself Mini-Project Lab

**Project: Bulletproof Decimal Score Parser**
Accept a decimal score from `0` to `100` with zero trailing characters and full overflow detection using `strtol` and `errno`.

**Starter Blueprint** (already loaded in the editor):
```c
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    const char *text = "42";
    char *end = NULL;
    errno = 0;
    long value = strtol(text, &end, 10);
    if (end == text || *end != '\0' || errno == ERANGE) {
        return 1;
    }
    if (value < 0 || value > 100) {
        return 1;
    }
    printf("%ld\n", value);
    return 0;
}
// Output: 42
```

- **Level 1 · Core:** Run the starter (`42`). Test `"42ms"` (predict: exits `1` because `*end == 'm'`), then test `"000"` (predict: prints `0`, because base `10` does NOT treat leading zeros as octal!).
- **Level 2 · Edge-Case Armor:** Reject leading whitespace (`"  42"`) and explicit signs (`"+42"`) by checking `text[0] >= '0' && text[0] <= '9'` before calling `strtol`.
- **Level 3 · Senior Engineer Upgrade:** Write a safe helper `void trim_leading_spaces(char *s)` using `memmove` (remembering `+ 1` for `'\0'`!) so `"   42"` is trimmed in place before passing into your strict parser.

**Repair exercise**

Fix the radix passed to `strtol` so `"42"` is parsed in decimal (four tens plus two = `42`) instead of hexadecimal (`66`).

```c
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    const char *text = "42";
    char *end = NULL;
    errno = 0;
    long value = strtol(text, &end, 16);
    if (end == text || *end != '\0' || errno == ERANGE) {
        return 1;
    }
    if (value < 0 || value > 100) {
        return 1;
    }
    printf("%ld\n", value);
    return 0;
}
```

**Target stdout**

```text
42
```

**Verify the repair**

```sh
gcc -std=c17 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined lab.c -o lab
./lab
```

**Hint & Reasoning:** Passing base `16` instructs `strtol` to read `"42"` as hexadecimal (`4 * 16 + 2 = 66`). Changing `&end, 16` to `&end, 10` restores base-10 decimal place values and outputs `42`.
'''

    ch07 = {
        "id": "c-07-strings-buffers",
        "order": 47,
        "language": "c",
        "module": 7,
        "phase": 1,
        "phase_title": "Phase 1 · Pointers, Memory & Data Layout",
        "day": 1,
        "sprint_minutes": 45,
        "title": "NUL-terminated strings, bounded buffers and strtol",
        "summary": "Track capacity, payload length, and the NUL terminator separately; copy overlapping bytes safely with memmove; and parse integers reliably with strtol and errno.",
        "body_md": ch07_body,
        "builtins": [
            {"name": "strlen", "signature": "size_t n = strlen(s);", "summary": "Counts bytes before the first '\\0' terminator; requires a valid NUL-terminated string."},
            {"name": "strcmp", "signature": "strcmp(a, b) == 0", "summary": "Compares two NUL-terminated strings lexicographically; returns 0 when equal."},
            {"name": "memcpy", "signature": "memcpy(dst, src, n);", "summary": "Copies exactly n raw bytes between guaranteed non-overlapping buffers."},
            {"name": "memmove", "signature": "memmove(dst, src, n);", "summary": "Copies n raw bytes safely even when dst and src overlap."},
            {"name": "strchr", "signature": "const char *p = strchr(s, '=');", "summary": "Finds the first occurrence of a character in a C string, or returns NULL."},
            {"name": "strtol", "signature": "long v = strtol(s, &end, 10);", "summary": "Converts text to long in a chosen base while reporting the first unused character via end."},
            {"name": "errno / ERANGE", "signature": "errno = 0; ... if (errno == ERANGE)", "summary": "Thread-local error code from <errno.h> flagging numeric overflow/underflow after strtol."},
        ],
        "starter": ch07_starter,
        "syntax_drill": {
            "prompt": "Parse the score using decimal (base 10) place values instead of hexadecimal.",
            "broken_code": ch07_broken,
            "expected_stdout": "42\n",
        },
        "quiz": [
            {
                "id": "c-m07-q1",
                "kind": "concept",
                "question": "What does strlen(\"\") return for an empty NUL-terminated string?",
                "options": ["1", "0", "Undefined behavior", "-1"],
                "answer": 1,
                "explanation": "The NUL byte '\\0' sits at index 0, so there are zero payload bytes before it (even though sizeof \"\" is 1).",
            },
            {
                "id": "c-m07-q2",
                "kind": "concept",
                "question": "Which standard function is guaranteed safe when copying between overlapping memory ranges?",
                "options": ["memcpy", "strlen", "memmove", "strcmp"],
                "answer": 2,
                "explanation": "memmove behaves as if copying through a temporary buffer, whereas overlapping memcpy is Undefined Behavior.",
            },
            {
                "id": "c-m07-q3",
                "kind": "concept",
                "question": "Which declaration creates a private, writable copy of \"x\" that you can legally modify via a[0] = 'y'?",
                "options": ['const char *a = "x";', 'char *a = "x";', 'char a[] = "x";', 'char a[1] = "x";'],
                "answer": 2,
                "explanation": 'char a[] = "x"; allocates a writable 2-byte array on the stack initialized with {\'x\', \'\\0\'}.',
            },
            {
                "id": "c-m07-q4",
                "kind": "concept",
                "question": "After calling long v = strtol(text, &end, 10);, how do you reliably detect that NO digits were parsed?",
                "options": ["v == 0", "errno == 0", "end == text", "end == NULL"],
                "answer": 2,
                "explanation": "A valid input \"0\" also returns v == 0; checking end == text unambiguously proves zero characters were converted.",
            },
            {
                "id": "c-m07-q5",
                "kind": "concept",
                "question": "What value does strtol(\"42\", &end, 16) return compared to strtol(\"42\", &end, 10)?",
                "options": ["42 in both cases", "66 in base 16 vs 42 in base 10", "34 in base 16 vs 42 in base 10", "0 because base 16 requires 0x"],
                "answer": 1,
                "explanation": "Base 16 evaluates 4*16 + 2 = 66, whereas base 10 evaluates 4*10 + 2 = 42.",
            },
        ],
    }

    # ════════════════════════════════════════════════════════════════════════
    # CHAPTER 8: Struct alignment, flexible arrays and tagged unions
    # ════════════════════════════════════════════════════════════════════════
    ch08_starter = r'''#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct Packet {
    size_t len;
    char bytes[];
};

int main(void) {
    size_t n = 3;
    if (n > SIZE_MAX - sizeof(struct Packet)) {
        return 1;
    }
    struct Packet *p = malloc(sizeof *p + n);
    if (!p) {
        return 1;
    }
    p->len = n;
    memcpy(p->bytes, "ABC", n);
    printf("%zu %.*s\n", p->len, (int)p->len, p->bytes);
    free(p);
    return 0;
}
'''

    ch08_broken = r'''#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct Packet {
    size_t len;
    char bytes[];
};

int main(void) {
    size_t n = 3;
    if (n > SIZE_MAX - sizeof(struct Packet)) {
        return 1;
    }
    struct Packet *p = malloc(sizeof *p + n);
    if (!p) {
        return 1;
    }
    p->len = n;
    memcpy(p->bytes, "ABC", n);
    printf("%zu %.*s\n", p->len, (int)p->len - 1, p->bytes);
    free(p);
    return 0;
}
'''

    ch08_body = r'''### 1. The Big Picture & Mental Model (From Zero)

Real systems rarely juggle single lone integers. A network packet has a length, a type, and raw payload bytes; a database row has an ID, a status flag, and a value. C's **`struct`**, **`union`**, and **flexible array members** let you glue fields together into exact, predictable layouts in RAM — with zero hidden object headers or virtual-table overhead!

Let's anchor all three concepts with vivid physical analogies.

#### Mental Model A: Struct Padding Is Aligned Parking Spaces for a CPU Forklift
Suppose you define:
```text
struct Record {
    char kind;   // 1 byte
    int  id;     // 4 bytes
    char flag;   // 1 byte
};
```
Your first instinct says: `1 + 4 + 1 = 6` bytes, right? Yet `sizeof(struct Record)` is **`12` bytes** on almost every 32-bit and 64-bit machine! Why did C insert **6 invisible empty bytes**?

Picture your CPU's memory bus as a **forklift whose forks are welded 4 bytes wide**, designed to scoop up 4-byte `int`s only at addresses divisible by 4 (`0, 4, 8, 12, ...`).
- `kind` parks at offset `0` (1 byte).
- If `id` parked right next door at offset `1..4`, it would straddle two 4-byte forklift slots — forcing the CPU to do two memory fetches and shift bits together (or crash on strict hardware!).
- So the compiler inserts **3 internal padding bytes** at offsets `1, 2, 3`, placing `id` cleanly at offset **`4..7`** (aligned to `_Alignof(int) == 4`).
- `flag` parks at offset `8`.
- Finally, imagine an **array** `struct Record arr[2];`! Element `1` must ALSO start at a multiple of `4` so `arr[1].id` stays aligned! So the compiler adds **3 tail padding bytes** at offsets `9, 10, 11`, making the total struct stride **`12` bytes** (a multiple of `4`)!
- **Pro Engineer Trick:** Simply reordering fields from **largest alignment to smallest** (`int id; char kind; char flag;`) shrinks the struct from **12 bytes down to 8 bytes** — a **33% RAM and CPU-cache savings** for free!

#### Mental Model B: A Tagged Union Is a Shared Locker with a Magnetic Label on the Door
Unlike a `struct` (which gives every field its *own* separate room), a **`union`** gives all its members the **exact same starting address** — big enough only for the single largest member!
- That's awesome for saving RAM when a value is *either* an `int count` *or* a `char letter` (never both at once).
- The danger: a raw `union` has **no memory of which member you last stored**!
- The solution used everywhere in compilers, OS kernels, and interpreters (and Rust's `enum` under the hood!): wrap the `union` inside a `struct` paired with an **`enum` tag** — a magnetic label on the locker door telling every reader which field is currently active!

#### Mental Model C: A Flexible Array Member Is a Flatbed Trailer Welded onto a Truck
In C17, the **last** member of a `struct` (that has at least one other named member) can be an unsized array like `char bytes[];`.
- `sizeof(struct Packet)` measures ONLY the fixed header (`size_t len` plus any padding).
- When you call `malloc(sizeof *p + n)`, you get **ONE single contiguous heap block** containing the header immediately followed by `n` payload bytes — one `malloc`, one `free`, zero pointer chasing, and maximum CPU cache speed!

---

### 2. Under the Hood: Bytes, Addresses & Hardware Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A 4-byte CPU forklift only scoops `int` boxes from parking spaces numbered 0, 4, 8, 12, so putting a 1-byte box before an `int` wastes 3 empty spaces in the middle and 3 more at the tail—simply parking the big `int` box first shrinks the whole struct from 12 bytes to 8! And a flexible array member bolts a variable-length flatbed right onto the back of the header inside one single heap block.
>
> - **Empty spacer slots keeping the forklift lined up** → **`internal & tail alignment padding` (`_Alignof`)**: `struct Record` pads offsets `1..3` so `id` starts at a multiple of `_Alignof(int) == 4`, and pads `9..11` so `arr[1].id` stays aligned in arrays.
> - **Parking the widest box first to eliminate gaps** → **`field reordering` (`struct Compact`)**: Ordering `int id; char kind; char flag;` shrinks `sizeof` from `12` to `8` bytes with zero semantic change.
> - **Welding the payload trailer directly behind the header** → **`flexible array member` (`malloc(sizeof *p + n)`)**: Allocates fixed `size_t len` and `n` raw `bytes[]` in one contiguous heap block, printed safely with `%.*s` and released with one `free(p)`.

Compare the exact byte offsets of an unoptimized vs field-ordered `struct`, plus a tagged union and a single-allocation flexible array member!

```text
DIAGRAM 1: Struct Alignment & Padding (4-byte int, _Alignof(int) == 4)

  BEFORE REORDERING: struct Record { char kind; int id; char flag; };  (sizeof == 12)
  Offset:   0    1    2    3    4    5    6    7    8    9   10   11
          +----+----+----+----+----+----+----+----+----+----+----+----+
  RAM:    | K  | .. | .. | .. | I0 | I1 | I2 | I3 | F  | .. | .. | .. |
          +----+----+----+----+----+----+----+----+----+----+----+----+
               |<-- 3 pad --->|<-- aligned int -->|    |<-- 3 tail -->|
          |<-------------------- array stride = 12 ------------------>|

  AFTER REORDERING:  struct Compact { int id; char kind; char flag; }; (sizeof == 8!)
  Offset:   0    1    2    3    4    5    6    7
          +----+----+----+----+----+----+----+----+
  RAM:    | I0 | I1 | I2 | I3 | K  | F  | .. | .. |
          +----+----+----+----+----+----+----+----+
          |<-- aligned int -->|         |<-2 tail>|   SAVED 4 BYTES PER ELEMENT!

DIAGRAM 2: Flexible Array Member — ONE Contiguous Allocation

  struct Packet { size_t len; char bytes[]; };
  struct Packet *p = malloc(sizeof *p + 3);

  Heap address 0x55a01040 (8-byte size_t len)         +8    +9    +10
  +-------------------------------------------------+-----+-----+-----+
  |             len = 3 (8 bytes)                   | 'A' | 'B' | 'C' |
  +-------------------------------------------------+-----+-----+-----+
  ^                                                 ^           ^
  p                                              p->bytes[0]  p->bytes[2]
                                                 (NO '\0' needed — len tracks exact size!)
```

#### Line-by-Line Hand-Trace Table (`struct Packet` Starter)

| Step | Line | Heap / Variables | Why |
| --- | --- | --- | --- |
| 1 | `size_t n = 3;` | `n = 3` | Payload contains 3 raw bytes (`'A'`, `'B'`, `'C'`). |
| 2 | `if (n > SIZE_MAX - sizeof(struct Packet))` | `3 > SIZE_MAX - 8` → false | Guards `sizeof *p + n` against unsigned wraparound BEFORE adding! |
| 3 | `struct Packet *p = malloc(sizeof *p + n);` | `p = 0x55a01040` (11 bytes allocated) | Allocates header (`8` bytes) + payload (`3` bytes) in ONE block. |
| 4 | `p->len = n;` | `[len=3][?][?][?]` | Arrow operator `p->len` is shorthand for `(*p).len`. |
| 5 | `memcpy(p->bytes, "ABC", n);` | `[len=3]['A']['B']['C']` | Copies 3 bytes right into the trailing flexible array (no `'\0'` needed). |
| 6 | `printf("%zu %.*s\n", p->len, (int)p->len, p->bytes);` | stdout: `3 ABC` | `%.*s` caps printing at **at most `3` bytes** so `printf` never reads past `'C'`! |
| 7 | `free(p);` | Heap block released | One single `free(p)` frees BOTH header and flexible payload! |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Designated Initializers, `->`, `offsetof`, `_Alignof`, and Field Ordering
Notice two awesome C17 features here:
1. **Designated initializers** (`.kind = 'A', .id = 7`) name fields explicitly regardless of order, and **automatically zero-initialize** any omitted field (here `.flag` becomes `0`, NOT random stack garbage!).
2. `offsetof(Type, member)` (from `<stddef.h>`) and `_Alignof(Type)` let your code prove exact alignment invariants portably!

```c
#include <stddef.h>
#include <stdio.h>

struct Record {
    char kind;
    int id;
    char flag;
};

struct Compact {
    int id;
    char kind;
    char flag;
};

int main(void) {
    struct Record r = {.kind = 'A', .id = 7};   /* .flag is zero-initialized */
    struct Record *p = &r;

    int aligned = (offsetof(struct Record, id) % _Alignof(int) == 0);
    printf("id=%d flag=%d aligned=%d sizeof_Record=%zu sizeof_Compact=%zu\n",
           p->id, (int)p->flag, aligned,
           sizeof(struct Record), sizeof(struct Compact));
    return 0;
}
// Output: id=7 flag=0 aligned=1 sizeof_Record=12 sizeof_Compact=8
```

**Try This Experiment:** Print `offsetof(struct Record, kind)`, `offsetof(struct Record, id)`, and `offsetof(struct Record, flag)` using `%zu`. Confirm they match `0`, `4`, and `8` from our ASCII diagram!

#### Walkthrough 2 (Subtle Twist): Tagged Union (`enum` + `union`) with Exhaustive `switch`
Never pass a bare `union` around without a tag! Updating both `.tag` and `.data.<field>` together guarantees that every reader dispatches to the exact right member.

```c
#include <stdio.h>

enum Kind { KIND_COUNT, KIND_LETTER, KIND_RATIO };

struct Value {
    enum Kind tag;
    union {
        int count;
        char letter;
        double ratio;
    } data;
};

static void print_value(const struct Value *v) {
    if (!v) return;
    switch (v->tag) {
    case KIND_COUNT:
        printf("count=%d\n", v->data.count);
        break;
    case KIND_LETTER:
        printf("letter=%c\n", v->data.letter);
        break;
    case KIND_RATIO:
        printf("ratio=%.2f\n", v->data.ratio);
        break;
    default:
        puts("invalid-tag");
        break;
    }
}

int main(void) {
    struct Value a = {.tag = KIND_COUNT,  .data.count  = 12};
    struct Value b = {.tag = KIND_LETTER, .data.letter = 'Z'};
    struct Value c = {.tag = KIND_RATIO,  .data.ratio  = 3.25};
    print_value(&a);
    print_value(&b);
    print_value(&c);
    return 0;
}
// Output:
// count=12
// letter=Z
// ratio=3.25
```

**Try This Experiment:** Print `sizeof(struct Value)`. Notice how the union itself takes only `sizeof(double)` (`8` bytes) rather than `sizeof(int) + sizeof(char) + sizeof(double)`!

#### Walkthrough 3 (Production): Flexible Array Member with Typed Elements (`uint16_t`)
When a flexible array holds elements wider than `char` (like `uint16_t samples[]`), your overflow check MUST divide by `sizeof p->samples[0]` before multiplying:
`if (count > (SIZE_MAX - sizeof *p) / sizeof p->samples[0]) return NULL;`!

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct SampleFrame {
    size_t count;
    uint16_t samples[];     /* Flexible array member: MUST be the final member */
};

static struct SampleFrame *frame_create(const uint16_t *src, size_t count) {
    if (count > 0 && src == NULL) return NULL;
    if (count > (SIZE_MAX - sizeof(struct SampleFrame)) / sizeof(uint16_t)) {
        return NULL;
    }
    struct SampleFrame *f = malloc(sizeof *f + count * sizeof f->samples[0]);
    if (!f) return NULL;
    f->count = count;
    for (size_t i = 0; i < count; ++i) {
        f->samples[i] = src[i];
    }
    return f;
}

int main(void) {
    uint16_t raw[] = {100, 250, 400};
    struct SampleFrame *f = frame_create(raw, 3);
    if (!f) return 1;

    unsigned total = 0;
    for (size_t i = 0; i < f->count; ++i) {
        total += f->samples[i];
    }
    printf("count=%zu total=%u\n", f->count, total);
    free(f);
    return 0;
}
// Output: count=3 total=750
```

**Try This Experiment:** Why can't you copy a `struct SampleFrame` with `*f2 = *f1;`? Because ordinary struct assignment copies only `sizeof(struct SampleFrame)` (the fixed header) and completely **ignores** the dynamic flexible array tail!

---

### 4. Side-by-Side Comparisons & Famous Traps

#### `struct` vs `union` vs Tagged `union`

| Feature | `struct` | Bare `union` | Tagged `union` (`struct` + `enum` + `union`) |
| --- | --- | --- | --- |
| Field storage | Separate non-overlapping offsets | **Overlapping** at offset `0` | Tag at start + overlapping payload |
| Total size | Sum of fields + internal/tail padding | `>=` largest member + alignment padding | `sizeof(tag)` + padding + largest member |
| Active members | **All** members simultaneously | **One** member at a time | **One** member, explicitly identified by `tag` |
| Safety | Safe to read any initialized field | Easy to misread wrong member | Safe when validated via `switch (v.tag)` |

#### Struct Member Access & Layout Operators

| Expression | Meaning | Notes |
| --- | --- | --- |
| `obj.id` | Access member `id` on a struct value | Dot `.` binds tighter than unary `*`! |
| `p->id` | Access member `id` via struct pointer (`(*p).id`) | Writing `*p.id` is a syntax error (`*(p.id)`)! |
| `offsetof(T, id)` | Byte displacement of `id` from base of `T` | From `<stddef.h>`; never apply to a bit-field |
| `_Alignof(T)` | Required alignment of type `T` in bytes | Always a power of 2 (`1, 2, 4, 8, ...`) |

> **Famous Trap + Official Fix #1: Comparing Structs with `memcmp(&a, &b, sizeof a)`**
>
> ```text
> struct Record a = {.kind = 'A', .id = 7, .flag = 1};
> struct Record b;
> b.kind = 'A'; b.id = 7; b.flag = 1;
> if (memcmp(&a, &b, sizeof a) == 0) { ... }   /* BUG! Padding bytes in `b` hold random stack garbage! */
> ```
> **Why:** Even when every named field of `a` and `b` is identical, the **6 invisible padding bytes** inside `b` are never guaranteed to match `a`'s padding bytes! `memcmp` compares all 12 raw bytes — including the garbage padding — and randomly returns "not equal"!
>
> **Official Fix:** Always write an explicit field-by-field comparison function (`a.kind == b.kind && a.id == b.id && a.flag == b.flag`). Likewise, when sending data over a network or saving to disk, serialize each field explicitly rather than dumping raw struct bytes (because padding and endianness vary across machines!).

> **Famous Trap + Official Fix #2: Missing Overflow Check on Flexible Array Allocation**
>
> ```text
> struct Packet *p = malloc(sizeof *p + n);   /* BUG if n == SIZE_MAX: wraps to small allocation! */
> ```
> **Official Fix:** Always check `if (n > SIZE_MAX - sizeof *p)` (or `n > (SIZE_MAX - sizeof *p) / sizeof elem` for multi-byte elements) *before* adding or multiplying!

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** To check whether two shared lockers hold the same thing, first read the magnetic tag on both doors—never compare raw locker footprints blindly because the invisible empty padding spaces inside a struct can hold random dust!
>
> - **Simple Rule** → **Engineering Invariant**: Guard `!a || !b || a->kind != b->kind`, dispatch exclusively through `switch (a->kind)`, and compare only the active member's fields (checking `pa && pb`, `pa->len == pb->len`, and `pa->len == 0` before calling `memcmp` on payload bytes).
> - **What Breaks First** → **Real Failure Mode**: Running `memcmp(&e1, &e2, sizeof e1)` compares indeterminate padding bytes and inactive union bytes, causing false negatives on equal events or comparing an `int` bit pattern against a pointer.

**Problem:** Design a tagged telemetry message `struct Event` that can carry either an error code (`int code`) or a variable-length UTF-8/ASCII label stored in a separate flexible `struct Packet`, along with an explicit `events_equal()` comparator that ignores padding bytes and handles `NULL` safely.

#### Step 1: Define the Contract
- **Types:** `enum EventKind { EV_CODE, EV_TEXT }`, `struct Event { enum EventKind kind; union { int code; const struct Packet *pkt; } body; }`.
- **Operations:** `events_equal(const struct Event *a, const struct Event *b)` returns `1` iff both have the same tag and equal active payloads (never using raw `memcmp` on the outer struct!).
- **Invariant:** Every `struct Event` switches on `kind` before touching `body.code` or `body.pkt`.

#### Step 2: Edge-Case Interrogation
1. Either `a == NULL` or `b == NULL` → return `0`.
2. Different tags (`EV_CODE` vs `EV_TEXT`) → return `0` immediately (never compare an `int` bit pattern against a pointer!).
3. Both `EV_TEXT` with `pkt == NULL` → check `NULL` before touching `pkt->len`!
4. Both `EV_TEXT` with `pkt->len == 0` → equal without passing `0` or invalid pointers to `memcmp`!

#### Step 3: Plain-English Plan & Hand-Trace Table
1. Reject if `!a || !b` or `a->kind != b->kind`.
2. Switch on `a->kind`:
   - `EV_CODE`: return `a->body.code == b->body.code`.
   - `EV_TEXT`: check both `pkt` non-NULL, check `len` equal, then compare `len` payload bytes via `memcmp` (only when `len > 0`).

| `a` | `b` | Same tag? | Payload check | Result |
| --- | --- | --- | --- | --- |
| `EV_CODE(404)` | `EV_CODE(404)` | Yes | `404 == 404` | `1` |
| `EV_CODE(404)` | `EV_TEXT("OK")` | No | skipped | `0` |
| `EV_TEXT("OK")` | `EV_TEXT("OK")` | Yes | `len 2 == 2`, bytes `"OK" == "OK"` | `1` |
| `EV_TEXT("OK")` | `EV_TEXT("NO")` | Yes | `len 2 == 2`, bytes differ | `0` |

#### Step 4: Annotated Clean Runnable C17 Code

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct Packet {
    size_t len;
    char bytes[];
};

enum EventKind { EV_CODE, EV_TEXT };

struct Event {
    enum EventKind kind;
    union {
        int code;
        const struct Packet *pkt;
    } body;
};

static struct Packet *packet_from(const char *s) {
    size_t n = strlen(s);
    if (n > SIZE_MAX - sizeof(struct Packet)) return NULL;
    struct Packet *p = malloc(sizeof *p + n);
    if (!p) return NULL;
    p->len = n;
    if (n > 0) memcpy(p->bytes, s, n);
    return p;
}

static int events_equal(const struct Event *a, const struct Event *b) {
    if (!a || !b || a->kind != b->kind) return 0;
    switch (a->kind) {
    case EV_CODE:
        return a->body.code == b->body.code;
    case EV_TEXT: {
        const struct Packet *pa = a->body.pkt;
        const struct Packet *pb = b->body.pkt;
        if (!pa || !pb || pa->len != pb->len) return 0;
        return pa->len == 0 || memcmp(pa->bytes, pb->bytes, pa->len) == 0;
    }
    default:
        return 0;
    }
}

int main(void) {
    struct Packet *p1 = packet_from("OK");
    struct Packet *p2 = packet_from("OK");
    if (!p1 || !p2) { free(p1); free(p2); return 1; }

    struct Event e1 = {.kind = EV_TEXT, .body.pkt = p1};
    struct Event e2 = {.kind = EV_TEXT, .body.pkt = p2};
    struct Event e3 = {.kind = EV_CODE, .body.code = 200};

    printf("same_text=%d diff_tag=%d\n",
           events_equal(&e1, &e2), events_equal(&e1, &e3));
    free(p1);
    free(p2);
    return 0;
}
// Output: same_text=1 diff_tag=0
```

#### Step 5: Scientific Debugging Habit
Use `pahole` or a quick `printf` of `offsetof` and `sizeof` whenever you design a high-volume struct (like a graph node or cache entry). Catching 8 wasted bytes of padding on a struct allocated 10 million times saves **80 MB of RAM**!

---

### 6. Build-It-Yourself Mini-Project Lab

**Project: Zero-Copy Flexible Packet Builder**
Allocate a single contiguous `struct Packet` carrying a `size_t len` header and a 3-byte non-NUL-terminated payload `"ABC"`, then print it safely with length-bounded `%.*s`.

**Starter Blueprint** (already loaded in the editor):
```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct Packet {
    size_t len;
    char bytes[];
};

int main(void) {
    size_t n = 3;
    if (n > SIZE_MAX - sizeof(struct Packet)) {
        return 1;
    }
    struct Packet *p = malloc(sizeof *p + n);
    if (!p) {
        return 1;
    }
    p->len = n;
    memcpy(p->bytes, "ABC", n);
    printf("%zu %.*s\n", p->len, (int)p->len, p->bytes);
    free(p);
    return 0;
}
// Output: 3 ABC
```

- **Level 1 · Core:** Run the starter (`3 ABC`). Change `n = 2` and verify that only `AB` is copied and displayed (`2 AB`).
- **Level 2 · Edge-Case Armor:** Add a guard checking `p->len <= (size_t)INT_MAX` before casting `(int)p->len` for `%.*s` (so huge packets can never wrap the `int` precision parameter negative!).
- **Level 3 · Senior Engineer Upgrade:** Add a `struct Record { char kind; int id; char flag; };` and a `struct RecordPacked { int id; char kind; char flag; };`, print both their `sizeof` and all field `offsetof` values, and verify the 4-byte memory savings!

**Repair exercise**

Use the complete payload length `(int)p->len` as the `%.*s` display precision so all three payload bytes (`ABC`) print instead of stopping early at `AB`.

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct Packet {
    size_t len;
    char bytes[];
};

int main(void) {
    size_t n = 3;
    if (n > SIZE_MAX - sizeof(struct Packet)) {
        return 1;
    }
    struct Packet *p = malloc(sizeof *p + n);
    if (!p) {
        return 1;
    }
    p->len = n;
    memcpy(p->bytes, "ABC", n);
    printf("%zu %.*s\n", p->len, (int)p->len - 1, p->bytes);
    free(p);
    return 0;
}
```

**Target stdout**

```text
3 ABC
```

**Verify the repair**

```sh
gcc -std=c17 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined lab.c -o lab
./lab
```

**Hint & Reasoning:** In `%.*s`, the integer argument right before the pointer sets the **maximum** number of bytes `printf` displays. Passing `(int)p->len - 1` (`2`) truncates output to `AB`. Changing `(int)p->len - 1,` to `(int)p->len,` displays all 3 bytes (`3 ABC`).
'''

    ch08 = {
        "id": "c-08-structs-alignment",
        "order": 48,
        "language": "c",
        "module": 8,
        "phase": 1,
        "phase_title": "Phase 1 · Pointers, Memory & Data Layout",
        "day": 2,
        "sprint_minutes": 45,
        "title": "Struct alignment, flexible arrays and tagged unions",
        "summary": "Visualize struct padding and alignment offsets, pair unions with explicit enum tags, and allocate variable-sized payloads cleanly with flexible array members.",
        "body_md": ch08_body,
        "builtins": [
            {"name": "obj.field", "signature": "r.id = 7;", "summary": "Selects a named member directly from a struct or union object."},
            {"name": "p->field", "signature": "p->id == (*p).id", "summary": "Selects a member through a pointer to a struct or union."},
            {"name": "offsetof", "signature": "offsetof(struct Record, id)", "summary": "Macro from <stddef.h> returning a member's byte offset from the start of the struct."},
            {"name": "_Alignof", "signature": "_Alignof(int)", "summary": "C17 operator reporting the required alignment boundary of a type in bytes."},
            {"name": "union", "signature": "union { int i; char c; } u;", "summary": "Overlaps member storage at offset 0; pair with an enum tag to track the active variant."},
            {"name": "flexible array", "signature": "struct Packet { size_t len; char bytes[]; };", "summary": "Final unsized struct member enabling single-allocation variable-length payloads."},
            {"name": "%.*s", "signature": 'printf("%.*s", (int)len, buf);', "summary": "Prints at most len nonzero bytes from a buffer that does not need a trailing '\\0'."},
        ],
        "starter": ch08_starter,
        "syntax_drill": {
            "prompt": "Use the complete payload length as the %.*s display precision so all three bytes print.",
            "broken_code": ch08_broken,
            "expected_stdout": "3 ABC\n",
        },
        "quiz": [
            {
                "id": "c-m08-q1",
                "kind": "concept",
                "question": "Why does a C compiler often insert tail padding at the very end of a struct?",
                "options": ["To store a hidden type tag automatically", "To keep the next element properly aligned in an array of those structs", "To NUL-terminate every field", "Because all structs must be powers of two"],
                "answer": 1,
                "explanation": "In an array struct T a[2], a[1] begins immediately at offset sizeof(struct T), which must be a multiple of the struct's strictest member alignment.",
            },
            {
                "id": "c-m08-q2",
                "kind": "concept",
                "question": "Which expression is strictly equivalent to p->id?",
                "options": ["*p.id", "&p.id", "(*p).id", "*(p->id)"],
                "answer": 2,
                "explanation": "The dot operator (.) binds tighter than unary *, so parentheses around (*p) are required.",
            },
            {
                "id": "c-m08-q3",
                "kind": "concept",
                "question": "Which standard tool reports the exact byte displacement of a field from the beginning of its struct?",
                "options": ["offsetof", "_Alignof", "strlen", "ptrdiff_t"],
                "answer": 0,
                "explanation": "offsetof(Type, member) from <stddef.h> computes the compile-time byte offset of an ordinary struct field.",
            },
            {
                "id": "c-m08-q4",
                "kind": "concept",
                "question": "What keeps track of which member of a union is currently valid in idiomatic C17?",
                "options": ["A hidden runtime field added by GCC", "sizeof", "An explicit enum tag maintained alongside the union in a struct", "offsetof"],
                "answer": 2,
                "explanation": "C unions have no built-in tag; pairing a union with an explicit enum tag inside a struct makes every access inspectable via switch.",
            },
            {
                "id": "c-m08-q5",
                "kind": "concept",
                "question": "In printf(\"%.*s\", 3, p->bytes), how many nonzero bytes may be printed from p->bytes?",
                "options": ["Exactly two", "At most three", "Unlimited until '\\0'", "Always four"],
                "answer": 1,
                "explanation": "The precision 3 caps %.*s to reading at most 3 bytes (stopping sooner only if a '\\0' byte is encountered).",
            },
        ],
    }

    return [ch07, ch08]
