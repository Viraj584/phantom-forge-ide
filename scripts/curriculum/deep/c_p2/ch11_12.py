"""Deep C17 Curriculum: Chapter 11 (Bitwise & Endianness) and Chapter 12 (Function Pointers & Vtables)."""

CH11_STARTER = r"""#include <stdio.h>
#include <stdint.h>
#include <arpa/inet.h>

enum { MODE = 0x70u };

int main(void) {
    volatile uint16_t simulated = 0xab05;
    unsigned old = simulated;
    unsigned mode = 3;
    unsigned next = (old & ~MODE) | ((mode << 4) & MODE);
    simulated = (uint16_t)next;
    uint16_t net = htons(simulated);
    const unsigned char *p = (const unsigned char *)&net;
    printf("%02x %02x\n", (unsigned)p[0], (unsigned)p[1]);
    return 0;
}
"""

CH11_BROKEN = CH11_STARTER.replace("mode << 4", "mode << 1")

CH11_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Imagine walking into the basement of a house and opening a **32-switch electrical breaker panel**. Each tiny switch has only two states: **OFF (`0`)** or **ON (`1`)**. You do not buy 32 separate houses just to control 32 lights — you pack all 32 independent switches onto one neat panel, label them `0` through `31` from right to left, and flip individual switches without touching the others.

In C, a single `uint32_t` (32 bits = 4 bytes) is that exact breaker panel! Instead of wasting 32 separate `int` variables (128 bytes of RAM) to remember whether a file is readable, writable, executable, or append-only, the Linux kernel packs every permission and option into **one integer** using **bit flags** (for example, `O_WRONLY | O_CREAT | O_TRUNC`).

Now add a second everyday picture: **shipping a multi-digit number across the world**. Suppose you write the year `2026` as two 2-digit labels: `20` (most significant — the century) and `26` (least significant — the year inside the century).
- **Big-endian ("big end first")** puts `20` in box 0 and `26` in box 1 — just like humans read left-to-right. Internet protocols (TCP, UDP, IPv4, DNS) all agree on **big-endian**, which systems engineers call **network byte order**.
- **Little-endian ("little end first")** puts `26` in box 0 and `20` in box 1. Almost every modern laptop, server, and phone CPU (x86-64 and standard Linux ARM64) stores multi-byte integers in **little-endian** order!

Why do OS, networking, and embedded engineers master both bitmasks and byte order?
1. **Hardware device registers** pack unrelated settings (clock speed, interrupt enable, operating mode) into single 16-bit or 32-bit memory-mapped words. Changing one field without corrupting its neighbors requires **masked read-modify-write** operations.
2. **Network packets and binary file formats** cross machines with different CPUs. If you dump raw host memory straight onto a network socket without converting byte order, a big-endian router reads `0x1234` (4,660) as `0x3412` (13,330)!
3. **Cache efficiency**: fitting flags, tags, and small fields into one 64-byte CPU cache line dramatically reduces RAM traffic in databases, compilers, and kernels.

Let's unpack every term right now so nothing stays mysterious:
- **Bit index (`k`)**: numbered from `0` at the rightmost (**LSB**, least significant bit, value `2^0 = 1`) up to `N - 1` at the leftmost (**MSB**, most significant bit).
- **Bitmask (`m`)**: an unsigned integer with `1`s only at the bit positions you want to select, and `0`s everywhere else.
- **Bitwise OR (`|`)**: **sets** selected bits to `1` (`0 | 1 == 1`, `1 | 1 == 1`, while `b | 0 == b`).
- **Bitwise AND with complement (`& ~m`)**: **clears** selected bits to `0` (`~m` flips `1`s to `0`s and `0`s to `1`s, so every unselected bit is ANDed with `1` and survives unchanged).
- **Bitwise XOR (`^`)**: **toggles** (flips) selected bits (`b ^ 1` flips `b`; `b ^ 0` leaves `b` untouched). Applying the same XOR twice restores the original value.
- **Shift (`<<`, `>>`)**: slides every bit left (multiplying unsigned values by `2^k`) or right (dividing unsigned values by `2^k`). Always shift **unsigned** values and verify `k < bit_width`!
- **`volatile`**: a C type qualifier telling the compiler *"this memory location may be read or modified by hardware outside normal C control flow — never optimize away or cache reads/writes to it."* Note carefully: `volatile` is for hardware registers and signal flags, **not** for multithreaded synchronization!

---

### 2. Under the Hood: Kernel, Bits, Cache & Memory Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Changing just the 3 middle switches on a 16-switch breaker panel means snapping one quick photo of the panel, turning ONLY those 3 switches OFF with a stencil, flipping the new pattern into that exact gap, and clicking the panel back—without bumping any neighbor switches! Then, before mailing that 2-byte number over the Internet, you swap its two bytes so big-endian routers read the century before the year.
>
> - **Snapping one photo of the live hardware switchboard** → **`volatile uint16_t` register snapshot**: Reading `unsigned old = reg;` once avoids redundant bus transactions while telling the compiler not to optimize away hardware I/O.
> - **Clearing only the 3-bit slot and dropping the shifted value in** → **`masked read-modify-write` (`(old & ~MODE) | ((mode << 4) & MODE)`)**: Clears bits `6..4` (`0x0070`), shifts `3` (`0b011`) into position, and clamps stray bits so `A`, `B`, `IRQ`, and `DIV` stay untouched.
> - **Flipping `[0x35, 0xAB]` into wire order `[0xAB, 0x35]`** → **`htons()` network byte order**: Converts little-endian host RAM into big-endian network bytes, inspectable portably through `const unsigned char *`.

Let's look at the actual binary columns inside an 8-bit register as we set bit `2`, clear bit `0`, and toggle bit `3`, starting from `x = 9u` (`0b00001001`):

```text
Bit position:   7   6   5   4   3   2   1   0    Hex     Decimal
----------------------------------------------------------------
Initial x:      0   0   0   0   1   0   0   1    0x09    9

Mask (1u << 2): 0   0   0   0   0   1   0   0    0x04    4
x |= (1u << 2): 0   0   0   0   1   1   0   1    0x0D    13   <-- bit 2 ON

Mask (~1u):     1   1   1   1   1   1   1   0    0xFE    (low byte)
x &= ~1u:       0   0   0   0   1   1   0   0    0x0C    12   <-- bit 0 OFF

Mask (1u << 3): 0   0   0   0   1   0   0   0    0x08    8
x ^= (1u << 3): 0   0   0   0   0   1   0   0    0x04    4    <-- bit 3 flipped
```

Now look at how a **multi-bit field** inside a 16-bit device control register works, AND how its two bytes sit in RAM on a little-endian CPU versus on the big-endian network wire:

```text
16-bit Control Register (old = 0xAB05):
  Bits:   15..12   11..8    7   6 5 4   3..0
          [1010]  [1011]   [0]  [0 0 0] [0101]
            A       B      IRQ   MODE     DIV
                                (mask 0x0070 = 0b0000_0000_0111_0000)

Updating ONLY MODE to 3 (0b011) without disturbing A, B, IRQ, or DIV:
  1. old & ~0x0070  -->  0xAB05 & 0xFF8F  -->  0xAB05  (MODE bits cleared to 000)
  2. (3u << 4)      -->  0x0030                         (align 0b011 into bits 6..4)
  3. 0x0030 & 0x70  -->  0x0030                         (clamp so excess bits cannot bleed!)
  4. OR together    -->  0xAB05 | 0x0030  -->  0xAB35

Same value 0xAB35 in RAM (Little-Endian x86-64) vs after htons() (Network Big-Endian):
  Host RAM (simulated):     addr+0: [ 0x35 ]   addr+1: [ 0xAB ]   <-- LSB first!
  After htons(0xAB35):      addr+0: [ 0xAB ]   addr+1: [ 0x35 ]   <-- MSB first (wire order!)
```

#### Line-by-Line Hand-Trace Table

| Step | Line | Bits / Memory / Kernel State | Why |
| --- | --- | --- | --- |
| 1 | `volatile uint16_t reg = 0xAB05;` | `reg = 0xAB05` (`10101011 00000101`) | Hardware register holds existing settings (`DIV=5`, `MODE=0`, upper tag `0xAB`). |
| 2 | `unsigned old = reg;` | One volatile read loads `0x0000AB05u` into CPU register | Snapshot once so we do not trigger multiple hardware register reads mid-calculation. |
| 3 | `unsigned cleared = old & ~0x70u;` | `0xAB05u & 0xFFFFFF8Fu` → `0xAB05u` | Erases ONLY bits `6..4`; all 13 other bits remain intact even if `MODE` was previously nonzero. |
| 4 | `unsigned shifted = (3u << 4) & 0x70u;` | `(0x30u) & 0x70u` → `0x0030u` | Moves `3` (`0b011`) into bits `6..4` and masks out any stray high bits. |
| 5 | `reg = (uint16_t)(cleared \| shifted);` | One volatile write stores `0xAB35` (`10101011 00110101`) | Commits the updated control word cleanly in one 16-bit bus transaction. |
| 6 | `uint16_t net = htons(reg);` | On x86-64: byte 0 = `0xAB`, byte 1 = `0x35` | Converts host byte order to network big-endian (a no-op on big-endian CPUs, a byte swap on little-endian CPUs). |
| 7 | `const unsigned char *p = (const unsigned char *)&net;` | `p[0] == 0xAB`, `p[1] == 0x35` | C explicitly allows inspecting any object's raw bytes via `unsigned char *` without violating strict aliasing. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough A — Foundation: Permission Flags Breaker Panel

Watch how a 32-bit flag word manages four independent permissions, including testing **any** bit (`(flags & mask) != 0`) versus testing **all** bits in a combined mask (`(flags & mask) == mask`).

```c
#include <stdio.h>
#include <stdint.h>

enum {
    PERM_READ  = 1u << 0, /* 0001 */
    PERM_WRITE = 1u << 1, /* 0010 */
    PERM_EXEC  = 1u << 2, /* 0100 */
    PERM_ADMIN = 1u << 3  /* 1000 */
};

static void print_bits4(const char *label, uint32_t v) {
    printf("%-14s 0b%u%u%u%u (0x%02x)\n",
           label,
           (v >> 3) & 1u, (v >> 2) & 1u, (v >> 1) & 1u, v & 1u,
           (unsigned)v);
}

int main(void) {
    uint32_t perms = PERM_READ;
    print_bits4("initial:", perms);

    perms |= (PERM_WRITE | PERM_EXEC);       /* Set two bits at once */
    print_bits4("set W|X:", perms);

    perms &= ~PERM_WRITE;                    /* Clear WRITE only */
    print_bits4("clear W:", perms);

    perms ^= PERM_ADMIN;                     /* Toggle ADMIN on */
    print_bits4("toggle A:", perms);

    uint32_t rw = PERM_READ | PERM_WRITE;
    printf("has ANY of R|W? %d\n", (perms & rw) != 0u);
    printf("has ALL of R|W? %d\n", (perms & rw) == rw);
    return 0;
}
```

#### Walkthrough B — Subtle Twist: Endianness, Byte Inspection & Integer Promotion

Two subtleties trip up intermediate C programmers:
1. When you apply `~` to a narrow `uint8_t`, C's **integer promotion** silently widens it to signed `int` FIRST! Flipping `uint8_t b = 0x0F` yields `0xFFFFFFF0` (negative `-16` in 32-bit `int`), NOT `0xF0`. Always mask or cast back to `uint8_t` before comparing!
2. Never hardcode a byte swap like `__builtin_bswap16()` for network protocols — on a big-endian machine that would *corrupt* the value. Use `htons`/`htonl` or explicit shift-and-mask serialization, which is 100% host-endian-independent!

```c
#include <stdio.h>
#include <stdint.h>
#include <arpa/inet.h>

static void encode_be32(unsigned char dst[4], uint32_t v) {
    dst[0] = (unsigned char)((v >> 24) & 0xFFu);
    dst[1] = (unsigned char)((v >> 16) & 0xFFu);
    dst[2] = (unsigned char)((v >> 8)  & 0xFFu);
    dst[3] = (unsigned char)(v & 0xFFu);
}

static uint32_t decode_be32(const unsigned char src[4]) {
    return ((uint32_t)src[0] << 24)
         | ((uint32_t)src[1] << 16)
         | ((uint32_t)src[2] << 8)
         |  (uint32_t)src[3];
}

int main(void) {
    /* 1. Narrow complement promotion check */
    uint8_t mask = 0x0Fu;
    uint8_t inverted = (uint8_t)~mask;
    printf("inverted byte: 0x%02x (eq 0xF0: %d)\n",
           (unsigned)inverted, inverted == 0xF0u);

    /* 2. Portable big-endian encoding matches htonl() on EVERY CPU */
    uint32_t host_val = 0x12345678u;
    uint32_t net_val = htonl(host_val);
    const unsigned char *net_bytes = (const unsigned char *)&net_val;

    unsigned char manual[4];
    encode_be32(manual, host_val);

    printf("htonl  bytes: %02x %02x %02x %02x\n",
           net_bytes[0], net_bytes[1], net_bytes[2], net_bytes[3]);
    printf("manual bytes: %02x %02x %02x %02x -> decoded 0x%08x\n",
           manual[0], manual[1], manual[2], manual[3],
           (unsigned)decode_be32(manual));
    return 0;
}
```

#### Walkthrough C — Production: Validated Hardware Control Register Driver

In real firmware and kernel drivers, you never scatter magic hex constants like `0x70` across 50 files. You define each field's **shift** and **width/mask** once, validate caller inputs BEFORE writing, and isolate the `volatile` bus access inside dedicated accessor functions.

```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#define REG_DIV_SHIFT   0u
#define REG_DIV_MASK    (0xFu << REG_DIV_SHIFT)   /* bits 3..0 (0..15) */
#define REG_MODE_SHIFT  4u
#define REG_MODE_MASK   (0x7u << REG_MODE_SHIFT)  /* bits 6..4 (0..7)  */
#define REG_IRQ_BIT     (1u << 7)                 /* bit 7             */

static unsigned reg_get_field(uint16_t raw, unsigned mask, unsigned shift) {
    return ((unsigned)raw & mask) >> shift;
}

static bool reg_set_mode(volatile uint16_t *reg, unsigned new_mode) {
    if (!reg || new_mode > 7u) return false; /* Reject out-of-range field */
    unsigned old = *reg;
    unsigned updated = (old & ~REG_MODE_MASK) | ((new_mode << REG_MODE_SHIFT) & REG_MODE_MASK);
    *reg = (uint16_t)updated;
    return true;
}

int main(void) {
    volatile uint16_t hw_ctrl = 0xAB85u; /* IRQ=1, MODE=0, DIV=5 */

    if (!reg_set_mode(&hw_ctrl, 6u)) return 1;
    if (reg_set_mode(&hw_ctrl, 9u)) return 1; /* Must be rejected cleanly */

    uint16_t snap = hw_ctrl;
    printf("reg=0x%04x irq=%u mode=%u div=%u\n",
           (unsigned)snap,
           (snap & REG_IRQ_BIT) != 0u,
           reg_get_field(snap, REG_MODE_MASK, REG_MODE_SHIFT),
           reg_get_field(snap, REG_DIV_MASK, REG_DIV_SHIFT));
    return 0;
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Approach | Portable Across CPUs? | Safe for Wire / HW Registers? | When to Choose It |
| --- | --- | --- | --- |
| **Unsigned bitmasks + shifts** | Yes (100% ISO C17) | Yes | Always the gold standard for flags, registers, and binary headers. |
| **C `struct` bitfields (`unsigned m:3;`)** | **No** (bit order & padding are implementation-defined) | **No** | Only for internal in-memory struct compaction that never leaves the process. |
| **`htons` / `htonl` / `ntohs` / `ntohl`** | Yes (POSIX standard) | Yes | Converting 16/32-bit integers between host order and network big-endian. |
| **Shift-and-mask byte array (`encode_be32`)** | Yes (even without POSIX) | Yes (also alignment-safe!) | Parsing/packing arbitrary unaligned byte buffers on any platform. |
| **Unconditional byte swap (`__builtin_bswap`)** | **No** (breaks on big-endian hosts) | Only after checking host endianness | Low-level optimization behind an explicit endianness abstraction. |

> **Famous Trap + Official Fix**
>
> **Trap 1 — Shifting Too Far or Shifting Signed `1`:** On a 32-bit machine, writing `1 << 31` shifts a *signed* `int` into the sign bit (Undefined Behavior in C17!), and writing `1u << 32` shifts by the full width of the type (also Undefined Behavior — on x86-64, the CPU masks the shift count modulo 32, turning `1u << 32` into `1` instead of `0`!).
> **Trap 2 — Struct Bitfields for Network/Hardware Layouts:**
> ```text
> /* BROKEN FOR PORTABLE PROTOCOLS / HARDWARE REGISTERS */
> struct ctrl_reg {
>     unsigned div  : 4;  /* Compiler decides whether div starts at bit 0 or bit 15! */
>     unsigned mode : 3;
>     unsigned irq  : 1;
> };
> ```
> **Official Fix:** Always start masks with an unsigned literal wide enough for the target (`1u << k`, `UINT32_C(1) << k`, `UINT64_C(1) << k`), validate `k < width` before shifting, and use explicit masks + `htons`/`ntohs` or byte-shift helpers instead of bitfields for wire protocols and device registers.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** Before packing four small numbers into one 16-bit pillbox, check that every number fits its own tiny compartment (`version <= 15`, `channel <= 7`, `urgent <= 1`, `len <= 255`)—otherwise an oversized number spills straight into the compartment next door! Then write the two bytes one by one in big-endian order so any CPU alignment works.
>
> - **Simple Rule** → **Engineering Invariant**: Validate every field's exact bit-width ceiling strictly *before* shifting/OR-ing into `uint16_t word`, and serialize `out[0]` / `out[1]` explicitly as big-endian bytes so `unpack(pack(h)) == h` on every CPU.
> - **What Breaks First** → **Real Failure Mode**: Passing `channel = 8` (`0b1000`) without upfront bounds checks overflows into bit 12 and silently corrupts `version`, while casting an unaligned `out` buffer to `uint16_t *` triggers alignment UB.

**Systems Problem:** Design a pair of functions `pack_frame_hdr()` and `unpack_frame_hdr()` that encode a compact 16-bit telemetry header onto the wire in network byte order:
- Bits `15..12` (4 bits): `version` (`0..15`)
- Bits `11..9`  (3 bits): `channel` (`0..7`)
- Bit  `8`      (1 bit):  `urgent`  (`0..1`)
- Bits `7..0`   (8 bits): `payload_len` (`0..255`)

**1. Contract (Inputs, Outputs & Systems Invariant)**
- `pack_frame_hdr(out[2], version, channel, urgent, len)` returns `true` and writes 2 big-endian bytes into `out` iff `out != NULL`, `version <= 15`, `channel <= 7`, `urgent <= 1`, and `len <= 255`. Otherwise returns `false` without mutating `out`.
- Invariant: for every valid tuple, `unpack(pack(v, c, u, l)) == (v, c, u, l)` identically on both little-endian and big-endian CPUs.

**2. Edge-Case Interrogation**
- *What if a caller passes `channel = 8` (`0b1000`)?* Without upfront bounds validation, `(8u << 9)` spills into bit 12 and silently corrupts `version`!
- *What if `out` is unaligned (e.g., byte offset 1 inside a larger packet buffer)?* Writing to `unsigned char out[2]` byte-by-byte avoids any unaligned `uint16_t *` pointer cast UB!
- *What about boundary values `0, 0, 0, 0` and `15, 7, 1, 255`?* Both extremes must round-trip cleanly (`0x00 0x00` and `0xFF 0xFF`).

**3. Plain-English Plan & Hand-Trace (`version=2, channel=5, urgent=1, len=42`)**

| Step | Expression | Binary / Hex Result | Meaning |
| --- | --- | --- | --- |
| 1 | `version << 12` | `0010_0000_0000_0000` (`0x2000`) | Places `2` into bits `15..12`. |
| 2 | `channel << 9` | `0000_1010_0000_0000` (`0x0A00`) | Places `5` (`101`) into bits `11..9`. |
| 3 | `urgent << 8` | `0000_0001_0000_0000` (`0x0100`) | Places `1` into bit `8`. |
| 4 | `OR` with `len=42` (`0x2A`) | `0010_1011_0010_1010` (`0x2B2A`) | Complete 16-bit packed word. |
| 5 | `out[0] = word >> 8; out[1] = word & 0xFF` | `out = {0x2B, 0x2A}` | Alignment-safe big-endian wire bytes. |

**4. Annotated Clean Runnable C17 Code**

```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

typedef struct {
    unsigned version;
    unsigned channel;
    unsigned urgent;
    unsigned payload_len;
} FrameHdr;

static bool pack_frame_hdr(unsigned char out[2], FrameHdr h) {
    if (!out) return false;
    /* Reject overflows BEFORE shifting so no field can bleed into a neighbor */
    if (h.version > 15u || h.channel > 7u || h.urgent > 1u || h.payload_len > 255u)
        return false;

    uint16_t word = (uint16_t)((h.version << 12)
                             | (h.channel << 9)
                             | (h.urgent << 8)
                             |  h.payload_len);
    /* Write explicit big-endian octets: safe on any host endianness & alignment */
    out[0] = (unsigned char)((word >> 8) & 0xFFu);
    out[1] = (unsigned char)(word & 0xFFu);
    return true;
}

static FrameHdr unpack_frame_hdr(const unsigned char in[2]) {
    uint16_t word = (uint16_t)(((uint16_t)in[0] << 8) | (uint16_t)in[1]);
    FrameHdr h;
    h.version     = (word >> 12) & 0xFu;
    h.channel     = (word >> 9)  & 0x7u;
    h.urgent      = (word >> 8)  & 0x1u;
    h.payload_len =  word        & 0xFFu;
    return h;
}

int main(void) {
    unsigned char wire[2] = {0};
    FrameHdr in = { .version = 2u, .channel = 5u, .urgent = 1u, .payload_len = 42u };
    if (!pack_frame_hdr(wire, in)) return 1;

    /* Verify invalid channel is refused */
    FrameHdr bad = { .version = 2u, .channel = 8u, .urgent = 0u, .payload_len = 1u };
    if (pack_frame_hdr(wire, bad)) return 1;

    FrameHdr out = unpack_frame_hdr(wire);
    printf("wire=%02x %02x -> v=%u ch=%u urg=%u len=%u\n",
           wire[0], wire[1], out.version, out.channel, out.urgent, out.payload_len);
    return 0;
}
```

**5. Scientific Debugging Habit**
Whenever a bitwise bug appears, stop guessing and print three things side-by-side: (1) the hex value (`0x%04x`), (2) the raw memory bytes via `const unsigned char *`, and (3) each extracted field after `(word & MASK) >> SHIFT`. If the bytes look reversed (`35 ab` instead of `ab 35`), you forgot `htons`/`ntohs`. If an adjacent field changed unexpectedly, your mask was missing a clear step (`old & ~MASK`) or your shift count was off by one!

---

### 6. Build-It-Yourself Mini-Project Lab

In the split editor, your starter models a 16-bit hardware control register initialized to `0xAB05`, updates its 3-bit `MODE` field (bits `6..4`) to `3`, converts the register into network byte order with `htons`, and prints the two wire bytes (`ab 35`).

- **Level 1 (Core):** Add a `DIV` mask (`0x000Fu`, bits `3..0`) and an `IRQ_EN` bit (`0x0080u`, bit `7`). Write helper functions `set_field()` and `get_field()` so `main` reads back `MODE == 3`, sets `IRQ_EN = 1`, and prints both host hex and wire bytes.
- **Level 2 (Edge-Case Armor):** Reject any `mode > 7` or `div > 15` instead of silently truncating via `& MODE`. Add a `write-one-to-clear` (`W1C`) status register helper that clears ONLY the single acknowledged status bit (`status_reg = (uint16_t)(1u << bit)`) rather than writing back old `1` bits!
- **Level 3 (Senior Engineer Upgrade):** Extend the lab to a 32-bit packet control word using `htonl`/`ntohl` and add a parity-bit calculator (`bit 31` set so total number of `1` bits is even) plus round-trip self-tests covering `0x00000000u`, `0xFFFFFFFFu`, and alternating patterns `0xAAAAAAAAu`.

**Repair exercise**

The broken starter below shifts `mode` by the wrong bit offset so it lands in bits `3..1` instead of bits `6..4`.

```text
unsigned next = (old & ~MODE) | ((mode << 1) & MODE);
```

Fix the shift offset so `mode = 3` is placed into bits `6..4` (`MODE = 0x70u`) and the program outputs the exact target bytes below.

**Target stdout**

```text
ab 35
```

**Hint:** Mask `0x70u` in binary is `0b0111_0000`, so bit `0` of `mode` belongs at bit position `4`.
"""

CH12_STARTER = r"""#include <stdio.h>

typedef int (*Write)(void *, int);
struct file_operations { Write write; };
typedef struct {
    const struct file_operations *ops;
    void *ctx;
} File;

static int add(void *ctx, int amount) {
    int *count = ctx;
    return *count += amount;
}

static const struct file_operations counter_ops = {add};

int main(void) {
    int state = 10;
    File f = {&counter_ops, &state};
    if (!f.ops || !f.ops->write) return 1;
    printf("%d\n", f.ops->write(f.ctx, 2));
    return 0;
}
"""

CH12_BROKEN = CH12_STARTER.replace("*count += amount", "*count = amount")

CH12_BODY = r"""### 1. The Big Picture & Mental Model (From Zero)

Think about a **universal TV remote with a plug-in slot** on the back. Every remote has the exact same "Power" and "Volume Up" buttons on the front. When you press "Volume Up", the button itself does not know whether you own a Sony, an LG, or a soundbar — it simply forwards the press through the **plug-in table** attached to the current device.

Now think of a second everyday scene: a **librarian who knows how to sort any stack of cards** (books, recipes, patient records). The librarian does not need to understand what is written on your cards — you simply hand them the stack *plus* one small rule card: *"Given any two cards A and B, tell me whether A belongs before B, after B, or tied."*

Those two mental models are the heart of advanced C architecture:
1. **Function pointers & jump tables**: In C, compiled functions live in memory (the `.text` segment) at real addresses, just like variables live on the stack or heap. A **function pointer** holds the address of a function so your program can choose *which* code to call at runtime.
2. **Callbacks (`qsort`, `bsearch`)**: Passing a function pointer *into* a generic library routine so that one algorithm works on `int`, `double`, strings, or custom structs without duplicating code.
3. **C Vtables (`ops` + `ctx`)**: Bundling a `const` table of function pointers (`const struct file_operations *ops`) with a private state pointer (`void *ctx`). This exact two-pointer pattern powers the **Linux kernel Virtual File System (VFS)** (`struct file_operations`), **SQLite** virtual tables, and **nginx** network event drivers — polymorphism in pure ISO C17 with zero hidden runtime overhead!

Let's unpack the syntax that scares beginners most — **reading C declarations from the inside out**:
- `int *op(int)`: `()` binds tighter than `*`, so `op` is a **function** taking `int` and returning `int *` (a pointer to `int`).
- `int (*op)(int)`: parentheses bind `*` to `op` first! So `op` is a **pointer to a function** taking `int` and returning `int`.
- Using `typedef int (*Op)(int);` gives that full function-pointer type a clean name `Op`. Once you have `Op`, declaring an array of handlers (`Op table[4]`) or passing a handler into a function (`void run(Op fn)`) becomes effortless to read.

---

### 2. Under the Hood: Kernel, Bits, Cache & Memory Reality

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Every `File` on your desk is just a two-card holder: one card points to a shared instruction manual pinned on the wall (`.rodata`), and the second card points to that specific file's own private notebook (`state`). That way 10,000 open files can share ONE manual in memory while each mutating its own notebook—and generic librarians like `qsort` only ever hand your rule card two raw element addresses (`const void *`) to compare.
>
> - **One shared instruction manual pinned in read-only memory** → **`.rodata` shared vtable (`const struct file_operations *ops`)**: All instances share a single table of `.text` function addresses, keeping per-instance overhead to two pointers.
> - **The private notebook paired with that manual** → **`opaque context pointer` (`void *ctx`)**: Passed into `f.ops->write(f.ctx, 2)` and converted back to `int *` inside `add()` so one vtable can drive any instance's state.
> - **Handing the librarian a comparison rule for opaque card addresses** → **`const void *` comparator callbacks (`qsort` / `bsearch`)**: `qsort` passes `&values[i]` and `&values[j]` (while `bsearch` always passes `&key` first) so one routine sorts or searches any type.

When your program runs, function code sits in read-only executable memory (`.text`), constant vtables sit in `.rodata`, and per-instance state lives on the stack or heap. Look at how a `File` object connects those three memory regions:

```text
  STACK (per-instance)               .rodata (shared vtable)          .text (machine code)
+------------------------+         +-------------------------+      +-----------------------+
| File f                 |         | counter_ops (const)     |      | 0x401180: add(ctx, n) |
|  .ops -----------------+-------->|  .write ----------------+----->|   int *c = ctx;       |
|  .ctx ----+            |         +-------------------------+      |   return *c += n;     |
+-----------|------------+                                          +-----------------------+
            |
            v
+------------------------+
| int state = 10         |  <-- mutated to 12 when f.ops->write(f.ctx, 2) executes!
+------------------------+
```

Notice how memory-efficient this is! Even if you open **10,000** files of the same type, all 10,000 `File` instances share **one single `counter_ops` vtable** in `.rodata` — each instance only carries two pointers (`ops` and `ctx`, 16 bytes on 64-bit Linux).

Now watch what `qsort()` and `bsearch()` do with `const void *` pointers:

```text
Caller's array in memory:
  values[0] = INT_MAX    values[1] = 7    values[2] = INT_MIN
     ^                      ^                 ^
     |                      |                 |
qsort passes ADDRESSES of elements (as const void *a, const void *b) into cmp(a, b):
  cmp(&values[0], &values[1]) --> *(const int *)a > *(const int *)b --> returns +1 (swap!)

After qsort finishes (ascending):
  values[0] = INT_MIN    values[1] = 7    values[2] = INT_MAX

bsearch(&key, values, 3, sizeof(int), cmp):
  Always passes &key as FIRST argument (a) and &values[mid] as SECOND argument (b)!
  mid = 1 -> cmp(&key=7, &values[1]=7) -> returns 0 -> returns &values[1]!
```

#### Line-by-Line Hand-Trace Table (Vtable Dispatch)

| Step | Line | Memory / Pointer / CPU State | Why |
| --- | --- | --- | --- |
| 1 | `int state = 10;` | Stack slot `state` holds `10` at e.g. `0x7ff...40`. | Owns the mutable per-instance data for this counter. |
| 2 | `File f = {&counter_ops, &state};` | `f.ops = &counter_ops`; `f.ctx = &state`. | Binds shared behavior table (`ops`) to private state (`ctx`). |
| 3 | `if (!f.ops \|\| !f.ops->write) return 1;` | Both pointers non-NULL → continues. | Defensive contract check: calling through a NULL function pointer crashes immediately (`SIGSEGV`). |
| 4 | `f.ops->write(f.ctx, 2)` | CPU loads `0x401180` (`add`), passes `rdi = &state`, `esi = 2`, executes `call rax`. | Indirect call dispatches to whichever implementation `f.ops` points to. |
| 5 | `int *count = ctx;` | Implicit conversion from `void *` to `int *` (valid in C, no cast needed!). | Recovers the concrete state pointer that matches `counter_ops`. |
| 6 | `return *count += amount;` | Reads `10`, adds `2`, writes `12` back to `state`, returns `12`. | Updates instance state in place and reports new total to caller. |

---

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough A — Foundation: Bounds-Checked Opcode Jump Table

Command interpreters, bytecode VMs, and protocol parsers replace sprawling `if/else` ladders with a **jump table** (an array of function pointers indexed by an integer opcode). Notice the two mandatory safety checks: bounds check BEFORE indexing AND NULL check for sparse/unimplemented slots!

```c
#include <stdio.h>
#include <stddef.h>

typedef int (*MathOp)(int, int);

static int op_add(int a, int b) { return a + b; }
static int op_sub(int a, int b) { return a - b; }
static int op_mul(int a, int b) { return a * b; }

static const MathOp JUMP_TABLE[] = {
    [0] = op_add,
    [1] = op_sub,
    [2] = NULL,   /* Reserved / unimplemented opcode */
    [3] = op_mul
};

static int dispatch_op(size_t opcode, int a, int b, int *out) {
    size_t count = sizeof JUMP_TABLE / sizeof JUMP_TABLE[0];
    if (!out || opcode >= count || JUMP_TABLE[opcode] == NULL)
        return 0;
    *out = JUMP_TABLE[opcode](a, b);
    return 1;
}

int main(void) {
    size_t tests[] = {0, 1, 2, 3, 9};
    for (size_t i = 0; i < sizeof tests / sizeof tests[0]; ++i) {
        int res = 0;
        if (dispatch_op(tests[i], 7, 3, &res))
            printf("opcode %zu -> %d\n", tests[i], res);
        else
            printf("opcode %zu -> rejected\n", tests[i]);
    }
    return 0;
}
```

#### Walkthrough B — Subtle Twist: Overflow-Proof `qsort` + `bsearch` on Structs

When sorting structs by an integer key (with a secondary tie-breaker), beginners almost always write `return x - y;` — which **overflows** on `INT_MAX` and `INT_MIN`! Watch how `(x > y) - (x < y)` evaluates cleanly to `+1`, `0`, or `-1` for every possible `int` pair, and how `bsearch` uses the exact same comparator.

```c
#include <stdio.h>
#include <stdlib.h>
#include <limits.h>

typedef struct {
    int id;
    int score;
} Task;

static int cmp_by_id(const void *a, const void *b) {
    const Task *ta = (const Task *)a;
    const Task *tb = (const Task *)b;
    return (ta->id > tb->id) - (ta->id < tb->id);
}

int main(void) {
    Task tasks[] = {
        { INT_MAX, 50 },
        { 42,      95 },
        { INT_MIN, 10 },
        { 7,       80 }
    };
    size_t n = sizeof tasks / sizeof tasks[0];

    qsort(tasks, n, sizeof tasks[0], cmp_by_id);

    for (size_t i = 0; i < n; ++i)
        printf("id=%d score=%d\n", tasks[i].id, tasks[i].score);

    Task key = { .id = 42, .score = 0 };
    const Task *found = bsearch(&key, tasks, n, sizeof tasks[0], cmp_by_id);
    if (!found) return 1;
    printf("found id=%d -> score=%d\n", found->id, found->score);
    return 0;
}
```

#### Walkthrough C — Production: Polymorphic Byte-Sink Vtable (`ops` + `ctx`)

Here is how real systems libraries (like Linux drivers, libcurl, or zlib) write clean polymorphism in C17: one uniform `write_greeting(ByteSink *s)` function writes to **two totally different implementations** (a fixed buffer AND a rolling byte checksum) without `write_greeting` ever knowing which one is plugged in!

```c
#include <stdio.h>
#include <stddef.h>
#include <string.h>

typedef struct {
    size_t (*write_bytes)(void *ctx, const char *data, size_t len);
} SinkOps;

typedef struct {
    const SinkOps *ops;
    void *ctx;
} ByteSink;

/* Implementation 1: bounded in-memory buffer */
typedef struct {
    char buf[32];
    size_t len;
} BufState;

static size_t buf_write(void *ctx, const char *data, size_t len) {
    BufState *b = ctx;
    size_t avail = (sizeof b->buf - 1u) - b->len;
    size_t take = len < avail ? len : avail;
    memcpy(b->buf + b->len, data, take);
    b->len += take;
    b->buf[b->len] = '\0';
    return take;
}
static const SinkOps BUF_OPS = { .write_bytes = buf_write };

/* Implementation 2: byte-sum accumulator */
typedef struct {
    unsigned sum;
    size_t count;
} ChecksumState;

static size_t sum_write(void *ctx, const char *data, size_t len) {
    ChecksumState *c = ctx;
    for (size_t i = 0; i < len; ++i)
        c->sum = (c->sum + (unsigned char)data[i]) & 0xFFu;
    c->count += len;
    return len;
}
static const SinkOps SUM_OPS = { .write_bytes = sum_write };

/* Consumer only knows the ByteSink interface */
static int emit_tag(ByteSink s, const char *msg) {
    if (!s.ops || !s.ops->write_bytes || !msg) return -1;
    size_t n = strlen(msg);
    return s.ops->write_bytes(s.ctx, msg, n) == n ? 0 : -1;
}

int main(void) {
    BufState bs = { {0}, 0 };
    ChecksumState cs = { 0, 0 };

    ByteSink s1 = { &BUF_OPS, &bs };
    ByteSink s2 = { &SUM_OPS, &cs };

    if (emit_tag(s1, "sys-ok") != 0) return 1;
    if (emit_tag(s2, "sys-ok") != 0) return 1;

    printf("buf='%s' (%zu) | sum=0x%02x (%zu)\n", bs.buf, bs.len, cs.sum, cs.count);
    return 0;
}
```

---

### 4. Side-by-Side Comparisons & Famous Traps

| Mechanism | Runtime Cost | Extensible Without Editing Caller? | Type Safety | Ideal Use Case |
| --- | --- | --- | --- | --- |
| **`switch` statement** | Very fast (compiler may emit jump table) | No (must edit `switch`) | Full | Closed, fixed set of enum cases known at compile time. |
| **Function-pointer jump table** | O(1) array load + indirect call | Moderate (table entries) | Full (same signature) | Dense opcodes, state-machine transition tables. |
| **Callback (`qsort` / `bsearch`)** | Indirect call per comparison | Yes | Uses `const void *` (careful!) | Generic library algorithms over arbitrary element types. |
| **C Vtable (`ops` + `ctx`)** | 2 pointer loads + indirect call | Yes (plug in any backend!) | Requires constructor to pair matching `ops` & `ctx` | OS device drivers, VFS files, network transports, pluggable allocators. |

> **Famous Trap + Official Fix**
>
> **Trap 1 — Subtracting Signed Keys in `qsort`:**
> ```text
> /* BROKEN COMPARATOR — SIGNED OVERFLOW UB! */
> static int bad_cmp(const void *a, const void *b) {
>     return *(const int *)a - *(const int *)b;
> }
> /* If *a = INT_MAX (2147483647) and *b = -1:
>    INT_MAX - (-1) overflows signed int -> Undefined Behavior!
>    Even if it wraps to INT_MIN, bad_cmp claims INT_MAX < -1, breaking qsort! */
> ```
> **Trap 2 — Casting Between Incompatible Function-Pointer Types:** In C, casting `int (*)(int *)` to `int (*)(void *)` and calling it through the wrong type is **Undefined Behavior** (even if pointers happen to be the same size on x86-64!). Similarly, C does NOT guarantee that a function pointer fits inside a `void *` data pointer (POSIX adds that for `dlsym`, ISO C does not).
>
> **Official Fix:** Always write `return (x > y) - (x < y);` in integer comparators, keep callback signatures strictly identical (`void *ctx` in the signature itself, converted *inside* the function body), and pair `ops` with `ctx` inside a dedicated constructor helper so mismatched tables and contexts can never occur.

---

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** To line up plugins from lowest to highest priority without breaking on huge numbers, compare them with `>` and `<` instead of subtracting—then run them one by one, checking that every slot actually has a function attached and stopping the instant any plugin reports an error.
>
> - **Simple Rule** → **Engineering Invariant**: Sort `Hook[]` using overflow-proof `(pa > pb) - (pa < pb)` so `hooks[0].priority <= ... <= hooks[n-1].priority` holds across `[INT_MIN, INT_MAX]`, and verify `hooks[i].run != NULL` and `cur >= 0` at every pipeline step.
> - **What Breaks First** → **Real Failure Mode**: Subtracting `pa - pb` overflows signed `int` on `INT_MAX` vs `INT_MIN` (UB that scrambles `qsort`), while calling a `NULL` `HookFn` or skipping `bsearch`'s `NULL` return causes an immediate `SIGSEGV`.

**Systems Problem:** Build a prioritized hook registry (like Linux netfilter or HTTP middleware) where plugins register a `name`, signed `priority` (which may span `INT_MIN..INT_MAX`), and callback `int (*run)(void *ctx, int val)`. We must sort hooks by ascending priority, allow fast lookup by priority via `bsearch`, and execute the pipeline while stopping immediately if any hook returns a negative error code.

**1. Contract (Inputs, Outputs & Systems Invariant)**
- Every registered `Hook` must have `run != NULL`.
- After `hooks_sort()`, `hooks[0].priority <= hooks[1].priority <= ... <= hooks[n-1].priority`.
- `hooks_run()` feeds the integer value sequentially through each hook; if any hook fails (`< 0`), return that error code immediately without running remaining hooks.

**2. Edge-Case Interrogation**
- *What if priorities include `INT_MIN` and `INT_MAX`?* Overflow-proof `(x > y) - (x < y)` handles the full 32-bit range.
- *What if `n == 0`?* `qsort` and loop handle empty arrays cleanly without dereferencing `hooks[0]`.
- *What if a caller searches for a priority that does not exist?* `bsearch` returns `NULL`; caller must check before dereferencing!
- *What if two hooks share the same priority?* `qsort` is **not** guaranteed stable, and `bsearch` may return **any** matching duplicate. Document that contract explicitly (or include a tie-breaker field like `order_id`).

**3. Plain-English Plan & Hand-Trace (`input = 5`)**

| Step | Action | State | Output / Next |
| --- | --- | --- | --- |
| 1 | Sort `{ (10, double), (-5, add3), (0, clamp100) }` | Order becomes `[-5, 0, 10]` | Sorted invariant holds. |
| 2 | Run hook `-5` (`add3`) on `5` | `5 + 3 = 8` | Passes `8` onward. |
| 3 | Run hook `0` (`clamp100`) on `8` | `8 <= 100` → `8` | Passes `8` onward. |
| 4 | Run hook `10` (`double`) on `8` | `8 * 2 = 16` | Final pipeline result `16`. |

**4. Annotated Clean Runnable C17 Code**

```c
#include <stdio.h>
#include <stdlib.h>
#include <limits.h>

typedef int (*HookFn)(void *ctx, int value);

typedef struct {
    int priority;
    const char *name;
    HookFn run;
    void *ctx;
} Hook;

static int cmp_hook_prio(const void *a, const void *b) {
    int pa = ((const Hook *)a)->priority;
    int pb = ((const Hook *)b)->priority;
    return (pa > pb) - (pa < pb);
}

static int hook_add_offset(void *ctx, int v) {
    const int *delta = ctx;
    return v + *delta;
}

static int hook_double(void *ctx, int v) {
    (void)ctx;
    return v * 2;
}

static int run_pipeline(const Hook *hooks, size_t n, int seed, int *out) {
    if (!out) return -1;
    int cur = seed;
    for (size_t i = 0; i < n; ++i) {
        if (!hooks[i].run) return -1; /* Reject corrupt entry */
        cur = hooks[i].run(hooks[i].ctx, cur);
        if (cur < 0) return -1;       /* Abort early on error */
    }
    *out = cur;
    return 0;
}

int main(void) {
    int offset = 3;
    Hook list[] = {
        { INT_MAX, "double", hook_double,     NULL    },
        { INT_MIN, "add3",   hook_add_offset, &offset }
    };
    size_t n = sizeof list / sizeof list[0];

    qsort(list, n, sizeof list[0], cmp_hook_prio);

    Hook key = { .priority = INT_MAX, .name = NULL, .run = NULL, .ctx = NULL };
    const Hook *hit = bsearch(&key, list, n, sizeof list[0], cmp_hook_prio);
    if (!hit) return 1;

    int result = 0;
    if (run_pipeline(list, n, 5, &result) != 0) return 1;
    printf("highest=%s pipeline=%d\n", hit->name, result);
    return 0;
}
```

**5. Scientific Debugging Habit**
When a callback-heavy C program crashes inside `qsort` or an indirect call: (1) check the compiler warnings with `-Wall -Wextra -Wpedantic` first (incompatible pointer types show up immediately), (2) verify whether `a` and `b` point to `T` vs `T *` (an array of *pointers* `char *names[]` passes `char **` into `cmp`!), and (3) inspect `f.ops` and `f.ops->method` in `gdb` (`p *f.ops`) to confirm neither is `NULL` or dangling.

---

### 6. Build-It-Yourself Mini-Project Lab

Your starter implements the Linux kernel `struct file_operations` pattern in miniature: a `File` pairs a `const struct file_operations *ops` vtable with a `void *ctx` pointing to an integer counter starting at `10`, then calls `f.ops->write(f.ctx, 2)` and prints `12`.

- **Level 1 (Core):** Add a `read` method (`int (*read)(const void *ctx)`) to `struct file_operations` and implement a second vtable `clamp_ops` whose `write` never lets the counter exceed `100`. Construct both via dedicated factory functions `file_make_counter(&state)` and `file_make_clamped(&state)`.
- **Level 2 (Edge-Case Armor):** Guard against signed integer overflow inside `add()` (check `amount > 0 && *count > INT_MAX - amount` before mutating `*count`) and handle `NULL` `ctx` safely by returning an error sentinel.
- **Level 3 (Senior Engineer Upgrade):** Build a mini `VfsTable` storing 4 named `File` endpoints (`"/dev/counter"`, `"/dev/clamp"`, etc.), sort them alphabetically by name with `qsort`, and look up a path at runtime using `bsearch` before dispatching `write`.

**Repair exercise**

The broken starter below replaces the accumulation operator with plain assignment, overwriting `10` instead of adding `2` to it.

```text
return *count = amount;
```

Repair that single statement so the `add` callback accumulates `amount` onto `*count` and prints the expected target output.

**Target stdout**

```text
12
```

**Hint:** Use compound addition (`+=`) so the existing counter (`10`) is preserved and incremented by `2`.
"""


def lessons():
    return [
        {
            "id": "c-11-bitwise-endianness",
            "order": 51,
            "language": "c",
            "module": 11,
            "phase": 2,
            "phase_title": "Phase 2 · Bitwise, Callbacks & Build Pipeline",
            "day": 2,
            "sprint_minutes": 45,
            "title": "Bit masks, byte order and device registers",
            "summary": "Change one field of a control word and send the result in network order.",
            "body_md": CH11_BODY,
            "builtins": [
                {"name": "select", "signature": "1u << k", "summary": "Build an unsigned single-bit mask; require 0 <= k < width of left operand."},
                {"name": "set", "signature": "x |= mask", "summary": "Turn on every 1-bit in mask without disturbing unselected bits."},
                {"name": "clear", "signature": "x &= ~mask", "summary": "Turn off every 1-bit in mask while preserving all other bits."},
                {"name": "toggle", "signature": "x ^= mask", "summary": "Invert selected bits; applying twice restores the original value."},
                {"name": "extract", "signature": "(x & mask) >> shift", "summary": "Isolate a multi-bit field and align it down to bit zero."},
                {"name": "htons / ntohs", "signature": "uint16_t htons(uint16_t hostshort)", "summary": "Convert 16-bit integers between host byte order and network big-endian order."},
                {"name": "volatile", "signature": "volatile uint16_t reg", "summary": "Prevent the compiler from eliding or caching hardware register accesses (not for thread sync)."},
            ],
            "starter": CH11_STARTER,
            "quiz": [
                {
                    "id": "c-m11-q1",
                    "kind": "predict",
                    "question": "What is 9u ^ 8u?",
                    "options": ["17", "8", "0", "1"],
                    "answer": 3,
                    "explanation": "9u is 0b1001 and 8u is 0b1000. XOR flips only bit 3, leaving 0b0001 (1).",
                },
                {
                    "id": "c-m11-q2",
                    "kind": "bug",
                    "question": "What happens with a 32-bit unsigned int and 1u << 32?",
                    "options": ["Undefined behavior", "Zero", "One", "Saturation"],
                    "answer": 0,
                    "explanation": "In ISO C17, shifting by a count negative or >= the promoted left operand's bit width is undefined behavior.",
                },
                {
                    "id": "c-m11-q3",
                    "kind": "concept",
                    "question": "Which byte appears at offset 0 for 0x1234 in network byte order?",
                    "options": ["0x34", "0x12", "0x21", "Host dependent"],
                    "answer": 1,
                    "explanation": "Network byte order is big-endian, placing the most significant octet (0x12) at the lowest address.",
                },
                {
                    "id": "c-m11-q4",
                    "kind": "bug",
                    "question": "Why should you avoid a volatile C struct bitfield for a portable wire header?",
                    "options": ["It always swaps bytes", "It is atomic", "Bit layout and padding vary by implementation", "It cannot hold flags"],
                    "answer": 2,
                    "explanation": "C leaves bitfield allocation direction, straddling, and padding implementation-defined, making struct bitfields non-portable on wires or registers.",
                },
                {
                    "id": "c-m11-q5",
                    "kind": "predict",
                    "question": "What value does mode = 3 contribute inside mask 0x70 (bits 6..4)?",
                    "options": ["0x03", "0x06", "0x70", "0x30"],
                    "answer": 3,
                    "explanation": "Mask 0x70 starts at bit 4. Shifting 3 (0b011) left by 4 yields 0b0011_0000 = 0x30.",
                },
            ],
            "syntax_drill": {
                "prompt": "Place the mode in bits 6 through 4.",
                "broken_code": CH11_BROKEN,
                "expected_stdout": "ab 35\n",
            },
        },
        {
            "id": "c-12-fn-pointers-vtables",
            "order": 52,
            "language": "c",
            "module": 12,
            "phase": 2,
            "phase_title": "Phase 2 · Bitwise, Callbacks & Build Pipeline",
            "day": 2,
            "sprint_minutes": 45,
            "title": "Function pointers, search callbacks and vtables",
            "summary": "Choose a handler at runtime and give a library a consistent ordering rule.",
            "body_md": CH12_BODY,
            "builtins": [
                {"name": "typedef fn ptr", "signature": "typedef int (*Op)(int)", "summary": "Give a function-pointer signature a readable alias."},
                {"name": "jump table", "signature": "const Op table[N]", "summary": "Dispatch runtime opcodes in O(1) after validating bounds and non-NULL slots."},
                {"name": "qsort", "signature": "void qsort(void *base, size_t n, size_t size, cmp)", "summary": "Sort any contiguous array in place using a caller-supplied comparator callback."},
                {"name": "bsearch", "signature": "void *bsearch(const void *key, const void *base, size_t n, size_t size, cmp)", "summary": "Binary-search a sorted array using the exact same ordering relation as qsort."},
                {"name": "overflow-safe cmp", "signature": "(x > y) - (x < y)", "summary": "Produce -1, 0, or +1 without signed subtraction overflow on INT_MIN/INT_MAX."},
                {"name": "void *ctx", "signature": "void *ctx", "summary": "Carry opaque per-instance state into a vtable callback."},
                {"name": "C vtable", "signature": "struct { const Ops *ops; void *ctx; }", "summary": "Pair a shared read-only function table with private state (Linux file_operations pattern)."},
            ],
            "starter": CH12_STARTER,
            "quiz": [
                {
                    "id": "c-m12-q1",
                    "kind": "concept",
                    "question": "What does the declaration `int (*f)(int)` define?",
                    "options": ["Function returning int pointer", "Pointer to function taking int and returning int", "Array of ints", "Pointer to int"],
                    "answer": 1,
                    "explanation": "Parentheses force `*` to bind to `f` before `(int)`, making `f` a pointer to a function taking `int` and returning `int`.",
                },
                {
                    "id": "c-m12-q2",
                    "kind": "predict",
                    "question": "What does `(x > y) - (x < y)` return when `x == y`?",
                    "options": ["1", "-1", "0", "x"],
                    "answer": 2,
                    "explanation": "Both relational comparisons evaluate to 0, so `0 - 0` produces 0 (equivalent elements).",
                },
                {
                    "id": "c-m12-q3",
                    "kind": "bug",
                    "question": "What can fail in `return x - y;` inside a `qsort` comparator for `int` keys?",
                    "options": ["Pointer decay", "Double free", "Infinite recursion", "Signed integer overflow"],
                    "answer": 3,
                    "explanation": "Subtracting e.g. `INT_MAX - INT_MIN` overflows signed `int` (UB) and breaks the strict weak ordering `qsort` requires.",
                },
                {
                    "id": "c-m12-q4",
                    "kind": "concept",
                    "question": "When duplicate matching elements exist in a sorted array, which one does `bsearch` guarantee to return?",
                    "options": ["Any equivalent matching element", "Always the first", "Always the last", "An array of all matches"],
                    "answer": 0,
                    "explanation": "ISO C specifies only that `bsearch` returns a pointer to some matching element, not necessarily the first or last.",
                },
                {
                    "id": "c-m12-q5",
                    "kind": "predict",
                    "question": "In the starter `File` vtable lab, starting at `state = 10` and calling `f.ops->write(f.ctx, 2)`, what is printed?",
                    "options": ["2", "12", "10", "8"],
                    "answer": 1,
                    "explanation": "Compound assignment `*count += amount` adds 2 to the existing 10 stored in `state`, updating it to 12 and returning 12.",
                },
            ],
            "syntax_drill": {
                "prompt": "Make the writer accumulate the amount.",
                "broken_code": CH12_BROKEN,
                "expected_stdout": "12\n",
            },
        },
    ]
