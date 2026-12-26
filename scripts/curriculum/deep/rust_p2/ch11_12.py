"""Deep Rust Chapters 11-12: Traits/Generics and Recoverable Errors/Result."""

CH11_STARTER = r'''trait Telemetry {
    fn label(&self) -> &'static str;
    fn reading(&self) -> u32;
    fn is_hot(&self) -> bool {
        self.reading() >= 80
    }
}

struct CpuTemp(u8);
struct GpuTemp(u16);

impl Telemetry for CpuTemp {
    fn label(&self) -> &'static str { "cpu" }
    fn reading(&self) -> u32 { u32::from(self.0) }
}

impl Telemetry for GpuTemp {
    fn label(&self) -> &'static str { "gpu" }
    fn reading(&self) -> u32 { u32::from(self.0) }
}

fn main() {
    let sensors: [&dyn Telemetry; 2] = [&CpuTemp(84), &GpuTemp(65)];
    let total: u32 = sensors.iter().map(|s| s.reading()).sum();
    let alerts = sensors.iter().filter(|s| s.is_hot()).count();
    println!("total={total} alerts={alerts}"); // Output: total=149 alerts=1
}'''

CH11_BROKEN = r'''trait Telemetry {
    fn label(&self) -> &'static str;
    fn reading(&self) -> u32;
    fn is_hot(&self) -> bool {
        self.reading() >= 80
    }
}

struct CpuTemp(u8);
struct GpuTemp(u16);

impl Telemetry for CpuTemp {
    fn label(&self) -> &'static str { "cpu" }
    fn reading(&self) -> u32 { u32::from(self.0) }
}

impl Telemetry for GpuTemp {
    fn label(&self) -> &'static str { "gpu" }
    fn reading(&self) -> u32 { u32::from(self.0) }
}

fn main() {
    let sensors: [&CpuTemp; 2] = [&CpuTemp(84), &GpuTemp(65)];
    let total: u32 = sensors.iter().map(|s| s.reading()).sum();
    let alerts = sensors.iter().filter(|s| s.is_hot()).count();
    println!("total={total} alerts={alerts}");
}'''

CH11_BODY = r'''## Traits, bounds and dispatch

Design a meter interface. Follow one reading from its concrete representation through a generic algorithm and into a mixed dashboard.

### 1. The Big Picture & Mental Model (From Zero)

Imagine walking into an electronics workshop. On the wall is a standard electrical outlet. You can plug in a lamp, a soldering iron, or an oscilloscope — the outlet does **not** care what is inside the casing, only that the plug satisfies one mechanical and electrical contract.

In Rust, a **trait** is that wall-outlet contract. Unlike class inheritance in Java, Python, or C++, Rust separates data (`struct`/`enum`) from behavior (`trait`), connecting them explicitly with `impl Trait for Type`. Why does this design shine in systems programming? Because it makes the core trade-off between **CPU speed** and **runtime flexibility** completely explicit:

- **Static dispatch (`<T: Telemetry>` or `impl Telemetry`) — "Custom-Wired Silicon":**
  When you write `fn check<T: Telemetry>(item: &T)`, `rustc` performs **monomorphization** (stamping out one specialized machine-code copy per concrete type: `check::<CpuTemp>` and `check::<GpuTemp>`). The CPU jumps directly to the concrete function — and LLVM usually **inlines** it completely. Result: **zero runtime overhead**, at the cost of slightly larger binaries and homogeneous collections (one `Vec<T>` holds only one concrete `T`).
- **Dynamic dispatch (`&dyn Telemetry` or `Box<dyn Telemetry>`) — "Universal Power Strip + Lookup Card":**
  When a dashboard needs *one* array or `Vec` holding mixed types (`CpuTemp`, `GpuTemp`, and third-party plugins) that have different byte sizes, you erase their concrete types behind a **trait object** (`&dyn Telemetry` or `Box<dyn Telemetry>`). Rust creates a **fat pointer** (two machine words): one pointing to the data, and one pointing to a static **vtable** (virtual method table) listing that concrete type's function addresses.

Rust forces you to write `dyn` explicitly whenever you opt into indirect vtable calls — no hidden virtual dispatch behind your back.

### 2. Under the Hood: Memory Layout, Dispatch & Runtime Mechanics

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** Static dispatch is like photocopying a recipe twice — once with "apples" filled in everywhere and once with "pears" — so the chef cooks at top speed without stopping to check a chart. Dynamic dispatch is handing the chef a two-part ticket: one half points to the ingredient on the counter, and the other half points to a printed menu card telling the chef which button to press for that ingredient.
>
> - **Photocopied custom recipes per concrete type** → **`Monomorphization` (`check::<CpuTemp>`, `check::<GpuTemp>`)**: `rustc` generates specialized machine code for each concrete type so LLVM can inline the call with zero indirect jumps.
> - **Two-part ticket (ingredient address + menu card)** → **`Fat Pointer` (`&dyn Telemetry`, 16B) + `Vtable`**: Each trait object pairs an 8B `data` pointer with an 8B static `.rodata` `vtable` pointer listing `drop_in_place`, size, align, and concrete method addresses.
> - **Zero menu card glued onto the ingredient itself** → **No Embedded `vptr`**: Unlike C++, concrete `CpuTemp(84)` stays 1 byte on the stack — you only pay for the `vtable` pointer when you coerce to `dyn Telemetry`.

Let's inspect RAM and generated machine code for both dispatch strategies on a 64-bit CPU.

#### BEFORE (One Generic Function) → AFTER (Monomorphization)

```text
SOURCE:
  fn check<T: Telemetry>(t: &T) -> bool { t.reading() >= 80 }

AFTER MONOMORPHIZATION (two direct machine-code functions, often inlined):
  check::<CpuTemp>(ptr) -> load u8  [ptr], zero-extend, cmp >= 80  // 0 indirect calls
  check::<GpuTemp>(ptr) -> load u16 [ptr], zero-extend, cmp >= 80  // 0 indirect calls
```

#### BEFORE (Concrete Values) → AFTER (Fat Pointer + Vtable Layout)

```text
STACK:                                   STATIC .rodata:
  cpu: CpuTemp(84) [1B @ 0x7ff0]
  gpu: GpuTemp(65) [2B @ 0x7ff2]

  sensors: [&dyn Telemetry; 2]  (32B = two 16B fat pointers)
  +-----------------------+              +------------------------------+
  | [0] data   = 0x7ff0 --+-> CpuTemp    | vtable(CpuTemp)              |
  |     vtable = 0x5010 --+------------->|  drop_in_place, size=1, al=1 |
  +-----------------------+              |  label:   CpuTemp::label     |
  | [1] data   = 0x7ff2 --+-> GpuTemp    |  reading: CpuTemp::reading   |
  |     vtable = 0x5040 --+-------+      |  is_hot:  is_hot::<CpuTemp>  |
  +-----------------------+       |      +------------------------------+
                                  +----->| vtable(GpuTemp): size=2,al=2 |
                                         |  label/reading/is_hot<Gpu>   |
                                         +------------------------------+
```

Unlike C++ (which embeds a hidden 8-byte `vptr` *inside* every polymorphic instance), Rust keeps `CpuTemp(84)` at **1 byte** — you only pay for the vtable pointer when you actually form a `dyn` fat pointer.

#### Line-by-Line Hand-Trace Table (Dynamic Loop Execution)

| Step | Line / Expression | Memory / Runtime State | Why |
|---|---|---|---|
| 1 | `sensors = [&CpuTemp(84), &GpuTemp(65)]` | Stack holds 2 concrete structs + 2 fat pointers `(data, vtable)`. | Unsized coercion pairs each `&Concrete` address with its static vtable. |
| 2 | `sensors[0].reading()` | Reads vtable `0x5010` → calls `CpuTemp::reading(0x7ff0)` → `84`. | One indirect function-pointer load resolves the type at runtime. |
| 3 | `sensors[1].reading()` | Reads vtable `0x5040` → calls `GpuTemp::reading(0x7ff2)` → `65`. | Same loop body dispatches a different concrete function. |
| 4 | `sensors[0].is_hot()` | Calls default `Telemetry::is_hot::<CpuTemp>` → `84 >= 80` (`true`). | Default methods are monomorphized per concrete type in its vtable. |
| 5 | `sensors[1].is_hot()` | Calls default `Telemetry::is_hot::<GpuTemp>` → `65 >= 80` (`false`). | Final output: `total=149 alerts=1`. |

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Required Methods vs. Default Policy Methods

Require the minimal primitive (`raw`) and derive default behavior (`is_hot`) that any implementor can inherit or override.

```rust
trait Meter {
    fn raw(&self) -> u8;
    fn is_hot(&self) -> bool {
        self.raw() >= 80
    }
}

struct Gauge(u8);
struct StrictGauge(u8);

impl Meter for Gauge {
    fn raw(&self) -> u8 { self.0 }
}

impl Meter for StrictGauge {
    fn raw(&self) -> u8 { self.0 }
    fn is_hot(&self) -> bool { self.raw() >= 70 }
}

fn main() {
    let normal = Gauge(75);
    let strict = StrictGauge(75);
    println!("normal={} strict={}", normal.is_hot(), strict.is_hot()); // Output: normal=false strict=true
}
```

**Try This Experiment:** Add a default method `fn margin(&self) -> i16 { 80 - i16::from(self.raw()) }` to `Meter` and check both gauges at `75` and `90`.

#### Walkthrough 2 (Subtle Twist): Coupled `<T>`, Associated Types, and `From` / `TryFrom`

Two `impl Trait` arguments can have *different* concrete types, whereas one named `<T>` forces both inputs to match. **Associated types** (`type Reading;`) let each implementor choose one canonical output type without burdening callers with extra type parameters. Implement `From` for lossless conversions (which grants `Into` automatically via std's blanket impl) and `TryFrom` when narrowing can fail.

```rust
use std::fmt::Display;

fn larger<T: Ord>(a: T, b: T) -> T {
    if a > b { a } else { b }
}

fn print_pair(left: impl Display, right: impl Display) {
    println!("{left} | {right}");
}

trait SensorSource {
    type Reading: Display;
    fn sample(&self) -> Self::Reading;
}

struct RawByte(u8);
impl SensorSource for RawByte {
    type Reading = u16;
    fn sample(&self) -> u16 { self.0.into() } // uses From<u8> for u16
}

fn main() {
    let winner = larger(12, 42);
    let reading = RawByte(200).sample();
    let narrowed_err = u8::try_from(300u16).is_err();
    print_pair(winner, format!("reading={reading} narrowed_err={narrowed_err}")); // Output: 42 | reading=200 narrowed_err=true
}
```

**Try This Experiment:** Pass two owned `String` values to `larger`. Returning the winner needs **no `Clone` bound** because ownership moves straight out of the winning argument.

#### Walkthrough 3 (Production): Object Safety (`dyn`-Compatibility) & `where Self: Sized`

A static vtable holds a fixed list of function pointers. A generic method like `fn scaled<F>(&self, f: F)` has unbounded instantiations and cannot live in a vtable — so gating it with `where Self: Sized` lets concrete types call it while keeping `dyn Metric` valid!

```rust
trait Metric {
    fn name(&self) -> &'static str;
    fn value(&self) -> u32;

    fn scaled<F>(&self, f: F) -> u32
    where
        Self: Sized,
        F: FnOnce(u32) -> u32,
    {
        f(self.value())
    }
}

struct LatencyMs(u32);
struct QueueDepth(u16);

impl Metric for LatencyMs {
    fn name(&self) -> &'static str { "latency_ms" }
    fn value(&self) -> u32 { self.0 }
}
impl Metric for QueueDepth {
    fn name(&self) -> &'static str { "queue_depth" }
    fn value(&self) -> u32 { u32::from(self.0) }
}

fn main() {
    let lat = LatencyMs(15);
    let doubled = lat.scaled(|v| v * 2);
    let dashboard: Vec<Box<dyn Metric>> = vec![Box::new(lat), Box::new(QueueDepth(9))];
    let sum: u32 = dashboard.iter().map(|m| m.value()).sum();
    println!("doubled={doubled} sum={sum}"); // Output: doubled=30 sum=24
}
```

**Try This Experiment:** Remove `Self: Sized` from `scaled` and read `rustc`'s exact `dyn`-compatibility diagnostic.

### 4. Side-by-Side Comparisons & Famous Traps

| Mechanism | Syntax | Dispatch & Cost | Mixed Collection? | Best When... |
|---|---|---|---|---|
| Named generic | `fn f<T: Trait>(a: T, b: T)` | Static (inlined) | No (`Vec<T>`) | Parameters must share ONE concrete type or support turbofish. |
| Arg `impl Trait` | `fn f(x: impl Trait)` | Static (inlined) | N/A | Clean shorthand when parameters may differ in type. |
| Return `impl Trait` | `fn f() -> impl Trait` | Static (1 hidden type) | No | Hiding complex iterator/closure return types with zero heap cost. |
| Borrowed object | `&dyn Trait` | Dynamic (vtable, 16B) | Yes (`&[&dyn T]`) | Mixed types already live elsewhere; zero heap allocation. |
| Owned object | `Box<dyn Trait>` | Dynamic (vtable + heap) | Yes (`Vec<Box<dyn T>>`) | Open plugin lists where concrete types aren't fixed upfront. |
| Closed `enum` | `enum Kind { A(A), B(B) }` | Static `match` (0 heap) | Yes (`Vec<Kind>`) | Fixed known variants on a hot path (fastest mixed storage!). |

> **Famous Trap + Official Fix**
>
> **The Trap:** Returning two different concrete types from `-> impl Telemetry`:
>
> ```text
> fn make_sensor(is_gpu: bool) -> impl Telemetry {
>     if is_gpu { GpuTemp(70) } else { CpuTemp(80) }
>     // COMPILE ERROR: `if` and `else` have incompatible types!
> }
> ```
>
> **Why it happens:** Return-position `impl Trait` is static dispatch promising ONE single hidden concrete type. Since `CpuTemp` (1B) and `GpuTemp` (2B) have different stack layouts, the caller cannot reserve a single concrete size.
>
> **Official Fix:** Return a closed `enum` (zero heap allocation) when the variants are known, or `Box<dyn Telemetry>` for an open extensible set.

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** When every toy on a fast conveyor belt gets checked by a changeable tray of inspection stamps, keep the belt itself custom-wired for speed and only use the universal stamp tray for the plug-in rules — and never stop after the first red stamp if a toy broke two rules at once!
>
> - **Simple Rule** → **Engineering Invariant**: Use static generics (`I: IntoIterator<Item = &'a Frame>`) for the frame loop, confine dynamic dispatch (`&[Box<dyn AlertRule>]`) to the pluggable rule list, keep `AlertRule` `dyn`-compatible and pure (`&self`), and evaluate every rule on every frame.
> - **What Breaks First** → **Real Failure Mode**: Stopping after the first triggered rule hides compound faults on the same frame, and adding a generic method without `where Self: Sized` breaks `Box<dyn AlertRule>` compilation.

**Systems Problem:** Build a pluggable **Alert Rule Engine** evaluating sensor frames against mixed runtime rules (`MaxThreshold`, `ZeroSensorFault`) without allocating per frame.

1. **Contract & Invariant:** Inputs are any stream of `&Frame` and `&[Box<dyn AlertRule>]`; output is deterministic alert strings. Every rule is pure (`&self`) and never panics on `0` or `u32::MAX`.
2. **Edge-Case Interrogation:** Empty `frames` or `rules` must yield `[]` cleanly; one frame violating *multiple* rules reports every violation so compound faults aren't masked; `AlertRule` stays `dyn`-compatible (no `Self` returns or unguarded generics).
3. **Plan & Hand-Trace:** Use static generics (`IntoIterator<Item = &'a Frame>`) for the hot loop and dynamic dispatch (`&[Box<dyn AlertRule>]`) strictly at the plugin rule boundary.

| Step | Frame | `MaxThreshold(80)` | `ZeroSensorFault` | Triggered Count |
|---|---|---|---|---|
| 1 | `("cpu", 85)` | `85 > 80` (`true`) | `false` | `1` |
| 2 | `("fan", 0)` | `false` | `0 == 0` (`true`) | `2` |
| 3 | `("mem", 40)` | `false` | `false` | `2` |

4. **Annotated Clean Runnable Rust Code:**

```rust
struct Frame { label: &'static str, value: u32 }

trait AlertRule {
    fn rule_name(&self) -> &'static str;
    fn triggered(&self, frame: &Frame) -> bool;
}

struct MaxThreshold { limit: u32 }
impl AlertRule for MaxThreshold {
    fn rule_name(&self) -> &'static str { "over_limit" }
    fn triggered(&self, frame: &Frame) -> bool { frame.value > self.limit }
}

struct ZeroSensorFault;
impl AlertRule for ZeroSensorFault {
    fn rule_name(&self) -> &'static str { "zero_reading" }
    fn triggered(&self, frame: &Frame) -> bool { frame.value == 0 }
}

fn evaluate<'a, I>(frames: I, rules: &[Box<dyn AlertRule>]) -> Vec<String>
where
    I: IntoIterator<Item = &'a Frame>,
{
    let mut hits = Vec::new();
    for frame in frames {
        for rule in rules {
            if rule.triggered(frame) {
                hits.push(format!("{}:{}={}", frame.label, rule.rule_name(), frame.value));
            }
        }
    }
    hits
}

fn main() {
    let frames = [
        Frame { label: "cpu", value: 85 },
        Frame { label: "fan", value: 0 },
        Frame { label: "mem", value: 40 },
    ];
    let rules: Vec<Box<dyn AlertRule>> = vec![
        Box::new(MaxThreshold { limit: 80 }),
        Box::new(ZeroSensorFault),
    ];
    let alerts = evaluate(&frames, &rules);
    println!("{} -> {:?}", alerts.len(), alerts); // Output: 2 -> ["cpu:over_limit=85", "fan:zero_reading=0"]
}
```

5. **Scientific Debugging Habit:** Isolate complex generic failures with a 1-line compile-time assertion like `fn assert_dyn(_: &dyn AlertRule) {}` — checking one trait property at a time pinpoints the exact offending method instantly.

### 6. Build-It-Yourself Mini-Project Lab

Build a **Pluggable Hardware Telemetry Dashboard** from the editor's Starter Blueprint:

- **Starter Blueprint:** Defines `Telemetry`, implements it for `CpuTemp(u8)` and `GpuTemp(u16)`, and aggregates `total=149 alerts=1` across `[&dyn Telemetry; 2]`.
- **Level 1 · Core:** Add `DiskTemp(u16)` overriding `is_hot()` to `>= 60`, include it in `sensors`, and print each sensor's `label()` and alert status.
- **Level 2 · Edge-Case Armor:** Implement `TryFrom<i32> for CpuTemp` rejecting values outside `0..=255`, and add a `where Self: Sized` generic formatter helper to `Telemetry` without breaking `&dyn Telemetry`.
- **Level 3 · Senior Engineer Upgrade:** Build a closed `enum AnySensor { Cpu(CpuTemp), Gpu(GpuTemp), Disk(DiskTemp) }` implementing `Telemetry`, and compare `size_of::<AnySensor>()` vs `size_of::<&dyn Telemetry>()`.

**Repair exercise**

Restore the array element type so both `&CpuTemp` and `&GpuTemp` coerce cleanly into trait objects.

```rust
trait Telemetry {
    fn label(&self) -> &'static str;
    fn reading(&self) -> u32;
    fn is_hot(&self) -> bool {
        self.reading() >= 80
    }
}

struct CpuTemp(u8);
struct GpuTemp(u16);

impl Telemetry for CpuTemp {
    fn label(&self) -> &'static str { "cpu" }
    fn reading(&self) -> u32 { u32::from(self.0) }
}

impl Telemetry for GpuTemp {
    fn label(&self) -> &'static str { "gpu" }
    fn reading(&self) -> u32 { u32::from(self.0) }
}

fn main() {
    let sensors: [&CpuTemp; 2] = [&CpuTemp(84), &GpuTemp(65)];
    let total: u32 = sensors.iter().map(|s| s.reading()).sum();
    let alerts = sensors.iter().filter(|s| s.is_hot()).count();
    println!("total={total} alerts={alerts}");
}
```

**Expected stdout**

```text
total=149 alerts=1
```'''

CH12_STARTER = r'''use std::fmt;
use std::num::ParseIntError;

#[derive(Debug)]
enum ConfigError {
    BadPort(ParseIntError),
    ZeroPort,
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ConfigError::BadPort(e) => write!(f, "invalid port syntax: {e}"),
            ConfigError::ZeroPort => write!(f, "port 0 is disabled by policy"),
        }
    }
}

impl std::error::Error for ConfigError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            ConfigError::BadPort(e) => Some(e),
            ConfigError::ZeroPort => None,
        }
    }
}

fn read_port(text: &str) -> Result<u16, ConfigError> {
    let port = text.parse::<u16>().map_err(ConfigError::BadPort)?;
    if port == 0 {
        return Err(ConfigError::ZeroPort);
    }
    Ok(port)
}

fn main() {
    let action = match read_port("0") {
        Ok(p) => format!("listen:{p}"),
        Err(ConfigError::BadPort(e)) => format!("retry:{e}"),
        Err(ConfigError::ZeroPort) => String::from("choose another"),
    };
    println!("{action}"); // Output: choose another
}'''

CH12_BROKEN = r'''use std::fmt;
use std::num::ParseIntError;

#[derive(Debug)]
enum ConfigError {
    BadPort(ParseIntError),
    ZeroPort,
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ConfigError::BadPort(e) => write!(f, "invalid port syntax: {e}"),
            ConfigError::ZeroPort => write!(f, "port 0 is disabled by policy"),
        }
    }
}

impl std::error::Error for ConfigError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            ConfigError::BadPort(e) => Some(e),
            ConfigError::ZeroPort => None,
        }
    }
}

fn read_port(text: &str) -> Result<u16, ConfigError> {
    let port = text.parse::<u16>()?;
    if port == 0 {
        return Err(ConfigError::ZeroPort);
    }
    Ok(port)
}

fn main() {
    let action = match read_port("0") {
        Ok(p) => format!("listen:{p}"),
        Err(ConfigError::BadPort(e)) => format!("retry:{e}"),
        Err(ConfigError::ZeroPort) => String::from("choose another"),
    };
    println!("{action}");
}'''

CH12_BODY = r'''## Recoverable errors and propagation

Build a configuration reader that distinguishes malformed text from an out-of-policy value. Decide where to attach context and where to recover.

### 1. The Big Picture & Mental Model (From Zero)

Imagine running an air-traffic control tower. Two completely different failures can happen:

1. **Expected, recoverable failure:** A pilot submits a flight plan with a typo. You do **not** evacuate the tower — you hand back a stamped refusal slip explaining *why* so the pilot can fix and resubmit.
2. **Unrecoverable violated assumption (bug):** Radar reports an impossible memory corruption or out-of-bounds index. Continuing would cause disaster, so you pull the emergency stop immediately.

Python, Java, and C++ blur these with **exceptions** — hidden trapdoors that silently teleport execution up the call stack, hiding failure modes from function signatures and leaving shared state half-updated. Rust draws a bright line:
- **Recoverable errors use `Result<T, E>`** — an ordinary stack `enum` (`Ok(T)` or `Err(E)`) right in the return type, marked `#[must_use]` so callers can never silently forget failure.
- **Unrecoverable bugs use `panic!`** — unwinding the thread stack (or aborting under `panic = "abort"`).

Think of `Result<T, E>` as a two-pocket receipt: either the left pocket holds your valid value, or the right holds a structured diagnostic. The **`?` operator** is a polite conveyor switch: *"If `Ok(v)`, unwrap `v` and continue; if `Err(e)`, convert `e` via `From::from` and return `Err(...)` immediately."*

### 2. Under the Hood: Memory Layout, Dispatch & Runtime Mechanics

> **ELI5 → Deep Bridge (Under the Hood)**
>
> **Like you're 5:** A `Result` is a simple two-sided coin box sitting right on your desk — a 1-byte sticker says "prize (`Ok`)" or "error slip (`Err`)," with zero secret escape chutes or heap trips required. The `?` shortcut is just a quick helper that pulls out the prize if it's there, or translates the error slip into your department's form and hands it right back up the hallway.
>
> - **Two-sided box right on your desk** → **Stack `enum` `Result<T, E>` (No Exception Table)**: Occupies a 1-byte tag plus `max(size(T), size(E))` bytes on the stack (or shrinks via niche optimization, like 2B `Result<NonZeroU16, ()>`), with zero heap allocation unless `E` allocates.
> - **Quick helper that unwraps or translates & returns** → **`?` Operator Desugaring (`From::from`)**: `expr?` expands to a `match` that extracts `Ok(val)` or executes `return Err(From::from(err))` immediately.
> - **Re-stamping the error slip before forwarding** → **`.map_err(ConfigError::BadPort)?`**: Converts a low-level `ParseIntError` into your domain error variant so syntax failures stay distinct from policy rejections like `ZeroPort`.

Because `Result<T, E>` is a normal Rust `enum`, there is **no runtime exception table** and **no heap allocation** unless `E` itself allocates.

#### Memory Layout & Exact `?` Desugaring

```text
Result<u16, ConfigError> ON THE STACK:
  +---------------+-----------------------------------------+
  | Tag (1 byte)  | Payload union (max(size(u16), size(E))) |
  +---------------+-----------------------------------------+
  | 0 = Ok        | [ u16 port ][ unused padding ]          |
  | 1 = Err       | [ ConfigError discriminant + payload ]  |
  +---------------+-----------------------------------------+
  (Niche bonus: Result<NonZeroU16, ()> is ONLY 2 bytes — 0x0000 encodes Err!)

BEFORE (? syntax):                     AFTER (compiler desugaring):
  let port = text.parse::<u16>()?;       let port = match text.parse::<u16>() {
  Ok(u32::from(port) + 1)                    Ok(val)  => val,
                                             Err(err) => return Err(From::from(err)),
                                         };
                                         Ok(u32::from(port) + 1)
```

That `From::from(err)` step lets a function returning `Result<Config, AppError>` propagate `io::Error` and `ParseIntError` seamlessly whenever `AppError` implements `From` for them (or you translate explicitly via `.map_err(...)`).

#### Line-by-Line Hand-Trace Table (`read_port("0")` vs. `read_port("99999")`)

| Step | Input | Expression | Stack Result | Why |
|---|---|---|---|---|
| 1 | `"0"` | `"0".parse::<u16>()` | `Ok(0u16)` | Valid unsigned 16-bit decimal syntax. |
| 2 | `"0"` | `.map_err(ConfigError::BadPort)?` | Extracts `0u16`, continues | `map_err` skips its closure on `Ok`; `?` unwraps `0`. |
| 3 | `"0"` | `if port == 0 { return Err(ZeroPort); }` | Returns `Err(ZeroPort)` | Syntax succeeded, domain policy rejected `0`. |
| 4 | `"99999"` | `"99999".parse::<u16>()` | `Err(PosOverflow)` | `99999 > 65535` overflows `u16`. |
| 5 | `"99999"` | `.map_err(ConfigError::BadPort)?` | **Early return** `Err(BadPort)` | Policy check never runs; caller gets typed parse error. |

### 3. Progressive Code Walkthroughs (Foundation → Subtle Twist → Production)

#### Walkthrough 1 (Foundation): Non-Consuming Inspection with `as_ref()`

Matching an owned `Result<u16, String>` directly moves out the `String`. Calling `.as_ref()` turns `&Result<T, E>` into `Result<&T, &E>` so you can inspect the error cleanly, end the borrow, and still move `attempt` into `.unwrap_or(8080)`.

```rust
fn parse_port(input: &str) -> Result<u16, String> {
    input.parse::<u16>().map_err(|e| format!("bad port '{input}': {e}"))
}

fn main() {
    let attempt = parse_port("not_a_number");

    // Borrow inside a tight expression so the borrow ends before unwrap_or moves `attempt`:
    let preview = match attempt.as_ref() {
        Ok(_) => String::from("ok"),
        Err(reason) => reason[..8].to_owned(),
    };
    let fallback = attempt.unwrap_or(8080);
    println!("preview={preview} fallback={fallback}"); // Output: preview=bad port fallback=8080
}
```

**Try This Experiment:** Remove `.as_ref()` and observe why `attempt.unwrap_or(8080)` fails due to partial move of the `Err(String)` payload.

#### Walkthrough 2 (Subtle Twist): Railway Combinators (`map`, `map_err`, `and_then`)

Picture two parallel tracks — the **Ok track** and the **Err track**. `.map(f)` edits only `Ok`; `.map_err(f)` edits only `Err`; `.and_then(f)` chains a second *fallible* step (`T -> Result<U, E>`) without nesting `Result<Result<U, E>, E>`.

```rust
fn validate_port(raw: &str) -> Result<u16, &'static str> {
    raw.trim()
        .parse::<u16>()
        .map_err(|_| "syntax_error")
        .and_then(|port| match port {
            0 => Err("zero_disabled"),
            1..=1023 => Err("privileged_port"),
            valid => Ok(valid),
        })
}

fn main() {
    let cases = [" 443 ", "0", "abc", "8080"];
    let results: Vec<_> = cases.iter().map(|c| validate_port(c)).collect();
    println!("{results:?}"); // Output: [Err("privileged_port"), Err("zero_disabled"), Err("syntax_error"), Ok(8080)]
}
```

**Try This Experiment:** Replace `.and_then(...)` with `.map(...)` and inspect the nested `Result<Result<u16, &str>, &str>` type in the compiler error.

#### Walkthrough 3 (Production): `Display` + `Error::source()` Chains + `From`

Idiomatic library errors implement `Debug`, `Display`, `std::error::Error` (exposing wrapped causes via `source()`), and `From<Inner>` when unambiguous so `?` propagates cleanly while preserving the full causal chain.

```rust
use std::error::Error;
use std::fmt;
use std::num::ParseIntError;

#[derive(Debug)]
enum EndpointError {
    MissingColon,
    InvalidPort(ParseIntError),
    ZeroPort,
}

impl fmt::Display for EndpointError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            EndpointError::MissingColon => write!(f, "endpoint must contain 'host:port'"),
            EndpointError::InvalidPort(_) => write!(f, "endpoint port is not a valid u16"),
            EndpointError::ZeroPort => write!(f, "endpoint port cannot be 0"),
        }
    }
}

impl Error for EndpointError {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        match self {
            EndpointError::InvalidPort(err) => Some(err),
            _ => None,
        }
    }
}

impl From<ParseIntError> for EndpointError {
    fn from(err: ParseIntError) -> Self { EndpointError::InvalidPort(err) }
}

fn parse_endpoint(raw: &str) -> Result<(&str, u16), EndpointError> {
    let (host, port_str) = raw.split_once(':').ok_or(EndpointError::MissingColon)?;
    let port: u16 = port_str.parse()?; // Uses From<ParseIntError> automatically!
    if port == 0 { return Err(EndpointError::ZeroPort); }
    Ok((host, port))
}

fn format_chain(err: &dyn Error) -> String {
    let mut out = err.to_string();
    let mut cur = err.source();
    while let Some(cause) = cur {
        out.push_str(" -> caused by: ");
        out.push_str(&cause.to_string());
        cur = cause.source();
    }
    out
}

fn main() {
    let err = parse_endpoint("db.local:99999").unwrap_err();
    println!("{}", format_chain(&err)); // Output: endpoint port is not a valid u16 -> caused by: number too large to fit in target type
}
```

**Try This Experiment:** Call `parse_endpoint("db.local:5432")` and `parse_endpoint("no-colon")` and observe how callers match typed variants without parsing strings.

### 4. Side-by-Side Comparisons & Famous Traps

| Strategy | Return Type | Caller Matches Variants? | Overhead | Best Use Case |
|---|---|---|---|---|
| `Option<T>` | `Option<T>` | Absence only | Stack enum (niche opt) | Lookups where "missing" needs no reason. |
| Typed `enum` `Result` | `Result<T, MyErr>` | **Yes** (exhaustive) | Zero heap alloc | Libraries, parsers, protocols with structured recovery. |
| `Box<dyn Error>` | `Result<T, Box<dyn Error>>` | Downcast only | 1 heap alloc on `Err` | CLIs, prototypes, top-level `main()` boundary. |
| `.expect("invariant")` | `T` (or panics) | No | Panic on bug | Proven internal invariants where failure = programmer bug. |
| `.unwrap()` | `T` (or panics) | No | Minimal | Tests ONLY — never on untrusted input! |

> **Famous Trap + Official Fix**
>
> **The Trap:** Using `.unwrap()` on external input, OR applying `?` without a matching `From` implementation:
>
> ```text
> fn load_port(s: &str) -> Result<u16, ConfigError> {
>     let port = s.parse::<u16>()?;
>     // COMPILE ERROR: `?` couldn't convert `ParseIntError` to `ConfigError`
>     Ok(port)
> }
> ```
>
> **Why it happens:** Rust refuses to guess how an unrelated error converts into `ConfigError`, and silencing it with `.unwrap()` converts a user typo into a production crash.
>
> **Official Fix:** Use `.map_err(ConfigError::BadPort)?` when multiple parse calls need distinct field variants, or implement `From<ParseIntError>` when every parse failure maps to one variant.

### 5. How a Principal Engineer Thinks · Logic & Critical-Thinking Blueprint

> **ELI5 → Deep Bridge (Engineering Logic & Invariant)**
>
> **Like you're 5:** When checking a 3-part passport (`host:port:timeout_ms`), make sure there isn't a sneaky 4th piece stapled onto the end, verify every field sits inside legal limits, and label *which* number was misread so the traveler knows exactly which box to fix.
>
> - **Simple Rule** → **Engineering Invariant**: Require strictly 3 colon-separated fields (`parts.next().is_none()`), reject blank hosts and out-of-range ports (`< 1024`) or timeouts (`0` / `> 60_000`), and map parse errors explicitly to `BadPort` vs `BadTimeout` via `.map_err`.
> - **What Breaks First** → **Real Failure Mode**: Omitting the 4th-field check silently ignores trailing garbage (`"api:8080:500:extra"`), and relying on one blanket `From<ParseIntError>` loses *which* field failed to parse.

**Systems Problem:** Build a **Strict Service Spec Parser** for `"host:port:timeout_ms"` returning `Result<ServiceSpec, SpecError>`.

1. **Contract & Invariant:** A valid `ServiceSpec` guarantees non-empty `host`, `1024 <= port <= 65535`, and `1 <= timeout_ms <= 60_000`. Downstream code never re-validates.
2. **Edge-Case Interrogation:** Reject extra trailing fields (`"a:8080:500:extra"`) by checking `parts.next().is_none()`; trim whitespace-only hosts; use `.map_err(BadPort)` vs `.map_err(BadTimeout)` because BOTH fields fail with `ParseIntError` and a single `From` would lose *which* field failed!
3. **Plan & Hand-Trace:** Pull 3 fields + verify 4th is `None`, check host, parse & range-check `port`, parse & range-check `timeout_ms`.

| Step | Input | Check | Outcome |
|---|---|---|---|
| 1 | `"api:8080:2500"` | All 3 fields valid & in range | `Ok(ServiceSpec)` |
| 2 | `"api:8080:2500:x"` | 4th field present | `Err(FieldCount)` |
| 3 | `"api:8080:oops"` | `timeout_s.parse::<u32>()` fails | `Err(BadTimeout(..))` |
| 4 | `"api:80:1000"` | `port < 1024` | `Err(PortOutOfRange(80))` |

4. **Annotated Clean Runnable Rust Code:**

```rust
use std::num::ParseIntError;

#[derive(Debug, PartialEq)]
struct ServiceSpec { host: String, port: u16, timeout_ms: u32 }

#[derive(Debug, PartialEq)]
enum SpecError {
    FieldCount,
    EmptyHost,
    BadPort(ParseIntError),
    PortOutOfRange(u16),
    BadTimeout(ParseIntError),
    TimeoutOutOfRange(u32),
}

fn parse_spec(line: &str) -> Result<ServiceSpec, SpecError> {
    let mut parts = line.split(':');
    let host = parts.next().ok_or(SpecError::FieldCount)?.trim();
    let port_s = parts.next().ok_or(SpecError::FieldCount)?.trim();
    let timeout_s = parts.next().ok_or(SpecError::FieldCount)?.trim();
    if parts.next().is_some() { return Err(SpecError::FieldCount); }
    if host.is_empty() { return Err(SpecError::EmptyHost); }

    let port = port_s.parse::<u16>().map_err(SpecError::BadPort)?;
    if port < 1024 { return Err(SpecError::PortOutOfRange(port)); }

    let timeout_ms = timeout_s.parse::<u32>().map_err(SpecError::BadTimeout)?;
    if timeout_ms == 0 || timeout_ms > 60_000 {
        return Err(SpecError::TimeoutOutOfRange(timeout_ms));
    }
    Ok(ServiceSpec { host: host.to_owned(), port, timeout_ms })
}

fn main() {
    assert_eq!(parse_spec("api:8080:500:extra"), Err(SpecError::FieldCount));
    assert_eq!(parse_spec("   :8080:500"), Err(SpecError::EmptyHost));
    assert_eq!(parse_spec("api:80:500"), Err(SpecError::PortOutOfRange(80)));
    assert!(matches!(parse_spec("api:8080:oops"), Err(SpecError::BadTimeout(_))));
    let ok = parse_spec("api:8080:2500").expect("valid fixture");
    println!("{} {} {}", ok.host, ok.port, ok.timeout_ms); // Output: api 8080 2500
}
```

5. **Scientific Debugging Habit:** Write unit assertions covering **every `Err` variant** before the happy path — using `matches!(res, Err(SpecError::BadTimeout(_)))` to assert variants cleanly even when inner std errors aren't directly constructible.

### 6. Build-It-Yourself Mini-Project Lab

Build a **Structured Configuration Reader** from the editor's Starter Blueprint:

- **Starter Blueprint:** Implements `ConfigError` (`Display` + `Error::source()`), rejects port `0`, and selects `choose another`.
- **Level 1 · Core:** Add `ReservedPort(u16)` for `1..=1023`, update `Display`, `Error::source()`, and `read_port`, and verify `"0"`, `"80"`, `"abc"`, and `"8080"`.
- **Level 2 · Edge-Case Armor:** Parse `&[&str]` lines into `(Vec<u16>, Vec<(usize, ConfigError)>)` so bad lines accumulate with 1-based line numbers instead of aborting the file.
- **Level 3 · Senior Engineer Upgrade:** Wrap `ConfigError` inside `BootError::Config { file: String, source: ConfigError }` implementing `Error::source()`, and walk the 3-level error chain (`BootError -> ConfigError -> ParseIntError`).

**Repair exercise**

Wrap the parser error in `ConfigError::BadPort` before propagating with `?`.

```rust
use std::fmt;
use std::num::ParseIntError;

#[derive(Debug)]
enum ConfigError {
    BadPort(ParseIntError),
    ZeroPort,
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ConfigError::BadPort(e) => write!(f, "invalid port syntax: {e}"),
            ConfigError::ZeroPort => write!(f, "port 0 is disabled by policy"),
        }
    }
}

impl std::error::Error for ConfigError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            ConfigError::BadPort(e) => Some(e),
            ConfigError::ZeroPort => None,
        }
    }
}

fn read_port(text: &str) -> Result<u16, ConfigError> {
    let port = text.parse::<u16>()?;
    if port == 0 {
        return Err(ConfigError::ZeroPort);
    }
    Ok(port)
}

fn main() {
    let action = match read_port("0") {
        Ok(p) => format!("listen:{p}"),
        Err(ConfigError::BadPort(e)) => format!("retry:{e}"),
        Err(ConfigError::ZeroPort) => String::from("choose another"),
    };
    println!("{action}");
}
```

**Expected stdout**

```text
choose another
```'''


def lessons():
    return [
        {
            "id": "rs-11-traits-generics",
            "order": 31,
            "language": "rust",
            "module": 11,
            "phase": 2,
            "phase_title": "Phase 2 · Traits, Errors & Iterators",
            "day": 2,
            "sprint_minutes": 45,
            "title": "M11 · Traits, bounds and dispatch",
            "summary": "Design a meter interface. Follow one reading from its concrete representation through a generic algorithm and into a mixed dashboard.",
            "body_md": CH11_BODY,
            "builtins": [
                {"name": "default method", "signature": "fn is_hot(&self) -> bool { self.reading() >= 80 }", "summary": "Provide a reusable trait body that implementors may keep or override."},
                {"name": "trait bound", "signature": "fn larger<T: Ord>(a: T, b: T) -> T", "summary": "Constrain a generic type parameter; compiled via static monomorphization."},
                {"name": "associated type", "signature": "type Reading: Display;", "summary": "Let each trait implementation select one canonical output type (projected as S::Reading)."},
                {"name": "impl Trait", "signature": "fn show(x: impl Display) -> impl Iterator<Item = u8>", "summary": "Static dispatch shorthand in argument position; single hidden concrete type in return position."},
                {"name": "dyn Trait", "signature": "&dyn Telemetry / Box<dyn Telemetry>", "summary": "Trait object fat pointer (data_ptr + vtable_ptr) enabling heterogeneous runtime dispatch."},
                {"name": "Self: Sized", "signature": "fn scaled<F>(&self, f: F) where Self: Sized", "summary": "Opt a generic helper method out of the vtable so the trait stays dyn-compatible."},
                {"name": "From / Into", "signature": "impl From<u8> for u16", "summary": "Infallible value conversion; implementing From automatically grants reciprocal Into."},
                {"name": "TryFrom", "signature": "u8::try_from(300u16) -> Result<u8, TryFromIntError>", "summary": "Fallible conversion for narrowing or validated transformations."},
            ],
            "starter": CH11_STARTER,
            "quiz": [
                {
                    "id": "rs-m11-q1",
                    "kind": "predict",
                    "question": "What does the telemetry dashboard starter print to stdout?",
                    "code": CH11_STARTER.replace(" // Output: total=149 alerts=1", ""),
                    "options": ["total=84 alerts=0", "total=149 alerts=1", "total=149 alerts=2", "total=65 alerts=1"],
                    "answer": 1,
                    "explanation": "Both vtable calls yield u32 readings (84 + 65 = 149); only CpuTemp(84) satisfies >= 80, so alerts=1.",
                },
                {
                    "id": "rs-m11-q2",
                    "kind": "bug",
                    "question": "Why does `[&CpuTemp; 2] = [&CpuTemp(84), &GpuTemp(65)]` fail to compile?",
                    "code": CH11_BROKEN,
                    "options": [
                        "Arrays in Rust cannot hold references",
                        "Telemetry requires Copy on implementors",
                        "An &CpuTemp slot cannot store &GpuTemp without coercing to &dyn Telemetry",
                        "GpuTemp(65) overflows u32",
                    ],
                    "answer": 2,
                    "explanation": "Rust arrays are homogeneous: both elements must share one type. Coercing to &dyn Telemetry erases the concrete types behind uniform 16-byte fat pointers.",
                },
                {
                    "id": "rs-m11-q3",
                    "kind": "concept",
                    "question": "Who chooses the concrete hidden type in a return-position `-> impl Trait` signature?",
                    "code": "",
                    "options": [
                        "The function author (all return paths must produce one concrete type)",
                        "Each caller via turbofish syntax",
                        "The runtime vtable allocator",
                        "The operating system loader",
                    ],
                    "answer": 0,
                    "explanation": "Return-position `impl Trait` is opaque static dispatch: the callee picks one single concrete type, and callers rely only on the stated trait bounds.",
                },
                {
                    "id": "rs-m11-q4",
                    "kind": "concept",
                    "question": "Why does adding a generic method `fn tag<U>(&self, u: U)` prevent creating `&dyn MyTrait` unless gated by `where Self: Sized`?",
                    "code": "",
                    "options": [
                        "Trait objects cannot borrow &self",
                        "A fixed static vtable cannot hold infinitely many monomorphized slots for every possible U",
                        "Generics always require heap allocation",
                        "Rust forbids methods with parameters inside traits",
                    ],
                    "answer": 1,
                    "explanation": "Each concrete type's vtable is generated as a fixed table of function pointers at compile time; an unconstrained generic method has unbounded instantiations.",
                },
                {
                    "id": "rs-m11-q5",
                    "kind": "concept",
                    "question": "What automatic guarantee follows from implementing `From<RawByte> for u16`?",
                    "code": "",
                    "options": [
                        "u16 automatically implements Copy",
                        "RawByte automatically implements TryFrom<u16>",
                        "u16 automatically implements Into<RawByte>",
                        "RawByte automatically implements Into<u16>",
                    ],
                    "answer": 3,
                    "explanation": "The standard library provides a blanket impl: for any T and U where U: From<T>, T automatically implements Into<U>.",
                },
            ],
            "syntax_drill": {
                "prompt": "Restore the array element type so both &CpuTemp and &GpuTemp coerce cleanly into trait objects.",
                "broken_code": CH11_BROKEN,
                "expected_stdout": "total=149 alerts=1",
            },
        },
        {
            "id": "rs-12-errors-result",
            "order": 32,
            "language": "rust",
            "module": 12,
            "phase": 2,
            "phase_title": "Phase 2 · Traits, Errors & Iterators",
            "day": 2,
            "sprint_minutes": 45,
            "title": "M12 · Recoverable errors and propagation",
            "summary": "Build a configuration reader that distinguishes malformed text from an out-of-policy value. Decide where to attach context and where to recover.",
            "body_md": CH12_BODY,
            "builtins": [
                {"name": "Result<T, E>", "signature": "enum Result<T, E> { Ok(T), Err(E) }", "summary": "Represent an operation that can either succeed with T or fail recoverably with E."},
                {"name": "? operator", "signature": "let port = text.parse::<u16>()?;", "summary": "Extract Ok(v) or convert Err(e) via From::from and return early from the function."},
                {"name": "map / map_err", "signature": "res.map(f) / res.map_err(g)", "summary": "Transform only the active Ok or Err payload while passing the opposite variant through."},
                {"name": "and_then", "signature": "res.and_then(|v| check(v))", "summary": "Chain a second Result-returning operation without producing nested Result<Result<..>>."},
                {"name": "as_ref", "signature": "res.as_ref() -> Result<&T, &E>", "summary": "Borrow the inner Ok or Err value without moving out of the original Result."},
                {"name": "ok_or / ok_or_else", "signature": "opt.ok_or(MyErr::Missing)", "summary": "Convert Option<T> into Result<T, E> (use ok_or_else to compute expensive errors lazily)."},
                {"name": "Error::source", "signature": "fn source(&self) -> Option<&(dyn Error + 'static)>", "summary": "Expose the lower-level underlying cause so callers can walk the full error chain."},
                {"name": "expect", "signature": "res.expect(\"invariant reason\")", "summary": "Panic with an explicit invariant message; reserve for bugs, never untrusted input."},
            ],
            "starter": CH12_STARTER,
            "quiz": [
                {
                    "id": "rs-m12-q1",
                    "kind": "predict",
                    "question": "Which string does the configuration reader starter print to stdout?",
                    "code": CH12_STARTER.replace(" // Output: choose another", ""),
                    "options": ["listen:0", "retry:invalid digit", "choose another", "port 0 is disabled by policy"],
                    "answer": 2,
                    "explanation": "\"0\" parses successfully into 0u16, then trips `if port == 0`, returning Err(ConfigError::ZeroPort), which matches to \"choose another\".",
                },
                {
                    "id": "rs-m12-q2",
                    "kind": "bug",
                    "question": "Why does `let port = text.parse::<u16>()?;` fail to compile in the broken code?",
                    "code": CH12_BROKEN,
                    "options": [
                        "ConfigError does not implement From<ParseIntError>, and no map_err translates it",
                        "u16 cannot parse the literal \"0\"",
                        "The ? operator cannot be used inside functions returning Result",
                        "ConfigError must derive Copy to be returned",
                    ],
                    "answer": 0,
                    "explanation": "The ? operator calls From::from on the error type. Without From<ParseIntError> or an explicit .map_err(ConfigError::BadPort), rustc rejects the mismatched error types.",
                },
                {
                    "id": "rs-m12-q3",
                    "kind": "concept",
                    "question": "What happens if you pass a Result-returning closure `|p| check_port(p)` to `.map(...)` instead of `.and_then(...)`?",
                    "code": "",
                    "options": [
                        "It panics whenever the input is Err",
                        "It flattens both errors automatically",
                        "It skips the closure even on Ok",
                        "It produces a nested Result<Result<T, E>, E>",
                    ],
                    "answer": 3,
                    "explanation": "map wraps whatever the closure returns inside Ok(...). Use and_then (monadic flat-map) to chain fallible steps at a single Result layer.",
                },
                {
                    "id": "rs-m12-q4",
                    "kind": "concept",
                    "question": "When is `.map_err(Variant)` preferable to implementing `From<ParseIntError>` on your custom error enum?",
                    "code": "",
                    "options": [
                        "When two different parse calls in the same function represent distinct domain fields (e.g., BadPort vs BadTimeout)",
                        "Whenever you want to trigger a stack panic",
                        "When the function returns () instead of Result",
                        "Because From allocates on the heap while map_err does not",
                    ],
                    "answer": 0,
                    "explanation": "A type can have only one From<ParseIntError> implementation; map_err lets each call site preserve which exact field failed.",
                },
                {
                    "id": "rs-m12-q5",
                    "kind": "concept",
                    "question": "When is `.expect(\"...\")` considered idiomatic in production Rust code?",
                    "code": "",
                    "options": [
                        "On every network socket read",
                        "When asserting a proven internal invariant whose violation proves a programmer bug",
                        "Whenever parsing user-supplied CLI arguments",
                        "As a faster substitute for the ? operator",
                    ],
                    "answer": 1,
                    "explanation": "Panics signal violated program invariants (bugs). Recoverable external failures should return Result so callers can retry, fall back, or report cleanly.",
                },
            ],
            "syntax_drill": {
                "prompt": "Wrap the parser error in ConfigError::BadPort before propagating with ?.",
                "broken_code": CH12_BROKEN,
                "expected_stdout": "choose another",
            },
        },
    ]
