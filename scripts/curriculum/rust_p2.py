"""Rust 2021 abstractions, concurrency and internals chapters."""


def _chapter(number, slug, title, summary, sections, reference, trap, drill, questions):
    phase = 2 if number <= 14 else 3 if number <= 17 else 4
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
    output = starter.split("// Output: ")[1].splitlines()[0]
    prediction = starter.replace(f" // Output: {output}", "")
    broken = prediction.replace(before, after, 1)
    body.extend(["", "**Repair lab**", "", prompt, "", "```rust", broken, "```", "",
                 "**Expected stdout**", "", "```text", output, "```"])
    quiz = []
    for i, (question, correct, b, c, d, reason) in enumerate(questions, 1):
        options = [b, c, d]
        answer = (number + i * (1 if number % 2 else 3)) % 4
        options.insert(answer, correct)
        kind, code = {1: ("predict", prediction), 2: ("bug", broken)}.get(i, ("concept", ""))
        quiz.append(dict(id=f"rs-m{number:02}-q{i}", kind=kind, question=question,
                         code=code, options=options, answer=answer, explanation=reason))
    return dict(
        id=key, order=20 + number, language="rust", module=number, phase=phase,
        phase_title={
            2: "Phase 2 · Traits, Errors & Iterators",
            3: "Phase 3 · Smart Pointers, Concurrency & Async",
            4: "Phase 4 · Expert Internals, Macros & Unsafe",
        }[phase],
        day=2 + (number - 10) // 3, sprint_minutes=45,
        title=f"M{number} · {title}", summary=summary, body_md="\n".join(body),
        builtins=builtins, starter=starter, quiz=quiz,
        syntax_drill=dict(prompt=prompt, broken_code=broken, expected_stdout=output),
    )


def lessons():
    return [
        _chapter(11, "traits-generics", "Traits, bounds and dispatch",
            "Design a meter interface. Follow one reading from its concrete representation through a generic algorithm and into a mixed dashboard.",
            [
                ("Separate requirements from defaults",
                 "A trait names operations clients may rely on. Require one primitive reading and derive an alarm rule from it. The receiver borrows the meter so callers can check it repeatedly.",
                 """Gauge(81)
  | raw() -> 81
  + hot() -> raw() >= 80
             true""",
                 """trait Meter {
    fn raw(&self) -> u8;
    fn hot(&self) -> bool { self.raw() >= 80 }
}
struct Gauge(u8);
impl Meter for Gauge {
    fn raw(&self) -> u8 { self.0 }
}
fn main() {
    let g = Gauge(81);
    println!("{}", g.hot()); // Output: true
}""",
                 "The semicolon leaves raw to each implementation. A method with a body supplies a default. An implementation may replace hot entirely, so document whether the threshold is a guarantee or just a convenient policy.",
                 "Override hot to use a strict threshold of 90. Check readings at 80, 90 and 91."),
                ("Name a type when inputs must agree",
                 "Argument-position impl Trait gives the caller a choice of concrete type. Two such arguments can differ. Repeating T connects the arguments, and a where clause lists exactly the operations needed on T.",
                 """larger::<i32>(3, 8)
  | compare by reference
  + move winner -> 8
    show::<i32> -> stdout""",
                 """use std::fmt::Display;

fn larger<T>(a: T, b: T) -> T
where T: Ord {
    if a > b { a } else { b }
}
fn show(x: impl Display) {
    println!("{x}");
}
fn main() {
    show(larger(3, 8)); // Output: 8
}""",
                 "Monomorphization specializes generic code for concrete types, enabling direct calls and inlining at a possible cost in binary size. Generic bodies are checked against their bounds even if every current caller supplies more capabilities.",
                 "Pass two owned strings to larger. Explain why returning the winner needs no Clone bound."),
                ("Choose an associated output and a conversion",
                 "An associated type lets an implementation choose a type once for a given trait instantiation. A generic caller can project that choice as S::Reading or constrain it with Source<Reading = u16>.",
                 """Byte(7) -> Source::read
             | Reading = u16
             v
           u16::from(7u8)""",
                 """trait Source {
    type Reading;
    fn read(self) -> Self::Reading;
}
struct Byte(u8);
impl Source for Byte {
    type Reading = u16;
    fn read(self) -> u16 { self.0.into() }
}
fn main() {
    println!("{}", Byte(7).read()); // Output: 7
}""",
                 "The return type tells into which destination to select. Implement From<Local> for a destination to obtain the reciprocal Into implementation automatically. Reserve From for infallible conversions. Use TryFrom when narrowing can fail.",
                 "Change Reading and the method result to u32. Then try converting 300u16 to u8 with try_from."),
                ("Erase the concrete type at a boundary",
                 "A dashboard needs one collection for multiple implementations. A reference to dyn Value is a wide or fat pointer carrying a data address and vtable metadata. The table selects the method for the underlying type.",
                 """items[0] -> u8  4  + vtable(u8)
items[1] -> u16 9  + vtable(u16)
             | indirect calls
             +-- 4 + 9 -> 13""",
                 """trait Value {
    fn value(&self) -> u32;
}
impl Value for u8 {
    fn value(&self) -> u32 { (*self).into() }
}
impl Value for u16 {
    fn value(&self) -> u32 { (*self).into() }
}
fn main() {
    let items: [&dyn Value; 2] = [&4u8, &9u16];
    let sum: u32 = items.iter().map(|x| x.value()).sum();
    println!("{sum}"); // Output: 13
}""",
                 "The references borrow the numbers without allocating boxes. Dispatchable methods need a compatible receiver and cannot introduce type parameters. Restrict a generic helper with Self: Sized to keep it off the object interface.",
                 "Add a third implementation for u32. Compare the collection with a generic slice &[T] where T: Value."),
            ],
            [("default", "fn hot(&self) -> bool { true }", "Supply a replaceable body."),
             ("bound", "T: Ord + Clone", "Require both traits."),
             ("projection", "S::Reading", "Use the associated type."),
             ("opaque", "-> impl Display", "Hide one concrete return type."),
             ("object", "&dyn Value", "Borrow through a vtable."),
             ("From", "u16::from(x)", "Convert infallibly."),
             ("Into", "let n: u16 = x.into();", "Infer the destination.")],
            "Returning impl Value from branches producing u8 and u16 fails because the hidden concrete type must agree. Normalize both results to u16 or return Box<dyn Value> for owned heterogeneous results.",
            ("Restore the element type that accepts both borrowed integers.", "[&dyn Value; 2]", "[&u8; 2]"),
            [
                ("What does the dashboard print?", "13", "4", "9", "49", "Both vtable calls yield u32 values that sum to 13."),
                ("Why does the second element fail?", "It borrows a u16", "The array is mutable", "sum requires Box", "The literal overflows", "An &u8 slot cannot accept &u16. Both coerce to &dyn Value."),
                ("Who selects the hidden type in a return impl Trait?", "The function author", "Each caller", "The allocator", "The vtable", "All returning paths must agree on a concrete type."),
                ("What follows from implementing From<A> for B?", "A implements Into<B>", "B implements Into<A>", "A becomes Copy", "B becomes Default", "The standard blanket implementation supplies the forward conversion."),
                ("Which bound fixes an iterator's item type?", "Iterator<Item = u8>", "Iterator<u8>", "Item: Iterator", "Iterator + u8", "Item is an associated type selected by the implementation."),
            ]),
        _chapter(12, "errors-result", "Recoverable errors and propagation",
            "Build a configuration reader that distinguishes malformed text from an out-of-policy value. Decide where to attach context and where to recover.",
            [
                ("Make failure part of the return type",
                 "Result<T, E> holds exactly one variant. An input typo is an expected event, so give the caller a chance to ask for a replacement. A match forces you to account for both outcomes.",
                 """input 'x'
  + parse::<u16>()
    + Ok(port)  -> accept
    + Err(_)    -> prompt""",
                 """fn main() {
    let text = "x";
    let parsed = text.parse::<u16>();
    let action = match parsed {
        Ok(_) => "accept",
        Err(_) => "prompt",
    };
    println!("{action}"); // Output: prompt
}""",
                 "Matching by value consumes parsed when you move out a payload. Use as_ref to inspect a borrowed error before forwarding the original result. Discard details with _ only where the caller genuinely needs a yes or no decision.",
                 "Bind the parse error and print it to stderr. Compare a negative number with one larger than 65535."),
                ("Trace the early return",
                 "Inside a Result-returning function, ? extracts Ok's payload or exits the enclosing function with an error. For ordinary Result propagation the destination error can be constructed from the source via From.",
                 """'12' -> Ok(12) -> add
'x'  -> Err(e) -> From::from(e)
                  return Err(Bad)
                  skip addition""",
                 """use std::num::ParseIntError;
#[derive(Debug)]
struct Bad;
impl From<ParseIntError> for Bad {
    fn from(_: ParseIntError) -> Self { Bad }
}
fn next(s: &str) -> Result<u32, Bad> {
    let n = s.parse::<u16>()?;
    Ok(u32::from(n) + 1)
}
fn main() {
    println!("{:?}", next("x")); // Output: Err(Bad)
}""",
                 "The conversion here deliberately forgets the parser's diagnosis. A library can retain it in an enum variant instead. Widen before adding so even the largest valid u16 has a successor.",
                 "Expand ? into a match with an explicit return Err(e.into()). Check 65535."),
                ("Transform only the active branch",
                 "Use map_err to label the failure at the point where you know its context. Use and_then when the next step can itself fail. Both operations skip their closure on the opposite branch.",
                 """Ok(0) -> map_err passes through
      -> and_then checks zero
      -> Err('disabled')
Err(e) -> Err('syntax') -> skip""",
                 """fn port(s: &str) -> Result<u16, &'static str> {
    s.parse::<u16>()
        .map_err(|_| "syntax")
        .and_then(|p| {
            if p == 0 { Err("disabled") }
            else { Ok(p) }
        })
}
fn main() {
    println!("{:?}", port("0")); // Output: Err("disabled")
}""",
                 "Using map with a Result-returning closure produces nested Results. With and_then both failure paths share one error type, so the caller handles one layer. A closure containing ? returns from that closure.",
                 "Replace and_then with map and inspect the new type before changing the signature."),
                ("Give callers a stable recovery policy",
                 "Use named variants to separate parsing and policy. Match them at the application boundary to choose different messages. Keep the underlying parse error for diagnostics without asking callers to parse a message.",
                 """'0' -> parse succeeds
     -> policy rejects
     -> Config::Zero
     -> 'choose another'""",
                 """use std::num::ParseIntError;
enum Config {
    Number(ParseIntError),
    Zero,
}
fn read(s: &str) -> Result<u16, Config> {
    let n = s.parse::<u16>().map_err(Config::Number)?;
    if n == 0 { return Err(Config::Zero); }
    Ok(n)
}
fn main() {
    let message = match read("0") {
        Ok(_) => "ready",
        Err(Config::Number(e)) => { eprintln!("{e}"); "retry" }
        Err(Config::Zero) => "choose another",
    };
    println!("{message}"); // Output: choose another
}""",
                 "A panic signals a violated assumption and may unwind or abort depending on build settings. Reserve expect for a documented invariant. For a reusable library implement Display and std::error::Error, exposing the wrapped parser through source.",
                 "Test empty text, 0 and 443. Add a Reserved variant for low ports and update the exhaustive match."),
            ],
            [("Result", "Result<T, E>", "Expose two outcomes."),
             ("propagate", "read(s)?", "Exit on failure."),
             ("map", "r.map(f)", "Transform success."),
             ("map_err", "r.map_err(f)", "Translate failure."),
             ("and_then", "r.and_then(f)", "Chain fallible steps."),
             ("as_ref", "r.as_ref()", "Borrow either payload."),
             ("expect", "r.expect(msg)", "Panic with context on Err.")],
            "Calling unwrap on user input turns a routine mistake into a panic. Return Result and propagate with ? until a caller has enough context to retry, report or choose a fallback.",
            ("Wrap the parser error in the correct Config variant before propagation.", ".map_err(Config::Number)", ""),
            [
                ("Which message reaches stdout?", "choose another", "ready", "retry", "0", "Zero parses successfully and then violates policy."),
                ("Why does ? fail here?", "Config lacks From<ParseIntError>", "Zero is unsigned", "read returns Ok", "match requires Clone", "Map the error explicitly or implement the missing conversion."),
                ("What does Err(e).and_then(f) do?", "Returns Err(e)", "Runs f twice", "Panics", "Returns Ok(e)", "Only success invokes f."),
                ("Which adapter changes only E?", "map_err", "map", "ok", "as_ref", "The success payload passes through unchanged."),
                ("When is expect appropriate?", "A proven internal invariant", "Any network read", "Every parse", "An optional flag", "The message should explain why failure would indicate a bug."),
            ]),
        _chapter(13, "collections-entries", "Collections, entries and borrowed keys",
            "Build a word index over a document. Choose storage by access pattern, then count repeated words without copying their bytes.",
            [
                ("Compare a stack and a queue",
                 "Vec stores initialized elements contiguously. Its length counts live values and capacity measures room before growth. Removing index zero shifts later values, so a busy FIFO queue benefits from VecDeque's ring buffer.",
                 """Vec       [a b c] -> pop c
Deque     [a b c] -> pop_front a
logical    b c d
physical  [d b c]  possible wrap""",
                 """use std::collections::VecDeque;
fn main() {
    let mut history = vec![1, 2, 3];
    let mut jobs = VecDeque::from([1, 2, 3]);
    let last = history.pop().unwrap();
    let first = jobs.pop_front().unwrap();
    jobs.push_back(4);
    println!("{last} {first}"); // Output: 3 1
}""",
                 "Both removals return Option because the structure could be empty. End pushes are amortized constant time. A deque may expose two slices via as_slices. Call make_contiguous when a downstream algorithm needs one mutable slice.",
                 "Drain jobs with while let Some(job) and compare the order with repeated Vec::pop."),
                ("Update one entry through an exclusive borrow",
                 "HashMap hashes the key and tests equality to resolve collisions. The entry API keeps the result of a lookup available as an occupied or vacant slot. Both paths can produce the same mutable reference.",
                 """entry('a') -> vacant   -> insert 0
           -> &mut 0   -> 1
entry('a') -> occupied -> &mut 1
                       -> 2""",
                 """use std::collections::HashMap;
fn main() {
    let mut counts = HashMap::new();
    for key in ["a", "b", "a"] {
        let slot = counts.entry(key).or_insert(0);
        *slot += 1;
    }
    println!("{}", counts["a"]); // Output: 2
}""",
                 "or_insert evaluates its argument eagerly. Use or_insert_with for expensive construction on a miss. The slot borrows the map exclusively through its last use because another insertion could relocate elements.",
                 "Group word positions with or_insert_with(Vec::new).push(index). Predict the vector stored for a."),
                ("Order a range and deduplicate a stream",
                 "BTreeMap keeps keys in Ord order and supports bounded traversal. HashSet tracks membership without a separate payload. Its insert result reports whether a value was newly added.",
                 """events:  10:a  20:b  30:a
range:   [10 ........ 30)
seen:     a     b
size:     1     2""",
                 """use std::collections::{BTreeMap, HashSet};
fn main() {
    let events = BTreeMap::from([
        (30, "a"), (10, "a"), (20, "b"),
    ]);
    let mut seen = HashSet::new();
    for (_, name) in events.range(10..30) {
        seen.insert(*name);
    }
    println!("{}", seen.len()); // Output: 2
}""",
                 "The upper endpoint is excluded. Including 30 visits another event but leaves the set size unchanged. Use ordered keys or sort a snapshot before printing a reproducible report. Hash iteration order is unspecified.",
                 "Change the range to 20..=30. Record each visited name and whether insertion succeeded."),
                ("Keep the document as the owner",
                 "split_whitespace yields slices of the input. Store those slices as keys when the document will remain available. The lifetime elided in the returned map is tied to the sole borrowed input.",
                 """String -> [r e d   b l u e   r e d]
           ^       ^         ^
map        red:2   blue:1    equal by bytes
lookup     'red' -> Some(&2)""",
                 """use std::collections::HashMap;
fn index(text: &str) -> HashMap<&str, usize> {
    let mut counts = HashMap::new();
    for word in text.split_whitespace() {
        *counts.entry(word).or_insert(0) += 1;
    }
    counts
}
fn main() {
    let doc = String::from("red blue red");
    let counts = index(&doc);
    let n = counts.get("red").copied().unwrap_or(0);
    println!("{n}"); // Output: 2
}""",
                 "The table still allocates buckets. It avoids allocating a String for each token. Even a HashMap<String, V> accepts a borrowed str lookup because String implements Borrow<str> with compatible hashing and equality. Its entry method requires an owned String.",
                 "Return owned keys with word.to_owned() and drop doc before lookup. Identify the allocation cost on repeated words."),
            ],
            [("Vec", "v.push(x)", "Append contiguously."),
             ("VecDeque", "q.pop_front()", "Remove the oldest job."),
             ("entry", "m.entry(k)", "Inspect a slot."),
             ("or_insert", "e.or_insert(v)", "Get a mutable value."),
             ("or_insert_with", "e.or_insert_with(f)", "Build on a miss."),
             ("range", "m.range(a..b)", "Visit sorted keys in bounds."),
             ("insert", "set.insert(k)", "Report new membership."),
             ("get", "m.get(key)", "Look up by borrowed key.")],
            "A reference into a Vec cannot stay live across a push through the same owner. Growth may move the buffer. Save an index, append, then call get again, accounting for any removals that change indices.",
            ("Keep the source alive until the final borrowed lookup.", "let n = counts", "drop(doc);\n    let n = counts"),
            [
                ("What count is printed?", "2", "1", "3", "0", "Equal slices share one entry even at distinct addresses."),
                ("Why is drop(doc) rejected?", "counts still borrows its bytes", "String is Copy", "HashMap owns doc", "drop requires mut", "Moving the owner into drop would invalidate live keys."),
                ("Which operation avoids constructing a default on a hit?", "or_insert_with", "or_insert", "insert", "remove", "The closure runs only for a vacant slot."),
                ("Which map supports sorted ranges?", "BTreeMap", "HashMap", "VecDeque", "HashSet", "A tree maintains key order."),
                ("What does inserting a duplicate into HashSet return?", "false", "true", "None", "The old key", "The value was already present."),
            ]),
        _chapter(14, "iterators-closures", "Iterator pipelines and closure captures",
            "Turn nested samples into a streaming calculation. Track who owns each item, which captures can change and when the pipeline actually runs.",
            [
                ("Implement the pull protocol",
                 "Iterator associates one Item type with a producer. Each next call receives exclusive access to its cursor and returns Some(item) or None. A for loop obtains an iterator through IntoIterator and stops at the first None.",
                 """Down(2) --next--> Some(2)
Down(1) --next--> Some(1)
Down(0) --next--> None
consumer sum   -> 3""",
                 """struct Down(u8);
impl Iterator for Down {
    type Item = u8;
    fn next(&mut self) -> Option<u8> {
        if self.0 == 0 { return None; }
        self.0 -= 1;
        Some(self.0 + 1)
    }
}
fn main() {
    println!("{}", Down(2).sum::<u8>()); // Output: 3
}""",
                 "The state belongs to the iterator. This implementation stays exhausted at zero, although Iterator alone allows later Some values. The fuse adapter guarantees permanent exhaustion after the first None.",
                 "Start at zero and call next twice. Widen each item before summing Down(255) to avoid overflow."),
                ("Select a borrowing mode",
                 "For a Vec<T>, iter yields &T, iter_mut yields &mut T and consuming into_iter yields T. Track the item type through every adapter, especially when a closure receives another reference to an item.",
                 """Vec<String> -> iter     -> &String
            -> iter_mut -> &mut String
            -> into_iter -> String
                            owner moves""",
                 """fn main() {
    let mut words = vec![String::from("go")];
    let bytes: usize = words.iter().map(String::len).sum();
    for word in words.iter_mut() {
        word.push('!');
    }
    let first = words.into_iter().next().unwrap();
    println!("{bytes} {first}"); // Output: 2 go!
}""",
                 "The byte count is an owned integer, so the read borrow ends before editing begins. Consuming the vector transfers the string without duplicating its buffer. Dropping the remaining iterator drops any unconsumed strings.",
                 "Keep a reference to words[0] and print it after the editing loop. Explain why the borrows overlap."),
                ("Infer the weakest callable requirement",
                 "A closure stores its captures. Fn calls through a shared borrow, FnMut through an exclusive borrow and FnOnce by value. Every closure supports FnOnce. Moving a captured non-Copy value out limits the closure to one call.",
                 """twice -> &mut closure
           | count 0 -> 1 -> 2
take  -> owns label
           + moves label out""",
                 """fn twice(mut f: impl FnMut()) {
    f();
    f();
}
fn main() {
    let mut count = 0;
    twice(|| count += 1);
    let label = String::from("hits");
    let take = move || label;
    println!("{} {count}", take()); // Output: hits 2
}""",
                 "move controls how captures enter the closure. The body determines how calls use them. A move closure that merely reads an owned String's length can still implement Fn and run repeatedly.",
                 "Return label.len() instead and call take twice. Then change twice to require Fn and diagnose the counter failure."),
                ("Fuse a calculation into one traversal",
                 "Slice windows(2) yields overlapping borrowed pairs. flat_map drains each row's windows before requesting another row. filter borrows each candidate, map transforms survivors and fold requests items until exhaustion.",
                 """[1 4 2] -> [1 4] [4 2]
[3 8]   -> [3 8]
rises   -> 3       5
fold    -> 0 -> 3 -> 8""",
                 """fn main() {
    let rows: &[&[i32]] = &[&[1, 4, 2], &[3, 8]];
    let rises = rows.iter()
        .flat_map(|row| row.windows(2))
        .filter(|pair| pair[1] > pair[0])
        .map(|pair| pair[1] - pair[0]);
    let total = rises.fold(0, |sum, step| {
        sum + step
    });
    println!("{total}"); // Output: 8
}""",
                 "The adapters are lazy. No intermediate vector is required and static dispatch lets an optimizer inline the chain into a loop. This opportunity for zero-cost abstraction depends on the workload. It is distinct from the exhaustion guarantee of fuse().",
                 "Add an empty row and a single sample. Then flatten samples before windowing and identify the new cross-row pair."),
            ],
            [("next", "it.next()", "Pull an optional item."),
             ("iter", "v.iter()", "Share elements."),
             ("iter_mut", "v.iter_mut()", "Edit elements."),
             ("into_iter", "v.into_iter()", "Consume an owned vector."),
             ("windows", "s.windows(n)", "Overlap slices of positive width."),
             ("flat_map", "it.flat_map(f)", "Drain nested iterables."),
             ("filter", "it.filter(p)", "Keep matching items."),
             ("map", "it.map(f)", "Transform each item."),
             ("fold", "it.fold(init, f)", "Consume into an accumulator.")],
            "Building a map adapter for side effects and dropping it runs no callbacks. Consume it with a for loop or use for_each. Use collect only when you need the resulting collection.",
            ("Flatten the per-row window iterators before indexing pairs.", ".flat_map(", ".map("),
            [
                ("What total reaches stdout?", "8", "6", "9", "3", "Only rises of 3 and 5 survive."),
                ("Why does indexing pair fail?", "pair refers to a Windows iterator", "The rows are empty", "fold consumes twice", "Indices must be i32", "map leaves one iterator per row. flat_map yields each slice."),
                ("Which bound allows moving a captured String out?", "FnOnce", "Fn", "FnMut alone", "Copy", "Calling by value can consume the environment."),
                ("What does Vec<String>::iter_mut yield?", "&mut String", "String", "&String", "&mut str only", "The vector lends each element exclusively."),
                ("How many windows of width two fit in four items?", "3", "2", "4", "1", "Valid starting indices are 0, 1 and 2."),
            ]),
        _chapter(15, "smart-pointers", "Smart pointers and interior mutability",
            "Choose a wrapper by answering three questions. Who owns the value, who can mutate it and which threads can reach it?",
            [
                ("Break recursive size with Box",
                 "An enum needs enough room for its largest variant. Embedding another entire node inside that variant leads to an infinite size equation. A Box<Node> has a known handle size and uniquely owns the next node.",
                 """Link(7, box) -> Link(2, box) -> End
     |               |
     7       +       2       +   0
drop head -> drop tail -> release""",
                 """enum List {
    End,
    Link(i32, Box<List>),
}
fn sum(xs: &List) -> i32 {
    match xs {
        List::End => 0,
        List::Link(n, rest) => n + sum(rest),
    }
}
fn main() {
    let xs = List::Link(7, Box::new(List::Link(2, Box::new(List::End))));
    println!("{}", sum(&xs)); // Output: 9
}""",
                 "Deref coercion turns &Box<List> into &List for the recursive call. Moving the box transfers ownership of the allocation. Very long chains can exhaust the call stack during traversal or recursive destruction.",
                 "Rewrite sum with a mutable cursor and while let. Compare the allocation pattern with Vec<i32>."),
                ("Count owners and break cycles",
                 "Rc permits multiple owners on one thread. Cloning the handle increments a strong count. The last strong drop destroys the payload. Weak handles allow navigation without keeping the payload alive.",
                 """owner ----+
clone ----+--> value [strong 2]
weak .....+    after drops [0]
upgrade() -> None""",
                 """use std::rc::Rc;
fn main() {
    let name = Rc::new(String::from("ink"));
    let link = Rc::downgrade(&name);
    let other = Rc::clone(&name);
    let owners = Rc::strong_count(&name);
    drop(name);
    drop(other);
    println!("{owners} {}", link.upgrade().is_none()); // Output: 2 true
}""",
                 "A weak link can keep the allocation's bookkeeping alive after the value is gone. In a tree, let parents own children strongly and children refer back weakly. Arc uses atomic reference counting for sharing across threads when the payload permits it.",
                 "Upgrade before dropping other. Keep that result alive and predict whether the next upgrade succeeds."),
                ("Move the borrow check to runtime",
                 "Cell replaces a value through &self and can return a copy with get for Copy types. RefCell lends its contents through guards and dynamically enforces many readers or one writer.",
                 """Cell hits: 0 -> 1
RefCell: idle -> reader
try writer    -> conflict
drop reader   -> idle""",
                 """use std::cell::{Cell, RefCell};
fn main() {
    let hits = Cell::new(0);
    let log = RefCell::new(Vec::from([7]));
    hits.set(hits.get() + 1);
    let view = log.borrow();
    let blocked = log.try_borrow_mut().is_err();
    drop(view);
    log.borrow_mut().push(8);
    println!("{} {blocked}", hits.get()); // Output: 1 true
}""",
                 "Rc<RefCell<T>> combines independent policies for ownership and access. A guard's destructor releases the dynamic borrow. The non-try methods panic on conflicts. Neither Cell nor RefCell supports concurrent shared access across threads.",
                 "Replace try_borrow_mut with borrow_mut before dropping view. Identify which guard must end first."),
                ("Publish a value once",
                 "OnceLock supports initialization through a shared reference. Use it when readers need a stable result after setup. Wrap it in Arc when independent owners need to carry that same cell into worker threads.",
                 """Arc a ----+-> OnceLock [empty]
Arc b ----+      | init 21
                 | reuse 21
                 + result 42""",
                 """use std::sync::{Arc, OnceLock};
fn main() {
    let cache = Arc::new(OnceLock::new());
    let worker = Arc::clone(&cache);
    let first = worker.get_or_init(|| 21);
    let second = cache.get_or_init(|| 99);
    println!("{}", first + second); // Output: 42
}""",
                 "Only one successful initializer supplies the shared result. A panicking initializer leaves the cell uninitialized for a later attempt. For repeated coordinated updates choose a Mutex. For a plain local value start with ordinary ownership.",
                 "Replace Arc::clone with a fresh Arc containing another OnceLock. Explain the change in output."),
            ],
            [("Box", "Box::new(x)", "Own indirectly."),
             ("Rc", "Rc::clone(&p)", "Share locally."),
             ("Weak", "Rc::downgrade(&p)", "Observe without owning."),
             ("Arc", "Arc::clone(&p)", "Share with atomic counts."),
             ("Cell", "c.replace(v)", "Swap and return the old value."),
             ("RefCell", "c.try_borrow_mut()", "Attempt exclusive access."),
             ("OnceLock", "c.get_or_init(f)", "Cache one successful result.")],
            "Arc<RefCell<T>> cannot make overlapping mutations safe between threads. Arc protects its counts. Use Arc<Mutex<T>> for shared updates or move ownership to a single receiver.",
            ("Keep both handles usable by incrementing the strong count.", "Arc::clone(&cache)", "cache"),
            [
                ("What sum is printed?", "42", "120", "198", "21", "Both handles see the first initialized value."),
                ("Why is cache unavailable?", "Its handle moved into worker", "OnceLock consumed it", "Arc cannot be cloned", "The initializer panicked", "Clone the Arc to obtain a second owner."),
                ("What breaks a parent-child ownership cycle?", "A Weak back link", "A second strong link", "A larger Box", "A Cell counter", "Weak links do not keep the payload alive."),
                ("What detects conflicting RefCell borrows?", "Runtime guard tracking", "Atomic reference counts", "The allocator", "A background thread", "The cell tracks readers and writers dynamically."),
                ("What fixes recursive enum size?", "An indirect Box edge", "A lifetime annotation", "Deriving Clone", "Adding another variant", "The handle has a known size independent of the tail."),
            ]),
        _chapter(16, "concurrency-channels", "Scoped workers, channels and shared state",
            "Split work among threads, collect results deterministically and choose the synchronization needed for each shared invariant.",
            [
                ("Prove a borrowed job finishes in time",
                 "Send means ownership can cross threads safely. Sync means a shared reference can cross safely, equivalently &T is Send. These auto traits usually follow from fields. A scope joins its workers before borrowed inputs can disappear.",
                 """parent owns [1 2 | 3 4]
scope        left   right
              +10    +20
join        [11 2 | 23 4]""",
                 """use std::thread;
fn main() {
    let mut data = [1, 2, 3, 4];
    let (left, right) = data.split_at_mut(2);
    thread::scope(|s| {
        s.spawn(move || left[0] += 10);
        s.spawn(move || right[0] += 20);
    });
    println!("{data:?}"); // Output: [11, 2, 23, 4]
}""",
                 "split_at_mut gives disjoint exclusive slices, so workers need no lock. move transfers the slice handles into closures. Ordinary thread::spawn requires a 'static closure because its handle could be dropped without joining.",
                 "Give each worker a loop over its whole half. Check that reversing spawn order preserves the result."),
                ("Transfer ownership through mpsc",
                 "A multi-producer, single-consumer channel moves messages to one receiver. Clone the sending endpoint for each producer. A blocking receive waits for data or disconnection, and iteration drains buffered messages before ending.",
                 """tx1 -> 7 --+
tx2 -> 2 --+-> rx -> sort -> [2, 7]
parent tx dropped
last sender gone -> end""",
                 """use std::{sync::mpsc, thread};
fn main() {
    let (tx, rx) = mpsc::channel();
    for n in [7, 2] {
        let sender = tx.clone();
        thread::spawn(move || sender.send(n).unwrap());
    }
    drop(tx);
    let mut values: Vec<_> = rx.into_iter().collect();
    values.sort();
    println!("{values:?}"); // Output: [2, 7]
}""",
                 "Independent senders can interleave, so sort before comparing output. An unbounded channel can accumulate work faster than the receiver drains it. sync_channel bounds queued messages and can block a producer until space opens.",
                 "Try sync_channel(0) with the receiver running concurrently. Explain why joining producers before receiving can stall."),
                ("Protect a compound invariant",
                 "Arc shares ownership and Mutex grants one guard at a time. Keep both sides of a transfer under the same guard so a reader cannot observe an intermediate balance. Guard destruction releases the lock.",
                 """Arc -> Mutex [5, 0]
lock -> subtract 2
     -> add 2
drop -> visible [3, 2]""",
                 """use std::sync::{Arc, Mutex};
fn main() {
    let funds = Arc::new(Mutex::new([5, 0]));
    let worker = Arc::clone(&funds);
    std::thread::spawn(move || {
        let mut pair = worker.lock().unwrap();
        pair[0] -= 2;
        pair[1] += 2;
    }).join().unwrap();
    let snapshot = *funds.lock().unwrap();
    println!("{snapshot:?}"); // Output: [3, 2]
}""",
                 "Here unwrap deliberately stops on worker panic or lock poisoning. In a service, inspect and repair invariants before recovering. RwLock allows concurrent read guards or one writer. Its scheduling policy depends on the platform.",
                 "Switch to RwLock with write and read guards. Copy the snapshot before performing slow output."),
                ("Count independent events atomically",
                 "An atomic read-modify-write prevents lost increments. Relaxed preserves atomicity and modification order for this counter. It provides no publication guarantee for unrelated memory. The scope supplies completion before the final read.",
                 """counter 0
worker A fetch_add -> 1
worker B fetch_add -> 2
scope exit -> load 2""",
                 """use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;
fn main() {
    let hits = AtomicUsize::new(0);
    thread::scope(|s| {
        for _ in 0..2 {
            s.spawn(|| {
                hits.fetch_add(1, Ordering::Relaxed);
            });
        }
    });
    println!("{}", hits.load(Ordering::Relaxed)); // Output: 2
}""",
                 "For publication, a Release store paired with an Acquire load observing that store makes preceding writes visible to the reader. AcqRel combines roles on a read-modify-write. SeqCst adds a common total order among sequentially consistent operations. Separate loads and stores still form separate steps.",
                 "Trace two workers each loading zero before storing one. Explain why even SeqCst cannot turn that pair into one increment."),
            ],
            [("Send", "T: Send", "Transfer ownership safely."),
             ("Sync", "T: Sync", "Share references safely."),
             ("scope", "thread::scope(f)", "Join borrowed work."),
             ("channel", "mpsc::channel()", "Move messages."),
             ("Mutex", "m.lock()", "Request exclusive access."),
             ("RwLock", "r.read()", "Request shared access."),
             ("fetch_add", "a.fetch_add(1, order)", "Increment and return the previous value."),
             ("Acquire", "a.load(Ordering::Acquire)", "Observe a release publication.")],
            "Keeping the original sender alive while collecting until disconnect can block forever. Drop unused senders before draining, and account for every clone retained in worker state.",
            ("Use a legal ordering for a standalone load of the joined counter.", "load(Ordering::Relaxed)", "load(Ordering::Release)"),
            [
                ("What value follows scope exit?", "2", "0", "1", "Either 1 or 2", "Two atomic additions complete before the load."),
                ("Which operation has an invalid ordering?", "The Release load", "The Relaxed increment", "The scope exit", "The initialization", "A load cannot publish with Release. Relaxed suffices after join."),
                ("What does Sync imply?", "&T is Send", "T is Copy", "T is immutable", "T is static", "Shared references may cross thread boundaries safely."),
                ("When does a drained receiver iterator finish?", "All senders are gone", "One producer finishes", "The queue briefly empties", "A sender is cloned", "An empty connected channel can still receive messages."),
                ("What can coexist on one RwLock?", "Two read guards", "Two write guards", "One reader and one writer", "A writer and any readers", "Writes require exclusive access."),
            ]),
        _chapter(17, "async-futures", "Futures, pinning and wakeups",
            "Follow a task across suspension. Build a future that yields once, requests another poll and returns a result without a runtime dependency.",
            [
                ("Separate construction from execution",
                 "Calling an async fn constructs an anonymous Future. The compiler can store arguments, a state tag and locals live across suspension inline. Constructing that state machine requires no inherent heap allocation. Its body and executor may allocate.",
                 """answer(6) -> initial { n: 6 }
poll      -> await child
child     -> Ready(7)
parent    -> Ready(14)""",
                 """use std::{future::Future, pin::pin};
use std::task::{Context, Waker};
async fn answer(n: u32) -> u32 {
    let x = std::future::ready(n + 1).await;
    x * 2
}
fn main() {
    let mut task = pin!(answer(6));
    let mut cx = Context::from_waker(Waker::noop());
    println!("{:?}", task.as_mut().poll(&mut cx)); // Output: Ready(14)
}""",
                 "An await polls the child and can continue immediately on Ready. If the child returns Pending, the parent records where to resume and returns control. A no-op waker suffices for this always-ready child.",
                 "Replace ready(n + 1) with pending::<u32>(). Predict the first poll and explain why nothing schedules another."),
                ("Keep suspended references valid",
                 "Future::poll receives Pin<&mut Self> and a mutable Context. A suspended future may contain a reference into its own storage. Pin restricts moving the pointee through safe APIs when the type does not implement Unpin.",
                 """Pin handle -> stable storage
              + String owner
              + borrowed view
              + child state""",
                 """use std::{future::Future, task::{Context, Waker}};
async fn length() -> usize {
    let text = String::from("rust");
    let view = text.as_str();
    std::future::ready(()).await;
    view.len()
}
fn main() {
    let task = Box::pin(length());
    let mut moved = task;
    let mut cx = Context::from_waker(Waker::noop());
    println!("{:?}", moved.as_mut().poll(&mut cx)); // Output: Ready(4)
}""",
                 "Moving the pinned box handle leaves its allocation in place. pin! instead pins a local temporary. Unpin types allow ordinary movement even behind Pin. Neither choice starts an executor or makes blocking work asynchronous.",
                 "Replace Box::pin with pin! in the local scope. Explain which allocation remains inside length."),
                ("Bound the lifetime of a lock guard",
                 "A runtime such as Tokio schedules tasks. In a Tokio runtime, tokio::spawn(async move { work().await }) returns a JoinHandle. The future and its output must be Send and 'static because tasks can outlive the caller and migrate between workers.",
                 """lock -> copy snapshot
     -> guard dropped
await -> may suspend
resume -> use snapshot""",
                 """use std::{future::Future, pin::pin, sync::Mutex};
use std::task::{Context, Waker};
async fn work(lock: &Mutex<u32>) -> u32 {
    let snapshot = {
        let guard = lock.lock().unwrap();
        *guard
    };
    std::future::ready(snapshot + 1).await
}
fn main() {
    let lock = Mutex::new(8);
    let mut task = pin!(work(&lock));
    let mut cx = Context::from_waker(Waker::noop());
    println!("{:?}", task.as_mut().poll(&mut cx)); // Output: Ready(9)
}""",
                 "This local poll borrows lock. For spawn, move an owned Arc into the async block and borrow it inside. A std MutexGuard held across suspension can make the future non-Send. Blocking on a contended mutex can stall an executor thread. Use a short critical section or an async mutex when suspension under a guard is necessary.",
                 "Move the guard use past await and require the future to satisfy Send. Identify which saved field fails the bound."),
                ("Implement one cooperative yield",
                 "Pending is a promise to arrange a wake when progress becomes possible. A real I/O source registers the latest waker with its readiness mechanism. Here the future already knows it can finish on the next poll.",
                 """poll(false) -> set true
            -> wake_by_ref
            -> Pending
poll(true)  -> Ready(7)""",
                 """use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll, Waker};
struct Yield(bool);
impl Future for Yield {
    type Output = u8;
    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<u8> {
        if self.0 { return Poll::Ready(7); }
        self.0 = true;
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}
fn main() {
    let mut task = Yield(false);
    let mut cx = Context::from_waker(Waker::noop());
    let a = Pin::new(&mut task).poll(&mut cx);
    let b = Pin::new(&mut task).poll(&mut cx);
    println!("{a:?} {b:?}"); // Output: Pending Ready(7)
}""",
                 "Yield contains a bool and is Unpin, so the method can mutate the flag. The manual driver performs the known second poll explicitly because noop ignores notifications. Executors can coalesce wakes. Stop polling once Ready arrives.",
                 "Remove the wake call. Explain why this manual test still passes while an executor might leave the task suspended."),
            ],
            [("Future", "Future<Output = T>", "Describe eventual completion."),
             ("poll", "f.as_mut().poll(cx)", "Attempt progress."),
             ("pin", "pin!(f)", "Pin locally."),
             ("Pending", "Poll::Pending", "Yield control."),
             ("Ready", "Poll::Ready(v)", "Finish with a value."),
             ("Waker", "cx.waker().wake_by_ref()", "Request scheduling."),
             ("spawn", "tokio::spawn(f)", "Schedule on Tokio.")],
            "Calling a blocking sleep in a poll prevents that worker from serving other tasks. Use a runtime timer such as tokio::time::sleep(duration).await or isolate blocking work with spawn_blocking.",
            ("Return the declared Poll wrapper on completion.", "return Poll::Ready(7)", "return 7"),
            [
                ("What do the two polls print?", "Pending Ready(7)", "Ready(7) Pending", "Pending Pending", "7 7", "The first call records progress before yielding."),
                ("Why is returning 7 invalid?", "poll expects Poll<u8>", "7 exceeds u8", "Pin forbids return", "Waker owns the result", "Wrap a completed output in Poll::Ready."),
                ("What does a wake request?", "Another chance to poll", "Immediate completion", "A fresh OS thread", "A cloned future", "The executor schedules the task when it can."),
                ("What stays put when moving a pinned Box handle?", "The boxed future", "The handle variable", "The executor", "All stack frames", "The allocation retains its address."),
                ("What can prevent a Tokio task from being Send?", "Saving a std MutexGuard across await", "Owning a String", "Returning u8", "Using async move alone", "Suspension preserves live fields including the non-Send guard."),
            ]),
        _chapter(18, "advanced-lifetimes-types", "Variance, higher-ranked bounds and typestate",
            "Encode relationships that disappear at runtime. Use lifetimes to constrain borrowed views and marker types to limit which operations a caller can perform.",
            [
                ("Shorten a shared borrow safely",
                 "If 'long outlives 'short, a shared reference valid for 'long can serve where a shorter one is expected. This is covariance in the lifetime. The underlying bytes remain valid throughout the smaller region.",
                 """literal |----------------------|
local        |-----------|
result       |-------|
use                  ^""",
                 """fn choose<'a>(x: &'a str, y: &'a str) -> &'a str {
    if x.len() <= y.len() { x } else { y }
}
fn main() {
    let local = String::from("local");
    let fixed: &'static str = "ok";
    let result = choose(fixed, &local);
    println!("{result}"); // Output: ok
}""",
                 "The signature permits either result, so a caller cannot assume the literal wins. &mut T is covariant in its own borrow lifetime but invariant in T. Otherwise a writer could store a short reference into a slot promising 'static. Function arguments are contravariant in their input types.",
                 "Return result from a block that owns local and print it outside. Explain why even this literal winner cannot escape."),
                ("Require a callback for every borrow",
                 "A higher-ranked trait bound places the lifetime binder inside the callback requirement. The helper chooses a fresh borrow for each invocation. An output tied to that borrow can be inspected before the corresponding temporary dies.",
                 """for<'a> fn(&'a str) -> &'a str
local A -> slice A -> len 1
local B -> slice B -> len 2
owned lengths -> 3""",
                 """fn measure<F>(f: F) -> usize
where F: for<'a> Fn(&'a str) -> &'a str {
    let a = String::from(" x ");
    let first = f(&a).len();
    let b = String::from(" yz ");
    first + f(&b).len()
}
fn main() {
    println!("{}", measure(str::trim)); // Output: 3
}""",
                 "A single lifetime parameter on measure chosen by its caller might outlive both local strings. The universal bound instead requires f to work even with very short borrows. A function accepting only &'static str cannot satisfy it.",
                 "Substitute a named identity function. Compare byte lengths before and after trimming."),
                ("Give identical representations distinct meanings",
                 "A type alias preserves identity. A tuple struct creates a new nominal type. PhantomData can distinguish generic tags without storing a value of the tag type, making identifiers from different tables incompatible.",
                 """Id<User>   [42 | zero-sized marker]
Id<Order>  [42 | zero-sized marker]
same bits       distinct types
lookup accepts User only""",
                 """use std::marker::PhantomData;
struct User;
struct Order;
struct Id<T>(u64, PhantomData<fn() -> T>);
fn lookup(id: Id<User>) -> u64 { id.0 }
fn main() {
    let user = Id::<User>(42, PhantomData);
    let order = Id::<Order>(42, PhantomData);
    assert_eq!(user.0, order.0);
    println!("{}", lookup(user)); // Output: 42
}""",
                 "The function-return marker is covariant in T and models no ownership of T. PhantomData<T> models ownership for compiler analyses including auto traits. PhantomData<&'a T> can record a logical shared borrow. Markers alone cannot prove a raw address valid.",
                 "Pass order to lookup. Then replace both IDs with u64 aliases and see which protection disappears."),
                ("Make validation consume the old state",
                 "A typestate API uses different instantiations of one generic type as states. A transition takes self and returns a new instantiation. Only the checked state exposes the operation that depends on validation.",
                 """Form<Draft> --check--> Option
                        | None -> reject
                        + Some(Form<Checked>)
                               -> submit""",
                 """use std::marker::PhantomData;
struct Draft;
struct Checked;
struct Form<S>(String, PhantomData<S>);
impl Form<Draft> {
    fn check(self) -> Option<Form<Checked>> {
        if self.0.trim().is_empty() { return None; }
        Some(Form(self.0, PhantomData))
    }
}
impl Form<Checked> {
    fn submit(self) -> String { self.0 }
}
fn main() {
    let draft = Form::<Draft>("ink".into(), PhantomData);
    let ready = draft.check().expect("nonempty fixture");
    println!("{}", ready.submit()); // Output: ink
}""",
                 "Moving the String transfers the existing buffer. The check still runs at runtime, while method availability follows from the type. In a library keep fields private inside a module and expose only a draft constructor so clients cannot forge Checked.",
                 "Use whitespace input and handle None without panic. Then try submitting the original draft after check."),
            ],
            [("outlives", "'a: 'b", "Require a to cover b."),
             ("shared", "&'a T", "Covariant in both parameters."),
             ("exclusive", "&'a mut T", "Invariant in T."),
             ("HRTB", "for<'a> Fn(&'a str)", "Accept every input lifetime."),
             ("newtype", "struct UserId(u64);", "Introduce type identity."),
             ("marker", "PhantomData<T>", "Model a logical field."),
             ("typestate", "impl Form<Checked>", "Limit available methods.")],
            "Replacing a universal bound with a 'static input requirement rejects local buffers. Put for<'a> on the callable when the helper chooses how long to lend each value.",
            ("Perform validation and extract the checked form before submitting.", "draft.check().expect(\"nonempty fixture\")", "draft"),
            [
                ("What is submitted?", "ink", "Draft", "Checked", "Some(ink)", "The transition moves the original text through a successful check."),
                ("Why is submit unavailable?", "ready is still Form<Draft>", "String is empty", "PhantomData allocates", "submit needs mut", "Only Form<Checked> defines submit."),
                ("Why is &mut T invariant in T?", "Writes must preserve the slot type", "It always owns T", "It forbids reading", "It requires static storage", "Substituting a shorter reference could corrupt a longer-lived slot."),
                ("Who selects each borrow under a for<'a> callback bound?", "The code invoking the callback", "The allocator", "Only the original caller of measure", "A global timer", "The callback must work for every valid lifetime."),
                ("What creates distinct IDs from u64?", "Separate newtype structs", "Two aliases", "Two variable names", "Different literals", "Nominal types prevent accidental interchange."),
            ]),
        _chapter(19, "macros-metaprog", "Declarative macros and procedural derives",
            "Read a macro as a small grammar. Match tokens, inspect the expansion and decide when a syntax tree transformation deserves a procedural macro.",
            [
                ("Match fragments and emit syntax",
                 "macro_rules! tries arms in order and expands the first successful match. A fragment specifier tells the parser what grammar to accept. Capture a name, a type and an expression separately to generate a typed binding.",
                 """bind!(n, u32, 2 + 3)
      |  |    + expr
      |  + ty
      + ident -> let n: u32 = 2 + 3""",
                 """macro_rules! bind {
    ($name:ident, $kind:ty, $value:expr) => {
        let $name: $kind = $value;
    };
}
fn main() {
    bind!(n, u32, 2 + 3);
    println!("{n}"); // Output: 5
}""",
                 "The matcher sees tokens before ordinary type checking. A syntactically valid expression can still fail to match the generated binding's type. A tt consumes one token tree, including an entire balanced delimited group.",
                 "Pass a tuple type and tuple expression. Try replacing expr with tt for an ungrouped 2 + 3 and then group it."),
                ("Respect hygiene and evaluation count",
                 "Declarative macros use mixed-site hygiene. Local bindings introduced inside the expansion have their own syntax context. An identifier supplied by the caller retains its call-site meaning. Evaluate an effectful expression once before reusing its value.",
                 """caller tmp = 10
next() -> Some(3) -> macro tmp
macro tmp + macro tmp -> 6
caller tmp unchanged""",
                 """macro_rules! twice {
    ($e:expr) => {{
        let tmp = $e;
        tmp + tmp
    }};
}
fn main() {
    let tmp = 10;
    let mut it = [3, 4].into_iter();
    let n = twice!(it.next().unwrap());
    println!("{tmp} {n}"); // Output: 10 6
}""",
                 "The inner braces produce a block expression. The temporary here holds a Copy integer. For non-Copy values choose borrowing or explicit cloning as appropriate. An exported macro can use $crate to refer to a visible helper in its defining crate.",
                 "Expand to $e + $e instead. Predict the sum and how many items remain in it."),
                ("Consume a token stream recursively",
                 "A token-tree muncher recognizes a prefix and passes the remaining trees to another invocation. Put a terminating arm first and ensure each recursive step consumes input. This grammar accepts repeated add commands.",
                 """add 2; add 5;
2 + (add 5;)
2 + (5 + empty)
2 + (5 + 0)""",
                 """macro_rules! total {
    () => { 0 };
    (add $n:expr; $($tail:tt)*) => {
        $n + total!($($tail)*)
    };
}
fn main() {
    let n = total!(add 2; add 5;);
    println!("{n}"); // Output: 7
}""",
                 "The semicolon delimits each expression. Repeated tt fragments preserve the rest without parsing it prematurely. Repeatedly matching a shrinking tail can be quadratic and hit recursion limits. Prefer ordinary repetition for uniform lists.",
                 "Add a subtract command with a negative contribution. Check that the recursive tail is still added."),
                ("Distinguish repetition from a derive",
                 "For a comma-separated list, capture repeated expressions directly. The standard Debug derive illustrates a different mechanism. It generates an implementation for the declared type, so the list can be formatted without a handwritten formatter.",
                 """derive(Debug) + Point -> impl Debug
points!(2, 5,) -> [Point(2), Point(5)]
formatter -> visit each element
stdout -> debug list""",
                 """#[derive(Debug)]
struct Point(i32);
macro_rules! points {
    ($($x:expr),+ $(,)?) => {
        [$(Point($x)),+]
    };
}
fn main() {
    let data = points!(2, 5,);
    assert_eq!(data[0].0, 2);
    println!("{data:?}"); // Output: [Point(2), Point(5)]
}""",
                 "A custom derive lives in a proc-macro crate. A function marked #[proc_macro_derive(Name)] receives a proc_macro::TokenStream, parses the item, and returns tokens appended beside it. Preserve generics and where clauses in generated impls. Function-like and attribute macros instead replace their invocation or annotated item.",
                 "Remove Debug and read the formatting diagnostic. Try points!() and identify the repetition operator requiring at least one item."),
            ],
            [("expr", "$e:expr", "Capture an expression."),
             ("ty", "$t:ty", "Capture type syntax."),
             ("ident", "$i:ident", "Capture an identifier fragment."),
             ("tt", "$x:tt", "Capture one token tree."),
             ("repeat", "$($x:expr),+", "Match a nonempty list."),
             ("optional", "$(,)?", "Allow one trailing comma."),
             ("derive", "#[derive(Debug)]", "Generate a trait implementation."),
             ("origin", "$crate", "Resolve the defining crate.")],
            "Writing a literal local name inside a macro and expecting the caller to access it runs into hygiene. Capture the caller's identifier as $name:ident and emit that metavariable in the binding.",
            ("Allow the optional trailing delimiter without accepting an empty list.", ",+ $(,)?", ",+"),
            [
                ("How does Debug render the array?", "[Point(2), Point(5)]", "[2, 5]", "Point(7)", "[Point(5)]", "Each captured expression constructs one tuple struct."),
                ("Why does the macro reject this invocation?", "An unmatched trailing comma", "Debug cannot format arrays", "Point lacks Copy", "The list is empty", "The separator requires another expression unless an optional comma is allowed."),
                ("Which matches a whole balanced group as one tree?", "tt", "ident", "literal", "lifetime", "Delimiters group the inner stream into one token tree."),
                ("How can a macro avoid evaluating an input twice?", "Bind it once to a temporary", "Repeat the expression", "Change its name", "Add a second arm", "Both uses can then read the saved result."),
                ("What does a custom derive return?", "Tokens for additional items", "A runtime instance", "A vtable address", "Machine code bytes", "The compiler incorporates generated items alongside the original declaration."),
            ]),
        _chapter(20, "unsafe-ffi-vm", "Unsafe boundaries, C interfaces and a safe bytecode VM",
            "Write down the obligations behind a raw read and a foreign call. Then build a stack machine that treats every byte as untrusted and reports invalid programs safely.",
            [
                ("Audit the five unsafe capabilities",
                 "An unsafe context can dereference raw pointers, call unsafe functions or methods, access or modify mutable statics, and read union fields. The fifth capability is implementing an unsafe trait with unsafe impl. Ordinary type and borrow checks still apply.",
                 """owned [7, 9]
       ^  ^
base --+  |
add(1) ---+ -> copy 9
owner remains alive""",
                 """fn second(bytes: &[u8]) -> Option<u8> {
    if bytes.len() < 2 { return None; }
    let base = bytes.as_ptr();
    // SAFETY: index 1 is inside this live shared slice
    // of initialized bytes. u8 has alignment one.
    Some(unsafe { *base.add(1) })
}
fn main() {
    println!("{:?}", second(&[7, 9])); // Output: Some(9)
}""",
                 "Creating the raw pointer here is safe. The read requires a live allocation, valid provenance, alignment, initialization and compatible access. A safe wrapper must discharge these obligations for every safe caller. In production use bytes.get(1).copied() for this operation.",
                 "Test the safe wrapper with empty and singleton slices. Explain which guard establishes the in-bounds offset."),
                ("Specify the C boundary separately from layout",
                 "extern \"C\" selects the calling convention. repr(C) requests C-compatible field layout for a matching struct on the target. Agree on exact field widths, alignment, padding, ownership and error reporting with the other side.",
                 """C pair { uint32_t x, y }
       | matching target ABI
Rust Pair { x: u32, y: u32 }
       + -> max -> u32""",
                 """#[repr(C)]
struct Pair { x: u32, y: u32 }
extern "C" fn maximum(p: Pair) -> u32 {
    p.x.max(p.y)
}
fn main() {
    let call: extern "C" fn(Pair) -> u32 = maximum;
    println!("{}", call(Pair { x: 4, y: 8 })); // Output: 8
}""",
                 "This local function exercises the ABI without linking an external symbol. An imported declaration such as unsafe extern \"C\" { fn consume(p: *const u8, n: usize); } requires a matching linked definition. Document pointer validity, retention and who frees memory. Keep panics from crossing a non-unwinding boundary.",
                 "Sketch the matching C header using uint32_t. Explain why embedding a Rust String would introduce a separate layout and ownership problem."),
                ("Define the machine before writing the loop",
                 "Use opcode 1 followed by one unsigned byte to push a literal. Opcode 2 pops two operands and pushes their sum. End of input succeeds only with one remaining value. Read instructions through a slice iterator so the cursor cannot step past the buffer.",
                 """pc  bytes   stack after
0   1 7     [7]
2   1 5     [7, 5]
4   2       [12]""",
                 """fn literal(code: &[u8]) -> Result<u8, &'static str> {
    let mut input = code.iter().copied();
    match input.next() {
        Some(1) => input.next().ok_or("truncated"),
        Some(_) => Err("expected push"),
        None => Err("empty"),
    }
}
fn main() {
    println!("{:?}", literal(&[1])); // Output: Err("truncated")
}""",
                 "A byte has a role determined by the cursor. The 2 in [1, 2] is data. The same 2 at an instruction boundary is addition. A missing immediate is a decoding error, whereas a missing operand is a stack error.",
                 "Trace [1, 2, 2] and mark the instruction that requests a second operand from a one-element stack."),
                ("Execute checked bytecode",
                 "Keep the stack private to one run. Each iteration consumes at least one byte, so execution terminates after at most code.len() iterations. Use checked arithmetic for identical behavior in debug and optimized builds.",
                 """[1 7 1 5 2] -> Ok(12)
[2]         -> underflow
[1 255 1 1 2] -> overflow
[1 7 1 5]   -> depth error""",
                 """fn run(code: &[u8]) -> Result<u8, &'static str> {
    let mut input = code.iter().copied();
    let mut stack = Vec::<u8>::new();
    while let Some(op) = input.next() {
        match op {
            1 => stack.push(input.next().ok_or("truncated")?),
            2 => {
                let b = stack.pop().ok_or("underflow")?;
                let a = stack.pop().ok_or("underflow")?;
                stack.push(a.checked_add(b).ok_or("overflow")?);
            }
            _ => return Err("opcode"),
        }
    }
    match stack.as_slice() {
        [value] => Ok(*value),
        _ => Err("depth"),
    }
}
fn main() {
    assert_eq!(run(&[2]), Err("underflow"));
    assert_eq!(run(&[1]), Err("truncated"));
    assert_eq!(run(&[1, 255, 1, 1, 2]), Err("overflow"));
    assert_eq!(run(&[9]), Err("opcode"));
    assert_eq!(run(&[]), Err("depth"));
    println!("{:?}", run(&[1, 7, 1, 5, 2])); // Output: Ok(12)
}""",
                 "A failed second pop discards the private machine, so callers never see partially modified state. Peak stack space grows linearly with input. For a service, cap input and stack size before accepting large jobs. Adding jumps would also require an instruction budget.",
                 "Add checked subtraction as opcode 3. Test 7 minus 5 and the reversed order to verify operand order and underflow handling."),
            ],
            [("raw pointer", "slice.as_ptr()", "Obtain a borrowed address."),
             ("offset", "ptr.add(i)", "Offset within an allocation under its contract."),
             ("layout", "#[repr(C)]", "Select C field layout."),
             ("ABI", 'extern "C" fn', "Select the C calling convention."),
             ("ok_or", "item.ok_or(err)", "Turn absence into failure."),
             ("pop", "stack.pop()", "Remove an optional operand."),
             ("checked_add", "a.checked_add(b)", "Detect arithmetic overflow."),
             ("slice pattern", "[value]", "Require exactly one item.")],
            "Checking a foreign pointer only for null leaves dangling, misaligned and incorrectly sized inputs possible. Require the caller to guarantee validity for the entire access and expose a safe slice API only after those obligations are established.",
            ("Extract the checked sum or propagate an overflow error before pushing.", 'a.checked_add(b).ok_or("overflow")?', "a.checked_add(b)"),
            [
                ("What does the final program print?", "Ok(12)", "Ok(2)", "Err(underflow)", "Ok(75)", "The machine pushes 7 and 5 then adds them."),
                ("Why is the addition rejected at compile time?", "push receives Option<u8>", "The Vec is immutable", "The cursor is shared", "u8 cannot add", "Convert None to an error and extract the byte with ?."),
                ("Which operation needs an unsafe context here?", "Dereferencing a raw pointer", "Calling slice.get", "Matching a slice", "Creating a Vec", "The compiler cannot establish raw pointer validity on its own."),
                ("What does repr(C) specify for Pair?", "C-compatible struct layout", "Pointer lifetime", "An exported symbol name", "A heap allocator", "Layout and calling convention are separate agreements."),
                ("Why does this VM terminate on finite input?", "Every step consumes bytes without jumps", "Every byte pushes", "The stack never grows", "Unsafe is disabled", "The number of unread bytes strictly decreases."),
            ]),
    ]
