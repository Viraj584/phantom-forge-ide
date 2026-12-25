"""Rust 2021 bootcamp and ownership chapters."""


def _chapter(number, slug, title, summary, sections, reference, trap, drill, questions):
    phase = int(number > 4)
    key = f"rs-{number:02}-{slug}"
    body = [f"## {title}", "", summary, ""]
    for index, (heading, intro, trace, code, explanation, experiment) in enumerate(sections, 1):
        body.extend([
            f"### {index}. {heading}", "",
            intro, "",
            "**Trace the values**", "", "```text",
            *trace.split("\n"), "```", "",
            "```rust", code, "```", "",
            explanation, "",
            f"**Try it.** {experiment}", "",
        ])
        if index == 2:
            body.extend(["> **Famous Trap + Official Fix**", ">", f"> {trap}", ""])

    body.extend(["**Quick reference**", "", "| Name | Syntax | Meaning |", "|---|---|---|"])
    builtins = []
    for name, signature, meaning in reference:
        builtins.append(dict(name=name, signature=signature, summary=meaning))
        row = [cell.replace("|", r"\|") for cell in (name, signature, meaning)]
        body.append(f"| `{row[0]}` | `{row[1]}` | {row[2]} |")

    prompt, before, after = drill
    starter = sections[-1][3]
    broken = starter.replace(before, after, 1)
    output = starter.split("// Output: ")[1].splitlines()[0]
    broken = broken.replace(f" // Output: {output}", "")
    body.extend(["", "**Repair lab**", "", prompt, "", "```rust", broken, "```", "",
                 "**Expected stdout**", "", "```text", output, "```"])
    quiz = []
    for i, (question, correct, b, c, d, reason) in enumerate(questions, 1):
        options = [b, c, d]
        answer = (number + i * (1 if number % 2 else 3)) % 4
        options.insert(answer, correct)
        quiz.append(dict(id=f"rs-m{number:02}-q{i}", kind="concept", question=question,
                         code="", options=options, answer=answer, explanation=reason))
    return dict(
        id=key, order=20 + number, language="rust", module=number, phase=phase,
        phase_title=("Phase 1 · Ownership, Memory & Core Types" if phase
                     else "Phase 0 · Complete Syntax Bootcamp"),
        day=1 + int(number >= 8), sprint_minutes=40 if phase else 30,
        title=f"M{number} · {title}", summary=summary, body_md="\n".join(body),
        builtins=builtins, starter=starter, quiz=quiz,
        syntax_drill=dict(prompt=prompt, broken_code=broken, expected_stdout=output),
    )


def lessons():
    return [
        _chapter(1, "syntax-bindings", "Bindings, shadowing and scalar types",
            "Build a sensor readout from typed literals. Track which names can change and where each value comes from.",
            [
                ("Read a program from line one",
                 "Save this as `main.rs`. Compile with `rustc --edition=2021 main.rs` and run the resulting executable. The empty parentheses declare zero inputs. Braces enclose the entry point.",
                 """main()
  +-- base  [40]  fixed
  +-- count [40] -> [42]
  +-- stdout <----- count""",
                 """fn main() {
    let base: i32 = 40;
    let mut count = base;
    count += 2;
    println!("{count}"); // Output: 42
}""",
                 "Read `let name: Type = expression;` from right to left. Rust infers count from base. The exclamation mark calls a macro and the braces capture a name for display.",
                 "Remove `mut`. Locate the second write in the diagnostic. Restore it and print both names to verify that base stays 40."),
                ("Choose a representation",
                 "Signed widths are `i8`, `i16`, `i32`, `i64`, `i128`. Replace i with u for unsigned integers. An unsigned N-bit value spans zero through 2^N − 1. Signed values span −2^(N−1) through 2^(N−1) − 1.",
                 """0xff_u8  [11111111] = 255
-1_i8    [11111111] = -1
index    [usize]     pointer width
ratio    [f64]       binary float""",
                 """fn main() {
    let mask = 0xff_u8;
    let index = 1_000usize;
    let ratio = 1.5f64;
    let ready: bool = mask > 0;
    let unit: char = 'λ';
    println!("{index} {ratio} {ready} {unit}"); // Output: 1000 1.5 true λ
}""",
                 "Unconstrained numbers usually default to `i32` and `f64`. Use `f32` for single precision, `usize` for slice indices and `isize` for signed pointer-sized counts. A char stores one Unicode scalar in four bytes. A bool holds true or false.",
                 "Replace the hex literal with `0b1111_1111u8` and then `0o377u8`. Print mask each time. Separators do not affect the value."),
                ("Shadow a name across a boundary",
                 "A second let introduces a fresh binding. Its initializer can read the previous binding. This lets a name follow one idea through different representations.",
                 """outer raw -> '007' (three bytes)
  inner raw -> 3 (usize)
  end inner scope
outer raw -> '007'""",
                 """fn main() {
    let raw = "007";
    {
        let raw = raw.len();
        assert_eq!(raw, 3);
    }
    println!("{raw}"); // Output: 007
}""",
                 "The assertion compares a byte length with a number and panics on mismatch. Outside the braces the original string is visible again. Reassignment would require both values to have the same type.",
                 "Move the second let and assertion outside the inner braces. Predict which binding reaches the print."),
                ("Separate a value from a shared location",
                 "A const item gives a compile-time value at each use. A static item supplies a single storage location for the program. Both require explicit types and constant initializers here.",
                 """LIMIT = 10 * 2
static SENSOR -> [7]
main reading  -> [19]
19 < 20       -> true""",
                 """const LIMIT: u16 = 10 * 2;
static SENSOR: u8 = 7;

fn main() {
    let reading = 19u16;
    let safe = reading < LIMIT;
    println!("{SENSOR} {safe}"); // Output: 7 true
}""",
                 "The suffix pins reading to the comparison type. An immutable static can be read by multiple threads when its type supports sharing. For shared changing counters use an atomic or a lock.",
                 "Change reading to 20. Decide whether the alarm policy should include the boundary before editing the comparison."),
            ],
            [("let", "let x = 1;", "Bind once by default."), ("mut", "let mut n = 0;", "Permit subsequent writes."),
             ("const", "const N: u8 = 8;", "Name a compile-time value."), ("static", "static ID: u16 = 4;", "Provide stable storage."),
             ("char", "'é'", "Represent one scalar."), ("usize", "3usize", "Type an index.")],
            "Writing `let mut x = 1u8;` still gives x a fixed type. To widen before addition use `let x = u16::from(x);` and compute with the new binding.",
            ("Restore the missing type on LIMIT so it matches reading.", "LIMIT: u16", "LIMIT"),
            [
                ("Which binding permits x += 1?", "let mut x = 0;", "let x = 0;", "const x: i32 = 0;", "let x = false;", "Compound assignment writes back to x."),
                ("What type does 12u128 have?", "u128", "i128", "usize", "i32", "The suffix fixes width and signedness."),
                ("Which item provides a single stored byte?", "static B: u8 = 3;", "const B: u8 = 3;", "type B = u8;", "let B = 3i64;", "The static defines one allocation."),
                ("How many bytes does a Rust char occupy?", "4", "1", "2", "It depends on UTF-8", "A char has fixed width even when its UTF-8 encoding varies."),
                ("What lets x change from text to its length?", "A second let", "mut alone", "Removing the suffix", "Making x static", "Shadowing creates a new binding with its own inferred type."),
            ]),
        _chapter(2, "syntax-expressions", "Expressions, blocks and overflow policies",
            "Compute a packet size and decide how the program should behave when a counter runs out of bits.",
            [
                ("Find the value of a block",
                 "A statement performs an action such as introducing a binding. An expression produces a value. A block can contain several statements followed by a final expression.",
                 """total = {
  payload -> 8
  header  -> 2
  tail    -> 10
} -> total""",
                 """fn main() {
    let total = {
        let payload = 8;
        let header = 2;
        payload + header
    };
    println!("{total}"); // Output: 10
}""",
                 "The inner sum supplies the block value. The semicolon after the closing brace finishes the outer let statement. The two inner names leave scope at the brace.",
                 "Try printing payload after the brace. Move the print inside the block before the sum and explain why that works."),
                ("Recognize unit",
                 "A trailing semicolon can turn a value expression into a statement that discards the result. A block that reaches its end without a tail expression evaluates to the unit value `()`.",
                 """before  n = 4
write   n += 1 -> ()
block   no tail -> ()
after   n = 5""",
                 """fn main() {
    let mut n = 4;
    let result = {
        n += 1;
    };
    println!("{result:?} {n}"); // Output: () 5
}""",
                 "The write persists even though the block yields unit. Debug formatting with `:?` makes unit visible. Assignment itself also produces unit, so chaining assignments like numeric expressions fails.",
                 "Put n on a fresh line after the write without punctuation. Which of the two printed fields changes?"),
                ("Group operators deliberately",
                 "Multiplication, division and remainder bind more tightly than addition. Integer division truncates toward zero. Use parentheses to make bit masks and comparisons easy to scan.",
                 """flags    1010
mask     0010
AND      0010 -> enabled
size     7 / 2 -> 3""",
                 """fn main() {
    let flags = 0b1010u8;
    let enabled = (flags & (1 << 1)) != 0;
    let parts = 2;
    let fits = parts > 0 && 7 / parts <= 3;
    println!("{enabled} {fits} {}", -7 % parts); // Output: true true -1
}""",
                 "Bitwise AND keeps common bits. OR combines bits, XOR toggles selected bits and `!` inverts them. Logical `&&` skips the right side on false and `||` skips it on true. The separate remainder still needs a nonzero divisor.",
                 "Shift the mask by two places instead of one. Trace the selected bit. Replace the remainder with `-7 / parts` to test truncation."),
                ("Give overflow a meaning",
                 "A byte counter reaches 255. A circular sequence needs wraparound, a meter might clamp, and a validated length should report failure. Choose the operation from the requirement.",
                 """250 + 10 -> 260
  wrapping   -> 4
  checked    -> None
  saturating -> 255""",
                 """fn main() {
    let n = 250u8;
    let ring = n.wrapping_add(10);
    let size = n.checked_add(10);
    let meter = n.saturating_add(10);
    println!("{ring} {size:?} {meter}"); // Output: 4 None 255
}""",
                 "Ordinary runtime integer addition panics on overflow when checks are enabled. With rustc checks disabled it wraps. Debug builds typically enable checks and optimized builds typically disable them. Compile-time overflow can be rejected outright.",
                 "Change all increments to five and then six. Record where Some becomes None and where the ring returns to zero."),
            ],
            [("block", "{ let x = 2; x }", "Yield the tail."), ("unit", "()", "Represent an empty result."),
             ("remainder", "7 % 2", "Keep the division remainder."), ("checked_add", "n.checked_add(1)", "Return an Option."),
             ("wrapping_add", "n.wrapping_add(1)", "Reduce modulo the width."), ("saturating_add", "n.saturating_add(1)", "Clamp to a bound.")],
            "A function promising a number can accidentally end in `sum;`. Remove that semicolon to yield sum or use `return sum;` for an explicit exit.",
            ("Repair the method name so size reports overflow as an Option.", "checked_add", "check_add"),
            [
                ("What does { let a = 3; a * 4 } yield?", "12", "()", "3", "4", "The multiplication occupies the tail."),
                ("What is the value of an assignment expression?", "()", "The old value", "The new value", "true", "Assignment changes storage and yields unit."),
                ("What is -9 / 2 with i32 operands?", "-4", "-5", "-4.5", "4", "Integer division truncates toward zero."),
                ("Which result follows 255u8.checked_add(1)?", "None", "Some(0)", "255", "panic", "256 cannot fit in a byte."),
                ("Which operator skips its RHS for a true LHS?", "||", "&&", "&", "^", "Logical OR already knows the answer."),
            ]),
        _chapter(3, "syntax-control", "Control flow, ranges and pattern exits",
            "Search a grid and extract optional readings using branches that produce values or leave the current calculation.",
            [
                ("Choose a value with if",
                 "The condition must be a bool. Braces are required around each branch. When you use the result, every path that continues must supply a compatible value.",
                 """n = 0
  n < 0  -> negative
  n == 0 -> zero  <--
  else   -> positive""",
                 """fn main() {
    let n = 0;
    let label = if n < 0 {
        "negative"
    } else if n == 0 {
        "zero"
    } else {
        "positive"
    };
    println!("{label}"); // Output: zero
}""",
                 "Only the first matching branch runs. The three string literals all have type `&str`. An omitted else implies unit on the false path.",
                 "Replace the last string with 1. Read the expected and found types, then use a string literal for every path."),
                ("Return from a loop",
                 "A while tests before each iteration. A loop repeats until control leaves. Put a value after break to supply the result of a loop expression.",
                 """start   3
while   3 -> 2 -> 1
loop    1 -> 2 -> 4 -> 8
break   8 -> answer""",
                 """fn main() {
    let mut n = 3;
    while n > 1 {
        n -= 1;
    }
    let answer = loop {
        n *= 2;
        if n >= 6 { break n; }
    };
    println!("{answer}"); // Output: 8
}""",
                 "All reachable value breaks must agree on type. A while or for can finish by exhausting its condition or iterator, so these loops accept only a plain break.",
                 "Raise the target to nine. Count doublings and identify the first value that crosses the threshold."),
                ("Label a nested search",
                 "A for consumes successive items from an iterable. The range `0..3` excludes three while `1..=3` includes it. A label names the loop you want to exit.",
                 """       col 1  2  3
row 0      .  .  .
row 1      .  X  -
row 2      -  -  -""",
                 """fn main() {
    let mut visits = 0;
    'outer: for row in 0..3 {
        for col in 1..=3 {
            visits += 1;
            if (row, col) == (1, 2) {
                break 'outer;
            }
        }
    }
    println!("{visits}"); // Output: 5
}""",
                 "A bare break exits only the column loop. A labeled continue instead jumps to the next iteration of the named loop. The colon appears at the label declaration.",
                 "Use `continue 'outer;` at the hit. Account for the extra three visits by drawing row two."),
                ("Unpack a possible reading",
                 "Option represents either Some containing a value or None. A match covers every case. Use if let for one interesting case and let-else when the rest of the function requires success.",
                 """Some(4) -> bind n = 4
Some(2) -> add bonus
match 6 -> high
None input -> return missing""",
                 """fn classify(input: Option<u8>, bonus: Option<u8>) -> &'static str {
    let Some(mut n) = input else { return "missing" };
    if let Some(extra) = bonus {
        n = n.saturating_add(extra);
    }
    match n {
        0..=5 => "low",
        _ => "high",
    }
}

fn main() {
    println!("{}", classify(Some(4), Some(2))); // Output: high
}""",
                 "The else branch must diverge so n exists on every continuing path. A wildcard binds nothing and catches remaining values. Match examines arms in source order.",
                 "Try None in each argument separately. Explain why only the first missing value ends the function."),
            ],
            [("if", "if ok { 1 } else { 0 }", "Select a value."), ("loop", "loop { break 2; }", "Return from repetition."),
             ("while", "while n > 0 { n -= 1; }", "Repeat conditionally."), ("for", "for i in 0..3 {}", "Visit three items."),
             ("match", "match n { 0 => false, _ => true }", "Cover alternatives."), ("if let", "if let Some(x) = a {}", "Handle one pattern."),
             ("let-else", "let Some(x) = a else { return };", "Exit on mismatch.")],
            "Writing `if count` fails for integer counts. Use `if count != 0` for nonzero or `if count > 0` for positive. Negative inputs distinguish these policies.",
            ("Make the missing-input branch exit with a label so n is definitely bound.", 'return "missing"', '"missing"'),
            [
                ("How many items are in 2..=5?", "4", "3", "5", "2", "Both endpoints count."),
                ("Which loop accepts break 7?", "loop", "while", "for", "while let", "A loop can yield the break operand."),
                ("What does continue 'outer do?", "Advance the named loop", "Exit main", "Exit all loops", "Repeat only the inner body", "The label chooses the target iteration."),
                ("What must a let-else fallback do?", "Leave the continuing path", "Return true", "Bind a default", "Print an error", "Success bindings must exist after the statement."),
                ("Which match arm wins when two fit?", "First matching arm", "Last matching arm", "Most specific arm", "Both run", "Rust checks arms in order."),
            ]),
        _chapter(4, "syntax-functions-fmt", "Functions, closures, formatting and modules",
            "Turn a measurement into a printable report. Separate validation, calculation and presentation behind function signatures.",
            [
                ("Declare inputs and exits",
                 "A function item starts with fn, a name and typed parameters. The arrow introduces its output. Omitting the arrow normally means unit. The never type `!` marks a path that cannot return normally.",
                 """half(8)
  n < 0 ? -- yes --> fail -> panic
    |
    no -> 8 / 2 -> 4""",
                 """fn fail() -> ! {
    panic!("negative sample")
}

fn half(n: i32) -> i32 {
    if n < 0 { fail() }
    n / 2
}

fn main() {
    println!("{}", half(8)); // Output: 4
}""",
                 "The guard exits on a negative input. A diverging expression can fit where another type is expected because it never supplies a value. For recoverable input errors prefer a Result.",
                 "Change the final division to an explicit return statement. Check that an odd positive input still truncates."),
                ("Capture the surrounding environment",
                 "A closure places parameters between vertical bars. Rust infers parameter and return types from use. Unlike a nested fn item, a closure can refer to enclosing locals.",
                 """offset [3] <--- shared capture
input  [5] ---> adjust -> 8
calls  [0] <--- exclusive capture
tick() twice -> [2]""",
                 """fn main() {
    let offset = 3;
    let adjust = |x: i32| x + offset;
    let mut calls = 0;
    let mut tick = || calls += 1;
    tick();
    tick();
    println!("{} {calls}", adjust(5)); // Output: 8 2
}""",
                 "Mutating a capture requires mutable access to this closure. The callable traits Fn, FnMut and FnOnce describe how a call uses its environment. A move closure takes captures by value and can still be reusable.",
                 "Write `move || calls += 1` and predict which copy of calls changes. Remove unnecessary mutability on the outer counter."),
                ("Read the format string",
                 "println! writes a line. format! constructs an owned String. Inside a placeholder the colon separates the argument selector from the formatting instructions.",
                 """[<5] left   'ok   '
[>5] right  '   ok'
[^4] center ' ok '
[04] zero   '0007'""",
                 """fn main() {
    let data = [2, 7];
    let compact = format!("{data:?}");
    let pretty = format!("{data:#?}");
    assert!(pretty.contains('\\n'));
    let tag = format!("{:>5}", "ok");
    println!("|{tag}| {compact} {:04}", 7); // Output: |   ok| [2, 7] 0007
}""",
                 "Debug formatting handles arrays. Alternate Debug pretty-prints this array over multiple lines. Width is a minimum. Precision like `{:.2}` selects two fractional digits for floating-point display.",
                 "Switch right alignment to left and keep the bars to expose trailing spaces. Double braces to print literal braces."),
                ("Expose a small module API",
                 "A module groups names. Items are private by default. Mark the entry point pub and import it with use. The crate prefix starts a path at the current crate root.",
                 """crate
  +-- report
  |     +-- scale (private)
  |     +-- line  (public)
  +-- main -> line -> scale""",
                 """mod report {
    fn scale(x: u32) -> u64 {
        u64::from(x) * 2
    }

    pub fn line(x: u32) -> String {
        format!("score={:03}", scale(x))
    }
}

use crate::report::line;

fn main() {
    println!("{}", line(6)); // Output: score=012
}""",
                 "The import shortens a path within this scope. Visibility still depends on the path and item. Use pub(crate) to restrict access to the current crate. A separate file can supply a module declared with `mod report;`.",
                 "Alias line with `as render` and update main. Try calling scale directly from main to locate the privacy boundary."),
            ],
            [("fn", "fn id(x: i32) -> i32 { x }", "Declare a function."), ("never", "fn stop() -> !", "Promise no normal return."),
             ("closure", "|x: i32| x + 1", "Define a callable value."), ("format!", 'format!("{x:?}")', "Build debug text."),
             ("println!", 'println!("{x:>6}")', "Print right aligned."), ("mod", "mod report;", "Declare a module."),
             ("use", "use crate::report::line;", "Bring a path into scope.")],
            "An array has no default Display implementation. Use `{:?}` for inspection or format individual elements explicitly for a stable user-facing report.",
            ("Expose line to its parent while leaving scale private.", "pub fn line", "fn line"),
            [
                ("Which type describes a function that never returns normally?", "!", "()", "bool", "None", "Never has no values."),
                ("Which syntax captures a local k?", "|x| x + k", "fn f(x: i32) -> i32 { x + k }", "mod k;", "use k;", "Closures capture surrounding locals."),
                ("Which macro returns owned formatted text?", "format!", "println!", "eprintln!", "assert!", "format! builds a String."),
                ("Which placeholder requests pretty Debug?", "{:#?}", "{:?}", "{:>8}", "{}", "The alternate flag modifies Debug."),
                ("What does a private use declaration do?", "Introduce a local name", "Make every item public", "Copy module data", "Execute the function", "Imports affect name resolution."),
            ]),
        _chapter(5, "ownership-moves", "Ownership, moves, Copy, Clone and Drop",
            "Follow a message across function calls and scope exits. Predict which binding can still read the buffer and when cleanup runs.",
            [
                ("Draw the owner and the bytes",
                 "Each owned value has an owner. With ordinary unique ownership there is one owner at a time. When that owner leaves its drop scope, Rust normally destroys the value unless ownership has transferred.",
                 """local frame (conceptual)         heap
n    [3]
text [ptr A][len 3][cap >=3] --> A [i n k ...]
end of scope                     A released""",
                 """fn main() {
    let n = 3usize;
    let text = String::from("ink");
    assert!(text.capacity() >= n);
    println!("{} {}", text.len(), text); // Output: 3 ink
}""",
                 "Think of a stack frame as temporary call storage. A local String handle has a fixed size while the byte buffer can grow on the heap. The diagram promises neither field order nor physical stack slots. Registers and optimizations can change placement.",
                 "Reserve space with String::with_capacity(20) and append ink. Compare length with capacity before and after writing."),
                ("Move through a function",
                 "Passing an owned String by value transfers responsibility. The caller loses permission to use that binding. Returning the String hands the same responsibility back to a new binding.",
                 """a       ---> A [i n k]
decorate(a)
  word  ---> A [i n k]
  return --> b ---> A or grown buffer""",
                 """fn decorate(mut word: String) -> String {
    word.push('!');
    word
}

fn main() {
    let a = String::from("ink");
    let b = decorate(a);
    println!("{b}"); // Output: ink!
}""",
                 "The move itself needs no deep copy. Appending can allocate if capacity runs out. Returning word moves it out before cleanup, so the function cannot release the returned buffer on exit.",
                 "Print a after the call and find the move in the diagnostic. Then shadow a with the returned value and use that new binding."),
                ("Compare implicit and explicit duplication",
                 "Copy permits implicit duplication when a value is read by value. Clone provides an explicit operation whose cost depends on the type. Cloning a nonempty String duplicates its bytes.",
                 """n [2] -> m [2]
a -----> A [r e d]
b -----> B [r e d]
push on b -> B' [r e d !]""",
                 """fn main() {
    let n = 2u32;
    let m = n;
    let a = String::from("red");
    let mut b = a.clone();
    b.push('!');
    println!("{n} {m} {a} {b}"); // Output: 2 2 red red!
}""",
                 "A number read from a heap allocation can still be Copy. A local String handle moves. The trait determines the behavior. Cloning shared ownership handles such as Rc can instead share the underlying data.",
                 "Replace the clone with a move and remove a from the print. Decide whether the original requirement really needs independent text."),
                ("Observe deterministic cleanup",
                 "Implement Drop to run code when an initialized value is destroyed. Locals normally drop in reverse declaration order within their scope. Fields then receive automatic cleanup in declaration order.",
                 """main owns first
  inner owns second
  close inner -> drop second
drop(first)   -> drop first
main ends     -> no tickets left""",
                 """struct Ticket(&'static str);

impl Drop for Ticket {
    fn drop(&mut self) {
        print!("{} ", self.0);
    }
}

fn main() {
    let first = Ticket("A");
    {
        let _second = Ticket("B");
    }
    drop(first);
    println!("done"); // Output: B A done
}""",
                 "The standard drop function takes ownership and lets the argument be destroyed. An underscore-prefixed name still binds a local. A type implementing Drop cannot implement Copy. Aborting a process can skip destructors.",
                 "Remove the explicit drop. Predict where A appears relative to the newline. Then move the call into the inner block before its closing brace."),
            ],
            [("String", 'String::from("ink")', "Own a UTF-8 buffer."), ("len", "s.len()", "Count used bytes."),
             ("capacity", "s.capacity()", "Inspect allocated byte capacity."), ("Copy", "let y = x;", "Duplicate implicitly for Copy types."),
             ("Clone", "s.clone()", "Request a type-specific duplicate."), ("drop", "drop(s)", "Consume a value now."),
             ("Drop", "fn drop(&mut self)", "Run custom cleanup.")],
            "Adding mut to a moved binding cannot restore its contents. Borrow for inspection, return the owner for reuse or deliberately clone when two independent buffers are necessary.",
            ("Replace the forbidden direct destructor call with the consuming standard function.", "drop(first);", "first.drop();"),
            [
                ("Which String field counts initialized text bytes?", "Length", "Capacity", "Pointer", "Alignment", "Capacity may include unused space."),
                ("Who owns a String immediately after passing it by value?", "The receiving parameter", "Both bindings", "The old binding", "The allocator alone", "The parameter takes ownership."),
                ("What allows an implicit duplicate?", "Copy", "Drop", "Debug", "mut", "Copy is the trait for implicit copying."),
                ("What happens when a cloned String is edited?", "Original text stays unchanged", "Both texts change", "Original is moved", "Both buffers are freed", "The clone owns independent text."),
                ("Two named locals A then B reach the same scope end. Which drops first?", "B", "A", "Both simultaneously", "Neither", "Locals drop in reverse declaration order."),
            ]),
        _chapter(6, "borrowing-slices", "Borrowing, non-lexical lifetimes and slices",
            "Write helpers that inspect or edit caller-owned data. Use the last access to a reference to predict when another borrow can begin.",
            [
                ("Share a read",
                 "A reference gives access without transferring ownership of the referent. With ordinary data multiple shared borrows can coexist. The owner must keep the referenced storage valid throughout every use.",
                 """owner -> [10, 20, 30]
         ^
a -------+
b -------+  (same array)""",
                 """fn total(data: &[i32]) -> i32 {
    data.iter().sum()
}

fn main() {
    let values = [10, 20, 30];
    let a = &values;
    let b = &values;
    println!("{} {}", total(a), total(b)); // Output: 60 60
}""",
                 "Both references point to the entire array. At the call site Rust coerces an array reference to a slice reference. The function accepts many lengths and has no responsibility to free the array.",
                 "Pass just `&values[1..]` to the second call. Trace which elements contribute to each sum."),
                ("Lend exclusive access",
                 "An &mut T gives exclusive access to the borrowed place. While that access is active, conflicting reads and writes through other paths are forbidden. Dereference with * to update the underlying number.",
                 """score [4]
        ^ exclusive
slot ---+  *slot += 3
score [7] available again""",
                 """fn add(slot: &mut i32, by: i32) {
    *slot += by;
}

fn main() {
    let mut score = 4;
    add(&mut score, 3);
    println!("{score}"); // Output: 7
}""",
                 "The binding score must allow mutation. The parameter itself need not be rebound. A short reborrow can temporarily pass the same exclusive access to another helper.",
                 "Call add a second time with a negative increment. Explain why sequential loans of the same variable work."),
                ("Find the last use",
                 "Non-lexical lifetimes let the compiler reason about where a reference is actually needed along control flow. A name can remain in scope after the loan it carried has ended.",
                 """time ----> read     write      read
view       [======]
owner               push('!')
next                           [==]""",
                 """fn main() {
    let mut text = String::from("go");
    let view = text.as_str();
    let old = view.len();
    text.push('!');
    let next = text.as_str();
    println!("{old} {next}"); // Output: 2 go!
}""",
                 "The copied usize in old has no dependency on the bytes. Growing the String could relocate them. Reusing view after push would require a shared loan to span a conflicting mutation.",
                 "Add view to the final print and locate both accesses in the error. Save a separate String before mutation if historical text is required."),
                ("Split contiguous storage",
                 "A reference to a slice is a wide or fat pointer. Model it as a data address plus a length. For &[T] the length counts elements. For &str it counts bytes and the selected text must be valid UTF-8.",
                 """values  [1][2] | [3][4]
left     ^ len 2
right             ^ len 2
'hi'    [h][i] -> 2 bytes""",
                 """fn main() {
    let mut values = [1, 2, 3, 4];
    let (left, right) = values.split_at_mut(2);
    left[0] += right[0];
    right[1] *= 2;
    let window = &values[1..3];
    println!("{values:?} {window:?}"); // Output: [4, 2, 3, 8] [2, 3]
}""",
                 "split_at_mut proves the halves are disjoint and checks the split index. The final shared window begins after the last mutations. The range excludes index three. Indexing outside the bounds panics.",
                 "Split at one and recalculate the two writes. Try `values.get(3..6)` to handle a missing range without panicking."),
            ],
            [("shared", "&x", "Borrow for shared access."), ("exclusive", "&mut x", "Borrow for unique access."),
             ("deref", "*slot = 9;", "Write through a reference."), ("slice", "&a[1..3]", "View two elements."),
             ("str", "s.as_str()", "View UTF-8 text."), ("split_at_mut", "a.split_at_mut(2)", "Obtain disjoint mutable slices."),
             ("get", "a.get(1)", "Return an optional reference.")],
            "Two indexed mutable borrows can conflict even when the indices look distinct. Use split_at_mut at a verified boundary and take one element from each side.",
            ("Restore exclusive access to both halves by selecting the mutable splitting method.", "split_at_mut", "split_at"),
            [
                ("What does passing &v transfer for a Vec?", "Shared access", "Vector ownership", "A cloned buffer", "Exclusive access", "The caller keeps the Vec."),
                ("How do you increment through p of type &mut i32?", "*p += 1;", "p += 1;", "&p = 1;", "p.push(1);", "Dereferencing selects the integer."),
                ("Why can mutation follow a shared read in one block?", "The shared loan can end at last use", "All references are mutable", "The data was cloned", "Blocks disable checking", "NLL tracks required uses."),
                ("What does the length of &[u32] count?", "Elements", "Bits", "Bytes", "Capacity", "Each u32 counts as one element."),
                ("Which method returns two exclusive halves?", "split_at_mut", "split_at", "get", "iter", "The method guarantees non-overlap."),
            ]),
        _chapter(7, "strings-utf8", "String, &str, UTF-8 and native paths",
            "Process text without assuming one byte per character. Borrow unchanged labels and preserve native file names at the operating-system boundary.",
            [
                ("Choose who owns the text",
                 "A String owns growable UTF-8 storage. A &str borrows a valid region of UTF-8. A literal supplies a shared view of text embedded in the program. Accept &str when the caller can keep the bytes.",
                 """literal 'log' -> static bytes
String name   -> [l o g . r s]
                  ^     ^
stem              +-----+ len 3""",
                 """fn width(text: &str) -> usize {
    text.len()
}

fn main() {
    let mut name = String::from("log");
    name.push_str(".rs");
    let stem = &name[..3];
    println!("{} {}", width(&name), width(stem)); // Output: 6 3
}""",
                 "A borrowed String coerces to &str at the function boundary. Slicing creates a view. Use to_owned on the view when its contents must survive the owner.",
                 "Copy the stem into an owned String, clear name and print the copy. Compare with keeping the original borrowed stem live."),
                ("Count bytes and scalars separately",
                 "UTF-8 encodes each Unicode scalar in one to four bytes. A single integer index would leave the intended unit ambiguous. Rust strings support byte ranges whose endpoints are character boundaries.",
                 """offset   0   1   2   3
bytes   41  c3  a9  21
chars    A  |  é  |  !
ends     1      3    4""",
                 """fn main() {
    let s = "Aé!";
    let bytes = s.bytes().count();
    let scalars = s.chars().count();
    assert_eq!(s.get(1..2), None);
    let middle = &s[1..3];
    println!("{bytes} {scalars} {middle}"); // Output: 4 3 é
}""",
                 "bytes yields u8 values. chars decodes scalar values. char_indices pairs each scalar with its starting byte offset. A visible grapheme may combine several scalars, so counting chars can still overcount what a reader sees.",
                 "Replace é with e followed by a combining acute accent. Print char_indices before choosing new slice endpoints."),
                ("Allocate only on the edit path",
                 "Cow means clone on write. Cow<'a, str> can carry a borrowed &str valid for 'a or an owned String. A normalization function can return an unchanged input without allocating a fresh buffer.",
                 """input -> contains space?
  no  -> Borrowed --> input bytes
  yes -> replace
      -> Owned -----> new bytes""",
                 """use std::borrow::Cow;

fn slug(s: &str) -> Cow<'_, str> {
    if s.contains(' ') {
        Cow::Owned(s.replace(' ', "-"))
    } else {
        Cow::Borrowed(s)
    }
}

fn main() {
    println!("{} {}", slug("red"), slug("red fox")); // Output: red red-fox
}""",
                 "The placeholder lifetime follows the input. Calling to_mut obtains writable owned storage, cloning borrowed data if needed. into_owned moves out an existing String or copies the borrowed text.",
                 "Use matches! to check the variant for an empty input. Then call to_mut and append a suffix to force ownership."),
                ("Keep native paths intact",
                 "OsStr is a borrowed operating-system string. Path adds filesystem component operations. Their owned partners are OsString and PathBuf. Native names need not convert losslessly to UTF-8.",
                 """Path 'notes/report.txt'
  file_name -> OsStr 'report.txt'
  extension -> OsStr 'txt'
  to_str    -> Some('txt')""",
                 """use std::ffi::OsStr;
use std::path::Path;

fn main() {
    let path = Path::new("notes/report.txt");
    let ext = path.extension();
    assert_eq!(ext, Some(OsStr::new("txt")));
    let label = ext.and_then(OsStr::to_str).unwrap_or("unknown");
    println!("{label}"); // Output: txt
}""",
                 "The comparison works on native names. and_then calls to_str only for a present extension. A missing extension or failed conversion reaches the fallback. Lossy display can replace invalid sequences, so retain the original Path for I/O.",
                 "Remove the assertion and change the file name to README. Predict the fallback. Use join to add a component without hard-coding a separator."),
            ],
            [("String", "String::new()", "Create empty owned text."), ("push_str", "s.push_str(t)", "Append a string slice."),
             ("bytes", "s.bytes()", "Iterate encoded bytes."), ("chars", "s.chars()", "Decode scalars."),
             ("char_indices", "s.char_indices()", "Pair offsets and scalars."), ("Cow", "Cow::Borrowed(s)", "Delay copying."),
             ("Path", "Path::new(s)", "Borrow a path."), ("OsStr", "name.to_str()", "Check UTF-8 conversion.")],
            "Slicing `&s[..1]` panics when the first scalar takes multiple bytes. Use `s.chars().next()` for the first scalar or `s.get(..1)` to test a one-byte prefix.",
            ("Use the optional conversion combinator that avoids nesting two Option layers.", "and_then", "map"),
            [
                ("How many bytes are in the UTF-8 string é?", "2", "1", "3", "4", "U+00E9 uses two bytes."),
                ("What does chars yield?", "Unicode scalar values", "Grapheme clusters", "Byte offsets", "u8 values", "Each item is a Rust char."),
                ("Which method safely checks a byte range?", "get", "push", "capacity", "clear", "Invalid ranges produce None."),
                ("Which Cow variant can reuse an input view?", "Borrowed", "Owned only", "Some", "Ok", "Borrowed stores the reference."),
                ("Why does OsStr::to_str return Option?", "Native names may lack valid UTF-8", "Paths must exist", "It reads disk", "It allocates a buffer", "Conversion checks the encoding."),
            ]),
        _chapter(8, "structs-methods", "Struct shapes, methods and constructors",
            "Model a small inventory. Use distinct types for identifiers, enforce a construction rule and choose how each method accesses its receiver.",
            [
                ("Name the fields",
                 "A named struct combines several values into one type. Fields carry their types in the declaration. A struct literal supplies each field once and shorthand uses a local with the same name.",
                 """Item
  +-- name  -> 'tea'
  +-- count -> 4
restock count -> 6""",
                 """struct Item {
    name: String,
    count: u32,
}

fn main() {
    let name = String::from("tea");
    let mut item = Item { name, count: 4 };
    item.count += 2;
    println!("{} {}", item.name, item.count); // Output: tea 6
}""",
                 "The shorthand moves the String into item. Field access uses a dot. Mutability applies to the binding as a whole. Field visibility is separate from the visibility of the struct itself.",
                 "Construct a second item using `Item { count: 1, ..item }`. Determine which old field remains usable after the update."),
                ("Give positions and markers a type",
                 "Tuple structs have numbered fields. A one-field wrapper distinguishes values that share a representation. A unit struct has no fields and works as a typed marker.",
                 """Sku(42)   [u32]
Bin(42)   [u32]
Packed    []
ship expects Sku + Packed""",
                 """struct Sku(u32);
struct Bin(u32);
struct Packed;

fn ship(code: Sku, _state: Packed) -> u32 {
    code.0
}

fn main() {
    let location = Bin(3);
    println!("{} {}", ship(Sku(42), Packed), location.0); // Output: 42 3
}""",
                 "The tuple struct name acts as a constructor. Sku and Bin remain distinct types despite equal field types. Packed has zero size and still participates in type checking.",
                 "Pass location as the first argument to ship. Read the mismatched type names and restore the product identifier."),
                ("Construct a valid instance",
                 "An impl block groups operations associated with a type. A function without a receiver is called with ::. Self names the implementing type. A constructor called new is a convention and can return an Option.",
                 """Count::new(n)
  n == 0 -> None
  n > 0  -> Some
             +-- Count(n)""",
                 """struct Count(u32);

impl Count {
    fn new(n: u32) -> Option<Self> {
        if n == 0 { None } else { Some(Self(n)) }
    }
}

fn main() {
    assert!(Count::new(0).is_none());
    if let Some(count) = Count::new(3) {
        println!("{}", count.0); // Output: 3
    }
}""",
                 "Self(n) calls the tuple constructor here. To enforce the rule outside the defining module expose the type and constructor while keeping the field private. Code in this module can still construct Count directly.",
                 "Reject quantities above 99 and test zero, one, 99 and 100. Decide when Result would explain failures better."),
                ("Read, mutate and finish",
                 "Receiver spelling documents access. A shared receiver inspects, an exclusive receiver edits, and a by-value receiver takes ownership for a non-Copy type. Method syntax inserts the appropriate borrow when possible.",
                 """cart -> Cart(2)
  &self     read -> 2
  &mut self add  -> Cart(5)
  self      finish -> 5""",
                 """#[derive(Debug, PartialEq)]
struct Cart(u32);

impl Cart {
    fn count(&self) -> u32 { self.0 }
    fn add(&mut self, n: u32) { self.0 += n; }
    fn finish(self) -> u32 { self.0 }
}

fn main() {
    let mut cart = Cart(2);
    let before = cart.count();
    cart.add(3);
    assert_eq!(cart, Cart(5));
    let after = cart.finish();
    println!("{before} {after}"); // Output: 2 5
}""",
                 "Derive generates trait implementations when the fields support them. PartialEq enables comparison and Debug lets assert_eq! show mismatches. Neither grants Copy. Reading cart after finish would use a moved value.",
                 "Rewrite the add call as `Cart::add(&mut cart, 3)`. Test an extra read before finish and another after it."),
            ],
            [("struct", "struct Point { x: i32 }", "Define named fields."), ("tuple struct", "struct Id(u32);", "Wrap positional data."),
             ("unit struct", "struct Ready;", "Define a marker."), ("impl", "impl Cart {}", "Attach operations."),
             ("Self", "Self(3)", "Construct this tuple type."), ("shared receiver", "fn count(&self)", "Borrow for reading."),
             ("exclusive receiver", "fn reset(&mut self)", "Borrow for writing."), ("derive", "#[derive(Debug)]", "Generate trait code.")],
            "Calling a constructor with dot syntax requires a receiver it does not have. Use `Count::new(3)` for the associated function and reserve `value.method()` for receiver methods.",
            ("Give add permission to edit the cart without consuming it.", "add(&mut self", "add(&self"),
            [
                ("What does Item { name, count: 1 } use?", "Field shorthand", "A tuple index", "Inheritance", "A unit struct", "name expands to name: name."),
                ("How do you read the first tuple field?", "v.0", "v[0]", "v.first", "v::0", "Tuple positions use dot notation."),
                ("Which receiver consumes a non-Copy value?", "self", "&self", "&mut self", "No receiver", "Passing by value moves ownership."),
                ("Which spelling calls new without a receiver?", "Count::new(1)", "Count.new(1)", "new.Count(1)", "Count->new(1)", "Associated functions use a type path."),
                ("Which derive enables == for matching structs?", "PartialEq", "Debug", "Default", "Clone", "PartialEq supplies equality comparison."),
            ]),
        _chapter(9, "enums-patterns", "Payload enums, exhaustive patterns and niches",
            "Represent an editor command as one of several shapes. Extract its data safely and examine how an optional reference fits in one pointer.",
            [
                ("Model alternatives",
                 "A struct requires its fields together. An enum chooses one variant at a time. Each variant can carry no data, positional data or named fields. This combination of alternatives and products is an algebraic data type.",
                 """Command (logical view)
  +-- Quit
  +-- Insert(char)
  +-- Move { row, col }
active -> Move { 2, 5 }""",
                 """enum Command {
    Quit,
    Insert(char),
    Move { row: u32, col: u32 },
}

fn main() {
    let commands = [
        Command::Quit,
        Command::Insert('x'),
        Command::Move { row: 2, col: 5 },
    ];
    let mut cost = 0;
    for cmd in commands {
        cost += match cmd {
            Command::Quit => 0,
            Command::Insert(c) => c.len_utf8() as u32,
            Command::Move { row, col } => row + col,
        };
    }
    println!("{cost}"); // Output: 8
}""",
                 "Each match arm extracts only the fields that exist for that variant. The compiler checks coverage and compatible result types. Adding a variant forces an update to this exhaustive match.",
                 "Add a Delete variant carrying a length. Compile before adding its arm and inspect the uncovered pattern."),
                ("Keep the value that matched",
                 "A pattern can test a range and bind the matched value with @. A guard after if checks an additional condition. A failed guard continues the search with the next arm.",
                 """Some(8)
  range 1..=9 -> bind n = 8
  even? yes   -> small even
  otherwise   -> other""",
                 """fn describe(input: Option<u8>) -> &'static str {
    match input {
        Some(n @ 1..=9) if n % 2 == 0 => "small even",
        Some(0 | 10) => "boundary",
        Some(_) => "other",
        None => "missing",
    }
}

fn main() {
    println!("{} {}", describe(Some(8)), describe(Some(7))); // Output: small even other
}""",
                 "The vertical bar joins alternatives. The wildcard ignores the payload. Guards alone cannot establish exhaustiveness because a guard may fail even when its structural pattern matches.",
                 "Try zero, ten and None. Remove the Some wildcard and find one value that lacks a result."),
                ("Destructure through a borrow",
                 "Matching an owned value can move non-Copy fields into bindings. Matching a reference lets match ergonomics bind fields by reference. This is useful for inspecting a pending message before delivery.",
                 """event -> Some((String, u8))
                  |      |
&event            |      |
  label <---------+      |
  priority <-------------+""",
                 """fn main() {
    let event = Some((String::from("save"), 2u8));
    if let Some((label, priority)) = &event {
        let name: &String = label;
        assert_eq!(name, "save");
        assert_eq!(*priority, 2);
    }
    let pending = event.is_some();
    println!("{pending}"); // Output: true
}""",
                 "The tuple pattern sits inside the variant pattern. The priority binding is &u8 and the star reads its value. The String stays inside event so a later operation can still consume the complete option.",
                 "Switch to an owned pattern and adjust both field uses. Find where moving the String prevents the final query."),
                ("Use a spare representation",
                 "A discriminant identifies the active variant conceptually. Some types have invalid bit patterns called niches. Rust guarantees a compact Option representation for certain types including references to sized values and NonZeroU8.",
                 """&u8       valid non-null pointer
Option    null -> None
          valid pointer -> Some
NonZeroU8 1..255 -> Some, 0 -> None in Option""",
                 """use std::mem::size_of;
use std::num::NonZeroU8;

fn main() {
    let ptr = size_of::<&u8>();
    let optional = size_of::<Option<&u8>>();
    let compact = size_of::<Option<NonZeroU8>>();
    println!("{} {compact}", ptr == optional); // Output: true 1
}""",
                 "A valid reference cannot be null. Option can encode absence using that spare representation. All 256 byte values are valid u8 values, so Option<u8> needs more than one byte. Avoid assuming a particular tag position for arbitrary enums.",
                 "Measure Option<u8> and Option<&str> locally. Separate size observations from guarantees before reasoning about another target."),
            ],
            [("enum", "enum State { Idle, Busy(u8) }", "Declare alternatives."), ("Some", "Some(2)", "Carry a present value."),
             ("None", "None::<u8>", "Represent absence."), ("guard", "Some(n) if n > 0", "Refine a pattern."),
             ("binding", "n @ 1..=9", "Bind and test together."), ("wildcard", "_", "Ignore the matched value."),
             ("size_of", "size_of::<T>()", "Measure a type in bytes.")],
            "A catch-all arm placed first hides specific cases. Put specific patterns first and prefer explicit variants when future additions should trigger a compiler error.",
            ("Restore the nonzero byte type inside Option so the one-byte size requirement holds.", "Option<NonZeroU8>", "Option"),
            [
                ("How many variants are active in one enum value?", "One", "All", "Zero", "Two", "A value has a single active discriminant."),
                ("What does n @ 2..=4 do?", "Bind the matched number", "Allocate a range", "Skip four items", "Convert n to a reference", "The subpattern tests the range and n retains the value."),
                ("What happens after a false match guard?", "Later arms are considered", "The function returns", "The program panics", "The same guard repeats", "A guard can reject a structural match."),
                ("How can a match retain an owned String in an enum?", "Match a shared reference", "Move it into a parameter", "Call drop first", "Derive Copy on String", "Borrowed patterns can inspect fields in place."),
                ("Which representation can encode None for Option<&u8>?", "Null pointer", "Reference to zero", "Reference to 255", "Any odd address", "Null is unavailable to valid references."),
            ]),
        _chapter(10, "lifetimes-core", "Lifetime relationships and borrow-checker repairs",
            "Design functions and structs that return borrowed text. Diagnose an ambiguous signature, a dangling reference and an unnecessarily long loan.",
            [
                ("Describe where a result can come from",
                 "A lifetime parameter names a validity relationship between references. Write it after the function name in angle brackets and after each relevant ampersand. It cannot make storage live longer.",
                 """left   [====================]
right       [=========]
common      [=========]
use              ^ within both""",
                 """fn longer<'a>(left: &'a str, right: &'a str) -> &'a str {
    if left.len() >= right.len() { left } else { right }
}

fn main() {
    let left = String::from("green");
    {
        let right = String::from("red");
        let chosen = longer(&left, &right);
        println!("{chosen}"); // Output: green
    }
}""",
                 "Both arguments must be valid for the chosen region 'a. Their owners can have different lifetimes. Even if left wins at runtime, the signature permits either result, so the caller must respect both loans.",
                 "Declare chosen outside the inner block and print it after right drops. Move the print back inside or copy the selected text before leaving."),
                ("Apply elision one rule at a time",
                 "Each elided input reference gets its own lifetime. If exactly one input lifetime exists, elided output references use it. With multiple inputs a method with &self or &mut self assigns the receiver lifetime to elided outputs.",
                 """trim(s)       s 'a -> result 'a
first(x,y)    x 'a -> result 'a
              y 'b -> unused for output
method(&self, other) -> self by default""",
                 """fn trim(s: &str) -> &str {
    s.trim()
}

fn first<'a>(x: &'a str, _y: &str) -> &'a str {
    x
}

fn main() {
    let text = String::from("  sun ");
    let result = first(trim(&text), &String::from("moon"));
    println!("{result}"); // Output: sun
}""",
                 "Without annotations on first, two input lifetimes leave the output ambiguous and trigger E0106. Only x supplies the result. Keeping y independent lets the temporary moon disappear at the end of the let statement.",
                 "Tie y to 'a too. Look for E0716 and explain why binding moon to a longer-lived local would work but impose an unnecessary restriction."),
                ("Store a borrowed field",
                 "A struct holding a reference must account for its validity. The lifetime on the type ties use of that field to the source. An impl introduces its own lifetime parameter and applies it to the type.",
                 """source String -> [a b : 9]
                  ^   ^
Field<'a>.key ----+---+ len 2
temporary &self -> Field""",
                 """struct Field<'a> {
    key: &'a str,
}

impl<'a> Field<'a> {
    fn key(&self) -> &'a str {
        self.key
    }
}

fn main() {
    let source = String::from("ab:9");
    let name = {
        let field = Field { key: &source[..2] };
        field.key()
    };
    println!("{name}"); // Output: ab
}""",
                 "The explicit output returns a copy of the stored reference with the source lifetime. Eliding the output would tie the result to the shorter receiver borrow. The wrapper may disappear here because source still owns the bytes.",
                 "Remove 'a from the method output alone. Trace E0597 to field leaving scope. Restore the source lifetime and then try dropping source before printing."),
                ("Choose between borrowing and owning",
                 "A &'static str can refer to a literal whose bytes are available throughout the program. A bound T: 'static allows owned types without short-lived borrowed dependencies. Such a value can still be dropped immediately.",
                 """literal 'guest' -> program storage
local String   -> heap [g u e s t !]
return owner   -> caller
caller drops   -> heap released""",
                 """fn default_name() -> &'static str {
    "guest"
}

fn greeting() -> String {
    let local = format!("{}!", default_name());
    local
}

fn main() {
    let message = greeting();
    println!("{message}"); // Output: guest!
}""",
                 "Returning a reference to local would trigger E0515 because its buffer is destroyed on function exit unless moved out. Return the owned String for newly created data. For a view into existing data, take a caller-owned input and return a slice.",
                 "Give greeting an input &str and return its trimmed view. Compare that signature with a function that appends punctuation and must create or edit storage."),
            ],
            [("lifetime", "&'a str", "Borrow text valid for a region."), ("parameter", "fn id<'a>(s: &'a str) -> &'a str", "Relate input and output."),
             ("elision", "fn id(s: &str) -> &str", "Infer one input relationship."), ("struct", "struct View<'a>(&'a str);", "Store a reference."),
             ("static reference", "&'static str", "Refer to program-duration text."), ("static bound", "T: 'static", "Exclude short-lived borrowed dependencies."),
             ("to_owned", "s.to_owned()", "Copy a str into owned storage.")],
            "Adding 'static to silence a missing lifetime can reject ordinary caller data. Identify the actual source of the returned bytes and connect only that input to the output.",
            ("Repair E0515 by transferring the freshly allocated greeting to the caller. Keep the literal helper borrowed.",
             "greeting() -> String {\n    let local = format!(\"{}!\", default_name());\n    local",
             "greeting() -> &'static str {\n    let local = format!(\"{}!\", default_name());\n    &local"),
            [
                ("What does an explicit lifetime parameter express?", "A validity relationship", "An allocation", "A clone", "A timer", "The annotation constrains references at compile time."),
                ("Which lifetime supplies an elided output in fn trim(s: &str) -> &str?", "The single input lifetime", "Always 'static", "The function body", "An arbitrary local", "One input lifetime determines the elided output."),
                ("What is the default output source in fn get(&self, x: &str) -> &str?", "The receiver borrow", "x", "The longer input", "Neither", "Receiver elision applies with multiple input lifetimes."),
                ("Can a String satisfy T: 'static and drop inside main?", "Yes, it owns its bytes", "Only if leaked", "Only if empty", "No, it must be global", "A type bound does not force a value to remain alive."),
                ("How should a helper return newly formatted text without caller storage?", "Return String", "Return &local", "Add a lifetime to &local", "Use a longer variable name", "Moving ownership out keeps the allocation available to the caller."),
            ]),
    ]
