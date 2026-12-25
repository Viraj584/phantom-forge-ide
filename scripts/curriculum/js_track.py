"""Modern JavaScript (ES2024+) 10-Module Complete Curriculum — References, Closures, Event Loop, Promises & Internals."""

def lessons():
    return [
        {
            "id": "js-01-refs-coercion",
            "order": 41,
            "language": "javascript",
            "module": 1,
            "day": 1,
            "sprint_minutes": 25,
            "title": "M1 · Values, Object References, `===`, `??` & Optional Chaining",
            "summary": "Primitives vs object references, `===` vs `==`, `??` vs `||` trap, `structuredClone`, and TDZ (`let`/`const`).",
            "body_md": """## 1. Mental Model: Primitives Copy Values, Objects Copy References
```
Primitives (immutable):  number, bigint, string, boolean, undefined, null, symbol
Objects (by reference):  {}, [], Map, Set, Date, Function

const a = { hp: 50 };
const b = a;          // SAME object reference!
b.hp = 100;           // a.hp is now 100!
const c = structuredClone(a);  // True deep copy (ES2022+)!
```
### 3 Classic JS Traps
1. **ALWAYS use `===`**, never `==` (`"" == 0` is `true`, `[] == false` is `true`!).
2. **`??` (Nullish Coalescing) vs `||`:** `0 || 10` returns `10` (BUG when `0` is valid!). `0 ?? 10` returns `0` — `??` ONLY falls back on `null` or `undefined`!
3. **`const` freezes the binding, NOT the object:** `const arr = []; arr.push(1);` is valid!""",
            "builtins": [
                {"name": "structuredClone(obj)", "signature": "const copy = structuredClone(state);", "summary": "Built-in deep clone handling nested objects, arrays, Map, Set, and Dates."},
                {"name": "?? and ?.", "signature": "user?.profile?.rank ?? 0", "summary": "Safe optional chaining and nullish fallback preserving 0 / '' / false."},
                {"name": "Object.freeze", "signature": "Object.freeze(cfg)", "summary": "Shallow-freezes an object against property mutation."}
            ],
            "starter": """const cfg = { retries: 0, nested: { mode: "fast" } };
const clone = structuredClone(cfg);
clone.nested.mode = "deep";

console.log("Original intact:", cfg.nested.mode, "| Clone:", clone.nested.mode);
console.log("BUG with ||:", cfg.retries || 3, "| SAFE with ??:", cfg.retries ?? 3);
console.log("Optional chain:", cfg?.missing?.deep ?? "fallback");
""",
            "quiz": [
                {
                    "id": "js-m01-q1", "kind": "predict",
                    "question": "What does `console.log(0 || 5, 0 ?? 5, null ?? 5)` print?",
                    "options": ["0 0 5", "5 0 5", "5 5 5", "0 5 5"],
                    "answer": 1,
                    "explanation": "`||` treats `0` as falsy and returns `5`; `??` ONLY falls back for `null` or `undefined`, preserving `0`."
                },
                {
                    "id": "js-m01-q2", "kind": "concept",
                    "question": "Does `const state = { count: 1 };` make `state.count` immutable?",
                    "options": ["Yes, mutating `state.count` throws TypeError", "No — `const` only prevents reassigning `state = ...`; properties can still mutate unless frozen", "Only in strict mode", "Only for arrays"],
                    "answer": 1,
                    "explanation": "`const` locks the variable binding to that reference, not the object's internal properties."
                },
                {
                    "id": "js-m01-q3", "kind": "concept",
                    "question": "Why is `typeof null === 'object'` in JavaScript?",
                    "options": ["Null is a Map", "A famous 1995 JS v1 type-tag bug kept for web backward compatibility — always check `x === null`", "Null inherits from Object.prototype", "Only in Node.js"],
                    "answer": 1,
                    "explanation": "Always test for `null` explicitly with `x === null` (or `x == null` to match both `null` and `undefined`)."
                }
            ]
        },
        {
            "id": "js-02-closures-scope",
            "order": 42,
            "language": "javascript",
            "module": 2,
            "day": 1,
            "sprint_minutes": 25,
            "title": "M2 · Lexical Scope, Closures & Higher-Order Functions",
            "summary": "Closure environments, `var` vs `let` loop capture trap, currying, and private state without classes.",
            "body_md": """## 1. Mental Model: A Closure Carries Its Birth Environment
Whenever an inner function references a variable from an outer function, V8 keeps that variable alive in a **closure cell** even after the outer function returns:
```
makeCounter(10) returns () => ++n
                          │
                          └──► Closure Environment: { n: 10 -> 11 -> 12 }
```
- **Classic Loop Trap:** `for (var i = 0; i < 3; i++) setTimeout(() => log(i), 0)` prints `3, 3, 3` because `var` is function-scoped (one shared `i`). `let` creates a fresh block binding per iteration → `0, 1, 2`!""",
            "builtins": [
                {"name": "Function.prototype.bind", "signature": "fn.bind(ctx, arg1)", "summary": "Returns a new function with permanently bound `this` and partial args."},
                {"name": "Memoization Closure", "signature": "const cache = new Map(); return (k) => ...", "summary": "Encapsulates private cache state cleanly."}
            ],
            "starter": """function makeCounter(start = 0) {
  let n = start;
  return {
    next: () => ++n,
    peek: () => n,
  };
}

const c = makeCounter(10);
console.log(c.next(), c.next(), "peek:", c.peek());
""",
            "quiz": [
                {
                    "id": "js-m02-q1", "kind": "predict",
                    "question": "What does `for (var i = 0; i < 3; i++) fns.push(() => i);` produce when calling all 3 functions?",
                    "options": ["0, 1, 2", "3, 3, 3", "undefined, undefined, undefined", "ReferenceError"],
                    "answer": 1,
                    "explanation": "`var` shares a single binding across all loop iterations; switching to `let` fixes it to `0, 1, 2`."
                },
                {
                    "id": "js-m02-q2", "kind": "concept",
                    "question": "How does a closure preserve private state without ES classes?",
                    "options": ["Global variables", "Inner returned functions retain a reference to the outer function's lexical scope variables", "WeakMap only", "JSON serialization"],
                    "answer": 1,
                    "explanation": "External callers cannot touch `n` directly — only through the returned functions."
                },
                {
                    "id": "js-m02-q3", "kind": "concept",
                    "question": "What is the Temporal Dead Zone (TDZ) for `let` and `const`?",
                    "options": ["Garbage collection pause", "Accessing a `let`/`const` before its declaration throws `ReferenceError` instead of returning `undefined` like `var`", "A timeout error", "An async deadlock"],
                    "answer": 1,
                    "explanation": "TDZ catches use-before-declaration bugs immediately at runtime."
                }
            ]
        },
        {
            "id": "js-03-prototypes-this",
            "order": 43,
            "language": "javascript",
            "module": 3,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M3 · Prototypes, Classes, `#private` Fields & `this` Binding",
            "summary": "Prototype chain lookup, how `this` is decided at call-site vs arrow functions, and true `#private` class fields.",
            "body_md": """## 1. Mental Model: `this` Is Determined at CALL TIME (Except Arrow Functions!)
```
obj.method()          ──► this = obj
const fn = obj.method; fn()  ──► this = undefined (in strict/ESM mode! LOST `this`!)
() => this.x          ──► Arrow function has NO own `this`; inherits lexical `this` from enclosing scope!
```
- **ES Classes** are clean syntax over JavaScript's prototype chain (`obj.__proto__ -> Class.prototype -> Object.prototype -> null`).
- **True Private Fields (`#secret`)** are enforced by the JS engine itself — inaccessible even via `Object.keys()`!""",
            "builtins": [
                {"name": "Object.getPrototypeOf", "signature": "Object.getPrototypeOf(obj)", "summary": "Inspects an object's prototype link cleanly."},
                {"name": "call / apply / bind", "signature": "fn.call(target, a, b)", "summary": "Explicitly sets `this` when invoking a function."}
            ],
            "starter": """class Timer {
  #ticks = 0;
  constructor(label) { this.label = label; }
  // Arrow field binds `this` lexically so passing it as a callback NEVER loses `this`!
  tick = () => { this.#ticks++; return `${this.label}:${this.#ticks}`; };
}

const t = new Timer("sprint");
const detached = t.tick;
console.log(detached(), detached());
""",
            "quiz": [
                {
                    "id": "js-m03-q1", "kind": "bug",
                    "question": "Why does `const f = obj.method; f();` often throw `Cannot read properties of undefined`?",
                    "options": ["Methods are deleted when copied", "Detaching a normal method loses its `this` binding (`this` becomes `undefined` in strict mode)", "Strict mode forbids callbacks", "Prototype chain breaks"],
                    "answer": 1,
                    "explanation": "Regular functions bind `this` at call time (`obj.f()`). Use `.bind(obj)` or an arrow function."
                },
                {
                    "id": "js-m03-q2", "kind": "concept",
                    "question": "Can you rebind an arrow function's `this` using `.call(otherObj)`?",
                    "options": ["Yes", "No — arrow functions permanently capture lexical `this` from where they were defined", "Only in Node.js", "Only if `var` is used"],
                    "answer": 1,
                    "explanation": "`.call`/`.apply`/`.bind` ignore the `this` argument on arrow functions."
                },
                {
                    "id": "js-m03-q3", "kind": "concept",
                    "question": "What does `#count = 0` inside a JS `class` declare?",
                    "options": ["A comment", "A runtime-enforced private field inaccessible outside the class body", "A static constant", "A decorator"],
                    "answer": 1,
                    "explanation": "Engine-enforced `#private` fields throw a `SyntaxError` if accessed from outside the class."
                }
            ]
        },
        {
            "id": "js-04-collections-pipelines",
            "order": 44,
            "language": "javascript",
            "module": 4,
            "day": 1,
            "sprint_minutes": 30,
            "title": "M4 · Collections (`Map`/`Set`), Destructuring & Immutable Array Ops",
            "summary": "`Map`/`Set` vs plain Objects, `Object.groupBy`, `toSorted`/`toReversed`, and `map`/`filter`/`reduce`.",
            "body_md": """## 1. Mental Model: `Map`/`Set` Beat Plain `{}` for Dynamic Keys
- Plain `{}` coerces every key to a string and inherits `Object.prototype` keys (`toString`, `__proto__`!).
- **`Map`** allows ANY key type (objects, numbers, strings), preserves insertion order, has O(1) `.size`, and is faster for frequent adds/deletes!
- **ES2023 Immutable Array Methods:** `.toSorted()`, `.toReversed()`, `.with(idx, val)` return new arrays WITHOUT mutating the original (crucial in React state!).
- **`Object.groupBy(items, fn)` (ES2024):** One-line grouping!""",
            "builtins": [
                {"name": "Map / Set / WeakMap", "signature": "const m = new Map(); m.set(k, v);", "summary": "True O(1) hash map & unique set (WeakMap auto-GCs object keys!)."},
                {"name": "Array.prototype.toSorted", "signature": "nums.toSorted((a, b) => a - b)", "summary": "Non-mutating sort (note: ALWAYS pass comparator `(a,b)=>a-b` for numbers!)."},
                {"name": "Object.entries / fromEntries", "signature": "Object.fromEntries(map)", "summary": "Converts cleanly between objects, entry tuples, and Maps."}
            ],
            "starter": """const nums = [10, 2, 30, 1];
console.log("TRAP default sort:", [...nums].sort());          // lexicographic!
console.log("SAFE numeric toSorted:", nums.toSorted((a, b) => a - b));
console.log("Original untouched:", nums);

const hits = new Map();
for (const tag of ["rust", "js", "rust", "c", "js", "rust"]) {
  hits.set(tag, (hits.get(tag) ?? 0) + 1);
}
console.log("Map counts:", Object.fromEntries(hits));
""",
            "quiz": [
                {
                    "id": "js-m04-q1", "kind": "predict",
                    "question": "What does `[10, 2, 30, 1].sort()` return in JavaScript?",
                    "options": ["[1, 2, 10, 30]", "[1, 10, 2, 30] (default `.sort()` converts items to UTF-16 strings!)", "[30, 10, 2, 1]", "TypeError"],
                    "answer": 1,
                    "explanation": "`.sort()` without a comparator sorts lexicographically (`\"10\" < \"2\"`)! Always pass `(a, b) => a - b` for numbers."
                },
                {
                    "id": "js-m04-q2", "kind": "concept",
                    "question": "Why does React prefer `arr.toSorted(...)` over `arr.sort(...)`?",
                    "options": ["`.sort()` mutates the array in place so React skips re-rendering; `.toSorted()` returns a fresh array", "`.sort()` is removed in ES2024", "`.toSorted()` is O(n)", "No difference"],
                    "answer": 0,
                    "explanation": "React compares state references by `Object.is` — in-place mutation breaks change detection."
                },
                {
                    "id": "js-m04-q3", "kind": "concept",
                    "question": "What special property does `WeakMap` have for caching metadata attached to DOM nodes or objects?",
                    "options": ["It persists to localStorage", "Keys are held weakly so when an object is otherwise unreachable, garbage collection automatically frees its entry", "It supports string keys", "It sorts keys"],
                    "answer": 1,
                    "explanation": "`WeakMap` prevents memory leaks when associating auxiliary metadata with transient objects."
                }
            ]
        },
        {
            "id": "js-05-iterators-generators",
            "order": 45,
            "language": "javascript",
            "module": 5,
            "day": 2,
            "sprint_minutes": 25,
            "title": "M5 · Symbols, Iterators (`Symbol.iterator`) & Generators (`function*`)",
            "summary": "Making any object work with `for..of` & spread `[...obj]`, lazy `function*` generators, and `yield*`.",
            "body_md": """## 1. Mental Model: The Iteration Protocol
Any object with a `[Symbol.iterator]()` method works automatically with `for (const x of obj)`, `[...obj]`, and `const [a, b] = obj`!
- **`function* gen()`** creates a lazy generator — identical in spirit to Python's `yield`, pausing execution at each `yield` with O(1) memory!
- **`async function*`** creates an async stream consumable via `for await (const chunk of stream)` (used for Fetch/LLM SSE streams!).""",
            "builtins": [
                {"name": "Symbol.iterator", "signature": "*[Symbol.iterator]() { yield ... }", "summary": "Well-known symbol making custom objects iterable."},
                {"name": "function* / yield*", "signature": "function* range(a, b) { ... }", "summary": "Lazy generator & sub-generator delegation."}
            ],
            "starter": """function* range(start, end, step = 1) {
  for (let i = start; i < end; i += step) yield i;
}

const deck = {
  cards: ["Fool", "Lovers", "Chariot"],
  *[Symbol.iterator]() { yield* this.cards; },
};

console.log("range:", [...range(0, 10, 2)]);
console.log("custom iterable:", [...deck]);
""",
            "quiz": [
                {
                    "id": "js-m05-q1", "kind": "concept",
                    "question": "Which method makes a custom JS object usable inside `for (const x of obj)` and `[...obj]`?",
                    "options": ["toArray()", "[Symbol.iterator]()", "forEach()", "next()"],
                    "answer": 1,
                    "explanation": "The iterable protocol looks up `[Symbol.iterator]()` on the object."
                },
                {
                    "id": "js-m05-q2", "kind": "predict",
                    "question": "What does calling `const g = range(1, 5);` execute immediately?",
                    "options": ["Runs the entire loop and returns an array", "Returns a suspended Generator object — the body doesn't run until `.next()` or iteration starts", "Logs 1", "Throws"],
                    "answer": 1,
                    "explanation": "Generator functions are lazy; calling them returns a paused iterator."
                },
                {
                    "id": "js-m05-q3", "kind": "concept",
                    "question": "What loop syntax consumes an `async function*` stream of LLM tokens in JS?",
                    "options": ["for (const t of stream)", "for await (const t of stream)", "while (await stream)", "stream.mapAwait(...)"],
                    "answer": 1,
                    "explanation": "`for await...of` awaits each yielded Promise from an async iterable (`Symbol.asyncIterator`)."
                }
            ]
        },
        {
            "id": "js-06-event-loop",
            "order": 46,
            "language": "javascript",
            "module": 6,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M6 · The JS Event Loop: Call Stack, Microtasks & Macrotasks",
            "summary": "Why `Promise.then` ALWAYS runs before `setTimeout(..., 0)`, starvation traps, and `queueMicrotask`.",
            "body_md": """## 1. Mental Model: Exact Execution Priority Order
```
1. Synchronous Call Stack runs to completion (never preempted!)
2. Drain ALL Microtasks (Promise.then / await continuations / queueMicrotask)
3. Render frame (browser) -> Run ONE Macrotask (setTimeout / I/O callback)
4. Repeat from step 2!
```
**Predict-the-Order Rule:** Synchronous code → **ALL Promises/microtasks** → `setTimeout(..., 0)`!""",
            "builtins": [
                {"name": "queueMicrotask(fn)", "signature": "queueMicrotask(() => ...)", "summary": "Schedules a callback in the microtask queue right after the current stack unwinds."},
                {"name": "setTimeout(fn, ms)", "signature": "setTimeout(fn, 0)", "summary": "Schedules a macrotask AFTER all pending microtasks finish."}
            ],
            "starter": """const order = [];
order.push("1:sync");
setTimeout(() => {
  order.push("4:macrotask");
  console.log("Execution order:", order.join(" -> "));
}, 0);
Promise.resolve().then(() => order.push("3:microtask"));
order.push("2:sync-end");
""",
            "quiz": [
                {
                    "id": "js-m06-q1", "kind": "predict",
                    "question": "What order do these log?",
                    "code": "setTimeout(() => console.log('A'), 0);\nPromise.resolve().then(() => console.log('B'));\nconsole.log('C');",
                    "options": ["A, B, C", "C, A, B", "C, B, A", "B, C, A"],
                    "answer": 2,
                    "explanation": "Sync `C` runs first, then the microtask queue drains `B`, then the `setTimeout` macrotask `A` runs."
                },
                {
                    "id": "js-m06-q2", "kind": "bug",
                    "question": "What happens if a microtask recursively calls `queueMicrotask` infinitely?",
                    "options": ["Browser yields after 16ms", "It starves the event loop forever — timers and UI rendering NEVER get a turn!", "Node stops after 100 calls", "Runs on a background thread"],
                    "answer": 1,
                    "explanation": "Because the engine drains the ENTIRE microtask queue before moving to macrotasks/paint, infinite microtasks freeze the app."
                },
                {
                    "id": "js-m06-q3", "kind": "concept",
                    "question": "Can a `setTimeout` callback interrupt a synchronous `for` loop halfway through?",
                    "options": ["Yes after the timer expires", "No — JS is run-to-completion on its thread; timers only fire after the call stack empties", "Only in Node.js", "Only if ms === 0"],
                    "answer": 1,
                    "explanation": "JavaScript never preempts a running function on the main thread."
                }
            ]
        },
        {
            "id": "js-07-promises-async",
            "order": 47,
            "language": "javascript",
            "module": 7,
            "day": 2,
            "sprint_minutes": 30,
            "title": "M7 · Promises, `async`/`await`, `Promise.allSettled` & `AbortController`",
            "summary": "Avoiding sequential `await` waterfalls, `Promise.all` vs `allSettled` vs `race`, and cancelling requests.",
            "body_md": """## 1. Mental Model: Parallelism vs Accidental Waterfalls
```js
// SLOW WATERFALL (2x latency!):
const a = await fetchA();
const b = await fetchB();

// FAST PARALLEL (1x latency!):
const [a, b] = await Promise.all([fetchA(), fetchB()]);
```
- **`Promise.all`**: fails fast on the first rejection.
- **`Promise.allSettled`**: waits for ALL promises and returns `{ status: 'fulfilled' | 'rejected' }` for each — never drops partial results!
- **`AbortController` + `AbortSignal.timeout(5000)`**: standard cancellation for `fetch()` and timers.""",
            "builtins": [
                {"name": "Promise.all / allSettled", "signature": "await Promise.allSettled(jobs)", "summary": "Concurrent promise combinators (fail-fast vs collect-all)."},
                {"name": "AbortController", "signature": "fetch(url, { signal: AbortSignal.timeout(5000) })", "summary": "Standard cooperative cancellation across Web & Node APIs."}
            ],
            "starter": """async function job(name, ok) {
  if (!ok) throw new Error(`${name} failed`);
  return `${name}:ok`;
}

async function main() {
  const results = await Promise.allSettled([job("api1", true), job("api2", false), job("api3", true)]);
  for (const r of results) {
    console.log(r.status === "fulfilled" ? r.value : `ERR: ${r.reason.message}`);
  }
}
main();
""",
            "quiz": [
                {
                    "id": "js-m07-q1", "kind": "concept",
                    "question": "When should you use `Promise.allSettled` instead of `Promise.all`?",
                    "options": ["When you want the results of all independent tasks even if one of them rejects", "When you want sequential execution", "When you only have 1 promise", "To make promises run faster"],
                    "answer": 0,
                    "explanation": "`Promise.all` rejects immediately on the first failure; `allSettled` gives you every outcome."
                },
                {
                    "id": "js-m07-q2", "kind": "bug",
                    "question": "What does an `async function f() { return 42; }` actually return?",
                    "options": ["42", "A resolved `Promise<42>`", "undefined", "A generator"],
                    "answer": 1,
                    "explanation": "Every `async` function ALWAYS wraps its return value in a `Promise`."
                },
                {
                    "id": "js-m07-q3", "kind": "bug",
                    "question": "Why is `items.forEach(async (x) => await save(x))` usually a bug?",
                    "options": ["SyntaxError", "`Array.prototype.forEach` ignores returned Promises and does NOT await them!", "`forEach` runs sequentially", "Async functions can't take arguments"],
                    "answer": 1,
                    "explanation": "Use `for (const x of items) await save(x)` (sequential) or `await Promise.all(items.map(save))` (parallel)."
                }
            ]
        },
        {
            "id": "js-08-modules-runtime",
            "order": 48,
            "language": "javascript",
            "module": 8,
            "day": 3,
            "sprint_minutes": 25,
            "title": "M8 · Modules (ESM vs CJS), JSON, Buffers & Node Runtime APIs",
            "summary": "Static ESM `import`/`export` tree-shaking, `JSON.stringify` replacers, `Uint8Array`, and `URL`.",
            "body_md": """## 1. Mental Model: Static ESM Enables Tree-Shaking
- **ES Modules (`import`/`export`)** are statically analyzed before execution — bundlers like Vite strip unused exports automatically!
- **`URL` & `URLSearchParams`**: ALWAYS build URLs with `new URL(...)` instead of error-prone string concatenation.
- **`TextEncoder` / `Uint8Array`**: cross-platform binary handling identical in browsers, Node.js, Deno, and Bun.""",
            "builtins": [
                {"name": "URL / URLSearchParams", "signature": "new URL('/api/files?limit=50', 'http://127.0.0.1:4317')", "summary": "Safe standards-compliant URL parsing and query encoding."},
                {"name": "TextEncoder / Uint8Array", "signature": "new TextEncoder().encode('P5R')", "summary": "UTF-8 byte encoding identical across browser & Node."}
            ],
            "starter": """const u = new URL("http://127.0.0.1:4317/api/curriculum");
u.searchParams.set("limit", "10");
u.searchParams.set("lang", "python");
const bytes = new TextEncoder().encode("PHANTOM");
console.log("URL:", u.toString());
console.log("UTF-8 bytes:", [...bytes].map(b => b.toString(16)).join(" "));
""",
            "quiz": [
                {
                    "id": "js-m08-q1", "kind": "concept",
                    "question": "Why can Vite/Rollup tree-shake unused code from ES Modules (`import`/`export`) better than CommonJS (`require`)?",
                    "options": ["ESM imports/exports are static and analyzable at build time before running any code", "CommonJS doesn't support functions", "ESM compresses strings", "Node forbids tree-shaking CJS"],
                    "answer": 0,
                    "explanation": "`require(dynamicVar)` can change at runtime, whereas ESM `import` bindings are statically resolved."
                },
                {
                    "id": "js-m08-q2", "kind": "predict",
                    "question": "What does `JSON.stringify({ a: 1, b: undefined, c: () => {} })` output?",
                    "options": ["{\"a\":1,\"b\":null,\"c\":null}", "{\"a\":1} (undefined & function object properties are omitted!)", "Throws TypeError", "{\"a\":1,\"b\":\"undefined\"}"],
                    "answer": 1,
                    "explanation": "`JSON.stringify` drops object keys whose values are `undefined`, functions, or symbols."
                },
                {
                    "id": "js-m08-q3", "kind": "concept",
                    "question": "Why prefer `URLSearchParams` over manual `'?q=' + query` concatenation?",
                    "options": ["Automatic percent-encoding of spaces, `&`, `=`, and Unicode so parameters can't be injected or broken", "It is shorter", "Browsers reject string URLs", "It caches responses"],
                    "answer": 0,
                    "explanation": "`URLSearchParams` safely escapes reserved characters automatically."
                }
            ]
        },
        {
            "id": "js-09-proxy-errors",
            "order": 49,
            "language": "javascript",
            "module": 9,
            "day": 3,
            "sprint_minutes": 30,
            "title": "M9 · Metaprogramming (`Proxy`/`Reflect`) & Structured Error Chaining",
            "summary": "How Vue/Immer/MobX build reactivity with `Proxy`, custom Error subclasses with `{ cause }`, and invariants.",
            "body_md": """## 1. Mental Model: `Proxy` Intercepts Property Reads & Writes
Frameworks like **Vue 3** and **Immer** wrap plain objects in `new Proxy(target, { get, set })` to track reactive dependencies automatically!
- Always forward default behavior via **`Reflect.get` / `Reflect.set`** inside traps.
- **Error Chaining (`new Error('msg', { cause: err })`):** Preserves the root cause stack trace across async boundaries (ES2022+).""",
            "builtins": [
                {"name": "new Proxy(target, traps)", "signature": "new Proxy(obj, { get(t, k, r) { ... } })", "summary": "Intercepts property get/set/delete/call operations cleanly."},
                {"name": "Error(..., { cause })", "signature": "throw new Error('sync failed', { cause: err })", "summary": "Standard nested exception chaining."}
            ],
            "starter": """function reactive(obj, onChange) {
  return new Proxy(obj, {
    set(target, prop, value, receiver) {
      const ok = Reflect.set(target, prop, value, receiver);
      onChange(String(prop), value);
      return ok;
    },
  });
}

const state = reactive({ xp: 0 }, (k, v) => console.log(`[reactive] ${k} -> ${v}`));
state.xp = 150;
state.xp = 300;
""",
            "quiz": [
                {
                    "id": "js-m09-q1", "kind": "concept",
                    "question": "How does Vue 3's reactivity system automatically detect `state.count++`?",
                    "options": ["Polling every 16ms", "Wrapping objects in an ES `Proxy` with `get`/`set` traps", "Modifying V8 bytecode", "Using `eval`"],
                    "answer": 1,
                    "explanation": "`Proxy` intercepts reads (`get` tracks subscribers) and writes (`set` triggers re-renders)."
                },
                {
                    "id": "js-m09-q2", "kind": "concept",
                    "question": "What is the purpose of `{ cause: err }` in `new Error('DB failed', { cause: err })`?",
                    "options": ["Suppresses the stack trace", "Attaches the original underlying error without losing its stack or message", "Retries the error", "Logs automatically to stderr"],
                    "answer": 1,
                    "explanation": "ES2022 `Error.cause` standardizes error wrapping just like Python's `raise ... from err`."
                },
                {
                    "id": "js-m09-q3", "kind": "concept",
                    "question": "Why should a Proxy `set` trap return `Reflect.set(...)` (boolean)?",
                    "options": ["In strict mode, returning a falsy value from a `set` trap throws a `TypeError`", "Reflect makes objects immutable", "Proxy ignores return values", "Only needed for arrays"],
                    "answer": 0,
                    "explanation": "`Reflect.set` performs the standard write and returns the exact boolean expected by the Proxy invariant."
                }
            ]
        },
        {
            "id": "js-10-capstone-signals",
            "order": 50,
            "language": "javascript",
            "module": 10,
            "day": 3,
            "sprint_minutes": 40,
            "title": "M10 · Capstone: Fine-Grained Signals Engine (SolidJS Style) in 30 Lines",
            "summary": "Unite closures, `Set`, and automatic dependency tracking to build a real Signals reactive runtime.",
            "body_md": """## 1. Mental Model: Automatic Dependency Tracking via a Global Current-Effect Stack
```
effect(() => console.log(count()))
   1. Push effect onto `current`
   2. `count()` reads `current` and adds it to `subscribers` Set!
   3. Later, `setCount(v)` notifies every subscriber in `subscribers` automatically!
```
No dependency arrays like React's `useEffect(..., [count])` — signals track dependencies automatically at read time!

## 2. Hardcore Capstone Task
Run this 25-line reactive Signals runtime, experiment with derived values, then conquer **BOSS EXAM · JS JSON Diff Keys**!""",
            "builtins": [
                {"name": "createSignal / createEffect", "signature": "const [val, setVal] = createSignal(0);", "summary": "Fine-grained automatic reactive dependency graph."}
            ],
            "starter": """let activeEffect = null;

function createSignal(initial) {
  let value = initial;
  const subs = new Set();
  const read = () => { if (activeEffect) subs.add(activeEffect); return value; };
  const write = (next) => { value = next; for (const fn of [...subs]) fn(); };
  return [read, write];
}

function createEffect(fn) {
  activeEffect = fn;
  try { fn(); } finally { activeEffect = null; }
}

const [hp, setHp] = createSignal(80);
createEffect(() => console.log("HUD HP updated ->", hp()));
setHp(100);
setHp(45);
""",
            "quiz": [
                {
                    "id": "js-m10-q1", "kind": "predict",
                    "question": "How many times does `console.log` fire in the starter code?",
                    "options": ["1", "2", "3 (initial effect run + two `setHp` updates)", "0"],
                    "answer": 2,
                    "explanation": "`createEffect` runs once immediately to register dependencies (`80`), then re-runs on `setHp(100)` and `setHp(45)`."
                },
                {
                    "id": "js-m10-q2", "kind": "concept",
                    "question": "Why does `createEffect` wrap `fn()` in `try { fn(); } finally { activeEffect = null; }`?",
                    "options": ["So even if `fn()` throws an error, `activeEffect` never leaks and subscribes unrelated future signal reads", "To catch syntax errors", "To make `fn` async", "Required by `Set`"],
                    "answer": 0,
                    "explanation": "Cleaning up `activeEffect` in `finally` prevents corrupted global tracking state."
                },
                {
                    "id": "js-m10-q3", "kind": "concept",
                    "question": "Why do Signals NOT need a manual dependency array `[hp]` like React's `useEffect`?",
                    "options": ["They run on a timer", "Calling the getter `hp()` inside an active effect automatically registers the subscription at runtime", "They use `eval`", "They watch every variable in JS"],
                    "answer": 1,
                    "explanation": "Dynamic read-time tracking guarantees dependencies are always exact and never stale."
                }
            ]
        },
    ]
