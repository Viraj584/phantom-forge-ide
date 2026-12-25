import { useMemo, useState } from "react";
import { BookMarked, Search, X, Code2, Columns4 } from "lucide-react";
import type { Language } from "../../shared/api-types";

interface RosettaRow {
  concept: string;
  python: string;
  rust: string;
  cpp: string;
  c: string;
}

const ROSETTA_ROWS: RosettaRow[] = [
  {
    concept: "Immutable / Mutable Var",
    python: "x = 10  # rebindable ref",
    rust: "let x = 10; let mut y = 20;",
    cpp: "const int x = 10; int y = 20;",
    c: "const int x = 10; int y = 20;",
  },
  {
    concept: "Dynamic Array / Slice",
    python: "xs = [1, 2]; xs.append(3); xs[1:]",
    rust: "let mut v = vec![1, 2]; v.push(3); &v[1..]",
    cpp: "std::vector<int> v{1,2}; v.push_back(3); std::span(v).subspan(1)",
    c: "int *v = malloc(n*sizeof *v); realloc(v, ...); free(v);",
  },
  {
    concept: "Hash Map / Dict",
    python: "d = {}; d[k] = d.get(k, 0) + 1",
    rust: "*map.entry(k).or_insert(0) += 1;",
    cpp: "std::unordered_map<std::string,int> m; ++m[k];",
    c: "No stdlib map — sorted array + bsearch() or open-addressing table",
  },
  {
    concept: "Filter + Map Pipeline",
    python: "[x*2 for x in xs if x > 0]",
    rust: "xs.iter().filter(|&&x| x>0).map(|x| x*2).collect::<Vec<_>>()",
    cpp: "xs | std::views::filter([](int x){return x>0;}) | std::views::transform(...)",
    c: "for (size_t i=0; i<n; i++) if (xs[i]>0) out[m++] = xs[i]*2;",
  },
  {
    concept: "Pattern Match / Switch",
    python: "match cmd: case ['run', x]: ...",
    rust: "match opt { Some(v) if v>0 => v, _ => 0 }",
    cpp: "std::visit(overloaded{ [](int i){...}, [](auto& s){...} }, var);",
    c: "switch (v.tag) { case K_INT: ...; break; default: break; }",
  },
  {
    concept: "Error Handling",
    python: "try: ... except ValueError as e:",
    rust: "fn f() -> Result<T, E> { let x = g()?; Ok(x) }",
    cpp: "std::optional<T> / std::expected<T,E> / throw std::runtime_error(...)",
    c: "Return int status (0=ok, -1=err) + errno / out-pointer + goto cleanup",
  },
  {
    concept: "Lambda / Closure",
    python: "fn = lambda x: x + k",
    rust: "let f = |x: i32| x + k;  // Fn / FnMut / FnOnce",
    cpp: "auto f = [k](int x) { return x + k; };",
    c: "typedef int (*Op)(int, void *ctx);  // fn ptr + void* context",
  },
  {
    concept: "Struct + Methods / Traits",
    python: "@dataclass class Pt: x: int; def norm(self): ...",
    rust: "struct Pt { x: i32 } impl Pt { fn norm(&self) -> i32 { ... } }",
    cpp: "struct Pt { int x; int norm() const { ... } };",
    c: "struct Pt { int x; }; int pt_norm(const struct Pt *p);",
  },
  {
    concept: "Ownership / RAII Cleanup",
    python: "with open(p) as f: ...  (refcount + GC)",
    rust: "Drop runs deterministically at scope exit; move by default",
    cpp: "std::unique_ptr<T> + ~Destructor() runs LIFO at scope exit",
    c: "Manual malloc()/free(), fclose() via single-exit `goto cleanup:`",
  },
  {
    concept: "Generics / Polymorphism",
    python: "def top[T](xs: Sequence[T]) -> T:  # duck typing",
    rust: "fn top<T: PartialOrd>(xs: &[T]) -> Option<&T>",
    cpp: "template<std::totally_ordered T> T top(std::span<const T> xs)",
    c: "void * + size_t elem_size + cmp fn ptr (like qsort) or _Generic",
  },
  {
    concept: "Strings & Formatting",
    python: "f'{name}: {val:.2f}'",
    rust: "format!(\"{name}: {val:.2}\")  (&str slice vs String heap)",
    cpp: "std::string_view (borrow) vs std::string (own); std::cout / std::format",
    c: "char buf[64]; snprintf(buf, sizeof buf, \"%s: %.2f\", name, val);",
  },
  {
    concept: "Concurrency Primitive",
    python: "await asyncio.gather(...) / ThreadPoolExecutor",
    rust: "std::thread::scope(|s| s.spawn(|| ...)) / Arc<Mutex<T>>",
    cpp: "std::jthread + std::atomic<T> / std::scoped_lock",
    c: "pthread_create + pthread_mutex_lock / <stdatomic.h>",
  },
];

interface SyntaxRow {
  topic: string;
  syntax: string;
  note: string;
  sample?: string;
}

const SHEETS: Record<Language, { title: string; sections: { heading: string; rows: SyntaxRow[] }[] }> = {
  python: {
    title: "Python 3.13+ Complete Syntax Reference",
    sections: [
      {
        heading: "Declarations, Literals & Assignment",
        rows: [
          { topic: "Binding & Type Hint", syntax: "count: int = 42", note: "Variables are sticky-note references; hints stored in __annotations__." },
          { topic: "Unpacking & Star", syntax: "head, *mid, tail = [1, 2, 3, 4]", note: "*mid always captures a list." },
          { topic: "Walrus Operator", syntax: "if (n := len(items)) > 0:", note: "Assigns and evaluates inline inside expressions." },
          { topic: "None & Singletons", syntax: "if val is None: ...", note: "Always use `is None` / `is not None`, never `== None`." },
        ],
      },
      {
        heading: "Control Flow & Pattern Matching",
        rows: [
          { topic: "If / Elif / Ternary", syntax: "x = 'ok' if score >= 60 else 'retry'", note: "Chained comparisons work natively: `0 <= x < 10`." },
          { topic: "Loops & Enumerate", syntax: "for i, v in enumerate(xs, start=1):", note: "Loop `else:` runs only if loop finished without `break`." },
          { topic: "Zip Strict (3.10+)", syntax: "for a, b in zip(xs, ys, strict=True):", note: "Raises ValueError if lengths mismatch instead of silently truncating." },
          { topic: "Match / Case (3.10+)", syntax: "match cmd: case ['run', target] if target: ...", note: "Structural pattern matching with destructuring and guards." },
        ],
      },
      {
        heading: "Functions, Comprehensions & Classes",
        rows: [
          { topic: "Full Signature", syntax: "def fn(pos, /, std, *args, kw=1, **kwargs) -> str:", note: "`/` = positional-only; `*` = keyword-only. Never use mutable default `=[]`!" },
          { topic: "Comprehensions", syntax: "{k: v*2 for k, v in d.items() if v > 0}", note: "Use `(x for x in xs)` for lazy O(1)-RAM generator expressions." },
          { topic: "Dataclass", syntax: "@dataclass(frozen=True, slots=True)", note: "Immutable value object with auto __init__/__repr__/__eq__ and low RAM." },
          { topic: "Context & Async", syntax: "with open(p) as f: / async for tok in stream:", note: "Deterministic cleanup and non-blocking I/O streaming." },
        ],
      },
      {
        heading: "Formatting & Top Built-ins",
        rows: [
          { topic: "f-strings", syntax: "f'{name:<10} {val:,.2f} {x=}'", note: "`{x=}` prints both expression and value for fast debugging." },
          { topic: "Dict Merge (3.9+)", syntax: "merged = defaults | overrides", note: "Non-mutating union; right-hand keys win." },
          { topic: "Safe Copy", syntax: "b = a.copy()  # or copy.deepcopy(a)", note: "Prevents shared-reference mutation bugs." },
        ],
      },
    ],
  },
  rust: {
    title: "Rust (2021/2024) Complete Syntax Reference",
    sections: [
      {
        heading: "Bindings, Mutability & Types",
        rows: [
          { topic: "Immutable / Mutable", syntax: "let x = 5; let mut hp: i32 = 100;", note: "Immutable by default; shadowing (`let x = x + 1;`) can change type." },
          { topic: "Constants", syntax: "const MAX_STEPS: usize = 256;", note: "Compile-time inlined; explicit type required." },
          { topic: "Scalar Types", syntax: "i8..i128, u8..u128, isize, usize, f32, f64, bool, char", note: "`char` is a 4-byte Unicode scalar value; numeric suffixes `42u64`." },
          { topic: "Tuples & Arrays", syntax: "let p: (i32, &str) = (1, \"ok\"); let a = [0u8; 16];", note: "Fixed-size stack arrays; slices borrow as `&[T]`." },
        ],
      },
      {
        heading: "Expressions, Control Flow & Patterns",
        rows: [
          { topic: "Blocks Return Value", syntax: "let y = { let a = 3; a * 2 };", note: "Omit trailing semicolon to return expression value; `;` yields `()`." },
          { topic: "If / Loop Expressions", syntax: "let v = loop { if done { break 42; } };", note: "`'outer: loop` labels let `break 'outer` exit nested loops." },
          { topic: "Exhaustive Match", syntax: "match opt { Some(v) if v > 0 => v, _ => 0 }", note: "Compiler enforces every variant is handled." },
          { topic: "if let / let-else", syntax: "let Some(x) = map.get(&k) else { return; };", note: "Early-exit unpacking without deep nesting." },
        ],
      },
      {
        heading: "Ownership, Borrowing, Structs & Traits",
        rows: [
          { topic: "Borrows", syntax: "fn read(s: &str) / fn edit(v: &mut Vec<i32>)", note: "Either many `&T` OR one `&mut T` — never both active simultaneously." },
          { topic: "Lifetimes", syntax: "fn longer<'a>(a: &'a str, b: &'a str) -> &'a str", note: "Compile-time proof connecting output borrow to input borrow." },
          { topic: "Struct + Impl", syntax: "#[derive(Debug, Clone)] struct User { id: u64 }", note: "`&self` borrows, `&mut self` mutates, `self` consumes ownership." },
          { topic: "Traits & Dispatch", syntax: "fn run(t: &impl Tool)  vs  Vec<Box<dyn Tool>>", note: "`impl Trait` monomorphizes (zero cost); `dyn Trait` is a 16B fat pointer." },
        ],
      },
      {
        heading: "Errors, Iterators & Formatting",
        rows: [
          { topic: "Error Propagation", syntax: "let n: u16 = raw.trim().parse()?;", note: "`?` returns `Err(e.into())` early via `From` trait." },
          { topic: "Iterator Fusion", syntax: "xs.iter().filter(|&&x| x > 0).map(|x| x*2).collect::<Vec<_>>()", note: "Zero intermediate allocation under `-O`." },
          { topic: "Formatting", syntax: "println!(\"{name}: {val:?} {val:#?}\");", note: "`{}` = Display, `{:?}` = Debug, `{:#?}` = pretty Debug." },
        ],
      },
    ],
  },
  c: {
    title: "C17 Complete Syntax Reference",
    sections: [
      {
        heading: "Types, Qualifiers & Literals",
        rows: [
          { topic: "Exact-Width Ints", syntax: "int32_t, uint64_t, size_t, uintptr_t", note: "Include `<stdint.h>` & `<stddef.h>` for portable sizes." },
          { topic: "Const Pointers", syntax: "const int *p (read-only data) vs int *const p (fixed addr)", note: "Read right-to-left: pointer to const int vs const pointer to int." },
          { topic: "Storage Classes", syntax: "static int helper(void);  // file-private", note: "File-scope `static` prevents linker symbol collisions." },
          { topic: "Size & Align", syntax: "sizeof(arr) / sizeof(arr[0]), _Alignof(T), offsetof(S, f)", note: "Never use `sizeof` on a decayed array function parameter!" },
        ],
      },
      {
        heading: "Control Flow, Operators & Bitwise",
        rows: [
          { topic: "Precedence Trap", syntax: "if ((flags & MASK) == MASK)", note: "`==` binds tighter than `&`! Always parenthesize bitwise checks." },
          { topic: "Switch & Break", syntax: "switch (tag) { case A: ...; break; default: break; }", note: "Missing `break;` falls through into the next case." },
          { topic: "Structured Cleanup", syntax: "if (!p) goto cleanup; ... cleanup: free(a); return rc;", note: "Idiomatic C single-exit error cleanup pattern." },
          { topic: "Bitwise Idioms", syntax: "x |= 1u<<k; x &= ~(1u<<k); x ^= 1u<<k;", note: "Always use unsigned `1u` to avoid signed-shift UB." },
        ],
      },
      {
        heading: "Pointers, Structs, Heap & Fn Pointers",
        rows: [
          { topic: "Address & Deref", syntax: "int *p = &x; *p = 99; s_ptr->field = 1;", note: "`a[i]` is identical to `*(a + i)`; `p + 1` adds `sizeof(*p)`." },
          { topic: "Safe Heap Realloc", syntax: "void *tmp = realloc(p, n); if (!tmp) { free(p); return 1; } p = tmp;", note: "Never overwrite `p` directly before checking NULL." },
          { topic: "Function Pointer", syntax: "typedef int (*Op)(int, int); Op f = add;", note: "Always `typedef` function pointer signatures for readability." },
          { topic: "Safe Strings/IO", syntax: "snprintf(buf, sizeof(buf), \"%s\", s); fgets(buf, sizeof(buf), stdin);", note: "Always leave +1 byte for `'\\0'`; never use `gets`/`strcpy`." },
        ],
      },
      {
        heading: "Preprocessor, Atomics & Formats",
        rows: [
          { topic: "printf Specifiers", syntax: "%d (int), %zu (size_t), %lld (long long), %p ((void*)ptr), 0x%x", note: "Mismatched format specifiers are Undefined Behavior." },
          { topic: "Safe Inline & Assert", syntax: "static inline int sqr(int x) { return x*x; } _Static_assert(cond, msg);", note: "Prefer `static inline` over function-like `#define` macros." },
          { topic: "C11 Atomics", syntax: "_Atomic int n = 0; atomic_fetch_add(&n, 1);", note: "Use `<stdatomic.h>` or mutexes; `volatile` is NOT thread-safe." },
        ],
      },
    ],
  },
  cpp: {
    title: "Modern C++20/23 Complete Syntax Reference",
    sections: [
      {
        heading: "Initialization, Types & Bindings",
        rows: [
          { topic: "Brace Init & Auto", syntax: "int x{42}; auto name = std::string{\"Forge\"};", note: "`{}` prevents silent narrowing conversions." },
          { topic: "Structured Bindings", syntax: "for (const auto& [k, v] : map)", note: "Unpacks pairs, tuples, arrays, and public structs cleanly." },
          { topic: "If with Initializer", syntax: "if (auto it = m.find(k); it != m.end()) { ... }", note: "Keeps `it` tightly scoped to the `if`/`else` block." },
          { topic: "Constexpr / Consteval", syntax: "constexpr int sq(int x) { return x * x; }", note: "Evaluates at compile time when given constant arguments." },
        ],
      },
      {
        heading: "References, RAII & Smart Pointers",
        rows: [
          { topic: "Parameter Passing", syntax: "void f(int cheap, const std::string& read, std::string_view slice, int& out)", note: "Use `std::string_view` & `std::span<const T>` for zero-copy reads." },
          { topic: "Unique & Shared", syntax: "auto p = std::make_unique<Node>(args...);", note: "Rule of Zero: never write raw `new` or `delete`." },
          { topic: "Move Semantics", syntax: "auto b = std::move(a);  // O(1) steal cast", note: "Never write `return std::move(local);` — it breaks NRVO!" },
          { topic: "Explicit & Override", syntax: "explicit Box(int n); virtual ~Base() = default; void run() override;", note: "Every polymorphic base class MUST have a `virtual` destructor." },
        ],
      },
      {
        heading: "Lambdas, Ranges, Templates & Concepts",
        rows: [
          { topic: "Lambda Anatomy", syntax: "[val, &ref](int x) mutable -> int { return x + val; }", note: "Never escape a `[&]` lambda outliving local stack vars." },
          { topic: "C++20 Ranges", syntax: "auto out = v | views::filter(p) | views::transform(f);", note: "Lazy pipeline with zero intermediate `vector` allocations." },
          { topic: "Concepts & Requires", syntax: "template <std::integral T> T clamp_v(T x, T lo, T hi);", note: "Clear compile-time type constraints with readable errors." },
          { topic: "Fold Expressions", syntax: "template <class... Ts> auto sum(Ts... xs) { return (xs + ...); }", note: "Concise variadic template expansion in one line." },
        ],
      },
      {
        heading: "Algebraic Types & Concurrency",
        rows: [
          { topic: "Optional & Variant", syntax: "std::optional<int> opt; opt.value_or(0); std::visit(fn, var);", note: "Stack-allocated nullable & sum types without heap allocation." },
          { topic: "RAII Concurrency", syntax: "std::jthread t(fn); std::scoped_lock lk(m1, m2); std::atomic<int> c{0};", note: "`jthread` auto-joins on scope exit; `scoped_lock` prevents deadlocks." },
        ],
      },
    ],
  },
  javascript: {
    title: "Modern JavaScript (ES2024+) Quick Syntax Reference",
    sections: [
      {
        heading: "Bindings, Operators & Destructuring",
        rows: [
          { topic: "Declarations", syntax: "const cfg = { retries: 0 }; let count = 1;", note: "Never use `var`. `const` locks binding, not object properties." },
          { topic: "Nullish & Optional", syntax: "const r = cfg?.retries ?? 3;", note: "`??` preserves `0`, `''`, `false` (unlike `||`). Always use `===`." },
          { topic: "Deep Clone", syntax: "const copy = structuredClone(obj);", note: "Native deep clone for objects, arrays, Map, Set, Date." },
        ],
      },
      {
        heading: "Collections, Functions & Async",
        rows: [
          { topic: "Immutable Array Ops", syntax: "nums.toSorted((a, b) => a - b)", note: "Always pass `(a,b)=>a-b` for numbers! `.toSorted()` doesn't mutate." },
          { topic: "Map & Set", syntax: "const m = new Map(); m.set(k, (m.get(k) ?? 0) + 1);", note: "Faster & safer than `{}` for dynamic keys." },
          { topic: "Parallel Async", syntax: "const [a, b] = await Promise.all([f1(), f2()]);", note: "Use `Promise.allSettled` to collect partial failures safely." },
        ],
      },
    ],
  },
  asm_x86_64: {
    title: "Linux x86-64 (Intel Syntax, SysV ABI) Quick Reference",
    sections: [
      {
        heading: "Registers & Calling Convention",
        rows: [
          { topic: "Function Args (1..6)", syntax: "rdi, rsi, rdx, rcx, r8, r9 -> return rax", note: "Floats use `xmm0..xmm7`." },
          { topic: "Linux Syscalls", syntax: "rax=nr; rdi, rsi, rdx, r10, r8, r9; syscall", note: "`syscall` clobbers `rcx` and `r11`! `1`=write, `0`=read, `60`=exit." },
          { topic: "Callee-Saved", syntax: "rbx, rbp, r12, r13, r14, r15", note: "Must `push`/`pop` if modified inside a function." },
        ],
      },
      {
        heading: "Core Instructions & Jumps",
        rows: [
          { topic: "mov vs lea", syntax: "mov rax, [rbx+8] (load RAM) vs lea rax, [rbx+8] (addr math)", note: "Writing 32-bit `eax` auto-zeroes upper 32 bits of `rax`." },
          { topic: "Unsigned div", syntax: "xor rdx, rdx; div rcx  # rax=quot, rdx=rem", note: "Always zero `rdx` before `div` (or `cqo` before `idiv`)." },
          { topic: "Signed vs Unsigned", syntax: "jl/jg (signed)  vs  jb/ja (unsigned)", note: "Use `cmovcc` for branchless selection." },
        ],
      },
    ],
  },
};

export function SyntaxSheet({
  language,
  close,
  onLoadCode,
}: {
  language: Language;
  close: () => void;
  onLoadCode?: (code: string) => void;
}) {
  const [query, setQuery] = useState("");
  const [view, setView] = useState<"single" | "rosetta">("single");
  const sheet = SHEETS[language] ?? SHEETS.python;

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return sheet.sections;
    return sheet.sections
      .map((sec) => ({
        ...sec,
        rows: sec.rows.filter((r) =>
          `${sec.heading} ${r.topic} ${r.syntax} ${r.note}`.toLowerCase().includes(q),
        ),
      }))
      .filter((sec) => sec.rows.length > 0);
  }, [query, sheet]);

  const filteredRosetta = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return ROSETTA_ROWS;
    return ROSETTA_ROWS.filter((r) =>
      `${r.concept} ${r.python} ${r.rust} ${r.cpp} ${r.c}`.toLowerCase().includes(q),
    );
  }, [query]);

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Syntax Cheat-Sheet" onClick={close}>
      <div className="modal-sheet wide-sheet" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-head">
          <BookMarked className="gold-icon" />
          <span className="drawer-title fill">
            {view === "rosetta" ? "4-Language Rosetta Bridge (Python · Rust · C++20 · C17)" : sheet.title}
          </span>
          <button
            className="ghost micro"
            aria-pressed={view === "single"}
            onClick={() => setView("single")}
          >
            {language.toUpperCase()} Sheet
          </button>
          <button
            className="ghost micro"
            aria-pressed={view === "rosetta"}
            onClick={() => setView("rosetta")}
          >
            <Columns4 /> 4-Lang Rosetta
          </button>
          <kbd>Alt+S</kbd>
          <button className="ghost icon-only" onClick={close}>
            <X />
          </button>
        </div>
        <div className="cmd-search">
          <Search />
          <input
            autoFocus
            placeholder={
              view === "rosetta"
                ? "Compare across Python, Rust, C++20, C17 (e.g. map, error, slice, closure)…"
                : "Filter syntax, keywords, operators, loops, stdlib…"
            }
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Escape" && close()}
          />
        </div>
        <div className="modal-body scroll">
          {view === "rosetta" ? (
            <div className="table-wrap">
              <table className="editorial-table rosetta-table">
                <thead>
                  <tr>
                    <th>Concept</th>
                    <th>Python 3.13</th>
                    <th>Rust 2021</th>
                    <th>C++20</th>
                    <th>C17</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredRosetta.map((r) => (
                    <tr key={r.concept}>
                      <td><strong>{r.concept}</strong></td>
                      <td><code className="inline-code">{r.python}</code></td>
                      <td><code className="inline-code">{r.rust}</code></td>
                      <td><code className="inline-code">{r.cpp}</code></td>
                      <td><code className="inline-code">{r.c}</code></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <>
              {!filtered.length && <p className="muted-copy">No matching syntax entries.</p>}
              {filtered.map((sec) => (
                <section key={sec.heading} className="syntax-sec">
                  <h3 className="section-eyebrow">{sec.heading}</h3>
                  <div className="table-wrap">
                    <table className="editorial-table">
                      <thead>
                        <tr>
                          <th>Construct</th>
                          <th>Exact Syntax</th>
                          <th>Rule / Gotcha</th>
                          {onLoadCode && <th />}
                        </tr>
                      </thead>
                      <tbody>
                        {sec.rows.map((r) => (
                          <tr key={r.topic}>
                            <td><strong>{r.topic}</strong></td>
                            <td><code className="inline-code">{r.syntax}</code></td>
                            <td>{r.note}</td>
                            {onLoadCode && (
                              <td>
                                {r.sample && (
                                  <button className="ghost micro" onClick={() => { onLoadCode(r.sample!); close(); }}>
                                    <Code2 /> Try
                                  </button>
                                )}
                              </td>
                            )}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>
              ))}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
