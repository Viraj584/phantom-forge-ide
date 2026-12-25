"""C17 10-Module Complete Curriculum — Mental Models, Memory Diagrams, Official C Stdlib Batches & Checkpoint Quizzes."""

def lessons():
    return [
        {
            "id": "c-01-pointers",
            "order": 11,
            "language": "c",
            "module": 1,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M1 · Stack Memory, Variables as Boxes & Pointers",
            "summary": "Memory addresses, `&` vs `*`, pointer sizes (8B on x86-64), NULL safety, and X-Ray assembly.",
            "body_md": """## 1. Mental Model: Memory Is One Giant Array of Bytes
Unlike Python's sticky notes, in C every variable is a **typed box sitting at a concrete byte address** on the stack:
```
Address        Value        Label
0x7fff0010  ┌──────────┐
            │    50    │ ◄── hp (4 bytes, int)
0x7fff0014  ├──────────┤
            │0x7fff0010│ ◄── p  (8 bytes, int*)  ── points to hp!
            └──────────┘
```
- **`&hp`** ("address-of"): evaluates to `0x7fff0010` (type `int *`).
- **`*p`** ("dereference"): follows the address stored in `p` to read/write the box at `0x7fff0010`.
- **Uninitialized pointers** contain garbage addresses → instant segfault (UB). Always initialize pointers to a valid address or `NULL`.

## 2. Systems Connection
Every OS kernel, SQLite page cache, and hardware driver passes pointers (`const T *` for read-only, `T *` for out-parameters) to avoid copying kilobytes of data.

## 3. Hardcore Sprint Task
Run the starter code, watch `hp` double through `*p`, then toggle **X-Ray** to see `gcc` emit direct memory `mov` instructions!""",
            "builtins": [
                {"name": "printf / snprintf", "signature": "printf(\"%p %d\\n\", (void*)p, *p)", "summary": "Formatted output; always cast pointers to (void*) for %p."},
                {"name": "sizeof(T)", "signature": "sizeof(int*) -> 8", "summary": "Compile-time byte size operator (returns size_t; never evaluates runtime exprs except VLAs)."},
                {"name": "NULL / nullptr", "signature": "if (p != NULL) *p = 1;", "summary": "Null pointer constant representing 'points to nothing'."},
                {"name": "stdint.h types", "signature": "int32_t, uint64_t, uintptr_t", "summary": "Exact-width portable integer types for binary protocols and OS code."}
            ],
            "starter": """#include <stdio.h>
#include <stdint.h>

int main(void) {
    int hp = 50;
    int *p = &hp;
    *p = *p * 2;
    printf("hp=%d | *p=%d | sizeof(int)=%zu sizeof(int*)=%zu\\n",
           hp, *p, sizeof(int), sizeof(p));
    return 0;
}
""",
            "quiz": [
                {
                    "id": "c-m01-q1", "kind": "predict",
                    "question": "What does this C snippet print?",
                    "code": "int x = 10;\nint *p = &x;\n*p += 5;\nprintf(\"%d\", x);",
                    "options": ["10", "15", "The memory address of x", "Compile error"],
                    "answer": 1,
                    "explanation": "`*p += 5` dereferences `p` and mutates `x` in place, so `x` becomes `15`."
                },
                {
                    "id": "c-m01-q2", "kind": "concept",
                    "question": "On 64-bit Linux (x86-64), what is `sizeof(char *)` vs `sizeof(double *)`?",
                    "options": ["1 vs 8", "4 vs 8", "8 vs 8 (all object pointers hold a 64-bit address)", "Depends on the string length"],
                    "answer": 2,
                    "explanation": "Every data pointer stores a 64-bit virtual address on x86-64, regardless of the pointed-to type's size."
                },
                {
                    "id": "c-m01-q3", "kind": "bug",
                    "question": "What is wrong with `int *p; *p = 42;`?",
                    "options": ["Nothing, C auto-allocates an int", "Undefined Behavior: `p` is uninitialized (wild pointer) and writes to a random address", "`*p` should be `&p`", "Missing `const`"],
                    "answer": 1,
                    "explanation": "Dereferencing an uninitialized pointer causes Undefined Behavior (usually SIGSEGV)."
                }
            ]
        },
        {
            "id": "c-02-arrays-strings",
            "order": 12,
            "language": "c",
            "module": 2,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M2 · Arrays, Pointer Arithmetic & NUL-Terminated Strings",
            "summary": "Array-to-pointer decay, `p + 1` scaling by `sizeof(*p)`, NUL terminators, and safe `string.h`.",
            "body_md": """## 1. Mental Model: `a[i]` Is Literally `*(a + i)`
```
int a[4] = {10, 20, 30, 40};
Address:   0x100   0x104   0x108   0x10C
           [ 10 ]  [ 20 ]  [ 30 ]  [ 40 ]
             ▲       ▲
             a      a + 1   (advances by sizeof(int) = 4 bytes, NOT 1 byte!)
```
- **Array Decay Trap:** Passing `int arr[]` to a function passes only a pointer (`int *`) — `sizeof(arr)` inside the function becomes `8` (pointer size), NOT the array byte length! Always pass `(const T *arr, size_t len)`.
- **Strings are `char` arrays ending in `'\\0'` (byte 0).** `"HI"` needs **3 bytes**: `'H'`, `'I'`, `'\\0'`. Forgetting the `+ 1` byte for `'\\0'` causes buffer overflows!

## 2. Systems Connection
Heartbleed and countless CVEs stem from missing bounds checks or NUL terminators. Always prefer `snprintf`, `memcpy` with explicit length, and `strnlen` over unsafe `strcpy`/`gets`.""",
            "builtins": [
                {"name": "strlen / strnlen", "signature": "size_t n = strlen(s);", "summary": "Scans O(n) until '\\0' (excluding the NUL byte)."},
                {"name": "memcpy / memmove", "signature": "memcpy(dst, src, n);", "summary": "Fast raw byte copy (use memmove if ranges overlap!)."},
                {"name": "memset / memcmp", "signature": "memset(buf, 0, sizeof(buf));", "summary": "Zero-fills buffers or compares raw byte regions."},
                {"name": "snprintf", "signature": "snprintf(buf, sizeof(buf), \"%s\", s);", "summary": "Bounds-checked string formatting that always NUL-terminates."}
            ],
            "starter": """#include <stdio.h>
#include <string.h>

static int sum_slice(const int *arr, size_t n) {
    int total = 0;
    for (const int *p = arr; p < arr + n; ++p) total += *p;
    return total;
}

int main(void) {
    int nums[] = {10, 20, 30, 40};
    size_t n = sizeof(nums) / sizeof(nums[0]);
    char msg[16];
    snprintf(msg, sizeof(msg), "sum=%d", sum_slice(nums, n));
    printf("%s (strlen=%zu, sizeof=%zu)\\n", msg, strlen(msg), sizeof(msg));
    return 0;
}
""",
            "quiz": [
                {
                    "id": "c-m02-q1", "kind": "predict",
                    "question": "If `int *p` holds address `0x1000` and `sizeof(int) == 4`, what address is `p + 3`?",
                    "options": ["0x1003", "0x100C (0x1000 + 12)", "0x1018", "Compile error"],
                    "answer": 1,
                    "explanation": "Pointer arithmetic automatically scales by `sizeof(*p)`: `3 * 4 = 12 = 0xC`."
                },
                {
                    "id": "c-m02-q2", "kind": "bug",
                    "question": "Why does `void f(int a[10]) { printf(\"%zu\", sizeof(a)); }` print `8` instead of `40` on x86-64?",
                    "options": ["GCC bug", "Array parameters decay to `int *`, so `sizeof(a)` is `sizeof(int *)` (8 bytes)", "`int` is 1 byte inside functions", "Missing `static`"],
                    "answer": 1,
                    "explanation": "In C function parameters, `int a[10]` is rewritten by the compiler as `int *a`. Always pass length separately."
                },
                {
                    "id": "c-m02-q3", "kind": "concept",
                    "question": "When MUST you use `memmove` instead of `memcpy`?",
                    "options": ["When copying strings", "When source and destination memory regions may overlap", "When copying more than 64 bytes", "On big-endian CPUs only"],
                    "answer": 1,
                    "explanation": "`memcpy` assumes non-overlapping regions (UB if they overlap); `memmove` safely handles overlapping shifts."
                }
            ]
        },
        {
            "id": "c-03-structs-alignment",
            "order": 13,
            "language": "c",
            "module": 3,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M3 · Struct Layout, Alignment, Padding & Unions",
            "summary": "CPU word alignment, field reordering to shrink RAM, `offsetof`, tagged unions & `->` syntax.",
            "body_md": """## 1. Mental Model: Struct Padding Explained Visually
CPUs read 4-byte `int`s fastest at addresses divisible by 4. So the compiler inserts **invisible padding bytes**:
```
struct Bad { char a; int b; char c; };       // 12 bytes!
| a(1) | pad(3) | b(4)      | c(1) | pad(3) |

struct Good { int b; char a; char c; };      // 8 bytes (33% smaller!)
| b(4)      | a(1) | c(1) | pad(2) |
```
- **Rule of Thumb:** Sort struct fields from **largest alignment to smallest** (`double/pointers -> int -> short -> char`).
- **`p->field`** is syntactic sugar for `(*p).field`.
- **Tagged Union:** A `struct { enum Tag tag; union { ... }; }` gives you Rust-like sum types in pure C with zero extra allocation!

## 2. Systems Connection
In high-frequency trading, game engines (ECS), and Linux kernel `sk_buff`, shaving 8 bytes of padding off a hot struct doubles L1 cache capacity!""",
            "builtins": [
                {"name": "offsetof(type, field)", "signature": "offsetof(struct Packet, id)", "summary": "Returns exact byte offset of a field inside a struct (<stddef.h>)."},
                {"name": "_Alignof / alignof", "signature": "_Alignof(double) -> 8", "summary": "Queries required alignment boundary of a type."},
                {"name": "union", "signature": "union Val { int i; float f; };", "summary": "Overlays multiple fields at offset 0 (size = max member size)."}
            ],
            "starter": """#include <stdio.h>
#include <stddef.h>

struct Bad    { char tag; int id; char flags; };
struct Packed { int id; char tag; char flags; };

int main(void) {
    printf("Bad=%zu (id@%zu) | Packed=%zu (id@%zu, tag@%zu)\\n",
           sizeof(struct Bad), offsetof(struct Bad, id),
           sizeof(struct Packed), offsetof(struct Packed, id), offsetof(struct Packed, tag));
    return 0;
}
""",
            "quiz": [
                {
                    "id": "c-m03-q1", "kind": "predict",
                    "question": "On x86-64, why is `sizeof(struct { char a; int b; char c; })` equal to `12` instead of `6`?",
                    "options": ["`char` is 4 bytes in structs", "3 bytes padding before `b` (4-byte align) + 3 bytes tail padding so arrays of the struct stay 4-byte aligned", "The compiler adds a 6-byte header", "Memory leak"],
                    "answer": 1,
                    "explanation": "Both internal field alignment AND tail padding (so `arr[1].b` is also 4-byte aligned) bring the total size to 12 bytes."
                },
                {
                    "id": "c-m03-q2", "kind": "concept",
                    "question": "How can you reduce struct memory footprint without `__attribute__((packed))`?",
                    "options": ["Use global variables", "Order struct fields from largest alignment to smallest alignment", "Wrap fields in `const`", "Use `malloc` for every field"],
                    "answer": 1,
                    "explanation": "Grouping smaller fields together after larger fields eliminates internal padding gaps with zero unaligned-access penalty."
                },
                {
                    "id": "c-m03-q3", "kind": "concept",
                    "question": "What is the size of a `union { char c; int i; double d; }`?",
                    "options": ["13 bytes (sum of all)", "8 bytes (size of largest member, aligned)", "24 bytes", "4 bytes"],
                    "answer": 1,
                    "explanation": "All union members share the same starting address; its size is the largest member (rounded up to max alignment)."
                }
            ]
        },
        {
            "id": "c-04-dynamic-mem",
            "order": 14,
            "language": "c",
            "module": 4,
            "day": 1,
            "sprint_minutes": 35,
            "title": "M4 · Heap Allocation, Ownership & Memory Safety (`malloc`/`free`)",
            "summary": "Stack vs Heap lifetimes, `malloc`/`calloc`/`realloc`/`free`, dangling pointers, and AddressSanitizer.",
            "body_md": """## 1. Mental Model: Stack vs Heap Lifetimes
```
STACK (auto-freed on function return!)     HEAP (lives until YOU call free()!)
┌─────────────────────────┐                ┌──────────────────────────────┐
│ main(): int *buf ───────┼───────────────►│ [0][1][2][3][4] (malloc 20B) │
└─────────────────────────┘                └──────────────────────────────┘
```
### The 4 Deadly C Heap Bugs (and How to Eliminate Them)
1. **Unchecked `malloc`:** Always test `if (!p) return ...;`
2. **`realloc` Leak Trap:** NEVER write `p = realloc(p, n);` — if `realloc` fails and returns `NULL`, you just lost the original pointer `p`! Always assign to `void *tmp = realloc(p, n);`.
3. **Use-After-Free / Double-Free:** Set `p = NULL;` right after `free(p);` (`free(NULL)` is a guaranteed safe no-op!).
4. **Returning Pointer to Local Stack Variable:** Stack frame dies on `return`!

## 2. Systems Connection
Understanding C's manual heap ownership makes Rust's borrow checker and C++'s RAII immediately crystal-clear — they automate the exact rules you track manually here.""",
            "builtins": [
                {"name": "malloc(bytes)", "signature": "int *a = malloc(n * sizeof(*a));", "summary": "Allocates uninitialized heap bytes; returns NULL on OOM."},
                {"name": "calloc(count, size)", "signature": "calloc(n, sizeof(int))", "summary": "Allocates zero-initialized memory AND checks count*size multiplication overflow."},
                {"name": "realloc(ptr, bytes)", "signature": "void *tmp = realloc(p, new_sz);", "summary": "Resizes allocation; ALWAYS capture into a temp pointer first!"},
                {"name": "free(ptr)", "signature": "free(p); p = NULL;", "summary": "Returns heap block to allocator; free(NULL) is safely ignored."}
            ],
            "starter": """#include <stdio.h>
#include <stdlib.h>

int main(void) {
    size_t cap = 4;
    int *arr = calloc(cap, sizeof(*arr));
    if (!arr) return 1;
    for (size_t i = 0; i < cap; i++) arr[i] = (int)(i + 1) * 10;

    int *grown = realloc(arr, 8 * sizeof(*arr));
    if (!grown) { free(arr); return 1; }
    arr = grown;
    for (size_t i = 4; i < 8; i++) arr[i] = (int)(i + 1) * 10;

    int sum = 0;
    for (size_t i = 0; i < 8; i++) sum += arr[i];
    printf("heap sum=%d\\n", sum);
    free(arr);
    arr = NULL;
    return 0;
}
""",
            "quiz": [
                {
                    "id": "c-m04-q1", "kind": "bug",
                    "question": "Why is `p = realloc(p, new_size);` a memory-leak bug?",
                    "options": ["realloc always copies backwards", "If realloc fails and returns NULL, you overwrite `p` and lose the handle to the old block", "realloc frees `p` on failure", "It is a syntax error"],
                    "answer": 1,
                    "explanation": "On allocation failure `realloc` returns `NULL` WITHOUT freeing the original block. Store into a temporary variable first."
                },
                {
                    "id": "c-m04-q2", "kind": "concept",
                    "question": "What happens if you call `free(NULL)` in standard C?",
                    "options": ["Segmentation fault", "Guaranteed safe no-op", "Double-free abort", "Undefined behavior"],
                    "answer": 1,
                    "explanation": "The C standard guarantees `free(NULL)` does nothing — making `free(p); p = NULL;` a great defensive habit."
                },
                {
                    "id": "c-m04-q3", "kind": "concept",
                    "question": "How does `calloc(n, sz)` differ from `malloc(n * sz)`?",
                    "options": ["calloc allocates on the stack", "calloc zero-initializes memory and guards against `n * sz` integer overflow", "calloc cannot be freed with `free`", "malloc is always zero-initialized"],
                    "answer": 1,
                    "explanation": "`calloc` zeroes every byte AND prevents silent wraparound in `n * sz`."
                }
            ]
        },
        {
            "id": "c-05-bitwise",
            "order": 15,
            "language": "c",
            "module": 5,
            "day": 2,
            "sprint_minutes": 25,
            "title": "M5 · Bitwise Operators, Flags, Masks & Hardware Registers",
            "summary": "Set/clear/toggle/test bits, bitfields, endianness, and stepping register changes in GDB CPU Stepper.",
            "body_md": """## 1. Mental Model: 4 Essential Bitwise Idioms
Always use **unsigned types** (`uint32_t`, `uint64_t`) for bit manipulation (left-shifting signed negative integers is Undefined Behavior in C!).
```
Set bit k:     flags |=  (1u << k);    // force bit k to 1
Clear bit k:   flags &= ~(1u << k);    // force bit k to 0
Toggle bit k:  flags ^=  (1u << k);    // flip bit k
Test bit k:    (flags &  (1u << k)) != 0
Power-of-2?:   x && ((x & (x - 1)) == 0)
```

## 2. Systems Connection
Linux file permissions (`0755`), `open(path, O_CREAT | O_RDWR)`, TCP header flags, and GPU shader masks all pack booleans into a single integer register. Step this code in **CPU Stepper**!""",
            "builtins": [
                {"name": "& | ^ ~ << >>", "signature": "x &= ~(1u << 2)", "summary": "AND, OR, XOR, NOT, Left Shift, Right Shift."},
                {"name": "__builtin_popcount", "signature": "__builtin_popcount(0xFF) -> 8", "summary": "Compiles directly to a single x86 `popcnt` CPU instruction!"},
                {"name": "x & (x - 1)", "signature": "while (x) { x &= x-1; ++c; }", "summary": "Kernighan's trick: clears the lowest set 1-bit in O(1)."}
            ],
            "starter": """#include <stdio.h>
#include <stdint.h>

enum { READ = 1u << 0, WRITE = 1u << 1, EXEC = 1u << 2 };

int main(void) {
    uint32_t perms = READ | EXEC;
    perms |= WRITE;     // add WRITE
    perms &= ~EXEC;     // strip EXEC
    printf("perms=0x%x | has_write=%d | popcount=%d\\n",
           perms, (perms & WRITE) != 0, __builtin_popcount(perms));
    return 0;
}
""",
            "quiz": [
                {
                    "id": "c-m05-q1", "kind": "predict",
                    "question": "What does `x & (x - 1)` do to any non-zero unsigned integer `x`?",
                    "options": ["Sets all bits to 1", "Clears the lowest (rightmost) set `1` bit", "Multiplies x by 2", "Reverses the bits"],
                    "answer": 1,
                    "explanation": "Subtracting 1 flips the lowest `1` bit and all trailing `0`s; ANDing with `x` zeroes that lowest `1` bit."
                },
                {
                    "id": "c-m05-q2", "kind": "concept",
                    "question": "Which expression cleanly clears bit `k` of `uint32_t flags`?",
                    "options": ["flags |= ~(1u << k)", "flags &= ~(1u << k)", "flags ^= (1u << k)", "flags &= (1u << k)"],
                    "answer": 1,
                    "explanation": "`~(1u << k)` creates a mask with `0` at bit `k` and `1` everywhere else; `&=` clears only bit `k`."
                },
                {
                    "id": "c-m05-q3", "kind": "bug",
                    "question": "Why write `1u << 31` instead of `1 << 31` in C?",
                    "options": ["`1` is signed 32-bit `int`; shifting into the sign bit is Undefined Behavior in C", "`1u` is faster", "`1 << 31` is a syntax error", "No difference"],
                    "answer": 0,
                    "explanation": "Shifting a signed `1` into bit 31 overflows signed `int` (UB). Suffix `u` makes it unsigned."
                }
            ]
        },
        {
            "id": "c-06-fn-pointers",
            "order": 16,
            "language": "c",
            "module": 6,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M6 · Function Pointers, Callbacks & Generic `void *` APIs",
            "summary": "Typed function pointers, dispatch tables, `qsort` comparators, and C-style polymorphism.",
            "body_md": """## 1. Mental Model: Reading Function Pointer Types Inside-Out
```c
int (*op)(int, int);
//   └── op is a pointer to a function taking (int, int) returning int
typedef int (*BinaryOp)(int, int);   // ALWAYS typedef for readability!
```
- **Dispatch Tables (`BinaryOp ops[] = {add, sub, mul};`)** replace huge `switch` ladders with O(1) indexed jumps — how Linux syscalls and VM bytecode loops work!
- **`void *` Generics:** `qsort` and `pthread_create` take `void *` so one compiled function works for ANY type.

## 2. Systems Connection
Every Linux `file_operations` vtable (`read`, `write`, `ioctl`) is literally a struct of C function pointers!""",
            "builtins": [
                {"name": "qsort", "signature": "qsort(arr, n, sizeof(*arr), cmp)", "summary": "Generic in-place sort taking a `int (*cmp)(const void*, const void*)` callback."},
                {"name": "bsearch", "signature": "bsearch(&key, arr, n, sz, cmp)", "summary": "Generic O(log n) binary search over a sorted array."}
            ],
            "starter": """#include <stdio.h>
#include <stdlib.h>

static int cmp_desc(const void *a, const void *b) {
    int x = *(const int *)a, y = *(const int *)b;
    return (y > x) - (y < x); // overflow-safe comparison!
}

typedef int (*Op)(int, int);
static int add(int a, int b) { return a + b; }
static int mul(int a, int b) { return a * b; }

int main(void) {
    int xs[] = {4, 1, 9, 2, 7};
    qsort(xs, 5, sizeof(xs[0]), cmp_desc);
    for (int i = 0; i < 5; i++) printf("%d ", xs[i]);
    Op table[] = { add, mul };
    printf("| table[1](6,7)=%d\\n", table[1](6, 7));
    return 0;
}
""",
            "quiz": [
                {
                    "id": "c-m06-q1", "kind": "bug",
                    "question": "Why is `(a > b) - (a < b)` safer than `return a - b;` inside a `qsort` comparator?",
                    "options": ["`a - b` can overflow `int` (e.g. `INT_MIN - 1`), causing Undefined Behavior and wrong sort order", "`a - b` is slower", "`qsort` rejects negative numbers", "No difference"],
                    "answer": 0,
                    "explanation": "Subtracting extreme `int` values overflows signed 32-bit `int`. Comparing with `(a > b) - (a < b)` never overflows."
                },
                {
                    "id": "c-m06-q2", "kind": "concept",
                    "question": "Can you directly dereference a `void *p` (`*p`) in standard C?",
                    "options": ["Yes, it reads 1 byte", "No — `void` has no size; you must cast it to a concrete pointer type first", "Yes, it reads 8 bytes", "Only in C17"],
                    "answer": 1,
                    "explanation": "The compiler doesn't know how many bytes to load from `void *`, so you must cast (e.g. `*(const int *)p`)."
                },
                {
                    "id": "c-m06-q3", "kind": "concept",
                    "question": "How does the Linux kernel implement polymorphism across ext4, tmpfs, and procfs in pure C?",
                    "options": ["C++ virtual classes", "Structs of function pointers (`struct file_operations`) acting as manual vtables", "Preprocessor macros only", "Global switch statements"],
                    "answer": 1,
                    "explanation": "Structs containing function pointers give clean zero-overhead interface dispatch in C."
                }
            ]
        },
        {
            "id": "c-07-preprocessor-linkage",
            "order": 17,
            "language": "c",
            "module": 7,
            "day": 2,
            "sprint_minutes": 25,
            "title": "M7 · Preprocessor Macros, Include Guards & Translation Units",
            "summary": "Header/source split, `static` vs `extern`, macro side-effect traps, and `do { ... } while (0)`.",
            "body_md": """## 1. Mental Model: The 4-Stage C Build Pipeline
```
foo.c ──► Preprocessor (#include/#define) ──► Compiler (x86-64 .s) ──► Assembler (.o) ──► Linker (ELF binary)
```
### Macro Traps You MUST Know
- `#define SQR(x) x * x` → `SQR(1 + 2)` expands to `1 + 2 * 1 + 2 = 5` (BUG!). Wrap EVERY argument & result: `#define SQR(x) ((x) * (x))` — or better, use `static inline` functions (no double evaluation of `SQR(i++)`!).
- Wrap multi-statement macros in `do { ... } while (0)` so `if (cond) LOG(); else ...` parses cleanly.
- **`static` on a file-scope function/variable** hides it inside that `.c` file (internal linkage) so linkers never collide.

## 2. Systems Connection
Clean headers (`#pragma once` / `#ifndef` guards) and `static` internal helpers keep 100,000-line C codebases compiling in seconds.""",
            "builtins": [
                {"name": "static inline", "signature": "static inline int sqr(int x) { return x*x; }", "summary": "Type-safe, zero double-evaluation replacement for function-like macros."},
                {"name": "_Static_assert", "signature": "_Static_assert(sizeof(void*) == 8, \"64-bit only\");", "summary": "Compile-time assertion that fails the build if violated."},
                {"name": "__FILE__ / __LINE__", "signature": "fprintf(stderr, \"%s:%d\\n\", __FILE__, __LINE__);", "summary": "Built-in preprocessor macros for diagnostic logging."}
            ],
            "starter": """#include <stdio.h>

#define BAD_SQR(x) (x * x)
static inline int safe_sqr(int x) { return x * x; }

_Static_assert(sizeof(int) == 4, "Expected 32-bit int");

int main(void) {
    int i = 3;
    printf("BAD_SQR(1+2)=%d | safe_sqr(1+2)=%d | safe_sqr(++i)=%d (i=%d)\\n",
           BAD_SQR(1 + 2), safe_sqr(1 + 2), safe_sqr(++i), i);
    return 0;
}
""",
            "quiz": [
                {
                    "id": "c-m07-q1", "kind": "predict",
                    "question": "Given `#define SQR(x) ((x)*(x))`, why is `SQR(i++)` dangerous?",
                    "options": ["Syntax error", "`i++` is evaluated TWICE inside `((i++)*(i++))` (Undefined Behavior!)", "It ignores `++`", "It casts to float"],
                    "answer": 1,
                    "explanation": "Macros perform pure text substitution — arguments with side effects execute multiple times. Use `static inline` instead!"
                },
                {
                    "id": "c-m07-q2", "kind": "concept",
                    "question": "What does marking a top-level helper `static int helper(void)` do?",
                    "options": ["Stores its return value forever", "Restricts its visibility (internal linkage) to the current `.c` translation unit", "Forces it onto the heap", "Disables optimization"],
                    "answer": 1,
                    "explanation": "File-scope `static` prevents symbol collisions across `.o` files and lets the compiler inline aggressively."
                },
                {
                    "id": "c-m07-q3", "kind": "concept",
                    "question": "When does `_Static_assert(cond, msg)` run?",
                    "options": ["At program startup", "At compile time (zero runtime cost)", "Only under GDB", "Only when `-O3` is enabled"],
                    "answer": 1,
                    "explanation": "`_Static_assert` verifies invariants like struct sizes during compilation and produces zero machine code."
                }
            ]
        },
        {
            "id": "c-08-file-io-posix",
            "order": 18,
            "language": "c",
            "module": 8,
            "day": 3,
            "sprint_minutes": 30,
            "title": "M8 · Buffered `stdio` vs Raw POSIX File Descriptors & `errno`",
            "summary": "`FILE*` buffering, `fread`/`fwrite`, POSIX `read`/`write`, `errno`/`perror`, and checking return values.",
            "body_md": """## 1. Mental Model: Two Layers of Linux I/O
```
User Code ──► stdio (FILE*, 4KB userspace buffer) ──► POSIX fd (0=stdin, 1=stdout, 2=stderr) ──► Linux Kernel
```
- **Buffered `stdio` (`fopen`, `fgets`, `fread`, `fwrite`, `fclose`)**: minimizes expensive kernel syscalls by batching reads/writes in memory.
- **Raw POSIX (`open`, `read`, `write`, `close`)**: unbuffered direct kernel syscalls returning `ssize_t` (`-1` on error, setting global `errno`).
- **Rule:** ALWAYS check return values of `fopen`, `fgets`, `scanf`, and `write`, and inspect `strerror(errno)` on failure.

## 2. Systems Connection
Every web server, database WAL, and shell pipeline (`pipe` + `dup2` + `fork` + `execve`) operates on integer POSIX file descriptors.""",
            "builtins": [
                {"name": "fgets(buf, sz, fp)", "signature": "while (fgets(line, sizeof(line), stdin))", "summary": "Safe bounded line reader (never use gets!)."},
                {"name": "fread / fwrite", "signature": "fwrite(buf, 1, n, fp)", "summary": "Binary block I/O returning exact item count transferred."},
                {"name": "errno / strerror", "signature": "strerror(errno)", "summary": "Thread-local error code set by failed libc/POSIX calls."}
            ],
            "starter": """#include <stdio.h>
#include <errno.h>
#include <string.h>

int main(void) {
    FILE *fp = fopen("/nonexistent_phantom_file", "r");
    if (!fp) {
        printf("Handled error cleanly: errno=%d (%s)\\n", errno, strerror(errno));
    }
    const char *msg = "Direct buffered write to stdout!\\n";
    fwrite(msg, 1, strlen(msg), stdout);
    return 0;
}
""",
            "quiz": [
                {
                    "id": "c-m08-q1", "kind": "concept",
                    "question": "What are the three standard POSIX file descriptor numbers opened for every Linux process?",
                    "options": ["1, 2, 3", "0 (stdin), 1 (stdout), 2 (stderr)", "-1, 0, 1", "10, 11, 12"],
                    "answer": 1,
                    "explanation": "fd `0` is stdin, `1` is stdout, and `2` is stderr — matching the `rdi` values you pass to x86-64 `sys_write`!"
                },
                {
                    "id": "c-m08-q2", "kind": "concept",
                    "question": "Why is `stdio` (`fwrite`/`fprintf`) faster than calling POSIX `write()` 1 byte at a time?",
                    "options": ["`stdio` bypasses the OS kernel completely", "`stdio` batches bytes in a userspace buffer so it makes far fewer kernel syscalls", "POSIX `write` is deprecated", "`stdio` uses GPU acceleration"],
                    "answer": 1,
                    "explanation": "Each syscall crosses the user/kernel boundary; buffering amortizes thousands of small writes into a single syscall."
                },
                {
                    "id": "c-m08-q3", "kind": "bug",
                    "question": "Why was `gets()` completely removed from C11?",
                    "options": ["It was too slow", "It takes no buffer size parameter, making stack buffer overflow unavoidable", "It only worked on Windows", "It leaked file descriptors"],
                    "answer": 1,
                    "explanation": "`gets()` reads unbounded input into a fixed buffer. Always use `fgets(buf, sizeof(buf), stdin)`."
                }
            ]
        },
        {
            "id": "c-09-atomics-concurrency",
            "order": 19,
            "language": "c",
            "module": 9,
            "day": 3,
            "sprint_minutes": 30,
            "title": "M9 · Concurrency, Data Races, Mutexes & C11 `<stdatomic.h>`",
            "summary": "Why `counter++` is NOT atomic, data races = UB, C11 atomics, and memory ordering basics.",
            "body_md": """## 1. Mental Model: Why `counter++` Loses Updates Across Threads
```
Thread A: LOAD counter (0) ──► ADD 1 ──────────────► STORE 1
Thread B:        LOAD counter (0) ──► ADD 1 ──► STORE 1   (LOST +1!)
```
In C11+, a **data race** (two threads touching the same non-atomic memory where at least one writes) is **Undefined Behavior**.
- **Mutex (`pthread_mutex_t`)**: protects multi-variable invariants (e.g., queue push/pop).
- **Atomic (`_Atomic uint64_t`)**: compiles to lock-free CPU `lock xadd` instructions for single counters/flags.
- **Note:** `volatile` is for memory-mapped hardware I/O — it is **NOT** thread synchronization!

## 2. Systems Connection
Lock-free ring buffers, refcounts (`Arc` in Rust / `shared_ptr` in C++), and kernel spinlocks are all built on these exact C11 atomic primitives.""",
            "builtins": [
                {"name": "_Atomic / atomic_fetch_add", "signature": "atomic_fetch_add(&hits, 1);", "summary": "Hardware-atomic read-modify-write without mutex overhead."},
                {"name": "atomic_compare_exchange_weak", "signature": "CAS loop", "summary": "Foundation of lock-free stacks, queues, and spinlocks."},
                {"name": "memory_order_acq_rel", "signature": "acquire / release / seq_cst", "summary": "Controls CPU & compiler instruction reordering across cores."}
            ],
            "starter": """#include <stdio.h>
#include <stdatomic.h>

int main(void) {
    _Atomic int counter = 0;
    atomic_fetch_add(&counter, 10);
    int expected = 10;
    int swapped = atomic_compare_exchange_strong(&counter, &expected, 42);
    printf("CAS swapped=%d | counter=%d\\n", swapped, atomic_load(&counter));
    return 0;
}
""",
            "quiz": [
                {
                    "id": "c-m09-q1", "kind": "concept",
                    "question": "Does declaring `volatile int count;` make `count++` thread-safe in C?",
                    "options": ["Yes, volatile adds a CPU lock", "No — `volatile` only prevents compiler caching (for hardware registers); it does NOT prevent data races or CPU reordering", "Yes on x86-64 only", "Only with `-O2`"],
                    "answer": 1,
                    "explanation": "Never use `volatile` for multithreading. Always use `_Atomic` (`<stdatomic.h>`) or a mutex."
                },
                {
                    "id": "c-m09-q2", "kind": "concept",
                    "question": "Why does `counter++` lose increments when two threads run it without synchronization?",
                    "options": ["The compiler deletes it", "It is a 3-step Load → Add → Store sequence that can interleave between threads", "Ints wrap at 128", "Threads share the same stack"],
                    "answer": 1,
                    "explanation": "Both threads can load the same stale value before either writes back, silently dropping updates."
                },
                {
                    "id": "c-m09-q3", "kind": "predict",
                    "question": "In `atomic_compare_exchange_strong(&x, &exp, 99)`, when is `x` updated to `99`?",
                    "options": ["Always", "Only if `x == exp` atomically; otherwise `exp` is updated to `x`'s actual value", "Only if `x != exp`", "Never on single-core CPUs"],
                    "answer": 1,
                    "explanation": "Compare-and-Swap (CAS) atomically writes the new value iff the current value matches `expected`."
                }
            ]
        },
        {
            "id": "c-10-arena-capstone",
            "order": 20,
            "language": "c",
            "module": 10,
            "day": 3,
            "sprint_minutes": 40,
            "title": "M10 · Capstone: Zero-Fragmentation Arena Allocator in Pure C",
            "summary": "Combine pointers, alignment math, structs, and heap blocks into a production bump-pointer Arena Allocator.",
            "body_md": """## 1. Mental Model: Why Compilers & Game Engines Avoid `malloc` Per Node
Calling `malloc`/`free` 100,000 times for AST nodes is slow and leak-prone. An **Arena (Bump) Allocator** grabs ONE big buffer and bumps an offset forward in **3 CPU instructions** — then frees ALL 100,000 objects at once with `arena.used = 0`!
```
Arena buffer (4096 bytes):
[ Node 1 (16B) | Node 2 (16B) | String (24B) | ◄── used ──► free space ... ]
                                               reset = just set used = 0!
```
Aligned bump formula (power-of-2 align `A`):
`size_t aligned = (used + (A - 1)) & ~(A - 1);`

## 2. Hardcore Capstone Task
Run this aligned Arena Allocator, inspect its assembly in **X-Ray**, then crush **BOSS EXAM · C Matrix Transpose**!""",
            "builtins": [
                {"name": "Alignment round-up", "signature": "(off + (A-1)) & ~(A-1)", "summary": "Rounds any byte offset up to a power-of-2 alignment boundary in 2 ALU ops."},
                {"name": "max_align_t", "signature": "_Alignof(max_align_t)", "summary": "Strictest scalar alignment on the target platform (16B on x86-64)."}
            ],
            "starter": """#include <stdio.h>
#include <stdint.h>
#include <stddef.h>

typedef struct {
    uint8_t *buf;
    size_t cap, used;
} Arena;

static void *arena_alloc(Arena *a, size_t size, size_t align) {
    size_t off = (a->used + (align - 1)) & ~(align - 1);
    if (off + size > a->cap) return NULL;
    a->used = off + size;
    return a->buf + off;
}

int main(void) {
    static uint8_t backing[1024];
    Arena a = { backing, sizeof(backing), 0 };
    int *nums = arena_alloc(&a, 4 * sizeof(int), _Alignof(int));
    for (int i = 0; i < 4; i++) nums[i] = (i + 1) * 100;
    printf("nums[3]=%d | arena used=%zu/%zu\\n", nums[3], a.used, a.cap);
    a.used = 0; // O(1) instant free of everything!
    return 0;
}
""",
            "quiz": [
                {
                    "id": "c-m10-q1", "kind": "concept",
                    "question": "What is the time complexity of freeing 10,000 objects allocated from a single Arena?",
                    "options": ["O(n log n)", "O(n)", "O(1) — just reset `arena.used = 0` (or free the backing slab once)", "O(n^2)"],
                    "answer": 2,
                    "explanation": "Arenas tie lifetimes together, turning thousands of individual `free()` calls into a single O(1) pointer reset."
                },
                {
                    "id": "c-m10-q2", "kind": "predict",
                    "question": "What does `(5 + (8 - 1)) & ~(8 - 1)` evaluate to?",
                    "options": ["5", "7", "8", "16"],
                    "answer": 2,
                    "explanation": "`(5 + 7) & ~7` = `12 & ~7` = `8` — the next multiple of 8!"
                },
                {
                    "id": "c-m10-q3", "kind": "bug",
                    "question": "What happens if `arena_alloc` omits the `if (off + size > a->cap)` check?",
                    "options": ["The arena auto-grows", "Buffer overflow past the end of `backing` (Undefined Behavior)", "Compiler error", "Returns NULL"],
                    "answer": 1,
                    "explanation": "Without bounds checking, bumping past `cap` corrupts adjacent memory."
                }
            ]
        },
    ]
